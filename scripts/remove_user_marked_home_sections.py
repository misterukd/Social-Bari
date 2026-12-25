from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")

# Remove the complete Fire / Star / Bookmark filter row from the Home feed.
home_path = root / "ui/home/HomeScreen.kt"
if not home_path.is_file():
    raise SystemExit(f"Home source missing: {home_path}")
home = home_path.read_text()
stories_at = home.index("LiveStoriesStrip(")
feed_at = home.index("when (val ui = feedState)", stories_at)
segment = home[stories_at:feed_at]

# Locate the dedicated filter item by its actions, not by a fragile line number.
needles = ("FeedSortMode.LATEST", "FeedSortMode.POPULAR", "showSavedDialog = true")
if not any(n in segment for n in needles):
    # It may already have been removed by a prior build step.
    if any(x in segment for x in ("LocalFireDepartment", "Icons.Rounded.Star", "Icons.Rounded.Bookmark")):
        raise SystemExit("Feed filter controls remain but their item boundaries are unknown.")
else:
    marker = next(n for n in needles if n in segment)
    pos = segment.index(marker)
    item_start = segment.rfind("            item {", 0, pos)
    item_end = len(segment)
    if item_start < 0:
        raise SystemExit("Could not safely locate the complete feed filter item.")
    # Confirm this item is the Fire / Star / Bookmark row before deleting it.
    candidate = segment[item_start:item_end]
    if not all(x in candidate for x in needles):
        raise SystemExit("Filter item boundary does not contain all three marked controls.")
    home = home[:stories_at + item_start] + home[stories_at + item_end:]
    home_path.write_text(home)

# Remove only the decorative gold separator/wave at the bottom of SocialBariTopBar.
components_path = root / "ui/components/SocialBariComponents.kt"
if not components_path.is_file():
    raise SystemExit(f"Shared components source missing: {components_path}")
components = components_path.read_text()
a = components.index("fun SocialBariTopBar(")
b = components.index("@Composable\nfun CreatePostComposerCard", a)
topbar = components[a:b]

# The gold strip is drawn by a Canvas in this top-bar function. Keep the
# Canvas call and its drawing lambda syntactically intact, but collapse its
# height to zero so the decorative separator is not visible.
import re
canvas_matches = list(re.finditer(r"Canvas\\((.*?)\\)\\s*\\{", topbar, re.DOTALL))
if len(canvas_matches) > 1:
    raise SystemExit(f"Expected at most one top-bar decorative Canvas, found {len(canvas_matches)}.")
if canvas_matches:
    match = canvas_matches[0]
    args = match.group(1)
    args_new, n = re.subn(r"\\.height\\(\\s*\\d+(?:\\.\\d+)?\\.dp\\s*\\)", ".height(0.dp)", args, count=1)
    if n != 1:
        raise SystemExit("Could not safely collapse the decorative header Canvas height.")
    topbar = topbar[:match.start(1)] + args_new + topbar[match.end(1):]
    components = components[:a] + topbar + components[b:]
    components_path.write_text(components)

# Fail safely if either marked section remains in the Home UI.
home_check = home_path.read_text()
stories_at = home_check.index("LiveStoriesStrip(")
feed_at = home_check.index("when (val ui = feedState)", stories_at)
remaining = home_check[stories_at:feed_at]
if any(x in remaining for x in ("FeedSortMode.LATEST", "FeedSortMode.POPULAR", "showSavedDialog = true", "Icons.Rounded.LocalFireDepartment", "Icons.Rounded.Bookmark")):
    raise SystemExit("One or more Fire / Star / Bookmark controls remain in the stories-to-feed section.")
topbar_check = components_path.read_text()
a = topbar_check.index("fun SocialBariTopBar(")
b = topbar_check.index("@Composable\nfun CreatePostComposerCard", a)
if re.search(r"Canvas\\(.*?\\.height\\(\\s*(?!0\\.dp)\\d+(?:\\.\\d+)?\\.dp\\s*\\)", topbar_check[a:b], re.DOTALL):
    raise SystemExit("Decorative header Canvas still has visible height.")

print("Removed the marked gold header separator and the complete Fire / Star / Bookmark filter row. Composer, Stories, posts, and bottom navigation remain unchanged.")
