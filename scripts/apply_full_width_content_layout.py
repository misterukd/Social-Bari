from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
ui = root / "app/src/main/java/com/example/ui"
if not ui.is_dir():
    raise SystemExit(f"UI source directory missing: {ui}")

changed = []
for path in sorted(ui.rglob("*.kt")):
    source = path.read_text(encoding="utf-8")
    original = source

    # Expand deliberately constrained card content columns to the available width.
    source = re.sub(
        r"Modifier\.fillMaxWidth\((?:0\.(?:9[0-9]*|8[5-9][0-9]*))\)",
        "Modifier.fillMaxWidth()",
        source,
    )

    # Tighten common insets and inter-item gaps consistently, without changing text sizes.
    for old, new in (
        (".padding(horizontal = 16.dp, vertical = 12.dp)", ".padding(horizontal = 12.dp, vertical = 8.dp)"),
        (".padding(horizontal = 20.dp, vertical = 16.dp)", ".padding(horizontal = 12.dp, vertical = 8.dp)"),
        (".padding(16.dp)", ".padding(horizontal = 12.dp, vertical = 8.dp)"),
        (".padding(20.dp)", ".padding(12.dp)"),
        ("Arrangement.spacedBy(16.dp)", "Arrangement.spacedBy(8.dp)"),
        ("Arrangement.spacedBy(12.dp)", "Arrangement.spacedBy(8.dp)"),
    ):
        source = source.replace(old, new)

    if source != original:
        path.write_text(source, encoding="utf-8")
        changed.append(str(path.relative_to(ui)))

# Fail the build if any near-full-width content fraction escaped normalization.
remaining = []
for path in ui.rglob("*.kt"):
    source = path.read_text(encoding="utf-8")
    if re.search(r"Modifier\.fillMaxWidth\(0\.(?:9[0-9]*|8[5-9][0-9]*)\)", source):
        remaining.append(str(path.relative_to(ui)))
if remaining:
    raise SystemExit("Fractional content width remains: " + ", ".join(remaining))

print(f"Applied compact, full-width layout pass to {len(changed)} UI files.")
print("\n".join(changed))
