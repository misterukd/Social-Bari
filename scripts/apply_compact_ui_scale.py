from pathlib import Path

project = Path("source/socialbari_work")
type_file = project / "app/src/main/java/com/example/core/designsystem/Type.kt"
if not type_file.is_file():
    raise SystemExit(f"Typography source not found: {type_file}")

# Use the app's Material typography tokens so common text sizes and weights
# stay consistent across screens. Do not change density, layout, icons or touch targets.
type_file.write_text("""package com.example.core.designsystem

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

private val SocialSans = FontFamily.Default

fun socialBariTypography(isBengali: Boolean = false): Typography {
    return Typography(
        displayLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 30.sp, lineHeight = 36.sp),
        headlineMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 24.sp, lineHeight = 30.sp),
        headlineSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 20.sp, lineHeight = 26.sp),
        titleLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 18.sp, lineHeight = 24.sp),
        titleMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 22.sp),
        titleSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 20.sp),
        bodyLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 16.sp, lineHeight = 22.sp),
        bodyMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 14.sp, lineHeight = 20.sp),
        bodySmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 12.sp, lineHeight = 16.sp),
        labelLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 20.sp),
        labelMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Medium, fontSize = 12.sp, lineHeight = 16.sp),
        labelSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Medium, fontSize = 11.sp, lineHeight = 14.sp)
    )
}
""", encoding="utf-8")

s = type_file.read_text(encoding="utf-8")
required = [
    "bodyLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 16.sp",
    "bodyMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 14.sp",
    "titleLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 18.sp",
    "titleMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 16.sp",
    "labelLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 14.sp",
]
missing = [marker for marker in required if marker not in s]
if missing:
    raise SystemExit("Typography size/weight verification failed: " + ", ".join(missing))
print("Applied Facebook-inspired text hierarchy: 16sp body, 14sp secondary body, 18-24sp bold headings, semibold titles/labels. Device font scaling and all layout dimensions remain unchanged.")
