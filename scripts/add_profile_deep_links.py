#!/usr/bin/env python3
from pathlib import Path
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
if "private val profileOpenRequest" not in s:
    anchor = """    private val chatOpenRequest = mutableStateOf<Pair<String, Long>?>(null)

    private var chatOpenSequence = 0L
"""
    replacement = """    private val chatOpenRequest = mutableStateOf<Pair<String, Long>?>(null)
    private val profileOpenRequest = mutableStateOf<Pair<String, Long>?>(null)

    private var chatOpenSequence = 0L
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
    if anchor not in s:
        raise SystemExit("MainActivity deep-link state anchor missing")
    s = s.replace(anchor, replacement, 1)
    s = s.replace("""        captureChatOpenIntent(intent)
    }
    override fun onCreate""", """        captureChatOpenIntent(intent)
        captureProfileOpenIntent(intent)
    }
    override fun onCreate""", 1)
    s = s.replace("""        captureChatOpenIntent(intent)
        window.setSoftInputMode""", """        captureChatOpenIntent(intent)
        captureProfileOpenIntent(intent)
        window.setSoftInputMode""", 1)
    s = s.replace("""                    chatOpenRequest = chatOpenRequest.value
                )""", """                    chatOpenRequest = chatOpenRequest.value,
                    profileOpenRequest = profileOpenRequest.value
                )""", 1)

if "profileOpenRequest: Pair<String, Long>? = null" not in s:
    s = s.replace("""    chatOpenRequest: Pair<String, Long>? = null,
    auth: FirebaseAuth""", """    chatOpenRequest: Pair<String, Long>? = null,
    profileOpenRequest: Pair<String, Long>? = null,
    auth: FirebaseAuth""", 1)
    s = s.replace("""                onClearSearchHistory = onClearSearchHistory,
                chatOpenRequest = chatOpenRequest
            )""", """                onClearSearchHistory = onClearSearchHistory,
                chatOpenRequest = chatOpenRequest,
                profileOpenRequest = profileOpenRequest
            )""", 1)
    s = s.replace("""    chatOpenRequest: Pair<String, Long>?,
    sessionViewModel""", """    chatOpenRequest: Pair<String, Long>?,
    profileOpenRequest: Pair<String, Long>?,
    sessionViewModel""", 1)
    s = s.replace("""                    chatOpenRequest = chatOpenRequest
                )""", """                    chatOpenRequest = chatOpenRequest,
                    profileOpenRequest = profileOpenRequest
                )""", 1)
    s = s.replace("""    chatOpenRequest: Pair<String, Long>?
) {
    val navController""", """    chatOpenRequest: Pair<String, Long>?,
    profileOpenRequest: Pair<String, Long>?
) {
    val navController""", 1)
    s = s.replace("""    val backStackEntry by navController.currentBackStackEntryAsState()""", """    LaunchedEffect(profileOpenRequest?.second) {
        val userId = profileOpenRequest?.first
        if (!userId.isNullOrBlank()) {
            if (userId == profile.userId) navController.navigate(SocialBariRoutes.PROFILE) {
                launchSingleTop = true
            } else navController.navigate(SocialBariRoutes.userProfileRoute(userId)) {
                launchSingleTop = true
            }
        }
    }
    val backStackEntry by navController.currentBackStackEntryAsState()""", 1)

if "profileOpenRequest = profileOpenRequest" not in s:
    s = s.replace("""                onClearSearchHistory = onClearSearchHistory,
                chatOpenRequest = chatOpenRequest
            )""", """                onClearSearchHistory = onClearSearchHistory,
                chatOpenRequest = chatOpenRequest,
                profileOpenRequest = profileOpenRequest
            )""", 1)

main.write_text(s, encoding="utf-8")

p = profile.read_text(encoding="utf-8")
p = p.replace(
    """val payload = "SOCIAL-BARI PROFILE\\nName: ${profile.fullName}\\nUsername: @${profile.username}\\nProfile ID: ${stableSocialBariProfileId(profile.userId)}" """.rstrip(),
    """val payload = "socialbari://profile/${profile.userId}" """
)
p = p.replace(
    'Text("Scan to read this Social-Bari profile identity.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)',
    'Text("Scan to open this profile in Social-Bari.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)'
)
profile.write_text(p, encoding="utf-8")

if 'android:scheme="socialbari" android:host="profile"' not in m:
    raise SystemExit("Profile deep-link manifest verification failed")
if "captureProfileOpenIntent" not in s or "profileOpenRequest: Pair<String, Long>?" not in s:
    raise SystemExit("Profile deep-link intent/navigation wiring verification failed")
if 'socialbari://profile/${profile.userId}' not in p:
    raise SystemExit("Profile QR deep-link payload verification failed")
print("Added Social-Bari profile deep links and QR-to-profile navigation.")
