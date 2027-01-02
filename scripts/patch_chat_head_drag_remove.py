from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/messenger/ChatHeadOverlayService.kt"
s = p.read_text(encoding="utf-8")

if "private var removeTarget: View? = null" not in s:
    anchor = "    private var bubbleBadge: TextView? = null\n"
    if anchor not in s:
        raise SystemExit("Chat-head service state anchor missing")
    s = s.replace(anchor, anchor + "    private var removeTarget: View? = null\n    private var draggingBubble = false\n", 1)

old = """        var moved = false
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
"""
new = """        var moved = false
        label.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    downX = event.rawX; downY = event.rawY
                    startX = lp.x; startY = lp.y; moved = false
                    draggingBubble = false
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - downX).toInt()
                    val dy = (event.rawY - downY).toInt()
                    if (abs(dx) > dp(5) || abs(dy) > dp(5)) {
                        moved = true
                        if (!draggingBubble) {
                            draggingBubble = true
                            showRemoveTarget()
                        }
                    }
                    val screen = resources.displayMetrics
                    val maxX = (screen.widthPixels - dp(60)).coerceAtLeast(0)
                    val maxY = (screen.heightPixels - dp(60)).coerceAtLeast(0)
                    lp.x = (startX + dx).coerceIn(0, maxX)
                    lp.y = (startY + dy).coerceIn(0, maxY)
                    try { windowManager.updateViewLayout(label, lp) } catch (_: Exception) {}
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    val shouldRemove = draggingBubble && isOverRemoveTarget(event.rawX, event.rawY)
                    if (shouldRemove) {
                        hideRemoveTarget()
                        removeBubbleAndStop()
                    } else {
                        hideRemoveTarget()
                        if (moved) snapBubbleToNearestEdge(lp, label)
                        else togglePanel()
                    }
                    draggingBubble = false
                    true
                }
                else -> true
            }
        }
"""
if "showRemoveTarget()" not in s:
    if old not in s:
        raise SystemExit("Chat-head drag touch block not found; refusing unsafe patch")
    s = s.replace(old, new, 1)

if "private fun showRemoveTarget()" not in s:
    marker = "    private fun updateUnreadBadge(targetConversationId: String, count: Int) {"
    methods = """    /** Shows the Messenger-style drop target only while the chat head is being dragged. */
    private fun showRemoveTarget() {
        if (removeTarget != null) return
        val target = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(12), dp(8), dp(12), dp(8))
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.rgb(218, 35, 55))
                setStroke(dp(2), Color.WHITE)
            }
            elevation = dp(12).toFloat()
            addView(TextView(this@ChatHeadOverlayService).apply {
                text = "×"
                textSize = 34f
                gravity = Gravity.CENTER
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE)
            }, LinearLayout.LayoutParams(dp(48), dp(42)))
            addView(TextView(this@ChatHeadOverlayService).apply {
                text = "Remove"
                textSize = 10f
                gravity = Gravity.CENTER
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE)
            })
        }
        val screen = resources.displayMetrics
        val targetLp = WindowManager.LayoutParams(
            dp(88), dp(88),
            if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            else @Suppress("DEPRECATION") WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = ((screen.widthPixels - dp(88)) / 2).coerceAtLeast(0)
            y = (screen.heightPixels - dp(112)).coerceAtLeast(dp(80))
        }
        try {
            windowManager.addView(target, targetLp)
            removeTarget = target
        } catch (_: Exception) {
            removeTarget = null
        }
    }

    private fun isOverRemoveTarget(rawX: Float, rawY: Float): Boolean {
        val target = removeTarget ?: return false
        val location = IntArray(2)
        target.getLocationOnScreen(location)
        return rawX >= location[0] && rawX <= location[0] + target.width &&
            rawY >= location[1] && rawY <= location[1] + target.height
    }

    private fun hideRemoveTarget() {
        removeTarget?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        removeTarget = null
    }

    private fun removeBubbleAndStop() {
        bubble?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        bubble = null
        bubbleBadge = null
        params = null
        stopSelf()
    }

    private fun snapBubbleToNearestEdge(lp: WindowManager.LayoutParams, view: View) {
        val screen = resources.displayMetrics
        val maxX = (screen.widthPixels - dp(60)).coerceAtLeast(0)
        val maxY = (screen.heightPixels - dp(60)).coerceAtLeast(0)
        lp.x = if (lp.x + dp(30) < screen.widthPixels / 2) 0 else maxX
        lp.y = lp.y.coerceIn(dp(24), (maxY - dp(24)).coerceAtLeast(dp(24)))
        try { windowManager.updateViewLayout(view, lp) } catch (_: Exception) {}
    }

"""
    if marker not in s:
        raise SystemExit("Chat-head unread badge insertion anchor missing")
    s = s.replace(marker, methods + marker, 1)

if "hideRemoveTarget()" not in s[s.index("override fun onDestroy()"):]:
    s = s.replace("""        panel?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        super.onDestroy()""", """        panel?.let { try { windowManager.removeView(it) } catch (_: Exception) {} }
        hideRemoveTarget()
        super.onDestroy()""", 1)

required = [
    "private fun showRemoveTarget()",
    "private fun isOverRemoveTarget(rawX: Float, rawY: Float): Boolean",
    "private fun removeBubbleAndStop()",
    "private fun snapBubbleToNearestEdge(",
    "MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL",
]
missing = [x for x in required if x not in s]
if missing:
    raise SystemExit("Chat-head drag/remove verification failed: " + ", ".join(missing))
p.write_text(s, encoding="utf-8")
print("Verified Messenger-style drag target, drop-to-remove, edge snapping and safe bubble-only removal.")
