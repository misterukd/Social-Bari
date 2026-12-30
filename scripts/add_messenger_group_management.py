from pathlib import Path
import re
import sys
root=Path(sys.argv[1])
screen=root/"app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
model=root/"app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"
s=screen.read_text(encoding="utf-8")
m=model.read_text(encoding="utf-8")
state='    var chatHeadConversation by remember { mutableStateOf<Conversation?>(null) }'
if "var groupToManage by remember" not in s:
    if state not in s: raise SystemExit("Group state anchor missing")
    s=s.replace(state,state+'\n    var groupToManage by remember { mutableStateOf<String?>(null) }',1)
menu='                                    DropdownMenu(expanded = showFriendActions, onDismissRequest = { showFriendActions = false }) {'
if 'Text("Manage group")' not in s:
    if menu not in s: raise SystemExit("Group menu anchor missing")
    s=s.replace(menu,menu+'''
                                        if (conv.type == "GROUP") {
                                            DropdownMenuItem(text = { androidx.compose.material3.Text("Manage group") },
                                                onClick = { showFriendActions = false; groupToManage = conv.id })
                                        }''',1)
anchor='    if (showNewChatDialog) {'
if "GroupManagementDialog(" not in s:
    if anchor not in s: raise SystemExit("Group dialog anchor missing")
    s=s.replace(anchor,'''    groupToManage?.let { groupId ->
        GroupManagementDialog(groupId, currentProfile.userId) { groupToManage = null }
    }

'''+anchor,1)
if "val moderatorIds: List<String>" not in m:
    a="    val adminIds: List<String> = emptyList(),"
    if a not in m: raise SystemExit("Conversation admin model anchor missing")
    m=m.replace(a,a+'''
    val moderatorIds: List<String> = emptyList(),
    val inviteCode: String? = null,
    val inviteEnabled: Boolean = true,''',1)
