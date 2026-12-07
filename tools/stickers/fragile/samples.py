import sys, pathlib
sys.argv = ["x", "/tmp/claude-0/s/691773333666/scratchpad/fonts"]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import diecut as D
from PIL import Image, ImageDraw, ImageFont
S = pathlib.Path("/tmp/claude-0/s/691773333666/scratchpad/fragile")
D.ART = S
RED = (214, 52, 72); PINK = (226, 122, 168); DARK = (150, 70, 110)
F6 = lambda s: ImageFont.truetype(str(D.FONT), s)
F4 = lambda s: ImageFont.truetype(str(D.FONT).replace("600", "400"), s)

def stamp(w, h, rot, text="FRAGILE"):
    st = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([4, 4, w - 4, h - 4], 30, fill=RED)
    sd.rounded_rectangle([20, 20, w - 20, h - 20], 20, outline="white", width=6)
    sd.text((w / 2, h / 2 + 4), text, font=F6(int(h * 0.58)), anchor="mm", fill="white")
    return st.rotate(rot, expand=True, resample=Image.BICUBIC)

def option1():
    art = D.load("sticker-box-hug"); art = art.resize((900, round(art.height * 900 / art.width)), Image.LANCZOS)
    W, H = 1500, art.height + 760
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ay = 330
    c.alpha_composite(art, ((W - art.width) // 2, ay))
    t = D.arc_text("HookedByCeleste", D.font("chewy", 150), (226, 122, 168), (150, 70, 110), 600, top=True)
    c.alpha_composite(t, (int(W / 2 - t.width / 2), int(ay + art.height * 0.62 - t.height / 2)))
    st = stamp(1080, 300, 4)
    c.alpha_composite(st, (int(W / 2 - st.width / 2), ay + art.height - 230))
    return D.diecut(c.crop(c.getbbox()), border=40)

def label(style):
    DPI = 300; w, h = int(3 * DPI), int(1.1 * DPI)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if style == "A":   # solid red, white text
        d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill=RED)
        d.rounded_rectangle([16, 16, w - 17, h - 17], 28, outline="white", width=7)
        d.text((w / 2, h * 0.40), "FRAGILE", font=F6(150), anchor="mm", fill="white")
        d.text((w / 2, h * 0.76), "HANDLE WITH CARE  ♥".replace("♥", ""), font=F6(54), anchor="mm", fill="white")
    elif style == "B":  # white with red border, pink shop name
        d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill="white", outline=RED, width=14)
        d.rounded_rectangle([26, 26, w - 27, h - 27], 26, outline=RED, width=4)
        d.text((w / 2, h * 0.40), "FRAGILE", font=F6(150), anchor="mm", fill=RED)
        d.text((w / 2, h * 0.76), "handle with care · hookedbyceleste", font=F6(46), anchor="mm", fill=DARK)
    else:               # C: red with mascot peeking
        d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill=RED)
        d.rounded_rectangle([16, 16, w - 17, h - 17], 28, outline="white", width=7)
        art = D.load("sticker-box-hug"); art = art.resize((round(art.width * (h - 50) / art.height), h - 50), Image.LANCZOS)
        im.alpha_composite(art, (40, 25))
        cx = 40 + art.width + (w - 40 - art.width) / 2 - 10
        d.text((cx, h * 0.40), "FRAGILE", font=F6(112), anchor="mm", fill="white")
        d.text((cx, h * 0.76), "HANDLE WITH CARE", font=F6(46), anchor="mm", fill="white")
    return D.diecut(im, border=30)

if __name__ == "__main__":
    o1 = D.scaled(option1(), 2.2, 2.2)
    old = D.scaled(D.box_arc("pink", "top"), 2.2, 2.2)
    labs = [(k, D.scaled(label(k), 3.2, 1.3)) for k in "ABC"]
    for k, l in labs: l.save(S / f"label-{k}.png")
    o1.save(S / "option1-big-stamp.png")
    W = 2 * 120 + old.width + o1.width + 160 + 200
    lw = max(l.width for _, l in labs)
    W = max(W, lw * 2 + 360)
    H = 180 + max(old.height, o1.height) + 160 + 120 + (labs[0][1].height + 140) * 2 + 120
    pv = Image.new("RGB", (W, H), (236, 228, 240)); d = ImageDraw.Draw(pv)
    hf, lf = F6(64), F6(48)
    d.text((W / 2, 70), "Option 1 · bigger FRAGILE on the mascot sticker", font=hf, anchor="mm", fill=(91, 68, 99))
    x = (W - old.width - o1.width - 200) // 2; y = 150
    for lab, im in (("now", old), ("option 1", o1)):
        pv.paste(im, (x, y), im); d.text((x + im.width / 2, y + max(old.height, o1.height) + 50), lab, font=lf, anchor="mm", fill=(91, 68, 99)); x += im.width + 200
    y += max(old.height, o1.height) + 160
    d.text((W / 2, y), "Option 2 · separate 3 in FRAGILE labels for the outside of the box", font=hf, anchor="mm", fill=(91, 68, 99)); y += 90
    pos = [((W / 2 - lw - 60), y), ((W / 2 + 60), y), ((W - labs[2][1].width) / 2, y + labs[0][1].height + 140)]
    for (k, l), (px, py) in zip(labs, pos):
        pv.paste(l, (int(px), int(py)), l); d.text((px + l.width / 2, py + l.height + 50), f"label {k}", font=lf, anchor="mm", fill=(91, 68, 99))
    pv.save(S / "fragile-samples.png")
