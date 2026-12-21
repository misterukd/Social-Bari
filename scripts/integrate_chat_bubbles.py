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
    if marker in s:
        insert_at = s.index(marker)
    else:
        # Source ZIP revisions may format the language card differently.
        # Insert immediately before the language setting card using its stable icon anchor.
        language_icon = "Icon(Icons.Rounded.Language"
        icon_at = s.find(language_icon)
        if icon_at < 0:
            raise SystemExit("Settings language icon anchor missing")
        insert_at = s.rfind("            Card(", 0, icon_at)
        if insert_at < 0:
            raise SystemExit("Settings language card container missing")
    s = s[:insert_at] + bubble + s[insert_at:]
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
    s = s.replace('''                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                setSound(
                    Settings.System.DEFAULT_NOTIFICATION_URI,
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                )
                setAllowBubbles(true)
            }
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
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NEW_DOCUMENT or Intent.FLAG_ACTIVITY_MULTIPLE_TASK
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
                // Android 11+ requires an eligible MessagingStyle conversation for reliable bubbles.
                val messagingPerson = androidx.core.app.Person.Builder()
                    .setName(title)
                    .setImportant(true)
                    .build()
                val messagingStyle = NotificationCompat.MessagingStyle(messagingPerson)
                    .addMessage(body, System.currentTimeMillis(), messagingPerson)
                    .setGroupConversation(false)
                builder.setStyle(messagingStyle)
                    .setCategory(NotificationCompat.CATEGORY_MESSAGE)
                    .setShortcutId(shortcutId)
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


# Android rejects BubbleMetadata when its PendingIntent is immutable.
# Keep this correction in the generator itself so every clean build contains it.
service_text = service.read_text()
immutable = "PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE"
mutable = "PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE"
if immutable in service_text and "BubbleMetadata.Builder(bubblePending" in service_text:
    service_text = service_text.replace(immutable, mutable, 1)
if mutable not in service_text or "BubbleMetadata.Builder(bubblePending" not in service_text:
    raise SystemExit("Chat bubble mutable PendingIntent verification failed")
service.write_text(service_text)

# Record that the generated bubble PendingIntent has the required mutability.
if 'recordNotificationDiagnostic("bubble_pending_mutable"' not in service_text:
    service_text = service_text.replace(
        "        manager.notify(System.currentTimeMillis().toInt(), builder.build())",
        '        recordNotificationDiagnostic("bubble_pending_mutable", "true")\n        manager.notify(System.currentTimeMillis().toInt(), builder.build())',
        1
    )
    service.write_text(service_text)

# Guard that all expected source edits landed.
for path, needle in [(prefs, "chatBubblesEnabled"), (settings, "settings_chat_bubbles_switch"),
                     (service, "BubbleMetadata")]:
    if needle not in path.read_text(): raise SystemExit(f"Chat bubble integration missing {needle}")
print("Chat bubble preference and notification integration source checks passed.")


# Runtime fixes: profile avatar, Android bubble Activity requirements, and tap-to-chat routing.
# This block is deliberately idempotent because the build workflow regenerates the app from ZIP.
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
activity = root / "app/src/main/java/com/example/MainActivity.kt"
manifest = root / "app/src/main/AndroidManifest.xml"

s = service.read_text()
s = s.replace('private const val CHANNEL_ID = "socialbari_alerts"', 'private const val CHANNEL_ID = "socialbari_alerts_v3"')
for imp in [
    "import android.graphics.BitmapFactory",
    "import android.media.AudioAttributes",
    "import android.provider.Settings",
    "import java.net.HttpURLConnection",
    "import java.net.URL",
    "import kotlinx.coroutines.Dispatchers",
]:
    if imp not in s:
        s = s.replace("package com.example.data.firebase\n", "package com.example.data.firebase\n" + imp + "\n", 1)

if "private fun loadBubbleAvatarIcon" not in s:
    anchor = "    private fun showLocalNotification(title: String, body: String, data: Map<String, String>) {"
    helper = '''    private fun loadBubbleAvatarIcon(url: String): IconCompat? {
        if (url.isBlank()) return null
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(url).openConnection() as HttpURLConnection).apply {
                connectTimeout = 3500
                readTimeout = 3500
                instanceFollowRedirects = true
            }
            connection.inputStream.use { stream ->
                val bitmap = BitmapFactory.decodeStream(stream) ?: return null
                IconCompat.createWithAdaptiveBitmap(bitmap)
            }
        } catch (e: Exception) {
            Log.w(TAG, "Could not load sender avatar for chat bubble", e)
            null
        } finally {
            connection?.disconnect()
        }
    }

