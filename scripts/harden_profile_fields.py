from pathlib import Path
import json, sys
root=Path(sys.argv[1])
repo=root/'app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt'
s=repo.read_text()
old='''                        val fieldsRef = db.collection("users").document(userId).collection("profileFields")
                        val fieldDocs = try {
                            if (isOwner) fieldsRef.get().await().documents
                            else {
                                val publicDocs = fieldsRef.whereEqualTo("ownerId", userId)
                                    .whereEqualTo("visibility", "PUBLIC").get().await().documents
                                val friendDocs = try {
                                    fieldsRef.whereEqualTo("ownerId", userId)
                                        .whereEqualTo("visibility", "FRIENDS").get().await().documents
                                } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }
                                publicDocs + friendDocs
                            }
                        } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }'''
new='''                        val fieldsRef = db.collection("users").document(userId).collection("profileFields")
                        // Never request personal identifiers from another user's field collection,
                        // even if an old record accidentally carries PUBLIC/FRIENDS visibility.
                        val publicFieldIds = listOf("nickname", "occupation", "workplace", "education", "website", "interests", "favoriteQuote", "familyInfo", "skills", "languages", "favoriteSong", "favoriteMovie", "favoriteBook")
                        val fieldDocs = try {
                            if (isOwner) fieldsRef.get().await().documents
                            else {
                                val publicDocs = fieldsRef.whereEqualTo("ownerId", userId)
                                    .whereEqualTo("visibility", "PUBLIC").whereIn("fieldId", publicFieldIds).get().await().documents
                                val friendDocs = try {
                                    fieldsRef.whereEqualTo("ownerId", userId)
                                        .whereEqualTo("visibility", "FRIENDS").whereIn("fieldId", publicFieldIds).get().await().documents
                                } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }
                                publicDocs + friendDocs
                            }
                        } catch (e: CancellationException) { throw e } catch (_: Exception) { emptyList() }'''
if old not in s: raise SystemExit("field query hardening anchor missing")
s=s.replace(old,new,1)
repls={
'birthDate = privateValues["birthDate"] ?: if (isOwner) base.birthDate else null, gender = privateValues["gender"] ?: if (isOwner) base.gender else null,':'birthDate = privateValues["birthDate"] ?: if (isOwner) (values["birthDate"] ?: base.birthDate) else null, gender = privateValues["gender"] ?: if (isOwner) (values["gender"] ?: base.gender) else null,',
'maritalStatus = privateValues["maritalStatus"] ?: if (isOwner) base.maritalStatus else null, bloodGroup = privateValues["bloodGroup"] ?: if (isOwner) base.bloodGroup else null,':'maritalStatus = privateValues["maritalStatus"] ?: if (isOwner) (values["maritalStatus"] ?: base.maritalStatus) else null, bloodGroup = privateValues["bloodGroup"] ?: if (isOwner) (values["bloodGroup"] ?: base.bloodGroup) else null,',
'permanentAddress = privateValues["permanentAddress"] ?: if (isOwner) base.permanentAddress else null,':'permanentAddress = privateValues["permanentAddress"] ?: if (isOwner) (values["permanentAddress"] ?: base.permanentAddress) else null,'
}
for old,new in repls.items():
 if old not in s: raise SystemExit("legacy sensitive fallback anchor missing: "+old)
 s=s.replace(old,new,1)
repo.write_text(s)
idx=root/'firestore.indexes.json'; data=json.loads(idx.read_text())
index={"collectionGroup":"profileFields","queryScope":"COLLECTION","fields":[{"fieldPath":"ownerId","order":"ASCENDING"},{"fieldPath":"visibility","order":"ASCENDING"},{"fieldPath":"fieldId","order":"ASCENDING"}]}
data['indexes']=[x for x in data['indexes'] if x.get('collectionGroup')!='profileFields']
data['indexes'].append(index)
idx.write_text(json.dumps(data,indent=2)+'\n')
print("Hardened profile reads: sensitive fields are owner-only, including legacy profileFields documents.")
