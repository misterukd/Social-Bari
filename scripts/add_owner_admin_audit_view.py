from pathlib import Path
import sys
root=Path(sys.argv[1])
model=root/"app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"
s=model.read_text()
if "data class AdminAuditLog" not in s:
    s += """

@Keep
@IgnoreExtraProperties
data class AdminAuditLog(
    @DocumentId val id: String = "",
    val actorUid: String = "",
    val action: String = "",
    val targetUid: String = "",
    val details: String? = null,
    @ServerTimestamp val createdAt: Timestamp? = null
)

@Keep
@IgnoreExtraProperties
data class AdminRoleRecord(
    @DocumentId val id: String = "",
    val userId: String = "",
    val role: String = "MODERATOR",
    val active: Boolean = false,
    val createdBy: String = "",
    @ServerTimestamp val createdAt: Timestamp? = null,
    @ServerTimestamp val updatedAt: Timestamp? = null
)
"""
model.write_text(s)

repo=root/"app/src/main/java/com/example/data/repository/EventsMarketplaceModerationRepository.kt"
s=repo.read_text()
if "fun observeOwnerAdminAuditLogs()" not in s:
    s=s.replace("import com.example.data.model.EventRsvp\n","import com.example.data.model.EventRsvp\nimport com.example.data.model.AdminAuditLog\nimport com.example.data.model.AdminRoleRecord\n",1)
    anchor="    // --- EVENTS ---"
    methods="""    fun observeOwnerAdminAuditLogs(): Flow<List<AdminAuditLog>> = flow {
        check(auth.currentUser?.uid == "gQ2eobETkpPdnNtP0UU18XBMag43") { "Owner access required." }
        emitAll(
            db.collection("admin_audit_logs")
                .orderBy("createdAt", Query.Direction.DESCENDING)
                .limit(100L)
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(AdminAuditLog::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }
                }
        )
    }

    fun observeAdminRoles(): Flow<List<AdminRoleRecord>> = flow {
        check(auth.currentUser?.uid == "gQ2eobETkpPdnNtP0UU18XBMag43") { "Owner access required." }
        emitAll(
            db.collection("admins")
                .snapshots()
                .map { snap ->
                    snap.documents.mapNotNull {
                        it.toObject(AdminRoleRecord::class.java, DocumentSnapshot.ServerTimestampBehavior.ESTIMATE)
                    }.sortedBy { it.userId }
                }
        )
    }

"""
    assert s.count(anchor)==1
    s=s.replace(anchor,methods+anchor,1)
repo.write_text(s)

vm=root/"app/src/main/java/com/example/ui/secondary/CommerceAndModerationViewModel.kt"
s=vm.read_text()
if "val adminAuditLogs: StateFlow<List<AdminAuditLog>>" not in s:
    s=s.replace("import com.example.data.model.MarketplaceListing\n","import com.example.data.model.MarketplaceListing\nimport com.example.data.model.AdminAuditLog\nimport com.example.data.model.AdminRoleRecord\n",1)
    anchor="    private var adminQueueJob: Job? = null"
    add=anchor+"""
    private val _isOwner = MutableStateFlow(currentUserId == "gQ2eobETkpPdnNtP0UU18XBMag43")
    val isOwner: StateFlow<Boolean> = _isOwner.asStateFlow()

    private val _adminAuditLogs = MutableStateFlow<List<AdminAuditLog>>(emptyList())
    val adminAuditLogs: StateFlow<List<AdminAuditLog>> = _adminAuditLogs.asStateFlow()

    private val _adminRoles = MutableStateFlow<List<AdminRoleRecord>>(emptyList())
    val adminRoles: StateFlow<List<AdminRoleRecord>> = _adminRoles.asStateFlow()

    private var ownerAuditJob: Job? = null"""
    assert s.count(anchor)==1
    s=s.replace(anchor,add,1)
    anchor="""            adminQueueJob?.cancel()
            if (trusted) {"""
    repl="""            adminQueueJob?.cancel()
            ownerAuditJob?.cancel()
            if (_isOwner.value) {
                ownerAuditJob = viewModelScope.launch {
                    combine(repository.observeOwnerAdminAuditLogs(), repository.observeAdminRoles()) { logs, roles ->
                        logs to roles
                    }.catch { err -> Log.w(TAG, "Owner audit stream error", err) }
                        .collect { (logs, roles) ->
                            _adminAuditLogs.value = logs
                            _adminRoles.value = roles
                        }
                }
            }
            if (trusted) {"""
    assert s.count(anchor)==1
    s=s.replace(anchor,repl,1)
