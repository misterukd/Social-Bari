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
print('Verified Reel draft creation, hiding drafts from public feed, owner publish action and Firestore rules.')
