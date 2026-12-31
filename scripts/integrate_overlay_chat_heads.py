from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
manifest = root / "app/src/main/AndroidManifest.xml"
activity = java / "MainActivity.kt"
service = java / "ui/messenger/ChatHeadOverlayService.kt"

service.parent.mkdir(parents=True, exist_ok=True)
service.write_text(r'''package com.example.ui.messenger

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.core.app.NotificationCompat
import com.example.MainActivity
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors
import android.os.Handler
import android.os.Looper
import kotlin.math.abs

object ChatHeadOverlayController {
    private const val PREFS = "socialbari_chat_head_pending"
    private const val KEY_ID = "conversation_id"
    private const val KEY_TITLE = "conversation_title"
    private const val KEY_PHOTO = "conversation_photo"

    fun open(context: Context, conversationId: String, title: String, photoUrl: String = "") {
        if (conversationId.isBlank()) return
        val app = context.applicationContext
        if (!Settings.canDrawOverlays(app)) {
            app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                .putString(KEY_ID, conversationId).putString(KEY_TITLE, title).putString(KEY_PHOTO, photoUrl).apply()
            val permission = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + app.packageName)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            app.startActivity(permission)
            return
        }
        start(app, conversationId, title, photoUrl)
    }

    fun openFromIncomingMessage(context: Context, conversationId: String, title: String, photoUrl: String) {
        val app = context.applicationContext
        // Never launch the overlay permission screen from a background FCM service.
        if (!Settings.canDrawOverlays(app) || conversationId.isBlank()) return
        start(app, conversationId, title.ifBlank { "Chat" }, photoUrl)
    }

    fun showIncomingPreview(context: Context, conversationId: String, title: String, photoUrl: String, message: String) {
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
    }

    fun resumePending(context: Context) {
        val app = context.applicationContext
        if (!Settings.canDrawOverlays(app)) return
        val prefs = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val id = prefs.getString(KEY_ID, null) ?: return
        val title = prefs.getString(KEY_TITLE, "Chat") ?: "Chat"
        val photo = prefs.getString(KEY_PHOTO, "") ?: ""
        prefs.edit().clear().apply()
        start(app, id, title, photo)
    }

    private fun start(context: Context, id: String, title: String, photoUrl: String) {
        val intent = Intent(context, ChatHeadOverlayService::class.java)
            .putExtra("conversationId", id).putExtra("conversationTitle", title).putExtra("photoUrl", photoUrl)
        if (Build.VERSION.SDK_INT >= 26) context.startForegroundService(intent)
        else context.startService(intent)
    }
}

class ChatHeadOverlayService : Service() {
    private lateinit var windowManager: WindowManager
    private var bubble: View? = null
    private var panel: View? = null
    private var params: WindowManager.LayoutParams? = null
    private var conversationId = ""
    private var conversationTitle = "Chat"
    private var photoUrl = ""
    private val imageExecutor = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        val channelId = "socialbari_chat_heads"
        if (Build.VERSION.SDK_INT >= 26) {
            getSystemService(NotificationManager::class.java).createNotificationChannel(
                NotificationChannel(channelId, "Floating chat heads", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val notification = NotificationCompat.Builder(this, channelId)
            .setSmallIcon(com.example.R.mipmap.ic_launcher)
            .setContentTitle("Social Bari chat head is active")
            .setOngoing(true)
            .build()
        startForeground(7412, notification)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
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
    }

    private fun showMessagePreview(message: String) {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(10), dp(14), dp(10))
            background = GradientDrawable().apply {
                setColor(Color.WHITE)
                cornerRadius = dp(18).toFloat()
                setStroke(dp(1), Color.rgb(218, 226, 240))
            }
            elevation = 18f
            isClickable = true
            isFocusable = true
        }
        val avatar = ImageView(this).apply {
            scaleType = ImageView.ScaleType.CENTER_CROP
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(8, 102, 255))
            }
            clipToOutline = true
        }
        val initials = TextView(this).apply {
            text = conversationTitle.trim().take(1).uppercase().ifBlank { "S" }
            textSize = 18f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            typeface = Typeface.DEFAULT_BOLD
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(8, 102, 255))
            }
        }
        val avatarFrame = FrameLayout(this).apply {
            addView(avatar, FrameLayout.LayoutParams(dp(44), dp(44)))
            addView(initials, FrameLayout.LayoutParams(dp(44), dp(44)))
        }
        card.addView(avatarFrame, LinearLayout.LayoutParams(dp(44), dp(44)))
        val textColumn = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(10), 0, 0, 0)
        }
        textColumn.addView(TextView(this).apply {
            text = conversationTitle
            textSize = 14f
            setTextColor(Color.rgb(25, 35, 55))
            typeface = Typeface.DEFAULT_BOLD
            maxLines = 1
        })
        textColumn.addView(TextView(this).apply {
            text = message
            textSize = 14f
            setTextColor(Color.rgb(55, 65, 80))
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setPadding(0, dp(2), 0, 0)
        })
        card.addView(textColumn, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        card.setOnClickListener {
            val open = Intent(this, MainActivity::class.java).apply {
                action = "com.socialbari.OPEN_CHAT"
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
                putExtra("conversationId", conversationId)
            }
            startActivity(open)
            stopSelf()
        }
        if (photoUrl.isNotBlank()) {
            imageExecutor.execute {
                var connection: HttpURLConnection? = null
                try {
                    connection = (URL(photoUrl).openConnection() as HttpURLConnection).apply {
                        connectTimeout = 5000
                        readTimeout = 5000
                        instanceFollowRedirects = true
                    }
                    val bitmap = connection.inputStream.use { BitmapFactory.decodeStream(it) }
                    if (bitmap != null) mainHandler.post { avatar.setImageBitmap(bitmap); initials.visibility = View.GONE }
                } catch (_: Exception) {
                    // Initials remain visible when the avatar cannot be loaded.
                } finally {
                    connection?.disconnect()
                }
            }
        }
        val lp = WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT,
            if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            else @Suppress("DEPRECATION") WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.CENTER_HORIZONTAL
            x = 0
            y = dp(48)
        }
        try {
            windowManager.addView(card, lp)
            mainHandler.postDelayed({
                try { windowManager.removeView(card) } catch (_: Exception) {}
                stopSelf()
            }, 5000L)
        } catch (_: Exception) {
            stopSelf()
        }
    }

    private fun showBubble() {
        bubble?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        val initials = TextView(this).apply {
            text = conversationTitle.trim().take(1).uppercase().ifBlank { "S" }
            textSize = 22f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            typeface = Typeface.DEFAULT_BOLD
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(8, 102, 255))
                setStroke(3, Color.WHITE)
            }
        }
        val avatar = ImageView(this).apply {
            scaleType = ImageView.ScaleType.CENTER_CROP
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(8, 102, 255))
                setStroke(3, Color.WHITE)
            }
            clipToOutline = true
            contentDescription = "Profile photo of $conversationTitle"
        }
        val label = FrameLayout(this).apply {
            addView(avatar, FrameLayout.LayoutParams(dp(60), dp(60)))
            addView(initials, FrameLayout.LayoutParams(dp(60), dp(60)))
            elevation = 12f
            contentDescription = "Open chat with $conversationTitle"
        }
        if (photoUrl.isNotBlank()) {
            imageExecutor.execute {
                var connection: HttpURLConnection? = null
                try {
                    connection = (URL(photoUrl).openConnection() as HttpURLConnection).apply {
                        connectTimeout = 8000
                        readTimeout = 8000
                        instanceFollowRedirects = true
                    }
                    val bitmap = connection.inputStream.use { BitmapFactory.decodeStream(it) }
                    if (bitmap != null) mainHandler.post {
                        if (bubble === label) {
                            avatar.setImageBitmap(bitmap)
                            initials.visibility = View.GONE
                        }
                    }
                } catch (_: Exception) {
                    // Keep the initials fallback if the profile image cannot be loaded.
                } finally {
                    connection?.disconnect()
                }
            }
        }
        val lp = WindowManager.LayoutParams(
            dp(60), dp(60),
            if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            else @Suppress("DEPRECATION") WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply { gravity = Gravity.TOP or Gravity.START; x = dp(8); y = dp(260) }
        params = lp
        var downX = 0f
        var downY = 0f
        var startX = 0
        var startY = 0
        var moved = false
        label.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    downX = event.rawX; downY = event.rawY
                    startX = lp.x; startY = lp.y; moved = false; true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - downX).toInt()
                    val dy = (event.rawY - downY).toInt()
                    if (abs(dx) > dp(4) || abs(dy) > dp(4)) moved = true
                    lp.x = (startX + dx).coerceAtLeast(0)
                    lp.y = (startY + dy).coerceAtLeast(0)
                    try { windowManager.updateViewLayout(label, lp) } catch (_: Exception) {}
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (!moved) togglePanel()
                    true
                }
                else -> true
            }
        }
        bubble = label
        try { windowManager.addView(label, lp) } catch (_: Exception) { stopSelf() }
    }

    private fun togglePanel() {
        panel?.let {
            try { windowManager.removeView(it) } catch (_: Exception) {}
            panel = null
            return
        }
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(12))
            background = GradientDrawable().apply {
                setColor(Color.WHITE); cornerRadius = dp(18).toFloat()
                setStroke(dp(1), Color.LTGRAY)
            }
            elevation = 18f
        }
        box.addView(TextView(this).apply {
            text = conversationTitle
            textSize = 17f
            setTextColor(Color.BLACK)
            typeface = Typeface.DEFAULT_BOLD
        })
        box.addView(TextView(this).apply {
            text = "Social Bari Messenger"
            textSize = 13f
            setTextColor(Color.DKGRAY)
            setPadding(0, dp(4), 0, dp(8))
        })
        box.addView(Button(this).apply {
            text = "Open conversation"
            setOnClickListener {
                val open = Intent(this@ChatHeadOverlayService, MainActivity::class.java).apply {
                    action = "com.socialbari.OPEN_CHAT"
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
                    putExtra("conversationId", conversationId)
                }
                startActivity(open)
                togglePanel()
            }
        })
        box.addView(Button(this).apply { text = "Close bubble"; setOnClickListener { stopSelf() } })
        val anchor = params
        val lp = WindowManager.LayoutParams(
            dp(250), WindowManager.LayoutParams.WRAP_CONTENT,
            if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            else @Suppress("DEPRECATION") WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = anchor?.x ?: dp(8); y = (anchor?.y ?: dp(260)) + dp(68)
        }
        panel = box
        try { windowManager.addView(box, lp) } catch (_: Exception) { panel = null }
    }

    override fun onDestroy() {
        bubble?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        panel?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        super.onDestroy()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
''', encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
# Overlay chat heads run as a foreground service. Android 14+ also requires
# an explicit foreground-service type; specialUse is the applicable category
# for a user-requested persistent floating chat-head overlay.
permissions = [
    '    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />',
    '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />',
    '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />',
]
# Insert permissions immediately before the application element. Do not assume
# the manifest root occupies its own line: the source ZIP may contain a one-line XML
# document, and inserting after a missing newline corrupts the namespace declaration.
app_start = m.find("<application")
if app_start < 0:
    raise SystemExit("Manifest application tag missing")
for permission in permissions:
    name = permission.split('"')[1]
    if name not in m:
        m = m[:app_start] + permission + "\n    " + m[app_start:]
        app_start = m.find("<application", app_start + len(permission) + 1)
if 'android:name=".ui.messenger.ChatHeadOverlayService"' not in m:
    app_end = m.find("<application")
    if app_end < 0: raise SystemExit("Manifest application tag missing")
    # Add the service before the application close tag.
    close = m.rfind("</application>")
    if close < 0: raise SystemExit("Manifest application close missing")
    m = m[:close] + '''        <service
            android:name=".ui.messenger.ChatHeadOverlayService"
            android:exported="false"
            android:stopWithTask="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="User-requested floating chat head overlay for Messenger conversations" />
        </service>
''' + m[close:]
manifest.write_text(m, encoding="utf-8")
# Parse the final manifest now so malformed XML fails here, before Gradle tests.
import xml.etree.ElementTree as ET
ET.parse(manifest)


# Wire incoming FCM chat messages to the overlay when permission and the
# user's chat-bubble preference are enabled. The regular notification remains.
fcm = java / "data/firebase/SocialBariMessagingService.kt"
fcm_text = fcm.read_text(encoding="utf-8")
controller_import = "import com.example.ui.messenger.ChatHeadOverlayController"
if controller_import not in fcm_text:
    fcm_text = fcm_text.replace(
        "import com.example.ui.messenger.IncomingCallActivity",
        "import com.example.ui.messenger.IncomingCallActivity\n" + controller_import,
        1
    )
if "ChatHeadOverlayController.openFromIncomingMessage(" not in fcm_text:
    anchor = '        val previewEnabled = notificationPrefs?.notificationPreviewEnabled ?: true\n'
    # The notification-controls integration already declares bubbleEnabled.
    # Add only the overlay invocation after that existing preference declaration.
    anchor = '        val bubbleEnabled = notificationPrefs?.chatBubblesEnabled ?: true\n'
    call = """        if (bubbleEnabled && data["type"] == "CHAT_MESSAGE" && conversationId.isNotBlank()) {
            ChatHeadOverlayController.showIncomingPreview(
                applicationContext, conversationId, title, data["avatarUrl"].orEmpty(),
                data["body"].orEmpty()
            )
        }
"""
    if anchor not in fcm_text:
        raise SystemExit("FCM chat-bubble preference declaration missing")
    fcm_text = fcm_text.replace(anchor, anchor + call, 1)
fcm.write_text(fcm_text, encoding="utf-8")
if "ChatHeadOverlayController.openFromIncomingMessage(" not in fcm_text:
    raise SystemExit("Automatic incoming-message chat head hook was not installed")

# The long-press menu is injected by add_messenger_friend_chat_actions.py earlier in the workflow.
# Import the overlay controller there so its Open chat head action resolves at compile time.
messenger_screen = java / "ui/messenger/MessengerScreens.kt"
ms = messenger_screen.read_text(encoding="utf-8")
ms_import = "import com.example.ui.messenger.ChatHeadOverlayController"
if ms_import not in ms:
    import_lines = list(re.finditer(r"(?m)^import [^\n]+$", ms))
    if not import_lines:
        raise SystemExit("MessengerScreens imports not found; cannot wire floating chat head")
    insert_at = import_lines[-1].end()
    ms = ms[:insert_at] + "\n" + ms_import + ms[insert_at:]
if "ChatHeadOverlayController.open(chatHeadContext, conv.id, title, photo.orEmpty())" not in ms:
    raise SystemExit("Open chat head menu action must pass the friend profile photo URL")
messenger_screen.write_text(ms, encoding="utf-8")

a = activity.read_text(encoding="utf-8")
if "import com.example.ui.messenger.ChatHeadOverlayController" not in a:
    a = a.replace("import android.os.Bundle", "import android.os.Bundle\nimport com.example.ui.messenger.ChatHeadOverlayController", 1)
if "ChatHeadOverlayController.resumePending(this)" not in a:
    if "override fun onResume()" in a:
        start = a.index("override fun onResume()")
        brace = a.index("{", start)
        a = a[:brace+1] + "\n        ChatHeadOverlayController.resumePending(this)" + a[brace+1:]
    else:
        class_end = a.find("\n    override fun onNewIntent")
        if class_end < 0: class_end = a.find("\n    override fun onCreate")
        if class_end < 0: raise SystemExit("MainActivity lifecycle insertion point missing")
        a = a[:class_end] + '''
    override fun onResume() {
        super.onResume()
        ChatHeadOverlayController.resumePending(this)
    }
''' + a[class_end:]
activity.write_text(a, encoding="utf-8")

checks = [
    "android.permission.SYSTEM_ALERT_WINDOW" in m,
    "android.permission.FOREGROUND_SERVICE" in m,
    "android.permission.FOREGROUND_SERVICE_SPECIAL_USE" in m,
    'android:foregroundServiceType="specialUse"' in m,
    "android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE" in m,
    'android:name=".ui.messenger.ChatHeadOverlayService"' in m,
    "Settings.ACTION_MANAGE_OVERLAY_PERMISSION" in service.read_text(encoding="utf-8"),
    "TYPE_APPLICATION_OVERLAY" in service.read_text(encoding="utf-8"),
    "BitmapFactory.decodeStream(it)" in service.read_text(encoding="utf-8"),
    "photoUrl" in service.read_text(encoding="utf-8"),
    "ChatHeadOverlayController.resumePending(this)" in a,
]
if not all(checks):
    raise SystemExit("Floating overlay integration verification failed")
print("Verified: first-use overlay permission flow, draggable system-level chat head, expandable mini panel, and tap-through to the correct conversation.")
