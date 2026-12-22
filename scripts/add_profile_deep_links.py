#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
manifest = root / "app/src/main/AndroidManifest.xml"
main = root / "app/src/main/java/com/example/MainActivity.kt"
profile = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"

m = manifest.read_text(encoding="utf-8")
launcher = """            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>"""
link_filter = """
            <intent-filter android:autoVerify="false">
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="socialbari" android:host="profile" />
            </intent-filter>"""
if 'android:scheme="socialbari" android:host="profile"' not in m:
    if launcher not in m:
        raise SystemExit("Launcher manifest intent-filter anchor missing")
    m = m.replace(launcher, launcher + link_filter, 1)
manifest.write_text(m, encoding="utf-8")

s = main.read_text(encoding="utf-8")
if "import android.content.Intent" not in s:
    s = s.replace("package com.example\n", "package com.example\n\nimport android.content.Intent\n", 1)
if "import androidx.compose.runtime.mutableStateOf" not in s:
    s = s.replace(
        "import androidx.compose.runtime.LaunchedEffect\n",
        "import androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.mutableStateOf\n",
        1,
    )

if "private val profileOpenRequest" not in s:
    state = """    private val profileOpenRequest = mutableStateOf<Pair<String, Long>?>(null)
    private var profileOpenSequence = 0L

    private fun captureProfileOpenIntent(source: Intent?) {
        val uri = source?.data
        val userId = source?.getStringExtra("profileUserId")?.takeIf { it.isNotBlank() }
            ?: uri?.takeIf { it.scheme == "socialbari" && it.host == "profile" }
                ?.lastPathSegment?.takeIf { it.isNotBlank() }
            ?: return
        profileOpenSequence += 1L
        profileOpenRequest.value = userId to profileOpenSequence
    }

"""
    marker = "    override fun onCreate(savedInstanceState: Bundle?) {"
    if marker not in s:
        raise SystemExit("MainActivity onCreate anchor missing")
    s = s.replace(marker, state + marker, 1)
if "override fun onNewIntent(intent: Intent)" not in s:
    marker = "    override fun onCreate(savedInstanceState: Bundle?) {"
    onnew = """    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        captureProfileOpenIntent(intent)
    }

"""
    s = s.replace(marker, onnew + marker, 1)
on_create = s.index("    override fun onCreate(savedInstanceState: Bundle?) {")
if "captureProfileOpenIntent(intent)" not in s[on_create:]:
    s = s.replace(
        "        super.onCreate(savedInstanceState)\n        enableEdgeToEdge()",
        "        super.onCreate(savedInstanceState)\n        captureProfileOpenIntent(intent)\n        enableEdgeToEdge()",
        1,
    )

# MainActivity -> SocialBariRoot
if "profileOpenRequest = profileOpenRequest.value" not in s:
    if "chatOpenRequest = chatOpenRequest.value" in s:
        s = s.replace(
            "chatOpenRequest = chatOpenRequest.value",
            "chatOpenRequest = chatOpenRequest.value,\n                    profileOpenRequest = profileOpenRequest.value",
            1,
        )
    else:
        pat = r"(onClearSearchHistory = \{ scope\.launch \{ prefsRepository\.clearSearchHistory\(\) \} \})"
        s, n = re.subn(pat, r"\1,\n                    profileOpenRequest = profileOpenRequest.value", s, count=1)
        if n != 1:
            raise SystemExit("SocialBariRoot call anchor missing")

# SocialBariRoot signature
if "profileOpenRequest: Pair<String, Long>? = null" not in s:
    s, n = re.subn(
        r"(onClearSearchHistory: \(\) -> Unit,\n)(\s*)(auth: FirebaseAuth|auth: Firebase\.auth)",
        r"\1\2profileOpenRequest: Pair<String, Long>? = null,\n\2\3",
        s, count=1,
    )
    if n != 1:
        raise SystemExit("SocialBariRoot signature anchor missing")

