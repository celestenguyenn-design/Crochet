"""AI captions, CapCut style: spoken words appear in short chunks and the word being said lights up.

Captions that come from speech (auto captions, the AI narrator, Make a reel for me's voice) carry
`words`: [[word, start, end], ...] in reel seconds. The project's `cc` setting picks how they look:

  karaoke  every word shows, the one being said turns the accent color and grows a little
  box      the word being said gets a colored highlight box behind it
  pop      one big word at a time, popping in
  build    words appear as they're said
  plain    no word effect (the reel's normal caption look)

Plus `color` (accent), `upper` (ALL CAPS) and `emoji` (a matching emoji pops in next to some chunks).
The browser preview (web/ai.js) draws the same thing.
"""
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
STYLES = {
    "karaoke": "Karaoke (word lights up)",
    "box": "Highlight box",
    "pop": "One word at a time",
    "build": "Words appear as said",
    "plain": "Plain",
}
COLORS = ["#ffd84d", "#ff7eb6", "#7cf0c8", "#8fd3ff", "#c9a7ff", "#ff9e5e"]
DEFAULT = dict(style="karaoke", color="#ffd84d", upper=False, emoji=False)   # emoji off by default: it reads as an AI edit
EMOJI_FONT = Path("C:/Windows/Fonts/seguiemj.ttf")
EMOJI_WORDS = [
    (r"\b(love|loved|heart)\b", "💖"), (r"\b(cute|cutest|adorable|baby)\b", "🥹"), (r"\b(tiny|little|mini|small)\b", "🤏"),
    (r"\b(yarn|crochet\w*|knit\w*|stitch\w*|hook)\b", "🧶"), (r"\b(gift|present|order)\b", "🎁"),
    (r"\b(free|pattern)\b", "📝"), (r"\b(done|finished|ready|ta-da|tada)\b", "✨"), (r"\b(wow|omg|crazy)\b", "😱"),
    (r"\b(sleep\w*|cozy|comfy)\b", "😴"), (r"\b(hours?|minutes?|time|took)\b", "⏰"), (r"\b(happy|smile|yay)\b", "😊"),
    (r"\b(christmas|xmas|santa)\b", "🎄"), (r"\b(snow\w*|winter)\b", "❄️"), (r"\b(flower\w*|bouquet|tulip\w*)\b", "🌷"),
    (r"\b(panda)\b", "🐼"), (r"\b(frog)\b", "🐸"), (r"\b(bee)\b", "🐝"), (r"\b(bunny|rabbit)\b", "🐰"), (r"\b(cat|kitty)\b", "🐱"),
    (r"\b(dog|puppy)\b", "🐶"), (r"\b(bear|teddy)\b", "🧸"), (r"\b(duck)\b", "🦆"), (r"\b(strawberr\w*)\b", "🍓"),
    (r"\b(mushroom)\b", "🍄"), (r"\b(shop|sale|sell\w*)\b", "🛍️"), (r"\b(comment|tell me|which|what)\b", "👇"),
    (r"\b(clay)\b", "🎨"), (r"\b(sun|summer)\b", "☀️"), (r"\b(star)\b", "⭐"), (r"\b(bamboo|plant|leaf)\b", "🌿"),
]


def emoji_for(text):
    t = (text or "").lower()
    for pat, e in EMOJI_WORDS:
        if re.search(pat, t):
            return e
    return None


def words_for(a, b, text):
    """Word timings inside a chunk, by how long each word is to say (when only the chunk is timed)."""
    ws = [w for w in (text or "").replace("\n", " ").split() if w]
    if not ws:
        return []
    weights = [len(re.sub(r"\W", "", w)) + 2 for w in ws]
    tot = sum(weights)
    out, t = [], a
    for w, k in zip(ws, weights):
        d = (b - a) * k / tot
        out.append([w, round(t, 3), round(t + d, 3)])
        t += d
    return out


def tag_emoji(captions, every=2):
    """Give some spoken chunks a matching emoji (not all: it gets busy)."""
    last = -9
    for i, c in enumerate(captions):
        if not c.get("words"):
            continue
        e = emoji_for(c["text"])
        if e and i - last >= every:
            c["emoji"] = e
            last = i
        else:
            c.pop("emoji", None)
    return captions


