# Security implementation status

- [x] Add an owner-only, idempotent legacy profile migration into individually protected profile-field documents. A migration marker is written atomically before legacy values are deleted.
- [x] Add per-field Public / Friends / Only Me policy metadata, profile-editor controls, and Firestore read enforcement for each field.
- [x] Add regression coverage for public, friend-only, private fields, legacy-document read blocking, and migration-marker-gated cleanup. Latest confirmed emulator test run passed before the additional block/report/admin test cases.
- [x] Add Firebase email-verification status refresh and resend action to Account & Security settings (English/Bengali UI); Google-provider users normally arrive with a verified provider email. Build and device verification pending.
- [x] Add mutual block checks for friend-request creation, direct-chat creation, and direct-message reads/writes; add direct post/comment read denial after either participant blocks.
- [x] Add report privacy regression coverage (reporter and Owner can read; unrelated reported user cannot).
- [x] Add owner-only staff-role grant and append-only admin audit-log regression coverage.
- [ ] Complete block/report enforcement across feed list filtering, profile discovery, comment list filtering, and notifications. Firestore Rules cannot silently filter query results; client repositories must exclude either-way-blocked authors/participants.
- [ ] Add re-authentication before sensitive account changes and improve recovery/session guidance. Account deletion currently relies on Firebase's recent-login requirement and surfaces its error.
- [ ] Run the full Firestore/Storage emulator regression suite after the newest block/report/admin changes.
- [ ] Complete Android build/APK verification and device runtime smoke tests for email verification, profile editing, owner/friend/unrelated-user reads, migration on existing accounts, and blocked-user surfaces.

No production Firestore Rules deployment is performed by this phase. SMS-based Firebase Auth MFA remains excluded from Spark-only implementation; do not label ordinary SMS sign-in as MFA.
