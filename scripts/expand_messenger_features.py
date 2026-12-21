from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"
model = base / "data/model/CommunityAndCommerceModels.kt"
repo = base / "data/repository/MessengerRepository.kt"
vm = base / "ui/messenger/MessengerViewModel.kt"
screen = base / "ui/messenger/MessengerScreens.kt"
rules = root / "firestore.rules"

s = model.read_text()
anchor = '    val mediaUrl: String? = null,\n    val mediaType: String = "TEXT",\n'
if "val fileName: String? = null" not in s:
    if anchor not in s: raise SystemExit("ChatMessage model anchor missing")
    s = s.replace(anchor, anchor + "    val fileName: String? = null,\n", 1)
model.write_text(s)

s = repo.read_text()
old = '''        mediaType: String,
        replyTo: ChatMessage? = null
    ): Result<Unit> {'''
new = '''        mediaType: String,
        replyTo: ChatMessage? = null,
        fileName: String? = null
    ): Result<Unit> {'''
if old in s: s = s.replace(old, new, 1)
elif "fileName: String? = null" not in s: raise SystemExit("sendMessage signature anchor missing")
anchor = '                mediaUrl?.take(500)?.let { put("mediaUrl", it) }\n                put("mediaType", mediaType)\n'
if 'put("fileName", it)' not in s:
    if anchor not in s: raise SystemExit("message payload anchor missing")
    s = s.replace(anchor, anchor + '                fileName?.trim()?.takeIf { it.isNotEmpty() }?.take(160)?.let { put("fileName", it) }\n', 1)
repo.write_text(s)

s = vm.read_text()
if "fun sendFileMessage(" not in s:
    anchor = "    fun sendVoiceMessage(conversation: Conversation, sender: UserProfile, audioFile: File, replyTo: ChatMessage?) {\n"
    method = '''    fun sendFileMessage(
        conversation: Conversation, sender: UserProfile, uri: Uri, fileName: String,
        contentType: String, extension: String, replyTo: ChatMessage?
    ) {
        viewModelScope.launch {
            _uploadProgress.value = 0.05f
            try {
                var url: String? = null
                var failure: String? = null
                storageRepository.uploadMediaWithProgress(
                    uri, "messenger", contentType.ifBlank { "application/octet-stream" },
                    extension.ifBlank { "bin" }
                ).collect { state ->
                    when (state) {
                        is MediaUploadState.Progress -> _uploadProgress.value = state.fraction
                        is MediaUploadState.Success -> url = state.downloadUrl
                        is MediaUploadState.Error -> failure = state.message
                    }
                }
                if (url == null || failure != null) _actionMessage.value = failure ?: "File upload failed"
                else repository.sendMessage(
                    conversation, sender, fileName.take(160), url, "FILE", replyTo, fileName
                ).onFailure { _actionMessage.value = it.localizedMessage ?: "File could not be sent" }
            } finally { _uploadProgress.value = null }
        }
    }

'''
    if anchor not in s: raise SystemExit("voice message anchor missing")
    s = s.replace(anchor, method + anchor, 1)
vm.write_text(s)

s = screen.read_text()
if "import android.content.Intent" not in s:
    s = s.replace("import android.content.ContentValues\n", "import android.content.ContentValues\nimport android.content.Intent\nimport android.provider.OpenableColumns\n", 1)
if "var messageSearchQuery by remember" not in s:
    anchor = "    var showContactProfileDialog by remember { mutableStateOf(false) }\n"
    if anchor not in s: raise SystemExit("chat state anchor missing")
    s = s.replace(anchor, anchor + '    var showMessageSearch by remember { mutableStateOf(false) }\n    var messageSearchQuery by remember { mutableStateOf("") }\n', 1)

anchor = '''                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {'''
rep = '''                actions = {
                    IconButton(onClick = {
                        showMessageSearch = !showMessageSearch
                        if (!showMessageSearch) messageSearchQuery = ""
                    }) {
                        Icon(Icons.Rounded.Search, contentDescription = "Search messages")
                    }
                    if (conv?.type == "DIRECT" && peerId != null) {'''
