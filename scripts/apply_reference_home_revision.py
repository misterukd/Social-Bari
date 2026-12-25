from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")

def edit(rel, fn):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Required source missing: {p}")
    before = p.read_text()
    after = fn(before)
    if after == before:
        raise SystemExit(f"Reference redesign did not change {rel}; refusing a no-op build.")
    p.write_text(after)

def add_import(s, line, anchor):
    return s if line in s else s.replace(anchor, anchor + "\n" + line, 1)

def home(s):
    imports = [
        ("import androidx.compose.foundation.background", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.foundation.border", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.foundation.clickable", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.foundation.layout.height", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.ui.draw.clip", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.ui.graphics.Brush", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.ui.graphics.Color", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.material.icons.rounded.LocalFireDepartment", "import androidx.compose.foundation.layout.Arrangement"),
        ("import androidx.compose.material.icons.rounded.Star", "import androidx.compose.foundation.layout.Arrangement"),
    ]
    for line, anchor in imports:
        s = add_import(s, line, anchor)
    s = s.replace(
        "modifier = modifier.fillMaxSize(),\n        snackbarHost = { SnackbarHost(snackbarHostState) },",
        "modifier = modifier.fillMaxSize(),\n        contentWindowInsets = androidx.compose.foundation.layout.WindowInsets(0, 0, 0, 0),\n        snackbarHost = { SnackbarHost(snackbarHostState) },", 1)
    s = s.replace("contentPadding = PaddingValues(16.dp),",
                  "contentPadding = PaddingValues(start = 8.dp, top = 8.dp, end = 8.dp, bottom = 10.dp),", 1)
    s = s.replace("verticalArrangement = Arrangement.spacedBy(14.dp)",
                  "verticalArrangement = Arrangement.spacedBy(12.dp)", 1)
    marker = "LiveStoriesStrip("
    a = s.index("            item {\n                Row(", s.index(marker))
    b = s.index("\n            when (val ui = feedState)", a)
    replacement = '''            item {
                Row(
                    modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        Modifier.weight(1f).height(42.dp).clip(RoundedCornerShape(28.dp))
                            .background(Brush.horizontalGradient(listOf(Color(0xFFFFF2B8), Color(0xFFFFD84D))))
                            .border(2.dp, Color(0xFFE5B82F), RoundedCornerShape(28.dp))
                            .clickable { feedViewModel.setSortMode(FeedSortMode.LATEST) },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.LocalFireDepartment, contentDescription = stringResource(R.string.feed_sort_latest), tint = Color(0xFF986000), modifier = Modifier.size(27.dp))
                    }
                    Box(
                        Modifier.weight(1f).height(42.dp).clip(RoundedCornerShape(28.dp))
                            .background(Color(0xFFEAF2FF)).border(2.dp, Color(0xFF9ABCF0), RoundedCornerShape(28.dp))
                            .clickable { feedViewModel.setSortMode(FeedSortMode.POPULAR) },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.Star, contentDescription = stringResource(R.string.feed_sort_popular), tint = Color(0xFF0646C8), modifier = Modifier.size(29.dp))
                    }
                    Box(
                        Modifier.weight(1f).height(42.dp).clip(RoundedCornerShape(28.dp))
                            .background(Color(0xFFEAF2FF)).border(2.dp, Color(0xFF9ABCF0), RoundedCornerShape(28.dp))
                            .clickable { showSavedDialog = true }.testTag("home_saved_posts_button"),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Rounded.Bookmark, contentDescription = stringResource(R.string.feed_saved_items_title), tint = Color(0xFF0646C8), modifier = Modifier.size(29.dp))
                    }
                }
            }
'''
    return s[:a] + replacement + s[b:]

def composer(s):
    a = s.index("fun CreatePostComposerCard(")
    b = s.index("private fun ComposerQuickAction(", a)
    part = s[a:b]
    part = part.replace("Column(modifier = Modifier.padding(16.dp))",
                        "Column(modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp))", 1)
    part = part.replace("size = 44.dp", "size = 56.dp", 1)
    part = part.replace("Spacer(modifier = Modifier.height(12.dp))",
                        "Spacer(modifier = Modifier.height(10.dp))", 1)
    part = part.replace("Spacer(modifier = Modifier.height(8.dp))",
                        "Spacer(modifier = Modifier.height(4.dp))", 1)
    old = '''            Row(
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
            }'''
    new = '''            Row(modifier = Modifier.fillMaxWidth().height(44.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f), contentAlignment = Alignment.Center) {
                    IconButton(onClick = onComposerClick) {
                        Icon(Icons.Rounded.PhotoLibrary, contentDescription = stringResource(R.string.composer_photo), tint = Color(0xFF0755D9), modifier = Modifier.size(30.dp))
                    }
                }
                Box(Modifier.width(1.dp).height(32.dp).background(Color(0xFF9CB7DC)))
                Box(Modifier.weight(1f), contentAlignment = Alignment.Center) {
                    IconButton(onClick = onComposerClick) {
                        Icon(Icons.Rounded.Mood, contentDescription = stringResource(R.string.composer_feeling), tint = Color(0xFFD5A928), modifier = Modifier.size(30.dp))
                    }
                }
                Box(Modifier.width(1.dp).height(32.dp).background(Color(0xFF9CB7DC)))
                Box(Modifier.weight(1f), contentAlignment = Alignment.Center) {
                    IconButton(onClick = onComposerClick) {
                        Icon(Icons.Rounded.LocationOn, contentDescription = stringResource(R.string.composer_location), tint = Color(0xFF0755D9), modifier = Modifier.size(30.dp))
                    }
                }
            }'''
    if old not in part:
        raise SystemExit("Composer action row anchor missing.")
    part = part.replace(old, new, 1)
    return s[:a] + part + s[b:]

def stories(s):
    for line in [
        "import androidx.compose.foundation.Canvas",
        "import androidx.compose.material.icons.rounded.ChevronRight",
        "import androidx.compose.material.icons.rounded.PhotoLibrary",
        "import androidx.compose.ui.graphics.Path",
    ]:
        s = add_import(s, line, "import androidx.compose.foundation.background")
    a = s.index("fun LiveStoriesStrip(")
    b = s.index("@Composable\nfun CreateStoryDialog", a)
    fn = '''fun LiveStoriesStrip(
    currentProfile: UserProfile,
    stories: List<StoryItem>,
    viewedIds: Set<String>,
    onAddStoryClick: () -> Unit,
    onStoryClick: (StoryItem) -> Unit,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        elevation = CardDefaults.cardElevation(defaultElevation = 6.dp)
    ) {
        Column {
            Row(
                modifier = Modifier.fillMaxWidth()
                    .background(Brush.horizontalGradient(listOf(Color(0xFF0860E8), Color(0xFF082E9A))))
                    .height(42.dp).padding(horizontal = 18.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(Icons.Rounded.PhotoLibrary, contentDescription = null, tint = Color.White, modifier = Modifier.size(25.dp))
                    Text(stringResource(R.string.stories_title), color = Color.White, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                }
                Icon(Icons.Rounded.ChevronRight, contentDescription = stringResource(R.string.stories_title), tint = Color.White, modifier = Modifier.size(30.dp))
            }
            LazyRow(
                modifier = Modifier.fillMaxWidth().height(104.dp),
                contentPadding = PaddingValues(horizontal = 36.dp, vertical = 7.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                item {
                    Box(
                        modifier = Modifier.size(80.dp).clickable(onClick = onAddStoryClick)
                            .border(2.dp, Color(0xFF1649B8), CircleShape).padding(4.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        UserAvatar(fullName = currentProfile.fullName, photoUrl = currentProfile.photoUrl, size = 70.dp)
                        Box(
                            modifier = Modifier.align(Alignment.BottomEnd).size(25.dp).clip(CircleShape)
                                .background(Color(0xFF0755D9)).border(2.dp, Color.White, CircleShape),
                            contentAlignment = Alignment.Center
                        ) { Icon(Icons.Rounded.Add, contentDescription = stringResource(R.string.stories_add), tint = Color.White, modifier = Modifier.size(17.dp)) }
                    }
                }
                items(stories.filter { it.authorId != currentProfile.userId }, key = { it.id }) { story ->
                    Box(
                        modifier = Modifier.size(80.dp).clickable { onStoryClick(story) }
                            .border(2.dp, if (story.id in viewedIds) Color.LightGray else Color(0xFF1649B8), CircleShape).padding(4.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        UserAvatar(fullName = story.authorName, photoUrl = story.mediaUrl ?: story.authorPhotoUrl, size = 70.dp)
                    }
                }
            }
            Canvas(Modifier.fillMaxWidth().height(14.dp)) {
                val w = size.width
                val h = size.height
                val gold = Path().apply {
                    moveTo(0f, h * 0.25f)
                    cubicTo(w * 0.28f, h * 0.8f, w * 0.55f, h * 0.8f, w, 0f)
                    lineTo(w, h * 0.45f)
                    cubicTo(w * 0.58f, h, w * 0.28f, h, 0f, h * 0.7f)
                    close()
                }
                drawPath(gold, Brush.horizontalGradient(listOf(Color(0xFFFFE46B), Color(0xFFD8A51E))))
                val blue = Path().apply {
                    moveTo(0f, h * 0.7f)
                    cubicTo(w * 0.35f, h, w * 0.68f, h * 0.8f, w, h * 0.3f)
                    lineTo(w, h)
                    lineTo(0f, h)
                    close()
                }
                drawPath(blue, Brush.horizontalGradient(listOf(Color(0xFF4F9CEB), Color(0xFF1649B8))))
            }
        }
    }
}

'''
    return s[:a] + fn + s[b:]

def nav(s):
    s = add_import(s, "import androidx.compose.foundation.layout.height", "import androidx.compose.foundation.layout.fillMaxSize")
    s = add_import(s, "import androidx.compose.ui.graphics.Color", "import androidx.compose.ui.Modifier")
    old = '''                        NavigationBar(
                            containerColor = MaterialTheme.colorScheme.surface,
                            windowInsets = WindowInsets.navigationBars
                        ) {'''
    new = '''                        NavigationBar(
                            modifier = Modifier.height(48.dp),
                            containerColor = Color(0xFF082F91),
                            windowInsets = WindowInsets.navigationBars
                        ) {'''
    if old not in s:
        raise SystemExit("Bottom navigation container anchor missing.")
    s = s.replace(old, new, 1)
    old = '''                                    icon = { Icon(if (selected) tab.selectedIcon else tab.unselectedIcon, contentDescription = label) },
                                    label = { Text(label) },
                          colors = NavigationBarItemDefaults.colors(
                              selectedIconColor = MaterialTheme.colorScheme.onSecondaryContainer,
                              selectedTextColor = MaterialTheme.colorScheme.secondary,
                              indicatorColor = MaterialTheme.colorScheme.secondaryContainer,
                              unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
                              unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant
                          ),'''
    new = '''                                    icon = { Icon(if (selected) tab.selectedIcon else tab.unselectedIcon, contentDescription = label, modifier = Modifier.size(27.dp)) },
                                    label = null,
                                    alwaysShowLabel = false,
                          colors = NavigationBarItemDefaults.colors(
                              selectedIconColor = Color(0xFF5B3C00),
                              selectedTextColor = Color(0xFF5B3C00),
                              indicatorColor = Color(0xFFFFE9A0),
                              unselectedIconColor = Color.White,
                              unselectedTextColor = Color.White
                          ),'''
    if old not in s:
        raise SystemExit("Bottom navigation item anchor missing.")
    return s.replace(old, new, 1)

def palette(s):
    values = {
        "val BariBlue = Color(0xFF1746D1)": "val BariBlue = Color(0xFF1749C9)",
        "val BariBlueDark = Color(0xFF0B1F4D)": "val BariBlueDark = Color(0xFF082E91)",
        "val LightBackground = Color(0xFFF5F7FF)": "val LightBackground = Color(0xFFF3F6FF)",
        "val LightSurfaceVariant = Color(0xFFEAF0FF)": "val LightSurfaceVariant = Color(0xFFF0F3FF)",
        "val LightOnSurface = Color(0xFF101B36)": "val LightOnSurface = Color(0xFF172033)",
    }
    for old, new in values.items():
        if old not in s and new not in s:
            raise SystemExit("Missing palette token: " + old)
        s = s.replace(old, new)
    return s

edit("ui/home/HomeScreen.kt", home)
edit("ui/components/SocialBariComponents.kt", composer)
edit("ui/stories/StoriesComponents.kt", stories)
edit("MainActivity.kt", nav)
edit("core/designsystem/Color.kt", palette)
print("Reference-home layout, composer, stories, navigation and palette applied.")
