package com.example.ui.auth

import android.app.Activity
import android.content.Context
import android.telephony.TelephonyManager
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.ui.text.input.KeyboardType
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.PhoneAuthOptions
import com.google.firebase.auth.PhoneAuthProvider
import java.util.concurrent.TimeUnit
import java.util.Locale

import androidx.compose.foundation.clickable
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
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
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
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

// Login layout dimensions are tuned to the supplied reference screenshot.
private val socialBariCallingCodes = mapOf(
"US" to "+1","CA" to "+1","GB" to "+44","IE" to "+353","BD" to "+880","IN" to "+91","PK" to "+92","NP" to "+977","LK" to "+94",
"AU" to "+61","NZ" to "+64","SG" to "+65","MY" to "+60","ID" to "+62","TH" to "+66","PH" to "+63","VN" to "+84","CN" to "+86","JP" to "+81","KR" to "+82",
"AE" to "+971","SA" to "+966","QA" to "+974","KW" to "+965","OM" to "+968","BH" to "+973","TR" to "+90","DE" to "+49","FR" to "+33","ES" to "+34","IT" to "+39",
"NL" to "+31","BE" to "+32","CH" to "+41","AT" to "+43","SE" to "+46","NO" to "+47","DK" to "+45","FI" to "+358","PL" to "+48","PT" to "+351","GR" to "+30",
"RU" to "+7","UA" to "+380","ZA" to "+27","NG" to "+234","KE" to "+254","GH" to "+233","EG" to "+20","MA" to "+212","BR" to "+55","MX" to "+52","AR" to "+54",
"CL" to "+56","CO" to "+57","PE" to "+51","IL" to "+972","JO" to "+962","IR" to "+98","IQ" to "+964","AF" to "+93","MM" to "+95","KH" to "+855","LA" to "+856",
"HK" to "+852","TW" to "+886","FJ" to "+679","PG" to "+675","IS" to "+354","LU" to "+352","CZ" to "+420","SK" to "+421","HU" to "+36","RO" to "+40","BG" to "+359",
"HR" to "+385","SI" to "+386","RS" to "+381","BA" to "+387","ME" to "+382","AL" to "+355","MK" to "+389","LT" to "+370","LV" to "+371","EE" to "+372","CY" to "+357",
"MT" to "+356","GE" to "+995","AM" to "+374","AZ" to "+994","KZ" to "+7","UZ" to "+998","KG" to "+996","TJ" to "+992","TM" to "+993","ET" to "+251","TZ" to "+255",
"UG" to "+256","RW" to "+250","SN" to "+221","CI" to "+225","CM" to "+237","CD" to "+243","AO" to "+244","MZ" to "+258","ZW" to "+263","ZM" to "+260","MU" to "+230",
"SC" to "+248","NA" to "+264","BW" to "+267","SD" to "+249","TN" to "+216","DZ" to "+213","LY" to "+218","YE" to "+967","PS" to "+970","LB" to "+961","CR" to "+506",
"PA" to "+507","GT" to "+502","HN" to "+504","SV" to "+503","NI" to "+505","DO" to "+1","PR" to "+1","UY" to "+598","PY" to "+595","BO" to "+591","EC" to "+593",
"VE" to "+58","CU" to "+53","BS" to "+1","BB" to "+1","BZ" to "+501","GY" to "+592","SR" to "+597","MV" to "+960","BT" to "+975","BN" to "+673"
)
private fun detectSocialBariCountryIso(context: Context): String {
    val tm = runCatching { context.getSystemService(Context.TELEPHONY_SERVICE) as? TelephonyManager }.getOrNull()
    val network = runCatching { tm?.networkCountryIso?.uppercase(Locale.ROOT) }.getOrNull()
    val sim = runCatching { tm?.simCountryIso?.uppercase(Locale.ROOT) }.getOrNull()
    val locale = Locale.getDefault().country.uppercase(Locale.ROOT)
    return listOf(network, sim, locale).firstOrNull { !it.isNullOrBlank() && socialBariCallingCodes.containsKey(it) } ?: "BD"
}
private fun normalizeSocialBariPhone(rawInput: String, countryIso: String): String? {
    val compact = rawInput.replace(Regex("[\\s()\\-]"), "")
    if (compact.startsWith("+")) {
        val digits = compact.drop(1).filter(Char::isDigit)
        return if (digits.length in 8..15) "+$digits" else null
    }
    val digits = compact.filter(Char::isDigit)
    if (digits.length !in 7..15) return null
    val dial = socialBariCallingCodes[countryIso] ?: return null
    val national = if (countryIso == "IT") digits else digits.removePrefix("0")
    return if (national.length in 6..14) dial + national else null
}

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
    var isCreatingAccount by rememberSaveable { mutableStateOf(false) }
    var email by rememberSaveable { mutableStateOf("") }
    val loginMethod = if (email.trim().contains("@")) "email" else if (email.isBlank()) "email" else "phone"
    val countryIso = remember(context) { detectSocialBariCountryIso(context) }
    val countryCallingCode = remember(countryIso) { socialBariCallingCodes[countryIso] ?: "+1" }
    var password by rememberSaveable { mutableStateOf("") }
    var showPassword by rememberSaveable { mutableStateOf(false) }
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
                    listOf(Color(0xFF07194F), Color(0xFF075BEB), Color(0xFF0B286F))
                )
            )
            .statusBarsPadding()
            .navigationBarsPadding()
            .padding(horizontal = 8.dp, vertical = 4.dp),
        contentAlignment = Alignment.Center
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            val topGold = Path().apply {
                moveTo(-size.width * 0.08f, size.height * 0.06f)
                quadraticTo(size.width * 0.38f, -size.height * 0.01f, size.width * 0.62f, size.height * 0.08f)
                quadraticTo(size.width * 0.86f, size.height * 0.16f, size.width * 1.08f, size.height * 0.03f)
            }
            drawPath(topGold, Color(0xFFD4AF37), style = Stroke(width = 10.dp.toPx(), cap = StrokeCap.Round))
            val topBlue = Path().apply {
                moveTo(-size.width * 0.08f, size.height * 0.10f)
                quadraticTo(size.width * 0.38f, size.height * 0.03f, size.width * 0.62f, size.height * 0.12f)
                quadraticTo(size.width * 0.86f, size.height * 0.20f, size.width * 1.08f, size.height * 0.07f)
            }
            drawPath(topBlue, Color(0xFF075BEB), style = Stroke(width = 18.dp.toPx(), cap = StrokeCap.Round))
            val wave = Path().apply {
                moveTo(-size.width * 0.08f, size.height * 0.91f)
                quadraticTo(size.width * 0.40f, size.height * 0.84f, size.width * 0.62f, size.height * 0.94f)
                quadraticTo(size.width * 0.86f, size.height * 1.04f, size.width * 1.08f, size.height * 0.87f)
            }
            drawPath(wave, Color(0xFFD4AF37), style = Stroke(width = 12.dp.toPx(), cap = StrokeCap.Round))
            val blueWave = Path().apply {
                moveTo(-size.width * 0.08f, size.height * 0.95f)
                quadraticTo(size.width * 0.40f, size.height * 0.88f, size.width * 0.62f, size.height * 0.98f)
                quadraticTo(size.width * 0.86f, size.height * 1.08f, size.width * 1.08f, size.height * 0.91f)
            }
            drawPath(blueWave, Color(0xFF075BEB), style = Stroke(width = 22.dp.toPx(), cap = StrokeCap.Round))
        }
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .fillMaxHeight(0.96f)
                .clip(RoundedCornerShape(30.dp))
                .background(Color(0xFFF7FBFF))
                ,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Approved Social-Bari header: keep the original S artwork crisp and separate from the title.
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Color(0xFFEAF1FF))
                    .height(220.dp)
                    .padding(top = 10.dp, bottom = 8.dp, start = 8.dp, end = 8.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Image(
                    painter = painterResource(id = R.drawable.social_bari_logo),
                    contentDescription = stringResource(R.string.app_name),
                    modifier = Modifier.size(82.dp),
                    contentScale = ContentScale.Fit
                )
                Spacer(Modifier.height(10.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Social-", color = Color(0xFF174CB8), fontSize = 28.sp, fontWeight = FontWeight.Bold)
                    Text("Bari", color = Color(0xFFD49A16), fontSize = 28.sp, fontWeight = FontWeight.Bold)
                }
                Text("Connect • Share • Belong", color = Color(0xFF102B78), fontSize = 14.sp)
                Spacer(Modifier.height(14.dp))
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center) {
                    Box(Modifier.weight(1f).height(1.dp).background(Color(0xFF174CB8)))
                    Text("  ♟  ♟  ♟  ", color = Color(0xFF174CB8), fontSize = 18.sp)
                    Box(Modifier.weight(1f).height(1.dp).background(Color(0xFF174CB8)))
                }
            }

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .background(Color(0xFFF7FBFF))
                    .padding(horizontal = 26.dp, vertical = 16.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Spacer(Modifier.height(1.dp))
                OutlinedTextField(
                        value = email,
                        onValueChange = {
                            email = it
                            phoneNumber = it.trim()
                            otpSent = false
                            verificationId = null
                            otpCode = ""
                            errorMessage = null
                        },
                        modifier = Modifier.fillMaxWidth().height(60.dp).testTag("email_login_field"),
                        label = { Text("Mobile Number Or Email") },
                        leadingIcon = { Text("✉", color = Color(0xFF174CB8), fontSize = 20.sp) },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text),
                        shape = RoundedCornerShape(20.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = Color(0xFF9EACC5),
                            unfocusedBorderColor = Color(0xFFB5C1D4),
                            focusedLabelColor = Color(0xFF52658B),
                            unfocusedLabelColor = Color(0xFF65748B)
                        )
                    )
                    if (loginMethod == "email") {
                    Spacer(Modifier.height(2.dp))
                    OutlinedTextField(
                        value = password,
                        onValueChange = { password = it },
                        modifier = Modifier.fillMaxWidth().height(60.dp).testTag("email_password_field"),
                        label = { Text("Password") },
                        leadingIcon = { Text("▣", color = Color(0xFF174CB8), fontSize = 19.sp) },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        visualTransformation = if (showPassword) androidx.compose.ui.text.input.VisualTransformation.None else androidx.compose.ui.text.input.PasswordVisualTransformation(),
                        trailingIcon = {
                            Text(
                                if (showPassword) "◉" else "⊘",
                                modifier = Modifier.clickable { showPassword = !showPassword },
                                color = Color(0xFF102B78),
                                fontSize = 20.sp
                            )
                        },
                        shape = RoundedCornerShape(20.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = Color(0xFF9EACC5),
                            unfocusedBorderColor = Color(0xFFB5C1D4),
                            focusedLabelColor = Color(0xFF52658B),
                            unfocusedLabelColor = Color(0xFF65748B)
                        )
                    )
                    if (!isCreatingAccount && loginMethod == "email") Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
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
                            modifier = Modifier.height(32.dp).testTag("forgot_password_button")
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
                        shape = RoundedCornerShape(40.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF0649D8))
                    ) { Text(if (isLoading) "Please wait..." else if (isCreatingAccount) "Create Account" else "Log In", color = Color.White) }
                    } else {
                    if (otpSent) {
                        Spacer(Modifier.height(1.dp))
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
                    Spacer(Modifier.height(4.dp))
                    Button(
                        onClick = {
                            val activity = (hostActivity ?: context.findActivity()) as? Activity
                            val rawPhone = phoneNumber.filter { it.isDigit() || it == '+' }
                            val normalizedPhone = normalizeSocialBariPhone(rawPhone, countryIso)
                            if (normalizedPhone == null) {
                                errorMessage = "Enter a valid mobile number for the detected country."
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
                                    .setPhoneNumber(normalizedPhone)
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
                        modifier = Modifier.fillMaxWidth().height(48.dp).testTag("phone_otp_action"),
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
                    Spacer(Modifier.height(3.dp))
                    Text(
                        text = errorMessage!!,
                        color = if (errorMessage!!.contains("sent", ignoreCase = true)) Color(0xFF16834A) else Color(0xFFB3261E),
                        fontSize = 12.sp,
                        modifier = Modifier.fillMaxWidth(),
                        textAlign = TextAlign.Center
                    )
                }

                Spacer(Modifier.height(2.dp))
                androidx.compose.material3.TextButton(
                    onClick = { isCreatingAccount = !isCreatingAccount; errorMessage = null },
                    modifier = Modifier.height(44.dp).testTag("create_account_link")
                ) { Text(if (isCreatingAccount) "Already have an account? Login" else "Don't have Account? Create Account") }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Spacer(Modifier.weight(1f))
                    Text("OR", color = Color(0xFF7B8496), fontSize = 12.sp)
                    Spacer(Modifier.weight(1f))
                }
                Spacer(Modifier.height(2.dp))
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
                        .height(58.dp)
                        .testTag("google_sign_in_button"),
                    shape = RoundedCornerShape(40.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color.White,
                        contentColor = Color(0xFF102B78),
                        disabledContainerColor = Color(0xFFE8EFFC),
                        disabledContentColor = Color(0xFF102B78)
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
                                    .size(24.dp)
                                    .clip(RoundedCornerShape(50))
                                    .background(Color.White),
                                contentAlignment = Alignment.Center
                            ) {
                                Text("G", color = Color(0xFF4285F4), fontSize = 18.sp, fontWeight = FontWeight.Bold)
                            }
                            Spacer(Modifier.width(8.dp))
                            Text(
                                text = "Continue with Google",
                                fontSize = 16.sp,
                                lineHeight = 20.sp,
                                fontWeight = FontWeight.Medium
                            )
                        }
                    }
                }

                Spacer(Modifier.height(2.dp))
            }
        }
    }
}
