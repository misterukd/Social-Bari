const {
  initializeTestEnvironment,
  assertFails,
  assertSucceeds,
} = require("@firebase/rules-unit-testing");
const { test } = require("node:test");
const fs = require("node:fs");
const { ref, uploadBytes } = require("firebase/storage");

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
    const now = new Date(Date.now() - 1000);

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

    // Follow UI checks a deterministic absent ID before creating the follow.
    await assertSucceeds(alice.collection("follows").doc("alice_123_bob_456").get());
    await assertSucceeds(alice.collection("follows").doc("alice_123_bob_456").set({
      followerId: "alice_123",
      targetId: "bob_456",
      targetName: "Bob Karim",
      targetType: "USER",
      createdAt: now,
    }));

    // Direct Messenger chat creation and message send use the exact app document shape.
    const conversationId = "direct_alice_123_bob_456";
    await assertSucceeds(alice.collection("conversations").doc(conversationId).get());
    await assertSucceeds(alice.collection("conversations").doc(conversationId).set({
      type: "DIRECT",
      participantIds: ["alice_123", "bob_456"],
      adminIds: ["alice_123", "bob_456"],
      typingUserIds: [],
      unreadUserIds: [],
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(alice.collection("messages").doc("message_123").set({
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
    }));
    await assertSucceeds(bob.collection("messages").doc("message_123").get());
    await assertFails(charlie.collection("messages").doc("message_123").get());

    // WebRTC call signaling is limited to the two participants in the conversation.
    const callId = "call_alice_123_bob_456";
    await assertSucceeds(alice.collection("calls").doc(callId).set({
      conversationId,
      callerId: "alice_123",
      calleeId: "bob_456",
      participantIds: ["alice_123", "bob_456"],
      callType: "AUDIO",
      status: "RINGING",
      offerSdp: "v=0\\r\\no=alice 1 1 IN IP4 127.0.0.1",
      answerSdp: "",
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).get());
    await assertFails(charlie.collection("calls").doc(callId).get());
    await assertSucceeds(bob.collection("calls").doc(callId).collection("candidates").doc("bob_candidate_1").set({
      senderId: "bob_456",
      candidate: "candidate:1 1 UDP 2122260223 192.0.2.1 54400 typ host",
      sdpMid: "0",
      sdpMLineIndex: 0,
      createdAt: now,
    }));
    await assertFails(charlie.collection("calls").doc(callId).collection("candidates").doc("charlie_candidate_1").set({
      senderId: "charlie_789",
      candidate: "candidate:1 1 UDP 2122260223 192.0.2.2 54401 typ host",
      sdpMid: "0",
      sdpMLineIndex: 0,
      createdAt: now,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).update({
      answerSdp: "v=0\\r\\no=bob 1 1 IN IP4 127.0.0.1",
      status: "ACCEPTED",
      updatedAt: new Date(Date.now() - 500),
    }));
    await assertFails(alice.collection("calls").doc(callId).update({
      status: "REJECTED",
      updatedAt: new Date(Date.now() - 400),
    }));

    // Image-message documents and the conversation summary update must also succeed.
    await assertSucceeds(alice.collection("messages").doc("image_message_123").set({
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
    }));
    const later = new Date(Date.now() - 500);
    await assertSucceeds(alice.collection("conversations").doc(conversationId).update({
      lastMessageText: "Sent a photo",
      lastMessageSenderId: "alice_123",
      lastMessageAt: later,
      typingUserIds: [],
      unreadUserIds: ["bob_456"],
      updatedAt: later,
    }));
    await assertSucceeds(alice.collection("messages").doc("message_123").update({
      readByIds: ["alice_123", "bob_456"],
      updatedAt: later,
    }));

    // WebRTC signaling is limited to the two members of the existing conversation.
    const callId = "call_alice_bob_123";
    await assertSucceeds(alice.collection("calls").doc(callId).set({
      conversationId,
      callerId: "alice_123",
      calleeId: "bob_456",
      participantIds: ["alice_123", "bob_456"],
      callType: "VIDEO",
      status: "RINGING",
      offerSdp: "v=0\\r\\no=- offer",
      answerSdp: "",
      createdAt: now,
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("calls").doc(callId).get());
    await assertFails(charlie.collection("calls").doc(callId).get());
    await assertSucceeds(bob.collection("calls").doc(callId).update({
      status: "ACCEPTED",
      answerSdp: "v=0\\r\\no=- answer",
      updatedAt: later,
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
