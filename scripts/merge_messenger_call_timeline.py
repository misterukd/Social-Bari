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

# Keep the message branch open so the call branch is the matching else of the timeline entry.
broken = '''                        }
                            } else {
                            val call = inlineCallEvents[timelineEntry.third]'''
correct = '''                            } else {
                            val call = inlineCallEvents[timelineEntry.third]'''
if broken in s:
    s = s.replace(broken, correct, 1)
elif correct not in s:
    raise SystemExit("Timeline branch brace repair anchor missing")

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
