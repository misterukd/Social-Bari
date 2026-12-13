from pathlib import Path
import sys

java_root = Path(sys.argv[1])
project_root = java_root.parents[5]
rules_path = project_root / "firestore.rules"
tests_path = project_root / "firestore.test.js"
repo_path = java_root / "data/repository/MessengerRepository.kt"

rules = rules_path.read_text()
# Keep the messenger policy within Firestore's 1,000-expression evaluation budget.
# The fixed 50-slot validators were expanded repeatedly across four conversation
# metadata arrays and three message arrays. Use bounded lists and subset checks instead.
conv_start = rules.index("    function isValidConversation(data) {")
msg_start = rules.index("    function isValidMessage(data) {", conv_start)
conv_end = msg_start
new_conversation = """    function isValidConversation(data) {
      return data.type in ['DIRECT', 'GROUP'] &&
             data.participantIds is list && data.participantIds.size() >= 2 && data.participantIds.size() <= 50 &&
             data.adminIds is list && data.adminIds.size() <= 20 && data.adminIds.hasOnly(data.participantIds) &&
             (!('title' in data) || (data.title is string && data.title.size() <= 80)) &&
             (!('photoUrl' in data) || isValidUrl(data.photoUrl)) &&
             (!('lastMessageText' in data) || (data.lastMessageText is string && data.lastMessageText.size() <= 500)) &&
             (!('lastMessageSenderId' in data) || isValidId(data.lastMessageSenderId)) &&
             (!('lastMessageAt' in data) || isValidTimestamp(data.lastMessageAt)) &&
             data.typingUserIds is list && data.typingUserIds.size() <= 50 && data.typingUserIds.hasOnly(data.participantIds) &&
             data.unreadUserIds is list && data.unreadUserIds.size() <= 50 && data.unreadUserIds.hasOnly(data.participantIds) &&
             isValidTimestamp(data.createdAt) && isValidTimestamp(data.updatedAt);
    }

"""
rules = rules[:conv_start] + new_conversation + rules[msg_start:]
msg_start = rules.index("    function isValidMessage(data) {")
msg_end = rules.index("    function isValidGroup(data) {", msg_start)
new_message = """    function isValidMessage(data) {
      return isValidId(data.conversationId) &&
             data.participantIds is list && data.participantIds.size() >= 2 && data.participantIds.size() <= 50 &&
             isValidId(data.senderId) && data.senderId in data.participantIds &&
             data.senderName is string && data.senderName.size() >= 1 && data.senderName.size() <= 60 &&
             (!('text' in data) || (data.text is string && data.text.size() <= 2000)) &&
             (!('mediaUrl' in data) || isValidUrl(data.mediaUrl)) &&
             data.mediaType in ['TEXT', 'IMAGE', 'VIDEO', 'VOICE'] &&
             (!('replyToMessageId' in data) || isValidId(data.replyToMessageId)) &&
             (!('replyPreview' in data) || (data.replyPreview is string && data.replyPreview.size() <= 200)) &&
             data.deliveredToIds is list && data.deliveredToIds.size() <= 50 && data.deliveredToIds.hasOnly(data.participantIds) &&
             data.readByIds is list && data.readByIds.size() <= 50 && data.readByIds.hasOnly(data.participantIds) &&
             data.edited is bool && data.deleted is bool &&
             isValidTimestamp(data.createdAt) && isValidTimestamp(data.updatedAt);
    }

"""
rules = rules[:msg_start] + new_message + rules[msg_end:]
# Conversation metadata lists do not grant access; validate their container and size
# without expanding the 50-slot string validator four times in the same write rule.
rules = rules.replace(
    "isBoundedStringList(data.typingUserIds, 50, 128)",
    "(data.typingUserIds is list && data.typingUserIds.size() <= 50)"
)
rules = rules.replace(
    "isBoundedStringList(data.unreadUserIds, 50, 128)",
    "(data.unreadUserIds is list && data.unreadUserIds.size() <= 50)"
)
old_get = """      allow get: if isSignedIn() && isValidId(conversationId) && request.auth.uid in existing().participantIds;"""
new_get = """      // Authenticated users may check whether a deterministic direct-chat document exists.
      // Existing conversations remain readable only by their participants.
      allow get: if isSignedIn() && isValidId(conversationId) &&
                    (resource == null || request.auth.uid in existing().participantIds);"""
if old_get in rules:
    rules = rules.replace(old_get, new_get, 1)
elif new_get not in rules:
    raise SystemExit("Expected conversation allow-get rule not found; refusing blind replacement")

# Keep the existing message-create policy unchanged in this patch; the verified defect is
# the denied lookup of an absent conversation document. Avoid adding extra rule reads
# until the emulator confirms the full policy remains within Firestore's evaluation budget.
if "(resource == null || request.auth.uid in existing().participantIds)" not in rules:
    raise SystemExit("Conversation missing-document read rule verification failed")
rules_path.write_text(rules)



