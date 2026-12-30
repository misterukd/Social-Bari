from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

# Scope every typing reference to the chat thread composable. The first draft
# field in the file belongs to the inbox search and has no conversation object.
marker = "fun ChatThreadScreen("
if marker not in s:
    raise SystemExit("ChatThreadScreen composable anchor missing")
import re
signature = re.search(r"fun ChatThreadScreen\\((.*?)\\)\\s*\\{", s, re.S)
if not signature:
    raise SystemExit("Could not parse ChatThreadScreen parameters")
conversation_match = re.search(r"\\b([A-Za-z_][A-Za-z0-9_]*)\\s*:\\s*Conversation\\??", signature.group(1))
if not conversation_match:
    raise SystemExit("ChatThreadScreen Conversation parameter not found")
conversation_var = conversation_match.group(1)
head, thread = s.split(marker, 1)
state_anchor = '    var draft by remember { mutableStateOf("") }'
if state_anchor not in thread:
    raise SystemExit("ChatThread composer draft state anchor missing")

effect = f'''    LaunchedEffect(draft, {conversation_var}?.id, currentProfile.userId) {
        val conversationIdForTyping = {conversation_var}?.id ?: return@LaunchedEffect
        val uidForTyping = currentProfile.userId
        val dbForTyping = FirebaseFirestore.getInstance(context.getString(R.string.firestore_database_id))
        if (draft.isBlank()) {
            dbForTyping.collection("conversations").document(conversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayRemove(uidForTyping))
                .addOnFailureListener { android.util.Log.w("SocialBariTyping", "Could not clear typing state", it) }
        } else {
            kotlinx.coroutines.delay(500L)
            dbForTyping.collection("conversations").document(conversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayUnion(uidForTyping))
                .addOnFailureListener { android.util.Log.w("SocialBariTyping", "Could not publish typing state", it) }
            kotlinx.coroutines.delay(1800L)
            dbForTyping.collection("conversations").document(conversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayRemove(uidForTyping))
                .addOnFailureListener { android.util.Log.w("SocialBariTyping", "Could not clear typing state", it) }
        }
    }
'''
if f"LaunchedEffect(draft, {conversation_var}?.id, currentProfile.userId)" not in thread:
    thread = thread.replace(state_anchor, state_anchor + "\n\n" + effect, 1)

indicator = f'''                if ({conversation_var}?.type == "DIRECT" && {conversation_var}.typingUserIds.any {{ it != currentProfile.userId }}) {{
                    Text(
                        text = "Typing…",
                        color = MaterialTheme.colorScheme.tertiary,
                        style = MaterialTheme.typography.labelMedium,
                        modifier = Modifier.padding(start = 12.dp, bottom = 4.dp)
                    )
                }
'''
field_anchor = '                OutlinedTextField(\n                    value = draft,'
if 'text = "Typing…"' not in thread:
    if field_anchor not in thread:
        raise SystemExit("ChatThread composer field anchor missing")
    thread = thread.replace(field_anchor, indicator + field_anchor, 1)

if "LaunchedEffect(draft, conv?.id, currentProfile.userId)" not in thread:
    raise SystemExit("Typing effect is not scoped inside ChatThreadScreen")
if 'text = "Typing…"' not in thread or "FieldValue.arrayUnion(uidForTyping)" not in thread:
    raise SystemExit("Typing UI / Firestore verification failed")

screen.write_text(head + marker + thread, encoding="utf-8")
print("Verified ChatThread-scoped debounced typing state and live typing indicator.")
