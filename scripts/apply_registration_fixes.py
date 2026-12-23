from pathlib import Path
root = Path("source/socialbari_work")

def read(path): return (root / path).read_text()
def write(path, value): (root / path).write_text(value)
def replace_once(value, old, new, label):
    if old not in value:
        raise SystemExit("Missing registration patch anchor: " + label)
    return value.replace(old, new, 1)

p = "app/src/main/java/com/example/ui/auth/AuthScreen.kt"
s = read(p)
s = replace_once(s, '''                                authTask.addOnCompleteListener { task ->
                                        isLoading = false
                                        if (task.isSuccessful) latestOnAuthSuccess()
                                        else errorMessage = task.exception?.localizedMessage ?: "Email login failed."
                                    }''', '''                                authTask.addOnCompleteListener { task ->
                                    if (!task.isSuccessful) {
                                        isLoading = false
                                        errorMessage = task.exception?.localizedMessage ?: "Email login failed."
                                    } else if (isCreatingAccount) {
                                        val createdUser = task.result?.user
                                        if (createdUser == null) {
                                            isLoading = false
                                            errorMessage = "Account created, but the signed-in user could not be loaded."
                                        } else {
                                            createdUser.sendEmailVerification().addOnCompleteListener { verificationTask ->
                                                isLoading = false
                                                if (verificationTask.isSuccessful) latestOnAuthSuccess()
                                                else errorMessage = verificationTask.exception?.localizedMessage
                                                    ?: "Could not send the verification email. Please resend it from profile setup."
                                            }
                                        }
                                    } else {
                                        isLoading = false
                                        latestOnAuthSuccess()
                                    }
                                }''', "email verification callback")
write(p, s)

p = "app/src/main/java/com/example/ui/auth/ProfileSetupScreen.kt"
s = read(p)
s = replace_once(s, "package com.example.ui.auth\n", """package com.example.ui.auth

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.Checkbox
import coil.compose.AsyncImage
""", "profile setup imports")
s = replace_once(s, "    var visibility by remember { mutableStateOf(ProfileVisibility.PUBLIC) }\n", """    var visibility by remember { mutableStateOf(ProfileVisibility.PUBLIC) }
    var birthDate by remember(firebaseUser.uid) { mutableStateOf("") }
    var gender by remember(firebaseUser.uid) { mutableStateOf("PREFER_NOT_TO_SAY") }
    var termsAccepted by remember(firebaseUser.uid) { mutableStateOf(false) }
    var privacyAccepted by remember(firebaseUser.uid) { mutableStateOf(false) }
    var profilePhotoUri by remember(firebaseUser.uid) { mutableStateOf<Uri?>(null) }
    var emailVerified by remember(firebaseUser.uid) { mutableStateOf(firebaseUser.isEmailVerified) }
    var verificationMessage by remember { mutableStateOf<String?>(null) }
    val requiresEmailVerification = firebaseUser.providerData.any { it.providerId == "password" }
    val photoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        profilePhotoUri = uri
    }
""", "profile setup state")
s = replace_once(s, "    val canSubmit = isNameValid &&\n", """    val isBirthDateValid = Regex("^\\\\d{4}-\\\\d{2}-\\\\d{2}$").matches(birthDate)
    val canSubmit = isNameValid &&
        isBirthDateValid && termsAccepted && privacyAccepted &&
        (!requiresEmailVerification || emailVerified) &&
""", "profile validation")
anchor = """                    Text(
                        text = stringResource(R.string.setup_subtitle),
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
"""
s = replace_once(s, anchor, anchor + """
                    if (requiresEmailVerification && !emailVerified) {
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = MaterialTheme.colorScheme.secondaryContainer,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Verify your email address to continue.", style = MaterialTheme.typography.titleSmall)
                                Text(firebaseUser.email.orEmpty(), style = MaterialTheme.typography.bodyMedium)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    TextButton(onClick = {
                                        firebaseUser.reload().addOnCompleteListener {
                                            emailVerified = firebaseUser.isEmailVerified
                                            verificationMessage = if (emailVerified) "Email verified." else "Email is not verified yet."
                                        }
                                    }, modifier = Modifier.testTag("email_verification_refresh")) { Text("I've verified") }
                                    TextButton(onClick = {
                                        firebaseUser.sendEmailVerification().addOnCompleteListener { task ->
                                            verificationMessage = if (task.isSuccessful) "Verification email sent." else task.exception?.localizedMessage ?: "Could not resend email."
                                        }
                                    }, modifier = Modifier.testTag("email_verification_resend")) { Text("Resend email") }
                                }
                                verificationMessage?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                            }
                        }
                    }

                    Text("Profile photo (optional)", style = MaterialTheme.typography.labelLarge)
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        AsyncImage(
                            model = profilePhotoUri ?: firebaseUser.photoUrl,
                            contentDescription = "Profile photo preview",
                            modifier = Modifier.size(64.dp)
                        )
                        TextButton(
                            onClick = { photoPicker.launch(ActivityResultContracts.PickVisualMedia.ImageOnly) },
                            modifier = Modifier.testTag("setup_profile_photo_picker")
                        ) { Text("Choose photo") }
                    }
""", "verification and profile photo UI")
s = replace_once(s, "                    OutlinedTextField(\n                        value = username,\n", """                    OutlinedTextField(
                        value = birthDate,
                        onValueChange = { if (it.length <= 10) birthDate = it.filter { ch -> ch.isDigit() || ch == '-' } },
                        label = { Text("Date of birth (YYYY-MM-DD)") },
                        supportingText = { if (birthDate.isNotBlank() && !isBirthDateValid) Text("Use YYYY-MM-DD format.") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().testTag("setup_birth_date_input")
                    )
                    Text("Gender", style = MaterialTheme.typography.labelLarge)
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf("FEMALE" to "Female", "MALE" to "Male").forEach { (value, label) ->
                                FilterChip(selected = gender == value, onClick = { gender = value }, label = { Text(label) })
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf("OTHER" to "Other", "PREFER_NOT_TO_SAY" to "Prefer not to say").forEach { (value, label) ->
                                FilterChip(selected = gender == value, onClick = { gender = value }, label = { Text(label) })
                            }
                        }
                    }

                    OutlinedTextField(
                        value = username,
""", "date and gender fields")
s = replace_once(s, "                    if (mutationState is MutationState.Error) {\n", """                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = termsAccepted, onCheckedChange = { termsAccepted = it }, modifier = Modifier.testTag("setup_terms_checkbox"))
                        Text("I agree to the Terms & Conditions.", style = MaterialTheme.typography.bodySmall)
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = privacyAccepted, onCheckedChange = { privacyAccepted = it }, modifier = Modifier.testTag("setup_privacy_checkbox"))
                        Text("I agree to the Privacy Policy.", style = MaterialTheme.typography.bodySmall)
                    }

                    if (mutationState is MutationState.Error) {
""", "terms and privacy consent")
s = replace_once(s, """                                themeMode = themeMode
                            )""", """                                themeMode = themeMode,
                                birthDate = birthDate,
                                gender = gender,
                                termsAccepted = termsAccepted,
                                privacyAccepted = privacyAccepted,
                                profilePhotoUri = profilePhotoUri
                            )""", "profile submit values")
