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
    var paymentRequests by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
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
                val activeRole = if (owner) "OWNER" else {
                    val grant = db.collection("admins").document(uid).get().await()
                    if (grant.getBoolean("active") == true) grant.getString("role") ?: "NONE" else "NONE"
                }
                role = activeRole
                check(activeRole != "NONE") { "Admin permission is not assigned to this account." }
                paymentRequests = if (activeRole == "OWNER" || activeRole == "ADMIN") {
                    db.collection("subscription_payment_requests").whereEqualTo("status", "PENDING")
                        .limit(100).get().await().documents.map { d ->
                            d.data.orEmpty().toMutableMap().apply { put("id", d.id) }
                        }
                } else emptyList()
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

    fun reviewPayment(payment: Map<String, Any?>, approve: Boolean) {
        val requestId = payment["id"]?.toString().orEmpty()
        val target = payment["userId"]?.toString().orEmpty()
        if (requestId.isBlank() || target.isBlank()) {
            problem = "Payment request is missing its ID or user ID."
            return
        }
        scope.launch {
            busy = true
            problem = null
            try {
                check(role == "OWNER" || role == "ADMIN") { "Only Owner/Admin can review payments." }
                check(target != OWNER_UID) { "Owner accounts do not need a subscriber payment." }
                db.runTransaction { transaction ->
                    val requestRef = db.collection("subscription_payment_requests").document(requestId)
                    val current = transaction.get(requestRef)
                    check(current.exists() && current.getString("status") == "PENDING") {
                        "This payment request has already been reviewed."
                    }
                    val now = FieldValue.serverTimestamp()
                    val updates = mutableMapOf<String, Any>(
                        "status" to if (approve) "APPROVED" else "REJECTED",
                        "reviewedBy" to uid, "reviewedAt" to now, "updatedAt" to now
                    )
                    if (!approve) updates["adminNote"] = "Payment could not be verified."
                    transaction.update(requestRef, updates)
                    if (approve) {
                        val expiresAt = com.google.firebase.Timestamp(
                            java.util.Date(System.currentTimeMillis() + 30L * 24L * 60L * 60L * 1000L)
                        )
                        transaction.set(db.collection("subscriptions").document(target),
                            mapOf("userId" to target, "active" to true, "plan" to "SUBSCRIPTION_30_DAY",
                                "expiresAt" to expiresAt, "grantedBy" to uid,
                                "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                        transaction.set(db.collection("verified_badges").document(target),
                            mapOf("userId" to target, "badgeType" to "SUBSCRIBER", "active" to true,
                                "expiresAt" to expiresAt, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                    }
                    transaction.set(db.collection("admin_audit_logs").document(),
                        audit(if (approve) "SUBSCRIPTION_PAYMENT_APPROVED" else "SUBSCRIPTION_PAYMENT_REJECTED", target, requestId))
                    true
                }.await()
                notice = if (approve) "Payment approved; 30-day subscription and badge activated." else "Payment rejected."
                refresh()
            } catch (t: Throwable) {
                problem = t.message ?: "Unable to review payment."
            } finally {
                busy = false
            }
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
                    listOf("Overview", "Users", "Reports", "Staff", "Payment Review", "Subscriptions", "Audit").forEachIndexed { i, title ->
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
                                                db.collection("reports").document(id).update(mapOf("status" to "REVIEWED", "updatedAt" to FieldValue.serverTimestamp())).await()
                                                notice = "Report reviewed"; refresh()
                                            } catch (t: Throwable) { problem = t.message ?: "Update failed" }
                                        } }) { Text("Reviewed") }
                                        OutlinedButton(onClick = { scope.launch {
                                            try {
                                                db.collection("reports").document(id).update(mapOf("status" to "DISMISSED", "updatedAt" to FieldValue.serverTimestamp())).await()
                                                notice = "Report dismissed"; refresh()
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
                                val target = targetUid
                                check(target != OWNER_UID) { "Owner role cannot be changed." }
                                val stamp = FieldValue.serverTimestamp()
                                val batch = db.batch()
                                batch.set(db.collection("admins").document(target), mapOf("userId" to target, "role" to staffRole, "active" to true, "createdBy" to uid, "createdAt" to stamp, "updatedAt" to stamp), SetOptions.merge())
                                batch.set(db.collection("verified_badges").document(target), mapOf("userId" to target, "badgeType" to staffRole, "role" to staffRole, "active" to true, "updatedAt" to stamp), SetOptions.merge())
                                batch.set(db.collection("admin_audit_logs").document(), audit("STAFF_ROLE_ASSIGNED", target, staffRole))
                                batch.commit().await()
                                targetUid = ""; notice = "$staffRole assigned"; refresh()
                            } catch (t: Throwable) { problem = t.message ?: "Assign failed" }
                            finally { busy = false }
                        } }) { Text("Assign role") }
                        OutlinedButton(enabled = targetUid.isNotBlank() && !busy, onClick = { scope.launch {
                            busy = true
                            try {
                                val target = targetUid
                                check(target != OWNER_UID) { "Owner role cannot be removed." }
                                val batch = db.batch()
                                batch.delete(db.collection("admins").document(target))
                                batch.delete(db.collection("verified_badges").document(target))
                                batch.set(db.collection("admin_audit_logs").document(), audit("STAFF_ROLE_REMOVED", target))
                                batch.commit().await()
                                targetUid = ""; notice = "Staff role removed"; refresh()
                            } catch (t: Throwable) { problem = t.message ?: "Remove failed" }
                            finally { busy = false }
                        } }) { Text("Remove role") }
                        staff.forEach { Text("${it["role"] ?: "STAFF"} • ${it["uid"]}") }
                    } else Text("Only the Owner can manage staff.")
                    4 -> if (owner || role == "ADMIN") {
                        Text("Subscription Payment Review", style = MaterialTheme.typography.titleMedium)
                        Text("Only PENDING requests are shown. Approval activates a 30-day subscription and subscriber badge; rejection does not grant access.", style = MaterialTheme.typography.bodySmall)
                        if (paymentRequests.isEmpty()) {
                            Text("No pending bKash/Nagad payment requests.", style = MaterialTheme.typography.bodySmall)
                        } else {
                            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                items(paymentRequests, key = { it["id"].toString() }) { payment ->
                                    val requestId = payment["id"]?.toString().orEmpty()
                                    val method = payment["paymentMethod"]?.toString()?.uppercase() ?: "UNKNOWN"
                                    val submitted = payment["createdAt"] as? com.google.firebase.Timestamp
                                    Card(Modifier.fillMaxWidth()) {
                                        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                            Text(if (method == "BKASH") "bKash payment" else if (method == "NAGAD") "Nagad payment" else "$method payment", style = MaterialTheme.typography.titleSmall)
                                            Text("User UID: ${payment["userId"] ?: "Unknown"}", style = MaterialTheme.typography.bodySmall)
                                            Text("Amount: ৳${payment["amount"] ?: "—"}")
                                            Text("Sender: ${payment["senderNumber"] ?: "—"}")
                                            Text("Transaction ID: ${payment["transactionId"] ?: "—"}")
                                            Text("Submitted: ${submitted?.toDate()?.toString() ?: "Time unavailable"}", style = MaterialTheme.typography.bodySmall)
                                            Text("Status: PENDING", color = MaterialTheme.colorScheme.tertiary)
                                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                                Button(enabled = !busy && requestId.isNotBlank(), onClick = { reviewPayment(payment, true) }) { Text("Approve") }
                                                OutlinedButton(enabled = !busy && requestId.isNotBlank(), onClick = { reviewPayment(payment, false) }) { Text("Reject") }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    } else Text("Only the Owner or an active Admin can review subscription payments.")
                    5 -> if (owner) {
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
                                val target = targetUid
                                check(target != OWNER_UID) { "Staff accounts do not need a subscription." }
                                val profile = db.collection("users").document(target).get().await()
                                check(profile.exists()) { "User profile not found. Check the UID." }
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
                                val target = targetUid
                                val batch = db.batch()
                                batch.set(db.collection("subscriptions").document(target), mapOf("userId" to target, "active" to false, "revokedBy" to uid, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                batch.set(db.collection("verified_badges").document(target), mapOf("userId" to target, "badgeType" to "SUBSCRIBER", "active" to false, "updatedAt" to FieldValue.serverTimestamp()), SetOptions.merge())
                                batch.set(db.collection("admin_audit_logs").document(), audit("SUBSCRIPTION_REVOKED", target))
                                batch.commit().await()
                                notice = "Subscription revoked"; targetUid = ""
                            } catch (t: Throwable) { problem = t.message ?: "Subscription revoke failed" }
                            finally { busy = false }
                        } }) { Text("Revoke subscription") }
                    } else Text("Only the Owner can manage subscriptions.")
                    6 -> if (owner) LazyColumn {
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
