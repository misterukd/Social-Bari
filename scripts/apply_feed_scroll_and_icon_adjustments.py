from pathlib import Path
import re

root = Path("source/socialbari_work/app/src/main/java/com/example")
main_path = root / "MainActivity.kt"
home_path = root / "ui/home/HomeScreen.kt"
components_path = root / "ui/components/SocialBariComponents.kt"
main = main_path.read_text()
home = home_path.read_text()
components = components_path.read_text()

def add_import(source, statement):
    if statement in source:
        return source
    package = re.search(r"(?m)^package [^\n]+\n", source)
    if not package:
        raise SystemExit("Kotlin package declaration missing while adding " + statement)
    return source[:package.end()] + "\n" + statement + source[package.end():]

def matching_brace(source, open_at):
    depth = 0
    in_string = False
    escaped = False
    for i in range(open_at, len(source)):
        ch = source[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    raise SystemExit("Unbalanced Kotlin braces; refusing an unsafe scroll patch.")

# Make the Feed plus icon slightly smaller, without changing its touch target.
a = components.index("fun SocialBariTopBar(")
b = components.index("@Composable\nfun CreatePostComposerCard", a)
header = components[a:b]
if "topbar_create_button" not in header or "topbar_messenger_button" not in header:
    raise SystemExit("Expected Feed header controls were not found.")
# Match the plus icon by its dedicated test tag, not by a specific
# Material icon variant or one-line formatting.
if "topbar_create_button" not in header:
    raise SystemExit("Feed plus button test tag not found.")
plus_at = header.find("topbar_create_button")
icon_at = header.find("Icon(", plus_at)
if icon_at < 0:
    raise SystemExit("Feed plus button Icon call not found.")
# The current top-bar Icon call is formatted on one line. Restrict the
# replacement to that call and use literal matching so regex escaping or
# unrelated controls can never affect the result.
icon_end = header.find("}", icon_at)
if icon_end < 0:
    raise SystemExit("Feed plus button Icon call is not closed.")
icon_block = header[icon_at:icon_end]
if "Modifier.size(30.dp)" in icon_block:
    pass  # Already at the requested size.
elif "Modifier.size(36.dp)" in icon_block:
    icon_block = icon_block.replace("Modifier.size(36.dp)", "Modifier.size(30.dp)", 1)
    header = header[:icon_at] + icon_block + header[icon_end:]
else:
    raise SystemExit(
        "Feed plus icon size was not safely identifiable; refusing to alter another control."
    )
components = components[:a] + header + components[b:]

# Enlarge all bottom navigation artwork while keeping its tap targets and layout.
nav_start = main.find("bottomBar = {")
nav_end = main.find("NavHost(", nav_start)
if nav_start < 0 or nav_end < 0:
    raise SystemExit("Bottom navigation block not found.")
nav = main[nav_start:nav_end]
nav, nav_count = re.subn(r"Modifier\.size\(28\.dp\)", "Modifier.size(32.dp)", nav)
if nav_count < 1:
    raise SystemExit("No 28dp bottom navigation icon size found to enlarge.")
main = main[:nav_start] + nav + main[nav_end:]

# HomeScreen reports actual LazyColumn movement to the parent Scaffold.
if "onScroll: (Boolean) -> Unit" not in home:
    sig = re.search(r"(@Composable\s+fun HomeScreen\s*\()(.*?)(\)\s*\{)", home, re.S)
    if not sig:
        raise SystemExit("HomeScreen composable signature not found.")
    params = sig.group(2).rstrip()
    comma = "" if not params.strip() or params.rstrip().endswith(",") else ","
    updated = params + comma + "\n    onScroll: (Boolean) -> Unit = {},\n"
    home = home[:sig.start(2)] + updated + home[sig.end(2):]

home = add_import(home, "import androidx.compose.runtime.snapshotFlow")
home = add_import(home, "import androidx.compose.foundation.lazy.rememberLazyListState")
# Locate the first LazyColumn belonging to HomeScreen.
home_start = home.index("fun HomeScreen(")
lazy_at = home.find("LazyColumn(", home_start)
if lazy_at < 0:
    raise SystemExit("HomeScreen LazyColumn not found.")
lazy_open = lazy_at + len("LazyColumn(")
lazy_close = matching_brace(home, home.index("{", lazy_open)) if "{" in home[lazy_open:] else -1
# Insert list state at the start of HomeScreen's body, once.
body_open = home.index("{", home.index(")", home_start))
if "val feedListState = rememberLazyListState()" not in home[body_open:lazy_at]:
    home = home[:body_open+1] + """
    val feedListState = rememberLazyListState()
    LaunchedEffect(feedListState) {
        var previousPosition = 0
        snapshotFlow { feedListState.firstVisibleItemIndex * 100000 + feedListState.firstVisibleItemScrollOffset }
            .collect { position ->
                if (position <= 0) {
                    onScroll(false)
                } else if (position > previousPosition) {
                    onScroll(true)
                } else if (position < previousPosition) {
                    onScroll(false)
                }
                previousPosition = position
            }
    }
""" + home[body_open+1:]
# Recompute first LazyColumn after insertion and attach the state.
lazy_at = home.find("LazyColumn(", home.index("fun HomeScreen("))
lazy_open = lazy_at + len("LazyColumn(")
if "state = feedListState" not in home[lazy_open:lazy_open+500]:
    home = home[:lazy_open] + "\n        state = feedListState," + home[lazy_open:]
home = add_import(home, "import kotlinx.coroutines.flow.collect")

# Parent holds header visibility and receives scroll direction from HomeScreen.
if "var homeTopBarVisible by remember" not in main:
    anchor = "var createPostRequest by remember"
    pos = main.find(anchor)
    if pos < 0:
        raise SystemExit("MainActivity state anchor for createPostRequest not found.")
    line_end = main.find("\n", pos)
    main = main[:line_end+1] + "    var homeTopBarVisible by remember { mutableStateOf(true) }\n" + main[line_end+1:]

# Add the scroll callback to the HomeScreen destination call.
call_at = main.find("HomeScreen(")
if call_at < 0:
    raise SystemExit("HomeScreen destination call not found in MainActivity.")
open_at = call_at + len("HomeScreen")
close_at = matching_brace(main, main.index("(", open_at))
call = main[call_at:close_at+1]
if "onScroll =" not in call:
    call = call[:-1] + "\n                        onScroll = { scrollingDown -> homeTopBarVisible = !scrollingDown }\n                    )"
    main = main[:call_at] + call + main[close_at+1:]

# Animate the whole topBar slot out of layout while scrolling down, so content
# can use the released space; it returns when the user scrolls upward.
main = add_import(main, "import androidx.compose.animation.AnimatedVisibility")
topbar_at = main.find("topBar = {")
if topbar_at < 0:
    raise SystemExit("Scaffold topBar slot not found.")
brace_at = main.find("{", topbar_at)
topbar_close = matching_brace(main, brace_at)
body = main[brace_at+1:topbar_close]
if "AnimatedVisibility(visible = currentRoute != SocialBariRoutes.HOME || homeTopBarVisible)" not in body:
    if "SocialBariTopBar(" not in body:
        raise SystemExit("SocialBariTopBar call not found inside Scaffold topBar slot.")
    wrapped = """
        AnimatedVisibility(visible = currentRoute != SocialBariRoutes.HOME || homeTopBarVisible) {
""" + body + """
        }
"""
    main = main[:brace_at+1] + wrapped + main[topbar_close:]

# Source-level assertions block a silent partial implementation.
header = components[components.index("fun SocialBariTopBar("):components.index("@Composable\nfun CreatePostComposerCard")]
if "topbar_messenger_button" not in header or "Modifier.size(30.dp)" not in header:
    raise SystemExit("Messenger header or reduced plus icon assertion failed.")
if "Modifier.size(32.dp)" not in main[main.find("bottomBar = {"):main.find("NavHost(")]:
    raise SystemExit("Larger bottom navigation icons were not applied.")
if "onScroll = { scrollingDown" not in main or "AnimatedVisibility(visible = currentRoute != SocialBariRoutes.HOME || homeTopBarVisible)" not in main:
    raise SystemExit("Top bar scroll hide/show wiring verification failed.")
if "snapshotFlow" not in home or "state = feedListState" not in home:
    raise SystemExit("Feed scroll-state reporting verification failed.")

components_path.write_text(components)
home_path.write_text(home)
main_path.write_text(main)
print("PASS: Messenger header retained; plus icon 30dp; bottom navigation icons 32dp; Feed scroll direction hides/restores the top bar.")
