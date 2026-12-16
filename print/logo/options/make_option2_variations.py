import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
exec(open('more.py').read().split('def opt1')[0])  # base, fonts, arc_text, colors

def sticker(im, text, f, x, y, fill, outline, ow, shadow=True):
    if shadow:
        sh = Image.new("RGBA", im.size, (0,0,0,0))
        ImageDraw.Draw(sh).text((x, y + 14), text, font=f, fill=(120,60,80,110), anchor="mm", stroke_width=ow+8, stroke_fill=(120,60,80,110))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((x, y), text, font=f, fill=fill, anchor="mm", stroke_width=ow, stroke_fill=outline)

def arc_sticker(im, text, f, r, fill, outline, ow, cy_text=1730):
    # smile-shaped curve: letters on a circle whose bottom sits at cy_text
    cx, cy = S/2, cy_text - r
    sh = Image.new("RGBA", im.size, (0,0,0,0))
    arc_text(sh, text, f, cx, cy + 14, r, 90, (120,60,80,110), stroke=ow+8, stroke_fill=(120,60,80,110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    arc_text(im, text, f, cx, cy, r, 90, fill, stroke=ow, stroke_fill=outline)

W = (255, 255, 255)
V = []
def v(name, fn): V.append((name, fn))

v("A  your font (Mali)", lambda im: sticker(im, "hookedbyceleste", font("Mali-SemiBold.ttf", 190), S/2, 1720, PINK, W, 26))
v("B  softer + smaller", lambda im: sticker(im, "hookedbyceleste", font("Baloo2-Bold.ttf", 165), S/2, 1745, PINK, W, 22))
v("C  gentle curve", lambda im: arc_sticker(im, "hookedbyceleste", font("Baloo2-Bold.ttf", 185), 1500, PINK, W, 26))
v("D  white letters, pink edge", lambda im: sticker(im, "hookedbyceleste", font("Baloo2-Bold.ttf", 190), S/2, 1720, W, DEEP, 22))
def two_tone(im):
    f = font("Baloo2-Bold.ttf", 190); a, b = "hookedby", "celeste"
    wa, wb = f.getlength(a), f.getlength(b); x0 = S/2 - (wa + wb)/2
    sticker(im, a, f, x0 + wa/2, 1720, BROWN, W, 26); sticker(im, b, f, x0 + wa + wb/2, 1720, PINK, W, 26)
v("E  two-tone", two_tone)
v("F  bubbly (Sniglet)", lambda im: sticker(im, "hookedbyceleste", font("Sniglet-ExtraBold.ttf", 175), S/2, 1725, PINK, W, 26))

sheet = Image.new("RGB", (3*620+20, 2*670+20), "white"); dd = ImageDraw.Draw(sheet)
for i, (name, fn) in enumerate(V):
    im = base.copy(); fn(im); im.convert("RGB").save(f"opt2-{'ABCDEF'[i]}.png")
    t = im.convert("RGB").resize((600, 600), Image.LANCZOS); x, y = 20 + (i%3)*620, 20 + (i//3)*670
    sheet.paste(t, (x, y)); dd.text((x + 300, y + 630), name, font=font("Fredoka-SemiBold.ttf", 34), fill=(90,60,70), anchor="mm")
sheet.save("opt2-variations.jpg", quality=92)
