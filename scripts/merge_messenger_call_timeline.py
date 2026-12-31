from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = screen.read_text(encoding="utf-8")

# Build one chronological index for both message documents and call documents.
anchor = '''                        LazyColumn(
                        state = messageListState,'''
insert = '''                        val timelineOrder: List<Triple<Long, Boolean, Int>> = buildList {
                            visibleMessages.forEachIndexed { index, message ->
                                add(Triple(message.createdAt?.toDate()?.time ?: 0L, false, index))
                            }
                            inlineCallEvents.forEachIndexed { index, callEvent ->
                                add(Triple(callEvent.getTimestamp("createdAt")?.toDate()?.time ?: 0L, true, index))
                            }
                        }.sortedWith(
                            compareBy<Triple<Long, Boolean, Int>> { it.first }
                                .thenBy { if (it.second) 0 else 1 }
                        )
                        LazyColumn(
                        state = messageListState,'''
if 'val timelineOrder = remember(visibleMessages, inlineCallEvents)' not in s:
    if s.count(anchor) != 1:
        raise SystemExit("LazyColumn timeline insertion anchor mismatch")
    s = s.replace(anchor, insert, 1)

old_message = '''                        items(visibleMessages, key = { it.id }) { msg ->'''
new_message = '''                        items(timelineOrder.size, key = { timelineIndex ->
                            val entry = timelineOrder[timelineIndex]
                            if (entry.second) "call_" + inlineCallEvents[entry.third].id
                            else visibleMessages[entry.third].id
                        }) { timelineIndex ->
                            val timelineEntry = timelineOrder[timelineIndex]
                            if (!timelineEntry.second) {
                                val msg = visibleMessages[timelineEntry.third]'''
if new_message not in s:
    if s.count(old_message) != 1:
        raise SystemExit("Message LazyColumn items anchor mismatch")
    s = s.replace(old_message, new_message, 1)

old_call = '''                        items(inlineCallEvents, key = { "call_" + it.id }) { call ->'''
new_call = '''                            } else {
                            val call = inlineCallEvents[timelineEntry.third]'''
if new_call not in s:
    if s.count(old_call) != 1:
        raise SystemExit("Call LazyColumn items anchor mismatch")
    s = s.replace(old_call, new_call, 1)

# Keep call-only conversations visible; the empty state applies only when both streams are empty.
old_empty = '''                    if (ui.data.isEmpty() || visibleMessages.isEmpty()) {'''
new_empty = '''                    if (visibleMessages.isEmpty() && inlineCallEvents.isEmpty()) {'''
if old_empty in s:
    s = s.replace(old_empty, new_empty, 1)
elif new_empty not in s:
    raise SystemExit("Call-only empty-state anchor missing")

# The original message item has two closing braces here: one closes its
# message Column and the other closes the LazyColumn item lambda. Once the
# call item is converted to the matching else branch, the second brace must
# be removed or the else becomes detached from the timeline if.
extra_close = '''                            }
                        }
                            } else {
                            val call = inlineCallEvents[timelineEntry.third]'''
correct_branch = '''                            }
                            } else {
                            val call = inlineCallEvents[timelineEntry.third]'''
if extra_close in s:
    s = s.replace(extra_close, correct_branch, 1)
elif correct_branch not in s:
    raise SystemExit("Timeline message-to-call branch structure anchor missing")

# The unified timeline adds an if/else inside the LazyColumn item. The
# original two separate items had one additional scope boundary; close the
# enclosing when expression before rendering the reply preview/composer.
preview_anchor = '''            }

            if (replyingTo != null) {'''
preview_fixed = '''            }
            }

            if (replyingTo != null) {'''
if preview_anchor in s:
    s = s.replace(preview_anchor, preview_fixed, 1)
elif preview_fixed not in s:
    raise SystemExit("Timeline success/when closing-brace anchor missing")

# Preserve the original reply-preview conditional; this timeline change does not need to rewrite it.

if 'items(visibleMessages, key = { it.id })' in s or 'items(inlineCallEvents, key = { "call_" + it.id })' in s:
    raise SystemExit("Separate message/call LazyColumn streams remain")
if s.count('items(timelineOrder.size, key = { timelineIndex ->') != 1:
    raise SystemExit("Unified timeline item stream verification failed")
if 'val call = inlineCallEvents[timelineEntry.third]' not in s:
    raise SystemExit("Call timeline branch missing")
if 'if (visibleMessages.isEmpty() && inlineCallEvents.isEmpty()) {' not in s:
    raise SystemExit("Call-only conversation visibility verification failed")
screen.write_text(s, encoding="utf-8")
print("PASS: Messenger messages and calls share one LazyColumn stream, sorted by createdAt.")
