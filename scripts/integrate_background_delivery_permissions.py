from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/example/MainActivity.kt"
source = main.read_text(encoding="utf-8")
nl = "\n"

imports = [
    "import android.Manifest",
    "import android.content.pm.PackageManager",
    "import android.os.Build",
    "import android.app.NotificationManager",
    "import android.provider.Settings",
    "import androidx.activity.compose.rememberLauncherForActivityResult",
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import androidx.core.content.ContextCompat",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
    "import androidx.compose.runtime.setValue",
    "import androidx.compose.runtime.setValue",
]
for imp in imports:
    if imp not in source:
        source = source.replace("package com.example\n", "package com.example\n" + imp + "\n", 1)

anchor = "    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()"
if anchor not in source:
    raise SystemExit("AuthenticatedSessionHost profileState anchor missing")

# Remove any previous version of this permission wizard before inserting the current one.
start_marker = "    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START"
end_marker = "    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_END"
if start_marker in source and end_marker in source:
    a = source.index(start_marker)
    b = source.index(end_marker, a) + len(end_marker)
    source = source[:a] + source[b:]

wizard = r'''
    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START
    val permissionContext = LocalContext.current
    var permissionStep by remember(firebaseUser.uid) { mutableStateOf(0) }
    var showPermissionWizard by remember(firebaseUser.uid) { mutableStateOf(false) }
    val permissionPrefs = remember(permissionContext) {
        permissionContext.getSharedPreferences("socialbari_first_run_permissions", android.content.Context.MODE_PRIVATE)
    }
    val permissionItems = remember {
        listOf("notifications", "chat_head", "full_screen_call", "microphone", "camera")
    }
    val runtimePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ ->
        permissionStep += 1
    }

    fun permissionGranted(key: String): Boolean = when (key) {
        "notifications" -> Build.VERSION.SDK_INT < 33 ||
            ContextCompat.checkSelfPermission(permissionContext, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        "chat_head" -> Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(permissionContext)
        "full_screen_call" -> Build.VERSION.SDK_INT < 34 ||
            (permissionContext.getSystemService(NotificationManager::class.java)?.canUseFullScreenIntent() == true)
        "microphone" -> ContextCompat.checkSelfPermission(permissionContext, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        "camera" -> ContextCompat.checkSelfPermission(permissionContext, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        else -> true
    }

    LaunchedEffect(firebaseUser.uid) {
        if (!permissionPrefs.getBoolean("setup_completed", false)) {
            permissionStep = 0
            showPermissionWizard = true
        }
    }

    val currentPermissionKey = permissionItems.getOrNull(permissionStep)
    val permissionTitle = when (currentPermissionKey) {
        "notifications" -> "Allow notifications"
        "chat_head" -> "Allow floating Chat Heads"
        "full_screen_call" -> "Allow incoming call screen"
        "microphone" -> "Allow microphone"
        "camera" -> "Allow camera"
        else -> ""
    }
    val permissionDescription = when (currentPermissionKey) {
        "notifications" -> "Social Bari needs notifications to alert you about new messages, friend activity and incoming calls."
        "chat_head" -> "Allow display over other apps so Messenger Chat Heads can float above other apps. You can skip this and enable it later."
        "full_screen_call" -> "Allow full-screen notifications so an incoming audio or video call can appear while Social Bari is not open."
        "microphone" -> "Microphone access is used only when you start or answer an audio/video call or record a voice message."
        "camera" -> "Camera access is used when you start a video call or take a photo inside Social Bari."
        else -> ""
    }

    if (showPermissionWizard && currentPermissionKey != null) {
        if (permissionGranted(currentPermissionKey)) {
            LaunchedEffect(currentPermissionKey, permissionStep) { permissionStep += 1 }
        } else {
            AlertDialog(
                onDismissRequest = { permissionStep += 1 },
                title = { Text(permissionTitle) },
                text = { Text(permissionDescription + "\n\nYou can change this permission later in Android Settings.") },
                confirmButton = {
                    TextButton(onClick = {
                        when (currentPermissionKey) {
                            "notifications" -> if (Build.VERSION.SDK_INT >= 33)
                                runtimePermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                            else permissionStep += 1
                            "chat_head" -> {
                                if (Build.VERSION.SDK_INT >= 23) {
                                    runCatching {
                                        permissionContext.startActivity(Intent(
                                            Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                            android.net.Uri.parse("package:" + permissionContext.packageName)
                                        ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                                    }
                                }
                                permissionStep += 1
                            }
                            "full_screen_call" -> {
                                if (Build.VERSION.SDK_INT >= 34) {
                                    runCatching {
                                        permissionContext.startActivity(Intent(
                                            Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT,
                                            android.net.Uri.parse("package:" + permissionContext.packageName)
                                        ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                                    }
                                }
                                permissionStep += 1
                            }
                            "microphone" -> runtimePermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                            "camera" -> runtimePermissionLauncher.launch(Manifest.permission.CAMERA)
                        }
                    }) { Text("Allow / Continue") }
                },
                dismissButton = {
                    TextButton(onClick = { permissionStep += 1 }) { Text("Skip for now") }
                }
            )
        }
    } else if (showPermissionWizard && currentPermissionKey == null) {
        LaunchedEffect(firebaseUser.uid) {
            permissionPrefs.edit().putBoolean("setup_completed", true).apply()
            showPermissionWizard = false
        }
    }
    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_END
'''
source = source.replace(anchor, anchor + wizard, 1)

required = [
    "SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START",
    "Allow floating Chat Heads",
    "Settings.ACTION_MANAGE_OVERLAY_PERMISSION",
    "Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT",
    "Manifest.permission.RECORD_AUDIO",
    "Manifest.permission.CAMERA",
    "setup_completed"
]
for item in required:
    if item not in source:
        raise SystemExit("Permission wizard verification failed: " + item)

main.write_text(source, encoding="utf-8")
print("Installed first-run sequential permission wizard: notifications, overlay Chat Heads, full-screen calls, microphone and camera.")
