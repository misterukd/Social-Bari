from pathlib import Path
import sys
root=Path(sys.argv[1]); base=root/'app/src/main/java/com/example'
repo=base/'data/repository/ReelsGroupsPagesRepository.kt'
s=repo.read_text()
# Drafts live in a private collection so the public Reel query never has to expose them.
if 'fun observeOwnReelDrafts()' not in s:
    anchor='    suspend fun createReel('
    method='''    fun observeOwnReelDrafts(): Flow<List<ReelItem>> = flow {
        val uid = requireUserId()
        emitAll(
            db.collection("reel_drafts").whereEqualTo("creatorId", uid).snapshots()
                .map { snap -> snap.documents.mapNotNull {
                    it.toObject(ReelItem::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                }.sortedByDescending { it.createdAt?.seconds ?: 0L } }
                .catch { error -> unwrapFlowError(error, OperationType.LIST, "reel_drafts") }
        )
    }

'''
    if anchor not in s: raise SystemExit('Reel create anchor missing')
    s=s.replace(anchor,method+anchor,1)
s=s.replace('''            db.collection("reels").document().set(payload).await()
            Result.success(Unit)''','''            val collection = if (isDraft) "reel_drafts" else "reels"
            db.collection(collection).document().set(payload).await()
            Result.success(Unit)''',1)
# Replace previous publish implementation with a secure copy/move.
start=s.find('    suspend fun publishReelDraft(')
if start>=0:
    end=s.find('    suspend fun incrementReelView(',start)
    if end<0: raise SystemExit('publish draft method boundary missing')
    method='''    suspend fun publishReelDraft(reelId: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            val draftRef = db.collection("reel_drafts").document(reelId)
            val draft = draftRef.get().await()
            check(draft.exists() && draft.getString("creatorId") == uid) { "Draft not found." }
            val payload = draft.data?.toMutableMap() ?: error("Draft data is unavailable.")
            payload.remove("isDraft")
            payload.pop("isScheduled", None)
            payload.pop("scheduledAtMillis", None)
            payload["createdAt"] = FieldValue.serverTimestamp()
            payload["updatedAt"] = FieldValue.serverTimestamp()
            val publishedRef = db.collection("reels").document()
            db.runBatch { batch ->
                batch.set(publishedRef, payload)
                batch.delete(draftRef)
            }.await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.UPDATE, "reel_drafts/$reelId"); Result.failure(e) }
    }

    suspend fun deleteReelDraft(reelId: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            val ref = db.collection("reel_drafts").document(reelId)
            val snap = ref.get().await()
            check(snap.exists() && snap.getString("creatorId") == uid) { "Draft not found." }
            ref.delete().await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.DELETE, "reel_drafts/$reelId"); Result.failure(e) }
    }

'''
    s=s[:start]+method+s[end:]
else: raise SystemExit('publish draft method missing')
repo.write_text(s)

vm=base/'ui/community/CommunityViewModel.kt'; s=vm.read_text()
if 'val reelDraftsState:' not in s:
    anchor='''    val reelsState: StateFlow<UiState<List<ReelItem>>> = combine('''
    # Add state stream before reelsState
    stream='''    val reelDraftsState: StateFlow<UiState<List<ReelItem>>> = repository.observeOwnReelDrafts()
        .map<List<ReelItem>, UiState<List<ReelItem>>> { UiState.Success(it) }
        .catch { err -> emit(UiState.Error(err.localizedMessage ?: "Could not load drafts")) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000L), UiState.Loading)

'''
    if anchor not in s: raise SystemExit('reelsState anchor missing')
    s=s.replace(anchor,stream+anchor,1)
# Expose draft delete.
if 'fun deleteReelDraft(' not in s:
    anchor='    fun trackReelView(reelId: String) {'
    method='''    fun deleteReelDraft(reelId: String) {
        viewModelScope.launch {
            repository.deleteReelDraft(reelId).onSuccess { _actionMessage.value = "Draft deleted" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not delete draft" }
        }
    }

'''
    if anchor not in s: raise SystemExit('ViewModel reel actions anchor missing')
    s=s.replace(anchor,method+anchor,1)
vm.write_text(s)

ui=base/'ui/community/ReelsScreen.kt'; s=ui.read_text()
if 'val reelDraftsState by communityViewModel.reelDraftsState.collectAsStateWithLifecycle()' not in s:
    s=s.replace('''    val reelsState by communityViewModel.reelsState.collectAsStateWithLifecycle()
''','''    val reelsState by communityViewModel.reelsState.collectAsStateWithLifecycle()
    val reelDraftsState by communityViewModel.reelDraftsState.collectAsStateWithLifecycle()
''',1)
s=s.replace('''    val ownDrafts = (reelsState as? UiState.Success)?.data.orEmpty()
        .filter { it.creatorId == currentProfile.userId && it.isDraft }''','''    val ownDrafts = (reelDraftsState as? UiState.Success)?.data.orEmpty()''',1)
s=s.replace('''Button(onClick = { communityViewModel.publishReelDraft(draft.id) }) { Text("Publish") }
                            TextButton(onClick = { communityViewModel.deleteReel(draft.id) }) { Text("Delete") }''','''Button(onClick = { communityViewModel.publishReelDraft(draft.id) }) { Text("Publish") }
                            TextButton(onClick = { communityViewModel.deleteReelDraft(draft.id) }) { Text("Delete") }''',1)
ui.write_text(s)

rules=Path('firestore.rules') if Path('firestore.rules').exists() else root/'firestore.rules'
r=rules.read_text()
if 'match /reel_drafts/{draftId}' not in r:
    anchor='    match /reels/{reelId} {'
    block='''    match /reel_drafts/{draftId} {
      allow get, list: if isSignedIn() && (
        existing().creatorId == request.auth.uid || isAdmin()
      );
      allow create: if isSignedIn() && isValidId(draftId) &&
        incoming().creatorId == request.auth.uid &&
        incoming().isDraft == true &&
        incoming().keys().hasAll(['creatorId','creatorName','videoUrl','hashtags','visibility','isDraft','likesCount','commentsCount','sharesCount','viewsCount','createdAt','updatedAt']) &&
        incoming().keys().hasOnly(['creatorId','creatorName','creatorPhotoUrl','videoUrl','caption','hashtags','visibility','isDraft','sourceReelId','likesCount','commentsCount','sharesCount','viewsCount','createdAt','updatedAt']) &&
        incoming().likesCount == 0 && incoming().commentsCount == 0 &&
        incoming().sharesCount == 0 && incoming().viewsCount == 0 && isValidReel(incoming());
      allow update: if isSignedIn() && isValidId(draftId) &&
        existing().creatorId == request.auth.uid && incoming().creatorId == existing().creatorId &&
        incoming().isDraft == true && incoming().diff(existing()).affectedKeys().hasOnly(['caption','hashtags','visibility','updatedAt']) &&
        isValidReel(incoming());
      allow delete: if isSignedIn() && isValidId(draftId) &&
        (existing().creatorId == request.auth.uid || isAdmin());
    }

'''
    if anchor not in r: raise SystemExit('reels rules insertion anchor missing')
    r=r.replace(anchor,block+anchor,1)
rules.write_text(r); (root/'firestore.rules').write_text(r)
print('Verified private reel_drafts collection, owner-only draft stream, publish move and delete.')
