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
if 'viewModel.reactToMessage(msg.id, option.name)' not in s or 'var showEmojiPicker by remember' not in s or 'draft += emoji' not in s:
    raise SystemExit('Messenger feature patch verification failed')
p.write_text(s)
print('Messenger UI patch applied: 7 selectable reactions and emoji insertion picker.')
