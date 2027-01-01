from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/example/data/repository/MessengerRepository.kt"
vm = root / "app/src/main/java/com/example/ui/messenger/MessengerViewModel.kt"
if not repo.is_file() or not vm.is_file():
    raise SystemExit("Messenger repository or ViewModel source is missing")

r = repo.read_text(encoding="utf-8")
v = vm.read_text(encoding="utf-8")

old = """            // Commit the message independently so a conversation-summary rule failure
            // cannot roll back the actual message.
            msgRef.set(msgPayload).await()
            // Best-effort push; message remains sent if notification delivery fails.
            sendMessagePush(conversation.id, msgRef.id)

            val unreadOthers = conversation.participantIds.filter { it != uid }
"""
new = """            // Commit the message independently so a conversation-summary rule failure
            // cannot roll back the actual message.
            msgRef.set(msgPayload).await()

            val unreadOthers = conversation.participantIds.filter { it != uid }
"""
if old in r:
    r = r.replace(old, new, 1)
elif 'val unreadOthers = conversation.participantIds.filter { it != uid }' not in r:
    raise SystemExit("Message send ordering anchor missing")

old_end = """            } catch (summaryError: Exception) {
                // Message is already safely stored. Log the exact denied document path.
                handleFirestoreError(
                    summaryError,
                    OperationType.UPDATE,
                    "conversations/${conversation.id}"
                )
            }
            Result.success(Unit)
"""
new_end = """            } catch (summaryError: Exception) {
                // Message is already safely stored. Log the exact denied document path.
                handleFirestoreError(
                    summaryError,
                    OperationType.UPDATE,
                    "conversations/${conversation.id}"
                )
            }

            // Push delivery is independent of the live Firestore message/preview update.
            // Do not hold the send coroutine open while the remote Worker/FCM responds.
            CoroutineScope(SupervisorJob() + Dispatchers.IO).launch {
                runCatching { sendMessagePush(conversation.id, msgRef.id) }
                    .onFailure { android.util.Log.w("SocialBariMessenger", "Message push enqueue failed", it) }
            }
            Result.success(Unit)
"""
if old_end in r:
    r = r.replace(old_end, new_end, 1)
elif 'Message push enqueue failed' not in r:
    raise SystemExit("Conversation update completion anchor missing")

for imp in [
    "import kotlinx.coroutines.CoroutineScope",
    "import kotlinx.coroutines.SupervisorJob",
    "import kotlinx.coroutines.launch",
]:
    if imp not in r:
        first_import = r.find("import ")
        if first_import < 0:
            raise SystemExit("Repository imports missing")
        r = r[:first_import] + imp + "\n" + r[first_import:]

if "import kotlinx.coroutines.flow.combine" not in v:
    anchor = "import kotlinx.coroutines.flow.catch"
    if anchor not in v:
        raise SystemExit("ViewModel flow import anchor missing")
    v = v.replace(anchor, anchor + "\nimport kotlinx.coroutines.flow.combine", 1)

old_block = """        activeConvJob = viewModelScope.launch {
            repository.observeConversation(conversationId).collect { conv ->
                _activeConversation.value = conv
            }
        }
        activeThreadJob = viewModelScope.launch {
            repository.observeMessages(conversationId)
                .catch { err ->
                    val fs = generateSequence(err) { it.cause }.filterIsInstance<FirebaseFirestoreException>().firstOrNull()
                    if (fs == null && err is CancellationException) throw err
                    _messagesState.value = UiState.Error((fs ?: err).localizedMessage ?: "Failed to load messages")
                }
                .collect { msgs ->
                    _messagesState.value = UiState.Success(msgs)
                    _activeConversation.value?.let { conv ->
                        repository.markConversationRead(conv, msgs)
                    }
                }
        }
"""
new_block = """        // Observe both streams as one state. Separate collectors could deliver the
        // first message snapshot before the conversation snapshot; in that race the
        // old code skipped markConversationRead until another message arrived.
        activeThreadJob = viewModelScope.launch {
            combine(
                repository.observeConversation(conversationId),
                repository.observeMessages(conversationId)
            ) { conversation, messages -> conversation to messages }
                .catch { err ->
                    val fs = generateSequence(err) { it.cause }.filterIsInstance<FirebaseFirestoreException>().firstOrNull()
                    if (fs == null && err is CancellationException) throw err
                    _messagesState.value = UiState.Error((fs ?: err).localizedMessage ?: "Failed to load messages")
                }
                .collect { (conversation, messages) ->
                    _activeConversation.value = conversation
                    _messagesState.value = UiState.Success(messages)
                    // A thread is marked read only while it is actively open.
                    conversation?.let { repository.markConversationRead(it, messages) }
                }
        }
"""
if old_block in v:
    v = v.replace(old_block, new_block, 1)
elif "combine(\n                repository.observeConversation(conversationId)," not in v:
    raise SystemExit("openThread dual-listener block did not match")

message_pos = r.index("msgRef.set(msgPayload).await()")
summary_pos = r.index("convRef.update(", message_pos)
push_pos = r.index("sendMessagePush(conversation.id, msgRef.id)", summary_pos)
assert message_pos < summary_pos < push_pos
assert "CoroutineScope(SupervisorJob() + Dispatchers.IO).launch" in r
assert "conversation?.let { repository.markConversationRead(it, messages) }" in v
repo.write_text(r, encoding="utf-8")
vm.write_text(v, encoding="utf-8")
print("PASS: Firestore message/preview updates do not wait for FCM push")
print("PASS: combined conversation/message listeners reconcile Read on initial state and updates")
