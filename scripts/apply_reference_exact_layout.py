from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")

def read(rel):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Required source file missing: {p}")
    return p, p.read_text()

# Header: draw behind the status bar, use the larger reference logo, and replace
# the flat separator with the reference's curved gold lower edge.
p, s = read("MainActivity.kt")
old = """                            modifier = Modifier.statusBarsPadding()
                        )
                    }
                },
                bottomBar = {"""
new = """                            modifier = Modifier
                        )
                    }
                },
                bottomBar = {"""
if old not in s:
    raise SystemExit("Top-bar inset anchor missing; refusing to alter unrelated screens.")
s = s.replace(old, new, 1)
p.write_text(s)

p, s = read("core/designsystem/Theme.kt")
old = """                WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = !darkTheme
"""
new = """                WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = false
                if (!darkTheme) {
                    window.statusBarColor = android.graphics.Color.rgb(7, 54, 168)
                    window.navigationBarColor = android.graphics.Color.rgb(5, 22, 70)
                }
"""
if old not in s:
    raise SystemExit("System bar appearance anchor missing.")
s = s.replace(old, new, 1)
p.write_text(s)

p, s = read("ui/components/SocialBariComponents.kt")
s = s.replace(
    "Modifier.size(34.dp).clip(RoundedCornerShape(8.dp))",
    "Modifier.size(48.dp).clip(RoundedCornerShape(12.dp))",
    1
)
s = s.replace(
    "horizontalArrangement = Arrangement.spacedBy(8.dp)\n    ) {\n        Image(",
    "horizontalArrangement = Arrangement.spacedBy(12.dp)\n    ) {\n        Image(",
    1
)
old = """            Box(Modifier.fillMaxWidth().height(4.dp).background(Brush.horizontalGradient(listOf(Color(0xFFFFD84D), Color(0xFFFFF0A6), Color(0xFFD6A928)))))"""
new = """            Canvas(Modifier.fillMaxWidth().height(18.dp)) {
                val w = size.width
                val h = size.height
                val wave = Path().apply {
                    moveTo(0f, 0f)
                    cubicTo(w * 0.18f, h * 0.10f, w * 0.22f, h * 0.90f, w * 0.48f, h * 0.68f)
                    cubicTo(w * 0.70f, h * 0.48f, w * 0.82f, h * 0.20f, w, h * 0.48f)
                    lineTo(w, h)
                    lineTo(0f, h)
                    close()
                }
                drawPath(wave, Brush.verticalGradient(listOf(Color(0xFFFFF2A6), Color(0xFFFFC928), Color(0xFFD6A928))))
            }"""
if old not in s:
    raise SystemExit("Header gold edge anchor missing.")
s = s.replace(old, new, 1)

a, b = s.index("fun CreatePostComposerCard("), s.index("@Composable\nprivate fun ComposerQuickAction")
part = s[a:b]
part = part.replace("modifier = Modifier.padding(18.dp)", "modifier = Modifier.padding(12.dp)", 1)
part = part.replace("size = 54.dp", "size = 62.dp", 1)
part = part.replace(".height(58.dp)", ".height(58.dp)", 1)
part = part.replace("Spacer(modifier = Modifier.height(12.dp))", "Spacer(modifier = Modifier.height(10.dp))", 1)
part = part.replace("Spacer(modifier = Modifier.height(8.dp))", "Spacer(modifier = Modifier.height(4.dp))", 1)
oldrow = """            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceEvenly
            ) {
                ComposerQuickAction(
                    icon = Icons.Rounded.PhotoLibrary,
                    label = stringResource(R.string.composer_photo),
                    tint = MaterialTheme.colorScheme.tertiary,
                    onClick = onComposerClick
                )
                ComposerQuickAction(
                    icon = Icons.Rounded.Mood,
                    label = stringResource(R.string.composer_feeling),
                    tint = MaterialTheme.colorScheme.secondary,
                    onClick = onComposerClick
                )
                ComposerQuickAction(
                    icon = Icons.Rounded.LocationOn,
                    label = stringResource(R.string.composer_location),
                    tint = MaterialTheme.colorScheme.primary,
                    onClick = onComposerClick
                )
            }"""
newrow = """            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(0.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                ComposerQuickAction(
                    icon = Icons.Rounded.PhotoLibrary,
                    label = stringResource(R.string.composer_photo),
                    tint = Color(0xFF0756E8),
                    onClick = onComposerClick,
                    modifier = Modifier.weight(1f)
                )
                Box(Modifier.width(1.dp).height(34.dp).background(Color(0xFF8FB7F5)))
                ComposerQuickAction(
                    icon = Icons.Rounded.Mood,
                    label = stringResource(R.string.composer_feeling),
                    tint = Color(0xFFE0AC19),
                    onClick = onComposerClick,
                    modifier = Modifier.weight(1f)
                )
                Box(Modifier.width(1.dp).height(34.dp).background(Color(0xFF8FB7F5)))
                ComposerQuickAction(
                    icon = Icons.Rounded.LocationOn,
                    label = stringResource(R.string.composer_location),
                    tint = Color(0xFF0756E8),
                    onClick = onComposerClick,
                    modifier = Modifier.weight(1f)
                )
            }"""
if oldrow not in part:
    raise SystemExit("Composer action row anchor missing.")
