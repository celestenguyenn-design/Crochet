"""Stickers and text effects drawn on top of the reel.

Each overlay is a transparent PNG (emoji, stickers, your own PNGs, or styled text that the editor
draws in the browser), placed on the frame and animated. The same motion math lives in
web/more.js (ovAnim) so the preview matches the export.

  overlays [{id, kind: sticker|text, file, x, y (center, 0..1), scale (width as a fraction of the
             frame), rot (degrees), start, end, anim}]
"""
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image

ANIMS = {"none": "None", "pop": "Pop in", "bounce": "Bounce in", "spin": "Spin in", "slide": "Slide up",
         "wipe": "Type on (wipe)", "float": "Float", "wiggle": "Wiggle", "pulse": "Pulse", "shake": "Shake",
         "fade": "Fade"}


def anim_state(o, t):
    """(scale factor, dx, dy (fractions of the frame), extra rotation, alpha, wipe 0..1) at time t."""
    a, b = float(o.get("start", 0)), float(o.get("end", 0))
    k, kind = t - a, o.get("anim", "pop")
    s, dx, dy, rot, wipe = 1.0, 0.0, 0.0, 0.0, 1.0
    alpha = min(1.0, k / 0.12) * min(1.0, (b - t) / 0.12)
    if kind == "fade":
        alpha = min(1.0, k / 0.2) * min(1.0, (b - t) / 0.45)
    elif kind == "pop":
        p = min(1.0, k / 0.25)
        s = 0.4 + 0.6 * (1 - (1 - p) ** 3) + 0.08 * math.sin(math.pi * p)
    elif kind == "bounce":
        p = min(1.0, k / 0.5)
        s = 1 + 0.25 * math.exp(-5 * p) * math.cos(12 * p) - 0.25 * (1 - p) ** 6
    elif kind == "spin":
        p = min(1.0, k / 0.6)
        e = 1 - (1 - p) ** 3
        s, rot = 0.3 + 0.7 * e, -360 * (1 - e)
    elif kind == "slide":
        p = min(1.0, k / 0.4)
        dy = 0.25 * (1 - p) ** 3
        alpha *= p
    elif kind == "wipe":
        wipe = min(1.0, k / max(0.4, min(1.2, (b - a) * 0.4)))
    elif kind == "float":
        dy = -0.012 * math.sin(2 * math.pi * k / 2.2)
    elif kind == "wiggle":
        rot = 8 * math.sin(2 * math.pi * k * 1.6)
    elif kind == "pulse":
        s = 1 + 0.07 * math.sin(2 * math.pi * k * 1.8)
    elif kind == "shake":
        dx = 0.006 * math.sin(2 * math.pi * k * 9) * math.exp(-1.2 * (k % 1.5))
    return s, dx, dy, rot, max(0.0, alpha), wipe


@lru_cache(maxsize=64)
def _png(path, mtime):
    return Image.open(path).convert("RGBA")


def draw(img, overlays, t, sticker_dir):
    """Composite the overlays visible at time t onto img (RGBA, full frame)."""
    W, H = img.size
    for o in overlays or []:
        if not (o.get("start", 0) <= t < o.get("end", 0)) or not o.get("file"):
            continue
        f = Path(sticker_dir) / Path(o["file"]).name
        if not f.exists():
            continue
        s, dx, dy, rot, alpha, wipe = anim_state(o, t)
        if alpha <= 0.01 or wipe <= 0:
            continue
        src = _png(str(f), f.stat().st_mtime)
        w = max(2, int(W * float(o.get("scale", 0.3)) * s))
        h = max(2, int(src.height * w / src.width))
        im = src.resize((w, h), Image.LANCZOS)
        if wipe < 1:
            a = im.getchannel("A")
            a.paste(0, (int(w * wipe), 0, w, h))
            im.putalpha(a)
        if alpha < 1:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        r = float(o.get("rot", 0)) + rot
        if abs(r) > 0.05:
            im = im.rotate(-r, resample=Image.BICUBIC, expand=True)
        cx = (float(o.get("x", 0.5)) + dx) * W
        cy = (float(o.get("y", 0.5)) + dy) * H
        x, y = int(cx - im.width / 2), int(cy - im.height / 2)
        # alpha_composite needs the layer inside the frame: crop what sticks out
        l, t_, rgt, btm = max(0, -x), max(0, -y), min(im.width, W - x), min(im.height, H - y)
        if rgt <= l or btm <= t_:
            continue
        img.alpha_composite(im.crop((l, t_, rgt, btm)), (x + l, y + t_))
