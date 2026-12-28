from pathlib import Path
import sys

p = Path(sys.argv[1]) / "ui/friends/FriendsScreen.kt"
s = p.read_text()
s = s.replace("var selectedTab by remember { mutableIntStateOf(0) }", "var selectedTab by remember { mutableIntStateOf(1) }", 1)
s = s.replace("var showPrivacyDialog by remember { mutableStateOf(false) }", "var showPrivacyDialog by remember { mutableStateOf(false) }\n    var showSearch by remember { mutableStateOf(false) }", 1)
start = s.index('            Row(\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .widthIn(max = 680.dp)', s.index('fun FriendsScreen'))
end = s.index('            when (val ui = state)', start)
header = """            Row(Modifier.fillMaxWidth().widthIn(max = 680.dp).padding(horizontal = 18.dp, vertical = 8.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text(stringResource(R.string.friends_title), style = MaterialTheme.typography.headlineMedium, color = androidx.compose.ui.graphics.Color(0xFF111111), fontWeight = FontWeight.ExtraBold)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = { showSearch = !showSearch }) { Icon(Icons.Rounded.Search, contentDescription = stringResource(R.string.friends_search_hint), tint = androidx.compose.ui.graphics.Color(0xFF111111), modifier = Modifier.size(28.dp)) }
                    IconButton(onClick = { showPrivacyDialog = true }, modifier = Modifier.testTag("friends_privacy_button")) { Icon(Icons.Rounded.Lock, contentDescription = stringResource(R.string.friends_privacy_action), tint = androidx.compose.ui.graphics.Color(0xFF111111)) }
                }
            }
            if (showSearch) {
                OutlinedTextField(value = query, onValueChange = viewModel::updateSearchQuery, placeholder = { Text(stringResource(R.string.friends_search_hint)) }, leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null) }, trailingIcon = { if (query.isNotEmpty()) IconButton(onClick = { viewModel.updateSearchQuery("") }) { Icon(Icons.Rounded.Clear, contentDescription = stringResource(R.string.action_cancel)) } }, singleLine = true, shape = RoundedCornerShape(24.dp), modifier = Modifier.fillMaxWidth().widthIn(max = 680.dp).padding(horizontal = 18.dp).testTag("friends_search_input"))
            }
            LazyRow(Modifier.fillMaxWidth().widthIn(max = 680.dp).padding(start = 18.dp, end = 18.dp, bottom = 10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item {
                    Surface(color = androidx.compose.ui.graphics.Color(0xFFE4E6EB), shape = RoundedCornerShape(24.dp), modifier = Modifier.clickable { selectedTab = 2 }) {
                        Row(Modifier.padding(horizontal = 14.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                            Box(Modifier.size(10.dp).clip(RoundedCornerShape(50)).background(androidx.compose.ui.graphics.Color(0xFF248A3D)))
                            Spacer(Modifier.width(8.dp))
                            Text("${(state as? UiState.Success)?.data?.discoverUsers?.count { it.isOnline } ?: 0} online", color = androidx.compose.ui.graphics.Color(0xFF111111), fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
                item { Surface(color = if (selectedTab == 0) androidx.compose.ui.graphics.Color(0xFFDCEBFF) else androidx.compose.ui.graphics.Color(0xFFE4E6EB), shape = RoundedCornerShape(24.dp), modifier = Modifier.clickable { selectedTab = 0 }) { Text(stringResource(R.string.friends_tab_discover), Modifier.padding(horizontal = 18.dp, vertical = 10.dp), color = androidx.compose.ui.graphics.Color(0xFF111111), fontWeight = FontWeight.SemiBold) } }
                item { Surface(color = if (selectedTab == 2) androidx.compose.ui.graphics.Color(0xFFDCEBFF) else androidx.compose.ui.graphics.Color(0xFFE4E6EB), shape = RoundedCornerShape(24.dp), modifier = Modifier.clickable { selectedTab = 2 }) { Text(stringResource(R.string.friends_tab_all), Modifier.padding(horizontal = 18.dp, vertical = 10.dp), color = androidx.compose.ui.graphics.Color(0xFF111111), fontWeight = FontWeight.SemiBold) } }
            }
            HorizontalDivider(color = androidx.compose.ui.graphics.Color(0xFFE5E5E5), thickness = 1.dp)

"""
s = s[:start] + header + s[end:]
# Replace incoming-request card body with the compact avatar + two-button Facebook row.
a = s.index('    Card(', s.index('private fun IncomingRequestCard'))
b = s.index('\n}\n\n@Composable\nprivate fun OutgoingRequestCard', a)
body = """    Row(Modifier.fillMaxWidth().widthIn(max = 640.dp).clickable(onClick = onOpenProfile).padding(vertical = 7.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        UserAvatar(fullName = request.senderName, photoUrl = request.senderPhotoUrl, size = 88.dp)
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(request.senderName, style = MaterialTheme.typography.titleMedium, color = androidx.compose.ui.graphics.Color(0xFF111111), fontWeight = FontWeight.Bold)
            Text("@${request.senderUsername}", style = MaterialTheme.typography.bodyMedium, color = androidx.compose.ui.graphics.Color(0xFF65676B), maxLines = 1, overflow = TextOverflow.Ellipsis)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = onAccept, shape = RoundedCornerShape(10.dp), contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp), modifier = Modifier.weight(1f).height(44.dp), colors = androidx.compose.material3.ButtonDefaults.buttonColors(containerColor = androidx.compose.ui.graphics.Color(0xFF0866FF), contentColor = androidx.compose.ui.graphics.Color.White)) { Text(stringResource(R.string.friends_accept), fontWeight = FontWeight.SemiBold, maxLines = 1) }
                Button(onClick = onReject, shape = RoundedCornerShape(10.dp), contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp), modifier = Modifier.weight(1f).height(44.dp), colors = androidx.compose.material3.ButtonDefaults.buttonColors(containerColor = androidx.compose.ui.graphics.Color(0xFFE4E6EB), contentColor = androidx.compose.ui.graphics.Color(0xFF111111))) { Text(stringResource(R.string.friends_reject), fontWeight = FontWeight.SemiBold, maxLines = 1) }
            }
        }
    }"""
s = s[:a] + body + s[b:]
s = s.replace("containerColor = MaterialTheme.colorScheme.background\n    ) { innerPadding ->", "containerColor = androidx.compose.ui.graphics.Color.White\n    ) { innerPadding ->", 1)
s = s.replace('text = "${stringResource(R.string.friends_incoming_requests)} (${data.incomingRequests.size})",\n                                        style = MaterialTheme.typography.titleMedium,\n                                        fontWeight = FontWeight.Bold,', 'text = "${stringResource(R.string.friends_incoming_requests)}  ${data.incomingRequests.size}",\n                                        style = MaterialTheme.typography.titleLarge,\n                                        color = androidx.compose.ui.graphics.Color(0xFF111111),\n                                        fontWeight = FontWeight.ExtraBold,', 1)
if "import androidx.compose.foundation.background" not in s:
    s = s.replace("import androidx.compose.foundation.clickable", "import androidx.compose.foundation.background\nimport androidx.compose.foundation.clickable", 1)
p.write_text(s)
print("Facebook-like Friends UI applied")
