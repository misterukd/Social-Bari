from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
s = service.read_text()

# Log FCM receipt and contain notification-rendering failures instead of dropping the service.
old_receive = """        showLocalNotification(title = title, body = body, data = message.data)"""
new_receive = """        Log.i(TAG, "Received FCM message type=\u0024{message.data["type"]} keys=\u0024{message.data.keys}")
        try {
            showLocalNotification(title = title, body = body, data = message.data)
        } catch (e: Exception) {
            Log.e(TAG, "Failed to display incoming message notification", e)
        }"""
if old_receive in s:
    s = s.replace(old_receive, new_receive, 1)

# Explicit sound, vibration and high priority on the notification itself.
old_builder = """            .setContentText(body)
            .setAutoCancel(true)"""
new_builder = """            .setContentText(body)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setSound(Settings.System.DEFAULT_NOTIFICATION_URI)
            .setVibrate(longArrayOf(0, 250, 150, 250))
            .setAutoCancel(true)"""
if old_builder in s:
    s = s.replace(old_builder, new_builder, 1)

# Android notification-channel settings are immutable after first creation.
s, channel_replacements = re.subn(r'"socialbari_alerts_v\d+"', '"socialbari_alerts_v7"', s, count=1)
if channel_replacements == 0 and '"socialbari_alerts_v7"' not in s and '"socialbari_alerts_v5"' not in s:
    raise SystemExit("Could not locate the message notification channel ID")

old = """                getString(R.string.notifications_title),
                NotificationManager.IMPORTANCE_DEFAULT
"""
new = """                getString(R.string.notifications_title),
                NotificationManager.IMPORTANCE_HIGH
"""
if old in s:
    s = s.replace(old, new, 1)
elif "NotificationManager.IMPORTANCE_HIGH" not in s:
    raise SystemExit("Could not locate the message notification channel importance setting")

# Message sound/vibration on the notification builder.
if ".setSound(Settings.System.DEFAULT_NOTIFICATION_URI)" not in s:
    needle = """            .setCategory(NotificationCompat.CATEGORY_MESSAGE)
            .setAutoCancel(true)
"""
    replacement = """            .setCategory(NotificationCompat.CATEGORY_MESSAGE)
            .setSound(Settings.System.DEFAULT_NOTIFICATION_URI)
            .setVibrate(longArrayOf(0, 250, 150, 250))
            .setAutoCancel(true)
"""
    if needle in s:
        s = s.replace(needle, replacement, 1)

# Ensure channel vibration; retain any existing default notification sound.
if "vibrationPattern = longArrayOf(0, 250, 150, 250)" not in s:
    anchor = "            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)"
    if anchor in s:
        s = s.replace(anchor, """            enableVibration(true)
            vibrationPattern = longArrayOf(0, 250, 150, 250)
""" + anchor, 1)

# Use a fresh call channel because Android freezes channel sound after first creation.
s = s.replace('private const val CALL_CHANNEL_ID = "socialbari_incoming_calls"',
              'private const val CALL_CHANNEL_ID = "socialbari_incoming_calls_v2"')

# Make outgoing ringback audible on the normal ringtone stream, not the in-call earpiece stream.
manager = root / "app/src/main/java/com/example/ui/messenger/SocialBariWebRtcCallManager.kt"
if manager.exists():
    m = manager.read_text()
    m = m.replace(
        'private fun startRingbackTone() = startLoopingTone(AudioManager.STREAM_VOICE_CALL)',
        'private fun startRingbackTone() = startLoopingTone(AudioManager.STREAM_RING)'
    )
    if 'private fun startRingbackTone() = startLoopingTone(AudioManager.STREAM_RING)' not in m:
        raise SystemExit("Could not configure audible outgoing ringback stream")
    manager.write_text(m)
else:
    raise SystemExit("Could not find SocialBariWebRtcCallManager.kt")

# Associate the dynamic conversation shortcut with MainActivity and expand new-message bubbles.
s = s.replace(
    '.setLongLived(true)\n                .build()',
    '.setLongLived(true)\n                .setActivity(android.content.ComponentName(this, MainActivity::class.java))\n                .build()'
)
s = s.replace('.setDesiredHeight(600).setAutoExpandBubble(false).setSuppressNotification(false)',
              '.setDesiredHeight(600).setAutoExpandBubble(true).setSuppressNotification(false)')

# Incoming call notification uses the device ringtone and distinct vibration.
if "DEFAULT_RINGTONE_URI" not in s:
    anchor = ".setPriority(NotificationCompat.PRIORITY_MAX).setVisibility(NotificationCompat.VISIBILITY_PUBLIC)"
    replacement = anchor + """
            .setSound(Settings.System.DEFAULT_RINGTONE_URI)
            .setVibrate(longArrayOf(0, 500, 250, 500, 250, 700))"""
    if anchor in s:
        s = s.replace(anchor, replacement, 1)

# Configure the call channel where its creation expression is present.
call_channel_anchor = 'description = "Voice and video call alerts"; lockscreenVisibility = android.app.Notification.VISIBILITY_PUBLIC'
if call_channel_anchor in s and "USAGE_NOTIFICATION_RINGTONE" not in s:
    s = s.replace(
        call_channel_anchor,
        call_channel_anchor + '; setSound(Settings.System.DEFAULT_RINGTONE_URI, AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()); enableVibration(true); vibrationPattern = longArrayOf(0, 500, 250, 500, 250, 700)',
        1
    )

for expected in [
    '"socialbari_alerts_v7"',
    '"socialbari_incoming_calls_v2"',
    "NotificationManager.IMPORTANCE_HIGH",
    "setAllowBubbles(true)",
    "DEFAULT_NOTIFICATION_URI",
    "DEFAULT_RINGTONE_URI",
    ".setAutoExpandBubble(true)",
    ".setActivity(android.content.ComponentName(this, MainActivity::class.java))",
]:
    if expected not in s:
        raise SystemExit("Notification channel fix verification failed: " + expected)

if 'private fun startRingbackTone() = startLoopingTone(AudioManager.STREAM_RING)' not in m:
    raise SystemExit("Outgoing call ringback verification failed")

service.write_text(s)

# Capture the notification Worker response instead of silently discarding it.
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
if repo.exists():
    r = repo.read_text()
    if "import android.util.Log" not in r:
        r = re.sub(r"(?m)^(package [^\n]+)\n", r"\1\nimport android.util.Log\n", r, count=1)
        if "import android.util.Log" not in r:
            raise SystemExit("Could not add android.util.Log import to MessengerRepository.kt")
    r = r.replace(
        "                stream?.use { it.readBytes() }",
        """                val responseBody = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
                Log.i("SocialBariPush", "Worker response code=$code body=$responseBody")""",
        1
    )
    r = r.replace(
        "            } catch (_: Exception) {\n                // Push is best-effort; never fail an already committed chat message.",
        """            } catch (e: Exception) {
                Log.e("SocialBariPush", "Worker request failed", e)
                // Push is best-effort; never fail an already committed chat message.""",
        1
    )
    repo.write_text(r)
else:
    raise SystemExit("Could not find MessengerRepository.kt for push diagnostics")

# Log whether Android permits notifications.
if 'Log.i(TAG, "Notification state enabled=' not in s:
    needle = "        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager\n        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {\n            val channel = NotificationChannel("
    replacement = """        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        Log.i(TAG, "Notification state enabled=${manager.areNotificationsEnabled()}")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel("""
    if needle in s:
        s = s.replace(needle, replacement, 1)
        service.write_text(s)

print("Verified: fresh message/call channels, audible ringback, message sound, auto-expanding bubbles, and push diagnostics.")
