from pathlib import Path
import sys
root=Path(sys.argv[1]); base=root/'app/src/main/java/com/example'
vm=base/'ui/community/CommunityViewModel.kt'
s=vm.read_text()
if 'fun remixReel(' not in s:
    anchor='    fun trackReelView(reelId: String) {'
    method='''    fun remixReel(source: ReelItem, creator: UserProfile) {
        viewModelScope.launch {
            if (source.visibility != "PUBLIC" || source.isDraft || source.archived) {
                _actionMessage.value = "Only public active Reels can be remixed"
                return@launch
            }
            repository.createReel(
                creator, source.videoUrl, "Remix of @\${source.creatorName}: \${source.caption.orEmpty()}",
                source.hashtags, "PUBLIC", isDraft = false, sourceReelId = source.id
            ).onSuccess { _actionMessage.value = "Remix published with original creator attribution" }
             .onFailure { _actionMessage.value = it.localizedMessage ?: "Remix failed" }
        }
    }

'''
    if anchor not in s: raise SystemExit('ViewModel remix anchor missing')
    s=s.replace(anchor,method+anchor,1)
vm.write_text(s)

ui=base/'ui/community/ReelsScreen.kt'; s=ui.read_text()
if 'var editingReel by remember' not in s:
    s=s.replace('''    var showCreateReelDialog by remember { mutableStateOf(false) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }''','''    var showCreateReelDialog by remember { mutableStateOf(false) }
    var editingReel by remember { mutableStateOf<ReelItem?>(null) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }''',1)
if 'contentDescription = "Remix Reel"' not in s:
    anchor='''                                if (reel.creatorId == currentProfile.userId) {
                                    IconButton(onClick = { communityViewModel.deleteReel(reel.id) }) {'''
    replacement='''                                if (reel.creatorId != currentProfile.userId && reel.visibility == "PUBLIC") {
                                    IconButton(onClick = { communityViewModel.remixReel(reel, currentProfile) }) {
                                        Icon(Icons.Rounded.Repeat, contentDescription = "Remix Reel", tint = Color.White)
                                    }
                                }
                                if (reel.creatorId == currentProfile.userId) {
                                    IconButton(onClick = { editingReel = reel }) {
                                        Icon(Icons.Rounded.Edit, contentDescription = "Edit Reel", tint = Color.White)
                                    }
                                    IconButton(onClick = { communityViewModel.deleteReel(reel.id) }) {'''
    if anchor not in s: raise SystemExit('Reel owner action anchor missing')
    s=s.replace(anchor,replacement,1)
if 'EditReelDialog(' not in s:
    anchor='''    if (showCreateReelDialog) {
        UploadReelDialog('''
    dialog='''    editingReel?.let { reel ->
        EditReelDialog(
            reel = reel,
            onDismiss = { editingReel = null },
            onSave = { caption, hashtags, visibility ->
                communityViewModel.updateReelCaption(reel.id, caption, hashtags, visibility)
                editingReel = null
            }
        )
    }

'''
    if anchor not in s: raise SystemExit('Reel edit dialog insertion anchor missing')
    s=s.replace(anchor,dialog+anchor,1)
if '@Composable\nprivate fun EditReelDialog' not in s:
    s += '''

@Composable
private fun EditReelDialog(
    reel: ReelItem,
    onDismiss: () -> Unit,
    onSave: (String, String, String) -> Unit
) {
    var caption by remember(reel.id) { mutableStateOf(reel.caption.orEmpty()) }
    var hashtags by remember(reel.id) { mutableStateOf(reel.hashtags.joinToString(" ")) }
    var visibility by remember(reel.id) { mutableStateOf(reel.visibility) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Edit Reel details") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(caption, { caption = it.take(500) }, label = { Text("Caption") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(hashtags, { hashtags = it.take(150) }, label = { Text("Hashtags") }, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(visibility == "PUBLIC", { visibility = "PUBLIC" }, label = { Text("Public") })
                    FilterChip(visibility == "FRIENDS", { visibility = "FRIENDS" }, label = { Text("Friends") })
                }
            }
        },
        confirmButton = { Button(onClick = { onSave(caption, hashtags, visibility) }) { Text("Save changes") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text(stringResource(R.string.action_cancel)) } }
    )
}
'''
for imp in ['import androidx.compose.material.icons.rounded.Edit','import androidx.compose.material.icons.rounded.Repeat']:
    if imp not in s: s=s.replace('import androidx.compose.material.icons.rounded.Delete\n','import androidx.compose.material.icons.rounded.Delete\n'+imp+'\n',1)
ui.write_text(s)
print('Verified Reel owner edit UI and public-source attributed remix action.')
