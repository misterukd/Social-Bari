from pathlib import Path
import re
import sys

root = Path(sys.argv[1])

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

# Home feed: add a real branded welcome panel above the composer without touching feed state/actions.
p = root / "ui/home/HomeScreen.kt"
s = p.read_text()
if "import androidx.compose.foundation.shape.RoundedCornerShape\n" not in s:
    s = s.replace(
        "import androidx.compose.foundation.layout.widthIn\n",
        "import androidx.compose.foundation.layout.widthIn\nimport androidx.compose.foundation.shape.RoundedCornerShape\n",
        1,
    )
if "import androidx.compose.foundation.layout.Column\n" not in s:
    s = s.replace(
        "import androidx.compose.foundation.layout.Box\n",
        "import androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\n",
        1,
    )
if "import androidx.compose.material3.Surface\n" not in s:
    s = s.replace(
        "import androidx.compose.material3.Scaffold\n",
        "import androidx.compose.material3.Scaffold\nimport androidx.compose.material3.Surface\n",
        1,
    )
anchor = """            item {
                CreatePostComposerCard(
"""
hero = """            item {
                Surface(
                    modifier = Modifier.widthIn(max = 640.dp).fillMaxWidth(),
                    color = MaterialTheme.colorScheme.primary,
                    shape = RoundedCornerShape(22.dp),
                    tonalElevation = 4.dp
                ) {
                    Column(modifier = Modifier.padding(horizontal = 20.dp, vertical = 18.dp)) {
                        Text(
                            text = stringResource(R.string.app_name).uppercase(),
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.secondary,
                            fontWeight = androidx.compose.ui.text.font.FontWeight.ExtraBold
                        )
                        Text(
                            text = "Your community, closer.",
                            style = MaterialTheme.typography.headlineSmall,
                            color = MaterialTheme.colorScheme.onPrimary,
                            fontWeight = androidx.compose.ui.text.font.FontWeight.Bold
                        )
                        Text(
                            text = "Share moments. Stay connected.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.88f)
                        )
                    }
                }
            }

            item {
                CreatePostComposerCard(
"""
if anchor not in s:
    raise SystemExit("Home composer insertion anchor missing")
s = s.replace(anchor, hero, 1)
if "Your community, closer." not in s:
    raise SystemExit("Home hero verification failed")
p.write_text(s)

# Make section-page titles clearly follow the brand hierarchy.
for rel in ("ui/friends/FriendsScreen.kt", "ui/notifications/NotificationsScreen.kt"):
    p = root / rel
    s = p.read_text()
    old = """                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.Bold"""
    new = """                    style = MaterialTheme.typography.titleLarge,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.ExtraBold"""
    if old in s:
        s = s.replace(old, new, 1)
    elif "style = MaterialTheme.typography.titleLarge" not in s:
        raise SystemExit(f"Section heading anchor missing: {rel}")
    p.write_text(s)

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

print("Social Bari premium UI redesign applied: shared header, Home hero, Friends/Notifications hierarchy, and blue-gold secondary app bars.")
