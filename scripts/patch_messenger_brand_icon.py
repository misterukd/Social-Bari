from pathlib import Path
import sys
from PIL import Image, ImageDraw

root = Path(sys.argv[1])
asset_out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
asset_out.parent.mkdir(parents=True, exist_ok=True)
S = 1024
canvas = Image.new("RGBA", (S, S), (255, 255, 255, 0))
grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = grad.load()
for y in range(S):
    for x in range(S):
        t = min(1.0, max(0.0, (x * .42 + y * .58) / (S - 1)))
        if t < .52:
            q = t / .52
            c0, c1 = (9, 34, 235), (0, 111, 255)
        else:
            q = (t - .52) / .48
            c0, c1 = (0, 111, 255), (0, 220, 235)
        px[x, y] = tuple(round(c0[i] + (c1[i] - c0[i]) * q) for i in range(3)) + (255,)
outer = Image.new("L", (S, S), 0)
od = ImageDraw.Draw(outer)
od.ellipse((36, 31, 475, 425), fill=255)
od.polygon([(120, 690), (52, 960), (344, 782)], fill=255)
inner = Image.new("L", (S, S), 0)
ImageDraw.Draw(inner).ellipse((73, 69, 438, 390), fill=255)
ring = Image.frombytes("L", outer.size, bytes(max(0, x-y) for x,y in zip(outer.tobytes(), inner.tobytes())))
canvas.paste(grad, (0, 0), ring)
people = Image.new("L", (S, S), 0)
pd = ImageDraw.Draw(people)
pd.ellipse((300, 270, 492, 462), fill=255)
pd.ellipse((564, 310, 724, 470), fill=255)
pd.rounded_rectangle((204, 450, 600, 734), radius=144, fill=255)
pd.rounded_rectangle((520, 490, 810, 720), radius=116, fill=255)
canvas.paste(grad, (0, 0), people)
canvas.save(asset_out, format="PNG", optimize=True)
with Image.open(asset_out) as check:
    if check.size != (1024, 1024) or check.mode != "RGBA":
        raise SystemExit(f"Messenger PNG validation failed: {check.size}, {check.mode}")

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
