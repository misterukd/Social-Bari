from pathlib import Path
import re

root = Path("source/socialbari_work/app/src/main/java/com/example")
components = root / "ui/components/SocialBariComponents.kt"
s = components.read_text()
a = s.index("@Composable\nfun SocialBariTopBar(")
b = s.index("\n@Composable\nfun CreatePostComposerCard(", a)
new = r'''@Composable
fun SocialBariTopBar(fullName:String,photoUrl:String?,onSearchClick:()->Unit,onMessengerClick:()->Unit,onProfileClick:()->Unit,onMenuClick:()->Unit,onCreatePostClick:()->Unit,isHome:Boolean,modifier:Modifier=Modifier) {
 Surface(modifier=modifier.fillMaxWidth().statusBarsPadding(),color=Color.White,tonalElevation=0.dp,shadowElevation=0.dp) {
  Row(modifier=Modifier.fillMaxWidth().height(56.dp).padding(horizontal=10.dp),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(8.dp)) {
   if (isHome) {
    IconButton(onClick=onMenuClick,modifier=Modifier.size(42.dp).testTag("topbar_menu_button")) { Icon(Icons.Rounded.Menu,contentDescription="Menu",tint=Color(0xFF050505),modifier=Modifier.size(30.dp)) }
    Text("Feed",modifier=Modifier.weight(1f),style=MaterialTheme.typography.headlineMedium,color=Color(0xFF050505),fontWeight=FontWeight.Bold,maxLines=1)
    IconButton(onClick=onCreatePostClick,modifier=Modifier.size(42.dp).testTag("topbar_create_button")) { Icon(Icons.Rounded.AddCircleOutline,contentDescription="Create",tint=Color(0xFF050505),modifier=Modifier.size(36.dp)) }
    IconButton(onClick=onSearchClick,modifier=Modifier.size(42.dp).testTag("topbar_search_button")) { Icon(Icons.Rounded.Search,contentDescription=stringResource(R.string.cd_search),tint=Color(0xFF050505),modifier=Modifier.size(30.dp)) }
    IconButton(onClick=onMessengerClick,modifier=Modifier.size(42.dp).testTag("topbar_messenger_button")) { MessengerBrandIcon(modifier=Modifier.size(30.dp),contentDescription=stringResource(R.string.cd_messenger)) }
   } else {
    SocialBariBrandMark(showWordmark=true,wordmarkColor=Color(0xFF050505),modifier=Modifier.weight(1f))
    IconButton(onClick=onSearchClick,modifier=Modifier.size(42.dp).testTag("topbar_search_button")) { Icon(Icons.Rounded.Search,contentDescription=stringResource(R.string.cd_search),tint=Color(0xFF050505),modifier=Modifier.size(28.dp)) }
    IconButton(onClick=onMessengerClick,modifier=Modifier.size(42.dp).testTag("topbar_messenger_button")) { MessengerBrandIcon(modifier=Modifier.size(28.dp),contentDescription=stringResource(R.string.cd_messenger)) }
    IconButton(onClick=onMenuClick,modifier=Modifier.size(42.dp).testTag("topbar_menu_button")) { Icon(Icons.Rounded.Menu,contentDescription="Menu",tint=Color(0xFF050505),modifier=Modifier.size(28.dp)) }
   }
  }
 }
}
'''
s = s[:a] + new + s[b:]
add_import = "import androidx.compose.material.icons.rounded.AddCircleOutline"
if add_import not in s:
    package_end = s.find("\n")
    if package_end < 0: raise SystemExit("Components package declaration missing")
    s = s[:package_end + 1] + add_import + "\n" + s[package_end + 1:]
# Avoid duplicate Menu imports introduced by previous UI passes.
lines=s.splitlines(); seen=set(); out=[]
for line in lines:
    if line.startswith("import ") and line in seen: continue
    if line.startswith("import "): seen.add(line)
    out.append(line)
components.write_text("\n".join(out)+"\n")

main = root / "MainActivity.kt"
m = main.read_text()
# Make the Home tab a guaranteed return-to-feed action, even from nested screens.
old_nav = """    val navigateToTab: (String) -> Unit = { route ->
        navController.navigate(route) {
            popUpTo(navController.graph.findStartDestination().id) { saveState = true }
            launchSingleTop = true
            restoreState = true
        }
    }"""
new_nav = """    val navigateToTab: (String) -> Unit = { route ->
        if (route == SocialBariRoutes.HOME) {
            // Always return to the actual Home destination; do not restore a stale
            // saved tab stack that can leave the user on another screen.
            navController.navigate(SocialBariRoutes.HOME) {
                popUpTo(navController.graph.findStartDestination().id) {
                    inclusive = false
                    saveState = false
                }
                launchSingleTop = true
                restoreState = false
            }
        } else {
            navController.navigate(route) {
                popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                launchSingleTop = true
                restoreState = true
            }
        }
    }"""
