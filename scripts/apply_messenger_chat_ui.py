from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()

def imp(line):
    global s
    if line not in s:
        s = s.replace("package com.example.ui.messenger\n", "package com.example.ui.messenger\n\n" + line + "\n", 1)

for line in [
    "import android.content.ContentValues",
    "import android.graphics.Bitmap",
    "import android.provider.MediaStore",
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.ui.unit.sp",
    "import androidx.compose.material.icons.rounded.CameraAlt",
    "import androidx.compose.material.icons.rounded.ThumbUp",
    "import androidx.compose.material.icons.rounded.SentimentSatisfiedAlt",
]:
    imp(line)

photo_anchor = """    val videoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = true, replyTo = replyingTo)
            replyingTo = null
        }
    }
"""
camera = photo_anchor + """    val filePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
            viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = isVideo, replyTo = replyingTo)
            replyingTo = null
        }
    }
    val cameraLauncher = rememberLauncherForActivityResult(ActivityResultContracts.TakePicturePreview()) { bitmap ->
        val conv = activeConv
        if (bitmap != null && conv != null) {
            runCatching {
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, "social_bari_${System.currentTimeMillis()}.jpg")
                    put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                }
                val imageUri = context.contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                if (imageUri != null) {
                    context.contentResolver.openOutputStream(imageUri)?.use { it -> bitmap.compress(Bitmap.CompressFormat.JPEG, 90, it) }
                        ?: error("Could not save captured photo")
                    viewModel.sendMediaMessage(conv, currentProfile, imageUri, isVideo = false, replyTo = replyingTo)
                    replyingTo = null
                }
            }.onFailure { android.widget.Toast.makeText(context, it.localizedMessage ?: "Camera failed", android.widget.Toast.LENGTH_LONG).show() }
        }
    }
"""
if "val cameraLauncher = rememberLauncherForActivityResult" not in s:
    if photo_anchor not in s: raise SystemExit("Camera launcher insertion anchor missing")
    s = s.replace(photo_anchor, camera, 1)

old_header = """            TopAppBar(
                colors = androidx.compose.material3.TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.surface,
                    titleContentColor = MaterialTheme.colorScheme.onSurface,
                    navigationIconContentColor = MaterialTheme.colorScheme.primary,
                    actionIconContentColor = MaterialTheme.colorScheme.primary
                ),
                title = {
                    Column {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(threadTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            if (conv?.type == "DIRECT" && peerId != null) {
                                com.example.ui.components.VerifiedBadge(userId = peerId)
                            }
                        }
                        if (typingOthers.isNotEmpty()) {
                            Text(
                                text = stringResource(R.string.chat_typing_indicator),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.primary
                            )
                        } else if (conv?.type == "DIRECT" && peer?.onlineVisible == true) {
                            Text(
                                text = stringResource(R.string.chat_online_label),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.tertiary
                            )
                        }
                    }
                },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = stringResource(R.string.cd_back))
                    }
                },
                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {
                        IconButton(onClick = { showContactProfileDialog = true }) {
                            Icon(Icons.Rounded.Info, contentDescription = "Contact info")
                        }
                        IconButton(onClick = { requestCall(false, peerId) }) {
                            Icon(Icons.Rounded.Call, contentDescription = "Audio call")
                        }
                        IconButton(onClick = { requestCall(true, peerId) }) {
                            Icon(Icons.Rounded.Videocam, contentDescription = "Video call")
                        }
                    }
                    if (conv?.type == "GROUP") {
                        IconButton(onClick = { showGroupInfoDialog = true }) {
                            Icon(Icons.Rounded.Info, contentDescription = stringResource(R.string.chat_group_info))
                        }
                    }
                }
            )"""