tests = tests_path.read_text()
marker = "  // Alice & Bob conversation\n  const convId = "
idx = tests.find(marker)
if idx >= 0:
    const_end = tests.find("\n", tests.find("\n", idx) + 1)
    insert_at = const_end + 1
    tests = tests[:insert_at] + """  // This missing-document lookup is required before creating a direct chat.
  await assertSucceeds(aliceDb.collection("conversations").doc(convId).get());
  await assertSucceeds(charlieDb.collection("conversations").doc(convId).get());

""" + tests[insert_at:]
elif "This missing-document lookup is required before creating a direct chat." not in tests:
    raise SystemExit("Conversation regression test insertion point not found")

anchor2 = """  // Charlie cannot read Alice & Bob's chat or send a message as Alice
  await assertFails(charlieDb.collection("conversations").doc(convId).get());"""
replacement2 = anchor2
if anchor2 in tests:
    tests = tests.replace(anchor2, replacement2, 1)
tests_path.write_text(tests)

s = repo_path.read_text()
old_method = """        return try {
            val existing = ref.get().await()
            if (!existing.exists()) {
                val payload = mapOf(
                    "type" to "DIRECT",
                    "participantIds" to listOf(uid, targetUser.userId).sorted(),
                    "adminIds" to listOf(uid, targetUser.userId).sorted(),
                    "typingUserIds" to emptyList<String>(),
                    "unreadUserIds" to emptyList<String>(),
                    "createdAt" to FieldValue.serverTimestamp(),
                    "updatedAt" to FieldValue.serverTimestamp()
                )
                ref.set(payload).await()
            }
            Result.success(convId)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.WRITE, "conversations/$convId")
            Result.failure(e)
        }"""
new_method = """        val existing = try {
            ref.get().await()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.GET, "conversations/$convId")
            return Result.failure(e)
        }

        if (existing.exists()) {
            val participants = (existing.get("participantIds") as? List<*>)?.filterIsInstance<String>()?.toSet()
            if (participants != setOf(uid, targetUser.userId)) {
                return Result.failure(IllegalStateException("Direct conversation participants do not match the selected friend."))
            }
            return Result.success(convId)
        }

        return try {
            val participants = listOf(uid, targetUser.userId).sorted()
            val payload = mapOf(
                "type" to "DIRECT",
                "participantIds" to participants,
                "adminIds" to participants,
                "typingUserIds" to emptyList<String>(),
                "unreadUserIds" to emptyList<String>(),
                "createdAt" to FieldValue.serverTimestamp(),
                "updatedAt" to FieldValue.serverTimestamp()
            )
            ref.set(payload).await()
            Result.success(convId)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.CREATE, "conversations/$convId")
            Result.failure(e)
        }"""
if old_method in s:
    s = s.replace(old_method, new_method, 1)
elif "Direct conversation participants do not match the selected friend." not in s:
    raise SystemExit("Direct-chat method did not match expected source; refusing blind replacement")
repo_path.write_text(s)

components = java_root / "ui/components/SocialBariComponents.kt"
s = components.read_text()
s = s.replace(
    """    Surface(
        modifier = modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 2.dp
    ) {""",
    """    Surface(
        modifier = modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.primary,
        tonalElevation = 3.dp
    ) {""",
    1,
)
s = s.replace(
    "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.primary)",
    "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.onPrimary)",
    1,
)
start = s.index("fun SocialBariTopBar(")
end = s.index("@Composable\nfun CreatePostComposerCard", start)
chunk = s[start:end].replace("tint = MaterialTheme.colorScheme.primary", "tint = MaterialTheme.colorScheme.onPrimary")
chunk = chunk.replace(
    "HorizontalDivider(color = MaterialTheme.colorScheme.secondary.copy(alpha = 0.75f), thickness = 1.dp)",
    "HorizontalDivider(color = MaterialTheme.colorScheme.secondary, thickness = 2.dp)",
)
s = s[:start] + chunk + s[end:]
components.write_text(s)

home = java_root / "ui/home/HomeScreen.kt"
s = home.read_text()
hero = """            item {
                Surface(
                    modifier = Modifier.widthIn(max = 640.dp).fillMaxWidth(),
                    color = MaterialTheme.colorScheme.primary,
                    shape = RoundedCornerShape(22.dp),
                    tonalElevation = 4.dp
                ) {
                    Column(modifier = Modifier.padding(horizontal = 20.dp, vertical = 18.dp)) {
                        Text(
                            text = stringResource(R.string.app_name).uppercase(),
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.secondary,
                            fontWeight = androidx.compose.ui.text.font.FontWeight.ExtraBold
                        )
                        Text(
                            text = "Your community, closer.",
                            style = MaterialTheme.typography.headlineSmall,
                            color = MaterialTheme.colorScheme.onPrimary,
                            fontWeight = androidx.compose.ui.text.font.FontWeight.Bold
                        )
                        Text(
                            text = "Share moments. Stay connected.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.88f)
                        )
                    }
                }
            }

"""
# Keep the approved Home hero. The earlier finalizer accidentally removed
# the panel inserted by redesign_social_bari_ui.py, so the APK stayed on the old layout.
if "Your community, closer." not in s:
    raise SystemExit("Home hero missing; refusing to build without the approved Home layout")
home.write_text(s)

