from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
model = java / "data/model/SocialBariModels.kt"
activity = java / "MainActivity.kt"
messenger = java / "ui/messenger/MessengerScreens.kt"

# Presence is separate from the user's privacy preference.
m = model.read_text()
if "val isOnline: Boolean = false" not in m:
    anchor = "    val onlineVisible: Boolean = true,\n"
    if anchor not in m:
        raise SystemExit("UserProfile onlineVisible anchor missing")
    m = m.replace(anchor, anchor + "    val isOnline: Boolean = false,\n    val lastSeenAt: Timestamp? = null,\n", 1)
model.write_text(m)

# Heartbeat while the app is foregrounded; stale sessions expire in the UI.
a = activity.read_text()
if "private fun updateMyPresence(isOnline: Boolean)" not in a:
    for item in ["import android.os.Handler", "import android.os.Looper"]:
        if item not in a:
            pos = a.find("\n") + 1
            a = a[:pos] + item + "\n" + a[pos:]
    anchor = "class MainActivity : ComponentActivity() {\n    override fun onCreate(savedInstanceState: Bundle?) {"
    replacement = """class MainActivity : ComponentActivity() {
    private val presenceHandler = Handler(Looper.getMainLooper())
    private val presenceHeartbeat = object : Runnable {
        override fun run() {
            updateMyPresence(true)
            presenceHandler.postDelayed(this, 45_000L)
        }
    }

    private fun updateMyPresence(isOnline: Boolean) {
        val uid = FirebaseAuth.getInstance().currentUser?.uid ?: return
        FirebaseFirestore.getInstance(getString(R.string.firestore_database_id))
            .collection("users").document(uid).update(
                mapOf(
                    "isOnline" to isOnline,
                    "lastSeenAt" to com.google.firebase.firestore.FieldValue.serverTimestamp(),
                    "updatedAt" to com.google.firebase.firestore.FieldValue.serverTimestamp()
                )
            ).addOnFailureListener {
                android.util.Log.w("SocialBariPresence", "Presence update failed", it)
            }
    }

    override fun onStart() {
        super.onStart()
        presenceHandler.removeCallbacks(presenceHeartbeat)
        updateMyPresence(true)
        presenceHandler.postDelayed(presenceHeartbeat, 45_000L)
    }

    override fun onStop() {
        presenceHandler.removeCallbacks(presenceHeartbeat)
        updateMyPresence(false)
        super.onStop()
    }

    override fun onCreate(savedInstanceState: Bundle?) {"""
    if anchor not in a:
        raise SystemExit("MainActivity lifecycle anchor missing")
    a = a.replace(anchor, replacement, 1)
    activity.write_text(a)

s = messenger.read_text()
if "import android.text.format.DateUtils" not in s:
    s = s.replace("package com.example.ui.messenger\n", "package com.example.ui.messenger\n\nimport android.text.format.DateUtils\n", 1)

helper = """private fun isMessengerUserOnline(profile: UserProfile?): Boolean {
    if (profile == null || !profile.onlineVisible || !profile.isOnline) return false
    val lastSeen = profile.lastSeenAt?.toDate()?.time ?: return false
    return System.currentTimeMillis() - lastSeen <= 90_000L
}

private fun messengerPresenceLabel(profile: UserProfile?): String? {
    if (profile == null || !profile.onlineVisible) return null
    if (isMessengerUserOnline(profile)) return "Active now"
    val lastSeen = profile.lastSeenAt ?: return "Offline"
    val relative = DateUtils.getRelativeTimeSpanString(
        lastSeen.toDate().time,
        System.currentTimeMillis(),
        DateUtils.MINUTE_IN_MILLIS
    ).toString()
    return "Last seen $relative"
}

"""
if "private fun isMessengerUserOnline(" not in s:
    anchor = "@Composable\nfun MessengerInboxScreen("
    if anchor not in s:
        raise SystemExit("MessengerInboxScreen anchor missing")
    s = s.replace(anchor, helper + anchor, 1)

