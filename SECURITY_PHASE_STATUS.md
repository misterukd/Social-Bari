# Security implementation status

- [x] Add an owner-only, idempotent legacy profile migration into individually protected profile-field documents. A migration marker is written atomically before legacy values are deleted.
- [x] Add per-field Public / Friends / Only Me policy metadata, profile-editor controls, and Firestore read enforcement for each field.
- [x] Add regression coverage for public, friend-only, private fields, legacy-document read blocking, and migration-marker-gated cleanup. The Firestore/Storage emulator suite passed after adding active-staff append tests and inactive-staff denial.
- [x] Add Firebase email-verification status refresh and resend action to Account & Security settings (English/Bengali UI), plus a Google Account recovery link; Android build/runtime verification pending.
- [x] Add mutual block checks for friend-request creation, direct-chat creation, and direct-message reads/writes; deny direct post/comment reads after either participant blocks.
- [x] Add reactive client filtering for the current user's block list across public feed, comments, profile discovery, friend lists/requests, notifications, and inbox conversations.
- [x] Require fixed Owner UID or an active approved ADMIN/MODERATOR role for moderation dashboard access.
- [x] Add staff-appendable, Owner-readable, immutable admin audit events. Report status, enforcement action, and audit event are written in one Firestore batch.
- [x] Add Owner-only Activity & Roles dashboard showing staff-role roster and recent admin audit events.
- [x] Firestore/Storage emulator regression suite passed for per-field privacy, legacy migration, block/report rules, Owner role grants, active staff audit append, inactive staff denial, and Owner-only audit reads. Owner dashboard UI is still awaiting Android build verification.
- [ ] Complete block/report enforcement across all search surfaces and any remaining notification/deep-link entry points. Firestore Rules cannot silently filter query results; app repositories must filter their result sets.
- [x] Add a recent-Google-sign-in guard before account deletion so profile data is not removed when Firebase would reject a stale-auth delete; require a fresh Google sign-in after the four-minute safety window.
- [ ] Add a guided in-app re-authentication flow for other sensitive account changes if such account credentials are introduced; current sign-in is Google-based.
- [ ] Complete Android build/APK verification and device runtime smoke tests for email verification, profile editing, privacy/migration, blocked-user surfaces, and Owner Activity & Roles.

No production Firestore Rules deployment is performed by this phase. SMS-based Firebase Auth MFA remains excluded from Spark-only implementation; do not label ordinary SMS sign-in as MFA.
