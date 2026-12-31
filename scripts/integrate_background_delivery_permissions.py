from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/example/MainActivity.kt"
source = main.read_text(encoding="utf-8")
nl = "\n"

imports = [
    "import android.Manifest",
    "import android.content.Intent",
    "import android.content.pm.PackageManager",
    "import android.os.Build",
    "import android.app.NotificationManager",
    "import android.os.PowerManager",
    "import android.provider.Settings",
    "import androidx.activity.compose.rememberLauncherForActivityResult",
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import androidx.core.content.ContextCompat",
    "import androidx.compose.runtime.getValue",
    "import androidx.compose.runtime.setValue",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
]
for imp in imports:
    if imp not in source:
        source = source.replace("package com.example\n", "package com.example\n" + imp + "\n", 1)

anchor = "    val profileState by sessionViewModel.profileState.collectAsStateWithLifecycle()"
if anchor not in source:
    raise SystemExit("AuthenticatedSessionHost profileState anchor missing")

start_marker = "    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START"
end_marker = "    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_END"
if start_marker in source and end_marker in source:
    a = source.index(start_marker)
    b = source.index(end_marker, a) + len(end_marker)
    source = source[:a] + source[b:]

wizard = r'''
    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START
    val permissionContext = LocalContext.current
    var showPermissionWizard by remember(firebaseUser.uid) { mutableStateOf(false) }
    var permissionStep by remember(firebaseUser.uid) { mutableStateOf(0) }
    val permissionPrefs = remember(permissionContext) {
        permissionContext.getSharedPreferences("socialbari_first_run_permissions", android.content.Context.MODE_PRIVATE)
    }
    val stepTitles = buildList {
        if (Build.VERSION.SDK_INT >= 33) add("Notifications")
        add("Microphone")
        add("Camera")
        add("Contacts")
        add("Location")
        add("Chat Heads")
        add("Full-screen calls")
        add("Background battery access")
        add("Autostart")
    }
    val stepDescriptions = buildList {
        if (Build.VERSION.SDK_INT >= 33) add("Get alerts for new messages, calls and important Social Bari updates.")
        add("Allow microphone access for voice messages and audio/video calls.")
        add("Allow camera access for video calls and taking photos.")
        add("Allow contacts access to help you find people you know.")
        add("Allow location access for nearby features. Social Bari requests location only while you use the app.")
        add("Allow Display over other apps so Messenger Chat Heads can appear above other apps.")
        add("Allow full-screen call alerts so incoming calls can appear clearly when your phone is locked.")
        add("Open Android battery settings to reduce restrictions on background notifications and calls. Android may not allow every app to receive this exemption.")
        add("Open App info and enable Autostart if your phone provides this option. The setting varies by phone brand.")
    }
    val stepPermissions = buildList<String?> {
        if (Build.VERSION.SDK_INT >= 33) add(Manifest.permission.POST_NOTIFICATIONS)
        add(Manifest.permission.RECORD_AUDIO)
        add(Manifest.permission.CAMERA)
        add(Manifest.permission.READ_CONTACTS)
        add(Manifest.permission.ACCESS_FINE_LOCATION)
        add(null)
        add(null)
        add(null)
        add(null)
    }
    val runtimePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ ->
        permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex)
    }
    fun isPermissionGranted(permission: String): Boolean =
        ContextCompat.checkSelfPermission(permissionContext, permission) == PackageManager.PERMISSION_GRANTED

    val currentPermission = stepPermissions.getOrNull(permissionStep)
    val currentPermissionGranted = currentPermission == null || isPermissionGranted(currentPermission)
    val overlayGranted = Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(permissionContext)
    val fullScreenGranted = Build.VERSION.SDK_INT < 34 ||
        (permissionContext.getSystemService(NotificationManager::class.java)?.canUseFullScreenIntent() == true)
    val batteryOptimizationExempt = Build.VERSION.SDK_INT < 23 ||
        (permissionContext.getSystemService(PowerManager::class.java)?.isIgnoringBatteryOptimizations(permissionContext.packageName) == true)

    LaunchedEffect(firebaseUser.uid) {
        if (!permissionPrefs.getBoolean("setup_completed", false)) showPermissionWizard = true
    }
    if (showPermissionWizard && permissionStep <= stepTitles.lastIndex) {
        val stepName = stepTitles[permissionStep]
        val stepDescription = stepDescriptions[permissionStep]
        val stepProgress = permissionStep + 1
        AlertDialog(
            onDismissRequest = { },
            title = {
                Column {
                    Text("Social Bari setup", style = MaterialTheme.typography.labelLarge)
                    Spacer(Modifier.height(8.dp))
                    Text(stepName, style = MaterialTheme.typography.headlineSmall)
                    Spacer(Modifier.height(8.dp))
                    Text(stepProgress.toString() + " of " + stepTitles.size.toString(), style = MaterialTheme.typography.labelMedium)
                }
            },
            text = {
                Column {
                    androidx.compose.material3.LinearProgressIndicator(
                        progress = { stepProgress.toFloat() / stepTitles.size.toFloat() },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Spacer(Modifier.height(18.dp))
                    Text(stepDescription, style = MaterialTheme.typography.bodyLarge)
                    Spacer(Modifier.height(12.dp))
                    Text(
                        when (permissionStep) {
                            0 -> if (currentPermissionGranted) "Already allowed" else "Tap Allow to show the Android permission prompt."
                            1 -> if (currentPermissionGranted) "Already allowed" else "Microphone access is needed for voice and calls."
                            2 -> if (currentPermissionGranted) "Already allowed" else "Camera access is needed for video calls."
                            3 -> if (currentPermissionGranted) "Already allowed" else "Contacts access is optional and can be skipped."
                            4 -> if (currentPermissionGranted) "Already allowed" else "Location access is optional and can be skipped."
                            5 -> if (overlayGranted) "Already allowed" else "Android Settings will open for this access."
                            6 -> if (fullScreenGranted) "Already allowed" else "Android Settings will open for this access."
                            7 -> if (batteryOptimizationExempt) "Already allowed" else "Android Settings will open for this access."
                            else -> "Autostart is an optional phone-brand setting."
                        },
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    when (permissionStep) {
                        in 0..4 -> {
                            val permission = currentPermission
                            if (permission != null && !isPermissionGranted(permission)) runtimePermissionLauncher.launch(permission)
                            else permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex)
                        }
                        5 -> {
                            if (!overlayGranted && Build.VERSION.SDK_INT >= 23) runCatching {
                                permissionContext.startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, android.net.Uri.parse("package:" + permissionContext.packageName)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                            permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex)
                        }
                        6 -> {
                            if (!fullScreenGranted && Build.VERSION.SDK_INT >= 34) runCatching {
                                permissionContext.startActivity(Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, android.net.Uri.parse("package:" + permissionContext.packageName)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                            permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex)
                        }
                        7 -> {
                            if (!batteryOptimizationExempt && Build.VERSION.SDK_INT >= 23) runCatching {
                                permissionContext.startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, android.net.Uri.parse("package:" + permissionContext.packageName)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                            permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex)
                        }
                        else -> {
                            runCatching {
                                permissionContext.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.parse("package:" + permissionContext.packageName)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                            permissionPrefs.edit().putBoolean("setup_completed", true).apply()
                            showPermissionWizard = false
                        }
                    }
                }) {
                    Text(when (permissionStep) {
                        in 0..4 -> if (currentPermissionGranted) "Continue" else "Allow permission"
                        5 -> if (overlayGranted) "Continue" else "Open Settings"
                        6 -> if (fullScreenGranted) "Continue" else "Open Settings"
                        7 -> if (batteryOptimizationExempt) "Continue" else "Open Settings"
                        else -> "Open Autostart settings"
                    })
                }
            },
            dismissButton = {
                Row {
                    TextButton(onClick = { permissionStep = (permissionStep + 1).coerceAtMost(stepTitles.lastIndex) }) { Text("Skip") }
                    TextButton(onClick = {
                        permissionPrefs.edit().putBoolean("setup_completed", true).apply()
                        showPermissionWizard = false
                    }) { Text("Finish") }
                }
            }
        )
    }
    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_END
'''
source = source.replace(anchor, anchor + wizard, 1)

