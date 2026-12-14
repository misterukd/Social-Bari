# Social-Bari Admin Backend

This directory contains the trusted Firebase Cloud Functions backend for the mobile Admin Panel.

## Callable functions

- `bootstrapOwner`: first-time OWNER claim; accepts only the fixed, verified founder Google account.
- `setStaffRole`: OWNER-only ADMIN/MODERATOR appointment or removal.
- `setUserDisabled`: OWNER-only Firebase Authentication suspension/restoration.
- `listUsers`: ADMIN/OWNER paged Auth-user list with minimal account metadata.
- `getAdminOverview`: ADMIN/OWNER aggregate counts only.
- `listStaff`: OWNER-only staff roster.
- `listAuditLogs`: OWNER-only audit metadata.

No callable returns Messenger message bodies or private conversation content. Audit entries record administrative actions and target identifiers only.

## Deploy

Deployment is deliberately separate from the Android APK build. From this directory, with the correct Firebase project selected and an authorized Owner operator:

```bash
cd functions
npm ci
npm run build
cd ..
firebase deploy --only functions
```

Cloud Functions deployment may require the Firebase project to use the Blaze billing plan. Check the Firebase Console billing status before deployment. Do not add a service-account JSON key to this repository or to the Android app.

## First-time activation

1. Deploy the functions.
2. Sign in to Social-Bari with the verified founder Google account configured in `src/index.ts`.
3. The Android app must call `bootstrapOwner` using Firebase Callable Functions.
4. Refresh the Firebase ID token before using Owner-only screens.

## Status

Backend source is committed to GitHub. It is not deployed to the user's Firebase project from this repository. The Android Admin Dashboard integration and end-to-end Firebase verification are still required before this is a usable Admin Control system.