part = part.replace(oldrow, newrow, 1)
s = s[:a] + part + s[b:]
# Replace the quick-action renderer with the icon-only, three-column reference layout.
a, b = s.index("@Composable\nprivate fun ComposerQuickAction"), s.index("@Composable\nfun StoriesStrip")
quick = """@Composable
private fun ComposerQuickAction(
    icon: ImageVector,
    label: String,
    tint: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .height(48.dp)
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Icon(imageVector = icon, contentDescription = label, tint = tint, modifier = Modifier.size(34.dp))
    }
}

"""
s = s[:a] + quick + s[b:]
p.write_text(s)

# Stories: compact card with the large add-story portrait and a curved blue/gold footer.
p, s = read("ui/stories/StoriesComponents.kt")
if "import androidx.compose.foundation.Canvas" not in s:
    s = s.replace("import androidx.compose.foundation.background", "import androidx.compose.foundation.Canvas" + chr(10) + "import androidx.compose.foundation.background", 1)
if "import androidx.compose.ui.graphics.Path" not in s:
    s = s.replace("import androidx.compose.ui.graphics.Color", "import androidx.compose.ui.graphics.Color" + chr(10) + "import androidx.compose.ui.graphics.Path", 1)
a = s.index("fun LiveStoriesStrip(")
b = s.index("@Composable\nfun CreateStoryDialog", a)
part = s[a:b]
part = part.replace("shape = RoundedCornerShape(22.dp)", "shape = RoundedCornerShape(24.dp)", 1)
part = part.replace("Column {", "Column {", 1)
part = part.replace("padding(horizontal = 18.dp, vertical = 14.dp)", "padding(horizontal = 18.dp, vertical = 11.dp)", 1)
part = part.replace("Column(modifier = Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color.White, Color(0xFFF1F6FF)))).padding(vertical = 16.dp))", "Column(modifier = Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color.White, Color(0xFFF1F6FF)))).padding(top = 8.dp, bottom = 8.dp))", 1)
part = part.replace(".size(82.dp)", ".size(112.dp)")
part = part.replace("size = 70.dp", "size = 100.dp")
part = part.replace(".size(26.dp)", ".size(30.dp)")
# Remove Add Story caption: reference uses only the portrait and floating plus.
oldlabel = """                        Spacer(modifier = Modifier.height(6.dp))
                        Text(
                            text = stringResource(R.string.stories_add),
                            style = MaterialTheme.typography.labelSmall,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )"""
if oldlabel in part:
    part = part.replace(oldlabel, "", 1)
# Increase add-story tile width and give the image reference-like breathing room.
part = part.replace(".width(84.dp)", ".width(132.dp)", 1)
part = part.replace(".padding(vertical = 4.dp)", ".padding(vertical = 4.dp)", 1)
footer = """            Canvas(Modifier.fillMaxWidth().height(18.dp)) {
                val w = size.width
                val h = size.height
                val path = Path().apply {
                    moveTo(0f, h * 0.48f)
                    cubicTo(w * 0.25f, h * 0.12f, w * 0.55f, h * 0.90f, w, h * 0.18f)
                    lineTo(w, h)
                    lineTo(0f, h)
                    close()
                }
                drawPath(path, Brush.horizontalGradient(listOf(Color(0xFFFFD84D), Color(0xFFFFF1A6), Color(0xFF2F8BEA))))
            }
"""
# Insert curved footer after the story row's content but before outer Card closes.
needle = """            }
        }
    }
}

"""
if needle not in part:
    raise SystemExit("Stories closing structure anchor missing.")
part = part.replace(needle, """            }
""" + footer + """        }
    }
}

""", 1)
s = s[:a] + part + s[b:]
p.write_text(s)

# Feed filter controls: icon-only, fixed equal-height buttons like the reference.
p, s = read("ui/home/HomeScreen.kt")
if "import androidx.compose.foundation.layout.height" not in s:
    s = s.replace("import androidx.compose.foundation.layout.fillMaxWidth", "import androidx.compose.foundation.layout.fillMaxWidth" + chr(10) + "import androidx.compose.foundation.layout.height", 1)
old = """                        label = { Text(stringResource(R.string.feed_sort_latest), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f)"""
new = """                        label = { },
                        modifier = Modifier.weight(1f).height(56.dp)"""
if old not in s: raise SystemExit("Latest filter label anchor missing.")
s = s.replace(old, new, 1)
old = """                        label = { Text(stringResource(R.string.feed_sort_popular), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f)"""
new = """                        label = { },
                        modifier = Modifier.weight(1f).height(56.dp)"""
if old not in s: raise SystemExit("Popular filter label anchor missing.")
s = s.replace(old, new, 1)
old = """                        label = { Text(stringResource(R.string.feed_saved_items_title), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f).testTag("home_saved_posts_button")"""
new = """                        label = { },
                        modifier = Modifier.weight(1f).height(56.dp).testTag("home_saved_posts_button")"""
if old not in s: raise SystemExit("Saved filter label anchor missing.")
s = s.replace(old, new, 1)
s = s.replace("modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp),\n                    horizontalArrangement = Arrangement.spacedBy(10.dp)", "modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp),\n                    horizontalArrangement = Arrangement.spacedBy(12.dp)", 1)
p.write_text(s)

# Feed post card: reference's broader rounded card and compact top content.
p, s = read("ui/home/PostComposerAndCards.kt")
a = s.index("fun FeedPostCard(")
part = s[a:]
part = part.replace("shape = RoundedCornerShape(22.dp)", "shape = RoundedCornerShape(24.dp)", 1)
part = part.replace("Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp))", "Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp))", 1)
part = part.replace("size = 44.dp", "size = 52.dp", 1)
s = s[:a] + part
p.write_text(s)

print("Applied reference-layout refinements: edge-to-edge royal header, curved gold edges, icon-only composer/actions, compact story card, equal icon filters and rounded feed cards.")
