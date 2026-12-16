"""Tiny "@hookedbyceleste" watermark traced on the plush's REAL outline.

1. Cuts the plush out of the photo with rembg (isnet-general-use model; hands/background
   come out darker, so a high threshold keeps only the plush).
2. Grows that outline outward by a few px and draws dashes / the text right along it.

usage: python3 tools/watermark/outline.py IN.jpg OUT.jpg SPEC.json [--debug DEBUG.png]

SPEC.json (angles in degrees around the plush's centre: 0 = right, 90 = down,
           180 = left, -90 = up; a range [a, b] runs from a to b):
{
  "font": ".../gaegu-latin-700-normal.woff", "size": 19,
  "threshold": 200,            # mask cut-off 0-255
  "gap": 7,                    # px between plush edge and the dashes
  "text": [80, 20],            # text range; letters' tops face the plush
  "dashes": [[195, 230], [-40, -5]],
  "hearts": [[-60, 14]],       # [angle, size] just outside the edge
  "sparkles": [[135, 7]], "dots": [[145, 2.2]]
}
pip install rembg onnxruntime opencv-python-headless
"""
import json, math, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEXT = "@hookedbyceleste"
WHITE = (255, 255, 255, 240)
SHADOW = (0, 0, 0, 110)


def plush_mask(im, threshold):
    from rembg import remove, new_session
    m = np.array(remove(im.convert("RGB"), session=new_session("isnet-general-use"), only_mask=True))
    m = (m >= threshold).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = (lab == keep).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    return m


def ring(mask, offset, bridge=0):
    """Outline of the mask grown by `offset` px, as a smooth closed list of points.
    bridge > 0 first fills gaps narrower than that (e.g. between two feet) so text glides over them."""
    if bridge:
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bridge, bridge)))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * offset + 1, 2 * offset + 1))
    grown = cv2.dilate(mask, k)
    cs, _ = cv2.findContours(grown, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    # smooth (circular moving average) so the line flows instead of following every stitch
    w = 9
    pad = np.vstack([c[-w:], c, c[:w]])
    ker = np.ones(2 * w + 1) / (2 * w + 1)
    sm = np.stack([np.convolve(pad[:, j], ker, mode="same")[w:-w] for j in (0, 1)], 1)
    return sm


def segment(pts, centre, a0, a1):
    """Longest run of contour points whose angle lies between a0 and a1, ordered a0 -> a1."""
    cx, cy = centre
    lo, hi = min(a0, a1), max(a0, a1)
    ang = np.degrees(np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx))
    ang = (ang - lo) % 360 + lo
    inside = (ang >= lo) & (ang <= hi)
    n = len(pts)
    if inside.all():
        return pts
    start = int(np.argmin(inside))  # an index that is outside, so runs don't wrap
    best, cur = [], []
    for k in range(n + 1):
        i = (start + k) % n
        if k < n and inside[i]:
            cur.append(i)
        else:
            if len(cur) > len(best):
                best = cur
            cur = []
    seg = pts[best]
    sa = (math.degrees(math.atan2(seg[0][1] - cy, seg[0][0] - cx)) - lo) % 360 + lo
    ea = (math.degrees(math.atan2(seg[-1][1] - cy, seg[-1][0] - cx)) - lo) % 360 + lo
    if abs(sa - a0) > abs(ea - a0):
        seg = seg[::-1]
    return seg


def point_at(pts, centre, a):
    cx, cy = centre
    ang = np.degrees(np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx))
    i = int(np.argmin(np.abs((ang - a + 180) % 360 - 180)))
    return pts[i]


def walker(poly):
    seg = [math.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1)]
    total = sum(seg)

    def at(s):
        s = max(0, min(total, s))
        for i, L in enumerate(seg):
            if s <= L or i == len(seg) - 1:
                t = s / L if L else 0
                (x0, y0), (x1, y1) = poly[i], poly[i + 1]
                # direction from a wider window so letters don't wobble
                j0, j1 = max(0, i - 6), min(len(poly) - 1, i + 7)
                a = math.atan2(poly[j1][1] - poly[j0][1], poly[j1][0] - poly[j0][0])
                return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, a
            s -= L
    return at, total


def put(layer, shadow, ch, font, x, y, ang):
    s = font.size * 3
    for img, fill, off in ((layer, WHITE, 0), (shadow, SHADOW, 1)):
        g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((s / 2, s / 2), ch, font=font, fill=fill, anchor="mm")
        g = g.rotate(-math.degrees(ang), resample=Image.BICUBIC)
        img.alpha_composite(g, (int(x - s / 2 + off), int(y - s / 2 + off)))


def heart(d, x, y, s, fill):
    pts = []
    for k in range(60):
        t = 2 * math.pi * k / 60
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x + hx * s / 32, y - hy * s / 32))
    d.polygon(pts, fill=fill)


