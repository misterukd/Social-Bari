import { initializeApp } from "firebase-admin/app";
import { getAuth, UserRecord } from "firebase-admin/auth";
import { FieldValue, getFirestore } from "firebase-admin/firestore";
import { HttpsError, onCall } from "firebase-functions/v2/https";
import { defineString } from "firebase-functions/params";

initializeApp();

const db = getFirestore();
const OWNER_EMAIL = defineString("SOCIAL_BARI_OWNER_EMAIL");
type StaffRole = "ADMIN" | "MODERATOR";
type AuthContext = { uid: string; token: Record<string, unknown> };

function requireSignedIn(request: { auth?: { uid: string; token: Record<string, unknown> } | null }): AuthContext {
  if (!request.auth) throw new HttpsError("unauthenticated", "Please sign in first.");
  return request.auth;
}

function isVerifiedOwner(auth: AuthContext): boolean {
  return auth.token.email_verified === true &&
    typeof auth.token.email === "string" &&
    auth.token.email.toLowerCase() === OWNER_EMAIL.value().toLowerCase();
}

async function requireOwner(request: { auth?: { uid: string; token: Record<string, unknown> } | null }): Promise<AuthContext> {
  const auth = requireSignedIn(request);
  if (isVerifiedOwner(auth)) return auth;
  const user = await getAuth().getUser(auth.uid);
  if (user.customClaims?.role === "OWNER") return auth;
  throw new HttpsError("permission-denied", "Only the Social-Bari Owner can perform this action.");
}

async function requireAdmin(request: { auth?: { uid: string; token: Record<string, unknown> } | null }): Promise<AuthContext> {
  const auth = requireSignedIn(request);
  const user = await getAuth().getUser(auth.uid);
  const role = user.customClaims?.role;
  if (isVerifiedOwner(auth) || role === "OWNER" || role === "ADMIN") return auth;
  throw new HttpsError("permission-denied", "Admin permission is required.");
}

function validUid(value: unknown): value is string {
  return typeof value === "string" && value.length > 0 && value.length <= 128;
}

function safeUser(user: UserRecord) {
  return {
    uid: user.uid,
    email: user.email ?? null,
    displayName: user.displayName ?? null,
    photoURL: user.photoURL ?? null,
    disabled: user.disabled,
    emailVerified: user.emailVerified,
    creationTime: user.metadata.creationTime,
    lastSignInTime: user.metadata.lastSignInTime
  };
}

async function writeAudit(actorUid: string, action: string, targetUid?: string, details?: Record<string, unknown>) {
  await db.collection("admin_audit_logs").add({
    actorUid, action, ...(targetUid ? { targetUid } : {}),
    ...(details ?? {}), createdAt: FieldValue.serverTimestamp()
  });
}

/** First-time bootstrap; only the fixed, verified founder account can claim OWNER. */
export const bootstrapOwner = onCall(async (request) => {
  const auth = requireSignedIn(request);
  if (!isVerifiedOwner(auth)) {
    throw new HttpsError("permission-denied", "The verified founder Google account is required.");
  }
  const user = await getAuth().getUser(auth.uid);
  await getAuth().setCustomUserClaims(auth.uid, { ...(user.customClaims ?? {}), role: "OWNER" });
  await db.collection("admins").doc(auth.uid).set({
    userId: auth.uid, email: OWNER_EMAIL.value(), role: "OWNER", active: true,
    createdAt: FieldValue.serverTimestamp(), updatedAt: FieldValue.serverTimestamp()
  }, { merge: true });
  await writeAudit(auth.uid, "OWNER_BOOTSTRAP", auth.uid);
  return { success: true, role: "OWNER" };
});

