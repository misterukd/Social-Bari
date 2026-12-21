from pathlib import Path
import sys

root = Path(sys.argv[1])
app = root / "app"
java = app / "src/main/java/com/example"
gradle = app / "build.gradle.kts"
manifest = app / "src/main/AndroidManifest.xml"
screen = java / "ui/messenger/MessengerScreens.kt"

g = gradle.read_text()
dep = '  implementation("io.github.webrtc-sdk:android:150.7871.10")'
if dep not in g:
    anchor = "  implementation(libs.firebase.messaging)"
    if anchor not in g:
        raise SystemExit("Firebase Messaging dependency anchor missing")
    g = g.replace(anchor, anchor + "\n" + dep, 1)
gradle.write_text(g)

m = manifest.read_text()
camera = '    <uses-permission android:name="android.permission.CAMERA" />'
if camera not in m:
    anchor = '    <uses-permission android:name="android.permission.RECORD_AUDIO" />'
    if anchor not in m:
        raise SystemExit("RECORD_AUDIO permission anchor missing")
    m = m.replace(anchor, anchor + "\n" + camera, 1)
manifest.write_text(m)

controller_src = Path("build_assets/SocialBariWebRtcCallManager.kt")
controller_dst = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
controller_dst.parent.mkdir(parents=True, exist_ok=True)
controller_dst.write_text(controller_src.read_text())

s = screen.read_text(encoding="utf-8-sig")
# Earlier build steps can rewrite the complete Messenger file as escaped text.
# Repair the whole file only when it has no real line breaks; otherwise repair
# escaped separators in the package/import header without touching Kotlin strings.
if "\n" not in s and chr(92) + "n" in s:
    s = s.replace(chr(92) + "n", chr(10))
else:
    package_pos = s.find("package ")
    if package_pos < 0:
        raise SystemExit("Messenger package declaration not found")
    # Normalize escaped line breaks in the file annotation prefix. Re-find
    # the package after normalization because replacing \n changes offsets.
    prefix = s[:package_pos].replace(chr(92) + "n", chr(10))
    suffix = s[package_pos:]
    s = prefix + suffix
    package_pos = s.find("package ")
    if package_pos < 0:
        raise SystemExit("Messenger package declaration lost during header normalization")
    first_decl = s.find("@Composable", package_pos)
    if first_decl < 0:
        first_decl = s.find("fun ", package_pos)
    if first_decl < 0:
        raise SystemExit("Messenger declarations not found")
    header = s[package_pos:first_decl].replace(chr(92) + "n", chr(10))
    s = s[:package_pos] + header + s[first_decl:]

def add_import(line):
    global s
    if line not in s:
        package_end = s.find("\n", s.find("package "))
        s = s[:package_end + 1] + "\n" + line + s[package_end + 1:]

for imp in [
    "import android.Manifest",
    "import android.content.pm.PackageManager",
    "import androidx.compose.material.icons.rounded.Call",
    "import androidx.core.content.ContextCompat",
    "import com.google.firebase.firestore.FirebaseFirestore",
]:
    add_import(imp)

thread_anchor = """    val context = LocalContext.current
    val activeConv by viewModel.activeConversation.collectAsStateWithLifecycle()"""
thread_replacement = """    val context = LocalContext.current
    val callManager = remember(conversationId, currentProfile.userId) {
        SocialBariWebRtcCallManager(
            context, FirebaseFirestore.getInstance(), conversationId, currentProfile.userId
        )
    }
    val callState by callManager.state.collectAsStateWithLifecycle()
    val activeConv by viewModel.activeConversation.collectAsStateWithLifecycle()"""
if thread_anchor not in s:
    raise SystemExit("ChatThread context anchor missing")
s = s.replace(thread_anchor, thread_replacement, 1)

effect_anchor = """    LaunchedEffect(conversationId) {
        viewModel.openThread(conversationId)
    }
    DisposableEffect(conversationId) {"""
effect_replacement = """    LaunchedEffect(conversationId) {
        viewModel.openThread(conversationId)
    }
    DisposableEffect(callManager) {
        callManager.listenForIncomingCalls()
        onDispose { callManager.close() }
    }
    DisposableEffect(conversationId) {"""
if effect_anchor not in s:
    raise SystemExit("ChatThread lifecycle anchor missing")
s = s.replace(effect_anchor, effect_replacement, 1)

permission_anchor = """    var showGroupInfoDialog by remember { mutableStateOf(false) }

    var isRecording by remember { mutableStateOf(false) }"""
