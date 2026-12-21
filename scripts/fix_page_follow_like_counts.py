from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/data/repository/ReelsGroupsPagesRepository.kt"
s = p.read_text(encoding="utf-8")
start = s.index("    suspend fun toggleFollowPage(")
end = s.index("\n    suspend fun incrementPagePostCount", start)
block = s[start:end]
if 'val oldLikes = pSnap.getLong("likesCount")' in block:
    new = '''    suspend fun toggleFollowPage(page: SocialPage, currentlyFollowing: Boolean): Result<Unit> {
        val uid = auth.currentUser?.uid ?: return Result.failure(IllegalStateException("Sign in required."))
        val followId = "${page.id}_$uid"
        val followRef = db.collection("page_followers").document(followId)
        val pageRef = db.collection("pages").document(page.id)
        return try {
            db.runTransaction { tx ->
                val fSnap = tx.get(followRef)
                val pSnap = tx.get(pageRef)
                val oldFollowers = pSnap.getLong("followersCount") ?: 0L
                if (currentlyFollowing || fSnap.exists()) {
                    if (fSnap.exists()) tx.delete(followRef)
                    if (pSnap.exists() && fSnap.exists()) {
                        tx.update(pageRef, mapOf(
                            "followersCount" to maxOf(0L, oldFollowers - 1L),
                            "updatedAt" to FieldValue.serverTimestamp()
                        ))
                    }
                } else {
                    tx.set(followRef, mapOf(
                        "pageId" to page.id,
                        "pageOwnerId" to page.ownerId,
                        "userId" to uid,
                        "createdAt" to FieldValue.serverTimestamp()
                    ))
                    if (pSnap.exists()) {
                        tx.update(pageRef, mapOf(
                            "followersCount" to oldFollowers + 1L,
                            "updatedAt" to FieldValue.serverTimestamp()
                        ))
                    }
                }
            }.await()
            Result.success(Unit)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.WRITE, "page_followers/$followId")
            Result.failure(e)
        }
    }
'''
    s = s[:start] + new + s[end:]
p.write_text(s, encoding="utf-8")
block = s[s.index("    suspend fun toggleFollowPage("):s.index("\n    suspend fun incrementPagePostCount")]
if 'oldLikes' in block or '"likesCount"' in block:
    raise Exception("Follow action still changes Page likes")
print("Verified Page Follow updates follower count only; Page likes are independent.")
