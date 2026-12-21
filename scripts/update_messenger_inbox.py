from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()

def once(old: str, new: str, label: str) -> None:
    global s
    if old not in s:
        raise SystemExit(f"Messenger inbox patch anchor missing: {label}")
    s = s.replace(old, new, 1)

# The extracted project uses a GroupAdd action in the inbox TopAppBar.
if "import androidx.compose.material.icons.rounded.MoreVert" not in s:
    once(
        "import androidx.compose.material.icons.rounded.GroupAdd\n",
        "import androidx.compose.material.icons.rounded.GroupAdd\nimport androidx.compose.material.icons.rounded.MoreVert\n",
        "MoreVert icon import"
    )

state = "    var showNewGroupDialog by remember { mutableStateOf(false) }"
if "var showMessengerMenu by remember" not in s:
    once(
        state,
        state + "\n    var showMessengerMenu by remember { mutableStateOf(false) }\n    var showMessengerSettings by remember { mutableStateOf(false) }\n    var chatHeadsEnabled by remember { mutableStateOf(false) }",
        "Messenger menu state"
    )

import re
group_action = re.compile(
    r'IconButton\\(onClick = \\{ showNewGroupDialog = true \\}\\)\\s*\\{\\s*'
    r'Icon\\(Icons\\.Rounded\\.GroupAdd, contentDescription = stringResource\\(R\\.string\\.chat_new_group\\)\\)\\s*\\}',
    re.S
)
menu_action = """Box {
                        IconButton(onClick = { showMessengerMenu = true }) {
                            Icon(Icons.Rounded.MoreVert, contentDescription = "Messenger menu")
                        }
                        DropdownMenu(expanded = showMessengerMenu, onDismissRequest = { showMessengerMenu = false }) {
                            DropdownMenuItem(text = { Text("New message") }, onClick = {
                                showMessengerMenu = false
                                showNewChatDialog = true
                            })
                            DropdownMenuItem(text = { Text("New group") }, onClick = {
                                showMessengerMenu = false
                                showNewGroupDialog = true
                            })
                            DropdownMenuItem(text = { Text("Settings") }, onClick = {
                                showMessengerMenu = false
                                showMessengerSettings = true
                            })
                        }
                    }"""
if "Icons.Rounded.MoreVert" not in s:
    s, count = group_action.subn(menu_action, s, count=1)
    if count != 1:
        raise SystemExit("Messenger inbox patch anchor missing: GroupAdd action inside TopAppBar")


# Keep the inbox avatar at a medium, balanced size.
s = s.replace(
    "UserAvatar(fullName = title, photoUrl = photo, size = 48.dp, showOnlineDot = isOnline)",
    "UserAvatar(fullName = title, photoUrl = photo, size = 56.dp, showOnlineDot = isOnline)",
    1
)

settings = """    if (showMessengerSettings) {
        AlertDialog(
            onDismissRequest = { showMessengerSettings = false },
            title = { Text("Messenger settings") },
            text = {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Chat heads", modifier = Modifier.weight(1f))
                    androidx.compose.material3.Switch(
                        checked = chatHeadsEnabled,
                        onCheckedChange = { chatHeadsEnabled = it }
                    )
                }
            },
            confirmButton = { TextButton(onClick = { showMessengerSettings = false }) { Text("Close") } }
        )
    }

"""
if "if (showMessengerSettings)" not in s:
    once("    if (showNewChatDialog) {", settings + "    if (showNewChatDialog) {", "settings dialog insertion")

for token in [
    "Icons.Rounded.MoreVert",
    "Text(\"New message\")",
    "Text(\"New group\")",
    "Text(\"Settings\")",
    "if (showMessengerSettings)",
    "UserAvatar(fullName = title, photoUrl = photo, size = 56.dp, showOnlineDot = isOnline)"
]:
    if token not in s:
        raise SystemExit("Messenger inbox verification missing: " + token)

p.write_text(s)
print("Messenger inbox updated: medium avatars and a working overflow menu for new message, new group and settings.")
