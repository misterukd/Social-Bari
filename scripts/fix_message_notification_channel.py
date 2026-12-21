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


# Persist notification diagnostics on-device so users can inspect FCM receipt and notification rendering without ADB.
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
s = service.read_text()
if "private fun recordNotificationDiagnostic" not in s:
    anchor = "    private fun showIncomingCallNotification(data: Map<String, String>) {"
    helper = """    private fun recordNotificationDiagnostic(key: String, value: String) {
        getSharedPreferences("socialbari_notification_diagnostics", Context.MODE_PRIVATE)
            .edit().putString(key, value.take(500))
            .putLong(key + "_at", System.currentTimeMillis()).apply()
    }

"""
    if anchor not in s: raise SystemExit("Diagnostic helper anchor missing")
    s = s.replace(anchor, helper + anchor, 1)
s = s.replace(
    '        super.onMessageReceived(message)\n        if (message.data["type"] == "INCOMING_CALL") {',
    '        super.onMessageReceived(message)\n        recordNotificationDiagnostic("fcm_received", "YES: type=" + message.data["type"] + "; keys=" + message.data.keys)\n        if (message.data["type"] == "INCOMING_CALL") {',
    1
)
s = s.replace(
    '            showLocalNotification(title = title, body = body, data = message.data)\n        } catch (e: Exception) {\n            Log.e(TAG, "Failed to display incoming message notification", e)',
    '            showLocalNotification(title = title, body = body, data = message.data)\n            recordNotificationDiagnostic("notification_display", "SUCCESS: submitted to Android")\n        } catch (e: Exception) {\n            recordNotificationDiagnostic("notification_display", "FAILED: " + e.javaClass.simpleName + ": " + e.message)\n            Log.e(TAG, "Failed to display incoming message notification", e)',
    1
)
s = s.replace(
    '        Log.i(TAG, "Notification state enabled=${manager.areNotificationsEnabled()}")',
    '        Log.i(TAG, "Notification state enabled=${manager.areNotificationsEnabled()}")\n        recordNotificationDiagnostic("notifications_enabled", manager.areNotificationsEnabled().toString())',
    1
)
s = s.replace(
    '        manager.notify(System.currentTimeMillis().toInt(), builder.build())',
    '        recordNotificationDiagnostic("bubble_preference", bubbleEnabled.toString())\n        recordNotificationDiagnostic("bubble_eligible", (Build.VERSION.SDK_INT >= 30 && bubbleEnabled && conversationId.isNotBlank() && senderId.isNotBlank()).toString())\n        manager.notify(System.currentTimeMillis().toInt(), builder.build())',
    1
)
service.write_text(s)

settings = root / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
t = settings.read_text()
if "Notification diagnostic report" not in t:
    if "import androidx.compose.material3.Button\n" not in t:
        t = t.replace("import androidx.compose.material3.Card\n", "import androidx.compose.material3.Card\nimport androidx.compose.material3.Button\n", 1)
    anchor = "    val appContext = LocalContext.current.applicationContext\n    val settingsScope = rememberCoroutineScope()"
    repl = """    val appContext = LocalContext.current.applicationContext
    var diagnosticRefresh by remember { mutableStateOf(0) }
    val diagnosticPrefs = remember(appContext, diagnosticRefresh) {
        appContext.getSharedPreferences("socialbari_notification_diagnostics", android.content.Context.MODE_PRIVATE)
    }
    val settingsScope = rememberCoroutineScope()"""
    if anchor not in t: raise SystemExit("Settings context anchor missing")
    t = t.replace(anchor, repl, 1)
    card = """            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Notification diagnostic report", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("FCM message received: " + (diagnosticPrefs.getString("fcm_received", "NOT TESTED") ?: "NOT TESTED"), style = MaterialTheme.typography.bodySmall)
                    Text("Notification permission: " + (diagnosticPrefs.getString("notifications_enabled", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Text("Notification display: " + (diagnosticPrefs.getString("notification_display", "NOT TESTED") ?: "NOT TESTED"), style = MaterialTheme.typography.bodySmall)
                    Text("Chat bubble preference: " + (diagnosticPrefs.getString("bubble_preference", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Text("Bubble eligible: " + (diagnosticPrefs.getString("bubble_eligible", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Text("Android bubbles allowed: " + (diagnosticPrefs.getString("bubbles_allowed", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Text("Conversation channel can bubble: " + (diagnosticPrefs.getString("bubble_channel_allowed", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Text("Bubble setup: " + (diagnosticPrefs.getString("bubble_setup", "NOT TESTED") ?: "NOT TESTED"), style = MaterialTheme.typography.bodySmall)
                    Text("Bubble PendingIntent mutable: " + (diagnosticPrefs.getString("bubble_pending_mutable", "NOT CHECKED") ?: "NOT CHECKED"), style = MaterialTheme.typography.bodySmall)
                    Button(onClick = { diagnosticRefresh++ }) { Text("Refresh report") }
                    Text("Send a test message to this account, then refresh this report.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }

"""
    marker2 = "            Card(\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .widthIn(max = 600.dp),"
    if marker2 not in t: raise SystemExit("Settings appearance card anchor missing")
    t = t.replace(marker2, card + marker2, 1)
settings.write_text(t)
print("Added persistent on-device FCM and notification diagnostic report.")


# BubbleMetadata requires its associated PendingIntent to be mutable on Android.
bubble_pending_old = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)"""
bubble_pending_new = """            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)"""
if bubble_pending_old in s:
    s = s.replace(bubble_pending_old, bubble_pending_new, 1)
elif bubble_pending_new not in s:
    raise SystemExit("Could not locate chat bubble PendingIntent mutability flag")
if bubble_pending_new not in s:
    raise SystemExit("Chat bubble PendingIntent mutable flag verification failed")
service.write_text(s)
print("Verified: chat bubble PendingIntent uses FLAG_MUTABLE as required by Android.")