vm.write_text(s)

ui=root/"app/src/main/java/com/example/ui/secondary/SearchAndModerationScreens.kt"
s=ui.read_text()
if "val adminAuditLogs by viewModel.adminAuditLogs.collectAsStateWithLifecycle()" not in s:
    anchor="    val adminReports by viewModel.adminReportsQueue.collectAsStateWithLifecycle()"
    add=anchor+"""
    val isOwner by viewModel.isOwner.collectAsStateWithLifecycle()
    val adminAuditLogs by viewModel.adminAuditLogs.collectAsStateWithLifecycle()
    val adminRoles by viewModel.adminRoles.collectAsStateWithLifecycle()"""
    assert s.count(anchor)==1
    s=s.replace(anchor,add,1)
    old="""                    Tab(selected = selectedTab == 1, onClick = { selectedTab = 1 }, text = { Text(stringResource(R.string.moderation_admin_tab)) })
                }"""
    new="""                    Tab(selected = selectedTab == 1, onClick = { selectedTab = 1 }, text = { Text(stringResource(R.string.moderation_admin_tab)) })
                    if (isOwner) {
                        Tab(selected = selectedTab == 2, onClick = { selectedTab = 2 }, text = { Text("Activity & Roles") })
                    }
                }"""
    assert s.count(old)==1
    s=s.replace(old,new,1)
    old="""            } else {
                LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    item {
                        Card(modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.tertiaryContainer),"""
    new="""            } else if (selectedTab == 1) {
                LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    item {
                        Card(modifier = Modifier.fillMaxWidth().widthIn(max = 640.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.tertiaryContainer),"""
    assert s.count(old)==1
    s=s.replace(old,new,1)
    anchor="""                    }
                }
            }
        }
    }

    if (appealingReport != null) {"""
    add="""                    }
                }
            } else if (isOwner) {
                LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    item {
                        Text("Staff roles", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    }
                    if (adminRoles.isEmpty()) {
                        item { Text("No staff roles have been assigned.") }
                    }
                    items(adminRoles, key = { it.id }) { role ->
                        Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(12.dp)) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text(role.userId, fontWeight = FontWeight.Bold)
                                Text(role.role + if (role.active) " • ACTIVE" else " • INACTIVE", style = MaterialTheme.typography.bodySmall)
                                Text("Granted by: " + role.createdBy, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                    item {
                        Text("Recent admin activity", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    }
                    if (adminAuditLogs.isEmpty()) {
                        item { Text("No activity has been recorded yet.") }
                    }
                    items(adminAuditLogs, key = { it.id }) { event ->
                        Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(12.dp)) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text(event.action, fontWeight = FontWeight.Bold)
                                Text("Actor: " + event.actorUid + " • Target: " + event.targetUid, style = MaterialTheme.typography.bodySmall)
                                if (!event.details.isNullOrBlank()) Text(event.details.orEmpty(), style = MaterialTheme.typography.labelSmall)
                                Text(event.createdAt?.toDate()?.toString() ?: "Time unavailable", style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                }
            }
        }
    }

    if (appealingReport != null) {"""
    assert s.count(anchor)==1
    s=s.replace(anchor,add,1)
ui.write_text(s)
print("Added Owner-only Activity & Roles dashboard with staff-role roster and recent immutable audit events.")
