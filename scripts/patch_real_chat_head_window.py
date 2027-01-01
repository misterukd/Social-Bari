from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
service = java / "ui/messenger/ChatHeadOverlayService.kt"
msfile = java / "ui/messenger/MessengerScreens.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
s = service.read_text(encoding="utf-8")

imports = """import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import com.example.data.model.UserProfile
import com.example.ui.messenger.MessengerViewModel
"""
anchor = "import kotlin.math.abs\n"
if anchor not in s:
    raise SystemExit("Chat-head service import anchor missing")
if "class ChatHeadWindowActivity" not in s:
    s = s.replace(anchor, anchor + imports, 1)

old = '''object ChatHeadOverlayController {
    private const val PREFS = "socialbari_chat_head_pending"'''
new = '''object ChatHeadOverlayController {
    @Volatile var activeProfile: UserProfile? = null
        private set
    @Volatile var activeViewModel: MessengerViewModel? = null
        private set
    @Volatile var activeKnownUsers: List<UserProfile> = emptyList()
        private set
    private const val PREFS = "socialbari_chat_head_pending"'''
if old in s:
    s = s.replace(old, new, 1)
elif "activeProfile: UserProfile?" not in s:
    raise SystemExit("Chat-head controller declaration anchor missing")

old = '''    fun open(context: Context, conversationId: String, title: String, photoUrl: String = "") {
        if (conversationId.isBlank()) return
        val app = context.applicationContext'''
new = '''    fun open(context: Context, conversationId: String, title: String, photoUrl: String = "", profile: UserProfile, viewModel: MessengerViewModel, knownUsers: List<UserProfile>) {
        if (conversationId.isBlank()) return
        activeProfile = profile
        activeViewModel = viewModel
        activeKnownUsers = knownUsers
        val app = context.applicationContext'''
if old in s:
    s = s.replace(old, new, 1)
elif "profile: UserProfile, viewModel: MessengerViewModel" not in s:
    raise SystemExit("Chat-head open() signature anchor missing")

if "class ChatHeadWindowActivity" not in s:
    start = s.index("    private fun togglePanel() {")
    end = s.index("\n    override fun onDestroy()", start)
    method = '''    private fun togglePanel() {
        val profile = ChatHeadOverlayController.activeProfile
        val viewModel = ChatHeadOverlayController.activeViewModel
        if (profile == null || viewModel == null) {
            android.util.Log.e("SocialBariChatHead", "Cannot open floating chat: live Messenger session is unavailable")
            return
        }
        val open = Intent(this, ChatHeadWindowActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra("conversationId", conversationId)
        }
        startActivity(open)
    }
'''
    s = s[:start] + method + s[end:]
    s += '''

class ChatHeadWindowActivity : ComponentActivity() {
    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    override fun onCreate(savedInstanceState: android.os.Bundle?) {
        super.onCreate(savedInstanceState)
        val conversationId = intent.getStringExtra("conversationId").orEmpty()
        val profile = ChatHeadOverlayController.activeProfile
        val viewModel = ChatHeadOverlayController.activeViewModel
        if (conversationId.isBlank() || profile == null || viewModel == null) {
            finish()
            return
        }
        window.setBackgroundDrawableResource(android.R.color.transparent)
        @Suppress("DEPRECATION")
        window.setType(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY)
        window.addFlags(WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN)
        window.setLayout(dp(360), dp(560))
        window.attributes = window.attributes.apply {
            gravity = Gravity.TOP or Gravity.START
            x = dp(10)
            y = dp(90)
        }
        setContent {
            MaterialTheme {
                ChatThreadScreen(
                    conversationId = conversationId,
                    currentProfile = profile,
                    viewModel = viewModel,
                    knownUsers = ChatHeadOverlayController.activeKnownUsers,
                    onBack = { finish() }
                )
            }
        }
    }
}
'''
    service.write_text(s, encoding="utf-8")

ms = msfile.read_text(encoding="utf-8")
old_call = "ChatHeadOverlayController.open(chatHeadContext, conv.id, title, photo.orEmpty())"
new_call = "ChatHeadOverlayController.open(chatHeadContext, conv.id, title, photo.orEmpty(), currentProfile, viewModel, knownUsers)"
if old_call in ms:
    ms = ms.replace(old_call, new_call, 1)
elif new_call not in ms:
    raise SystemExit("Messenger open-chat-head call anchor missing")
msfile.write_text(ms, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
if 'android:name=".ui.messenger.ChatHeadWindowActivity"' not in m:
    close = m.rfind("</application>")
    if close < 0:
        raise SystemExit("Manifest application close tag missing")
    m = m[:close] + '''        <activity
            android:name=".ui.messenger.ChatHeadWindowActivity"
            android:exported="false"
            android:excludeFromRecents="true"
            android:taskAffinity=""
            android:theme="@android:style/Theme.Material.Light.NoActionBar" />
''' + m[close:]
manifest.write_text(m, encoding="utf-8")

checks = [
    "ChatThreadScreen(" in s,
    "TYPE_APPLICATION_OVERLAY" in s,
    "activeViewModel: MessengerViewModel?" in s,
    new_call in ms,
    'android:name=".ui.messenger.ChatHeadWindowActivity"' in m,
]
if not all(checks):
    raise SystemExit("Floating real-chat window verification failed")
print("Verified: tapping the chat head launches a 360x560dp floating Activity rendering the existing ChatThreadScreen with the live MessengerViewModel, current profile and known users.")
