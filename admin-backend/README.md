# Social-Bari Admin Backend

## Current deployment target: Firebase Spark (Free)

The Android Admin Control screen now uses Firebase Authentication and Firestore directly. It does not call or deploy Cloud Functions. See [FIREBASE_SPARK_FREE_ADMIN.md](FIREBASE_SPARK_FREE_ADMIN.md) for the required incremental Firestore Rules patch and limitations.

The Spark path supports Owner-managed staff records, profile listing, report moderation, and audit metadata. It does not provide secure Firebase Authentication user enumeration or Auth account disablement. The profile status field is not a substitute for disabling an Auth account.

## Future Blaze-compatible backend

The `functions/` source is retained for a future optional Blaze deployment. It contains trusted server-side operations such as Auth user listing, Auth account disablement, and server-side role management. Do not deploy it while remaining on Spark. Cloud Functions deployment may require Blaze billing and may incur usage charges.

## Security

- The Owner identity is fixed by Firebase Auth UID in the existing Firestore Rules.
- Staff role records are writable only by the Owner after applying the Spark Rules patch.
- Audit records are append-only and Owner-readable.
- Messenger private message contents are never surfaced in Admin Control.
- Never commit service-account JSON, private keys, or credentials.
