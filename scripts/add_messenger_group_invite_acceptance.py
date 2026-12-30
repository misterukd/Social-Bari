from pathlib import Path
import sys
root=Path(sys.argv[1])
main=root/'app/src/main/java/com/example/MainActivity.kt'
s=main.read_text(encoding='utf-8')
anchor='    private val chatOpenRequest = mutableStateOf<Pair<String, Long>?>(null)'
if 'groupInviteRequest' not in s:
    if anchor not in s: raise SystemExit('MainActivity state anchor missing')
    s=s.replace(anchor,anchor+'\n    private val groupInviteRequest = mutableStateOf<Triple<String, String, Long>?>(null)',1)
anchor='    private fun captureChatOpenIntent(source: Intent?) {'
if 'captureGroupInviteIntent' not in s:
    insert='''    private fun captureGroupInviteIntent(source: Intent?) {
        val uri = source?.data ?: return
        if (uri.scheme != "socialbari" || uri.host != "group") return
        val conversationId = uri.pathSegments.firstOrNull()?.takeIf { it.isNotBlank() } ?: return
        val code = uri.getQueryParameter("code")?.takeIf { it.isNotBlank() } ?: return
        chatOpenSequence += 1L
        groupInviteRequest.value = Triple(conversationId, code, chatOpenSequence)
    }

'''
    if anchor not in s: raise SystemExit('Intent capture anchor missing')
    s=s.replace(anchor,insert+anchor,1)
s=s.replace('        captureChatOpenIntent(intent)\n    }','        captureChatOpenIntent(intent)\n        captureGroupInviteIntent(intent)\n    }',1)
s=s.replace('        captureChatOpenIntent(intent)\n        window.setSoftInputMode','        captureChatOpenIntent(intent)\n        captureGroupInviteIntent(intent)\n        window.setSoftInputMode',1)
s=s.replace('                    chatOpenRequest = chatOpenRequest.value\n','                    chatOpenRequest = chatOpenRequest.value,\n                    groupInviteRequest = groupInviteRequest.value\n',1)
# Carry the invite request through the authenticated-session boundary.
s=s.replace('                chatOpenRequest = chatOpenRequest\n            )',
            '                chatOpenRequest = chatOpenRequest,\n                groupInviteRequest = groupInviteRequest\n            )',1)
s=s.replace('    firebaseUser: FirebaseUser,\n    chatOpenRequest: Pair<String, Long>?,\n    sessionViewModel:',
            '    firebaseUser: FirebaseUser,\n    chatOpenRequest: Pair<String, Long>?,\n    groupInviteRequest: Triple<String, String, Long>?,\n    sessionViewModel:',1)

s=s.replace('    chatOpenRequest: Pair<String, Long>? = null,\n    auth:', '    chatOpenRequest: Pair<String, Long>? = null,\n    groupInviteRequest: Triple<String, String, Long>? = null,\n    auth:',1)
s=s.replace('                    chatOpenRequest = chatOpenRequest\n','                    chatOpenRequest = chatOpenRequest,\n                    groupInviteRequest = groupInviteRequest\n',1)
s=s.replace('    chatOpenRequest: Pair<String, Long>?\n) {','    chatOpenRequest: Pair<String, Long>?,\n    groupInviteRequest: Triple<String, String, Long>?\n) {',1)
anchor='    val backStackEntry by navController.currentBackStackEntryAsState()'
if 'groupInviteRequest?.third' not in s:
    effect='''    LaunchedEffect(groupInviteRequest?.third) {
        val request = groupInviteRequest
        if (request != null) navController.navigate("messenger_group_invite/${request.first}/${request.second}") { launchSingleTop = true }
    }
'''
    if anchor not in s: raise SystemExit('Nav backstack anchor missing')
    s=s.replace(anchor,effect+anchor,1)
