import math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC = "/tmp/claude-0/s/390735576538/scratchpad/logos/hookedbyceleste-logo-mascot.png"
FONTS = "/tmp/claude-0/s/390735576538/scratchpad/app/tools/reel-builder/fonts/"
S = 2000
base = Image.open(SRC).convert("RGBA").resize((S, S), Image.LANCZOS)

def ribbon(text, font_name, size, fill_band, edge, ink, out, mid_y=1730, half=760, sag=90, thick=200, tail=True):
    R = (half**2 + sag**2) / (2 * sag)
    cx, cy = S / 2, mid_y - R
    im = base.copy()
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a0 = math.asin(half / R)
    def pt(r, a): return (cx + r * math.sin(a), cy + r * math.cos(a))
    N = 200
    if tail:  # folded tails behind the band, darker pink
        for sgn in (-1, 1):
            a = sgn * (a0 - 0.01)
            ai = sgn * (a0 + 0.075)
            p = [pt(R - thick*0.38, a), pt(R + thick*0.62, a), pt(R + thick*0.45, ai), pt(R + thick*0.62 + 40, ai + sgn*0.03),
                 pt(R - thick*0.38 + 60, ai + sgn*0.035), pt(R - thick*0.2, ai)]
            d.polygon(p, fill=edge)
    outer = [pt(R + thick/2, -a0 + 2*a0*i/N) for i in range(N+1)]
    inner = [pt(R - thick/2, a0 - 2*a0*i/N) for i in range(N+1)]
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).polygon([(x, y+14) for x, y in outer+inner], fill=(120, 60, 80, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    im.alpha_composite(shadow)
    d.polygon(outer + inner, fill=fill_band, outline=edge, width=10)
    # thin stitched line inside the band
    for rr in (R + thick/2 - 24, R - thick/2 + 24):
        for i in range(0, N, 3):
            d.line([pt(rr, -a0 + 2*a0*i/N + 0.004), pt(rr, -a0 + 2*a0*(i+1.4)/N)], fill=edge + (0,) if len(edge)==4 else edge, width=5)
    im.alpha_composite(layer)
    # text along the arc
    font = ImageFont.truetype(FONTS + font_name, size)
    widths = [font.getlength(c) for c in text]
    total = sum(widths)
    a = -total / 2 / R
    for c, w in zip(text, widths):
        am = a + w / 2 / R
        x, y = pt(R + size*0.05, am)
        g = Image.new("RGBA", (size*2, size*2), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((size, size), c, font=font, fill=ink, anchor="mm")
        g = g.rotate(math.degrees(am), resample=Image.BICUBIC)
        im.alpha_composite(g, (int(x - size), int(y - size)))
        a += w / R
    im.convert("RGB").save(out, quality=95)

PINK, DEEP = (236, 120, 160), (214, 86, 132)
ribbon("Hooked by Celeste", "Mali-SemiBold.ttf", 128, (255, 252, 250), PINK, DEEP, "A.png", mid_y=1660, thick=180)
ribbon("Hooked by Celeste", "Mali-SemiBold.ttf", 128, PINK, DEEP, (255, 255, 255), "B.png", mid_y=1660, thick=180)
