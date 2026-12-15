"""Split screen and picture-in-picture: a step can show a second clip next to (or inside) its own.

  shot["layout"] = {mode: split-v | split-h | pip | wipe, media2, in2,
                    labels: bool, label1: "before", label2: "after", corner: tl|tr|bl|br, size: 0.36}

  split-v  before on top, after below        split-h  side by side
  pip      the second clip in a corner        wipe     a line sweeps across from before to after
The editor mirrors this in web/more.js (layoutFrame / drawLayoutMarks).
"""
import math

from PIL import Image, ImageDraw

MODES = {"split-v": "Before / after (top & bottom)", "split-h": "Side by side",
         "pip": "Picture-in-picture", "wipe": "Before → after wipe"}


def wipe_pos(u):
    x = min(1.0, max(0.0, (u - 0.15) / 0.7))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def second_shot(shot, media2, info2):
    """A stand-in shot for the second clip, covering the same stretch of time."""
    lay = shot["layout"]
    if info2 is None:  # photo
        return dict(media=media2, kind="photo", dur=shot["dur"], zoom=[1, 1], **{"in": 0.0, "out": 0.0})
    length = max(0.3, shot["out"] - shot["in"]) if shot.get("kind") == "video" else shot["dur"]
    d = info2["duration"]
    a = min(max(0.0, float(lay.get("in2", 0))), max(0.0, d - min(length, d)))
    return dict(media=media2, kind="video", dur=shot["dur"], ramp=shot.get("ramp", "none"),
                zoom=[1, 1], gains=shot.get("gains"), **{"in": round(a, 3), "out": round(a + min(length, d), 3)})


def _label(img, text, x, y, font, align="left"):
    if not text:
        return
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), text, font=font)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    if align == "right":
        x -= w + 44
    d.rounded_rectangle((x, y, x + w + 44, y + h + 30), radius=(h + 30) // 2, fill=(255, 255, 255, 235))
    d.text((x + 22 - bb[0], y + 15 - bb[1]), text, font=font, fill=(70, 50, 45, 255))


def compose(main, second, lay, u, font):
    """main, second: full W×H RGB frames. Returns the combined RGB frame."""
    W, H = main.size
    mode = lay.get("mode")
    l1, l2 = (lay.get("label1", "before"), lay.get("label2", "after")) if lay.get("labels", True) else ("", "")
    if mode == "split-v":
        out = Image.new("RGB", (W, H))
        out.paste(main.crop((0, H // 4, W, H // 4 + H // 2)), (0, 0))
        out.paste(second.crop((0, H // 4, W, H // 4 + H // 2)), (0, H // 2))
        out = out.convert("RGBA")
        ImageDraw.Draw(out).rectangle((0, H // 2 - 4, W, H // 2 + 4), fill=(255, 255, 255, 255))
        _label(out, l1, 40, H // 2 - 130, font)
        _label(out, l2, 40, H // 2 + 40, font)
    elif mode == "split-h":
        out = Image.new("RGB", (W, H))
        out.paste(main.crop((W // 4, 0, W // 4 + W // 2, H)), (0, 0))
        out.paste(second.crop((W // 4, 0, W // 4 + W // 2, H)), (W // 2, 0))
        out = out.convert("RGBA")
        ImageDraw.Draw(out).rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=(255, 255, 255, 255))
        _label(out, l1, 30, int(H * 0.62), font)
        _label(out, l2, W // 2 + 30, int(H * 0.62), font)
    elif mode == "wipe":
        x = int(W * wipe_pos(u))
        out = main.copy()
        if x > 0:
            out.paste(second.crop((0, 0, x, H)), (0, 0))
        out = out.convert("RGBA")
        d = ImageDraw.Draw(out)
        if 0 < x < W:
            d.rectangle((x - 4, 0, x + 4, H), fill=(255, 255, 255, 255))
            d.ellipse((x - 30, H // 2 - 30, x + 30, H // 2 + 30), fill=(255, 255, 255, 255))
            d.polygon([(x - 16, H // 2), (x - 6, H // 2 - 10), (x - 6, H // 2 + 10)], fill=(120, 90, 80, 255))
            d.polygon([(x + 16, H // 2), (x + 6, H // 2 - 10), (x + 6, H // 2 + 10)], fill=(120, 90, 80, 255))
        if x < W - 200:
            _label(out, l1, W - 40, int(H * 0.62), font, "right")
        if x > 200:
            _label(out, l2, 40, int(H * 0.62), font)
    else:  # pip
        size = min(0.6, max(0.2, float(lay.get("size", 0.36))))
        pw, ph = int(W * size), int(H * size)
        small = second.resize((pw, ph), Image.LANCZOS)
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=36, fill=255)
        corner = lay.get("corner", "tr")
        m = 44
        x = W - pw - m if "r" in corner else m
        y = m + 120 if "t" in corner else H - ph - m - 200
        out = main.convert("RGBA")
        d = ImageDraw.Draw(out)
        d.rounded_rectangle((x - 8, y - 8, x + pw + 8, y + ph + 8), radius=42, fill=(255, 255, 255, 255))
        out.paste(small, (x, y), mask)
        if lay.get("labels", False):
            _label(out, l2, x + 16, y + ph - 90, font)
    return out.convert("RGB")
