from pathlib import Path

project = Path("source/socialbari_work")
main_activity = project / "app/src/main/java/com/example/MainActivity.kt"
if not main_activity.is_file():
    raise SystemExit(f"MainActivity.kt not found: {main_activity}")
s = main_activity.read_text(encoding="utf-8")

imports = [
    "import androidx.compose.runtime.CompositionLocalProvider",
    "import androidx.compose.ui.platform.LocalDensity",
    "import androidx.compose.ui.unit.Density",
]
for imp in imports:
    if imp not in s:
        lines = s.splitlines(keepends=True)
        last_import = max(i for i, line in enumerate(lines) if line.startswith("import "))
        lines.insert(last_import + 1, imp + "\n")
        s = "".join(lines)

box_marker = "BoxWithConstraints(modifier = Modifier.fillMaxSize()) {"
row_marker = "Row(modifier = Modifier.fillMaxSize()) {"
if s.count(box_marker) != 1 or s.count(row_marker) != 1:
    raise SystemExit("Could not uniquely locate the Social Bari app shell layout.")
if "socialBariBaseDensity" in s:
    print("Compact UI density already applied.")
    raise SystemExit(0)

box_at = s.index(box_marker)
row_at = s.index(row_marker, box_at)
use_rail_at = s.index("val useRail = maxWidth >= 600.dp", box_at)
if use_rail_at > row_at:
    raise SystemExit("Unexpected app shell structure: useRail appears after the main Row.")

open_at = s.index("{", row_at)
depth = 0
i = open_at
state = "code"
row_close = None
while i < len(s):
    ch = s[i]
    nxt = s[i + 1] if i + 1 < len(s) else ""
    if state == "code":
        if ch == "/" and nxt == "/":
            state = "line_comment"; i += 2; continue
        if ch == "/" and nxt == "*":
            state = "block_comment"; i += 2; continue
        if s.startswith('"""', i):
            state = "triple_string"; i += 3; continue
        if ch == '"':
            state = "string"; i += 1; continue
        if ch == "'":
            state = "char"; i += 1; continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                row_close = i + 1
                break
    elif state == "line_comment":
        if ch == "\n": state = "code"
    elif state == "block_comment":
        if ch == "*" and nxt == "/": state = "code"; i += 2; continue
    elif state == "triple_string":
        if s.startswith('"""', i): state = "code"; i += 3; continue
    elif state == "string":
        if ch == "\\": i += 2; continue
        if ch == '"': state = "code"
    elif state == "char":
        if ch == "\\": i += 2; continue
        if ch == "'": state = "code"
    i += 1

if row_close is None:
    raise SystemExit("Could not find the end of the app shell Row.")

provider = """
        val socialBariBaseDensity = LocalDensity.current
        CompositionLocalProvider(
            LocalDensity provides Density(
                density = socialBariBaseDensity.density,
                fontScale = socialBariBaseDensity.fontScale * 0.92f
            )
        ) {
"""
s = s[:row_at] + provider + s[row_at:row_close] + "\n        }" + s[row_close:]

if s.count("CompositionLocalProvider(") != 1 or s.count("fontScale = socialBariBaseDensity.fontScale * 0.92f") != 1:
    raise SystemExit("Facebook-like font scale validation failed.")
if "density = socialBariBaseDensity.density," not in s:
    raise SystemExit("Layout/icon density must remain unchanged.")

main_activity.write_text(s, encoding="utf-8")
print("Applied Facebook-like 92% text scale only; layout, icons, touch targets and navigation density remain unchanged.")
