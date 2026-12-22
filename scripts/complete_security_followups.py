from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"

# Reauthentication UI is deferred until its Compose scope and Activity host are wired safely.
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
# The base project already protects updatePrivacyPreferences and deleteOwnAccount
# with requireRecentGoogleReauthentication(). Do not parse Kotlin function
# boundaries here: source variants use different method names/order.
if "requireRecentGoogleReauthentication()" not in s:
    raise SystemExit("Recent Google reauthentication guard missing from repository")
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
                                db.collection("blocks").document("${viewerUid}_${userId}").get().await().exists()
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
