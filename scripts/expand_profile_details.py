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
    var visibility by remember(profile.userId) { mutableStateOf(profile.visibilityEnum) }''')
replace_once(screen,
'''                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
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
