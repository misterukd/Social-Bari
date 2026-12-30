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
        """    var showNewGroupDialog by remember { mutableStateOf(false) }
    var showMessengerMenu by remember { mutableStateOf(false) }
    var showMessengerSettings by remember { mutableStateOf(false) }
    val messengerSettingsContext = LocalContext.current.applicationContext
    val messengerSettingsRepository = remember(messengerSettingsContext) { UserPreferencesRepository(messengerSettingsContext) }
    val messengerSettingsScope = rememberCoroutineScope()
    var messengerSoundEnabled by remember { mutableStateOf(true) }
    var messengerVibrationEnabled by remember { mutableStateOf(true) }
    var messengerPreviewEnabled by remember { mutableStateOf(true) }
    var messengerBubblesEnabled by remember { mutableStateOf(true) }
    LaunchedEffect(messengerSettingsRepository) {
        val saved = messengerSettingsRepository.preferences.first()
        messengerSoundEnabled = saved.notificationSoundEnabled
        messengerVibrationEnabled = saved.notificationVibrationEnabled
        messengerPreviewEnabled = saved.notificationPreviewEnabled
        messengerBubblesEnabled = saved.chatBubblesEnabled
    }
    var chatHeadsEnabled by remember { mutableStateOf(false) }""",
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
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    IconButton(onClick = { showMessengerSettings = false }) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back")
                    }
                    Column {
                        Text("Messenger Settings", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Messages, notifications and privacy", fontSize = 12.sp, color = Color(0xFF68758A))
                    }
                }
            },
            text = {
                Column(
                    Modifier.fillMaxWidth().heightIn(max = 520.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Text("NOTIFICATIONS & SOUNDS", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Color(0xFF1746D1))
                    MessengerSettingToggle("Message sound", "Play a sound when a new message arrives", messengerSoundEnabled) {
                        messengerSoundEnabled = it
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationSoundEnabled(it) }
                    }
                    MessengerSettingToggle("Vibration", "Vibrate for incoming messages", messengerVibrationEnabled) {
                        messengerVibrationEnabled = it
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationVibrationEnabled(it) }
                    }
                    MessengerSettingToggle("Message preview", "Show message text in notifications", messengerPreviewEnabled) {
                        messengerPreviewEnabled = it
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationPreviewEnabled(it) }
                    }
                    MessengerSettingToggle("Chat bubbles", "Show floating chat bubbles when supported", messengerBubblesEnabled) {
                        messengerBubblesEnabled = it
                        messengerSettingsScope.launch { messengerSettingsRepository.setChatBubblesEnabled(it) }
                    }
                    Divider()
                    Text("CHAT & PRIVACY", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Color(0xFF1746D1))
                    Text("Read receipts and disappearing-message options are available from the three-dot menu inside each conversation.", fontSize = 13.sp, color = Color(0xFF526078))
                    Divider()
                    Text("MORE MESSAGE CONTROLS", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Color(0xFF1746D1))
                    Text("Pin, archive, mute, restrict, block and delete are available from a conversation's long-press menu.", fontSize = 13.sp, color = Color(0xFF526078))
                }
            },
            confirmButton = { TextButton(onClick = { showMessengerSettings = false }) { Text("Done") } }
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

helper = '''
@Composable
private fun MessengerSettingToggle(
    title: String,
    description: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Column(Modifier.weight(1f).padding(end = 12.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
            Text(description, fontSize = 12.sp, color = Color(0xFF68758A))
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

'''
if "private fun MessengerSettingToggle(" not in s:
    s += helper
required += [
    "Messenger Settings",
    "messengerSettingsRepository.setNotificationSoundEnabled(it)",
    "messengerSettingsRepository.setNotificationVibrationEnabled(it)",
    "messengerSettingsRepository.setNotificationPreviewEnabled(it)",
    "messengerSettingsRepository.setChatBubblesEnabled(it)",
    "private fun MessengerSettingToggle("
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("Messenger settings verification failed: " + ", ".join(missing))

p.write_text(s)
print("Messenger inbox updated: medium online avatars and three-dot menu.")
