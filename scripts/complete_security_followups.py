from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"

# Reauthenticate the existing Firebase account; never replace the active user.
helper = base / "ui/auth/GoogleSignInHelper.kt"
s = helper.read_text()
if "suspend fun reauthenticateWithGoogle(" not in s:
    s += '''

/** Reauthenticates the current Firebase user without switching accounts. */
suspend fun reauthenticateWithGoogle(
    activity: Activity?,
    context: Context,
    credentialManager: CredentialManager
): Result<Unit> = try {
    val auth = FirebaseAuth.getInstance()
    val user = auth.currentUser ?: throw IllegalStateException("Sign in before verifying your account.")
    val uid = user.uid
    check(user.providerData.any { it.providerId == "google.com" }) {
        "This account is not linked to Google."
    }
    val host = activity ?: context.findActivity()
        ?: throw IllegalStateException("Google verification needs an active screen.")
    val clientId = context.getString(R.string.default_web_client_id)
    val option = GetSignInWithGoogleOption.Builder(serverClientId = clientId).build()
    val request = GetCredentialRequest.Builder().addCredentialOption(option).build()
    val credential = credentialManager.getCredential(host, request).credential
    check(credential is CustomCredential && credential.type == TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
        "Google did not return a valid credential."
    }
    val token = GoogleIdTokenCredential.createFrom(credential.data).idToken
    user.reauthenticate(GoogleAuthProvider.getCredential(token, null)).await()
    user.reload().await()
    check(auth.currentUser?.uid == uid) { "The signed-in account changed. Sign in again." }
    val refreshed = auth.currentUser ?: throw IllegalStateException("Session expired.")
    val lastSignInAt = refreshed.metadata?.lastSignInTimestamp ?: 0L
    check(lastSignInAt > 0L && System.currentTimeMillis() - lastSignInAt <= 4 * 60 * 1000L) {
        "Google verification did not refresh the sign-in time. Try again."
    }
    Result.success(Unit)
} catch (e: CancellationException) {
    throw e
} catch (e: Exception) {
    Result.failure(e)
}
'''
    helper.write_text(s)

# Settings action: user explicitly verifies with Google before sensitive changes.
settings = base / "ui/settings/SettingsScreen.kt"
s = settings.read_text()
if "import androidx.credentials.CredentialManager" not in s:
    s = s.replace(
        "import androidx.compose.ui.platform.LocalContext\n",
        "import androidx.compose.ui.platform.LocalContext\nimport androidx.credentials.CredentialManager\nimport com.example.core.designsystem.findActivity\nimport com.example.ui.auth.reauthenticateWithGoogle\n", 1
    )
if "val context = LocalContext.current" not in s:
    s = s.replace("    val appContext = LocalContext.current.applicationContext",
                  "    val context = LocalContext.current\n    val appContext = context.applicationContext", 1)
if "val credentialManager = remember(context)" not in s:
    s = s.replace("    val settingsScope = rememberCoroutineScope()",
                  "    val settingsScope = rememberCoroutineScope()\n    val credentialManager = remember(context) { CredentialManager.create(context) }\n    var reauthBusy by remember { mutableStateOf(false) }\n    var reauthMessage by remember { mutableStateOf<String?>(null) }", 1)
anchor = '''                    TextButton(
                        onClick = { uriHandler.openUri("https://accounts.google.com/signin/recovery") },
                        modifier = Modifier.fillMaxWidth().testTag("settings_google_account_recovery")
                    ) {
                        Text(stringResource(R.string.settings_google_recovery))
                    }'''
if "settings_google_reauthenticate_button" not in s:
    if anchor not in s: raise SystemExit("Google recovery Settings anchor missing")
    s = s.replace(anchor, anchor + '''
                    OutlinedButton(
                        enabled = !reauthBusy,
                        onClick = {
                            reauthBusy = true
                            reauthMessage = null
                            settingsScope.launch {
                                val result = reauthenticateWithGoogle(context.findActivity(), context, credentialManager)
                                reauthBusy = false
                                reauthMessage = result.fold(
                                    onSuccess = { "Google identity verified. Sensitive privacy and account actions are unlocked for 4 minutes." },
                                    onFailure = { it.localizedMessage ?: "Google verification failed." }
                                )
                            }
                        },
                        modifier = Modifier.fillMaxWidth().testTag("settings_google_reauthenticate_button")
                    ) {
                        Text(if (reauthBusy) "Verifying Google account…" else "Verify with Google")
                    }
                    reauthMessage?.let { message ->
                        Text(message, style = MaterialTheme.typography.bodySmall,
                            color = if (message.startsWith("Google identity verified")) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
                    }''', 1)
settings.write_text(s)

# Repository checks are independent of UI, so callers cannot bypass recent auth.
repo = base / "data/repository/AuthAndProfileRepository.kt"
s = repo.read_text()
anchor = '''    private fun requireUserId(): String {
        return auth.currentUser?.uid
            ?: throw IllegalStateException("User must be signed in with Google before accessing Firestore.")
    }
'''
if "private fun requireRecentGoogleReauthentication()" not in s:
    if s.count(anchor) != 1: raise SystemExit("Auth repository identity helper anchor missing")
    s = s.replace(anchor, anchor + '''
    private fun requireRecentGoogleReauthentication() {
        val user = auth.currentUser ?: throw IllegalStateException("Sign in required.")
        check(user.providerData.any { it.providerId == "google.com" }) {
            "This sensitive action requires a Google-linked account."
        }
        val lastSignInAt = user.metadata?.lastSignInTimestamp ?: 0L
        check(lastSignInAt > 0L && System.currentTimeMillis() - lastSignInAt <= 4 * 60 * 1000L) {
            "Verify your Google identity in Settings before changing privacy or deleting your account."
        }
    }
''', 1)
start = s.find("suspend fun updatePrivacyPreferences")
end = s.find("suspend fun updateProfileMedia", start)
chunk = s[start:end]
if "requireRecentGoogleReauthentication()" not in chunk:
    old = '''        val path = "users/$uid"
        return try {
            db.collection("users").document(uid).update('''
    if old not in chunk: raise SystemExit("Privacy update write anchor missing")
    chunk = chunk.replace(old, '''        val path = "users/$uid"
        return try {
            requireRecentGoogleReauthentication()
            db.collection("users").document(uid).update(''', 1)
    s = s[:start] + chunk + s[end:]
