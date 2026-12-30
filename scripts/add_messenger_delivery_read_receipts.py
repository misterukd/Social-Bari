from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
r = repo.read_text(encoding="utf-8")
s = screen.read_text(encoding="utf-8")

# Mark incoming messages delivered while the recipient's Messenger inbox is active.
method = '''    suspend fun markConversationDelivered(conversationId: String) {
        val uid = auth.currentUser?.uid ?: return
        try {
            val snapshot = db.collection("messages")
                .whereEqualTo("conversationId", conversationId)
                .whereArrayContains("participantIds", uid)
                .orderBy("createdAt", Query.Direction.ASCENDING)
                .limit(120L)
                .get()
                .await()
            val pending = snapshot.documents.filter { document ->
                document.getString("senderId") != uid &&
                    uid !in (document.get("deliveredToIds") as? List<*> ?: emptyList<Any>())
            }
            if (pending.isEmpty()) return
            val batch = db.batch()
            pending.forEach { document ->
                batch.update(
                    document.reference,
                    mapOf(
                        "deliveredToIds" to FieldValue.arrayUnion(uid),
                        "updatedAt" to FieldValue.serverTimestamp()
                    )
                )
            }
            batch.commit().await()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "messages/$conversationId")
        }
    }

'''
if "suspend fun markConversationDelivered(" not in r:
    anchor = "    suspend fun markConversationRead(conversation: Conversation, messages: List<ChatMessage>) {"
    if anchor not in r:
        raise SystemExit("markConversationRead insertion anchor missing")
    r = r.replace(anchor, method + anchor, 1)

# Mark every message currently loaded in the thread as read (up to the existing 120-message window).
old = "messages.filter { uid !in it.readByIds }.takeLast(20).forEach { msg ->"
new = "messages.filter { uid !in it.readByIds }.forEach { msg ->"
if old in r:
    r = r.replace(old, new, 1)
elif new not in r:
    raise SystemExit("read receipt message loop anchor missing")

# When inbox is active, mark unread conversation messages delivered; reading is still recorded only in an open thread.
anchor = '''                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(Conversation::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }'''
replacement = '''                .map { snap ->
                    val conversations = snap.documents.mapNotNull {
                        it.toObject(Conversation::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                    conversations.filter { uid in it.unreadUserIds }.forEach { conversation ->
                        markConversationDelivered(conversation.id)
                    }
                    conversations
                }'''
if "markConversationDelivered(conversation.id)" not in r:
    if anchor not in r:
        raise SystemExit("conversation observer insertion anchor missing")
    r = r.replace(anchor, replacement, 1)

# Show distinct Sent / Delivered / Seen states and a group Seen-by count.
old_ui = '''                                                if (isMine) {
                                                    val readByOther = msg.readByIds.any { it != currentProfile.userId }
                                                    Icon(
                                                        imageVector = if (readByOther) Icons.Rounded.DoneAll else Icons.Rounded.Done,
                                                        contentDescription = if (readByOther) "Read" else "Sent",
                                                        modifier = Modifier.size(14.dp),
                                                        tint = MaterialTheme.colorScheme.onPrimary
                                                    )
                                                }'''
new_ui = '''                                                if (isMine) {
                                                    val deliveredCount = msg.deliveredToIds.count { it != currentProfile.userId }
                                                    val readCount = msg.readByIds.count { it != currentProfile.userId }
                                                    val receiptLabel = when {
                                                        readCount > 0 && conv?.type == "GROUP" -> "Seen by $readCount"
                                                        readCount > 0 -> "Seen"
                                                        deliveredCount > 0 && conv?.type == "GROUP" -> "Delivered to $deliveredCount"
                                                        deliveredCount > 0 -> "Delivered"
                                                        else -> "Sent"
                                                    }
                                                    Icon(
                                                        imageVector = if (readCount > 0 || deliveredCount > 0) Icons.Rounded.DoneAll else Icons.Rounded.Done,
                                                        contentDescription = receiptLabel,
                                                        modifier = Modifier.size(14.dp),
                                                        tint = if (readCount > 0) MaterialTheme.colorScheme.secondary
                                                        else MaterialTheme.colorScheme.onPrimary
                                                    )
                                                    Text(
                                                        text = receiptLabel,
                                                        style = MaterialTheme.typography.labelSmall,
                                                        color = if (isMine) MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.78f)
                                                        else MaterialTheme.colorScheme.onSurfaceVariant
                                                    )
                                                }'''
if 'val receiptLabel = when {' not in s:
    if old_ui not in s:
        raise SystemExit("Message receipt UI anchor missing")
    s = s.replace(old_ui, new_ui, 1)

# Include date and time in the message timestamp.
old_time = 'msg.createdAt?.toDate()?.let { DateFormat.getTimeInstance(DateFormat.SHORT).format(it) } ?: ""'
new_time = 'msg.createdAt?.toDate()?.let { DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(it) } ?: ""'
if old_time in s:
    s = s.replace(old_time, new_time, 1)
elif new_time not in s:
    raise SystemExit("Message timestamp formatter anchor missing")

required_repo = [
    "suspend fun markConversationDelivered(",
    "markConversationDelivered(conversation.id)",
    "messages.filter { uid !in it.readByIds }.forEach",
]
required_ui = ["Seen by $readCount", '"Delivered"', '"Sent"', "DateFormat.getDateTimeInstance"]
if not all(token in r for token in required_repo):
    raise SystemExit("Delivery/read repository verification failed")
if not all(token in s for token in required_ui):
    raise SystemExit("Delivery/read UI verification failed")

repo.write_text(r, encoding="utf-8")
screen.write_text(s, encoding="utf-8")
print("Messenger delivery/read receipts, group Seen-by count, and full message date/time verified.")
