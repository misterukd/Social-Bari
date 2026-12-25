from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")
changes = []

def replace_exact(path, old, new, label):
    p = root / path
    if not p.is_file():
        raise SystemExit(f"Missing source: {p}")
    source = p.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source match, found {count}")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")
    changes.append(label)

# Replace only exact, uniquely occurring layout declarations. No function-boundary
# parsing is needed, so this also works when a composable is the last declaration.
replace_exact("ui/home/HomeScreen.kt",
    "contentPadding = PaddingValues(16.dp),",
    "contentPadding = PaddingValues(horizontal = 10.dp, vertical = 8.dp),",
    "Home feed outer padding")
replace_exact("ui/home/HomeScreen.kt",
    "verticalArrangement = Arrangement.spacedBy(14.dp)",
    "verticalArrangement = Arrangement.spacedBy(8.dp)",
    "Home feed card spacing")

replace_exact("ui/components/SocialBariComponents.kt",
    "Column(modifier = Modifier.padding(16.dp)) {",
    "Column(modifier = Modifier.padding(12.dp)) {",
    "Composer inner padding")
replace_exact("ui/components/SocialBariComponents.kt",
    ".height(48.dp)",
    ".height(42.dp)",
    "Composer prompt height")
replace_exact("ui/components/SocialBariComponents.kt",
    "Spacer(modifier = Modifier.height(12.dp))",
    "Spacer(modifier = Modifier.height(8.dp))",
    "Composer divider spacing")
replace_exact("ui/components/SocialBariComponents.kt",
    ".padding(horizontal = 10.dp, vertical = 8.dp),",
    ".padding(horizontal = 8.dp, vertical = 6.dp),",
    "Composer action padding")

replace_exact("ui/stories/StoriesComponents.kt",
    "Column(modifier = Modifier.padding(vertical = 14.dp))",
    "Column(modifier = Modifier.padding(vertical = 8.dp))",
    "Stories card vertical padding")
replace_exact("ui/stories/StoriesComponents.kt",
    "Spacer(modifier = Modifier.height(10.dp))",
    "Spacer(modifier = Modifier.height(6.dp))",
    "Stories heading spacing")
replace_exact("ui/stories/StoriesComponents.kt",
    "horizontalArrangement = Arrangement.spacedBy(12.dp)",
    "horizontalArrangement = Arrangement.spacedBy(8.dp)",
    "Stories item spacing")
replace_exact("ui/stories/StoriesComponents.kt",
    ".size(66.dp)",
    ".size(58.dp)",
    "Story avatar ring size")
replace_exact("ui/stories/StoriesComponents.kt",
    "size = 56.dp",
    "size = 50.dp",
    "Story avatar image size")
replace_exact("ui/stories/StoriesComponents.kt",
    "Spacer(modifier = Modifier.height(6.dp))",
    "Spacer(modifier = Modifier.height(4.dp))",
    "Story label spacing")

replace_exact("ui/home/PostComposerAndCards.kt",
    "Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp))",
    "Column(modifier = Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(6.dp))",
    "Post card inner spacing")
replace_exact("ui/home/PostComposerAndCards.kt",
    "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 240.dp)",
    "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 200.dp)",
    "Post video height")
replace_exact("ui/home/PostComposerAndCards.kt",
    ".heightIn(min = 180.dp, max = 320.dp)",
    ".heightIn(min = 150.dp, max = 260.dp)",
    "Post image height")
replace_exact("ui/home/PostComposerAndCards.kt",
    ".width(240.dp)\n                                    .height(220.dp)",
    ".width(210.dp)\n                                    .height(190.dp)",
    "Multi-image media size")

replace_exact("ui/components/SocialBariComponents.kt",
    ".padding(horizontal = 12.dp, vertical = 6.dp),",
    ".padding(horizontal = 10.dp, vertical = 4.dp),",
    "Header vertical padding")
replace_exact("ui/components/SocialBariComponents.kt",
    "modifier = Modifier.size(34.dp).clip(RoundedCornerShape(8.dp))",
    "modifier = Modifier.size(30.dp).clip(RoundedCornerShape(8.dp))",
    "Header brand logo size")

print("Applied fit-to-screen spacing adjustments:")
for item in changes:
    print(" - " + item)
