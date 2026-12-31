from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
BLUE_TOKEN = re.compile(
    r"Color\\.Blue|BariBlue|colorScheme\\.primary|"
    r"Color\\(0xFF(?:[0-9A-Fa-f]{2}){3}\\)"
)

def is_blue(expr):
    if re.search(r"Color\\.Blue|BariBlue|colorScheme\\.primary", expr):
        return True
    for value in re.findall(r"Color\\(0xFF([0-9A-Fa-f]{6})\\)", expr):
        red, green, blue = (int(value[i:i+2], 16) for i in (0, 2, 4))
        if blue >= 128 and blue > red * 1.12 and blue > green * 1.04:
            return True
    return False

def call_end(source, open_pos):
    depth = 0
    quote = None
    escaped = False
    for i in range(open_pos, len(source)):
        ch = source[i]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("Unclosed Compose call")

def remove_blue_calls(source, pattern, property_name=None):
    removed = 0
    matches = list(re.finditer(pattern, source))
    for match in reversed(matches):
        start = match.start()
        open_pos = source.find("(", match.start(), match.end() + 1)
        if open_pos < 0:
            continue
        end = call_end(source, open_pos)
        expression = source[open_pos + 1:end - 1]
        if not is_blue(expression):
            continue
        if property_name:
            line_start = source.rfind("\\n", 0, start) + 1
            prefix = source[line_start:start]
            if not re.search(r"\\b" + re.escape(property_name) + r"\\s*=\\s*$", prefix):
                continue
            line_end = source.find("\\n", end)
            if line_end < 0:
                line_end = len(source)
            else:
                line_end += 1
            source = source[:line_start] + source[line_end:]
        else:
            source = source[:start] + source[end:]
        removed += 1
    return source, removed

changed = []
counts = {"modifier_border": 0, "border_stroke": 0, "blue_divider": 0, "text_field_border": 0}
for path in sorted(root.rglob("*.kt")):
    source = path.read_text(encoding="utf-8")
    original = source

    source, n = remove_blue_calls(source, r"\\.border\\s*\\(")
    counts["modifier_border"] += n

    source, n = remove_blue_calls(source, r"BorderStroke\\s*\\(", property_name="border")
    counts["border_stroke"] += n

    source, n = remove_blue_calls(source, r"(?:HorizontalDivider|Divider)\\s*\\(")
    counts["blue_divider"] += n

    # Text-field outlines are border strokes too. Keep label/text colors unchanged.
    lines = []
    for line in source.splitlines(keepends=True):
        match = re.search(r"((?:focused|unfocused)BorderColor)\\s*=\\s*([^,]+)", line)
        if match and is_blue(match.group(2)):
            line = line[:match.start(2)] + "Color.Transparent" + line[match.end(2):]
            counts["text_field_border"] += 1
        lines.append(line)
    source = "".join(lines)

    if source != original:
        path.write_text(source, encoding="utf-8")
        changed.append(str(path.relative_to(root)))

# Hard verification: no blue Compose border, BorderStroke, divider or text-field outline remains.
remaining = []
for path in root.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    for pattern, label in (
        (r"\\.border\\s*\\(", "Modifier.border"),
        (r"BorderStroke\\s*\\(", "BorderStroke"),
        (r"(?:HorizontalDivider|Divider)\\s*\\(", "Divider"),
    ):
        for match in re.finditer(pattern, source):
            end = call_end(source, source.find("(", match.start(), match.end() + 1))
            if is_blue(source[match.start():end]):
                remaining.append(f"{path.relative_to(root)}: {label}")
    for line_no, line in enumerate(source.splitlines(), 1):
        match = re.search(r"(?:focused|unfocused)BorderColor\\s*=\\s*([^,]+)", line)
        if match and is_blue(match.group(1)):
            remaining.append(f"{path.relative_to(root)}:{line_no}: TextField border")

if remaining:
    raise SystemExit("Blue UI borders remain: " + "; ".join(remaining[:20]))

print("Blue UI border audit passed.")
print("Removed:", counts)
print("Updated files:", len(changed))
for name in changed:
    print(" -", name)
