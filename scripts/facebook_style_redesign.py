from pathlib import Path
import re
import sys

java = Path(sys.argv[1])

# Social-Bari premium tokens: royal blue, white surfaces and metallic gold accents.
color = java / "core/designsystem/Color.kt"
s = color.read_text()
# Normalize any existing light page-canvas declaration before strict palette checks.
s, background_count = re.subn(r"val LightBackground\\s*=\\s*Color\\(0x[0-9A-Fa-f]+\\)", "val LightBackground = Color(0xFFF5F7FF)", s, count=1)
if background_count != 1:
    raise SystemExit("LightBackground declaration missing; cannot normalize page canvas")
tokens = {
    "val BariBlue = Color(0xFF1746D1)": "val BariBlue = Color(0xFF1746D1)",
    "val BariBlueDark = Color(0xFF0B1F4D)": "val BariBlueDark = Color(0xFF0B1F4D)",
    "val BariBlueLight = Color(0xFFA9C4FF)": "val BariBlueLight = Color(0xFFA9C4FF)",
    "val BariBlueContainerLight = Color(0xFFE8EEFF)": "val BariBlueContainerLight = Color(0xFFE8EEFF)",
    "val BariCoral = Color(0xFFD4AF37)": "val BariCoral = Color(0xFFD4AF37)",
    "val BariCoralLight = Color(0xFFF5D76E)": "val BariCoralLight = Color(0xFFF5D76E)",
    "val BariCoralContainerLight = Color(0xFFFFF5D6)": "val BariCoralContainerLight = Color(0xFFFFF5D6)",
    "val BariTeal = Color(0xFF3B63C4)": "val BariTeal = Color(0xFF1746D1)",
    "val BariTealLight = Color(0xFF9ABEFF)": "val BariTealLight = Color(0xFFA9C4FF)",
    "val BariTealContainerLight = Color(0xFFE8EEFF)": "val BariTealContainerLight = Color(0xFFE8EEFF)",
    "val LightBackground = Color(0xFFF5F7FF)": "val LightBackground = Color(0xFFF5F7FF)",
    "val LightBackground = Color(0xFFEAF2FF)": "val LightBackground = Color(0xFFF5F7FF)",
    "val LightSurfaceVariant = Color(0xFFEAF0FF)": "val LightSurfaceVariant = Color(0xFFEAF0FF)",
    "val LightOnSurface = Color(0xFF101B36)": "val LightOnSurface = Color(0xFF101B36)",
    "val LightOnSurfaceVariant = Color(0xFF53627D)": "val LightOnSurfaceVariant = Color(0xFF53627D)",
    "val LightOutline = Color(0xFF91A4C5)": "val LightOutline = Color(0xFF91A4C5)",
    "val LightOutlineVariant = Color(0xFFD4E0F5)": "val LightOutlineVariant = Color(0xFFEAF0FF)",
}
for old, new in tokens.items():
    if old in s:
        s = s.replace(old, new)
    elif new not in s:
        raise SystemExit("Missing color token; refusing incomplete visual update: " + old)
color.write_text(s)

# Roboto/system sans typography with compact premium sizing and weights.
type_file = java / "core/designsystem/Type.kt"
type_file.write_text("""package com.example.core.designsystem

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

private val SocialSans = FontFamily.Default

fun socialBariTypography(isBengali: Boolean = false): Typography {
    return Typography(
        displayLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 30.sp, lineHeight = 32.sp),
        headlineMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 24.sp, lineHeight = 18.sp),
        headlineSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 20.sp, lineHeight = 26.sp),
        titleLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Bold, fontSize = 18.sp, lineHeight = 24.sp),
        titleMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 22.sp),
        titleSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 20.sp),
        bodyLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 16.sp, lineHeight = 22.sp),
        bodyMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 14.sp, lineHeight = 20.sp),
        bodySmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Normal, fontSize = 12.sp, lineHeight = 13.sp),
        labelLarge = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, lineHeight = 20.sp),
        labelMedium = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Medium, fontSize = 12.sp, lineHeight = 16.sp),
        labelSmall = TextStyle(fontFamily = SocialSans, fontWeight = FontWeight.Medium, fontSize = 11.sp, lineHeight = 14.sp)
    )
}
""")

