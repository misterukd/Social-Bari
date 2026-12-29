from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
view_model = root / "app/src/main/java/com/example/ui/messenger/MessengerViewModel.kt"
s = screen.read_text(encoding="utf-8")
v = view_model.read_text(encoding="utf-8")

# Idempotent: the Android workflow extracts a clean source ZIP on every build.
if "var forwardingMessage by remember { mutableStateOf<ChatMessage?>(null) }" not in s:
    anchor = "    var editingMessage by remember { mutableStateOf<ChatMessage?>(null) }\n"
    if anchor not in s:
        raise SystemExit("Messenger state anchor missing")
    s = s.replace(anchor, anchor + "    var forwardingMessage by remember { mutableStateOf<ChatMessage?>(null) }\n", 1)

if "val allConversations by viewModel.conversationsState.collectAsStateWithLifecycle()" not in s:
    anchor = "    val activeConv by viewModel.activeConversation.collectAsStateWithLifecycle()\n"
    if anchor not in s:
        raise SystemExit("Conversation state anchor missing")
    s = s.replace(anchor, anchor + "    val allConversations by viewModel.conversationsState.collectAsStateWithLifecycle()\n", 1)

old = '''                                        DropdownMenuItem(
                                            text = { Text(stringResource(R.string.feed_reply_action)) },
                                            leadingIcon = { Icon(Icons.AutoMirrored.Rounded.Reply, contentDescription = null) },
                                            onClick = {
                                                showMsgMenu = false
                                                replyingTo = msg
                                            }
                                        )'''
new = old + '''
                                        DropdownMenuItem(
                                            text = { Text("Forward") },
                                            leadingIcon = { Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = null) },
                                            enabled = !msg.deleted && (!msg.text.isNullOrBlank() || !msg.mediaUrl.isNullOrBlank()),
                                            onClick = {
                                                showMsgMenu = false
                                                forwardingMessage = msg
                                            }
                                        )'''
if 'text = { Text("Forward") }' not in s:
    if old not in s:
        raise SystemExit("Message reply menu anchor missing")
    s = s.replace(old, new, 1)

if 'title = { Text("Forward message") }' not in s:
    anchor = '    if (showContactProfileDialog && conv?.type == "DIRECT" && peer != null) {'
    dialog = '''    forwardingMessage?.let { message ->
        val destinations = (allConversations as? UiState.Success)?.data.orEmpty()
            .filter { target -> target.id != conversationId && currentProfile.userId in target.participantIds }
        AlertDialog(
            onDismissRequest = { forwardingMessage = null },
            title = { Text("Forward message") },
            text = {
                if (destinations.isEmpty()) {
                    Text("No other chats available. Start another chat first.")
                } else {
                    LazyColumn(
                        modifier = Modifier.heightIn(max = 320.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        items(destinations, key = { it.id }) { target ->
                            val targetPeerId = target.participantIds.firstOrNull { it != currentProfile.userId }
                            val targetName = if (target.type == "GROUP") {
                                target.title ?: "Group chat"
                            } else {
                                usersById[targetPeerId]?.fullName ?: "Chat"
                            }
                            TextButton(
                                onClick = {
                                    viewModel.forwardMessage(target, currentProfile, message)
                                    forwardingMessage = null
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = null)
                                    Spacer(Modifier.width(10.dp))
                                    Text(targetName, maxLines = 1)
                                }
                            }
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { forwardingMessage = null }) { Text(stringResource(R.string.action_cancel)) }
            }
        )
    }

'''
    if anchor not in s:
        raise SystemExit("Contact profile dialog insertion anchor missing")
    s = s.replace(anchor, dialog + anchor, 1)

if "fun forwardMessage(" not in v:
    anchor = "    fun editMessage(messageId: String, newText: String) {"
    method = '''    fun forwardMessage(target: Conversation, sender: UserProfile, message: ChatMessage) {
        if (message.deleted || (message.text.isNullOrBlank() && message.mediaUrl.isNullOrBlank())) {
            _actionMessage.value = "This message cannot be forwarded"
            return
        }
        viewModelScope.launch {
            val forwardedText = if (!message.text.isNullOrBlank()) {
                "↪ Forwarded\\n${message.text}"
            } else {
                "↪ Forwarded"
            }.take(2000)
            repository.sendMessage(
                conversation = target,
                sender = sender,
                text = forwardedText,
                mediaUrl = message.mediaUrl,
                mediaType = message.mediaType,
                replyTo = null
            ).onSuccess {
                _actionMessage.value = "Message forwarded"
            }.onFailure {
                _actionMessage.value = it.localizedMessage ?: "Could not forward message"
            }
        }
    }

'''
    if anchor not in v:
        raise SystemExit("ViewModel edit action anchor missing")
    v = v.replace(anchor, method + anchor, 1)

screen.write_text(s, encoding="utf-8")
view_model.write_text(v, encoding="utf-8")

for token in [
    'text = { Text("Forward") }',
    "forwardingMessage = msg",
    'title = { Text("Forward message") }',
    "viewModel.forwardMessage(target, currentProfile, message)",
]:
    if token not in s:
        raise SystemExit("Forward UI verification failed: " + token)
for token in ["fun forwardMessage(", "repository.sendMessage(", "mediaUrl = message.mediaUrl", "mediaType = message.mediaType"]:
    if token not in v:
        raise SystemExit("Forward ViewModel verification failed: " + token)
print("Messenger forwarding verified: long-press action, destination picker, text/media forwarding through existing Firestore send path.")
