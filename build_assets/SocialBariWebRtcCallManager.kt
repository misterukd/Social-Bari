package com.example.ui.messenger

import android.os.Handler
import android.os.Looper
import android.content.Context
import android.util.Log
import android.media.AudioManager
import android.media.ToneGenerator
import android.media.Ringtone
import android.media.RingtoneManager
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.CallEnd
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.Videocam
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.webrtc.AudioSource
import org.webrtc.AudioTrack
import org.webrtc.Camera2Enumerator
import org.webrtc.CameraVideoCapturer
import org.webrtc.DefaultVideoDecoderFactory
import org.webrtc.DefaultVideoEncoderFactory
import org.webrtc.EglBase
import org.webrtc.IceCandidate
import org.webrtc.MediaConstraints
import org.webrtc.PeerConnection
import org.webrtc.PeerConnectionFactory
import org.webrtc.SdpObserver
import org.webrtc.SessionDescription
import org.webrtc.SurfaceTextureHelper
import org.webrtc.SurfaceViewRenderer
import org.webrtc.VideoCapturer
import org.webrtc.VideoSource
import org.webrtc.VideoTrack
import java.util.UUID

sealed interface SocialBariCallState {
    data object Idle : SocialBariCallState
    data class Incoming(val callId: String, val callerName: String, val video: Boolean) : SocialBariCallState
    data class Outgoing(val callId: String, val video: Boolean) : SocialBariCallState
    data class Ringing(val callId: String, val video: Boolean) : SocialBariCallState
    data class Connecting(val callId: String, val video: Boolean) : SocialBariCallState
    data class Active(val callId: String, val video: Boolean) : SocialBariCallState
    data class Failed(val message: String) : SocialBariCallState
}

