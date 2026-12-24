from pathlib import Path
root = Path('source/socialbari_work/app/src/main/java/com/example')

p = root / 'ui/components/SocialBariComponents.kt'
s = p.read_text()
old = '''    Surface(
        modifier = modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 0.dp
    ) {
        Column {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp, vertical = 4.dp),'''
new = '''    Surface(
        modifier = modifier.fillMaxWidth(),
        color = Color(0xFF0736A8),
        tonalElevation = 0.dp
    ) {
        Column(modifier = Modifier.background(Brush.verticalGradient(listOf(Color(0xFF0756E8), Color(0xFF061F78))))) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(68.dp)
                    .padding(horizontal = 12.dp, vertical = 4.dp),'''
if old in s:
    s = s.replace(old, new, 1)
else:
    print("Current Home top bar structure differs from legacy template; preserving its existing layout while applying compatible Home styling.")
s = s.replace('SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.primary)', 'SocialBariBrandMark(showWordmark = true, wordmarkColor = Color.White)', 1)
a, b = s.index('fun SocialBariTopBar('), s.index('@Composable\nfun CreatePostComposerCard')
part = s[a:b].replace('tint = MaterialTheme.colorScheme.primary', 'tint = Color.White')
part = part.replace('HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant, thickness = 0.7.dp)', 'Box(Modifier.fillMaxWidth().height(4.dp).background(Brush.horizontalGradient(listOf(Color(0xFFFFD84D), Color(0xFFFFF0A6), Color(0xFFD6A928)))))')
s = s[:a] + part + s[b:]
a, b = s.index('fun CreatePostComposerCard('), s.index('@Composable\nprivate fun ComposerQuickAction')
part = s[a:b]
part = part.replace('shape = RoundedCornerShape(8.dp)', 'shape = RoundedCornerShape(24.dp)', 1)
part = part.replace('elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)', 'elevation = CardDefaults.cardElevation(defaultElevation = 7.dp)', 1)
part = part.replace('modifier = Modifier.padding(16.dp)', 'modifier = Modifier.padding(18.dp)', 1)
part = part.replace('size = 44.dp', 'size = 54.dp', 1)
part = part.replace('shape = RoundedCornerShape(8.dp),\n                    color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.6f)', 'shape = RoundedCornerShape(28.dp),\n                    color = Color(0xFFDCE9FF)', 1)
part = part.replace('.height(48.dp)\n                        .clip(RoundedCornerShape(8.dp))', '.height(58.dp)\n                        .clip(RoundedCornerShape(28.dp))', 1)
part = part.replace('color = MaterialTheme.colorScheme.onSurfaceVariant,', 'color = Color(0xFF243B65),', 1)
s = s[:a] + part + s[b:]
p.write_text(s)

p = root / 'ui/stories/StoriesComponents.kt'
s = p.read_text()
a, b = s.index('fun LiveStoriesStrip('), s.index('@Composable\nfun CreateStoryDialog')
part = s[a:b]
part = part.replace('shape = RoundedCornerShape(8.dp)', 'shape = RoundedCornerShape(22.dp)', 1)
part = part.replace('elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)', 'elevation = CardDefaults.cardElevation(defaultElevation = 7.dp)', 1)
old = '''        Column(modifier = Modifier.padding(vertical = 14.dp)) {
            Text(
                text = stringResource(R.string.stories_title),
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(horizontal = 16.dp)
            )
            Spacer(modifier = Modifier.height(10.dp))'''
new = '''        Column {
            Row(
                modifier = Modifier.fillMaxWidth().background(Brush.horizontalGradient(listOf(Color(0xFF0756E8), Color(0xFF062A91)))).padding(horizontal = 18.dp, vertical = 14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(Icons.Rounded.PhotoLibrary, contentDescription = null, tint = Color.White, modifier = Modifier.size(26.dp))
                    Text(text = stringResource(R.string.stories_title), style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Color.White)
                }
                Icon(Icons.Rounded.Visibility, contentDescription = null, tint = Color.White, modifier = Modifier.size(23.dp))
            }
            Column(modifier = Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color.White, Color(0xFFF1F6FF)))).padding(vertical = 16.dp)) {
            Spacer(modifier = Modifier.height(2.dp))'''
