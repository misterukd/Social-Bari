from pathlib import Path
import base64
import sys

root = Path(sys.argv[1])
asset_svg = root / "app/src/main/res/drawable/messenger_brand_icon.svg"
asset_out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
asset_out.parent.mkdir(parents=True, exist_ok=True)
asset_svg.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<defs>
 <linearGradient id="blue" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0739D8"/><stop offset=".52" stop-color="#087BFA"/><stop offset="1" stop-color="#16C5F4"/></linearGradient>
</defs>
<rect width="512" height="512" rx="78" fill="#fff"/>
<path d="M256 52C142 52 52 135 52 244c0 78 38 137 99 171L76 462l126-66c18 6 36 9 55 9 114 0 204-76 204-161S370 52 256 52Z" fill="none" stroke="url(#blue)" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="208" cy="190" r="61" fill="url(#blue)"/>
<path d="M104 351c11-76 55-116 104-116s94 40 105 116c-28 18-65 29-105 29-39 0-76-11-104-29Z" fill="url(#blue)"/>
<circle cx="342" cy="219" r="47" fill="url(#blue)"/>
<path d="M281 351c7-53 31-84 61-84 34 0 61 31 68 76-27 19-58 29-92 29-13 0-25-2-37-5Z" fill="url(#blue)"/>
<path d="M146 397c53-51 119-72 193-78 42-3 77-17 105-42-20 69-87 112-178 112-42 0-82-4-120 8Z" fill="url(#blue)"/>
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