permission_replacement = """    var showGroupInfoDialog by remember { mutableStateOf(false) }
    var pendingOutgoingCall by remember { mutableStateOf<Pair<String, Boolean>?>(null) }
    var pendingIncomingCallId by remember { mutableStateOf<String?>(null) }

    val callPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { results ->
        val pending = pendingOutgoingCall
        val incomingId = pendingIncomingCallId
        val needsVideo = pending?.second ?: ((callState as? SocialBariCallState.Incoming)?.video == true)
        val audioGranted = results[Manifest.permission.RECORD_AUDIO] == true ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        val cameraGranted = !needsVideo || results[Manifest.permission.CAMERA] == true ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        if (audioGranted && cameraGranted) {
            if (incomingId != null) callManager.acceptIncoming(incomingId)
            else pending?.let { callManager.startOutgoing(it.first, it.second) }
        } else {
            android.widget.Toast.makeText(context, "Microphone/camera permission is required for calls.", android.widget.Toast.LENGTH_LONG).show()
        }
        pendingOutgoingCall = null
        pendingIncomingCallId = null
    }

    fun requestCall(video: Boolean, peer: String) {
        val required = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (video) required.add(Manifest.permission.CAMERA)
        val missing = required.filter {
            ContextCompat.checkSelfPermission(context, it) != PackageManager.PERMISSION_GRANTED
        }
        if (missing.isEmpty()) callManager.startOutgoing(peer, video)
        else {
            pendingOutgoingCall = peer to video
            callPermissionLauncher.launch(missing.toTypedArray())
        }
    }

    fun acceptCall(id: String, video: Boolean) {
        val required = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (video) required.add(Manifest.permission.CAMERA)
        val missing = required.filter {
            ContextCompat.checkSelfPermission(context, it) != PackageManager.PERMISSION_GRANTED
        }
        if (missing.isEmpty()) callManager.acceptIncoming(id)
        else {
            pendingIncomingCallId = id
            callPermissionLauncher.launch(missing.toTypedArray())
        }
    }

    var isRecording by remember { mutableStateOf(false) }"""
if permission_anchor not in s:
    raise SystemExit("ChatThread call permission insertion anchor missing")
s = s.replace(permission_anchor, permission_replacement, 1)

actions_anchor = """                actions = {
                    if (conv?.type == "GROUP") {
                        IconButton(onClick = { showGroupInfoDialog = true }) {"""
actions_replacement = """                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {
                        IconButton(onClick = { requestCall(false, peerId) }) {
                            Icon(Icons.Rounded.Call, contentDescription = "Audio call")
                        }
                        IconButton(onClick = { requestCall(true, peerId) }) {
                            Icon(Icons.Rounded.Videocam, contentDescription = "Video call")
                        }
                    }
                    if (conv?.type == "GROUP") {
                        IconButton(onClick = { showGroupInfoDialog = true }) {"""
if actions_anchor not in s:
    raise SystemExit("ChatThread top-bar action anchor missing")
s = s.replace(actions_anchor, actions_replacement, 1)

function_end = s.find("@Composable\nprivate fun VoiceBubblePlayer")
if function_end < 0:
    raise SystemExit("VoiceBubblePlayer boundary missing")
prefix = s[:function_end]
last_close = prefix.rfind("\n}\n")
if last_close < 0:
    raise SystemExit("ChatThread closing brace missing")
call_ui = """
    SocialBariWebRtcCallDialog(
        manager = callManager,
        otherPartyName = peer?.fullName ?: "Social-Bari user",
        onAccept = { id ->
            val incoming = callState as? SocialBariCallState.Incoming
            acceptCall(id, incoming?.video == true)
        },
        onReject = callManager::rejectIncoming,
        onHangUp = callManager::endCall
    )
"""
s = s[:last_close] + "\n" + call_ui + s[last_close:]
screen.write_text(s)

fixed = screen.read_text()
fixed = fixed.lstrip("\ufeff")
screen.write_text(fixed)
import re
# Kotlin permits comments/blank lines before the package declaration.
# Validate the declaration itself, not that it must be physical line 1.
# The regex uses real whitespace tokens (single backslashes in a raw string).
if not re.search(r"(?m)^\s*package\s+com\.example\.ui\.messenger\s*$", fixed):
    preview = repr(fixed[:240])
    raise SystemExit("Messenger package declaration missing or malformed after header normalization: " + preview)
if "fun MessengerInboxScreen(" not in fixed or "fun ChatThreadScreen(" not in fixed:
    raise SystemExit("Messenger screen declarations missing after newline repair")

print("Native WebRTC call integration complete; Messenger Kotlin header verified.")


