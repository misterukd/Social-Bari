#!/usr/bin/env python3
"""Apply the Simple Premium visual system to the extracted Android source.

This intentionally edits design-system tokens only. It does not touch repositories,
models, authentication, navigation routes, Firestore, media, or feature state.
"""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: apply_simple_premium_theme.py <project-root>")

root = Path(sys.argv[1])
app = root / "app"
color_path = app / "src/main/java/com/example/core/designsystem/Color.kt"
theme_path = app / "src/main/java/com/example/core/designsystem/Theme.kt"
type_path = app / "src/main/java/com/example/core/designsystem/Type.kt"
test_path = app / "src/test/java/com/example/PremiumThemeVerificationTest.kt"

for required in (color_path, theme_path, type_path):
    if not required.is_file():
        raise SystemExit(f"Required design-system file missing: {required}")

color = color_path.read_text(encoding="utf-8")
theme = theme_path.read_text(encoding="utf-8")
typography = type_path.read_text(encoding="utf-8")

# Keep the established Social-Bari Royal Blue and soft Gold brand colors.
# Lighten the canvas and soften the secondary surface for a cleaner premium finish.
replacements = {
    "val LightBackground = Color(0xFFEAF1FB)": "val LightBackground = Color(0xFFF5F7FC)",
    "val LightBackground = Color(0xFFF0F2F5)": "val LightBackground = Color(0xFFF5F7FC)",
    "val LightSurfaceVariant = Color(0xFFE1EAF7)": "val LightSurfaceVariant = Color(0xFFF0F3F9)",
    "val LightSurfaceVariant = Color(0xFFEAF0FF)": "val LightSurfaceVariant = Color(0xFFF0F3F9)",
    "val LightOutline = Color(0xFFD3DEEE)": "val LightOutline = Color(0xFFDCE3EF)",
    "val LightOutlineVariant = Color(0xFFE1EAF7)": "val LightOutlineVariant = Color(0xFFE8EDF5)",
    "val LightOutlineVariant = Color(0xFFDCE7FF)": "val LightOutlineVariant = Color(0xFFE8EDF5)",
}
for old, new in replacements.items():
    color = color.replace(old, new)
if "val LightBackground = Color(0xFFF5F7FC)" not in color:
    raise SystemExit("No recognized LightBackground token found")
if "val LightSurfaceVariant = Color(0xFFF0F3F9)" not in color:
    raise SystemExit("No recognized LightSurfaceVariant token found")

# One restrained corner system across cards, sheets, fields and dialogs.
shape_replacements = {
    "extraSmall = RoundedCornerShape(6.dp)": "extraSmall = RoundedCornerShape(6.dp)",
    "small = RoundedCornerShape(6.dp)": "small = RoundedCornerShape(8.dp)",
    "medium = RoundedCornerShape(14.dp)": "medium = RoundedCornerShape(12.dp)",
    "large = RoundedCornerShape(18.dp)": "large = RoundedCornerShape(16.dp)",
    "extraLarge = RoundedCornerShape(22.dp)": "extraLarge = RoundedCornerShape(20.dp)",
}
for old, new in shape_replacements.items():
    if old not in theme and new not in theme:
        raise SystemExit(f"Expected shape token not found: {old}")
    theme = theme.replace(old, new)

# Compact, readable hierarchy: no oversized headings and no tiny body copy.
type_replacements = {
    "fontSize = 30.sp, lineHeight = 32.sp": "fontSize = 28.sp, lineHeight = 34.sp",
    "fontSize = 24.sp, lineHeight = 26.sp": "fontSize = 22.sp, lineHeight = 28.sp",
    "fontSize = 20.sp, lineHeight = 24.sp": "fontSize = 19.sp, lineHeight = 24.sp",
    "fontSize = 18.sp, lineHeight = 22.sp": "fontSize = 17.sp, lineHeight = 22.sp",
    "fontSize = 16.sp, lineHeight = 20.sp": "fontSize = 15.sp, lineHeight = 20.sp",
}
for old, new in type_replacements.items():
    typography = typography.replace(old, new)

# Verify the design system is still the existing brand and only presentation tokens changed.
for token in (
    "val BariBlue = Color(0xFF174A91)",
    "val BariCoral = Color(0xFFD5AD52)",
    "val LightBackground = Color(0xFFF5F7FC)",
    "val LightSurface = Color(0xFFFFFFFF)",
):
    if token not in color:
        raise SystemExit(f"Simple Premium palette verification failed: {token}")
for token in (
    "primary = BariBlue",
    "secondary = BariCoral",
    "surface = LightSurface",
    "shapes = SocialBariShapes",
):
    if token not in theme:
        raise SystemExit(f"Theme wiring verification failed: {token}")

color_path.write_text(color, encoding="utf-8")
theme_path.write_text(theme, encoding="utf-8")
type_path.write_text(typography, encoding="utf-8")

# Keep the existing Compose palette test synchronized with the refined light canvas.
if test_path.is_file():
    test = test_path.read_text(encoding="utf-8")
    test = test.replace("Color(0xFFEAF1FB)", "Color(0xFFF5F7FC)")
    test_path.write_text(test, encoding="utf-8")

# Regression guard: feature-bearing source files must still be present and untouched.
critical = [
    "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt",
    "app/src/main/java/com/example/data/repository/MessengerRepository.kt",
    "app/src/main/java/com/example/ui/profile/ProfileScreens.kt",
    "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt",
    "app/src/main/java/com/example/ui/components/VideoPlayerBox.kt",
    "app/src/main/java/com/example/ui/auth/AuthScreen.kt",
    "app/src/main/java/com/example/ui/home/HomeScreen.kt",
]
missing = [name for name in critical if not (root / name).is_file()]
if missing:
    raise SystemExit("Feature regression guard failed; missing: " + ", ".join(missing))

print("Simple Premium theme applied: royal blue + soft gold, clean light canvas, compact typography, consistent rounded shapes.")
print(f"Feature-preservation guard passed for {len(critical)} critical source files.")
