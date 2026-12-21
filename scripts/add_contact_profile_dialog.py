from pathlib import Path
import sys

screen = Path(sys.argv[1])
s = screen.read_text()

state_anchor = '    var showGroupInfoDialog by remember { mutableStateOf(false) }'
state_new = state_anchor + '\n    var showContactProfileDialog by remember { mutableStateOf(false) }'
if state_anchor in s:
    s = s.replace(state_anchor, state_new, 1)
elif 'var showContactProfileDialog by remember' not in s:
    raise SystemExit('Contact profile state anchor missing')

direct_action_anchor = '''                    if (conv?.type == "DIRECT" && peerId != null) {
                        IconButton(onClick = { requestCall(false, peerId) }) {'''
direct_action_new = '''                    if (conv?.type == "DIRECT" && peerId != null) {
                        IconButton(onClick = { showContactProfileDialog = true }) {
                            Icon(Icons.Rounded.Info, contentDescription = "Contact info")
                        }
                        IconButton(onClick = { requestCall(false, peerId) }) {'''
if direct_action_anchor in s:
    s = s.replace(direct_action_anchor, direct_action_new, 1)
elif 'Icon(Icons.Rounded.Info, contentDescription = "Contact info")' not in s:
    raise SystemExit('Direct chat action anchor missing')

dialog_anchor = '    if (showGroupInfoDialog && conv != null) {'
contact_dialog = '''    if (showContactProfileDialog && conv?.type == "DIRECT" && peer != null) {
        AlertDialog(
            onDismissRequest = { showContactProfileDialog = false },
            title = { Text("Contact profile") },
            text = {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    if (!peer.photoUrl.isNullOrBlank()) {
                        AsyncImage(
                            model = peer.photoUrl,
                            contentDescription = "Profile photo of ${peer.fullName}",
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.size(104.dp).clip(CircleShape)
                        )
                    } else {
                        UserAvatar(fullName = peer.fullName, photoUrl = null, size = 104.dp)
                    }
                    Text(peer.fullName, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    if (peer.username.isNotBlank()) {
                        Text("@${peer.username}", color = MaterialTheme.colorScheme.primary)
                    }
                    if (!peer.bio.isNullOrBlank()) {
                        Text(peer.bio!!, style = MaterialTheme.typography.bodyMedium)
                    }
                    if (peer.onlineVisible) {
                        Text("Active now", color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.labelMedium)
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { showContactProfileDialog = false }) {
                    Text(stringResource(R.string.action_cancel))
                }
            }
        )
    }

'''
if dialog_anchor in s:
    if 'if (showContactProfileDialog && conv?.type == "DIRECT"' not in s:
        s = s.replace(dialog_anchor, contact_dialog + dialog_anchor, 1)
elif 'if (showContactProfileDialog && conv?.type == "DIRECT"' not in s:
    raise SystemExit('Group info dialog insertion anchor missing')

required = [
    'var showContactProfileDialog by remember',
    'Icon(Icons.Rounded.Info, contentDescription = "Contact info")',
    'if (showContactProfileDialog && conv?.type == "DIRECT" && peer != null)',
    'peer.username',
    'peer.bio',
    'peer.photoUrl',
]
for token in required:
    if token not in s:
        raise SystemExit('Contact profile feature verification failed: ' + token)

screen.write_text(s)
print('Contact profile feature added: info button, profile photo, full name, username, bio and online status.')


# Add an in-chat friend intro card and route View Profile to this exact peer UID.
screen = Path(sys.argv[1])
s = screen.read_text()
signature = """    knownUsers: List<UserProfile>,
    onBack: () -> Unit
) {
"""
signature_new = """    knownUsers: List<UserProfile>,
    onViewProfile: (String) -> Unit,
    onBack: () -> Unit
) {
"""
if signature in s:
    s = s.replace(signature, signature_new, 1)
elif "onViewProfile: (String) -> Unit" not in s:
    raise SystemExit("ChatThreadScreen callback anchor missing")

card_anchor = "            when (val ui = messagesState) {"
friend_card = """            if (conv?.type == "DIRECT" && peerId != null && peer != null) {
                Card(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                    colors = CardDefaults.cardColors(containerColor = Color(0xFFEAF2FF)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 1.dp),
                    shape = RoundedCornerShape(16.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        UserAvatar(fullName = peer.fullName, photoUrl = peer.photoUrl, size = 54.dp)
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(peer.fullName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(
                                text = "@${peer.username.ifBlank { "user" }} · ID: ${peer.userId}",
                                style = MaterialTheme.typography.labelSmall,
                                color = Color(0xFF42516B),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = messengerPresenceLabel(presencePeer) ?: "Online status hidden",
                                style = MaterialTheme.typography.labelSmall,
                                color = if (isMessengerUserOnline(presencePeer)) Color(0xFF16834A) else MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                        Button(
                            onClick = { onViewProfile(peerId) },
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp)
                        ) {
                            Text("View Profile", maxLines = 1)
                        }
                    }
                }
            }

"""
if card_anchor in s:
    if 'Text("View Profile", maxLines = 1)' not in s:
        s = s.replace(card_anchor, friend_card + card_anchor, 1)
elif 'Text("View Profile", maxLines = 1)' not in s:
    raise SystemExit("Messenger message-list insertion anchor missing")

dialog_button_old = """            confirmButton = {
                TextButton(onClick = { showContactProfileDialog = false }) {
                    Text(stringResource(R.string.action_cancel))
                }
            }
"""
dialog_button_new = """            confirmButton = {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = { showContactProfileDialog = false }) {
                        Text(stringResource(R.string.action_cancel))
                    }
                    Button(onClick = {
                        showContactProfileDialog = false
                        peerId?.let(onViewProfile)
                    }) {
                        Text("View Profile")
                    }
                }
            }
"""
if dialog_button_old in s:
    s = s.replace(dialog_button_old, dialog_button_new, 1)
elif 'peerId?.let(onViewProfile)' not in s:
    raise SystemExit("Contact profile dialog button anchor missing")

for token in ['onViewProfile: (String) -> Unit', 'Text("View Profile", maxLines = 1)', 'onViewProfile(peerId)', 'ID: ${peer.userId}']:
    if token not in s:
        raise SystemExit("Friend profile card verification failed: " + token)
screen.write_text(s)

root = next((p for p in screen.parents if (p / "app/src/main/java/com/example/MainActivity.kt").exists()), None)
if root is None:
    raise SystemExit("Cannot locate Android project root for profile navigation")
main = root / "app/src/main/java/com/example/MainActivity.kt"
m = main.read_text()
call_anchor = """                            knownUsers = knownUsers,
                            onBack = { navController.popBackStack() }
"""
call_new = """                            knownUsers = knownUsers,
                            onViewProfile = { uid -> navController.navigate(SocialBariRoutes.userProfileRoute(uid)) },
                            onBack = { navController.popBackStack() }
"""
if call_anchor in m:
    m = m.replace(call_anchor, call_new, 1)
elif "onViewProfile = { uid -> navController.navigate(SocialBariRoutes.userProfileRoute(uid)) }" not in m:
    raise SystemExit("ChatThreadScreen navigation callback anchor missing")
main.write_text(m)
print("Messenger friend intro card and exact-UID User Profile navigation integrated.")
