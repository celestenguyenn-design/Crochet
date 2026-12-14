# Web copies of the SpriteCook holiday mascot animations (originals/holiday-*-anim.webp):
#  - art/holiday/<name>-anim.webp       full body, 320 px tall (banner corner, sign-up pop-up)
#  - art/holiday/<name>-logo-anim.webp  head & shoulders, 300x300, fades out at the bottom (header logo, like the Santa one)
from PIL import Image, ImageSequence, ImageChops
import sys
ART = "assets/art/"
names = sys.argv[1:] or ["valentine", "easter", "mothers-day", "fathers-day", "halloween", "new-year"]
for k in names:
    src = Image.open(f"{ART}originals/holiday-{k}-anim.webp")
    fr = [f.convert("RGBA") for f in ImageSequence.Iterator(src)]
    box = None
    for f in fr:
        b = f.getchannel("A").point(lambda a: 255 if a > 30 else 0).getbbox()
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    full = []
    for f in fr:
        c = f.crop(box); h = 320; c = c.resize((round(c.width * h / c.height), h), Image.LANCZOS); full.append(c)
    full[0].save(f"{ART}holiday/{k}-anim.webp", save_all=True, append_images=full[1:], duration=125, loop=0, quality=86, method=6)
    # Square head-and-shoulders crop from the top of the figure, then a soft fade over the bottom quarter.
    w = box[2] - box[0]; side = round(w * 0.98); cx = (box[0] + box[2]) // 2; top = max(0, box[1] - round(side * 0.02))
    sq = (cx - side // 2, top, cx - side // 2 + side, top + side)
    fade = Image.new("L", (300, 300), 255)
    for y in range(225, 300): fade.paste(round(255 * (300 - y) / 75), (0, y, 300, y + 1))
    logo = []
    for f in fr:
        c = f.crop(sq).resize((300, 300), Image.LANCZOS)
        a = ImageChops.darker(c.getchannel("A"), fade)
        c.putalpha(a); logo.append(c)
    logo[0].save(f"{ART}holiday/{k}-logo-anim.webp", save_all=True, append_images=logo[1:], duration=125, loop=0, quality=86, method=6)
    print(k, "ok")
