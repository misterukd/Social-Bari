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
        color = MaterialTheme.colorScheme.primary,
        tonalElevation = 3.dp
    ) {""",
    """    Surface(
        modifier = modifier.fillMaxWidth(),
        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 2.dp
    ) {""",
    1,
)
s = s.replace(
    "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.onPrimary)",
    "SocialBariBrandMark(showWordmark = true, wordmarkColor = MaterialTheme.colorScheme.primary)",
    1,
)
start = s.index("fun SocialBariTopBar(")
end = s.index("@Composable\nfun CreatePostComposerCard", start)
chunk = s[start:end].replace("tint = MaterialTheme.colorScheme.onPrimary", "tint = MaterialTheme.colorScheme.primary")
chunk = chunk.replace(
    "HorizontalDivider(color = MaterialTheme.colorScheme.secondary, thickness = 2.dp)",
    "HorizontalDivider(color = MaterialTheme.colorScheme.secondary.copy(alpha = 0.75f), thickness = 1.dp)",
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
    "white Home header": "color = MaterialTheme.colorScheme.surface" in components.read_text(),
    "no marketing hero": "Your community, closer." not in home.read_text(),
    "Login wordmark": "style = MaterialTheme.typography.headlineMedium" in auth.read_text(),
    "white bottom navigation": "containerColor = MaterialTheme.colorScheme.surface,\n                            windowInsets = WindowInsets.navigationBars" in main.read_text(),
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Final source verification failed: " + ", ".join(failed))
print("Final Messenger + approved UI source patch verified.")
