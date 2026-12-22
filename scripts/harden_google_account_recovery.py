from pathlib import Path
import sys
root=Path(sys.argv[1])
repo=root/"app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
s=repo.read_text()
anchor='''            val uid = user.uid
            path = "users/$uid"

            val batch = db.batch()'''
replacement='''            val uid = user.uid
            path = "users/$uid"
            val lastSignInAt = user.metadata?.lastSignInTimestamp ?: 0L
            if (lastSignInAt <= 0L || System.currentTimeMillis() - lastSignInAt > 4 * 60 * 1000L) {
                throw IllegalStateException(
                    "For security, sign out and sign in with Google again before deleting your account."
                )
            }

            val batch = db.batch()'''
if anchor in s:
    s=s.replace(anchor,replacement,1)
elif "sign in with Google again before deleting your account" not in s:
    raise SystemExit("Account deletion freshness guard anchor missing")
repo.write_text(s)

screen=root/"app/src/main/java/com/example/ui/settings/SettingsScreen.kt"
s=screen.read_text()
if "LocalUriHandler.current" not in s:
    s=s.replace("import androidx.compose.ui.platform.testTag\n","import androidx.compose.ui.platform.testTag\nimport androidx.compose.ui.platform.LocalUriHandler\n",1)
    s=s.replace("    var showDeleteDialog by remember { mutableStateOf(false) }","    val uriHandler = LocalUriHandler.current\n    var showDeleteDialog by remember { mutableStateOf(false) }",1)
anchor='''                    if (!verificationMessage.isNullOrBlank()) {
                        Text(
                            text = verificationMessage.orEmpty(),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }'''
replacement=anchor+'''
                    TextButton(
                        onClick = { uriHandler.openUri("https://accounts.google.com/signin/recovery") },
                        modifier = Modifier.fillMaxWidth().testTag("settings_google_account_recovery")
                    ) {
                        Text(stringResource(R.string.settings_google_recovery))
                    }'''
if anchor in s and "settings_google_account_recovery" not in s:
    s=s.replace(anchor,replacement,1)
screen.write_text(s)

for path,entry in [
(root/"app/src/main/res/values/strings.xml",'    <string name="settings_google_recovery">Recover Google Account</string>\n'),
(root/"app/src/main/res/values-bn/strings.xml",'    <string name="settings_google_recovery">Google অ্যাকাউন্ট পুনরুদ্ধার</string>\n')
]:
    t=path.read_text()
    if "settings_google_recovery" not in t:
        pos=t.rfind("</resources>")
        if pos<0: raise SystemExit("String resource root missing")
        path.write_text(t[:pos]+entry+t[pos:])
print("Added Google account recovery link and recent-sign-in guard before account data deletion.")
