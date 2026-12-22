from pathlib import Path
import sys
root=Path(sys.argv[1])
model=root/'app/src/main/java/com/example/data/model/SocialBariModels.kt'
repo=root/'app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt'
vm=root/'app/src/main/java/com/example/ui/auth/SessionViewModel.kt'
ui=root/'app/src/main/java/com/example/ui/profile/ProfileScreens.kt'
rules=root/'firestore.rules'

s=model.read_text()
if 'val fieldVisibility: Map<String, String>' not in s:
    anchor='    val profileVisibility: String = ProfileVisibility.PUBLIC.name,'
    assert s.count(anchor)==1
    s=s.replace(anchor, '    val fieldVisibility: Map<String, String> = emptyMap(),\n'+anchor,1)
    model.write_text(s)

s=repo.read_text()
start=s.index('    /** Owner-only, idempotent migration of legacy sensitive fields out of the public user document. */')
end=s.index('    fun observePrivateAccount(',start)
method='''    /** Owner-only migration: move legacy public/private profile values into per-field documents. */
    private suspend fun migrateLegacyProfileDetails(userId: String) {
        if (auth.currentUser?.uid != userId) return
        val userRef = db.collection("users").document(userId)
        val privateRef = userRef.collection("private").document("profileDetails")
        val fieldIds = listOf("nickname", "occupation", "workplace", "education", "website", "interests", "birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress", "favoriteQuote", "familyInfo", "skills", "languages", "favoriteSong", "favoriteMovie", "favoriteBook")
        db.runTransaction { tx ->
            val publicSnapshot = tx.get(userRef)
            val privateSnapshot = tx.get(privateRef)
            val fieldRefs = fieldIds.associateWith { userRef.collection("profileFields").document(it) }
            val fieldSnapshots = fieldRefs.mapValues { (_, ref) -> tx.get(ref) }
            if (!publicSnapshot.exists()) return@runTransaction null
            val oldPrivacy = publicSnapshot.get("fieldVisibility") as? Map<*, *>
            val overall = publicSnapshot.getString("profileVisibility") ?: "PUBLIC"
            val writes = mutableListOf<Pair<com.google.firebase.firestore.DocumentReference, Map<String, Any>>>()
            fieldIds.forEach { key ->
                val existingField = fieldSnapshots[key]
                val oldValue = publicSnapshot.getString(key) ?: privateSnapshot.getString(key)
                val existingValue = existingField?.getString("value")
                val value = existingValue ?: oldValue
                if (!value.isNullOrBlank()) {
                    val defaultVisibility = if (key in listOf("birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress")) "ONLY_ME" else when (overall) { "FRIENDS" -> "FRIENDS"; "PRIVATE" -> "ONLY_ME"; else -> "PUBLIC" }
                    val visibility = (oldPrivacy?.get(key) as? String)?.takeIf { it in listOf("PUBLIC", "FRIENDS", "ONLY_ME") } ?: existingField?.getString("visibility") ?: defaultVisibility
                    writes += fieldRefs.getValue(key) to mapOf("ownerId" to userId, "fieldId" to key, "value" to value, "visibility" to visibility, "updatedAt" to FieldValue.serverTimestamp())
                }
            }
            writes.forEach { (ref, data) -> tx.set(ref, data, com.google.firebase.firestore.SetOptions.merge()) }
            val deletes = fieldIds.filter { publicSnapshot.contains(it) }.associateWith { FieldValue.delete() as Any }.toMutableMap()
            if (writes.isNotEmpty() || deletes.isNotEmpty()) { deletes["fieldVisibility"] = writes.associate { it.first.id to (it.second["visibility"] as String) }; deletes["updatedAt"] = FieldValue.serverTimestamp(); tx.update(userRef, deletes) }
            if (privateSnapshot.exists()) tx.delete(privateRef)
            null
        }.await()
    }

'''
s=s[:start]+method+s[end:]
old='''                        if (publicProfile == null || auth.currentUser?.uid != userId) {
                            publicProfile
                        } else {
                            migrateLegacyProfileDetails(userId)
                            val privateDoc = db.collection("users").document(userId)
                                .collection("private").document("profileDetails").get().await()
                            publicProfile.copy(
                                birthDate = privateDoc.getString("birthDate"),
                                gender = privateDoc.getString("gender"),
                                maritalStatus = privateDoc.getString("maritalStatus"),
                                bloodGroup = privateDoc.getString("bloodGroup"),
                                permanentAddress = privateDoc.getString("permanentAddress")
                            )
                        }'''
