from pathlib import Path
import base64
import sys

root = Path(sys.argv[1])
asset_svg = Path("build_assets/messenger_brand_icon.svg")
asset_out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
asset_out.parent.mkdir(parents=True, exist_ok=True)
asset_svg.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<defs><linearGradient id="bubble" x1="0%" y1="0%" x2="100%" y2="100%"><stop stop-color="#0754E8"/><stop offset=".55" stop-color="#087BFA"/><stop offset="1" stop-color="#18B9F4"/></linearGradient></defs>
<rect width="512" height="512" fill="#FFFFFF"/>
<!-- rounded speech bubble with a small lower-left tail -->
<path d="M256 38C136 38 38 124 38 232c0 108 98 194 218 194 18 0 36-2 53-6l91 49-20-91c48-36 80-88 80-146C460 124 376 38 256 38Z" fill="url(#bubble)"/>
<!-- two friendly white user silhouettes -->
<circle cx="205" cy="196" r="47" fill="#fff"/>
<circle cx="316" cy="211" r="39" fill="#fff"/>
<path d="M104 352c8-68 47-105 101-105s94 37 102 105c2 14-8 25-22 25H126c-14 0-24-11-22-25Z" fill="#fff"/>
<path d="M277 350c5-49 34-77 72-77 39 0 67 28 73 77 2 12-7 21-19 21H296c-12 0-20-9-19-21Z" fill="#fff"/>
</svg>""", encoding="utf-8")
import subprocess
subprocess.run(["convert", str(asset_svg), str(asset_out)], check=True)
if asset_out.stat().st_size < 10000:
    raise SystemExit("Messenger icon asset failed size verification")
components = root / "app/src/main/java/com/example/ui/components/SocialBariComponents.kt"
menu = root / "app/src/main/java/com/example/ui/tabs/MainTabScreens.kt"
friends = root / "app/src/main/java/com/example/ui/friends/FriendsScreen.kt"

def replace_once(path, old, new, label):
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one matching block, found {count} in {path}")
    path.write_text(text.replace(old, new, 1))

c = components.read_text()
anchor = "@Composable\nfun SocialBariTopBar("
if c.count(anchor) != 1:
    raise SystemExit("Messenger icon insertion point not found uniquely")
icon = r'''@Composable
fun MessengerBrandIcon(
    modifier: Modifier = Modifier,
    contentDescription: String? = null
) {
    Image(
        painter = painterResource(id = R.drawable.messenger_brand_icon),
        contentDescription = contentDescription,
        contentScale = ContentScale.Fit,
        modifier = modifier
    )
}

'''
components.write_text(c.replace(anchor, icon + anchor, 1))
replace_once(
    components,
    '''                        Icon(
                            imageVector = Icons.AutoMirrored.Rounded.Chat,
                            contentDescription = stringResource(R.string.cd_messenger),
                            tint = MaterialTheme.colorScheme.onPrimary
                        )''',
    '''                        MessengerBrandIcon(
                            modifier = Modifier.size(34.dp),
                            contentDescription = stringResource(R.string.cd_messenger)
                        )''',
    "top bar Messenger icon"
)

m = menu.read_text()
if "import com.example.ui.components.MessengerBrandIcon" not in m:
    m = m.replace("import com.example.ui.components.UserAvatar", "import com.example.ui.components.UserAvatar\nimport com.example.ui.components.MessengerBrandIcon")
old = '''                            Icon(
                                imageVector = item.icon,
                                contentDescription = null,
                                tint = item.tint
                            )'''
new = '''                            if (item.route == SocialBariRoutes.MESSENGER) {
                                MessengerBrandIcon(modifier = Modifier.size(34.dp))
                            } else {
                                Icon(
                                    imageVector = item.icon,
                                    contentDescription = null,
                                    tint = item.tint
                                )
                            }'''
if m.count(old) != 1:
    raise SystemExit("Menu Messenger icon block not found uniquely")
menu.write_text(m.replace(old, new, 1))

f = friends.read_text()
if "import com.example.ui.components.MessengerBrandIcon" not in f:
    # insert alongside the existing UserAvatar import
    if "import com.example.ui.components.UserAvatar" in f:
        f = f.replace("import com.example.ui.components.UserAvatar", "import com.example.ui.components.UserAvatar\nimport com.example.ui.components.MessengerBrandIcon")
    else:
        raise SystemExit("FriendsScreen component import anchor not found")
old = '''                Icon(Icons.AutoMirrored.Rounded.Chat, contentDescription = stringResource(R.string.cd_messenger), tint = MaterialTheme.colorScheme.primary)'''
new = '''                MessengerBrandIcon(modifier = Modifier.size(28.dp), contentDescription = stringResource(R.string.cd_messenger))'''
if f.count(old) != 1:
    raise SystemExit("Friends message action icon block not found uniquely")
friends.write_text(f.replace(old, new, 1))

print("Patched Messenger logo in top bar, Menu shortcut, and Friends action.")
