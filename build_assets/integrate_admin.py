from pathlib import Path
import re
import sys

root = Path(sys.argv[1])

# The GitHub runner already installs JDK 17. Remove the optional Foojay
# resolver plugin so the build does not depend on resolving it at settings time.
settings = root / "settings.gradle.kts"
if settings.exists():
    settings_text = settings.read_text()
    settings_text, removed = re.subn(
        r'(?m)^\\s*id\\(["\\']org\\.gradle\\.toolchains\\.foojay-resolver-convention["\\']\\)\\s*version\\s*["\\']1\\.0\\.0["\\']\\s*\\n?',
        '',
        settings_text
    )
    if removed:
        settings_text = re.sub(r'(?s)plugins\\s*\\{\\s*\\}', '', settings_text, count=1)
        settings.write_text(settings_text)
        print("Removed optional Foojay resolver plugin; CI uses preinstalled JDK 17.")

routes = root / "app/src/main/java/com/example/ui/navigation/SocialBariRoutes.kt"
s = routes.read_text()
if 'const val ADMIN_CONTROL' not in s:
    anchor = '    const val MODERATION = "moderation"'
    if anchor not in s:
        raise SystemExit("Route anchor missing")
    s = s.replace(anchor, anchor + '\n    const val ADMIN_CONTROL = "admin_control"', 1)
    routes.write_text(s)

menu = root / "app/src/main/java/com/example/ui/tabs/MainTabScreens.kt"
s = menu.read_text()
if 'route = SocialBariRoutes.ADMIN_CONTROL' not in s:
    anchor = '''        MenuShortcutItem(
            route = SocialBariRoutes.MODERATION,
            title = stringResource(R.string.menu_moderation),
            subtitle = stringResource(R.string.menu_moderation_desc),
            icon = Icons.Rounded.Shield,
            tint = MaterialTheme.colorScheme.secondary
        ),'''
    addition = anchor + '''\n        AdminControlMenuShortcut(),'''
    if anchor not in s:
        raise SystemExit("Menu shortcut anchor missing")
    s = s.replace(anchor, addition, 1)
    menu.write_text(s)

# Show Admin Control only to the fixed Owner or active ADMIN/MODERATOR accounts.
menu_text = menu.read_text()
if "private fun AdminControlMenuShortcut()" not in menu_text:
    menu_text += '''

@androidx.compose.runtime.Composable
private fun AdminControlMenuShortcut() {
    val uid = com.google.firebase.auth.FirebaseAuth.getInstance().currentUser?.uid
    val allowed = androidx.compose.runtime.remember(uid) {
        androidx.compose.runtime.mutableStateOf(uid == "gQ2eobETkpPdnNtP0UU18XBMag43")
    }
    androidx.compose.runtime.LaunchedEffect(uid) {
        if (!uid.isNullOrBlank() && uid != "gQ2eobETkpPdnNtP0UU18XBMag43") {
            com.google.firebase.firestore.FirebaseFirestore.getInstance()
                .collection("admins").document(uid).get()
                .addOnSuccessListener { doc ->
                    allowed.value = doc.getBoolean("active") == true &&
                        doc.getString("role") in listOf("ADMIN", "MODERATOR")
                }
                .addOnFailureListener { allowed.value = false }
        }
    }
    if (allowed.value) {
        MenuShortcutItem(
            route = SocialBariRoutes.ADMIN_CONTROL,
            title = "Admin Control",
            subtitle = "Users, reports, staff and audit",
            icon = Icons.Rounded.Shield,
            tint = MaterialTheme.colorScheme.primary
        )
    }
}
'''
    menu.write_text(menu_text)

main = root / "app/src/main/java/com/example/MainActivity.kt"
s = main.read_text()
if 'import com.example.ui.admin.AdminControlScreen' not in s:
    anchor = 'import com.example.ui.auth.AuthScreen'
    if anchor not in s:
        raise SystemExit("MainActivity import anchor missing")
    s = s.replace(anchor, 'import com.example.ui.admin.AdminControlScreen\n' + anchor, 1)
if 'composable(SocialBariRoutes.ADMIN_CONTROL)' not in s:
    anchor = '''                    composable(SocialBariRoutes.MODERATION) {
                        ModerationDashboardScreen(
                            viewModel = commerceModerationViewModel,
                            onBack = { navController.popBackStack() }
                        )
                    }'''
    addition = anchor + '''\n                    composable(SocialBariRoutes.ADMIN_CONTROL) {
                        AdminControlScreen(onBack = { navController.popBackStack() })
                    }'''
    if anchor not in s:
        raise SystemExit("MainActivity route anchor missing")
    s = s.replace(anchor, addition, 1)
    main.write_text(s)

print("Spark-compatible Admin Control Android integration patches applied.")
