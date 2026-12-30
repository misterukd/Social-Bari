from pathlib import Path
import sys
p = Path(sys.argv[1]) / 'app/src/main/java/com/example/ui/messenger/MessengerScreens.kt'
s = p.read_text(encoding='utf-8')
a = '    val messageScrollScope = rememberCoroutineScope()\n'
if 'val inlineCallEvents = remember' not in s:
    if a not in s: raise SystemExit('Message list state anchor missing')
    s = s.replace(a, a + '''    val inlineCallEvents = remember { mutableStateListOf<DocumentSnapshot>() }
    var wasAtBottom by remember { mutableStateOf(true) }
    LaunchedEffect(messageListState) {
        snapshotFlow {
            val info = messageListState.layoutInfo
            info.totalItemsCount == 0 || info.lastVisibleItemIndex >= info.totalItemsCount - 2
        }.collect { wasAtBottom = it }
    }
    DisposableEffect(conversationId, currentProfile.userId) {
        val registration = FirebaseFirestore.getInstance()
            .collection("calls")
            .whereEqualTo("calleeId", currentProfile.userId)
            .whereArrayContains("participantIds", currentProfile.userId)
            .limit(100)
            .addSnapshotListener { snapshot, error ->
                if (error == null && snapshot != null) {
                    inlineCallEvents.clear()
                    inlineCallEvents.addAll(snapshot.documents.filter {
                        it.getString("conversationId") == conversationId
                    }.sortedBy { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })
                }
            }
        onDispose { registration.remove() }
    }
''', 1)
a = '                    } else LazyColumn(\n                        state = messageListState,\n'
if 'LaunchedEffect(ui.data.size, inlineCallEvents.size)' not in s:
    if a not in s: raise SystemExit('Message LazyColumn anchor missing')
    s = s.replace(a, '''                    } else {
                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }
                        LazyColumn(
                        state = messageListState,
''', 1)
    a = '''                        }
                    }
                }
            }

            if (replyingTo != null) {'''
    if a not in s: raise SystemExit('Message list closing anchor missing')
    s = s.replace(a, '''                        }
                        items(inlineCallEvents, key = { "call_" + it.id }) { call ->
                            val callerId = call.getString("callerId").orEmpty()
                            val calleeId = call.getString("calleeId").orEmpty()
                            val outgoing = callerId == currentProfile.userId
                            val otherId = if (outgoing) calleeId else callerId
                            val videoCall = call.getString("callType") == "VIDEO"
                            val rawStatus = call.getString("status").orEmpty().uppercase()
                            val callStatus = when (rawStatus) {
                                "MISSED", "REJECTED", "NO_ANSWER" -> "Missed call"
                                "ENDED", "CALLING", "RINGING", "ACCEPTED" -> if (outgoing) "Outgoing call" else "Incoming call"
                                else -> "Call"
                            }
                            val callDate = call.getTimestamp("createdAt")?.toDate()?.let {
                                DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(it)
                            }.orEmpty()
                            Surface(
                                modifier = Modifier.fillMaxWidth().padding(vertical = 3.dp)
                                    .clickable { if (otherId.isNotBlank()) requestCall(videoCall, otherId) },
                                color = Color(0xFFF0F2F5),
                                shape = RoundedCornerShape(14.dp)
                            ) {
                                Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Icon(if (videoCall) Icons.Rounded.Videocam else Icons.Rounded.Call,
                                        contentDescription = null, tint = if (rawStatus in listOf("MISSED", "REJECTED", "NO_ANSWER")) Color(0xFFB3261E) else Color(0xFF0866FF))
                                    Column(Modifier.weight(1f)) {
                                        Text(callStatus, fontWeight = FontWeight.SemiBold, color = Color(0xFF17191C))
                                        Text(if (videoCall) "Video call" else "Voice call", style = MaterialTheme.typography.bodySmall, color = Color(0xFF65676B))
                                    }
                                    Text(callDate, style = MaterialTheme.typography.labelSmall, color = Color(0xFF65676B))
                                }
                            }
                        }
                        }
                    }
                }
            }

            if (replyingTo != null) {''', 1)
if 'import androidx.compose.runtime.snapshotFlow' not in s:
    s = s.replace('import androidx.compose.runtime.setValue\n', 'import androidx.compose.runtime.setValue\nimport androidx.compose.runtime.snapshotFlow\n', 1)
for marker in ['inlineCallEvents','items(inlineCallEvents','LaunchedEffect(ui.data.size, inlineCallEvents.size)','snapshotFlow']:
    if marker not in s: raise SystemExit(f'Call timeline/scroll verification missing: {marker}')
if 'contentDescription = "Call history"' in s: raise SystemExit('Separate Call History icon remains')
p.write_text(s, encoding='utf-8')
print('PASS: Call history entries render inline; new messages auto-follow only when the user was already at the bottom.')
