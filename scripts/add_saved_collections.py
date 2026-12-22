from pathlib import Path
import sys

root = Path(sys.argv[1])
model = root / "app/src/main/java/com/example/data/model/FeedAndStoriesModels.kt"
repo = root / "app/src/main/java/com/example/data/repository/FeedRepository.kt"
vm = root / "app/src/main/java/com/example/ui/home/FeedViewModel.kt"
cards = root / "app/src/main/java/com/example/ui/home/PostComposerAndCards.kt"
home = root / "app/src/main/java/com/example/ui/home/HomeScreen.kt"
rules = root / "firestore.rules"

def edit(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    if new in s:
        return s
    if old not in s:
        raise SystemExit(f"{label}: source anchor missing in {path.name}")
    s = s.replace(old, new, 1)
    path.write_text(s, encoding="utf-8")
    return s

edit(model,
'''    val titlePreview: String? = null,
    @ServerTimestamp val createdAt: Timestamp? = null
)''',
'''    val titlePreview: String? = null,
    val collectionName: String = "Saved",
    @ServerTimestamp val createdAt: Timestamp? = null
)''', "SavedItem collection model")

edit(repo,
'''    suspend fun reportContent(targetType: String, targetId: String, reason: String, details: String?): Result<Unit> {''',
'''    suspend fun updateSavedItemCollection(itemId: String, collectionName: String): Result<Unit> {
        val uid = auth.currentUser?.uid ?: return Result.failure(IllegalStateException("Sign in required."))
        val safeName = collectionName.trim().take(32).ifBlank { "Saved" }
        val saveId = "${uid}_$itemId"
        return try {
            db.collection("saved_posts").document(saveId)
                .update("collectionName", safeName).await()
            Result.success(Unit)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "saved_posts/$saveId")
            Result.failure(e)
        }
    }

    suspend fun reportContent(targetType: String, targetId: String, reason: String, details: String?): Result<Unit> {''', "Saved collection repository")

edit(vm,
'''    fun toggleSavePost(post: SocialPost, currentlySaved: Boolean) {''',
'''    fun moveSavedItemToCollection(item: SavedItem, collectionName: String) {
        viewModelScope.launch {
            feedRepository.updateSavedItemCollection(item.itemId, collectionName)
                .onSuccess { _actionMessage.value = "Moved to $collectionName" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update collection" }
        }
    }

    fun toggleSavePost(post: SocialPost, currentlySaved: Boolean) {''', "Saved collection viewmodel")

s = cards.read_text(encoding="utf-8")
if "onMoveToCollection: (SavedItem, String) -> Unit" not in s:
    s = s.replace(
'''fun SavedItemsDialog(
    savedItems: List<SavedItem>,
    onDismiss: () -> Unit
) {''',
'''fun SavedItemsDialog(
    savedItems: List<SavedItem>,
    onDismiss: () -> Unit,
    onMoveToCollection: (SavedItem, String) -> Unit
) {''', 1)
if "listOf(\"Favorites\", \"Watch later\", \"Read later\")" not in s:
    old = '''                                Text(item.titlePreview ?: item.itemId, style = MaterialTheme.typography.bodyMedium, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            }'''
    new = '''                                Text(item.titlePreview ?: item.itemId, style = MaterialTheme.typography.bodyMedium, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                Text("Collection: ${item.collectionName}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                    listOf("Favorites", "Watch later", "Read later").forEach { collection ->
                                        FilterChip(
                                            selected = item.collectionName == collection,
                                            onClick = { onMoveToCollection(item, collection) },
                                            label = { Text(collection, maxLines = 1) }
                                        )
                                    }
                                }
                            }'''
    if old not in s:
        raise SystemExit("Saved items row anchor missing")
    s = s.replace(old, new, 1)
    cards.write_text(s, encoding="utf-8")

edit(home,
'''        SavedItemsDialog(savedItems = saved, onDismiss = { showSavedDialog = false })''',
'''        SavedItemsDialog(
            savedItems = saved,
            onDismiss = { showSavedDialog = false },
            onMoveToCollection = { item, collection -> feedViewModel.moveSavedItemToCollection(item, collection) }
        )''', "Saved collection HomeScreen wiring")

# Permit only the owning user to change the collection label on their saved item.
rule_text = rules.read_text(encoding="utf-8")
old_rule = """      allow update: if false;
      allow delete: if isSignedIn() && isValidId(saveId) && existing().userId == request.auth.uid;"""
new_rule = """      allow update: if isSignedIn() && isValidId(saveId) &&
                       existing().userId == request.auth.uid &&
                       request.resource.data.diff(resource.data).affectedKeys().hasOnly(['collectionName']) &&
                       request.resource.data.collectionName is string &&
                       request.resource.data.collectionName.size() >= 1 &&
                       request.resource.data.collectionName.size() <= 32;
      allow delete: if isSignedIn() && isValidId(saveId) && existing().userId == request.auth.uid;"""
if new_rule not in rule_text:
    if old_rule not in rule_text:
        raise SystemExit("Saved collection Firestore rule anchor missing")
    rule_text = rule_text.replace(old_rule, new_rule, 1)
rule_text = rule_text.replace(
    "incoming().keys().hasOnly(['userId', 'itemId', 'itemType', 'titlePreview', 'createdAt'])",
    "incoming().keys().hasOnly(['userId', 'itemId', 'itemType', 'titlePreview', 'collectionName', 'createdAt'])",
    1
)
helper_old = """             (!('titlePreview' in data) || (data.titlePreview is string && data.titlePreview.size() <= 160)) &&
             isValidTimestamp(data.createdAt);"""
helper_new = """             (!('titlePreview' in data) || (data.titlePreview is string && data.titlePreview.size() <= 160)) &&
             (!('collectionName' in data) || (data.collectionName is string && data.collectionName.size() >= 1 && data.collectionName.size() <= 32)) &&
             isValidTimestamp(data.createdAt);"""
if helper_new not in rule_text:
    if helper_old not in rule_text:
        raise SystemExit("Saved item validator rule anchor missing")
    rule_text = rule_text.replace(helper_old, helper_new, 1)
rules.write_text(rule_text, encoding="utf-8")

checks = [
    (model, "val collectionName: String = \"Saved\""),
    (repo, "suspend fun updateSavedItemCollection"),
    (vm, "fun moveSavedItemToCollection"),
    (cards, "onMoveToCollection: (SavedItem, String) -> Unit"),
    (cards, "listOf(\"Favorites\", \"Watch later\", \"Read later\")"),
    (home, "onMoveToCollection = { item, collection ->"),
]
for path, needle in checks:
    if needle not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"Saved Collections verification failed: {needle}")
print("Saved Collections integrated: Firestore persistence, ViewModel action, and collection assignment UI.")
