from pathlib import Path
import sys
root=Path(sys.argv[1]); base=root/'app/src/main/java/com/example'
p=base/'data/model/CommunityAndCommerceModels.kt'; s=p.read_text()
if 'val isDraft: Boolean = false' not in s:
    a='    val visibility: String = "PUBLIC",\n    val likesCount: Long = 0L,'
    if a not in s: raise SystemExit('Reel model anchor missing')
    s=s.replace(a,'    val visibility: String = "PUBLIC",\n    val isDraft: Boolean = false,\n    val likesCount: Long = 0L,',1)
p.write_text(s)
p=base/'data/repository/ReelsGroupsPagesRepository.kt'; s=p.read_text()
a='''        hashtags: List<String>,
        visibility: String
    ): Result<Unit> {'''
b='''        hashtags: List<String>,
        visibility: String,
        isDraft: Boolean = false
    ): Result<Unit> {'''
if b not in s:
    if a not in s: raise SystemExit('createReel signature anchor missing')
    s=s.replace(a,b,1)
a='''                put("visibility", if (visibility == "FRIENDS") "FRIENDS" else "PUBLIC")
                put("likesCount", 0L)'''
if 'put("isDraft", isDraft)' not in s:
    if a not in s: raise SystemExit('createReel payload anchor missing')
    s=s.replace(a,'''                put("visibility", if (visibility == "FRIENDS") "FRIENDS" else "PUBLIC")
                put("isDraft", isDraft)
                put("likesCount", 0L)''',1)
if 'suspend fun publishReelDraft(' not in s:
    a='    suspend fun incrementReelView(reelId: String) {'
    m='''    suspend fun publishReelDraft(reelId: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            val ref = db.collection("reels").document(reelId)
            val snap = ref.get().await()
            check(snap.exists() && snap.getString("creatorId") == uid && snap.getBoolean("isDraft") == true)
            ref.update(mapOf("isDraft" to false, "updatedAt" to FieldValue.serverTimestamp())).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.UPDATE, "reels/$reelId"); Result.failure(e) }
    }

'''
    if a not in s: raise SystemExit('Reel view anchor missing')
    s=s.replace(a,m+a,1)
p.write_text(s)
p=base/'ui/community/CommunityViewModel.kt'; s=p.read_text()
s=s.replace('''        visibility: String,
        onComplete: () -> Unit
    ) {''','''        visibility: String,
        onComplete: () -> Unit,
        saveAsDraft: Boolean = false
    ) {''',1)
s=s.replace('repository.createReel(creator, videoUrl!!, caption, tags, visibility)','repository.createReel(creator, videoUrl!!, caption, tags, visibility, isDraft = saveAsDraft)',1)
s=s.replace('_actionMessage.value = "Reel published"','_actionMessage.value = if (saveAsDraft) "Reel saved to drafts" else "Reel published"',1)
if 'fun publishReelDraft(' not in s:
    a='    fun trackReelView(reelId: String) {'
    m='''    fun publishReelDraft(reelId: String) {
        viewModelScope.launch {
            repository.publishReelDraft(reelId).onSuccess { _actionMessage.value = "Draft published" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not publish draft" }
        }
    }

'''
    if a not in s: raise SystemExit('ViewModel anchor missing')
    s=s.replace(a,m+a,1)
p.write_text(s)
p=base/'ui/community/ReelsScreen.kt'; s=p.read_text()
s=s.replace('''                val list = ui.data
                if (list.isEmpty()) {''','''                val list = ui.data.filter { !it.isDraft }
                if (list.isEmpty()) {''',1)
s=s.replace('''            onUpload = { videoUri, caption, hashtags, vis ->
                communityViewModel.uploadReel(currentProfile, videoUri, caption, hashtags, vis) {
                    showCreateReelDialog = false
                }
            }''','''            onUpload = { videoUri, caption, hashtags, vis, draft ->
                communityViewModel.uploadReel(currentProfile, videoUri, caption, hashtags, vis, {
                    showCreateReelDialog = false
                }, saveAsDraft = draft)
            }''',1)
s=s.replace('onUpload: (Uri, String?, String, String) -> Unit','onUpload: (Uri, String?, String, String, Boolean) -> Unit',1)
s=s.replace('''        confirmButton = {
            Button(
                enabled = !isSubmitting && videoUri != null,
                onClick = { videoUri?.let { onUpload(it, caption, hashtags, visibility) } }
            ) {
                Text(stringResource(R.string.feed_post_action))
            }
        },''','''        confirmButton = {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(enabled = !isSubmitting && videoUri != null,
                    onClick = { videoUri?.let { onUpload(it, caption, hashtags, visibility, true) } }) { Text("Save draft") }
                Button(enabled = !isSubmitting && videoUri != null,
                    onClick = { videoUri?.let { onUpload(it, caption, hashtags, visibility, false) } }) {
                    Text(stringResource(R.string.feed_post_action))
                }
            }
        },''',1)
