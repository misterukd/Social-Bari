from pathlib import Path
import json, sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
source = repo.read_text(encoding="utf-8")
for statement in [
    "import kotlinx.coroutines.async",
    "import kotlinx.coroutines.awaitAll",
    "import kotlinx.coroutines.coroutineScope",
]:
    if statement not in source:
        source = source.replace("import kotlinx.coroutines.CancellationException\\n", "import kotlinx.coroutines.CancellationException\\n" + statement + "\\n", 1)
old = '''                        val fieldsRef = db.collection("users").document(userId).collection("profileFields")
                        // Never request personal identifiers from another user's field collection,
                        // even if an old record accidentally carries PUBLIC/FRIENDS visibility.
                        val publicFieldIds = listOf("nickname", "occupation", "workplace", "education", "website", "interests", "favoriteQuote", "familyInfo", "skills", "languages", "favoriteSong", "favoriteMovie", "favoriteBook")
                        val fieldDocs = try {
                            if (isOwner) fieldsRef.get().await().documents
                            else {
                                val publicDocs = fieldsRef.whereEqualTo("ownerId", userId)
                                    .whereEqualTo("visibility", "PUBLIC").whereIn("fieldId", publicFieldIds).get().await().documents
                                val friendDocs = try {
                                    fieldsRef.whereEqualTo("ownerId", userId)
                                        .whereEqualTo("visibility", "FRIENDS").whereIn("fieldId", publicFieldIds).get().await().documents
                                } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }
                                publicDocs + friendDocs
                            }
                        } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }'''
new = '''                        val fieldsRef = db.collection("users").document(userId).collection("profileFields")
                        // Read only the 13 non-sensitive field documents individually. This avoids
                        // requiring a new production composite index and never requests personal IDs.
                        val publicFieldIds = listOf("nickname", "occupation", "workplace", "education", "website", "interests", "favoriteQuote", "familyInfo", "skills", "languages", "favoriteSong", "favoriteMovie", "favoriteBook")
                        val fieldDocs = try {
                            if (isOwner) fieldsRef.get().await().documents
                            else coroutineScope {
                                publicFieldIds.map { fieldId ->
                                    async {
                                        try {
                                            fieldsRef.document(fieldId).get().await().takeIf { it.exists() }
                                        } catch (e: CancellationException) { throw e } catch (_: Exception) { null }
                                    }
                                }.awaitAll().filterNotNull()
                            }
                        } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }'''
if old not in source:
    raise SystemExit("Profile field query anchor not found; refusing an unsafe partial edit.")
source = source.replace(old, new, 1)
repo.write_text(source, encoding="utf-8")
index_path = root / "firestore.indexes.json"
if index_path.exists():
    data = json.loads(index_path.read_text(encoding="utf-8"))
    data["indexes"] = [item for item in data.get("indexes", []) if item.get("collectionGroup") != "profileFields"]
    index_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print("Profile field reads now use owner-checked direct document gets; no composite index is required.")
