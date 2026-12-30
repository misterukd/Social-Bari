from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8-sig")
if "\n" not in s and chr(92) + "n" in s:
    s = s.replace(chr(92) + "n", "\n")

def add_import(line):
    global s
    if line not in s:
        pos = s.find("\n", s.find("package "))
        s = s[:pos + 1] + "\n" + line + s[pos + 1:]

for imp in [
    "import androidx.compose.foundation.lazy.LazyColumn",
    "import androidx.compose.foundation.lazy.items",
    "import androidx.compose.material.icons.rounded.History",
    "import androidx.compose.material.icons.rounded.DeleteOutline",
    "import com.google.firebase.firestore.FieldValue",
    "import androidx.compose.material.icons.rounded.Phone",
    "import androidx.compose.material.icons.rounded.Videocam",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
    "import androidx.compose.material3.Divider",
    "import androidx.compose.ui.text.font.FontWeight",
    "import com.google.firebase.firestore.DocumentSnapshot",
    "import com.google.firebase.firestore.FirebaseFirestore",
    "import com.google.firebase.firestore.ListenerRegistration",
]:
    add_import(imp)

anchor = """    var showGroupInfoDialog by remember { mutableStateOf(false) }"""
if anchor not in s:
    raise SystemExit("ChatThread dialog state anchor missing")
if "var showCallHistoryDialog by remember" not in s:
    s = s.replace(anchor, anchor + "\n    var showCallHistoryDialog by remember { mutableStateOf(false) }", 1)

toolbar_anchor = """                actions = {
                    if (conv?.type == "DIRECT" && peerId != null) {"""
toolbar_replacement = """                actions = {
                    IconButton(onClick = { showCallHistoryDialog = true }) {
                        Icon(Icons.Rounded.History, contentDescription = "Call history")
                    }
                    if (conv?.type == "DIRECT" && peerId != null) {"""
if toolbar_anchor not in s:
    raise SystemExit("ChatThread toolbar anchor missing")
if 'contentDescription = "Call history"' not in s:
    s = s.replace(toolbar_anchor, toolbar_replacement, 1)

dialog_anchor = """    SocialBariWebRtcCallDialog(
        manager = callManager,"""
dialog_insert = """    if (showCallHistoryDialog) {
        MessengerCallHistoryDialog(
            userId = currentProfile.userId,
            onDismiss = { showCallHistoryDialog = false },
            onCallBack = { targetId, video ->
                showCallHistoryDialog = false
                requestCall(video, targetId)
            }
        )
    }

    SocialBariWebRtcCallDialog(
        manager = callManager,"""
if dialog_anchor not in s:
    raise SystemExit("WebRTC dialog anchor missing")
if "MessengerCallHistoryDialog(" not in s:
    s = s.replace(dialog_anchor, dialog_insert, 1)

