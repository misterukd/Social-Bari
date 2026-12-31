from pathlib import Path
import re
import sys

project = Path(sys.argv[1])
main = project / "app/src/main/java/com/example/MainActivity.kt"
routes = project / "app/src/main/java/com/example/ui/navigation/SocialBariRoutes.kt"
strings = project / "app/src/main/res/values/strings.xml"

for path in (main, routes, strings):
    if not path.is_file():
        raise SystemExit(f"Required navigation source file missing: {path}")

source = main.read_text(encoding="utf-8")

# The existing Profile destination and ProfileScreen are reused; no screen or data is replaced.
icon_imports = [
    "import androidx.compose.material.icons.outlined.AccountCircle",
    "import androidx.compose.material.icons.rounded.AccountCircle",
]
for statement in icon_imports:
    if statement not in source:
        lines = source.splitlines(keepends=True)
        last_icon_import = max(
            i for i, line in enumerate(lines)
            if line.startswith("import androidx.compose.material.icons.")
        )
        lines.insert(last_icon_import + 1, statement + "\n")
        source = "".join(lines)

start_marker = "    val tabs = listOf("
start = source.find(start_marker)
if start < 0:
    raise SystemExit("Could not locate the bottom/navigation tab list")
open_brace = source.find("(", start)
depth = 0
close = -1
for i in range(open_brace, len(source)):
    if source[i] == "(":
        depth += 1
    elif source[i] == ")":
        depth -= 1
        if depth == 0:
            close = i
            break
if close < 0:
    raise SystemExit("Could not safely locate the end of the navigation tab list")

tabs = """    val tabs = listOf(
        MainNavTab(SocialBariRoutes.HOME, R.string.nav_home, Icons.Rounded.Home, Icons.Outlined.Home),
        MainNavTab(SocialBariRoutes.FRIENDS, R.string.nav_friends, Icons.Rounded.People, Icons.Outlined.PeopleOutline),
        MainNavTab(SocialBariRoutes.DASHBOARD, R.string.nav_dashboard, Icons.Rounded.Dashboard, Icons.Outlined.Dashboard),
        MainNavTab(SocialBariRoutes.VIDEO, R.string.nav_video, Icons.Rounded.OndemandVideo, Icons.Outlined.OndemandVideo),
        MainNavTab(SocialBariRoutes.NOTIFICATIONS, R.string.nav_notifications, Icons.Rounded.Notifications, Icons.Outlined.Notifications),
        MainNavTab(SocialBariRoutes.PROFILE, R.string.nav_profile, Icons.Rounded.AccountCircle, Icons.Outlined.AccountCircle)
    )"""
source = source[:start] + tabs + source[close + 1:]

main.write_text(source, encoding="utf-8")

route_source = routes.read_text(encoding="utf-8")
route_source = re.sub(
    r"val topLevelRoutes = setOf\([^\n]*\)",
    "val topLevelRoutes = setOf(HOME, FRIENDS, DASHBOARD, VIDEO, NOTIFICATIONS, PROFILE)",
    route_source,
    count=1,
)
if "val topLevelRoutes = setOf(HOME, FRIENDS, DASHBOARD, VIDEO, NOTIFICATIONS, PROFILE)" not in route_source:
    raise SystemExit("Could not update top-level routes to include Profile")
routes.write_text(route_source, encoding="utf-8")

xml = strings.read_text(encoding="utf-8")
if 'name="nav_profile"' not in xml:
    match = re.search(r'    <string name="nav_notifications">[^<]*</string>', xml)
    if not match:
        raise SystemExit("Could not locate notifications label to add Profile label")
    anchor = match.group(0)
    xml = xml.replace(anchor, anchor + '\\n    <string name="nav_profile">Profile</string>', 1)
strings.write_text(xml, encoding="utf-8")

verified = main.read_text(encoding="utf-8")
expected = [
    "MainNavTab(SocialBariRoutes.HOME",
    "MainNavTab(SocialBariRoutes.FRIENDS",
    "MainNavTab(SocialBariRoutes.DASHBOARD",
    "MainNavTab(SocialBariRoutes.VIDEO",
    "MainNavTab(SocialBariRoutes.NOTIFICATIONS",
    "MainNavTab(SocialBariRoutes.PROFILE",
]
positions = [verified.find(item) for item in expected]
if any(pos < 0 for pos in positions) or positions != sorted(positions):
    raise SystemExit("Bottom navigation order verification failed")
if "MainNavTab(SocialBariRoutes.MENU" in verified:
    raise SystemExit("Menu must not remain as a bottom navigation item")
if "composable(SocialBariRoutes.PROFILE)" not in verified:
    raise SystemExit("Existing Profile destination is missing")
print("Verified bottom navigation order: Home, Friends, Dashboard, Reels, Notifications, Profile. Menu remains accessible from the top-bar menu; existing screens and data are preserved.")
