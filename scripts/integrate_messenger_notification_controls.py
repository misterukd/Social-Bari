from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
prefs = java / "data/preferences/UserPreferencesRepository.kt"
settings = java / "ui/settings/SettingsScreen.kt"
service = java / "data/firebase/SocialBariMessagingService.kt"
thread = java / "ui/messenger/MessengerScreens.kt"

# DataStore-backed notification controls and per-conversation mute expiry.
s = prefs.read_text()
s = s.replace("    val chatBubblesEnabled: Boolean = true\n)", """    val chatBubblesEnabled: Boolean = true,
    val notificationSoundEnabled: Boolean = true,
    val notificationVibrationEnabled: Boolean = true,
    val notificationPreviewEnabled: Boolean = true,
    val mutedConversations: Map<String, Long> = emptyMap()
)""")
s = s.replace('    private val chatBubblesKey = androidx.datastore.preferences.core.booleanPreferencesKey("chat_bubbles_enabled")',
'''    private val chatBubblesKey = androidx.datastore.preferences.core.booleanPreferencesKey("chat_bubbles_enabled")
    private val notificationSoundKey = androidx.datastore.preferences.core.booleanPreferencesKey("notification_sound_enabled")
    private val notificationVibrationKey = androidx.datastore.preferences.core.booleanPreferencesKey("notification_vibration_enabled")
    private val notificationPreviewKey = androidx.datastore.preferences.core.booleanPreferencesKey("notification_preview_enabled")
    private val mutedConversationsKey = stringPreferencesKey("muted_conversations_v1")''')
s = s.replace('''        UserPreferences(themeMode = theme, language = lang, searchHistory = history, chatBubblesEnabled = prefs[chatBubblesKey] ?: true)''',
'''        val muted = prefs[mutedConversationsKey].orEmpty().split("\\u001e").mapNotNull { item ->
            val parts = item.split(":", limit = 2)
            if (parts.size != 2) null else parts[0] to (parts[1].toLongOrNull() ?: 0L)
        }.filter { it.first.isNotBlank() && (it.second == 0L || it.second > System.currentTimeMillis()) }.toMap()
        UserPreferences(
            themeMode = theme, language = lang, searchHistory = history,
            chatBubblesEnabled = prefs[chatBubblesKey] ?: true,
            notificationSoundEnabled = prefs[notificationSoundKey] ?: true,
            notificationVibrationEnabled = prefs[notificationVibrationKey] ?: true,
            notificationPreviewEnabled = prefs[notificationPreviewKey] ?: true,
            mutedConversations = muted
        )''')
anchor = "    suspend fun addSearchQuery(rawQuery: String) {"
methods = '''    suspend fun setNotificationSoundEnabled(enabled: Boolean) {
        context.applicationContext.userPrefsDataStore.edit { it[notificationSoundKey] = enabled }
    }

    suspend fun setNotificationVibrationEnabled(enabled: Boolean) {
        context.applicationContext.userPrefsDataStore.edit { it[notificationVibrationKey] = enabled }
    }

    suspend fun setNotificationPreviewEnabled(enabled: Boolean) {
        context.applicationContext.userPrefsDataStore.edit { it[notificationPreviewKey] = enabled }
    }

    suspend fun muteConversation(conversationId: String, durationMs: Long) {
        if (conversationId.isBlank()) return
        context.applicationContext.userPrefsDataStore.edit { prefs ->
            val entries = prefs[mutedConversationsKey].orEmpty().split("\\u001e")
                .filter { it.isNotBlank() && !it.startsWith("$conversationId:") }
            val expiry = if (durationMs <= 0L) 0L else System.currentTimeMillis() + durationMs
            prefs[mutedConversationsKey] = (entries + "$conversationId:$expiry").joinToString("\\u001e")
        }
    }

    suspend fun unmuteConversation(conversationId: String) {
        context.applicationContext.userPrefsDataStore.edit { prefs ->
            prefs[mutedConversationsKey] = prefs[mutedConversationsKey].orEmpty().split("\\u001e")
                .filter { it.isNotBlank() && !it.startsWith("$conversationId:") }.joinToString("\\u001e")
        }
    }

'''
if "setNotificationSoundEnabled" not in s:
    if anchor not in s: raise SystemExit("Preferences method anchor missing")
    s = s.replace(anchor, methods + anchor, 1)
prefs.write_text(s)