s = s.replace(
    "knownUsers.filter { it.userId != currentProfile.userId && it.onlineVisible }",
    "knownUsers.filter { it.userId != currentProfile.userId && isMessengerUserOnline(it) }"
)
s = s.replace(
    'val isOnline = conv.type == "DIRECT" && (peer?.onlineVisible == true)',
    'val isOnline = conv.type == "DIRECT" && isMessengerUserOnline(peer)'
)

# Keep the open chat's peer presence live even when the initial friend list is stale.
chat_anchor = """    val peer = peerId?.let { usersById[it] }
    val threadTitle = when {"""
chat_replacement = """    val peer = peerId?.let { usersById[it] }
    var livePeerPresence by remember(peerId) {
        mutableStateOf<Pair<Boolean, com.google.firebase.Timestamp?>?>(null)
    }
    DisposableEffect(peerId) {
        val registration = peerId?.let { id ->
            FirebaseFirestore.getInstance(context.getString(R.string.firestore_database_id))
                .collection("users").document(id).addSnapshotListener { snapshot, error ->
                    if (error == null && snapshot != null) {
                        livePeerPresence = (snapshot.getBoolean("isOnline") ?: false) to
                            snapshot.getTimestamp("lastSeenAt")
                    }
                }
        }
        onDispose { registration?.remove() }
    }
    val presencePeer = peer?.let { profile ->
        livePeerPresence?.let { live ->
            profile.copy(isOnline = live.first, lastSeenAt = live.second)
        } ?: profile
    }
    val threadTitle = when {"""
if chat_anchor not in s:
    raise SystemExit("ChatThread peer anchor missing")
s = s.replace(chat_anchor, chat_replacement, 1)
# Restrict the following substitutions to the ChatThread portion.
thread_index = s.index("fun ChatThreadScreen(")
head, tail = s[:thread_index], s[thread_index:]
tail = tail.replace("isMessengerUserOnline(peer)", "isMessengerUserOnline(presencePeer)")
tail = tail.replace("messengerPresenceLabel(peer)", "messengerPresenceLabel(presencePeer)")
s = head + tail
s = s.replace(
    "if (peer.onlineVisible) Box(Modifier.align(Alignment.BottomEnd)",
    "if (isMessengerUserOnline(peer)) Box(Modifier.align(Alignment.BottomEnd)"
)
s = s.replace(
    'conv?.type == "DIRECT" && peer?.onlineVisible == true -> "Active now"',
    'conv?.type == "DIRECT" -> messengerPresenceLabel(peer) ?: " "'
)
s = s.replace(
    '''                    if (peer.onlineVisible) {
                        Text("Active now", color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.labelMedium)
                    }''',
    '''                    if (messengerPresenceLabel(peer) != null) {
                        Text(messengerPresenceLabel(peer) ?: "", color = if (isMessengerUserOnline(peer)) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelMedium)
                    }'''
)

s = s.replace("if (peer.onlineVisible) {", "if (messengerPresenceLabel(peer) != null) {")
s = s.replace(
    'Text("Active now", color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.labelMedium)',
    'Text(messengerPresenceLabel(peer) ?: "", color = if (isMessengerUserOnline(peer)) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)'
)

s = s.replace("peer?.onlineVisible == true", "isMessengerUserOnline(peer)")
s = s.replace("peer.onlineVisible", "isMessengerUserOnline(peer)")

if "private fun isMessengerUserOnline(" not in s or "Last seen $relative" not in s:
    raise SystemExit("Presence helper verification failed")
if "peer?.onlineVisible == true" in s or "peer.onlineVisible) Box" in s or "if (peer.onlineVisible)" in s:
    raise SystemExit("Old privacy-flag-as-online logic remains")
messenger.write_text(s)
print("Verified foreground presence heartbeat, offline expiry, and relative last-seen labels.")
