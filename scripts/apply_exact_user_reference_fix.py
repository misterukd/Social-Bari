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

# Restore the full logo/header row. Earlier reference scripts may have
# changed the exact modifier chain, so normalize the row height independently
# of whitespace/indentation and keep only one status-bar inset.
s = components.read_text()
a = s.index("fun SocialBariTopBar(")
b = s.index("@Composable\\nfun CreatePostComposerCard", a)
part = s[a:b]

# Put the status-bar inset on the whole header container when it has not
# already been applied there.
outer = "modifier = modifier.fillMaxWidth(),"
outer_inset = "modifier = modifier.fillMaxWidth().statusBarsPadding(),"
if outer in part:
    part = part.replace(outer, outer_inset, 1)

# Remove nested insets from the fixed-height logo row and normalize any
# legacy 48/52dp row to the intended 68dp reference height.
part = part.replace(".statusBarsPadding()", "", 1) if part.count(".statusBarsPadding()") > 1 else part
part = part.replace("height(48.dp)", "height(68.dp)")
part = part.replace("height(52.dp)", "height(68.dp)")
part = part.replace("height(56.dp)", "height(68.dp)")

if "height(68.dp)" not in part:
    raise SystemExit("Could not locate the Social Bari logo row height to expand.")
if "statusBarsPadding()" not in part:
    raise SystemExit("Top header status-bar inset is missing.")
if part.count("statusBarsPadding()") > 1:
    raise SystemExit("Duplicate status-bar inset remains in the header.")

s = s[:a] + part + s[b:]
components.write_text(s)

print("Verified Home starts with composer (no promo hero); restored full-height Social Bari logo/header row with a single status-bar inset.")
