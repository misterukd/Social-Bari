from pathlib import Path
import sys
root=Path(sys.argv[1])
repo=root/'app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt'
r=repo.read_text()
method_start=r.index("    suspend fun updateProfile(")
update_start=r.index("            batch.update(\n                userRef,\n                mapOf(",method_start)
values_start=r.index("            val profileValues = linkedMapOf(",update_start)
r=r[:update_start]+r[values_start:]
anchor='''                "favoriteBook" to cleanFavoriteBook
            )
            profileValues.forEach'''
replace='''                "favoriteBook" to cleanFavoriteBook
            )
            batch.update(userRef, mapOf(
                "fullName" to cleanName, "username" to cleanUsername, "bio" to cleanBio, "city" to cleanCity,
                "profileVisibility" to visibility.name,
                "fieldVisibility" to profileValues.keys.associateWith { field -> fieldVisibility[field] ?: when {
                    field in listOf("birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress") -> "ONLY_ME"
                    visibility == ProfileVisibility.FRIENDS -> "FRIENDS"
                    visibility == ProfileVisibility.PRIVATE -> "ONLY_ME"
                    else -> "PUBLIC"
                } },
                "updatedAt" to FieldValue.serverTimestamp()
            ))
            profileValues.forEach'''
assert r.count(anchor)==1
r=r.replace(anchor,replace,1)
r=r.replace('''val policy = fieldVisibility[fieldId]?.takeIf { it in listOf("PUBLIC", "FRIENDS", "ONLY_ME") } ?: "ONLY_ME"''','''val policy = fieldVisibility[fieldId]?.takeIf { it in listOf("PUBLIC", "FRIENDS", "ONLY_ME") } ?: when {
                    fieldId in listOf("birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress") -> "ONLY_ME"
                    visibility == ProfileVisibility.FRIENDS -> "FRIENDS"
                    visibility == ProfileVisibility.PRIVATE -> "ONLY_ME"
                    else -> "PUBLIC"
                }''',1)
repo.write_text(r)
print("Per-field profile save path finalized; legacy optional values no longer write to users/{uid}.")
