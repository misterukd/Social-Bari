#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
model = root / "app/src/main/java/com/example/data/model/SocialBariModels.kt"
repo = root / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
vm = root / "app/src/main/java/com/example/ui/auth/SessionViewModel.kt"
screen = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"

def replace_once(path, old, new):
    s = path.read_text()
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{path}: expected exactly one match, found {n}: {old[:90]!r}")
    path.write_text(s.replace(old, new, 1))

replace_once(model,
'''    val city: String? = null,
    val photoUrl: String? = null,''',
'''    val city: String? = null,
    val nickname: String? = null,
    val occupation: String? = null,
    val workplace: String? = null,
    val education: String? = null,
    val website: String? = null,
    val interests: String? = null,
    val birthDate: String? = null,
    val gender: String? = null,
    val maritalStatus: String? = null,
    val bloodGroup: String? = null,
    val permanentAddress: String? = null,
    val favoriteQuote: String? = null,
    val familyInfo: String? = null,
    val skills: String? = null,
    val languages: String? = null,
    val favoriteSong: String? = null,
    val favoriteMovie: String? = null,
    val favoriteBook: String? = null,
    val photoUrl: String? = null,''')

replace_once(repo,
'''        bio: String?,
        city: String?,
        visibility: ProfileVisibility
    ): Result<Unit> {
        val cleanName = fullName.trim()''',
'''        bio: String?,
        city: String?,
        nickname: String? = null,
        occupation: String? = null,
        workplace: String? = null,
        education: String? = null,
        website: String? = null,
        interests: String? = null,
        birthDate: String? = null,
        gender: String? = null,
        maritalStatus: String? = null,
        bloodGroup: String? = null,
        permanentAddress: String? = null,
        favoriteQuote: String? = null,
        familyInfo: String? = null,
        skills: String? = null,
        languages: String? = null,
        favoriteSong: String? = null,
        favoriteMovie: String? = null,
        favoriteBook: String? = null,
        visibility: ProfileVisibility
    ): Result<Unit> {
        val cleanName = fullName.trim()''')
replace_once(repo,
'''        val cleanCity = city?.trim()?.take(80) ?: ""

        var path = "users/${currentProfile.userId}"''',
'''        val cleanCity = city?.trim()?.take(80) ?: ""
        val cleanNickname = nickname?.trim()?.take(40) ?: ""
        val cleanOccupation = occupation?.trim()?.take(80) ?: ""
        val cleanWorkplace = workplace?.trim()?.take(100) ?: ""
        val cleanEducation = education?.trim()?.take(120) ?: ""
        val cleanWebsite = website?.trim()?.take(200) ?: ""
        val cleanInterests = interests?.trim()?.take(240) ?: ""
        val cleanBirthDate = birthDate?.trim()?.take(10) ?: ""
        val cleanGender = gender?.trim()?.take(40) ?: ""
        val cleanMaritalStatus = maritalStatus?.trim()?.take(40) ?: ""
        val cleanBloodGroup = bloodGroup?.trim()?.take(5) ?: ""
        val cleanPermanentAddress = permanentAddress?.trim()?.take(240) ?: ""
        val cleanFavoriteQuote = favoriteQuote?.trim()?.take(240) ?: ""
        val cleanFamilyInfo = familyInfo?.trim()?.take(300) ?: ""
        val cleanSkills = skills?.trim()?.take(240) ?: ""
        val cleanLanguages = languages?.trim()?.take(160) ?: ""
        val cleanFavoriteSong = favoriteSong?.trim()?.take(120) ?: ""
        val cleanFavoriteMovie = favoriteMovie?.trim()?.take(120) ?: ""
        val cleanFavoriteBook = favoriteBook?.trim()?.take(120) ?: ""

        var path = "users/${currentProfile.userId}"''')
replace_once(repo,
'''                    "city" to cleanCity,
                    "profileVisibility" to visibility.name,''',
'''                    "city" to cleanCity,
                    "nickname" to cleanNickname,
                    "occupation" to cleanOccupation,
                    "workplace" to cleanWorkplace,
                    "education" to cleanEducation,
                    "website" to cleanWebsite,
                    "interests" to cleanInterests,
                    "birthDate" to cleanBirthDate,
                    "gender" to cleanGender,
                    "maritalStatus" to cleanMaritalStatus,
                    "bloodGroup" to cleanBloodGroup,
                    "permanentAddress" to cleanPermanentAddress,
                    "favoriteQuote" to cleanFavoriteQuote,
                    "familyInfo" to cleanFamilyInfo,
                    "skills" to cleanSkills,
                    "languages" to cleanLanguages,
                    "favoriteSong" to cleanFavoriteSong,
                    "favoriteMovie" to cleanFavoriteMovie,
                    "favoriteBook" to cleanFavoriteBook,
                    "profileVisibility" to visibility.name,''')

