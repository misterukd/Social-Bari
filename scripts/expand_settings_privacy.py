from pathlib import Path
import sys

root = Path(sys.argv[1])
java = root / "app/src/main/java/com/example"
repo = java / "data/repository/AuthAndProfileRepository.kt"
settings = java / "ui/settings/SettingsScreen.kt"

r = repo.read_text(encoding="utf-8")
if "suspend fun updatePrivacyPreferences(" not in r:
    anchor = "    suspend fun updateProfileMedia(photoUrl: String?, coverUrl: String?): Result<Unit> {"
    method = """    suspend fun updatePrivacyPreferences(
        currentProfile: UserProfile,
        visibility: ProfileVisibility,
        onlineVisible: Boolean
    ): Result<Unit> {
        val uid = auth.currentUser?.uid
            ?: return Result.failure(IllegalStateException("Sign in required."))
        if (uid != currentProfile.userId) {
            return Result.failure(IllegalStateException("Refusing cross-user privacy update."))
        }
        val path = "users/$uid"
        return try {
            db.collection("users").document(uid).update(
                mapOf(
                    "profileVisibility" to visibility.name,
                    "onlineVisible" to onlineVisible,
                    "updatedAt" to FieldValue.serverTimestamp()
                )
            ).await()
            Result.success(Unit)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.UPDATE, path)
            Result.failure(e)
        }
    }

"""
    if anchor not in r:
        raise SystemExit("Profile repository insertion anchor missing")
    r = r.replace(anchor, method + anchor, 1)
    repo.write_text(r, encoding="utf-8")

s = settings.read_text(encoding="utf-8")
imports = [
    "import com.example.data.model.ProfileVisibility",
    "import com.example.data.repository.AuthAndProfileRepository",
    "import com.google.firebase.firestore.FirebaseFirestore",
    "import android.content.Intent",
    "import android.provider.Settings",
]
package_line = "package com.example.ui.settings\n"
for imp in imports:
    if imp not in s:
        s = s.replace(package_line, package_line + "\n" + imp, 1)
if "import kotlinx.coroutines.launch" not in s:
    s = s.replace(package_line, package_line + "\nimport kotlinx.coroutines.launch\n", 1)
s = s.replace(
    "    val preferencesRepository = remember(appContext) { UserPreferencesRepository(appContext) }",
    "    val preferencesRepository = remember(appContext) { UserPreferencesRepository(appContext) }\n"
    "    val profileRepository = remember { AuthAndProfileRepository(FirebaseFirestore.getInstance()) }\n"
    "    var privacyError by remember { mutableStateOf<String?>(null) }\n"
    "    var privacySaving by remember { mutableStateOf(false) }"
)

marker = """            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Icon(Icons.Rounded.Language"""
if "settings_privacy_profile_visibility" not in s:
    at = s.find(marker)
    if at < 0:
        raise SystemExit("Settings language card anchor missing")
    card = """            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Privacy & audience", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("Who can see your profile", style = MaterialTheme.typography.bodyMedium)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        FilterChip(
                            selected = profile.visibilityEnum == ProfileVisibility.PUBLIC,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = profileRepository.updatePrivacyPreferences(profile, ProfileVisibility.PUBLIC, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            }, label = { Text("Public") }, enabled = !privacySaving,
                            modifier = Modifier.testTag("settings_privacy_public")
                        )
                        FilterChip(
                            selected = profile.visibilityEnum == ProfileVisibility.FRIENDS,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = profileRepository.updatePrivacyPreferences(profile, ProfileVisibility.FRIENDS, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            }, label = { Text("Friends") }, enabled = !privacySaving,
                            modifier = Modifier.testTag("settings_privacy_friends")
                        )
                        FilterChip(
                            selected = profile.visibilityEnum == ProfileVisibility.PRIVATE,
                            onClick = {
                                privacySaving = true
                                settingsScope.launch {
                                    val result = profileRepository.updatePrivacyPreferences(profile, ProfileVisibility.PRIVATE, profile.onlineVisible)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            }, label = { Text("Private") }, enabled = !privacySaving,
                            modifier = Modifier.testTag("settings_privacy_private")
                        )
                    }
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                        Column(Modifier.weight(1f)) {
                            Text("Show online status", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                            Text("Let friends see when you are active", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(
                            checked = profile.onlineVisible,
                            enabled = !privacySaving,
                            onCheckedChange = { enabled ->
                                privacySaving = true
                                settingsScope.launch {
                                    val result = profileRepository.updatePrivacyPreferences(profile, profile.visibilityEnum, enabled)
                                    privacyError = result.exceptionOrNull()?.localizedMessage
                                    privacySaving = false
                                }
                            },
                            modifier = Modifier.testTag("settings_online_status_switch")
                        )
                    }
                    if (privacySaving) Text("Saving privacy settings…", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                    privacyError?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
                }
            }

"""
    s = s[:at] + card + s[at:]

if "settings_system_notifications_button" not in s:
    anchor = """            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text(
                        text = stringResource(R.string.settings_account_security),"""
    at = s.find(anchor)
    if at < 0:
        raise SystemExit("Account security card anchor missing")
    card = """            Card(
                modifier = Modifier.fillMaxWidth().widthIn(max = 600.dp),
                shape = RoundedCornerShape(8.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
            ) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Notifications & activity", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    OutlinedButton(
                        onClick = {
                            val intent = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                                putExtra(Settings.EXTRA_APP_PACKAGE, appContext.packageName)
                            }
                            appContext.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                        }, modifier = Modifier.fillMaxWidth().testTag("settings_system_notifications_button")
                    ) { Text("Manage Android notifications") }
                    OutlinedButton(
                        onClick = { settingsScope.launch { preferencesRepository.clearSearchHistory() } },
                        modifier = Modifier.fillMaxWidth().testTag("settings_clear_search_history_button")
                    ) { Text("Clear search history on this device") }
                }
            }

"""
    s = s[:at] + card + s[at:]

settings.write_text(s, encoding="utf-8")
print("Applied Settings & Privacy integration.")
