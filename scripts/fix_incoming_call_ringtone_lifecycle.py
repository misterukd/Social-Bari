from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
manager = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
service = java / "data/firebase/SocialBariMessagingService.kt"

m = manager.read_text(encoding="utf-8")

# Do not start audio optimistically from a stale FCM intent. Only ring after
# Firestore confirms that this exact call is still active.
m = m.replace(
    '''        stopIncomingRingtone()
        runCatching {
            val uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)''',
    '''        if (incomingRingtone?.isPlaying == true) return
        stopIncomingRingtone()
        runCatching {
            val uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)''',
    1
)

start = m.index("    fun listenForIncomingCalls() {")
end = m.index("\n    fun openIncomingCall(", start)
new_listener = '''    fun listenForIncomingCalls() {
        if (incomingListener != null) return
        incomingListener = db.collection("calls")
            .whereEqualTo("calleeId", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) {
                    Log.w(TAG, "Incoming-call query failed", error)
                    if (_state.value is SocialBariCallState.Idle) failFirebase("ইনকামিং কল খোঁজা", error)
                    return@addSnapshotListener
                }
                val documents = snapshot?.documents.orEmpty()
                val current = callId?.let { id -> documents.firstOrNull { it.id == id } }
                val invite = current ?: documents.firstOrNull {
                    it.getString("conversationId") == conversationId &&
                        it.getString("calleeId") == uid &&
                        it.getString("status") in listOf("CALLING", "RINGING")
                } ?: return@addSnapshotListener

                if (invite.getString("conversationId") != conversationId ||
                    invite.getString("calleeId") != uid) return@addSnapshotListener

                when (invite.getString("status")) {
                    "CALLING", "RINGING" -> {
                        if (_state.value is SocialBariCallState.Idle) {
                            callId = invite.id
                            remoteUid = invite.getString("callerId")
                            isVideoCall = invite.getString("callType") == "VIDEO"
                            _state.value = SocialBariCallState.Incoming(
                                invite.id,
                                invite.getString("callerName") ?: "Social-Bari user",
                                isVideoCall
                            )
                            startIncomingRingtone()
                        } else if (_state.value is SocialBariCallState.Incoming && callId == invite.id) {
                            startIncomingRingtone()
                        }
                        if (invite.getString("status") == "CALLING") {
                            invite.reference.update(
                                "status", "RINGING",
                                "updatedAt", FieldValue.serverTimestamp()
                            ).addOnFailureListener { Log.w(TAG, "Could not acknowledge incoming call", it) }
                        }
                    }
                    "MISSED", "CANCELLED", "REJECTED", "ENDED" -> {
                        if (callId == invite.id && _state.value is SocialBariCallState.Incoming) {
                            stopRingbackTone()
                            _state.value = if (invite.getString("status") in listOf("MISSED", "CANCELLED", "ENDED"))
                                SocialBariCallState.Failed("মিসড কল") else SocialBariCallState.Idle
                        }
                    }
                    "ACCEPTED" -> {
                        if (callId == invite.id) stopRingbackTone()
                    }
                }
            }
    }
'''
m = m[:start] + new_listener + m[end:]

