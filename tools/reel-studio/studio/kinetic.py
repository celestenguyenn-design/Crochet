"""Moving captions and hand-drawn doodles, in her own look (white handwriting, pink outline).

  captions with `fx`: {move, star}   words land one at a time; the star word is bigger, in color, with a drawn underline
  shots with `hit`:   {at, sound, doodle, x, y, snap}   one moment (seconds into the shot) that gets a sound, a little
                      drawing next to the piece, and/or a quick zoom in

Words come from the caption's own text every time, so changing the text in the editor just works.
The browser preview draws the same thing in web/kinetic.js: change both together.
"""
import math
import re

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
MOVES = ("pop", "drop", "wave", "wiggle")
DOODLES = ("none", "circle", "arrow", "burst", "sparkles", "hearts")
STAR = (255, 216, 77)
WHITE, PINK = (255, 255, 255), (208, 88, 126)
DOODLE_S, R = 1.5, 185            # how long a doodle stays, and its size
SNAP = 0.16


def norm(w):
    return re.sub(r"[^\w]", "", str(w)).lower()


def snap_at(shot, k):
    """The extra zoom from a quick zoom-in, k seconds into the shot."""
    h = shot.get("hit") or {}
    if not h.get("snap") or k < h["at"]:
        return 1.0
    return 1 + SNAP * (1 - (1 - min(1.0, (k - h["at"]) / 0.18)) ** 3)


def step_of(n, a, b):
    return min(0.16, max(0.05, (b - a) * 0.35 / max(1, n)))


def word_state(move, i, star, k):
    """(scale, dy, rotation, alpha) of word i, k seconds after it starts to land. None = not there yet."""
    if k < 0:
        return None
    p = min(1.0, k / 0.26)
    s, dy, rot = 1.0, 0.0, (-1) ** i * (1.4 + (i * 37 % 10) / 7)
    if move == "drop":
        dy = -90 * math.exp(-6 * p) * math.cos(9 * p) * (1 - p)
    else:
        s = 0.3 + 0.7 * (1 - (1 - p) ** 3) + 0.22 * math.sin(math.pi * p) * (1.3 if star else 1)
    if move == "wave":
        dy += 7 * math.sin(2 * math.pi * k * 0.9 - i * 0.8) * p
    if move == "wiggle" and star:
        rot += 5 * math.sin(2 * math.pi * k * 2.2) * math.exp(-0.9 * k)
    return s, dy, rot, min(1.0, k / 0.07)


