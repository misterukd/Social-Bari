from pathlib import Path
import sys

root = Path(sys.argv[1])
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
s = service.read_text()

# Android notification-channel settings are immutable after first creation.
# Bump the ID so upgraded installs receive a fresh HIGH-importance channel.
s = s.replace(
    'private const val CHANNEL_ID = "socialbari_alerts_v3"',
    'private const val CHANNEL_ID = "socialbari_alerts_v4"'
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

for expected in [
    'CHANNEL_ID = "socialbari_alerts_v4"',
    "NotificationManager.IMPORTANCE_HIGH",
    "setAllowBubbles(true)",
    "NotificationCompat.PRIORITY_HIGH",
]:
    if expected not in s:
        raise SystemExit("Notification channel fix verification failed: " + expected)

service.write_text(s)
print("Verified: fresh HIGH-importance message channel, sound, and Android bubble support.")