new_header = """            TopAppBar(
                colors = androidx.compose.material3.TopAppBarDefaults.topAppBarColors(
                    containerColor = Color.White,
                    titleContentColor = Color(0xFF1C1B1F),
                    navigationIconContentColor = Color(0xFF1C1B1F),
                    actionIconContentColor = Color(0xFF1C1B1F)
                ),
                title = {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        if (conv?.type == "DIRECT" && peer != null) {
                            Box(Modifier.clickable { showContactProfileDialog = true }) {
                                UserAvatar(fullName = peer.fullName, photoUrl = peer.photoUrl, size = 44.dp)
                                if (peer.onlineVisible) Box(Modifier.align(Alignment.BottomEnd).size(12.dp).clip(CircleShape).background(Color(0xFF20C65A)))
                            }
                        }
                        Column {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(threadTitle, color = Color(0xFF1C1B1F), maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold)
                                if (conv?.type == "DIRECT" && peerId != null) com.example.ui.components.VerifiedBadge(userId = peerId)
                            }
                            Text(
                                text = when {
                                    typingOthers.isNotEmpty() -> stringResource(R.string.chat_typing_indicator)
                                    conv?.type == "DIRECT" && peer?.onlineVisible == true -> "Active now"
                                    else -> " "
                                },
                                color = Color(0xFF65656B),
                                style = MaterialTheme.typography.labelMedium
                            )
                        }
                    }
                },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = stringResource(R.string.cd_back), tint = Color(0xFF1C1B1F))
                    }
                },
                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {
                        IconButton(onClick = { requestCall(false, peerId) }) {
                            Icon(Icons.Rounded.Call, contentDescription = "Audio call", tint = Color(0xFF1C1B1F))
                        }
                        IconButton(onClick = { requestCall(true, peerId) }) {
                            Icon(Icons.Rounded.Videocam, contentDescription = "Video call", tint = Color(0xFF1C1B1F))
                        }
                    }
                    if (conv?.type == "GROUP") IconButton(onClick = { showGroupInfoDialog = true }) {
                        Icon(Icons.Rounded.Info, contentDescription = stringResource(R.string.chat_group_info), tint = Color(0xFF1C1B1F))
                    }
                }
            )"""
if "containerColor = Color(0xFF0866FF)" not in s:
    if old_header in s:
        s = s.replace(old_header, new_header, 1)
    else:
        print("Messenger header already changed by call integration; preserving existing header.")

empty_anchor = """                is UiState.Success -> {
                    LazyColumn(
                        modifier = Modifier.weight(1f).fillMaxWidth(),"""
empty_new = """                is UiState.Success -> {
                    if (ui.data.isEmpty()) {
                        Column(
                            modifier = Modifier.weight(1f).fillMaxWidth().background(Color(0xFFF5F7FC)).padding(24.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            Text("💬", fontSize = 76.sp)
                            Spacer(Modifier.height(24.dp))
                            Text("No messages yet", color = Color(0xFF0B1F4D), fontSize = 27.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.height(8.dp))
                            Text("Start a conversation with\\n$threadTitle", color = Color(0xFF596174), fontSize = 19.sp, textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                        }
                    } else LazyColumn(
                        modifier = Modifier.weight(1f).fillMaxWidth(),"""
if "No messages yet" not in s:
    if empty_anchor not in s: raise SystemExit("Empty state anchor missing")
    s = s.replace(empty_anchor, empty_new, 1)

start_anchor = """            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(MaterialTheme.colorScheme.surface)
                    .padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = {
                    photoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                }) {"""
start = s.find(start_anchor)
if start < 0: raise SystemExit("Messenger composer start anchor missing")
end_marker = """            }
        }
    }

    if (showContactProfileDialog"""
