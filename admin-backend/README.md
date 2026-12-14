# Social-Bari Admin Backend

This directory contains the trusted Firebase Cloud Functions backend for the mobile Admin Panel.

## Callable functions

- `bootstrapOwner`: first-time OWNER claim; accepts only the verified founder Google account whose email is explicitly configured at deploy time.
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
2. During deployment, set `SOCIAL_BARI_OWNER_EMAIL` to the exact verified founder Google account email; never commit that value to source control. Sign in to Social-Bari with that account.
3. From the deployed app, the signed-in founder account must invoke `bootstrapOwner` using Firebase Callable Functions. (The current dashboard includes the management UI; first-time Owner bootstrap still needs to be invoked once.)
4. Refresh the Firebase ID token before using Owner-only screens.

## Status

Backend source is committed to GitHub. It is not deployed to the user's Firebase project from this repository. The Android Admin Dashboard is integrated by the APK workflow. Firebase deployment, first-time Owner bootstrap, and end-to-end verification remain required before production use.
