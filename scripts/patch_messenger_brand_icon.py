from pathlib import Path
import base64
import sys

root = Path(sys.argv[1])
asset_svg = Path("build_assets/messenger_brand_icon.svg")
asset_out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
asset_out.parent.mkdir(parents=True, exist_ok=True)
# Generate the Messenger icon as a real RGB PNG (not SVG rasterization, which can
# silently turn gradient fills black on some Android CI ImageMagick builds).
from PIL import Image, ImageDraw
canvas = Image.new("RGB", (512, 512), "#FFFFFF")
mask = Image.new("L", (512, 512), 0)
md = ImageDraw.Draw(mask)
md.rounded_rectangle((38, 38, 474, 426), radius=190, fill=255)
md.polygon([(337, 385), (448, 474), (420, 374)], fill=255)
gradient = Image.new("RGB", (512, 512), "#0754E8")
gp = gradient.load()
for y in range(512):
    for x in range(512):
        t = (x + y) / 1022.0
        if t < 0.55:
            q = t / 0.55
            c0, c1 = (6, 71, 216), (8, 123, 250)
        else:
            q = (t - 0.55) / 0.45
            c0, c1 = (8, 123, 250), (24, 189, 244)
        gp[x, y] = tuple(round(c0[i] + (c1[i] - c0[i]) * q) for i in range(3))
canvas.paste(gradient, (0, 0), mask)
draw = ImageDraw.Draw(canvas)
draw.ellipse((158, 149, 252, 243), fill="#FFFFFF")
draw.ellipse((277, 172, 355, 250), fill="#FFFFFF")
draw.rounded_rectangle((104, 244, 309, 385), radius=68, fill="#FFFFFF")
draw.rounded_rectangle((277, 270, 423, 379), radius=52, fill="#FFFFFF")
canvas.save(asset_out, format="PNG", optimize=True)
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
