package com.example.ui.subscription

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
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SubscriptionScreen(onBack: () -> Unit) {
    val uid = FirebaseAuth.getInstance().currentUser?.uid.orEmpty()
    val db = remember { FirebaseFirestore.getInstance() }
    val scope = rememberCoroutineScope()
    var method by remember { mutableStateOf("bKash") }
    var senderPhone by remember { mutableStateOf("") }
    var transactionId by remember { mutableStateOf("") }
    var price by remember { mutableIntStateOf(100) }
    var days by remember { mutableIntStateOf(30) }
    var bkash by remember { mutableStateOf("") }
    var nagad by remember { mutableStateOf("") }
    var requests by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf<String?>(null) }

    fun refresh() {
        scope.launch {
            try {
                val config = db.collection("monetization_settings").document("public").get().await()
                price = (config.getLong("subscriptionPrice") ?: 100L).toInt()
                days = (config.getLong("durationDays") ?: 30L).toInt()
                bkash = config.getString("bkashNumber").orEmpty()
                nagad = config.getString("nagadNumber").orEmpty()
                requests = db.collection("payment_requests").whereEqualTo("userId", uid)
                    .limit(20).get().await().documents.map { it.data.orEmpty() + ("id" to it.id) }
            } catch (t: Throwable) { error = t.message ?: "Could not load subscription details." }
        }
    }
    LaunchedEffect(uid) { refresh() }

    Scaffold(topBar = {
        TopAppBar(title = { Text("Subscribe") }, navigationIcon = {
            TextButton(onClick = onBack) { Text("Back") }
        })
    }) { pad ->
        LazyColumn(
            Modifier.fillMaxSize().padding(pad).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("Verified Subscription", style = MaterialTheme.typography.titleLarge)
                        Text("৳$price • $days days", style = MaterialTheme.typography.headlineMedium)
                        Text("Payment is reviewed by the Social Bari admin. Your blue badge activates only after approval.")
                    }
                }
            }
            item { Text("1. Send payment using your selected method", style = MaterialTheme.typography.titleMedium) }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(selected = method == "bKash", onClick = { method = "bKash" }, label = { Text("bKash") })
                    FilterChip(selected = method == "Nagad", onClick = { method = "Nagad" }, label = { Text("Nagad") })
                }
                val receiver = if (method == "bKash") bkash else nagad
                Text("Send ৳$price to: " + if (receiver.isBlank()) "Admin has not configured this number yet." else receiver)
            }
            item { Text("2. Submit transaction details", style = MaterialTheme.typography.titleMedium) }
            item {
                OutlinedTextField(senderPhone, { senderPhone = it }, Modifier.fillMaxWidth(), label = { Text("Your payment phone number") }, singleLine = true)
            }
            item {
                OutlinedTextField(transactionId, { transactionId = it.trim() }, Modifier.fillMaxWidth(), label = { Text("Transaction ID") }, singleLine = true)
            }
            item {
                Button(
                    enabled = !busy && uid.isNotBlank() && senderPhone.length >= 10 && transactionId.length >= 5 &&
                        (if (method == "bKash") bkash.isNotBlank() else nagad.isNotBlank()),
                    onClick = {
                        scope.launch {
                            busy = true; error = null; message = null
                            try {
                                val ref = db.collection("payment_requests").document()
                                ref.set(mapOf(
                                    "userId" to uid, "method" to method, "senderPhone" to senderPhone.trim(),
                                    "transactionId" to transactionId.trim(), "amount" to price,
                                    "durationDays" to days, "status" to "PENDING",
                                    "createdAt" to FieldValue.serverTimestamp()
                                )).await()
                                senderPhone = ""; transactionId = ""
                                message = "Payment submitted. Waiting for admin approval."
                                refresh()
                            } catch (t: Throwable) { error = t.message ?: "Submission failed." }
                            finally { busy = false }
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text(if (busy) "Submitting…" else "Submit payment") }
            }
            message?.let { item { Text(it, color = MaterialTheme.colorScheme.primary) } }
            error?.let { item { Text(it, color = MaterialTheme.colorScheme.error) } }
            item { Text("Your payment requests", style = MaterialTheme.typography.titleMedium) }
            items(requests, key = { it["id"].toString() }) { request ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp)) {
                        Text("${request["method"] ?: "Payment"} • ৳${request["amount"] ?: price}")
                        Text("Transaction: ${request["transactionId"] ?: "—"}")
                        Text("Status: ${request["status"] ?: "PENDING"}")
                    }
                }
            }
        }
    }
}
