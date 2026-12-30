from pathlib import Path
import re
import sys

project = Path(sys.argv[1])
messenger = project / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
settings = project / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
s = messenger.read_text(encoding="utf-8")
t = settings.read_text(encoding="utf-8")

# Add the preference switch import and the menu/dialog state.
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
    s = s.replace(anchor, anchor + """    val messengerSettingsRepository = remember(context) { UserPreferencesRepository(context.applicationContext) }
    val messengerSettingsScope = rememberCoroutineScope()
    val messengerPreferences by messengerSettingsRepository.preferences.collectAsStateWithLifecycle(
        initialValue = com.example.data.preferences.UserPreferences()
    )
""", 1)

# The context variable is declared below the original repository block; use LocalContext directly instead.
s = s.replace("remember(context) { UserPreferencesRepository(context.applicationContext) }",
              "remember { UserPreferencesRepository(androidx.compose.ui.platform.LocalContext.current.applicationContext) }")

# Put Settings in the top-right three-dot menu.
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

# Show all existing Messenger notification preferences in this dialog.
dialog_anchor = "    Scaffold(containerColor = Color.White, snackbarHost = { SnackbarHost(snackbarHostState) }) { innerPadding ->\n"
if dialog_anchor not in s:
    raise SystemExit("Inbox Scaffold anchor missing")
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
if "if (showMessengerSettings)" not in s:
    s = s.replace(dialog_anchor, dialog + dialog_anchor, 1)

# Add a small reusable row component before ChatThreadScreen.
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

# Remove the same four Messenger controls from the global Settings screen to avoid duplicates.
pattern = re.compile(r'\n\s*Card\(\n\s*modifier = Modifier\.fillMaxWidth\(\)\.widthIn\(max = 600\.dp\),\n\s*shape = RoundedCornerShape\(20\.dp\),\n\s*colors = CardDefaults\.cardColors\(containerColor = MaterialTheme\.colorScheme\.surface\),\n\s*elevation = CardDefaults\.cardElevation\(defaultElevation = 6\.dp\)\n\s*\) \{\n\s*Column\(modifier = Modifier\.padding\(18\.dp\), verticalArrangement = Arrangement\.spacedBy\(10\.dp\)\) \{\n\s*Text\("Messenger notifications".*?\n\s*\}\n\s*\}\n', re.S)
t2, count = pattern.subn("\n", t, count=1)
if count != 1:
    raise SystemExit(f"Could not safely remove global Messenger settings card; matched {count}")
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
print("Messenger settings moved into the Messenger inbox three-dot menu; duplicate global card removed.")
