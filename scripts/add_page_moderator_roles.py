from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(rel,fn):
 p=root/rel; s=p.read_text(); n=fn(s); p.write_text(n); return n
def once(s,a,b,label):
 if a not in s: raise SystemExit(label+" anchor missing")
 return s.replace(a,b,1)
def model(s):
 return once(s,'    val adminIds: List<String> = emptyList(),\n    val audience: String = "PUBLIC",','    val adminIds: List<String> = emptyList(),\n    val moderatorIds: List<String> = emptyList(),\n    val audience: String = "PUBLIC",','SocialPage model')
edit("app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt",model)
def repo(s):
 a='    suspend fun toggleFollowPage(page: SocialPage, currentlyFollowing: Boolean): Result<Unit> {'
 method='''    suspend fun updatePageModerators(page: SocialPage, moderatorIds: List<String>): Result<Unit> {
        return try {
            val uid = requireUserId()
            check(uid == page.ownerId) { "Only the Page owner can manage moderators." }
            val cleanIds = moderatorIds.map { it.trim() }.filter { it.matches(Regex("^[A-Za-z0-9_-]{1,128}$")) && it != uid }.distinct().take(50)
            db.collection("pages").document(page.id).update(mapOf(
                "moderatorIds" to cleanIds,
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "pages/${page.id}")
            Result.failure(e)
        }
    }

'''
 return once(s,a,method+a,'Page moderator repository')
edit("app/src/main/java/com/example/data/repository/ReelsGroupsPagesRepository.kt",repo)
def vm(s):
 a='    fun toggleFollowPage(page: SocialPage, currentlyFollowing: Boolean) {'
 method='''    fun updatePageModerators(page: SocialPage, moderatorIds: List<String>) {
        viewModelScope.launch {
            repository.updatePageModerators(page, moderatorIds)
                .onSuccess { _actionMessage.value = "Page moderators updated" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not update moderators" }
        }
    }

'''
 return once(s,a,method+a,'Page moderator viewmodel')
edit("app/src/main/java/com/example/ui/community/CommunityViewModel.kt",vm)
def screen(s):
 start=s.index('fun PageDetailScreen(')
 end=s.find('\n@Composable',start)
 if end<0: end=len(s)
 block=s[start:end]
 block=once(block,'    var showReportDialog by remember { mutableStateOf(false) }','    var showReportDialog by remember { mutableStateOf(false) }\n    var moderatorIdsDraft by remember(page?.id) { mutableStateOf(page?.moderatorIds?.joinToString(",").orEmpty()) }','Page moderator state')
 anchor='''                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(onClick = { communityViewModel.toggleFollowPage(page, following) }) {'''
 insert='''                            if (isAdmin) {
                                Text("Page moderators", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                if (page.moderatorIds.isNotEmpty()) Text("Current moderators: " + page.moderatorIds.joinToString(", "), style = MaterialTheme.typography.bodySmall)
                                if (page.ownerId == currentProfile.userId) {
                                    OutlinedTextField(
                                        value = moderatorIdsDraft,
                                        onValueChange = { if (it.length <= 3000) moderatorIdsDraft = it },
                                        label = { Text("Moderator user IDs (comma separated)") },
                                        supportingText = { Text("Only the Page owner can change this list; maximum 50 IDs.") },
                                        modifier = Modifier.fillMaxWidth(),
                                        minLines = 2,
                                        maxLines = 4
                                    )
                                    OutlinedButton(onClick = {
                                        communityViewModel.updatePageModerators(page, moderatorIdsDraft.split(",").map { it.trim() }.filter { it.isNotBlank() })
                                    }) { Text("Save moderators") }
                                }
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(onClick = { communityViewModel.toggleFollowPage(page, following) }) {'''
 block=once(block,anchor,insert,'Page moderator controls')
 return s[:start]+block+s[end:]
edit("app/src/main/java/com/example/ui/community/GroupsAndPagesScreens.kt",screen)
def rules(s):
 old="'name', 'category', 'bio', 'photoUrl', 'coverUrl', 'ownerId', 'adminIds', 'audience', 'followersCount', 'likesCount', 'postsCount', 'createdAt', 'updatedAt'"
 new="'name', 'category', 'bio', 'photoUrl', 'coverUrl', 'ownerId', 'adminIds', 'moderatorIds', 'audience', 'followersCount', 'likesCount', 'postsCount', 'createdAt', 'updatedAt'"
 if old in s:
  s=s.replace(old,new,1)
 elif "'moderatorIds'" not in s:
  raise SystemExit("Page create field allowlist anchor missing")
 owner_branch="((request.auth.uid in existing().adminIds || isAdmin()) &&"
 owner_new="(request.auth.uid == existing().ownerId && incoming().diff(existing()).affectedKeys().hasOnly(['moderatorIds', 'updatedAt'])) ||\n                         ((request.auth.uid in existing().adminIds || isAdmin()) &&"
 if owner_new not in s:
  if owner_branch not in s: raise SystemExit("Page owner-only moderator rule anchor missing")
  s=s.replace(owner_branch,owner_new,1)
 return s
edit("firestore.rules",rules)
print("Page moderator management integrated")