model.write_text(m,encoding="utf-8")
screen.write_text(s,encoding="utf-8")
dialog=root/"app/src/main/java/com/example/ui/messenger/GroupManagementDialog.kt"
dialog.write_text(r'''package com.example.ui.messenger
import android.content.Intent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import java.security.SecureRandom

@Composable
internal fun GroupManagementDialog(conversationId:String,currentUserId:String,onDismiss:()->Unit) {
    val db=remember { FirebaseFirestore.getInstance() }
    val doc=remember(conversationId) { db.collection("conversations").document(conversationId) }
    val context=LocalContext.current
    var title by remember { mutableStateOf("") }
    var photo by remember { mutableStateOf("") }
    var invite by remember { mutableStateOf("") }
    var inviteEnabled by remember { mutableStateOf(true) }
    var members by remember { mutableStateOf(emptyList<String>()) }
    var admins by remember { mutableStateOf(emptyList<String>()) }
    var moderators by remember { mutableStateOf(emptyList<String>()) }
    var addId by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var confirmDelete by remember { mutableStateOf(false) }
    val isAdmin=currentUserId in admins
    val canManage=isAdmin || currentUserId in moderators
    DisposableEffect(conversationId) {
        val listener:ListenerRegistration=doc.addSnapshotListener { snap,e ->
            if(e!=null) error=e.localizedMessage
            else if(snap!=null && snap.exists()) {
                title=snap.getString("title").orEmpty()
                photo=snap.getString("photoUrl").orEmpty()
                invite=snap.getString("inviteCode").orEmpty()
                inviteEnabled=snap.getBoolean("inviteEnabled") ?: true
                members=snap.get("participantIds") as? List<String> ?: emptyList()
                admins=snap.get("adminIds") as? List<String> ?: emptyList()
                moderators=snap.get("moderatorIds") as? List<String> ?: emptyList()
            }
        }
        onDispose { listener.remove() }
    }
    fun save(values:Map<String,Any>) {
        busy=true; error=null
        doc.update(values+("updatedAt" to FieldValue.serverTimestamp()))
            .addOnSuccessListener { busy=false }
            .addOnFailureListener { busy=false; error=it.localizedMessage ?: "Update failed" }
    }
    AlertDialog(onDismissRequest=onDismiss,title={Text("Group management")},
        text={
            Column(Modifier.fillMaxWidth()) {
                Text(if(isAdmin) "Admin" else if(currentUserId in moderators) "Moderator" else "Member",color=MaterialTheme.colorScheme.primary)
                OutlinedTextField(title,{title=it.take(80)},label={Text("Group name")},enabled=isAdmin,modifier=Modifier.fillMaxWidth())
                OutlinedTextField(photo,{photo=it.take(500)},label={Text("Group photo URL")},enabled=isAdmin,modifier=Modifier.fillMaxWidth())
                if(isAdmin) Button(onClick={save(mapOf("title" to title.trim(),"photoUrl" to photo.trim()))},enabled=!busy && title.isNotBlank()) { Text("Save group information") }
                Divider()
                Text("Members: "+members.size)
                LazyColumn(Modifier.heightIn(max=210.dp)) {
                    items(members,key={it}) { id ->
                        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) {
                            Column(Modifier.weight(1f)) {
                                GroupMemberProfileButton(id)
                                Text(when { id in admins -> "Admin"; id in moderators -> "Moderator"; else -> "Member" },style=MaterialTheme.typography.labelSmall)
                            }
                            if(id!=currentUserId && canManage && id !in admins) TextButton(onClick={
                                save(mapOf("participantIds" to members.filterNot{it==id},"moderatorIds" to moderators.filterNot{it==id}))
                            }) { Text("Remove") }
                            if(id!=currentUserId && isAdmin) TextButton(onClick={
                                if(id in admins) {
                                    if(admins.size>1) save(mapOf("adminIds" to admins.filterNot{it==id})) else error="Keep at least one Admin."
                                } else save(mapOf("adminIds" to (admins+id).distinct()))
                            }) { Text(if(id in admins) "Remove Admin" else "Make Admin") }
                            if(id!=currentUserId && isAdmin) TextButton(onClick={
                                save(mapOf("moderatorIds" to if(id in moderators) moderators.filterNot{it==id} else (moderators+id).distinct()))
                            }) { Text(if(id in moderators) "Remove Mod" else "Make Mod") }
                        }
                    }
                }
                if(canManage) {
                    OutlinedTextField(addId,{addId=it.trim().take(128)},label={Text("New member user ID")},modifier=Modifier.fillMaxWidth())
                    Button(onClick={
                        val id=addId.trim()
                        if(id.isBlank() || id in members) error="Enter a new user ID."
                        else if(members.size>=50) error="Group limit is 50 members."
                        else { save(mapOf("participantIds" to (members+id).distinct())); addId="" }
                    },enabled=!busy && addId.isNotBlank()) { Text("Add member") }
                }
                if(isAdmin) {
                    TextButton(onClick={
                        val chars="0123456789abcdef"
                        val code=buildString { repeat(24) { append(chars[SecureRandom().nextInt(chars.length)]) } }
                        invite=code; save(mapOf("inviteCode" to code,"inviteEnabled" to true))
                    }) { Text("Create / refresh invite link") }
                    TextButton(onClick={
                        val link="socialbari://group/"+conversationId+"?code="+invite
                        val send=Intent(Intent.ACTION_SEND).apply { type="text/plain"; putExtra(Intent.EXTRA_TEXT,link) }
                        context.startActivity(Intent.createChooser(send,"Share group invite"))
                    },enabled=invite.isNotBlank() && inviteEnabled) { Text("Share invite link") }
                    TextButton(onClick={save(mapOf("inviteEnabled" to !inviteEnabled))}) { Text(if(inviteEnabled) "Disable invite" else "Enable invite") }
                    TextButton(onClick={confirmDelete=true}) { Text("Delete group",color=MaterialTheme.colorScheme.error) }
                }
                TextButton(onClick={
                    if(members.size<=2) error="A group must retain at least two members."
                    else {
                        val left=members.filterNot{it==currentUserId}
                        val nextAdmins=admins.filterNot{it==currentUserId}.ifEmpty { listOf(left.first()) }
                        save(mapOf("participantIds" to left,"adminIds" to nextAdmins,"moderatorIds" to moderators.filter{it in left}))
                        onDismiss()
                    }
                }) { Text("Leave group") }
                error?.let { Text(it,color=MaterialTheme.colorScheme.error) }
            }
        },confirmButton={TextButton(onClick=onDismiss){Text("Close")}})
    if(confirmDelete) AlertDialog(onDismissRequest={confirmDelete=false},title={Text("Delete group?")},
        text={Text("This permanently deletes the group conversation.")},
        confirmButton={TextButton(onClick={
            confirmDelete=false
            doc.delete().addOnSuccessListener{onDismiss()}.addOnFailureListener{error=it.localizedMessage}
        }){Text("Delete",color=MaterialTheme.colorScheme.error)}},
        dismissButton={TextButton(onClick={confirmDelete=false}){Text("Cancel")}})
}
''',encoding="utf-8")
manifest=root/"app/src/main/AndroidManifest.xml"
if not manifest.exists(): raise SystemExit("AndroidManifest.xml missing")
manifest_text=manifest.read_text(encoding="utf-8")
if 'android:scheme="socialbari"' not in manifest_text:
    activity=re.search(r'(<activity\b(?=[^>]*android:name="[^"]*MainActivity")[^>]*>)(.*?)(</activity>)',manifest_text,re.S)
    if not activity: raise SystemExit("MainActivity manifest entry missing; cannot register group invite links")
    intent='''\n            <intent-filter>\n                <action android:name="android.intent.action.VIEW" />\n                <category android:name="android.intent.category.DEFAULT" />\n                <category android:name="android.intent.category.BROWSABLE" />\n                <data android:scheme="socialbari" android:host="group" />\n            </intent-filter>\n'''
    manifest_text=manifest_text[:activity.end(2)]+intent+manifest_text[activity.end(2):]
    manifest.write_text(manifest_text,encoding="utf-8")

dialog.write_text(dialog.read_text(encoding="utf-8") + r'''
@Composable
private fun GroupMemberProfileButton(userId:String) {
    val db=remember { FirebaseFirestore.getInstance() }
    var name by remember(userId) { mutableStateOf("Loading profile…") }
    var photo by remember(userId) { mutableStateOf("") }
    var show by remember { mutableStateOf(false) }
    LaunchedEffect(userId) {
        db.collection("users").document(userId).get()
            .addOnSuccessListener { snap ->
                name=snap.getString("fullName") ?: snap.getString("name") ?: userId
                photo=snap.getString("photoUrl") ?: snap.getString("profilePhotoUrl").orEmpty()
            }
            .addOnFailureListener { name=userId }
    }
    TextButton(onClick={show=true}) { Text(name,style=MaterialTheme.typography.bodySmall) }
    if(show) AlertDialog(onDismissRequest={show=false},title={Text(name)},
        text={Text("User ID: "+userId+(if(photo.isNotBlank()) "\nProfile photo: "+photo else ""))},
        confirmButton={TextButton(onClick={show=false}){Text("Close")}})
}
''',encoding="utf-8")
if 'Text("Manage group")' not in screen.read_text() or "GroupManagementDialog(" not in screen.read_text():
    raise SystemExit("Group management UI integration verification failed")
print("PASS: group management dialog and inbox entry point integrated.")