# Harden caller cancellation, stale-answer rejection, and resolve the caller's
# authoritative Social-Bari profile (name + avatar) for the incoming call UI.
controller = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
c = controller.read_text()
if "callerAvatarUrl: String? = null" not in c:
    c = c.replace(
        'data class Incoming(val callId: String, val callerName: String, val video: Boolean) : SocialBariCallState',
        'data class Incoming(val callId: String, val callerName: String, val video: Boolean, val callerAvatarUrl: String? = null) : SocialBariCallState',
        1
    )
# Profile lookup is authoritative; FCM/call-document labels are only fallbacks.
if "private fun resolveIncomingCallerProfile" not in c:
    anchor = "    fun listenForIncomingCalls() {"
    helper = '''    private fun resolveIncomingCallerProfile(id: String, callerId: String, fallbackName: String, video: Boolean) {
        db.collection("users").document(callerId).get()
            .addOnSuccessListener { profile ->
                val name = profile.getString("fullName")
                    ?: profile.getString("displayName")
                    ?: fallbackName.takeIf { it.isNotBlank() && it != "Social-Bari user" }
                    ?: "Unknown caller"
                val avatar = profile.getString("photoUrl")
                    ?: profile.getString("avatarUrl")
                    ?: profile.getString("profilePhotoUrl")
                val current = _state.value as? SocialBariCallState.Incoming
                if (current?.callId == id) {
                    _state.value = current.copy(callerName = name, callerAvatarUrl = avatar)
                }
            }
            .addOnFailureListener { Log.w(TAG, "Could not resolve caller profile", it) }
    }

'''
    if anchor not in c: raise SystemExit("incoming listener anchor missing")
    c = c.replace(anchor, helper + anchor, 1)
# Replace the fallback placeholder and start profile resolution after Incoming state is set.
c = c.replace('invite.getString("callerName") ?: "Social-Bari user",','invite.getString("callerName") ?: "Unknown caller",',1)
old = '''                    _state.value = SocialBariCallState.Incoming(
                        incomingId,
                        invite.getString("callerName") ?: "Unknown caller",
                        isVideoCall
                    )
                    startIncomingRingtone()'''
new = '''                    val callerFallback = invite.getString("callerName") ?: "Unknown caller"
                    _state.value = SocialBariCallState.Incoming(incomingId, callerFallback, isVideoCall)
                    resolveIncomingCallerProfile(incomingId, remoteUid.orEmpty(), callerFallback, isVideoCall)
                    startIncomingRingtone()'''
if old in c: c = c.replace(old,new,1)
# openIncomingCall uses call document callerId and same profile lookup.
old = '''                _state.value = SocialBariCallState.Incoming(id, callerName, video)
                startIncomingRingtone()'''
new = '''                _state.value = SocialBariCallState.Incoming(id, callerName.ifBlank { "Unknown caller" }, video)
                resolveIncomingCallerProfile(id, caller, callerName, video)
                startIncomingRingtone()'''
if old in c: c = c.replace(old,new,1)
# Caller cancellation is distinct from an answered call ending.
old = '''        val id = callId
        if (id != null) {
            db.collection("calls").document(id).update(
                mapOf("status" to "ENDED", "updatedAt" to FieldValue.serverTimestamp())
            )
        }'''
new = '''        val id = callId
        if (id != null) {
            val current = _state.value
            val terminalStatus = if (current is SocialBariCallState.Outgoing || current is SocialBariCallState.Ringing) "CANCELLED" else "ENDED"
            db.collection("calls").document(id).update(
                mapOf("status" to terminalStatus, "updatedAt" to FieldValue.serverTimestamp())
            )
        }'''
if old in c: c = c.replace(old,new,1)
# Cancellation must dismiss the notification even when call UI was opened from FCM.
c = c.replace('liveStatus in listOf("REJECTED", "ENDED")','liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")',1)
# Do not answer a call whose caller already cancelled.
old = '''                val offer = doc.getString("offerSdp").orEmpty()
                if (!doc.exists() || caller.isBlank() || offer.isBlank() ||
                    doc.getString("calleeId") != uid || doc.getString("conversationId") != conversationId
                ) {'''
new = '''                val offer = doc.getString("offerSdp").orEmpty()
                val liveStatus = doc.getString("status").orEmpty()
                if (!doc.exists() || caller.isBlank() || offer.isBlank() ||
                    doc.getString("calleeId") != uid || doc.getString("conversationId") != conversationId ||
                    liveStatus !in listOf("CALLING", "RINGING")
                ) {'''
if old in c: c = c.replace(old,new,1)
# Include the caller avatar in FCM payload so the full-screen call activity can show it.
c = c.replace('.put("callerName", caller.displayName ?: "Social-Bari user")',
              '.put("callerName", caller.displayName ?: "Unknown caller")\n                        .put("callerAvatarUrl", caller.photoUrl?.toString() ?: "")',1)
