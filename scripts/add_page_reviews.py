from pathlib import Path
import sys
root=Path(sys.argv[1]); base=root/'app/src/main/java/com/example'
def edit(rel, fn):
 p=base/rel; s=p.read_text(); n=fn(s); p.write_text(n)
def once(s,a,b,label):
 if a not in s: raise SystemExit(label+' anchor missing')
 return s.replace(a,b,1)
p=base/'data/model/CommunityAndCommerceModels.kt'; s=p.read_text()
if 'data class PageReview(' not in s:
 anchor='''data class PageFollower(
    @DocumentId val id: String = "",
    val pageId: String = "",
    val pageOwnerId: String = "",
    val userId: String = "",
    @ServerTimestamp val createdAt: Timestamp? = null
)'''
 model=anchor+'''

@Keep
@IgnoreExtraProperties
data class PageReview(
    @DocumentId val id: String = "",
    val pageId: String = "",
    val pageOwnerId: String = "",
    val userId: String = "",
    val userName: String = "",
    val userPhotoUrl: String? = null,
    val rating: Int = 5,
    val reviewText: String = "",
    @ServerTimestamp val createdAt: Timestamp? = null,
    @ServerTimestamp val updatedAt: Timestamp? = null
)'''
 s=once(s,anchor,model,'PageFollower model'); p.write_text(s)
p=base/'data/repository/ReelsGroupsPagesRepository.kt'; s=p.read_text()
if 'import com.example.data.model.PageReview' not in s: s=s.replace('import com.example.data.model.PageFollower\n','import com.example.data.model.PageFollower\nimport com.example.data.model.PageReview\n',1)
if 'fun observePageReviews(' not in s:
 anchor='    suspend fun createPage(\n'
 methods='''    fun observePageReviews(pageId: String): Flow<List<PageReview>> = flow {
        requireUserId()
        emitAll(db.collection("page_reviews").whereEqualTo("pageId", pageId)
            .orderBy("updatedAt", Query.Direction.DESCENDING).limit(100L).snapshots()
            .map { snap -> snap.documents.mapNotNull { it.toObject(PageReview::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE) } }
            .catch { error -> unwrapFlowError(error, OperationType.LIST, "page_reviews") })
    }

    suspend fun savePageReview(page: SocialPage, user: UserProfile, rating: Int, reviewText: String): Result<Unit> {
        return try {
            val uid = requireUserId()
            check(uid == user.userId) { "Profile mismatch." }
            check(uid != page.ownerId && uid !in page.adminIds) { "Page owners and admins cannot review their own Page." }
            check(rating in 1..5) { "Rating must be from 1 to 5." }
            val clean = reviewText.trim().take(1000)
            check(clean.isNotEmpty()) { "Please write a short review." }
            val id = "${page.id}_$uid"
            val ref = db.collection("page_reviews").document(id)
            val old = ref.get().await()
            val payload = mapOf(
                "pageId" to page.id, "pageOwnerId" to page.ownerId, "userId" to uid,
                "userName" to user.fullName.take(60), "userPhotoUrl" to (user.photoUrl ?: ""),
                "rating" to rating, "reviewText" to clean,
                "createdAt" to (old.get("createdAt") ?: FieldValue.serverTimestamp()),
                "updatedAt" to FieldValue.serverTimestamp()
            )
            ref.set(payload).await(); Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.WRITE, "page_reviews"); Result.failure(e) }
    }

    suspend fun deletePageReview(pageId: String): Result<Unit> {
        return try { val uid=requireUserId(); db.collection("page_reviews").document("${pageId}_$uid").delete().await(); Result.success(Unit) }
        catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.DELETE, "page_reviews"); Result.failure(e) }
    }

'''
 s=once(s,anchor,methods+anchor,'Page create method'); p.write_text(s)
