from pathlib import Path
import sys

root = Path(sys.argv[1])
toml = root / "gradle/libs.versions.toml"
s = toml.read_text()
if 'firebase-functions = { group = "com.google.firebase", name = "firebase-functions" }' not in s:
    anchor = 'firebase-firestore = { group = "com.google.firebase", name = "firebase-firestore" }'
    if anchor not in s:
        raise SystemExit("Firebase catalog anchor missing")
    s = s.replace(anchor, anchor + '\nfirebase-functions = { group = "com.google.firebase", name = "firebase-functions" }', 1)
    toml.write_text(s)

gradle = root / "app/build.gradle.kts"
s = gradle.read_text()
if 'implementation(libs.firebase.functions)' not in s:
    anchor = '  implementation(libs.firebase.firestore)'
    if anchor not in s:
        raise SystemExit("Firebase dependency anchor missing")
    s = s.replace(anchor, anchor + '\n  implementation(libs.firebase.functions)', 1)
    gradle.write_text(s)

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
    addition = anchor + '''
        MenuShortcutItem(
            route = SocialBariRoutes.ADMIN_CONTROL,
            title = "Admin Control",
            subtitle = "Users, staff roles and dashboard",
            icon = Icons.Rounded.Shield,
            tint = MaterialTheme.colorScheme.primary
        ),'''
    if anchor not in s:
        raise SystemExit("Menu shortcut anchor missing")
    s = s.replace(anchor, addition, 1)
    menu.write_text(s)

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
    addition = anchor + '''
                    composable(SocialBariRoutes.ADMIN_CONTROL) {
                        AdminControlScreen(onBack = { navController.popBackStack() })
                    }'''
    if anchor not in s:
        raise SystemExit("MainActivity route anchor missing")
    s = s.replace(anchor, addition, 1)
main.write_text(s)
print("Admin Control Android integration patches applied.")