if 'contentDescription = "Search messages"' not in s:
    if anchor not in s: raise SystemExit("chat toolbar anchor missing")
    s = s.replace(anchor, rep, 1)

anchor = '''            if (uploadProgress != null) {
                LinearProgressIndicator(progress = { uploadProgress!! }, modifier = Modifier.fillMaxWidth())
            }

            when (val ui = messagesState) {'''
rep = '''            if (uploadProgress != null) {
                LinearProgressIndicator(progress = { uploadProgress!! }, modifier = Modifier.fillMaxWidth())
            }
            if (showMessageSearch) {
                OutlinedTextField(
                    value = messageSearchQuery,
                    onValueChange = { messageSearchQuery = it.take(120) },
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                    singleLine = true,
                    placeholder = { Text("Search in this conversation") },
                    leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null) },
                    trailingIcon = {
                        if (messageSearchQuery.isNotEmpty()) IconButton(onClick = { messageSearchQuery = "" }) {
                            Icon(Icons.Rounded.Clear, contentDescription = "Clear search")
                        }
                    }
                )
            }

            when (val ui = messagesState) {'''
if "Search in this conversation" not in s:
    if anchor not in s: raise SystemExit("message search insertion anchor missing")
    s = s.replace(anchor, rep, 1)

anchor = '''                    } else LazyColumn(
                        modifier = Modifier.weight(1f).fillMaxWidth(),
                        contentPadding = PaddingValues(14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        items(ui.data, key = { it.id }) { msg ->'''
rep = '''                    } else {
                        val visibleMessages = remember(ui.data, messageSearchQuery) {
                            if (messageSearchQuery.isBlank()) ui.data else ui.data.filter {
                                (it.text.orEmpty() + " " + it.fileName.orEmpty() + " " + it.senderName)
                                    .contains(messageSearchQuery.trim(), ignoreCase = true)
                            }
                        }
                        if (visibleMessages.isEmpty()) {
                            Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                                Text(if (messageSearchQuery.isBlank()) "No messages yet" else "No matching messages")
                            }
                        } else LazyColumn(
                            modifier = Modifier.weight(1f).fillMaxWidth(),
                            contentPadding = PaddingValues(14.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                        items(visibleMessages, key = { it.id }) { msg ->'''
if "val visibleMessages = remember(ui.data, messageSearchQuery)" not in s:
    if anchor not in s: raise SystemExit("message list anchor missing")
    s = s.replace(anchor, rep, 1)
close = '''                        }
                    }
                }
            }

            if (replyingTo != null) {'''
close_new = '''                        }
                    }
                    }
                }
            }

            if (replyingTo != null) {'''
if "val visibleMessages = remember(ui.data, messageSearchQuery)" in s and close in s:
    s = s.replace(close, close_new, 1)

old = '''    val filePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
            viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = isVideo, replyTo = replyingTo)
            replyingTo = null
        }
    }'''
new = '''    val filePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            runCatching { context.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            val mime = context.contentResolver.getType(uri) ?: "application/octet-stream"
            val fileName = context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
                if (cursor.moveToFirst()) cursor.getString(0) else null
            }?.take(160) ?: "Attachment"
            val extension = fileName.substringAfterLast('.', "bin").lowercase()
                .filter { it.isLetterOrDigit() }.take(10).ifBlank { "bin" }
            viewModel.sendFileMessage(conv, currentProfile, uri, fileName, mime, extension, replyingTo)
            replyingTo = null
        }
    }'''
if "ActivityResultContracts.OpenDocument()" not in s:
    if old not in s: raise SystemExit("file picker anchor missing")
    s = s.replace(old, new, 1)
s = s.replace('filePicker.launch("*/*")', 'filePicker.launch(arrayOf("application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/vnd.ms-excel", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "text/plain", "application/zip"))', 1)

anchor = '''                                                    "VOICE" -> VoiceBubblePlayer(audioUrl = msg.mediaUrl, isMine = isMine)
                                                }'''
