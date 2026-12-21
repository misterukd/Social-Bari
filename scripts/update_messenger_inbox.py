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
    import_anchor = next((line for line in s.splitlines(keepends=True) if line.startswith("import ")), None)
    if import_anchor is None:
        raise SystemExit("Messenger import section missing")
    s = s.replace(import_anchor, import_anchor + "import androidx.compose.material.icons.rounded.MoreVert\\n", 1)

state = "    var showNewGroupDialog by remember { mutableStateOf(false) }"
if "var showMessengerMenu by remember" not in s:
    once(
        state,
        state + "\n    var showMessengerMenu by remember { mutableStateOf(false) }\n    var showMessengerSettings by remember { mutableStateOf(false) }\n    var chatHeadsEnabled by remember { mutableStateOf(false) }",
        "Messenger menu state"
    )

# The call integration may replace the inbox TopAppBar actions before this
# patch runs. Insert the overflow menu into the actual MessengerInboxScreen
# actions block instead of depending on a particular legacy action.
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
    start = s.find("fun MessengerInboxScreen(")
    if start < 0:
        raise SystemExit("MessengerInboxScreen declaration missing")
    top = s.find("TopAppBar(", start)
    if top < 0:
        raise SystemExit("Messenger inbox TopAppBar missing")
    actions = s.find("actions = {", top)
    if actions < 0:
        raise SystemExit("Messenger inbox TopAppBar actions block missing")
    insert_at = actions + len("actions = {")
    s = s[:insert_at] + "\\n                    " + menu_action + s[insert_at:]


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