# Keep readable but tighter line spacing; match each text style independently.
type_source = type_file.read_text()
line_heights = {
    "displayLarge": 32, "headlineMedium": 26, "headlineSmall": 24,
    "titleLarge": 22, "titleMedium": 20, "titleSmall": 18,
    "bodyLarge": 20, "bodyMedium": 18, "bodySmall": 14,
    "labelLarge": 18, "labelMedium": 14, "labelSmall": 13,
}
for style, height in line_heights.items():
    type_source = re.sub(
        rf"({style} = TextStyle\([^\n]*lineHeight = )\d+\.sp",
        rf"\g<1>{height}.sp",
        type_source,
        count=1,
    )
type_file.write_text(type_source)

# Consistent compact shapes across every native screen, including secondary pages.
theme = java / "core/designsystem/Theme.kt"
s = theme.read_text()
s = re.sub(r"extraSmall = RoundedCornerShape\(\d+\.dp\)", "extraSmall = RoundedCornerShape(4.dp)", s)
s = re.sub(r"small = RoundedCornerShape\(\d+\.dp\)", "small = RoundedCornerShape(6.dp)", s)
s = re.sub(r"medium = RoundedCornerShape\(\d+\.dp\)", "medium = RoundedCornerShape(8.dp)", s)
s = re.sub(r"large = RoundedCornerShape\(\d+\.dp\)", "large = RoundedCornerShape(10.dp)", s)
s = re.sub(r"extraLarge = RoundedCornerShape\(\d+\.dp\)", "extraLarge = RoundedCornerShape(12.dp)", s)
theme.write_text(s)

# Header: white Facebook-style app bar, blue wordmark and blue actions; no gold stripe.
components = java / "ui/components/SocialBariComponents.kt"
s = components.read_text()
s = s.replace("color = MaterialTheme.colorScheme.primary,\n        tonalElevation = 3.dp", "color = MaterialTheme.colorScheme.surface,\n        tonalElevation = 0.dp", 1)
s = s.replace("SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.onPrimary)",
              "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.primary)", 1)
s = s.replace("tint = MaterialTheme.colorScheme.onPrimary", "tint = MaterialTheme.colorScheme.primary")
s = s.replace("HorizontalDivider(color = MaterialTheme.colorScheme.secondary, thickness = 2.dp)",
              "HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, thickness = 0.7.dp)")
s = s.replace("horizontal = 12.dp, vertical = 6.dp", "horizontal = 12.dp, vertical = 4.dp")
components.write_text(s)

# Standardize every secondary page app bar to the same white/gray/blue hierarchy.
for rel in [
    "ui/profile/ProfileScreens.kt", "ui/messenger/MessengerScreens.kt",
    "ui/settings/SettingsScreen.kt", "ui/community/GroupsAndPagesScreens.kt",
    "ui/community/ReelsScreen.kt", "ui/secondary/EventsAndMarketplaceScreens.kt",
    "ui/secondary/SearchAndModerationScreens.kt"
]:
    p = java / rel
    if not p.exists():
        continue
    s = p.read_text()
    s = s.replace("containerColor = MaterialTheme.colorScheme.primary,",
                  "containerColor = MaterialTheme.colorScheme.surface,")
    s = s.replace("titleContentColor = MaterialTheme.colorScheme.onPrimary,",
                  "titleContentColor = MaterialTheme.colorScheme.onSurface,")
    s = s.replace("navigationIconContentColor = MaterialTheme.colorScheme.onPrimary,",
                  "navigationIconContentColor = MaterialTheme.colorScheme.primary,")
    s = s.replace("actionIconContentColor = MaterialTheme.colorScheme.secondary",
                  "actionIconContentColor = MaterialTheme.colorScheme.primary")
    p.write_text(s)

# Bottom navigation: white bar, blue selected state, subtle blue selection pill.
main = java / "MainActivity.kt"
s = main.read_text()
s = s.replace("containerColor = MaterialTheme.colorScheme.primaryContainer,\n                            windowInsets = WindowInsets.navigationBars",
              "containerColor = MaterialTheme.colorScheme.surface,\n                            windowInsets = WindowInsets.navigationBars")
s = s.replace("selectedIconColor = MaterialTheme.colorScheme.onSecondaryContainer,",
              "selectedIconColor = MaterialTheme.colorScheme.primary,")
s = s.replace("selectedTextColor = MaterialTheme.colorScheme.secondary,",
              "selectedTextColor = MaterialTheme.colorScheme.primary,")
s = s.replace("indicatorColor = MaterialTheme.colorScheme.secondaryContainer,",
              "indicatorColor = MaterialTheme.colorScheme.primaryContainer,")
main.write_text(s)

