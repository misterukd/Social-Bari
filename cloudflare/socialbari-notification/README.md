# Social-Bari message notification Worker

Deploy as a separate Cloudflare Worker named `social-bari-notification`; do not replace `social-bari-calls`.

Endpoint used by the Android app:
`https://social-bari-notification.mister-ukd.workers.dev/send-message`

Required Cloudflare variables/secrets:
- `FIREBASE_PROJECT_ID` = `social-bari`
- `FIREBASE_WEB_API_KEY` = `current_key` from the app's `google-services.json`
- `FIREBASE_SERVICE_ACCOUNT_JSON` = full Firebase service-account JSON (Cloudflare secret only; never commit its contents)
- `FIRESTORE_DATABASE_ID` = `(default)`

The service account needs Firestore read access and Firebase Cloud Messaging send permission. The Worker verifies the sender's Firebase ID token, verifies that the message belongs to that sender and conversation, finds the other conversation participant, reads `users/{recipient}/private/account.fcmToken`, and sends a high-priority data-only FCM message with a four-week TTL. FCM can deliver it when the recipient reconnects, subject to Android/Google Play services delivery limits and notification permission.

Deploy this Worker separately from the Android APK. After deployment, send a test message to a device that is offline, reconnect it, and confirm that the status-bar alert arrives. Android bubbles are also subject to the user's system-level bubble setting.