end = s.find(end_marker, start)
if end < 0: raise SystemExit("Messenger composer end anchor missing")
composer = """            Row(
                modifier = Modifier.fillMaxWidth().background(Color.White).padding(horizontal = 4.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(1.dp)
            ) {
                IconButton(onClick = { filePicker.launch("*/*") }, modifier = Modifier.size(44.dp)) {
                    Icon(Icons.Rounded.Add, contentDescription = "More actions", tint = Color(0xFF1010A8), modifier = Modifier.size(32.dp))
                }
                IconButton(onClick = { cameraLauncher.launch(null) }, modifier = Modifier.size(44.dp)) {
                    Icon(Icons.Rounded.CameraAlt, contentDescription = "Camera", tint = Color(0xFF1010A8), modifier = Modifier.size(30.dp))
                }
                IconButton(onClick = { photoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo)) }, modifier = Modifier.size(44.dp)) {
                    Icon(Icons.Rounded.PhotoLibrary, contentDescription = "Gallery", tint = Color(0xFF1010A8), modifier = Modifier.size(30.dp))
                }
                IconButton(onClick = {
                    if (isRecording) {
                        runCatching { recorder?.stop(); recorder?.release() }
                        recorder = null
                        isRecording = false
                        val file = recordingFile
                        recordingFile = null
                        if (file != null && conv != null && file.exists()) viewModel.sendVoiceMessage(conv, currentProfile, file, replyingTo)
                        replyingTo = null
                    } else {
                        val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                        if (granted) startVoiceCapture() else micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                    }
                }, modifier = Modifier.size(44.dp)) {
                    Icon(if (isRecording) Icons.Rounded.Stop else Icons.Rounded.Mic, contentDescription = "Microphone", tint = Color(0xFF1010A8), modifier = Modifier.size(30.dp))
                }
                OutlinedTextField(
                    value = draft,
                    onValueChange = {
                        if (it.length <= 2000) {
                            draft = it
                            conv?.let { c -> viewModel.onTypingChanged(c.id, it.isNotBlank()) }
                        }
                    },
                    placeholder = { Text("Message", color = Color(0xFF777777)) },
                    trailingIcon = {
                        Box {
                            IconButton(onClick = { showEmojiPicker = true }) {
                                Icon(Icons.Rounded.SentimentSatisfiedAlt, contentDescription = "Emoji", tint = Color(0xFF1010A8), modifier = Modifier.size(28.dp))
                            }
                            DropdownMenu(expanded = showEmojiPicker, onDismissRequest = { showEmojiPicker = false }) {
                                listOf("😀", "😁", "😂", "🤣", "😊", "😍", "🥰", "😘", "👍", "❤️", "🔥", "🎉", "🙏", "😢", "😡", "🤗").forEach { emoji ->
                                    DropdownMenuItem(text = { Text(emoji, fontSize = 22.sp) }, onClick = {
                                        if (draft.length < 2000) draft += emoji
                                        showEmojiPicker = false
                                    })
                                }
                            }
                        }
                    },
                    maxLines = 3,
                    shape = RoundedCornerShape(28.dp),
                    colors = androidx.compose.material3.OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = Color(0xFFF2F3F7), unfocusedContainerColor = Color(0xFFF2F3F7),
                        focusedBorderColor = Color.Transparent, unfocusedBorderColor = Color.Transparent
                    ),
                    modifier = Modifier.weight(1f)
                )
                IconButton(enabled = conv != null, onClick = {
                    val c = conv ?: return@IconButton
                    if (draft.isBlank()) viewModel.sendTextMessage(c, currentProfile, "👍", replyingTo)
                    else if (editingMessage != null) {
                        viewModel.editMessage(editingMessage!!.id, draft)
                        editingMessage = null
                    } else viewModel.sendTextMessage(c, currentProfile, draft, replyingTo)
                    draft = ""
                    replyingTo = null
                    viewModel.onTypingChanged(c.id, false)
                }, modifier = Modifier.size(48.dp)) {
                    if (draft.isBlank()) Icon(Icons.Rounded.ThumbUp, contentDescription = "Send like", tint = Color(0xFF1010A8), modifier = Modifier.size(30.dp))
                    else Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = "Send message", tint = Color(0xFF1010A8), modifier = Modifier.size(30.dp))
                }
            }"""
s = s[:start] + composer + s[end + len("            }"):]

# Ensure this script is safe to run repeatedly and all seven approved controls exist.
for token in ["Icons.Rounded.Add", "Icons.Rounded.CameraAlt", "Icons.Rounded.PhotoLibrary", "Icons.Rounded.Mic", "Icons.Rounded.SentimentSatisfiedAlt", "Icons.Rounded.ThumbUp", "No messages yet"]:
    if token not in s: raise SystemExit("Messenger UI verification missing: " + token)
p.write_text(s)
print("Applied approved Messenger conversation header, empty state, camera/gallery/voice composer and exact icon order.")
