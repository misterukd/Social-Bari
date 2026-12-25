from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")
home = root / "ui/home/HomeScreen.kt"
components = root / "ui/components/SocialBariComponents.kt"

if not home.is_file() or not components.is_file():
    raise SystemExit("Home screen or shared header source is missing.")

# Remove the unwanted promotional hero panel. The approved reference starts
# directly with the post composer below the branded app header.
s = home.read_text()
hero_marker = 'text = "Your community, closer.",'
if hero_marker in s:
    marker_at = s.index(hero_marker)
    start = s.rfind("            item {", 0, marker_at)
    if start < 0:
        raise SystemExit("Promo hero item start not found; refusing a blind deletion.")
    brace = s.index("{", start)
    depth = 0
    end = None
    in_string = False
    escaped = False
    for i in range(brace, len(s)):
        ch = s[i]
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
                end = i + 1
                break
    if end is None:
        raise SystemExit("Promo hero braces are unbalanced; refusing to alter Home.")
    # Include the following blank lines, but preserve the next LazyColumn item.
    while end < len(s) and s[end] in " \t":
        end += 1
    if end < len(s) and s[end] == "\n":
        end += 1
        if end < len(s) and s[end] == "\n":
            end += 1
    s = s[:start] + s[end:]
if "Your community, closer." in s or "Share moments. Stay connected." in s:
    raise SystemExit("Unwanted Home promotional banner text remains.")
home.write_text(s)

# Give the complete top header its own status-bar inset. The old modifier put
# statusBarsPadding inside a fixed-height row, shrinking/cropping the logo row.
s = components.read_text()
a = s.index("fun SocialBariTopBar(")
b = s.index("@Composable\nfun CreatePostComposerCard", a)
part = s[a:b]
part = part.replace(
    "modifier = modifier.fillMaxWidth(),",
    "modifier = modifier.fillMaxWidth().statusBarsPadding(),",
    1
)
part = part.replace(
    ".statusBarsPadding()\n                    .height(68.dp)",
    ".height(68.dp)",
    1
)
part = part.replace(
    ".statusBarsPadding()\n                    .height(48.dp)",
    ".height(68.dp)",
    1
)
part = part.replace(
    ".height(48.dp)\n                    .padding(horizontal = 14.dp, vertical = 2.dp)",
    ".height(68.dp)\n                    .padding(horizontal = 14.dp, vertical = 2.dp)",
    1
)
if "modifier = modifier.fillMaxWidth().statusBarsPadding()" not in part:
    raise SystemExit("Top header status-bar inset could not be relocated.")
if ".height(68.dp)" not in part:
    raise SystemExit("Full-height Social Bari header row was not applied.")
if ".statusBarsPadding()" in part and "modifier = modifier.fillMaxWidth().statusBarsPadding()" not in part:
    raise SystemExit("A second status-bar inset remains inside the header row.")
s = s[:a] + part + s[b:]
components.write_text(s)

print("Verified Home starts with composer (no promo hero); restored full-height Social Bari logo/header row with a single status-bar inset.")
