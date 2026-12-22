from pathlib import Path
import sys

root = Path(sys.argv[1])
path = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"
s = path.read_text(encoding="utf-8")

def add_import(value):
    global s
    if value not in s:
        s = s.replace("package com.example.ui.profile\n", "package com.example.ui.profile\n\n" + value, 1)

for imp in [
    "import androidx.compose.foundation.layout.aspectRatio",
    "import androidx.compose.foundation.shape.RoundedCornerShape",
    "import androidx.compose.ui.draw.clip",
    "import androidx.compose.material.icons.rounded.Share",
    "import androidx.compose.material.icons.rounded.Collections",
    "import androidx.compose.material.icons.rounded.People",
    "import androidx.compose.material3.ScrollableTabRow",
    "import com.example.data.repository.SocialGraphRepository",
    "import com.google.firebase.firestore.FirebaseFirestore",
    "import android.content.Intent",
]:
    add_import(imp)

anchor = """    val commentsState by feedViewModel.activeComments.collectAsStateWithLifecycle()
    var commentsPost by remember { mutableStateOf<SocialPost?>(null) }
"""
state = anchor + """    val socialGraphRepository = remember { SocialGraphRepository(FirebaseFirestore.getInstance()) }
    val friendships by socialGraphRepository.observeFriendships().collectAsStateWithLifecycle(initialValue = emptyList())
    var friendProfiles by remember(profile.userId) { mutableStateOf<List<UserProfile>>(emptyList()) }
    var friendsLoading by remember(profile.userId) { mutableStateOf(true) }
    LaunchedEffect(friendships, profile.userId) {
        val friendIds = friendships.mapNotNull { friendship ->
            friendship.userIds.firstOrNull { it != profile.userId }
        }.distinct()
        friendsLoading = true
        friendProfiles = socialGraphRepository.fetchFriendProfiles(friendIds).getOrDefault(emptyList())
        friendsLoading = false
    }
    val context = androidx.compose.ui.platform.LocalContext.current
"""
if "val socialGraphRepository = remember" not in s:
    if anchor not in s: raise SystemExit("Profile state insertion anchor missing")
    s = s.replace(anchor, state, 1)

anchor = """    val myPosts = remember(feedData?.posts, profile.userId) {
        feedData?.posts?.filter { it.authorId == profile.userId }.orEmpty()
    }
"""
if "val myPhotos = remember(myPosts)" not in s:
    if anchor not in s: raise SystemExit("Profile posts anchor missing")
    s = s.replace(anchor, anchor + """    val myPhotos = remember(myPosts) {
        myPosts.filter { it.mediaType == "PHOTO" || it.mediaType == "MULTI_PHOTO" || it.mediaType == "VIDEO" }
            .flatMap { it.mediaUrls }.distinct()
    }
""", 1)

actions_anchor = """                actions = {
                    IconButton(
                        onClick = onOpenSettings,
"""
if "profile_share_button" not in s:
    if actions_anchor not in s: raise SystemExit("Profile action insertion anchor missing")
    share = """                actions = {
                    IconButton(onClick = {
                        val sendIntent = Intent(Intent.ACTION_SEND).apply {
                            type = "text/plain"
                            putExtra(Intent.EXTRA_TEXT, "Find me on Social-Bari: @${profile.username}")
                        }
                        try {
                            context.startActivity(Intent.createChooser(sendIntent, "Share profile"))
                        } catch (_: Exception) {
                            // System sharing is optional on restricted devices.
                        }
                    }, modifier = Modifier.testTag("profile_share_button")) {
                        Icon(Icons.Rounded.Share, contentDescription = "Share profile")
                    }
                    IconButton(
                        onClick = onOpenSettings,
"""
    s = s.replace(actions_anchor, share, 1)

start = s.find("                    TabRow(selectedTabIndex = selectedTab) {")
end = s.find("\n\n                    Spacer(modifier = Modifier.height(16.dp))", start)
if start < 0 or end < 0: raise SystemExit("Profile tab row anchor missing")
s = s[:start] + """                    ScrollableTabRow(selectedTabIndex = selectedTab, edgePadding = 8.dp) {
                        Tab(selected = selectedTab == 0, onClick = { selectedTab = 0 }, text = { Text(stringResource(R.string.profile_about)) })
                        Tab(selected = selectedTab == 1, onClick = { selectedTab = 1 }, text = { Text("Posts (${myPosts.size})") })
                        Tab(selected = selectedTab == 2, onClick = { selectedTab = 2 }, text = { Text("Photos (${myPhotos.size})") })
                        Tab(selected = selectedTab == 3, onClick = { selectedTab = 3 }, text = { Text("Friends (${friendProfiles.size})") })
                    }""" + s[end:]

