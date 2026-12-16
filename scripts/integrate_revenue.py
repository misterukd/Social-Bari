from pathlib import Path
import sys

root = Path(sys.argv[1])
app = root / "app"
src = app / "src/main/java/com/example"
(src / "ui/subscription").mkdir(parents=True, exist_ok=True)
(src / "ui/admin").mkdir(parents=True, exist_ok=True)
(src / "ui/subscription/SubscriptionScreen.kt").write_text(Path("build_assets/SubscriptionScreen.kt").read_text())
(src / "ui/admin/AdminRevenueScreen.kt").write_text(Path("build_assets/AdminRevenueScreen.kt").read_text())

routes = src / "ui/navigation/SocialBariRoutes.kt"
s = routes.read_text()
if "const val SUBSCRIPTION = " not in s:
    s = s.replace('    const val ADMIN_CONTROL = "admin_control"', '    const val ADMIN_CONTROL = "admin_control"\n    const val SUBSCRIPTION = "subscription"', 1)
routes.write_text(s)

menu = src / "ui/tabs/MainTabScreens.kt"
s = menu.read_text()
if "route = SocialBariRoutes.SUBSCRIPTION" not in s:
    # Add an always-visible subscription shortcut immediately before Admin Control.
    anchor = "        AdminControlMenuShortcut(),"
    item = '''        MenuShortcutItem(
            route = SocialBariRoutes.SUBSCRIPTION,
            title = "Subscribe",
            subtitle = "Get the verified blue badge",
            icon = Icons.Rounded.VerifiedUser,
            tint = MaterialTheme.colorScheme.primary
        ),
        AdminControlMenuShortcut(),'''
    if anchor not in s:
        raise SystemExit("Admin menu shortcut insertion point missing")
    s = s.replace(anchor, item, 1)
    if "import androidx.compose.material.icons.rounded.VerifiedUser" not in s:
        s = s.replace("import androidx.compose.material.icons.rounded.Storefront", "import androidx.compose.material.icons.rounded.Storefront\nimport androidx.compose.material.icons.rounded.VerifiedUser", 1)
menu.write_text(s)

main = src / "MainActivity.kt"
s = main.read_text()
if "import com.example.ui.subscription.SubscriptionScreen" not in s:
    s = s.replace("import com.example.ui.admin.AdminControlScreen", "import com.example.ui.admin.AdminControlScreen\nimport com.example.ui.admin.AdminRevenueScreen\nimport com.example.ui.subscription.SubscriptionScreen", 1)
if 'composable(SocialBariRoutes.SUBSCRIPTION)' not in s:
    anchor = '''                    composable(SocialBariRoutes.ADMIN_CONTROL) {
                        AdminControlScreen(onBack = { navController.popBackStack() })
                    }'''
    replacement = anchor + '''
                    composable(SocialBariRoutes.SUBSCRIPTION) {
                        SubscriptionScreen(onBack = { navController.popBackStack() })
                    }
                    composable("admin_revenue") {
                        AdminRevenueScreen(onBack = { navController.popBackStack() })
                    }'''
    if anchor not in s:
        raise SystemExit("MainActivity admin route insertion point missing")
    s = s.replace(anchor, replacement, 1)
    # Route existing Admin Control menu destination to the focused Subscription/Monetization dashboard.
    s = s.replace("AdminControlScreen(onBack = { navController.popBackStack() })", "AdminRevenueScreen(onBack = { navController.popBackStack() })", 1)
main.write_text(s)

print("Subscription and Admin Revenue screens integrated into Menu and Navigation.")
