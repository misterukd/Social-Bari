# Social-Bari Profile & Account Security Phase

Branch: `premium-ui-redesign`

## Baseline verified from the current Android source

- Password recovery already calls Firebase Authentication `sendPasswordResetEmail` from the login screen.
- A blocked-account list and unblock action already exist in Settings; the Firestore `blocks` rules are owner-scoped.
- Report creation and admin moderation rules already exist under `reports`.
- Owner-only append-only Firestore audit records and Owner-controlled staff role rules already exist.
- Birth date, gender, marital status, blood group and permanent address are already written to `users/{uid}/private/profileDetails` and loaded only for the profile owner by the current repository patch.
- A single profile visibility setting exists, but independent per-field visibility is not implemented.
- Firebase Authentication multi-factor enrollment/challenge is not implemented. Do not label SMS OTP login as MFA; second-factor enrollment must use Firebase Auth multi-factor APIs and a verified phone factor.

## Implementation sequence

1. **Per-field privacy**: move optional profile attributes into individually addressable field documents; store an explicit `PUBLIC`, `FRIENDS`, or `ONLY_ME` policy with each value; enforce access in Firestore Rules, not just UI. Preserve existing profile reads and owner editing.
2. **Legacy-data migration**: migrate old public profile values into private/field documents before deleting the old fields. Make migration idempotent, owner-scoped, and observable. Never delete legacy values until the destination write succeeds. Audit migrated/failed counts. Existing legacy records remain exposed under the current public document rules until migration completes; a client-side UI toggle cannot fix this.
3. **Account recovery and login security**: retain Firebase password-reset email; add explicit email verification state, re-authentication before sensitive account changes, and session/security guidance. Do not store passwords or OTPs.
4. **Real 2FA**: implement Firebase Auth phone multi-factor enrollment and sign-in challenge, not a second ordinary SMS sign-in method. Confirm Firebase project eligibility, SMS region policy, and billing/quotas before enabling production SMS. Keep recovery paths and unenrollment protections.
5. **Block/report**: verify block enforcement across friend requests, profile discovery, feed, comments, messaging, and notifications; preserve existing block/unblock UI and report moderation.
6. **Admin audit and role audit**: retain Owner-only append-only logs; log role grants/revocations, account moderation, report decisions, and security changes. Audit role checks across callable/backend and Firestore Rules; Owner remains distinct from ADMIN/MODERATOR.

## Release gates

- Firestore Rules emulator tests: owner, friend, unrelated signed-in user, and signed-out cases for every field privacy level.
- Migration tests: idempotency, partial failure, legacy field cleanup only after successful copy, and no accidental deletion.
- Auth tests: password reset, email verification, re-authentication, MFA enrollment, MFA challenge, recovery and factor removal.
- Block/report tests across every affected feature.
- Admin tests: least privilege, immutable audit records, role revocation and Owner protection.
- Build success is not runtime/security verification. Do not deploy rules or enable MFA until the tests pass and the Firebase billing/feature prerequisites are confirmed.

## Deployment constraints

- Firestore rules and client-side Firestore features can remain on Firebase Spark if within free quotas.
- Trusted server-side Auth migration/admin operations and Firebase Auth SMS MFA may require Blaze or other billing/feature eligibility. The app must not silently enable paid services or deploy billing-dependent functions.