old = '''            val lastSignInAt = user.metadata?.lastSignInTimestamp ?: 0L
            if (lastSignInAt <= 0L || System.currentTimeMillis() - lastSignInAt > 4 * 60 * 1000L) {
                throw IllegalStateException(
                    "For security, sign out and sign in with Google again before deleting your account."
                )
            }
'''
if old in s:
    s = s.replace(old, "            requireRecentGoogleReauthentication()\n", 1)
repo.write_text(s)

# A direct profile route is also blocked when the viewer has blocked that account.
s = repo.read_text()
if "viewerBlockedTarget" not in s:
    old = '''                            val isOwner = auth.currentUser?.uid == userId
                            if (isOwner) migrateLegacyProfileDetails(userId)
                            val values = mutableMapOf<String, String>()'''
    new = '''                            val viewerUid = auth.currentUser?.uid
                            val isOwner = viewerUid == userId
                            val viewerBlockedTarget = !isOwner && !viewerUid.isNullOrBlank() &&
                                db.collection("blocks").document("\${viewerUid}_\${userId}").get().await().exists()
                            if (viewerBlockedTarget) null else {
                            if (isOwner) migrateLegacyProfileDetails(userId)
                            val values = mutableMapOf<String, String>()'''
    if old not in s: raise SystemExit("Profile deep-link block-filter anchor missing")
    s = s.replace(old, new, 1)
    old = '''                                favoriteBook = values["favoriteBook"], fieldVisibility = publicProfile.fieldVisibility
                            )
                        }
                    }
                }
                .catch { error ->'''
    new = '''                                favoriteBook = values["favoriteBook"], fieldVisibility = publicProfile.fieldVisibility
                            )
                            }
                        }
                    }
                }
                .catch { error ->'''
    if old not in s: raise SystemExit("Profile deep-link closing anchor missing")
    s = s.replace(old, new, 1)
    repo.write_text(s)

# Search people, posts and reels exclude the current user's blocked accounts.
search = base / "ui/secondary/SearchAndModerationScreens.kt"
s = search.read_text()
if "import com.example.data.repository.SocialGraphRepository" not in s:
    s = s.replace("import com.example.data.model.UserProfile\n",
                  "import com.example.data.model.UserProfile\nimport com.example.data.repository.SocialGraphRepository\nimport com.google.firebase.firestore.FirebaseFirestore\n", 1)
anchor = '''    val marketState by commerceViewModel.marketplaceState.collectAsStateWithLifecycle()

    val cleanQ = query.trim().lowercase()'''
if "val searchBlockedUserIds" not in s:
    if anchor not in s: raise SystemExit("Search state anchor missing")
    s = s.replace(anchor, '''    val marketState by commerceViewModel.marketplaceState.collectAsStateWithLifecycle()
    val searchBlockRepository = remember { SocialGraphRepository(FirebaseFirestore.getInstance()) }
    val searchBlockedAccounts by searchBlockRepository.observeBlocks().collectAsStateWithLifecycle(initialValue = emptyList())
    val searchBlockedUserIds = remember(searchBlockedAccounts) { searchBlockedAccounts.map { it.blockedId }.toSet() }

    val cleanQ = query.trim().lowercase()''', 1)
s = s.replace('''                val users = remember(knownUsers, cleanQ) {
                    knownUsers.filter { it.fullName.lowercase().contains(cleanQ) || it.username.lowercase().contains(cleanQ) }
                }''', '''                val users = remember(knownUsers, cleanQ, searchBlockedUserIds) {
                    knownUsers.filter { it.userId !in searchBlockedUserIds && (it.fullName.lowercase().contains(cleanQ) || it.username.lowercase().contains(cleanQ)) }
                }''', 1)
s = s.replace('''                val posts = remember(feedState, cleanQ) {
                    (feedState as? UiState.Success)?.data?.posts?.filter {
                        (it.text?.lowercase()?.contains(cleanQ) == true) || it.authorName.lowercase().contains(cleanQ)
                    }.orEmpty()
                }''', '''                val posts = remember(feedState, cleanQ, searchBlockedUserIds) {
                    (feedState as? UiState.Success)?.data?.posts?.filter {
                        it.authorId !in searchBlockedUserIds && ((it.text?.lowercase()?.contains(cleanQ) == true) || it.authorName.lowercase().contains(cleanQ))
                    }.orEmpty()
                }''', 1)
s = s.replace('''                val reels = remember(reelsState, cleanQ) {
                    (reelsState as? UiState.Success)?.data?.filter {
                        (it.caption?.lowercase()?.contains(cleanQ) == true) || it.hashtags.any { t -> t.contains(cleanQ) }
                    }.orEmpty()
                }''', '''                val reels = remember(reelsState, cleanQ, searchBlockedUserIds) {
                    (reelsState as? UiState.Success)?.data?.filter {
                        it.creatorId !in searchBlockedUserIds && ((it.caption?.lowercase()?.contains(cleanQ) == true) || it.hashtags.any { t -> t.contains(cleanQ) })
                    }.orEmpty()
                }''', 1)
search.write_text(s)
print("Security follow-up patch applied.")