# Settings switches for sound, vibration, preview, and existing bubbles.
s = settings.read_text()
for imp in ["import androidx.compose.material3.Switch", "import androidx.compose.ui.platform.LocalContext",
            "import androidx.compose.runtime.rememberCoroutineScope", "import kotlinx.coroutines.launch",
            "import com.example.data.preferences.UserPreferencesRepository"]:
    if imp not in s:
        s = s.replace("import androidx.compose.material3.TextButton", "import androidx.compose.material3.TextButton\n" + imp, 1)
if "val notificationPrefsRepository" not in s:
    s = s.replace("    var showDeleteDialog by remember { mutableStateOf(false) }",
'''    var showDeleteDialog by remember { mutableStateOf(false) }
    val settingsContext = LocalContext.current.applicationContext
    val notificationSettingsScope = rememberCoroutineScope()
    val notificationPrefsRepository = remember(settingsContext) { UserPreferencesRepository(settingsContext) }''', 1)
if "settings_notification_controls" not in s:
    block = '''
            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 6.dp)
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Messenger notifications", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    NotificationSettingRow("Message sound", "Play a sound for new messages", preferences.notificationSoundEnabled, "settings_notification_sound") {
                        notificationSettingsScope.launch { notificationPrefsRepository.setNotificationSoundEnabled(it) }
                    }
                    NotificationSettingRow("Vibration", "Vibrate for new messages", preferences.notificationVibrationEnabled, "settings_notification_vibration") {
                        notificationSettingsScope.launch { notificationPrefsRepository.setNotificationVibrationEnabled(it) }
                    }
                    NotificationSettingRow("Message preview", "Show message text in notifications", preferences.notificationPreviewEnabled, "settings_notification_preview") {
                        notificationSettingsScope.launch { notificationPrefsRepository.setNotificationPreviewEnabled(it) }
                    }
                    NotificationSettingRow("Floating chat bubbles", "Show Messenger-style floating chat bubbles", preferences.chatBubblesEnabled, "settings_chat_bubbles") {
                        notificationSettingsScope.launch { notificationPrefsRepository.setChatBubblesEnabled(it) }
                    }
                }
            }
'''
    insert = s.find("            Card(", s.find("settings_language") if "settings_language" in s else 0)
    # Insert before account/security card, using its exact title anchor.
    marker = '            Card(\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .widthIn(max = 600.dp),\n                shape = RoundedCornerShape(20.dp),'
    positions = [i for i in range(len(s)) if s.startswith(marker, i)]
    if len(positions) < 3: raise SystemExit("Settings card insertion anchor missing")
    pos = positions[2]
    s = s[:pos] + block + s[pos:]
    helper = '''
@Composable
private fun NotificationSettingRow(
    title: String,
    description: String,
    checked: Boolean,
    tag: String,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Column(modifier = Modifier.weight(1f).padding(end = 12.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(title, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.SemiBold)
            Text(description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange, modifier = Modifier.testTag(tag))
    }
}

'''
    s += helper
settings.write_text(s)

# FCM honours mute, sound, vibration, and preview preferences. Use separate channel IDs
# because Android notification channel sound/vibration are immutable after creation.
s = service.read_text()
if "val notificationPrefs = runBlocking" not in s:
    s = s.replace('''        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                getString(R.string.notifications_title),
                NotificationManager.IMPORTANCE_HIGH
            )
            channel.apply {
            setSound(
                Settings.System.DEFAULT_NOTIFICATION_URI,
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build()
            )
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)
        }
        manager.createNotificationChannel(channel)
        }''', '''        val notificationPrefs = try {
            runBlocking { UserPreferencesRepository(applicationContext).preferences.first() }
        } catch (_: Exception) { null }
        val conversationId = data["conversationId"].orEmpty()
        val muteExpiry = notificationPrefs?.mutedConversations?.get(conversationId)
        if (muteExpiry != null && (muteExpiry == 0L || muteExpiry > System.currentTimeMillis())) return
        val soundEnabled = notificationPrefs?.notificationSoundEnabled ?: true
        val vibrationEnabled = notificationPrefs?.notificationVibrationEnabled ?: true
        val previewEnabled = notificationPrefs?.notificationPreviewEnabled ?: true
        val channelId = if (soundEnabled) CHANNEL_SOUND_ON else CHANNEL_SOUND_OFF
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(channelId, getString(R.string.notifications_title), NotificationManager.IMPORTANCE_HIGH).apply {
                setSound(
                    if (soundEnabled) Settings.System.DEFAULT_NOTIFICATION_URI else null,
                    if (soundEnabled) AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build() else null
                )
                enableVibration(vibrationEnabled)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)
            }
            manager.createNotificationChannel(channel)
        }''', 1)
    s = s.replace('''        val conversationId = data["conversationId"].orEmpty()
        val senderId = data["senderId"].orEmpty()''', '''        val senderId = data["senderId"].orEmpty()''', 1)
    s = s.replace('''        val builder = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title)
            .setContentText(body)''', '''        val builder = NotificationCompat.Builder(this, channelId)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title)
            .setContentText(if (previewEnabled) body else getString(R.string.notifications_title))
            .setVibrate(if (vibrationEnabled && Build.VERSION.SDK_INT < Build.VERSION_CODES.O) longArrayOf(0, 250, 120, 250) else null)''', 1)
    s = s.replace('''        val bubbleEnabled = try {
            runBlocking { UserPreferencesRepository(applicationContext).preferences.first().chatBubblesEnabled }
        } catch (_: Exception) { true }''', '''        val bubbleEnabled = notificationPrefs?.chatBubblesEnabled ?: true''', 1)
    s = s.replace('''        private const val CHANNEL_ID = "socialbari_alerts_v4"
        private const val CALL_CHANNEL_ID''', '''        private const val CHANNEL_ID = "socialbari_alerts_v4"
        private const val CHANNEL_SOUND_ON = "socialbari_messages_sound_v5"
        private const val CHANNEL_SOUND_OFF = "socialbari_messages_silent_v5"
        private const val CALL_CHANNEL_ID''', 1)