p=base/'ui/community/CommunityViewModel.kt'; s=p.read_text()
if 'import com.example.data.model.PageReview' not in s: s=s.replace('import com.example.data.model.GroupMember\n','import com.example.data.model.GroupMember\nimport com.example.data.model.PageReview\n',1)
if 'val pageReviews:' not in s:
 anchor='    private val _pagePosts = MutableStateFlow<List<SocialPost>>(emptyList())\n    val pagePosts: StateFlow<List<SocialPost>> = _pagePosts.asStateFlow()\n'
 s=once(s,anchor,anchor+'\n    private val _pageReviews = MutableStateFlow<List<PageReview>>(emptyList())\n    val pageReviews: StateFlow<List<PageReview>> = _pageReviews.asStateFlow()\n    private var pageReviewsJob: Job? = null\n','Page review state')
 anchor='''    fun openPageDetail(pageId: String) {
        pagePostsJob?.cancel()
        pagePostsJob = viewModelScope.launch {
            repository.observePagePosts(pageId).collect { _pagePosts.value = it }
        }
    }'''
 repl=anchor+'''

    fun openPageReviews(pageId: String) {
        pageReviewsJob?.cancel()
        pageReviewsJob = viewModelScope.launch {
            repository.observePageReviews(pageId).collect { _pageReviews.value = it }
        }
    }

    fun savePageReview(page: SocialPage, user: UserProfile, rating: Int, text: String) {
        viewModelScope.launch {
            repository.savePageReview(page, user, rating, text)
                .onSuccess { _actionMessage.value = "Your Page review was saved" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not save review" }
        }
    }

    fun deletePageReview(pageId: String) {
        viewModelScope.launch {
            repository.deletePageReview(pageId)
                .onSuccess { _actionMessage.value = "Your review was deleted" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not delete review" }
        }
    }
'''
 s=once(s,anchor,repl,'openPageDetail'); p.write_text(s)
p=base/'ui/community/GroupsAndPagesScreens.kt'; s=p.read_text()
if 'val pageReviews by communityViewModel.pageReviews' not in s:
 anchor='    val pagePosts by communityViewModel.pagePosts.collectAsStateWithLifecycle()\n'
 s=once(s,anchor,anchor+'    val pageReviews by communityViewModel.pageReviews.collectAsStateWithLifecycle()\n','Page review collection')
 anchor='    var moderatorIdsDraft by remember(page?.id) { mutableStateOf(page?.moderatorIds?.joinToString(",").orEmpty()) }\n'
 s=once(s,anchor,anchor+'    var reviewRating by remember(pageId) { mutableStateOf(5) }\n    var reviewDraft by remember(pageId) { mutableStateOf("") }\n','Page review draft')
 s=once(s,'    LaunchedEffect(pageId) { communityViewModel.openPageDetail(pageId) }','    LaunchedEffect(pageId) { communityViewModel.openPageDetail(pageId); communityViewModel.openPageReviews(pageId) }','Page review observer')
 anchor='''                items(pagePosts.sortedWith(compareByDescending<SocialPost> { it.featured }.thenByDescending { it.featuredAt?.seconds ?: it.createdAt?.seconds ?: 0L }), key = { it.id }) { post ->'''
 block='''                item {
                    val myReview = pageReviews.firstOrNull { it.userId == currentProfile.userId }
                    val average = pageReviews.takeIf { it.isNotEmpty() }?.map { it.rating }?.average()
                    Card(Modifier.fillMaxWidth().widthIn(max = 640.dp), shape = RoundedCornerShape(8.dp)) {
                        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text("Reviews & recommendations", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            Text(if (average == null) "No ratings yet" else "${String.format(java.util.Locale.US, "%.1f", average)} / 5  •  ${pageReviews.size} reviews", color = MaterialTheme.colorScheme.primary)
                            if (currentProfile.userId != page.ownerId && currentProfile.userId !in page.adminIds) {
                                Text("Your rating", style = MaterialTheme.typography.labelLarge)
                                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                    (1..5).forEach { value -> TextButton(onClick = { reviewRating = value }) { Text(if (value <= reviewRating) "★" else "☆") } }
                                }
                                OutlinedTextField(value = reviewDraft.ifBlank { myReview?.reviewText.orEmpty() }, onValueChange = { reviewDraft = it.take(1000) }, modifier = Modifier.fillMaxWidth(), label = { Text("Write a recommendation (max 1000 characters)") }, minLines = 2, maxLines = 4)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(onClick = { communityViewModel.savePageReview(page, currentProfile, reviewRating, reviewDraft.ifBlank { myReview?.reviewText.orEmpty() }) }) { Text(if (myReview == null) "Post review" else "Update review") }
                                    if (myReview != null) OutlinedButton(onClick = { communityViewModel.deletePageReview(page.id); reviewDraft = "" }) { Text("Delete") }
                                }
                            }
                            pageReviews.forEach { review ->
                                HorizontalDivider()
                                Text("${review.userName}  •  ${"★".repeat(review.rating)}${"☆".repeat(5-review.rating)}", fontWeight = FontWeight.SemiBold)
                                if (review.reviewText.isNotBlank()) Text(review.reviewText)
                            }
                        }
                    }
                }

'''+anchor
 s=once(s,anchor,block,'Page review UI insertion'); p.write_text(s)
