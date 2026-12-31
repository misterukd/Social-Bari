from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

def add_import(line):
    global s
    if line in s:
        return
    matches = list(re.finditer(r"(?m)^import [^\n]+$", s))
    if not matches:
        raise SystemExit("Messenger imports not found")
    pos = matches[-1].end()
    s = s[:pos] + "\n" + line + s[pos:]

for imp in [
    "import androidx.compose.foundation.combinedClickable",
    "import androidx.compose.foundation.ExperimentalFoundationApi",
    "import com.google.firebase.firestore.FieldValue",
    "import androidx.compose.ui.platform.LocalContext",
]:
    add_import(imp)

# Add a lightweight in-app chat-head preview and persistent per-user management fields.
fn = s.index("@Composable\nfun MessengerInboxScreen(")
end = s.index("\n@Composable\nprivate fun CreateGroupChatDialog(", fn)
part = s[fn:end]
if "@OptIn(ExperimentalFoundationApi::class)" not in part:
    part = part.replace("@Composable\nfun MessengerInboxScreen(", "@OptIn(ExperimentalFoundationApi::class)\n@Composable\nfun MessengerInboxScreen(", 1)

anchor = '    var selectedFilter by remember { mutableStateOf("All") }'
if "var chatHeadConversation by remember" not in part:
    if anchor not in part:
        raise SystemExit("Messenger inbox state anchor missing")
    part = part.replace(anchor, anchor + '''
    var chatHeadConversation by remember { mutableStateOf<Conversation?>(null) }
    val chatHeadContext = LocalContext.current
    val managementDb = remember { FirebaseFirestore.getInstance() }
''', 1)

old = '''                                Row(
                                    Modifier.fillMaxWidth().clickable { onOpenConversation(conv.id) }
                                        .padding(start = 16.dp, end = 16.dp, top = 9.dp, bottom = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                                ) {'''
new = '''                                var showFriendActions by remember(conv.id) { mutableStateOf(false) }
                                var actionBusy by remember(conv.id) { mutableStateOf(false) }
                                val pinned = currentProfile.userId in conv.pinnedForIds
                                val archived = currentProfile.userId in conv.archivedForIds
                                val muted = currentProfile.userId in conv.mutedForIds
                                Row(
                                    Modifier.fillMaxWidth()
                                        .combinedClickable(
                                            onClick = { onOpenConversation(conv.id) },
                                            onLongClick = { showFriendActions = true }
                                        )
                                        .padding(start = 16.dp, end = 16.dp, top = 9.dp, bottom = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                                ) {'''
if old in part:
    part = part.replace(old, new, 1)
elif "onLongClick = { showFriendActions = true }" not in part:
    raise SystemExit("Messenger conversation row click anchor missing")

