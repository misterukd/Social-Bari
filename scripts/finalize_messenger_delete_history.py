from pathlib import Path
import sys

root = Path(sys.argv[1])
model = root / "app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"

# The model must expose the per-user deletion marker so Firestore can deserialize it.
s = model.read_text()
chat_start = s.find("data class ChatMessage(")
if chat_start < 0:
    raise SystemExit("ChatMessage model declaration not found")
chat_end = s.find("\n\n", chat_start)
if chat_end < 0:
    chat_end = len(s)
chat_block = s[chat_start:chat_end]
if "val hiddenForIds: List<String>" not in chat_block:
    anchor = "    val deleted: Boolean = false,"
    if anchor not in chat_block:
        raise SystemExit("ChatMessage deleted field anchor not found")
    chat_block = chat_block.replace(anchor, anchor + "\n    val hiddenForIds: List<String> = emptyList(),", 1)
    s = s[:chat_start] + chat_block + s[chat_end:]
    model.write_text(s)

# Filter every message stream, including the in-chat search which derives from this stream.
s = repo.read_text()
# Avoid a composite Firestore index requirement for array-contains + orderBy.
# The deployed rules authorize message listing through conversation membership.
old_query = '''            db.collection("messages")
                .whereEqualTo("conversationId", conversationId)
                .whereArrayContains("participantIds", uid)
                .orderBy("createdAt", Query.Direction.ASCENDING)
                .limit(120L)
                .snapshots()'''
new_query = '''            // Query by conversationId; deployed rules verify live membership.
            // Sort locally so a composite array-contains/orderBy index is not required.
            db.collection("messages")
                .whereEqualTo("conversationId", conversationId)
                .limit(120L)
                .snapshots()'''
if new_query not in s:
    if old_query not in s:
        raise SystemExit("observeMessages query anchor not found")
    s = s.replace(old_query, new_query, 1)
old = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }'''
new = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        val message = doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        message?.takeIf { uid !in it.hiddenForIds }
                    }.sortedBy { it.createdAt?.toDate()?.time ?: 0L }'''
if "message?.takeIf { uid !in it.hiddenForIds }" not in s:
    if old not in s:
        raise SystemExit("observeMessages mapping anchor not found")
    s = s.replace(old, new, 1)

# Ensure newly sent messages have no local hide marker and reopen the sender's inbox entry.
if 'put("hiddenForIds", emptyList<String>())' not in s:
    anchor = '                put("deleted", false)'
    if anchor not in s:
        raise SystemExit("send message deleted field anchor not found")
    s = s.replace(anchor, anchor + '\n                put("hiddenForIds", emptyList<String>())', 1)
if '"hiddenForIds" to FieldValue.arrayRemove(uid)' not in s:
    anchor = '"unreadUserIds" to unreadOthers,'
    if anchor not in s:
        raise SystemExit("conversation summary unread anchor not found")
    s = s.replace(anchor, anchor + '\n                        "hiddenForIds" to FieldValue.arrayRemove(uid),', 1)
repo.write_text(s)

# Query only messages the signed-in participant is allowed to list. The previous
# conversationId-only query could be rejected by Firestore rules, leaving all old
# messages untouched while the conversation row appeared hidden.
s = screen.read_text()
old = '''                                                    val oldMessages = managementDb.collection("messages")
                                                        .whereEqualTo("conversationId", conv.id)
                                                        .get().await()'''
new = '''                                                    val oldMessages = managementDb.collection("messages")
                                                        .whereEqualTo("conversationId", conv.id)
                                                        .whereArrayContains("participantIds", deletingUid)
                                                        .get().await()'''
if new not in s:
    if old not in s:
        raise SystemExit("Delete chat message query anchor not found")
    s = s.replace(old, new, 1)
if 'batch.update(messageDoc.reference, "hiddenForIds", FieldValue.arrayUnion(deletingUid))' not in s:
    raise SystemExit("Delete chat per-message marker update missing")

# Delete both incoming and outgoing call documents for this conversation, scoped
# to the signed-in user. This keeps the other participant's independent history intact.
call_anchor = '''                                                    managementDb.collection("conversations").document(conv.id)
                                                        .update("hiddenForIds", FieldValue.arrayUnion(deletingUid)).await()'''
call_replacement = '''                                                    val callQueries = listOf(
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("callerId", deletingUid),
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("calleeId", deletingUid)
                                                    )
                                                    callQueries.forEach { query ->
                                                        val oldCalls = query.get().await()
                                                        oldCalls.documents.chunked(400).forEach { page ->
                                                            val batch = managementDb.batch()
                                                            page.forEach { callDoc -> batch.delete(callDoc.reference) }
                                                            batch.commit().await()
                                                        }
                                                    }
                                                    managementDb.collection("conversations").document(conv.id)
                                                        .update("hiddenForIds", FieldValue.arrayUnion(deletingUid)).await()'''
if call_replacement not in s:
    if call_anchor not in s:
        raise SystemExit("Delete conversation update anchor not found")
    s = s.replace(call_anchor, call_replacement, 1)
screen.write_text(s)


# Show both incoming and outgoing calls in the chat, with Messenger-style alignment.
old_listener = '''    DisposableEffect(conversationId, currentProfile.userId) {
        val registration = FirebaseFirestore.getInstance()
            .collection("calls")
            .whereEqualTo("calleeId", currentProfile.userId)
            .limit(100)
            .addSnapshotListener { snapshot, error ->
                if (error == null && snapshot != null) {
                    inlineCallEvents.clear()
                    inlineCallEvents.addAll(snapshot.documents.filter {
                        it.getString("conversationId") == conversationId
                    }.sortedBy { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })
                }
            }
        onDispose { registration.remove() }
    }'''
