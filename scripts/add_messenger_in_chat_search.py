from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

state_anchor = '    var forwardingMessage by remember { mutableStateOf<ChatMessage?>(null) }\n'
if 'var messageSearchQuery by remember' not in s:
    if state_anchor not in s:
        raise SystemExit("Messenger forwarding state anchor missing")
    s = s.replace(state_anchor, state_anchor +
        '    var showMessageSearch by remember { mutableStateOf(false) }\n'
        '    var messageSearchQuery by remember { mutableStateOf("") }\n', 1)

actions_anchor = '''                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {'''
actions_new = '''                actions = {
                    IconButton(onClick = {
                        showMessageSearch = !showMessageSearch
                        if (!showMessageSearch) messageSearchQuery = ""
                    }) {
                        Icon(Icons.Rounded.Search, contentDescription = "Search in conversation")
                    }
                    if (conv?.type == "DIRECT" && peerId != null) {'''
if 'contentDescription = "Search in conversation"' not in s:
    # Call-history integration adds its own toolbar action before the direct-call
    # controls, so locate the ChatThread actions block without assuming its first child.
    marker = "                actions = {"
    pos = s.find(marker)
    if pos < 0:
        raise SystemExit("Messenger top bar actions block missing")
    insert_at = pos + len(marker)
    s = s[:insert_at] + """
                    IconButton(onClick = {
                        showMessageSearch = !showMessageSearch
                        if (!showMessageSearch) messageSearchQuery = ""
                    }) {
                        Icon(Icons.Rounded.Search, contentDescription = "Search in conversation")
                    }""" + s[insert_at:]

progress_anchor = '''            if (uploadProgress != null) {
                LinearProgressIndicator(progress = { uploadProgress!! }, modifier = Modifier.fillMaxWidth())
            }

            when (val ui = messagesState) {'''
search_field = '''            if (showMessageSearch) {
                OutlinedTextField(
                    value = messageSearchQuery,
                    onValueChange = { messageSearchQuery = it.take(120) },
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                    singleLine = true,
                    placeholder = { Text("Search messages in this chat") },
                    leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null) },
                    trailingIcon = {
                        IconButton(onClick = {
                            if (messageSearchQuery.isNotEmpty()) messageSearchQuery = ""
                            else showMessageSearch = false
                        }) {
                            Icon(Icons.Rounded.Close, contentDescription = "Clear search")
                        }
                    }
                )
            }

            when (val ui = messagesState) {'''
if 'Search messages in this chat' not in s:
    if progress_anchor not in s:
        raise SystemExit("Messenger message list insertion anchor missing")
    s = s.replace(progress_anchor, search_field, 1)

old = '''                is UiState.Success -> {
                    if (ui.data.isEmpty()) {
                        Column('''
new = '''                is UiState.Success -> {
                    val visibleMessages = if (messageSearchQuery.isBlank()) ui.data else ui.data.filter { message ->
                        message.text.orEmpty().contains(messageSearchQuery, ignoreCase = true) ||
                            message.senderName.contains(messageSearchQuery, ignoreCase = true) ||
                            message.mediaType.contains(messageSearchQuery, ignoreCase = true)
                    }
                    if (ui.data.isEmpty() || visibleMessages.isEmpty()) {
                        Column('''
if 'val visibleMessages = if (messageSearchQuery.isBlank())' not in s:
    if old not in s:
        raise SystemExit("Messenger success-state anchor missing")
    s = s.replace(old, new, 1)

s = s.replace(
    'Text("No messages yet", color = Color(0xFF0B1F4D), fontSize = 27.sp, fontWeight = FontWeight.Bold)',
    'Text(if (ui.data.isEmpty()) "No messages yet" else "No matching messages", color = Color(0xFF0B1F4D), fontSize = 24.sp, fontWeight = FontWeight.Bold)',
    1
)
s = s.replace(
    'Text("Start a conversation with\\n$threadTitle", color = Color(0xFF596174), fontSize = 19.sp, textAlign = androidx.compose.ui.text.style.TextAlign.Center)',
    'Text(if (ui.data.isEmpty()) "Start a conversation with\\n$threadTitle" else "Try another search term", color = Color(0xFF596174), fontSize = 17.sp, textAlign = androidx.compose.ui.text.style.TextAlign.Center)',
    1
)
s = s.replace('items(ui.data, key = { it.id }) { msg ->', 'items(visibleMessages, key = { it.id }) { msg ->', 1)

required = [
    'contentDescription = "Search in conversation"',
    'Search messages in this chat',
    'val visibleMessages = if (messageSearchQuery.isBlank())',
    'items(visibleMessages, key = { it.id })'
]
for token in required:
    if token not in s:
        raise SystemExit("In-chat search verification failed: " + token)

screen.write_text(s, encoding="utf-8")
print("Messenger in-chat search added: searches message text, sender name, and media type locally without changing Firestore rules.")