start = s.find("            if (selectedTab == 0) {")
end = s.find("\n        }\n    }\n\n    if (commentsPost != null)", start)
if start < 0 or end < 0: raise SystemExit("Profile tab content anchor missing")
content = """            when (selectedTab) {
                0 -> item {
                    Card(
                        modifier = Modifier.fillMaxWidth().widthIn(max = 680.dp).padding(horizontal = 16.dp),
                        shape = RoundedCornerShape(8.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
                    ) {
                        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                            Text("Intro", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            if (!profile.bio.isNullOrBlank()) Text(profile.bio, style = MaterialTheme.typography.bodyMedium)
                            if (!profile.city.isNullOrBlank()) AboutRow("Lives in", profile.city)
                            AboutRow("Username", "@${profile.username}")
                            AboutRow("Profile audience", profile.visibilityEnum.name.lowercase().replaceFirstChar { it.uppercase() })
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            Text("Social details", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                            AboutRow("Friends", profile.friendsCount.toString())
                            AboutRow("Followers", profile.followersCount.toString())
                            AboutRow("Following", profile.followingCount.toString())
                            AboutRow("Posts", myPosts.size.toString())
                            OutlinedButton(onClick = onEditProfile, modifier = Modifier.fillMaxWidth().testTag("profile_edit_details_button")) {
                                Icon(Icons.Rounded.Edit, contentDescription = null, modifier = Modifier.size(16.dp))
                                Spacer(Modifier.width(6.dp)); Text("Edit profile details")
                            }
                        }
                    }
                }
                1 -> {
                    if (myPosts.isEmpty()) {
                        item { SectionStatusCard(icon = Icons.Rounded.Person, title = "Posts", body = stringResource(R.string.feed_no_posts_yet), modifier = Modifier.padding(horizontal = 16.dp).widthIn(max = 640.dp)) }
                    } else {
                        items(myPosts, key = { "profile-post-${it.id}" }) { post ->
                            val myReaction = feedData?.reactionsByTarget?.get("POST_${post.id}")
                            val isSaved = post.id in (feedData?.savedItemIds ?: emptySet())
                            Box(modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) {
                                FeedPostCard(
                                    post = post, currentUserId = profile.userId, myReaction = myReaction, isSaved = isSaved,
                                    onAuthorClick = {},
                                    onReactionSelected = { feedViewModel.toggleReaction(post, profile, it) },
                                    onOpenComments = { commentsPost = post; feedViewModel.openComments(post.id) },
                                    onShareClick = { feedViewModel.sharePost(post, profile, null) },
                                    onSaveToggle = { feedViewModel.toggleSavePost(post, isSaved) },
                                    onEditPost = {}, onDeletePost = { feedViewModel.deletePost(post.id) }, onReportPost = {}
                                )
                            }
                        }
                    }
                }
                2 -> {
                    if (myPhotos.isEmpty()) {
                        item { SectionStatusCard(icon = Icons.Rounded.Collections, title = "Photos and videos", body = "Photos and videos you share in posts will appear here.", modifier = Modifier.padding(horizontal = 16.dp).widthIn(max = 640.dp)) }
                    } else {
                        items(myPhotos.chunked(3), key = { it.joinToString("|") }) { rowPhotos ->
                            Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                rowPhotos.forEach { url ->
                                    AsyncImage(model = url, contentDescription = "Profile media", contentScale = ContentScale.Crop,
                                        modifier = Modifier.weight(1f).aspectRatio(1f).clip(RoundedCornerShape(6.dp)))
                                }
                                repeat(3 - rowPhotos.size) { Spacer(Modifier.weight(1f).aspectRatio(1f)) }
                            }
                        }
                    }
                }
                else -> {
                    if (friendsLoading) {
                        item { Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator() } }
                    } else if (friendProfiles.isEmpty()) {
                        item { SectionStatusCard(icon = Icons.Rounded.People, title = "Friends", body = "Your friends will appear here.", modifier = Modifier.padding(horizontal = 16.dp).widthIn(max = 640.dp)) }
                    } else {
                        items(friendProfiles, key = { "profile-friend-${it.userId}" }) { friend ->
                            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp), shape = RoundedCornerShape(8.dp),
                                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)) {
                                Row(Modifier.fillMaxWidth().padding(10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    UserAvatar(fullName = friend.fullName, photoUrl = friend.photoUrl, size = 48.dp)
                                    Column(Modifier.weight(1f)) {
                                        Text(friend.fullName, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                                        Text("@${friend.username}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                }
                            }
                        }
                    }
                }
            }"""
s = s[:start] + content + s[end:]
path.write_text(s, encoding="utf-8")
print("Installed Social-Bari Profile: About, Posts, Photos/Videos, Friends, cover/avatar editing and profile sharing.")
