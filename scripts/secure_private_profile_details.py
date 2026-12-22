#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
model = root / "app/src/main/java/com/example/data/model/SocialBariModels.kt"
repo = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
rules = root / "firestore.rules"

def replace_once(path, old, new):
    s = path.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise SystemExit(f"{path}: expected one anchor, found {s.count(old)}: {old[:100]!r}")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")

# Keep the existing UserProfile API intact, but hydrate sensitive fields only from the owner-only subcollection.
replace_once(repo,
'''                    else snapshot.toObject(
                        UserProfile::class.java,
                        DocumentSnapshot.ServerTimestampBehavior.ESTIMATE
                    )''',
'''                    else {
                        val publicProfile = snapshot.toObject(
                            UserProfile::class.java,
                            DocumentSnapshot.ServerTimestampBehavior.ESTIMATE
                        )
                        if (publicProfile == null || auth.currentUser?.uid != userId) {
                            publicProfile
                        } else {
                            val privateDoc = db.collection("users").document(userId)
                                .collection("private").document("profileDetails").get().await()
                            publicProfile.copy(
                                birthDate = privateDoc.getString("birthDate"),
                                gender = privateDoc.getString("gender"),
                                maritalStatus = privateDoc.getString("maritalStatus"),
                                bloodGroup = privateDoc.getString("bloodGroup"),
                                permanentAddress = privateDoc.getString("permanentAddress")
                            )
                        }
                    }''')

# Remove sensitive values from the publicly readable users/{uid} document.
replace_once(repo,
'''                    "birthDate" to cleanBirthDate,
                    "gender" to cleanGender,
                    "maritalStatus" to cleanMaritalStatus,
                    "bloodGroup" to cleanBloodGroup,
                    "permanentAddress" to cleanPermanentAddress,
''','')

# Store sensitive profile details in users/{uid}/private/profileDetails.
replace_once(repo,
'''            batch.commit().await()
            Result.success(Unit)''',
'''            batch.set(
                userRef.collection("private").document("profileDetails"),
                mapOf(
                    "userId" to uid,
                    "birthDate" to cleanBirthDate,
                    "gender" to cleanGender,
                    "maritalStatus" to cleanMaritalStatus,
                    "bloodGroup" to cleanBloodGroup,
                    "permanentAddress" to cleanPermanentAddress,
                    "updatedAt" to FieldValue.serverTimestamp()
                ),
                SetOptions.merge()
            )
            batch.commit().await()
            Result.success(Unit)''')

# Add owner-only rules for the private profile document without widening other private documents.
r = rules.read_text(encoding="utf-8")
anchor = '''        allow create: if isSignedIn() && isValidId(userId) && isValidId(docId) && request.auth.uid == userId &&
                         incoming().userId == request.auth.uid &&'''
if r.count(anchor) != 1:
    raise SystemExit("Firestore private create anchor missing/ambiguous")
r = r.replace(anchor, '''        allow create: if isSignedIn() && isValidId(userId) && isValidId(docId) && request.auth.uid == userId &&
                         (docId == 'profileDetails'
                           ? incoming().keys().hasAll(['userId', 'updatedAt']) &&
                             incoming().keys().hasOnly(['userId', 'birthDate', 'gender', 'maritalStatus', 'bloodGroup', 'permanentAddress', 'updatedAt']) &&
                             incoming().userId == request.auth.uid &&
                             (!('birthDate' in incoming()) || (incoming().birthDate is string && incoming().birthDate.size() <= 10)) &&
                             (!('gender' in incoming()) || (incoming().gender is string && incoming().gender.size() <= 40)) &&
                             (!('maritalStatus' in incoming()) || (incoming().maritalStatus is string && incoming().maritalStatus.size() <= 40)) &&
                             (!('bloodGroup' in incoming()) || (incoming().bloodGroup is string && incoming().bloodGroup.size() <= 5)) &&
                             (!('permanentAddress' in incoming()) || (incoming().permanentAddress is string && incoming().permanentAddress.size() <= 240))
                           : incoming().userId == request.auth.uid &&''', 1)
# Close the conditional around the original private-account create validation.
old = '''                         isValidPrivateAccountInfo(incoming());

        allow update:'''
new = '''                         isValidPrivateAccountInfo(incoming()));

        allow update:'''
if r.count(old) != 1:
    raise SystemExit("Firestore private create closing anchor missing/ambiguous")
r = r.replace(old, new, 1)
# Update rule: profileDetails can only be modified by its owner and only within its field allowlist.
old = '''        allow update: if isSignedIn() && isValidId(userId) && isValidId(docId) && request.auth.uid == userId &&
                         isValidPrivateAccountInfo(incoming()) &&'''
new = '''        allow update: if isSignedIn() && isValidId(userId) && isValidId(docId) && request.auth.uid == userId &&
                         (docId == 'profileDetails'
                           ? incoming().userId == request.auth.uid &&
                             incoming().diff(existing()).affectedKeys().hasOnly(['birthDate', 'gender', 'maritalStatus', 'bloodGroup', 'permanentAddress', 'updatedAt']) &&
                             (!('birthDate' in incoming()) || (incoming().birthDate is string && incoming().birthDate.size() <= 10)) &&
                             (!('gender' in incoming()) || (incoming().gender is string && incoming().gender.size() <= 40)) &&
                             (!('maritalStatus' in incoming()) || (incoming().maritalStatus is string && incoming().maritalStatus.size() <= 40)) &&
                             (!('bloodGroup' in incoming()) || (incoming().bloodGroup is string && incoming().bloodGroup.size() <= 5)) &&
                             (!('permanentAddress' in incoming()) || (incoming().permanentAddress is string && incoming().permanentAddress.size() <= 240))
                           : isValidPrivateAccountInfo(incoming()) &&'''
if r.count(old) != 1:
    raise SystemExit("Firestore private update anchor missing/ambiguous")
r = r.replace(old, new, 1)
old = '''                         incoming().diff(existing()).affectedKeys().hasOnly([
                           'email', 'birthDate', 'fcmToken', 'preferredLanguage', 'themeMode', 'updatedAt'
                         ]);

        allow delete:'''
new = '''                         incoming().diff(existing()).affectedKeys().hasOnly([
                           'email', 'birthDate', 'fcmToken', 'preferredLanguage', 'themeMode', 'updatedAt'
                         ]));

        allow delete:'''
if r.count(old) != 1:
    raise SystemExit("Firestore private update closing anchor missing/ambiguous")
r = r.replace(old, new, 1)
rules.write_text(r, encoding="utf-8")

# Verify the public write no longer includes sensitive values and private reads are owner-only.
repo_text = repo.read_text(encoding="utf-8")
public_update = repo_text.split("batch.update(", 1)[1].split("batch.set(", 1)[0]
assert '"birthDate" to cleanBirthDate' not in public_update
assert '"bloodGroup" to cleanBloodGroup' not in public_update
assert '"permanentAddress" to cleanPermanentAddress' not in public_update
assert 'document("profileDetails")' in repo_text
assert 'auth.currentUser?.uid != userId' in repo_text
assert "docId == 'profileDetails'" in r
print("Private profile details moved to owner-only users/{uid}/private/profileDetails; source and rules guards passed.")
