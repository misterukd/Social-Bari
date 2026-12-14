from pathlib import Path
import sys

root = Path(sys.argv[1])
app = root / "app"
java = app / "src/main/java/com/example"
settings = root / "settings.gradle.kts"
gradle = app / "build.gradle.kts"
manifest = app / "src/main/AndroidManifest.xml"

# Jitsi's official Android SDK repository, pinned SDK version, and runtime permissions.
s = settings.read_text()
marker = "dependencyResolutionManagement {"
idx = s.find(marker)
if idx < 0:
    raise SystemExit("dependencyResolutionManagement block missing")
repo = '    maven { url = uri("https://github.com/jitsi/jitsi-maven-repository/raw/master/releases") }'
if repo not in s:
    central = s.find("    mavenCentral()", idx)
    if central < 0:
        raise SystemExit("dependencyResolutionManagement mavenCentral anchor missing")
    eol = s.find("\n", central)
    s = s[:eol + 1] + repo + "\n" + s[eol + 1:]
settings.write_text(s)

g = gradle.read_text()
dependency = '  implementation("org.jitsi.react:jitsi-meet-sdk:13.1.1")'
if dependency not in g:
    anchor = "  implementation(libs.firebase.messaging)"
    if anchor not in g:
        raise SystemExit("Firebase Messaging dependency anchor missing")
    g = g.replace(anchor, anchor + "\n" + dependency, 1)
gradle.write_text(g)

m = manifest.read_text()
camera = '    <uses-permission android:name="android.permission.CAMERA" />'
if camera not in m:
    anchor = '    <uses-permission android:name="android.permission.RECORD_AUDIO" />'
    if anchor not in m:
        raise SystemExit("RECORD_AUDIO manifest permission missing")
    m = m.replace(anchor, anchor + "\n" + camera, 1)
manifest.write_text(m)

# Install the tested call controller from the repository build assets.
controller_src = Path("build_assets/SocialBariCallController.kt")
controller_dst = java / "ui/messenger/SocialBariCallController.kt"
controller_dst.parent.mkdir(parents=True, exist_ok=True)
controller_dst.write_text(controller_src.read_text())

screen = java / "ui/messenger/MessengerScreens.kt"
s = screen.read_text()

def add_import(line):
    global s
    if line not in s:
        package_end = s.find("\n", s.find("package "))
        s = s[:package_end + 1] + "\n" + line + s[package_end + 1:]

for imp in [
    "import android.app.Activity",
    "import android.content.Context",
    "import android.content.ContextWrapper",
    "import androidx.compose.material.icons.rounded.Call",
    "import com.google.firebase.firestore.FirebaseFirestore",
    "import kotlinx.coroutines.flow.MutableStateFlow",
]:
    add_import(imp)

# Resolve the hosting Activity through Compose's ContextWrapper chain.
helper = """
private tailrec fun Context.socialBariActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.socialBariActivity()
    else -> null
}

"""
if "private tailrec fun Context.socialBariActivity()" not in s:
    anchor = "@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun MessengerInboxScreen("
    if anchor not in s:
        raise SystemExit("Messenger screen declaration anchor missing")
    s = s.replace(anchor, helper + anchor, 1)

# Create an in-chat call controller and listen for incoming invitations while this thread is open.
thread_anchor = """    val context = LocalContext.current
    val activeConv by viewModel.activeConversation.collectAsStateWithLifecycle()"""
thread_replacement = """    val context = LocalContext.current
    val callController = remember(conversationId, currentProfile.userId) {
        context.socialBariActivity()?.let {
            SocialBariCallController(
                it, FirebaseFirestore.getInstance(), conversationId,
                currentProfile.userId, currentProfile.fullName
            )
        }
    }
    val emptyIncomingCallFlow = remember { MutableStateFlow<SocialBariIncomingCall?>(null) }
    val incomingCallFlow = callController?.incomingCall ?: emptyIncomingCallFlow
    val incomingCall by incomingCallFlow.collectAsStateWithLifecycle()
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
    DisposableEffect(callController) {
        callController?.startListening()
        onDispose { callController?.close() }
    }
    DisposableEffect(conversationId) {"""
if effect_anchor not in s:
    raise SystemExit("ChatThread lifecycle anchor missing")
s = s.replace(effect_anchor, effect_replacement, 1)

# Add phone and video actions only to one-to-one chats; group calls are not implied.
actions_anchor = """                actions = {
                    if (conv?.type == "GROUP") {
                        IconButton(onClick = { showGroupInfoDialog = true }) {"""
actions_replacement = """                actions = {
                    if (conv?.type == "DIRECT" && peerId != null && callController != null) {
                        IconButton(onClick = { callController.startCall(peerId, peer?.fullName ?: threadTitle, video = false) }) {
                            Icon(Icons.Rounded.Call, contentDescription = "Audio call")
                        }
                        IconButton(onClick = { callController.startCall(peerId, peer?.fullName ?: threadTitle, video = true) }) {
                            Icon(Icons.Rounded.Videocam, contentDescription = "Video call")
                        }
                    }
                    if (conv?.type == "GROUP") {
                        IconButton(onClick = { showGroupInfoDialog = true }) {"""
if actions_anchor not in s:
    raise SystemExit("ChatThread top-bar actions anchor missing")
s = s.replace(actions_anchor, actions_replacement, 1)

# Incoming call dialog: accept joins the same private room; decline updates only the invite status.
function_end = s.find("@Composable\nprivate fun VoiceBubblePlayer")
if function_end < 0:
    raise SystemExit("VoiceBubblePlayer boundary missing")
prefix = s[:function_end]
last_close = prefix.rfind("\n}\n")
if last_close < 0:
    raise SystemExit("ChatThreadScreen closing brace not found")
dialog = """
    incomingCall?.let { invite ->
        AlertDialog(
            onDismissRequest = { },
            title = { Text(if (invite.isVideo) "Incoming video call" else "Incoming audio call") },
            text = { Text("${invite.callerName} is calling you on Social-Bari.") },
            confirmButton = {
                TextButton(onClick = { callController?.accept(invite) }) { Text("Accept") }
            },
            dismissButton = {
                TextButton(onClick = { callController?.decline(invite) }) { Text("Decline") }
            }
        )
    }
"""
s = s[:last_close] + "\n" + dialog + s[last_close:]
screen.write_text(s)

print("Integrated Jitsi audio/video calls: pinned SDK, camera permission, private Firestore invite, in-chat incoming prompt, and one-to-one call actions.")
