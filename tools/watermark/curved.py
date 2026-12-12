"""Tiny hand-drawn style watermark that hugs a crochet piece's outline.

usage: python3 tools/watermark/curved.py IN.jpg OUT.jpg SPEC.json

SPEC.json (all points are pixels in the photo; trace them a few px OUTSIDE the piece):
{
  "font": "/path/to/Gaegu-700.woff", "size": 18,
  "text":   {"path": [[x,y], ...]},          # text runs along this path, in reading order;
                                              # letters' tops point to the LEFT of the travel
                                              # direction (going up = tops face left)
  "dashes": [[[x,y], ...], ...],             # dashed lines that follow the outline
  "hearts": [[x, y, size], ...],
  "sparkles": [[x, y, size], ...],
  "dots": [[x, y, r], ...]
}
"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEXT = "@hookedbyceleste"
WHITE = (255, 255, 255, 240)


def smooth(pts, n=24):
    """Catmull-Rom through the points -> dense polyline."""
    if len(pts) < 3:
        return [tuple(p) for p in pts]
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t
                                    + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def walker(poly):
    seg = [math.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1)]
    total = sum(seg)

    def at(s):
        s = max(0, min(total, s))
        for i, L in enumerate(seg):
            if s <= L or i == len(seg) - 1:
                t = s / L if L else 0
                (x0, y0), (x1, y1) = poly[i], poly[i + 1]
                return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, math.atan2(y1 - y0, x1 - x0)
            s -= L
    return at, total


def put(layer, shadow, ch, font, x, y, ang):
    s = font.size * 3
    for img, fill, off in ((layer, WHITE, (0, 0)), (shadow, (0, 0, 0, 110), (1, 1))):
        g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((s / 2, s / 2), ch, font=font, fill=fill, anchor="mm")
        g = g.rotate(-math.degrees(ang), resample=Image.BICUBIC)
        img.alpha_composite(g, (int(x - s / 2 + off[0]), int(y - s / 2 + off[1])))


def heart(d, x, y, s, fill=WHITE):
    pts = []
    for k in range(60):
        t = 2 * math.pi * k / 60
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x + hx * s / 32, y - hy * s / 32))
    d.polygon(pts, fill=fill)


def sparkle(d, x, y, r, fill=WHITE):
    pts = []
    for k in range(8):
        a = math.pi / 4 * k
        rr = r if k % 2 == 0 else r * 0.25
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    d.polygon(pts, fill=fill)


def main():
    src, out, specf = sys.argv[1:4]
    spec = json.load(open(specf))
    im = Image.open(src).convert("RGBA")
    size = spec.get("size", 18)
    font = ImageFont.truetype(spec["font"], size)
    W = max(2, round(size / 9))  # line weight

    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)

    if "text" in spec:
        at, total = walker(smooth(spec["text"]["path"]))
        widths = [font.getlength(c) for c in TEXT]
        s = max(0, (total - sum(widths)) / 2)
        for c, w in zip(TEXT, widths):
            x, y, a = at(s + w / 2)
            put(layer, shadow, c, font, x, y, a)
            s += w

    for line in spec.get("dashes", []):
        at, total = walker(smooth(line))
        dash, gap, s = size * 0.42, size * 0.38, 0
        while s < total:
            x0, y0, _ = at(s)
            x1, y1, _ = at(min(total, s + dash))
            for dr, fill, o in ((ds, (0, 0, 0, 110), 1), (d, WHITE, 0)):
                dr.line((x0 + o, y0 + o, x1 + o, y1 + o), fill=fill, width=W)
            s += dash + gap

    for x, y, s in spec.get("hearts", []):
        heart(ds, x + 1, y + 1, s, (0, 0, 0, 110)); heart(d, x, y, s)
    for x, y, s in spec.get("sparkles", []):
        sparkle(ds, x + 1, y + 1, s, (0, 0, 0, 110)); sparkle(d, x, y, s)
    for x, y, r in spec.get("dots", []):
        ds.ellipse((x - r + 1, y - r + 1, x + r + 1, y + r + 1), fill=(0, 0, 0, 110))
        d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE)

    shadow = shadow.filter(ImageFilter.GaussianBlur(1.2))
    im = Image.alpha_composite(Image.alpha_composite(im, shadow), layer)
    im.convert("RGB").save(out, quality=94)


if __name__ == "__main__":
    main()
