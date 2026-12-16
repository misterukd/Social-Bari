package com.example.ui.admin

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.SetOptions
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import java.util.Date

private const val REVENUE_OWNER_UID = "gQ2eobETkpPdnNtP0UU18XBMag43"

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AdminRevenueScreen(onBack: () -> Unit) {
    val uid = FirebaseAuth.getInstance().currentUser?.uid.orEmpty()
    val db = remember { FirebaseFirestore.getInstance() }
    val scope = rememberCoroutineScope()
    var tab by remember { mutableIntStateOf(0) }
    var allowed by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var notice by remember { mutableStateOf<String?>(null) }
    var requests by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var price by remember { mutableStateOf("100") }
    var days by remember { mutableStateOf("30") }
    var bkash by remember { mutableStateOf("") }
    var nagad by remember { mutableStateOf("") }

    fun refresh() {
        scope.launch {
            loading = true; error = null
            try {
                allowed = uid == REVENUE_OWNER_UID
                if (!allowed) {
                    val grant = db.collection("admins").document(uid).get().await()
                    allowed = grant.getBoolean("active") == true && grant.getString("role") == "ADMIN"
                }
                check(allowed) { "Only the Owner or an active Admin can access this dashboard." }
                val settings = db.collection("monetization_settings").document("public").get().await()
                price = (settings.getLong("subscriptionPrice") ?: 100L).toString()
                days = (settings.getLong("durationDays") ?: 30L).toString()
                bkash = settings.getString("bkashNumber").orEmpty()
                nagad = settings.getString("nagadNumber").orEmpty()
                requests = db.collection("payment_requests").whereEqualTo("status", "PENDING")
                    .limit(100).get().await().documents.map { it.data.orEmpty() + ("id" to it.id) }
            } catch (t: Throwable) { error = t.message ?: "Unable to load dashboard." }
            finally { loading = false }
        }
    }
    LaunchedEffect(uid) { refresh() }

    Scaffold(topBar = {
        TopAppBar(title = { Text("Admin Dashboard") }, navigationIcon = {
            TextButton(onClick = onBack) { Text("Back") }
        }, actions = { TextButton(onClick = { refresh() }) { Text("Refresh") } })
    }) { pad ->
        Column(Modifier.fillMaxSize().padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            if (loading) LinearProgressIndicator(Modifier.fillMaxWidth())
            error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            notice?.let { Text(it, color = MaterialTheme.colorScheme.primary) }
            if (allowed) {
                TabRow(selectedTabIndex = tab) {
                    Tab(tab == 0, { tab = 0 }, text = { Text("Subscription") })
                    Tab(tab == 1, { tab = 1 }, text = { Text("Monetization") })
                }
                if (tab == 0) {
                    Text("Pending payment requests: ${requests.size}", style = MaterialTheme.typography.titleMedium)
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(requests, key = { it["id"].toString() }) { item ->
                            val id = item["id"].toString()
                            val userId = item["userId"].toString()
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                    Text("৳${item["amount"] ?: price} • ${item["method"] ?: "Payment"}", style = MaterialTheme.typography.titleMedium)
                                    Text("User: $userId")
                                    Text("Sender: ${item["senderPhone"] ?: "—"}")
                                    Text("Transaction ID: ${item["transactionId"] ?: "—"}")
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Button(enabled = !loading, onClick = {
                                            scope.launch {
                                                loading = true; error = null
                                                try {
                                                    check(userId.isNotBlank() && userId != REVENUE_OWNER_UID) { "Invalid subscriber account." }
                                                    val daysCount = (item["durationDays"] as? Number)?.toLong() ?: 30L
                                                    val expiry = com.google.firebase.Timestamp(Date(System.currentTimeMillis() + daysCount * 24L * 60L * 60L * 1000L))
                                                    val batch = db.batch()
                                                    batch.set(db.collection("subscriptions").document(userId), mapOf(
                                                        "userId" to userId, "active" to true, "plan" to "VERIFIED_30_DAY",
                                                        "expiresAt" to expiry, "grantedBy" to uid, "updatedAt" to FieldValue.serverTimestamp()
                                                    ), SetOptions.merge())
                                                    batch.set(db.collection("verified_badges").document(userId), mapOf(
                                                        "userId" to userId, "badgeType" to "SUBSCRIBER", "active" to true,
                                                        "expiresAt" to expiry, "updatedAt" to FieldValue.serverTimestamp()
                                                    ), SetOptions.merge())
                                                    batch.update(db.collection("payment_requests").document(id), mapOf(
                                                        "status" to "APPROVED", "reviewedBy" to uid, "reviewedAt" to FieldValue.serverTimestamp()
                                                    ))
                                                    batch.set(db.collection("admin_audit_logs").document(), mapOf(
                                                        "actorUid" to uid, "action" to "SUBSCRIPTION_PAYMENT_APPROVED",
                                                        "targetUid" to userId, "details" to id, "createdAt" to FieldValue.serverTimestamp()
                                                    ))
                                                    batch.commit().await()
                                                    notice = "Payment approved; blue badge activated for $userId."
                                                    refresh()
                                                } catch (t: Throwable) { error = t.message ?: "Approval failed." }
                                                finally { loading = false }
                                            }
                                        }) { Text("Approve") }
                                        OutlinedButton(enabled = !loading, onClick = {
                                            scope.launch {
                                                loading = true
                                                try {
                                                    db.collection("payment_requests").document(id).update(mapOf(
                                                        "status" to "REJECTED", "reviewedBy" to uid, "reviewedAt" to FieldValue.serverTimestamp()
                                                    )).await()
                                                    notice = "Payment request rejected."; refresh()
                                                } catch (t: Throwable) { error = t.message ?: "Rejection failed." }
                                                finally { loading = false }
                                            }
                                        }) { Text("Reject") }
                                    }
                                }
                            }
                        }
                    }
                } else {
                    Text("Subscription pricing and payment destinations", style = MaterialTheme.typography.titleMedium)
                    OutlinedTextField(price, { price = it.filter(Char::isDigit).take(6) }, Modifier.fillMaxWidth(), label = { Text("Subscription price (BDT)") })
                    OutlinedTextField(days, { days = it.filter(Char::isDigit).take(3) }, Modifier.fillMaxWidth(), label = { Text("Duration (days)") })
                    OutlinedTextField(bkash, { bkash = it.filter { c -> c.isDigit() || c == '+' }.take(16) }, Modifier.fillMaxWidth(), label = { Text("bKash merchant/personal number") })
                    OutlinedTextField(nagad, { nagad = it.filter { c -> c.isDigit() || c == '+' }.take(16) }, Modifier.fillMaxWidth(), label = { Text("Nagad merchant/personal number") })
                    Button(
                        enabled = !loading && (price.toLongOrNull() ?: 0L) in 1..100000 &&
                            (days.toLongOrNull() ?: 0L) in 1..365,
                        onClick = {
                            scope.launch {
                                loading = true
                                try {
                                    db.collection("monetization_settings").document("public").set(mapOf(
                                        "subscriptionPrice" to price.toLong(), "durationDays" to days.toLong(),
                                        "bkashNumber" to bkash, "nagadNumber" to nagad,
                                        "updatedBy" to uid, "updatedAt" to FieldValue.serverTimestamp()
                                    ), SetOptions.merge()).await()
                                    notice = "Monetization settings saved."
                                } catch (t: Throwable) { error = t.message ?: "Settings save failed." }
                                finally { loading = false }
                            }
                        }, modifier = Modifier.fillMaxWidth()
                    ) { Text("Save settings") }
                    Text("The app uses manual transaction-ID verification. No automatic payment gateway is connected.", style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}
