package com.example.ui.admin

import androidx.compose.ui.Alignment
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.functions.FirebaseFunctions
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AdminControlScreen(onBack: () -> Unit) {
    val functions = remember { FirebaseFunctions.getInstance() }
    val scope = rememberCoroutineScope()
    var selectedTab by remember { mutableIntStateOf(0) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var notice by remember { mutableStateOf<String?>(null) }
    var overview by remember { mutableStateOf<Map<String, Any?>>(emptyMap()) }
    var users by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var staff by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var audit by remember { mutableStateOf<List<Map<String, Any?>>>(emptyList()) }
    var targetUid by remember { mutableStateOf("") }
    var selectedRole by remember { mutableStateOf("MODERATOR") }
    var confirmTarget by remember { mutableStateOf<Map<String, Any?>?>(null) }

    fun loadDashboard() {
        scope.launch {
            loading = true
            error = null
            try {
                val result = functions.getHttpsCallable("getAdminOverview").call().await().data as? Map<*, *>
                overview = result?.entries?.associate { it.key.toString() to it.value } ?: emptyMap()
                val page = functions.getHttpsCallable("listUsers")
                    .call(mapOf("pageSize" to 100)).await().data as? Map<*, *>
                val list = page?.get("users") as? List<*>
                users = list.orEmpty().mapNotNull { item ->
                    (item as? Map<*, *>)?.entries?.associate { it.key.toString() to it.value }
                }
                notice = "Dashboard refreshed"
            } catch (t: Throwable) {
                error = t.message ?: "Admin permission required or backend is not deployed."
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(Unit) { loadDashboard() }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Admin Control") },
                navigationIcon = { TextButton(onClick = onBack) { Text("Back") } },
                actions = { TextButton(onClick = { loadDashboard() }) { Text("Refresh") } }
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier.fillMaxSize().padding(padding).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            if (loading) CircularProgressIndicator()
            error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            notice?.let { Text(it, color = MaterialTheme.colorScheme.primary) }
            TabRow(selectedTabIndex = selectedTab) {
                listOf("Overview", "Users", "Staff", "Audit").forEachIndexed { index, title ->
                    Tab(selected = selectedTab == index, onClick = { selectedTab = index }, text = { Text(title) })
                }
            }
            when (selectedTab) {
                0 -> {
                    listOf("totalUsers", "reportCount", "listingCount", "staffCount").forEach { key ->
                        Card(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                Text(key.replaceFirstChar { it.uppercase() }, style = MaterialTheme.typography.labelLarge)
                                Text(overview[key]?.toString() ?: "—", style = MaterialTheme.typography.headlineMedium)
                            }
                        }
                    }
                    Text("Messenger private messages are not shown in Admin Control.", style = MaterialTheme.typography.bodySmall)
                    OutlinedButton(enabled = !loading, onClick = {
                        scope.launch {
                            loading = true
                            error = null
                            try {
                                functions.getHttpsCallable("bootstrapOwner").call().await()
                                notice = "Owner account activated. Refresh your sign-in token if needed."
                            } catch (t: Throwable) { error = t.message ?: "Owner activation failed" }
                            finally { loading = false }
                        }
                    }) { Text("Activate Owner Account") }
                }
                1 -> {
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(users, key = { it["uid"]?.toString().orEmpty() }) { user ->
                            val uid = user["uid"]?.toString().orEmpty()
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(user["displayName"]?.toString()?.takeIf { it.isNotBlank() } ?: "Unnamed user")
                                    Text(user["email"]?.toString() ?: uid, style = MaterialTheme.typography.bodySmall)
                                    Text(if (user["disabled"] == true) "Suspended" else "Active")
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                        OutlinedButton(onClick = { confirmTarget = user }) {
                                            Text(if (user["disabled"] == true) "Restore" else "Suspend")
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                2 -> {
                    LaunchedEffect(selectedTab) {
                        try {
                            val result = functions.getHttpsCallable("listStaff").call().await().data as? Map<*, *>
                            staff = (result?.get("staff") as? List<*>)?.mapNotNull { item ->
                                (item as? Map<*, *>)?.entries?.associate { it.key.toString() to it.value }
                            }.orEmpty()
                        } catch (t: Throwable) { error = t.message ?: "Owner permission required." }
                    }
                    Text("Staff roster (Owner only).", style = MaterialTheme.typography.bodyMedium)
                    staff.forEach { member ->
                        Card(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                Text(member["email"]?.toString() ?: member["userId"]?.toString().orEmpty())
                                Text(member["role"]?.toString() ?: "STAFF", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                    Text("Assign or remove staff role (Owner only).", style = MaterialTheme.typography.bodyMedium)
                    OutlinedTextField(
                        value = targetUid, onValueChange = { targetUid = it },
                        modifier = Modifier.fillMaxWidth(), label = { Text("Staff User UID") }, singleLine = true
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = { selectedRole = "ADMIN" }) { Text(if (selectedRole == "ADMIN") "✓ Admin" else "Admin") }
                        OutlinedButton(onClick = { selectedRole = "MODERATOR" }) { Text(if (selectedRole == "MODERATOR") "✓ Moderator" else "Moderator") }
                    }
                    Button(
                        enabled = targetUid.isNotBlank() && !loading,
                        onClick = {
                            scope.launch {
                                loading = true
                                error = null
                                try {
                                    functions.getHttpsCallable("setStaffRole")
                                        .call(mapOf("targetUid" to targetUid.trim(), "role" to selectedRole, "active" to true)).await()
                                    notice = "$selectedRole role assigned"
                                    targetUid = ""
                                    loadDashboard()
                                } catch (t: Throwable) { error = t.message ?: "Could not assign role" }
                                finally { loading = false }
                            }
                        }
                    ) { Text("Assign role") }
                    OutlinedButton(
                        enabled = targetUid.isNotBlank() && !loading,
                        onClick = {
                            scope.launch {
                                loading = true
                                error = null
                                try {
                                    functions.getHttpsCallable("setStaffRole")
                                        .call(mapOf("targetUid" to targetUid.trim(), "role" to selectedRole, "active" to false)).await()
                                    notice = "Staff role removed"
                                    targetUid = ""
                                    loadDashboard()
                                } catch (t: Throwable) { error = t.message ?: "Could not remove role" }
                                finally { loading = false }
                            }
                        }
                    ) { Text("Remove role") }
                }
                else -> {
                    LaunchedEffect(selectedTab) {
                        try {
                            val result = functions.getHttpsCallable("listAuditLogs").call(mapOf("limit" to 50)).await().data as? Map<*, *>
                            audit = (result?.get("logs") as? List<*>)?.mapNotNull { item ->
                                (item as? Map<*, *>)?.entries?.associate { it.key.toString() to it.value }
                            }.orEmpty()
                        } catch (t: Throwable) { error = t.message ?: "Owner permission required." }
                    }
                    Text("Administrative activity (Owner only).", style = MaterialTheme.typography.bodyMedium)
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(audit, key = { it["id"]?.toString().orEmpty() }) { log ->
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(12.dp)) {
                                    Text(log["action"]?.toString() ?: "Admin action")
                                    Text("Target: " + (log["targetUid"]?.toString() ?: "—"), style = MaterialTheme.typography.bodySmall)
                                    Text("Actor: " + (log["actorUid"]?.toString() ?: "—"), style = MaterialTheme.typography.bodySmall)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    confirmTarget?.let { user ->
        val uid = user["uid"]?.toString().orEmpty()
        val disabled = user["disabled"] == true
        AlertDialog(
            onDismissRequest = { confirmTarget = null },
            title = { Text(if (disabled) "Restore account?" else "Suspend account?") },
            text = { Text("This changes Firebase Authentication access for this user.") },
            confirmButton = {
                Button(onClick = {
                    confirmTarget = null
                    scope.launch {
                        loading = true
                        error = null
                        try {
                            functions.getHttpsCallable("setUserDisabled")
                                .call(mapOf("targetUid" to uid, "disabled" to !disabled)).await()
                            notice = if (disabled) "Account restored" else "Account suspended"
                            loadDashboard()
                        } catch (t: Throwable) { error = t.message ?: "Action failed" }
                        finally { loading = false }
                    }
                }) { Text("Confirm") }
            },
            dismissButton = { TextButton(onClick = { confirmTarget = null }) { Text("Cancel") } }
        )
    }
}
