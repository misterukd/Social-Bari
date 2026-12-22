from pathlib import Path
import sys

project = Path(sys.argv[1])
p = project / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
s = p.read_text()

anchor = '''                        FilterChip(
                            selected = profile.friendPrivacyEnum == FriendRequestPrivacy.NO_ONE,'''
insert = '''                        FilterChip(
                            selected = profile.friendPrivacyEnum == FriendRequestPrivacy.FRIENDS_OF_FRIENDS,
                            enabled = !privacySaving,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = socialGraphRepository.updateFriendPrivacy(FriendRequestPrivacy.FRIENDS_OF_FRIENDS, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            },
                            label = { Text("Friends of friends") },
                            modifier = Modifier.testTag("settings_friend_requests_friends_of_friends")
                        )
'''
if 'settings_friend_requests_friends_of_friends' not in s:
    if anchor not in s:
        raise SystemExit("Profile settings anchor missing: friend request privacy options")
    s = s.replace(anchor, insert + anchor, 1)

old = '''                    Text("Privacy & audience", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("Who can see your profile", style = MaterialTheme.typography.bodyMedium)
                    Text("Who can send you friend requests", style = MaterialTheme.typography.bodyMedium)'''
new = '''                    Text("Profile settings · Privacy & audience", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("Profile visibility", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                    Text("Choose whether everyone, friends, or only you can view your profile.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text("Friend request audience", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                    Text("Choose who is allowed to send you a friend request.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)'''
if old in s:
    s = s.replace(old, new, 1)

required = [
    'settings_friend_requests_everyone',
    'settings_friend_requests_friends_of_friends',
    'settings_friend_requests_no_one',
    'settings_privacy_public',
    'settings_privacy_friends',
    'settings_privacy_private',
    'settings_online_status_switch',
    'observeBlocks()',
    'unblockUser(blocked.blockedId)'
]
missing = [x for x in required if x not in s]
if missing:
    raise SystemExit("Profile settings verification failed: " + ", ".join(missing))
p.write_text(s)
print("Profile settings verified: 3 friend-request audiences, 3 profile visibility levels, online status and block management.")