service.write_text(s)

# Add mute controls to the active chat's top-bar menu.
s = thread.read_text()
if "var showChatOptions" not in s:
    s = s.replace("    var showMessageSearch by remember { mutableStateOf(false) }",
                  "    var showMessageSearch by remember { mutableStateOf(false) }\n    var showChatOptions by remember { mutableStateOf(false) }", 1)
if "setChatMute" not in s:
    imports = [
        "import com.example.data.preferences.UserPreferencesRepository",
        "import kotlinx.coroutines.launch",
        "import androidx.compose.material.icons.rounded.MoreVert"
    ]
    for imp in imports:
        if imp not in s:
            s = s.replace("import com.example.R", "import com.example.R\n" + imp, 1)
    s = s.replace("    val context = LocalContext.current\n    val callManager", '''    val context = LocalContext.current
    val notificationPreferences = remember(context) { UserPreferencesRepository(context.applicationContext) }
    val notificationScope = rememberCoroutineScope()
    val callManager''', 1)
    # Menu in app bar, always available for direct and group chats.
    anchor = '''                actions = {
                    IconButton(onClick = {
                        showMessageSearch = !showMessageSearch'''
    replacement = '''                actions = {
                    Box {
                        IconButton(onClick = { showChatOptions = true }) {
                            Icon(Icons.Rounded.MoreVert, contentDescription = "Chat notification options")
                        }
                        DropdownMenu(expanded = showChatOptions, onDismissRequest = { showChatOptions = false }) {
                            DropdownMenuItem(text = { Text("Mute for 1 hour") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.muteConversation(conversationId, 60L * 60L * 1000L) }
                            })
                            DropdownMenuItem(text = { Text("Mute for 8 hours") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.muteConversation(conversationId, 8L * 60L * 60L * 1000L) }
                            })
                            DropdownMenuItem(text = { Text("Mute for 24 hours") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.muteConversation(conversationId, 24L * 60L * 60L * 1000L) }
                            })
                            DropdownMenuItem(text = { Text("Mute until I turn it back on") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.muteConversation(conversationId, 0L) }
                            })
                            DropdownMenuItem(text = { Text("Unmute this chat") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.unmuteConversation(conversationId) }
                            })
                        }
                    }
                    IconButton(onClick = {
                        showMessageSearch = !showMessageSearch'''
    if anchor not in s: raise SystemExit("Chat top-bar action anchor missing")
    s = s.replace(anchor, replacement, 1)
thread.write_text(s)

# Verify the critical implementation hooks before allowing the build to proceed.
checks = [
    (prefs, ["notificationSoundEnabled", "muteConversation", "unmuteConversation"]),
    (settings, ["settings_notification_sound", "settings_notification_vibration", "settings_notification_preview"]),
    (service, ["CHANNEL_SOUND_ON", "mutedConversations", "notificationPreviewEnabled"]),
    (thread, ["Mute for 1 hour", "Mute until I turn it back on", "unmuteConversation"])
]
for path, needles in checks:
    source = path.read_text()
    for needle in needles:
        if needle not in source:
            raise SystemExit(f"Notification feature verification failed: {path.name}: {needle}")
print("Messenger notification controls integrated: per-chat timed mute, sound, vibration, preview, and chat bubbles.")