if old_nav not in m: raise SystemExit("Existing navigateToTab block not found exactly; refusing unsafe patch")
m = m.replace(old_nav, new_nav, 1)
if "route == SocialBariRoutes.HOME" not in m or "restoreState = false" not in m:
    raise SystemExit("Home navigation guard verification failed")
# Six Facebook-style bottom destinations: Reels, Feed, Friends, Dashboard, Alerts, Menu/Profile entry.
start = m.index("    val tabs = listOf(")
end = m.index("\n    )", start) + 6
tabs = '''    val tabs = listOf(
        MainNavTab(SocialBariRoutes.VIDEO,R.string.nav_video,Icons.Rounded.OndemandVideo,Icons.Outlined.OndemandVideo),
        MainNavTab(SocialBariRoutes.HOME,R.string.nav_home,Icons.Rounded.Home,Icons.Outlined.Home),
        MainNavTab(SocialBariRoutes.FRIENDS,R.string.nav_friends,Icons.Rounded.People,Icons.Outlined.PeopleOutline),
        MainNavTab(SocialBariRoutes.DASHBOARD,R.string.nav_dashboard,Icons.Rounded.Dashboard,Icons.Outlined.Dashboard),
        MainNavTab(SocialBariRoutes.NOTIFICATIONS,R.string.nav_notifications,Icons.Rounded.Notifications,Icons.Outlined.Notifications),
        MainNavTab(SocialBariRoutes.MENU,R.string.nav_menu,Icons.Rounded.AccountCircle,Icons.Outlined.AccountCircle)
    )'''
m = m[:start] + tabs + m[end:]
# Add the account-circle vector imports only once.
if "import androidx.compose.material.icons.rounded.AccountCircle" not in m:
    m = m.replace("import androidx.compose.material.icons.rounded.Home", "import androidx.compose.material.icons.rounded.AccountCircle\nimport androidx.compose.material.icons.rounded.Home",1)
if "import androidx.compose.material.icons.outlined.AccountCircle" not in m:
    m = m.replace("import androidx.compose.material.icons.outlined.Home", "import androidx.compose.material.icons.outlined.AccountCircle\nimport androidx.compose.material.icons.outlined.Home",1)
# Match the Facebook reference bottom bar: white surface, six icon-only slots, blue selected state.
m = m.replace('label = { Text(label) },', 'label = null,')
m = m.replace('containerColor = MaterialTheme.colorScheme.primaryContainer,', 'containerColor = Color.White,')
m = m.replace('selectedIconColor = MaterialTheme.colorScheme.onSecondaryContainer', 'selectedIconColor = Color(0xFF0866FF)')
m = m.replace('selectedTextColor = MaterialTheme.colorScheme.secondary', 'selectedTextColor = Color(0xFF0866FF)')
m = m.replace('indicatorColor = MaterialTheme.colorScheme.secondaryContainer', 'indicatorColor = Color.Transparent')
m = m.replace('unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant', 'unselectedIconColor = Color(0xFF606770)')
m = m.replace('unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant', 'unselectedTextColor = Color(0xFF606770)')
# Keep bottom bar white and icons/text Facebook-grey/blue; no legacy gold.
m = m.replace("selectedIconColor = Color(0xFF5B3C00)", "selectedIconColor = Color(0xFF0866FF)")
m = m.replace("selectedTextColor = Color(0xFF5B3C00)", "selectedTextColor = Color(0xFF0866FF)")
m = m.replace("indicatorColor = Color(0xFFFFE9A0)", "indicatorColor = Color.Transparent")
# Remove fixed 72dp/48dp legacy bar heights.
m = m.replace("modifier = Modifier.height(72.dp),", "modifier = Modifier,")
m = m.replace("modifier = Modifier.height(48.dp),", "modifier = Modifier,")
main.write_text(m)

home = root / "ui/home/HomeScreen.kt"
h = home.read_text()
# Home feed starts flush under the white app bar, then composer, stories, and feed.
h = h.replace("contentPadding = PaddingValues(start = 8.dp, top = 8.dp, end = 8.dp, bottom = 10.dp)", "contentPadding = PaddingValues(start = 0.dp, top = 0.dp, end = 0.dp, bottom = 0.dp)")
h = h.replace("verticalArrangement = Arrangement.spacedBy(12.dp)", "verticalArrangement = Arrangement.spacedBy(0.dp)", 1)
home.write_text(h)