# SocialBariRoot -> AuthenticatedSessionHost
if "profileOpenRequest = profileOpenRequest" not in s:
    pat = r"(onClearSearchHistory = onClearSearchHistory)(,?)(\n\s*\))"
    s, n = re.subn(pat, r"\1,\n                profileOpenRequest = profileOpenRequest\3", s, count=1)
    if n != 1:
        raise SystemExit("AuthenticatedSessionHost call anchor missing")

# AuthenticatedSessionHost signature
if "profileOpenRequest: Pair<String, Long>?" not in s[s.find("private fun AuthenticatedSessionHost"):s.find("private fun AuthenticatedSessionHost")+1500]:
    pat = r"(private fun AuthenticatedSessionHost\([\s\S]*?onClearSearchHistory: \(\) -> Unit)(\n\))"
    s, n = re.subn(pat, r"\1,\n    profileOpenRequest: Pair<String, Long>?\2", s, count=1)
    if n != 1:
        raise SystemExit("AuthenticatedSessionHost signature anchor missing")

# AuthenticatedSessionHost -> SocialBariAppShell
if "profileOpenRequest = profileOpenRequest" not in s[s.find("SocialBariAppShell("):s.find("SocialBariAppShell(")+1200]:
    s, n = re.subn(
        r"(onSignOut = performSignOut)(,?)(\n\s*\))",
        r"\1,\n                    profileOpenRequest = profileOpenRequest\3",
        s, count=1,
    )
    if n != 1:
        raise SystemExit("SocialBariAppShell call anchor missing")

# SocialBariAppShell signature
start = s.find("fun SocialBariAppShell(")
end = s.find(") {", start)
sig = s[start:end]
if "profileOpenRequest: Pair<String, Long>?" not in sig:
    s, n = re.subn(
        r"(fun SocialBariAppShell\([\s\S]*?onSignOut: \(\) -> Unit)(,?)(\n\))",
        r"\1,\n    profileOpenRequest: Pair<String, Long>?\3",
        s, count=1,
    )
    if n != 1:
        raise SystemExit("SocialBariAppShell signature anchor missing")

if "LaunchedEffect(profileOpenRequest?.second)" not in s:
    anchor = "    val backStackEntry by navController.currentBackStackEntryAsState()"
    effect = """    LaunchedEffect(profileOpenRequest?.second) {
        val userId = profileOpenRequest?.first
        if (!userId.isNullOrBlank()) {
            if (userId == profile.userId) navController.navigate(SocialBariRoutes.PROFILE) {
                launchSingleTop = true
            } else navController.navigate(SocialBariRoutes.userProfileRoute(userId)) {
                launchSingleTop = true
            }
        }
    }
"""
    if anchor not in s:
        raise SystemExit("NavController anchor missing")
    s = s.replace(anchor, anchor + "\n" + effect, 1)

main.write_text(s, encoding="utf-8")

p = profile.read_text(encoding="utf-8")
p = p.replace(
    'val payload = "SOCIAL-BARI PROFILE\\nName: ${profile.fullName}\\nUsername: @${profile.username}\\nProfile ID: ${stableSocialBariProfileId(profile.userId)}"',
    'val payload = "socialbari://profile/${profile.userId}"',
)
p = p.replace(
    'Scan to read this Social-Bari profile identity.',
    'Scan to open this profile in Social-Bari.',
)
profile.write_text(p, encoding="utf-8")

if 'android:scheme="socialbari" android:host="profile"' not in m:
    raise SystemExit("Profile deep-link manifest verification failed")
if "captureProfileOpenIntent" not in s or "profileOpenRequest: Pair<String, Long>?" not in s:
    raise SystemExit("Profile deep-link intent/navigation wiring verification failed")
if 'socialbari://profile/${profile.userId}' not in p:
    raise SystemExit("Profile QR deep-link payload verification failed")
print("Added Social-Bari profile deep links and QR-to-profile navigation.")
