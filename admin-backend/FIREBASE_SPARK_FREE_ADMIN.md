# Firebase Spark (Free) Admin Control

This mode deliberately does not deploy or call Firebase Cloud Functions. It uses the existing Firebase Authentication session and Firestore client SDK.

## Required Firestore Rules edits

Do **not** replace the whole Firestore ruleset. Apply these changes to the existing consolidated Social-Bari rules file, preserving Messenger, posts, groups, Storage-related references, and every existing match block.

1. Replace the existing `isAdmin()` helper with:

```rules
function isAdmin() {
  return isSignedIn() && (
    isOwner() ||
    (
      exists(/databases/$(database)/documents/admins/$(request.auth.uid)) &&
      get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.active == true &&
      get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.role in ['ADMIN', 'MODERATOR']
    )
  );
}
```

2. In the existing `match /admins/{userId}` block, keep the existing read rules and replace the denied writes with Owner-only writes:

```rules
allow create, update, delete: if isOwner();
```

3. In the existing `match /users/{userId}` update rule, change only the account-status branch from `isAdmin()` to `isOwner()`:

```rules
(isOwner() && incoming().diff(existing()).affectedKeys().hasOnly(['accountStatus', 'updatedAt']))
```

4. Add this new match block before the final closing braces:

```rules
match /admin_audit_logs/{logId} {
  allow get, list: if isOwner();
  allow create: if isOwner()
    && incoming().actorUid == request.auth.uid
    && incoming().action is string
    && incoming().action.size() <= 60
    && incoming().targetUid is string
    && incoming().targetUid.size() <= 128
    && incoming().details is string
    && incoming().details.size() <= 300
    && incoming().createdAt == request.time
    && incoming().keys().hasOnly(['actorUid', 'action', 'targetUid', 'details', 'createdAt']);
  allow update, delete: if false;
}
```

## Verified badge metadata

The Android app reads the minimal public badge document at `verified_badges/{uid}`. Only the Owner can create, update, or delete these documents. Signed-in users can read one badge document by UID; collection listing is denied. The document contains only `userId`, `badgeType`, `role` (staff only), `active`, `expiresAt` (subscribers only), and `updatedAt`.

Admin Control writes this public metadata together with the private `subscriptions/{uid}` entitlement when a 30-day subscription is granted or revoked. The app checks the expiration timestamp before rendering a subscriber badge. Owner, ADMIN, and MODERATOR badges are based on the Owner UID or Owner-managed active staff records.

## What works on Spark

- Owner-only appointment/removal of ADMIN and MODERATOR records in `admins/{uid}`.
- Firestore profile directory (up to 100 records per refresh).
- Pending report review/dismissal.
- Owner-only audit history.
- Owner-only profile status flag (`accountStatus`).

## Important limitations

- The profile status flag does **not** disable Firebase Authentication sign-in. The app's sign-in/session flow must separately enforce the flag before it can be treated as a real account suspension.
- Spark client SDK cannot securely list every Firebase Authentication account, disable Auth accounts, or run trusted server-only jobs. Those remain future Blaze/backend features.
- Dashboard figures are the number of profile/report records loaded in the current page, not authoritative total Auth-account counts.
- Admin operations depend on these Firestore Rules edits being applied first. The app build alone does not deploy rules.

## Safe deployment

Review the merged rules in Firebase Console before publishing. Do not paste this patch as a replacement ruleset. Existing Messenger rules must remain intact.


## Manual bKash/Nagad subscription payment review

The Android Admin Control screen reads pending requests from `subscription_payment_requests`.

Required request fields: `userId`, `paymentMethod` (BKASH/NAGAD), integer `amount` (BDT), `senderNumber`, `transactionId` (6–40 chars), `status` (PENDING), `createdAt`, and `updatedAt` (server timestamps).

Only the Owner or an active ADMIN can list and review requests. A request can move only once from PENDING to APPROVED or REJECTED. Approval atomically grants a 30-day subscription, activates the SUBSCRIBER badge, and appends an audit record. MODERATOR cannot approve payments. Publish the incremental root `firestore.rules` changes before enabling this UI; do not deploy Cloud Functions on Firebase Spark.

This is manual transaction review, not automatic bKash/Nagad gateway verification. The Admin must independently verify the transaction in the relevant bKash/Nagad account before approving.
