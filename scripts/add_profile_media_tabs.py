from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"
s = p.read_text(encoding="utf-8")
original = s

if "val photoUrls = remember(myPosts)" not in s:
    anchor = """    val myPosts = remember(feedData?.posts, profile.userId) {
        feedData?.posts?.filter { it.authorId == profile.userId }.orEmpty()
    }
"""
    replacement = anchor + """    // Derive profile media from existing post documents; no new collection or migration.
    val photoUrls = remember(myPosts) {
        myPosts.filter { PostMediaType.fromRaw(it.mediaType) == PostMediaType.PHOTO ||
            PostMediaType.fromRaw(it.mediaType) == PostMediaType.MULTI_PHOTO }
            .flatMap { it.mediaUrls }.filter { it.isNotBlank() }
    }
    val videoUrls = remember(myPosts) {
        myPosts.filter { PostMediaType.fromRaw(it.mediaType) == PostMediaType.VIDEO }
            .flatMap { it.mediaUrls }.filter { it.isNotBlank() }
    }
"""
    if anchor not in s:
        raise SystemExit("Profile media insertion anchor not found")
    s = s.replace(anchor, replacement, 1)

if "import com.example.data.model.PostMediaType" not in s:
    s = s.replace("import com.example.data.model.ProfileVisibility\n", "import com.example.data.model.ProfileVisibility\nimport com.example.data.model.PostMediaType\n", 1)
if "import com.example.ui.components.VideoPlayerBox" not in s:
    s = s.replace("import com.example.ui.home.FeedViewModel\n", "import com.example.ui.home.FeedViewModel\nimport com.example.ui.components.VideoPlayerBox\n", 1)

old_tabs = """                    TabRow(selectedTabIndex = selectedTab) {
                        Tab(
                            selected = selectedTab == 0,
                            onClick = { selectedTab = 0 },
                            text = { Text(stringResource(R.string.profile_about)) }
                        )
                        Tab(
                            selected = selectedTab == 1,
                            onClick = { selectedTab = 1 },
                            text = { Text("${stringResource(R.string.profile_posts)} (${myPosts.size})") }
                        )
                    }
"""
new_tabs = """                    androidx.compose.material3.ScrollableTabRow(
                        selectedTabIndex = selectedTab,
                        edgePadding = 12.dp
                    ) {
                        Tab(
                            selected = selectedTab == 0,
                            onClick = { selectedTab = 0 },
                            text = { Text(stringResource(R.string.profile_about)) }
                        )
                        Tab(
                            selected = selectedTab == 1,
                            onClick = { selectedTab = 1 },
                            text = { Text("${stringResource(R.string.profile_posts)} (${myPosts.size})") }
                        )
                        Tab(
                            selected = selectedTab == 2,
                            onClick = { selectedTab = 2 },
                            text = { Text("Photos (${photoUrls.size})") }
                        )
                        Tab(
                            selected = selectedTab == 3,
                            onClick = { selectedTab = 3 },
                            text = { Text("Videos (${videoUrls.size})") }
                        )
                    }
"""
if "ScrollableTabRow(" not in s:
    if old_tabs not in s:
        raise SystemExit("Profile tab row anchor not found")
    s = s.replace(old_tabs, new_tabs, 1)

if "selectedTab == 2" not in s:
    old_else = """            } else {
                if (myPosts.isEmpty()) {
"""
    new_else = """            } else if (selectedTab == 1) {
                if (myPosts.isEmpty()) {
"""
    if old_else not in s:
        raise SystemExit("Profile posts branch anchor not found")
    s = s.replace(old_else, new_else, 1)

    close_anchor = """                }
            }
        }
    }

    if (commentsPost != null) {
"""
    media_branches = """                }
            } else if (selectedTab == 2) {
                if (photoUrls.isEmpty()) {
                    item {
                        SectionStatusCard(
                            icon = Icons.Rounded.CameraAlt,
                            title = "Photos",
                            body = "Photos shared in your posts will appear here.",
                            modifier = Modifier.padding(horizontal = 16.dp).widthIn(max = 640.dp)
                        )
                    }
                } else {
                    items(photoUrls.chunked(3)) { rowUrls ->
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp),
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            rowUrls.forEach { url ->
                                AsyncImage(
                                    model = url,
                                    contentDescription = "Profile photo",
                                    contentScale = ContentScale.Crop,
                                    modifier = Modifier.weight(1f).height(116.dp)
                                        .background(MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(10.dp))
                                )
                            }
                            repeat(3 - rowUrls.size) { Spacer(Modifier.weight(1f)) }
                        }
                    }
                }
            } else {
                if (videoUrls.isEmpty()) {
                    item {
                        SectionStatusCard(
                            icon = Icons.Rounded.CameraAlt,
                            title = "Videos",
                            body = "Videos shared in your posts will appear here.",
                            modifier = Modifier.padding(horizontal = 16.dp).widthIn(max = 640.dp)
                        )
                    }
                } else {
                    items(videoUrls) { url ->
                        Box(modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp)) {
                            VideoPlayerBox(videoUrl = url, height = 240.dp)
                        }
                    }
                }
            }
        }
    }

    if (commentsPost != null) {
"""
    if close_anchor not in s:
        raise SystemExit("Profile content branch closing anchor not found")
    s = s.replace(close_anchor, media_branches, 1)

if s == original:
    print("Profile media tabs already applied; no changes needed.")
else:
    p.write_text(s, encoding="utf-8")
    print("Added Photos and Videos tabs using existing post media fields.")
# Hard verification: existing About and Posts branches remain and new media tabs are present.
for marker in ["selectedTab == 0", "selectedTab == 1", "selectedTab == 2", "photoUrls", "videoUrls", "FeedPostCard("]:
    if marker not in s:
        raise SystemExit("Profile media verification failed: " + marker)
