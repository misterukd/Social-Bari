from pathlib import Path
import sys

root = Path(sys.argv[1])
settings = root / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
s = settings.read_text(encoding="utf-8")

imports = [
    "import com.example.data.repository.SocialGraphRepository",
    "import com.example.data.model.FriendRequestPrivacy",
    "import com.example.data.model.BlockRecord",
]
package_line = "package com.example.ui.settings\n"
for imp in imports:
    if imp not in s:
        s = s.replace(package_line, package_line + "\n" + imp, 1)

if "val socialGraphRepository = remember" not in s:
    anchor = "    val profileRepository = remember { AuthAndProfileRepository(FirebaseFirestore.getInstance()) }"
    if anchor not in s:
        raise SystemExit("Privacy repository anchor missing")
    s = s.replace(anchor, anchor + """
    val socialGraphRepository = remember { SocialGraphRepository(FirebaseFirestore.getInstance()) }
    val blockedAccounts by socialGraphRepository.observeBlocks().collectAsStateWithLifecycle(initialValue = emptyList())
""", 1)

if "Friend request permissions" not in s:
    marker = '                    Text("Who can see your profile", style = MaterialTheme.typography.bodyMedium)'
    at = s.find(marker)
    if at < 0:
        raise SystemExit("Privacy audience card anchor missing")
    end = s.find("\n                    Row(horizontalArrangement", at)
    if end < 0:
        raise SystemExit("Privacy chips insertion anchor missing")
    privacy = """
                    Text("Who can send you friend requests", style = MaterialTheme.typography.bodyMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        FilterChip(
                            selected = profile.friendPrivacyEnum == FriendRequestPrivacy.EVERYONE,
                            enabled = !privacySaving,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = socialGraphRepository.updateFriendPrivacy(FriendRequestPrivacy.EVERYONE, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            },
                            label = { Text("Everyone") },
                            modifier = Modifier.testTag("settings_friend_requests_everyone")
                        )
                        FilterChip(
                            selected = profile.friendPrivacyEnum == FriendRequestPrivacy.NO_ONE,
                            enabled = !privacySaving,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = socialGraphRepository.updateFriendPrivacy(FriendRequestPrivacy.NO_ONE, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            },
                            label = { Text("No one") },
                            modifier = Modifier.testTag("settings_friend_requests_no_one")
                        )
                    }
"""
    s = s[:end] + privacy + s[end:]

if "Blocked accounts" not in s:
    marker = '            Card(\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .widthIn(max = 600.dp),'
    at = s.find(marker)
    if at < 0:
        raise SystemExit("Settings card insertion anchor missing")
    card = """            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Blocked accounts", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    if (blockedAccounts.isEmpty()) {
                        Text("You have not blocked anyone.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else {
                        blockedAccounts.forEach { blocked ->
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(blocked.blockedName?.takeIf { it.isNotBlank() } ?: blocked.blockedId, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                                TextButton(onClick = {
                                    settingsScope.launch {
                                        val result = socialGraphRepository.unblockUser(blocked.blockedId)
                                        if (result.isFailure) privacyError = result.exceptionOrNull()?.localizedMessage
                                    }
                                }) { Text("Unblock") }
                            }
                        }
                    }
                }
            }

"""
    s = s[:at] + card + s[at:]

settings.write_text(s, encoding="utf-8")
print("Added live blocked-account list/unblock and Firestore-backed friend-request privacy controls.")
