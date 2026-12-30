from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
model = root / "app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"

def add_import(src, imp):
    if imp in src:
        return src
    # Insert after the complete package declaration, preserving a blank line
    # and ensuring each import remains a separate Kotlin source line.
    lines = src.splitlines()
    package_index = next((i for i, line in enumerate(lines) if line.startswith("package ")), None)
    if package_index is None:
        raise SystemExit("Messenger package declaration missing while adding imports")
    lines.insert(package_index + 1, "")
    lines.insert(package_index + 2, imp)
    return "\n".join(lines) + "\n"

# Message model: per-user deletion marker, so deleting a chat never deletes it for the other participant.
m = model.read_text()
anchor = '    val deleted: Boolean = false,'
if "val hiddenForIds: List<String>" not in m:
    if anchor not in m: raise SystemExit("ChatMessage deleted field anchor missing")
    m = m.replace(anchor, anchor + '\n    val hiddenForIds: List<String> = emptyList(),', 1)
    model.write_text(m)

r = repo.read_text()
# Exclude messages deleted from this user's own chat history.
old = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }'''
new = '''                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        val message = doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        message?.takeIf { uid !in it.hiddenForIds }
                    }'''
if "uid !in it.hiddenForIds" not in r:
    if old not in r: raise SystemExit("observeMessages mapping anchor missing")
    r = r.replace(old, new, 1)

# New messages re-open the conversation for the sender who previously deleted it.
r = r.replace('''                put("deleted", false)
                if (conversation.disappearingAfterSeconds > 0L)''',
              '''                put("deleted", false)
                put("hiddenForIds", emptyList<String>())
                if (conversation.disappearingAfterSeconds > 0L)''', 1)
old = '''                        "unreadUserIds" to unreadOthers,
                        "updatedAt" to FieldValue.serverTimestamp()'''
new = '''                        "unreadUserIds" to unreadOthers,
                        "hiddenForIds" to FieldValue.arrayRemove(uid),
                        "updatedAt" to FieldValue.serverTimestamp()'''
if '"hiddenForIds" to FieldValue.arrayRemove(uid)' not in r:
    if old not in r: raise SystemExit("send conversation summary update anchor missing")
    r = r.replace(old, new, 1)
repo.write_text(r)

s = screen.read_text()
for imp in [
    "import kotlinx.coroutines.launch",
    "import kotlinx.coroutines.tasks.await",
    "import androidx.compose.runtime.rememberCoroutineScope"
]:
    s = add_import(s, imp)

if "val deleteChatScope = rememberCoroutineScope()" not in s:
    anchor = "    val managementDb = remember { FirebaseFirestore.getInstance() }"
    if anchor not in s: raise SystemExit("managementDb state anchor missing")
    s = s.replace(anchor, anchor + '\n    val deleteChatScope = rememberCoroutineScope()', 1)

old = '''                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Delete") }, onClick = {
                                            showFriendActions = false
                                            managementDb.collection("conversations").document(conv.id)
                                                .update("hiddenForIds", FieldValue.arrayUnion(currentProfile.userId))
                                        })'''
new = '''                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Delete") }, onClick = {
                                            showFriendActions = false
                                            val deletingUid = currentProfile.userId
                                            deleteChatScope.launch {
                                                try {
                                                    val oldMessages = managementDb.collection("messages")
                                                        .whereEqualTo("conversationId", conv.id)
                                                        .get().await()
                                                    oldMessages.documents.chunked(400).forEach { page ->
                                                        val batch = managementDb.batch()
                                                        page.forEach { messageDoc ->
                                                            batch.update(messageDoc.reference, "hiddenForIds", FieldValue.arrayUnion(deletingUid))
                                                        }
                                                        batch.commit().await()
                                                    }
                                                    managementDb.collection("conversations").document(conv.id)
                                                        .update("hiddenForIds", FieldValue.arrayUnion(deletingUid)).await()
                                                } catch (error: Exception) {
                                                    android.util.Log.e("SocialBariMessenger", "Could not delete chat for current user", error)
                                                }
                                            }
                                        })'''
if 'oldMessages.documents.chunked(400)' not in s:
    if old not in s: raise SystemExit("long-press Delete action anchor missing")
    s = s.replace(old, new, 1)
screen.write_text(s)
print("PASS: delete chat now hides every existing message only for the current user; a later new message removes the inbox hide marker and reopens the chat.")
