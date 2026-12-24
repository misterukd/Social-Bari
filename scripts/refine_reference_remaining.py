from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")

def edit(rel, fn):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Required generated source missing: {p}")
    s = p.read_text()
    out = fn(s)
    if out == s:
        raise SystemExit(f"No verified reference adjustment applied to {rel}")
    p.write_text(out)

# Reduce excess vertical space in the composer without shrinking the profile photo
# or changing any click targets/actions.
def composer(s):
    a = s.index("fun CreatePostComposerCard(")
    b = s.index("@Composable\nfun StoriesStrip", a)
    part = s[a:b]
    part = part.replace("padding(horizontal = 12.dp, vertical = 6.dp)", "padding(horizontal = 12.dp, vertical = 3.dp)", 1)
    part = part.replace("Spacer(modifier = Modifier.height(4.dp))", "Spacer(modifier = Modifier.height(2.dp))", 1)
    part = part.replace(".height(40.dp)", ".height(34.dp)", 1)
    s = s[:a] + part + s[b:]
    # The precision stage owns the icon-only action renderer. Make its visual row
    # compact; remove only its minimum-size expansion, not the click handler.
    a = s.index("private fun ComposerQuickAction(")
    b = s.index("@Composable\nfun StoriesStrip", a)
    part = s[a:b]
    part = part.replace(".height(48.dp)", ".height(36.dp)", 1)
    part = part.replace("            .minimumInteractiveComponentSize()\n", "", 1)
    return s[:a] + part + s[b:]

edit("ui/components/SocialBariComponents.kt", composer)

# Slightly shorten the story body while retaining the add-story ring and wave.
def stories(s):
    a = s.index("fun LiveStoriesStrip(")
    b = s.index("@Composable\nfun CreateStoryDialog", a)
    part = s[a:b]
    part = part.replace("padding(top = 4.dp, bottom = 4.dp)", "padding(top = 1.dp, bottom = 1.dp)", 1)
    part = part.replace("Canvas(Modifier.fillMaxWidth().height(14.dp))", "Canvas(Modifier.fillMaxWidth().height(18.dp))", 1)
    return s[:a] + part + s[b:]

edit("ui/stories/StoriesComponents.kt", stories)

# Match the reference's edge-to-edge royal header by tightening the decorative
# gold separator only; preserve the status-bar inset and all header controls.
def header(s):
    a = s.index("fun SocialBariTopBar(")
    b = s.index("@Composable\nfun CreatePostComposerCard", a)
    part = s[a:b]
    part = part.replace("Canvas(Modifier.fillMaxWidth().height(12.dp))", "Canvas(Modifier.fillMaxWidth().height(9.dp))", 1)
    # The current screenshot shows an oversized empty blue band between the
    # toolbar controls and the gold wave. Normalize the toolbar row to one
    # 52dp height (remove stacked 68dp/48dp height modifiers) while preserving
    # the status-bar inset, horizontal padding, logo and action controls.
    row_start = part.index("Row(")
    modifier_start = part.index("modifier = Modifier", row_start)
    modifier_end = part.index(",\\n", modifier_start)
    row_modifier = part[modifier_start:modifier_end]
    import re
    row_modifier = re.sub(r"\\.height\\(\\d+\\.dp\\)", "", row_modifier)
    row_modifier = row_modifier.replace(".fillMaxWidth()", ".fillMaxWidth()\\n                    .height(52.dp)", 1)
    part = part[:modifier_start] + row_modifier + part[modifier_end:]
    if ".height(68.dp)" in part or row_modifier.count(".height(52.dp)") != 1:
        raise SystemExit("Header height normalization failed; refusing to build with the oversized band.")
    return s[:a] + part + s[b:]

edit("ui/components/SocialBariComponents.kt", header)

# Video feed cards start as the reference's black preview with a centered play
# affordance. The user tap starts the existing ExoPlayer; story playback unchanged.
vp = root / "ui/components/VideoPlayerBox.kt"
v = vp.read_text()
if "tapToPlay: Boolean = false" not in v:
    v = v.replace("    showControls: Boolean = true\n)", "    showControls: Boolean = true,\n    tapToPlay: Boolean = false\n)", 1)
    v = v.replace("import androidx.compose.foundation.background", "import androidx.compose.foundation.background\nimport androidx.compose.foundation.clickable", 1)
    if "import androidx.compose.foundation.layout.size" not in v:
        v = v.replace("import androidx.compose.foundation.layout.padding", "import androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.size", 1)
    v = v.replace("import androidx.compose.material.icons.Icons", "import androidx.compose.material.icons.Icons\nimport androidx.compose.material.icons.rounded.PlayArrow", 1)
    v = v.replace("import androidx.compose.ui.unit.Dp", "import androidx.compose.ui.unit.Dp\nimport androidx.compose.ui.unit.dp", 1) if "import androidx.compose.ui.unit.dp" not in v else v
    v = v.replace("    var muted by remember { mutableStateOf(false) }", "    var muted by remember { mutableStateOf(false) }\n    var userStarted by remember(videoUrl) { mutableStateOf(false) }", 1)
    v = v.replace("            playWhenReady = autoPlay", "            playWhenReady = autoPlay && !tapToPlay", 1)
    v = v.replace("    LaunchedEffect(autoPlay) {\n        exoPlayer.playWhenReady = autoPlay\n    }", "    LaunchedEffect(autoPlay, tapToPlay, userStarted) {\n        exoPlayer.playWhenReady = autoPlay || (tapToPlay && userStarted)\n    }", 1)
    old = """        AndroidView(
            factory = { ctx ->"""
    new = """        if (tapToPlay && !userStarted) {
            Box(
                modifier = Modifier.fillMaxSize()
                    .background(Color.Black)
                    .clickable {
                        userStarted = true
                        exoPlayer.play()
                    },
                contentAlignment = Alignment.Center
            ) {
                Surface(
                    shape = CircleShape,
                    color = Color(0xFF0756E8),
                    modifier = Modifier
                ) {
                    Icon(
                        imageVector = Icons.Rounded.PlayArrow,
                        contentDescription = "Play video",
                        tint = Color.White,
                        modifier = Modifier.padding(8.dp).size(36.dp)
                    )
                }
            }
        } else {
        AndroidView(
            factory = { ctx ->"""
    if old not in v:
        raise SystemExit("VideoPlayerBox AndroidView anchor missing")
    v = v.replace(old, new, 1)
    old_end = """            modifier = Modifier.fillMaxSize()
        )

        Surface(
            shape = CircleShape,"""
    new_end = """            modifier = Modifier.fillMaxSize()
        )
        }

        if (!tapToPlay || userStarted) Surface(
            shape = CircleShape,"""
    if old_end not in v:
        raise SystemExit("VideoPlayerBox player closing anchor missing")
    v = v.replace(old_end, new_end, 1)
    # Use a round play control matching the screenshot; dp size import is already present.
    v = v.replace("modifier = Modifier.padding(8.dp).size(36.dp)", "modifier = Modifier.padding(6.dp).size(38.dp)", 1)
    vp.write_text(v)

# Only feed post videos use tap-to-play. Story videos retain their prior behavior.
post = root / "ui/home/PostComposerAndCards.kt"
p = post.read_text()
old = "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 240.dp)"
if old not in p:
    raise SystemExit("Feed post video call anchor missing")
p = p.replace(old, "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 240.dp, tapToPlay = true)", 1)
post.write_text(p)

print("Applied remaining reference refinements: compact composer/story spacing, refined header wave, and black tap-to-play feed video preview.")
