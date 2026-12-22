const {
  initializeTestEnvironment,
  assertFails,
  assertSucceeds,
} = require("@firebase/rules-unit-testing");
const { test } = require("node:test");
const fs = require("node:fs");
const { ref, uploadBytes } = require("firebase/storage");
const { serverTimestamp, deleteField } = require("firebase/firestore");

async function labeled(label, operation) {
  try { return await operation(); }
  catch (error) { throw new Error(label + " failed: " + (error?.message || String(error))); }
}

const PROJECT_ID = "demo-no-project";
const FIRESTORE_HOST = (process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8080").split(":")[0];
const FIRESTORE_PORT = Number((process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8085").split(":")[1]);
const STORAGE_HOST = (process.env.FIREBASE_STORAGE_EMULATOR_HOST || "127.0.0.1:9199").split(":")[0];
const STORAGE_PORT = Number((process.env.FIREBASE_STORAGE_EMULATOR_HOST || "127.0.0.1:9199").split(":")[1]);

test("production Firestore and Storage rules allow Social-Bari core user flows only for authorized users", async () => {
  const env = await initializeTestEnvironment({
    projectId: PROJECT_ID,
    firestore: {
      rules: fs.readFileSync("./firestore.rules", "utf8"),
      host: FIRESTORE_HOST,
      port: FIRESTORE_PORT,
    },
    storage: {
      rules: fs.readFileSync("./storage.rules", "utf8"),
      host: STORAGE_HOST,
      port: STORAGE_PORT,
    },
  });

  try {
    const alice = env.authenticatedContext("alice_123").firestore();
    const bob = env.authenticatedContext("bob_456").firestore();
    const charlie = env.authenticatedContext("charlie_789").firestore();
    const friend = env.authenticatedContext("friend_999").firestore();
    const now = new Date(Date.now() - 1000);
    const owner = env.authenticatedContext("gQ2eobETkpPdnNtP0UU18XBMag43").firestore();
    const staff = env.authenticatedContext("staff_admin_1").firestore();
    const inactiveStaff = env.authenticatedContext("inactive_staff_2").firestore();
    // Only the fixed Owner can grant staff roles; active staff may append immutable audit events.
    await assertSucceeds(owner.collection("admins").doc("staff_admin_1").set({
      userId: "staff_admin_1", role: "ADMIN", active: true,
      createdBy: "gQ2eobETkpPdnNtP0UU18XBMag43", createdAt: now, updatedAt: now,
    }));
    await assertSucceeds(staff.collection("admins").doc("staff_admin_1").get());
    await assertSucceeds(owner.collection("admins").get());
    await assertFails(staff.collection("admins").get());
    await assertSucceeds(owner.collection("admins").doc("inactive_staff_2").set({
      userId: "inactive_staff_2", role: "MODERATOR", active: false,
      createdBy: "gQ2eobETkpPdnNtP0UU18XBMag43", createdAt: now, updatedAt: now,
    }));
    await assertFails(inactiveStaff.collection("admin_audit_logs").doc("inactive_log_1").set({
      actorUid: "inactive_staff_2", action: "REPORT_REVIEWED", targetUid: "bob_456",
      details: "Inactive staff must not append", createdAt: serverTimestamp(),
    }));
    await assertFails(staff.collection("admins").doc("another_staff_2").set({
      userId: "another_staff_2", role: "MODERATOR", active: true,
      createdBy: "staff_admin_1", createdAt: now, updatedAt: now,
    }));
    await assertSucceeds(owner.collection("admin_audit_logs").doc("owner_role_grant_1").set({
      actorUid: "gQ2eobETkpPdnNtP0UU18XBMag43", action: "ROLE_GRANTED",
      targetUid: "staff_admin_1", details: "Granted ADMIN role", createdAt: serverTimestamp(),
    }));
    await assertSucceeds(staff.collection("admin_audit_logs").doc("staff_log_1").set({
      actorUid: "staff_admin_1", action: "REPORT_REVIEWED", targetUid: "bob_456",
      details: "Moderation action", createdAt: serverTimestamp(),
    }));
    await assertFails(staff.collection("admin_audit_logs").doc("staff_log_1").get());
    await assertFails(owner.collection("admin_audit_logs").doc("owner_role_grant_1").update({
      details: "Tampered audit entry",
    }));


    // Sensitive profile details live only in the owner's private subdocument.
    const alicePrivateProfile = alice.collection("users").doc("alice_123")
      .collection("private").doc("profileDetails");
    await assertSucceeds(alicePrivateProfile.set({
      userId: "alice_123",
      birthDate: "1990-01-01",
      gender: "Not specified",
      maritalStatus: "Private",
      bloodGroup: "O+",
      permanentAddress: "Private address",
      updatedAt: now,
    }));
    await assertSucceeds(alicePrivateProfile.get());
    await assertFails(bob.collection("users").doc("alice_123")
      .collection("private").doc("profileDetails").get());
    await assertFails(charlie.collection("users").doc("alice_123")
      .collection("private").doc("profileDetails").get());
    await assertSucceeds(alicePrivateProfile.update({
      permanentAddress: "Updated private address",
      updatedAt: new Date(Date.now() - 500),
    }));
    await assertFails(alicePrivateProfile.update({
      publicEmail: "leak@example.invalid",
      updatedAt: new Date(Date.now() - 400),
    }));
    await assertFails(bob.collection("users").doc("alice_123")
      .collection("private").doc("profileDetails").set({
        userId: "alice_123",
        bloodGroup: "A+",
        updatedAt: now,
      }));
    console.log("RULE_TEST_STAGE: private_profile_details_passed");

    // Legacy public profile fields remain hidden from other users and staff until owner migration.
    await env.withSecurityRulesDisabled(async (context) => {
      await context.firestore().collection("users").doc("alice_123").set({
        userId: "alice_123", fullName: "Alice Rahman", username: "alice_bari",
        profileVisibility: "PUBLIC", nickname: "Ali", birthDate: "1990-01-01",
        friendsCount: 0, followersCount: 0, followingCount: 0, onboardingComplete: true,
        createdAt: now, updatedAt: now,
      });
    });
    await assertFails(bob.collection("users").doc("alice_123").get());
    await assertFails(owner.collection("users").doc("alice_123").get());

    // Per-field privacy: each value has an independently enforced read policy.

    // Per-field privacy: each value has an independently enforced read policy.
    const aliceFields = alice.collection("users").doc("alice_123").collection("profileFields");
    await assertSucceeds(aliceFields.doc("nickname").set({ ownerId: "alice_123", fieldId: "nickname", value: "Ali", visibility: "PUBLIC", updatedAt: now }));
    await assertSucceeds(aliceFields.doc("workplace").set({ ownerId: "alice_123", fieldId: "workplace", value: "Private office", visibility: "FRIENDS", updatedAt: now }));
    await assertSucceeds(aliceFields.doc("birthDate").set({ ownerId: "alice_123", fieldId: "birthDate", value: "1990-01-01", visibility: "ONLY_ME", updatedAt: now }));
    const bobFields = bob.collection("users").doc("alice_123").collection("profileFields");
    const charlieFields = charlie.collection("users").doc("alice_123").collection("profileFields");
    await assertSucceeds(bobFields.doc("nickname").get());
    await assertFails(bobFields.doc("workplace").get());
    await assertFails(bobFields.doc("birthDate").get());
    await assertFails(charlieFields.doc("nickname").set({ ownerId: "alice_123", fieldId: "nickname", value: "Tamper", visibility: "PUBLIC", updatedAt: now }));
    await assertSucceeds(alice.collection("friendships").doc("alice_123_friend_999").set({
      userA: "alice_123", userB: "friend_999",
      userIds: ["alice_123", "friend_999"], createdAt: now,
    }));
    const friendFields = friend.collection("users").doc("alice_123").collection("profileFields");
    await assertSucceeds(friendFields.doc("workplace").get());
        await assertSucceeds(aliceFields.doc("workplace").get());
    await assertFails(charlieFields.doc("workplace").get());
    await assertSucceeds(bobFields.where("ownerId", "==", "alice_123").where("visibility", "==", "PUBLIC").get());
    await assertFails(charlieFields.where("ownerId", "==", "alice_123").where("visibility", "==", "FRIENDS").get());
    // Only the owner can create the completion marker; after that, legacy values can be deleted.
    const migrationMarker = aliceFields.doc("_migration");
    await assertSucceeds(migrationMarker.set({ ownerId: "alice_123", fieldId: "_migration", status: "COMPLETE", version: 1, updatedAt: now }));
    await assertFails(bobFields.doc("_migration").set({ ownerId: "alice_123", fieldId: "_migration", status: "COMPLETE", version: 1, updatedAt: now }));
    await assertSucceeds(alice.collection("users").doc("alice_123").update({
      nickname: deleteField(), birthDate: deleteField(),
      fieldVisibility: { nickname: "PUBLIC", birthDate: "ONLY_ME" },
      updatedAt: now,
    }));
    await assertSucceeds(owner.collection("users").doc("alice_123").get());
    await assertSucceeds(bob.collection("users").doc("alice_123").get());
    console.log("RULE_TEST_STAGE: per_field_profile_privacy_passed");

    // Saved Collections: owner can move a saved item between collections, but
    // another signed-in user cannot change or read that saved record.
    await assertSucceeds(alice.collection("saved_posts").doc("alice_123_post_1").set({
      userId: "alice_123",
      itemId: "post_1",
      itemType: "POST",
      titlePreview: "Saved collection regression",
      createdAt: now,
    }));
    await assertSucceeds(alice.collection("saved_posts").doc("alice_123_post_1").update({
      collectionName: "Favorites",
    }));
    await assertFails(bob.collection("saved_posts").doc("alice_123_post_1").update({
      collectionName: "Watch later",
    }));
    await assertFails(alice.collection("saved_posts").doc("alice_123_post_1").update({
      titlePreview: "Tampered preview",
    }));

    console.log("RULE_TEST_STAGE: badges");
    // Badge metadata is public to signed-in readers, but can only be changed by the Owner.
    await owner.collection("verified_badges").doc("bob_456").set({
      userId: "bob_456",
      badgeType: "SUBSCRIBER",
      active: true,
      expiresAt: new Date(Date.now() + 86400000),
      // Use a concrete timestamp in the emulator regression test; production clients
      // may still use FieldValue.serverTimestamp().
      updatedAt: now,
    });
    await assertSucceeds(alice.collection("verified_badges").doc("bob_456").get());
    await assertFails(alice.collection("verified_badges").doc("bob_456").set({
      userId: "bob_456",
      badgeType: "ADMIN",
      role: "ADMIN",
      active: true,
      updatedAt: serverTimestamp(),
    }));
    await assertFails(alice.collection("verified_badges").get());
    await assertFails(alice.collection("verified_badges").doc("charlie_789").set({
      userId: "charlie_789",
      badgeType: "SUBSCRIBER",
      active: true,
      updatedAt: serverTimestamp(),
      privateEmail: "not-public@example.invalid",
    }));

    console.log("RULE_TEST_STAGE: mutual_block_enforcement");
    // Existing direct chats must stop delivering/reading messages after either party blocks.
    const blockedConversationId = "direct_bob_456_charlie_789";
    await assertSucceeds(charlie.collection("conversations").doc(blockedConversationId).set({
      type: "DIRECT",
      participantIds: ["bob_456", "charlie_789"],
      adminIds: ["bob_456", "charlie_789"],
      typingUserIds: [],
      unreadUserIds: [],
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(charlie.collection("messages").doc("blocked_pair_old_message").set({
      conversationId: blockedConversationId,
      participantIds: ["bob_456", "charlie_789"],
      senderId: "charlie_789",
      senderName: "Charlie Das",
      text: "Before block",
      mediaType: "TEXT",
      deliveredToIds: ["charlie_789"],
      readByIds: ["charlie_789"],
      edited: false,
      deleted: false,
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(charlie.collection("blocks").doc("charlie_789_bob_456").set({
      blockerId: "charlie_789",
      blockedId: "bob_456",
      blockedName: "Bob Karim",
      createdAt: now,
    }));
    // A blocked user's public post and comment cannot be fetched directly.
    await assertSucceeds(charlie.collection("posts").doc("blocked_author_post").set({
      authorId: "charlie_789", authorName: "Charlie Das", authorUsername: "charlie_bari",
      text: "Public post", mediaUrls: [], mediaType: "TEXT", visibility: "PUBLIC",
      likesCount: 0, commentsCount: 0, sharesCount: 0, createdAt: now, updatedAt: now,
    }));
    await assertFails(bob.collection("posts").doc("blocked_author_post").get());
    await assertSucceeds(charlie.collection("posts").doc("blocked_author_post").get());
    await assertSucceeds(charlie.collection("comments").doc("blocked_author_comment").set({
      targetId: "blocked_author_post", targetType: "POST", authorId: "charlie_789",
      authorName: "Charlie Das", audience: "PUBLIC", text: "Public comment",
      createdAt: now, updatedAt: now,
    }));
    await assertFails(bob.collection("comments").doc("blocked_author_comment").get());
    await assertSucceeds(charlie.collection("comments").doc("blocked_author_comment").get());
    await assertFails(charlie.collection("friend_requests").doc("charlie_789_bob_456").set({
      senderId: "charlie_789", senderName: "Charlie Das", senderUsername: "charlie_bari",
      receiverId: "bob_456", receiverName: "Bob Karim", receiverUsername: "bob_bari",
      participantIds: ["charlie_789", "bob_456"], status: "PENDING", createdAt: now, updatedAt: now,
    }));
    await assertFails(bob.collection("friend_requests").doc("bob_456_charlie_789").set({
      senderId: "bob_456", senderName: "Bob Karim", senderUsername: "bob_bari",
      receiverId: "charlie_789", receiverName: "Charlie Das", receiverUsername: "charlie_bari",
      participantIds: ["bob_456", "charlie_789"], status: "PENDING", createdAt: now, updatedAt: now,
    }));
    await assertFails(bob.collection("messages").doc("blocked_pair_new_message").set({
      conversationId: blockedConversationId, participantIds: ["bob_456", "charlie_789"],
      senderId: "bob_456", senderName: "Bob Karim", text: "After block", mediaType: "TEXT",
      deliveredToIds: ["bob_456"], readByIds: ["bob_456"], edited: false, deleted: false,
      createdAt: now, updatedAt: now,
    }));
    await assertFails(bob.collection("messages").doc("blocked_pair_old_message").get());
    // Reports are private to their reporter and approved moderators/Owner.
    await assertSucceeds(charlie.collection("reports").doc("charlie_report_1").set({
      reporterId: "charlie_789", targetType: "USER", targetId: "bob_456",
      reason: "Harassment", details: "Regression test report", status: "PENDING",
      createdAt: now, updatedAt: now,
    }));
    await assertSucceeds(charlie.collection("reports").doc("charlie_report_1").get());
    await assertFails(bob.collection("reports").doc("charlie_report_1").get());
    await assertSucceeds(owner.collection("reports").doc("charlie_report_1").get());
    console.log("RULE_TEST_STAGE: mutual_block_enforcement_passed");

    console.log("RULE_TEST_STAGE: friend_requests");
    // Friend-request UI checks the outgoing, reverse, and friendship IDs before creating.
    await assertSucceeds(alice.collection("friendships").doc("alice_123_bob_456").get());
    await assertSucceeds(alice.collection("friend_requests").doc("alice_123_bob_456").get());
    await assertSucceeds(alice.collection("friend_requests").doc("bob_456_alice_123").get());
    await assertSucceeds(alice.collection("friend_requests").doc("alice_123_bob_456").set({
      senderId: "alice_123",
      senderName: "Alice Rahman",
      senderUsername: "alice_bari",
      receiverId: "bob_456",
      receiverName: "Bob Karim",
      receiverUsername: "bob_bari",
      participantIds: ["alice_123", "bob_456"],
      status: "PENDING",
      createdAt: now,
      updatedAt: now,
    }));
    await assertFails(charlie.collection("friend_requests").doc("alice_123_bob_456").get());

    console.log("RULE_TEST_STAGE: follows");
    // Follow UI checks a deterministic absent ID before creating the follow.
    await assertSucceeds(alice.collection("follows").doc("alice_123_bob_456").get());
    await assertSucceeds(alice.collection("follows").doc("alice_123_bob_456").set({
      followerId: "alice_123",
      targetId: "bob_456",
      targetName: "Bob Karim",
      targetType: "USER",
      createdAt: now,
    }));

    console.log("RULE_TEST_STAGE: messenger_start");
    // Direct Messenger chat creation and message send use the exact app document shape.
    const conversationId = "direct_alice_123_bob_456";
    await assertSucceeds(alice.collection("conversations").doc(conversationId).get());
    await labeled("DIRECT_CONVERSATION_CREATE", () => assertSucceeds(alice.collection("conversations").doc(conversationId).set({
      type: "DIRECT",
      participantIds: ["alice_123", "bob_456"],
      adminIds: ["alice_123", "bob_456"],
      typingUserIds: [],
      unreadUserIds: [],
      createdAt: now,
      updatedAt: now,
    })));
    await labeled("TEXT_MESSAGE_CREATE", () => assertSucceeds(alice.collection("messages").doc("message_123").set({
      conversationId,
      participantIds: ["alice_123", "bob_456"],
      senderId: "alice_123",
      senderName: "Alice Rahman",
      text: "Hello",
      mediaType: "TEXT",
      deliveredToIds: ["alice_123"],
      readByIds: ["alice_123"],
      edited: false,
      deleted: false,
      createdAt: now,
      updatedAt: now,
    })));
    await assertSucceeds(bob.collection("messages").doc("message_123").get());
    await assertFails(charlie.collection("messages").doc("message_123").get());

    await labeled("FILE_MESSAGE_CREATE", () => assertSucceeds(alice.collection("messages").doc("file_message_123").set({
      conversationId,
      participantIds: ["alice_123", "bob_456"],
      senderId: "alice_123",
      senderName: "Alice Rahman",
      text: "project-notes.pdf",
      mediaUrl: "https://example.invalid/project-notes.pdf",
      mediaType: "FILE",
      fileName: "project-notes.pdf",
      deliveredToIds: ["alice_123"],
      readByIds: ["alice_123"],
      edited: false,
      deleted: false,
      createdAt: now,
      updatedAt: now,
    })));
    await assertSucceeds(bob.collection("messages").doc("file_message_123").get());

    console.log("RULE_TEST_STAGE: messenger_first_message_created");
    // Existing messages remain readable by current members when the participant
    // snapshot has a different order; removed/non-members remain denied.
    await labeled("LEGACY_ORDER_MESSAGE_CREATE", () => assertSucceeds(bob.collection("messages").doc("legacy_order_message").set({
      conversationId,
      participantIds: ["bob_456", "alice_123"],
      senderId: "bob_456",
      senderName: "Bob Karim",
      text: "Legacy participant ordering",
      mediaType: "TEXT",
      deliveredToIds: ["bob_456"],
      readByIds: ["bob_456"],
      edited: false,
      deleted: false,
      createdAt: now,
      updatedAt: now,
    })));
    await assertSucceeds(alice.collection("messages").doc("legacy_order_message").get());
    await assertSucceeds(bob.collection("messages").doc("legacy_order_message").get());
    await assertFails(charlie.collection("messages").doc("legacy_order_message").get());

    console.log("RULE_TEST_STAGE: messenger_legacy_message_created");
    // Image-message documents and the conversation summary update must also succeed.
    await labeled("IMAGE_MESSAGE_CREATE", () => assertSucceeds(alice.collection("messages").doc("image_message_123").set({
      conversationId,
      participantIds: ["alice_123", "bob_456"],
      senderId: "alice_123",
      senderName: "Alice Rahman",
      mediaUrl: "https://example.invalid/social-bari-chat-image.jpg",
      mediaType: "IMAGE",
      deliveredToIds: ["alice_123"],
      readByIds: ["alice_123"],
      edited: false,
      deleted: false,
      createdAt: now,
      updatedAt: now,
    })));
    const later = new Date(Date.now() - 500);
    await labeled("CONVERSATION_SUMMARY_UPDATE", () => assertSucceeds(alice.collection("conversations").doc(conversationId).update({
      lastMessageText: "Sent a photo",
      lastMessageSenderId: "alice_123",
      lastMessageAt: later,
      typingUserIds: [],
      unreadUserIds: ["bob_456"],
      updatedAt: later,
    })));
    console.log("MESSENGER_UPDATE_1_ALICE_RECEIPT");
    await labeled("ALICE_RECEIPT_UPDATE", () => assertSucceeds(alice.collection("messages").doc("message_123").update({ readByIds: ["alice_123", "bob_456"], updatedAt: later })));

    // Sender may edit their own message content, but a recipient may only
    // update delivery/read receipts and must not edit someone else's text.
    const editedAt = new Date(Date.now() - 400);
    console.log("MESSENGER_UPDATE_2_ALICE_EDIT");
    await labeled("ALICE_SENDER_EDIT", () => assertSucceeds(alice.collection("messages").doc("message_123").update({ text: "Hello, edited", edited: true, deleted: false, updatedAt: editedAt })));
    console.log("MESSENGER_UPDATE_3_BOB_RECEIPT");
    await labeled("BOB_RECEIPT_UPDATE", () => assertSucceeds(bob.collection("messages").doc("message_123").update({ deliveredToIds: ["alice_123", "bob_456"], readByIds: ["alice_123", "bob_456"], updatedAt: new Date(Date.now() - 300) })));
    console.log("MESSENGER_UPDATE_4_BOB_UNAUTHORIZED_EDIT");
    await labeled("BOB_UNAUTHORIZED_EDIT", () => assertFails(bob.collection("messages").doc("message_123").update({ text: "Unauthorized edit", edited: true, deleted: false, updatedAt: new Date(Date.now() - 200) })));
    console.log("MESSENGER_UPDATE_5_CHARLIE_DENIED");
    await labeled("CHARLIE_DENIED_UPDATE", () => assertFails(charlie.collection("messages").doc("message_123").update({ readByIds: ["alice_123", "bob_456", "charlie_789"], updatedAt: new Date(Date.now() - 100) })));

    console.log("RULE_TEST_STAGE: messenger_receipts_passed");
    // WebRTC signaling is limited to the two members of the existing conversation.
    const callId = "call_alice_bob_123";
    await assertSucceeds(alice.collection("calls").doc(callId).set({
      conversationId,
      callerId: "alice_123",
      calleeId: "bob_456",
      participantIds: ["alice_123", "bob_456"],
      callType: "VIDEO",
      status: "CALLING",
      offerSdp: "v=0\\r\\no=- offer",
      answerSdp: "",
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).get());
    await assertFails(charlie.collection("calls").doc(callId).get());
    await assertSucceeds(bob.collection("calls").where("calleeId", "==", "bob_456").get());
    await assertFails(alice.collection("calls").where("calleeId", "==", "bob_456").get());
    await assertSucceeds(bob.collection("calls").doc(callId).update({
      status: "RINGING",
      updatedAt: later,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).update({
      status: "ACCEPTED",
      answerSdp: "v=0\\r\\no=- answer",
      updatedAt: later,
    }));
    await assertFails(alice.collection("calls").doc(callId).update({
      status: "REJECTED",
      updatedAt: new Date(Date.now() - 400),
    }));
    await assertSucceeds(alice.collection("calls").doc(callId).collection("candidates").doc("alice_ice_1").set({
      senderId: "alice_123",
      candidate: "candidate:1 1 UDP 2122260223 192.0.2.1 50000 typ host",
      sdpMid: "0",
      sdpMLineIndex: 0,
      createdAt: later,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).collection("candidates").doc("alice_ice_1").get());
    await assertFails(charlie.collection("calls").doc(callId).collection("candidates").doc("alice_ice_1").get());
    await assertFails(charlie.collection("calls").doc("call_charlie_unauthorized").set({
      conversationId,
      callerId: "charlie_789",
      calleeId: "bob_456",
      participantIds: ["charlie_789", "bob_456"],
      callType: "AUDIO",
      status: "RINGING",
      offerSdp: "v=0\\r\\no=- forged",
      createdAt: now,
      updatedAt: now,
    }));

    console.log("RULE_TEST_STAGE: webrtc_passed");
    // Image posts use the same document schema as FeedRepository.createPost.
    await assertSucceeds(alice.collection("posts").doc("photo_post_1").set({
      authorId: "alice_123",
      authorName: "Alice Rahman",
      authorUsername: "alice_bari",
      text: "Test image post",
      mediaUrls: ["https://example.invalid/social-bari-test.jpg"],
      mediaType: "PHOTO",
      visibility: "PUBLIC",
      likesCount: 0,
      commentsCount: 0,
      sharesCount: 0,
      createdAt: now,
      updatedAt: now,
    }));

    console.log("RULE_TEST_STAGE: posts_passed");
    // A reaction transaction also adjusts the public post counter by exactly one.
    // Bob reacts to Alice's existing public post; this must exercise
    // the counter-update permission, not attempt to recreate the same post ID.
    const reactionPost = bob.collection("posts").doc("photo_post_1");
    await assertSucceeds(reactionPost.update({
      likesCount: 1,
      updatedAt: new Date(Date.now() - 400),
    }));
    await assertSucceeds(reactionPost.update({
      likesCount: 0,
      updatedAt: new Date(Date.now() - 300),
    }));
    await assertFails(reactionPost.update({
      likesCount: 2,
      updatedAt: new Date(Date.now() - 200),
    }));

    // Post reactions use a deterministic document ID. The first transaction
    // must be allowed to read the absent reaction document before creating it.
    const firstReactionRef = alice.collection("reactions").doc("POST_photo_post_1_alice_123");
    await labeled("FIRST_REACTION_ABSENT_READ", () => assertSucceeds(firstReactionRef.get()));
    await labeled("FIRST_POST_REACTION_CREATE", () => assertSucceeds(firstReactionRef.set({
      targetId: "photo_post_1",
      targetType: "POST",
      userId: "alice_123",
      audience: "PUBLIC",
      reactionType: "LIKE",
      createdAt: now,
      updatedAt: now,
    })));
    await labeled("POST_REACTION_CHANGE", () => assertSucceeds(firstReactionRef.update({
      reactionType: "LOVE",
      updatedAt: new Date(Date.now() - 500),
    })));
    await assertFails(bob.collection("reactions").doc("POST_photo_post_1_alice_123").update({
      reactionType: "ANGRY",
      updatedAt: new Date(Date.now() - 400),
    }));
    await labeled("POST_REACTION_REMOVE", () => assertSucceeds(firstReactionRef.delete()));


    // Page owner can assign moderators; ordinary admins/reviewers cannot change that list.
    const pageRef = alice.collection("pages").doc("page_123");
    await assertSucceeds(pageRef.set({
      name: "Regression Page",
      category: "Community",
      ownerId: "alice_123",
      adminIds: ["alice_123"],
      moderatorIds: [],
      audience: "PUBLIC",
      followersCount: 0,
      likesCount: 0,
      postsCount: 0,
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(pageRef.update({
      moderatorIds: ["bob_456"],
      updatedAt: serverTimestamp(),
    }));
    await assertFails(bob.collection("pages").doc("page_123").update({
      moderatorIds: ["charlie_789"],
      updatedAt: serverTimestamp(),
    }));
    await assertSucceeds(charlie.collection("page_reviews").doc("page_123_charlie_789").set({
      pageId: "page_123",
      pageOwnerId: "alice_123",
      userId: "charlie_789",
      userName: "Charlie Das",
      rating: 5,
      reviewText: "Useful community page",
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp(),
    }));
    await assertFails(alice.collection("page_reviews").doc("page_123_alice_123").set({
      pageId: "page_123",
      pageOwnerId: "alice_123",
      userId: "alice_123",
      userName: "Alice Rahman",
      rating: 5,
      reviewText: "Self review must be blocked",
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp(),
    }));
    console.log("RULE_TEST_STAGE: page_reviews_passed");

    // Group moderators may approve regular members, but cannot promote roles.
    await assertSucceeds(alice.collection("groups").doc("group_123").set({
      name: "Moderation Regression Group",
      privacy: "PUBLIC",
      creatorId: "alice_123",
      adminIds: ["alice_123"],
      moderatorIds: ["bob_456"],
      membersCount: 1,
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(charlie.collection("group_members").doc("group_123_charlie_789").set({
      groupId: "group_123",
      groupPrivacy: "PUBLIC",
      groupAdminIds: ["alice_123"],
      userId: "charlie_789",
      userName: "Charlie Das",
      role: "MEMBER",
      status: "PENDING",
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("group_members").doc("group_123_charlie_789").update({
      status: "ACTIVE",
      updatedAt: serverTimestamp(),
    }));
    await assertFails(bob.collection("group_members").doc("group_123_charlie_789").update({
      role: "MODERATOR",
      updatedAt: serverTimestamp(),
    }));
    console.log("RULE_TEST_STAGE: group_moderation_passed");

    // Scheduled Reel drafts are private, owner-managed and publishable with clean public metadata.
    const scheduledAtMillis = Math.floor(Date.now()) + 60_000;
    await assertSucceeds(bob.collection("reel_drafts").doc("draft_123").set({
      creatorId: "bob_456",
      creatorName: "Bob Karim",
      videoUrl: "https://example.invalid/scheduled-reel.mp4",
      caption: "Scheduled draft",
      hashtags: [],
      visibility: "PUBLIC",
      isDraft: true,
      likesCount: 0,
      commentsCount: 0,
      sharesCount: 0,
      viewsCount: 0,
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("reel_drafts").doc("draft_123").update({
      scheduledAtMillis,
      isScheduled: true,
      updatedAt: serverTimestamp(),
    }));
    await assertFails(alice.collection("reel_drafts").doc("draft_123").get());
    await assertFails(alice.collection("reel_drafts").doc("draft_123").update({
      isScheduled: false,
      updatedAt: serverTimestamp(),
    }));
    await assertSucceeds(bob.collection("reels").doc("draft_123").set({
      creatorId: "bob_456",
      creatorName: "Bob Karim",
      videoUrl: "https://example.invalid/scheduled-reel.mp4",
      caption: "Scheduled draft",
      hashtags: [],
      visibility: "PUBLIC",
      likesCount: 0,
      commentsCount: 0,
      sharesCount: 0,
      viewsCount: 0,
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp(),
    }));
    await assertSucceeds(bob.collection("reel_drafts").doc("draft_123").delete());
    console.log("RULE_TEST_STAGE: scheduled_reels_passed");

    // Storage uploads must work only in the signed-in user's own media directory.
    const aliceStorage = env.authenticatedContext("alice_123").storage();
    const imageBytes = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
    await assertSucceeds(uploadBytes(
      ref(aliceStorage, "posts/alice_123/regression-test.jpg"),
      imageBytes,
      { contentType: "image/jpeg" }
    ));
    await assertSucceeds(uploadBytes(
      ref(aliceStorage, "messenger/alice_123/regression-test.jpg"),
      imageBytes,
      { contentType: "image/jpeg" }
    ));
    await assertFails(uploadBytes(
      ref(aliceStorage, "posts/bob_456/unauthorized.jpg"),
      imageBytes,
      { contentType: "image/jpeg" }
    ));
  } finally {
    await env.cleanup();
  }
});
