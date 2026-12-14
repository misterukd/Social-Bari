from pathlib import Path
import sys

root = Path(sys.argv[1])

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
    addition = anchor + '''\n        MenuShortcutItem(
            route = SocialBariRoutes.ADMIN_CONTROL,
            title = "Admin Control",
            subtitle = "Users, reports, staff and audit",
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
    addition = anchor + '''\n                    composable(SocialBariRoutes.ADMIN_CONTROL) {
                        AdminControlScreen(onBack = { navController.popBackStack() })
                    }'''
    if anchor not in s:
        raise SystemExit("MainActivity route anchor missing")
    s = s.replace(anchor, addition, 1)
    main.write_text(s)

print("Spark-compatible Admin Control Android integration patches applied.")
