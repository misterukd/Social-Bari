const { initializeTestEnvironment, assertFails, assertSucceeds } = require("@firebase/rules-unit-testing");
const { test } = require("node:test");
const fs = require("node:fs");

const PROJECT_ID = "demo-no-project";
const [host, portText] = (process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8080").split(":");
const port = Number(portText);

test("profile fields honor visibility and personal details stay owner-only", async () => {
  const env = await initializeTestEnvironment({
    projectId: PROJECT_ID,
    firestore: { rules: fs.readFileSync("./firestore.rules", "utf8"), host, port }
  });
  try {
    const ownerId = "profile_owner_1";
    const readerId = "profile_reader_1";
    const now = new Date(Date.now() - 1000);
    await env.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();
      await adminDb.collection("users").doc(ownerId).set({
        userId: ownerId, fullName: "Profile Owner", username: "profile_owner",
        profileVisibility: "PUBLIC", birthDate: "1995-01-01", friendsCount: 0, followersCount: 0, followingCount: 0,
        onboardingComplete: true, createdAt: now, updatedAt: now
      });
      await adminDb.collection("users").doc(ownerId).collection("profileFields").doc("birthDate").set({
        ownerId, fieldId: "birthDate", value: "1995-01-01", visibility: "PUBLIC", updatedAt: now
      });
    });
    const owner = env.authenticatedContext(ownerId).firestore();
    const reader = env.authenticatedContext(readerId).firestore();
    const fields = owner.collection("users").doc(ownerId).collection("profileFields");

    await assertSucceeds(owner.collection("users").doc(ownerId).get());
    await assertFails(reader.collection("users").doc(ownerId).get());

    await assertSucceeds(fields.doc("occupation").set({
      ownerId, fieldId: "occupation", value: "Teacher", visibility: "PUBLIC", updatedAt: now
    }));
    await assertSucceeds(reader.collection("users").doc(ownerId).collection("profileFields").doc("occupation").get());
    await assertSucceeds(reader.collection("users").doc(ownerId).collection("profileFields")
      .where("ownerId", "==", ownerId).where("visibility", "==", "PUBLIC").where("fieldId", "in", ["nickname", "occupation", "workplace", "education", "website", "interests", "favoriteQuote", "familyInfo", "skills", "languages", "favoriteSong", "favoriteMovie", "favoriteBook"]).get());

    await assertSucceeds(fields.doc("favoriteBook").set({
      ownerId, fieldId: "favoriteBook", value: "Private choice", visibility: "ONLY_ME", updatedAt: now
    }));
    await assertFails(reader.collection("users").doc(ownerId).collection("profileFields").doc("favoriteBook").get());
    // Even a legacy record incorrectly marked PUBLIC must never expose personal data.
    await assertFails(reader.collection("users").doc(ownerId).collection("profileFields").doc("birthDate").get());
    await assertFails(reader.collection("users").doc(ownerId).collection("profileFields").doc("occupation").set({
      ownerId: readerId, fieldId: "occupation", value: "Injected", visibility: "PUBLIC", updatedAt: now
    }));

    const privateRef = owner.collection("users").doc(ownerId).collection("private").doc("profileDetails");
    await assertSucceeds(privateRef.set({
      userId: ownerId, birthDate: "1995-01-01", gender: "Prefer not to say", updatedAt: now
    }));
    await assertSucceeds(privateRef.get());
    await assertFails(reader.collection("users").doc(ownerId).collection("private").doc("profileDetails").get());
    await assertFails(reader.collection("users").doc(ownerId).collection("private").doc("profileDetails").set({
      userId: readerId, birthDate: "2000-01-01", updatedAt: now
    }));
  } finally {
    await env.cleanup();
  }
});
