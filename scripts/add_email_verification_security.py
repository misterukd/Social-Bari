from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
vm = root / "app/src/main/java/com/example/ui/auth/SessionViewModel.kt"
screen = root / "app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
strings = root / "app/src/main/res/values/strings.xml"
strings_bn = root / "app/src/main/res/values-bn/strings.xml"

s = repo.read_text()
anchor = "    suspend fun deleteOwnAccount(currentProfile: UserProfile?): Result<Unit> {"
methods = """    fun isEmailVerified(): Boolean? = auth.currentUser?.isEmailVerified

    suspend fun refreshEmailVerification(): Result<Boolean> {
        val user = auth.currentUser
            ?: return Result.failure(IllegalStateException("Sign in required."))
        return try {
            user.reload().await()
            Result.success(auth.currentUser?.isEmailVerified == true)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun sendEmailVerification(): Result<Unit> {
        val user = auth.currentUser
            ?: return Result.failure(IllegalStateException("Sign in required."))
        return try {
            user.reload().await()
            val refreshedUser = auth.currentUser ?: user
            if (refreshedUser.isEmailVerified) {
                Result.success(Unit)
            } else {
                refreshedUser.sendEmailVerification().await()
                Result.success(Unit)
            }
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

"""
if "suspend fun refreshEmailVerification()" not in s:
    assert s.count(anchor) == 1
    s = s.replace(anchor, methods + anchor, 1)
repo.write_text(s)

s = vm.read_text()
if "val emailVerified: StateFlow<Boolean?>" not in s:
    anchor = "    private val _usernameAvailability = MutableStateFlow<UsernameAvailability>(UsernameAvailability.Idle)"
    add = """    private val _emailVerified = MutableStateFlow<Boolean?>(repository.isEmailVerified())
    val emailVerified: StateFlow<Boolean?> = _emailVerified.asStateFlow()

    private val _verificationMessage = MutableStateFlow<String?>(null)
    val verificationMessage: StateFlow<String?> = _verificationMessage.asStateFlow()

    fun refreshEmailVerification() {
        viewModelScope.launch {
            repository.refreshEmailVerification().fold(
                onSuccess = { verified ->
                    _emailVerified.value = verified
                    _verificationMessage.value = null
                },
                onFailure = { error ->
                    _verificationMessage.value = error.localizedMessage ?: "Could not refresh email verification status."
                }
            )
        }
    }

    fun sendVerificationEmail() {
        viewModelScope.launch {
            _verificationMessage.value = null
            repository.sendEmailVerification().fold(
                onSuccess = {
                    _emailVerified.value = repository.isEmailVerified()
                    _verificationMessage.value = "Verification email sent. Check your inbox and spam folder."
                },
                onFailure = { error ->
                    _verificationMessage.value = error.localizedMessage ?: "Could not send verification email."
                }
            )
        }
    }

"""
    assert s.count(anchor) == 1
    s = s.replace(anchor, add + anchor, 1)
vm.write_text(s)

s = screen.read_text()
if "val emailVerified by sessionViewModel.emailVerified.collectAsStateWithLifecycle()" not in s:
    s = s.replace("import androidx.compose.runtime.Composable\n", "import androidx.compose.runtime.Composable\nimport androidx.compose.runtime.LaunchedEffect\n", 1)
    anchor = "    val mutationState by sessionViewModel.mutationState.collectAsStateWithLifecycle()"
    add = """    val emailVerified by sessionViewModel.emailVerified.collectAsStateWithLifecycle()
    val verificationMessage by sessionViewModel.verificationMessage.collectAsStateWithLifecycle()

    LaunchedEffect(Unit) {
        sessionViewModel.refreshEmailVerification()
    }
"""
    assert s.count(anchor) == 1
    s = s.replace(anchor, anchor + "\n" + add, 1)
    anchor = """                    Text(
                        text = stringResource(R.string.settings_uid, profile.userId),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )"""
    add = anchor + """

                    Text(
                        text = when (emailVerified) {
                            true -> stringResource(R.string.settings_email_verified)
                            false -> stringResource(R.string.settings_email_not_verified)
                            null -> stringResource(R.string.settings_email_checking)
                        },
                        style = MaterialTheme.typography.bodyMedium,
                        color = if (emailVerified == true) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    if (emailVerified == false) {
                        OutlinedButton(
                            onClick = { sessionViewModel.sendVerificationEmail() },
                            modifier = Modifier.fillMaxWidth().testTag("settings_send_verification_button")
                        ) {
                            Text(stringResource(R.string.settings_send_verification))
                        }
                    }
                    if (!verificationMessage.isNullOrBlank()) {
                        Text(
                            text = verificationMessage.orEmpty(),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }"""
    assert s.count(anchor) == 1
    s = s.replace(anchor, add, 1)
screen.write_text(s)

for path, entries in [
    (strings, """    <string name="settings_email_verified">Email verification: Verified</string>
    <string name="settings_email_not_verified">Email verification: Not verified</string>
    <string name="settings_email_checking">Checking email verification…</string>
    <string name="settings_send_verification">Send verification email</string>
"""),
    (strings_bn, """    <string name="settings_email_verified">ইমেইল যাচাই: সম্পন্ন</string>
    <string name="settings_email_not_verified">ইমেইল যাচাই: বাকি</string>
    <string name="settings_email_checking">ইমেইল যাচাই হচ্ছে…</string>
    <string name="settings_send_verification">যাচাইকরণ ইমেইল পাঠান</string>
""")
]:
    text = path.read_text()
    if "settings_email_verified" not in text:
        pos = text.rfind("</resources>")
        assert pos >= 0
        text = text[:pos] + entries + text[pos:]
        path.write_text(text)

print("Added Firebase email verification status refresh and resend UI.")
