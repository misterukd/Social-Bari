from pathlib import Path
import re
import sys

root = Path(sys.argv[1])

# Shared page canvas: every screen uses a clearly visible soft-blue outer surface
# while the existing content cards remain white. Keep typography unchanged.
color_file = root / "core/designsystem/Color.kt"
colors = color_file.read_text()
new_background = "val LightBackground = Color(0xFFEAF2FF)"
if new_background not in colors:
    colors, count = re.subn(
        r"val LightBackground\s*=\s*Color\(0x[0-9A-Fa-f]+\)",
        new_background,
        colors,
        count=1,
    )
    if count != 1:
        raise SystemExit("Global LightBackground color declaration missing; refusing partial UI patch")
if "val LightSurface = Color(0xFFFFFFFF)" not in colors:
    raise SystemExit("White content surface token missing; refusing to alter page canvas")
color_file.write_text(colors)


# Shared application header: royal blue, white brand text/icons, and a gold divider.
p = root / "ui/components/SocialBariComponents.kt"
s = p.read_text()
s = s.replace(
    """fun SocialBariBrandMark(
    modifier: Modifier = Modifier,
    showWordmark: Boolean = true
)""",
    """fun SocialBariBrandMark(
    modifier: Modifier = Modifier,
    showWordmark: Boolean = true,
    wordmarkColor: Color = MaterialTheme.colorScheme.primary
)""",
    1,
)
s = s.replace(
    """                color = MaterialTheme.colorScheme.primary
            )
        }
    }
}

@Composable
fun UserAvatar""",
    """                color = wordmarkColor
            )
        }
    }
}

@Composable
fun UserAvatar""",
    1,
)
s = s.replace(
    """        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 1.dp
    ) {
        Column {""",
    """        color = MaterialTheme.colorScheme.primary,
        tonalElevation = 3.dp
    ) {
        Column {""",
    1,
)
s = s.replace(
    "SocialBariBrandMark(showWordmark = true)",
    "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.onPrimary)",
    1,
)
s = s.replace("tint = MaterialTheme.colorScheme.onSurface", "tint = MaterialTheme.colorScheme.onPrimary", 2)
s = s.replace(
    "HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.6f))",
    "HorizontalDivider(color = MaterialTheme.colorScheme.secondary, thickness = 2.dp)",
    1,
)
if "wordmarkColor = MaterialTheme.colorScheme.onPrimary" not in s:
    raise SystemExit("Shared top bar wordmark patch failed")
s = s.replace(
    "horizontalArrangement = Arrangement.spacedBy(10.dp)",
    "horizontalArrangement = Arrangement.spacedBy(8.dp)",
    1,
)
s = s.replace(
    "modifier = Modifier.size(42.dp).clip(RoundedCornerShape(10.dp))",
    "modifier = Modifier.size(34.dp).clip(RoundedCornerShape(8.dp))",
    1,
)
s = s.replace(
    ".padding(horizontal = 16.dp, vertical = 10.dp),",
    ".padding(horizontal = 12.dp, vertical = 6.dp),",
    1,
)
if "Modifier.size(34.dp)" not in s:
    raise SystemExit("Compact in-app logo verification failed")
p.write_text(s)

# Keep the Home feed focused on the user's existing content; do not add an invented welcome/marketing panel.

# Make section-page titles clearly follow the brand hierarchy.
for rel in ("ui/friends/FriendsScreen.kt", "ui/notifications/NotificationsScreen.kt"):
    p = root / rel
    s = p.read_text()
    old = """                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.Bold"""
    new = """                    style = MaterialTheme.typography.titleLarge,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.ExtraBold"""
    if old not in s:
        raise SystemExit(f"Section heading anchor missing: {rel}")
    p.write_text(s.replace(old, new, 1))

# All secondary screen app bars share the same royal-blue/white/gold treatment.
topbar_files = (
    "ui/profile/ProfileScreens.kt",
    "ui/messenger/MessengerScreens.kt",
    "ui/settings/SettingsScreen.kt",
    "ui/community/GroupsAndPagesScreens.kt",
    "ui/community/ReelsScreen.kt",
    "ui/secondary/EventsAndMarketplaceScreens.kt",
    "ui/secondary/SearchAndModerationScreens.kt",
)
for rel in topbar_files:
    p = root / rel
    if not p.exists():
        continue
    s = p.read_text()
    s, count = re.subn(
        r"TopAppBar\(\n(?!\s*colors\s*=)",
        """TopAppBar(
                colors = androidx.compose.material3.TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                    navigationIconContentColor = MaterialTheme.colorScheme.onPrimary,
                    actionIconContentColor = MaterialTheme.colorScheme.secondary
                ),
""",
        s,
    )
    if count:
        p.write_text(s)

print("Social Bari premium UI redesign applied: shared header, Friends/Notifications hierarchy, and blue-gold secondary app bars.")
