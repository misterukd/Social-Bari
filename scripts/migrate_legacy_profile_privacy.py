from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
rules = root / "firestore.rules"
s = repo.read_text(encoding="utf-8")
anchor = "    fun observePrivateAccount(userId: String): Flow<PrivateAccountInfo?> = flow {"
method = r'''    /** Owner-only, idempotent migration of legacy sensitive fields out of the public user document. */
    private suspend fun migrateLegacyProfileDetails(userId: String) {
        if (auth.currentUser?.uid != userId) return
        val userRef = db.collection("users").document(userId)
        val privateRef = userRef.collection("private").document("profileDetails")
        db.runTransaction { tx ->
            val publicSnapshot = tx.get(userRef)
            val privateSnapshot = tx.get(privateRef)
            if (!publicSnapshot.exists()) return@runTransaction null
            val keys = listOf("birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress")
            val legacyPresent = keys.any { publicSnapshot.contains(it) }
            if (!legacyPresent) return@runTransaction null
            fun value(key: String): String? =
                privateSnapshot.getString(key) ?: publicSnapshot.getString(key)
            val migrated = mutableMapOf<String, Any>(
                "userId" to userId,
                "updatedAt" to FieldValue.serverTimestamp()
            )
            keys.forEach { key ->
                value(key)?.takeIf { it.isNotBlank() }?.let { migrated[key] = it }
            }
            tx.set(privateRef, migrated, com.google.firebase.firestore.SetOptions.merge())
            tx.update(userRef, mapOf(
                "birthDate" to FieldValue.delete(),
                "gender" to FieldValue.delete(),
                "maritalStatus" to FieldValue.delete(),
                "bloodGroup" to FieldValue.delete(),
                "permanentAddress" to FieldValue.delete(),
                "updatedAt" to FieldValue.serverTimestamp()
            ))
            null
        }.await()
    }

'''
if "migrateLegacyProfileDetails" not in s:
    if s.count(anchor) != 1: raise SystemExit("Repository insertion anchor missing/ambiguous")
    s = s.replace(anchor, method + anchor, 1)
    call = '''                        if (publicProfile == null || auth.currentUser?.uid != userId) {
                            publicProfile
                        } else {
                            val privateDoc = db.collection("users").document(userId)'''
    call_new = '''                        if (publicProfile == null || auth.currentUser?.uid != userId) {
                            publicProfile
                        } else {
                            migrateLegacyProfileDetails(userId)
                            val privateDoc = db.collection("users").document(userId)'''
    if s.count(call) != 1: raise SystemExit("Profile hydration anchor missing/ambiguous")
    s = s.replace(call, call_new, 1)
    repo.write_text(s, encoding="utf-8")

r = rules.read_text(encoding="utf-8")
old = '''                         (isAdmin() && incoming().diff(existing()).affectedKeys().hasOnly(['accountStatus', 'updatedAt']))
                       );'''
new = '''                         (isAdmin() && incoming().diff(existing()).affectedKeys().hasOnly(['accountStatus', 'updatedAt'])) ||
                         (request.auth.uid == userId &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['birthDate', 'gender', 'maritalStatus', 'bloodGroup', 'permanentAddress', 'updatedAt']) &&
                          !('birthDate' in incoming()) && !('gender' in incoming()) &&
                          !('maritalStatus' in incoming()) && !('bloodGroup' in incoming()) &&
                          !('permanentAddress' in incoming()) &&
                          existsAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails) &&
                          getAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails).data.userId == request.auth.uid)
                       );'''
if "existsAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails)" not in r:
    if r.count(old) != 1: raise SystemExit("Firestore migration rule anchor missing/ambiguous")
    r = r.replace(old, new, 1)
    rules.write_text(r, encoding="utf-8")

assert "migrateLegacyProfileDetails(userId)" in repo.read_text(encoding="utf-8")
assert "getAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails)" in rules.read_text(encoding="utf-8")
print("Legacy profile migration added: owner-only transaction copies to private storage before deleting public legacy fields.")
