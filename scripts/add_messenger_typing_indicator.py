from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

marker = "fun ChatThreadScreen("
if marker not in s:
    raise SystemExit("ChatThreadScreen declaration not found")
head, thread = s.split(marker, 1)

# The existing Messenger thread uses the nullable activeConversation variable named activeConv.
activeConversation_var = "activeConv"
state_anchor = '    var draft by remember { mutableStateOf("") }'
if state_anchor not in thread:
    raise SystemExit("ChatThread composer draft state anchor missing")

effect = f'''    LaunchedEffect(draft, {activeConversation_var}?.id, currentProfile.userId) {{
        val activeConversationIdForTyping = {activeConversation_var}?.id ?: return@LaunchedEffect
        val uidForTyping = currentProfile.userId
        val dbForTyping = FirebaseFirestore.getInstance(context.getString(R.string.firestore_database_id))
        if (draft.isBlank()) {{
            dbForTyping.collection("activeConversations").document(activeConversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayRemove(uidForTyping))
                .addOnFailureListener {{ android.util.Log.w("SocialBariTyping", "Could not clear typing state", it) }}
        }} else {{
            kotlinx.coroutines.delay(500L)
            dbForTyping.collection("activeConversations").document(activeConversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayUnion(uidForTyping))
                .addOnFailureListener {{ android.util.Log.w("SocialBariTyping", "Could not publish typing state", it) }}
            kotlinx.coroutines.delay(1800L)
            dbForTyping.collection("activeConversations").document(activeConversationIdForTyping)
                .update("typingUserIds", com.google.firebase.firestore.FieldValue.arrayRemove(uidForTyping))
                .addOnFailureListener {{ android.util.Log.w("SocialBariTyping", "Could not clear typing state", it) }}
        }}
    }}
'''
if "LaunchedEffect(draft," not in thread:
    thread = thread.replace(state_anchor, state_anchor + "\n\n" + effect, 1)

indicator = f'''                if ({activeConversation_var}?.type == "DIRECT" && {activeConversation_var}.typingUserIds.any {{ it != currentProfile.userId }}) {{
                    Text(
                        text = "Typing…",
                        color = MaterialTheme.colorScheme.tertiary,
                        style = MaterialTheme.typography.labelMedium,
                        modifier = Modifier.padding(start = 12.dp, bottom = 4.dp)
                    )
                }}
'''
field_anchor = '                OutlinedTextField(\n                    value = draft,'
if 'text = "Typing…"' not in thread:
    if field_anchor not in thread:
        raise SystemExit("ChatThread composer field anchor missing")
    thread = thread.replace(field_anchor, indicator + field_anchor, 1)

if "LaunchedEffect(draft," not in thread or 'text = "Typing…"' not in thread:
    raise SystemExit("Typing UI / Firestore verification failed")

screen.write_text(head + marker + thread, encoding="utf-8")
print("Verified debounced typing indicator using existing ChatThread activeConv state.")
