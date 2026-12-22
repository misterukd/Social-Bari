from pathlib import Path
import sys
root = Path(sys.argv[1])
ui = root / 'app/src/main/java/com/example/ui/secondary/EventsAndMarketplaceScreens.kt'
s = ui.read_text()
if 'val sellerListings = ui.data.filter { it.sellerId == currentProfile.userId }' not in s:
    anchor = '''                is UiState.Success -> {
                    val q = searchQuery.trim().lowercase()'''
    repl = '''                is UiState.Success -> {
                    val sellerListings = ui.data.filter { it.sellerId == currentProfile.userId }
                    val activeSellerCount = sellerListings.count { it.status == "ACTIVE" }
                    val pausedSellerCount = sellerListings.count { it.status == "PAUSED" }
                    val soldSellerCount = sellerListings.count { it.status == "SOLD" }
                    if (sellerListings.isNotEmpty()) {
                        Card(Modifier.fillMaxWidth().widthIn(max = 640.dp).padding(horizontal = 12.dp, vertical = 4.dp)) {
                            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text("Seller tools", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                Text("Active: $activeSellerCount  •  Paused: $pausedSellerCount  •  Sold: $soldSellerCount", style = MaterialTheme.typography.bodySmall)
                                Text("আপনার পণ্য Active, Paused বা Sold হিসেবে পরিচালনা করুন।", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                    val q = searchQuery.trim().lowercase()'''
    if anchor not in s: raise SystemExit('Marketplace success-state anchor missing')
    s = s.replace(anchor, repl, 1)
if '"Mark available"' not in s:
    anchor = '''                                            if (isMine) {
                                                OutlinedButton(onClick = { editingListing = listing; showCreateDialog = true }, modifier = Modifier.weight(1f)) {'''
    repl = '''                                            if (isMine) {
                                                OutlinedButton(
                                                    onClick = {
                                                        val nextStatus = if (listing.status == "ACTIVE") "PAUSED" else "ACTIVE"
                                                        viewModel.updateListing(listing.id, listing.title, listing.description, listing.priceBdt, listing.category, listing.locationName, nextStatus)
                                                    },
                                                    modifier = Modifier.weight(1f)
                                                ) { Text(if (listing.status == "ACTIVE") "Pause" else "Activate") }
                                                OutlinedButton(
                                                    onClick = {
                                                        val nextStatus = if (listing.status == "SOLD") "ACTIVE" else "SOLD"
                                                        viewModel.updateListing(listing.id, listing.title, listing.description, listing.priceBdt, listing.category, listing.locationName, nextStatus)
                                                    },
                                                    modifier = Modifier.weight(1f)
                                                ) { Text(if (listing.status == "SOLD") "Mark available" else "Mark sold") }
                                                OutlinedButton(onClick = { editingListing = listing; showCreateDialog = true }, modifier = Modifier.weight(1f)) {'''
    if anchor not in s: raise SystemExit('Seller listing action anchor missing')
    s = s.replace(anchor, repl, 1)
if 'Text("Status: ${listing.status}"' not in s:
    anchor = '''                                        Text("${listing.category} • ${listing.locationName} • ${listing.sellerName}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)'''
    repl = anchor + '''
                                        if (listing.sellerId == currentProfile.userId) Text("Status: ${listing.status}", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)'''
    if anchor not in s: raise SystemExit('Listing metadata anchor missing')
    s = s.replace(anchor, repl, 1)
ui.write_text(s)
print('Verified Marketplace seller inventory controls.')
