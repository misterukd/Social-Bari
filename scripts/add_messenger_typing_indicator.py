from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

# Debounced Firestore typing signal: publish only after a short pause, then
# clear it after the user stops typing. Sending a message also clears it.
state_anchor = '    var draft by remember { mutableStateOf("") }'
typing_state = '    var typingSignalEnabled by remember { mutableStateOf(true) }'
if typing_state not in s:
    if state_anchor not in s:
        raise SystemExit("Messenger composer draft state anchor missing")
    s = s.replace(state_anchor, state_anchor + '\n' + typing_state, 1)

effect = '''    LaunchedEffect(draft, conv?.id, currentProfile.userId) {
        val conversationIdForTyping = conv?.id ?: return@LaunchedEffect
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
if "LaunchedEffect(draft, conv?.id, currentProfile.userId)" not in s:
    # Insert immediately after the draft state declaration.
    s = s.replace(state_anchor + '\n' + typing_state, state_anchor + '\n' + typing_state + '\n\n' + effect.rstrip(), 1)

indicator = '''                if (conv?.type == "DIRECT" && conv.typingUserIds.any { it != currentProfile.userId }) {
                    Text(
                        text = "Typing…",
                        color = MaterialTheme.colorScheme.tertiary,
                        style = MaterialTheme.typography.labelMedium,
                        modifier = Modifier.padding(start = 12.dp, bottom = 4.dp)
                    )
                }
'''
field_anchor = '                OutlinedTextField(\n                    value = draft,'
if indicator.strip() not in s:
    if field_anchor not in s:
        raise SystemExit("Messenger composer field anchor missing")
    s = s.replace(field_anchor, indicator + field_anchor, 1)

if "LaunchedEffect(draft, conv?.id, currentProfile.userId)" not in s:
    raise SystemExit("Typing debounce effect verification failed")
if 'text = "Typing…"' not in s or 'FieldValue.arrayUnion(uidForTyping)' not in s or 'FieldValue.arrayRemove(uidForTyping)' not in s:
    raise SystemExit("Typing indicator / Firestore state verification failed")

screen.write_text(s, encoding="utf-8")
print("Verified debounced real-time typing state and direct-chat Typing indicator.")
