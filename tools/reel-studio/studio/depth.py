"""Depth text: big words that sit BEHIND you or your piece (the person/piece covers the bottom of the letters).

A small, fast cutout model (U2-Net-p, ~5 MB, ~0.1 s a frame on a normal PC) finds the subject in each frame;
the text is drawn on the picture and the subject is pasted back on top. Captions with "behind": true use it.
"""
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "ai-cutout"
MODEL = "u2netp.onnx"
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
W, H = 1080, 1920
_S = None
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def ready():
    return (DIR / MODEL).exists()


def setup():
    DIR.mkdir(exist_ok=True)
    dst = DIR / MODEL
    if not dst.exists():
        tmp = dst.with_suffix(".part")
        req = urllib.request.Request(URL, headers={"User-Agent": "reel-studio"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as out:
            out.write(r.read())
        tmp.replace(dst)
    return dst


def _sess():
    global _S
    if _S is None:
        import onnxruntime as ort
        setup()
        o = ort.SessionOptions()
        o.log_severity_level = 3
        _S = ort.InferenceSession(str(DIR / MODEL), o, providers=["CPUExecutionProvider"])
    return _S


def fast_mask(img):
    """Soft subject mask (L, same size as img). 255 = you / your piece."""
    s = _sess()
    x = np.asarray(img.convert("RGB").resize((320, 320), Image.BILINEAR), np.float32) / 255.0
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    out = s.run(None, {s.get_inputs()[0].name: x})[0][0, 0]
    out = (out - out.min()) / max(1e-6, float(out.max() - out.min()))
    out = np.clip((out - 0.3) / 0.4, 0, 1)
    m = Image.fromarray((out * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)
    return m.filter(ImageFilter.GaussianBlur(2))


def subject_top(m):
    """Where the subject's top edge is (0-1 of the height), and its center x, or None."""
    a = np.asarray(m.resize((108, 192)), np.uint8) > 128
    if a.mean() < 0.01:
        return None
    rows = np.nonzero(a.any(axis=1))[0]
    cols = np.nonzero(a.any(axis=0))[0]
    return rows[0] / 192, rows[-1] / 192, (cols[0] + cols[-1]) / 2 / 108


class Depth:
    """Draws depth captions for a render; remembers masks so each frame is cut out once."""

    def __init__(self, fontpath, fill="#ffffff", shadow=(30, 15, 25)):
        self.fontpath = fontpath
        self.fill = tuple(fill) if isinstance(fill, (list, tuple)) else (fill or "#ffffff")
        self.shadow = shadow
        self._layout = {}
        self._fonts = {}

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(self.fontpath, size)
        return self._fonts[size]

    def layout(self, c, m):
        """Size and place the words once per caption: big, and low enough that the subject covers their bottom."""
        key = c.get("id") or c["text"]
        if key in self._layout:
            return self._layout[key]
        text = c["text"].replace("\n", " ").strip().upper()
        words = text.split()
        lines = [text] if len(words) <= 2 else [" ".join(words[:(len(words) + 1) // 2]), " ".join(words[(len(words) + 1) // 2:])]
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        size = 330
        while size > 90:
            f = self.font(size)
            if max(d.textlength(ln, font=f) for ln in lines) <= W * 0.92:
                break
            size -= 10
        lh = int(size * 0.95)
        block = lh * len(lines)
        st = subject_top(m) if m is not None else None
        if st:
            top, bottom, _ = st
            # the letters' lower ~40% go behind the head / the top of the piece
            y0 = int(max(H * 0.1, min(H * 0.55, top * H - block * 0.6)))
        else:
            y0 = int(H * 0.2)
        lay = dict(lines=lines, size=size, lh=lh, y0=y0)
        self._layout[key] = lay
        return lay

    def draw(self, img, base, m, c, t):
        """img: the frame being built (RGBA). base: the plain frame. m: its subject mask."""
        lay = self.layout(c, m)
        f = self.font(lay["size"])
        k = t - c["start"]
        a = min(1.0, k / 0.25) * (1.0 if c["end"] - t > 0.15 else max(0.0, (c["end"] - t) / 0.15))
        rise = int((1 - min(1.0, k / 0.35)) ** 3 * 60)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for n, ln in enumerate(lay["lines"]):
            tw = d.textlength(ln, font=f)
            x, y = (W - tw) / 2, lay["y0"] + n * lay["lh"] + rise
            d.text((x + 6, y + 10), ln, font=f, fill=self.shadow + (90,))
            d.text((x, y), ln, font=f, fill=self.fill, stroke_width=max(3, lay["size"] // 60), stroke_fill=self.shadow + (150,))
        if a < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(layer)
        if m is not None:
            # if the cutout would hide most of the words, the AI grabbed the wrong thing: keep them in front
            ta = np.asarray(layer.getchannel("A").resize((216, 384)), np.float32) > 60
            if ta.sum() and (np.asarray(m.resize((216, 384)), np.float32)[ta] > 128).mean() > 0.35:
                return
            fg = base.convert("RGBA")
            fg.putalpha(m)
            img.alpha_composite(fg)