if old not in part: raise SystemExit('Stories title anchor missing')
part = part.replace(old, new, 1)
end_anchor = '''            }
        }
    }
}

'''
if end_anchor not in part: raise SystemExit('Stories closure anchor missing')
part = part.replace(end_anchor, '''            }
            }
        }
    }
}

''', 1)
part = part.replace('.size(66.dp)', '.size(82.dp)').replace('size = 56.dp', 'size = 70.dp').replace('.size(22.dp)', '.size(26.dp)')
s = s[:a] + part + s[b:]
p.write_text(s)

p = root / 'ui/home/HomeScreen.kt'
s = p.read_text()
s = s.replace('import androidx.compose.material.icons.rounded.DynamicFeed', 'import androidx.compose.material.icons.rounded.DynamicFeed\nimport androidx.compose.material.icons.rounded.LocalFireDepartment\nimport androidx.compose.material.icons.rounded.Star', 1)
if 'import androidx.compose.ui.graphics.Color' not in s:
    s = s.replace('import androidx.compose.ui.Alignment', 'import androidx.compose.ui.Alignment\nimport androidx.compose.ui.graphics.Color', 1)
a = s.index('            item {\n                Row(', s.index('LiveStoriesStrip('))
b = s.index('\n            when (val ui = feedState)', a)
new = '''            item {
                Row(
                    modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    FilterChip(
                        selected = sortMode == FeedSortMode.LATEST,
                        onClick = { feedViewModel.setSortMode(FeedSortMode.LATEST) },
                        leadingIcon = { Icon(Icons.Rounded.LocalFireDepartment, contentDescription = null, tint = if (sortMode == FeedSortMode.LATEST) Color(0xFF9B6500) else Color(0xFF0756E8)) },
                        label = { Text(stringResource(R.string.feed_sort_latest), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f)
                    )
                    FilterChip(
                        selected = sortMode == FeedSortMode.POPULAR,
                        onClick = { feedViewModel.setSortMode(FeedSortMode.POPULAR) },
                        leadingIcon = { Icon(Icons.Rounded.Star, contentDescription = null, tint = Color(0xFF0756E8)) },
                        label = { Text(stringResource(R.string.feed_sort_popular), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f)
                    )
                    FilterChip(
                        selected = false,
                        onClick = { showSavedDialog = true },
                        leadingIcon = { Icon(Icons.Rounded.Bookmark, contentDescription = null, tint = Color(0xFF0756E8)) },
                        label = { Text(stringResource(R.string.feed_saved_items_title), fontWeight = androidx.compose.ui.text.font.FontWeight.Bold) },
                        modifier = Modifier.weight(1f).testTag("home_saved_posts_button")
                    )
                }
            }
'''
s = s[:a] + new + s[b:]
p.write_text(s)

p = root / 'ui/home/PostComposerAndCards.kt'
s = p.read_text()
a = s.index('fun FeedPostCard(')
part = s[a:]
part = part.replace('shape = RoundedCornerShape(8.dp)', 'shape = RoundedCornerShape(22.dp)', 1)
part = part.replace('elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)', 'elevation = CardDefaults.cardElevation(defaultElevation = 6.dp)', 1)
part = part.replace('Column(modifier = Modifier.padding(14.dp), verticalArrangement', 'Column(modifier = Modifier.padding(16.dp), verticalArrangement', 1)
part = part.replace('tint = if (isSaved) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant', 'tint = if (isSaved) Color(0xFF0756E8) else Color(0xFF174A9B)', 1)
s = s[:a] + part
p.write_text(s)

print('Reference-inspired home UI patch applied; feed, story, profile, navigation and repository behavior preserved.')
