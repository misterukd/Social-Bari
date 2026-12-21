from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"
repo = base / "data/repository/ReelsGroupsPagesRepository.kt"
vm = base / "ui/community/CommunityViewModel.kt"
ui = base / "ui/community/ReelsScreen.kt"

# createReel accepts an optional source ID so attributed remixes persist correctly.
s = repo.read_text()
old_sig = """        visibility: String,
        isDraft: Boolean = false
    ): Result<Unit> {"""
new_sig = """        visibility: String,
        isDraft: Boolean = false,
        sourceReelId: String? = null
    ): Result<Unit> {"""
if old_sig in s:
    s = s.replace(old_sig, new_sig, 1)
elif "sourceReelId: String? = null" not in s:
    raise SystemExit("Repository createReel signature anchor missing")
if 'sourceReelId?.let { put("sourceReelId", it) }' not in s:
    anchor = '                put("isDraft", isDraft)'
    if anchor not in s:
        raise SystemExit("Repository Reel payload anchor missing")
    s = s.replace(anchor, anchor + '\n                sourceReelId?.let { put("sourceReelId", it) }', 1)

if "suspend fun updateReelCaption(" not in s:
    anchor = "    suspend fun deleteReel(reelId: String): Result<Unit> {"
    method = '''    suspend fun updateReelCaption(reelId: String, caption: String, hashtags: List<String>, visibility: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            val cleanTags = hashtags.mapNotNull { tag ->
                val clean = tag.trim().removePrefix("#").take(38)
                if (clean.isNotEmpty()) clean.lowercase() else null
            }.distinct().take(10)
            val ref = db.collection("reels").document(reelId)
            db.runTransaction { tx ->
                val snap = tx.get(ref)
                check(snap.exists() && snap.getString("creatorId") == uid && snap.getBoolean("isDraft") != true) {
                    "Reel not found or not yours."
                }
                tx.update(ref, mapOf(
                    "caption" to caption.trim().take(500),
                    "hashtags" to cleanTags,
                    "visibility" to if (visibility == "FRIENDS") "FRIENDS" else "PUBLIC",
                    "updatedAt" to FieldValue.serverTimestamp()
                ))
            }.await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "reels/$reelId")
            Result.failure(e)
        }
    }

'''
    if anchor not in s:
        raise SystemExit("Repository deleteReel anchor missing")
    s = s.replace(anchor, method + anchor, 1)
repo.write_text(s)

# Add ViewModel edit operation.
s = vm.read_text()
if "fun updateReelCaption(" not in s:
    anchor = "    fun publishReelDraft(reelId: String) {"
    method = '''    fun updateReelCaption(reelId: String, caption: String, hashtagsRaw: String, visibility: String) {
        viewModelScope.launch {
            val tags = hashtagsRaw.split(",", " ").filter { it.isNotBlank() }
            repository.updateReelCaption(reelId, caption, tags, visibility)
                .onSuccess { _actionMessage.value = "Reel updated" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update Reel" }
        }
    }

'''
    if anchor not in s:
        raise SystemExit("ViewModel publishReelDraft anchor missing")
    s = s.replace(anchor, method + anchor, 1)
s = s.replace(chr(92) + "$" + "{source.creatorName}", "$" + "{source.creatorName}")
s = s.replace(chr(92) + "$" + "{source.caption.orEmpty()}", "$" + "{source.caption.orEmpty()}")
vm.write_text(s)

# Ensure edit dialog has its state and use a literal button label available in every source bundle.
s = ui.read_text()
if "var editingReel by remember" not in s:
    anchor = """    var showCreateReelDialog by remember { mutableStateOf(false) }
    var showDraftsDialog by remember { mutableStateOf(false) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }"""
    replacement = """    var showCreateReelDialog by remember { mutableStateOf(false) }
    var showDraftsDialog by remember { mutableStateOf(false) }
    var editingReel by remember { mutableStateOf<ReelItem?>(null) }
    var commentsReel by remember { mutableStateOf<ReelItem?>(null) }"""
    if anchor not in s:
        raise SystemExit("ReelsScreen editing state anchor missing")
    s = s.replace(anchor, replacement, 1)
s = s.replace('stringResource(R.string.action_done)', '"Done"')
ui.write_text(s)
print("Reel editing/remix compile fixes applied: source attribution, owner edit action and dialog state.")
