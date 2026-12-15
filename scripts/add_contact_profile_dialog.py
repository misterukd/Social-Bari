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