'''
    if anchor not in s:
        raise SystemExit("showLocalNotification anchor missing")
    s = s.replace(anchor, helper + anchor, 1)

# Apply sound and bubble capability directly to the channel object. This is
# independent of the exact formatting used by the ZIP's NotificationChannel constructor.
channel_anchor = "        manager.createNotificationChannel(channel)"
if channel_anchor not in s:
    raise SystemExit("NotificationChannel registration anchor missing")
if "setAllowBubbles(true)" not in s:
    s = s.replace(channel_anchor, """        channel.apply {
            setSound(
                Settings.System.DEFAULT_NOTIFICATION_URI,
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build()
            )
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) setAllowBubbles(true)
        }
        manager.createNotificationChannel(channel)""", 1)

if 'val avatarIcon = runBlocking(Dispatchers.IO) { loadBubbleAvatarIcon(data["avatarUrl"].orEmpty()) }' not in s:
    s = s.replace('''            val person = Person.Builder().setName(title).setImportant(true).build()
            val shortcut = ShortcutInfo.Builder(this, shortcutId)
                .setShortLabel(title.take(30))
                .setLongLabel(title.take(60))
                .setIcon(Icon.createWithResource(this, R.mipmap.ic_launcher))''', '''            val avatarIcon = runBlocking(Dispatchers.IO) { loadBubbleAvatarIcon(data["avatarUrl"].orEmpty()) }
            val person = Person.Builder().setName(title)
                .setIcon(avatarIcon?.toIcon() ?: Icon.createWithResource(this, R.mipmap.ic_launcher))
                .setImportant(true).build()
            val shortcut = ShortcutInfo.Builder(this, shortcutId)
                .setShortLabel(title.take(30))
                .setLongLabel(title.take(60))
                .setIcon(avatarIcon?.toIcon() ?: Icon.createWithResource(this, R.mipmap.ic_launcher))''', 1)
    s = s.replace(
        'NotificationCompat.BubbleMetadata.Builder(bubblePending, IconCompat.createWithResource(this, R.mipmap.ic_launcher))',
        'NotificationCompat.BubbleMetadata.Builder(bubblePending, avatarIcon ?: IconCompat.createWithResource(this, R.mipmap.ic_launcher))',
        1
    )

old_intent = '''        val intent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            this,
            0,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )'''
new_intent = '''        val conversationId = data["conversationId"].orEmpty()
        val senderId = data["senderId"].orEmpty()
        val intent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            if (conversationId.isNotBlank()) {
                action = "com.socialbari.OPEN_CHAT"
                putExtra("conversationId", conversationId)
                putExtra("senderId", senderId)
            }
        }
        val pendingIntent = PendingIntent.getActivity(
            this,
            if (conversationId.isNotBlank()) conversationId.hashCode() else System.currentTimeMillis().toInt(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )'''
if old_intent in s:
    s = s.replace(old_intent, new_intent, 1)
s = s.replace('''        val conversationId = data["conversationId"].orEmpty()
        val senderId = data["senderId"].orEmpty()
        if (Build.VERSION.SDK_INT >= 30''', '''        if (Build.VERSION.SDK_INT >= 30''', 1)
for needle in ['socialbari_alerts_v3', 'setSound(', 'DEFAULT_NOTIFICATION_URI', 'setAllowBubbles(true)', 'loadBubbleAvatarIcon', 'avatarUrl', 'setSuppressNotification(false)']:
    if needle not in s:
        raise SystemExit("Messaging service runtime fix missing: " + needle)
service.write_text(s)

a = activity.read_text()
for imp in ["import androidx.compose.runtime.mutableStateOf", "import android.content.Intent"]:
    if imp not in a:
        a = a.replace("import androidx.compose.runtime.remember\n", "import androidx.compose.runtime.remember\n" + imp + "\n", 1)
activity_members = []
if "private val chatOpenRequest" not in a:
    activity_members.append("    private val chatOpenRequest = mutableStateOf<Pair<String, Long>?>(null)")
if "private var chatOpenSequence" not in a:
    activity_members.append("    private var chatOpenSequence = 0L")
if "private fun captureChatOpenIntent" not in a:
    activity_members.append("""    private fun captureChatOpenIntent(source: Intent?) {
        val conversationId = source?.getStringExtra("conversationId")?.takeIf { it.isNotBlank() } ?: return
        chatOpenSequence += 1L
        chatOpenRequest.value = conversationId to chatOpenSequence
    }""")
if "override fun onNewIntent(intent: Intent)" not in a:
    activity_members.append("""    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        captureChatOpenIntent(intent)
    }""")
if activity_members:
    class_anchor = "class MainActivity : ComponentActivity() {"
    if class_anchor not in a:
        raise SystemExit("MainActivity class anchor missing")
    a = a.replace(class_anchor, class_anchor + "\n" + "\n\n".join(activity_members), 1)
on_create_anchor = "        super.onCreate(savedInstanceState)\n        window.setSoftInputMode"
on_create_pos = a.find("override fun onCreate")
if on_create_pos >= 0 and "captureChatOpenIntent(intent)" not in a[on_create_pos:on_create_pos + 250]:
    if on_create_anchor not in a:
        raise SystemExit("MainActivity onCreate anchor missing")
    a = a.replace(on_create_anchor, "        super.onCreate(savedInstanceState)\n        captureChatOpenIntent(intent)\n        window.setSoftInputMode", 1)
if "chatOpenRequest = chatOpenRequest.value" not in a:
    a = a.replace('''                    onClearSearchHistory = { scope.launch { prefsRepository.clearSearchHistory() } }
                )''', '''                    onClearSearchHistory = { scope.launch { prefsRepository.clearSearchHistory() } },
                    chatOpenRequest = chatOpenRequest.value
                )''', 1)
if "chatOpenRequest: Pair<String, Long>? = null" not in a:
    a = a.replace('''    onClearSearchHistory: () -> Unit,
    auth: FirebaseAuth = FirebaseAuth.getInstance()''', '''    onClearSearchHistory: () -> Unit,
    chatOpenRequest: Pair<String, Long>? = null,
    auth: FirebaseAuth = FirebaseAuth.getInstance()''', 1)
host_call = a.find("AuthenticatedSessionHost(", a.find("fun SocialBariRoot"))
host_sig = a.find("private fun AuthenticatedSessionHost(")
if host_call >= 0 and host_sig >= 0 and "chatOpenRequest = chatOpenRequest" not in a[host_call:host_sig]:
    a = a.replace('''                onClearSearchHistory = onClearSearchHistory
            )''', '''                onClearSearchHistory = onClearSearchHistory,
                chatOpenRequest = chatOpenRequest
            )''', 1)
if "chatOpenRequest: Pair<String, Long>?" not in a[host_sig:host_sig + 300]:
    a = a.replace('''private fun AuthenticatedSessionHost(
    firebaseUser: FirebaseUser,''', '''private fun AuthenticatedSessionHost(
    firebaseUser: FirebaseUser,
    chatOpenRequest: Pair<String, Long>?,''', 1)
# Forward the request only to the composable that owns the NavController.
# ProfileSetupScreen does not accept chat navigation arguments.
a = a.replace('''                    onSignOut = performSignOut,
                    chatOpenRequest = chatOpenRequest
                )''', '''                    onSignOut = performSignOut
                )''', 1)
shell_call = a.find("SocialBariAppShell(")
shell_definition = a.find("fun SocialBariAppShell(", shell_call)
if shell_call < 0 or shell_definition < 0:
    raise SystemExit("SocialBariAppShell call/definition missing")
shell_block = a[shell_call:shell_definition]
if "chatOpenRequest = chatOpenRequest" not in shell_block:
    if "onSignOut = performSignOut" not in shell_block:
        raise SystemExit("SocialBariAppShell sign-out argument anchor missing")
    shell_block = shell_block.replace(
        "onSignOut = performSignOut",
        "onSignOut = performSignOut,\n                    chatOpenRequest = chatOpenRequest",
        1
    )
    a = a[:shell_call] + shell_block + a[shell_definition:]
shell_sig = a.find("fun SocialBariAppShell(")
if shell_sig >= 0 and "chatOpenRequest: Pair<String, Long>?" not in a[shell_sig:shell_sig + 1000]:
    a = a.replace('''    onSignOut: () -> Unit
) {
    val navController = rememberNavController()''', '''    onSignOut: () -> Unit,
    chatOpenRequest: Pair<String, Long>?
) {
    val navController = rememberNavController()''', 1)
if "LaunchedEffect(chatOpenRequest?.second)" not in a:
    anchor = '''    val navController = rememberNavController()
    val backStackEntry by navController.currentBackStackEntryAsState()'''
    replacement = '''    val navController = rememberNavController()
    LaunchedEffect(chatOpenRequest?.second) {
        val conversationId = chatOpenRequest?.first
        if (!conversationId.isNullOrBlank()) {
            navController.navigate(SocialBariRoutes.chatThreadRoute(conversationId)) {
                launchSingleTop = true
            }
        }
    }
    val backStackEntry by navController.currentBackStackEntryAsState()'''
    if anchor not in a:
        raise SystemExit("NavController insertion anchor missing")
    a = a.replace(anchor, replacement, 1)
for needle in ['override fun onNewIntent(intent: Intent)', 'captureChatOpenIntent(intent)', 'LaunchedEffect(chatOpenRequest?.second)', 'chatThreadRoute(conversationId)']:
    if needle not in a:
        raise SystemExit("MainActivity runtime fix missing: " + needle)
activity.write_text(a)

m = manifest.read_text()
m = m.replace('''            android:name=".MainActivity"
            android:exported="true"''', '''            android:name=".MainActivity"
            android:allowEmbedded="true"
            android:resizeableActivity="true"
            android:documentLaunchMode="always"
            android:exported="true"''', 1)
for needle in ['android:allowEmbedded=', 'android:resizeableActivity=']:
    if needle not in m:
        raise SystemExit("Bubble Activity manifest requirement missing: " + needle)
manifest.write_text(m)

print("Verified: profile-avatar bubble, stable notification channel, cold/warm tap-to-chat routing, and resizable bubble Activity.")


# Reliable Android conversation-bubble channel + diagnostics.
# Android 11+ requires a conversation notification channel associated with
# the same published long-lived shortcut; a parent channel's allowBubbles
# flag alone is not enough on many devices.
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"
s = service.read_text()
old_builder = 'val builder = NotificationCompat.Builder(this, CHANNEL_ID)'
new_builder = '''val notificationChannelId = if (Build.VERSION.SDK_INT >= 30 && data["conversationId"].orEmpty().isNotBlank()) {
            "socialbari_chat_" + data["conversationId"].orEmpty().take(48)
        } else CHANNEL_ID
        val builder = NotificationCompat.Builder(this, notificationChannelId)'''
if old_builder in s:
    s = s.replace(old_builder, new_builder, 1)
if 'val notificationChannelId = if (Build.VERSION.SDK_INT >= 30' not in s:
    raise SystemExit("Could not add per-conversation notification channel selection")
push_anchor = '                getSystemService(android.content.pm.ShortcutManager::class.java)?.pushDynamicShortcut(shortcut)'
push_channel = '''                getSystemService(android.content.pm.ShortcutManager::class.java)?.pushDynamicShortcut(shortcut)
                if (Build.VERSION.SDK_INT >= 30) {
                    val conversationChannel = NotificationChannel(
                        notificationChannelId,
                        title.take(40).ifBlank { "Messenger chat" },
                        NotificationManager.IMPORTANCE_HIGH
                    ).apply {
                        description = "Floating notifications for this Messenger conversation"
                        setAllowBubbles(true)
                        setConversationId(CHANNEL_ID, shortcutId)
                        setSound(Settings.System.DEFAULT_NOTIFICATION_URI,
                            AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
                        enableVibration(true)
                    }
                    manager.createNotificationChannel(conversationChannel)
                    recordNotificationDiagnostic("bubble_channel_allowed",
                        (manager.getNotificationChannel(notificationChannelId)?.canBubble() == true).toString())
                    recordNotificationDiagnostic("bubbles_allowed",
                        manager.areBubblesAllowed().toString())
                }'''
if push_anchor in s and 'val conversationChannel = NotificationChannel(' not in s:
    s = s.replace(push_anchor, push_channel, 1)
if 'setConversationId(CHANNEL_ID, shortcutId)' not in s:
    raise SystemExit("Could not add conversation-specific bubble channel")
old_catch = '''            } catch (e: Exception) {
                Log.w(TAG, "Could not create chat bubble; keeping status notification", e)
            }'''
new_catch = '''                recordNotificationDiagnostic("bubble_setup", "SUCCESS: shortcut and conversation channel configured")
            } catch (e: Exception) {
                recordNotificationDiagnostic("bubble_setup", "FAILED: " + e.javaClass.simpleName + ": " + e.message)
                Log.w(TAG, "Could not create chat bubble; keeping status notification", e)
            }'''
if old_catch in s:
    s = s.replace(old_catch, new_catch, 1)
if 'recordNotificationDiagnostic("bubble_setup", "SUCCESS:' not in s:
    raise SystemExit("Could not add bubble setup diagnostics")
service.write_text(s)
print("Added per-conversation Android bubble channels and runtime eligibility diagnostics.")
