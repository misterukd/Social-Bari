from pathlib import Path
import sys
root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = p.read_text(encoding="utf-8")
a = '    var showInboxMenu by remember { mutableStateOf(false) }\n'
if 'var showMessageManagement by remember' not in s:
    if a not in s: raise SystemExit('Inbox menu state anchor missing')
    s = s.replace(a, a + '    var showMessageManagement by remember { mutableStateOf(false) }\n', 1)
a = '    val managementDb = remember { FirebaseFirestore.getInstance() }\n'
if 'val blockedPeople = remember' not in s:
    if a not in s: raise SystemExit('Management Firestore anchor missing')
    s = s.replace(a, a + '''    val blockedPeople = remember { mutableStateListOf<DocumentSnapshot>() }
    DisposableEffect(currentProfile.userId) {
        val registration = managementDb.collection("blocks")
            .whereEqualTo("blockerId", currentProfile.userId)
            .addSnapshotListener { snapshot, error ->
                if (error == null && snapshot != null) {
                    blockedPeople.clear()
                    blockedPeople.addAll(snapshot.documents)
                }
            }
        onDispose { registration.remove() }
    }
''', 1)
a = '''                        DropdownMenuItem(text = { Text("Create group") }, onClick = {
                            showInboxMenu = false
                            showNewGroupDialog = true
                        })
'''
if 'Text("Message settings")' not in s:
    if a not in s: raise SystemExit('Create group menu anchor missing')
    s = s.replace(a, a + '''                        DropdownMenuItem(text = { Text("Message settings") }, onClick = {
                            showInboxMenu = false
                            showMessageManagement = true
                        })
''', 1)
a = '    Scaffold(containerColor = Color.White, snackbarHost = { SnackbarHost(snackbarHostState) }) { innerPadding ->\n'
if 'if (showMessageManagement)' not in s:
    if a not in s: raise SystemExit('Inbox scaffold anchor missing')
    dialog = '''    if (showMessageManagement) {
        val conversationsForManagement = (state as? UiState.Success)?.data.orEmpty()
        AlertDialog(
            onDismissRequest = { showMessageManagement = false },
            title = { Text("Message settings", fontWeight = FontWeight.Bold) },
            text = {
                Column(
                    modifier = Modifier.fillMaxWidth().heightIn(max = 500.dp)
                        .verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("Blocked", fontWeight = FontWeight.Bold, color = blue)
                    if (blockedPeople.isEmpty()) Text("No blocked people", color = muted)
                    blockedPeople.forEach { block ->
                        val blockedId = block.getString("blockedId").orEmpty()
                        val blockedName = usersById[blockedId]?.fullName ?: "Social Bari user"
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(blockedName, modifier = Modifier.weight(1f), color = ink)
                            TextButton(onClick = { managementDb.collection("blocks").document(block.id).delete() }) { Text("Unblock") }
                        }
                    }
                    androidx.compose.material3.HorizontalDivider()
                    Text("Restricted", fontWeight = FontWeight.Bold, color = blue)
                    val restricted = conversationsForManagement.filter { currentProfile.userId in it.restrictedForIds }
                    if (restricted.isEmpty()) Text("No restricted chats", color = muted)
                    restricted.forEach { item ->
                        val peerId = item.participantIds.firstOrNull { it != currentProfile.userId }
                        val label = if (item.type == "GROUP") item.title ?: "Group chat" else usersById[peerId]?.fullName ?: "Chat"
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(label, modifier = Modifier.weight(1f), color = ink)
                            TextButton(onClick = {
                                managementDb.collection("conversations").document(item.id)
                                    .update("restrictedForIds", FieldValue.arrayRemove(currentProfile.userId))
                            }) { Text("Unrestrict") }
                        }
                    }
                    androidx.compose.material3.HorizontalDivider()
                    Text("Archived", fontWeight = FontWeight.Bold, color = blue)
                    val archived = conversationsForManagement.filter { currentProfile.userId in it.archivedForIds }
                    if (archived.isEmpty()) Text("No archived chats", color = muted)
                    archived.forEach { item ->
                        val peerId = item.participantIds.firstOrNull { it != currentProfile.userId }
                        val label = if (item.type == "GROUP") item.title ?: "Group chat" else usersById[peerId]?.fullName ?: "Chat"
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(label, modifier = Modifier.weight(1f), color = ink)
                            TextButton(onClick = {
                                managementDb.collection("conversations").document(item.id)
                                    .update("archivedForIds", FieldValue.arrayRemove(currentProfile.userId))
                            }) { Text("Unarchive") }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showMessageManagement = false }) { Text("Done") } }
        )
    }

'''
    s = s.replace(a, dialog + a, 1)
s = s.replace('''                    IconButton(onClick = { showCallHistoryDialog = true }) {
                        Icon(Icons.Rounded.History, contentDescription = "Call history")
                    }
''', '', 1)
s = s.replace('    var showCallHistoryDialog by remember { mutableStateOf(false) }\n', '', 1)
s = s.replace('''    if (showCallHistoryDialog) {
        MessengerCallHistoryDialog(
            userId = currentProfile.userId,
            onDismiss = { showCallHistoryDialog = false },
            onCallBack = { targetId, video ->
                showCallHistoryDialog = false
                requestCall(video, targetId)
            }
        )
    }

''', '', 1)
if 'import androidx.compose.foundation.verticalScroll' not in s:
    s = s.replace('import androidx.compose.foundation.rememberScrollState\n', 'import androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.verticalScroll\n', 1)
for marker in ['Text("Message settings")','if (showMessageManagement)','blockedPeople.forEach','Text("Unblock")','Text("Unrestrict")','Text("Unarchive")']:
    if marker not in s: raise SystemExit(f'Message management verification missing: {marker}')
if 'contentDescription = "Call history"' in s: raise SystemExit('Separate Call History header icon was not removed')
p.write_text(s, encoding="utf-8")
print("PASS: Block/Unblock, Restricted/Unrestrict and Archive/Unarchive settings added; separate Call History icon removed.")
