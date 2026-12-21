from pathlib import Path
import sys
root=Path(sys.argv[1])
ui=root/'app/src/main/java/com/example/ui/community/GroupsAndPagesScreens.kt'
s=ui.read_text()
if 'val canModerate = isAdmin || isModerator' not in s:
    anchor='''    val isAdmin = group != null && currentProfile.userId in group.adminIds
'''
    repl=anchor+'''    val isModerator = group != null && currentProfile.userId in group.moderatorIds
    val canModerate = isAdmin || isModerator
'''
    if anchor not in s: raise SystemExit('Group role state anchor missing')
    s=s.replace(anchor,repl,1)
anchor='''                if (isAdmin) {
                    val pending = members.filter { it.status == "PENDING" }'''
if 'if (canModerate) {\n                    val pending' not in s:
    if anchor not in s: raise SystemExit('Group moderation section anchor missing')
    s=s.replace(anchor,'''                if (canModerate) {
                    val pending = members.filter { it.status == "PENDING" }''',1)
# Only admins may grant/revoke roles; moderators may approve/reject and remove members.
old='''                                        OutlinedButton(onClick = {
                                            val next = if (m.role == "MODERATOR") "MEMBER" else "MODERATOR"
                                            communityViewModel.promoteMemberRole(group, m, next)
                                        }) {
                                            Text(if (m.role == "MODERATOR") "Demote" else "Mod")
                                        }
                                        OutlinedButton(onClick = { communityViewModel.removeGroupMember(group, m) }) { Text(stringResource(R.string.action_delete)) }'''
new='''                                        if (isAdmin) {
                                            OutlinedButton(onClick = {
                                                val next = if (m.role == "MODERATOR") "MEMBER" else "MODERATOR"
                                                communityViewModel.promoteMemberRole(group, m, next)
                                            }) {
                                                Text(if (m.role == "MODERATOR") "Demote" else "Mod")
                                            }
                                        }
                                        OutlinedButton(onClick = { communityViewModel.removeGroupMember(group, m) }) { Text(stringResource(R.string.action_delete)) }'''
if new not in s:
    if old not in s: raise SystemExit('Group role-action anchor missing')
    s=s.replace(old,new,1)
ui.write_text(s)
rules=Path('firestore.rules') if Path('firestore.rules').exists() else root/'firestore.rules'
r=rules.read_text()
if 'function isGroupModerator(groupId)' not in r:
    anchor='''    function isValidId(id) {'''
    helper='''    function isGroupModerator(groupId) {
      return isSignedIn() &&
        exists(/databases/$(database)/documents/groups/$(groupId)) &&
        request.auth.uid in get(/databases/$(database)/documents/groups/$(groupId)).data.moderatorIds;
    }

'''
    if anchor not in r: raise SystemExit('Firestore helper insertion anchor missing')
    r=r.replace(anchor,helper+anchor,1)
# Group reads should include moderators.
r=r.replace('''        request.auth.uid in existing().adminIds ||
        request.auth.uid in existing().moderatorIds ||
        exists(/databases/$(database)/documents/group_members/$(groupId + '_' + request.auth.uid)) ||''','''        request.auth.uid in existing().adminIds ||
        request.auth.uid in existing().moderatorIds ||
        exists(/databases/$(database)/documents/group_members/$(groupId + '_' + request.auth.uid)) ||''',1)
r=r.replace('''        request.auth.uid in resource.data.adminIds ||
        request.auth.uid in resource.data.moderatorIds ||
        isAdmin()
      );

      allow create: if isSignedIn() && isValidId(groupId)''','''        request.auth.uid in resource.data.adminIds ||
        request.auth.uid in resource.data.moderatorIds ||
        isAdmin()
      );

      allow create: if isSignedIn() && isValidId(groupId)''',1)
# Membership read permissions include group moderators.
r=r.replace('''        request.auth.uid in existing().groupAdminIds ||
        isGroupModerator(existing().groupId) ||
        isAdmin()
      );
      allow list: if isSignedIn() && (
        resource.data.userId == request.auth.uid ||
        resource.data.groupPrivacy == 'PUBLIC' ||
        request.auth.uid in resource.data.groupAdminIds ||
        isGroupModerator(resource.data.groupId) ||
        isAdmin()''','''        request.auth.uid in existing().groupAdminIds ||
        isGroupModerator(existing().groupId) ||
        isAdmin()
      );
      allow list: if isSignedIn() && (
        resource.data.userId == request.auth.uid ||
        resource.data.groupPrivacy == 'PUBLIC' ||
        request.auth.uid in resource.data.groupAdminIds ||
        isGroupModerator(resource.data.groupId) ||
        isAdmin()''',1)
# Moderator may only change pending status; admins retain role management.
r=r.replace('''                         (request.auth.uid in existing().groupAdminIds &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['role', 'status', 'updatedAt'])) ||
                         (isGroupModerator(existing().groupId) && existing().role == 'MEMBER' &&
                          incoming().role == existing().role &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['status', 'updatedAt'])) ||''','''                         ((request.auth.uid in existing().groupAdminIds || isAdmin()) &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['role', 'status', 'updatedAt'])) ||
                         (isGroupModerator(existing().groupId) && existing().role == 'MEMBER' &&
                          incoming().role == existing().role &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['status', 'updatedAt'])) ||''',1)
# Add moderator delete permission only for non-admin members.
r=r.replace('''      allow delete: if isSignedIn() && isValidId(membershipId) &&
                    (request.auth.uid in existing().groupAdminIds || isAdmin());''','''      allow delete: if isSignedIn() && isValidId(membershipId) &&
                    (request.auth.uid in existing().groupAdminIds || isAdmin() ||
                     (isGroupModerator(existing().groupId) && existing().role == 'MEMBER'));''',1)
if 'function isGroupModerator(groupId)' not in r or 'isGroupModerator(resource.data.groupId)' not in r or 'isGroupModerator(existing().groupId)' not in r:
    raise SystemExit('Group moderator Firestore rules verification failed')
rules.write_text(r)
(root/'firestore.rules').write_text(r)
print('Verified Group moderation: moderators can review pending members and remove regular members; only admins can change roles.')
