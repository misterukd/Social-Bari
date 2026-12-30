from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")
if "\n" not in s and "\\n" in s:
    s = s.replace("\\n", "\n")

def add_import(line):
    global s
    if line in s:
        return
    import_lines = list(__import__("re").finditer(r"^import [^\\n]+$", s, __import__("re").M))
    if import_lines:
        pos = import_lines[-1].end()
        s = s[:pos] + "\\n" + line + s[pos:]
    else:
        package_match = __import__("re").search(r"^package [^\\n]+$", s, __import__("re").M)
        if not package_match:
            raise SystemExit("Messenger package declaration missing")
        pos = package_match.end()
        s = s[:pos] + "\\n\\n" + line + s[pos:]


state = '    var showNewChatDialog by remember { mutableStateOf(false) }'
if "var showMessageRequestsDialog by remember" not in s:
    if state not in s: raise SystemExit("Messenger inbox new-chat state anchor missing")
    s = s.replace(state, state + '\n    var showMessageRequestsDialog by remember { mutableStateOf(false) }', 1)

menu_anchor = '                        DropdownMenuItem(text = { Text("Create group") }, onClick = {'
if 'Text("Message requests")' not in s:
    if menu_anchor not in s: raise SystemExit("Messenger inbox overflow menu anchor missing")
    item = '''                        DropdownMenuItem(
                            leadingIcon = { Icon(Icons.Rounded.MarkEmailUnread, contentDescription = null) },
                            text = { Text("Message requests") },
                            onClick = { showInboxMenu = false; showMessageRequestsDialog = true }
                        )
'''
    s = s.replace(menu_anchor, item + menu_anchor, 1)

dialog_anchor = '    if (showNewChatDialog) {'
if "MessengerMessageRequestsDialog(" not in s:
    if dialog_anchor not in s: raise SystemExit("Messenger inbox dialog insertion anchor missing")
    block = '''    if (showMessageRequestsDialog) {
        MessengerMessageRequestsDialog(
            userId = currentProfile.userId,
            onDismiss = { showMessageRequestsDialog = false },
            onOpenConversation = onOpenConversation
        )
    }

'''
    s = s.replace(dialog_anchor, block + dialog_anchor, 1)