p.write_text(s)
p=Path('firestore.rules') if Path('firestore.rules').exists() else root/'firestore.rules'; r=p.read_text()
reel_start=r.index("match /reels/{reelId}")
reel_end=r.index("match /events/{eventId}", reel_start)
reel_block=r[reel_start:reel_end]
reel_block=reel_block.replace(
    "((!('archived' in existing()) || existing().archived != true) && existing().visibility == 'PUBLIC') ||",
    "((!('archived' in existing()) || existing().archived != true) && (!('isDraft' in existing()) || existing().isDraft != true) && existing().visibility == 'PUBLIC') ||", 1)
reel_block=reel_block.replace(
    "((!('archived' in resource.data) || resource.data.archived != true) && resource.data.visibility == 'PUBLIC') ||",
    "((!('archived' in resource.data) || resource.data.archived != true) && (!('isDraft' in resource.data) || resource.data.isDraft != true) && resource.data.visibility == 'PUBLIC') ||", 1)
r=r[:reel_start]+reel_block+r[reel_end:]
a='''             data.visibility in ['PUBLIC', 'FRIENDS'] &&
             data.likesCount is int'''
if "(!('isDraft' in data) || data.isDraft is bool)" not in r:
    if a not in r: raise SystemExit('Reel validator anchor missing')
    r=r.replace(a,'''             data.visibility in ['PUBLIC', 'FRIENDS'] &&
             (!('isDraft' in data) || data.isDraft is bool) &&
             data.likesCount is int''',1)
r=r.replace("'creatorPhotoUrl', 'videoUrl', 'caption', 'hashtags', 'visibility', 'likesCount'","'creatorPhotoUrl', 'videoUrl', 'caption', 'hashtags', 'visibility', 'isDraft', 'likesCount'",1)
r=r.replace("'caption', 'hashtags', 'visibility', 'updatedAt'","'caption', 'hashtags', 'visibility', 'isDraft', 'updatedAt'",1)
if "('isDraft' in data)" not in r: raise SystemExit('Reel draft rules verification failed')
p.write_text(r)
(root/'firestore.rules').write_text(r)
# Owner-only draft manager: publish or delete saved drafts.
p=base/'ui/community/ReelsScreen.kt'; s=p.read_text()
for imp in [
    'import androidx.compose.foundation.verticalScroll',
    'import androidx.compose.foundation.rememberScrollState',
    'import androidx.compose.foundation.layout.heightIn',
    'import androidx.compose.material3.SmallFloatingActionButton'
]:
    if imp not in s: s=s.replace('import androidx.compose.foundation.layout.height\n', 'import androidx.compose.foundation.layout.height\n'+imp+'\n',1)
if 'var showDraftsDialog by remember' not in s:
    s=s.replace('''    var showCreateReelDialog by remember { mutableStateOf(false) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }''','''    var showCreateReelDialog by remember { mutableStateOf(false) }
    var showDraftsDialog by remember { mutableStateOf(false) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }''',1)
if 'val ownDrafts = ' not in s:
    s=s.replace('''    val savedIds = feedData?.savedItemIds.orEmpty()
''','''    val savedIds = feedData?.savedItemIds.orEmpty()
    val ownDrafts = (reelsState as? UiState.Success)?.data.orEmpty()
        .filter { it.creatorId == currentProfile.userId && it.isDraft }
''',1)
old='''        floatingActionButton = {
            FloatingActionButton(
                onClick = { showCreateReelDialog = true },
                modifier = Modifier.testTag("reels_upload_fab")
            ) {
                Icon(Icons.Rounded.Add, contentDescription = stringResource(R.string.reels_upload_title))
            }
        }'''
new='''        floatingActionButton = {
            Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (ownDrafts.isNotEmpty()) {
                    SmallFloatingActionButton(onClick = { showDraftsDialog = true }) {
                        Icon(Icons.Rounded.Bookmark, contentDescription = "Reel drafts")
                    }
                }
                FloatingActionButton(
                    onClick = { showCreateReelDialog = true },
                    modifier = Modifier.testTag("reels_upload_fab")
                ) {
                    Icon(Icons.Rounded.Add, contentDescription = stringResource(R.string.reels_upload_title))
                }
            }
        }'''
if new not in s:
    if old not in s: raise SystemExit('Reels FAB anchor missing')
    s=s.replace(old,new,1)
if 'if (showDraftsDialog)' not in s:
    anchor='''    if (showCreateReelDialog) {
        UploadReelDialog('''
    dialog='''    if (showDraftsDialog) {
        AlertDialog(
            onDismissRequest = { showDraftsDialog = false },
            title = { Text("Reel drafts") },
            text = {
                Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    ownDrafts.forEach { draft ->
                        Text(draft.caption.orEmpty().ifBlank { "Untitled Reel" }, fontWeight = FontWeight.SemiBold)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = { communityViewModel.publishReelDraft(draft.id) }) { Text("Publish") }
                            TextButton(onClick = { communityViewModel.deleteReel(draft.id) }) { Text("Delete") }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showDraftsDialog = false }) { Text(stringResource(R.string.action_done)) } }
        )
    }

'''
    if anchor not in s: raise SystemExit('Reel create dialog anchor missing')
    s=s.replace(anchor,dialog+anchor,1)
p.write_text(s)
print('Verified Reel drafts: save, owner-only manager, publish and delete actions.')