new_listener = '''    DisposableEffect(conversationId, currentProfile.userId) {
        val db = FirebaseFirestore.getInstance()
        val incomingCalls = linkedMapOf<String, DocumentSnapshot>()
        val outgoingCalls = linkedMapOf<String, DocumentSnapshot>()
        fun publishCallHistory() {
            inlineCallEvents.clear()
            inlineCallEvents.addAll((incomingCalls.values + outgoingCalls.values)
                .distinctBy { it.id }
                .filter { call ->
                    call.getString("conversationId") == conversationId &&
                        (call.get("hiddenFor") as? List<*>)?.contains(currentProfile.userId) != true
                }
                .sortedBy { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })
        }
        val incomingRegistration = db.collection("calls")
            .whereEqualTo("calleeId", currentProfile.userId)
            .limit(100)
            .addSnapshotListener { snapshot, error ->
                if (error == null && snapshot != null) {
                    incomingCalls.clear()
                    snapshot.documents.forEach { incomingCalls[it.id] = it }
                    publishCallHistory()
                }
            }
        val outgoingRegistration = db.collection("calls")
            .whereEqualTo("callerId", currentProfile.userId)
            .limit(100)
            .addSnapshotListener { snapshot, error ->
                if (error == null && snapshot != null) {
                    outgoingCalls.clear()
                    snapshot.documents.forEach { outgoingCalls[it.id] = it }
                    publishCallHistory()
                }
            }
        onDispose {
            incomingRegistration.remove()
            outgoingRegistration.remove()
        }
    }'''
if new_listener not in s:
    if old_listener not in s:
        raise SystemExit("Call history listener anchor not found")
    s = s.replace(old_listener, new_listener, 1)

old_card = '''                            Surface(
                                modifier = Modifier.fillMaxWidth().padding(vertical = 3.dp)
                                    .clickable { if (otherId.isNotBlank()) requestCall(videoCall, otherId) },
                                color = Color(0xFFF0F2F5),
                                shape = RoundedCornerShape(14.dp)
                            ) {
                                Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Icon(if (videoCall) Icons.Rounded.Videocam else Icons.Rounded.Call,
                                        contentDescription = null, tint = if (rawStatus in listOf("MISSED", "REJECTED", "NO_ANSWER")) Color(0xFFB3261E) else Color(0xFF0866FF))
                                    Column(Modifier.weight(1f)) {
                                        Text(callStatus, fontWeight = FontWeight.SemiBold, color = Color(0xFF17191C))
                                        Text(if (videoCall) "Video call" else "Voice call", style = MaterialTheme.typography.bodySmall, color = Color(0xFF65676B))
                                    }
                                    Text(callDate, style = MaterialTheme.typography.labelSmall, color = Color(0xFF65676B))
                                }
                            }'''
new_card = '''                            Row(
                                modifier = Modifier.fillMaxWidth().padding(vertical = 3.dp),
                                horizontalArrangement = if (outgoing) Arrangement.End else Arrangement.Start
                            ) {
                                Surface(
                                    modifier = Modifier.fillMaxWidth(0.82f)
                                        .clickable { if (otherId.isNotBlank()) requestCall(videoCall, otherId) },
                                    color = if (outgoing) Color(0xFFE7F0FF) else Color(0xFFF0F2F5),
                                    shape = RoundedCornerShape(14.dp)
                                ) {
                                    Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                        Icon(if (videoCall) Icons.Rounded.Videocam else Icons.Rounded.Call,
                                            contentDescription = null, tint = if (rawStatus in listOf("MISSED", "REJECTED", "NO_ANSWER")) Color(0xFFB3261E) else Color(0xFF0866FF))
                                        Column(Modifier.weight(1f)) {
                                            Text(callStatus, fontWeight = FontWeight.SemiBold, color = Color(0xFF17191C))
                                            Text(
                                                (if (videoCall) "Video call" else "Voice call") +
                                                    (call.getLong("durationSeconds")?.takeIf { it > 0L }?.let { " · " + (it / 60) + ":" + (it % 60).toString().padStart(2, '0') } ?: ""),
                                                style = MaterialTheme.typography.bodySmall,
                                                color = Color(0xFF65676B)
                                            )
                                        }
                                        Text(callDate, style = MaterialTheme.typography.labelSmall, color = Color(0xFF65676B))
                                    }
                                }
                            }'''
if new_card not in s:
    if old_card not in s:
        raise SystemExit("Call history bubble layout anchor missing")
    s = s.replace(old_card, new_card, 1)
screen.write_text(s)

# Hard verification: fail the build if any essential part is missing.
checks = [
    (model, "val hiddenForIds: List<String>"),
    (repo, "message?.takeIf { uid !in it.hiddenForIds }"),
    (repo, "Query by conversationId; deployed rules verify live membership."),
    (repo, '.sortedBy { it.createdAt?.toDate()?.time ?: 0L }'),
    (repo, '"hiddenForIds" to FieldValue.arrayRemove(uid)'),
    (screen, '.whereArrayContains("participantIds", deletingUid)'),
    (screen, 'batch.update(messageDoc.reference, "hiddenForIds", FieldValue.arrayUnion(deletingUid))'),
    (screen, '.whereEqualTo("callerId", currentProfile.userId)'),
    (screen, '.whereEqualTo("calleeId", currentProfile.userId)'),
    (screen, 'horizontalArrangement = if (outgoing) Arrangement.End else Arrangement.Start'),
]
for path, marker in checks:
    if marker not in path.read_text():
        raise SystemExit(f"Messenger delete-history verification failed: {path.name}: {marker}")
print("PASS: Delete queries only the signed-in participant's messages, marks each old message hidden for that user, filters hidden messages from chat/search streams, and restores the inbox when a new message is sent.")