replace_once(vm,
'''        bio: String?,
        city: String?,
        visibility: ProfileVisibility
    ) {
        _mutationState.value = MutationState.Loading''',
'''        bio: String?,
        city: String?,
        nickname: String? = null,
        occupation: String? = null,
        workplace: String? = null,
        education: String? = null,
        website: String? = null,
        interests: String? = null,
        birthDate: String? = null,
        gender: String? = null,
        maritalStatus: String? = null,
        bloodGroup: String? = null,
        permanentAddress: String? = null,
        favoriteQuote: String? = null,
        familyInfo: String? = null,
        skills: String? = null,
        languages: String? = null,
        favoriteSong: String? = null,
        favoriteMovie: String? = null,
        favoriteBook: String? = null,
        visibility: ProfileVisibility
    ) {
        _mutationState.value = MutationState.Loading''')
replace_once(vm,
'''                bio = bio,
                city = city,
                visibility = visibility
            )''',
'''                bio = bio,
                city = city,
                nickname = nickname,
                occupation = occupation,
                workplace = workplace,
                education = education,
                website = website,
                interests = interests,
                birthDate = birthDate,
                gender = gender,
                maritalStatus = maritalStatus,
                bloodGroup = bloodGroup,
                permanentAddress = permanentAddress,
                favoriteQuote = favoriteQuote,
                familyInfo = familyInfo,
                skills = skills,
                languages = languages,
                favoriteSong = favoriteSong,
                favoriteMovie = favoriteMovie,
                favoriteBook = favoriteBook,
                visibility = visibility
            )''')

replace_once(screen,
'''    var city by remember(profile.userId) { mutableStateOf(profile.city ?: "") }
    var visibility by remember(profile.userId) { mutableStateOf(profile.visibilityEnum) }''',
'''    var city by remember(profile.userId) { mutableStateOf(profile.city ?: "") }
    var nickname by remember(profile.userId) { mutableStateOf(profile.nickname ?: "") }
    var occupation by remember(profile.userId) { mutableStateOf(profile.occupation ?: "") }
    var workplace by remember(profile.userId) { mutableStateOf(profile.workplace ?: "") }
    var education by remember(profile.userId) { mutableStateOf(profile.education ?: "") }
    var website by remember(profile.userId) { mutableStateOf(profile.website ?: "") }
    var interests by remember(profile.userId) { mutableStateOf(profile.interests ?: "") }
    var birthDate by remember(profile.userId) { mutableStateOf(profile.birthDate ?: "") }
    var gender by remember(profile.userId) { mutableStateOf(profile.gender ?: "") }
    var maritalStatus by remember(profile.userId) { mutableStateOf(profile.maritalStatus ?: "") }
    var bloodGroup by remember(profile.userId) { mutableStateOf(profile.bloodGroup ?: "") }
    var permanentAddress by remember(profile.userId) { mutableStateOf(profile.permanentAddress ?: "") }
    var favoriteQuote by remember(profile.userId) { mutableStateOf(profile.favoriteQuote ?: "") }
    var familyInfo by remember(profile.userId) { mutableStateOf(profile.familyInfo ?: "") }
    var skills by remember(profile.userId) { mutableStateOf(profile.skills ?: "") }
    var languages by remember(profile.userId) { mutableStateOf(profile.languages ?: "") }
    var favoriteSong by remember(profile.userId) { mutableStateOf(profile.favoriteSong ?: "") }
    var favoriteMovie by remember(profile.userId) { mutableStateOf(profile.favoriteMovie ?: "") }
    var favoriteBook by remember(profile.userId) { mutableStateOf(profile.favoriteBook ?: "") }
    var visibility by remember(profile.userId) { mutableStateOf(profile.visibilityEnum) }''')
