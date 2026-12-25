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
    item_end = segment.find("\n            when (val ui = feedState)", 0)
    if item_start < 0 or item_end < 0:
        raise SystemExit("Could not safely locate the complete feed filter item.")
    # Confirm this item is the Fire / Star / Bookmark row before deleting it.
    candidate = segment[item_start:]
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

# The gold strip is drawn by the sole Canvas in this top-bar function.
if "Canvas(" in topbar:
    canvas_at = topbar.index("Canvas(")
    open_at = topbar.index("(", canvas_at)
    depth = 0
    in_string = False
    escaped = False
    close_at = None
    for i in range(open_at, len(topbar)):
        ch = topbar[i]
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
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                close_at = i + 1
                break
    if close_at is None:
        raise SystemExit("Header gold-wave Canvas parentheses are unbalanced.")
    line_start = topbar.rfind("\n", 0, canvas_at) + 1
    line_end = topbar.find("\n", close_at)
    if line_end < 0:
        line_end = close_at
    else:
        line_end += 1
    topbar = topbar[:line_start] + topbar[line_end:]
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
if "Canvas(" in topbar_check[a:b]:
    raise SystemExit("Decorative header separator remains in SocialBariTopBar.")

print("Removed the marked gold header separator and the complete Fire / Star / Bookmark filter row. Composer, Stories, posts, and bottom navigation remain unchanged.")
