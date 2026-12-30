from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"

# Conversation and message data fields.
p = base / "data/model/CommunityAndCommerceModels.kt"
s = p.read_text()
if "val disappearingAfterSeconds" not in s:
    s = s.replace(
        "    val unreadUserIds: List<String> = emptyList(),\n",
        "    val unreadUserIds: List<String> = emptyList(),\n    val disappearingAfterSeconds: Long = 0L,\n    val hiddenForIds: List<String> = emptyList(),\n", 1
    )
if "val expiresAt: Timestamp?" not in s:
    s = s.replace("    val deleted: Boolean = false,\n", "    val deleted: Boolean = false,\n    val expiresAt: Timestamp? = null,\n", 1)
p.write_text(s)

p = base / "data/model/SocialBariModels.kt"
s = p.read_text()
if "val readReceiptsEnabled" not in s:
    s = s.replace("    val onlineVisible: Boolean = true,\n", "    val onlineVisible: Boolean = true,\n    val readReceiptsEnabled: Boolean = true,\n", 1)
p.write_text(s)

p = base / "data/repository/MessengerRepository.kt"
s = p.read_text()
s = s.replace("                    conversations\n", "                    conversations.filter { uid !in it.hiddenForIds }\n", 1)
old = """                    snap.documents.mapNotNull {
                        it.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
"""
new = """                    val now = com.google.firebase.Timestamp.now()
                    val expired = snap.documents.filter { doc ->
                        val expiry = doc.getTimestamp("expiresAt")
                        expiry != null && expiry <= now
                    }
                    expired.forEach { doc ->
                        // Physical cleanup is best-effort; Firestore rules only allow
                        // participant deletion after the server-side expiry has passed.
                        doc.reference.delete()
                    }
                    snap.documents.filterNot { it in expired }.mapNotNull { doc ->
                        doc.toObject(ChatMessage::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
"""
if old in s:
    s = s.replace(old, new, 1)
elif "val expired = snap.documents.filter" not in s:
    raise SystemExit("Messenger expiry observation anchor missing")

anchor = """                put("deleted", false)
                put("createdAt", FieldValue.serverTimestamp())
"""
replacement = """                put("deleted", false)
                if (conversation.disappearingAfterSeconds > 0L) {
                    put("expiresAt", com.google.firebase.Timestamp(java.util.Date(System.currentTimeMillis() + conversation.disappearingAfterSeconds * 1000L)))
                }
                put("createdAt", FieldValue.serverTimestamp())
"""
if anchor in s:
    s = s.replace(anchor, replacement, 1)
elif "put(\"expiresAt\"" not in s:
    raise SystemExit("Messenger message expiry write anchor missing")

old = """            messages.filter { uid !in it.readByIds }.forEach { msg ->
                batch.update(
                    db.collection("messages").document(msg.id),
                    mapOf(
                        "deliveredToIds" to FieldValue.arrayUnion(uid),
                        "readByIds" to FieldValue.arrayUnion(uid),
                        "updatedAt" to FieldValue.serverTimestamp()
                    )
                )
                hasUpdates = true
            }
"""
new = """            val receiptsEnabled = try {
                db.collection("users").document(uid).get().await().getBoolean("readReceiptsEnabled") ?: true
            } catch (_: Exception) { true }
            messages.filter { uid !in it.deliveredToIds || (receiptsEnabled && uid !in it.readByIds) }.forEach { msg ->
                val receiptUpdate = mutableMapOf<String, Any>(
                    "deliveredToIds" to FieldValue.arrayUnion(uid),
                    "updatedAt" to FieldValue.serverTimestamp()
                )
                if (receiptsEnabled) receiptUpdate["readByIds"] = FieldValue.arrayUnion(uid)
                batch.update(db.collection("messages").document(msg.id), receiptUpdate)
                hasUpdates = true
            }
"""
if old in s:
    s = s.replace(old, new, 1)
elif "getBoolean(\"readReceiptsEnabled\")" not in s:
    raise SystemExit("Messenger read receipt update anchor missing")

methods = """    suspend fun setDisappearingMessages(conversationId: String, seconds: Long): Result<Unit> {
        if (seconds !in listOf(0L, 86400L, 604800L, 2592000L)) return Result.failure(IllegalArgumentException("Unsupported expiry period."))
        return try {
            requireUserId()
            db.collection("conversations").document(conversationId).update(mapOf(
                "disappearingAfterSeconds" to seconds,
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "conversations/$conversationId"); Result.failure(e)
        }
    }

    suspend fun setReadReceipts(enabled: Boolean): Result<Unit> {
        return try {
            val uid = requireUserId()
            db.collection("users").document(uid).update(mapOf(
                "readReceiptsEnabled" to enabled,
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "users/$uid"); Result.failure(e)
        }
    }

    suspend fun hideConversation(conversationId: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            db.collection("conversations").document(conversationId).update(mapOf(
                "hiddenForIds" to FieldValue.arrayUnion(uid),
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "conversations/$conversationId"); Result.failure(e)
        }
    }

"""
if "suspend fun setDisappearingMessages(" not in s:
    anchor = "    suspend fun pinMessage(conversation: Conversation, message: ChatMessage): Result<Unit> {\n"
    if anchor not in s: raise SystemExit("Messenger privacy methods insertion anchor missing")
    s = s.replace(anchor, methods + anchor, 1)
