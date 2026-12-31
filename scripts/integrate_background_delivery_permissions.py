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
    val permissionPrefs = remember(permissionContext) {
        permissionContext.getSharedPreferences("socialbari_first_run_permissions", android.content.Context.MODE_PRIVATE)
    }
    val runtimePermissions = remember {
        buildList {
            if (Build.VERSION.SDK_INT >= 33) add(Manifest.permission.POST_NOTIFICATIONS)
            add(Manifest.permission.RECORD_AUDIO)
            add(Manifest.permission.CAMERA)
            add(Manifest.permission.READ_CONTACTS)
            add(Manifest.permission.ACCESS_COARSE_LOCATION)
            add(Manifest.permission.ACCESS_FINE_LOCATION)
        }
    }
    val runtimePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { _ -> }

    fun isPermissionGranted(permission: String): Boolean =
        ContextCompat.checkSelfPermission(permissionContext, permission) == PackageManager.PERMISSION_GRANTED

    val runtimePermissionSummary = remember {
        "Notifications • Microphone • Camera • Contacts • Location"
    }
    val overlayGranted = Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(permissionContext)
    val fullScreenGranted = Build.VERSION.SDK_INT < 34 ||
        (permissionContext.getSystemService(NotificationManager::class.java)?.canUseFullScreenIntent() == true)
    val batteryOptimizationExempt = Build.VERSION.SDK_INT < 23 ||
        (permissionContext.getSystemService(PowerManager::class.java)?.isIgnoringBatteryOptimizations(permissionContext.packageName) == true)

    LaunchedEffect(firebaseUser.uid) {
        if (!permissionPrefs.getBoolean("setup_completed", false)) showPermissionWizard = true
    }

    if (showPermissionWizard) {
        AlertDialog(
            onDismissRequest = { },
            title = { Text("Set up Social Bari permissions") },
            text = {
                Column {
                    Text("Allow the permissions needed for Messenger, calls, friends, posts, video and nearby features.")
                    Spacer(Modifier.height(10.dp))
                    Text("App permissions: $runtimePermissionSummary")
                    Text("Special access: Display over other apps (Chat Heads), Full-screen call alerts and Battery Optimization exemption for reliable background delivery.")
                    Text("Background Autostart: open App info and enable Autostart if your phone provides that option. The exact switch depends on the phone brand.")
                    Spacer(Modifier.height(8.dp))
                    Text("Photos and videos: Android Photo Picker will let you select media without granting broad storage access.")
                    Spacer(Modifier.height(8.dp))
                    Text("You can skip any permission. Features that need a declined permission may not work until you enable it.")
                }
            },
            confirmButton = {
                Column {
                    TextButton(onClick = {
                        val missing = runtimePermissions.filterNot { isPermissionGranted(it) }
                        if (missing.isNotEmpty()) runtimePermissionLauncher.launch(missing.toTypedArray())
                    }) { Text("Allow app permissions together") }
                    TextButton(onClick = {
                        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(permissionContext)) {
                            runCatching {
                                permissionContext.startActivity(Intent(
                                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                    android.net.Uri.parse("package:" + permissionContext.packageName)
                                ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                        }
                    }) { Text(if (overlayGranted) "Chat Heads access: Allowed" else "Allow Chat Heads (Settings)") }
                    TextButton(onClick = {
                        if (Build.VERSION.SDK_INT >= 34 && !fullScreenGranted) {
                            runCatching {
                                permissionContext.startActivity(Intent(
                                    Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT,
                                    android.net.Uri.parse("package:" + permissionContext.packageName)
                                ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                        }
                    }) { Text(if (fullScreenGranted) "Full-screen calls: Allowed" else "Allow full-screen calls (Settings)") }
                    TextButton(onClick = {
                        if (Build.VERSION.SDK_INT >= 23 && !batteryOptimizationExempt) {
                            runCatching {
                                permissionContext.startActivity(Intent(
                                    Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                                    android.net.Uri.parse("package:" + permissionContext.packageName)
                                ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                        }
                    }) { Text(if (batteryOptimizationExempt) "Background battery access: Allowed" else "Allow background battery access (Settings)") }
                    TextButton(onClick = {
                        runCatching {
                            permissionContext.startActivity(Intent(
                                Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                android.net.Uri.parse("package:" + permissionContext.packageName)
                            ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                        }
                    }) { Text("Open App info (Autostart settings)") }
                    TextButton(onClick = {
                        permissionPrefs.edit().putBoolean("setup_completed", true).apply()
                        showPermissionWizard = false
                    }) { Text("Continue to Social Bari") }
                    TextButton(onClick = {
                        permissionPrefs.edit().putBoolean("setup_completed", true).apply()
                        showPermissionWizard = false
                    }) { Text("Skip for now") }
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
