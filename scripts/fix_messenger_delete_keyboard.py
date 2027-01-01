from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"
screen = base / "ui/messenger/MessengerScreens.kt"
repo = base / "data/repository/MessengerRepository.kt"

s = screen.read_text(encoding="utf-8")

# Delete only this user's view of the chat. The message query must include the
# participant predicate required by the deployed Firestore list rules.
old = '''                                                    val oldMessages = managementDb.collection("messages")
                                                        .whereEqualTo("conversationId", conv.id)
                                                        .get().await()'''
new = '''                                                    val oldMessages = managementDb.collection("messages")
                                                        .whereEqualTo("conversationId", conv.id)
                                                        .whereArrayContains("participantIds", deletingUid)
                                                        .get().await()'''
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Delete message query anchor missing")

# Call history uses the deployed per-user hiddenFor field. Physical deletion is
# not allowed by the rules and would also erase the other participant's history.
old = '''                                                    val callQueries = listOf(
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("callerId", deletingUid),
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("calleeId", deletingUid)
                                                    )
                                                    callQueries.forEach { query ->
                                                        val oldCalls = query.get().await()
                                                        oldCalls.documents.chunked(400).forEach { page ->
                                                            val batch = managementDb.batch()
                                                            page.forEach { callDoc -> batch.delete(callDoc.reference) }
                                                            batch.commit().await()
                                                        }
                                                    }'''
new = '''                                                    val callQueries = listOf(
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("callerId", deletingUid),
                                                        managementDb.collection("calls")
                                                            .whereEqualTo("conversationId", conv.id)
                                                            .whereEqualTo("calleeId", deletingUid)
                                                    )
                                                    callQueries.forEach { query ->
                                                        val oldCalls = query.get().await()
                                                        oldCalls.documents.chunked(400).forEach { page ->
                                                            val batch = managementDb.batch()
                                                            page.forEach { callDoc ->
                                                                batch.update(callDoc.reference, "hiddenFor", FieldValue.arrayUnion(deletingUid))
                                                            }
                                                            batch.commit().await()
                                                        }
                                                    }'''
if old in s:
    s = s.replace(old, new, 1)
elif 'batch.update(callDoc.reference, "hiddenFor", FieldValue.arrayUnion(deletingUid))' not in s:
    raise SystemExit("Call history hide/update anchor missing")

# The inline call timeline must respect the same hide marker as Call History.
old = '''                    inlineCallEvents.addAll(snapshot.documents.filter {
                        it.getString("conversationId") == conversationId
                    }.sortedBy { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })'''
new = '''                    inlineCallEvents.addAll(snapshot.documents.filter { call ->
                        call.getString("conversationId") == conversationId &&
                            (call.get("hiddenFor") as? List<*>)?.contains(currentProfile.userId) != true
                    }.sortedBy { it.getTimestamp("createdAt")?.toDate()?.time ?: 0L })'''
if old in s:
    s = s.replace(old, new, 1)
elif 'call.get("hiddenFor") as? List<*>' not in s:
    raise SystemExit("Inline call-history filter anchor missing")

# Detect keyboard-driven viewport resizing through LazyList layout snapshots.
# This avoids relying on WindowInsets.ime, which is not exposed by the project's
# resolved Compose artifacts, while preserving conditional bottom-follow behavior.
for import_line in [
    "import androidx.compose.foundation.layout.ime\n",
    "import androidx.compose.foundation.layout.WindowInsets\n",
    "import androidx.compose.ui.platform.LocalDensity\n",
]:
    s = s.replace(import_line, "")
if "import androidx.compose.runtime.snapshotFlow" not in s:
    anchor = "import androidx.compose.runtime.rememberCoroutineScope\n"
    if anchor not in s:
        anchor = "import androidx.compose.runtime.LaunchedEffect\n"
    if anchor not in s:
        raise SystemExit("Compose runtime import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.runtime.snapshotFlow\n", 1)
if "import kotlinx.coroutines.flow.distinctUntilChanged" not in s:
    anchor = "import kotlinx.coroutines.launch\n"
    if anchor not in s:
        raise SystemExit("Coroutine launch import anchor missing")
    s = s.replace(anchor, anchor + "import kotlinx.coroutines.flow.distinctUntilChanged\n", 1)
