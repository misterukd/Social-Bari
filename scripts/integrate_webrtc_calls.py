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
    # the package after normalization because replacing \\n changes offsets.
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