/** Owner-only staff appointment/removal. */
export const setStaffRole = onCall(async (request) => {
  const owner = await requireOwner(request);
  const targetUid = request.data?.targetUid;
  const role = request.data?.role as StaffRole;
  const active = request.data?.active !== false;
  if (!validUid(targetUid) || (role !== "ADMIN" && role !== "MODERATOR")) {
    throw new HttpsError("invalid-argument", "A valid targetUid and ADMIN or MODERATOR role are required.");
  }
  if (targetUid === owner.uid) throw new HttpsError("failed-precondition", "The Owner role cannot be changed.");
  const target = await getAuth().getUser(targetUid);
  if (target.email?.toLowerCase() === OWNER_EMAIL.value().toLowerCase()) {
    throw new HttpsError("failed-precondition", "The Owner account cannot be reassigned.");
  }
  const claims = { ...(target.customClaims ?? {}) };
  if (active) claims.role = role; else delete claims.role;
  await getAuth().setCustomUserClaims(targetUid, claims);
  const ref = db.collection("admins").doc(targetUid);
  if (active) {
    await ref.set({
      userId: targetUid, email: target.email ?? null, role, active: true,
      createdBy: owner.uid, updatedAt: FieldValue.serverTimestamp(),
      createdAt: FieldValue.serverTimestamp()
    }, { merge: true });
  } else {
    await ref.delete();
  }
  await writeAudit(owner.uid, active ? "STAFF_ROLE_ASSIGNED" : "STAFF_ROLE_REMOVED", targetUid, { role });
  return { success: true, targetUid, role: active ? role : null, active };
});

/** Owner-only account suspension/restoration using Firebase Authentication. */
export const setUserDisabled = onCall(async (request) => {
  const owner = await requireOwner(request);
  const targetUid = request.data?.targetUid;
  const disabled = request.data?.disabled;
  if (!validUid(targetUid) || typeof disabled !== "boolean") {
    throw new HttpsError("invalid-argument", "targetUid and boolean disabled are required.");
  }
  if (targetUid === owner.uid) throw new HttpsError("failed-precondition", "The Owner cannot disable their own account.");
  await getAuth().updateUser(targetUid, { disabled });
  await writeAudit(owner.uid, disabled ? "USER_DISABLED" : "USER_ENABLED", targetUid);
  return { success: true, targetUid, disabled };
});

/** Admin/Owner only. Returns a bounded page of Auth users; never exposes private profile data. */
export const listUsers = onCall(async (request) => {
  await requireAdmin(request);
  const pageSize = Math.min(Math.max(Number(request.data?.pageSize) || 50, 1), 100);
  const pageToken = typeof request.data?.pageToken === "string" ? request.data.pageToken : undefined;
  const page = await getAuth().listUsers(pageSize, pageToken);
  return {
    users: page.users.map(safeUser),
    nextPageToken: page.pageToken ?? null
  };
});

/** Admin/Owner only. Counts are aggregate metadata, not message or private conversation content. */
export const getAdminOverview = onCall(async (request) => {
  await requireAdmin(request);
  const [reports, listings, staff] = await Promise.all([
    db.collection("reports").count().get(),
    db.collection("marketplace_listings").count().get(),
    db.collection("admins").count().get()
  ]);
  let totalUsers = 0;
  let pageToken: string | undefined;
  do {
    const page = await getAuth().listUsers(1000, pageToken);
    totalUsers += page.users.length;
    pageToken = page.pageToken;
  } while (pageToken);
  return {
    totalUsers,
    reportCount: reports.data().count,
    listingCount: listings.data().count,
    staffCount: staff.data().count
  };
});

/** Owner only; audit records are paged and contain action metadata only. */
export const listAuditLogs = onCall(async (request) => {
  const owner = await requireOwner(request);
  const limit = Math.min(Math.max(Number(request.data?.limit) || 50, 1), 100);
  const snapshot = await db.collection("admin_audit_logs")
    .orderBy("createdAt", "desc").limit(limit).get();
  return {
    logs: snapshot.docs.map((doc) => ({ id: doc.id, ...doc.data() })),
    ownerUid: owner.uid
  };
});

/** Owner only staff roster. */
export const listStaff = onCall(async (request) => {
  await requireOwner(request);
  const snapshot = await db.collection("admins").limit(200).get();
  return { staff: snapshot.docs.map((doc) => ({ uid: doc.id, ...doc.data() })) };
});
