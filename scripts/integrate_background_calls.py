from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
manifest = root / "app/src/main/AndroidManifest.xml"
manager = java / "ui/messenger/SocialBariWebRtcCallManager.kt"
service = java / "data/firebase/SocialBariMessagingService.kt"

# Send an authenticated push after the Firestore invitation is created.
s = manager.read_text()
imports = ["import com.google.firebase.auth.FirebaseAuth", "import org.json.JSONObject", "import java.net.HttpURLConnection", "import java.net.URL"]
pos = s.find("\n") + 1
for item in imports:
    if item not in s:
        s = s[:pos] + item + "\n" + s[pos:]
        pos += len(item) + 1
needle = "callDocumentReady = true"
if "sendIncomingCallPush(peerId, callId!!, video)" not in s:
    if needle not in s: raise SystemExit("Outgoing-call success anchor missing")
    line_end = s.find("\n", s.index(needle))
    if line_end < 0: raise SystemExit("Outgoing-call success line is incomplete")
    s = s[:line_end + 1] + "                                sendIncomingCallPush(peerId, callId!!, video)\n" + s[line_end + 1:]
method = """    private fun sendIncomingCallPush(peerId: String, id: String, video: Boolean) {
        val caller = FirebaseAuth.getInstance().currentUser ?: return
        caller.getIdToken(false).addOnSuccessListener { tokenResult ->
            val idToken = tokenResult.token ?: return@addOnSuccessListener
            Thread {
                var connection: HttpURLConnection? = null
                try {
                    connection = (URL("https://social-bari-calls.mister-ukd.workers.dev/send-call").openConnection() as HttpURLConnection).apply {
                        requestMethod = "POST"; connectTimeout = 10000; readTimeout = 15000; doOutput = true
                        setRequestProperty("Authorization", "Bearer $idToken")
                        setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    }
                    val body = JSONObject().put("callId", id).put("conversationId", conversationId)
                        .put("calleeId", peerId).put("callerId", uid)
                        .put("callerName", caller.displayName ?: "Social-Bari user")
                        .put("callType", if (video) "VIDEO" else "AUDIO").toString()
                    connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                    val code = connection.responseCode
                    val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                    stream?.use { it.readBytes() }
                    if (code !in 200..299) Log.w(TAG, "Call push endpoint returned HTTP $code")
                } catch (error: Exception) {
                    Log.w(TAG, "Call push delivery failed", error)
                } finally { connection?.disconnect() }
            }.start()
        }.addOnFailureListener { Log.w(TAG, "Could not obtain Firebase ID token for call push", it) }
    }

"""
if "private fun sendIncomingCallPush(" not in s:
    anchor = "    fun acceptIncoming(id: String) {"
    if anchor not in s: raise SystemExit("acceptIncoming anchor missing")
    s = s.replace(anchor, method + anchor, 1)
manager.write_text(s)

# Turn FCM data messages into full-screen incoming-call notifications.
s = service.read_text()
if "private fun showIncomingCallNotification" not in s:
    s = s.replace("import com.example.MainActivity\n", "import com.example.MainActivity\nimport com.example.ui.messenger.IncomingCallActivity\n")
    old = """    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        val title = message.notification?.title
            ?: message.data["title"]
            ?: getString(R.string.app_name)
        val body = message.notification?.body
            ?: message.data["body"]
            ?: return

        showLocalNotification(title = title, body = body)
    }
"""
    new = """    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        if (message.data["type"] == "INCOMING_CALL") {
            showIncomingCallNotification(message.data)
            return
        }
        val title = message.notification?.title ?: message.data["title"] ?: getString(R.string.app_name)
        val body = message.notification?.body ?: message.data["body"] ?: return
        showLocalNotification(title = title, body = body)
    }

    private fun showIncomingCallNotification(data: Map<String, String>) {
        val callId = data["callId"] ?: return
        val conversationId = data["conversationId"] ?: return
        val callerName = data["callerName"] ?: "Social-Bari user"
        val video = data["callType"] == "VIDEO"
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            manager.createNotificationChannel(NotificationChannel(
                CALL_CHANNEL_ID, "Incoming calls", NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "Voice and video call alerts"
                lockscreenVisibility = android.app.Notification.VISIBILITY_PUBLIC
                setSound(null, null)
            })
        }
        val intent = Intent(this, IncomingCallActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(IncomingCallActivity.EXTRA_CALL_ID, callId)
            putExtra(IncomingCallActivity.EXTRA_CONVERSATION_ID, conversationId)
            putExtra(IncomingCallActivity.EXTRA_CALLER_NAME, callerName)
            putExtra(IncomingCallActivity.EXTRA_VIDEO, video)
        }
        val pending = PendingIntent.getActivity(this, callId.hashCode(), intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification = NotificationCompat.Builder(this, CALL_CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(if (video) "Incoming video call" else "Incoming voice call")
            .setContentText(callerName).setCategory(NotificationCompat.CATEGORY_CALL)
            .setPriority(NotificationCompat.PRIORITY_MAX).setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setOngoing(true).setAutoCancel(false).setFullScreenIntent(pending, true)
            .setContentIntent(pending).addAction(android.R.drawable.sym_action_call, "Answer", pending).build()
        manager.notify(callId.hashCode(), notification)
    }
"""
    if old not in s: raise SystemExit("Expected FCM handler not found")
    s = s.replace(old, new, 1)
    s = s.replace('private const val CHANNEL_ID = "socialbari_alerts"', 'private const val CHANNEL_ID = "socialbari_alerts"\n        private const val CALL_CHANNEL_ID = "socialbari_incoming_calls_v2"')
    service.write_text(s)

