import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC = "../hookedbyceleste-logo-mascot.png"
F = "/tmp/claude-0/s/390735576538/scratchpad/app/tools/reel-builder/fonts/"
S = 2000
base = Image.open(SRC).convert("RGBA").resize((S, S), Image.LANCZOS)
PINK, DEEP, CREAM, BROWN = (236, 120, 160), (204, 76, 124), (255, 250, 244), (110, 70, 55)

def font(n, s): return ImageFont.truetype(F + n, s)

def arc_text(im, text, f, cx, cy, r, center_deg, ink, stroke=0, stroke_fill=None, outside=True):
    """Letters along a circle. center_deg: 90 = bottom, -90 = top. Bottom text reads left->right with tops facing centre."""
    widths = [f.getlength(c) for c in text]
    total = sum(widths) + 0.0
    bottom = 0 < center_deg < 180
    sgn = -1 if bottom else 1
    a = math.radians(center_deg) - sgn * total / 2 / r
    sz = f.size
    for c, w in zip(text, widths):
        am = a + sgn * w / 2 / r
        x, y = cx + r * math.cos(am), cy + r * math.sin(am)
        g = Image.new("RGBA", (sz * 2, sz * 2), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((sz, sz), c, font=f, fill=ink, anchor="mm", stroke_width=stroke, stroke_fill=stroke_fill)
        rot = -(math.degrees(am) - 90) if bottom else -(math.degrees(am) + 90)
        g = g.rotate(rot, resample=Image.BICUBIC)
        im.alpha_composite(g, (int(x - sz), int(y - sz)))
        a += sgn * w / r

def shadowed(im, shape_fn, blur=12, off=12, alpha=70):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); shape_fn(ImageDraw.Draw(sh), (120, 60, 80, alpha), off)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))

def opt1():  # straight cream pill, Fredoka
    im = base.copy(); f = font("Fredoka-SemiBold.ttf", 150)
    t = "Hooked by Celeste"; w = f.getlength(t); x0, x1, y0, y1 = S/2 - w/2 - 70, S/2 + w/2 + 70, 1610, 1810
    box = lambda d, fill, o=0: d.rounded_rectangle([x0, y0 + o, x1, y1 + o], 100, fill=fill)
    shadowed(im, box); d = ImageDraw.Draw(im); box(d, CREAM); d.rounded_rectangle([x0, y0, x1, y1], 100, outline=PINK, width=12)
    d.text((S/2, (y0 + y1)/2 + 4), t, font=f, fill=DEEP, anchor="mm"); return im