new='''                        if (publicProfile == null) null else {
                            val isOwner = auth.currentUser?.uid == userId
                            if (isOwner) migrateLegacyProfileDetails(userId)
                            val values = mutableMapOf<String, String>()
                            val fieldsRef = db.collection("users").document(userId).collection("profileFields")
                            try {
                                val fieldDocs = if (isOwner) fieldsRef.get().await().documents else {
                                    val publicDocs = fieldsRef.whereEqualTo("ownerId", userId).whereEqualTo("visibility", "PUBLIC").get().await().documents
                                    val friendDocs = try { fieldsRef.whereEqualTo("ownerId", userId).whereEqualTo("visibility", "FRIENDS").get().await().documents } catch (_: Exception) { emptyList() }
                                    publicDocs + friendDocs
                                }
                                fieldDocs.forEach { doc -> doc.getString("value")?.let { values[doc.id] = it } }
                            } catch (e: CancellationException) { throw e } catch (_: Exception) {
                                // A denied query must never expose a field; render only fields already authorized.
                            }
                            publicProfile.copy(
                                nickname = values["nickname"], occupation = values["occupation"], workplace = values["workplace"],
                                education = values["education"], website = values["website"], interests = values["interests"],
                                birthDate = values["birthDate"], gender = values["gender"], maritalStatus = values["maritalStatus"],
                                bloodGroup = values["bloodGroup"], permanentAddress = values["permanentAddress"],
                                favoriteQuote = values["favoriteQuote"], familyInfo = values["familyInfo"], skills = values["skills"],
                                languages = values["languages"], favoriteSong = values["favoriteSong"], favoriteMovie = values["favoriteMovie"],
                                favoriteBook = values["favoriteBook"], fieldVisibility = publicProfile.fieldVisibility
                            )
                        }'''
assert s.count(old)==1
s=s.replace(old,new,1)
s=s.replace('''        favoriteBook: String? = null,
        visibility: ProfileVisibility
    ): Result<Unit> {''','''        favoriteBook: String? = null,
        visibility: ProfileVisibility,
        fieldVisibility: Map<String, String> = currentProfile.fieldVisibility
    ): Result<Unit> {''',1)
old='''            batch.set(
                userRef.collection("private").document("profileDetails"),
                mapOf(
                    "userId" to uid,
                    "birthDate" to cleanBirthDate,
                    "gender" to cleanGender,
                    "maritalStatus" to cleanMaritalStatus,
                    "bloodGroup" to cleanBloodGroup,
                    "permanentAddress" to cleanPermanentAddress,
                    "updatedAt" to FieldValue.serverTimestamp()
                )
            )'''
new='''            val profileValues = linkedMapOf(
                "nickname" to cleanNickname, "occupation" to cleanOccupation, "workplace" to cleanWorkplace,
                "education" to cleanEducation, "website" to cleanWebsite, "interests" to cleanInterests,
                "birthDate" to cleanBirthDate, "gender" to cleanGender, "maritalStatus" to cleanMaritalStatus,
                "bloodGroup" to cleanBloodGroup, "permanentAddress" to cleanPermanentAddress,
                "favoriteQuote" to cleanFavoriteQuote, "familyInfo" to cleanFamilyInfo, "skills" to cleanSkills,
                "languages" to cleanLanguages, "favoriteSong" to cleanFavoriteSong, "favoriteMovie" to cleanFavoriteMovie,
                "favoriteBook" to cleanFavoriteBook
            )
            profileValues.forEach { (fieldId, value) ->
                val policy = fieldVisibility[fieldId]?.takeIf { it in listOf("PUBLIC", "FRIENDS", "ONLY_ME") } ?: "ONLY_ME"
                batch.set(userRef.collection("profileFields").document(fieldId), mapOf(
                    "ownerId" to uid, "fieldId" to fieldId, "value" to value,
                    "visibility" to policy, "updatedAt" to FieldValue.serverTimestamp()
                ))
            }'''
assert s.count(old)==1
s=s.replace(old,new,1)
s=s.replace('''                put("profileVisibility", visibility.name)
                put("friendsCount", 0L)''','''                put("profileVisibility", visibility.name)
                put("fieldVisibility", emptyMap<String, String>())
                put("friendsCount", 0L)''',1)
repo.write_text(s)

s=vm.read_text()
s=s.replace('''        favoriteBook: String? = null,
        visibility: ProfileVisibility
    ) {''','''        favoriteBook: String? = null,
        visibility: ProfileVisibility,
        fieldVisibility: Map<String, String> = currentProfile.fieldVisibility
    ) {''',1)
