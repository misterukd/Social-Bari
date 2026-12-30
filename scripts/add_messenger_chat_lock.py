from pathlib import Path
import re, sys
root = Path(sys.argv[1]); app = root / "app"
screens = app / "src/main/java/com/example/ui/messenger/MessengerScreens.kt"
main = app / "src/main/java/com/example/MainActivity.kt"
gradle = app / "build.gradle.kts"
for p in (screens, main, gradle):
    if not p.exists(): raise SystemExit(f"Required source file missing: {p}")
s = screens.read_text()
if "MessengerChatLockStore" not in s:
    pkg = re.search(r"(?m)^package [^\n]+$", s)
    if not pkg: raise SystemExit("Messenger package declaration missing")
    imports = ["import androidx.fragment.app.FragmentActivity", "import androidx.biometric.BiometricManager", "import androidx.biometric.BiometricPrompt", "import androidx.core.content.ContextCompat", "import android.os.Build"]
    pos = pkg.end(); s = s[:pos] + "\n" + "\n".join(x for x in imports if x not in s) + s[pos:]
    anchor = "    val muted = Color(0xFF65676B)"
    if anchor not in s: raise SystemExit("Inbox state anchor missing")
    s = s.replace(anchor, anchor + """
    val context = LocalContext.current
    val openConversationSafely: (String) -> Unit = { id ->
        if (MessengerChatLockStore.isLocked(context, id)) {
            MessengerChatLockAuth.authenticate(context, "Unlock chat", "Verify your identity to open this conversation") { success ->
                if (success) onOpenConversation(id)
            }
        } else onOpenConversation(id)
    }""", 1)
    s = s.replace("viewModel.startDirectChat(person, onOpenConversation)", "viewModel.startDirectChat(person, openConversationSafely)")
    s = s.replace("Modifier.fillMaxWidth().clickable { onOpenConversation(conv.id) }", "Modifier.fillMaxWidth().clickable { openConversationSafely(conv.id) }")
    s = s.replace("viewModel.startDirectChat(user, onOpenConversation)", "viewModel.startDirectChat(user, openConversationSafely)")
    s = s.replace("""                    onOpenConversation(id)
                }
            }
        )
    }
}

@Composable
private fun CreateGroupChatDialog""", """                    openConversationSafely(id)
                }
            }
        )
    }
}

@Composable
private fun CreateGroupChatDialog""", 1)
    old = """                                val unread = currentProfile.userId in conv.unreadUserIds
                                val online = conv.type == "DIRECT" && isMessengerUserOnline(peer)
                                val preview = when {
                                    conv.lastMessageText.isNullOrBlank() -> "Tap to start chatting"
                                    conv.lastMessageSenderId == currentProfile.userId -> "You: " + conv.lastMessageText
                                    else -> conv.lastMessageText.orEmpty()
                                }
                                val time = conv.lastMessageAt?.let {"""
    new = """                                val isLocked = MessengerChatLockStore.isLocked(context, conv.id)
                                val visibleTitle = if (isLocked) "Locked chat" else title
                                val visiblePhoto = if (isLocked) null else photo
                                val unread = !isLocked && currentProfile.userId in conv.unreadUserIds
                                val online = !isLocked && conv.type == "DIRECT" && isMessengerUserOnline(peer)
                                val preview = when {
                                    isLocked -> "🔒 Tap to unlock"
                                    conv.lastMessageText.isNullOrBlank() -> "Tap to start chatting"
                                    conv.lastMessageSenderId == currentProfile.userId -> "You: " + conv.lastMessageText
                                    else -> conv.lastMessageText.orEmpty()
                                }
                                val time = if (isLocked) "" else conv.lastMessageAt?.let {"""
    # The newer Facebook-style inbox has a different row renderer. Keep the
    # lock gate on every conversation-opening callback without requiring the
    # legacy row's local variable names.
    if old in s:
        s = s.replace(old, new, 1)
        s = s.replace("UserAvatar(fullName = title, photoUrl = photo, size = 58.dp, showOnlineDot = online)", "UserAvatar(fullName = visibleTitle, photoUrl = visiblePhoto, size = 58.dp, showOnlineDot = online)", 1)
        s = s.replace("Text(title, color = ink, fontSize = 15.sp,", "Text(visibleTitle, color = ink, fontSize = 15.sp,", 1)
    s = s.replace("onOpenConversation(conv.id)", "openConversationSafely(conv.id)")
    s = s.replace("onOpenConversation(id)", "openConversationSafely(id)", 1) if False else s
    anchor = "    var showChatOptions by remember { mutableStateOf(false) }"
    if anchor not in s: raise SystemExit("Chat options state anchor missing")
    s = s.replace(anchor, anchor + '\n    var currentChatLocked by remember(conversationId) { mutableStateOf(MessengerChatLockStore.isLocked(context, conversationId)) }', 1)
    menu = '                            DropdownMenuItem(text = { Text("Disappearing messages: Off") }, onClick = {'
    item = """                            DropdownMenuItem(text = { Text(if (currentChatLocked) "Unlock this chat" else "Lock this chat") }, onClick = {
                                showChatOptions = false
                                MessengerChatLockAuth.authenticate(
                                    context,
                                    if (currentChatLocked) "Unlock chat" else "Lock chat",
                                    "Confirm your identity to ${if (currentChatLocked) "unlock" else "lock"} this conversation"
                                ) { success ->
                                    if (success) {
                                        val next = !currentChatLocked
                                        MessengerChatLockStore.setLocked(context, conversationId, next)
                                        currentChatLocked = next
                                        if (next) onBack()
                                    }
                                }
                            })
""" + menu
    if menu not in s: raise SystemExit("Chat options menu anchor missing")
    s = s.replace(menu, item, 1)
    screens.write_text(s)
