"""Tiny curved "@hookedbyceleste" watermark that hugs the outside edge of a piece.

usage: python3 tools/watermark/curved.py IN.jpg OUT.jpg CX CY RADIUS START_DEG [SIZE] [FONT]
  CX, CY      centre of the piece (pixels)
  RADIUS      distance from that centre to where the text sits (just outside the piece)
  START_DEG   where the text starts on the circle: 0 = right, 90 = straight down,
              180 = left (screen angles). Text runs clockwise-reversed from there,
              i.e. from the left side down toward the bottom when START is ~170.
  SIZE        font size in px (default: 2.3% of the photo width)
"""
import math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEXT = "@hookedbyceleste"
WHITE = (255, 255, 255, 235)


def put(layer, shadow, ch, font, x, y, rot):
    """Draw one character centred at (x, y), rotated rot degrees (PIL: counter-clockwise)."""
    s = font.size * 3
    for img, fill, off in ((layer, WHITE, (0, 0)), (shadow, (0, 0, 0, 120), (1, 1))):
        g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((s / 2, s / 2), ch, font=font, fill=fill, anchor="ms")
        g = g.rotate(rot, resample=Image.BICUBIC)
        img.alpha_composite(g, (int(x - s / 2 + off[0]), int(y - s / 2 + off[1])))


def sparkle(d, x, y, r):
    pts = []
    for k in range(8):
        a = math.pi / 4 * k
        rr = r if k % 2 == 0 else r * 0.28
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    d.polygon(pts, fill=WHITE)


def main():
    a = sys.argv[1:]
    src, out, cx, cy, R, start = a[0], a[1], *map(float, a[2:6])
    im = Image.open(src).convert("RGBA")
    size = int(a[6]) if len(a) > 6 else max(14, round(im.width * 0.023))
    fontpath = a[7] if len(a) > 7 else None
    font = ImageFont.truetype(fontpath, size)

    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))

    # Text reads left-to-right around the lower-left of the circle: the angle goes DOWN
    # from START, and the tops of the letters face the centre (so they hug the piece).
    th = math.radians(start)
    for ch in TEXT:
        w = font.getlength(ch) + size * 0.04
        th_mid = th - (w / 2) / R
        x, y = cx + R * math.cos(th_mid), cy + R * math.sin(th_mid)
        rot = math.degrees(th_mid) - 90  # tangent direction, letters' tops toward centre
        put(layer, shadow, ch, font, x, y, -rot)
        th -= w / R

    # a little dotted trail + sparkle after the text, then a tiny heart-dot before it
    d = ImageDraw.Draw(layer)
    th -= size * 0.5 / R
    for i, rr in enumerate((size * 0.13, size * 0.11, size * 0.09)):
        x, y = cx + R * math.cos(th), cy + R * math.sin(th)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=WHITE)
        th -= size * 0.55 / R
    x, y = cx + (R + size * 0.1) * math.cos(th), cy + (R + size * 0.1) * math.sin(th)
    sparkle(d, x, y - size * 0.15, size * 0.45)
    th0 = math.radians(start) + size * 0.7 / R
    x, y = cx + R * math.cos(th0), cy + R * math.sin(th0)
    sparkle(d, x, y, size * 0.3)

    shadow = shadow.filter(ImageFilter.GaussianBlur(1.2))
    im = Image.alpha_composite(Image.alpha_composite(im, shadow), layer)
    im.convert("RGB").save(out, quality=94)


if __name__ == "__main__":
    main()
