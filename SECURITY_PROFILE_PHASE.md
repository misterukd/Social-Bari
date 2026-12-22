# Social-Bari Profile & Account Security Phase

Branch: `premium-ui-redesign`

## Baseline verified from the current Android source

- Password recovery already calls Firebase Authentication `sendPasswordResetEmail` from the login screen.
- A blocked-account list and unblock action already exist in Settings; the Firestore `blocks` rules are owner-scoped.
- Report creation and admin moderation rules already exist under `reports`.
- Owner-only append-only Firestore audit records and Owner-controlled staff role rules already exist.
- Birth date, gender, marital status, blood group and permanent address were previously owner-only in `users/{uid}/private/profileDetails`; the new migration moves these and the other optional profile attributes into `users/{uid}/profileFields/{fieldId}` documents.
- Per-field `PUBLIC`, `FRIENDS`, and `ONLY_ME` choices now have profile-editor controls and Firestore read enforcement. The top-level profile visibility remains an outer profile-access gate.
- Legacy profile values are copied in an owner-only transaction; a `profileFields/_migration` completion marker is written atomically before old fields are removed. Unmigrated legacy documents are blocked from other users and staff until the owner migration runs.
- Firestore emulator regression coverage now exercises field-level access, legacy read blocking, and marker-gated cleanup; the latest test run passed.
- Firebase Authentication multi-factor enrollment/challenge is not implemented. Do not label SMS OTP login as MFA; second-factor enrollment must use Firebase Auth multi-factor APIs and a verified phone factor.

## Implementation sequence

1. **Per-field privacy — implemented, emulator-tested**: optional attributes are stored in individually addressable field documents with `PUBLIC`, `FRIENDS`, or `ONLY_ME` policy. Firestore Rules—not just UI—enforce reads. The global profile-visibility setting remains an outer gate.
2. **Legacy-data migration — implemented, emulator-tested**: owner-only, idempotent migration copies legacy public/private values into field documents and writes a completion marker atomically before deleting legacy values. Unmigrated legacy documents are hidden from non-owners and staff until migration runs.
3. **Account recovery and login security**: retain Firebase password-reset email; add explicit email verification state, re-authentication before sensitive account changes, and session/security guidance. Do not store passwords or OTPs.
4. **Real 2FA**: implement Firebase Auth phone multi-factor enrollment and sign-in challenge, not a second ordinary SMS sign-in method. Confirm Firebase project eligibility, SMS region policy, and billing/quotas before enabling production SMS. Keep recovery paths and unenrollment protections.
5. **Block/report**: verify block enforcement across friend requests, profile discovery, feed, comments, messaging, and notifications; preserve existing block/unblock UI and report moderation.
6. **Admin audit and role audit**: retain Owner-only append-only logs; log role grants/revocations, account moderation, report decisions, and security changes. Audit role checks across callable/backend and Firestore Rules; Owner remains distinct from ADMIN/MODERATOR.

## Release gates

- Firestore Rules emulator tests: public-field access, private-field denial, friend-only denial for unrelated users, legacy-document read blocking, and migration-marker-gated cleanup. The latest emulator regression run passed. A separate positive friend-only read case and signed-out matrix remain to be added.
- Migration tests: marker idempotency and legacy cleanup gate are covered; injected partial-failure and full existing-account device migration tests remain pending.
- Auth tests: password reset, email verification, re-authentication, MFA enrollment, MFA challenge, recovery and factor removal.
- Block/report tests across every affected feature.
- Admin tests: least privilege, immutable audit records, role revocation and Owner protection.
- Build success is not runtime/security verification. Do not deploy rules or enable MFA until the tests pass and the Firebase billing/feature prerequisites are confirmed.

## Deployment constraints

- Firestore rules and client-side Firestore features can remain on Firebase Spark if within free quotas.
- Trusted server-side Auth migration/admin operations and Firebase Auth SMS MFA may require Blaze or other billing/feature eligibility. The app must not silently enable paid services or deploy billing-dependent functions.
