from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/data/repository/FeedRepository.kt"
s = p.read_text(encoding="utf-8")

if "observeBlockedUserIds(uid)" in s and "fun observeComments(targetId:" in s:
    start = s.index("    fun observeComments(targetId:")
    end = s.find("\n    fun ", start + 8)
    if end < 0:
        end = s.rfind("\n}")
    fn = s[start:end]
    fn = fn.replace(
        '.orderBy("createdAt", Query.Direction.ASCENDING)\n                    .limit(100L)',
        '.limit(100L)',
        1
    )
    old_filter = ".filter { it.authorId !in blockedIds }"
    new_filter = """.filter { it.authorId !in blockedIds }.sortedWith(
                    compareBy<PostComment> { it.createdAt?.seconds ?: Long.MIN_VALUE }
                        .thenBy { it.createdAt?.nanoseconds ?: 0 }
                        .thenBy { it.id }
                )"""
    if old_filter in fn and "compareBy<PostComment>" not in fn:
        fn = fn.replace(old_filter, new_filter, 1)
    s = s[:start] + fn + s[end:]
    p.write_text(s, encoding="utf-8")
    print("Updated blocked-aware comments query; comments are sorted locally without a composite index.")
    raise SystemExit(0)

old = """    fun observeComments(targetId: String): Flow<List<PostComment>> = flow {
        requireUserId()
        val path = "comments"
        emitAll(
            db.collection("comments")
                .whereEqualTo("targetId", targetId)
                .whereEqualTo("audience", "PUBLIC")
                .orderBy("createdAt", Query.Direction.ASCENDING)
                .limit(100L)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(PostComment::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }
                .catch { error -> unwrapFlowError(error, OperationType.LIST, path) }
        )
    }"""
new = """    fun observeComments(targetId: String): Flow<List<PostComment>> = flow {
        requireUserId()
        require(targetId.isNotBlank()) { "Post ID is missing; cannot load comments." }
        val path = "comments"
        val query = db.collection("comments")
            .whereEqualTo("targetId", targetId)
            .whereEqualTo("audience", "PUBLIC")
            .limit(100L)

        emitAll(
            query.snapshots()
                .map { snap ->
                    snap.documents.mapNotNull { document ->
                        document.toObject(
                            PostComment::class.java,
                            DocumentSnapshot.ServerTimestampBehavior.ESTIMATE
                        )
                    }.sortedWith(
                        compareBy<PostComment> { it.createdAt?.seconds ?: Long.MIN_VALUE }
                            .thenBy { it.createdAt?.nanoseconds ?: 0 }
                            .thenBy { it.id }
                    )
                }
                .catch { error -> unwrapFlowError(error, OperationType.LIST, path) }
        )
    }"""
if old not in s:
    raise SystemExit("observeComments source block did not match; no change made")
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("Updated comments query: removed server-side createdAt ordering; sort fetched comments locally.")