# Add avatar rendering in the incoming call UI using Coil, with initials as fallback.
if "import coil.compose.AsyncImage" not in c:
    c = c.replace("import androidx.compose.material3.TextButton\n", "import androidx.compose.material3.TextButton\nimport coil.compose.AsyncImage\n",1)
old = '''                    } else {
                        androidx.compose.material3.Surface(
                            modifier = Modifier.size(132.dp),'''
new = '''                    } else {
                        val callerAvatar = (state as? SocialBariCallState.Incoming)?.callerAvatarUrl
                        if (!callerAvatar.isNullOrBlank()) {
                            AsyncImage(
                                model = callerAvatar,
                                contentDescription = displayName,
                                modifier = Modifier.size(132.dp).clip(androidx.compose.foundation.shape.CircleShape)
                            )
                        } else androidx.compose.material3.Surface(
                            modifier = Modifier.size(132.dp),'''
if old in c: c = c.replace(old,new,1)
if "clip(androidx.compose.foundation.shape.CircleShape)" not in c:
    raise SystemExit("Incoming caller avatar UI insertion failed")
controller.write_text(c)
print("Incoming call cancellation, stale answer guard, and caller profile/avatar resolution applied.")

# Keep the pre-answer listener alive when the callee accepts. ACCEPTED is a
# successful transition, not a terminal state; the call-document listener takes
# over after acceptIncoming writes the SDP answer.
old = '''                        if (liveDoc == null || !liveDoc.exists() ||
                            liveStatus !in listOf("CALLING", "RINGING")
                        ) {'''
new = '''                        if (liveDoc == null || !liveDoc.exists() ||
                            liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")
                        ) {'''
if old in c:
    c = c.replace(old, new, 1)
else:
    print("Pre-answer listener pattern already updated or not found")
# ACCEPTED must not dismiss the incoming UI before the answer is negotiated.
c = c.replace(
    'liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")',
    'liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")', 1
)
# Caller-side state listener must also treat caller cancellation as terminal.
c = c.replace('"REJECTED", "ENDED" -> {', '"REJECTED", "ENDED", "CANCELLED" -> {', 1)
controller.write_text(c)

# ACCEPTED is not terminal for the recipient: keep the call alive while
# WebRTC negotiates, and let listenForCallDocument handle subsequent states.
c = c.replace(
    'liveStatus in listOf("ACCEPTED", "REJECTED", "ENDED", "CANCELLED")',
    'liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")', 1
)
controller.write_text(c)

# Ensure the caller photo modifier has its Compose extension import.
controller = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
c = controller.read_text()
if "import androidx.compose.ui.draw.clip" not in c:
    c = c.replace("import androidx.compose.ui.Modifier\n", "import androidx.compose.ui.Modifier\nimport androidx.compose.ui.draw.clip\n", 1)
controller.write_text(c)


# Persist missed incoming calls and show an Android missed-call alert.
controller = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
c = controller.read_text()
for imp in [
    "import android.app.NotificationChannel",
    "import android.app.PendingIntent",
    "import android.content.Intent",
    "import androidx.core.app.NotificationCompat",
    "import androidx.compose.ui.draw.clip",
    "import com.example.MainActivity",
    "import com.example.R"
]:
    if imp not in c:
        package_line = "package com.example.ui.messenger"
        package_end = c.find("\n", c.find(package_line))
        if package_end < 0:
            raise SystemExit("Call manager package header missing")
        c = c[:package_end + 1] + imp + "\n" + c[package_end + 1:]
if "private fun recordMissedIncomingCall" not in c:
    anchor = "    fun listenForIncomingCalls() {"
    helper = '''    private fun recordMissedIncomingCall(id: String, callerId: String, callerName: String, callerAvatarUrl: String?, video: Boolean) {
        val history = mapOf(
            "callId" to id,
            "callerId" to callerId,
            "callerName" to callerName.take(80),
            "callerAvatarUrl" to (callerAvatarUrl ?: "").take(500),
            "callType" to if (video) "VIDEO" else "AUDIO",
            "direction" to "INCOMING",
            "status" to "MISSED",
            "createdAt" to FieldValue.serverTimestamp()
        )
        db.collection("users").document(uid).collection("callHistory").document(id)
            .set(history)
            .addOnFailureListener { Log.w(TAG, "Could not save missed-call history", it) }
        runCatching {
            val manager = appContext.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            val channelId = "socialbari_missed_calls_v1"
            if (android.os.Build.VERSION.SDK_INT >= 26) {
                manager.createNotificationChannel(NotificationChannel(
                    channelId, "Missed calls", NotificationManager.IMPORTANCE_HIGH
                ))
            }
            val openApp = PendingIntent.getActivity(
                appContext, id.hashCode(), Intent(appContext, MainActivity::class.java),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            manager.notify(id.hashCode(), NotificationCompat.Builder(appContext, channelId)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle("Missed call")
                .setContentText("Missed call from " + callerName.take(80))
                .setCategory(NotificationCompat.CATEGORY_MISSED_CALL)
                .setAutoCancel(true)
                .setContentIntent(openApp)
                .build())
        }.onFailure { Log.w(TAG, "Could not display missed-call notification", it) }
    }

'''
    if anchor not in c: raise SystemExit("incoming listener insertion point missing")
    c = c.replace(anchor, helper + anchor, 1)
