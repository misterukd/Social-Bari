# Social Bari AI Worker

Authenticated AI chat backend for the Social-Bari Android app. Inference runs through the Cloudflare Workers AI binding; no OpenAI API key or other paid model-provider key is required.

## Free-plan usage

- Uses the Workers AI model `@cf/zai-org/glm-4.7-flash`, which Cloudflare lists as available on Workers Free.
- Workers Free includes 10,000 Neurons per day. The allowance is shared by all Workers AI usage in the Cloudflare account and resets daily at 00:00 UTC.
- When the free daily allowance is exhausted, inference requests fail until the allowance resets. This configuration does not automatically upgrade the account or switch to a paid provider.
- Check current usage in the Cloudflare dashboard. If the account is on Workers Paid, usage above the daily free allocation can be billed.
- An approximate per-user rate limit is configured at 10 requests per 60 seconds per Cloudflare location; it is not a strict global quota.

## Safeguards

- Verifies each Firebase ID token with Firebase Identity Toolkit.
- At most 12 recent chat messages, 4,000 characters each.
- Only user/assistant roles are accepted; the system prompt is server-owned.
- Does not read private Firestore data or claim to perform app actions.
- The Worker does not log chat prompts. Prompts are processed by Cloudflare Workers AI; users should not submit passwords, OTPs or sensitive data.

## Deploy

From this directory, add the Firebase Web API key as a Worker secret and deploy:

    npx wrangler secret put FIREBASE_WEB_API_KEY
    npx wrangler deploy

`FIREBASE_WEB_API_KEY` is the Web API key from the Social-Bari Firebase project configuration. Keep it in Cloudflare secrets; do not put it in Android source, GitHub source, or the APK. No `AI_API_KEY` is needed: the model is called through the Cloudflare `AI` binding configured in `wrangler.toml`.

The app calls:

https://social-bari-ai.mister-ukd.workers.dev/chat

If your Cloudflare account uses another workers.dev subdomain, update `SOCIAL_BARI_AI_ENDPOINT` in `SocialBariAiScreen.kt` and rebuild.

## Launch checklist

- Confirm the Cloudflare account is on Workers Free and monitor the shared daily Neurons allowance.
- Deploy this Worker and verify `/chat` using a signed-in Firebase test account.
- Test Bangla replies, rate limiting, provider failure handling and Android network behavior before public release.
- GitHub Actions does not deploy this Worker. Deploy it separately.