class SocialBariWebRtcCallManager(
    context: Context,
    private val db: FirebaseFirestore,
    private val conversationId: String,
    private val uid: String
) : PeerConnection.Observer {
    private val appContext = context.applicationContext
    private val _state = MutableStateFlow<SocialBariCallState>(SocialBariCallState.Idle)
    val state: StateFlow<SocialBariCallState> = _state.asStateFlow()
    private val _localVideo = MutableStateFlow<VideoTrack?>(null)
    val localVideo: StateFlow<VideoTrack?> = _localVideo.asStateFlow()
    private val _remoteVideo = MutableStateFlow<VideoTrack?>(null)
    val remoteVideo: StateFlow<VideoTrack?> = _remoteVideo.asStateFlow()
    private val _microphoneEnabled = MutableStateFlow(true)
    val microphoneEnabled: StateFlow<Boolean> = _microphoneEnabled.asStateFlow()
    private val _cameraEnabled = MutableStateFlow(true)
    val cameraEnabled: StateFlow<Boolean> = _cameraEnabled.asStateFlow()
    private val _speakerEnabled = MutableStateFlow(true)
    val speakerEnabled: StateFlow<Boolean> = _speakerEnabled.asStateFlow()
    private var callStartedAtMs: Long? = null
    private var previousAudioMode = AudioManager.MODE_NORMAL
    private var previousSpeakerphone = false

    var eglContext: EglBase.Context? = null
        private set
    private var eglBase: EglBase? = null
    private var factory: PeerConnectionFactory? = null
    private var peer: PeerConnection? = null
    private var audioSource: AudioSource? = null
    private var audioTrack: AudioTrack? = null
    private var videoSource: VideoSource? = null
    private var videoCapturer: VideoCapturer? = null
    private var surfaceTextureHelper: SurfaceTextureHelper? = null
    private var localVideoTrack: VideoTrack? = null
    private var callId: String? = null
    private var remoteUid: String? = null
    private var isVideoCall = false
    private var callDocumentReady = false
    private var remoteDescriptionSet = false
    private val pendingCandidates = mutableListOf<IceCandidate>()
    private var callListener: ListenerRegistration? = null
    private var incomingListener: ListenerRegistration? = null
    private var candidateListener: ListenerRegistration? = null
    private val timeoutHandler = Handler(Looper.getMainLooper())
    private var outgoingTimeout: Runnable? = null
    private var ringTone: ToneGenerator? = null
    private var ringToneTask: Runnable? = null
    private var incomingRingtone: Ringtone? = null

    private fun startRingbackTone() = startLoopingTone(AudioManager.STREAM_VOICE_CALL)

    private fun startIncomingRingtone() {
        stopIncomingRingtone()
        runCatching {
            val uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
                ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
            if (uri != null) {
                incomingRingtone = RingtoneManager.getRingtone(appContext, uri)?.also { ringtone ->
                    ringtone.audioAttributes = android.media.AudioAttributes.Builder()
                        .setUsage(android.media.AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
                        .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                    if (android.os.Build.VERSION.SDK_INT >= 28) ringtone.isLooping = true
                    ringtone.play()
                }
            }
        }.onFailure { Log.w(TAG, "Could not play incoming call ringtone", it) }
    }

    private fun stopIncomingRingtone() {
        runCatching { incomingRingtone?.stop() }
        incomingRingtone = null
    }

    private fun startLoopingTone(stream: Int) {
        stopRingbackTone()
        runCatching {
            ringTone = ToneGenerator(stream, 85)
            val task = object : Runnable {
                override fun run() {
                    val generator = ringTone ?: return
                    generator.startTone(ToneGenerator.TONE_SUP_RINGTONE, 1800)
                    timeoutHandler.postDelayed(this, 3000)
                }
            }
            ringToneTask = task
            task.run()
        }.onFailure { Log.w(TAG, "Could not start call ringtone", it) }
    }

    private fun stopRingbackTone() {
        ringToneTask?.let(timeoutHandler::removeCallbacks)
        ringToneTask = null
        runCatching { ringTone?.stopTone(); ringTone?.release() }
        ringTone = null
        stopIncomingRingtone()
    }

    fun listenForIncomingCalls() {
        if (incomingListener != null) return
        incomingListener = db.collection("calls")
            .whereEqualTo("calleeId", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) {
                    Log.w(TAG, "Incoming-call query failed", error)
                    if (_state.value is SocialBariCallState.Idle) failFirebase("ইনকামিং কল খোঁজা", error)
                    return@addSnapshotListener
                }
                val invite = snapshot?.documents?.firstOrNull {
                    it.getString("conversationId") == conversationId &&
                        it.getString("calleeId") == uid &&
                        it.getString("status") == "CALLING"
                } ?: return@addSnapshotListener
                if (_state.value is SocialBariCallState.Idle) {
                    _state.value = SocialBariCallState.Incoming(
                        invite.id,
                        invite.getString("callerName") ?: "Social-Bari user",
                        invite.getString("callType") == "VIDEO"
                    )
                    startIncomingRingtone()
                    invite.reference.update("status", "RINGING", "updatedAt", FieldValue.serverTimestamp())
                        .addOnFailureListener { Log.w(TAG, "Could not acknowledge incoming call", it) }
                }
            }
    }

    fun openIncomingCall(id: String, callerName: String, video: Boolean) {
        if (_state.value !is SocialBariCallState.Idle) return
        // Start ringing immediately when the high-priority call push opens this screen;
        // do not wait for the Firestore round-trip before alerting the callee.
        callId = id
        isVideoCall = video
        _state.value = SocialBariCallState.Incoming(id, callerName, video)
        startIncomingRingtone()
        db.collection("calls").document(id).get()
            .addOnSuccessListener { doc ->
                val caller = doc.getString("callerId").orEmpty()
                val status = doc.getString("status").orEmpty()
                if (!doc.exists() || doc.getString("calleeId") != uid ||
                    doc.getString("conversationId") != conversationId || caller.isBlank()
                ) {
                    stopRingbackTone()
                    fail("কলটি আর চালু নেই")
                    return@addOnSuccessListener
                }
                callId = id
                remoteUid = caller
                isVideoCall = video
                // The caller may cancel before this device receives/opens the FCM call screen.
                // Preserve that terminal state as a missed call instead of silently discarding it.
                if (status == "MISSED") {
                    stopRingbackTone()
                    _state.value = SocialBariCallState.Failed("মিসড কল")
                    return@addOnSuccessListener
                }
                if (status !in listOf("CALLING", "RINGING")) {
                    stopRingbackTone()
                    fail("কলটি আর চালু নেই")
                    return@addOnSuccessListener
                }
                callListener?.remove()
                callListener = doc.reference.addSnapshotListener { updated, listenerError ->
                    if (listenerError != null || updated == null || !updated.exists()) return@addSnapshotListener
                    when (updated.getString("status")) {
                        "MISSED", "CANCELLED", "REJECTED", "ENDED" -> {
                            stopRingbackTone()
                            if (_state.value is SocialBariCallState.Incoming) {
                                _state.value = if (updated.getString("status") == "MISSED")
                                    SocialBariCallState.Failed("মিসড কল") else SocialBariCallState.Idle
                            }
                        }
                        "ACCEPTED" -> stopRingbackTone()
                    }
                }
                if (status == "CALLING") {
                    doc.reference.update(
                        "status", "RINGING",
                        "updatedAt", FieldValue.serverTimestamp()
                    ).addOnFailureListener { failFirebase("কলের রিংিং অবস্থা আপডেট", it) }
                }
            }
            .addOnFailureListener {
                stopRingbackTone()
                failFirebase("ইনকামিং কল যাচাই", it)
            }
    }

    fun startOutgoing(peerId: String, video: Boolean) {
        if (peerId.isBlank() || peerId == uid || _state.value !is SocialBariCallState.Idle) return
        callId = db.collection("calls").document().id
        remoteUid = peerId
        isVideoCall = video
        callDocumentReady = false
        remoteDescriptionSet = false
        _state.value = SocialBariCallState.Connecting(callId!!, video)
        try {
            preparePeer(video)
            createDescription(offer = true) { description ->
                peer?.setLocalDescription(observer(
                    onSuccess = {
                        val participants = listOf(uid, peerId).sorted()
                        val payload = hashMapOf<String, Any>(
                            "conversationId" to conversationId,
                            "callerId" to uid,
                            "calleeId" to peerId,
                            "participantIds" to participants,
                            "callType" to if (video) "VIDEO" else "AUDIO",
                            "status" to "CALLING",
                            "offerSdp" to description.description,
                            "answerSdp" to "",
                            "createdAt" to FieldValue.serverTimestamp(),
                            "updatedAt" to FieldValue.serverTimestamp()
                        )
                        db.collection("calls").document(callId!!).set(payload)
                            .addOnSuccessListener {
                                callDocumentReady = true
                                _state.value = SocialBariCallState.Outgoing(callId!!, video)
                                scheduleNoAnswerTimeout(callId!!)
                                flushCandidates()
                                flushLocalCandidates()
                                listenForCallDocument()
                                listenForRemoteCandidates()
                            }
                            .addOnFailureListener { failFirebase("কলের আমন্ত্রণ তৈরি", it) }
                    },
                    onFailure = { fail(it) }
                ), description) ?: fail("Peer connection is unavailable")
            }
        } catch (error: Exception) {
            fail(error.localizedMessage ?: "Could not start call")
        }
    }

    fun acceptIncoming(id: String) {
        if (_state.value !is SocialBariCallState.Incoming) return
        stopRingbackTone()
        callId = id
        db.collection("calls").document(id).get()
            .addOnSuccessListener { doc ->
                val caller = doc.getString("callerId").orEmpty()
                val video = doc.getString("callType") == "VIDEO"
                val offer = doc.getString("offerSdp").orEmpty()
                if (!doc.exists() || caller.isBlank() || offer.isBlank() ||
                    doc.getString("calleeId") != uid || doc.getString("conversationId") != conversationId
                ) {
                    fail("Call invitation is no longer valid")
                    return@addOnSuccessListener
                }
                remoteUid = caller
                isVideoCall = video
                _state.value = SocialBariCallState.Connecting(id, video)
                try {
                    preparePeer(video)
                    setRemoteDescription(SessionDescription(SessionDescription.Type.OFFER, offer)) {
                        createDescription(offer = false) { answer ->
                            peer?.setLocalDescription(observer(
                                onSuccess = {
                                    db.collection("calls").document(id).update(
                                        mapOf(
                                            "answerSdp" to answer.description,
                                            "status" to "ACCEPTED",
                                            "updatedAt" to FieldValue.serverTimestamp()
                                        )
                                    ).addOnSuccessListener {
                                        callDocumentReady = true
                                        remoteDescriptionSet = true
                                        _state.value = SocialBariCallState.Connecting(id, video)
                                        flushCandidates()
                                        flushLocalCandidates()
                                        listenForCallDocument()
                                        listenForRemoteCandidates()
                                    }.addOnFailureListener { failFirebase("কল গ্রহণের উত্তর পাঠানো", it) }
                                },
                                onFailure = { fail(it) }
                            ), answer)
                        }
                    }
                } catch (error: Exception) {
                    fail(error.localizedMessage ?: "Could not prepare call")
                }
            }
            .addOnFailureListener { failFirebase("কলের আমন্ত্রণ পড়া", it) }
    }

    fun rejectIncoming(id: String) {
        stopRingbackTone()
        db.collection("calls").document(id).update(
            mapOf("status" to "REJECTED", "endedAt" to FieldValue.serverTimestamp(),
                "durationSeconds" to 0L, "updatedAt" to FieldValue.serverTimestamp())
        ).addOnCompleteListener {
            cleanup()
            _state.value = SocialBariCallState.Idle
        }
    }

    fun endCall() {
        stopRingbackTone()
        val id = callId
        if (id != null) {
            val duration = callStartedAtMs?.let { ((System.currentTimeMillis() - it) / 1000L).coerceAtLeast(0L) } ?: 0L
            val current = _state.value
            val terminalStatus = if (current is SocialBariCallState.Outgoing || current is SocialBariCallState.Ringing || current is SocialBariCallState.Connecting) "MISSED" else "ENDED"
            db.collection("calls").document(id).update(
                mapOf("status" to terminalStatus, "endedAt" to FieldValue.serverTimestamp(),
                    "durationSeconds" to duration, "updatedAt" to FieldValue.serverTimestamp())
            )
        }
        cleanup()
        _state.value = SocialBariCallState.Idle
    }

    fun toggleMicrophone() {
        val enabled = !_microphoneEnabled.value
        audioTrack?.setEnabled(enabled)
        _microphoneEnabled.value = enabled
    }

    fun toggleCamera() {
        val enabled = !_cameraEnabled.value
        localVideoTrack?.setEnabled(enabled)
        _cameraEnabled.value = enabled
    }

    fun toggleSpeaker() {
        val audio = appContext.getSystemService(Context.AUDIO_SERVICE) as AudioManager
        val enabled = !_speakerEnabled.value
        audio.isSpeakerphoneOn = enabled
        _speakerEnabled.value = enabled
    }

    private fun configureCallAudio() {
        val audio = appContext.getSystemService(Context.AUDIO_SERVICE) as AudioManager
        previousAudioMode = audio.mode
        previousSpeakerphone = audio.isSpeakerphoneOn
        audio.mode = AudioManager.MODE_IN_COMMUNICATION
        audio.isSpeakerphoneOn = true
        _speakerEnabled.value = true
        _microphoneEnabled.value = true
        _cameraEnabled.value = true
    }

    private fun restoreCallAudio() {
        val audio = appContext.getSystemService(Context.AUDIO_SERVICE) as AudioManager
        runCatching {
            audio.isSpeakerphoneOn = previousSpeakerphone
            audio.mode = previousAudioMode
        }
        _speakerEnabled.value = previousSpeakerphone
    }

    fun switchCamera() {
        (videoCapturer as? CameraVideoCapturer)?.switchCamera(null)
    }

    private fun preparePeer(video: Boolean) {
        configureCallAudio()
        callStartedAtMs = System.currentTimeMillis()
        if (factory == null) {
            PeerConnectionFactory.initialize(
                PeerConnectionFactory.InitializationOptions.builder(appContext).createInitializationOptions()
            )
            eglBase = EglBase.create()
            eglContext = eglBase?.eglBaseContext
            factory = PeerConnectionFactory.builder()
                .setVideoEncoderFactory(DefaultVideoEncoderFactory(eglContext, true, true))
                .setVideoDecoderFactory(DefaultVideoDecoderFactory(eglContext))
                .createPeerConnectionFactory()
        }
        val servers = listOf(
            PeerConnection.IceServer.builder("stun:stun.l.google.com:19302").createIceServer()
        )
        val config = PeerConnection.RTCConfiguration(servers).apply {
            sdpSemantics = PeerConnection.SdpSemantics.UNIFIED_PLAN
        }
        peer = factory?.createPeerConnection(config, this)
            ?: throw IllegalStateException("WebRTC peer connection could not be created")
        val audioConstraints = MediaConstraints()
        audioSource = factory?.createAudioSource(audioConstraints)
        audioTrack = factory?.createAudioTrack("sb_audio_$uid", audioSource)
        audioTrack?.let { peer?.addTrack(it, listOf("socialbari_stream")) }
        if (video) {
            val enumerator = Camera2Enumerator(appContext)
            val cameraName = enumerator.deviceNames.firstOrNull { enumerator.isFrontFacing(it) }
                ?: enumerator.deviceNames.firstOrNull()
                ?: throw IllegalStateException("No camera is available")
            videoCapturer = enumerator.createCapturer(cameraName, null)
                ?: throw IllegalStateException("Camera could not be opened")
            videoSource = factory?.createVideoSource(false)
            surfaceTextureHelper = SurfaceTextureHelper.create("SocialBariCapture", eglContext)
            videoCapturer?.initialize(surfaceTextureHelper, appContext, videoSource?.capturerObserver)
            videoCapturer?.startCapture(640, 480, 24)
            localVideoTrack = factory?.createVideoTrack("sb_video_$uid", videoSource)
            localVideoTrack?.setEnabled(true)
            localVideoTrack?.let {
                _localVideo.value = it
                peer?.addTrack(it, listOf("socialbari_stream"))
            }
        }
    }

    private fun createDescription(offer: Boolean, onReady: (SessionDescription) -> Unit) {
        val pc = peer ?: throw IllegalStateException("Peer connection is not ready")
        val observer = observer(
            onCreate = onReady,
            onFailure = { fail(it) }
        )
        if (offer) pc.createOffer(observer, MediaConstraints())
        else pc.createAnswer(observer, MediaConstraints())
    }

    private fun setRemoteDescription(description: SessionDescription, onReady: () -> Unit) {
        peer?.setRemoteDescription(observer(
            onSuccess = {
                remoteDescriptionSet = true
                flushCandidates()
                onReady()
            },
            onFailure = { fail(it) }
        ), description) ?: fail("Peer connection is unavailable")
    }

    private fun observer(
        onCreate: ((SessionDescription) -> Unit)? = null,
        onSuccess: (() -> Unit)? = null,
        onFailure: (String) -> Unit
    ) = object : SdpObserver {
        override fun onCreateSuccess(description: SessionDescription?) {
            if (description == null) onFailure("WebRTC returned an empty session description")
            else onCreate?.invoke(description)
        }
        override fun onSetSuccess() { onSuccess?.invoke() }
        override fun onCreateFailure(error: String?) { onFailure(error ?: "WebRTC SDP creation failed") }
        override fun onSetFailure(error: String?) { onFailure(error ?: "WebRTC SDP setup failed") }
    }

    private fun listenForCallDocument() {
        val id = callId ?: return
        callListener?.remove()
        callListener = db.collection("calls").document(id).addSnapshotListener { doc, error ->
            if (error != null) {
                fail(if (error.code == com.google.firebase.firestore.FirebaseFirestoreException.Code.PERMISSION_DENIED)
                    "কলের অবস্থা পড়া: PERMISSION_DENIED (Firestore Rules / participant UID মিলছে না)।"
                else "কলের অবস্থা পড়া ব্যর্থ: ${error.localizedMessage ?: error.code.name}")
                return@addSnapshotListener
            }
            if (doc == null || !doc.exists()) {
                fail("কলের তথ্য পাওয়া যায়নি")
                return@addSnapshotListener
            }
            when (doc.getString("status")) {
                "REJECTED", "ENDED", "MISSED", "CANCELLED" -> {
                    stopRingbackTone()
                    cancelNoAnswerTimeout()
                    cleanup()
                    _state.value = SocialBariCallState.Idle
                }
                "RINGING" -> {
                    if (_state.value is SocialBariCallState.Outgoing || _state.value is SocialBariCallState.Connecting) {
                        _state.value = SocialBariCallState.Ringing(id, isVideoCall)
                        startRingbackTone()
                    }
                }
                "ACCEPTED" -> {
                    stopRingbackTone()
                    cancelNoAnswerTimeout()
                    val answer = doc.getString("answerSdp").orEmpty()
                    if (answer.isNotBlank() && !remoteDescriptionSet) {
                        setRemoteDescription(SessionDescription(SessionDescription.Type.ANSWER, answer)) {
                            _state.value = SocialBariCallState.Connecting(id, isVideoCall)
                        }
                    }
                }
            }
        }
    }

    private fun listenForRemoteCandidates() {
        val id = callId ?: return
        val other = remoteUid ?: return
        candidateListener?.remove()
        candidateListener = db.collection("calls").document(id).collection("candidates")
            .whereEqualTo("senderId", other)
            .addSnapshotListener { snapshot, error ->
                if (error != null) {
                    Log.w(TAG, "Remote ICE candidate query failed", error)
                    failFirebase("অন্য ফোনের ICE Candidate পড়া", error)
                    return@addSnapshotListener
                }
                snapshot?.documentChanges?.forEach { change ->
                    val data = change.document
                    val candidate = data.getString("candidate") ?: return@forEach
                    val mid = data.getString("sdpMid") ?: return@forEach
                    val line = (data.getLong("sdpMLineIndex") ?: 0L).toInt()
                    val ice = IceCandidate(mid, line, candidate)
                    if (remoteDescriptionSet) peer?.addIceCandidate(ice) else pendingCandidates.add(ice)
                }
            }
    }

    private fun flushCandidates() {
        if (!remoteDescriptionSet) return
        pendingCandidates.toList().forEach { peer?.addIceCandidate(it) }
        pendingCandidates.clear()
    }

    override fun onIceCandidate(candidate: IceCandidate?) {
        if (candidate == null) return
        val id = callId ?: return
        val payload = hashMapOf<String, Any>(
            "senderId" to uid,
            "candidate" to candidate.sdp.take(2048),
            "sdpMid" to (candidate.sdpMid ?: "0").take(128),
            "sdpMLineIndex" to candidate.sdpMLineIndex,
            "createdAt" to FieldValue.serverTimestamp()
        )
        if (!callDocumentReady) {
            pendingLocalCandidates.add(payload)
            return
        }
        db.collection("calls").document(id).collection("candidates").add(payload)
            .addOnFailureListener { failFirebase("নিজের ICE Candidate পাঠানো", it) }
    }

    private val pendingLocalCandidates = mutableListOf<HashMap<String, Any>>()

    private fun flushLocalCandidates() {
        val id = callId ?: return
        val queued = pendingLocalCandidates.toList()
        pendingLocalCandidates.clear()
        queued.forEach { payload ->
            db.collection("calls").document(id).collection("candidates").add(payload)
                .addOnFailureListener { failFirebase("অপেক্ষমাণ ICE Candidate পাঠানো", it) }
        }
    }

    private fun scheduleNoAnswerTimeout(id: String) {
        cancelNoAnswerTimeout()
        val task = Runnable {
            if (callId == id && (_state.value is SocialBariCallState.Outgoing || _state.value is SocialBariCallState.Ringing)) {
                db.collection("calls").document(id).update(
                    mapOf("status" to "MISSED", "endedAt" to FieldValue.serverTimestamp(),
                        "durationSeconds" to 0L, "updatedAt" to FieldValue.serverTimestamp())
                )
                fail("বন্ধু উত্তর দেননি। কলটি মিসড হয়েছে।")
            }
        }
        outgoingTimeout = task
        timeoutHandler.postDelayed(task, 30_000L)
    }

    private fun cancelNoAnswerTimeout() {
        outgoingTimeout?.let(timeoutHandler::removeCallbacks)
        outgoingTimeout = null
    }

    private fun failFirebase(stage: String, error: Exception) {
        Log.e(TAG, "$stage failed", error)
        val detail = error.localizedMessage?.takeIf { it.isNotBlank() } ?: error.javaClass.simpleName
        fail("$stage ব্যর্থ: $detail")
    }

    private fun fail(message: String) {
        stopRingbackTone()
        cancelNoAnswerTimeout()
        Log.w(TAG, message)
        cleanup()
        _state.value = SocialBariCallState.Failed(message)
    }

    private fun cleanup() {
        stopRingbackTone()
        cancelNoAnswerTimeout()
        callListener?.remove(); callListener = null
        candidateListener?.remove(); candidateListener = null
        runCatching { videoCapturer?.stopCapture() }
        runCatching { videoCapturer?.dispose() }
        runCatching { surfaceTextureHelper?.dispose() }
        runCatching { peer?.close(); peer?.dispose() }
        runCatching { audioTrack?.dispose(); audioSource?.dispose() }
        runCatching { localVideoTrack?.dispose(); videoSource?.dispose() }
        runCatching { factory?.dispose() }
        runCatching { eglBase?.release() }
        factory = null
        eglBase = null
        eglContext = null
        peer = null
        videoCapturer = null
        surfaceTextureHelper = null
        audioTrack = null
        audioSource = null
        localVideoTrack = null
        videoSource = null
        _localVideo.value = null
        _remoteVideo.value = null
        callStartedAtMs = null
        _microphoneEnabled.value = true
        _cameraEnabled.value = true
        restoreCallAudio()
        callDocumentReady = false
        remoteDescriptionSet = false
        pendingCandidates.clear()
        pendingLocalCandidates.clear()
    }

    fun close() {
        incomingListener?.remove(); incomingListener = null
        if (_state.value is SocialBariCallState.Idle || _state.value is SocialBariCallState.Failed) cleanup() else endCall()
    }

    override fun onSignalingChange(state: PeerConnection.SignalingState?) = Unit
    override fun onIceConnectionChange(state: PeerConnection.IceConnectionState?) {
        when (state) {
            PeerConnection.IceConnectionState.CONNECTED,
            PeerConnection.IceConnectionState.COMPLETED -> {
                val id = callId ?: return
                _state.value = SocialBariCallState.Active(id, isVideoCall)
            }
            PeerConnection.IceConnectionState.FAILED -> fail("Call connection failed. Try again.")
            else -> Unit
        }
    }
    override fun onIceConnectionReceivingChange(receiving: Boolean) = Unit
    override fun onIceGatheringChange(state: PeerConnection.IceGatheringState?) = Unit
    override fun onIceCandidatesRemoved(candidates: Array<out IceCandidate>?) = Unit
    override fun onAddStream(stream: org.webrtc.MediaStream?) {
        stream?.videoTracks?.firstOrNull()?.let { _remoteVideo.value = it }
    }
    override fun onRemoveStream(stream: org.webrtc.MediaStream?) = Unit
    override fun onDataChannel(channel: org.webrtc.DataChannel?) = Unit
    override fun onRenegotiationNeeded() = Unit
    override fun onAddTrack(receiver: org.webrtc.RtpReceiver?, mediaStreams: Array<out org.webrtc.MediaStream>?) {
        (receiver?.track() as? VideoTrack)?.let { _remoteVideo.value = it }
    }
    override fun onTrack(transceiver: org.webrtc.RtpTransceiver?) {
        (transceiver?.receiver?.track() as? VideoTrack)?.let { _remoteVideo.value = it }
    }
    override fun onConnectionChange(state: PeerConnection.PeerConnectionState?) {
        if (state == PeerConnection.PeerConnectionState.CONNECTED) {
            callId?.let { _state.value = SocialBariCallState.Active(it, isVideoCall) }
        }
    }

    private companion object {
        const val TAG = "SocialBariWebRTC"
    }
}

