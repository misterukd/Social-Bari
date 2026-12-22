from pathlib import Path
import re

root = Path("source/socialbari_work")
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
service = root / "app/src/main/java/com/example/data/firebase/SocialBariMessagingService.kt"

# Delivered is recorded by the receiving device's FCM service. Opening the chat
# remains the separate action that records Seen/readByIds.
svc = service.read_text()
if 'private fun recordMessageDelivered(messageId: String)' not in svc:
    anchor = '''    override fun onMessageReceived(message: RemoteMessage) {
'''
    method = '''    private fun recordMessageDelivered(messageId: String) {
        val uid = FirebaseAuth.getInstance().currentUser?.uid ?: return
        if (messageId.isBlank()) return
        serviceScope.launch {
            try {
                FirebaseFirestore.getInstance().collection("messages").document(messageId).update(
                    mapOf(
                        "deliveredToIds" to FieldValue.arrayUnion(uid),
                        "updatedAt" to FieldValue.serverTimestamp()
                    )
                ).await()
                recordNotificationDiagnostic("message_delivered", "SUCCESS: " + messageId.take(80))
            } catch (e: Exception) {
                Log.w(TAG, "Could not record delivered receipt", e)
                recordNotificationDiagnostic("message_delivered", "FAILED: " + e.javaClass.simpleName)
            }
        }
    }

'''
    if anchor not in svc:
        raise SystemExit("FCM onMessageReceived anchor missing")
    svc = svc.replace(anchor, method + anchor, 1)
    anchor = '''        recordNotificationDiagnostic("fcm_received", "YES: type=" + message.data["type"] + "; keys=" + message.data.keys)
'''
    replacement = anchor + '''        if (message.data["type"] == "CHAT_MESSAGE") {
            recordMessageDelivered(message.data["messageId"].orEmpty())
        }
'''
    if anchor not in svc:
        raise SystemExit("FCM receipt invocation anchor missing")
    svc = svc.replace(anchor, replacement, 1)
    service.write_text(svc)

# Show explicit Sent / Delivered / Seen labels on outgoing messages.
ui = screen.read_text()
old = '''                                                if (isMine) {
                                                    val readByOther = msg.readByIds.any { it != currentProfile.userId }
                                                    Icon(
                                                        imageVector = if (readByOther) Icons.Rounded.DoneAll else Icons.Rounded.Done,
                                                        contentDescription = if (readByOther) "Read" else "Sent",
                                                        modifier = Modifier.size(14.dp),
                                                        tint = MaterialTheme.colorScheme.onPrimary
                                                    )
                                                }'''
new = '''                                                if (isMine) {
                                                    val otherUserId = msg.participantIds.firstOrNull { it != currentProfile.userId }
                                                    val receiptLabel = when {
                                                        otherUserId != null && otherUserId in msg.readByIds -> "Seen"
                                                        otherUserId != null && otherUserId in msg.deliveredToIds -> "Delivered"
                                                        else -> "Sent"
                                                    }
                                                    Icon(
                                                        imageVector = if (receiptLabel == "Seen") Icons.Rounded.DoneAll else Icons.Rounded.Done,
                                                        contentDescription = receiptLabel,
                                                        modifier = Modifier.size(14.dp),
                                                        tint = MaterialTheme.colorScheme.onPrimary
                                                    )
                                                    Text(
                                                        text = receiptLabel,
                                                        style = MaterialTheme.typography.labelSmall,
                                                        color = MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.88f)
                                                    )
                                                }'''
if old in ui:
    ui = ui.replace(old, new, 1)
elif 'val receiptLabel = when {' not in ui:
    raise SystemExit("Outgoing message receipt UI anchor missing")

# Replace the static typing label with a Facebook-style animated three-dot indicator.
old = '''                        if (typingOthers.isNotEmpty()) {
                            Text(
                                text = stringResource(R.string.chat_typing_indicator),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.primary
                            )
                        } else if (conv?.type == "DIRECT" && isMessengerUserOnline(peer)) {'''
new = '''                        if (typingOthers.isNotEmpty()) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                Text(
                                    text = stringResource(R.string.chat_typing_indicator),
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.primary
                                )
                                MessengerTypingDots()
                            }
                        } else if (conv?.type == "DIRECT" && isMessengerUserOnline(peer)) {'''
if old in ui:
    ui = ui.replace(old, new, 1)
elif 'MessengerTypingDots()' not in ui:
    raise SystemExit("Typing indicator UI anchor missing")

if 'fun MessengerTypingDots()' not in ui:
    imports = [
        "import androidx.compose.animation.core.RepeatMode",
        "import androidx.compose.animation.core.animateFloat",
        "import androidx.compose.animation.core.infiniteRepeatable",
        "import androidx.compose.animation.core.rememberInfiniteTransition",
        "import androidx.compose.animation.core.tween",
        "import androidx.compose.ui.draw.alpha",
    ]
    package_pos = ui.find("package ")
    if package_pos < 0:
        raise SystemExit("Kotlin package declaration missing; cannot place imports safely")
    package_end = ui.find(chr(10), package_pos)
    if package_end < 0:
        escaped_end = ui.find(r"\\n", package_pos)
        package_end = escaped_end if escaped_end >= 0 else len(ui)
    for item in imports:
        if item not in ui:
            ui = ui[:package_end + 1] + item + chr(10) + ui[package_end + 1:]
            package_end += len(item) + 1
    ui += '''

@Composable
private fun MessengerTypingDots() {
    val transition = rememberInfiniteTransition(label = "messengerTyping")
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(3.dp)) {
        repeat(3) { index ->
            val alpha by transition.animateFloat(
                initialValue = 0.25f,
                targetValue = 1f,
                animationSpec = infiniteRepeatable(
                    animation = tween(durationMillis = 420, delayMillis = index * 140),
                    repeatMode = RepeatMode.Reverse
                ),
                label = "typingDot$index"
            )
            Box(
                modifier = Modifier
                    .size(5.dp)
                    .alpha(alpha)
                    .background(MaterialTheme.colorScheme.primary, CircleShape)
            )
        }
    }
}
'''
screen.write_text(ui)

# Verify all three layers before allowing the build to continue.
assert 'recordMessageDelivered(message.data["messageId"].orEmpty())' in svc
assert '"deliveredToIds" to FieldValue.arrayUnion(uid)' in svc
assert 'val receiptLabel = when {' in ui
assert '"Seen"' in ui and '"Delivered"' in ui and '"Sent"' in ui
assert 'MessengerTypingDots()' in ui and 'fun MessengerTypingDots()' in ui
print("Verified Messenger receipts (Sent/Delivered/Seen) and animated typing dots.")