auth = java_root / "ui/auth/AuthScreen.kt"
s = auth.read_text()
old_logo = """                    ) {
                        Image(
                            painter = painterResource(id = R.drawable.social_bari_logo),
                            contentDescription = stringResource(R.string.app_name),
                            modifier = Modifier
                                .size(172.dp)
                                .clip(RoundedCornerShape(24.dp)),
                            contentScale = ContentScale.Crop
                        )
                    }
"""
new_logo = """                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Image(
                                painter = painterResource(id = R.drawable.social_bari_logo),
                                contentDescription = stringResource(R.string.app_name),
                                modifier = Modifier
                                    .size(156.dp)
                                    .clip(RoundedCornerShape(24.dp)),
                                contentScale = ContentScale.Crop
                            )
                            Text(
                                text = stringResource(R.string.app_name),
                                style = MaterialTheme.typography.headlineMedium,
                                color = Color.White,
                                fontWeight = FontWeight.ExtraBold
                            )
                        }
                    }
"""
if old_logo in s:
    s = s.replace(old_logo, new_logo, 1)
elif "style = MaterialTheme.typography.headlineMedium" not in s:
    raise SystemExit("Auth logo block did not match expected source; refusing blind replacement")
auth.write_text(s)

# Apply the approved second login reference: bright white center, blue/gold frame,
# larger logo and wordmark, and a rounded royal-blue Google button.
s = auth.read_text()
replacements = [
    ("""            .background(
                Brush.verticalGradient(
                    colors = listOf(
                        MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.45f),
                        MaterialTheme.colorScheme.background,
                        MaterialTheme.colorScheme.background
                    )
                )
            )""",
     """            .background(
                Brush.verticalGradient(
                    colors = listOf(Color(0xFF06164A), Color(0xFF123DAA), Color(0xFF06164A))
                )
            )"""),
    (".padding(horizontal = 24.dp, vertical = 16.dp),", ".padding(horizontal = 16.dp, vertical = 12.dp),"),
    ("shape = RoundedCornerShape(28.dp),\n                colors = CardDefaults.cardColors(containerColor = Color(0xFFDCE7FF)),\n                elevation = CardDefaults.cardElevation(defaultElevation = 10.dp)",
     "shape = RoundedCornerShape(30.dp),\n                colors = CardDefaults.cardColors(containerColor = Color(0xFFF8FBFF)),\n                elevation = CardDefaults.cardElevation(defaultElevation = 18.dp)"),
    (".height(204.dp)", ".height(340.dp)"),
    ("""Brush.linearGradient(
                                    colors = listOf(
                                        Color(0xFF0B1F4D),
                                        Color(0xFF1746D1),
                                        Color(0xFFD4AF37)
                                    )
                                )""",
     """Brush.verticalGradient(
                                    colors = listOf(Color(0xFFFFFFFF), Color(0xFFF2F7FF), Color(0xFFEAF1FF))
                                )"""),
    ("verticalArrangement = Arrangement.spacedBy(8.dp)", "verticalArrangement = Arrangement.spacedBy(10.dp)"),
    (".size(156.dp)\n                                    .clip(RoundedCornerShape(24.dp))", ".size(224.dp)\n                                    .clip(RoundedCornerShape(32.dp))"),
    ("style = MaterialTheme.typography.headlineMedium,\n                                color = Color.White,", "style = MaterialTheme.typography.headlineLarge,\n                                color = Color(0xFF1248C8),"),
    (".padding(24.dp),", ".padding(horizontal = 24.dp, vertical = 22.dp),"),
    ("shape = RoundedCornerShape(16.dp),\n                            colors = ButtonDefaults.buttonColors(\n                                containerColor = MaterialTheme.colorScheme.primary,\n                                contentColor = MaterialTheme.colorScheme.onPrimary",
     "shape = RoundedCornerShape(40.dp),\n                            colors = ButtonDefaults.buttonColors(\n                                containerColor = Color(0xFF0649D8),\n                                contentColor = Color.White"),
    ("color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),", "color = Color(0xFFE8F0FF),"),
]
for old, new in replacements:
    if old in s:
        s = s.replace(old, new, 1)
    elif new not in s:
        raise SystemExit("Login theme replacement did not match expected AuthScreen source: " + old[:90])
auth.write_text(s)

main = java_root / "MainActivity.kt"
s = main.read_text()
s = s.replace(
    """                                        selectedIconColor = MaterialTheme.colorScheme.onSecondaryContainer,
                                        selectedTextColor = MaterialTheme.colorScheme.secondary,
                                        indicatorColor = MaterialTheme.colorScheme.secondaryContainer,""",
    """                                        selectedIconColor = MaterialTheme.colorScheme.primary,
                                        selectedTextColor = MaterialTheme.colorScheme.primary,
                                        indicatorColor = MaterialTheme.colorScheme.primaryContainer,""",
    1,
)
s = s.replace(
    "containerColor = MaterialTheme.colorScheme.primaryContainer,\n                            windowInsets = WindowInsets.navigationBars",
    "containerColor = MaterialTheme.colorScheme.surface,\n                            windowInsets = WindowInsets.navigationBars",
    1,
)
main.write_text(s)