@Composable
fun SocialBariWebRtcCallDialog(
    manager: SocialBariWebRtcCallManager,
    otherPartyName: String = "Social-Bari user",
    onAccept: (String) -> Unit,
    onReject: (String) -> Unit,
    onHangUp: () -> Unit
) {
    val state by manager.state.collectAsStateWithLifecycle()
    val localTrack by manager.localVideo.collectAsStateWithLifecycle()
    val remoteTrack by manager.remoteVideo.collectAsStateWithLifecycle()
    val microphoneEnabled by manager.microphoneEnabled.collectAsStateWithLifecycle()
    val cameraEnabled by manager.cameraEnabled.collectAsStateWithLifecycle()
    val speakerEnabled by manager.speakerEnabled.collectAsStateWithLifecycle()
    if (state is SocialBariCallState.Idle) return

    val video = when (val current = state) {
        is SocialBariCallState.Incoming -> current.video
        is SocialBariCallState.Outgoing -> current.video
        is SocialBariCallState.Ringing -> current.video
        is SocialBariCallState.Connecting -> current.video
        is SocialBariCallState.Active -> current.video
        else -> false
    }
    val displayName = when (val current = state) {
        is SocialBariCallState.Incoming -> current.callerName
        else -> otherPartyName
    }
    val status = when (state) {
        is SocialBariCallState.Incoming -> if (video) "Incoming video call" else "Incoming audio call"
        is SocialBariCallState.Outgoing -> "Calling…"
        is SocialBariCallState.Ringing -> "Ringing…"
        is SocialBariCallState.Connecting -> "Connecting securely…"
        is SocialBariCallState.Active -> "Connected"
        is SocialBariCallState.Failed -> (state as SocialBariCallState.Failed).message
        else -> "Social-Bari call"
    }
    val isIncoming = state is SocialBariCallState.Incoming
    val isActive = state is SocialBariCallState.Active
    val isFailed = state is SocialBariCallState.Failed

    androidx.compose.ui.window.Dialog(
        onDismissRequest = { },
        properties = androidx.compose.ui.window.DialogProperties(
            usePlatformDefaultWidth = false,
            decorFitsSystemWindows = false
        )
    ) {
        val callView = androidx.compose.ui.platform.LocalView.current
        androidx.compose.material3.Surface(
            modifier = Modifier.fillMaxSize(),
            color = androidx.compose.ui.graphics.Color(0xFF071B43)
        ) {
            androidx.compose.runtime.SideEffect {
                val dialogWindow = (callView.parent as? androidx.compose.ui.window.DialogWindowProvider)?.window
                dialogWindow?.statusBarColor = android.graphics.Color.rgb(7, 27, 67)
                dialogWindow?.navigationBarColor = android.graphics.Color.rgb(7, 27, 67)
                if (android.os.Build.VERSION.SDK_INT >= 29) {
                    dialogWindow?.isNavigationBarContrastEnforced = false
                    dialogWindow?.isStatusBarContrastEnforced = false
                }
                dialogWindow?.decorView?.systemUiVisibility =
                    android.view.View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                    android.view.View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or
                    android.view.View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
                    android.view.View.SYSTEM_UI_FLAG_FULLSCREEN or
                    android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                    android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
            }
            Column(
                modifier = Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 24.dp),
                horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.SpaceBetween
            ) {
                Spacer(Modifier.height(1.dp))

                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(18.dp)
                ) {
                    if (video && (localTrack != null || remoteTrack != null)) {
                        remoteTrack?.let { track ->
                            AndroidView(
                                factory = { view ->
                                    SurfaceViewRenderer(view).apply {
                                        init(manager.eglContext ?: throw IllegalStateException("WebRTC renderer is not initialized"), null)
                                        setEnableHardwareScaler(true)
                                        track.addSink(this)
                                    }
                                },
                                update = { renderer -> track.addSink(renderer) },
                                modifier = Modifier.fillMaxWidth().height(280.dp)
                            )
                        }
                        localTrack?.let { track ->
                            AndroidView(
                                factory = { view ->
                                    SurfaceViewRenderer(view).apply {
                                        init(manager.eglContext, null)
                                        setMirror(true)
                                        setEnableHardwareScaler(true)
                                        track.addSink(this)
                                    }
                                },
                                update = { renderer -> track.addSink(renderer) },
                                modifier = Modifier.fillMaxWidth(0.38f).height(120.dp)
                            )
                        }
                    } else {
                        androidx.compose.material3.Surface(
                            modifier = Modifier.size(132.dp),
                            shape = androidx.compose.foundation.shape.CircleShape,
                            color = androidx.compose.ui.graphics.Color(0xFF174A91)
                        ) {
                            Box(contentAlignment = androidx.compose.ui.Alignment.Center) {
                                Text(
                                    displayName.trim().firstOrNull()?.uppercase() ?: "S",
                                    style = MaterialTheme.typography.displayLarge,
                                    color = androidx.compose.ui.graphics.Color.White
                                )
                            }
                        }
                    }
                    Text(
                        displayName,
                        style = MaterialTheme.typography.headlineMedium,
                        color = androidx.compose.ui.graphics.Color.White
                    )
                    Text(
                        status,
                        style = MaterialTheme.typography.bodyLarge,
                        color = if (isFailed) androidx.compose.ui.graphics.Color(0xFFFFB4AB)
                            else androidx.compose.ui.graphics.Color(0xFFB9C9E8)
                    )
                }

                if (isIncoming) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceEvenly,
                        verticalAlignment = androidx.compose.ui.Alignment.CenterVertically
                    ) {
                        Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                            IconButton(
                                onClick = { (state as? SocialBariCallState.Incoming)?.let { onReject(it.callId) } },
                                modifier = Modifier.size(68.dp).background(
                                    androidx.compose.ui.graphics.Color(0xFFB3261E),
                                    androidx.compose.foundation.shape.CircleShape
                                )
                            ) {
                                Icon(Icons.Rounded.CallEnd, contentDescription = "Decline call",
                                    tint = androidx.compose.ui.graphics.Color.White, modifier = Modifier.size(30.dp))
                            }
                            Text("Decline", color = androidx.compose.ui.graphics.Color.White,
                                modifier = Modifier.padding(top = 8.dp))
                        }
                        Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                            IconButton(
                                onClick = { (state as? SocialBariCallState.Incoming)?.let { onAccept(it.callId) } },
                                modifier = Modifier.size(68.dp).background(
                                    androidx.compose.ui.graphics.Color(0xFF1B9B62),
                                    androidx.compose.foundation.shape.CircleShape
                                )
                            ) {
                                Text("✓", color = androidx.compose.ui.graphics.Color.White, style = MaterialTheme.typography.headlineMedium)
                            }
                            Text("Accept", color = androidx.compose.ui.graphics.Color.White,
                                modifier = Modifier.padding(top = 8.dp))
                        }
                    }
                } else {
                    Column(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(20.dp)
                    ) {
                        if (isActive || state is SocialBariCallState.Connecting ||
                            state is SocialBariCallState.Outgoing || state is SocialBariCallState.Ringing) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceEvenly,
                                verticalAlignment = androidx.compose.ui.Alignment.CenterVertically
                            ) {
                                Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                                    IconButton(
                                        onClick = manager::toggleMicrophone,
                                        modifier = Modifier.size(58.dp).background(
                                            androidx.compose.ui.graphics.Color(0xFF24436F),
                                            androidx.compose.foundation.shape.CircleShape
                                        )
                                    ) {
                                        Icon(Icons.Rounded.Mic, contentDescription = if (microphoneEnabled) "Mute microphone" else "Unmute microphone",
                                            tint = if (microphoneEnabled) androidx.compose.ui.graphics.Color.White else androidx.compose.ui.graphics.Color(0xFFFFB4AB))
                                    }
                                    Text(if (microphoneEnabled) "Mute" else "Unmute", color = androidx.compose.ui.graphics.Color.White,
                                        style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 6.dp))
                                }
                                Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                                    IconButton(
                                        onClick = manager::toggleSpeaker,
                                        modifier = Modifier.size(58.dp).background(
                                            androidx.compose.ui.graphics.Color(0xFF24436F),
                                            androidx.compose.foundation.shape.CircleShape
                                        )
                                    ) {
                                        Text(if (speakerEnabled) "SPK" else "EAR", color = androidx.compose.ui.graphics.Color.White,
                                            style = MaterialTheme.typography.labelLarge)
                                    }
                                    Text(if (speakerEnabled) "Speaker" else "Earpiece", color = androidx.compose.ui.graphics.Color.White,
                                        style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 6.dp))
                                }
                                if (video) {
                                    Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                                        IconButton(
                                            onClick = manager::toggleCamera,
                                            modifier = Modifier.size(58.dp).background(
                                                androidx.compose.ui.graphics.Color(0xFF24436F),
                                                androidx.compose.foundation.shape.CircleShape
                                            )
                                        ) {
                                            Icon(Icons.Rounded.Videocam, contentDescription = if (cameraEnabled) "Turn camera off" else "Turn camera on",
                                                tint = if (cameraEnabled) androidx.compose.ui.graphics.Color.White else androidx.compose.ui.graphics.Color(0xFFFFB4AB))
                                        }
                                        Text(if (cameraEnabled) "Camera off" else "Camera on", color = androidx.compose.ui.graphics.Color.White,
                                            style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 6.dp))
                                    }
                                    Column(horizontalAlignment = androidx.compose.ui.Alignment.CenterHorizontally) {
                                        IconButton(
                                            onClick = manager::switchCamera,
                                            modifier = Modifier.size(58.dp).background(
                                                androidx.compose.ui.graphics.Color(0xFF24436F),
                                                androidx.compose.foundation.shape.CircleShape
                                            )
                                        ) {
                                            Text("↻", color = androidx.compose.ui.graphics.Color.White,
                                                style = MaterialTheme.typography.titleLarge)
                                        }
                                        Text("Flip", color = androidx.compose.ui.graphics.Color.White,
                                            style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 6.dp))
                                    }
                                }
                            }
                        }
                        IconButton(
                            onClick = { if (isFailed) onHangUp() else onHangUp() },
                            modifier = Modifier.size(72.dp).background(
                                androidx.compose.ui.graphics.Color(0xFFB3261E),
                                androidx.compose.foundation.shape.CircleShape
                            )
                        ) {
                            Icon(Icons.Rounded.CallEnd, contentDescription = "End call",
                                tint = androidx.compose.ui.graphics.Color.White, modifier = Modifier.size(34.dp))
                        }
                        Text(
                            if (isFailed) "Close" else "End call",
                            color = androidx.compose.ui.graphics.Color.White
                        )
                    }
                }
            }
        }
    }
}
