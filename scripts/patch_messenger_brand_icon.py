from pathlib import Path
import sys

root = Path(sys.argv[1])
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
    Box(modifier = modifier, contentAlignment = Alignment.Center) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            val w = size.width
            val h = size.height
            val bubble = Path().apply {
                moveTo(w * 0.50f, h * 0.055f)
                cubicTo(w * 0.22f, h * 0.055f, w * 0.055f, h * 0.245f, w * 0.055f, h * 0.49f)
                cubicTo(w * 0.055f, h * 0.67f, w * 0.12f, h * 0.79f, w * 0.235f, h * 0.865f)
                lineTo(w * 0.17f, h * 0.985f)
                lineTo(w * 0.405f, h * 0.89f)
                cubicTo(w * 0.69f, h * 1.00f, w * 0.945f, h * 0.79f, w * 0.945f, h * 0.49f)
                cubicTo(w * 0.945f, h * 0.245f, w * 0.78f, h * 0.055f, w * 0.50f, h * 0.055f)
                close()
            }
            drawPath(
                bubble,
                brush = Brush.linearGradient(
                    colors = listOf(Color(0xFF39C5FF), Color(0xFF087BFA), Color(0xFF0739D8)),
                    start = Offset(0f, 0f),
                    end = Offset(w, h)
                )
            )
            drawPath(
                bubble,
                color = Color.White.copy(alpha = 0.96f),
                style = Stroke(width = 2.6.dp.toPx())
            )
            drawPath(
                bubble,
                brush = Brush.linearGradient(
                    colors = listOf(Color.White.copy(alpha = 0.42f), Color.Transparent),
                    start = Offset(w * 0.18f, h * 0.08f),
                    end = Offset(w * 0.7f, h * 0.62f)
                ),
                style = Stroke(width = 1.2.dp.toPx())
            )
        }
        Image(
            painter = painterResource(id = R.drawable.social_bari_logo),
            contentDescription = contentDescription,
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .size(23.dp)
                .clip(RoundedCornerShape(6.dp))
                .border(1.dp, Color.White.copy(alpha = 0.95f), RoundedCornerShape(6.dp))
        )
    }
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
