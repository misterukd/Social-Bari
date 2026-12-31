from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/example/MainActivity.kt"
s = main.read_text(encoding="utf-8")
nl = chr(10)

imports = [
    ("import android.Manifest", "package com.example"),
    ("import android.content.pm.PackageManager", "import android.Manifest"),
    ("import android.os.Build", "import android.content.pm.PackageManager"),
    ("import android.app.NotificationManager", "import android.os.Build"),
    ("import android.provider.Settings", "import android.app.NotificationManager"),
    ("import androidx.activity.compose.rememberLauncherForActivityResult", "import androidx.activity.compose.setContent"),
    ("import androidx.activity.result.contract.ActivityResultContracts", "import androidx.activity.compose.rememberLauncherForActivityResult"),
    ("import androidx.core.content.ContextCompat", "import androidx.activity.result.contract.ActivityResultContracts"),
    ("import androidx.compose.material3.AlertDialog", "import androidx.compose.material3.CircularProgressIndicator"),
    ("import androidx.compose.material3.TextButton", "import androidx.compose.material3.Text"),
    ("import androidx.compose.runtime.setValue", "import androidx.compose.runtime.getValue"),
]
for imp, anchor in imports:
    if imp not in s:
        if anchor not in s:
            raise SystemExit("Missing MainActivity import anchor: " + anchor)
        s = s.replace(anchor, anchor + nl + imp, 1)

anchor = (
    "    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()"
    + nl + nl + "    LaunchedEffect(firebaseUser.uid) {"
)
lines = [
    "    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()",
    "    var showFullScreenAccessPrompt by remember(firebaseUser.uid) { mutableStateOf(false) }",
    "    val notificationPermissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->",
    "        if (granted && Build.VERSION.SDK_INT >= 34) {",
    "            val manager = context.getSystemService(NotificationManager::class.java)",
    "            showFullScreenAccessPrompt = manager != null && !manager.canUseFullScreenIntent()",
    "        }",
    "    }",
    "",
    "    LaunchedEffect(firebaseUser.uid) {",
    "        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {",
    "            val prefs = context.getSharedPreferences(\"socialbari_delivery_permissions\", android.content.Context.MODE_PRIVATE)",
    "            if (!prefs.getBoolean(\"notification_prompted\", false)) {",
    "                prefs.edit().putBoolean(\"notification_prompted\", true).apply()",
    "                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)",
    "            }",
    "        } else if (Build.VERSION.SDK_INT >= 34) {",
    "            val manager = context.getSystemService(NotificationManager::class.java)",
    "            showFullScreenAccessPrompt = manager != null && !manager.canUseFullScreenIntent()",
    "        }",
    "    }",
    "",
    "    if (showFullScreenAccessPrompt && Build.VERSION.SDK_INT >= 34) {",
    "        AlertDialog(onDismissRequest = { showFullScreenAccessPrompt = false },",
    "            title = { Text(\"Enable incoming call screen\") },",
    "            text = { Text(\"Allow Social Bari to use full-screen call alerts when the app is not open. Status-bar call alerts remain available if you skip this.\") },",
    "            confirmButton = { TextButton(onClick = {",
    "                showFullScreenAccessPrompt = false",
    "                runCatching { context.startActivity(Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT).apply {",
    "                    data = android.net.Uri.parse(\"package:\" + context.packageName)",
    "                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)",
    "                }) }",
    "            }) { Text(\"Open settings\") } },",
    "            dismissButton = { TextButton(onClick = { showFullScreenAccessPrompt = false }) { Text(\"Later\") } }",
    "        )",
    "    }",
    "",
    "    LaunchedEffect(firebaseUser.uid) {",
]
replacement = nl.join(lines)
if anchor not in s:
    raise SystemExit("AuthenticatedSessionHost permission insertion anchor missing")
s = s.replace(anchor, replacement, 1)
for needle in [
    "notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)",
    "canUseFullScreenIntent()",
    "Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT",
    "socialbari_delivery_permissions",
    "import androidx.compose.runtime.setValue",
    "import androidx.core.content.ContextCompat",
]:
    if needle not in s:
        raise SystemExit("Background delivery permission integration missing: " + needle)
main.write_text(s, encoding="utf-8")
print("Verified first-session notification permission and Android 14 full-screen call access prompt.")
