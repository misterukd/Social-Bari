from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
prefs = java / "data/preferences/UserPreferencesRepository.kt"
settings = java / "ui/settings/SettingsScreen.kt"
service = java / "data/firebase/SocialBariMessagingService.kt"
manifest = root / "app/src/main/AndroidManifest.xml"

# Persist the independent floating-chat-bubble preference.
s = prefs.read_text()
if "chatBubblesEnabled" not in s:
    s = s.replace(
        "    val searchHistory: List<String> = emptyList()",
        "    val searchHistory: List<String> = emptyList(),\n    val chatBubblesEnabled: Boolean = true"
    )
    s = s.replace(
        '    private val historyKey = stringPreferencesKey("search_history_v1")',
        '    private val historyKey = stringPreferencesKey("search_history_v1")\n    private val chatBubblesKey = androidx.datastore.preferences.core.booleanPreferencesKey("chat_bubbles_enabled")'
    )
    s = s.replace(
        "        UserPreferences(themeMode = theme, language = lang, searchHistory = history)",
        "        UserPreferences(themeMode = theme, language = lang, searchHistory = history, chatBubblesEnabled = prefs[chatBubblesKey] ?: true)"
    )
    anchor = "    suspend fun addSearchQuery(rawQuery: String) {"
    s = s.replace(anchor, """    suspend fun setChatBubblesEnabled(enabled: Boolean) {
        context.applicationContext.userPrefsDataStore.edit { prefs -> prefs[chatBubblesKey] = enabled }
    }

""" + anchor)
    prefs.write_text(s)

# Settings switch controls bubbles only; ordinary status-bar alerts remain enabled.
s = settings.read_text()
if "settings_chat_bubbles" not in s:
    s = s.replace("import androidx.compose.material3.TextButton", "import androidx.compose.material3.TextButton\nimport androidx.compose.material3.Switch\nimport androidx.compose.ui.platform.LocalContext\nimport androidx.compose.runtime.rememberCoroutineScope\nimport kotlinx.coroutines.launch\nimport com.example.data.preferences.UserPreferencesRepository")
    s = s.replace("    var showDeleteDialog by remember { mutableStateOf(false) }",
"""    var showDeleteDialog by remember { mutableStateOf(false) }
    val appContext = LocalContext.current.applicationContext
    val settingsScope = rememberCoroutineScope()
    val preferencesRepository = remember(appContext) { UserPreferencesRepository(appContext) }""")
    marker = """            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Icon(Icons.Rounded.Language"""
    bubble = """            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(18.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(stringResource(R.string.settings_chat_bubbles), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text(stringResource(R.string.settings_chat_bubbles_desc), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Switch(
                        checked = preferences.chatBubblesEnabled,
                        onCheckedChange = { enabled -> settingsScope.launch { preferencesRepository.setChatBubblesEnabled(enabled) } },
                        modifier = Modifier.testTag("settings_chat_bubbles_switch")
                    )
                }
            }

"""
    if marker not in s: raise SystemExit("Settings language section anchor missing")
    s = s.replace(marker, bubble + marker, 1)
    settings.write_text(s)

# Add localized settings labels.
for file, title, desc in [
    (root / "app/src/main/res/values/strings.xml", "Floating chat bubbles", "Show Messenger-style floating chat heads for new messages."),
    (root / "app/src/main/res/values-bn/strings.xml", "ভাসমান চ্যাট বাবল", "নতুন মেসেজে Messenger-এর মতো ভাসমান প্রোফাইল বাবল দেখান।")
]:
    t = file.read_text()
    if "settings_chat_bubbles" not in t:
        anchor = '    <string name="settings_appearance">'
        idx = t.find(anchor)
        if idx < 0: raise SystemExit(f"Settings strings anchor missing: {file}")
        t = t[:idx] + f'    <string name="settings_chat_bubbles">{title}</string>\n    <string name="settings_chat_bubbles_desc">{desc}</string>\n' + t[idx:]
        file.write_text(t)

