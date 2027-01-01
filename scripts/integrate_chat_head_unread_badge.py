from pathlib import Path
import sys

root = Path(sys.argv[1])
service = root / "app/src/main/java/com/example/ui/messenger/ChatHeadOverlayService.kt"
s = service.read_text(encoding="utf-8")

old = '''    fun showIncomingPreview(context: Context, conversationId: String, title: String, photoUrl: String, message: String) {
        val app = context.applicationContext
        // Show only when overlay permission is already granted; never open Settings in background.
        if (!Settings.canDrawOverlays(app) || conversationId.isBlank() || message.isBlank()) return
        val intent = Intent(app, ChatHeadOverlayService::class.java)
            .putExtra("conversationId", conversationId)
            .putExtra("conversationTitle", title.ifBlank { "Chat" })
            .putExtra("photoUrl", photoUrl)
            .putExtra("messagePreview", message)
            .putExtra("showMessagePreview", true)
        if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
    }'''
new = '''    private const val UNREAD_PREFS = "socialbari_chat_head_unread"
    private fun unreadKey(conversationId: String) = "unread:" + conversationId

    fun unreadCount(context: Context, conversationId: String): Int =
        context.applicationContext.getSharedPreferences(UNREAD_PREFS, Context.MODE_PRIVATE)
            .getInt(unreadKey(conversationId), 0)

    fun clearUnread(context: Context, conversationId: String) {
        context.applicationContext.getSharedPreferences(UNREAD_PREFS, Context.MODE_PRIVATE)
            .edit().remove(unreadKey(conversationId)).apply()
    }

    fun showIncomingPreview(context: Context, conversationId: String, title: String, photoUrl: String, message: String) {
        val app = context.applicationContext
        // Count only incoming messages eligible for the user's enabled overlay bubble.
        if (!Settings.canDrawOverlays(app) || conversationId.isBlank() || message.isBlank()) return
        val prefs = app.getSharedPreferences(UNREAD_PREFS, Context.MODE_PRIVATE)
        val key = unreadKey(conversationId)
        val unread = prefs.getInt(key, 0) + 1
        prefs.edit().putInt(key, unread).apply()
        val intent = Intent(app, ChatHeadOverlayService::class.java)
            .putExtra("conversationId", conversationId)
            .putExtra("conversationTitle", title.ifBlank { "Chat" })
            .putExtra("photoUrl", photoUrl)
            .putExtra("messagePreview", message)
            .putExtra("unreadCount", unread)
            .putExtra("showMessagePreview", true)
        if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(intent) else app.startService(intent)
    }'''
if old not in s:
    raise SystemExit("Incoming preview controller block not found")
s = s.replace(old, new, 1)

s = s.replace('''    private var conversationId = ""
    private var conversationTitle = "Chat"
    private var photoUrl = ""
    private val imageExecutor''', '''    private var conversationId = ""
    private var conversationTitle = "Chat"
    private var photoUrl = ""
    private var bubbleConversationId = ""
    private var bubbleBadge: TextView? = null
    private val imageExecutor''', 1)

old_start = '''    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        conversationId = intent?.getStringExtra("conversationId").orEmpty()
        conversationTitle = intent?.getStringExtra("conversationTitle")?.ifBlank { "Chat" } ?: "Chat"
        photoUrl = intent?.getStringExtra("photoUrl").orEmpty()
        if (conversationId.isNotBlank() && Settings.canDrawOverlays(this)) {
            if (intent?.getBooleanExtra("showMessagePreview", false) == true) {
                showMessagePreview(intent.getStringExtra("messagePreview").orEmpty())
            } else {
                showBubble()
            }
        } else {
            stopSelf()
        }
        return START_NOT_STICKY
    }'''
new_start = '''    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val incomingId = intent?.getStringExtra("conversationId").orEmpty()
        val incomingTitle = intent?.getStringExtra("conversationTitle")?.ifBlank { "Chat" } ?: "Chat"
        val incomingPhoto = intent?.getStringExtra("photoUrl").orEmpty()
        if (incomingId.isNotBlank() && Settings.canDrawOverlays(this)) {
            if (intent?.getBooleanExtra("showMessagePreview", false) == true) {
                conversationId = incomingId
                conversationTitle = incomingTitle
                photoUrl = incomingPhoto
                val count = intent.getIntExtra("unreadCount", ChatHeadOverlayController.unreadCount(this, incomingId))
                updateUnreadBadge(incomingId, count)
                // Create/update the persistent bubble first; the preview is an additional five-second card.
                showBubble()
                showMessagePreview(incomingId, incomingTitle, incomingPhoto, intent.getStringExtra("messagePreview").orEmpty())
            } else {
                conversationId = incomingId
                conversationTitle = incomingTitle
                photoUrl = incomingPhoto
                showBubble()
            }
        } else {
            stopSelf()
        }
        return START_NOT_STICKY
    }'''
if old_start not in s:
    raise SystemExit("Overlay service onStartCommand block not found")
s = s.replace(old_start, new_start, 1)