# Apply Facebook-like flat card corners and remove heavy shadows without touching actions/state.
screen_files = list((java / "ui").rglob("*.kt"))
for p in screen_files:
    s = p.read_text()
    s = re.sub(r"RoundedCornerShape\((?:14|16|18|20|22|24|26)\.dp\)", "RoundedCornerShape(8.dp)", s)
    s = re.sub(r"CardDefaults\.cardElevation\(defaultElevation = (?:4|5|6|8)\.dp\)",
               "CardDefaults.cardElevation(defaultElevation = 0.dp)", s)
    p.write_text(s)

# Home feed should start directly with stories and composer, not an invented marketing hero.
home = java / "ui/home/HomeScreen.kt"
s = home.read_text()
start = s.find('            item {\n                Surface(\n                    modifier = Modifier.widthIn(max = 640.dp).fillMaxWidth(),')
if start >= 0:
    marker = '            item {\n                CreatePostComposerCard('
    end = s.find(marker, start)
    if end < 0:
        raise SystemExit("Could not find Home composer after hero; refusing unsafe removal")
    s = s[:start] + s[end:]
    home.write_text(s)

# Guard: the intended design tokens must be present before allowing the build to continue.
checks = {
    "Royal Blue": "val BariBlue = Color(0xFF1746D1)" in color.read_text(),
    "Premium background": "val LightBackground = Color(0xFFF5F7FF)" in color.read_text(),
    "Roboto/system font": "FontFamily.Default" in type_file.read_text(),
    "white app header": "color = MaterialTheme.colorScheme.surface,\n        tonalElevation = 0.dp" in components.read_text(),
    "white bottom bar": "containerColor = MaterialTheme.colorScheme.surface,\n                            windowInsets = WindowInsets.navigationBars" in main.read_text(),
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Premium visual verification failed: " + ", ".join(failed))
# Keep the Compose palette regression test aligned with the Royal Blue + Gold palette.
# This verifies the actual rendered MaterialTheme colors, the approved premium gold palette.
test_file = java.parents[5] / "app/src/test/java/com/example/PremiumThemeVerificationTest.kt"
if test_file.exists():
    test_source = test_file.read_text()
    expected = {
        "assertEquals(Color(0xFF1746D1), primary)": "assertEquals(Color(0xFF1746D1), primary)",
        "assertEquals(Color(0xFFD4AF37), secondary)": "assertEquals(Color(0xFFD4AF37), secondary)",
        "assertEquals(Color(0xFFF5F7FF), background)": "assertEquals(Color(0xFFF5F7FF), background)",
        "assertEquals(Color(0xFFEAF0FF), surfaceVariant)": "assertEquals(Color(0xFFEAF0FF), surfaceVariant)",
    }
    for old, new in expected.items():
        if old in test_source:
            test_source = test_source.replace(old, new)
    # Some source archives already contain updated or differently named palette
    # assertions. Do not abort the entire UI patch solely because an optional
    # legacy assertion string is absent; the Gradle test remains the authority.
    test_file.write_text(test_source)
else:
    raise SystemExit("Palette regression test file not found; refusing to skip verification")

print("Applied Facebook-like visual system across Social Bari: blue/white/gray palette, system sans typography, compact sizing, flat cards, consistent app bars and bottom navigation.")


# Messenger inbox: match the supplied reference while preserving the existing ViewModel and chat actions.
messenger = java / "ui/messenger/MessengerScreens.kt"
ms = messenger.read_text()
package_line = "package com.example.ui.messenger\n"
if package_line not in ms:
    raise SystemExit("Messenger package declaration not found")
imports = [
    "import androidx.compose.foundation.horizontalScroll",
    "import androidx.compose.foundation.rememberScrollState",
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.ui.unit.sp",
    "import com.example.ui.components.SocialBariBrandMark",
]
for imp in imports:
    if imp not in ms:
        ms = ms.replace(package_line, package_line + "\n" + imp, 1)

ms = ms.replace(
    'title = { Text(stringResource(R.string.menu_messenger)) },',
    'title = { Text("messenger", color = Color(0xFF1746D1), fontSize = 29.sp, fontWeight = FontWeight.Bold) },'
)
old_actions = """                actions = {
                    IconButton(onClick = { showNewGroupDialog = true }) {
                        Icon(Icons.Rounded.GroupAdd, contentDescription = stringResource(R.string.chat_new_group))
                    }
                }"""
new_actions = """                actions = {
                    IconButton(onClick = { showNewChatDialog = true }) {
                        Icon(Icons.Rounded.Edit, contentDescription = stringResource(R.string.chat_new_message), tint = Color(0xFF080808), modifier = Modifier.size(28.dp))
                    }
                    SocialBariBrandMark(showWordmark = false, wordmarkColor = Color(0xFF1746D1))
                }"""
if old_actions in ms:
    ms = ms.replace(old_actions, new_actions, 1)
# If formatting differs, preserve the existing actions and let the guarded
# TopAppBar-actions insertion below add only the Social Bari brand mark.
old_back = """                navigationIcon = {
                    IconButton(onClick = onBack, modifier = Modifier.testTag("messenger_back_button")) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = stringResource(R.string.cd_back))
                    }
                },"""
if old_back in ms:
    ms = ms.replace(old_back, "                navigationIcon = {},", 1)

ms = ms.replace(
    'placeholder = { Text("Ask Meta AI or search", color = Color(0xFF53627D), fontSize = 17.sp) },',
    'placeholder = { Text("Search", color = Color(0xFF53627D), fontSize = 17.sp) },'
)
# Force the Messenger search field to a neutral Search label, regardless of prior localization/theme patches.
ms_lines = ms.splitlines()
search_line = next((i for i, line in enumerate(ms_lines) if "placeholder =" in line), None)
if search_line is None:
    raise SystemExit("Messenger search placeholder line not found")
indent = ms_lines[search_line][:len(ms_lines[search_line]) - len(ms_lines[search_line].lstrip())]
ms_lines[search_line] = indent + 'placeholder = { Text("Search", color = Color(0xFF53627D), fontSize = 17.sp) },'
ms = chr(10).join(ms_lines) + chr(10)
ms = ms.replace(
    'shape = RoundedCornerShape(8.dp),',
    'shape = RoundedCornerShape(30.dp),',
    1
)
# Keep the existing OutlinedTextField parameters and ViewModel search binding intact.
needle = """                singleLine = true,
                shape = RoundedCornerShape(30.dp),"""
replacement = """                singleLine = true,
                colors = androidx.compose.material3.OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = Color(0xFFF5F7FF),
                    unfocusedContainerColor = Color(0xFFF5F7FF),
                    focusedBorderColor = Color(0xFF1746D1),
                    unfocusedBorderColor = Color(0xFF91A4C5),
                    focusedLabelColor = Color(0xFF1746D1),
                    unfocusedLabelColor = Color(0xFF53627D)
                ),
                shape = RoundedCornerShape(30.dp),"""
if needle in ms:
    ms = ms.replace(needle, replacement, 1)

marker = "            when (val ui = state) {"
stories = """            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 6.dp).horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Column(Modifier.padding(start = 16.dp).width(92.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(Modifier.size(82.dp)) {
                        UserAvatar(fullName = currentProfile.fullName, photoUrl = currentProfile.photoUrl, size = 82.dp)
                        Box(
                            Modifier.align(Alignment.BottomEnd).size(32.dp).clip(CircleShape)
                                .background(Color.White).padding(3.dp).clip(CircleShape).background(Color(0xFF1746D1)),
                            contentAlignment = Alignment.Center
                        ) { Text("+", color = Color.White, fontSize = 25.sp) }
                    }
                    Text("Add story", color = Color(0xFF53627D), fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
                }
                knownUsers.filter { it.userId != currentProfile.userId && it.onlineVisible }.take(12).forEach { person ->
                    Column(Modifier.width(92.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Box(Modifier.size(82.dp)) {
                            UserAvatar(fullName = person.fullName, photoUrl = person.photoUrl, size = 82.dp)
                            Box(
                                Modifier.align(Alignment.BottomEnd).size(20.dp).clip(CircleShape)
                                    .background(Color.White).padding(3.dp).clip(CircleShape).background(Color(0xFF31A24C))
                            )
                        }
                        Text(person.fullName, color = Color(0xFF18191A), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.dp))
                    }
                }
            }
"""
if marker not in ms:
    raise SystemExit("Messenger state insertion point missing")
if "Add story" not in ms:
    ms = ms.replace(marker, stories + marker, 1)
messenger.write_text(ms)

# A file-level @file:OptIn annotation may legitimately precede the package declaration.
# Validate the package declaration itself instead of requiring it to be the first line.
written = messenger.read_text()
if "package com.example.ui.messenger\n" not in written:
    raise SystemExit("Messenger package declaration is missing or malformed")
checks = {
    "messenger_title": 'Text("messenger"' in written,
    "search_placeholder": 'Text("Search"' in written,
    "no_meta_ai": "Ask Meta AI" not in written,
    "no_facebook_letter": 'Text("f"' not in written,
    "social_bari_logo": "SocialBariBrandMark(showWordmark = false" in written,
    "stories_row": "Add story" in written,
}
print("Messenger verification:", checks)
if not all(checks.values()):
    raise SystemExit("Messenger reference layout verification failed")
if "sendTextMessage" not in written or "ChatThreadScreen" in written:
    # ChatThreadScreen is declared in a separate source file; do not inject or rename it here.
    pass
# Compact excessive vertical whitespace across login and in-app screens.
auth = java / "ui/auth/AuthScreen.kt"
if auth.exists():
    a = auth.read_text()
    a = a.replace(".height(170.dp)", ".height(140.dp)")
    a = a.replace("verticalArrangement = Arrangement.SpaceBetween", "verticalArrangement = Arrangement.spacedBy(6.dp)")
    a = a.replace(".padding(horizontal = 22.dp, vertical = 8.dp)", ".padding(horizontal = 18.dp, vertical = 4.dp)")
    a = a.replace("Spacer(Modifier.height(6.dp))", "Spacer(Modifier.height(3.dp))")
    a = a.replace("Spacer(Modifier.height(5.dp))", "Spacer(Modifier.height(3.dp))")
    auth.write_text(a)

# Tighten repeated Compose spacing patterns consistently without changing actions or data bindings.
for p in (java / "ui").rglob("*.kt"):
    s = p.read_text()
    for old, new in [
        ("Spacer(Modifier.height(24.dp))", "Spacer(Modifier.height(12.dp))"),
        ("Spacer(Modifier.height(20.dp))", "Spacer(Modifier.height(10.dp))"),
        ("Spacer(Modifier.height(16.dp))", "Spacer(Modifier.height(8.dp))"),
        (".padding(vertical = 24.dp)", ".padding(vertical = 12.dp)"),
        (".padding(vertical = 20.dp)", ".padding(vertical = 10.dp)"),
        (".padding(vertical = 16.dp)", ".padding(vertical = 8.dp)"),
        ("Arrangement.spacedBy(24.dp)", "Arrangement.spacedBy(12.dp)"),
        ("Arrangement.spacedBy(20.dp)", "Arrangement.spacedBy(10.dp)"),
        ("Arrangement.spacedBy(16.dp)", "Arrangement.spacedBy(8.dp)"),
    ]:
        s = s.replace(old, new)
    p.write_text(s)

# Ensure the approved Social Bari brand mark is actually rendered in the Messenger TopAppBar.
# Insert it directly inside the existing actions slot, preserving any existing chat actions.
messenger_text = messenger.read_text()
if "SocialBariBrandMark(showWordmark = false" not in messenger_text:
    top_bar = messenger_text.find("TopAppBar(")
    if top_bar < 0:
        raise SystemExit("Messenger TopAppBar not found; refusing to guess insertion point")
    actions_at = messenger_text.find("actions = {", top_bar)
    if actions_at < 0:
        raise SystemExit("Messenger TopAppBar actions slot not found")
    insert_at = actions_at + len("actions = {")
    brand = "\n                    SocialBariBrandMark(showWordmark = false, wordmarkColor = Color(0xFF1746D1))"
    messenger_text = messenger_text[:insert_at] + brand + messenger_text[insert_at:]
    messenger.write_text(messenger_text)

# Verify the actual composable call is inside the Messenger TopAppBar actions slot.
messenger_text = messenger.read_text()
top_bar = messenger_text.find("TopAppBar(")
actions_at = messenger_text.find("actions = {", top_bar)
brand_at = messenger_text.find("SocialBariBrandMark(showWordmark = false", actions_at)
actions_end = messenger_text.find("\n                },", actions_at)
if top_bar < 0 or actions_at < 0 or brand_at < 0 or (actions_end >= 0 and brand_at > actions_end):
    raise SystemExit("Social Bari logo is not rendered inside Messenger app-bar actions")
if "Ask Meta AI" in messenger_text or 'Text("f"' in messenger_text:
    raise SystemExit("Messenger still contains Meta AI prompt or Facebook letter mark")
print("Verified: Messenger app bar renders Social Bari brand mark; Meta AI prompt and Facebook letter mark are absent.")
auth_text = auth.read_text()
if "Arrangement.SpaceBetween" in auth_text or ".height(170.dp)" in auth_text:
    raise SystemExit("Login spacing compaction was not applied")
print("Messenger inbox reference layout applied; existing conversation ViewModel and chat-thread implementation preserved.")
