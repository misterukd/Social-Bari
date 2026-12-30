from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, fn):
 p=root/path; s=p.read_text(); s=fn(s); p.write_text(s)
def add(s,a,b,label):
 if b in s: return s
 if a not in s: raise SystemExit(label+' anchor missing')
 return s.replace(a,b,1)
def model(s):
 return add(s,'    val unreadUserIds: List<String> = emptyList(),\n    @ServerTimestamp val createdAt: Timestamp? = null,','    val unreadUserIds: List<String> = emptyList(),\n    val pinnedMessageId: String? = null,\n    val pinnedMessageText: String? = null,\n    val pinnedMessageSenderName: String? = null,\n    val pinnedBy: String? = null,\n    @ServerTimestamp val pinnedAt: Timestamp? = null,\n    @ServerTimestamp val createdAt: Timestamp? = null,','Conversation model')
edit('app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt',model)
def repository(s):
 method='''    suspend fun pinMessage(conversation: Conversation, message: ChatMessage): Result<Unit> {
        val uid = auth.currentUser?.uid ?: return Result.failure(IllegalStateException("Sign in required."))
        if (uid !in conversation.participantIds || (conversation.type == "GROUP" && uid !in conversation.adminIds))
            return Result.failure(SecurityException("Only chat members (group admins in groups) can pin messages."))
        if (message.conversationId != conversation.id || message.deleted)
            return Result.failure(IllegalArgumentException("This message cannot be pinned."))
        return try {
            db.collection("conversations").document(conversation.id).update(mapOf(
                "pinnedMessageId" to message.id,
                "pinnedMessageText" to (message.text ?: when (message.mediaType) { "IMAGE" -> "Photo"; "VIDEO" -> "Video"; "VOICE" -> "Voice message"; else -> "Message" }).take(180),
                "pinnedMessageSenderName" to message.senderName.take(60),
                "pinnedBy" to uid,
                "pinnedAt" to FieldValue.serverTimestamp(),
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "conversations/${conversation.id}"); Result.failure(e)
        }
    }

    suspend fun unpinMessage(conversation: Conversation): Result<Unit> {
        val uid = auth.currentUser?.uid ?: return Result.failure(IllegalStateException("Sign in required."))
        if (uid !in conversation.participantIds || (conversation.type == "GROUP" && uid !in conversation.adminIds))
            return Result.failure(SecurityException("Only chat members (group admins in groups) can unpin messages."))
        return try {
            db.collection("conversations").document(conversation.id).update(mapOf(
                "pinnedMessageId" to FieldValue.delete(), "pinnedMessageText" to FieldValue.delete(),
                "pinnedMessageSenderName" to FieldValue.delete(), "pinnedBy" to FieldValue.delete(),
                "pinnedAt" to FieldValue.delete(), "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, "conversations/${conversation.id}"); Result.failure(e)
        }
    }

'''
 return add(s,'    suspend fun setTyping(conversationId: String, typing: Boolean) {',method+'    suspend fun setTyping(conversationId: String, typing: Boolean) {','Repository')
edit('app/src/main/java/com/example/data/repository/MessengerRepository.kt',repository)
def viewmodel(s):
 m='''    fun pinMessage(conversation: Conversation, message: ChatMessage) {
        viewModelScope.launch {
            repository.pinMessage(conversation, message)
                .onSuccess { _actionMessage.value = "Message pinned" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not pin message" }
        }
    }

    fun unpinMessage(conversation: Conversation) {
        viewModelScope.launch {
            repository.unpinMessage(conversation)
                .onSuccess { _actionMessage.value = "Message unpinned" }
                .onFailure { _actionMessage.value = it.localizedMessage ?: "Could not unpin message" }
        }
    }

'''
 return add(s,'    fun editMessage(messageId: String, newText: String) {',m+'    fun editMessage(messageId: String, newText: String) {','ViewModel')
edit('app/src/main/java/com/example/ui/messenger/MessengerViewModel.kt',viewmodel)
def screen(s):
 # imports
 for imp in ['import androidx.compose.foundation.clickable','import androidx.compose.foundation.lazy.rememberLazyListState','import androidx.compose.runtime.rememberCoroutineScope','import kotlinx.coroutines.launch']:
  if imp not in s: s=s.replace('package com.example.ui.messenger\n','package com.example.ui.messenger\n\n'+imp+'\n',1)
 s=add(s,'    var messageSearchQuery by remember { mutableStateOf("") }\n','    var messageSearchQuery by remember { mutableStateOf("") }\n    val messageListState = rememberLazyListState()\n    val messageScrollScope = rememberCoroutineScope()\n','Search state')
 pin='''                    if (!conv?.pinnedMessageId.isNullOrBlank()) {
                        Surface(
                            color = MaterialTheme.colorScheme.secondaryContainer,
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 4.dp)
                                .clickable {
                                    val targetIndex = ui.data.indexOfFirst { it.id == conv?.pinnedMessageId }
                                    if (targetIndex >= 0) messageScrollScope.launch { messageListState.animateScrollToItem(targetIndex) }
                                },
                            shape = RoundedCornerShape(10.dp)
                        ) {
                            Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Rounded.PushPin, contentDescription = "Pinned message", tint = MaterialTheme.colorScheme.primary)
                                Spacer(Modifier.width(8.dp))
                                Column(Modifier.weight(1f)) {
                                    Text("Pinned message", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                                    Text("${conv?.pinnedMessageSenderName.orEmpty()}: ${conv?.pinnedMessageText.orEmpty()}", maxLines = 1, style = MaterialTheme.typography.bodySmall)
                                }
                                if (conv != null && (conv.type != "GROUP" || currentProfile.userId in conv.adminIds))
                                    IconButton(onClick = { viewModel.unpinMessage(conv) }) { Icon(Icons.Rounded.Close, contentDescription = "Unpin message") }
                            }
                        }
                    }
'''
 s=add(s,'                    }\n                    if (ui.data.isEmpty() || visibleMessages.isEmpty()) {','                    }\n'+pin+'                    if (ui.data.isEmpty() || visibleMessages.isEmpty()) {','Pinned banner')
 s=add(s,'                    } else LazyColumn(\n                        modifier = Modifier.weight(1f).fillMaxWidth(),','                    } else LazyColumn(\n                        state = messageListState,\n                        modifier = Modifier.weight(1f).fillMaxWidth(),','Message list')
 menu='''                                        if (conv != null && !msg.deleted && (conv.type != "GROUP" || currentProfile.userId in conv.adminIds)) {
                                            DropdownMenuItem(
                                                text = { Text(if (conv.pinnedMessageId == msg.id) "Unpin message" else "Pin message") },
                                                leadingIcon = { Icon(Icons.Rounded.PushPin, contentDescription = null) },
                                                onClick = {
                                                    showMsgMenu = false
                                                    if (conv.pinnedMessageId == msg.id) viewModel.unpinMessage(conv)
                                                    else viewModel.pinMessage(conv, msg)
                                                }
                                            )
                                        }
'''
 s=add(s,'                                        DropdownMenuItem(\n                                            text = { Text("Forward") },',menu+'                                        DropdownMenuItem(\n                                            text = { Text("Forward") },','Pin menu')
 return s
edit('app/src/main/java/com/example/ui/messenger/MessengerScreens.kt',screen)
print('Pin/unpin implementation patched.')
