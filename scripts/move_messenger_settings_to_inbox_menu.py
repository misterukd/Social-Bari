from pathlib import Path
import sys

project = Path(sys.argv[1])
messenger = project / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
settings = project / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
s = messenger.read_text(encoding="utf-8")
t = settings.read_text(encoding="utf-8")

if "import androidx.compose.material3.Switch" not in s:
    s = s.replace("import androidx.compose.material3.Surface\n", "import androidx.compose.material3.Surface\nimport androidx.compose.material3.Switch\n")
if "import com.example.data.preferences.UserPreferencesRepository" not in s:
    s = s.replace("import com.example.data.model.UserProfile\n", "import com.example.data.model.UserProfile\nimport com.example.data.preferences.UserPreferencesRepository\n")
if "var showMessengerSettings by remember" not in s:
    anchor = "    var showInboxMenu by remember { mutableStateOf(false) }\n"
    if anchor not in s:
        raise SystemExit("Inbox menu state anchor missing")
    s = s.replace(anchor, anchor + "    var showMessengerSettings by remember { mutableStateOf(false) }\n", 1)
if "val messengerSettingsRepository" not in s:
    anchor = "    val managementDb = remember { FirebaseFirestore.getInstance() }\n"
    if anchor not in s:
        raise SystemExit("Inbox repository anchor missing")
    s = s.replace(anchor, anchor + """    val messengerSettingsContext = androidx.compose.ui.platform.LocalContext.current.applicationContext
    val messengerSettingsRepository = remember(messengerSettingsContext) { UserPreferencesRepository(messengerSettingsContext) }
    val messengerSettingsScope = rememberCoroutineScope()
    val messengerPreferences by messengerSettingsRepository.preferences.collectAsStateWithLifecycle(
        initialValue = com.example.data.preferences.UserPreferences()
    )
""", 1)

menu_anchor = """                        DropdownMenuItem(text = { Text("Create group") }, onClick = {
                            showInboxMenu = false
                            showNewGroupDialog = true
                        })
"""
if menu_anchor not in s:
    raise SystemExit("Inbox menu items anchor missing")
if 'Text("Messenger settings")' not in s:
    s = s.replace(menu_anchor, menu_anchor + """                        DropdownMenuItem(
                            text = { Text("Messenger settings") },
                            onClick = { showInboxMenu = false; showMessengerSettings = true }
                        )
""", 1)

dialog_anchor = "    Scaffold(containerColor = Color.White, snackbarHost = { SnackbarHost(snackbarHostState) }) { innerPadding ->\n"
dialog = """    if (showMessengerSettings) {
        AlertDialog(
            onDismissRequest = { showMessengerSettings = false },
            title = { Text("Messenger settings") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
                    MessengerPreferenceRow("Message sound", "Play a sound for new messages", messengerPreferences.notificationSoundEnabled) {
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationSoundEnabled(it) }
                    }
                    MessengerPreferenceRow("Vibration", "Vibrate for new messages", messengerPreferences.notificationVibrationEnabled) {
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationVibrationEnabled(it) }
                    }
                    MessengerPreferenceRow("Message preview", "Show message text in notifications", messengerPreferences.notificationPreviewEnabled) {
                        messengerSettingsScope.launch { messengerSettingsRepository.setNotificationPreviewEnabled(it) }
                    }
                    MessengerPreferenceRow("Floating chat bubbles", "Show Messenger-style floating chat bubbles", messengerPreferences.chatBubblesEnabled) {
                        messengerSettingsScope.launch { messengerSettingsRepository.setChatBubblesEnabled(it) }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { showMessengerSettings = false }) { Text("Done") }
            }
        )
    }

"""
if dialog_anchor not in s:
    raise SystemExit("Inbox Scaffold anchor missing")
if "if (showMessengerSettings)" not in s:
    s = s.replace(dialog_anchor, dialog + dialog_anchor, 1)

helper_anchor = "@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)\n@Composable\nfun ChatThreadScreen("
helper = """@Composable
private fun MessengerPreferenceRow(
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
        Column(modifier = Modifier.weight(1f).padding(end = 10.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.SemiBold)
            Text(description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

"""
if "private fun MessengerPreferenceRow(" not in s:
    if helper_anchor not in s:
        raise SystemExit("ChatThreadScreen insertion anchor missing")
    s = s.replace(helper_anchor, helper + helper_anchor, 1)

# Remove the entire Card composable, beginning at its Card( token and
# matching the Card body's own opening brace (not the nested Column brace).
marker = 'Text("Messenger notifications"'
title_at = t.find(marker)
if title_at < 0:
    raise SystemExit("Global Messenger notifications card not found")
card_at = t.rfind("            Card(", 0, title_at)
if card_at < 0:
    raise SystemExit("Messenger notifications Card start not found")
open_at = t.find("{", card_at)
if open_at < 0:
    raise SystemExit("Messenger notifications Card body not found")
depth = 1
pos = open_at + 1
while pos < len(t) and depth:
    if t[pos] == "{":
        depth += 1
    elif t[pos] == "}":
        depth -= 1
    pos += 1
if depth:
    raise SystemExit("Messenger notifications Card braces are unbalanced")
# Include the Card call's closing parenthesis and following newline.
while pos < len(t) and t[pos] in " )\t":
    pos += 1
if pos < len(t) and t[pos] == "\n":
    pos += 1
t2 = t[:card_at] + t[pos:]
settings.write_text(t2, encoding="utf-8")
messenger.write_text(s, encoding="utf-8")

required = [
    'Text("Messenger settings")',
    'if (showMessengerSettings)',
    'setNotificationSoundEnabled(it)',
    'setNotificationVibrationEnabled(it)',
    'setNotificationPreviewEnabled(it)',
    'setChatBubblesEnabled(it)',
]
final = messenger.read_text(encoding="utf-8")
if any(x not in final for x in required):
    raise SystemExit("Messenger settings menu verification failed")
if "Messenger notifications" in settings.read_text(encoding="utf-8"):
    raise SystemExit("Messenger settings still remain on the global Settings page")
print("Messenger settings moved into the Messenger inbox three-dot menu; duplicate global card removed with balanced Card braces.")