p=Path('firestore.rules') if Path('firestore.rules').exists() else root/'firestore.rules'; s=p.read_text()
if 'match /page_reviews/{reviewId}' not in s:
 block='''    match /page_reviews/{reviewId} {
      allow get, list: if isSignedIn();
      allow create: if isSignedIn() && reviewId == incoming().pageId + '_' + request.auth.uid &&
        incoming().userId == request.auth.uid && incoming().pageId is string &&
        exists(/databases/$(database)/documents/pages/$(incoming().pageId)) &&
        get(/databases/$(database)/documents/pages/$(incoming().pageId)).data.ownerId == incoming().pageOwnerId &&
        incoming().pageOwnerId != request.auth.uid &&
        !(request.auth.uid in get(/databases/$(database)/documents/pages/$(incoming().pageId)).data.adminIds) &&
        incoming().rating is int && incoming().rating >= 1 && incoming().rating <= 5 &&
        incoming().reviewText is string && incoming().reviewText.size() >= 1 && incoming().reviewText.size() <= 1000 &&
        incoming().userName is string && incoming().userName.size() >= 1 && incoming().userName.size() <= 60 &&
        incoming().keys().hasOnly(['pageId','pageOwnerId','userId','userName','userPhotoUrl','rating','reviewText','createdAt','updatedAt']) &&
        incoming().createdAt == request.time && incoming().updatedAt == request.time;
      allow update: if isSignedIn() && reviewId == existing().pageId + '_' + request.auth.uid &&
        existing().userId == request.auth.uid && incoming().userId == existing().userId &&
        incoming().pageId == existing().pageId && incoming().pageOwnerId == existing().pageOwnerId &&
        incoming().createdAt == existing().createdAt && incoming().rating is int &&
        incoming().rating >= 1 && incoming().rating <= 5 && incoming().reviewText is string &&
        incoming().reviewText.size() >= 1 && incoming().reviewText.size() <= 1000 &&
        incoming().diff(existing()).affectedKeys().hasOnly(['rating','reviewText','userName','userPhotoUrl','updatedAt']) &&
        incoming().updatedAt == request.time;
      allow delete: if isSignedIn() && existing().userId == request.auth.uid && reviewId == existing().pageId + '_' + request.auth.uid;
    }

'''
 s=once(s,'    match /page_followers/{followId} {',block+'    match /page_followers/{followId} {','page_followers rules'); p.write_text(s)
(root/'firestore.rules').write_text(s)
print('Page Reviews, Ratings and Recommendations integration applied.')
