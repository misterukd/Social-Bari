from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
service = java / "data/firebase/SocialBariMessagingService.kt"
overlay = java / "ui/messenger/ChatHeadOverlayService.kt"
screens = java / "ui/messenger/MessengerScreens.kt"

for path in (service, overlay, screens):
    if not path.is_file():
        raise SystemExit(f"Required Messenger source missing: {path}")

# FCM must never crash the app process because an optional notification/bubble action failed.
s = service.read_text(encoding="utf-8")
old = """    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        if (message.data["type"] == "INCOMING_CALL") {
            showIncomingCallNotification(message.data)
            return
        }
        val title = message.notification?.title ?: message.data["title"] ?: getString(R.string.app_name)
        val body = message.notification?.body ?: message.data["body"] ?: return
        showLocalNotification(title = title, body = body, data = message.data)
    }"""
new = """    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        try {
            if (message.data["type"] == "INCOMING_CALL") {
                showIncomingCallNotification(message.data)
                return
            }
            val title = message.notification?.title ?: message.data["title"] ?: getString(R.string.app_name)
            val body = message.notification?.body ?: message.data["body"] ?: return
            showLocalNotification(title = title, body = body, data = message.data)
        } catch (error: Exception) {
            // A notification or optional bubble failure must not terminate Social Bari.
            Log.e(TAG, "Could not process incoming FCM message; app remains available", error)
        }
    }"""
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("FCM onMessageReceived block did not match; refusing unsafe edit")

# Keep the ordinary notification PendingIntent immutable, but Android conversation bubbles
# explicitly require a mutable PendingIntent on supported Android versions.
old_pending = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)"""
new_pending = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)"""
if old_pending in s:
    s = s.replace(old_pending, new_pending, 1)
elif new_pending not in s:
    raise SystemExit("Bubble PendingIntent block not found")

# Use the resolved FCM body (notification or data payload) for the preview as well.
s = s.replace('''                data["body"].orEmpty()
            )''', '''                body
            )''', 1)

# The overlay is optional. Android may reject a background foreground-service start;
# that must not escape the FCM callback or close the app.
s = s.replace('''            ChatHeadOverlayController.showIncomingPreview(
                applicationContext, conversationId, title, data["avatarUrl"].orEmpty(),
                body
            )''', '''            runCatching {
                ChatHeadOverlayController.showIncomingPreview(
                    applicationContext, conversationId, title, data["avatarUrl"].orEmpty(),
                    body
                )
            }.onFailure { Log.w(TAG, "Floating preview unavailable; normal notification is retained", it) }''', 1)

if "PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE" not in s:
    raise SystemExit("Mutable bubble PendingIntent verification failed")
if "showIncomingPreview(" not in s or "body\n            )" not in s:
    raise SystemExit("Resolved message body preview verification failed")
service.write_text(s, encoding="utf-8")

# Guard the overlay controller itself, including callers outside the FCM service.
o = overlay.read_text(encoding="utf-8")
old = """        if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
    }

    fun resumePending"""
new = """        try {
            if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
        } catch (error: Exception) {
            android.util.Log.w("SocialBariChatHead", "Could not start floating message preview", error)
        }
    }

    fun resumePending"""
if old in o:
    o = o.replace(old, new, 1)
elif new not in o:
    raise SystemExit("Could not safely guard Chat Head service start")
overlay.write_text(o, encoding="utf-8")

# When the keyboard opens, keep the newest message visible above it on both devices.
m = screens.read_text(encoding="utf-8")
for imp in (
    "import androidx.compose.foundation.layout.WindowInsets",
    "import androidx.compose.ui.platform.LocalDensity",
):
    if imp not in m:
        anchor = "import androidx.compose.foundation.layout.imePadding"
        if anchor not in m:
            raise SystemExit("Messenger keyboard layout imports anchor missing")
        m = m.replace(anchor, anchor + "\n" + imp, 1)

old_effect = """                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }"""
new_effect = """                        val keyboardInsetBottom = WindowInsets.ime.getBottom(LocalDensity.current)
                        LaunchedEffect(ui.data.size, inlineCallEvents.size, keyboardInsetBottom) {
                            // Preserve normal reading position, but always reveal the latest message
                            // when the IME opens so it is not hidden behind the keyboard.
                            if (wasAtBottom || keyboardInsetBottom > 0) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }"""
if old_effect in m:
    m = m.replace(old_effect, new_effect, 1)
elif new_effect not in m:
    raise SystemExit("Chat message auto-scroll effect did not match")
screens.write_text(m, encoding="utf-8")

# Final source assertions.
assert "PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE" in service.read_text(encoding="utf-8")
assert "Could not process incoming FCM message" in service.read_text(encoding="utf-8")
assert "keyboardInsetBottom > 0" in screens.read_text(encoding="utf-8")
print("Verified: mutable Android bubble PendingIntent; guarded FCM and overlay failures; resolved notification body used for preview; newest message auto-scrolls when keyboard opens.")
