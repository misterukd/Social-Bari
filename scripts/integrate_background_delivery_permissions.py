from pathlib import Path
import sys
p = Path(sys.argv[1]) / "app/src/main/java/com/example/MainActivity.kt"
s = p.read_text()
imports = [
("import android.Manifest", "package com.example"),
("import android.content.pm.PackageManager", "import android.Manifest"),
("import android.os.Build", "import android.content.pm.PackageManager"),
("import android.app.NotificationManager", "import android.os.Build"),
("import android.provider.Settings", "import android.app.NotificationManager"),
("import androidx.activity.compose.rememberLauncherForActivityResult", "import androidx.activity.compose.setContent"),
("import androidx.activity.result.contract.ActivityResultContracts", "import androidx.activity.compose.rememberLauncherForActivityResult"),
("import androidx.compose.material3.AlertDialog", "import androidx.compose.material3.CircularProgressIndicator"),
("import androidx.compose.material3.TextButton", "import androidx.compose.material3.Text"),
("import androidx.compose.runtime.setValue", "import androidx.compose.runtime.getValue"),
("import androidx.core.content.ContextCompat", "import androidx.compose.ui.unit.dp"),
]
for imp, anchor in imports:
    if imp not in s:
        if anchor not in s: raise SystemExit("Missing import anchor: " + anchor)
        s = s.replace(anchor, anchor + "\n" + imp, 1)
anchor = "    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()\n\n    LaunchedEffect(firebaseUser.uid) {"
lines = [
'    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()',
'    var showFullScreenAccessPrompt by remember(firebaseUser.uid) { mutableStateOf(false) }',
'    val notificationPermissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->',
'        if (granted && Build.VERSION.SDK_INT >= 34) {',
'            val manager = context.getSystemService(NotificationManager::class.java)',
'            showFullScreenAccessPrompt = manager != null && !manager.canUseFullScreenIntent()',
'        }',
'    }',
'',
'    LaunchedEffect(firebaseUser.uid) {',
'        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {',
'            val prefs = context.getSharedPreferences("socialbari_delivery_permissions", android.content.Context.MODE_PRIVATE)',
'            if (!prefs.getBoolean("notification_prompted", false)) {',
'                prefs.edit().putBoolean("notification_prompted", true).apply()',
'                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)',
'            }',
'        } else if (Build.VERSION.SDK_INT >= 34) {',
'            val manager = context.getSystemService(NotificationManager::class.java)',
'            showFullScreenAccessPrompt = manager != null && !manager.canUseFullScreenIntent()',
'        }',
'    }',
'',
'    if (showFullScreenAccessPrompt && Build.VERSION.SDK_INT >= 34) {',
'        AlertDialog(onDismissRequest = { showFullScreenAccessPrompt = false },',
'            title = { Text("Enable incoming call screen") },',
'            text = { Text("Allow Social Bari to use full-screen call alerts when the app is not open. Status-bar call alerts remain available if you skip this.") },',
'            confirmButton = { TextButton(onClick = {',
'                showFullScreenAccessPrompt = false',
'                runCatching { context.startActivity(Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT).apply {',
'                    data = android.net.Uri.parse("package:" + context.packageName)',
'                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)',
'                }) }',
'            }) { Text("Open settings") } },',
'            dismissButton = { TextButton(onClick = { showFullScreenAccessPrompt = false }) { Text("Later") } }',
'        )',
'    }',
'',
'    LaunchedEffect(firebaseUser.uid) {'
].join("\n");
if (!s.includes(anchor)) throw new Error("AuthenticatedSessionHost insertion anchor missing");
s = s.replace(anchor, lines, 1);
for (const needle of ["POST_NOTIFICATIONS", "canUseFullScreenIntent()", "ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT", "socialbari_delivery_permissions"]) {
    if (!s.includes(needle)) throw new Error("Missing integration: " + needle);
}
p.write_text(s);
print("Verified first-run notification permission and Android 14 full-screen call access prompt.");
