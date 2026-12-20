"""Membuat ikon aplikasi (assets/icon.png) dan layar pembuka (assets/presplash.png)."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
os.makedirs(OUT, exist_ok=True)
NAVY, CARD, CYAN, ORANGE = (11, 31, 58), (18, 48, 90), (34, 211, 238), (251, 146, 60)


def logo(size):
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=NAVY)
    d.rounded_rectangle([s * .16, s * .16, s * .84, s * .84], radius=int(s * .14), fill=CARD)
    w = max(int(s * .075), 2)
    d.line([(s * .30, s * .52), (s * .45, s * .67), (s * .72, s * .34)], fill=CYAN, width=w, joint="curve")
    for p in ((s * .30, s * .52), (s * .45, s * .67), (s * .72, s * .34)):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=CYAN)
    d.ellipse([s * .70, s * .18, s * .82, s * .30], fill=ORANGE)
    return im


logo(512).save(os.path.join(OUT, "icon.png"))
W, H = 1080, 1920
sp = Image.new("RGB", (W, H), NAVY)
sp.paste(logo(360), ((W - 360) // 2, 700), logo(360))
d = ImageDraw.Draw(sp)
f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
d.text((W / 2, 1150), "Aditya Task Manager", font=f1, fill=(255, 255, 255), anchor="mm")
d.text((W / 2, 1230), "Kelola tugas kuliahmu dengan rapi", font=f2, fill=(157, 180, 214), anchor="mm")
sp.save(os.path.join(OUT, "presplash.png"))
print("aset dibuat di", OUT)