replace_once(screen,
'''                    Text("ব্যক্তিগত ও পছন্দের তথ্য", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    OutlinedTextField(value = birthDate, onValueChange = { if (it.length <= 10) birthDate = it }, label = { Text("জন্মতারিখ (YYYY-MM-DD)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = gender, onValueChange = { if (it.length <= 40) gender = it }, label = { Text("Gender") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = maritalStatus, onValueChange = { if (it.length <= 40) maritalStatus = it }, label = { Text("Marital Status") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = bloodGroup, onValueChange = { if (it.length <= 5) bloodGroup = it }, label = { Text("Blood Group") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = permanentAddress, onValueChange = { if (it.length <= 240) permanentAddress = it }, label = { Text("স্থায়ী ঠিকানা") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = favoriteQuote, onValueChange = { if (it.length <= 240) favoriteQuote = it }, label = { Text("প্রিয় উক্তি") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = familyInfo, onValueChange = { if (it.length <= 300) familyInfo = it }, label = { Text("পরিবার ও আত্মীয়স্বজন") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = skills, onValueChange = { if (it.length <= 240) skills = it }, label = { Text("দক্ষতা") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = languages, onValueChange = { if (it.length <= 160) languages = it }, label = { Text("ভাষা") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = favoriteSong, onValueChange = { if (it.length <= 120) favoriteSong = it }, label = { Text("প্রিয় গান") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = favoriteMovie, onValueChange = { if (it.length <= 120) favoriteMovie = it }, label = { Text("প্রিয় সিনেমা") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = favoriteBook, onValueChange = { if (it.length <= 120) favoriteBook = it }, label = { Text("প্রিয় বই") }, modifier = Modifier.fillMaxWidth())

                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        FilterChip(''',
'''                    Text("অতিরিক্ত প্রোফাইল তথ্য", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    OutlinedTextField(
                        value = nickname, onValueChange = { if (it.length <= 40) nickname = it },
                        label = { Text("ডাকনাম") }, singleLine = true, modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = occupation, onValueChange = { if (it.length <= 80) occupation = it },
                        label = { Text("পেশা") }, singleLine = true, modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = workplace, onValueChange = { if (it.length <= 100) workplace = it },
                        label = { Text("কর্মস্থল") }, singleLine = true, modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = education, onValueChange = { if (it.length <= 120) education = it },
                        label = { Text("শিক্ষাগত যোগ্যতা") }, singleLine = true, modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = website, onValueChange = { if (it.length <= 200) website = it },
                        label = { Text("ওয়েবসাইট") }, singleLine = true, modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = interests, onValueChange = { if (it.length <= 240) interests = it },
                        label = { Text("শখ ও আগ্রহ") }, maxLines = 3, modifier = Modifier.fillMaxWidth()
                    )

                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        FilterChip(''')
replace_once(screen,
'''                                bio = bio,
                                city = city,
                                visibility = visibility''',
'''                                bio = bio,
                                city = city,
                                nickname = nickname,
                                occupation = occupation,
                                workplace = workplace,
                                education = education,
                                website = website,
                                interests = interests,
                                birthDate = birthDate,
                                gender = gender,
                                maritalStatus = maritalStatus,
                                bloodGroup = bloodGroup,
                                permanentAddress = permanentAddress,
                                favoriteQuote = favoriteQuote,
                                familyInfo = familyInfo,
                                skills = skills,
                                languages = languages,
                                favoriteSong = favoriteSong,
                                favoriteMovie = favoriteMovie,
                                favoriteBook = favoriteBook,
                                visibility = visibility''')

# Show the additional details in the existing About tab without changing navigation.
needle = '''                            if (!profile.city.isNullOrBlank()) {
                                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                                AboutRow(stringResource(R.string.setup_city), profile.city)
                            }
'''
if needle in screen.read_text():
    replace_once(screen, needle, needle + '''                            if (!profile.nickname.isNullOrBlank()) AboutRow("Nickname", profile.nickname)
                            if (!profile.occupation.isNullOrBlank()) AboutRow("Occupation", profile.occupation)
                            if (!profile.workplace.isNullOrBlank()) AboutRow("Workplace", profile.workplace)
                            if (!profile.education.isNullOrBlank()) AboutRow("Education", profile.education)
                            if (!profile.website.isNullOrBlank()) AboutRow("Website", profile.website)
                            if (!profile.interests.isNullOrBlank()) AboutRow("Interests", profile.interests)
''')

print("Profile details patch applied.")
