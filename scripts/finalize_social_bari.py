from pathlib import Path
import sys

java_root = Path(sys.argv[1])
project_root = java_root.parents[4]
rules_path = project_root / "firestore.rules"
tests_path = project_root / "firestore.test.js"
repo_path = java_root / "data/repository/MessengerRepository.kt"

rules = rules_path.read_text()
old_get = """      allow get: if isSignedIn() && isValidId(conversationId) && request.auth.uid in existing().participantIds;"""
new_get = """      // Authenticated users may check whether a deterministic direct-chat document exists.
      // Existing conversations remain readable only by their participants.
      allow get: if isSignedIn() && isValidId(conversationId) &&
                    (!exists(/databases/$(database)/documents/conversations/$(conversationId)) ||
                     request.auth.uid in existing().participantIds);"""
if old_get in rules:
    rules = rules.replace(old_get, new_get, 1)
elif new_get not in rules:
    raise SystemExit("Expected conversation allow-get rule not found; refusing blind replacement")

old_create = """                       incoming().senderId == request.auth.uid &&
                       request.auth.uid in incoming().participantIds &&
                       incoming().keys().hasAll(['conversationId', 'participantIds', 'senderId', 'senderName', 'mediaType', 'deliveredToIds', 'readByIds', 'edited', 'deleted', 'createdAt', 'updatedAt']) &&"""
new_create = """                       incoming().senderId == request.auth.uid &&
                       request.auth.uid in incoming().participantIds &&
                       isValidId(incoming().conversationId) &&
                       exists(/databases/$(database)/documents/conversations/$(incoming().conversationId)) &&
                       request.auth.uid in get(/databases/$(database)/documents/conversations/$(incoming().conversationId)).data.participantIds &&
                       incoming().participantIds == get(/databases/$(database)/documents/conversations/$(incoming().conversationId)).data.participantIds &&
                       incoming().keys().hasAll(['conversationId', 'participantIds', 'senderId', 'senderName', 'mediaType', 'deliveredToIds', 'readByIds', 'edited', 'deleted', 'createdAt', 'updatedAt']) &&"""
if old_create in rules:
    rules = rules.replace(old_create, new_create, 1)
elif new_create not in rules:
    raise SystemExit("Expected message-create rule not found; refusing blind replacement")
if "!exists(/databases/$(database)/documents/conversations/$(conversationId))" not in rules:
    raise SystemExit("Conversation missing-document read rule verification failed")
if "incoming().participantIds == get(/databases/$(database)/documents/conversations/$(incoming().conversationId)).data.participantIds" not in rules:
    raise SystemExit("Message participant binding verification failed")
rules_path.write_text(rules)

tests = tests_path.read_text()
tick = chr(96)
anchor = "  // Alice & Bob conversation\n  const convId = " + tick + "${ALICE_UID}_ ${BOB_UID}" + tick + ";\n  await assertSucceeds(\n    aliceDb.collection(\"conversations\").doc(convId).set({"
anchor = anchor.replace("_ $", "$")
replacement = """  // The app checks a deterministic conversation document before creating it.
  // Missing documents may be checked by signed-in users; no existing private data is exposed.
  const convId = """ + tick + "${ALICE_UID}_ ${BOB_UID}" + tick + """;
  await assertSucceeds(aliceDb.collection("conversations").doc(convId).get());
  await assertSucceeds(charlieDb.collection("conversations").doc(convId).get());

  await assertSucceeds(
    aliceDb.collection("conversations").doc(convId).set({"""
replacement = replacement.replace("_ $", "$")
if anchor in tests:
    tests = tests.replace(anchor, replacement, 1)
elif "The app checks a deterministic conversation document before creating it." not in tests:
    raise SystemExit("Conversation regression test insertion point not found")

anchor2 = """  // Charlie cannot read Alice & Bob's chat or send a message as Alice
  await assertFails(charlieDb.collection("conversations").doc(convId).get());"""
replacement2 = """  // Messages must belong to an existing conversation and match its participant list.
  const invalidMessage = {
    conversationId: "missing_conversation",
    participantIds: [ALICE_UID, BOB_UID],
    senderId: ALICE_UID,
    senderName: "Alice",
    text: "This must be rejected",
    mediaType: "TEXT",
    deliveredToIds: [ALICE_UID],
    readByIds: [ALICE_UID],
    edited: false,
    deleted: false,
    createdAt: now,
    updatedAt: now,
  };
  await assertFails(aliceDb.collection("messages").doc("orphan_msg").set(invalidMessage));
  await assertFails(aliceDb.collection("messages").doc("mismatched_msg").set({
    ...invalidMessage,
    conversationId: convId,
    participantIds: [ALICE_UID, CHARLIE_UID],
  }));

  // Charlie cannot read Alice & Bob's chat or send a message as Alice
  await assertFails(charlieDb.collection("conversations").doc(convId).get());"""
if anchor2 in tests:
    tests = tests.replace(anchor2, replacement2, 1)
elif "Messages must belong to an existing conversation" not in tests:
    raise SystemExit("Message security test insertion point not found")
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
s = s.replace(hero, "", 1)
if "Your community, closer." in s:
    raise SystemExit("Home hero remains; refusing to claim reference layout is applied")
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
    "conversation missing-doc rule": "!exists(/databases/$(database)/documents/conversations/$(conversationId))" in rules,
    "message participant binding": "incoming().participantIds == get(/databases/$(database)/documents/conversations/$(incoming().conversationId)).data.participantIds" in rules,
    "missing-doc regression test": "The app checks a deterministic conversation document before creating it." in tests,
    "orphan-message regression test": "Messages must belong to an existing conversation" in tests,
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
