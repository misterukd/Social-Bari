from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()

# The current call integration already owns the Messenger header. Do not force
# an older inbox header template over it; this optional polish is skipped when
# its exact legacy brand-mark anchor is absent.
legacy_brand = '                    SocialBariBrandMark(showWordmark = false, wordmarkColor = Color(0xFF0866FF))'
if legacy_brand not in s and 'Icons.Rounded.MoreVert' not in s:
    print("Current Messenger header is already customized; preserving it instead of applying the legacy inbox patch.")
    raise SystemExit(0)

def replace_once(old: str, new: str, label: str) -> None:
    global s
    if old not in s:
        raise SystemExit(f"Messenger inbox patch anchor missing: {label}")
    s = s.replace(old, new, 1)

if "import androidx.compose.material.icons.rounded.MoreVert" not in s:
    replace_once(
        "import androidx.compose.material.icons.rounded.Mic\n",
        "import androidx.compose.material.icons.rounded.Mic\nimport androidx.compose.material.icons.rounded.MoreVert\n",
        "MoreVert import"
    )

state_anchor = "    var showNewGroupDialog by remember { mutableStateOf(false) }"
if "var showMessengerMenu by remember" not in s:
    replace_once(
        state_anchor,
        state_anchor + "\n    var showMessengerMenu by remember { mutableStateOf(false) }\n    var showMessengerSettings by remember { mutableStateOf(false) }\n    var chatHeadsEnabled by remember { mutableStateOf(false) }",
        "menu state"
    )

replace_once(
    '                    SocialBariBrandMark(showWordmark = false, wordmarkColor = Color(0xFF0866FF))',
    '''                    Box {
                        IconButton(onClick = { showMessengerMenu = true }) {
                            Icon(Icons.Rounded.MoreVert, contentDescription = "Messenger menu", tint = Color(0xFF0866FF), modifier = Modifier.size(28.dp))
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
                    }''',
    "header brand mark"
)

replace_once(
    '''                    Column(Modifier.width(92.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Box(Modifier.size(82.dp)) {
                            UserAvatar(fullName = person.fullName, photoUrl = person.photoUrl, size = 82.dp)
                            Box(
                                Modifier.align(Alignment.BottomEnd).size(20.dp).clip(CircleShape)
                                    .background(Color.White).padding(3.dp).clip(CircleShape).background(Color(0xFF31A24C))
                            )
                        }
                        Text(person.fullName, color = Color(0xFF18191A), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.dp))
                    }''',
    '''                    Column(Modifier.width(76.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Box(Modifier.size(64.dp)) {
                            UserAvatar(fullName = person.fullName, photoUrl = person.photoUrl, size = 64.dp)
                            Box(
                                Modifier.align(Alignment.BottomEnd).size(18.dp).clip(CircleShape)
                                    .background(Color.White).padding(3.dp).clip(CircleShape).background(Color(0xFF31A24C))
                            )
                        }
                        Text(person.fullName, color = Color(0xFF18191A), fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 5.dp))
                    }''',
    "online avatar sizing"
)

settings_dialog = '''    if (showMessengerSettings) {
        AlertDialog(
            onDismissRequest = { showMessengerSettings = false },
            title = {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    IconButton(onClick = { showMessengerSettings = false }) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back") }
                    Text("Settings", fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
                }
            },
            text = {
                Column(Modifier.fillMaxWidth()) {
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("◉", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Avatar", fontSize = 18.sp, color = Color(0xFF161616)) }
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("●", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("App icon", fontSize = 18.sp, color = Color(0xFF161616)) }
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("♟", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Notifications & sounds", fontSize = 18.sp, color = Color(0xFF161616)) }
                    Row(Modifier.fillMaxWidth().height(64.dp).padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("●", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Chat heads", fontSize = 18.sp, color = Color(0xFF161616), modifier = Modifier.weight(1f)); androidx.compose.material3.Switch(checked = chatHeadsEnabled, onCheckedChange = { chatHeadsEnabled = it }) }
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("♿", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Accessibility", fontSize = 18.sp, color = Color(0xFF161616)) }
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("⌂", fontSize = 26.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Privacy & safety", fontSize = 18.sp, color = Color(0xFF161616)) }
                    Row(Modifier.fillMaxWidth().height(64.dp).clickable { }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("文A", fontSize = 24.sp, modifier = Modifier.width(52.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center); Text("Language identification", fontSize = 18.sp, color = Color(0xFF161616)) }
                }
            },
            confirmButton = { TextButton(onClick = { showMessengerSettings = false }) { Text("Close") } }
        )
    }

'''
if "if (showMessengerSettings)" not in s:
    replace_once("    if (showNewChatDialog) {", settings_dialog + "    if (showNewChatDialog) {", "settings dialog")

required = [
    "Icons.Rounded.MoreVert",
    'Text("Settings")',
    "if (showMessengerSettings)",
    "UserAvatar(fullName = person.fullName, photoUrl = person.photoUrl, size = 64.dp)",
    "fontSize = 12.sp"
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("Messenger inbox verification failed: " + ", ".join(missing))

p.write_text(s)
print("Messenger inbox updated: medium online avatars and three-dot menu.")
