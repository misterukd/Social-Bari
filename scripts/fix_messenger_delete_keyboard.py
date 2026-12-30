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

# Use IME inset changes as a layout event. If the user was at the bottom before
# the keyboard opened, re-align after Compose has measured the reduced viewport.
if "import androidx.compose.foundation.layout.ime" not in s:
    anchor = "import androidx.compose.foundation.layout.WindowInsets\n"
    if anchor not in s: raise SystemExit("WindowInsets import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.foundation.layout.ime\n", 1)

if "import androidx.compose.foundation.layout.WindowInsets" not in s:
    anchor = "import androidx.compose.foundation.layout.PaddingValues\n"
    if anchor not in s: raise SystemExit("PaddingValues import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.foundation.layout.WindowInsets\n", 1)

if "import androidx.compose.ui.platform.LocalDensity" not in s:
    anchor = "import androidx.compose.ui.platform.LocalContext\n"
    if anchor not in s: raise SystemExit("LocalContext import anchor missing")
    s = s.replace(anchor, anchor + "import androidx.compose.ui.platform.LocalDensity\n", 1)
if "import androidx.compose.ui.platform.LocalView" not in s:
    pass
if "val messengerImeBottom = WindowInsets.ime.getBottom(LocalDensity.current)" not in s:
    anchor = "    val messageListState = rememberLazyListState()\n"
    if anchor not in s: raise SystemExit("message list state anchor missing")
    s = s.replace(anchor, anchor + "    val messengerImeBottom = WindowInsets.ime.getBottom(LocalDensity.current)\n", 1)

old = '''                        LaunchedEffect(ui.data.size, inlineCallEvents.size) {
                            if (wasAtBottom) {
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }'''
new = '''                        LaunchedEffect(ui.data.size, inlineCallEvents.size, messengerImeBottom) {
                            if (wasAtBottom) {
                                androidx.compose.runtime.withFrameNanos { }
                                val lastIndex = messageListState.layoutInfo.totalItemsCount - 1
                                if (lastIndex >= 0) messageListState.animateScrollToItem(lastIndex)
                            }
                        }'''
if old in s:
    s = s.replace(old, new, 1)
elif "LaunchedEffect(ui.data.size, inlineCallEvents.size, messengerImeBottom)" not in s:
    raise SystemExit("Auto-scroll effect anchor missing")

# Keep a small tail inset so the final bubble is never flush against the composer.
old = "contentPadding = PaddingValues(14.dp),"
new = "contentPadding = PaddingValues(start = 14.dp, top = 14.dp, end = 14.dp, bottom = 22.dp),"
if old in s:
    s = s.replace(old, new, 1)

screen.write_text(s, encoding="utf-8")

# WindowInsets.ime is provided by Compose Foundation Layout. Declare the
# BOM-managed module explicitly instead of relying on an indirect dependency.
gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
foundation_layout = '  implementation("androidx.compose.foundation:foundation-layout")'
if foundation_layout not in g:
    dependency_anchor = "  implementation(libs.androidx.compose.material3)\\n"
    if dependency_anchor not in g:
        raise SystemExit("Compose Material3 dependency anchor missing")
    g = g.replace(dependency_anchor, dependency_anchor + foundation_layout + "\\n", 1)
    gradle.write_text(g, encoding="utf-8")
if foundation_layout not in gradle.read_text(encoding="utf-8"):
    raise SystemExit("Compose Foundation Layout dependency verification failed")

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
    (screen, 'messengerImeBottom'),
    (screen, 'androidx.compose.runtime.withFrameNanos { }'),
    (repo, 'conversations.filter { uid !in it.hiddenForIds }')
]
for path, marker in checks:
    if marker not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"Messenger regression patch verification failed: {path.name}: {marker}")
print("PASS: per-user inbox/message/call hiding and IME-aware bottom alignment verified.")