# Dedicated activity lets a user answer when the Messenger UI is not open.
activity = java / "ui/messenger/IncomingCallActivity.kt"
activity.parent.mkdir(parents=True, exist_ok=True)
activity.write_text("""package com.example.ui.messenger

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.delay
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.R
import com.example.core.designsystem.SocialBariTheme
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore

class IncomingCallActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
            setShowWhenLocked(true); setTurnScreenOn(true)
        } else {
            @Suppress("DEPRECATION")
            window.addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON)
        }
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val callId = intent.getStringExtra(EXTRA_CALL_ID).orEmpty()
        val conversationId = intent.getStringExtra(EXTRA_CONVERSATION_ID).orEmpty()
        val uid = FirebaseAuth.getInstance().currentUser?.uid.orEmpty()
        if (callId.isBlank() || conversationId.isBlank() || uid.isBlank()) { finish(); return }
        val db = FirebaseFirestore.getInstance(getString(R.string.firestore_database_id))
        setContent {
            val manager = remember(callId, uid) { SocialBariWebRtcCallManager(applicationContext, db, conversationId, uid) }
            val state by manager.state.collectAsStateWithLifecycle()
            var callWasVisible by remember { mutableStateOf(false) }
            LaunchedEffect(state) {
                if (state is SocialBariCallState.Incoming || state is SocialBariCallState.Connecting ||
                    state is SocialBariCallState.Active) callWasVisible = true
                val isMissedCall = state is SocialBariCallState.Failed &&
                    (state as SocialBariCallState.Failed).message.contains("মিসড")
                if ((callWasVisible && (state is SocialBariCallState.Idle || state is SocialBariCallState.Failed)) ||
                    isMissedCall) {
                    val notifications = getSystemService(android.content.Context.NOTIFICATION_SERVICE) as android.app.NotificationManager
                    notifications.cancel(callId.hashCode())
                    if (state is SocialBariCallState.Failed && (state as SocialBariCallState.Failed).message.contains("মিসড")) {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            notifications.createNotificationChannel(android.app.NotificationChannel(
                                "socialbari_missed_calls", "Missed calls", android.app.NotificationManager.IMPORTANCE_DEFAULT
                            ))
                        }
                        val missed = androidx.core.app.NotificationCompat.Builder(this@IncomingCallActivity, "socialbari_missed_calls")
                            .setSmallIcon(com.example.R.mipmap.ic_launcher)
                            .setContentTitle("Missed call")
                            .setContentText("Missed call from " + (intent.getStringExtra(EXTRA_CALLER_NAME) ?: "Social-Bari user"))
                            .setCategory(androidx.core.app.NotificationCompat.CATEGORY_MISSED_CALL)
                            .setAutoCancel(true)
                            .build()
                        notifications.notify(callId.hashCode(), missed)
                        delay(1800)
                    }
                    finish()
                }
            }
            val permissions = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
                val audio = result[Manifest.permission.RECORD_AUDIO] == true || ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                val video = intent.getBooleanExtra(EXTRA_VIDEO, false)
                val camera = !video || result[Manifest.permission.CAMERA] == true || ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
                if (audio && camera) manager.acceptIncoming(callId)
            }
            DisposableEffect(manager) {
                manager.openIncomingCall(
                    callId,
                    intent.getStringExtra(EXTRA_CALLER_NAME) ?: "Social-Bari user",
                    intent.getBooleanExtra(EXTRA_VIDEO, false)
                )
                onDispose { manager.close() }
            }
            SocialBariTheme {
                if (state is SocialBariCallState.Idle) {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                } else {
                    SocialBariWebRtcCallDialog(manager,
                        onAccept = {
                            val video = (state as? SocialBariCallState.Incoming)?.video == true
                            val needed = mutableListOf(Manifest.permission.RECORD_AUDIO)
                            if (video) needed.add(Manifest.permission.CAMERA)
                            val missing = needed.filter { ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED }
                            if (missing.isEmpty()) manager.acceptIncoming(callId) else permissions.launch(missing.toTypedArray())
                        },
                        onReject = { manager.rejectIncoming(callId); finish() },
                        onHangUp = { manager.endCall(); finish() })
                }
            }
        }
    }
    companion object {
        const val EXTRA_CALL_ID = "socialbari.call_id"
        const val EXTRA_CONVERSATION_ID = "socialbari.conversation_id"
        const val EXTRA_CALLER_NAME = "socialbari.caller_name"
        const val EXTRA_VIDEO = "socialbari.video"
    }
}
""")

m = manifest.read_text()
if "android.permission.USE_FULL_SCREEN_INTENT" not in m:
    m = m.replace('    <uses-permission android:name="android.permission.CAMERA" />',
                  '    <uses-permission android:name="android.permission.CAMERA" />\n    <uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT" />')
if "IncomingCallActivity" not in m:
    marker = '        <service\n            android:name=".data.firebase.SocialBariMessagingService"'
    entry = '''        <activity
            android:name=".ui.messenger.IncomingCallActivity"
            android:excludeFromRecents="true"
            android:exported="false"
            android:launchMode="singleTop"
            android:showWhenLocked="true"
            android:turnScreenOn="true" />
'''
    if marker not in m: raise SystemExit("Manifest FCM service anchor missing")
    m = m.replace(marker, entry + marker, 1)
manifest.write_text(m)

checks = [(manager, "/send-call"), (service, "INCOMING_CALL"), (service, "setFullScreenIntent"),
          (manifest, "IncomingCallActivity"), (activity, "SocialBariWebRtcCallDialog")]
for path, needle in checks:
    if needle not in path.read_text(): raise SystemExit(f"Background call integration failed: {needle}")
print("Integrated FCM full-screen incoming call UI and authenticated push client.")
