from pathlib import Path
import base64
import sys

root = Path(sys.argv[1])
asset_svg = Path("build_assets/messenger_brand_icon.svg")
asset_out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
asset_out.parent.mkdir(parents=True, exist_ok=True)
asset_svg.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<defs>
 <linearGradient id="blue" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0739D8"/><stop offset=".52" stop-color="#087BFA"/><stop offset="1" stop-color="#16C5F4"/></linearGradient>
 <linearGradient id="shine" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#FFFFFF" stop-opacity=".18"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<path d="M256 28C129 28 28 118 28 235c0 82 43 151 112 188l-35 61 104-37c15 3 31 5 47 5 127 0 228-91 228-217S383 28 256 28Z" fill="url(#blue)"/>
<path d="M256 28C129 28 28 118 28 235c0 82 43 151 112 188l-35 61 104-37c15 3 31 5 47 5 127 0 228-91 228-217S383 28 256 28Z" fill="url(#shine)"/>
<path d="M116 237C127 202 150 177 191 153L270 107 350 155V137H384V175L423 199 396 199 314 150 270 125 199 166C163 187 140 208 124 250Z" fill="#FFFFFF"/>
<g fill="#FFFFFF"><rect x="247" y="190" width="25" height="25" rx="2"/><rect x="280" y="190" width="25" height="25" rx="2"/><rect x="247" y="223" width="25" height="25" rx="2"/><rect x="280" y="223" width="25" height="25" rx="2"/></g>
<path d="M180 236C164 248 153 265 153 285c0 28 29 44 80 51l101 14c53 7 79 28 79 60 0 41-41 68-106 68-61 0-118-19-168-57l-38 63c62 43 132 65 210 65 111 0 178-50 178-133 0-65-47-104-137-115l-109-14c-31-4-47-12-47-26 0-10 8-19 23-27Z" fill="#FFFFFF" transform="translate(0,-63) scale(1,.88)"/>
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