s = s.replace('''    private fun showMessagePreview(message: String) {
        val card = LinearLayout(this).apply {''', '''    private fun showMessagePreview(incomingId: String, incomingTitle: String, incomingPhoto: String, message: String) {
        val card = LinearLayout(this).apply {''', 1)
# Only the preview method's first references occur before showBubble().
preview_start = s.index("    private fun showMessagePreview(")
bubble_start = s.index("    private fun showBubble()", preview_start)
preview = s[preview_start:bubble_start]
preview = preview.replace('text = conversationTitle.trim().take(1)', 'text = incomingTitle.trim().take(1)')
preview = preview.replace('text = conversationTitle\n', 'text = incomingTitle\n')
preview = preview.replace('if (photoUrl.isNotBlank())', 'if (incomingPhoto.isNotBlank())')
preview = preview.replace('(URL(photoUrl).openConnection()', '(URL(incomingPhoto).openConnection()')
preview = preview.replace('putExtra("conversationId", conversationId)', 'putExtra("conversationId", incomingId)')
preview = preview.replace('''            startActivity(open)
            stopSelf()
        }''', '''            ChatHeadOverlayController.clearUnread(this, incomingId)
            updateUnreadBadge(incomingId, 0)
            startActivity(open)
            if (bubble == null) stopSelf()
        }''', 1)
preview = preview.replace('''                stopSelf()
            }, 5000L)''', '''                if (bubble == null) stopSelf()
            }, 5000L)''', 1)
s = s[:preview_start] + preview + s[bubble_start:]

# Remember which conversation the persistent bubble represents, then attach a red count badge.
s = s.replace('''        val label = FrameLayout(this).apply {
            addView(avatar, FrameLayout.LayoutParams(dp(60), dp(60)))
            addView(initials, FrameLayout.LayoutParams(dp(60), dp(60)))
            elevation = 12f
            contentDescription = "Open chat with $conversationTitle"
        }
        if (photoUrl.isNotBlank()) {''', '''        val label = FrameLayout(this).apply {
            addView(avatar, FrameLayout.LayoutParams(dp(60), dp(60)))
            addView(initials, FrameLayout.LayoutParams(dp(60), dp(60)))
            elevation = 12f
            contentDescription = "Open chat with $conversationTitle"
        }
        bubbleConversationId = conversationId
        val countBadge = TextView(this).apply {
            textSize = 11f
            setTextColor(Color.WHITE)
            typeface = Typeface.DEFAULT_BOLD
            gravity = Gravity.CENTER
            setPadding(dp(4), 0, dp(4), 0)
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(230, 35, 55))
                setStroke(dp(2), Color.WHITE)
            }
            minWidth = dp(21)
            minHeight = dp(21)
        }
        bubbleBadge = countBadge
        label.addView(countBadge, FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.WRAP_CONTENT, dp(21), Gravity.TOP or Gravity.END
        ))
        updateUnreadBadge(conversationId, ChatHeadOverlayController.unreadCount(this, conversationId))
        if (photoUrl.isNotBlank()) {''', 1)

# Add the badge update/read helpers before the mini-panel implementation.
anchor = "    private fun togglePanel() {"
helpers = '''    private fun updateUnreadBadge(targetConversationId: String, count: Int) {
        if (bubbleConversationId != targetConversationId) return
        val badge = bubbleBadge ?: return
        badge.text = if (count > 99) "99+" else count.toString()
        badge.visibility = if (count > 0) View.VISIBLE else View.GONE
        bubble?.contentDescription = if (count > 0)
            "Open chat with $conversationTitle, $count unread messages"
        else "Open chat with $conversationTitle"
    }

    private fun markBubbleConversationRead() {
        val id = bubbleConversationId
        if (id.isBlank()) return
        ChatHeadOverlayController.clearUnread(this, id)
        updateUnreadBadge(id, 0)
    }

'''
if anchor not in s:
    raise SystemExit("Mini panel insertion anchor missing")
s = s.replace(anchor, helpers + anchor, 1)

# Clear the count only when the user explicitly opens the actual conversation.
s = s.replace('''            setOnClickListener {
                val open = Intent(this@ChatHeadOverlayService, MainActivity::class.java).apply {''', '''            setOnClickListener {
                markBubbleConversationRead()
                val open = Intent(this@ChatHeadOverlayService, MainActivity::class.java).apply {''', 1)

for needle in [
    'private const val UNREAD_PREFS = "socialbari_chat_head_unread"',
    'val unread = prefs.getInt(key, 0) + 1',
    '.putExtra("unreadCount", unread)',
    'private var bubbleConversationId = ""',
    'private fun updateUnreadBadge(',
    'Gravity.TOP or Gravity.END',
    'markBubbleConversationRead()',
    'if (bubble == null) stopSelf()',
]:
    if needle not in s:
        raise SystemExit("Unread badge integration check failed: " + needle)

service.write_text(s, encoding="utf-8")
print("PASS: persistent unread counter, red chat-head badge, count clear on opening conversation, and preview does not stop an existing chat-head service.")