s=s.replace('''                favoriteBook = favoriteBook,
                visibility = visibility
            )''','''                favoriteBook = favoriteBook,
                visibility = visibility,
                fieldVisibility = fieldVisibility
            )''',1)
vm.write_text(s)

s=ui.read_text()
if 'private fun ProfileFieldPrivacySelector' not in s:
    helper='''\n@Composable
private fun ProfileFieldPrivacySelector(label: String, value: String, onChange: (String) -> Unit) {
    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("$label — কে দেখতে পারবে?", style = MaterialTheme.typography.labelMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf("PUBLIC" to "Public", "FRIENDS" to "Friends", "ONLY_ME" to "Only Me").forEach { (key, title) ->
                FilterChip(selected = value == key, onClick = { onChange(key) }, label = { Text(title) })
            }
        }
    }
}

'''
    anchor='@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun EditProfileScreen('
    assert s.count(anchor)==1
    s=s.replace(anchor,helper+anchor,1)
s=s.replace('''    var visibility by remember(profile.userId) { mutableStateOf(profile.visibilityEnum) }''','''    var visibility by remember(profile.userId) { mutableStateOf(profile.visibilityEnum) }
    var fieldVisibility by remember(profile.userId) { mutableStateOf(profile.fieldVisibility.toMutableMap()) }
    fun privacy(field: String) = fieldVisibility[field] ?: when {
        field in listOf("birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress") -> "ONLY_ME"
        profile.visibilityEnum == ProfileVisibility.FRIENDS -> "FRIENDS"
        profile.visibilityEnum == ProfileVisibility.PRIVATE -> "ONLY_ME"
        else -> "PUBLIC"
    }
    fun setPrivacy(field: String, policy: String) { fieldVisibility = fieldVisibility.toMutableMap().apply { put(field, policy) } }''',1)
s=s.replace('''                    Text("ব্যক্তিগত ও পছন্দের তথ্য", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)''','''                    Text("প্রোফাইলের অতিরিক্ত তথ্য", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    OutlinedTextField(value = nickname, onValueChange = { if (it.length <= 40) nickname = it }, label = { Text("ডাকনাম") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("ডাকনাম", privacy("nickname")) { setPrivacy("nickname", it) }
                    OutlinedTextField(value = occupation, onValueChange = { if (it.length <= 80) occupation = it }, label = { Text("পেশা") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("পেশা", privacy("occupation")) { setPrivacy("occupation", it) }
                    OutlinedTextField(value = workplace, onValueChange = { if (it.length <= 100) workplace = it }, label = { Text("কর্মস্থল") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("কর্মস্থল", privacy("workplace")) { setPrivacy("workplace", it) }
                    OutlinedTextField(value = education, onValueChange = { if (it.length <= 120) education = it }, label = { Text("শিক্ষাগত যোগ্যতা") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("শিক্ষা", privacy("education")) { setPrivacy("education", it) }
                    OutlinedTextField(value = website, onValueChange = { if (it.length <= 200) website = it }, label = { Text("ওয়েবসাইট") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("ওয়েবসাইট", privacy("website")) { setPrivacy("website", it) }
                    OutlinedTextField(value = interests, onValueChange = { if (it.length <= 240) interests = it }, label = { Text("আগ্রহ") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    ProfileFieldPrivacySelector("আগ্রহ", privacy("interests")) { setPrivacy("interests", it) }
                    Text("ব্যক্তিগত ও পছন্দের তথ্য", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)''',1)
for field,label in [("birthDate","জন্মতারিখ"),("gender","Gender"),("maritalStatus","Marital Status"),("bloodGroup","Blood Group"),("permanentAddress","স্থায়ী ঠিকানা"),("favoriteQuote","প্রিয় উক্তি"),("familyInfo","পরিবার ও আত্মীয়স্বজন"),("skills","দক্ষতা"),("languages","ভাষা"),("favoriteSong","প্রিয় গান"),("favoriteMovie","প্রিয় সিনেমা"),("favoriteBook","প্রিয় বই")]:
    marker=f'                    OutlinedTextField(value = {field},'
    assert s.count(marker)==1, field
    pos=s.index(marker); eol=s.index('\n',pos)
    s=s[:eol+1]+f'                    ProfileFieldPrivacySelector("{label}", privacy("{field}")) {{ setPrivacy("{field}", it) }}\n'+s[eol+1:]
s=s.replace('''                                favoriteBook = favoriteBook,
                                visibility = visibility
                            )''','''                                favoriteBook = favoriteBook,
                                visibility = visibility,
                                fieldVisibility = fieldVisibility
                            )''',1)
ui.write_text(s)
print("Per-field privacy model, migration, repository, and UI applied.")
