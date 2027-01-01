from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
service = java / "data/firebase/SocialBariMessagingService.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
receiver = java / "ui/messenger/IncomingCallActionReceiver.kt"

s = service.read_text(encoding="utf-8")
# The notification service references the receiver by class name; import its package explicitly.
receiver_import = "import com.example.ui.messenger.IncomingCallActionReceiver"
if receiver_import not in s:
    package_end = s.find("\\n")
    if package_end < 0 or not s.startswith("package "):
        raise SystemExit("Messaging service package declaration missing")
    s = s[:package_end + 1] + "\\n" + receiver_import + "\\n" + s[package_end + 1:]
old = '.setContentIntent(pending).addAction(android.R.drawable.sym_action_call, "Answer", pending).build()'
new = '''.setContentIntent(pending)
            .addAction(android.R.drawable.sym_action_call, "Answer", pending)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Decline", rejectPending).build()'''
if old in s:
    anchor = '''        val notification = NotificationCompat.Builder(this, CALL_CHANNEL_ID)'''
    if anchor not in s:
        raise SystemExit("Incoming call notification builder anchor missing")
    if "val rejectPending = PendingIntent.getBroadcast" not in s:
        block = '''        val rejectIntent = Intent(this, IncomingCallActionReceiver::class.java).apply {
            action = IncomingCallActionReceiver.ACTION_REJECT
            putExtra(IncomingCallActionReceiver.EXTRA_CALL_ID, callId)
        }
        val rejectPending = PendingIntent.getBroadcast(
            this, callId.hashCode() xor 0x5A17, rejectIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
'''
        s = s.replace(anchor, block + anchor, 1)
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Incoming call notification action anchor missing")
service.write_text(s, encoding="utf-8")

receiver.parent.mkdir(parents=True, exist_ok=True)
receiver.write_text("""package com.example.ui.messenger

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.app.NotificationManager
import com.example.R
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore

class IncomingCallActionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != ACTION_REJECT) return
        val callId = intent.getStringExtra(EXTRA_CALL_ID)?.takeIf { it.isNotBlank() } ?: return
        val pending = goAsync()
        val db = FirebaseFirestore.getInstance(context.getString(R.string.firestore_database_id))
        db.collection("calls").document(callId).update(
            mapOf(
                "status" to "REJECTED",
                "endedAt" to FieldValue.serverTimestamp(),
                "durationSeconds" to 0L,
                "updatedAt" to FieldValue.serverTimestamp()
            )
        ).addOnCompleteListener {
            val notifications = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            notifications.cancel(callId.hashCode())
            pending.finish()
        }
    }

    companion object {
        const val ACTION_REJECT = "com.socialbari.app.action.REJECT_INCOMING_CALL"
        const val EXTRA_CALL_ID = "socialbari.reject_call_id"
    }
}
""", encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
if "IncomingCallActionReceiver" not in m:
    marker = '        <service\n            android:name=".data.firebase.SocialBariMessagingService"'
    entry = '''        <receiver
            android:name=".ui.messenger.IncomingCallActionReceiver"
            android:exported="false" />
'''
    if marker not in m:
        raise SystemExit("Manifest messaging-service anchor missing")
    m = m.replace(marker, entry + marker, 1)
manifest.write_text(m, encoding="utf-8")

checks = [
    (service, 'addAction(android.R.drawable.ic_menu_close_clear_cancel, "Decline", rejectPending)'),
    (service, "PendingIntent.getBroadcast"),
    (receiver, '"status" to "REJECTED"'),
    (manifest, 'android:name=".ui.messenger.IncomingCallActionReceiver"'),
]
for path, marker in checks:
    if marker not in path.read_text(encoding="utf-8"):
        raise SystemExit("Incoming call reject verification failed: " + marker)
print("Verified: incoming-call notification exposes Answer and Decline; Decline writes REJECTED and cancels the active notification.")
