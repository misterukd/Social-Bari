package com.example.ui.messenger

import android.app.Activity
import android.net.Uri
import android.widget.Toast
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import com.google.firebase.firestore.SetOptions
import com.google.firebase.firestore.FieldValue
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.jitsi.meet.sdk.JitsiMeetActivity
import org.jitsi.meet.sdk.JitsiMeetConferenceOptions
import java.net.URL
import java.util.UUID

data class SocialBariIncomingCall(
    val id: String,
    val callerId: String,
    val callerName: String,
    val roomName: String,
    val callType: String
) {
    val isVideo: Boolean get() = callType == "VIDEO"
}

/**
 * In-chat 1:1 call invitations. Jitsi handles encrypted real-time audio/video;
 * Firestore stores only the private invitation and its state, never media.
 */
class SocialBariCallController(
    private val activity: Activity,
    private val db: FirebaseFirestore,
    private val conversationId: String,
    private val currentUid: String,
    private val currentName: String
) {
    private val calls = db.collection("conversations")
        .document(conversationId)
        .collection("calls")

    private val _incomingCall = MutableStateFlow<SocialBariIncomingCall?>(null)
    val incomingCall: StateFlow<SocialBariIncomingCall?> = _incomingCall.asStateFlow()

    private var registration: ListenerRegistration? = null

    fun startListening() {
        if (registration != null) return
        registration = calls
            .whereEqualTo("calleeId", currentUid)
            .whereEqualTo("status", "RINGING")
            .addSnapshotListener { snapshot, error ->
                if (error != null) {
                    Toast.makeText(activity, "Call invitation could not be loaded", Toast.LENGTH_SHORT).show()
                    return@addSnapshotListener
                }
                val doc = snapshot?.documents?.firstOrNull()
                _incomingCall.value = doc?.let {
                    SocialBariIncomingCall(
                        id = it.id,
                        callerId = it.getString("callerId").orEmpty(),
                        callerName = it.getString("callerName") ?: "Social-Bari user",
                        roomName = it.getString("roomName").orEmpty(),
                        callType = it.getString("callType") ?: "AUDIO"
                    )
                }
            }
    }

    fun startCall(peerId: String, peerName: String, video: Boolean) {
        if (peerId.isBlank() || peerId == currentUid) return
        val ref = calls.document()
        val room = "socialbari-" + UUID.randomUUID().toString().replace("-", "")
        val type = if (video) "VIDEO" else "AUDIO"
        val payload = hashMapOf<String, Any>(
            "callerId" to currentUid,
            "callerName" to currentName.take(80),
            "calleeId" to peerId,
            "calleeName" to peerName.take(80),
            "roomName" to room,
            "callType" to type,
            "status" to "RINGING",
            "createdAt" to FieldValue.serverTimestamp(),
            "updatedAt" to FieldValue.serverTimestamp()
        )
        ref.set(payload)
            .addOnSuccessListener { joinRoom(room, video) }
            .addOnFailureListener {
                Toast.makeText(activity, it.localizedMessage ?: "Could not start call", Toast.LENGTH_LONG).show()
            }
    }

    fun accept(call: SocialBariIncomingCall) {
        calls.document(call.id).update(
            mapOf("status" to "ACCEPTED", "updatedAt" to FieldValue.serverTimestamp())
        ).addOnSuccessListener {
            _incomingCall.value = null
            joinRoom(call.roomName, call.isVideo)
        }.addOnFailureListener {
            Toast.makeText(activity, it.localizedMessage ?: "Could not accept call", Toast.LENGTH_LONG).show()
        }
    }

    fun decline(call: SocialBariIncomingCall) {
        calls.document(call.id).update(
            mapOf("status" to "REJECTED", "updatedAt" to FieldValue.serverTimestamp())
        ).addOnSuccessListener { _incomingCall.value = null }
            .addOnFailureListener {
                Toast.makeText(activity, it.localizedMessage ?: "Could not decline call", Toast.LENGTH_LONG).show()
            }
    }

    private fun joinRoom(room: String, video: Boolean) {
        if (room.isBlank()) return
        try {
            val options = JitsiMeetConferenceOptions.Builder()
                .setServerURL(URL("https://meet.jit.si"))
                .setRoom(room)
                .setSubject("Social-Bari call")
                .setAudioOnly(!video)
                .setAudioMuted(false)
                .setVideoMuted(!video)
                .setWelcomePageEnabled(false)
                .setFeatureFlag("welcomepage.enabled", false)
                .setFeatureFlag("prejoinpage.enabled", false)
                .setFeatureFlag("invite.enabled", false)
                .build()
            JitsiMeetActivity.launch(activity, options)
        } catch (error: Exception) {
            Toast.makeText(activity, error.localizedMessage ?: "Could not open call", Toast.LENGTH_LONG).show()
        }
    }

    fun close() {
        registration?.remove()
        registration = null
    }
}