# Place the long-press menu in the same row, after the preview/time columns.
anchor = '''                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showNewChatDialog)'''
menu = '''                                    }
                                    DropdownMenu(expanded = showFriendActions, onDismissRequest = { showFriendActions = false }) {
                                        DropdownMenuItem(text = { androidx.compose.material3.Text(if (pinned) "Unpin" else "Pin") }, onClick = {
                                            showFriendActions = false
                                            actionBusy = true
                                            val op = if (pinned) FieldValue.arrayRemove(currentProfile.userId) else FieldValue.arrayUnion(currentProfile.userId)
                                            managementDb.collection("conversations").document(conv.id).update("pinnedForIds", op)
                                                .addOnCompleteListener { actionBusy = false }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text(if (archived) "Unarchive" else "Archive") }, onClick = {
                                            showFriendActions = false
                                            actionBusy = true
                                            val op = if (archived) FieldValue.arrayRemove(currentProfile.userId) else FieldValue.arrayUnion(currentProfile.userId)
                                            managementDb.collection("conversations").document(conv.id).update("archivedForIds", op)
                                                .addOnCompleteListener { actionBusy = false }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text(if (muted) "Unmute" else "Mute") }, onClick = {
                                            showFriendActions = false
                                            actionBusy = true
                                            val op = if (muted) FieldValue.arrayRemove(currentProfile.userId) else FieldValue.arrayUnion(currentProfile.userId)
                                            managementDb.collection("conversations").document(conv.id).update("mutedForIds", op)
                                                .addOnCompleteListener { actionBusy = false }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Create group chat with $title") }, onClick = {
                                            showFriendActions = false
                                            val members = (conv.participantIds + currentProfile.userId).distinct()
                                            viewModel.createGroupChat("$title group", null, members) { id -> onOpenConversation(id) }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Open chat head") }, onClick = {
                                            showFriendActions = false
                                            ChatHeadOverlayController.open(chatHeadContext, conv.id, title, photo.orEmpty())
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Mark as unread") }, onClick = {
                                            showFriendActions = false
                                            managementDb.collection("conversations").document(conv.id)
                                                .update("unreadUserIds", FieldValue.arrayUnion(currentProfile.userId))
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Restrict") }, onClick = {
                                            showFriendActions = false
                                            actionBusy = true
                                            managementDb.collection("conversations").document(conv.id)
                                                .update("restrictedForIds", FieldValue.arrayUnion(currentProfile.userId))
                                                .addOnCompleteListener { actionBusy = false }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Block") }, onClick = {
                                            showFriendActions = false
                                            val peer = conv.participantIds.firstOrNull { it != currentProfile.userId }
                                            if (peer != null) {
                                                actionBusy = true
                                                val blockId = currentProfile.userId + "_" + peer
                                                managementDb.collection("blocks").document(blockId).set(mapOf(
                                                    "blockerId" to currentProfile.userId,
                                                    "blockedId" to peer,
                                                    "createdAt" to FieldValue.serverTimestamp()
                                                )).addOnCompleteListener { actionBusy = false }
                                            }
                                        })
                                        DropdownMenuItem(text = { androidx.compose.material3.Text("Delete") }, onClick = {
                                            showFriendActions = false
                                            managementDb.collection("conversations").document(conv.id)
                                                .update("hiddenForIds", FieldValue.arrayUnion(currentProfile.userId))
                                        })
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (chatHeadConversation != null) {
        val head = chatHeadConversation!!
        AlertDialog(
            onDismissRequest = { chatHeadConversation = null },
            title = { androidx.compose.material3.Text(head.title ?: "Chat head") },
            text = { androidx.compose.material3.Text("Chat head preview is open. Open the conversation to continue messaging.") },
            confirmButton = { TextButton(onClick = { chatHeadConversation = null; onOpenConversation(head.id) }) { androidx.compose.material3.Text("Open chat") } },
            dismissButton = { TextButton(onClick = { chatHeadConversation = null }) { androidx.compose.material3.Text("Close") } }
        )
    }

    if (showNewChatDialog)'''
if "Text(if (pinned) " not in part:
    if anchor not in part:
        raise SystemExit("Messenger inbox row end anchor missing")
    part = part.replace(anchor, menu, 1)

# Hide archived chats from All and retain them in a dedicated Archived filter.
part = part.replace('listOf("All", "Unread", "Groups")', 'listOf("All", "Unread", "Groups", "Archived")')
part = part.replace('''                            "Groups" -> conv.type == "GROUP"
                            else -> true''', '''                            "Groups" -> conv.type == "GROUP"
                            "Archived" -> currentProfile.userId in conv.archivedForIds
                            else -> currentProfile.userId !in conv.archivedForIds''')
part = part.replace('''                                val unread = currentProfile.userId in conv.unreadUserIds''', '''                                val unread = currentProfile.userId in conv.unreadUserIds''')

s = s[:fn] + part + s[end:]

# Extend the Conversation model using the source model declaration in the same file tree.
models = root / "app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"
m = models.read_text(encoding="utf-8")
field_anchor = "    val unreadUserIds: List<String> = emptyList(),"
fields = '''    val unreadUserIds: List<String> = emptyList(),
    val pinnedForIds: List<String> = emptyList(),
    val archivedForIds: List<String> = emptyList(),
    val mutedForIds: List<String> = emptyList(),
    val restrictedForIds: List<String> = emptyList(),'''
if "val pinnedForIds:" not in m:
    if field_anchor not in m:
        raise SystemExit("Conversation unreadUserIds model anchor missing")
    m = m.replace(field_anchor, fields, 1)
    models.write_text(m, encoding="utf-8")

checks = [
    'onLongClick = { showFriendActions = true }',
    'Text(if (pinned) "Unpin" else "Pin")',
    'Text(if (archived) "Unarchive" else "Archive")',
    'Text(if (muted) "Unmute" else "Mute")',
    'Text("Create group chat with $title")',
    'Text("Open chat head")',
    'Text("Mark as unread")',
    'Text("Restrict")',
    'Text("Block"',
    'Text("Delete"',
    'currentProfile.userId !in conv.archivedForIds',
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("Messenger long-press verification failed: " + ", ".join(missing))
screen.write_text(s, encoding="utf-8")
print("PASS: Messenger long-press menu and persistent chat management actions integrated.")

lines = screen.read_text(encoding="utf-8").splitlines()
print("DIAGNOSTIC: MessengerScreens.kt lines 380-405 after long-press patch:")
for number in range(380, min(406, len(lines) + 1)):
    print(f"{number}: {lines[number - 1]}")
