from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example/data/repository"

def edit(name, fn):
    p = base / name
    s = p.read_text()
    s2 = fn(s)
    p.write_text(s2)

def feed(s):
    if "private fun observeBlockedUserIds(uid: String)" in s:
        return s
    s = s.replace("import kotlinx.coroutines.flow.catch\n", "import kotlinx.coroutines.flow.catch\nimport kotlinx.coroutines.flow.combine\n", 1)
    anchor = """    private fun requireUserId(): String =
        auth.currentUser?.uid ?: throw IllegalStateException("Sign in required.")
"""
    helper = anchor + """
    private fun observeBlockedUserIds(uid: String): Flow<Set<String>> =
        db.collection("blocks").whereEqualTo("blockerId", uid).snapshots().map { snapshot ->
            snapshot.documents.mapNotNull { it.getString("blockedId") }.toSet()
        }
"""
    assert s.count(anchor) == 1
    s = s.replace(anchor, helper, 1)
    s = s.replace("""        requireUserId()
        val path = "posts"
        emitAll(
            db.collection("posts")
                .whereEqualTo("visibility", PostVisibility.PUBLIC.name)
                .orderBy("createdAt", Query.Direction.DESCENDING)
                .limit(limitCount)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(SocialPost::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }""",
"""        val uid = requireUserId()
        val path = "posts"
        emitAll(
            combine(
                db.collection("posts")
                    .whereEqualTo("visibility", PostVisibility.PUBLIC.name)
                    .orderBy("createdAt", Query.Direction.DESCENDING)
                    .limit(limitCount)
                    .snapshots(),
                observeBlockedUserIds(uid)
            ) { snap, blockedIds ->
                snap.documents.mapNotNull {
                    it.toObject(SocialPost::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                }.filter { it.authorId !in blockedIds }
            }""",1)
    s=s.replace("""            requireUserId()
            var q = db.collection("posts")""","""            val uid = requireUserId()
            var q = db.collection("posts")""",1)
    s=s.replace("""            val items = snap.documents.mapNotNull {
                it.toObject(SocialPost::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
            }
            Result.success(""","""            val blockedIds = loadBlockedUserIds(uid)
            val items = snap.documents.mapNotNull {
                it.toObject(SocialPost::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
            }.filter { it.authorId !in blockedIds }
            Result.success(""",1)
    # Add one-shot helper for pagination.
    anchor = """    private fun observeBlockedUserIds(uid: String): Flow<Set<String>> =
        db.collection("blocks").whereEqualTo("blockerId", uid).snapshots().map { snapshot ->
            snapshot.documents.mapNotNull { it.getString("blockedId") }.toSet()
        }
"""
    s=s.replace(anchor,anchor+"""
    private suspend fun loadBlockedUserIds(uid: String): Set<String> =
        db.collection("blocks").whereEqualTo("blockerId", uid).get().await()
            .documents.mapNotNull { it.getString("blockedId") }.toSet()
""",1)
    s=s.replace("""        requireUserId()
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
                }""",
"""        val uid = requireUserId()
        val path = "comments"
        emitAll(
            combine(
                db.collection("comments")
                    .whereEqualTo("targetId", targetId)
                    .whereEqualTo("audience", "PUBLIC")
                    .orderBy("createdAt", Query.Direction.ASCENDING)
                    .limit(100L)
                    .snapshots(),
                observeBlockedUserIds(uid)
            ) { snap, blockedIds ->
                snap.documents.mapNotNull {
                    it.toObject(PostComment::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                }.filter { it.authorId !in blockedIds }
            }""",1)
    return s