class Words:
    def __init__(self, look):
        s = look.s
        self.path, self.size = look.fontpath, int(s["size"] * 1.24)
        self.fill, self.stroke = tuple(s["fill"]), tuple(s["stroke"] or PINK)
        self.sw, self.safe = max(2, int(s["stroke_w"] or 7)), s.get("safe")
        self._img, self._lay = {}, {}

    def word(self, w, star):
        if (w, star) not in self._img:
            size = int(self.size * (1.36 if star else 1))
            f, sw = ImageFont.truetype(self.path, size), self.sw + (2 if star else 0)
            wide = int(f.getlength(w))
            pad = 30
            im = Image.new("RGBA", (wide + 2 * pad, int(size * 1.3) + 2 * pad), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.text((pad, pad + 5), w, font=f, fill=(30, 20, 15, 70), stroke_width=sw, stroke_fill=(30, 20, 15, 70))
            d.text((pad, pad), w, font=f, fill=(STAR if star else self.fill) + (255,), stroke_width=sw, stroke_fill=self.stroke + (255,))
            self._img[(w, star)] = (im, wide, size, pad)
        return self._img[(w, star)]

    def layout(self, text, star, pos):
        key = (text, star, pos)
        if key in self._lay:
            return self._lay[key]
        gap, rows, used = int(self.size * 0.3), [], False
        for line in text.split("\n"):
            row = []
            for w in line.split():
                hot = not used and bool(star) and norm(w) == norm(star)
                used = used or hot
                row.append((w, hot))
            # a line that got too wide because of the big word wraps
            cur, cw = [], 0
            for w, hot in row:
                ww = self.word(w, hot)[1]
                if cur and cw + gap + ww > W * 0.88:
                    rows.append(cur)
                    cur, cw = [], 0
                cur.append((w, hot))
                cw += ww + (gap if cw else 0)
            if cur:
                rows.append(cur)
        ys = dict(top=0.115, middle=0.68, bottom=0.66) if self.safe else dict(top=0.115, middle=0.74, bottom=0.77)
        y, out = H * ys.get(pos, 0.115), []
        for row in rows:
            size = max(self.word(w, h)[2] for w, h in row)
            x = (W - sum(self.word(w, h)[1] for w, h in row) - gap * (len(row) - 1)) / 2
            for w, hot in row:
                _, ww, ws, _ = self.word(w, hot)
                out.append((w, hot, x + ww / 2, y + (size - ws) * 0.8 + ws * 0.65))
                x += ww + gap
            y += size * 1.12
        self._lay[key] = out
        return out

    def draw(self, img, c, t, total):
        fx = c["fx"]
        items = self.layout(c["text"].strip(), fx.get("star") or "", c.get("pos") or "top")
        st, k0 = step_of(len(items), c["start"], c["end"]), t - c["start"]
        out = 1.0 if c["end"] >= total else max(0.0, min(1.0, (c["end"] - t) / 0.1))
        for i, (w, hot, cx, cy) in enumerate(items):
            state = word_state(fx.get("move"), i, hot, k0 - i * st)
            if not state:
                continue
            s, dy, rot, al = state
            im, ww, size, _ = self.word(w, hot)
            if hot:                                   # the underline draws itself under the big word
                p = min(1.0, max(0.0, (k0 - i * st - 0.22) / 0.3))
                if p > 0:
                    pts = [(cx - ww / 2 + ww * u / 14 * p, cy + size * 0.5 + 6 * math.sin(u * p * 1.5)) for u in range(15)]
                    _strokes(img, [pts], WHITE, self.stroke, 8, al * out)
            im = im.rotate(-rot, resample=Image.BICUBIC, expand=True)
            if abs(s - 1) > 0.004:
                im = im.resize((max(2, int(im.width * s)), max(2, int(im.height * s))), Image.BICUBIC)
            _paste(img, im, cx - im.width / 2, cy + dy - im.height / 2, al * out)


def _paste(img, im, x, y, alpha=1.0):
    if alpha <= 0.01:
        return
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(x), int(y)
    l, t, r, b = max(0, -x), max(0, -y), min(im.width, img.width - x), min(im.height, img.height - y)
    if r > l and b > t:
        img.alpha_composite(im.crop((l, t, r, b)), (x + l, y + t))


def _strokes(img, lines, color, edge, width, alpha=1.0, fill=False):
    """Smooth round-ended pen lines with an outline (drawn at double size, then shrunk)."""
    pts = [p for ln in lines for p in ln]
    if not pts:
        return
    m = width * 3
    x0, y0 = int(min(p[0] for p in pts) - m), int(min(p[1] for p in pts) - m)
    w, h = int(max(p[0] for p in pts) + m) - x0, int(max(p[1] for p in pts) + m) - y0
    im = Image.new("RGBA", (w * 2, h * 2), edge + (0,))
    d = ImageDraw.Draw(im)
    for col, wd in ((edge, width * 2), (color, width)):
        for ln in lines:
            q = [((x - x0) * 2, (y - y0) * 2) for x, y in ln]
            if fill and len(q) > 2:
                d.polygon(q, fill=col + (255,))
            if len(q) > 1:
                d.line(q, fill=col + (255,), width=int(wd * 2), joint="curve")
            for x, y in ((q[0], q[-1]) if not fill else q):
                d.ellipse((x - wd, y - wd, x + wd, y + wd), fill=col + (255,))
    _paste(img, im.resize((w, h), Image.LANCZOS), x0, y0, alpha)


def _star(cx, cy, r):
    return [(cx + math.cos(a * math.pi / 4) * (r if a % 2 == 0 else r * 0.34),
             cy + math.sin(a * math.pi / 4) * (r if a % 2 == 0 else r * 0.34)) for a in range(9)]


def _heart(cx, cy, r):
    out = []
    for i in range(25):
        a = 2 * math.pi * i / 24
        out.append((cx + r * math.sin(a) ** 3, cy - r * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16))
    return out


def shape(kind, k, flip):
    """The doodle's lines (in units of its size, around 0,0), k seconds after it starts."""
    p, f = min(1.0, k / 0.38), -1 if flip else 1
    if kind == "circle":
        n = int(48 * p) + 2
        return [[((1.15 + 0.05 * math.sin(3 * a)) * math.cos(a), (1.0 + 0.05 * math.cos(2 * a) + 0.012 * i / 5) * math.sin(a))
                 for i in range(n) for a in [-2.2 + 2 * math.pi * 1.1 * i / 48]]], False
    if kind == "arrow":
        c = []
        for i in range(int(20 * min(1, p * 1.4)) + 2):
            u = min(1.0, i / 20)
            c.append((f * ((1 - u) ** 2 * 2.0 + 2 * u * (1 - u) * 1.9 + u * u * 0.8), (1 - u) ** 2 * -1.5 + 2 * u * (1 - u) * -0.5 + u * u * -0.35))
        out = [c]
        if p > 0.7:
            out.append([(f * 1.18, -0.72), (f * 0.8, -0.35), (f * 1.28, -0.12)])
        return out, False
    if kind == "burst":
        return [[(math.cos(a) * 1.05, math.sin(a) * 1.05), (math.cos(a) * r, math.sin(a) * r)]
                for i in range(10) for a in [2 * math.pi * i / 10 + 0.2] for r in [1.05 + (0.42 if i % 2 else 0.6) * p]], False
    if kind == "sparkles":
        out = []
        for i, (x, y, r) in enumerate(((1.1, -0.8, 0.36), (-1.15, -0.55, 0.26), (0.95, 0.75, 0.22), (-0.8, 0.95, 0.3))):
            q = k - i * 0.1
            if q > 0:
                out.append(_star(x, y, r * (min(1, q / 0.18) + 0.18 * math.sin(q * 7))))
        return out, True
    if kind == "hearts":
        out = []
        for i, (x, y, r) in enumerate(((0.75, -0.6, 0.26), (-0.85, -0.4, 0.2), (0.1, -1.05, 0.22))):
            q = k - i * 0.13
            if q > 0:
                out.append(_heart(x + 0.07 * math.sin(q * 5 + i), y - q * 0.35, r * min(1, q / 0.18)))
        return out, True
    return [], False


def spot(shot, z, x, y):
    """Where a point of the clip is on screen, with the shot zoomed z times."""
    fx, fy = shot.get("focus") or (0.5, 0.5)
    half = 0.5 / z
    return ((x - min(max(fx, half), 1 - half)) * z + 0.5) * W, ((y - min(max(fy, half), 1 - half)) * z + 0.5) * H


def doodle(img, shot, k, z):
    h = shot.get("hit") or {}
    kind = h.get("doodle") or "none"
    q = k - float(h.get("at", 0))
    if kind == "none" or not 0 <= q < DOODLE_S:
        return
    cx, cy = spot(shot, z, h["x"], h["y"])
    lines, fill = shape(kind, q, cx > W * 0.5)
    b = int(q * 8)                                     # hand-drawn lines wobble a little
    lines = [[(cx + x * R + 2.5 * math.sin(i * 2.1 + b * 1.7), cy + y * R + 2.5 * math.cos(i * 1.3 + b * 2.3)) for i, (x, y) in enumerate(ln)]
             for ln in lines]
    col = STAR if kind == "sparkles" else (255, 160, 190) if kind == "hearts" else WHITE
    _strokes(img, lines, WHITE if kind == "hearts" and not fill else col, PINK if kind != "hearts" else WHITE,
             5 if fill else 11, min(1.0, (DOODLE_S - q) / 0.2), fill)


SOUND_FOR = {"circle": "scribble", "arrow": "scribble", "burst": "pop", "sparkles": "sparkle", "hearts": "pop"}
VOLUME = {"snip": 0.75, "sparkle": 0.35, "scribble": 0.5, "whoosh": 0.45, "pop": 0.45, "boing": 0.4, "ding": 0.4, "rise": 0.35,
          "boom": 0.5, "shutter": 0.5}


def sounds(project, tl):
    """[(time, sound, volume)] for the planned moments, swipes and star words."""
    out = []
    for a, b, s in tl or []:
        h = s.get("hit") or {}
        if h:
            key = h.get("sound") if h.get("sound") not in (None, "none") else SOUND_FOR.get(h.get("doodle"))
            if not key and h.get("snap"):
                key = "pop"
            if key and float(h["at"]) < b - a:
                out.append((a + float(h["at"]), key, VOLUME.get(key, 0.45)))
        if s.get("enter") in ("whip", "zoom") and a > 0:
            out.append((max(0, a - 0.08), "whoosh", VOLUME["whoosh"]))
    for c in project.get("captions") or []:
        fx = c.get("fx")
        ws = (c.get("text") or "").split()
        if fx and fx.get("star"):
            i = next((i for i, w in enumerate(ws) if norm(w) == norm(fx["star"])), None)
            if i is not None:
                t = c["start"] + i * step_of(len(ws), c["start"], c["end"])
                if all(abs(t - x[0]) > 0.35 for x in out):
                    out.append((t, "pop", 0.28))
    return sorted(out)
