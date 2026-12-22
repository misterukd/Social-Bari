# Security implementation status

- [x] Add an owner-only, idempotent legacy profile migration into individually protected profile-field documents. A migration marker is written atomically before legacy values are deleted.
- [x] Add per-field Public / Friends / Only Me policy metadata, profile-editor controls, and Firestore read enforcement for each field.
- [x] Add regression coverage for public, friend-only, private fields, legacy-document read blocking, and migration-marker-gated cleanup. Firestore Rules emulator tests passed in the latest successful security test run.
- [ ] Complete login hardening: email verification UX/state, re-authentication before sensitive account changes, and recovery/session guidance.
- [ ] Verify block/report enforcement across profile discovery, feed, comments, and notifications.
- [x] Add mutual block checks for friend-request creation, direct-chat creation, and direct-message reads/writes; emulator regression coverage added (pending run).
- [ ] Complete admin activity and role-permission audit coverage.
- [ ] Complete Android build/APK verification and device runtime smoke tests for profile editing, owner/friend/unrelated-user reads, and migration on existing accounts.

No production Firestore Rules deployment is performed by this phase. SMS-based Firebase Auth MFA remains excluded from Spark-only implementation; do not label ordinary SMS sign-in as MFA.
