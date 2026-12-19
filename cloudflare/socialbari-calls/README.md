# Social-Bari background-call push Worker

Deploy this as a **separate** Cloudflare Worker named `social-bari-calls` (do not overwrite the existing message-notification Worker).

The app sends authenticated call invitations to:
`https://social-bari-calls.mister-ukd.workers.dev/send-call`

Set Worker variables/secrets:
- `FIREBASE_PROJECT_ID` = `social-bari`
- `FIREBASE_WEB_API_KEY` = the `current_key` in the app's `google-services.json`
- `FIREBASE_SERVICE_ACCOUNT_JSON` = complete JSON private-key file for a service account in project `social-bari` (store as a Cloudflare secret; never commit it)
- `FIRESTORE_DATABASE_ID` = `(default)`

The service account requires Firestore read access and Firebase Cloud Messaging send permission. The Worker validates the caller's Firebase ID token, checks that the Firestore call document is a live CALLING call created by that caller, avoids sending duplicate push when the recipient is actively foregrounded, and sends a high-priority data-only FCM message when the app is backgrounded. The recipient app changes the call to RINGING only after its incoming-call screen actually opens; an FCM API acceptance alone does not falsely mark the phone as ringing, reads the recipient's `users/{uid}/private/account.fcmToken`, and sends a high-priority data-only FCM message.

This is a separate one-time Cloudflare deployment; the Android build cannot deploy Cloudflare Worker code automatically.
