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
    "import android.provider.Settings",
    "import android.net.Uri",
    "import androidx.activity.compose.rememberLauncherForActivityResult",
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import androidx.core.content.ContextCompat",
    "import androidx.compose.runtime.getValue",
    "import androidx.compose.runtime.setValue",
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
    var specialAccessStep by remember(firebaseUser.uid) { mutableStateOf(0) }
    var specialAccessInFlight by remember(firebaseUser.uid) { mutableStateOf(false) }
    val specialAccessLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) {
        specialAccessInFlight = false
        specialAccessStep = (specialAccessStep + 1).coerceAtMost(2)
    }
    val nativePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ ->
        permissionIndex = (permissionIndex + 1).coerceAtMost(permissionQueue.size)
    }
    LaunchedEffect(firebaseUser.uid, permissionIndex, specialAccessStep, specialAccessInFlight) {
        if (!permissionPrefs.getBoolean("setup_completed", false)) {
            if (permissionIndex < permissionQueue.size) {
                val permission = permissionQueue[permissionIndex]
                val granted = ContextCompat.checkSelfPermission(
                    permissionContext, permission
                ) == PackageManager.PERMISSION_GRANTED
                if (granted) {
                    permissionIndex += 1
                } else {
                    nativePermissionLauncher.launch(permission)
                }
            } else if (!specialAccessInFlight && specialAccessStep == 0) {
                if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(permissionContext)) {
                    specialAccessInFlight = true
                    specialAccessLauncher.launch(
                        android.content.Intent(
                            Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                            android.net.Uri.parse("package:" + permissionContext.packageName)
                        )
                    )
                } else {
                    specialAccessStep = 1
                }
            } else if (!specialAccessInFlight && specialAccessStep == 1) {
                if (Build.VERSION.SDK_INT >= 34 &&
                    !permissionContext.getSystemService(android.app.NotificationManager::class.java).canUseFullScreenIntent()
                ) {
                    specialAccessInFlight = true
                    specialAccessLauncher.launch(
                        android.content.Intent(
                            Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT,
                            android.net.Uri.parse("package:" + permissionContext.packageName)
                        )
                    )
                } else {
                    specialAccessStep = 2
                }
            } else if (!specialAccessInFlight && specialAccessStep >= 2) {
                permissionPrefs.edit().putBoolean("setup_completed", true).apply()
            }
        }
    }
    // SOCIAL_BARI_FIRST_RUN_PERMISSION_WIZARD_END
'''
source = source.replace(anchor, anchor + wizard, 1)


# Preserve the five-second incoming-message preview AND create the persistent Chat Head.
# The preview card is transient; the draggable bubble and unread badge must remain after it fades.
overlay = root / "app/src/main/java/com/example/ui/messenger/ChatHeadOverlayService.kt"
if overlay.exists():
    overlay_source = overlay.read_text(encoding="utf-8")
    old_start = '''            if (intent?.getBooleanExtra("showMessagePreview", false) == true) {
                val count = intent.getIntExtra("unreadCount", ChatHeadOverlayController.unreadCount(this, incomingId))
                updateUnreadBadge(incomingId, count)
                showMessagePreview(incomingId, incomingTitle, incomingPhoto, intent.getStringExtra("messagePreview").orEmpty())
            } else {'''
    new_start = '''            if (intent?.getBooleanExtra("showMessagePreview", false) == true) {
                val count = intent.getIntExtra("unreadCount", ChatHeadOverlayController.unreadCount(this, incomingId))
                conversationId = incomingId
                conversationTitle = incomingTitle
                photoUrl = incomingPhoto
                updateUnreadBadge(incomingId, count)
                // Create/update the persistent bubble first; the preview is an additional five-second card.
                showBubble()
                showMessagePreview(incomingId, incomingTitle, incomingPhoto, intent.getStringExtra("messagePreview").orEmpty())
            } else {'''
    if old_start in overlay_source:
        overlay_source = overlay_source.replace(old_start, new_start, 1)
    elif new_start not in overlay_source:
        raise SystemExit("Could not safely locate incoming preview branch; refusing broad Chat Head changes")
    if '.putExtra("showMessagePreview", true)' not in overlay_source:
        raise SystemExit("Five-second incoming-message preview flag is missing")
    if "showBubble()\n                showMessagePreview(" not in overlay_source:
        raise SystemExit("Persistent bubble plus transient preview verification failed")
    overlay.write_text(overlay_source, encoding="utf-8")

# Keep message notifications in the notification shade until the user dismisses them.
messaging = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
if messaging.exists():
    msg = messaging.read_text(encoding="utf-8")
    msg = msg.replace('''            .setAutoCancel(true)
            .setContentIntent(pendingIntent)''', '''            .setAutoCancel(false)
            .setContentIntent(pendingIntent)''', 1)
    if '.setAutoCancel(false)' not in msg:
        raise SystemExit("Persistent message-notification setting was not applied")
    messaging.write_text(msg, encoding="utf-8")

# Surface token-sync failures in logs instead of silently hiding FCM registration errors.
repo_file = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
if repo_file.exists():
    repo_source = repo_file.read_text(encoding="utf-8")
    old_catch = '''        } catch (_: Exception) {
        }
    }

    suspend fun deleteOwnAccount'''
    new_catch = '''        } catch (error: Exception) {
            android.util.Log.w("SocialBariFCM", "Could not sync the signed-in account FCM token", error)
        }
    }

    suspend fun deleteOwnAccount'''
    if old_catch in repo_source:
        repo_source = repo_source.replace(old_catch, new_catch, 1)
    repo_file.write_text(repo_source, encoding="utf-8")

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
    "ACTION_MANAGE_OVERLAY_PERMISSION",
    "ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT",
    "canUseFullScreenIntent()",
]
for item in required:
    if item not in source:
        raise SystemExit("Permission setup verification failed: " + item)

main.write_text(source, encoding="utf-8")
print("Installed direct sequential Android runtime permission prompts; removed the in-app permission setup dialog.")
