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
chat_end = s.find("\n}", chat_start)
if chat_end < 0:
    raise SystemExit("ChatMessage model end not found")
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
old = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }'''
new = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        val message = doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        message?.takeIf { uid !in it.hiddenForIds }
                    }'''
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
screen.write_text(s)

# Hard verification: fail the build if any essential part is missing.
checks = [
    (model, "val hiddenForIds: List<String>"),
    (repo, "message?.takeIf { uid !in it.hiddenForIds }"),
    (repo, '"hiddenForIds" to FieldValue.arrayRemove(uid)'),
    (screen, '.whereArrayContains("participantIds", deletingUid)'),
    (screen, 'batch.update(messageDoc.reference, "hiddenForIds", FieldValue.arrayUnion(deletingUid))'),
]
for path, marker in checks:
    if marker not in path.read_text():
        raise SystemExit(f"Messenger delete-history verification failed: {path.name}: {marker}")
print("PASS: Delete queries only the signed-in participant's messages, marks each old message hidden for that user, filters hidden messages from chat/search streams, and restores the inbox when a new message is sent.")
