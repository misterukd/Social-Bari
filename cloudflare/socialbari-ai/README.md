# Social Bari AI Worker

Authenticated AI chat backend for the Social-Bari Android app. The Android APK contains only the Worker URL; the model API key stays in Cloudflare Worker secrets.

## Safeguards
- Verifies each Firebase ID token with Firebase Identity Toolkit.
- Approximate per-user Cloudflare rate limit: 10 requests per 60 seconds per Cloudflare location (not a strict global quota).
- At most 12 recent chat messages, 4,000 characters each.
- Only user/assistant roles are accepted; the system prompt is server-owned.
- Fixed OpenAI Chat Completions URL; clients cannot choose a provider URL.
- Does not read private Firestore data or claim to perform app actions.
- The Worker does not log chat prompts or return provider diagnostics. Prompts are forwarded to OpenAI to generate replies; users should not submit passwords, OTPs or sensitive data.

## Deploy
From this directory, set secrets and deploy:

    npx wrangler secret put AI_API_KEY
    npx wrangler secret put FIREBASE_WEB_API_KEY
    npx wrangler deploy

AI_API_KEY is an OpenAI API key. FIREBASE_WEB_API_KEY is the Web API key from the Social-Bari Firebase project configuration. Keep both in Cloudflare secrets; never put them in Android source, GitHub source, or the APK.

wrangler.toml configures AI_RATE_LIMIT (10 requests per user per 60 seconds). Confirm the binding is active in the Cloudflare deployment output/dashboard. The default model is gpt-4o-mini.

The app calls:
https://social-bari-ai.mister-ukd.workers.dev/chat

If your Cloudflare account uses another workers.dev subdomain, update SOCIAL_BARI_AI_ENDPOINT in SocialBariAiScreen.kt and rebuild.

## Cost and launch checklist
- OpenAI API usage is billed separately. Set a hard monthly budget and usage alert before enabling this for everyone.
- Test Firebase authentication, rate limiting, Bangla replies, provider failure handling and Android network behavior before public release.
- GitHub Actions does not deploy this Worker. Deploy it separately and verify /chat.
