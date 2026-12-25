from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")
changes = []

def edit_function(path, start_marker, end_marker, edits, label):
    p = root / path
    if not p.is_file():
        raise SystemExit(f"Missing source: {p}")
    source = p.read_text(encoding="utf-8")
    start = source.index(start_marker)
    end = source.index(end_marker, start + len(start_marker))
    block = source[start:end]
    for old, new, name in edits:
        count = block.count(old)
        if count != 1:
            raise SystemExit(f"{name}: expected one match in {label}, found {count}")
        block = block.replace(old, new, 1)
        changes.append(name)
    p.write_text(source[:start] + block + source[end:], encoding="utf-8")

# Home feed content rhythm.
edit_function(
    "ui/home/HomeScreen.kt", "fun HomeScreen(", "\n@Composable",
    [
        ("contentPadding = PaddingValues(16.dp),", "contentPadding = PaddingValues(horizontal = 10.dp, vertical = 8.dp),", "Home feed outer padding"),
        ("verticalArrangement = Arrangement.spacedBy(14.dp)", "verticalArrangement = Arrangement.spacedBy(8.dp)", "Home feed card spacing"),
    ], "HomeScreen"
)

# Composer: scope changes strictly to the composer function.
edit_function(
    "ui/components/SocialBariComponents.kt", "fun CreatePostComposerCard(", "\n@Composable",
    [
        ("Column(modifier = Modifier.padding(16.dp)) {", "Column(modifier = Modifier.padding(12.dp)) {", "Composer inner padding"),
        (".height(48.dp)", ".height(42.dp)", "Composer prompt height"),
        ("Spacer(modifier = Modifier.height(12.dp))", "Spacer(modifier = Modifier.height(8.dp))", "Composer divider spacing"),
        ("Spacer(modifier = Modifier.height(8.dp))", "Spacer(modifier = Modifier.height(5.dp))", "Composer action spacing"),
    ], "CreatePostComposerCard"
)

# Quick action hit area: preserve interactive area while tightening visual padding.
edit_function(
    "ui/components/SocialBariComponents.kt", "private fun ComposerQuickAction(", "\n@Composable",
    [(".padding(horizontal = 10.dp, vertical = 8.dp),", ".padding(horizontal = 8.dp, vertical = 6.dp),", "Composer action padding")],
    "ComposerQuickAction"
)

# Stories: compact card height and story avatar footprint.
edit_function(
    "ui/stories/StoriesComponents.kt", "fun LiveStoriesStrip(", "\n@Composable",
    [
        ("Column(modifier = Modifier.padding(vertical = 14.dp))", "Column(modifier = Modifier.padding(vertical = 8.dp))", "Stories card vertical padding"),
        ("Spacer(modifier = Modifier.height(10.dp))", "Spacer(modifier = Modifier.height(6.dp))", "Stories heading spacing"),
        ("horizontalArrangement = Arrangement.spacedBy(12.dp)", "horizontalArrangement = Arrangement.spacedBy(8.dp)", "Stories item spacing"),
        (".size(66.dp)", ".size(58.dp)", "Story avatar ring size"),
        ("size = 56.dp", "size = 50.dp", "Story avatar image size"),
        ("Spacer(modifier = Modifier.height(6.dp))", "Spacer(modifier = Modifier.height(4.dp))", "Story label spacing"),
    ], "LiveStoriesStrip"
)

# Post card: tighten padding and media height without truncating text or removing actions.
edit_function(
    "ui/home/PostComposerAndCards.kt", "fun FeedPostCard(", "\n@Composable",
    [
        ("Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp))",
         "Column(modifier = Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(6.dp))", "Post card inner spacing"),
        ("VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 240.dp)",
         "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 200.dp)", "Post video height"),
        (".heightIn(min = 180.dp, max = 320.dp)", ".heightIn(min = 150.dp, max = 260.dp)", "Post image height"),
        (".width(240.dp)\n                                    .height(220.dp)", ".width(210.dp)\n                                    .height(190.dp)", "Multi-image media size"),
    ], "FeedPostCard"
)

# Header: only edit the top-bar row, not chips/badges elsewhere in the shared component file.
edit_function(
    "ui/components/SocialBariComponents.kt", "fun SocialBariTopBar(", "\n@Composable",
    [(".padding(horizontal = 12.dp, vertical = 6.dp),", ".padding(horizontal = 10.dp, vertical = 4.dp),", "Header vertical padding")],
    "SocialBariTopBar"
)
# Brand logo is a dedicated function; reduce it slightly.
edit_function(
    "ui/components/SocialBariComponents.kt", "fun SocialBariBrandMark(", "\n@Composable",
    [("modifier = Modifier.size(34.dp).clip(RoundedCornerShape(8.dp))", "modifier = Modifier.size(30.dp).clip(RoundedCornerShape(8.dp))", "Header brand logo size")],
    "SocialBariBrandMark"
)

print("Applied fit-to-screen spacing adjustments:")
for item in changes:
    print(" - " + item)
