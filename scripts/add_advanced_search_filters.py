from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / 'app/src/main/java/com/example/ui/secondary/SearchAndModerationScreens.kt'
s = p.read_text(encoding='utf-8')
if 'var selectedSearchType by remember' not in s:
    anchor = '    var query by remember { mutableStateOf("") }\n'
    if anchor not in s: raise SystemExit('Search query state anchor missing')
    s = s.replace(anchor, anchor + '    var selectedSearchType by remember { mutableStateOf("ALL") }\n', 1)
if 'import androidx.compose.material3.FilterChip' not in s:
    anchor = 'import androidx.compose.material3.ExperimentalMaterial3Api\n'
    if anchor not in s: raise SystemExit('Material3 import anchor missing')
    s = s.replace(anchor, anchor + 'import androidx.compose.material3.FilterChip\n', 1)
anchor = '            if (cleanQ.isEmpty()) {\n                Column(\n'
chip = '''            if (cleanQ.isNotEmpty()) {
                LazyRow(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    contentPadding = PaddingValues(vertical = 4.dp)
                ) {
                    val scopes = listOf(
                        "ALL" to "All", "PEOPLE" to "People", "POSTS" to "Posts",
                        "REELS" to "Reels", "GROUPS" to "Groups", "PAGES" to "Pages",
                        "EVENTS" to "Events", "MARKETPLACE" to "Marketplace"
                    )
                    items(scopes, key = { it.first }) { scope ->
                        FilterChip(
                            selected = selectedSearchType == scope.first,
                            onClick = { selectedSearchType = scope.first },
                            label = { Text(scope.second) }
                        )
                    }
                }
            }

            if (cleanQ.isEmpty()) {
                Column(
'''
if 'val scopes = listOf(' not in s:
    if anchor not in s: raise SystemExit('Search history conditional anchor missing')
    s = s.replace(anchor, chip, 1)
for old, new in {
'items(users, key = { "u_${it.userId}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "PEOPLE") users else emptyList(), key = { "u_${it.userId}" })',
'items(posts, key = { "p_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "POSTS") posts else emptyList(), key = { "p_${it.id}" })',
'items(reels, key = { "r_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "REELS") reels else emptyList(), key = { "r_${it.id}" })',
'items(groups, key = { "g_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "GROUPS") groups else emptyList(), key = { "g_${it.id}" })',
'items(pages, key = { "pg_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "PAGES") pages else emptyList(), key = { "pg_${it.id}" })',
'items(events, key = { "ev_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "EVENTS") events else emptyList(), key = { "ev_${it.id}" })',
'items(listings, key = { "mk_${it.id}" })':'items(if (selectedSearchType == "ALL" || selectedSearchType == "MARKETPLACE") listings else emptyList(), key = { "mk_${it.id}" })',
}.items():
    if new not in s:
        if old not in s: raise SystemExit('Search result anchor missing: ' + old)
        s = s.replace(old, new, 1)
old = 'if (users.isEmpty() && posts.isEmpty() && reels.isEmpty() && groups.isEmpty() && pages.isEmpty() && events.isEmpty() && listings.isEmpty()) {'
new = '''if (
                        (selectedSearchType == "ALL" && users.isEmpty() && posts.isEmpty() && reels.isEmpty() && groups.isEmpty() && pages.isEmpty() && events.isEmpty() && listings.isEmpty()) ||
                        (selectedSearchType == "PEOPLE" && users.isEmpty()) ||
                        (selectedSearchType == "POSTS" && posts.isEmpty()) ||
                        (selectedSearchType == "REELS" && reels.isEmpty()) ||
                        (selectedSearchType == "GROUPS" && groups.isEmpty()) ||
                        (selectedSearchType == "PAGES" && pages.isEmpty()) ||
                        (selectedSearchType == "EVENTS" && events.isEmpty()) ||
                        (selectedSearchType == "MARKETPLACE" && listings.isEmpty())
                    ) {'''
if new not in s:
    if old not in s: raise SystemExit('Search empty-state anchor missing')
    s = s.replace(old, new, 1)
if 'selectedSearchType == "MARKETPLACE"' not in s or 'FilterChip(' not in s:
    raise SystemExit('Advanced search filter verification failed')
p.write_text(s, encoding='utf-8')
print('Advanced search filters verified.')
