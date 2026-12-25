from pathlib import Path
import re

root = Path("source/socialbari_work/app/src/main/java/com/example")
changes = []

def replace_once(path, old, new, label):
    p = root / path
    if not p.is_file():
        raise SystemExit(f"Missing source: {p}")
    s = p.read_text(encoding="utf-8")
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    changes.append(label)

# Tighter home feed rhythm: less outer padding and less empty space between cards.
replace_once("ui/home/HomeScreen.kt",
             "contentPadding = PaddingValues(16.dp),",
             "contentPadding = PaddingValues(horizontal = 10.dp, vertical = 8.dp),",
             "Home feed outer padding")
replace_once("ui/home/HomeScreen.kt",
             "verticalArrangement = Arrangement.spacedBy(14.dp)",
             "verticalArrangement = Arrangement.spacedBy(8.dp)",
             "Home feed card spacing")

# Composer: reduce card padding and prompt height while keeping the controls tappable.
replace_once("ui/components/SocialBariComponents.kt",
             "Column(modifier = Modifier.padding(16.dp)) {",
             "Column(modifier = Modifier.padding(12.dp)) {",
             "Composer inner padding")
replace_once("ui/components/SocialBariComponents.kt",
             ".height(48.dp)",
             ".height(42.dp)",
             "Composer prompt height")
replace_once("ui/components/SocialBariComponents.kt",
             "Spacer(modifier = Modifier.height(12.dp))",
             "Spacer(modifier = Modifier.height(8.dp))",
             "Composer divider spacing")
replace_once("ui/components/SocialBariComponents.kt",
             "Spacer(modifier = Modifier.height(8.dp))",
             "Spacer(modifier = Modifier.height(5.dp))",
             "Composer action spacing")
replace_once("ui/components/SocialBariComponents.kt",
             ".padding(horizontal = 10.dp, vertical = 8.dp),",
             ".padding(horizontal = 8.dp, vertical = 6.dp),",
             "Composer action padding")

# Stories strip: remove excess vertical whitespace and make story circles slightly smaller.
stories_path = root / "ui/stories/StoriesComponents.kt"
if not stories_path.is_file():
    raise SystemExit(f"Missing stories source: {stories_path}")
stories = stories_path.read_text(encoding="utf-8")
start = stories.index("fun LiveStoriesStrip(")
end = stories.index("\n@Composable", start + 10)
block = stories[start:end]
for old, new, label in [
    ("Column(modifier = Modifier.padding(vertical = 14.dp))", "Column(modifier = Modifier.padding(vertical = 8.dp))", "Stories card vertical padding"),
    ("Spacer(modifier = Modifier.height(10.dp))", "Spacer(modifier = Modifier.height(6.dp))", "Stories heading spacing"),
    ("horizontalArrangement = Arrangement.spacedBy(12.dp)", "horizontalArrangement = Arrangement.spacedBy(8.dp)", "Stories item spacing"),
    (".size(66.dp)", ".size(58.dp)", "Story avatar ring size"),
    ("size = 56.dp", "size = 50.dp", "Story avatar image size"),
    ("Spacer(modifier = Modifier.height(6.dp))", "Spacer(modifier = Modifier.height(4.dp))", "Story label spacing"),
]:
    if block.count(old) != 1:
        raise SystemExit(f"{label}: expected one match, found {block.count(old)}")
    block = block.replace(old, new, 1)
stories_path.write_text(stories[:start] + block + stories[end:], encoding="utf-8")
changes.extend(["Stories card vertical padding", "Stories heading spacing", "Stories item spacing", "Story avatar ring size", "Story avatar image size", "Story label spacing"])

# Post card: compact content spacing and media height without hiding text or controls.
post_path = root / "ui/home/PostComposerAndCards.kt"
posts = post_path.read_text(encoding="utf-8")
start = posts.index("fun FeedPostCard(")
end = posts.index("\n@Composable", start + 10)
block = posts[start:end]
for old, new, label in [
    ("Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp))",
     "Column(modifier = Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(6.dp))",
     "Post card inner spacing"),
    ("VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 240.dp)",
     "VideoPlayerBox(videoUrl = post.mediaUrls.first(), height = 200.dp)",
     "Post video height"),
    (".heightIn(min = 180.dp, max = 320.dp)", ".heightIn(min = 150.dp, max = 260.dp)",
     "Post image height"),
    (".width(240.dp)\n                                    .height(220.dp)", ".width(210.dp)\n                                    .height(190.dp)",
     "Multi-image media size"),
]:
    if block.count(old) != 1:
        raise SystemExit(f"{label}: expected one match, found {block.count(old)}")
    block = block.replace(old, new, 1)
post_path.write_text(posts[:start] + block + posts[end:], encoding="utf-8")
changes.extend(["Post card inner spacing", "Post video height", "Post image height", "Multi-image media size"])

# Compact the brand header's vertical padding and logo/avatar proportions.
replace_once("ui/components/SocialBariComponents.kt",
             ".padding(horizontal = 12.dp, vertical = 6.dp),",
             ".padding(horizontal = 10.dp, vertical = 4.dp),",
             "Header vertical padding")
replace_once("ui/components/SocialBariComponents.kt",
             "modifier = Modifier.size(34.dp).clip(RoundedCornerShape(8.dp))",
             "modifier = Modifier.size(30.dp).clip(RoundedCornerShape(8.dp))",
             "Header brand logo size")

print("Applied fit-to-screen spacing adjustments:")
for item in changes:
    print(" - " + item)