dialog = r"""

@Composable
private fun MessengerMessageRequestsDialog(
    userId: String,
    onDismiss: () -> Unit,
    onOpenConversation: (String) -> Unit
) {
    val db = remember { FirebaseFirestore.getInstance() }
    val requests = remember { mutableStateListOf<DocumentSnapshot>() }
    var loading by remember { mutableStateOf(true) }
    var workingId by remember { mutableStateOf<String?>(null) }
    var errorText by remember { mutableStateOf<String?>(null) }
    var selectedTab by remember { mutableStateOf("REQUESTS") }

    DisposableEffect(userId) {
        val registration: ListenerRegistration = db.collection("messenger_requests")
            .whereEqualTo("receiverId", userId)
            .whereEqualTo("status", "PENDING")
            .addSnapshotListener { snapshot, error ->
                loading = false
                if (error != null) errorText = error.localizedMessage ?: "Could not load requests"
                else {
                    requests.clear()
                    requests.addAll(snapshot?.documents.orEmpty().sortedByDescending {
                        it.getTimestamp("createdAt")?.toDate()?.time ?: 0L
                    })
                }
            }
        onDispose { registration.remove() }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Message requests", fontWeight = FontWeight.Bold) },
        text = {
            Column(Modifier.fillMaxWidth()) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(selected = selectedTab == "REQUESTS", onClick = { selectedTab = "REQUESTS" }, label = { Text("Requests") })
                    FilterChip(selected = selectedTab == "SPAM", onClick = { selectedTab = "SPAM" }, label = { Text("Spam") })
                }
                errorText?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                when {
                    loading -> Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                    requests.isEmpty() -> Text(if (selectedTab == "SPAM") "No spam requests." else "No message requests.", modifier = Modifier.padding(20.dp))
                    else -> LazyColumn(Modifier.heightIn(max = 430.dp)) {
                        val filtered = requests.filter { (it.getBoolean("isSpam") == true) == (selectedTab == "SPAM") }
                        items(filtered, key = { it.id }) { request ->
                            val senderId = request.getString("senderId").orEmpty()
                            val senderName = request.getString("senderName") ?: "Social Bari user"
                            val senderPhoto = request.getString("senderPhotoUrl")
                            val requestId = request.id
                            Column(Modifier.fillMaxWidth().padding(vertical = 8.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    UserAvatar(fullName = senderName, photoUrl = senderPhoto, size = 44.dp)
                                    Spacer(Modifier.width(10.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(senderName, fontWeight = FontWeight.SemiBold)
                                        Text(if (request.getBoolean("isSpam") == true) "Marked as possible spam" else "Wants to message you", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                }
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    TextButton(enabled = workingId == null, onClick = {
                                        workingId = requestId
                                        errorText = null
                                        val ids = listOf(userId, senderId).sorted()
                                        val convId = "direct_" + ids[0] + "_" + ids[1]
                                        val conversation = mapOf(
                                            "type" to "DIRECT", "participantIds" to ids, "adminIds" to ids,
                                            "typingUserIds" to emptyList<String>(), "unreadUserIds" to emptyList<String>(),
                                            "createdAt" to com.google.firebase.firestore.FieldValue.serverTimestamp(),
                                            "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()
                                        )
                                        db.collection("conversations").document(convId).get()
                                            .addOnSuccessListener { existing ->
                                                val save = if (existing.exists()) {
                                                    db.collection("messenger_requests").document(requestId)
                                                        .update(mapOf("status" to "ACCEPTED", "conversationId" to convId, "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()))
                                                } else {
                                                    db.collection("conversations").document(convId).set(conversation)
                                                        .continueWithTask {
                                                            db.collection("messenger_requests").document(requestId)
                                                                .update(mapOf("status" to "ACCEPTED", "conversationId" to convId, "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()))
                                                        }
                                                }
                                                save.addOnSuccessListener { workingId = null; onDismiss(); onOpenConversation(convId) }
                                                    .addOnFailureListener { e -> workingId = null; errorText = e.localizedMessage }
                                            }.addOnFailureListener { e -> workingId = null; errorText = e.localizedMessage }
                                    }) { Text("Accept") }
                                    TextButton(enabled = workingId == null, onClick = {
                                        workingId = requestId
                                        db.collection("messenger_requests").document(requestId)
                                            .update(mapOf("status" to "REJECTED", "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()))
                                            .addOnSuccessListener { workingId = null }
                                            .addOnFailureListener { e -> workingId = null; errorText = e.localizedMessage }
                                    }) { Text("Delete") }
                                    TextButton(enabled = workingId == null, onClick = {
                                        workingId = requestId
                                        val report = mapOf(
                                            "reporterId" to userId, "targetType" to "USER", "targetId" to senderId,
                                            "reason" to "SPAM", "details" to "Reported from Messenger message requests",
                                            "status" to "PENDING",
                                            "createdAt" to com.google.firebase.firestore.FieldValue.serverTimestamp(),
                                            "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()
                                        )
                                        val batch = db.batch()
                                        batch.set(db.collection("reports").document(), report)
                                        batch.set(db.collection("blocks").document(userId + "_" + senderId), mapOf(
                                            "blockerId" to userId, "blockedId" to senderId, "blockedName" to senderName,
                                            "createdAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()
                                        ))
                                        batch.update(db.collection("messenger_requests").document(requestId), mapOf(
                                            "status" to "REJECTED", "isSpam" to true,
                                            "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()
                                        ))
                                        batch.commit().addOnSuccessListener { workingId = null }
                                            .addOnFailureListener { e -> workingId = null; errorText = e.localizedMessage }
                                    }) { Text("Report & block", color = MaterialTheme.colorScheme.error) }
                                }
                            }
                            Divider()
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } }
    )
}
"""
if "private fun MessengerMessageRequestsDialog(" not in s:
    s += dialog

for token in ['Text("Message requests")', 'collection("messenger_requests")', 'Text("Accept")', 'Report & block']:
    if token not in s: raise SystemExit("Message requests integration verification failed: " + token)

screen.write_text(s, encoding="utf-8")
print("Messenger Message Requests UI added with accept, delete, spam report and block actions.")