p.write_text(s)

p = base / "ui/messenger/MessengerViewModel.kt"
s = p.read_text()
methods = """    fun setDisappearingMessages(conversation: Conversation, seconds: Long) {
        viewModelScope.launch {
            repository.setDisappearingMessages(conversation.id, seconds)
                .onSuccess { _actionMessage.value = if (seconds == 0L) "Disappearing messages turned off" else "Disappearing messages updated" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update disappearing messages" }
        }
    }

    fun setReadReceipts(enabled: Boolean) {
        viewModelScope.launch {
            repository.setReadReceipts(enabled)
                .onSuccess { _actionMessage.value = if (enabled) "Read receipts turned on" else "Read receipts turned off" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update read receipts" }
        }
    }

    fun hideConversation(conversation: Conversation, onHidden: () -> Unit) {
        viewModelScope.launch {
            repository.hideConversation(conversation.id)
                .onSuccess { _actionMessage.value = "Chat deleted from your inbox"; onHidden() }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not delete chat" }
        }
    }

"""
if "fun setDisappearingMessages(" not in s:
    anchor = "    fun clearMessage() {\n"
    if anchor not in s: raise SystemExit("Messenger viewmodel privacy insertion anchor missing")
    s = s.replace(anchor, methods + anchor, 1)
p.write_text(s)

p = base / "ui/messenger/MessengerScreens.kt"
s = p.read_text()
if "var readReceiptsEnabled by remember(currentProfile.userId)" not in s:
    anchor = "    var showChatOptions by remember { mutableStateOf(false) }\n"
    if anchor not in s: raise SystemExit("Messenger read receipt state anchor missing")
    s = s.replace(anchor, anchor + "    var readReceiptsEnabled by remember(currentProfile.userId) { mutableStateOf(currentProfile.readReceiptsEnabled) }\n", 1)

if "val multiMediaPicker = rememberLauncherForActivityResult" not in s:
    anchor = """    val videoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = true, replyTo = replyingTo)
            replyingTo = null
        }
    }
"""
    if s.count(anchor) != 1: raise SystemExit("Messenger multi-picker insertion anchor missing")
    s = s.replace(anchor, anchor + """    val multiMediaPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia()) { uris ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uris.isNotEmpty()) {
            val reply = replyingTo
            uris.take(10).forEach { uri ->
                val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
                viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = isVideo, replyTo = reply)
            }
            replyingTo = null
        }
    }
""", 1)

if "multiMediaPicker.launch(PickVisualMediaRequest" not in s:
    lines = [line for line in s.splitlines() if "photoPicker.launch" in line and "ImageAndVideo" in line]
    if not lines: raise SystemExit("Messenger gallery launch anchor missing")
    target = lines[-1]
    s = s.replace(target, target.replace("photoPicker.launch", "multiMediaPicker.launch", 1), 1)

anchor = """                            DropdownMenuItem(text = { Text("Unmute this chat") }, onClick = {
                                showChatOptions = false
                                notificationScope.launch { notificationPreferences.unmuteConversation(conversationId) }
                            })
"""
items = """                            DropdownMenuItem(text = { Text("Disappearing messages: Off") }, onClick = {
                                showChatOptions = false
                                conv?.let { viewModel.setDisappearingMessages(it, 0L) }
                            })
                            DropdownMenuItem(text = { Text("Disappearing messages: 24 hours") }, onClick = {
                                showChatOptions = false
                                conv?.let { viewModel.setDisappearingMessages(it, 86400L) }
                            })
                            DropdownMenuItem(text = { Text("Disappearing messages: 7 days") }, onClick = {
                                showChatOptions = false
                                conv?.let { viewModel.setDisappearingMessages(it, 604800L) }
                            })
                            DropdownMenuItem(text = { Text("Disappearing messages: 30 days") }, onClick = {
                                showChatOptions = false
                                conv?.let { viewModel.setDisappearingMessages(it, 2592000L) }
                            })
                            DropdownMenuItem(text = { Text(if (readReceiptsEnabled) "Turn off read receipts" else "Turn on read receipts") }, onClick = {
                                showChatOptions = false
                                readReceiptsEnabled = !readReceiptsEnabled
                                viewModel.setReadReceipts(readReceiptsEnabled)
                            })
                            DropdownMenuItem(text = { Text("Delete chat from my inbox") }, onClick = {
                                showChatOptions = false
                                conv?.let { viewModel.hideConversation(it, onBack) }
                            })
"""
if "Disappearing messages: 24 hours" not in s:
    if anchor not in s: raise SystemExit("Messenger privacy menu anchor missing")
    s = s.replace(anchor, anchor + items, 1)
p.write_text(s)
print("PASS: Messenger disappearing messages, read receipt preference, per-user chat removal and multi-media picker installed.")