m = main.read_text()
if "class MainActivity : ComponentActivity()" in m:
    m = m.replace("import androidx.activity.ComponentActivity", "import androidx.fragment.app.FragmentActivity").replace("class MainActivity : ComponentActivity()", "class MainActivity : FragmentActivity()")
    main.write_text(m)
elif "class MainActivity : FragmentActivity()" not in m: raise SystemExit("MainActivity base class is not recognized")
g = gradle.read_text()
if "androidx.biometric:biometric:" not in g:
    g = g.replace("dependencies {", 'dependencies {\n  implementation("androidx.biometric:biometric:1.1.0")\n  implementation("androidx.fragment:fragment-ktx:1.8.5")', 1)
    gradle.write_text(g)
helper = app / "src/main/java/com/example/ui/messenger/MessengerChatLock.kt"
if not helper.exists():
    helper.write_text("""package com.example.ui.messenger
import android.content.Context
import android.os.Build
import android.widget.Toast
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import androidx.fragment.app.FragmentActivity

object MessengerChatLockStore {
    private const val PREFS = "social_bari_messenger_chat_lock_v1"
    private const val KEY_IDS = "locked_conversation_ids"
    fun isLocked(context: Context, conversationId: String): Boolean =
        conversationId in context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getStringSet(KEY_IDS, emptySet()).orEmpty()
    fun setLocked(context: Context, conversationId: String, locked: Boolean) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val ids = prefs.getStringSet(KEY_IDS, emptySet()).orEmpty().toMutableSet()
        if (locked) ids.add(conversationId) else ids.remove(conversationId)
        prefs.edit().putStringSet(KEY_IDS, ids).apply()
    }
}
object MessengerChatLockAuth {
    fun authenticate(context: Context, title: String, subtitle: String, onResult: (Boolean) -> Unit) {
        val activity = context as? FragmentActivity
        if (activity == null) {
            Toast.makeText(context, "Secure authentication is unavailable on this screen", Toast.LENGTH_LONG).show()
            onResult(false); return
        }
        val authenticators = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R)
            BiometricManager.Authenticators.BIOMETRIC_STRONG or BiometricManager.Authenticators.DEVICE_CREDENTIAL
        else BiometricManager.Authenticators.BIOMETRIC_WEAK
        if (BiometricManager.from(context).canAuthenticate(authenticators) != BiometricManager.BIOMETRIC_SUCCESS) {
            Toast.makeText(context, "Set up fingerprint or a supported screen lock in Android Settings first", Toast.LENGTH_LONG).show()
            onResult(false); return
        }
        val prompt = BiometricPrompt(activity, ContextCompat.getMainExecutor(context), object : BiometricPrompt.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) { onResult(true) }
            override fun onAuthenticationError(errorCode: Int, errString: CharSequence) { onResult(false) }
            override fun onAuthenticationFailed() { /* Keep prompt open for retry. */ }
        })
        val info = BiometricPrompt.PromptInfo.Builder().setTitle(title).setSubtitle(subtitle).setAllowedAuthenticators(authenticators).build()
        prompt.authenticate(info)
    }
}
""")
final = screens.read_text()
for marker in ("openConversationSafely", "MessengerChatLockAuth.authenticate", "Lock this chat", "Unlock this chat", "Tap to unlock"):
    if marker not in final: raise SystemExit(f"Chat Lock verification failed: {marker}")
if "class MainActivity : FragmentActivity()" not in main.read_text(): raise SystemExit("FragmentActivity integration missing")
if "androidx.biometric:biometric:1.1.0" not in gradle.read_text(): raise SystemExit("Biometric dependency missing")
print("Verified: per-chat lock, inbox content hiding, and biometric/device-credential gate.")
