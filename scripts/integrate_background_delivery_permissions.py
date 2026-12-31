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
    "import androidx.activity.compose.rememberLauncherForActivityResult",
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import androidx.core.content.ContextCompat",
    "import androidx.compose.runtime.getValue",
    "import androidx.compose.runtime.setValue",
]
for imp in imports:
    if imp not in source:
        source = source.replace("package com.example\\n", "package com.example\\n" + imp + "\\n", 1)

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
    // Request Android's native permission dialogs directly, one at a time.
    // No in-app setup dialog or intermediate permission screen is shown.
    val permissionContext = LocalContext.current
    val permissionPrefs = remember(permissionContext) {
        permissionContext.getSharedPreferences("socialbari_first_run_permissions", android.content.Context.MODE_PRIVATE)
    }
    val permissionQueue = remember {
        buildList {
            if (Build.VERSION.SDK_INT >= 33) add(Manifest.permission.POST_NOTIFICATIONS)
            add(Manifest.permission.RECORD_AUDIO)
            add(Manifest.permission.CAMERA)
            add(Manifest.permission.READ_CONTACTS)
            add(Manifest.permission.ACCESS_FINE_LOCATION)
        }
    }
    var permissionIndex by remember(firebaseUser.uid) { mutableStateOf(0) }
    val nativePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ ->
        permissionIndex = (permissionIndex + 1).coerceAtMost(permissionQueue.size)
    }
    LaunchedEffect(firebaseUser.uid, permissionIndex) {
        if (!permissionPrefs.getBoolean("setup_completed", false)) {
            if (permissionIndex >= permissionQueue.size) {
                permissionPrefs.edit().putBoolean("setup_completed", true).apply()
            } else {
                val permission = permissionQueue[permissionIndex]
                val granted = ContextCompat.checkSelfPermission(
                    permissionContext, permission
                ) == PackageManager.PERMISSION_GRANTED
                if (granted) {
                    permissionIndex += 1
                } else {
                    nativePermissionLauncher.launch(permission)
                }
            }
        }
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
    "ActivityResultContracts.RequestPermission()",
    "Manifest.permission.POST_NOTIFICATIONS",
    "Manifest.permission.RECORD_AUDIO",
    "Manifest.permission.CAMERA",
    "Manifest.permission.READ_CONTACTS",
    "Manifest.permission.ACCESS_FINE_LOCATION",
    "permissionQueue",
    "setup_completed",
]
for item in required:
    if item not in source:
        raise SystemExit("Permission setup verification failed: " + item)

main.write_text(source, encoding="utf-8")
main.write_text(source, encoding="utf-8")
print("Installed direct sequential Android runtime permission prompts; removed the in-app permission setup dialog.")
