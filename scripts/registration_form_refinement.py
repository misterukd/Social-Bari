from pathlib import Path
import sys

java = Path(sys.argv[1])
auth = java / "ui/auth/AuthScreen.kt"
s = auth.read_text()

def add_import(value):
    global s
    if value in s:
        return
    package_end = s.find("\n")
    if package_end < 0:
        raise SystemExit("AuthScreen package declaration missing")
    s = s[:package_end + 1] + value + "\n" + s[package_end + 1:]

add_import("import androidx.compose.material3.Checkbox")
add_import("import androidx.compose.material3.FilterChip")

# Registration-only state. Login and Google/OTP entry points remain unchanged.
state_anchor = '    var lastName by rememberSaveable { mutableStateOf("") }'
state_block = '''
    var birthDay by rememberSaveable { mutableStateOf("") }
    var birthMonth by rememberSaveable { mutableStateOf("") }
    var birthYear by rememberSaveable { mutableStateOf("") }
    var registrationGender by rememberSaveable { mutableStateOf("Female") }
    var termsAccepted by rememberSaveable { mutableStateOf(false) }
    var privacyAccepted by rememberSaveable { mutableStateOf(false) }
    val registrationDetailsValid =
        birthDay.toIntOrNull()?.let { it in 1..31 } == true &&
        birthMonth.toIntOrNull()?.let { it in 1..12 } == true &&
        birthYear.toIntOrNull()?.let { it in 1900..2026 } == true &&
        termsAccepted && privacyAccepted
'''
if "var birthDay by rememberSaveable" not in s:
    if state_anchor not in s:
        raise SystemExit("AuthScreen registration state anchor missing")
    s = s.replace(state_anchor, state_anchor + "\n" + state_block.strip("\n"), 1)

start = s.find("                if (isCreatingAccount) {")
end_marker = "                OutlinedTextField(\n                        value = email,"
end = s.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("AuthScreen registration form insertion point missing")

form = '''
                if (isCreatingAccount) {
                    Text(
                        "Create a new account",
                        modifier = Modifier.fillMaxWidth(),
                        fontSize = 23.sp,
                        fontWeight = FontWeight.Bold,
                        color = Color(0xFF1C1E21),
                        textAlign = TextAlign.Start
                    )
                    Text(
                        "It's quick and easy.",
                        modifier = Modifier.fillMaxWidth(),
                        fontSize = 14.sp,
                        color = Color(0xFF65676B),
                        textAlign = TextAlign.Start
                    )
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedTextField(
                            value = firstName,
                            onValueChange = { firstName = it.take(50); errorMessage = null },
                            modifier = Modifier.weight(1f).height(56.dp).testTag("registration_first_name"),
                            label = { Text("First name") },
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text),
                            shape = RoundedCornerShape(8.dp)
                        )
                        OutlinedTextField(
                            value = lastName,
                            onValueChange = { lastName = it.take(50); errorMessage = null },
                            modifier = Modifier.weight(1f).height(56.dp).testTag("registration_last_name"),
                            label = { Text("Last name") },
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text),
                            shape = RoundedCornerShape(8.dp)
                        )
                    }
                    Spacer(Modifier.height(4.dp))
                    Text("Date of birth", modifier = Modifier.fillMaxWidth(), fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Color(0xFF65676B))
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        OutlinedTextField(
                            value = birthDay,
                            onValueChange = { birthDay = it.filter(Char::isDigit).take(2) },
                            modifier = Modifier.weight(1f).height(56.dp).testTag("registration_birth_day"),
                            label = { Text("Day") }, singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            shape = RoundedCornerShape(8.dp)
                        )
                        OutlinedTextField(
                            value = birthMonth,
                            onValueChange = { birthMonth = it.filter(Char::isDigit).take(2) },
                            modifier = Modifier.weight(1f).height(56.dp).testTag("registration_birth_month"),
                            label = { Text("Month") }, singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            shape = RoundedCornerShape(8.dp)
                        )
                        OutlinedTextField(
                            value = birthYear,
                            onValueChange = { birthYear = it.filter(Char::isDigit).take(4) },
                            modifier = Modifier.weight(1.4f).height(56.dp).testTag("registration_birth_year"),
                            label = { Text("Year") }, singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            shape = RoundedCornerShape(8.dp)
                        )
                    }
                    Spacer(Modifier.height(4.dp))
                    Text("Gender", modifier = Modifier.fillMaxWidth(), fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Color(0xFF65676B))
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        listOf("Female", "Male", "Custom").forEach { option ->
                            FilterChip(
                                selected = registrationGender == option,
                                onClick = { registrationGender = option },
                                label = { Text(option) }
                            )
                        }
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = termsAccepted, onCheckedChange = { termsAccepted = it }, modifier = Modifier.testTag("registration_terms_checkbox"))
                        Text("I agree to the Terms & Conditions", fontSize = 12.sp, color = Color(0xFF65676B))
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = privacyAccepted, onCheckedChange = { privacyAccepted = it }, modifier = Modifier.testTag("registration_privacy_checkbox"))
                        Text("I accept the Privacy Policy", fontSize = 12.sp, color = Color(0xFF65676B))
                    }
                    Spacer(Modifier.height(4.dp))
                }
'''
s = s[:start] + form + s[end:]

# Enforce all visible Facebook-style registration details before either email or phone signup.
s = s.replace(
    'if (isCreatingAccount && (firstName.isBlank() || lastName.isBlank())) {',
    'if (isCreatingAccount && (firstName.isBlank() || lastName.isBlank() || !registrationDetailsValid)) {',
    2
)
s = s.replace(
    '"Enter your first name and last name."',
    '"Complete your name, date of birth, gender and consent choices."',
    2
)
# Match the requested Facebook wording only in registration mode.
s = s.replace(
    'Text(if (isLoading) "Please wait..." else if (isCreatingAccount) "Create Account" else "Log In", color = Color.White)',
    'Text(if (isLoading) "Please wait..." else if (isCreatingAccount) "Sign Up" else "Log In", color = Color.White)'
)
s = s.replace(
    "Text(if (isCreatingAccount) \"Already have an account? Login\" else \"Don't have Account? Create Account\")",
    'Text(if (isCreatingAccount) "Already have an account? Log in" else "Don\\'t have an account? Create account")'
)

required = [
    'Text("Create a new account"',
    'testTag("registration_first_name")',
    'testTag("registration_last_name")',
    'testTag("registration_birth_day")',
    'testTag("registration_birth_month")',
    'testTag("registration_birth_year")',
    'FilterChip(',
    'registration_terms_checkbox',
    'registration_privacy_checkbox',
    '"Sign Up"',
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("Facebook-style registration form verification failed: " + ", ".join(missing))
auth.write_text(s)
print("Facebook-style account registration screen applied: name row, DOB, gender, consent, Sign Up; login and existing auth callbacks retained.")