def opt2():  # sticker lettering, lowercase, Baloo2, no box
    im = base.copy(); f = font("Baloo2-Bold.ttf", 200); d = ImageDraw.Draw(im)
    t = "hookedbyceleste"
    sh = Image.new("RGBA", im.size, (0,0,0,0)); ImageDraw.Draw(sh).text((S/2, 1735), t, font=f, fill=(120,60,80,110), anchor="mm", stroke_width=34, stroke_fill=(120,60,80,110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.text((S/2, 1720), t, font=f, fill=PINK, anchor="mm", stroke_width=26, stroke_fill="white"); return im

def opt3():  # round badge: art shrunk inside, name arched on the bottom of a cream ring
    im = Image.new("RGBA", (S, S), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.ellipse([20, 20, S-20, S-20], fill=CREAM, outline=PINK, width=18)
    inner = 1500; art = base.resize((inner, inner), Image.LANCZOS)
    m = Image.new("L", (inner, inner), 0); ImageDraw.Draw(m).ellipse([0, 0, inner-1, inner-1], fill=255)
    im.paste(art, ((S-inner)//2, (S-inner)//2 - 60), m)
    d.ellipse([(S-inner)//2, (S-inner)//2 - 60, (S+inner)//2, (S+inner)//2 - 60], outline=PINK, width=12)
    arc_text(im, "Hooked by Celeste", font("Fredoka-SemiBold.ttf", 150), S/2, S/2, 850, 90, DEEP)
    for ang in (35, 145):
        x, y = S/2 + 850*math.cos(math.radians(ang)), S/2 + 850*math.sin(math.radians(ang))
        d.text((x, y), "♥", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 80), fill=PINK, anchor="mm")
    bg = Image.new("RGBA", (S, S), "white"); bg.alpha_composite(im); return bg

def opt4():  # handwritten Gaegu in brown on a soft white glow, two lines
    im = base.copy(); d = ImageDraw.Draw(im)
    f1, f2 = font("Gaegu-Bold.ttf", 120), font("Gaegu-Bold.ttf", 230)
    glow = Image.new("RGBA", im.size, (0,0,0,0)); gd = ImageDraw.Draw(glow)
    gd.text((S/2, 1560), "hooked by", font=f1, fill="white", anchor="mm", stroke_width=40, stroke_fill="white")
    gd.text((S/2, 1735), "Celeste", font=f2, fill="white", anchor="mm", stroke_width=40, stroke_fill="white")
    d.text((S/2, 1560), "hooked by", font=f1, fill=BROWN, anchor="mm", stroke_width=16, stroke_fill=CREAM)
    d.text((S/2, 1735), "Celeste", font=f2, fill=DEEP, anchor="mm", stroke_width=20, stroke_fill=CREAM); return im

def opt5():  # badge with text on the top and bottom of a pink ring
    im = Image.new("RGBA", (S, S), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.ellipse([20, 20, S-20, S-20], fill=PINK)
    inner = 1440; art = base.resize((inner, inner), Image.LANCZOS)
    m = Image.new("L", (inner, inner), 0); ImageDraw.Draw(m).ellipse([0, 0, inner-1, inner-1], fill=255)
    im.paste(art, ((S-inner)//2, (S-inner)//2), m)
    d.ellipse([(S-inner)//2 - 10, (S-inner)//2 - 10, (S+inner)//2 + 10, (S+inner)//2 + 10], outline="white", width=14)
    arc_text(im, "HOOKED BY CELESTE", font("Quicksand-Bold.ttf", 135), S/2, S/2, 840, -90, "white")
    arc_text(im, "handmade crochet & clay", font("Quicksand-Bold.ttf", 100), S/2, S/2, 865, 90, "white")
    for ang in (180, 0):
        d.text((S/2 + 860*math.cos(math.radians(ang)), S/2 + 860*math.sin(math.radians(ang))), "♥",
               font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 70), fill="white", anchor="mm")
    bg = Image.new("RGBA", (S, S), "white"); bg.alpha_composite(im); return bg

def opt6():  # name on a little speech bubble beside the heart, Mali
    im = base.copy(); d = ImageDraw.Draw(im); f = font("Mali-SemiBold.ttf", 120)
    lines = ["Hooked by", "Celeste"]; x0, y0, x1, y1 = 1100, 1330, 1780, 1670
    shadowed(im, lambda dd, fill, o: dd.rounded_rectangle([x0, y0+o, x1, y1+o], 60, fill=fill))
    d.rounded_rectangle([x0, y0, x1, y1], 60, fill=CREAM, outline=PINK, width=12)
    tail = [(x1 - 230, y0 + 8), (x1 - 150, y0 + 8), (x1 - 120, y0 - 80)]
    d.polygon(tail, fill=CREAM); d.line([tail[0], tail[2], tail[1]], fill=PINK, width=12, joint="curve")
    d.text(((x0+x1)/2, y0 + 105), lines[0], font=f, fill=BROWN, anchor="mm")
    d.text(((x0+x1)/2, y0 + 245), lines[1], font=font("Mali-SemiBold.ttf", 140), fill=DEEP, anchor="mm"); return im

outs = []
for i, fn in enumerate([opt1, opt2, opt3, opt4, opt5, opt6], 1):
    p = f"option-{i}.png"; fn().convert("RGB").save(p); outs.append(p)
sheet = Image.new("RGB", (3*620+20, 2*660+20), "white"); dd = ImageDraw.Draw(sheet)
for i, p in enumerate(outs):
    im = Image.open(p).resize((600, 600), Image.LANCZOS); x, y = 20 + (i%3)*620, 20 + (i//3)*660
    sheet.paste(im, (x, y)); dd.text((x + 300, y + 625), f"Option {i+1}", font=font("Fredoka-SemiBold.ttf", 34), fill=(90,60,70), anchor="mm")
sheet.save("more-options.jpg", quality=92)
