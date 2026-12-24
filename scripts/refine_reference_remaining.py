from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")

def edit(rel, fn):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Required generated source missing: {p}")
    s = p.read_text()
    out = fn(s)
    if out == s:
        return
    p.write_text(out)

# Preserve approved composer dimensions and accessible touch targets.
def composer(s):
    import re
    a = s.index("fun CreatePostComposerCard(")
    b = s.index("@Composable\\nfun StoriesStrip", a)
    part = s[a:b]
    # Preserve the reference card's compact outer spacing and medium avatar.
    part = part.replace("Modifier.padding(12.dp)", "Modifier.padding(horizontal = 12.dp, vertical = 6.dp)", 1)
    part = part.replace("padding(horizontal = 12.dp, vertical = 3.dp)", "padding(horizontal = 12.dp, vertical = 6.dp)", 1)
    avatar_start = part.index("UserAvatar(")
    avatar_end = part.index(")", avatar_start) + 1
    avatar_call = part[avatar_start:avatar_end]
    avatar_call, avatar_count = re.subn(r"size = \\d+\\.dp", "size = 56.dp", avatar_call, count=1)
    if avatar_count != 1:
        raise SystemExit("Composer avatar size anchor missing")
    part = part[:avatar_start] + avatar_call + part[avatar_end:]
    # Set the prompt pill's height structurally; earlier stages may leave it at 40, 48 or 58dp.
    prompt_start = part.index("Surface(")
    prompt_end = part.index('testTag("composer_prompt_button")', prompt_start)
    prompt = part[prompt_start:prompt_end]
    prompt, count = re.subn(r"\\.height\\(\\d+\\.dp\\)", ".height(48.dp)", prompt, count=1)
    if count != 1:
        raise SystemExit("Composer prompt height anchor missing")
    part = part[:prompt_start] + prompt + part[prompt_end:]
    s = s[:a] + part + s[b:]
    # The icon-only action renderer keeps a 44dp touch target and 34dp artwork.
    a = s.index("private fun ComposerQuickAction(")
    b = s.index("@Composable\\nfun StoriesStrip", a)
    part = s[a:b]
    part, count = re.subn(r"\\.height\\(\\d+\\.dp\\)", ".height(44.dp)", part, count=1)
    if count != 1:
        raise SystemExit("Composer action height anchor missing")
    part = re.sub(r"Modifier\\.size\\(\\d+\\.dp\\)", "Modifier.size(34.dp)", part, count=1)
    return s[:a] + part + s[b:]

edit("ui/components/SocialBariComponents.kt", composer)

# Keep the Home filter pills equal-sized and close to the approved 1st screenshot.
def filters(s):
    a = s.index("LiveStoriesStrip(")
    b = s.index("when (val ui = feedState)", a)
    part = s[a:b]
    part = part.replace(".height(40.dp)", ".height(44.dp)")
    part = part.replace(".height(48.dp)", ".height(44.dp)")
    return s[:a] + part + s[b:]

edit("ui/home/HomeScreen.kt", filters)

# Keep story spacing and footer dimensions consistent with the approved reference.
def stories(s):
    a = s.index("fun LiveStoriesStrip(")
    b = s.index("@Composable\nfun CreateStoryDialog", a)
    part = s[a:b]
    part = part.replace("padding(top = 4.dp, bottom = 4.dp)", "padding(top = 1.dp, bottom = 1.dp)", 1)
    part = part.replace("Canvas(Modifier.fillMaxWidth().height(18.dp))", "Canvas(Modifier.fillMaxWidth().height(14.dp))", 1)
    return s[:a] + part + s[b:]

edit("ui/stories/StoriesComponents.kt", stories)

# Match the reference's edge-to-edge royal header by tightening the decorative
# gold separator only; preserve the status-bar inset and all header controls.
def header(s):
    a = s.index("fun SocialBariTopBar(")
    b = s.index("@Composable\nfun CreatePostComposerCard", a)
    part = s[a:b]
    part = part.replace("Canvas(Modifier.fillMaxWidth().height(9.dp))", "Canvas(Modifier.fillMaxWidth().height(12.dp))", 1)
    # The current screenshot shows an oversized empty blue band between the
    # toolbar controls and the gold wave. Normalize the toolbar row to one
    # 52dp height (remove stacked 68dp/48dp height modifiers) while preserving
    # the status-bar inset, horizontal padding, logo and action controls.
    row_start = part.index("Row(")
    modifier_start = part.index("modifier = Modifier", row_start)
    modifier_end = part.index(",\n", modifier_start)
    row_modifier = part[modifier_start:modifier_end]
    import re
    row_modifier = re.sub(r"\.height\(\d+\.dp\)", "", row_modifier)
    row_modifier = row_modifier.replace(".fillMaxWidth()", ".fillMaxWidth()\n                    .height(56.dp)", 1)
    row_modifier = row_modifier.replace(".padding(horizontal = 14.dp, vertical = 2.dp)", ".padding(horizontal = 14.dp)", 1)
    part = part[:modifier_start] + row_modifier + part[modifier_end:]
    if ".height(68.dp)" in part or row_modifier.count(".height(56.dp)") != 1:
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

# Hard checks: fail the build rather than silently shipping a mismatched home layout.
components = (root / "ui/components/SocialBariComponents.kt").read_text()
home = (root / "ui/home/HomeScreen.kt").read_text()
stories = (root / "ui/stories/StoriesComponents.kt").read_text()
checks = {
    "full-height 48dp composer prompt": ".height(48.dp)" in components[components.index("fun CreatePostComposerCard("):components.index("fun StoriesStrip(")],
    "56dp composer avatar": "size = 56.dp" in components[components.index("fun CreatePostComposerCard("):components.index("fun StoriesStrip(")],
    "44dp composer action target": ".height(44.dp)" in components[components.index("private fun ComposerQuickAction("):components.index("fun StoriesStrip(")],
    "56dp header row": ".height(56.dp)" in components[components.index("fun SocialBariTopBar("):components.index("fun CreatePostComposerCard(")],
    "14dp story wave": "Canvas(Modifier.fillMaxWidth().height(14.dp))" in stories,
    "equal 44dp feed filters": home.count(".height(44.dp)") >= 3,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Approved first-reference layout verification failed: " + ", ".join(failed))

print("Applied reference refinements: preserved composer/story spacing, refined header wave, and black tap-to-play feed video preview.")