write(p, s)

p = "app/src/main/java/com/example/ui/auth/SessionViewModel.kt"
s = read(p)
s = replace_once(s, "package com.example.ui.auth\n", "package com.example.ui.auth\n\nimport android.net.Uri\n", "viewmodel Uri import")
s = replace_once(s, """        themeMode: ThemeMode
    ) {
        _mutationState.value = MutationState.Loading
        viewModelScope.launch {
            val result = repository.createProfileWithUsername(""", """        themeMode: ThemeMode,
        birthDate: String,
        gender: String,
        termsAccepted: Boolean,
        privacyAccepted: Boolean,
        profilePhotoUri: Uri? = null
    ) {
        _mutationState.value = MutationState.Loading
        viewModelScope.launch {
            val photoResult = profilePhotoUri?.let { uri ->
                storageRepository?.uploadCompressedImage(uri, "avatars")
                    ?: Result.failure(IllegalStateException("Profile photo upload is unavailable."))
            }
            if (photoResult?.isFailure == true) {
                _mutationState.value = MutationState.Error(photoResult?.exceptionOrNull()?.localizedMessage ?: "Profile photo upload failed.")
                return@launch
            }
            val result = repository.createProfileWithUsername(""", "viewmodel photo upload")
s = replace_once(s, """                themeMode = themeMode
            )""", """                themeMode = themeMode,
                birthDate = birthDate,
                gender = gender,
                termsAccepted = termsAccepted,
                privacyAccepted = privacyAccepted,
                photoUrl = photoResult?.getOrNull()
            )""", "viewmodel repository values")
write(p, s)

p = "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
s = read(p)
s = replace_once(s, """        language: AppLanguage,
        themeMode: ThemeMode
    ): Result<Unit> {""", """        language: AppLanguage,
        themeMode: ThemeMode,
        birthDate: String,
        gender: String,
        termsAccepted: Boolean,
        privacyAccepted: Boolean,
        photoUrl: String? = null
    ): Result<Unit> {""", "repository profile signature")
s = replace_once(s, """            require(ProfileValidation.isValidUsername(cleanUsername)) { "Username must match a-z, 0-9, _ (3–24 chars)." }
            val user = auth.currentUser""", """            require(ProfileValidation.isValidUsername(cleanUsername)) { "Username must match a-z, 0-9, _ (3–24 chars)." }
            require(Regex("^\\\\d{4}-\\\\d{2}-\\\\d{2}$").matches(birthDate)) { "Enter date of birth as YYYY-MM-DD." }
            require(gender in setOf("FEMALE", "MALE", "OTHER", "PREFER_NOT_TO_SAY")) { "Select a valid gender option." }
            require(termsAccepted && privacyAccepted) { "Accept the Terms & Conditions and Privacy Policy to continue." }
            val user = auth.currentUser""", "repository field validation")
s = replace_once(s, '                user.photoUrl?.toString()?.take(500)?.let { put("photoUrl", it) }', '                (photoUrl ?: user.photoUrl?.toString())?.take(500)?.let { put("photoUrl", it) }', "profile photo URL")
s = replace_once(s, """                user.email?.take(120)?.let { put("email", it) }
                put("preferredLanguage", language.name)""", """                user.email?.take(120)?.let { put("email", it) }
                put("birthDate", birthDate)
                put("gender", gender)
                put("termsAccepted", termsAccepted)
                put("privacyAccepted", privacyAccepted)
                put("preferredLanguage", language.name)""", "private registration fields")
write(p, s)

p = "app/src/main/java/com/example/data/model/SocialBariModels.kt"
s = read(p)
s = replace_once(s, """    val birthDate: String? = null,
    val fcmToken: String? = null,""", """    val birthDate: String? = null,
    val gender: String? = null,
    val termsAccepted: Boolean = false,
    val privacyAccepted: Boolean = false,
    val fcmToken: String? = null,""", "private account model")
write(p, s)
print("Registration flow patch applied.")