def sparkle(d, x, y, r, fill):
    """Soft 4-point sparkle with curved sides (a chubby astroid)."""
    pts = []
    for k in range(80):
        t = 2 * math.pi * k / 80
        c, sn = math.cos(t), math.sin(t)
        pts.append((x + r * math.copysign(abs(c) ** 3.4, c), y + r * math.copysign(abs(sn) ** 3.4, sn)))
    d.polygon(pts, fill=fill)

def main():
    a = sys.argv[1:]
    src, out, specf = a[0], a[1], a[2]
    dbg = a[a.index("--debug") + 1] if "--debug" in a else None
    spec = json.load(open(specf))
    im = Image.open(src).convert("RGBA")
    size, gap = spec.get("size", 19), spec.get("gap", 7)
    font = ImageFont.truetype(spec["font"], size)
    W = max(2, round(size / 9))

    mask = plush_mask(im, spec.get("threshold", 200))
    if "box" in spec:  # [x0, y0, x1, y1] as fractions: keep only the plush inside it (drops fingers)
        x0, y0, x1, y1 = spec["box"]; h, w = mask.shape
        keep = np.zeros_like(mask); keep[int(y0*h):int(y1*h), int(x0*w):int(x1*w)] = 1
        mask = mask * keep
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
        if n > 1: mask = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    ys, xs = np.nonzero(mask)
    centre = spec.get("centre") or (float(xs.mean()), float(ys.mean()))
    near = ring(mask, gap)                                   # dashes / doodles
    far = ring(mask, gap + int(size * 0.55), spec.get("bridge", 61))                 # text baseline (centre line)
    deco = ring(mask, gap + int(size * 0.9))                 # hearts / sparkles

    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)

    if "text" in spec:
        seg = segment(far, centre, *spec["text"])
        at, total = walker([tuple(p) for p in seg])
        widths = [font.getlength(c) for c in TEXT]
        s = max(0, (total - sum(widths)) / 2) if spec.get("text_centre", True) else 0
        for c, w in zip(TEXT, widths):
            x, y, ang = at(s + w / 2)
            put(layer, shadow, c, font, x, y, ang)
            s += w

    # doodle lines: a pattern of star - dash - dot - dash - star ... along the outline
    for a0, a1 in spec.get("dashes", []):
        at, total = walker([tuple(p) for p in segment(near, centre, a0, a1)])
        unit = ["dash", "dot", "dash", "star"]
        step = size * 0.72                       # distance between pattern items
        n = max(4, int(total // step))
        n -= n % 4                               # always start AND end on a star
        sp = total / n
        for k in range(n + 1):
            kind = "star" if k % 4 == 0 else unit[(k - 1) % 4]
            x, y, ang = at(k * sp)
            if kind == "star":
                r = size * (0.36 if k in (0, n) else 0.3)
                sparkle(ds, x + 1, y + 1, r, SHADOW); sparkle(d, x, y, r, WHITE)
            elif kind == "dot":
                r = W * 0.9
                ds.ellipse((x - r + 1, y - r + 1, x + r + 1, y + r + 1), fill=SHADOW)
                d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE)
            else:
                h = size * 0.2
                dx, dy = math.cos(ang) * h, math.sin(ang) * h
                ds.line((x - dx + 1, y - dy + 1, x + dx + 1, y + dy + 1), fill=SHADOW, width=W)
                d.line((x - dx, y - dy, x + dx, y + dy), fill=WHITE, width=W)

    for ang, sz in spec.get("hearts", []):
        x, y = point_at(deco, centre, ang)
        heart(ds, x + 1, y + 1, sz, SHADOW); heart(d, x, y, sz, WHITE)
    for ang, sz in spec.get("sparkles", []):
        x, y = point_at(deco, centre, ang)
        sparkle(ds, x + 1, y + 1, sz, SHADOW); sparkle(d, x, y, sz, WHITE)
    for ang, r in spec.get("dots", []):
        x, y = point_at(deco, centre, ang)
        ds.ellipse((x - r + 1, y - r + 1, x + r + 1, y + r + 1), fill=SHADOW)
        d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE)

    shadow = shadow.filter(ImageFilter.GaussianBlur(1.2))
    res = Image.alpha_composite(Image.alpha_composite(im, shadow), layer)
    res.convert("RGB").save(out, quality=94)

    if dbg:  # outline + centre + angle ticks, to pick ranges
        g = Image.alpha_composite(im, layer)
        dd = ImageDraw.Draw(g)
        dd.line([tuple(p) for p in near] + [tuple(near[0])], fill=(255, 0, 0, 255), width=1)
        cx, cy = centre
        for t in range(-180, 180, 15):
            x, y = point_at(deco, centre, t)
            dd.text((x, y), str(t), fill=(255, 0, 0, 255))
        dd.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 0, 0, 255))
        g.convert("RGB").save(dbg)


if __name__ == "__main__":
    main()
