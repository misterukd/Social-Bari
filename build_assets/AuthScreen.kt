package com.example.ui.auth

import android.app.Activity
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.ui.text.input.KeyboardType
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.PhoneAuthOptions
import com.google.firebase.auth.PhoneAuthProvider
import java.util.concurrent.TimeUnit

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.credentials.CredentialManager
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.example.R
import com.example.core.designsystem.LocalHostActivity
import com.example.core.designsystem.findActivity
import com.example.data.preferences.AppLanguage

@Composable
fun AuthScreen(
    language: AppLanguage,
    onLanguageChange: (AppLanguage) -> Unit,
    onAuthSuccess: () -> Unit
) {
    val context = LocalContext.current
    val hostActivity = LocalHostActivity.current ?: context.findActivity()
    val scope = rememberCoroutineScope()
    val lifecycleOwner = LocalLifecycleOwner.current
    val credentialManager = remember(hostActivity, context) {
        CredentialManager.create(hostActivity ?: context)
    }

    var isLoading by remember { mutableStateOf(false) }
    var errorMessage by remember { mutableStateOf<String?>(null) }
    val firebaseAuth = remember { FirebaseAuth.getInstance() }
    var loginMethod by rememberSaveable { mutableStateOf("email") }
    var isCreatingAccount by rememberSaveable { mutableStateOf(false) }
    var email by rememberSaveable { mutableStateOf("") }
    var password by rememberSaveable { mutableStateOf("") }
    var phoneNumber by rememberSaveable { mutableStateOf("") }
    var otpCode by rememberSaveable { mutableStateOf("") }
    var verificationId by rememberSaveable { mutableStateOf<String?>(null) }
    var otpSent by rememberSaveable { mutableStateOf(false) }
    var hasAttemptedAutoSignIn by rememberSaveable { mutableStateOf(false) }
    val latestOnAuthSuccess by rememberUpdatedState(onAuthSuccess)

    DisposableEffect(lifecycleOwner, hostActivity, credentialManager) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME && !hasAttemptedAutoSignIn && !isLoading) {
                hasAttemptedAutoSignIn = true
                attemptAutoSignIn(
                    activity = hostActivity,
                    context = context,
                    credentialManager = credentialManager,
                    onAuthSuccess = { latestOnAuthSuccess() },
                    onUnauthenticated = { /* Keep interactive Google button available. */ },
                    scope = scope
                )
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    val navy = Color(0xFF102B78)
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    listOf(Color(0xFF07194F), Color(0xFF173D9A), Color(0xFF0B286F))
                )
            )
            .statusBarsPadding()
            .navigationBarsPadding()
            .padding(horizontal = 16.dp, vertical = 10.dp),
        contentAlignment = Alignment.TopCenter
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(topStart = 30.dp, topEnd = 30.dp, bottomStart = 8.dp, bottomEnd = 8.dp))
                .background(Color(0xFFF7FBFF))
                .verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Approved Social-Bari header: keep the original S artwork crisp and separate from the title.
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Color(0xFFEAF1FF))
                    .padding(top = 30.dp, bottom = 28.dp, start = 18.dp, end = 18.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Image(
                    painter = painterResource(id = R.drawable.social_bari_logo),
                    contentDescription = stringResource(R.string.app_name),
                    modifier = Modifier.size(220.dp),
                    contentScale = ContentScale.Fit
                )
                Spacer(Modifier.height(10.dp))
                Text(
                    text = "Social-Bari",
                    color = Color(0xFF174CB8),
                    fontSize = 33.sp,
                    lineHeight = 38.sp,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center
                )
            }

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Color(0xFFF7FBFF))
                    .padding(horizontal = 26.dp, vertical = 28.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    text = if (isCreatingAccount) "Create your Social-Bari Account" else "Welcome to Social-Bari",
                    color = Color(0xFF111B36),
                    fontSize = 25.sp,
                    lineHeight = 31.sp,
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center
                )
                Spacer(Modifier.height(8.dp))
                Text(
                    text = "Connect with friends, communities, stories, and conversations in English & বাংলা.",
                    color = Color(0xFF687386),
                    fontSize = 16.sp,
                    lineHeight = 22.sp,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.fillMaxWidth()
                )

                Spacer(Modifier.height(20.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Button(
                        onClick = { loginMethod = "email"; isCreatingAccount = false; errorMessage = null },
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (loginMethod == "email") Color(0xFF174CB8) else Color(0xFFE8EEFA),
                            contentColor = if (loginMethod == "email") Color.White else Color(0xFF17336D)
                        )
                    ) { Text("Email + Password", fontSize = 13.sp) }
                    Button(
                        onClick = { loginMethod = "phone"; isCreatingAccount = false; errorMessage = null },
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (loginMethod == "phone") Color(0xFF174CB8) else Color(0xFFE8EEFA),
                            contentColor = if (loginMethod == "phone") Color.White else Color(0xFF17336D)
                        )
                    ) { Text("Mobile OTP", fontSize = 13.sp) }
                }
                Spacer(Modifier.height(14.dp))

                if (loginMethod == "email") {
                    OutlinedTextField(
                        value = email,
                        onValueChange = { email = it },
                        modifier = Modifier.fillMaxWidth().testTag("email_login_field"),
                        label = { Text("Email address") },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                        shape = RoundedCornerShape(14.dp)
                    )
                    Spacer(Modifier.height(10.dp))
                    OutlinedTextField(
                        value = password,
                        onValueChange = { password = it },
                        modifier = Modifier.fillMaxWidth().testTag("email_password_field"),
                        label = { Text("Password") },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        visualTransformation = androidx.compose.ui.text.input.PasswordVisualTransformation(),
                        shape = RoundedCornerShape(14.dp)
                    )
                    if (!isCreatingAccount) Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                        androidx.compose.material3.TextButton(
                            onClick = {
                                val address = email.trim()
                                if (address.isBlank()) {
                                    errorMessage = "Enter your email address first."
                                } else {
                                    firebaseAuth.sendPasswordResetEmail(address)
                                        .addOnSuccessListener { errorMessage = "Password reset link sent to your email." }
                                        .addOnFailureListener { errorMessage = it.localizedMessage ?: "Could not send reset email." }
                                }
                            },
                            modifier = Modifier.testTag("forgot_password_button")
                        ) { Text("Forgot Password?") }
                    }
                    Button(
                        onClick = {
                            val address = email.trim()
                            if (address.isBlank() || password.isBlank()) {
                                errorMessage = "Enter your email and password."
                            } else {
                                isLoading = true
                                errorMessage = null
                                val authTask = if (isCreatingAccount) firebaseAuth.createUserWithEmailAndPassword(address, password) else firebaseAuth.signInWithEmailAndPassword(address, password)
                                authTask.addOnCompleteListener { task ->
                                        isLoading = false
                                        if (task.isSuccessful) latestOnAuthSuccess()
                                        else errorMessage = task.exception?.localizedMessage ?: "Email login failed."
                                    }
                            }
                        },
                        enabled = !isLoading,
                        modifier = Modifier.fillMaxWidth().height(54.dp).testTag(if (isCreatingAccount) "email_register_button" else "email_login_button"),
                        shape = RoundedCornerShape(28.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF174CB8))
                    ) { Text(if (isLoading) "Please wait..." else if (isCreatingAccount) "Create Account" else "Login", color = Color.White) }
                } else {
                    OutlinedTextField(
                        value = phoneNumber,
                        onValueChange = { phoneNumber = it },
                        modifier = Modifier.fillMaxWidth().testTag("phone_number_field"),
                        label = { Text("Mobile number (e.g. +8801XXXXXXXXX)") },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                        shape = RoundedCornerShape(14.dp)
                    )
                    if (otpSent) {
                        Spacer(Modifier.height(10.dp))
                        OutlinedTextField(
                            value = otpCode,
                            onValueChange = { otpCode = it.filter(Char::isDigit).take(6) },
                            modifier = Modifier.fillMaxWidth().testTag("phone_otp_field"),
                            label = { Text("6-digit OTP") },
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            shape = RoundedCornerShape(14.dp)
                        )
                    }
                    Spacer(Modifier.height(12.dp))
                    Button(
                        onClick = {
                            val activity = (hostActivity ?: context.findActivity()) as? Activity
                            if (!phoneNumber.trim().startsWith("+") || phoneNumber.trim().length < 8) {
                                errorMessage = "Enter phone number with country code, e.g. +8801XXXXXXXXX."
                            } else if (activity == null) {
                                errorMessage = "Unable to start phone verification on this screen."
                            } else if (!otpSent) {
                                isLoading = true
                                errorMessage = null
                                val callbacks = object : PhoneAuthProvider.OnVerificationStateChangedCallbacks() {
                                    override fun onVerificationCompleted(credential: com.google.firebase.auth.PhoneAuthCredential) {
                                        firebaseAuth.signInWithCredential(credential)
                                            .addOnCompleteListener { task ->
                                                isLoading = false
                                                if (task.isSuccessful) latestOnAuthSuccess()
                                                else errorMessage = task.exception?.localizedMessage ?: "Phone sign-in failed."
                                            }
                                    }
                                    override fun onVerificationFailed(exception: com.google.firebase.FirebaseException) {
                                        isLoading = false
                                        errorMessage = exception.localizedMessage ?: "Phone verification failed."
                                    }
                                    override fun onCodeSent(id: String, token: PhoneAuthProvider.ForceResendingToken) {
                                        isLoading = false
                                        verificationId = id
                                        otpSent = true
                                        errorMessage = "OTP sent. Check your SMS."
                                    }
                                }
                                val options = PhoneAuthOptions.newBuilder(firebaseAuth)
                                    .setPhoneNumber(phoneNumber.trim())
                                    .setTimeout(60L, TimeUnit.SECONDS)
                                    .setActivity(activity)
                                    .setCallbacks(callbacks)
                                    .build()
                                PhoneAuthProvider.verifyPhoneNumber(options)
                            } else {
                                val id = verificationId
                                if (id == null || otpCode.length != 6) {
                                    errorMessage = "Enter the 6-digit OTP."
                                } else {
                                    isLoading = true
                                    val credential = PhoneAuthProvider.getCredential(id, otpCode)
                                    firebaseAuth.signInWithCredential(credential)
                                        .addOnCompleteListener { task ->
                                            isLoading = false
                                            if (task.isSuccessful) latestOnAuthSuccess()
                                            else errorMessage = task.exception?.localizedMessage ?: "Invalid OTP."
                                        }
                                }
                            }
                        },
                        enabled = !isLoading,
                        modifier = Modifier.fillMaxWidth().height(54.dp).testTag("phone_otp_action"),
                        shape = RoundedCornerShape(28.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF174CB8))
                    ) {
                        Text(
                            text = when {
                                isLoading -> "Please wait..."
                                !otpSent -> "Send OTP"
                                else -> "Verify OTP & Log In"
                            },
                            color = Color.White
                        )
                    }
                }

                if (errorMessage != null) {
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = errorMessage!!,
                        color = if (errorMessage!!.contains("sent", ignoreCase = true)) Color(0xFF16834A) else Color(0xFFB3261E),
                        fontSize = 12.sp,
                        modifier = Modifier.fillMaxWidth(),
                        textAlign = TextAlign.Center
                    )
                }

                Spacer(Modifier.height(22.dp))
                androidx.compose.material3.TextButton(
                    onClick = { isCreatingAccount = !isCreatingAccount; loginMethod = "email"; errorMessage = null },
                    modifier = Modifier.testTag("create_account_link")
                ) { Text(if (isCreatingAccount) "Already have an account? Login" else "Don't have Account? Create Account") }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Spacer(Modifier.weight(1f))
                    Text("OR", color = Color(0xFF7B8496), fontSize = 12.sp)
                    Spacer(Modifier.weight(1f))
                }
                Spacer(Modifier.height(14.dp))
                Button(
                    onClick = {
                        errorMessage = null
                        isLoading = true
                        onGoogleSignInClicked(
                            activity = hostActivity,
                            context = context,
                            credentialManager = credentialManager,
                            onAuthSuccess = {
                                isLoading = false
                                latestOnAuthSuccess()
                            },
                            onAuthError = { message ->
                                isLoading = false
                                errorMessage = message
                            },
                            scope = scope,
                            onAuthCancelled = { isLoading = false }
                        )
                    },
                    enabled = !isLoading,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(68.dp)
                        .testTag("google_sign_in_button"),
                    shape = RoundedCornerShape(36.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color(0xFF0B50D8),
                        contentColor = Color.White,
                        disabledContainerColor = Color(0xFF7D9FE5),
                        disabledContentColor = Color.White
                    ),
                    elevation = ButtonDefaults.buttonElevation(
                        defaultElevation = 2.dp,
                        pressedElevation = 0.dp
                    )
                ) {
                    if (isLoading) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(24.dp),
                            color = Color.White,
                            strokeWidth = 2.dp
                        )
                    } else {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.Center
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(34.dp)
                                    .clip(RoundedCornerShape(50))
                                    .background(Color.White),
                                contentAlignment = Alignment.Center
                            ) {
                                Text("G", color = Color(0xFF4285F4), fontSize = 21.sp, fontWeight = FontWeight.Bold)
                            }
                            Spacer(Modifier.width(12.dp))
                            Text(
                                text = "Continue with Google",
                                fontSize = 17.sp,
                                lineHeight = 21.sp,
                                fontWeight = FontWeight.Medium
                            )
                        }
                    }
                }

                Spacer(Modifier.height(18.dp))
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    color = Color(0xFFE8F7EE),
                    shape = RoundedCornerShape(18.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 16.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(text = "🛡️", fontSize = 24.sp)
                        Spacer(Modifier.width(14.dp))
                        Text(
                            text = "Secured with Google Sign-In via Credential Manager & Firebase Auth",
                            color = Color(0xFF174B35),
                            fontSize = 15.sp,
                            lineHeight = 21.sp,
                            fontWeight = FontWeight.Medium
                        )
                    }
                }

                Spacer(Modifier.height(14.dp))
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    color = Color(0xFFE9EEFF),
                    shape = RoundedCornerShape(18.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 16.dp),
                        verticalAlignment = Alignment.Top
                    ) {
                        Text(text = "ℹ️", fontSize = 22.sp)
                        Spacer(Modifier.width(12.dp))
                        Text(
                            text = "Google Sign-In is provisioned and active. Email/Password, Password Reset, and Phone OTP require manual setup in the Firebase Console.",
                            color = Color(0xFF35466F),
                            fontSize = 13.sp,
                            lineHeight = 18.sp
                        )
                    }
                }

                if (errorMessage != null) {
                    Spacer(Modifier.height(14.dp))
                    Surface(
                        modifier = Modifier.fillMaxWidth(),
                        color = MaterialTheme.colorScheme.errorContainer,
                        contentColor = MaterialTheme.colorScheme.onErrorContainer,
                        shape = RoundedCornerShape(14.dp)
                    ) {
                        Text(
                            text = errorMessage!!,
                            style = MaterialTheme.typography.bodySmall,
                            modifier = Modifier.padding(12.dp),
                            textAlign = TextAlign.Center
                        )
                    }
                }
                Spacer(Modifier.height(12.dp))
            }
        }
    }
}
