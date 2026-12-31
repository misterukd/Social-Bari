from pathlib import Path
import re, sys

root = Path(sys.argv[1])
profile = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"
if not profile.exists():
    raise SystemExit(f"Profile screen not found: {profile}")
s = profile.read_text(encoding="utf-8")

# Locate the profile app bar that contains both share and settings actions.
starts = [m.start() for m in re.finditer(r"TopAppBar\\s*\\(", s)]
target = None
for start in starts:
    end = s.find("\\n            )", start)
    if end < 0:
        end = min(len(s), start + 9000)
    block = s[start:end]
    if re.search(r"Share|Share\\b|IosShare|share", block, re.I) and re.search(r"Settings|settings|Tune", block):
        target = (start, end)
        break
if target is None:
    raise SystemExit("Could not safely identify the Profile header containing Share and Settings; refusing broad changes.")
start, end = target
block = s[start:end]

# Set this specific profile header to white and its text/action icons to dark neutral.
colors = """colors = androidx.compose.material3.TopAppBarDefaults.topAppBarColors(
                    containerColor = androidx.compose.ui.graphics.Color.White,
                    titleContentColor = androidx.compose.ui.graphics.Color(0xFF1C1B1F),
                    navigationIconContentColor = androidx.compose.ui.graphics.Color(0xFF1C1B1F),
                    actionIconContentColor = androidx.compose.ui.graphics.Color(0xFF1C1B1F)
                ),"""
if re.search(r"colors\\s*=", block):
    block = re.sub(r"colors\\s*=\\s*androidx\\.compose\\.material3\\.TopAppBarDefaults\\.topAppBarColors\\([\\s\\S]*?\\),", colors, block, count=1)
else:
    block = re.sub(r"TopAppBar\\s*\\(", "TopAppBar(\\n                " + colors, block, count=1)
# Explicit icon tint in this header should not retain blue.
block = re.sub(r"tint\\s*=\\s*(?:MaterialTheme\\.colorScheme\\.(?:primary|secondary|onPrimary)|Color\\(0xFF[0-9A-Fa-f]+\\))", "tint = androidx.compose.ui.graphics.Color(0xFF1C1B1F)", block)
s = s[:start] + block + s[end:]
profile.write_text(s, encoding="utf-8")
print("Profile name/share/settings header set to white with dark icons.")
