from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
old = '''                                        DropdownMenuItem(
                                            text = { Text("👍 ❤️ 😂") },
                                            onClick = {
                                                showMsgMenu = false
                                                viewModel.reactToMessage(msg.id, ReactionType.LOVE.name)
                                            }
                                        )'''
new = '''                                        ReactionType.values().forEach { option ->
                                            DropdownMenuItem(
                                                text = { Text("${option.emoji}  ${option.labelBn}") },
                                                onClick = {
                                                    showMsgMenu = false
                                                    viewModel.reactToMessage(msg.id, option.name)
                                                }
                                            )
                                        }'''
if old in s:
    s = s.replace(old, new, 1)
elif 'ReactionType.values().forEach { option ->' not in s:
    raise SystemExit('Reaction menu anchor not found')
state_anchor = '    var draft by remember { mutableStateOf("") }'
if state_anchor in s and 'var showEmojiPicker by remember' not in s:
    s = s.replace(state_anchor, state_anchor + '\n    var showEmojiPicker by remember { mutableStateOf(false) }', 1)
field_anchor = '''                OutlinedTextField(
                    value = draft,'''
emoji = '''                Box {
                    IconButton(onClick = { showEmojiPicker = true }) {
                        Text("😊", style = MaterialTheme.typography.titleLarge)
                    }
                    DropdownMenu(expanded = showEmojiPicker, onDismissRequest = { showEmojiPicker = false }) {
                        listOf("😀", "😁", "😂", "🤣", "😊", "😍", "🥰", "😘", "👍", "❤️", "🔥", "🎉", "🙏", "😢", "😡", "🤗").forEach { emoji ->
                            DropdownMenuItem(
                                text = { Text(emoji, style = MaterialTheme.typography.titleLarge) },
                                onClick = {
                                    if (draft.length < 2000) draft += emoji
                                    showEmojiPicker = false
                                }
                            )
                        }
                    }
                }

'''
if field_anchor in s and 'listOf("😀", "😁", "😂"' not in s:
    s = s.replace(field_anchor, emoji + field_anchor, 1)

# Show a compact, dismissible preview while replying, immediately above the composer.
reply_preview = '''                replyingTo?.let { reply ->
                    Surface(
                        color = MaterialTheme.colorScheme.surfaceVariant,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp)
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(start = 12.dp, end = 4.dp, top = 6.dp, bottom = 6.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text("Replying to ${reply.senderName}", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                                Text(
                                    (reply.text?.takeIf { it.isNotBlank() } ?: when (reply.mediaType) {
                                        "IMAGE" -> "Photo"
                                        "VIDEO" -> "Video"
                                        "VOICE" -> "Voice message"
                                        else -> "Message"
                                    }).take(120),
                                    maxLines = 1,
                                    style = MaterialTheme.typography.bodySmall
                                )
                            }
                            IconButton(onClick = { replyingTo = null }) {
                                Icon(Icons.Rounded.Close, contentDescription = "Cancel reply")
                            }
                        }
                    }
                }

'''
if "Text(\"Replying to ${reply.senderName}\"" not in s:
    if field_anchor not in s:
        raise SystemExit("Reply preview composer anchor not found")
    s = s.replace(field_anchor, reply_preview + field_anchor, 1)
if 'viewModel.reactToMessage(msg.id, option.name)' not in s or 'var showEmojiPicker by remember' not in s or 'draft += emoji' not in s:
    raise SystemExit('Messenger feature patch verification failed')
if 'Text("Replying to ${reply.senderName}"' not in s or 'IconButton(onClick = { replyingTo = null })' not in s:
    raise SystemExit("Messenger reply preview verification failed")
p.write_text(s)
print('Messenger UI patch applied: 7 selectable reactions and emoji insertion picker.')


# Keep every user's Messenger reaction instead of collapsing a message to one arbitrary reaction.
from pathlib import Path as _Path
_project = next(parent for parent in p.parents if parent.name == "socialbari_work") if any(parent.name == "socialbari_work" for parent in p.parents) else None
if _project is None:
    # p = app/src/main/java/com/example/ui/messenger/MessengerScreens.kt
    _project = p.parents[7]
_viewmodel = _project / "app/src/main/java/com/example/ui/messenger/MessengerViewModel.kt"
_repository = _project / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
_vm = _viewmodel.read_text()
_old_state = 'private val _messageReactions = MutableStateFlow<Map<String, String>>(emptyMap())'
_new_state = 'private val _messageReactions = MutableStateFlow<Map<String, List<String>>>(emptyMap())'
if _old_state in _vm:
    _vm = _vm.replace(_old_state, _new_state, 1)
elif _new_state not in _vm:
    raise SystemExit("Messenger reaction state declaration not found")
_viewmodel.write_text(_vm)

_repo = _repository.read_text()
_old_collapse = '.mapValues { (_, list) -> list.lastOrNull() ?: "LIKE" }'
if _old_collapse in _repo:
    _repo = _repo.replace(_old_collapse, "", 1)
elif '}.groupBy({ it.first }, { it.second })' not in _repo:
    raise SystemExit("Messenger reaction aggregation anchor not found")
_repository.write_text(_repo)


_old_ui = 'val reaction = reactionsMap[msg.id]?.let { ReactionType.fromRaw(it) }'
_new_ui = '''val reactionSummary = reactionsMap[msg.id].orEmpty()
                                .groupingBy { ReactionType.fromRaw(it) }
                                .eachCount()'''
if _old_ui in s:
    s = s.replace(_old_ui, _new_ui, 1)
elif 'val reactionSummary = reactionsMap[msg.id].orEmpty()' not in s:
    raise SystemExit("Messenger reaction UI anchor not found")
_old_append = 'if (reaction != null) append(" ${reaction.emoji}")'
_new_append = 'reactionSummary.forEach { (type, count) -> append(" ${type.emoji} $count") }'
if _old_append in s:
    s = s.replace(_old_append, _new_append, 1)
elif 'reactionSummary.forEach { (type, count)' not in s:
    raise SystemExit("Messenger reaction display anchor not found")
p.write_text(s)

# Verify the state, repository aggregation and UI all retain reaction multiplicity.
assert 'Map<String, List<String>>' in _viewmodel.read_text()
assert 'mapValues { (_, list) -> list.lastOrNull()' not in _repository.read_text()
assert 'reactionSummary.forEach { (type, count)' in p.read_text()
print("Messenger reaction aggregation verified: all reaction types and counts are retained.")

# Keep the repository, ViewModel backing state, and exposed StateFlow on the same
# multi-reaction type so the UI receives a list of reaction names per message.
_repo_signature_old = 'fun observeMessageReactions(): Flow<Map<String, String>> = flow {'
_repo_signature_new = 'fun observeMessageReactions(): Flow<Map<String, List<String>>> = flow {'
if _repo_signature_old in _repo:
    _repo = _repo.replace(_repo_signature_old, _repo_signature_new, 1)
elif _repo_signature_new not in _repo:
    raise SystemExit("Messenger repository reaction Flow signature not found")
_repository.write_text(_repo)

_vm_exposed_old = 'val messageReactions: StateFlow<Map<String, String>> = _messageReactions.asStateFlow()'
_vm_exposed_new = 'val messageReactions: StateFlow<Map<String, List<String>>> = _messageReactions.asStateFlow()'
if _vm_exposed_old in _vm:
    _vm = _vm.replace(_vm_exposed_old, _vm_exposed_new, 1)
elif _vm_exposed_new not in _vm:
    raise SystemExit("Messenger ViewModel exposed reaction StateFlow not found")
_viewmodel.write_text(_vm)
