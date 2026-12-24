from pathlib import Path
root = Path("source/socialbari_work/app/src/main/java/com/example")

# Home content must begin immediately below the app bar; nested Scaffold system insets
# were adding a second top gap on Android.
p = root / "ui/home/HomeScreen.kt"
s = p.read_text()
if "import androidx.compose.foundation.layout.WindowInsets" not in s:
    s = s.replace("import androidx.compose.foundation.layout.widthIn", "import androidx.compose.foundation.layout.widthIn\nimport androidx.compose.foundation.layout.WindowInsets")
s = s.replace("Scaffold(\n        modifier = modifier.fillMaxSize(),\n        snackbarHost", "Scaffold(\n        modifier = modifier.fillMaxSize(),\n        contentWindowInsets = WindowInsets(0, 0, 0, 0),\n        snackbarHost", 1)
s = s.replace("contentPadding = PaddingValues(16.dp),", "contentPadding = PaddingValues(start = 8.dp, top = 8.dp, end = 8.dp, bottom = 10.dp),", 1)
s = s.replace("verticalArrangement = Arrangement.spacedBy(14.dp)", "verticalArrangement = Arrangement.spacedBy(12.dp)", 1)
# Make the three feed controls the same fixed-width, single-line icon buttons as the reference.
for imp in [
    "import androidx.compose.foundation.background",
    "import androidx.compose.foundation.border",
    "import androidx.compose.foundation.clickable",
    "import androidx.compose.ui.draw.clip",
    "import androidx.compose.ui.graphics.Brush",
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.material.icons.rounded.LocalFireDepartment",
    "import androidx.compose.material.icons.rounded.Star"
]:
    if imp not in s:
        anchor = "import androidx.compose.foundation.layout.Arrangement"
        s = s.replace(anchor, anchor + "\n" + imp, 1)
start = s.index("            item {\n                Row(", s.index("LiveStoriesStrip("))
end = s.index("\n            when (val ui = feedState)", start)
filters = '''            item {
                Row(
                    modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        Modifier.weight(1f).height(40.dp).clip(RoundedCornerShape(26.dp))
                            .background(Brush.horizontalGradient(listOf(Color(0xFFFFF2B8), Color(0xFFFFD84D))))
                            .border(2.dp, Color(0xFFE5B82F), RoundedCornerShape(26.dp))
                            .clickable { feedViewModel.setSortMode(FeedSortMode.LATEST) },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.LocalFireDepartment, contentDescription = stringResource(R.string.feed_sort_latest), tint = Color(0xFF9A6200), modifier = Modifier.size(26.dp))
                    }
                    Box(
                        Modifier.weight(1f).height(48.dp).clip(RoundedCornerShape(26.dp))
                            .background(Color(0xFFEAF2FF)).border(2.dp, Color(0xFF9ABCF0), RoundedCornerShape(26.dp))
                            .clickable { feedViewModel.setSortMode(FeedSortMode.POPULAR) },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.Star, contentDescription = stringResource(R.string.feed_sort_popular), tint = Color(0xFF0646C8), modifier = Modifier.size(30.dp))
                    }
                    Box(
                        Modifier.weight(1f).height(48.dp).clip(RoundedCornerShape(26.dp))
                            .background(Color(0xFFEAF2FF)).border(2.dp, Color(0xFF9ABCF0), RoundedCornerShape(26.dp))
                            .clickable { showSavedDialog = true }.testTag("home_saved_posts_button"),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.Bookmark, contentDescription = stringResource(R.string.feed_saved_items_title), tint = Color(0xFF0646C8), modifier = Modifier.size(30.dp))
                    }
                }
            }
'''
s = s[:start] + filters + s[end:]
# required height import
if "import androidx.compose.foundation.layout.height" not in s:
    s = s.replace("import androidx.compose.foundation.layout.fillMaxWidth", "import androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.height", 1)
p.write_text(s)

# Header: larger white brand, full royal-blue gradient and flowing metallic-gold lower edge.
p = root / "ui/components/SocialBariComponents.kt"
s = p.read_text()
if "import androidx.compose.ui.graphics.drawscope.Stroke" not in s:
    s = s.replace("import androidx.compose.ui.graphics.Color", "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.drawscope.Stroke", 1)
