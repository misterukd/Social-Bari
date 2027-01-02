from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
main = java / "MainActivity.kt"
gate = java / "ui/messenger/IncomingCallAccessGate.kt"
manifest = root / "app/src/main/AndroidManifest.xml"

if not main.is_file() or not manifest.is_file():
    raise SystemExit("MainActivity or AndroidManifest is missing")

gate.parent.mkdir(parents=True, exist_ok=True)
gate.write_text(r'''package com.example.ui.messenger

import android.Manifest
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.google.firebase.auth.FirebaseAuth

@Composable
fun IncomingCallAccessGate() {
    val context = LocalContext.current
    val uid = FirebaseAuth.getInstance().currentUser?.uid.orEmpty()
    val lifecycleOwner = LocalLifecycleOwner.current
    var refresh by remember(uid) { mutableIntStateOf(0) }
    var dismissed by remember(uid) { mutableStateOf(false) }

    DisposableEffect(lifecycleOwner, uid) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) refresh += 1
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    val notificationsPermissionGranted = remember(refresh, uid) {
        Build.VERSION.SDK_INT < 33 ||
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) ==
            PackageManager.PERMISSION_GRANTED
    }
    val notificationsEnabled = remember(refresh, uid) {
        NotificationManagerCompat.from(context).areNotificationsEnabled()
    }
    val fullScreenAllowed = remember(refresh, uid) {
        Build.VERSION.SDK_INT < 34 ||
            context.getSystemService(NotificationManager::class.java).canUseFullScreenIntent()
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { refresh += 1 }

    val needsNotificationAccess = !notificationsPermissionGranted || !notificationsEnabled
    val needsFullScreenAccess = !fullScreenAllowed

    if (uid.isNotBlank() && !dismissed && (needsNotificationAccess || needsFullScreenAccess)) {
        AlertDialog(
            onDismissRequest = { dismissed = true },
            title = { Text("Enable Social Bari call alerts") },
            text = {
                Text(
                    "To receive calls while Social Bari is closed and to show the call screen when your phone is locked, allow notifications and full-screen call access."
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    when {
                        !notificationsPermissionGranted && Build.VERSION.SDK_INT >= 33 -> {
                            permissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                        }
                        !notificationsEnabled -> {
                            val settingsIntent = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                                putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            runCatching { context.startActivity(settingsIntent) }
                                .onFailure {
                                    context.startActivity(
                                        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                            Uri.parse("package:" + context.packageName))
                                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                    )
                                }
                        }
                        needsFullScreenAccess && Build.VERSION.SDK_INT >= 34 -> {
                            val fullScreenIntent = Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT).apply {
                                data = Uri.parse("package:" + context.packageName)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            runCatching { context.startActivity(fullScreenIntent) }
                                .onFailure {
                                    context.startActivity(
                                        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                            Uri.parse("package:" + context.packageName))
                                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                    )
                                }
                        }
                    }
                }) { Text("Enable now") }
            },
            dismissButton = {
                TextButton(onClick = { dismissed = true }) { Text("Later") }
            }
        )
    }
}
''', encoding="utf-8")

source = main.read_text(encoding="utf-8")
import_line = "import com.example.ui.messenger.IncomingCallAccessGate"
if import_line not in source:
    anchor = "package com.example\n"
    if anchor not in source:
        raise SystemExit("MainActivity package anchor missing")
    source = source.replace(anchor, anchor + "\n" + import_line + "\n", 1)

call_anchor = "                SocialBariRoot(\n"
if "IncomingCallAccessGate()" not in source:
    if call_anchor not in source:
        raise SystemExit("SocialBariRoot insertion anchor missing")
    source = source.replace(call_anchor, "                IncomingCallAccessGate()\n" + call_anchor, 1)
main.write_text(source, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
for permission in ("android.permission.POST_NOTIFICATIONS", "android.permission.USE_FULL_SCREEN_INTENT"):
    tag = f'<uses-permission android:name="{permission}" />'
    if permission not in m:
        insert_at = m.find(">", m.find("<manifest")) + 1
        m = m[:insert_at] + "\n    " + tag + m[insert_at:]
manifest.write_text(m, encoding="utf-8")

checks = [
    (gate, "canUseFullScreenIntent()"),
    (gate, "ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT"),
    (gate, "POST_NOTIFICATIONS"),
    (main, "IncomingCallAccessGate()"),
    (manifest, "android.permission.USE_FULL_SCREEN_INTENT"),
]
for path, marker in checks:
    if marker not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"Incoming-call access gate verification failed: {path.name}: {marker}")
print("PASS: signed-in users are prompted for notification and Android 14+ full-screen call access when missing.")