def _rgb(h):
    h = (h or "#ffd84d").lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Drawer:
    """Draws word captions; caches each rendered word."""

    def __init__(self, fontpath, cc, safe=False):
        self.cc = dict(DEFAULT, **(cc or {}))
        self.fontpath = fontpath
        self.safe = safe
        self._fonts, self._words = {}, {}
        self.accent = _rgb(self.cc["color"])

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(self.fontpath, size)
        return self._fonts[size]

    def word_img(self, w, size, active):
        style = self.cc["style"]
        key = (w, size, active, style)
        if key in self._words:
            return self._words[key]
        f = self.font(size)
        sw = max(4, size // 9)
        bb = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), w, font=f, stroke_width=sw)
        pad = 26
        im = Image.new("RGBA", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        org = (pad - bb[0], pad - bb[1])
        if style == "box" and active:
            d.rounded_rectangle((pad - 16, pad - 8, im.width - pad + 16, im.height - pad + 10), radius=22,
                                fill=self.accent + (255,))
            d.text(org, w, font=f, fill=(36, 20, 32, 255))
        else:
            fill = self.accent if (active and style in ("karaoke", "build", "pop")) else (255, 255, 255)
            d.text((org[0], org[1] + 6), w, font=f, fill=(20, 10, 20, 110), stroke_width=sw, stroke_fill=(20, 10, 20, 110))
            d.text(org, w, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=(28, 16, 28, 255))
        self._words[key] = (im, pad)
        return im, pad

    def emoji_img(self, e, size=110):
        key = ("emoji", e, size)
        if key not in self._words:
            img = None
            if EMOJI_FONT.exists():
                try:
                    f = ImageFont.truetype(str(EMOJI_FONT), size)
                    img = Image.new("RGBA", (int(size * 1.6), int(size * 1.6)), (0, 0, 0, 0))
                    ImageDraw.Draw(img).text((size * 0.1, size * 0.1), e, font=f, embedded_color=True)
                    bb = img.getbbox()
                    img = img.crop(bb) if bb else None
                except Exception:
                    img = None
            self._words[key] = img
        return self._words[key]

    def draw(self, img, c, t):
        words = c.get("words") or []
        if not words:
            return
        style, upper = self.cc["style"], self.cc.get("upper")
        k = -1
        for i, (_, a, _) in enumerate(words):
            if a <= t:
                k = i
        if style == "pop":
            show = [max(k, 0)]
        elif style == "build":
            show = list(range(0, max(k, 0) + 1))
        else:
            show = list(range(len(words)))
        size = 128 if style == "pop" else 94
        items = []
        for i in show:
            w = words[i][0].upper() if upper else words[i][0]
            items.append((i, w))
        # lay out in lines no wider than 86% of the screen
        gap = int(size * 0.28)
        lines, cur, cw = [], [], 0
        sizes = {}
        for i, w in items:
            im, pad = self.word_img(w, size, i == k)
            ww = im.width - 2 * pad
            sizes[i] = (im, pad, ww)
            if cur and cw + gap + ww > W * 0.86:
                lines.append(cur)
                cur, cw = [], 0
            cur.append(i)
            cw += (gap if cw else 0) + ww
        if cur:
            lines.append(cur)
        lh = int(size * 1.22)
        cy = H * (0.7 if self.safe else 0.75) + size * 0.5   # lower third: never over the work
        top = cy - lh * len(lines) / 2
        # whole chunk pops in; the active word gets a little bounce
        k0 = t - c["start"]
        enter = 0.86 + 0.14 * (1 - (1 - min(1, k0 / 0.14)) ** 3)
        out_a = 1.0 if c.get("end", 9e9) - t > 0.08 else max(0.0, (c["end"] - t) / 0.08)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        right_edge, first_top = 0, top
        for n, line in enumerate(lines):
            total_w = sum(sizes[i][2] for i in line) + gap * (len(line) - 1)
            x = (W - total_w) / 2
            y = top + n * lh
            for i in line:
                im, pad, ww = sizes[i]
                s = 1.0
                if i == k and style in ("karaoke", "pop", "build"):
                    p = min(1, (t - words[i][1]) / 0.18)
                    s = (1.1 if style == "karaoke" else 1.0) + (0.25 if style == "pop" else 0.08) * math.sin(math.pi * p) * (1 - p * 0.3)
                if s != 1.0:
                    sim = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
                    layer.alpha_composite(sim, (int(x - pad - (sim.width - im.width) / 2), int(y - pad - (sim.height - im.height) / 2)))
                else:
                    layer.alpha_composite(im, (int(x - pad), int(y - pad)))
                x += ww + gap
                right_edge = max(right_edge, x)
        if self.cc.get("emoji") and c.get("emoji"):
            em = self.emoji_img(c["emoji"])
            if em is not None:
                p = min(1, max(0, (k0 - 0.1) / 0.25))
                if p > 0:
                    s = 0.4 + 0.6 * p + 0.15 * math.sin(math.pi * p)
                    e2 = em.resize((max(1, int(em.width * s)), max(1, int(em.height * s))), Image.BICUBIC)
                    ex = int(min(W - e2.width - 20, right_edge - gap + 10))
                    layer.alpha_composite(e2, (max(0, ex), int(first_top - e2.height * 0.75)))
        if enter != 1.0:
            nw, nh = int(W * enter), int(H * enter)
            sc = layer.resize((nw, nh), Image.BICUBIC)
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            layer.alpha_composite(sc, ((W - nw) // 2, int(cy - cy * enter)))
        if out_a < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * out_a)))
        img.alpha_composite(layer)
