from pathlib import Path
import sys

root = Path(sys.argv[1])
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
s = service.read_text()

# Android notification-channel settings are immutable after first creation.
# Bump the ID so upgraded installs receive a fresh HIGH-importance channel.
s = s.replace(
    'private const val CHANNEL_ID = "socialbari_alerts_v4"',
    'private const val CHANNEL_ID = "socialbari_alerts_v5"'
)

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

# High priority also helps on pre-Android-O devices; channel importance controls O+.
needle = """            .setContentText(body)
            .setAutoCancel(true)
"""
replacement = """            .setContentText(body)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_MESSAGE)
            .setAutoCancel(true)
"""
if needle in s:
    s = s.replace(needle, replacement, 1)


# Explicit message alert sound and vibration (channel + pre-O compatibility).
if "setVibrate(longArrayOf(0, 250, 150, 250))" not in s:
    s = s.replace(
        "            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)",
        "            enableVibration(true)\\n            vibrationPattern = longArrayOf(0, 250, 150, 250)\\n            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)",
        1
    )
    s = s.replace(
        "            .setCategory(NotificationCompat.CATEGORY_MESSAGE)\\n            .setAutoCancel(true)",
        "            .setCategory(NotificationCompat.CATEGORY_MESSAGE)\\n            .setSound(Settings.System.DEFAULT_NOTIFICATION_URI)\\n            .setVibrate(longArrayOf(0, 250, 150, 250))\\n            .setAutoCancel(true)",
        1
    )

# Incoming calls use the device ringtone and a distinct vibration pattern.
if "DEFAULT_RINGTONE_URI" not in s:
    s = s.replace(
        "            .setPriority(NotificationCompat.PRIORITY_MAX).setVisibility(NotificationCompat.VISIBILITY_PUBLIC)",
        "            .setPriority(NotificationCompat.PRIORITY_MAX).setVisibility(NotificationCompat.VISIBILITY_PUBLIC)\\n            .setSound(Settings.System.DEFAULT_RINGTONE_URI)\\n            .setVibrate(longArrayOf(0, 500, 250, 500, 250, 700))",
        1
    )
    s = s.replace(
        "            ).apply { description = \\"Voice and video call alerts\\"; lockscreenVisibility = android.app.Notification.VISIBILITY_PUBLIC })",
        "            ).apply { description = \\"Voice and video call alerts\\"; lockscreenVisibility = android.app.Notification.VISIBILITY_PUBLIC; setSound(Settings.System.DEFAULT_RINGTONE_URI, AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()); enableVibration(true); vibrationPattern = longArrayOf(0, 500, 250, 500, 250, 700) })",
        1
    )

for expected in [
    'CHANNEL_ID = "socialbari_alerts_v5"',
    "NotificationManager.IMPORTANCE_HIGH",
    "setAllowBubbles(true)",
    "NotificationCompat.PRIORITY_HIGH",
    "DEFAULT_NOTIFICATION_URI",
    "DEFAULT_RINGTONE_URI",
]:
    if expected not in s:
        raise SystemExit("Notification channel fix verification failed: " + expected)

service.write_text(s)
print("Verified: fresh HIGH-importance message channel, sound, and Android bubble support.")
