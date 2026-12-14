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

## Deploy from GitHub Actions (recommended)

A manual deployment workflow is available at **Actions → Deploy Social-Bari Admin Backend → Run workflow**.

Before running it, add these two repository Actions secrets under **Settings → Secrets and variables → Actions → New repository secret**:

- `FIREBASE_SERVICE_ACCOUNT`: JSON contents of a dedicated Firebase deploy service account key. Grant only the permissions required to deploy Cloud Functions and access the target Firebase project. Never commit this JSON or send it in chat.
- `SOCIAL_BARI_OWNER_EMAIL`: exact email address of the founder's verified Google sign-in account.

Then run the workflow and enter the Firebase **Project ID** (not its display name). The workflow creates the parameter file only during the job, deploys Functions, and removes the temporary file afterward. Firebase Functions deployment may require the project to be on the Blaze billing plan. Review billing and potential usage charges before running.

## Deploy locally (alternative)

From this directory, with the correct Firebase project selected and an authorized Owner operator:

```bash
cd functions
npm ci
npm run build
cd ..
firebase deploy --only functions
```

## First-time activation

1. Deploy the functions.
2. Sign in to Social-Bari with the exact verified founder Google account configured in `SOCIAL_BARI_OWNER_EMAIL`.
3. From the deployed app, invoke `bootstrapOwner` once using Firebase Callable Functions. This assigns the OWNER custom claim.
4. Refresh the Firebase ID token before using Owner-only screens.

## Status

Backend source and a manual deployment workflow are committed to GitHub. The backend is **not yet deployed** to the user's Firebase project. Deployment still requires the two repository secrets, the correct Firebase Project ID, and a project eligible for Cloud Functions deployment. First-time Owner bootstrap and end-to-end verification remain required before production use.