# Ensure manifest declares only the runtime permissions requested by this setup screen.
manifest = root / "app/src/main/AndroidManifest.xml"
if manifest.exists():
    m = manifest.read_text(encoding="utf-8")
    for permission in [
        "android.permission.READ_CONTACTS",
        "android.permission.ACCESS_COARSE_LOCATION",
        "android.permission.ACCESS_FINE_LOCATION",
        "android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS",
    ]:
        tag = f'<uses-permission android:name="{permission}" />'
        if permission not in m:
            m = m.replace("<manifest", "<manifest", 1)
            insert_at = m.find(">", m.find("<manifest")) + 1
            m = m[:insert_at] + "\n    " + tag + m[insert_at:]
    manifest.write_text(m, encoding="utf-8")

required = [
    "SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_START",
    "RequestMultiplePermissions()",
    "Allow app permissions together",
    "Settings.ACTION_MANAGE_OVERLAY_PERMISSION",
    "Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT",
    "Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS",
    "Settings.ACTION_APPLICATION_DETAILS_SETTINGS",
    "Manifest.permission.READ_CONTACTS",
    "Manifest.permission.ACCESS_FINE_LOCATION",
    "batteryOptimizationExempt",
    "Open App info (Autostart settings)",
    "setup_completed",
]
for item in required:
    if item not in source:
        raise SystemExit("Permission setup verification failed: " + item)

main.write_text(source, encoding="utf-8")
print("Installed single-screen first-run permission setup with one grouped Android runtime-permission request and dedicated Android special-access settings buttons.")

main.write_text(source, encoding="utf-8")
print("Installed first-run sequential permission wizard: notifications, overlay Chat Heads, full-screen calls, microphone and camera.")
