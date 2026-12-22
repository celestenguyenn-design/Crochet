"""The big opening title: a small line, then the piece's name huge and bouncy (white, soft shadow).
Drawn once as a picture and placed like a sticker, so the preview and the export match."""
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .engine import FLAVORS  # noqa: F401  (puts reel-builder on the path)

FONT = Path(__file__).resolve().parents[2] / "reel-builder" / "fonts" / "Gaegu-Bold.ttf"
W = 1000                       # drawing width; the reel is 1080 wide
BOUNCE = (6, -14, 10, -8, 8)


def _line(img, text, size, y, fat, bounce):
    d = ImageDraw.Draw(img)
    while True:                                   # shrink until it fits
        f = ImageFont.truetype(str(FONT), size)
        gap = fat * 1.6
        ws = [f.getlength(c) + (gap if c != " " else -size * .12) for c in text]
        if sum(ws) <= W - 60 or size <= 40:
            break
        size = int(size * .94)
    x = (img.width - sum(ws)) / 2
    for i, c in enumerate(text):
        d.text((x + gap / 2, y + bounce[i % len(bounce)] * size / 300), c, font=f, fill="white",
               stroke_width=max(1, round(fat * min(1, size / 200)) if fat > 5 else fat), stroke_fill="white")
        x += ws[i]
    return y + size


def _two(text):
    """A long name goes on two lines, split near the middle."""
    ws = text.split()
    if len(text) <= 11 or len(ws) < 2:
        return [text]
    k = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
    return [" ".join(ws[:k]), " ".join(ws[k:])]


def draw(small, big, out):
    img = Image.new("RGBA", (W + 80, 1000), (255, 255, 255, 0))
    y = 60
    if small:
        y = _line(img, small, 104, y, 3, (0,)) - 24
    for ln in _two(big.upper()):
        y = _line(img, ln, 300, y, 11, BOUNCE) - 10
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .5))
    sh = Image.new("RGBA", img.size, (60, 25, 30, 0))
    sh.putalpha(a)
    img = Image.alpha_composite(sh, img)
    img = img.crop(img.getchannel("A").getbbox())
    img.save(out)
    return img.size


def overlay(small, big, sticker_dir, end=3.2, y=0.24):
    """The title as an overlay for the project."""
    d = Path(sticker_dir)
    d.mkdir(parents=True, exist_ok=True)
    name = f"title-{uuid.uuid4().hex[:8]}.png"
    w, h = draw(small, big, d / name)
    top = 0.13 + h / 1920 / 2                    # clear of the app's top buttons
    return dict(id=uuid.uuid4().hex[:8], kind="sticker", file=name, text=f"{small} {big}".strip(), x=0.5,
                y=round(max(y, top), 3), scale=round(min(0.92, w / 1080), 3), rot=0, start=0.0, end=round(end, 2),
                anim="fade", magic=True, title=True)
