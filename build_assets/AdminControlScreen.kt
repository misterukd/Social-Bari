package com.example.ui.admin

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.SetOptions
import com.example.ui.components.VerifiedBadge
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await

private const val OWNER_UID = "gQ2eobETkpPdnNtP0UU18XBMag43"

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AdminControlScreen(onBack: () -> Unit) {
    val auth = remember { FirebaseAuth.getInstance() }
    val db = remember { FirebaseFirestore.getInstance() }
    val scope = rememberCoroutineScope()
    val uid = auth.currentUser?.uid.orEmpty()
    val owner = uid == OWNER_UID
    var role by remember { mutableStateOf("CHECKING") }
    var tab by remember { mutableIntStateOf(0) }
    var busy by remember { mutableStateOf(false) }
    var problem by remember { mutableStateOf<String?>(null) }
    var notice by remember { mutableStateOf<String?>(null) }
    var users by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var reports by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var staff by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var subscriptions by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var logs by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var targetUid by remember { mutableStateOf("") }
    var staffRole by remember { mutableStateOf("MODERATOR") }
    var selectedUser by remember { mutableStateOf<Map<String, Any?>?>(null) }

    fun audit(action: String, target: String, detail: String = "") = mapOf(
        "actorUid" to uid, "action" to action, "targetUid" to target,
        "details" to detail.take(300), "createdAt" to FieldValue.serverTimestamp()
    )

    fun refresh() {
        scope.launch {
            busy = true
            problem = null
            try {
                check(uid.isNotBlank()) { "Please sign in first." }
                role = if (owner) "OWNER" else {
                    val grant = db.collection("admins").document(uid).get().await()
                    val grantedRole = grant.getString("role")
                    if (grant.getBoolean("active") == true && grantedRole in listOf("ADMIN", "MODERATOR")) grantedRole!! else "NONE"
                }
                check(role != "NONE") { "Admin permission is not assigned to this account." }
                users = db.collection("users").limit(100).get().await().documents.map { d ->
                    d.data.orEmpty().toMutableMap().apply { put("uid", d.id) }
                }
                reports = db.collection("reports").whereEqualTo("status", "PENDING").limit(100).get().await().documents.map { d ->
                    d.data.orEmpty().toMutableMap().apply { put("id", d.id) }
                }
                if (owner) {
                    staff = db.collection("admins").limit(100).get().await().documents.map { d ->
                        d.data.orEmpty().toMutableMap().apply { put("uid", d.id) }
                    }
                    logs = db.collection("admin_audit_logs").limit(50).get().await().documents.map { d ->
                        d.data.orEmpty().toMutableMap().apply { put("id", d.id) }
                    }
                    subscriptions = db.collection("subscriptions").limit(100).get().await().documents.map { d ->
                        d.data.orEmpty().toMutableMap().apply { put("uid", d.id) }
                    }

                    // Reconcile private subscription entitlements with the minimal public
                    // badge metadata read by profile, feed, comments and Messenger.
                    // This repairs older/purchase-created subscription records that predate
                    // verified_badges without exposing private billing fields to other users.
                    val badgeBatch = db.batch()
                    var badgeWrites = 0
                    val now = System.currentTimeMillis()
                    for (sub in subscriptions) {
                        val target = sub["uid"]?.toString().orEmpty()
                        if (target.isBlank() || target == OWNER_UID || !target.matches(Regex("^[a-zA-Z0-9_-]{1,128}$"))) continue
                        val existingBadge = db.collection("verified_badges").document(target).get().await()
                        val existingType = existingBadge.getString("badgeType")
                        // Never replace an Owner-managed staff badge with a subscriber badge.
                        if (existingType == "ADMIN" || existingType == "MODERATOR") continue
                        val active = sub["active"] == true
                        val expires = sub["expiresAt"] as? com.google.firebase.Timestamp
                        val entitled = active && expires != null && expires.toDate().time > now
                        if (entitled) {
                            badgeBatch.set(
                                db.collection("verified_badges").document(target),
                                mapOf(
                                    "userId" to target,
                                    "badgeType" to "SUBSCRIBER",
                                    "active" to true,
                                    "expiresAt" to expires!!,
                                    "updatedAt" to FieldValue.serverTimestamp()
                                ),
                                SetOptions.merge()
                            )
                            badgeWrites++
                        } else if (existingType == "SUBSCRIBER" && existingBadge.getBoolean("active") == true) {
                            badgeBatch.set(
                                db.collection("verified_badges").document(target),
                                mapOf("active" to false, "updatedAt" to FieldValue.serverTimestamp()),
                                SetOptions.merge()
                            )
                            badgeWrites++
                        }
                    }
                    if (badgeWrites > 0) badgeBatch.commit().await()
                }
            } catch (t: Throwable) { problem = t.message ?: "Unable to load Admin Control." }
            finally { busy = false }
        }
    }

    LaunchedEffect(uid) { refresh() }

    Scaffold(topBar = {
        TopAppBar(
            title = { Text("Social-Bari Admin Control") },
            navigationIcon = { TextButton(onClick = onBack) { Text("Back") } },
            actions = { TextButton(onClick = { refresh() }) { Text("Refresh") } }
        )
    }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text("Firebase Spark • Cloud Functions not required", color = MaterialTheme.colorScheme.primary)
            Text("Access: $role")
            if (busy) CircularProgressIndicator()
            problem?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            notice?.let { Text(it, color = MaterialTheme.colorScheme.primary) }
            if (role != "NONE" && role != "CHECKING") {
                ScrollableTabRow(selectedTabIndex = tab, edgePadding = 0.dp) {
                    listOf("Overview", "Users", "Reports", "Staff", "Subscriptions", "Audit").forEachIndexed { i, title ->
                        Tab(selected = tab == i, onClick = { tab = i }, text = { Text(title, maxLines = 1) })
                    }
                }
                when (tab) {
                    0 -> {
                        SparkStat("Profiles loaded (max 100)", users.size.toString())
                        SparkStat("Pending reports loaded", reports.size.toString())
                        SparkStat("Staff records", if (owner) staff.size.toString() else "Owner only")
                        Text("Profile records only; this is not a Firebase Authentication directory.", style = MaterialTheme.typography.bodySmall)
                        Text("Messenger private messages are not displayed.", style = MaterialTheme.typography.bodySmall)
                    }
                    1 -> LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(users, key = { it["uid"].toString() }) { user ->
                            val id = user["uid"].toString()
                            val suspended = user["accountStatus"] == "SUSPENDED"
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.fillMaxWidth().padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                        Text(user["fullName"]?.toString() ?: "Social-Bari user")
                                        VerifiedBadge(userId = id, db = db)
                                    }
                                    Text("@${user["username"] ?: "unknown"} • $id", style = MaterialTheme.typography.bodySmall)
                                    Text("Profile: ${if (suspended) "SUSPENDED" else "ACTIVE"}")
                                    if (owner && id != OWNER_UID) OutlinedButton(onClick = { selectedUser = user }) { Text(if (suspended) "Restore profile" else "Suspend profile") }
                                }
                            }
                        }
                    }
                    2 -> LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(reports, key = { it["id"].toString() }) { report ->
                            val id = report["id"].toString()
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text("${report["targetType"] ?: "Report"} • ${report["targetId"] ?: ""}")
                                    Text(report["reason"]?.toString() ?: "No reason")
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Button(onClick = { scope.launch {
                                            try {
                                                val batch = db.batch()
                                                batch.update(db.collection("reports").document(id), mapOf("status" to "REVIEWED", "updatedAt" to FieldValue.serverTimestamp()))
                                                batch.set(db.collection("admin_audit_logs").document(), audit("REPORT_REVIEWED", report["targetId"]?.toString().orEmpty(), "Report $id"))
                                                batch.commit().await()
                                                notice = "Report reviewed and logged"; refresh()
                                            } catch (t: Throwable) { problem = t.message ?: "Update failed" }
                                        } }) { Text("Reviewed") }
                                        OutlinedButton(onClick = { scope.launch {
                                            try {
                                                val batch = db.batch()
                                                batch.update(db.collection("reports").document(id), mapOf("status" to "DISMISSED", "updatedAt" to FieldValue.serverTimestamp()))
                                                batch.set(db.collection("admin_audit_logs").document(), audit("REPORT_DISMISSED", report["targetId"]?.toString().orEmpty(), "Report $id"))
                                                batch.commit().await()
                                                notice = "Report dismissed and logged"; refresh()
                                            } catch (t: Throwable) { problem = t.message ?: "Update failed" }
                                        } }) { Text("Dismiss") }
                                    }
                                }
                            }
                        }
                    }
                    3 -> if (owner) {
                        Text("Owner-only staff management")
                        OutlinedTextField(targetUid, { targetUid = it.trim() }, label = { Text("Staff Firebase UID") }, modifier = Modifier.fillMaxWidth())
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = { staffRole = "ADMIN" }) { Text(if (staffRole == "ADMIN") "✓ Admin" else "Admin") }
                            OutlinedButton(onClick = { staffRole = "MODERATOR" }) { Text(if (staffRole == "MODERATOR") "✓ Moderator" else "Moderator") }
                        }
                        Button(enabled = targetUid.isNotBlank() && !busy, onClick = { scope.launch {
                            busy = true
                            try {
                                val target = targetUid.trim()
                                check(target != OWNER_UID) { "Owner role cannot be changed." }
                                check(target.matches(Regex("^[a-zA-Z0-9_-]{1,128}$"))) { "Enter a valid Firebase UID." }
                                val profile = db.collection("users").document(target).get().await()
                                check(profile.exists()) { "User profile not found. Check the UID." }
                                val adminRef = db.collection("admins").document(target)
                                val previousGrant = adminRef.get().await()
                                val previousRole = previousGrant.getString("role")
                                val stamp = FieldValue.serverTimestamp()
                                val batch = db.batch()
                                batch.set(adminRef, mapOf("userId" to target, "role" to staffRole, "active" to true, "createdBy" to uid, "createdAt" to stamp, "updatedAt" to stamp), SetOptions.merge())
                                batch.set(db.collection("verified_badges").document(target), mapOf("userId" to target, "badgeType" to staffRole, "role" to staffRole, "active" to true, "updatedAt" to stamp), SetOptions.merge())
                                val action = if (previousGrant.getBoolean("active") == true && previousRole != staffRole) "STAFF_ROLE_CHANGED" else "STAFF_ROLE_ASSIGNED"
                                batch.set(db.collection("admin_audit_logs").document(), audit(action, target, "$previousRole -> $staffRole"))
                                batch.commit().await()
                                targetUid = ""; notice = "$staffRole assigned"; refresh()
                            } catch (t: Throwable) { problem = t.message ?: "Assign failed" }
                            finally { busy = false }
                        } }) { Text("Assign role") }
                        OutlinedButton(enabled = targetUid.isNotBlank() && !busy, onClick = { scope.launch {
                            busy = true
                            try {
                                val target = targetUid.trim()
                                check(target != OWNER_UID) { "Owner role cannot be removed." }
                                check(target.matches(Regex("^[a-zA-Z0-9_-]{1,128}$"))) { "Enter a valid Firebase UID." }
                                val adminRef = db.collection("admins").document(target)
                                val existingGrant = adminRef.get().await()
                                check(existingGrant.exists()) { "No staff role exists for this UID." }
                                val badgeRef = db.collection("verified_badges").document(target)
                                val existingBadge = badgeRef.get().await()
                                val batch = db.batch()
                                batch.delete(adminRef)
                                // Preserve a subscriber or other non-staff badge when staff access is revoked.
                                if (existingBadge.getString("badgeType") in listOf("ADMIN", "MODERATOR")) {
                                    batch.delete(badgeRef)
                                }
                                batch.set(db.collection("admin_audit_logs").document(), audit("STAFF_ROLE_REMOVED", target, existingGrant.getString("role").orEmpty()))
                                batch.commit().await()
                                targetUid = ""; notice = "Staff role removed"; refresh()
                            } catch (t: Throwable) { problem = t.message ?: "Remove failed" }
                            finally { busy = false }
                        } }) { Text("Remove role") }
                        staff.forEach { Text("${it["role"] ?: "STAFF"} • ${it["uid"]}") }
                    } else Text("Only the Owner can manage staff.")
                    4 -> if (owner) {
                        Text("Subscription control • Owner only", style = MaterialTheme.typography.titleMedium)
                        Text("Active and expired subscription records (up to 100). Manual 30-day activation grants the subscriber blue badge; this is not automatic Play Store billing.", style = MaterialTheme.typography.bodySmall)
                        if (subscriptions.isEmpty()) {
                            Text("No subscription records yet.", style = MaterialTheme.typography.bodySmall)
                        } else {
                            subscriptions.take(20).forEach { sub ->
                                val expiry = sub["expiresAt"] as? com.google.firebase.Timestamp
                                Card(Modifier.fillMaxWidth()) {
                                    Column(Modifier.fillMaxWidth().padding(10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                        Text(sub["uid"]?.toString() ?: "Unknown user", style = MaterialTheme.typography.bodyMedium)
                                        Text(sub["plan"]?.toString() ?: "SUBSCRIPTION", style = MaterialTheme.typography.labelMedium)
                                        Text("Expires: " + (expiry?.toDate()?.toString() ?: "Not set"), style = MaterialTheme.typography.bodySmall)
                                    }
                                }
                            }
                        }
                        OutlinedTextField(value = targetUid, onValueChange = { targetUid = it.trim() }, label = { Text("User Firebase UID") }, modifier = Modifier.fillMaxWidth())
                        Button(enabled = targetUid.isNotBlank() && !busy, onClick = { scope.launch {
                            busy = true
                            try {
                                val target = targetUid.trim()
                                check(target != OWNER_UID) { "Staff accounts do not need a subscription." }
                                check(target.matches(Regex("^[a-zA-Z0-9_-]{1,128}$"))) { "Enter a valid Firebase UID." }
                                val profile = db.collection("users").document(target).get().await()
                                check(profile.exists()) { "User profile not found. The account must finish profile setup first." }
                                val staffGrant = db.collection("admins").document(target).get().await()
                                check(!(staffGrant.getBoolean("active") == true && staffGrant.getString("role") in listOf("ADMIN", "MODERATOR"))) {
                                    "Staff accounts keep their staff badge and cannot receive a subscriber badge."
                                }
                                val expires = com.google.firebase.Timestamp(java.util.Date(System.currentTimeMillis() + 30L * 24L * 60L * 60L * 1000L))
                                val batch = db.batch()
                                batch.set(db.collection("subscriptions").document(target), mapOf("userId" to target, "active" to true, "plan" to "ADMIN_30_DAY", "expiresAt" to expires, "grantedBy" to uid, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                batch.set(db.collection("verified_badges").document(target), mapOf("userId" to target, "badgeType" to "SUBSCRIBER", "active" to true, "expiresAt" to expires, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                batch.set(db.collection("admin_audit_logs").document(), audit("SUBSCRIPTION_GRANTED_30_DAYS", target))
                                batch.commit().await()
                                notice = "30-day subscription activated"; targetUid = ""
                            } catch (t: Throwable) { problem = t.message ?: "Subscription activation failed" }
                            finally { busy = false }
                        } }) { Text("Activate 30 days") }
                        OutlinedButton(enabled = targetUid.isNotBlank() && !busy, onClick = { scope.launch {
                            busy = true
                            try {
                                val target = targetUid.trim()
                                check(target.matches(Regex("^[a-zA-Z0-9_-]{1,128}$"))) { "Enter a valid Firebase UID." }
                                val existingBadge = db.collection("verified_badges").document(target).get().await()
                                val batch = db.batch()
                                batch.set(db.collection("subscriptions").document(target), mapOf("userId" to target, "active" to false, "revokedBy" to uid, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                // Never overwrite or deactivate an ADMIN/MODERATOR badge when revoking a subscription.
                                if (existingBadge.getString("badgeType") == "SUBSCRIBER") {
                                    batch.set(db.collection("verified_badges").document(target), mapOf("userId" to target, "badgeType" to "SUBSCRIBER", "active" to false, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                }
                                batch.set(db.collection("admin_audit_logs").document(), audit("SUBSCRIPTION_REVOKED", target))
                                batch.commit().await()
                                notice = "Subscription revoked"; targetUid = ""
                            } catch (t: Throwable) { problem = t.message ?: "Subscription revoke failed" }
                            finally { busy = false }
                        } }) { Text("Revoke subscription") }
                    } else Text("Only the Owner can manage subscriptions.")
                    else -> if (owner) LazyColumn {
                        items(logs, key = { it["id"].toString() }) { item ->
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp)) {
                                    Text(item["action"]?.toString() ?: "Admin action")
                                    Text("Target: ${item["targetUid"] ?: "—"}", style = MaterialTheme.typography.bodySmall)
                                }
                            }
                        }
                    } else Text("Owner only.")
                }
            }
        }
    }

    selectedUser?.let { user ->
        val id = user["uid"].toString()
        val suspended = user["accountStatus"] == "SUSPENDED"
        AlertDialog(
            onDismissRequest = { selectedUser = null },
            title = { Text(if (suspended) "Restore profile?" else "Suspend profile?") },
            text = { Text("This updates Firestore profile status only; it does not disable Firebase Authentication sign-in.") },
            confirmButton = { TextButton(onClick = {
                selectedUser = null
                scope.launch {
                    try {
                        db.collection("users").document(id).update(mapOf("accountStatus" to if (suspended) "ACTIVE" else "SUSPENDED", "updatedAt" to FieldValue.serverTimestamp())).await()
                        db.collection("admin_audit_logs").document().set(audit(if (suspended) "PROFILE_RESTORED" else "PROFILE_SUSPENDED", id)).await()
                        notice = "Profile status updated"; refresh()
                    } catch (t: Throwable) { problem = t.message ?: "Status update failed" }
                }
            }) { Text("Confirm") } },
            dismissButton = { TextButton(onClick = { selectedUser = null }) { Text("Cancel") } }
        )
    }
}

@Composable
private fun SparkStat(label: String, value: String) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(label, style = MaterialTheme.typography.labelLarge)
            Text(value, style = MaterialTheme.typography.headlineMedium)
        }
    }
}