def social(s):
    if "private fun observeBlockedUserIds(uid: String)" in s:
        return s
    s=s.replace("import kotlinx.coroutines.flow.catch\n","import kotlinx.coroutines.flow.catch\nimport kotlinx.coroutines.flow.combine\n",1)
    anchor="""    private fun requireUserId(): String {
        return auth.currentUser?.uid
            ?: throw IllegalStateException("Sign in required.")
    }
"""
    helper=anchor+"""
    private fun observeBlockedUserIds(uid: String): Flow<Set<String>> =
        db.collection("blocks").whereEqualTo("blockerId", uid).snapshots().map { snapshot ->
            snapshot.documents.mapNotNull { it.getString("blockedId") }.toSet()
        }

    private suspend fun loadBlockedUserIds(uid: String): Set<String> =
        db.collection("blocks").whereEqualTo("blockerId", uid).get().await()
            .documents.mapNotNull { it.getString("blockedId") }.toSet()
"""
    assert s.count(anchor)==1
    s=s.replace(anchor,helper,1)
    s=s.replace("""                .limit(limitCount)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(UserProfile::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }.filter { it.userId != uid && it.accountStatus != "SUSPENDED" }
                }""",
"""                .limit(limitCount)
                .snapshots()
                .let { usersFlow ->
                    combine(usersFlow, observeBlockedUserIds(uid)) { snap, blockedIds ->
                        snap.documents.mapNotNull {
                            it.toObject(UserProfile::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        }.filter { it.userId != uid && it.userId !in blockedIds && it.accountStatus != "SUSPENDED" }
                    }
                }""",1)
    s=s.replace("""            requireUserId()
            val doc = db.collection("users").document(targetUserId).get().await()
            val profile = doc.toObject""",
"""            val uid = requireUserId()
            if (targetUserId in loadBlockedUserIds(uid)) return Result.success(null)
            val doc = db.collection("users").document(targetUserId).get().await()
            val profile = doc.toObject""",1)
    s=s.replace("""            requireUserId()
            val results = mutableListOf<UserProfile>()
            friendIds.distinct().take(30).forEach { fid ->
                val doc = db.collection("users").document(fid).get().await()""",
"""            val uid = requireUserId()
            val blockedIds = loadBlockedUserIds(uid)
            val results = mutableListOf<UserProfile>()
            friendIds.distinct().filterNot { it in blockedIds }.take(30).forEach { fid ->
                val doc = db.collection("users").document(fid).get().await()""",1)
    # Filter both friend requests and friendship rows reactively.
    s=s.replace("""                .whereArrayContains("participantIds", uid)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(FriendRequest::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }""",
"""                .whereArrayContains("participantIds", uid)
                .snapshots()
                .let { requestsFlow ->
                    combine(requestsFlow, observeBlockedUserIds(uid)) { snap, blockedIds ->
                        snap.documents.mapNotNull {
                            it.toObject(FriendRequest::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        }.filter { request ->
                            request.participantIds.filterNot { it == uid }.none { it in blockedIds }
                        }
                    }
                }""",1)
    s=s.replace("""                .whereArrayContains("userIds", uid)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(Friendship::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }""",
"""                .whereArrayContains("userIds", uid)
                .snapshots()
                .let { friendshipsFlow ->
                    combine(friendshipsFlow, observeBlockedUserIds(uid)) { snap, blockedIds ->
                        snap.documents.mapNotNull {
                            it.toObject(Friendship::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        }.filter { friendship ->
                            friendship.userIds.filterNot { it == uid }.none { it in blockedIds }
                        }
                    }
                }""",1)
    return s

def notifications(s):
    if "private fun observeBlockedUserIds(uid: String)" in s:
        return s
    s=s.replace("import kotlinx.coroutines.flow.catch\n","import kotlinx.coroutines.flow.catch\nimport kotlinx.coroutines.flow.combine\n",1)
    anchor="""    private fun requireUserId(): String =
        auth.currentUser?.uid ?: throw IllegalStateException("Sign in required.")
"""
    helper=anchor+"""
    private fun observeBlockedUserIds(uid: String): Flow<Set<String>> =
        db.collection("blocks").whereEqualTo("blockerId", uid).snapshots().map { snapshot ->
            snapshot.documents.mapNotNull { it.getString("blockedId") }.toSet()
        }
"""
    assert s.count(anchor)==1
    s=s.replace(anchor,helper,1)
    s=s.replace("""        val uid = requireUserId()
        val path = "notifications"
        emitAll(
            db.collection("notifications")
                .whereEqualTo("recipientId", uid)
                .orderBy("createdAt", Query.Direction.DESCENDING)
                .limit(50L)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(SocialNotification::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }""",
"""        val uid = requireUserId()
        val path = "notifications"
        emitAll(
            combine(
                db.collection("notifications")
                    .whereEqualTo("recipientId", uid)
                    .orderBy("createdAt", Query.Direction.DESCENDING)
                    .limit(50L)
                    .snapshots(),
                observeBlockedUserIds(uid)
            ) { snap, blockedIds ->
                snap.documents.mapNotNull {
                    it.toObject(SocialNotification::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                }.filter { it.actorId !in blockedIds }
            }""",1)
    return s

def messenger(s):
    if "private fun observeBlockedUserIds(uid: String)" in s:
        return s
    s=s.replace("import kotlinx.coroutines.flow.catch\n","import kotlinx.coroutines.flow.catch\nimport kotlinx.coroutines.flow.combine\n",1)
    anchor="""    private fun requireUserId(): String =
        auth.currentUser?.uid ?: throw IllegalStateException("Sign in required.")
"""
    helper=anchor+"""
    private fun observeBlockedUserIds(uid: String): Flow<Set<String>> =
        db.collection("blocks").whereEqualTo("blockerId", uid).snapshots().map { snapshot ->
            snapshot.documents.mapNotNull { it.getString("blockedId") }.toSet()
        }
"""
    assert s.count(anchor)==1
    s=s.replace(anchor,helper,1)
    s=s.replace("""                .limit(50L)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(Conversation::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }""",
"""                .limit(50L)
                .snapshots()
                .let { conversationsFlow ->
                    combine(conversationsFlow, observeBlockedUserIds(uid)) { snap, blockedIds ->
                        snap.documents.mapNotNull {
                            it.toObject(Conversation::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                        }.filter { conversation ->
                            conversation.participantIds.filterNot { it == uid }.none { it in blockedIds }
                        }
                    }
                }""",1)
    return s

edit("FeedRepository.kt", feed)
edit("SocialGraphRepository.kt", social)
edit("StoriesAndNotificationsRepository.kt", notifications)
edit("MessengerRepository.kt", messenger)
print("Added reactive own-block filtering for public feed, comments, profile discovery, friend lists/requests, notifications and inbox conversations.")