anchor='                    composable(SocialBariRoutes.MESSENGER) {'
if 'messenger_group_invite/{cid}/{code}' not in s:
    route='''                    composable(
                        route = "messenger_group_invite/{cid}/{code}",
                        arguments = listOf(navArgument("cid") { type = NavType.StringType }, navArgument("code") { type = NavType.StringType })
                    ) { entry ->
                        val cid = entry.arguments?.getString("cid").orEmpty()
                        val code = entry.arguments?.getString("code").orEmpty()
                        com.example.ui.messenger.GroupInviteAcceptDialog(
                            conversationId = cid, inviteCode = code, currentUserId = profile.userId,
                            onJoined = { navController.navigate(SocialBariRoutes.chatThreadRoute(cid)) { popUpTo("messenger_group_invite/{cid}/{code}") { inclusive = true } } },
                            onDismiss = { navController.popBackStack() }
                        )
                    }
'''
    if anchor not in s: raise SystemExit('Messenger route anchor missing')
    s=s.replace(anchor,route+anchor,1)
main.write_text(s,encoding='utf-8')
out=root/'app/src/main/java/com/example/ui/messenger/GroupInviteAcceptDialog.kt'
out.write_text(r'''package com.example.ui.messenger

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration

@Composable
internal fun GroupInviteAcceptDialog(
    conversationId: String, inviteCode: String, currentUserId: String,
    onJoined: () -> Unit, onDismiss: () -> Unit
) {
    val db = remember { FirebaseFirestore.getInstance() }
    val doc = remember(conversationId) { db.collection("conversations").document(conversationId) }
    var title by remember { mutableStateOf("Group invitation") }
    var memberCount by remember { mutableStateOf(0) }
    var valid by remember { mutableStateOf(false) }
    var alreadyMember by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(true) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    DisposableEffect(conversationId, inviteCode, currentUserId) {
        val listener: ListenerRegistration = doc.addSnapshotListener { snap, exception ->
            loading = false
            if (exception != null || snap == null || !snap.exists()) {
                error = "Invitation could not be opened. The link may be invalid or disabled."
                valid = false
            } else {
                val participants = snap.get("participantIds") as? List<*> ?: emptyList<Any>()
                val enabled = snap.getBoolean("inviteEnabled") ?: false
                val savedCode = snap.getString("inviteCode").orEmpty()
                title = snap.getString("title")?.takeIf { it.isNotBlank() } ?: "Social Bari group"
                memberCount = participants.size
                alreadyMember = currentUserId in participants
                valid = snap.getString("type") == "GROUP" && enabled && savedCode == inviteCode && inviteCode.isNotBlank() && (participants.size < 50 || alreadyMember)
                error = when {
                    !enabled || savedCode != inviteCode -> "This invitation has expired or was disabled."
                    participants.size >= 50 && !alreadyMember -> "This group has reached its 50-member limit."
                    else -> null
                }
            }
        }
        onDispose { listener.remove() }
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Join group") },
        text = {
            Column(Modifier.fillMaxWidth()) {
                Text(title, style = MaterialTheme.typography.titleMedium)
                Text("$memberCount members", style = MaterialTheme.typography.bodyMedium)
                when {
                    loading -> CircularProgressIndicator()
                    alreadyMember -> Text("You are already a member of this group.")
                    error != null -> Text(error.orEmpty(), color = MaterialTheme.colorScheme.error)
                    valid -> Text("You were invited to join this Social Bari group.")
                }
            }
        },
        confirmButton = {
            Button(enabled = valid && !alreadyMember && !busy && !loading, onClick = {
                busy = true
                error = null
                doc.update(mapOf("participantIds" to FieldValue.arrayUnion(currentUserId), "updatedAt" to FieldValue.serverTimestamp()))
                    .addOnSuccessListener { busy = false; onJoined() }
                    .addOnFailureListener { busy = false; error = "Could not join this group. Please check the invitation and try again." }
            }) { Text(if (busy) "Joining…" else "Join group") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Close") } }
    )
}
''',encoding='utf-8')
print('PASS: invite deep-link capture, invite preview and join flow injected')
