from pathlib import Path
import sys
root = Path(sys.argv[1])
def edit(rel, fn):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    n = fn(s)
    if n != s: p.write_text(n, encoding="utf-8")
    return n

def model(s):
    a = "    val sharesCount: Long = 0L,\n    @ServerTimestamp val createdAt: Timestamp? = null,"
    b = "    val sharesCount: Long = 0L,\n    val featured: Boolean = false,\n    @ServerTimestamp val featuredAt: Timestamp? = null,\n    @ServerTimestamp val createdAt: Timestamp? = null,"
    if "val featured: Boolean = false" not in s:
        if a not in s: raise SystemExit("SocialPost model anchor missing")
        s = s.replace(a, b, 1)
    return s
edit("app/src/main/java/com/example/data/model/FeedAndStoriesModels.kt", model)

def repo(s):
    a = "    suspend fun togglePostReaction("
    method = '''    suspend fun setPagePostFeatured(post: SocialPost, featured: Boolean): Result<Unit> {
        return try {
            val uid = requireUserId()
            val pageId = post.pageId ?: throw IllegalArgumentException("This post is not attached to a Page.")
            val page = db.collection("pages").document(pageId).get().await()
            check(page.exists()) { "Page not found." }
            val ownerId = page.getString("ownerId")
            val admins = page.get("adminIds") as? List<*>
            check(uid == ownerId || uid in (admins?.filterIsInstance<String>() ?: emptyList())) {
                "Only Page owners and admins can feature Page posts."
            }
            db.collection("posts").document(post.id).update(
                mapOf(
                    "featured" to featured,
                    "featuredAt" to if (featured) FieldValue.serverTimestamp() else null,
                    "updatedAt" to FieldValue.serverTimestamp()
                )
            ).await()
            Result.success(Unit)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "posts/" + post.id)
            Result.failure(e)
        }
    }

'''
    if "suspend fun setPagePostFeatured(" not in s:
        if a not in s: raise SystemExit("FeedRepository feature insertion anchor missing")
        s = s.replace(a, method + a, 1)
    return s
edit("app/src/main/java/com/example/data/repository/FeedRepository.kt", repo)

def vm(s):
    a = "    fun onPagePostPublished(pageId: String) {"
    method = '''    fun setPagePostFeatured(post: SocialPost, featured: Boolean) {
        viewModelScope.launch {
            feedRepository.setPagePostFeatured(post, featured)
                .onSuccess { _actionMessage.value = if (featured) "Post featured on Page" else "Post unfeatured" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update featured post" }
        }
    }

'''
    if "fun setPagePostFeatured(" not in s:
        if a not in s: raise SystemExit("CommunityViewModel feature insertion anchor missing")
        s = s.replace(a, method + a, 1)
    return s
edit("app/src/main/java/com/example/ui/community/CommunityViewModel.kt", vm)

def screen(s):
    old = '''                items(pagePosts, key = { it.id }) { post ->
                    val myReaction = feedData?.reactionsByTarget?.get("POST_\${post.id}")
                    val isSaved = post.id in (feedData?.savedItemIds ?: emptySet())
                    FeedPostCard(
                        post = post,
                        currentUserId = currentProfile.userId,
                        myReaction = myReaction,
                        isSaved = isSaved,
                        onAuthorClick = {},
                        onReactionSelected = { feedViewModel.toggleReaction(post, currentProfile, it) },
                        onOpenComments = {
                            commentsPost = post
                            feedViewModel.openComments(post.id)
                        },
                        onShareClick = { feedViewModel.sharePost(post, currentProfile, null) },
                        onSaveToggle = { feedViewModel.toggleSavePost(post, isSaved) },
                        onEditPost = {},
                        onDeletePost = { feedViewModel.deletePost(post.id) },
                        onReportPost = { showReportDialog = true }
                    )
                }'''
    new = '''                items(pagePosts.sortedWith(compareByDescending<SocialPost> { it.featured }.thenByDescending { it.featuredAt?.seconds ?: it.createdAt?.seconds ?: 0L }), key = { it.id }) { post ->
                    val myReaction = feedData?.reactionsByTarget?.get("POST_" + post.id)
                    val isSaved = post.id in (feedData?.savedItemIds ?: emptySet())
                    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        if (isAdmin && post.pageId == page.id) {
                            OutlinedButton(
                                onClick = { communityViewModel.setPagePostFeatured(post, !post.featured) },
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text(if (post.featured) "★ Unfeature this post" else "☆ Feature this post")
                            }
                        }
                        if (post.featured) {
                            Text("★ Featured by this Page", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelMedium)
                        }
                        FeedPostCard(
                            post = post,
                            currentUserId = currentProfile.userId,
                            myReaction = myReaction,
                            isSaved = isSaved,
                            onAuthorClick = {},
                            onReactionSelected = { feedViewModel.toggleReaction(post, currentProfile, it) },
                            onOpenComments = {
                                commentsPost = post
                                feedViewModel.openComments(post.id)
                            },
                            onShareClick = { feedViewModel.sharePost(post, currentProfile, null) },
                            onSaveToggle = { feedViewModel.toggleSavePost(post, isSaved) },
                            onEditPost = {},
                            onDeletePost = { feedViewModel.deletePost(post.id) },
                            onReportPost = { showReportDialog = true }
                        )
                    }
                }'''
    if "★ Unfeature this post" not in s:
        if old not in s: raise SystemExit("Page post list UI anchor missing")
        s = s.replace(old, new, 1)
    return s
edit("app/src/main/java/com/example/ui/community/GroupsAndPagesScreens.kt", screen)
print("Integrated Firestore-backed Page Featured Posts with owner/admin-only controls and featured-first ordering.")
