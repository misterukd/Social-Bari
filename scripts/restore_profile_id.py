from pathlib import Path

root = Path("source/socialbari_work/app/src/main/java/com/example")
model = root / "data/model/SocialBariModels.kt"
screen = root / "ui/profile/ProfileScreens.kt"

if not model.is_file() or not screen.is_file():
    raise SystemExit("Profile restoration: required Kotlin source files are missing")

m = model.read_text(encoding="utf-8")
profile_id_line = '    val profileId: String get() = "SB-$' + '{userId.uppercase()}"'
if profile_id_line not in m:
    anchor = "    val visibilityEnum: ProfileVisibility\n"
    if anchor not in m:
        raise SystemExit("Profile restoration: UserProfile insertion point not found")
    m = m.replace(anchor, "    // Stable account identifier derived from Firebase UID.\n" + profile_id_line + "\n\n" + anchor, 1)
    model.write_text(m, encoding="utf-8")

s = screen.read_text(encoding="utf-8")
about_anchor = '                            AboutRow(stringResource(R.string.setup_username), "@${profile.username}")\n                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))\n                            AboutRow(stringResource(R.string.profile_visibility_label), profile.profileVisibility)'
if 'AboutRow("Permanent Profile ID", profile.profileId)' not in s:
    if about_anchor not in s:
        raise SystemExit("Profile restoration: About section insertion point not found")
    replacement = about_anchor.replace(
        '                            AboutRow(stringResource(R.string.profile_visibility_label), profile.profileVisibility)',
        '                            AboutRow("Permanent Profile ID", profile.profileId)\n                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.5f))\n                            AboutRow(stringResource(R.string.profile_visibility_label), profile.profileVisibility)'
    )
    s = s.replace(about_anchor, replacement, 1)
    screen.write_text(s, encoding="utf-8")

if profile_id_line not in model.read_text(encoding="utf-8"):
    raise SystemExit("Profile restoration verification failed: model property missing")
if 'AboutRow("Permanent Profile ID", profile.profileId)' not in screen.read_text(encoding="utf-8"):
    raise SystemExit("Profile restoration verification failed: About row missing")
print("PROFILE_RESTORE_STAGE_1: permanent Profile ID model and About row verified")