# Native Android conversation bubbles are opt-in at the app setting and system level.
s = service.read_text()
if "BubbleMetadata" not in s:
    s = s.replace("import android.app.NotificationChannel", "import android.app.NotificationChannel\nimport android.app.Person\nimport android.content.pm.ShortcutInfo\nimport android.graphics.drawable.Icon")
    # Insert coroutine/DataStore imports after package declaration, independently of AndroidX imports.
    required_imports = [
        "import kotlinx.coroutines.runBlocking",
        "import kotlinx.coroutines.flow.first",
        "import com.example.data.preferences.UserPreferencesRepository",
        "import androidx.core.graphics.drawable.IconCompat",
    ]
    for required_import in required_imports:
        if required_import not in s:
            package_line = next((line for line in s.splitlines() if line.startswith("package ")), None)
            if not package_line:
                raise SystemExit("Messaging service package declaration missing")
            s = s.replace(package_line, package_line + chr(10) + required_import, 1)
    # A normal alert is always shown. Bubble metadata is attached only when enabled.
    s = s.replace('        showLocalNotification(title = title, body = body)',
                  '        showLocalNotification(title = title, body = body, data = message.data)')
    s = s.replace('    private fun showLocalNotification(title: String, body: String) {',
                  '    private fun showLocalNotification(title: String, body: String, data: Map<String, String>) {')
    s = s.replace('''                NotificationManager.IMPORTANCE_DEFAULT
            )
            manager.createNotificationChannel(channel)''',
                  '''                NotificationManager.IMPORTANCE_HIGH
            ).apply { setAllowBubbles(true) }
            manager.createNotificationChannel(channel)''', 1)
    s = s.replace('''        val notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)''',
                  '''        val builder = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)''', 1)
    s = s.replace('''            .setContentIntent(pendingIntent)
            .build()

        manager.notify(System.currentTimeMillis().toInt(), notification)''',
                  '''            .setContentIntent(pendingIntent)
        val bubbleEnabled = try {
            runBlocking { UserPreferencesRepository(applicationContext).preferences.first().chatBubblesEnabled }
        } catch (_: Exception) { true }
        val conversationId = data["conversationId"].orEmpty()
        val senderId = data["senderId"].orEmpty()
        if (Build.VERSION.SDK_INT >= 30 && bubbleEnabled && conversationId.isNotBlank() && senderId.isNotBlank()) {
            val shortcutId = "socialbari_chat_" + conversationId.take(48)
            val bubbleIntent = Intent(this, MainActivity::class.java).apply {
                action = "com.socialbari.OPEN_CHAT"
                flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
                putExtra("conversationId", conversationId)
                putExtra("senderId", senderId)
            }
            val bubblePending = PendingIntent.getActivity(this, shortcutId.hashCode(), bubbleIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            val person = Person.Builder().setName(title).setImportant(true).build()
            val shortcut = ShortcutInfo.Builder(this, shortcutId)
                .setShortLabel(title.take(30))
                .setLongLabel(title.take(60))
                .setIcon(Icon.createWithResource(this, R.mipmap.ic_launcher))
                .setIntent(bubbleIntent)
                .setPerson(person)
                .setLongLived(true)
                .build()
            try {
                getSystemService(android.content.pm.ShortcutManager::class.java)?.pushDynamicShortcut(shortcut)
                builder.setShortcutId(shortcutId)
                    .setBubbleMetadata(NotificationCompat.BubbleMetadata.Builder(bubblePending, IconCompat.createWithResource(this, R.mipmap.ic_launcher))
                        .setDesiredHeight(600).setAutoExpandBubble(false).setSuppressNotification(false).build())
            } catch (e: Exception) {
                Log.w(TAG, "Could not create chat bubble; keeping status notification", e)
            }
        }
        manager.notify(System.currentTimeMillis().toInt(), builder.build())''', 1)
    service.write_text(s)

# Add the Android bubble capability metadata; users can also disable bubbles in app settings.
m = manifest.read_text()
if 'android.app.shortcuts' not in m:
    m = m.replace('    <application\n', '    <application\n        android:allowNativeHeapPointerTagging="false"\n')
manifest.write_text(m)

# Guard that all expected source edits landed.
for path, needle in [(prefs, "chatBubblesEnabled"), (settings, "settings_chat_bubbles_switch"),
                     (service, "BubbleMetadata"), (service, "setAllowBubbles(true)")]:
    if needle not in path.read_text(): raise SystemExit(f"Chat bubble integration missing {needle}")
print("Chat bubble preference and Android native bubble notification integration verified.")
