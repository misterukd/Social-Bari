from pathlib import Path
import sys
from PIL import Image, ImageDraw

root = Path(sys.argv[1])
out = root / "app/src/main/res/drawable/messenger_brand_icon.png"
out.parent.mkdir(parents=True, exist_ok=True)
S = 512
canvas = Image.new("RGBA", (S, S), (255, 255, 255, 0))
grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = grad.load()
for y in range(S):
    for x in range(S):
        t = min(1.0, max(0.0, (x * .42 + y * .58) / (S - 1)))
        if t < .52:
            q = t / .52; a, b = (9, 34, 235), (0, 111, 255)
        else:
            q = (t - .52) / .48; a, b = (0, 111, 255), (0, 220, 235)
        px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * q) for i in range(3)) + (255,)
outer = Image.new("L", (S, S), 0)
od = ImageDraw.Draw(outer)
od.ellipse((36, 31, 475, 425), fill=255)
od.polygon([(60, 345), (26, 480), (172, 391)], fill=255)
inner = Image.new("L", (S, S), 0)
ImageDraw.Draw(inner).ellipse((73, 69, 438, 390), fill=255)
ring = Image.frombytes("L", outer.size, bytes(max(0, a-b) for a,b in zip(outer.tobytes(), inner.tobytes())))
canvas.paste(grad, (0, 0), ring)
people = Image.new("L", (S, S), 0)
pd = ImageDraw.Draw(people)
pd.ellipse((150, 135, 246, 231), fill=255)
pd.ellipse((282, 155, 362, 235), fill=255)
pd.rounded_rectangle((102, 225, 300, 367), radius=72, fill=255)
pd.rounded_rectangle((260, 245, 405, 360), radius=58, fill=255)
canvas.paste(grad, (0, 0), people)
canvas.save(out, format="PNG", optimize=True)
with Image.open(out) as check:
    if check.size != (512, 512) or check.mode != "RGBA":
        raise SystemExit(f"Messenger PNG validation failed: {check.size}, {check.mode}")
print("Generated 512px blue/cyan Messenger people-in-chat icon.")
