from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(rel, fn):
 p=root/rel; s=p.read_text(); n=fn(s); p.write_text(n); return n
def replace_once(s, old, new, label):
 if old not in s: raise SystemExit(label+" anchor missing")
 return s.replace(old,new,1)
edit("app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt", lambda s: replace_once(s,'    val moderatorIds: List<String> = emptyList(),\n    val membersCount: Long = 1L,','    val moderatorIds: List<String> = emptyList(),\n    val rules: String? = null,\n    val membershipApprovalRequired: Boolean = false,\n    val membersCount: Long = 1L','SocialGroup model'))
def repo(s):
 s=replace_once(s,'                put("moderatorIds", emptyList<String>())\n                put("membersCount", 1L)','                put("moderatorIds", emptyList<String>())\n                put("rules", "")\n                put("membershipApprovalRequired", cleanPrivacy == "PRIVATE")\n                put("membersCount", 1L)','group create payload')
 s=replace_once(s,'val status = if (group.privacy == "PUBLIC") "ACTIVE" else "PENDING"','val status = if (group.privacy == "PUBLIC" && !group.membershipApprovalRequired) "ACTIVE" else "PENDING"','join approval')
 anchor='    suspend fun joinOrRequestGroup(group: SocialGroup, user: UserProfile): Result<Unit> {'
 method='''    suspend fun updateGroupSettings(group: SocialGroup, rules: String, approvalRequired: Boolean): Result<Unit> {
        return try {
            val uid = requireUserId()
            check(uid in group.adminIds) { "Only group admins can change settings." }
            db.collection("groups").document(group.id).update(mapOf(
                "rules" to rules.trim().take(3000),
                "membershipApprovalRequired" to approvalRequired,
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "groups/${group.id}")
            Result.failure(e)
        }
    }

'''
 return replace_once(s,anchor,method+anchor,'group settings repository')
edit("app/src/main/java/com/example/data/repository/ReelsGroupsPagesRepository.kt",repo)
def vm(s):
 anchor='    fun promoteMemberRole(group: SocialGroup, member: GroupMember, role: String) {'
 method='''    fun updateGroupSettings(group: SocialGroup, rules: String, approvalRequired: Boolean) {
        viewModelScope.launch {
            repository.updateGroupSettings(group, rules, approvalRequired)
                .onSuccess { _actionMessage.value = "Group settings saved" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not save group settings" }
        }
    }

'''
 return replace_once(s,anchor,method+anchor,'group settings viewmodel')
edit("app/src/main/java/com/example/ui/community/CommunityViewModel.kt",vm)
def screen(s):
 if 'import androidx.compose.material3.Switch' not in s:
  s=s.replace('import androidx.compose.material3.Surface','import androidx.compose.material3.Switch\nimport androidx.compose.material3.Surface',1)
 anchor='    var commentsPost by remember { mutableStateOf<SocialPost?>(null) }'
 s=replace_once(s,anchor,anchor+'\n    var groupRulesDraft by remember(group?.id) { mutableStateOf(group?.rules.orEmpty()) }\n    var approvalDraft by remember(group?.id) { mutableStateOf(group?.membershipApprovalRequired ?: false) }','group detail state')
 anchor='                            if (!group.description.isNullOrBlank()) Text(group.description)'
 block='''                            if (!group.description.isNullOrBlank()) Text(group.description)
                            if (!group.rules.isNullOrBlank()) {
                                Text("Group rules", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                Text(group.rules!!, style = MaterialTheme.typography.bodySmall)
                            }
                            if (isAdmin) {
                                HorizontalDivider()
                                Text("Admin controls", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                OutlinedTextField(value = groupRulesDraft, onValueChange = { if (it.length <= 3000) groupRulesDraft = it }, label = { Text("Group rules (max 3000 characters)") }, modifier = Modifier.fillMaxWidth(), minLines = 2, maxLines = 5)
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                                    Column(Modifier.weight(1f)) {
                                        Text("Approve new members", fontWeight = FontWeight.SemiBold)
                                        Text("Join requests wait for an admin approval", style = MaterialTheme.typography.bodySmall)
                                    }
                                    Switch(checked = approvalDraft, onCheckedChange = { approvalDraft = it })
                                }
                                Button(onClick = { communityViewModel.updateGroupSettings(group, groupRulesDraft, approvalDraft) }) { Text("Save group settings") }
                            }'''
 return replace_once(s,anchor,block,'group detail controls')
edit("app/src/main/java/com/example/ui/community/GroupsAndPagesScreens.kt",screen)
def rules(s):
 old="             (!('coverUrl' in data) || isValidUrl(data.coverUrl)) &&\n             isValidId(data.creatorId)"
 new="             (!('coverUrl' in data) || isValidUrl(data.coverUrl)) &&\n             (!('rules' in data) || (data.rules is string && data.rules.size() <= 3000)) &&\n             (!('membershipApprovalRequired' in data) || data.membershipApprovalRequired is bool) &&\n             isValidId(data.creatorId)"
 s=replace_once(s,old,new,'group rules validator')
 s=replace_once(s,"'name', 'description', 'privacy', 'photoUrl', 'coverUrl', 'creatorId', 'adminIds', 'moderatorIds', 'membersCount', 'createdAt', 'updatedAt'","'name', 'description', 'privacy', 'photoUrl', 'coverUrl', 'creatorId', 'adminIds', 'moderatorIds', 'rules', 'membershipApprovalRequired', 'membersCount', 'createdAt', 'updatedAt'",'group create allowlist')
 s=replace_once(s,"'name', 'description', 'privacy', 'photoUrl', 'coverUrl', 'adminIds', 'moderatorIds', 'membersCount', 'updatedAt'","'name', 'description', 'privacy', 'photoUrl', 'coverUrl', 'adminIds', 'moderatorIds', 'rules', 'membershipApprovalRequired', 'membersCount', 'updatedAt'",'group update allowlist')
 return s
edit("firestore.rules",rules)
print("Group settings patch applied")
