from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")
model = root / "data/model/SocialBariModels.kt"
screen = root / "ui/profile/ProfileScreens.kt"

if not model.is_file() or not screen.is_file():
    raise SystemExit("Profile restoration: required Kotlin source files are missing")

m = model.read_text(encoding="utf-8")
if 'val profileId: String get() = "SB-\${userId.uppercase()}"' not in m:
    anchor = """ {
    val visibilityEnum: ProfileVisibility
"""
    if anchor not in m:
        raise SystemExit("Profile restoration: UserProfile insertion point not found")
    m = m.replace(anchor, """ {
    // Stable account identifier derived from Firebase UID; username changes cannot alter it.
    val profileId: String get() = "SB-\${userId.uppercase()}"

    val visibilityEnum: ProfileVisibility
""", 1)
    model.write_text(m, encoding="utf-8")

s = screen.read_text(encoding="utf-8")
about_anchor = """                            AboutRow(stringResource(R.string.setup_username), "@\${profile.username}")
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            AboutRow(stringResource(R.string.profile_visibility_label), profile.profileVisibility)
"""
replacement = """                            AboutRow(stringResource(R.string.setup_username), "@\${profile.username}")
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            AboutRow("Permanent Profile ID", profile.profileId)
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))
                            AboutRow(stringResource(R.string.profile_visibility_label), profile.profileVisibility)
"""
if 'AboutRow("Permanent Profile ID", profile.profileId)' not in s:
    if about_anchor not in s:
        raise SystemExit("Profile restoration: About section insertion point not found")
    s = s.replace(about_anchor, replacement, 1)
    screen.write_text(s, encoding="utf-8")

if 'val profileId: String get() = "SB-\${userId.uppercase()}"' not in model.read_text(encoding="utf-8"):
    raise SystemExit("Profile restoration verification failed: Profile ID model property missing")
if 'AboutRow("Permanent Profile ID", profile.profileId)' not in screen.read_text(encoding="utf-8"):
    raise SystemExit("Profile restoration verification failed: Profile ID UI missing")
print("PROFILE_RESTORE_STAGE_1: permanent Profile ID model and About row verified")