# In both listeners, record only caller cancellation, never callee rejection or a completed call.
old = '''                        if (liveDoc == null || !liveDoc.exists() ||
                            liveStatus !in listOf("CALLING", "RINGING")
                        ) {
                            stopRingbackTone()'''
new = '''                        if (liveStatus == "CANCELLED") {
                            val incoming = _state.value as? SocialBariCallState.Incoming
                            if (incoming?.callId == incomingId) {
                                recordMissedIncomingCall(incomingId, remoteUid.orEmpty(), incoming.callerName, incoming.callerAvatarUrl, incoming.video)
                            }
                        }
                        if (liveDoc == null || !liveDoc.exists() ||
                            liveStatus !in listOf("CALLING", "RINGING")
                        ) {
                            stopRingbackTone()'''
if old in c: c = c.replace(old,new,1)
old = '''                    if (liveDoc == null || !liveDoc.exists() || liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")) {
                        stopRingbackTone()'''
new = '''                    if (liveStatus == "CANCELLED") {
                        val incoming = _state.value as? SocialBariCallState.Incoming
                        if (incoming?.callId == id) {
                            recordMissedIncomingCall(id, caller, incoming.callerName, incoming.callerAvatarUrl, incoming.video)
                        }
                    }
                    if (liveDoc == null || !liveDoc.exists() || liveStatus in listOf("REJECTED", "ENDED", "CANCELLED")) {
                        stopRingbackTone()'''
if old in c: c = c.replace(old,new,1)
controller.write_text(c)

rules = root / "firestore.rules"
r = rules.read_text()
if "match /callHistory/{callId}" not in r:
    anchor = "      match /private/{docId} {"
    block = '''      match /callHistory/{callId} {
        allow get, list: if isSignedIn() && request.auth.uid == userId;
        allow create: if isSignedIn() && request.auth.uid == userId &&
          isValidId(callId) &&
          incoming().keys().hasOnly(['callId', 'callerId', 'callerName', 'callerAvatarUrl', 'callType', 'direction', 'status', 'createdAt']) &&
          incoming().callId == callId &&
          incoming().callerId is string && isValidId(incoming().callerId) &&
          incoming().callerName is string && incoming().callerName.size() <= 80 &&
          incoming().callerAvatarUrl is string && incoming().callerAvatarUrl.size() <= 500 &&
          incoming().callType in ['AUDIO', 'VIDEO'] &&
          incoming().direction == 'INCOMING' && incoming().status == 'MISSED' &&
          isValidTimestamp(incoming().createdAt);
        allow update, delete: if false;
      }

'''
    if anchor not in r: raise SystemExit("users private rules anchor missing")
    r = r.replace(anchor, block + anchor, 1)
old = "incoming().status in ['RINGING', 'ACCEPTED', 'REJECTED', 'ENDED']"
new = "incoming().status in ['RINGING', 'ACCEPTED', 'REJECTED', 'ENDED', 'CANCELLED']"
if old in r: r = r.replace(old,new,1)
old = '''                         (request.auth.uid in [existing().callerId, existing().calleeId] &&
                          incoming().status == 'ENDED')'''
new = '''                         (request.auth.uid in [existing().callerId, existing().calleeId] &&
                          incoming().status == 'ENDED') ||
                         (request.auth.uid == existing().callerId &&
                          incoming().status == 'CANCELLED' &&
                          existing().status in ['CALLING', 'RINGING'])'''
if old in r: r = r.replace(old,new,1)
rules.write_text(r)
if "match /callHistory/{callId}" not in rules.read_text() or "incoming().status == 'CANCELLED'" not in rules.read_text():
    raise SystemExit("Missed-call Firestore security rules patch failed")
print("Missed-call history persistence, alert, and caller-only CANCELLED status rules applied.")