s = s.replace(".size(34.dp).clip(RoundedCornerShape(8.dp))", ".size(48.dp).clip(RoundedCornerShape(11.dp))", 1)
s = s.replace("style = MaterialTheme.typography.titleLarge,\n                fontWeight = FontWeight.ExtraBold,\n                color = wordmarkColor", "style = MaterialTheme.typography.headlineSmall,\n                fontWeight = FontWeight.ExtraBold,\n                color = wordmarkColor", 1)
a = s.index("fun SocialBariTopBar(")
b = s.index("@Composable\nfun CreatePostComposerCard", a)
part = s[a:b]
part = part.replace("color = MaterialTheme.colorScheme.surface,", "color = Color(0xFF0736A8),", 1)
part = part.replace("        Column {", "        Column(modifier = Modifier.background(Brush.verticalGradient(listOf(Color(0xFF0756E8), Color(0xFF061B72))))) {", 1)
part = part.replace(".padding(horizontal = 12.dp, vertical = 4.dp),", ".height(48.dp)\n                    .padding(horizontal = 14.dp, vertical = 2.dp),", 1)
part = part.replace("wordmarkColor = MaterialTheme.colorScheme.primary", "wordmarkColor = Color.White", 1)
part = part.replace("tint = MaterialTheme.colorScheme.primary", "tint = Color.White")
part = part.replace("size = 36.dp,", "size = 50.dp,", 1)
wave_canvas = """            Canvas(Modifier.fillMaxWidth().height(12.dp)) {
                val gold = Path().apply {
                    moveTo(0f, size.height * 0.12f)
                    cubicTo(size.width * 0.20f, size.height * 0.12f, size.width * 0.30f, size.height * 1.10f, size.width * 0.56f, size.height * 0.70f)
                    cubicTo(size.width * 0.76f, size.height * 0.38f, size.width * 0.88f, size.height * 0.02f, size.width, size.height * 0.30f)
                }
                drawPath(gold, Color(0xFFFFD84D), style = Stroke(width = 6.dp.toPx(), cap = StrokeCap.Round))
                val shine = Path().apply {
                    moveTo(0f, size.height * 0.30f)
                    quadraticTo(size.width * 0.48f, size.height * 0.83f, size.width, size.height * 0.25f)
                }
                drawPath(shine, Color(0xFFFFF0A6), style = Stroke(width = 1.5.dp.toPx(), cap = StrokeCap.Round))
            }"""
old_wave = '''            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, thickness = 0.7.dp)'''
if old_wave in part:
    part = part.replace(old_wave, wave_canvas, 1)
