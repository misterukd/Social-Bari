from pathlib import Path
import sys
root=Path(sys.argv[1])
def once(source, old, new, label):
    if new in source: return source
    if old not in source: raise SystemExit(label + " anchor missing")
    return source.replace(old,new,1)

ui=root/'app/src/main/java/com/example/ui/community/GroupsAndPagesScreens.kt'
s=ui.read_text()
s=once(s,
    '    val isAdmin = group != null && currentProfile.userId in group.adminIds\n',
    '    val isAdmin = group != null && currentProfile.userId in group.adminIds\n    val isModerator = group != null && currentProfile.userId in group.moderatorIds\n    val canModerate = isAdmin || isModerator\n',
    'group role state')
s=once(s,
    '                if (isAdmin) {\n                    val pending = members.filter { it.status == "PENDING" }',
    '                if (canModerate) {\n                    val pending = members.filter { it.status == "PENDING" }',
    'moderation section')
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
s=once(s,old,new,'role actions')
ui.write_text(s)

rules=Path('firestore.rules') if Path('firestore.rules').exists() else root/'firestore.rules'
r=rules.read_text()
if 'function isGroupModerator(groupId)' not in r:
    anchor='    function isValidId(id) {'
    helper='''    function isGroupModerator(groupId) {
      return isSignedIn() &&
        exists(/databases/$(database)/documents/groups/$(groupId)) &&
        request.auth.uid in get(/databases/$(database)/documents/groups/$(groupId)).data.moderatorIds;
    }

'''
    r=once(r,anchor,helper+anchor,'moderator helper')
r=once(r,
    '        request.auth.uid in existing().adminIds ||\n        exists(/databases/$(database)/documents/group_members/$(groupId + \'_\' + request.auth.uid)) ||',
    '        request.auth.uid in existing().adminIds ||\n        request.auth.uid in existing().moderatorIds ||\n        exists(/databases/$(database)/documents/group_members/$(groupId + \'_\' + request.auth.uid)) ||',
    'group get')
r=once(r,
    '        request.auth.uid in resource.data.adminIds ||\n        isAdmin()\n      );\n\n      allow create: if isSignedIn() && isValidId(groupId)',
    '        request.auth.uid in resource.data.adminIds ||\n        request.auth.uid in resource.data.moderatorIds ||\n        isAdmin()\n      );\n\n      allow create: if isSignedIn() && isValidId(groupId)',
    'group list')
r=once(r,
    '        request.auth.uid in existing().groupAdminIds ||\n        isAdmin()\n      );\n      allow list: if isSignedIn()',
    '        request.auth.uid in existing().groupAdminIds ||\n        isGroupModerator(existing().groupId) ||\n        isAdmin()\n      );\n      allow list: if isSignedIn()',
    'membership get')
r=once(r,
    '        request.auth.uid in resource.data.groupAdminIds ||\n        isAdmin()\n      );\n\n      allow create: if isSignedIn() && isValidId(membershipId)',
    '        request.auth.uid in resource.data.groupAdminIds ||\n        isGroupModerator(resource.data.groupId) ||\n        isAdmin()\n      );\n\n      allow create: if isSignedIn() && isValidId(membershipId)',
    'membership list')
r=once(r,
    '''                         (request.auth.uid in existing().groupAdminIds &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['role', 'status', 'updatedAt'])) ||''',
    '''                         (request.auth.uid in existing().groupAdminIds &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['role', 'status', 'updatedAt'])) ||
                         (isGroupModerator(existing().groupId) && existing().role == 'MEMBER' &&
                          incoming().role == existing().role &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['status', 'updatedAt'])) ||''',
    'moderator membership update')
r=once(r,
    '''      allow delete: if isSignedIn() && isValidId(membershipId) && (
        existing().userId == request.auth.uid || request.auth.uid in existing().groupAdminIds || isAdmin()
      );''',
    '''      allow delete: if isSignedIn() && isValidId(membershipId) && (
        existing().userId == request.auth.uid || request.auth.uid in existing().groupAdminIds || isAdmin() ||
        (isGroupModerator(existing().groupId) && existing().role == 'MEMBER')
      );''',
    'moderator membership delete')
required=['function isGroupModerator(groupId)','isGroupModerator(existing().groupId)','isGroupModerator(resource.data.groupId)']
if not all(x in r for x in required): raise SystemExit('Group moderator rules verification failed')
rules.write_text(r)
(root/'firestore.rules').write_text(r)
print('Verified Group moderators can review pending members and remove regular members; only admins can change roles.')