rep = '''                                                    "VOICE" -> VoiceBubblePlayer(audioUrl = msg.mediaUrl, isMine = isMine)
                                                    "FILE" -> Row(
                                                        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(8.dp))
                                                            .background(if (isMine) Color.White.copy(alpha = 0.14f) else MaterialTheme.colorScheme.surface)
                                                            .clickable {
                                                                runCatching {
                                                                    context.startActivity(Intent(Intent.ACTION_VIEW).apply {
                                                                        setDataAndType(Uri.parse(msg.mediaUrl), "*/*")
                                                                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                                                    })
                                                                }.onFailure {
                                                                    android.widget.Toast.makeText(context, "No app can open this file", android.widget.Toast.LENGTH_SHORT).show()
                                                                }
                                                            }.padding(10.dp),
                                                        verticalAlignment = Alignment.CenterVertically,
                                                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                                                    ) {
                                                        Text("📎", fontSize = 24.sp)
                                                        Column(Modifier.weight(1f)) {
                                                            Text(msg.fileName ?: "Attachment", maxLines = 2, style = MaterialTheme.typography.bodyMedium)
                                                            Text("Tap to open", style = MaterialTheme.typography.labelSmall)
                                                        }
                                                    }
                                                }'''
if '"FILE" -> Row(' not in s:
    if anchor not in s: raise SystemExit("media renderer anchor missing")
    s = s.replace(anchor, rep, 1)
screen.write_text(s)

s = rules.read_text()
old = "data.mediaType in ['TEXT', 'IMAGE', 'VIDEO', 'VOICE'] &&"
new = "data.mediaType in ['TEXT', 'IMAGE', 'VIDEO', 'VOICE', 'FILE'] &&\n             (!('fileName' in data) || (data.fileName is string && data.fileName.size() <= 160)) &&"
if new not in s:
    if old not in s: raise SystemExit("Firestore mediaType validator anchor missing")
    s = s.replace(old, new, 1)
old = "'mediaUrl', 'mediaType', 'replyToMessageId'"
new = "'mediaUrl', 'mediaType', 'fileName', 'replyToMessageId'"
if new not in s:
    if old not in s: raise SystemExit("Firestore message allowed keys anchor missing")
    s = s.replace(old, new, 1)
rules.write_text(s)

assert "fun sendFileMessage(" in vm.read_text()
assert '"FILE" -> Row(' in screen.read_text()
assert "Search in this conversation" in screen.read_text()
assert "'FILE'" in rules.read_text()
print("Messenger live search and authenticated document attachments integrated.")


# Keep Messenger chronological: oldest at top, newest at bottom.
# Firestore observeMessages returns ASCENDING timestamps; never reverse the rendered list.
# Automatically follow the latest message when the conversation updates.
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text()
old = "items(visibleMessages.asReversed(), key = { it.id }) { msg ->"
new = "items(visibleMessages, key = { it.id }) { msg ->"
if old in s:
    s = s.replace(old, new, 1)
if new not in s:
    raise SystemExit("Messenger chronological message list anchor missing")
if "import androidx.compose.foundation.lazy.rememberLazyListState" not in s:
    s = s.replace("import androidx.compose.foundation.lazy.items", "import androidx.compose.foundation.lazy.items\nimport androidx.compose.foundation.lazy.rememberLazyListState", 1)
if "import androidx.compose.ui.platform.LocalDensity" not in s:
    s = s.replace("package com.example.ui.messenger\n", "package com.example.ui.messenger\n\nimport androidx.compose.ui.platform.LocalDensity\n", 1)
if "import androidx.compose.foundation.layout.ime" not in s:
    s = s.replace("import androidx.compose.ui.platform.LocalDensity", "import androidx.compose.foundation.layout.ime\nimport androidx.compose.ui.platform.LocalDensity", 1)
if "val chatListState = rememberLazyListState()" not in s:
    s = s.replace("val visibleMessages = remember(ui.data, messageSearchQuery) {", "val chatListState = rememberLazyListState()\n                        val imeBottom = androidx.compose.foundation.layout.WindowInsets.ime.getBottom(LocalDensity.current)\n                        val visibleMessages = remember(ui.data, messageSearchQuery) {", 1)