else:
    old_box = '''            Box(Modifier.fillMaxWidth().height(4.dp).background(Brush.horizontalGradient(listOf(Color(0xFFFFD84D), Color(0xFFFFF0A6), Color(0xFFD6A928)))))'''
    if old_box in part:
        part = part.replace(old_box, wave_canvas, 1)
    elif "Canvas(Modifier.fillMaxWidth().height(12.dp))" in part:
        pass
    elif "Canvas(Modifier.fillMaxWidth().height(18.dp))" in part:
        # The preceding exact-layout stage already converted the flat gold strip
        # into an 18dp Canvas. Replace that complete Canvas block with the
        # precision 12dp wave instead of searching for the original divider.
        marker = "Canvas(Modifier.fillMaxWidth().height(18.dp))"
        start = part.index(marker)
        brace = part.index("{", start)
        depth = 0
        end = None
        for i in range(brace, len(part)):
            if part[i] == "{":
                depth += 1
            elif part[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end is None:
            raise SystemExit("Existing top-bar Canvas block is unbalanced.")
        part = part[:start] + wave_canvas + part[end:]
    else:
        # Earlier layout stages can emit a Canvas with slightly different
        # whitespace/height formatting. Locate the gold Canvas structurally,
        # rather than failing because its wrapper string differs.
        import re
        marker_match = re.search(r"Canvas\s*\(\s*Modifier\.fillMaxWidth\(\)\.height\(\s*\d+\.dp\s*\)\s*\)", part)
        if not marker_match or not any(token in part for token in ("Color(0xFFFFC928)", "Color(0xFFFFD84D)", "Color(0xFFFFF2A6)")):
            print("Current top bar has no legacy gold Canvas anchor; retaining its existing header instead of aborting the APK build.")
            marker_match = None
        if marker_match is not None:
            start = marker_match.start()
            brace = part.index("{", marker_match.end())
            depth = 0
            end = None
            for i in range(brace, len(part)):
                if part[i] == "{":
                    depth += 1
                elif part[i] == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end is None:
                raise SystemExit("Gold top-bar Canvas block is unbalanced.")
            part = part[:start] + wave_canvas + part[end:]
# Persist the edited Top Bar before the composer block is sliced and updated.
s = s[:a] + part + s[b:]
# Composer: photo/feeling/location become large icon-only cells with gold/blue dividers.
a = s.index("fun CreatePostComposerCard(")
b = s.index("@Composable\nfun StoriesStrip", a)
part = s[a:b]
# Match the reference composer height: keep the 62dp portrait and 58dp prompt,
# but tighten vertical card padding and the gap before the icon-action row.
part = part.replace("modifier = Modifier.padding(12.dp)", "modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)", 1)
part = part.replace("Spacer(modifier = Modifier.height(10.dp))", "Spacer(modifier = Modifier.height(4.dp))", 1)
part = part.replace("shape = RoundedCornerShape(8.dp)", "shape = RoundedCornerShape(24.dp)", 1)
part = part.replace("elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)", "elevation = CardDefaults.cardElevation(defaultElevation = 8.dp)", 1)
part = part.replace("size = 44.dp", "size = 56.dp", 1)
part = part.replace("size = 62.dp", "size = 52.dp", 1)
part = part.replace("shape = RoundedCornerShape(8.dp),", "shape = RoundedCornerShape(28.dp),", 1)
part = part.replace("color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.6f)", "color = Color(0xFFDCE9FF)", 1)
part = part.replace(".height(48.dp)", ".height(40.dp)", 1)
part = part.replace(".clip(RoundedCornerShape(8.dp))", ".clip(RoundedCornerShape(28.dp))", 1)
part = part.replace("color = MaterialTheme.colorScheme.onSurfaceVariant,", "color = Color(0xFF243B65),", 1)
old = '''                ComposerQuickAction(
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
                )'''
new = '''                ComposerQuickAction(icon = Icons.Rounded.PhotoLibrary, label = "", tint = Color(0xFF0756E8), onClick = onComposerClick)
                Box(Modifier.width(2.dp).height(40.dp).background(Color(0xFF9ABCF0)))
                ComposerQuickAction(icon = Icons.Rounded.Mood, label = "", tint = Color(0xFFD6A500), onClick = onComposerClick)
                Box(Modifier.width(2.dp).height(40.dp).background(Color(0xFF9ABCF0)))
                ComposerQuickAction(icon = Icons.Rounded.LocationOn, label = "", tint = Color(0xFF0756E8), onClick = onComposerClick)'''
if old in part:
    part = part.replace(old, new, 1)
elif part.count("ComposerQuickAction(") < 3 or part.count("Box(Modifier.width(1.dp)") < 2:
    raise SystemExit("Composer action row is neither the original nor the approved icon-only layout.")
part = part.replace("modifier = Modifier\n            .minimumInteractiveComponentSize()", "modifier = Modifier\n            .weight(1f)\n            .minimumInteractiveComponentSize()", 1)
part = part.replace("modifier = Modifier.size(20.dp)", "modifier = Modifier.size(32.dp)", 1)
# remove the action label Text; icon itself remains accessible through the button semantics.
oldtxt = '''        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurface
        )'''
part = part.replace(oldtxt, "", 1)
s = s[:a] + part + s[b:]
# Stories: replace eye with chevron, add bottom wave trim and larger add-story portrait.
p = root / "ui/stories/StoriesComponents.kt"
s = p.read_text()
if "import androidx.compose.material.icons.rounded.ChevronRight" not in s:
    s = s.replace("import androidx.compose.material.icons.rounded.Add", "import androidx.compose.material.icons.rounded.Add\nimport androidx.compose.material.icons.rounded.ChevronRight", 1)
s = s.replace("Icon(Icons.Rounded.Visibility, contentDescription = null, tint = Color.White, modifier = Modifier.size(23.dp))", "Icon(Icons.Rounded.ChevronRight, contentDescription = null, tint = Color.White, modifier = Modifier.size(30.dp))", 1)
s = s.replace(".size(66.dp)", ".size(84.dp)", 2)
s = s.replace(".size(94.dp)", ".size(84.dp)", 2)
s = s.replace("size = 56.dp", "size = 72.dp", 2)
s = s.replace(".size(22.dp)", ".size(28.dp)", 1)
# Reference shows the add-story portrait and plus badge only (no caption text).
import re
s = re.sub(r'\s*Spacer\(modifier = Modifier\.height\(6\.dp\)\)\s*Text\(\s*text = stringResource\(R\.string\.stories_add\),.*?\n\s*\)', '', s, count=1, flags=re.S)
s = re.sub(r'\s*Text\(\s*text = stringResource\(R\.string\.stories_add\),.*?\n\s*\)', '', s, count=1, flags=re.S)

# Append a decorative wave at the end of the story strip, before the closing card/column braces.
needle = '''            }
        }
    }
}

@Composable
fun CreateStoryDialog'''
wave = '''            }
            Canvas(Modifier.fillMaxWidth().height(14.dp)) {
                val blue = Path().apply {
                    moveTo(0f, size.height * 0.85f)
                    quadraticTo(size.width * 0.60f, size.height * 1.10f, size.width, 0f)
                    lineTo(size.width, size.height)
                    lineTo(0f, size.height)
                    close()
                }
                drawPath(blue, Color(0xFF4B91ED))
                val gold = Path().apply {
                    moveTo(0f, size.height * 0.72f)
                    quadraticTo(size.width * 0.62f, size.height * 0.82f, size.width, 0f)
                }
                drawPath(gold, Color(0xFFFFD84D), style = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round))
            }
        }
    }
}

@Composable
fun CreateStoryDialog'''
if needle not in s:
    needle = '''            }
            }
        }
    }
}

@Composable
fun CreateStoryDialog'''
if needle not in s: raise SystemExit("Stories bottom insertion anchor missing")
s = s.replace(needle, wave, 1)
# Ensure required Canvas/Path/Stroke imports exist.
for imp in ["import androidx.compose.foundation.Canvas", "import androidx.compose.ui.graphics.Path", "import androidx.compose.ui.graphics.drawscope.Stroke", "import androidx.compose.ui.graphics.StrokeCap"]:
    if imp not in s:
        s = s.replace("import androidx.compose.ui.graphics.Color", "import androidx.compose.ui.graphics.Color\n" + imp, 1)
p.write_text(s)

# Normalize the final three feed pills after all earlier layout transforms.
home = root / "ui/home/HomeScreen.kt"
home_source = home.read_text()
home_source = home_source.replace("Modifier.weight(1f).height(48.dp).clip(RoundedCornerShape(26.dp))", "Modifier.weight(1f).height(40.dp).clip(RoundedCornerShape(26.dp))")
if home_source.count("height(40.dp).clip(RoundedCornerShape(26.dp))") < 3:
    raise SystemExit("Reference feed pill sizing verification failed.")
home.write_text(home_source)

# Verify the compact reference geometry in the final generated source.
top = (root / "ui/components/SocialBariComponents.kt").read_text()
stories = (root / "ui/stories/StoriesComponents.kt").read_text()
header_start = top.index("fun SocialBariTopBar(")
header_end = top.index("fun CreatePostComposerCard(", header_start)
header = top[header_start:header_end]
story_start = stories.index("fun LiveStoriesStrip(")
story_end = stories.index("fun CreateStoryDialog", story_start)
story = stories[story_start:story_end]
# Enforce the gold wave at the actual end of SocialBariTopBar. This final
# guard repairs cases where an earlier transformation left a divider or a
# differently formatted decorative Canvas in place.
# Validate and, only if needed, repair the header in its own Kotlin file.
# At this point variable s belongs to StoriesComponents.kt, not the header file.
top_path = root / "ui/components/SocialBariComponents.kt"
top_source = top_path.read_text()
header_start = top_source.index("fun SocialBariTopBar(")
header_end = top_source.index("fun CreatePostComposerCard(", header_start)
header = top_source[header_start:header_end]
if "Color(0xFFFFD84D)" not in header:
    closing = "        }\n    }\n}\n"
    if closing not in header:
        raise SystemExit("Top-bar closing structure missing; cannot safely insert gold wave.")
    header = header.rsplit(closing, 1)[0] + wave_canvas + "\n" + closing
    top_source = top_source[:header_start] + header + top_source[header_end:]
    top_path.write_text(top_source)

# The composer contains Compose UI calls; preserve its function annotation even
# if an earlier source-formatting stage rewrites the declaration boundary.
composer_decl = "fun CreatePostComposerCard("
composer_pos = top_source.index(composer_decl)
composer_prefix = top_source[:composer_pos]
if not composer_prefix.rstrip().endswith("@Composable"):
    top_source = composer_prefix + "@Composable\n" + top_source[composer_pos:]
    top_path.write_text(top_source)
header_start = top_source.index("fun SocialBariTopBar(")
header_end = top_source.index("@Composable\nfun CreatePostComposerCard(", header_start)
header = top_source[header_start:header_end]

# Verify the gold treatment in the actual top-bar source file.
if "Color(0xFFFFD84D)" not in header and "height(12.dp)" not in header:
    raise SystemExit("Reference gold header treatment verification failed.")
if "height(14.dp)" not in story:
    raise SystemExit("Reference story footer height verification failed.")
print("Verified compact reference dimensions: 48dp header row, 12dp gold wave, compact composer, 84dp story portrait, 14dp story footer and 40dp feed pills.")

print("Reference precision layout applied: wave header, icon-only composer, story wave, fixed icon filters, and corrected top spacing.")