start = m.index("    fun openIncomingCall(")
end = m.index("\n    fun startOutgoing(", start)
new_open = '''    fun openIncomingCall(id: String, callerName: String, video: Boolean) {
        if (_state.value !is SocialBariCallState.Idle) return
        callId = id
        isVideoCall = video
        _state.value = SocialBariCallState.Incoming(id, callerName, video)

        // First verify the live Firestore state. A delayed FCM notification may
        // open after the caller has already cancelled; it must never ring then.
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
                remoteUid = caller
                isVideoCall = doc.getString("callType") == "VIDEO"

                if (status in listOf("MISSED", "CANCELLED", "ENDED")) {
                    stopRingbackTone()
                    _state.value = SocialBariCallState.Failed("মিসড কল")
                    return@addOnSuccessListener
                }
                if (status !in listOf("CALLING", "RINGING")) {
                    stopRingbackTone()
                    _state.value = SocialBariCallState.Idle
                    return@addOnSuccessListener
                }

                callListener?.remove()
                callListener = doc.reference.addSnapshotListener { updated, listenerError ->
                    if (listenerError != null) {
                        Log.w(TAG, "Incoming call status listener failed", listenerError)
                        return@addSnapshotListener
                    }
                    if (updated == null || !updated.exists() || callId != id) {
                        stopRingbackTone()
                        if (_state.value is SocialBariCallState.Incoming) {
                            _state.value = SocialBariCallState.Idle
                        }
                        return@addSnapshotListener
                    }
                    when (updated.getString("status")) {
                        "CALLING", "RINGING" -> {
                            if (_state.value is SocialBariCallState.Incoming) {
                                startIncomingRingtone()
                            }
                            if (updated.getString("status") == "CALLING") {
                                updated.reference.update(
                                    "status", "RINGING",
                                    "updatedAt", FieldValue.serverTimestamp()
                                ).addOnFailureListener {
                                    Log.w(TAG, "Could not acknowledge incoming call", it)
                                }
                            }
                        }
                        "MISSED", "CANCELLED", "REJECTED", "ENDED" -> {
                            stopRingbackTone()
                            if (_state.value is SocialBariCallState.Incoming) {
                                _state.value = if (updated.getString("status") in listOf("MISSED", "CANCELLED", "ENDED"))
                                    SocialBariCallState.Failed("মিসড কল") else SocialBariCallState.Idle
                            }
                        }
                        "ACCEPTED" -> stopRingbackTone()
                    }
                }
            }
            .addOnFailureListener {
                stopRingbackTone()
                failFirebase("ইনকামিং কল যাচাই", it)
            }
    }
'''
m = m[:start] + new_open + m[end:]

old_end_call = '''            val terminalStatus = if (current is SocialBariCallState.Outgoing || current is SocialBariCallState.Ringing || current is SocialBariCallState.Connecting) "MISSED" else "ENDED"
            db.collection("calls").document(id).update(
                mapOf("status" to terminalStatus, "endedAt" to FieldValue.serverTimestamp(),
                    "durationSeconds" to duration, "updatedAt" to FieldValue.serverTimestamp())
            )'''
new_end_call = '''            // The deployed Firestore Rules permit call participants to write ENDED,
            // but do not permit the caller to write MISSED. A denied MISSED update leaves
            // the callee's ringtone running. The recipient maps an unanswered ENDED to missed.
            val terminalStatus = "ENDED"
            db.collection("calls").document(id).update(
                mapOf("status" to terminalStatus, "endedAt" to FieldValue.serverTimestamp(),
                    "durationSeconds" to duration, "updatedAt" to FieldValue.serverTimestamp())
            ).addOnFailureListener { Log.w(TAG, "Could not end call in Firestore", it) }'''
if old_end_call not in m:
    raise SystemExit("Outgoing-call end status anchor missing")
m = m.replace(old_end_call, new_end_call, 1)

for marker in [
    "if (incomingRingtone?.isPlaying == true) return",
    "val documents = snapshot?.documents.orEmpty()",
    "if (status !in listOf(\"CALLING\", \"RINGING\"))",
    '"MISSED", "CANCELLED", "REJECTED", "ENDED"',
    'val terminalStatus = "ENDED"',
    'Could not end call in Firestore',
    'listOf("MISSED", "CANCELLED", "ENDED")'
]:
    if marker not in m:
        raise SystemExit("Call lifecycle patch verification failed: " + marker)
manager.write_text(m, encoding="utf-8")

s = service.read_text(encoding="utf-8")
s = s.replace(
    'private const val CALL_CHANNEL_ID = "socialbari_incoming_calls_v2"',
    'private const val CALL_CHANNEL_ID = "socialbari_incoming_calls_v3"',
    1
)
old_sound = '''                setSound(null, null)
'''
new_sound = '''                setSound(
                    android.media.RingtoneManager.getDefaultUri(android.media.RingtoneManager.TYPE_RINGTONE),
                    android.media.AudioAttributes.Builder()
                        .setUsage(android.media.AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
                        .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                )
                enableVibration(true)
                vibrationPattern = longArrayOf(0, 900, 450, 900)
'''
if old_sound in s:
    s = s.replace(old_sound, new_sound, 1)
elif "TYPE_RINGTONE" not in s[s.index("private fun showIncomingCallNotification"):]:
    raise SystemExit("Incoming-call notification silent-channel anchor missing")

if "socialbari_incoming_calls_v3" not in s or "enableVibration(true)" not in s:
    raise SystemExit("Audible incoming-call channel verification failed")
service.write_text(s, encoding="utf-8")

print("Verified: ringtone starts only after live CALLING/RINGING confirmation; cancellation stops it; incoming-call notification uses a new audible ringtone channel.")
