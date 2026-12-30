from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
repository = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
s = screen.read_text(encoding="utf-8")
r = repository.read_text(encoding="utf-8")

# Edit UI already exists in the base project. Add a confirmation step for unsend.
if "var confirmingDeleteMessage by remember" not in s:
    anchor = '    var editingMessage by remember { mutableStateOf<ChatMessage?>(null) }'
    if anchor not in s:
        raise SystemExit("Messenger edit state anchor missing")
    s = s.replace(anchor, anchor + '\n    var confirmingDeleteMessage by remember { mutableStateOf<ChatMessage?>(null) }', 1)

old = '''                                        if (isMine && !msg.deleted) {
                                            DropdownMenuItem(
                                                text = { Text(stringResource(R.string.action_delete)) },
                                                leadingIcon = { Icon(Icons.Rounded.Delete, contentDescription = null) },
                                                onClick = {
                                                    showMsgMenu = false
                                                    viewModel.deleteMessage(msg.id)
                                                }
                                            )
                                        }'''
new = '''                                        if (isMine && !msg.deleted) {
                                            DropdownMenuItem(
                                                text = { Text("Delete for everyone") },
                                                leadingIcon = { Icon(Icons.Rounded.Delete, contentDescription = null) },
                                                onClick = {
                                                    showMsgMenu = false
                                                    confirmingDeleteMessage = msg
                                                }
                                            )
                                        }'''
if 'text = { Text("Delete for everyone") }' not in s:
    if old not in s:
        raise SystemExit("Delete menu anchor missing")
    s = s.replace(old, new, 1)

dialog_anchor = '    forwardingMessage?.let { message ->'
if 'title = { Text("Delete message for everyone?") }' not in s:
    dialog = '''    confirmingDeleteMessage?.let { message ->
        AlertDialog(
            onDismissRequest = { confirmingDeleteMessage = null },
            title = { Text("Delete message for everyone?") },
            text = { Text("This message will be removed from the conversation for everyone. This cannot be undone.") },
            confirmButton = {
                TextButton(onClick = {
                    viewModel.deleteMessage(message.id)
                    confirmingDeleteMessage = null
                }) { Text("Delete for everyone", color = MaterialTheme.colorScheme.error) }
            },
            dismissButton = {
                TextButton(onClick = { confirmingDeleteMessage = null }) {
                    Text(stringResource(R.string.action_cancel))
                }
            }
        )
    }

'''
    if dialog_anchor not in s:
        raise SystemExit("Delete confirmation insertion anchor missing")
    s = s.replace(dialog_anchor, dialog + dialog_anchor, 1)

old_edit = '''            requireUserId()
            db.collection("messages").document(messageId).update(
                mapOf(
                    "text" to clean,'''
new_edit = '''            val uid = requireUserId()
            val messageRef = db.collection("messages").document(messageId)
            val snapshot = messageRef.get().await()
            if (!snapshot.exists() || snapshot.getString("senderId") != uid || snapshot.getBoolean("deleted") == true) {
                return Result.failure(SecurityException("Only the sender can edit an active message."))
            }
            messageRef.update(
                mapOf(
                    "text" to clean,'''
if "Only the sender can edit an active message." not in r:
    if old_edit not in r:
        raise SystemExit("Repository edit method anchor missing")
    r = r.replace(old_edit, new_edit, 1)

old_delete = '''            requireUserId()
            db.collection("messages").document(messageId).update(
                mapOf(
                    "text" to "Message deleted",'''
new_delete = '''            val uid = requireUserId()
            val messageRef = db.collection("messages").document(messageId)
            val snapshot = messageRef.get().await()
            if (!snapshot.exists() || snapshot.getString("senderId") != uid || snapshot.getBoolean("deleted") == true) {
                return Result.failure(SecurityException("Only the sender can unsend an active message."))
            }
            messageRef.update(
                mapOf(
                    "text" to "Message deleted",'''
if "Only the sender can unsend an active message." not in r:
    if old_delete not in r:
        raise SystemExit("Repository delete method anchor missing")
    r = r.replace(old_delete, new_delete, 1)

screen.write_text(s, encoding="utf-8")
repository.write_text(r, encoding="utf-8")
print("Messenger Edit/Unsend UI and sender authorization patched.")