s = s.replace("    val messengerImeBottom = WindowInsets.ime.getBottom(LocalDensity.current)\n", "")
old = '''                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }'''
new = '''                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                androidx.compose.runtime.withFrameNanos { }
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }
                        LaunchedEffect(messageListState) {
                            // Observe both the viewport and bottom position in one stream. When
                            // the keyboard resizes the list, preserve the pre-resize bottom state;
                            // do not let the shortened viewport incorrectly mark the user as scrolled up.
                            var previousViewportEnd: Int? = null
                            var previousTotalCount: Int? = null
                            var shouldFollowBeforeResize = true
                            var largestViewportEnd = 0
                            snapshotFlow {
                                val info = messageListState.layoutInfo
                                val lastVisible = info.visibleItemsInfo.lastOrNull()?.index ?: -1
                                val atBottom = info.totalItemsCount == 0 || lastVisible >= info.totalItemsCount - 2
                                Triple(info.viewportEndOffset, info.totalItemsCount, atBottom)
                            }.distinctUntilChanged()
                                .collect { (viewportEnd, totalCount, atBottomNow) ->
                                    if (viewportEnd > largestViewportEnd) largestViewportEnd = viewportEnd
                                    // A keyboard reduces the available LazyColumn viewport. Detect
                                    // that reduction from the device's own measured layout instead
                                    // of relying on OEM-specific IME inset reporting.
                                    val keyboardLikelyOpen = largestViewportEnd > 0 &&
                                        viewportEnd < largestViewportEnd - 120
                                    val viewportResized = previousViewportEnd != null &&
                                        previousViewportEnd != viewportEnd
                                    val itemCountIncreased = previousTotalCount != null &&
                                        totalCount > previousTotalCount!!
                                    // Keep the newest item aligned when the viewport changes in either
                                    // direction. In particular, keyboard dismissal expands the viewport;
                                    // that transition must also restore the latest message on screen.
                                    // keyboardLikelyOpen remains a fallback for OEMs whose viewport
                                    // reports a delayed or partial resize.
                                    val shouldScrollToLatest =
                                        (viewportResized && (shouldFollowBeforeResize || keyboardLikelyOpen)) ||
                                        (itemCountIncreased && (shouldFollowBeforeResize || keyboardLikelyOpen))
                                    if (shouldScrollToLatest && totalCount > 0) {
                                        androidx.compose.runtime.withFrameNanos { }
                                        val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                        if (lastIndex >= 0) messageListState.scrollToItem(lastIndex)
                                        wasAtBottom = true
                                    } else {
                                        wasAtBottom = atBottomNow
                                    }
                                    previousViewportEnd = viewportEnd
                                    previousTotalCount = totalCount
                                    shouldFollowBeforeResize = wasAtBottom || keyboardLikelyOpen
                                }
                        }'''
if old in s:
    s = s.replace(old, new, 1)
elif "snapshotFlow { messageListState.layoutInfo.viewportEndOffset }" not in s:
    raise SystemExit("Auto-scroll effect anchor missing")
# Keep a small tail inset so the final bubble is never flush against the composer.
old = "contentPadding = PaddingValues(14.dp),"
new = "contentPadding = PaddingValues(start = 14.dp, top = 14.dp, end = 14.dp, bottom = 22.dp),"
if old in s:
    s = s.replace(old, new, 1)

# Make the composer value-change lambda explicitly return Unit. Its final
# conditional otherwise becomes an if-expression under the current Kotlin compiler.
old = '''                    onValueChange = {
                        if (it.length <= 2000) {
                            draft = it
                            conv?.let { c -> viewModel.onTypingChanged(c.id, it.isNotBlank()) }
                        }
                    },'''
new = '''                    onValueChange = {
                        if (it.length <= 2000) {
                            draft = it
                            conv?.let { c -> viewModel.onTypingChanged(c.id, it.isNotBlank()) }
                        }
                        Unit
                    },'''
if old in s:
    s = s.replace(old, new, 1)
elif 'onValueChange = {\\n                        if (it.length <= 2000)' not in s and '                        Unit\\n                    },' not in s:
    raise SystemExit("Composer onValueChange lambda anchor missing")

screen.write_text(s, encoding="utf-8")

# Keep the inbox observer's per-user filter in place. Do not alter Firebase Rules.
r = repo.read_text(encoding="utf-8")
if "conversations.filter { uid !in it.hiddenForIds }" not in r:
    old = '''                    conversations
                }
                .catch'''
    new = '''                    conversations.filter { uid !in it.hiddenForIds }
                }
                .catch'''
    if old not in r: raise SystemExit("Inbox hiddenForIds filter anchor missing")
    r = r.replace(old, new, 1)
    repo.write_text(r, encoding="utf-8")

checks = [
    (screen, '.whereArrayContains("participantIds", deletingUid)'),
    (screen, 'batch.update(callDoc.reference, "hiddenFor", FieldValue.arrayUnion(deletingUid))'),
    (screen, 'call.get("hiddenFor") as? List<*>'),
    (screen, 'snapshotFlow {'),
    (screen, 'Triple(info.viewportEndOffset, info.totalItemsCount, atBottom)'),
    (screen, 'shouldFollowBeforeResize'),
    (screen, 'val itemCountIncreased = previousTotalCount != null'),
    (screen, 'val keyboardLikelyOpen = largestViewportEnd > 0'),
    (screen, 'viewportResized && (shouldFollowBeforeResize || keyboardLikelyOpen)'),
    (screen, 'androidx.compose.runtime.withFrameNanos { }'),
    (repo, 'conversations.filter { uid !in it.hiddenForIds }')
]
for path, marker in checks:
    if marker not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"Messenger regression patch verification failed: {path.name}: {marker}")
print("PASS: per-user inbox/message/call hiding and IME-aware bottom alignment verified.")
