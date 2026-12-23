from pathlib import Path
p = Path('source/socialbari_work/app/src/main/java/com/example/ui/profile/ProfileScreens.kt')
s = p.read_text(encoding='utf-8')
imports = [
    ('import android.content.Intent\n', 'import androidx.activity.compose.rememberLauncherForActivityResult\n'),
    ('import androidx.compose.ui.platform.LocalClipboardManager\nimport androidx.compose.ui.platform.LocalContext\n', 'import androidx.compose.ui.platform.testTag\n'),
    ('import androidx.compose.ui.text.AnnotatedString\n', 'import androidx.compose.ui.text.font.FontWeight\n'),
    ('import androidx.compose.material.icons.rounded.ContentCopy\nimport androidx.compose.material.icons.rounded.Share\n', 'import androidx.compose.material.icons.rounded.CameraAlt\n'),
]
for addition, anchor in imports:
    if addition.strip().splitlines()[0] not in s:
        if anchor not in s: raise SystemExit(f'Profile share patch: import anchor missing: {anchor.strip()}')
        s = s.replace(anchor, addition + anchor, 1)
anchor = '    var selectedTab by remember { mutableIntStateOf(0) }\n'
if 'val profileShareText = "Social-Bari' not in s:
    if anchor not in s: raise SystemExit('Profile share patch: state insertion anchor missing')
    s = s.replace(anchor, anchor + '''    val clipboardManager = LocalClipboardManager.current
    val context = LocalContext.current
    val profileShareText = "Social-Bari profile\\n${profile.fullName}\\nUsername: @${profile.username}\\nProfile ID: ${profile.profileId}"
''', 1)
needle = '''                        ) {
                            Icon(Icons.Rounded.Edit, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(stringResource(R.string.profile_edit))
                        }
                    }
'''
replacement = '''                        ) {
                            Icon(Icons.Rounded.Edit, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(stringResource(R.string.profile_edit))
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            OutlinedButton(
                                onClick = { clipboardManager.setText(AnnotatedString(profileShareText)) },
                                modifier = Modifier.weight(1f).testTag("copy_profile_details_button")
                            ) {
                                Icon(Icons.Rounded.ContentCopy, contentDescription = null, modifier = Modifier.size(16.dp))
                                Spacer(Modifier.width(6.dp))
                                Text("Copy Profile ID")
                            }
                            OutlinedButton(
                                onClick = {
                                    val sendIntent = Intent(Intent.ACTION_SEND).apply {
                                        type = "text/plain"
                                        putExtra(Intent.EXTRA_TEXT, profileShareText)
                                    }
                                    context.startActivity(Intent.createChooser(sendIntent, "Share Social-Bari profile"))
                                },
                                modifier = Modifier.weight(1f).testTag("share_profile_button")
                            ) {
                                Icon(Icons.Rounded.Share, contentDescription = null, modifier = Modifier.size(16.dp))
                                Spacer(Modifier.width(6.dp))
                                Text("Share Profile")
                            }
                        }
                    }
'''
if 'testTag("share_profile_button")' not in s:
    if needle not in s: raise SystemExit('Profile share patch: Edit Profile button block anchor missing')
    s = s.replace(needle, replacement, 1)
p.write_text(s, encoding='utf-8')
for token in ['LocalClipboardManager.current', 'Intent.ACTION_SEND', 'testTag("copy_profile_details_button")', 'testTag("share_profile_button")']:
    if token not in s: raise SystemExit(f'Profile share patch verification failed: {token}')
print('PROFILE_SHARE_STAGE_1: clipboard copy and Android share-sheet actions verified')
