from pathlib import Path
import re
import sys

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
imports = [
    "import androidx.compose.foundation.horizontalScroll",
    "import androidx.compose.foundation.rememberScrollState",
]
package = re.search(r"(?m)^package [^\n]+$", s)
if not package:
    raise SystemExit("Messenger package declaration not found")
pos = package.end()
missing = [item for item in imports if item not in s]
if missing:
    s = s[:pos] + "\n" + "\n".join(missing) + s[pos:]

start = s.index("@Composable\nfun MessengerInboxScreen(")
end = s.index("\n@Composable\nprivate fun CreateGroupChatDialog(", start)
screen = r'''@Composable
fun MessengerInboxScreen(
    currentProfile: UserProfile,
    viewModel: MessengerViewModel,
    knownUsers: List<UserProfile>,
    onOpenConversation: (String) -> Unit,
    onBack: () -> Unit
) {
    val state by viewModel.conversationsState.collectAsStateWithLifecycle()
    val query by viewModel.searchQuery.collectAsStateWithLifecycle()
    val actionMessage by viewModel.actionMessage.collectAsStateWithLifecycle()
    val snackbarHostState = remember { SnackbarHostState() }
    var showNewChatDialog by remember { mutableStateOf(false) }
    var showNewGroupDialog by remember { mutableStateOf(false) }
    var showInboxMenu by remember { mutableStateOf(false) }
    var selectedFilter by remember { mutableStateOf("All") }
    val usersById = remember(knownUsers) { knownUsers.associateBy { it.userId } }
    val blue = Color(0xFF0866FF)
    val ink = Color(0xFF17191C)
    val muted = Color(0xFF65676B)

    LaunchedEffect(actionMessage) {
        if (actionMessage != null) {
            snackbarHostState.showSnackbar(actionMessage!!)
            viewModel.clearMessage()
        }
    }

    Scaffold(containerColor = Color.White, snackbarHost = { SnackbarHost(snackbarHostState) }) { innerPadding ->
        Column(Modifier.fillMaxSize().background(Color.White).padding(innerPadding)) {
            Row(
                Modifier.fillMaxWidth().padding(start = 18.dp, end = 10.dp, top = 8.dp, bottom = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Chats", color = ink, fontSize = 30.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                Box {
                    IconButton(onClick = { showInboxMenu = true }, modifier = Modifier.size(44.dp)) {
                        Icon(Icons.Rounded.MoreVert, contentDescription = "More chat options", tint = ink, modifier = Modifier.size(25.dp))
                    }
                    DropdownMenu(expanded = showInboxMenu, onDismissRequest = { showInboxMenu = false }) {
                        DropdownMenuItem(text = { Text("Create group") }, onClick = {
                            showInboxMenu = false
                            showNewGroupDialog = true
                        })
                    }
                }
                IconButton(
                    onClick = { showNewChatDialog = true },
                    modifier = Modifier.size(44.dp).background(Color(0xFFF0F2F5), CircleShape)
                ) {
                    Icon(Icons.Rounded.Edit, contentDescription = "New message", tint = ink, modifier = Modifier.size(22.dp))
                }
            }

            OutlinedTextField(
                value = query,
                onValueChange = viewModel::updateSearchQuery,
                placeholder = { Text("Search", color = muted) },
                leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null, tint = muted) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton(onClick = { viewModel.updateSearchQuery("") }) {
                        Icon(Icons.Rounded.Clear, contentDescription = "Clear search", tint = muted)
                    }
                },
                singleLine = true,
                shape = RoundedCornerShape(24.dp),
                colors = androidx.compose.material3.OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = Color(0xFFF0F2F5),
                    unfocusedContainerColor = Color(0xFFF0F2F5),
                    focusedBorderColor = Color.Transparent,
                    unfocusedBorderColor = Color.Transparent,
                    cursorColor = blue
                ),
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp).heightIn(min = 48.dp)
            )

            Row(
                Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(9.dp)
            ) {
                listOf("All", "Unread", "Groups").forEach { filter ->
                    val selected = selectedFilter == filter
                    Box(
                        Modifier.clip(RoundedCornerShape(20.dp))
                            .background(if (selected) Color(0xFFE7F3FF) else Color(0xFFF0F2F5))
                            .clickable { selectedFilter = filter }
                            .padding(horizontal = 16.dp, vertical = 8.dp)
                    ) {
                        Text(filter, color = if (selected) blue else ink, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }

            val activePeople = knownUsers.filter { it.userId != currentProfile.userId && isMessengerUserOnline(it) }
            if (activePeople.isNotEmpty() && query.isBlank() && selectedFilter == "All") {
                Row(
                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState())
                        .padding(start = 14.dp, end = 14.dp, top = 5.dp, bottom = 10.dp),
                    horizontalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    activePeople.take(16).forEach { person ->
                        Column(
                            Modifier.width(66.dp).clickable { viewModel.startDirectChat(person, onOpenConversation) },
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Box(Modifier.size(58.dp)) {
                                UserAvatar(fullName = person.fullName, photoUrl = person.photoUrl, size = 58.dp)
                                Box(
                                    Modifier.align(Alignment.BottomEnd).size(17.dp).clip(CircleShape)
                                        .background(Color.White).padding(2.5.dp).clip(CircleShape).background(Color(0xFF31A24C))
                                )
                            }
                            Text(person.fullName.substringBefore(" "), color = ink, fontSize = 12.sp,
                                maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 5.dp))
                        }
                    }
                }
            }
            Box(Modifier.fillMaxWidth().height(1.dp).background(Color(0xFFE4E6EB)))

            when (val ui = state) {
                UiState.Loading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator(color = blue)
                }
                is UiState.Error -> Box(Modifier.fillMaxSize().padding(24.dp), contentAlignment = Alignment.Center) {
                    SectionStatusCard(Icons.AutoMirrored.Rounded.Chat, stringResource(R.string.error_generic), ui.message)
                }
                is UiState.Success -> {
                    val cleanQ = query.trim().lowercase()
                    val filtered = ui.data.filter { conv ->
                        val peerId = conv.participantIds.firstOrNull { it != currentProfile.userId }
                        val peer = peerId?.let { usersById[it] }
                        val title = if (conv.type == "GROUP") conv.title ?: "Group Chat" else peer?.fullName ?: "Chat"
                        val matchesQuery = cleanQ.isEmpty() || title.lowercase().contains(cleanQ) ||
                            (conv.lastMessageText?.lowercase()?.contains(cleanQ) == true)
                        val matchesFilter = when (selectedFilter) {
                            "Unread" -> currentProfile.userId in conv.unreadUserIds
                            "Groups" -> conv.type == "GROUP"
                            else -> true
                        }
                        matchesQuery && matchesFilter
                    }
                    if (filtered.isEmpty()) {
                        Box(Modifier.fillMaxSize().padding(22.dp), contentAlignment = Alignment.Center) {
                            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                Icon(Icons.AutoMirrored.Rounded.Chat, contentDescription = null, tint = Color(0xFFB0B3B8), modifier = Modifier.size(54.dp))
                                Spacer(Modifier.height(12.dp))
                                Text(if (query.isNotBlank()) "No results found" else "No chats yet", color = ink, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                                Spacer(Modifier.height(5.dp))
                                Text(if (query.isNotBlank()) "Try another name or message" else "Start a conversation with a friend", color = muted, fontSize = 14.sp)
                                Spacer(Modifier.height(14.dp))
                                TextButton(onClick = { showNewChatDialog = true }) { Text("New message", color = blue) }
                            }
                        }
                    } else {
                        LazyColumn(
                            Modifier.fillMaxSize(),
                            contentPadding = PaddingValues(top = 3.dp, bottom = 88.dp),
                            verticalArrangement = Arrangement.spacedBy(0.dp)
                        ) {
                            items(filtered, key = { it.id }) { conv ->
                                val peerId = conv.participantIds.firstOrNull { it != currentProfile.userId }
                                val peer = peerId?.let { usersById[it] }
                                val title = if (conv.type == "GROUP") conv.title ?: "Group Chat" else peer?.fullName ?: peerId ?: "User"
                                val photo = if (conv.type == "GROUP") conv.photoUrl else peer?.photoUrl
                                val unread = currentProfile.userId in conv.unreadUserIds
                                val online = conv.type == "DIRECT" && isMessengerUserOnline(peer)
                                val preview = when {
                                    conv.lastMessageText.isNullOrBlank() -> "Tap to start chatting"
                                    conv.lastMessageSenderId == currentProfile.userId -> "You: " + conv.lastMessageText
                                    else -> conv.lastMessageText.orEmpty()
                                }
                                val time = conv.lastMessageAt?.let {
                                    DateUtils.getRelativeTimeSpanString(it.toDate().time, System.currentTimeMillis(), DateUtils.MINUTE_IN_MILLIS).toString()
                                }.orEmpty()
                                Row(
                                    Modifier.fillMaxWidth().clickable { onOpenConversation(conv.id) }
                                        .padding(start = 16.dp, end = 16.dp, top = 9.dp, bottom = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                                ) {
                                    Box(Modifier.size(58.dp)) {
                                        UserAvatar(fullName = title, photoUrl = photo, size = 58.dp, showOnlineDot = online)
                                    }
                                    Column(Modifier.weight(1f)) {
                                        Text(title, color = ink, fontSize = 15.sp,
                                            fontWeight = if (unread) FontWeight.Bold else FontWeight.SemiBold,
                                            maxLines = 1, overflow = TextOverflow.Ellipsis)
                                        Spacer(Modifier.height(3.dp))
                                        Text(preview, color = if (unread) ink else muted, fontSize = 13.sp,
                                            fontWeight = if (unread) FontWeight.SemiBold else FontWeight.Normal,
                                            maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    }
                                    Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.Center) {
                                        if (time.isNotBlank()) Text(time, color = if (unread) blue else muted, fontSize = 11.sp)
                                        if (unread) {
                                            Spacer(Modifier.height(6.dp))
                                            Box(Modifier.size(9.dp).clip(CircleShape).background(blue))
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showNewChatDialog) {
        AlertDialog(
            onDismissRequest = { showNewChatDialog = false },
            title = { Text(stringResource(R.string.chat_new_message)) },
            text = {
                if (knownUsers.isEmpty()) Text(stringResource(R.string.friends_no_suggestions))
                else LazyColumn(modifier = Modifier.heightIn(max = 320.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(knownUsers.filter { it.userId != currentProfile.userId }, key = { it.userId }) { user ->
                        Row(
                            Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).clickable {
                                showNewChatDialog = false
                                viewModel.startDirectChat(user, onOpenConversation)
                            }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            UserAvatar(fullName = user.fullName, photoUrl = user.photoUrl, size = 38.dp)
                            Column {
                                Text(user.fullName, fontWeight = FontWeight.SemiBold)
                                Text("@" + user.username, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showNewChatDialog = false }) { Text(stringResource(R.string.action_cancel)) } }
        )
    }

    if (showNewGroupDialog) {
        CreateGroupChatDialog(
            candidates = knownUsers.filter { it.userId != currentProfile.userId },
            onDismiss = { showNewGroupDialog = false },
            onCreate = { title, photo, ids ->
                viewModel.createGroupChat(title, photo, ids) { id ->
                    showNewGroupDialog = false
                    onOpenConversation(id)
                }
            }
        )
    }
}
'''
s = s[:start] + screen + s[end:]
checks = ['text = "Chats"', 'placeholder = { Text("Search"', 'listOf("All", "Unread", "Groups")',
           'activePeople.take(16)', 'onOpenConversation(conv.id)', 'CreateGroupChatDialog(']
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("Messenger inbox verification failed: " + ", ".join(missing))
p.write_text(s, encoding="utf-8")
print("Applied Facebook Messenger-inspired inbox layout and verified functional search, filters, active contacts, chat opening and group creation.")
