from pathlib import Path
import sys
root=Path(sys.argv[1])
repo=root/'app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt'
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
print("Owner-only profile migration marker added; authoritative Firestore rules are copied from the repository root later in the workflow.")