# Compress the oversized story cards to the compact Facebook-style story strip.
stories = root / "ui/stories/StoriesComponents.kt"
st = stories.read_text()
story_before = st
for old, new in [
    ("Modifier.width(116.dp).height(210.dp)", "Modifier.width(72.dp).height(142.dp)"),
    (".height(158.dp)", ".height(104.dp)"),
    (".height(58.dp)", ".height(38.dp)"),
    ("Modifier.offset(y=(-12).dp).size(34.dp)", "Modifier.offset(y=(-8).dp).size(30.dp)"),
    ("Modifier.offset(y=(-5).dp)", "Modifier.offset(y=(-3).dp)"),
    ("padding(vertical=10.dp)", "padding(vertical=6.dp)")
]:
    st = st.replace(old, new)
if st == story_before:
    raise SystemExit("Story card layout anchors were not found; refusing a no-op UI patch.")
if "Modifier.width(72.dp).height(142.dp)" not in st or ".height(104.dp)" not in st:
    raise SystemExit("Compact story-card verification failed.")
stories.write_text(st)

# Hard fail if the requested structure was not applied.
check = components.read_text()
for marker in ['Text("Feed"', 'topbar_create_button', 'topbar_search_button', 'topbar_messenger_button', 'Color.White']:
    if marker not in check: raise SystemExit("Home header verification failed: " + marker)
if m.count("MainNavTab(") < 6: raise SystemExit("Six bottom navigation destinations were not installed")
if "R.string.nav_profile" in m: raise SystemExit("Undefined nav_profile string resource remains")
if "R.string.nav_menu" not in m: raise SystemExit("Existing Menu destination resource missing")
print("Verified Facebook-reference Home header, six bottom destinations, and flush feed spacing.")


# Final release correction: keep story cards at a readable Facebook-like size and
# make Android system bars blend with the white Facebook-style app chrome.
stories = root / "ui/stories/StoriesComponents.kt"
st = stories.read_text()
story_replacements = [
    ("Modifier.width(72.dp).height(142.dp)", "Modifier.width(112.dp).height(200.dp)"),
    (".height(104.dp)", ".height(150.dp)"),
    (".height(38.dp)", ".height(50.dp)"),
]
for old, new in story_replacements:
    if old not in st:
        raise SystemExit("Final story sizing anchor missing: " + old)
    st = st.replace(old, new, 1)
if "Modifier.width(112.dp).height(200.dp)" not in st:
    raise SystemExit("Facebook-like story size verification failed")
stories.write_text(st)

theme_path = root / "core/designsystem/Theme.kt"
theme = theme_path.read_text()
old_bars = """                WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = false
                if (!darkTheme) {
                    window.statusBarColor = android.graphics.Color.rgb(7, 54, 168)
                    window.navigationBarColor = android.graphics.Color.rgb(5, 22, 70)
                }"""
new_bars = """                val barsController = WindowCompat.getInsetsController(window, view)
                barsController.isAppearanceLightStatusBars = !darkTheme
                barsController.isAppearanceLightNavigationBars = !darkTheme
                if (!darkTheme) {
                    window.statusBarColor = android.graphics.Color.WHITE
                    window.navigationBarColor = android.graphics.Color.WHITE
                    if (android.os.Build.VERSION.SDK_INT >= 29) {
                        window.isStatusBarContrastEnforced = false
                        window.isNavigationBarContrastEnforced = false
                    }
                }"""
if old_bars not in theme:
    raise SystemExit("System-bar color block missing; refusing to silently skip the fix")
theme = theme.replace(old_bars, new_bars, 1)
theme_path.write_text(theme)

# Release assertions are deliberately blocking: an APK must not be produced
# when the key home chrome or system-bar requirements were not applied.
main = (root / "MainActivity.kt").read_text()
components = (root / "ui/components/SocialBariComponents.kt").read_text()
for marker in [
    'Text("Feed"',
    'topbar_create_button',
    'topbar_search_button',
    'topbar_messenger_button',
]:
    if marker not in components:
        raise SystemExit("Home top-bar verification failed: " + marker)
if main.count("MainNavTab(") < 6:
    raise SystemExit("Six functional bottom navigation destinations are missing")
if "label = null" not in main or "Color(0xFF0866FF)" not in main:
    raise SystemExit("Icon-only Facebook-style bottom navigation colors were not applied")
if "isAppearanceLightStatusBars = !darkTheme" not in theme or "isAppearanceLightNavigationBars = !darkTheme" not in theme:
    raise SystemExit("Light system-bar icon verification failed")
print("PASS: story sizing, six-tab home navigation, top-bar actions, and white Android system bars verified.")
