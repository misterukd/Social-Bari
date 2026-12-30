const {
  initializeTestEnvironment,
  assertFails,
  assertSucceeds,
} = require("@firebase/rules-unit-testing");
const { test } = require("node:test");
const fs = require("node:fs");
const { ref, uploadBytes } = require("firebase/storage");
const { serverTimestamp } = require("firebase/firestore");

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
    const eve = env.authenticatedContext("eve_888").firestore();
    const now = new Date(Date.now() - 1000);
    const later = new Date(Date.now() - 500);
    const owner = env.authenticatedContext("gQ2eobETkpPdnNtP0UU18XBMag43").firestore();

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

    console.log("RULE_TEST_STAGE: messenger_message_requests");
    const requestId = "alice_123_bob_456";
    await labeled("MESSAGE_REQUEST_CREATE", () => assertSucceeds(alice.collection("messenger_requests").doc(requestId).set({
      senderId: "alice_123",
      receiverId: "bob_456",
      senderName: "Alice Rahman",
      status: "PENDING",
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp(),
    })));
    await labeled("MESSAGE_REQUEST_RECIPIENT_QUERY", () => assertSucceeds(bob.collection("messenger_requests").where("receiverId", "==", "bob_456").where("status", "==", "PENDING").get()));
    await assertFails(charlie.collection("messenger_requests").doc(requestId).get());
    await assertFails(charlie.collection("messenger_requests").doc(requestId).update({ status: "ACCEPTED", updatedAt: serverTimestamp() }));
    await labeled("MESSAGE_REQUEST_ACCEPT", () => assertSucceeds(bob.collection("messenger_requests").doc(requestId).update({
      status: "ACCEPTED",
      conversationId: "direct_alice_123_bob_456",
      updatedAt: serverTimestamp(),
    })));
    await assertFails(alice.collection("messenger_requests").doc(requestId).update({ status: "REJECTED", updatedAt: serverTimestamp() }));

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
    await labeled("CONVERSATION_SUMMARY_UPDATE", () => assertSucceeds(alice.collection("conversations").doc(conversationId).update({
      lastMessageText: "Sent a photo",
      lastMessageSenderId: "alice_123",
      lastMessageAt: later,
      typingUserIds: [],
      unreadUserIds: ["bob_456"],
      updatedAt: later,
    })));
    await labeled("DISAPPEARING_MESSAGES_SETTING", () => assertSucceeds(alice.collection("conversations").doc(conversationId).update({
      disappearingAfterSeconds: 86400,
      updatedAt: new Date(Date.now() - 300),
    })));
    await labeled("PER_USER_CHAT_HIDE", () => assertSucceeds(alice.collection("conversations").doc(conversationId).update({
      hiddenForIds: ["alice_123"],
      updatedAt: new Date(Date.now() - 200),
    })));
    await labeled("EXPIRED_MESSAGE_CREATE", () => assertSucceeds(alice.collection("messages").doc("expired_message_123").set({
      conversationId,
      participantIds: ["alice_123", "bob_456"],
      senderId: "alice_123",
      senderName: "Alice Rahman",
      text: "This message has expired",
      mediaType: "TEXT",
      deliveredToIds: ["alice_123"],
      readByIds: ["alice_123"],
      edited: false,
      deleted: false,
      expiresAt: new Date(Date.now() - 1000),
      createdAt: now,
      updatedAt: now,
    })));
    await labeled("RECIPIENT_EXPIRED_MESSAGE_DELETE", () => assertSucceeds(bob.collection("messages").doc("expired_message_123").delete()));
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
    await labeled("BOB_INCOMING_CALL_HISTORY_QUERY", () => assertSucceeds(bob.collection("calls").where("calleeId", "==", "bob_456").get()));
    await labeled("ALICE_OUTGOING_CALL_HISTORY_QUERY", () => assertSucceeds(alice.collection("calls").where("callerId", "==", "alice_123").get()));
    await labeled("CHARLIE_FOREIGN_CALL_HISTORY_QUERY_DENIED", () => assertFails(charlie.collection("calls").where("calleeId", "==", "bob_456").get()));
    await labeled("BOB_UNFILTERED_CALL_LIST_DENIED", () => assertFails(bob.collection("calls").get()));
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

    console.log("RULE_TEST_STAGE: messenger_group_management");
    const groupId = "group_alice_bob_charlie";
    const group = alice.collection("conversations").doc(groupId);
    await labeled("GROUP_CREATE_WITH_ADMIN_AND_MODERATOR", () => assertSucceeds(group.set({
      type: "GROUP",
      participantIds: ["alice_123", "bob_456", "charlie_789"],
      adminIds: ["alice_123"],
      moderatorIds: ["bob_456"],
      typingUserIds: [],
      unreadUserIds: [],
      title: "Social Bari Test Group",
      inviteEnabled: true,
      createdAt: now,
      updatedAt: now,
    })));
    await labeled("GROUP_ADMIN_RENAME_AND_INVITE", () => assertSucceeds(group.update({
      title: "Updated Group",
      inviteCode: "abc123def456",
      inviteEnabled: true,
      updatedAt: later,
    })));
    await labeled("GROUP_INVITE_NON_MEMBER_CAN_PREVIEW", () => assertSucceeds(eve.collection("conversations").doc(groupId).get()));
    await labeled("GROUP_INVITE_NON_MEMBER_CAN_JOIN", () => assertSucceeds(eve.collection("conversations").doc(groupId).update({
      participantIds: ["alice_123", "bob_456", "charlie_789", "eve_888"],
      updatedAt: new Date(Date.now() - 450),
    })));
    await labeled("GROUP_INVITE_NON_MEMBER_CANNOT_CHANGE_TITLE", () => assertFails(eve.collection("conversations").doc(groupId).update({
      title: "Unauthorized invite edit",
      participantIds: ["alice_123", "bob_456", "charlie_789", "eve_888"],
      updatedAt: new Date(Date.now() - 425),
    })));
    await labeled("GROUP_MEMBER_CANNOT_RENAME", () => assertFails(charlie.collection("conversations").doc(groupId).update({
      title: "Unauthorized title",
      updatedAt: new Date(Date.now() - 400),
    })));
    await labeled("GROUP_MODERATOR_ADD_MEMBER", () => assertSucceeds(bob.collection("conversations").doc(groupId).update({
      participantIds: ["alice_123", "bob_456", "charlie_789", "eve_888", "dave_999"],
      updatedAt: new Date(Date.now() - 300),
    })));
    await labeled("GROUP_MODERATOR_CANNOT_PROMOTE_ADMIN", () => assertFails(bob.collection("conversations").doc(groupId).update({
      adminIds: ["alice_123", "bob_456"],
      updatedAt: new Date(Date.now() - 200),
    })));
    await labeled("GROUP_MEMBER_CAN_LEAVE", () => assertSucceeds(charlie.collection("conversations").doc(groupId).update({
      participantIds: ["alice_123", "bob_456", "eve_888", "dave_999"],
      updatedAt: new Date(Date.now() - 100),
    })));
    await labeled("GROUP_NON_ADMIN_CANNOT_DELETE", () => assertFails(bob.collection("conversations").doc(groupId).delete()));
    await labeled("GROUP_ADMIN_CAN_DELETE", () => assertSucceeds(alice.collection("conversations").doc(groupId).delete()));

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
