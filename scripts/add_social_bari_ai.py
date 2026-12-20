from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
route = java / "ui/navigation/SocialBariRoutes.kt"
main = java / "MainActivity.kt"
menu = java / "ui/tabs/MainTabScreens.kt"
asset = Path("build_assets/SocialBariAiScreen.kt")
for path in (route, main, menu, asset):
    if not path.exists():
        raise SystemExit("Required Social Bari AI file missing: " + str(path))
screen = java / "ui/ai/SocialBariAiScreen.kt"
screen.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(asset, screen)

s = route.read_text()
if 'const val AI = "social_bari_ai"' not in s:
    anchor = '    const val DASHBOARD = "dashboard"\n'
    if anchor not in s: raise SystemExit("AI route anchor missing")
    s = s.replace(anchor, anchor + '    const val AI = "social_bari_ai"\n', 1)
route.write_text(s)

s = main.read_text()
if "import com.example.ui.ai.SocialBariAiScreen" not in s:
    anchor = "import com.example.ui.admin.AdminControlScreen\n"
    if anchor not in s: raise SystemExit("MainActivity AI import anchor missing")
    s = s.replace(anchor, "import com.example.ui.ai.SocialBariAiScreen\n" + anchor, 1)
if "composable(SocialBariRoutes.AI) { SocialBariAiScreen() }" not in s:
    anchor = "                    composable(SocialBariRoutes.DASHBOARD) {\n"
    if anchor not in s: raise SystemExit("NavHost AI destination anchor missing")
    s = s.replace(anchor, "                    composable(SocialBariRoutes.AI) { SocialBariAiScreen() }\n" + anchor, 1)
main.write_text(s)

s = menu.read_text()
if "import androidx.compose.material.icons.rounded.AutoAwesome" not in s:
    anchor = "import androidx.compose.material.icons.rounded.Event\n"
    if anchor not in s: raise SystemExit("Menu AutoAwesome import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.material.icons.rounded.AutoAwesome\n", 1)
if "route = SocialBariRoutes.AI" not in s:
    anchor = "    val shortcuts = listOfNotNull(\n"
    item = '''    val shortcuts = listOfNotNull(
        MenuShortcutItem(
            route = SocialBariRoutes.AI,
            title = "Social Bari AI",
            subtitle = "AI Chat, লেখালেখি ও অ্যাপ সহায়তা",
            icon = Icons.Rounded.AutoAwesome,
            tint = MaterialTheme.colorScheme.primary
        ),
'''
    if anchor not in s: raise SystemExit("Menu AI shortcut anchor missing")
    s = s.replace(anchor, item, 1)
menu.write_text(s)

checks = [
    (route.read_text(), 'const val AI = "social_bari_ai"'),
    (main.read_text(), "composable(SocialBariRoutes.AI) { SocialBariAiScreen() }"),
    (menu.read_text(), "route = SocialBariRoutes.AI"),
    (screen.read_text(), "FirebaseAuth.getInstance().currentUser"),
    (screen.read_text(), "social-bari-ai.mister-ukd.workers.dev/chat"),
    (screen.read_text(), "val history = messages.takeLast(12).toList()"),
]
for source, needle in checks:
    if needle not in source:
        raise SystemExit("Social Bari AI verification failed: " + needle)
print("Social Bari AI integration and authenticated chat route verified.")