if "state = chatListState" not in s:
    s = s.replace("modifier = Modifier.weight(1f).fillMaxWidth(),\n                            contentPadding = PaddingValues(14.dp),", "modifier = Modifier.weight(1f).fillMaxWidth(),\n                            state = chatListState,\n                            contentPadding = PaddingValues(14.dp),", 1)
if "LaunchedEffect(visibleMessages.size, messageSearchQuery, imeBottom)" not in s:
    s = s.replace("if (visibleMessages.isEmpty()) {", "LaunchedEffect(visibleMessages.size, messageSearchQuery, imeBottom) {\n                            if (messageSearchQuery.isBlank() && visibleMessages.isNotEmpty()) {\n                                chatListState.animateScrollToItem(visibleMessages.lastIndex)\n                            }\n                        }\n                        if (visibleMessages.isEmpty()) {", 1)
screen.write_text(s)

s = rules.read_text()
old = "data.mediaType in ['TEXT', 'IMAGE', 'VIDEO', 'VOICE'] &&"
new = "data.mediaType in ['TEXT', 'IMAGE', 'VIDEO', 'VOICE', 'FILE'] &&\n             (!('fileName' in data) || (data.fileName is string && data.fileName.size() <= 160)) &&"
if new not in s:
    if old not in s: raise SystemExit("Firestore mediaType validator anchor missing")
    s = s.replace(old, new, 1)
old = "'mediaUrl', 'mediaType', 'replyToMessageId'"
new = "'mediaUrl', 'mediaType', 'fileName', 'replyToMessageId'"
if new not in s:
    if old not in s: raise SystemExit("Firestore message allowed keys anchor missing")
    s = s.replace(old, new, 1)
rules.write_text(s)

assert "fun sendFileMessage(" in vm.read_text()
assert '"FILE" -> Row(' in screen.read_text()
assert "Search in this conversation" in screen.read_text()
assert "'FILE'" in rules.read_text()
print("Messenger live search and authenticated document attachments integrated.")


# Keep Messenger chronological: oldest at top, newest at bottom.
# Firestore observeMessages returns ASCENDING timestamps; never reverse the rendered list.
# Automatically follow the latest message when the conversation updates.
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text()
old = "items(visibleMessages.asReversed(), key = { it.id }) { msg ->"
new = "items(visibleMessages, key = { it.id }) { msg ->"
if old in s:
    s = s.replace(old, new, 1)
if new not in s:
    raise SystemExit("Messenger chronological message list anchor missing")
if "import androidx.compose.foundation.lazy.rememberLazyListState" not in s:
    s = s.replace(
        "import androidx.compose.foundation.lazy.items",
        "import androidx.compose.foundation.lazy.items\nimport androidx.compose.foundation.lazy.rememberLazyListState",
        1
    )
if "val chatListState = rememberLazyListState()" not in s:
    s = s.replace(
        "val visibleMessages = remember(ui.data, messageSearchQuery) {",
        "val chatListState = rememberLazyListState()\n                        val visibleMessages = remember(ui.data, messageSearchQuery) {",
        1
    )
if "state = chatListState" not in s:
    s = s.replace(
        "modifier = Modifier.weight(1f).fillMaxWidth(),\n                            contentPadding = PaddingValues(14.dp),",
        "modifier = Modifier.weight(1f).fillMaxWidth(),\n                            state = chatListState,\n                            contentPadding = PaddingValues(14.dp),",
        1
    )
if "LaunchedEffect(visibleMessages.size, messageSearchQuery)" not in s:
    s = s.replace(
        "if (visibleMessages.isEmpty()) {",
        "LaunchedEffect(visibleMessages.size, messageSearchQuery) {\n                            if (messageSearchQuery.isBlank() && visibleMessages.isNotEmpty()) {\n                                chatListState.animateScrollToItem(visibleMessages.lastIndex)\n                            }\n                        }\n                        if (visibleMessages.isEmpty()) {",
        1
    )
screen.write_text(s)
print("Messenger chronological order and automatic latest-message scrolling applied.")
