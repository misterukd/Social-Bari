from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/secondary/EventsAndMarketplaceScreens.kt"
s = p.read_text(encoding="utf-8")

if "var marketplaceSort by remember" not in s:
    anchor = '    var selectedCategory by remember { mutableStateOf("All") }\n'
    if anchor not in s:
        raise SystemExit("Marketplace category state anchor missing")
    s = s.replace(anchor, anchor + '    var marketplaceSort by remember { mutableStateOf("NEWEST") }\n', 1)

anchor = '''            when (val ui = state) {
                UiState.Loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
'''
sort_row = '''            LazyRow(
                modifier = Modifier.fillMaxWidth().widthIn(max = 680.dp),
                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                item {
                    FilterChip(
                        selected = marketplaceSort == "NEWEST",
                        onClick = { marketplaceSort = "NEWEST" },
                        label = { Text("Newest") }
                    )
                }
                item {
                    FilterChip(
                        selected = marketplaceSort == "PRICE_LOW",
                        onClick = { marketplaceSort = "PRICE_LOW" },
                        label = { Text("Price: low to high") }
                    )
                }
                item {
                    FilterChip(
                        selected = marketplaceSort == "PRICE_HIGH",
                        onClick = { marketplaceSort = "PRICE_HIGH" },
                        label = { Text("Price: high to low") }
                    )
                }
            }

            when (val ui = state) {
                UiState.Loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
'''
if 'label = { Text("Price: low to high") }' not in s:
    if anchor not in s:
        raise SystemExit("Marketplace content state anchor missing")
    s = s.replace(anchor, sort_row, 1)

old = '''                    val filtered = ui.data.filter { item ->
                        (selectedCategory == "All" || item.category.equals(selectedCategory, ignoreCase = true)) &&
                            (q.isEmpty() || item.title.lowercase().contains(q) || item.locationName.lowercase().contains(q))
                    }
                    if (filtered.isEmpty()) {
'''
new = '''                    val filtered = ui.data.filter { item ->
                        (selectedCategory == "All" || item.category.equals(selectedCategory, ignoreCase = true)) &&
                            (q.isEmpty() || item.title.lowercase().contains(q) || item.locationName.lowercase().contains(q))
                    }
                    val sortedListings = when (marketplaceSort) {
                        "PRICE_LOW" -> filtered.sortedBy { it.priceBdt }
                        "PRICE_HIGH" -> filtered.sortedByDescending { it.priceBdt }
                        else -> filtered.sortedByDescending { it.createdAt?.seconds ?: 0L }
                    }
                    if (sortedListings.isEmpty()) {
'''
if 'val sortedListings = when (marketplaceSort)' not in s:
    if old not in s:
        raise SystemExit("Marketplace filter block anchor missing")
    s = s.replace(old, new, 1)

if 'items(filtered, key = { it.id })' in s:
    s = s.replace('items(filtered, key = { it.id })', 'items(sortedListings, key = { it.id })', 1)
if 'items(sortedListings, key = { it.id })' not in s:
    raise SystemExit("Marketplace sorted list rendering anchor missing")
if 'marketplaceSort == "PRICE_LOW"' not in s or 'marketplaceSort == "PRICE_HIGH"' not in s:
    raise SystemExit("Marketplace sorting controls verification failed")

p.write_text(s, encoding="utf-8")
print("Marketplace sorting verified: newest, price low-to-high, price high-to-low.")
