from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
service = java / "data/firebase/SocialBariMessagingService.kt"
overlay = java / "ui/messenger/ChatHeadOverlayService.kt"
screens = java / "ui/messenger/MessengerScreens.kt"
for path in (service, overlay, screens):
    if not path.is_file():
        raise SystemExit(f"Required Messenger source missing: {path}")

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
            // Optional notification and bubble failures must not terminate Social Bari.
            Log.e(TAG, "Could not process incoming FCM message; app remains available", error)
        }
    }"""
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("FCM receiver block did not match")

old_pending = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)"""
new_pending = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)"""
if old_pending in s:
    s = s.replace(old_pending, new_pending, 1)
elif new_pending not in s:
    raise SystemExit("Bubble PendingIntent block did not match")

old_call = """            ChatHeadOverlayController.showIncomingPreview(
                applicationContext, conversationId, title, data["avatarUrl"].orEmpty(),
                data["body"].orEmpty()
            )"""
new_call = """            runCatching {
                ChatHeadOverlayController.showIncomingPreview(
                    applicationContext, conversationId, title, data["avatarUrl"].orEmpty(),
                    body
                )
            }.onFailure { Log.w(TAG, "Floating preview unavailable; normal notification is retained", it) }"""
if old_call in s:
    s = s.replace(old_call, new_call, 1)
elif new_call not in s:
    raise SystemExit("Incoming preview call did not match")
service.write_text(s, encoding="utf-8")

o = overlay.read_text(encoding="utf-8")
old_start = """        if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
    }

    fun resumePending"""
new_start = """        try {
            if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
        } catch (error: Exception) {
            android.util.Log.w("SocialBariChatHead", "Could not start floating message preview", error)
        }
    }

    fun resumePending"""
if old_start in o:
    o = o.replace(old_start, new_start, 1)
elif new_start not in o:
    raise SystemExit("Chat Head service-start block did not match")
overlay.write_text(o, encoding="utf-8")

m = screens.read_text(encoding="utf-8")
for imp in ("import androidx.compose.foundation.layout.WindowInsets", "import androidx.compose.ui.platform.LocalDensity"):
    if imp not in m:
        anchor = "import androidx.compose.foundation.layout.imePadding"
        if anchor not in m:
            raise SystemExit("Messenger keyboard imports anchor missing")
        m = m.replace(anchor, anchor + "\n" + imp, 1)

old_effect = """                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }"""
new_effect = """                        val keyboardInsetBottom = WindowInsets.ime.getBottom(LocalDensity.current)
                        LaunchedEffect(ui.data.size, inlineCallEvents.size, keyboardInsetBottom) {
                            // Preserve normal reading position, but reveal the newest message when the IME opens.
                            if (wasAtBottom || keyboardInsetBottom > 0) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }"""
if old_effect in m:
    m = m.replace(old_effect, new_effect, 1)
elif ("Triple(info.viewportEndOffset, info.totalItemsCount, atBottom)" in m
      and "val viewportChanged = previousViewportEnd != null" in m
      and "if (wasAtBottom && (viewportChanged || itemCountChanged) && totalCount > 0)" in m):
    # The preceding keyboard fix installs the stable viewport/count observer.
    # Keep it rather than injecting a second, competing IME scroll effect.
    pass
elif new_effect not in m:
    raise SystemExit("Messenger message auto-scroll effect did not match")
screens.write_text(m, encoding="utf-8")

assert "PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE" in service.read_text(encoding="utf-8")
assert "Could not process incoming FCM message" in service.read_text(encoding="utf-8")
assert "Floating preview unavailable" in service.read_text(encoding="utf-8")
screen_result = screens.read_text(encoding="utf-8")
assert ("keyboardInsetBottom > 0" in screen_result or
        ("Triple(info.viewportEndOffset, info.totalItemsCount, atBottom)" in screen_result
         and "if (wasAtBottom && (viewportChanged || itemCountChanged) && totalCount > 0)" in screen_result))
print("Verified: mutable bubble PendingIntent; guarded FCM/overlay failures; resolved FCM body preview; latest message scrolls above keyboard.")