history = r"""

@Composable
private fun MessengerCallHistoryDialog(
    userId: String,
    onDismiss: () -> Unit,
    onCallBack: (String, Boolean) -> Unit
) {
    val calls = remember { mutableStateListOf<DocumentSnapshot>() }
    var loading by remember { mutableStateOf(true) }
    var selectedFilter by remember { mutableStateOf("ALL") }
    var listener by remember { mutableStateOf<ListenerRegistration?>(null) }

    DisposableEffect(userId) {
        listener = FirebaseFirestore.getInstance()
            .collection("calls")
            .whereArrayContains("participantIds", userId)
            .limit(100)
            .addSnapshotListener { snapshot, error ->
                loading = false
                if (error == null && snapshot != null) {
                    calls.clear()
                    calls.addAll(snapshot.documents.filter { doc ->
                        val hidden = doc.get("hiddenFor") as? List<*>
                        hidden?.contains(userId) != true
                    }.sortedByDescending { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })
                }
            }
        onDispose { listener?.remove(); listener = null }
    }

    val visible = calls.filter { doc ->
        val status = doc.getString("status").orEmpty().uppercase()
        when (selectedFilter) {
            "MISSED" -> status == "MISSED" || status == "REJECTED" || status == "NO_ANSWER"
            "OUTGOING" -> doc.getString("callerId") == userId
            "INCOMING" -> doc.getString("calleeId") == userId
            else -> true
        }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Call history", fontWeight = FontWeight.Bold) },
        text = {
            Column {
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    listOf("ALL", "MISSED", "OUTGOING", "INCOMING").forEach { filter ->
                        androidx.compose.material3.FilterChip(
                            selected = selectedFilter == filter,
                            onClick = { selectedFilter = filter },
                            label = { Text(when(filter) {
                                "ALL" -> "All"
                                "MISSED" -> "Missed"
                                "OUTGOING" -> "Outgoing"
                                else -> "Incoming"
                            }) }
                        )
                    }
                }
                Spacer(Modifier.height(8.dp))
                when {
                    loading -> Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                        CircularProgressIndicator()
                    }
                    visible.isEmpty() -> Text("No calls found.", modifier = Modifier.padding(20.dp))
                    else -> LazyColumn(modifier = Modifier.heightIn(max = 420.dp)) {
                        items(visible, key = { it.id }) { doc ->
                            val caller = doc.getString("callerId").orEmpty()
                            val callee = doc.getString("calleeId").orEmpty()
                            val outgoing = caller == userId
                            val peerId = if (outgoing) callee else caller
                            val name = doc.getString(if (outgoing) "calleeName" else "callerName")
                                ?: doc.getString("peerName") ?: "Social-Bari user"
                            val video = doc.getString("callType") == "VIDEO"
                            val status = doc.getString("status").orEmpty()
                            val duration = (doc.getLong("durationSeconds") ?: 0L).coerceAtLeast(0L)
                            val date = doc.getTimestamp("createdAt")?.toDate()?.let {
                                java.text.SimpleDateFormat("dd MMM yyyy, hh:mm a", java.util.Locale.getDefault()).format(it)
                            } ?: "Time unavailable"
                            Row(
                                modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Icon(
                                    if (video) Icons.Rounded.Videocam else Icons.Rounded.Phone,
                                    contentDescription = if (video) "Video call" else "Voice call"
                                )
                                Column(Modifier.weight(1f)) {
                                    Text(name, fontWeight = FontWeight.SemiBold)
                                    Text(
                                        (if (outgoing) "Outgoing" else "Incoming") + " • " +
                                            (if (status == "REJECTED" || status == "MISSED" || status == "NO_ANSWER") "Missed" else if (status == "ENDED") "Ended" else status.lowercase()) +
                                            " • " + (if (video) "Video" else "Audio"),
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                    Text(date + " • " + (duration / 60) + "m " + (duration % 60) + "s",
                                        style = MaterialTheme.typography.bodySmall)
                                }
                                IconButton(onClick = { if (peerId.isNotBlank()) onCallBack(peerId, video) }) {
                                    Icon(if (video) Icons.Rounded.Videocam else Icons.Rounded.Phone, contentDescription = "Call back")
                                }
                                IconButton(onClick = {
                                    doc.reference.update("hiddenFor", FieldValue.arrayUnion(userId))
                                }) {
                                    Icon(Icons.Rounded.DeleteOutline, contentDescription = "Hide call from history")
                                }
                            }
                            Divider()
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } }
    )
}
"""
if "private fun MessengerCallHistoryDialog(" not in s:
    s = s.rstrip() + "\n" + history + "\n"
screen.write_text(s)
for item in ['contentDescription = "Call history"', "MessengerCallHistoryDialog(", 'whereArrayContains("participantIds", userId)', 'onCallBack(peerId, video)', '"MISSED"']:
    if item not in s:
        raise SystemExit("Call history verification failed: " + item)
print("Integrated Messenger call history: all/incoming/outgoing/missed filters, timestamps, durations and one-tap callback.")