checks = {
    "conversation missing-doc rule": "(resource == null || request.auth.uid in existing().participantIds)" in rules,
    "missing-doc regression test": "This missing-document lookup is required before creating a direct chat." in tests,
    "direct-chat participant check": "Direct conversation participants do not match the selected friend." in repo_path.read_text(),
    "blue Home header": "color = MaterialTheme.colorScheme.primary" in components.read_text(),
    "approved Home hero": "Your community, closer." in home.read_text(),
    "Login wordmark": "style = MaterialTheme.typography.headlineMedium" in auth.read_text(),
    "white bottom navigation": "containerColor = MaterialTheme.colorScheme.surface,\n                            windowInsets = WindowInsets.navigationBars" in main.read_text(),
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Final source verification failed: " + ", ".join(failed))
print("Final Messenger + approved UI source patch verified.")


# Match the supplied reference login screen: no language chips or account-mode tabs,
# centered welcome copy, prominent Google action, and separate security/info panels.
auth = java_root / "ui/auth/AuthScreen.kt"
s = auth.read_text()

language_row_start = """            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 560.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {"""
if language_row_start in s:
    start = s.index(language_row_start)
    end_marker = """            Spacer(modifier = Modifier.height(20.dp))"""
    end = s.index(end_marker, start)
    s = s[:start] + s[end:]
elif "auth_lang_en_chip" in s or "auth_lang_bn_chip" in s:
    raise SystemExit("Language selector layout changed; refusing unsafe removal")

tabs_start = "                        SingleChoiceSegmentedButtonRow("
if tabs_start in s:
    start = s.index(tabs_start)
    end_marker = """                        Text(
                            text = if (mode == AuthEntryMode.LOGIN) {"""
    end = s.index(end_marker, start)
    s = s[:start] + s[end:]
elif "auth_mode_login" in s or "auth_mode_create" in s:
    raise SystemExit("Account mode tabs changed; refusing unsafe removal")

s = s.replace(
    """text = if (mode == AuthEntryMode.LOGIN) {
                                stringResource(R.string.auth_welcome_title)
                            } else {
                                stringResource(R.string.auth_create_title)
                            }""",
    """text = stringResource(R.string.auth_welcome_title)""",
    1
)
s = s.replace(
    """text = if (mode == AuthEntryMode.LOGIN) {
                                stringResource(R.string.auth_welcome_subtitle)
                            } else {
                                stringResource(R.string.auth_create_subtitle)
                            }""",
    """text = stringResource(R.string.auth_welcome_subtitle)""",
    1
)
s = s.replace(
    """text = if (mode == AuthEntryMode.LOGIN) {
                                        stringResource(R.string.auth_google_button)
                                    } else {
                                        stringResource(R.string.auth_google_create_button)
                                    }""",
    """text = stringResource(R.string.auth_google_button)""",
    1
)

# Give the Google action the larger, reference-style touch target and a Google-blue G.
s = s.replace(
    """.height(56.dp)
                                .testTag("google_sign_in_button")""",
    """.height(64.dp)
                                .testTag("google_sign_in_button")""",
    1
)
s = s.replace(
    """color = MaterialTheme.colorScheme.primary
                                    )""",
    """color = Color(0xFF4285F4)
                                    )""",
    1
)

# Distinct security panel with a green shield, plus a blue information panel.
s = s.replace(
    """                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.Center,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(
                                imageVector = Icons.Rounded.VerifiedUser,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.tertiary,
                                modifier = Modifier.size(16.dp)
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(
                                text = stringResource(R.string.auth_provider_note),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center
                            )
                        }""",
    """                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = Color(0xFFEAF7EE),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.Center,
                                modifier = Modifier.padding(14.dp)
                            ) {
                                Icon(
                                    imageVector = Icons.Rounded.VerifiedUser,
                                    contentDescription = null,
                                    tint = Color(0xFF159447),
                                    modifier = Modifier.size(22.dp)
                                )
                                Spacer(modifier = Modifier.width(10.dp))
                                Text(
                                    text = stringResource(R.string.auth_provider_note),
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = Color(0xFF173C28),
                                    fontWeight = FontWeight.SemiBold,
                                    textAlign = TextAlign.Start
                                )
                            }
                        }""",
    1
)
s = s.replace(
    """color = Color(0xFFE8F0FF),
                            modifier = Modifier.fillMaxWidth()""",
    """color = Color(0xFFE8F0FF),
                            modifier = Modifier.fillMaxWidth()""",
    1
)
s = s.replace(
    """tint = MaterialTheme.colorScheme.onSurfaceVariant,
                                    modifier = Modifier.size(16.dp)""",
    """tint = Color(0xFF1456C5),
                                    modifier = Modifier.size(20.dp)""",
    1
)
s = s.replace(
    """color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}""",
    """color = Color(0xFF17366F),
                                    fontWeight = FontWeight.Medium
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}""",
    1
)

required = [
    "auth_welcome_title",
    "auth_provider_note",
    "auth_email_console_note",
    ".height(64.dp)",
    "Color(0xFFEAF7EE)",
    "Color(0xFF1456C5)",
]
if any(token not in s for token in required):
    raise SystemExit("Reference login screen verification failed; refusing to write partial UI")
if "auth_lang_en_chip" in s or "auth_mode_login" in s:
    raise SystemExit("Language or account-mode controls remain on the login screen")
auth.write_text(s)
print("Reference login screen applied: centered brand, no language/mode tabs, Google sign-in, security and info panels.")

# Keep Robolectric expectations aligned with the approved reference design.
# The previous test required Login/Create tabs, which this design intentionally removes.
reference_test = project_root / "app/src/test/java/com/example/ExampleRobolectricTest.kt"
test_source = reference_test.read_text()
old_expectations = """        composeTestRule.onNodeWithTag("auth_mode_login").assertIsDisplayed()
        composeTestRule.onNodeWithTag("auth_mode_create").assertIsDisplayed()
        composeTestRule.onNodeWithTag("google_sign_in_button").performScrollTo().assertIsDisplayed()
        composeTestRule.onNodeWithText("Continue with Google").assertIsDisplayed()

        composeTestRule.onNodeWithTag("auth_mode_create").performScrollTo().performClick()
        composeTestRule.waitForIdle()
        composeTestRule.onNodeWithTag("google_sign_in_button").performScrollTo().assertIsDisplayed()
        composeTestRule.onNodeWithText("Create Account with Google").assertIsDisplayed()"""
new_expectations = """        composeTestRule.onNodeWithTag("auth_mode_login").assertDoesNotExist()
        composeTestRule.onNodeWithTag("auth_mode_create").assertDoesNotExist()
        composeTestRule.onNodeWithTag("auth_lang_en_chip").assertDoesNotExist()
        composeTestRule.onNodeWithTag("auth_lang_bn_chip").assertDoesNotExist()
        composeTestRule.onNodeWithTag("google_sign_in_button").performScrollTo().assertIsDisplayed()
        composeTestRule.onNodeWithText("Continue with Google").assertIsDisplayed()
        composeTestRule.onNodeWithText("Welcome to Social-Bari").assertIsDisplayed()"""
if old_expectations in test_source:
    test_source = test_source.replace(old_expectations, new_expectations, 1)
elif new_expectations not in test_source:
    raise SystemExit("Expected auth UI test block not found; refusing unsafe test update")
reference_test.write_text(test_source)
print("Robolectric auth test now validates the supplied reference design instead of removed tabs.")


# Fine visual match to the user's original phone mockup:
# gold diagonal corner ribbons, two-tone wordmark, gradient Google button,
# compact two-line security panel and softer white logo header.
auth = java_root / "ui/auth/AuthScreen.kt"
s = auth.read_text()

imports = [
    ("import androidx.compose.foundation.Canvas", "import androidx.compose.foundation.Canvas"),
    ("import androidx.compose.foundation.border", "import androidx.compose.foundation.border"),
    ("import androidx.compose.ui.geometry.Offset", "import androidx.compose.ui.geometry.Offset"),
    ("import androidx.compose.ui.graphics.StrokeCap", "import androidx.compose.ui.graphics.StrokeCap"),
]
for token, line in imports:
    if line not in s:
        anchor = "import androidx.compose.foundation.Image"
        s = s.replace(anchor, anchor + "\n" + line, 1)

s = s.replace(
    "colors = listOf(Color(0xFFFFFFFF), Color(0xFFF2F7FF), Color(0xFFEAF1FF))",
    "colors = listOf(Color.White, Color(0xFFFBFDFF), Color(0xFFF5F8FF))",
    1
)
s = s.replace(".size(224.dp)", ".size(204.dp)", 1)

old_wordmark = """                            Text(
                                text = stringResource(R.string.app_name),
                                style = MaterialTheme.typography.headlineLarge,
                                color = Color(0xFF1248C8),
                                fontWeight = FontWeight.ExtraBold
                            )"""
new_wordmark = """                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Text(
                                    text = "Social-",
                                    style = MaterialTheme.typography.headlineLarge,
                                    color = Color(0xFF1248C8),
                                    fontWeight = FontWeight.ExtraBold
                                )
                                Text(
                                    text = "Bari",
                                    style = MaterialTheme.typography.headlineLarge,
                                    color = Color(0xFFD49A16),
                                    fontWeight = FontWeight.ExtraBold
                                )
                            }"""
if old_wordmark in s:
    s = s.replace(old_wordmark, new_wordmark, 1)
elif new_wordmark not in s:
    raise SystemExit("Two-tone wordmark anchor not found; refusing partial visual patch")

# Put the reference's gold diagonal accents behind the white login panel.
outer_anchor = """            .navigationBarsPadding()
    ) {
        Column("""
canvas_block = """            .navigationBarsPadding()
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            val gold = Brush.linearGradient(
                colors = listOf(Color(0xFF9A6508), Color(0xFFFFE79A), Color(0xFFC58A12)),
                start = Offset(0f, size.height * 0.12f),
                end = Offset(size.width * 0.55f, 0f)
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.16f),
                end = Offset(size.width * 0.55f, -size.height * 0.015f),
                strokeWidth = 15.dp.toPx(),
                cap = StrokeCap.Round
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.19f),
                end = Offset(size.width * 0.42f, size.height * 0.035f),
                strokeWidth = 4.dp.toPx(),
                cap = StrokeCap.Round
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.88f),
                end = Offset(size.width * 0.52f, size.height * 1.03f),
                strokeWidth = 14.dp.toPx(),
                cap = StrokeCap.Round
            )
        }
        Column("""
if outer_anchor in s:
    s = s.replace(outer_anchor, canvas_block, 1)
elif "Canvas(modifier = Modifier.fillMaxSize())" not in s:
    raise SystemExit("Outer login background anchor not found")

# Gold-edged royal-blue gradient action button.
s = s.replace(
    """colors = ButtonDefaults.buttonColors(
                                containerColor = Color(0xFF0649D8),
                                contentColor = Color.White
                            ),
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(64.dp)
                                .testTag("google_sign_in_button")""",
    """colors = ButtonDefaults.buttonColors(
                                containerColor = Color.Transparent,
                                contentColor = Color.White
                            ),
                            border = androidx.compose.foundation.BorderStroke(
                                2.dp,
                                Brush.horizontalGradient(listOf(Color(0xFF9C6A0B), Color(0xFFFFE89A), Color(0xFFB77A08)))
                            ),
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(64.dp)
                                .background(
                                    Brush.horizontalGradient(listOf(Color(0xFF0879F5), Color(0xFF0642C9), Color(0xFF0879F5))),
                                    RoundedCornerShape(40.dp)
                                )
                                .testTag("google_sign_in_button")""",
    1
)

# Make the security message compact like the reference's two-line callout.
s = s.replace(
    "style = MaterialTheme.typography.bodyMedium,\n                                    color = Color(0xFF173C28),\n                                    fontWeight = FontWeight.SemiBold,",
    "style = MaterialTheme.typography.bodySmall,\n                                    color = Color(0xFF173C28),\n                                    fontWeight = FontWeight.SemiBold,",
    1
)
s = s.replace(
    "modifier = Modifier.padding(14.dp)\n                            ) {\n                                Icon(\n                                    imageVector = Icons.Rounded.VerifiedUser",
    "modifier = Modifier.padding(horizontal = 14.dp, vertical = 11.dp)\n                            ) {\n                                Icon(\n                                    imageVector = Icons.Rounded.VerifiedUser",
    1
)

checks = [
    "text = \"Social-\"",
    "text = \"Bari\"",
    "Canvas(modifier = Modifier.fillMaxSize())",
    "Color(0xFFFFE89A)",
    "Brush.horizontalGradient(listOf(Color(0xFF0879F5)",
    "style = MaterialTheme.typography.bodySmall",
]
if any(x not in s for x in checks):
    raise SystemExit("Reference visual verification failed; refusing to write incomplete patch")
auth.write_text(s)
print("Reference visual refinements applied: gold corner ribbons, blue/gold wordmark, gold-edged gradient Google button, compact security callout.")


# Final approved login-page refinement: match the user's accepted full-screen mockup.
# Keep native Compose controls (Google sign-in remains genuinely clickable).
auth = java_root / "ui/auth/AuthScreen.kt"
s = auth.read_text()

def replace_once(old, new, label):
    global s
    if old not in s:
        if new in s:
            return
        raise SystemExit("Approved login refinement anchor missing: " + label)
    s = s.replace(old, new, 1)

replace_once(
    ".padding(horizontal = 16.dp, vertical = 12.dp),",
    ".padding(horizontal = 22.dp, vertical = 8.dp),",
    "outer blue/gold frame margin"
)
replace_once(
    "Spacer(modifier = Modifier.height(20.dp))",
    "Spacer(modifier = Modifier.height(8.dp))",
    "top frame spacing"
)
replace_once(
    ".height(340.dp)",
    ".height(312.dp)",
    "logo header height"
)
replace_once(
    "colors = listOf(Color.White, Color(0xFFFBFDFF), Color(0xFFF5F8FF))",
    "colors = listOf(Color.White, Color(0xFFF9FCFF), Color(0xFFEAF3FF))",
    "white radiant logo header"
)
replace_once(
    ".size(204.dp)\n                                    .clip(RoundedCornerShape(32.dp))",
    ".size(216.dp)\n                                    .clip(RoundedCornerShape(32.dp))",
    "larger reference S mark"
)
replace_once(
    "verticalArrangement = Arrangement.spacedBy(10.dp)\n                        ) {\n                            Image(",
    "verticalArrangement = Arrangement.spacedBy(6.dp)\n                        ) {\n                            Image(",
    "logo and wordmark spacing"
)
replace_once(
    ".padding(horizontal = 24.dp, vertical = 22.dp),",
    ".padding(horizontal = 20.dp, vertical = 16.dp),",
    "compact content padding"
)
replace_once(
    "style = MaterialTheme.typography.headlineMedium,\n                            fontWeight = FontWeight.Bold,",
    "style = MaterialTheme.typography.headlineSmall,\n                            fontWeight = FontWeight.ExtraBold,",
    "reference welcome heading"
)
replace_once(
    "style = MaterialTheme.typography.bodyLarge,\n                            color = MaterialTheme.colorScheme.onSurfaceVariant,",
    "style = MaterialTheme.typography.bodyMedium,\n                            color = Color(0xFF5D687A),",
    "reference subtitle sizing"
)
replace_once(
    ".height(64.dp)\n                                .background(",
    ".height(70.dp)\n                                .background(",
    "larger glossy Google button"
)
replace_once(
    "style = MaterialTheme.typography.bodySmall,\n                                    color = Color(0xFF173C28),",
    "style = MaterialTheme.typography.labelMedium,\n                                    color = Color(0xFF173C28),",
    "two-line security text"
)
replace_once(
    "style = MaterialTheme.typography.labelSmall,\n                                    color = Color(0xFF17366F),",
    "style = MaterialTheme.typography.bodySmall,\n                                    color = Color(0xFF17366F),",
    "readable information panel"
)

# Add a soft radial white halo behind the existing approved S logo.
replace_once(
    """                        contentAlignment = Alignment.Center
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,""",
    """                        contentAlignment = Alignment.Center
                    ) {
                        Box(
                            modifier = Modifier
                                .size(270.dp)
                                .background(
                                    Brush.radialGradient(
                                        colors = listOf(Color.White, Color(0xFFEAF4FF), Color.Transparent)
                                    ),
                                    CircleShape
                                )
                        )
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,""",
    "radial logo halo"
)

auth.write_text(s)

# Verify the final UI still contains the real Google sign-in callback and all three content panels.
checks = [
    ".size(216.dp)",
    "R.string.auth_welcome_title",
    "google_sign_in_button",
    "Color(0xFFEAF7EE)",
    "Color(0xFFE8F0FF)",
    "CredentialManager.create",
    "onGoogleSignInClicked(",
    "Brush.radialGradient(",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("Final approved login UI verification failed: " + ", ".join(missing))
print("Final approved login layout verified: radiant S header, two-tone wordmark, compact welcome copy, glossy Google action, security and information panels.")


# Replace the previous card-based auth composition with the exact approved
# full-screen reference hierarchy. Preserve the real Credential Manager callback.
auth = java_root / "ui/auth/AuthScreen.kt"
s = auth.read_text()
start = s.index("    Box(\\n        modifier = Modifier\\n            .fillMaxSize()", s.index("fun AuthScreen("))
end = s.rfind("\\n}")
if start < 0 or end <= start:
    raise SystemExit("Could not locate complete AuthScreen content block; no replacement made")

reference_layout = r'''    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF062B91))
            .statusBarsPadding()
            .navigationBarsPadding()
    ) {
        Surface(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 10.dp, vertical = 5.dp),
            color = Color.White,
            shape = RoundedCornerShape(4.dp)
        ) {}

        Canvas(modifier = Modifier.fillMaxSize()) {
            val gold = Brush.linearGradient(
                colors = listOf(Color(0xFF9A6508), Color(0xFFFFE36B), Color(0xFFFFF1B5), Color(0xFFB87908)),
                start = Offset(0f, 0f),
                end = Offset(size.width * 0.5f, size.height * 0.22f)
            )
            val blue = Brush.linearGradient(
                colors = listOf(Color(0xFF001A68), Color(0xFF075BEA), Color(0xFF001A68)),
                start = Offset(0f, 0f),
                end = Offset(size.width * 0.45f, size.height * 0.2f)
            )
            drawLine(
                brush = blue,
                start = Offset(-size.width * 0.08f, size.height * 0.12f),
                end = Offset(size.width * 0.48f, -size.height * 0.025f),
                strokeWidth = 28.dp.toPx(),
                cap = StrokeCap.Butt
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.105f),
                end = Offset(size.width * 0.45f, -size.height * 0.018f),
                strokeWidth = 12.dp.toPx(),
                cap = StrokeCap.Butt
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.145f),
                end = Offset(size.width * 0.34f, size.height * 0.025f),
                strokeWidth = 5.dp.toPx(),
                cap = StrokeCap.Butt
            )
            drawLine(
                brush = blue,
                start = Offset(-size.width * 0.08f, size.height * 0.91f),
                end = Offset(size.width * 0.5f, size.height * 1.035f),
                strokeWidth = 24.dp.toPx(),
                cap = StrokeCap.Butt
            )
            drawLine(
                brush = gold,
                start = Offset(-size.width * 0.08f, size.height * 0.895f),
                end = Offset(size.width * 0.48f, size.height * 1.02f),
                strokeWidth = 10.dp.toPx(),
                cap = StrokeCap.Butt
            )
            drawLine(
                brush = gold,
                start = Offset(size.width * 1.08f, size.height * 0.77f),
                end = Offset(size.width * 0.72f, size.height * 1.02f),
                strokeWidth = 11.dp.toPx(),
                cap = StrokeCap.Butt
            )
        }

        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 22.dp, vertical = 12.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Spacer(modifier = Modifier.height(10.dp))

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(270.dp),
                contentAlignment = Alignment.Center
            ) {
                Box(
                    modifier = Modifier
                        .size(300.dp)
                        .background(
                            Brush.radialGradient(
                                colors = listOf(Color(0xFFE8F5FF), Color(0xFFB8DEFF), Color.Transparent)
                            ),
                            CircleShape
                        )
                )
                Image(
                    painter = painterResource(id = R.drawable.social_bari_logo),
                    contentDescription = stringResource(R.string.app_name),
                    modifier = Modifier.size(246.dp),
                    contentScale = ContentScale.Fit
                )
            }

            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.Center
            ) {
                Text(
                    text = "Social-",
                    style = MaterialTheme.typography.headlineLarge,
                    color = Color(0xFF0751D5),
                    fontWeight = FontWeight.ExtraBold
                )
                Text(
                    text = "Bari",
                    style = MaterialTheme.typography.headlineLarge,
                    color = Color(0xFFE2A20A),
                    fontWeight = FontWeight.ExtraBold
                )
            }

            Spacer(modifier = Modifier.height(14.dp))

            Text(
                text = stringResource(R.string.auth_welcome_title),
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.ExtraBold,
                color = Color(0xFF101C66),
                textAlign = TextAlign.Center
            )

            Spacer(modifier = Modifier.height(10.dp))

            Text(
                text = stringResource(R.string.auth_welcome_subtitle),
                style = MaterialTheme.typography.titleMedium,
                color = Color(0xFF142B80),
                textAlign = TextAlign.Center
            )

            Spacer(modifier = Modifier.height(28.dp))

            if (errorMessage != null) {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = MaterialTheme.colorScheme.errorContainer,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 14.dp)
                ) {
                    Text(
                        text = errorMessage!!,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onErrorContainer,
                        modifier = Modifier.padding(12.dp)
                    )
                }
            }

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
                        onAuthCancelled = {
                            isLoading = false
                        }
                    )
                },
                enabled = !isLoading,
                shape = RoundedCornerShape(48.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color.Transparent,
                    contentColor = Color.White
                ),
                border = androidx.compose.foundation.BorderStroke(
                    3.dp,
                    Brush.horizontalGradient(
                        listOf(Color(0xFFB87908), Color(0xFFFFE99A), Color(0xFFB87908))
                    )
                ),
                elevation = ButtonDefaults.buttonElevation(defaultElevation = 8.dp),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(76.dp)
                    .background(
                        Brush.verticalGradient(
                            listOf(Color(0xFF078BFF), Color(0xFF0646D7), Color(0xFF001E91))
                        ),
                        RoundedCornerShape(48.dp)
                    )
                    .testTag("google_sign_in_button")
            ) {
                if (isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(26.dp),
                        color = Color.White,
                        strokeWidth = 2.5.dp
                    )
                    Spacer(modifier = Modifier.width(14.dp))
                    Text(
                        text = stringResource(R.string.auth_signing_in),
                        style = MaterialTheme.typography.titleMedium
                    )
                } else {
                    Box(
                        modifier = Modifier
                            .size(42.dp)
                            .clip(CircleShape)
                            .background(Color.White),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = "G",
                            style = MaterialTheme.typography.headlineSmall,
                            fontWeight = FontWeight.ExtraBold,
                            color = Color(0xFF4285F4)
                        )
                    }
                    Spacer(modifier = Modifier.width(16.dp))
                    Text(
                        text = stringResource(R.string.auth_google_button),
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.SemiBold
                    )
                }
            }

            Spacer(modifier = Modifier.height(18.dp))

            Surface(
                shape = RoundedCornerShape(28.dp),
                color = Color(0xFFDFF7DF),
                modifier = Modifier.fillMaxWidth()
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Start,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 16.dp)
                ) {
                    Icon(
                        imageVector = Icons.Rounded.VerifiedUser,
                        contentDescription = null,
                        tint = Color(0xFF07933D),
                        modifier = Modifier.size(38.dp)
                    )
                    Spacer(modifier = Modifier.width(16.dp))
                    Text(
                        text = stringResource(R.string.auth_provider_note),
                        style = MaterialTheme.typography.titleMedium,
                        color = Color(0xFF063B1D),
                        fontWeight = FontWeight.SemiBold
                    )
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            Surface(
                shape = RoundedCornerShape(28.dp),
                color = Color(0xFFDCE8FF),
                modifier = Modifier.fillMaxWidth()
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 18.dp, vertical = 18.dp),
                    horizontalArrangement = Arrangement.spacedBy(14.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Icon(
                        imageVector = Icons.Rounded.Info,
                        contentDescription = null,
                        tint = Color(0xFF0753D5),
                        modifier = Modifier.size(38.dp)
                    )
                    Text(
                        text = stringResource(R.string.auth_email_console_note),
                        style = MaterialTheme.typography.bodyLarge,
                        color = Color(0xFF0B246F),
                        fontWeight = FontWeight.Medium
                    )
                }
            }
            Spacer(modifier = Modifier.height(24.dp))
        }
    }
'''
s = s[:start] + reference_layout + s[end:]
auth.write_text(s)

required = [
    "R.drawable.social_bari_logo",
    "height(270.dp)",
    "text = \"Social-\"",
    "text = \"Bari\"",
    "auth_welcome_title",
    "google_sign_in_button",
    "Color(0xFFDFF7DF)",
    "Color(0xFFDCE8FF)",
    "onGoogleSignInClicked(",
    "CredentialManager.create",
]
missing = [token for token in required if token not in s]
if missing:
    raise SystemExit("Full-screen reference layout verification failed: " + ", ".join(missing))
if "SingleChoiceSegmentedButtonRow(" in s or "auth_lang_en_chip" in s:
    raise SystemExit("Removed login controls reappeared in the new screen")
print("Full-screen reference layout replaced and verified; Google Credential Manager action retained.")





