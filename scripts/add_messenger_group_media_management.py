from pathlib import Path
import sys

root = Path(sys.argv[1])
dialog = root / "app/src/main/java/com/example/ui/messenger/GroupManagementDialog.kt"
source = dialog.read_text(encoding="utf-8")

if "GroupMediaGalleryDialog(" in source:
    print("Group media management already integrated.")
    raise SystemExit(0)

# Add imports without changing the existing Compose/Firebase import structure.
package_line = "package com.example.ui.messenger"
imports = [
    "import androidx.activity.compose.rememberLauncherForActivityResult",
    "import androidx.activity.result.PickVisualMediaRequest",
    "import androidx.activity.result.contract.ActivityResultContracts",
    "import kotlinx.coroutines.launch",
]
for imp in imports:
    if imp not in source:
        source = source.replace(package_line, package_line + "\n" + imp, 1)

state_anchor = '    var photo by remember { mutableStateOf("") }'
if state_anchor not in source:
    raise SystemExit("Group photo state anchor missing")
source = source.replace(state_anchor, state_anchor + '\n    var cover by remember { mutableStateOf("") }\n    var showMediaGallery by remember { mutableStateOf(false) }', 1)

context_anchor = '    val context=LocalContext.current'
if context_anchor not in source:
    raise SystemExit("Group context anchor missing")
source = source.replace(context_anchor, context_anchor + '\n    val scope = rememberCoroutineScope()', 1)

snap_anchor = '                photo=snap.getString("photoUrl").orEmpty()'
if snap_anchor not in source:
    raise SystemExit("Group photo snapshot anchor missing")
source = source.replace(snap_anchor, snap_anchor + '\n                cover=snap.getString("coverUrl").orEmpty()', 1)

picker_anchor = '    DisposableEffect(conversationId) {'
if picker_anchor not in source:
    raise SystemExit("Group listener anchor missing")
# Move the save helper above picker callbacks; Kotlin local functions must be declared before these references.
save_start = source.index("    fun save(values:Map<String,Any>) {")
save_end = source.index("\n    }", save_start) + len("\n    }")
existing_save = source[save_start:save_end] + "\n"
source = source[:save_start] + source[save_end:]
pickers = r"""
    val groupPhotoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) scope.launch {
            busy = true
            val result = com.example.data.firebase.FirebaseStorageRepository(context)
                .uploadCompressedImage(uri, "groups")
            result.onSuccess { url ->
                photo = url
                save(mapOf("photoUrl" to url))
            }.onFailure { error = it.localizedMessage ?: "Group photo upload failed." }
            busy = false
        }
    }
    val groupCoverPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) scope.launch {
            busy = true
            val result = com.example.data.firebase.FirebaseStorageRepository(context)
                .uploadCompressedImage(uri, "group-covers")
            result.onSuccess { url ->
                cover = url
                save(mapOf("coverUrl" to url))
            }.onFailure { error = it.localizedMessage ?: "Group cover upload failed." }
            busy = false
        }
    }
"""
source = source.replace(picker_anchor, existing_save + pickers + "\n" + picker_anchor, 1)

field_anchor = '                OutlinedTextField(photo,{photo=it.take(500)},label={Text("Group photo URL")},enabled=isAdmin,modifier=Modifier.fillMaxWidth())'
if field_anchor not in source:
    raise SystemExit("Group photo URL field anchor missing")
replacement = r"""
                if (isAdmin) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = {
                            groupPhotoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                        }, enabled = !busy, modifier = Modifier.weight(1f)) { Text("Change group photo") }
                        OutlinedButton(onClick = {
                            groupCoverPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                        }, enabled = !busy, modifier = Modifier.weight(1f)) { Text("Change cover") }
                    }
                    Text(if (photo.isBlank()) "No group photo selected" else "Group photo uploaded",
                        style = MaterialTheme.typography.labelSmall)
                    Text(if (cover.isBlank()) "No group cover selected" else "Group cover uploaded",
                        style = MaterialTheme.typography.labelSmall)
                }
                OutlinedButton(onClick = { showMediaGallery = true }, modifier = Modifier.fillMaxWidth()) {
                    Text("Shared photos, videos & files")
                }
"""
source = source.replace(field_anchor, replacement, 1)

# Render the gallery as a separate dialog so the management dialog stays intact.
end_anchor = '\n}\n\n@Composable\nprivate fun GroupMemberProfileButton'
if end_anchor not in source:
    raise SystemExit("Group dialog end anchor missing")
gallery = r'''

    if (showMediaGallery) {
        GroupMediaGalleryDialog(conversationId = conversationId, onDismiss = { showMediaGallery = false })
    }
}

@Composable
private fun GroupMediaGalleryDialog(conversationId: String, onDismiss: () -> Unit) {
    val context = LocalContext.current
    val db = remember { FirebaseFirestore.getInstance() }
    var media by remember(conversationId) { mutableStateOf(emptyList<Pair<String, String>>()) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    DisposableEffect(conversationId) {
        val registration = db.collection("messages")
            .whereEqualTo("conversationId", conversationId)
            .addSnapshotListener { snapshot, exception ->
                if (exception != null) {
                    error = exception.localizedMessage ?: "Unable to load shared media."
                    loading = false
                } else {
                    media = snapshot?.documents.orEmpty().mapNotNull { doc ->
                        val url = doc.getString("mediaUrl")?.takeIf { it.startsWith("https://") } ?: return@mapNotNull null
                        val type = doc.getString("mediaType") ?: "FILE"
                        url to type
                    }.distinctBy { it.first }.take(100)
                    loading = false
                }
            }
        onDispose { registration.remove() }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Shared media") },
        text = {
            Column(Modifier.fillMaxWidth()) {
                if (loading) CircularProgressIndicator()
                if (media.isEmpty() && !loading) Text("No shared photos, videos or files yet.")
                LazyColumn(Modifier.heightIn(max = 360.dp)) {
                    items(media) { item ->
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Column(Modifier.weight(1f)) {
                                Text(item.second, style = MaterialTheme.typography.labelSmall)
                                Text(item.first.take(58), style = MaterialTheme.typography.bodySmall)
                            }
                            TextButton(onClick = {
                                runCatching {
                                    context.startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse(item.first)))
                                }.onFailure { error = it.localizedMessage ?: "Unable to open media." }
                            }) { Text("Open") }
                            TextButton(onClick = {
                                val send = Intent(Intent.ACTION_SEND).apply {
                                    type = "*/*"
                                    putExtra(Intent.EXTRA_TEXT, item.first)
                                }
                                context.startActivity(Intent.createChooser(send, "Share media"))
                            }) { Text("Share") }
                        }
                    }
                }
                error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } }
    )
}

@Composable
private fun GroupMemberProfileButton'''
source = source.replace(end_anchor, gallery, 1)

checks = [
    'groupPhotoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))',
    'groupCoverPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))',
    'GroupMediaGalleryDialog(conversationId = conversationId',
    'whereEqualTo("conversationId", conversationId)',
    'Intent.ACTION_SEND',
]
missing = [value for value in checks if value not in source]
if missing:
    raise SystemExit("Group media verification failed: " + ", ".join(missing))

dialog.write_text(source, encoding="utf-8")
print("PASS: group photo and cover upload pickers plus shared media gallery/open/share UI integrated.")
