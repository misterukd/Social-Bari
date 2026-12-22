from pathlib import Path
import sys
root=Path(sys.argv[1])
repo=root/'app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt'
rules=root/'firestore.rules'
s=repo.read_text()
anchor='''            writes.forEach { (ref, data) -> tx.set(ref, data, com.google.firebase.firestore.SetOptions.merge()) }
            val deletes = fieldIds.filter { publicSnapshot.contains(it) }.associateWith { FieldValue.delete() as Any }.toMutableMap()'''
replace='''            writes.forEach { (ref, data) -> tx.set(ref, data, com.google.firebase.firestore.SetOptions.merge()) }
            tx.set(userRef.collection("profileFields").document("_migration"), mapOf(
                "ownerId" to userId, "fieldId" to "_migration", "status" to "COMPLETE",
                "version" to 1L, "updatedAt" to FieldValue.serverTimestamp()
            ))
            val deletes = fieldIds.filter { publicSnapshot.contains(it) }.associateWith { FieldValue.delete() as Any }.toMutableMap()'''
assert s.count(anchor)==1
s=s.replace(anchor,replace,1)
repo.write_text(s)
r=rules.read_text()
anchor='''                          getAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails).data.userId == request.auth.uid)
                       );'''
replace='''                          getAfter(/databases/$(database)/documents/users/$(userId)/private/profileDetails).data.userId == request.auth.uid) ||
                         (request.auth.uid == userId &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['nickname', 'occupation', 'workplace', 'education', 'website', 'interests', 'birthDate', 'gender', 'maritalStatus', 'bloodGroup', 'permanentAddress', 'favoriteQuote', 'familyInfo', 'skills', 'languages', 'favoriteSong', 'favoriteMovie', 'favoriteBook', 'fieldVisibility', 'updatedAt']) &&
                          !('nickname' in incoming()) && !('occupation' in incoming()) && !('workplace' in incoming()) &&
                          !('education' in incoming()) && !('website' in incoming()) && !('interests' in incoming()) &&
                          !('birthDate' in incoming()) && !('gender' in incoming()) && !('maritalStatus' in incoming()) &&
                          !('bloodGroup' in incoming()) && !('permanentAddress' in incoming()) &&
                          !('favoriteQuote' in incoming()) && !('familyInfo' in incoming()) && !('skills' in incoming()) &&
                          !('languages' in incoming()) && !('favoriteSong' in incoming()) && !('favoriteMovie' in incoming()) && !('favoriteBook' in incoming()) &&
                          existsAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration) &&
                          getAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration).data.ownerId == userId &&
                          getAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration).data.status == 'COMPLETE')
                       );'''
if "private/profileDetails)" in r:
    if r.count(anchor) != 1: raise SystemExit("Legacy migration rule ending missing/ambiguous")
    r = r.replace(anchor, replace, 1)
else:
    raise SystemExit("Expected legacy private migration branch was not found.")replace='''                         (isAdmin() && incoming().diff(existing()).affectedKeys().hasOnly(['accountStatus', 'updatedAt'])) ||
                         (request.auth.uid == userId &&
                          incoming().diff(existing()).affectedKeys().hasOnly(['nickname', 'occupation', 'workplace', 'education', 'website', 'interests', 'birthDate', 'gender', 'maritalStatus', 'bloodGroup', 'permanentAddress', 'favoriteQuote', 'familyInfo', 'skills', 'languages', 'favoriteSong', 'favoriteMovie', 'favoriteBook', 'fieldVisibility', 'updatedAt']) &&
                          !('nickname' in incoming()) && !('occupation' in incoming()) && !('workplace' in incoming()) &&
                          !('education' in incoming()) && !('website' in incoming()) && !('interests' in incoming()) &&
                          !('birthDate' in incoming()) && !('gender' in incoming()) && !('maritalStatus' in incoming()) &&
                          !('bloodGroup' in incoming()) && !('permanentAddress' in incoming()) &&
                          !('favoriteQuote' in incoming()) && !('familyInfo' in incoming()) && !('skills' in incoming()) &&
                          !('languages' in incoming()) && !('favoriteSong' in incoming()) && !('favoriteMovie' in incoming()) && !('favoriteBook' in incoming()) &&
                          existsAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration) &&
                          getAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration).data.ownerId == userId &&
                          getAfter(/databases/$(database)/documents/users/$(userId)/profileFields/_migration).data.status == 'COMPLETE')
                       );'''
assert r.count(anchor)==1
r=r.replace(anchor,replace,1)
anchor='''        allow create, update: if isSignedIn() && request.auth.uid == userId &&
          request.resource.data.keys().hasOnly(['ownerId', 'fieldId', 'value', 'visibility', 'updatedAt']) &&
          request.resource.data.ownerId == userId && request.resource.data.fieldId == fieldId &&
          request.resource.data.value is string && request.resource.data.value.size() <= 500 &&
          request.resource.data.visibility in ['PUBLIC', 'FRIENDS', 'ONLY_ME'] &&
          request.resource.data.updatedAt is timestamp;'''
replace='''        allow create, update: if isSignedIn() && request.auth.uid == userId && (
          (fieldId == '_migration' &&
           request.resource.data.keys().hasOnly(['ownerId', 'fieldId', 'status', 'version', 'updatedAt']) &&
           request.resource.data.ownerId == userId && request.resource.data.fieldId == '_migration' &&
           request.resource.data.status == 'COMPLETE' && request.resource.data.version == 1 &&
           request.resource.data.updatedAt is timestamp) ||
          (fieldId != '_migration' &&
           request.resource.data.keys().hasOnly(['ownerId', 'fieldId', 'value', 'visibility', 'updatedAt']) &&
           request.resource.data.ownerId == userId && request.resource.data.fieldId == fieldId &&
           request.resource.data.value is string && request.resource.data.value.size() <= 500 &&
           request.resource.data.visibility in ['PUBLIC', 'FRIENDS', 'ONLY_ME'] &&
           request.resource.data.updatedAt is timestamp)
        );'''
assert r.count(anchor)==1
r=r.replace(anchor,replace,1)
rules.write_text(r)
print("Owner-only migration marker and post-write Firestore cleanup guard applied.")
