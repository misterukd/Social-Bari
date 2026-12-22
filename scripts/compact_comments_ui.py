from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/home/PostComposerAndCards.kt"
s = p.read_text(encoding="utf-8")
if "import androidx.compose.ui.window.Dialog" not in s:
    anchor = "import androidx.compose.ui.unit.dp\n"
    s = s.replace(anchor, anchor + "import androidx.compose.foundation.layout.fillMaxSize\\n", 1)
    if anchor not in s:
        raise SystemExit("Compose unit import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.ui.window.Dialog\nimport androidx.compose.ui.window.DialogProperties\n", 1)
start = s.index("@Composable\nfun CommentsDialog(")
end = s.index("@Composable\nprivate fun CommentItemBlock(", start)
new = r'''@Composable
fun CommentsDialog(
    commentsState: UiState<List<PostComment>>,
    currentUserId: String,
    onDismiss: () -> Unit,
    onAddComment: (String, String?) -> Unit,
    onEditComment: (String, String) -> Unit,
    onDeleteComment: (PostComment) -> Unit
) {
    var draft by remember { mutableStateOf("") }
    var replyingTo by remember { mutableStateOf<PostComment?>(null) }
    var editingComment by remember { mutableStateOf<PostComment?>(null) }

    Dialog(onDismissRequest = onDismiss, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(
            modifier = Modifier.fillMaxWidth(0.96f).heightIn(min = 360.dp, max = 680.dp),
            shape = RoundedCornerShape(22.dp),
            color = MaterialTheme.colorScheme.surface,
            shadowElevation = 12.dp
        ) {
            Column(modifier = Modifier.fillMaxWidth().heightIn(min = 360.dp, max = 680.dp)) {
                Box(modifier = Modifier.fillMaxWidth().padding(top = 10.dp), contentAlignment = Alignment.Center) {
                    Surface(modifier = Modifier.width(46.dp).height(5.dp), shape = RoundedCornerShape(50),
                        color = MaterialTheme.colorScheme.primary.copy(alpha = 0.75f)) {}
                }
                Row(
                    modifier = Modifier.fillMaxWidth().padding(start = 18.dp, end = 8.dp, top = 10.dp, bottom = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    val count = (commentsState as? UiState.Success)?.data?.size
                    Text(
                        text = if (count == null) stringResource(R.string.feed_comments_count)
                            else "${stringResource(R.string.feed_comments_count)} · $count",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    IconButton(onClick = onDismiss) {
                        Icon(Icons.Rounded.Close, contentDescription = stringResource(R.string.action_cancel),
                            tint = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f))
                when (commentsState) {
                    UiState.Loading -> Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                        CircularProgressIndicator(color = MaterialTheme.colorScheme.primary)
                    }
                    is UiState.Error -> Box(Modifier.weight(1f).fillMaxWidth().padding(20.dp), contentAlignment = Alignment.Center) {
                        Text(commentsState.message, color = MaterialTheme.colorScheme.error)
                    }
                    is UiState.Success -> {
                        val all = commentsState.data
                        val topLevel = remember(all) { all.filter { it.parentCommentId.isNullOrBlank() } }
                        val repliesMap = remember(all) { all.filter { !it.parentCommentId.isNullOrBlank() }.groupBy { it.parentCommentId!! } }
                        if (all.isEmpty()) {
                            Box(Modifier.weight(1f).fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Icon(Icons.Rounded.ChatBubbleOutline, contentDescription = null,
                                        tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(34.dp))
                                    Text(stringResource(R.string.feed_no_comments), color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                            }
                        } else {
                            LazyColumn(
                                modifier = Modifier.weight(1f).fillMaxWidth(),
                                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 12.dp),
                                verticalArrangement = Arrangement.spacedBy(12.dp)
                            ) {
                                items(topLevel, key = { it.id }) { comment ->
                                    CommentItemBlock(
                                        comment = comment, isOwner = comment.authorId == currentUserId,
                                        onReply = { replyingTo = comment; editingComment = null },
                                        onEdit = { editingComment = comment; draft = comment.text; replyingTo = null },
                                        onDelete = { onDeleteComment(comment) }
                                    )
                                    repliesMap[comment.id].orEmpty().forEach { reply ->
                                        Row(modifier = Modifier.padding(start = 28.dp, top = 5.dp)) {
                                            Surface(modifier = Modifier.width(2.dp).height(34.dp),
                                                color = MaterialTheme.colorScheme.primary.copy(alpha = 0.35f),
                                                shape = RoundedCornerShape(50)) {}
                                            Box(modifier = Modifier.weight(1f).padding(start = 8.dp)) {
                                                CommentItemBlock(
                                                    comment = reply, isOwner = reply.authorId == currentUserId,
                                                    onReply = null,
                                                    onEdit = { editingComment = reply; draft = reply.text; replyingTo = null },
                                                    onDelete = { onDeleteComment(reply) }
                                                )
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                if (replyingTo != null || editingComment != null) {
                    Row(modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            text = if (editingComment != null) stringResource(R.string.action_edit)
                                else "${stringResource(R.string.feed_replying_to)} ${replyingTo?.authorName.orEmpty()}",
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.weight(1f)
                        )
                        TextButton(onClick = { replyingTo = null; editingComment = null; draft = "" }) {
                            Text(stringResource(R.string.action_cancel))
                        }
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.7f))
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    OutlinedTextField(
                        value = draft, onValueChange = { if (it.length <= 1000) draft = it },
                        placeholder = { Text(stringResource(R.string.feed_comment_hint), style = MaterialTheme.typography.bodyMedium) },
                        maxLines = 3, modifier = Modifier.weight(1f), shape = RoundedCornerShape(22.dp)
                    )
                    Surface(
                        shape = RoundedCornerShape(50),
                        color = if (draft.isNotBlank()) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant,
                        modifier = Modifier.size(44.dp).clip(RoundedCornerShape(50)).clickable(enabled = draft.isNotBlank()) {
                            val clean = draft.trim()
                            if (editingComment != null) {
                                onEditComment(editingComment!!.id, clean)
                                editingComment = null
                            } else {
                                onAddComment(clean, replyingTo?.id)
                                replyingTo = null
                            }
                            draft = ""
                        }
                    ) {
                        Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = stringResource(R.string.feed_comment_btn),
                                tint = if (draft.isNotBlank()) Color.White else MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
        }
    }
}

'''
s = s[:start] + new + s[end:]
if "import androidx.compose.material.icons.rounded.Close" not in s:
    anchor = "import androidx.compose.material.icons.rounded.ChatBubbleOutline\n"
    if anchor not in s:
        raise SystemExit("Icon import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.material.icons.rounded.Close\n", 1)
section = s[s.index("fun CommentsDialog("):s.index("@Composable\nprivate fun CommentItemBlock(")]
if "AlertDialog(" in section or "confirmButton" in section or "DialogProperties(usePlatformDefaultWidth = false)" not in section:
    raise SystemExit("Comments UI replacement verification failed")
p.write_text(s, encoding="utf-8")
print("Applied compact Facebook-style comments sheet; preserved existing live comments, reply, edit and delete callbacks.")
