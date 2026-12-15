"""Flavors: give every reel its own look, so they don't all share one format.

A flavor picks the caption font and how captions animate in, the transition between
shots, the reveal effect, the color grade and extras such as a progress bar.
Pick one with FLAVOR = "name" in a reel config, and tweak with STYLE = {...}.
Log what each reel used in flavors-used.md and pick a different one next time.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FLAVORS = {
    # the first reels (Ivysaur, Cubone): chunky cream text, fades, sparkles
    "classic": dict(font="Nunito-ExtraBold", size=68, fill=(255, 244, 224), stroke=(92, 60, 36),
                    stroke_w=7, anim="fade", box=None, transition="cut", reveal="sparkles",
                    grade="cozy", progress=None),
    # soft and round like Captions AI: Fredoka, thin outline, gentle pop-in, quick flashes
    "marshmallow": dict(font="Fredoka-SemiBold", size=60, fill=(255, 247, 236), stroke=(110, 72, 52),
                        stroke_w=4, anim="pop", box=None, transition="flash", reveal="hearts",
                        grade="soft", progress=None),
    # sticker labels: dark text on white rounded pills, words pop in one by one, zoom punches
    "sticker": dict(font="Sniglet-ExtraBold", size=54, fill=(70, 50, 45), stroke=None, stroke_w=0,
                    anim="words", box=((255, 255, 255, 235), 26), transition="zoom",
                    reveal="confetti", grade="clean", progress=None),
    # notebook: handwritten typewriter captions, slide transitions, yarn progress bar
    "journal": dict(font="Gaegu-Bold", size=72, fill=(255, 255, 255), stroke=(60, 45, 40), stroke_w=4,
                    anim="type", box=None, transition="whip", reveal="petals", grade="film",
                    progress=(255, 182, 193)),
    # bubbly: puffy font that bounces in, soft dips between shots, floating bubbles
    "bubbly": dict(font="DynaPuff-Medium", size=58, fill=(255, 255, 255), stroke=(64, 92, 140),
                   stroke_w=5, anim="bounce", box=None, transition="dip", reveal="bubbles",
                   grade="soft", progress=None),
    # minimal: light airy text sliding up, crossfades, clean bright grade
    "airy": dict(font="Quicksand-Bold", size=56, fill=(255, 255, 255), stroke=(80, 70, 70), stroke_w=3,
                 anim="slide", box=None, transition="crossfade", reveal="sparkles", grade="clean",
                 progress=(255, 255, 255)),
}

# ffmpeg looks for video clips (after HDR tonemap and white balance)
GRADES = {
    "cozy": "curves=all='0/0.04 0.2/0.29 0.5/0.6 0.85/0.91 1/0.985',eq=contrast=1.03:saturation=1.12,unsharp=5:5:0.35",
    "soft": "curves=all='0/0.07 0.25/0.33 0.5/0.6 0.85/0.92 1/0.98',eq=contrast=0.96:saturation=1.02,"
            "colorbalance=rm=0.03:bm=0.02:rh=0.02,unsharp=5:5:0.25",
    "clean": "curves=all='0/0.02 0.25/0.28 0.5/0.56 0.85/0.9 1/1',eq=contrast=1.05:saturation=1.08,unsharp=5:5:0.4",
    "film": "curves=all='0/0.06 0.25/0.27 0.5/0.55 0.8/0.84 1/0.95',eq=contrast=1.04:saturation=0.95,"
            "colorbalance=rs=0.04:bs=-0.03:rh=0.03:bh=-0.04,noise=alls=6:allf=t,"
            "vignette=angle=PI/5,unsharp=5:5:0.3",
}

W, H = 1080, 1920


class Look:
    def __init__(self, flavor, here, overrides=None):
        self.s = dict(FLAVORS[flavor])
        self.s.update(overrides or {})
        for k in ("fill", "stroke"):   # colors saved as JSON come back as lists; drawing needs tuples
            if isinstance(self.s.get(k), list):
                self.s[k] = tuple(self.s[k])
        self.name = flavor
        self.fontpath = str(here / "fonts" / f"{self.s['font']}.ttf")
        self._fonts = {}
        self._cache = {}
        self.rng = random.Random(7)

    # ---------- captions ----------
    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(self.fontpath, size)
        return self._fonts[size]

    def _layer(self, text, pos, shown=None):
        """Rendered caption (RGBA, tight crop) and its top-left on the frame."""
        key = (text, pos, shown)
        if key in self._cache:
            return self._cache[key]
        s = self.s
        size = int(s["size"] * (0.68 if pos == "bottom2" else 1))
        font = self.font(size)
        sw = max(2, s["stroke_w"] * size // s["size"]) if s["stroke"] else 0
        full = text
        if shown is not None:  # typewriter / words: lay out the full text, draw only part of it
            text = shown
        pad = 40
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        bb = probe.multiline_textbbox((0, 0), full, font=font, align="center", stroke_width=sw, spacing=8)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        lw, lh = int(tw + 2 * pad), int(th + 2 * pad)
        layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        org = (pad - bb[0], pad - bb[1])
        if s["box"]:
            fill, rad = s["box"]
            # one pill per line, sized to the full line so it doesn't jump while typing
            lines_full, lines = full.split("\n"), text.split("\n")
            y = org[1] + bb[1]
            lh1 = th / len(lines_full)
            for i, line in enumerate(lines_full):
                if i >= len(lines) or not lines[i].strip():
                    y += lh1
                    continue
                lb = probe.textbbox((0, 0), line, font=font)
                lwid = lb[2] - lb[0]
                x0 = (lw - lwid) / 2 - 22
                d.rounded_rectangle((x0, y - 10, x0 + lwid + 44, y + lh1 + 2), radius=rad, fill=fill)
                y += lh1
        else:
            sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).multiline_text((org[0], org[1] + 5), text, font=font, fill=(30, 20, 15, 90),
                                              align="center", stroke_width=sw, stroke_fill=(30, 20, 15, 90),
                                              spacing=8)
            layer = Image.alpha_composite(layer, sh.filter(ImageFilter.GaussianBlur(6)))
            d = ImageDraw.Draw(layer)
        # draw partial text aligned as in the full layout: render the full text's lines left-anchored
        if shown is None:
            d.multiline_text(org, text, font=font, fill=s["fill"] + (255,), align="center",
                             stroke_width=sw, stroke_fill=(s["stroke"] or (0, 0, 0)) + (255,), spacing=8)
        else:
            lines_full, lines = full.split("\n"), text.split("\n")
            lh1 = th / len(lines_full)
            for i, line in enumerate(lines):
                fw = probe.textbbox((0, 0), lines_full[i], font=font, stroke_width=sw)[2]
                x = (lw - fw) / 2
                d.text((x, org[1] + bb[1] + i * lh1 - bb[1]), line, font=font, fill=s["fill"] + (255,),
                       stroke_width=sw, stroke_fill=(s["stroke"] or (0, 0, 0)) + (255,))
        ys = {"top": 0.115, "middle": 0.74, "bottom": 0.77, "bottom2": 0.835}
        if self.s.get("safe"):   # keep clear of Instagram/TikTok's caption and buttons
            ys.update(middle=0.68, bottom=0.66, bottom2=0.735)   # "middle" = speech, kept below the work
        y = int(H * ys[pos]) - pad
        out = (layer, ((W - lw) // 2, y))
        self._cache[key] = out
        return out

    def accent_lines(self, text, accent):
        """The caption with its big word moved onto a line of its own, last: [(line, is_big)]."""
        import re
        rows = text.split("\n")
        # a stacked title ("make / an order / with me"): the big words are a whole line in the middle,
        # so everything stays in its place and the small lines get small
        bare = lambda l: re.sub(r"[^\w' ]", "", l).strip().lower()
        for i, l in enumerate(rows[:-1]):
            if bare(l) and bare(l) == bare(accent):
                return [(x.strip() if j == i else x.strip().upper(), j == i) for j, x in enumerate(rows) if x.strip()]
        out, took = [], False
        for line in text.split("\n"):
            if not took:
                m = re.search(r"(?<![\w'])" + re.escape(accent) + r"(?![\w'])([!?.…]*)", line, re.I)
                if m:
                    took, accent = True, line[m.start():m.end()]        # "glows!" keeps its "!"
                    line = (line[:m.start()] + line[m.end():]).strip()
                    line = re.sub(r"\s{2,}", " ", line)
            if line:
                out.append((line, False))
        if not took:
            return None
        # the small words rewrapped (no lonely "little" left on a line of its own), then the big word
        words, rows = " ".join(l for l, _ in out).split(), []
        for w in words:
            if rows and len(rows[-1]) + 1 + len(w) <= 20:
                rows[-1] += " " + w
            else:
                rows.append(w)
        return [(r, False) for r in rows] + [(accent, True)]

    def _accent_layer(self, lines, pos, n_shown):
        """A caption whose big word sits on its own line: larger, colors swapped, same font (Captions-style)."""
        key = ("accent", tuple(lines), pos, n_shown)
        if key in self._cache:
            return self._cache[key]
        s = self.s
        size = s["size"]
        big = int(size * 1.8)
        stack = any(b for _, b in lines) and not lines[-1][1]     # big words in the middle: small lines around them
        if stack:
            big, size = int(size * 2.0), int(size * 0.78)
        fill, stroke = tuple(s["fill"]), tuple(s["stroke"]) if s["stroke"] else None
        # the big word: the outline color as its fill (white outline), or a warm yellow on boxed looks
        afill = stroke if stroke else (255, 216, 77)
        astroke = fill if stroke else (60, 40, 30)
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        rows = []
        for line, is_big in lines:
            fnt = self.font(big if is_big else size)
            sw = max(2, s["stroke_w"] * (big if is_big else size) // s["size"]) if (s["stroke"] or is_big) else 0
            bb = probe.textbbox((0, 0), line, font=fnt, stroke_width=sw)
            rows.append((line, is_big, fnt, sw, bb))
        pad, gap = 40, 16
        lw = int(max(r[4][2] - r[4][0] for r in rows) + 2 * pad + 44)
        heights = [r[4][3] - r[4][1] for r in rows]
        lh = int(sum(heights) + gap * (len(rows) - 1) + 2 * pad + 20)
        layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
        left = n_shown
        y = pad
        for (line, is_big, fnt, sw, bb), h in zip(rows, heights):
            part = line[:max(0, left)] if left is not None else line
            if left is not None:
                left -= len(line) + 1
            x = (lw - (bb[2] - bb[0])) / 2 - bb[0]
            if s["box"] and not is_big and part:
                bf, rad = s["box"]
                d.rounded_rectangle(((lw - (bb[2] - bb[0])) / 2 - 22, y - 10, (lw + (bb[2] - bb[0])) / 2 + 22, y + h + 12),
                                    radius=rad, fill=bf)
            if part:
                f_, st_ = (afill, astroke) if is_big else (fill, stroke or (0, 0, 0))
                if not s["box"] or is_big:
                    ds.text((x, y - bb[1] + 5), part, font=fnt, fill=(30, 20, 15, 90), stroke_width=sw, stroke_fill=(30, 20, 15, 90))
                d.text((x, y - bb[1]), part, font=fnt, fill=f_ + (255,), stroke_width=sw if (stroke or is_big) else 0,
                       stroke_fill=st_ + (255,))
            y += h + gap
        layer = Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)), layer)
        ys = {"top": 0.115, "middle": 0.74, "bottom": 0.77, "bottom2": 0.835}
        if s.get("safe"):
            ys.update(middle=0.68, bottom=0.66, bottom2=0.735)
        yy = int(H * ys[pos]) - pad
        if pos != "top":                      # grow upward from the bottom spots so it stays clear of the buttons
            yy -= lh - 2 * pad - int(s["size"] * 1.2)
        out = (layer, ((W - lw) // 2, yy))
        self._cache[key] = out
        return out

    def draw_caption(self, img, text, pos, t, a, b, total, accent=None):
        """Draw caption `text` shown from a to b, at time t, with this flavor's entrance.
        accent: one word of the caption drawn big on its own line (optional)."""
        lines = self.accent_lines(text, accent) if accent and pos != "bottom2" else None
        if lines:
            return self._draw_accent(img, lines, pos, t, a, b, total)
        anim = self.s["anim"] if pos != "bottom2" else "fade"
        k = t - a
        out_fade = 1 if b >= total else min(1, (b - t) / 0.1)
        scale, dy, alpha, shown = 1.0, 0, min(1, k / 0.15), None
        if anim == "pop":
            p = min(1, k / 0.22)
            scale = 0.7 + 0.3 * (1 - (1 - p) ** 3) + 0.06 * math.sin(math.pi * p)
            alpha = min(1, k / 0.1)
        elif anim == "bounce":
            p = min(1, k / 0.45)
            scale = 1 + 0.18 * math.exp(-6 * p) * math.cos(14 * p) - 0.18 * (1 - p) ** 6
            alpha = min(1, k / 0.08)
        elif anim == "slide":
            p = min(1, k / 0.3)
            dy = int(50 * (1 - p) ** 3)
            alpha = p
        elif anim == "type":
            n = len(text)
            c = min(n, int(k / min(0.04, max(0.015, (b - a) * 0.4 / n))) + 1)
            shown = text[:c] if c < n else None
            alpha = 1
        elif anim == "words":
            words = text.replace("\n", " \n ").split(" ")
            c = int(k / 0.12) + 1
            if c < len(words):
                shown = " ".join(words[:c]).replace(" \n ", "\n")
            alpha = 1
        alpha *= out_fade
        if alpha <= 0:
            return
        layer, (x, y) = self._layer(text, pos, shown)
        if scale != 1:
            nw, nh = max(1, int(layer.width * scale)), max(1, int(layer.height * scale))
            x, y = x + (layer.width - nw) // 2, y + (layer.height - nh) // 2
            layer = layer.resize((nw, nh), Image.BICUBIC)
        if alpha < 1:
            layer = layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(layer, (x, y + dy))

    def _draw_accent(self, img, lines, pos, t, a, b, total):
        anim, k = self.s["anim"], t - a
        out_fade = 1 if b >= total else min(1, (b - t) / 0.1)
        scale, dy, alpha, n_shown = 1.0, 0, min(1, k / 0.15), None
        n = sum(len(l) + 1 for l, _ in lines)
        if anim == "pop":
            p = min(1, k / 0.22)
            scale, alpha = 0.7 + 0.3 * (1 - (1 - p) ** 3) + 0.06 * math.sin(math.pi * p), min(1, k / 0.1)
        elif anim == "bounce":
            p = min(1, k / 0.45)
            scale = 1 + 0.18 * math.exp(-6 * p) * math.cos(14 * p) - 0.18 * (1 - p) ** 6
            alpha = min(1, k / 0.08)
        elif anim == "slide":
            p = min(1, k / 0.3)
            dy, alpha = int(50 * (1 - p) ** 3), p
        elif anim in ("type", "words"):
            step = min(0.04, max(0.015, (b - a) * 0.4 / n)) if anim == "type" else 0.12 / 5
            c = int(k / step) + 1
            n_shown = c if c < n else None
            alpha = 1
        alpha *= out_fade
        if alpha <= 0:
            return
        layer, (x, y) = self._accent_layer([tuple(l) for l in lines], pos, n_shown)
        if scale != 1:
            nw, nh = max(1, int(layer.width * scale)), max(1, int(layer.height * scale))
            x, y = x + (layer.width - nw) // 2, y + (layer.height - nh) // 2
            layer = layer.resize((nw, nh), Image.BICUBIC)
        if alpha < 1:
            layer = layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(layer, (x, y + dy))

    # ---------- transitions ----------
    def transition(self, prev, cur, k, d=0.22):
        """Frame k seconds into a new shot (prev = previous shot at the same moment)."""
        kind = self.s["transition"]
        if kind == "cut" or k >= d:
            return cur
        p = k / d
        if kind == "crossfade":
            return Image.blend(prev, cur, p)
        if kind == "flash":
            return Image.blend(cur, Image.new("RGB", cur.size, (255, 252, 245)), 0.55 * (1 - p) ** 2)
        if kind == "dip":
            mid = Image.new("RGB", cur.size, (255, 240, 235))
            return Image.blend(prev, mid, p * 2) if p < 0.5 else Image.blend(mid, cur, p * 2 - 1)
        if kind == "zoom":
            z = 1 + 0.14 * (1 - p) ** 2
            cw, ch = W / z, H / z
            return cur.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        if kind == "whip":
            e = 0.5 - 0.5 * math.cos(math.pi * p)
            off = int(W * e)
            canvas = Image.new("RGB", (W, H))
            canvas.paste(prev, (-off, 0))
            canvas.paste(cur, (W - off, 0))
            blur = int(60 * math.sin(math.pi * p))
            if blur > 2:
                arr = np.asarray(canvas, np.float32)
                acc = sum(np.roll(arr, s, axis=1) for s in range(-blur, blur + 1, max(1, blur // 6)))
                canvas = Image.fromarray((acc / len(range(-blur, blur + 1, max(1, blur // 6)))).astype(np.uint8))
            return canvas
        return cur

    # ---------- reveal effects ----------
    def _particles(self, kind):
        if ("p", kind) in self._cache:
            return self._cache[("p", kind)]
        r = random.Random(11)
        ps = []
        n = {"sparkles": 8, "hearts": 14, "confetti": 60, "bubbles": 18, "petals": 22}[kind]
        for i in range(n):
            ps.append(dict(x=r.uniform(0.08, 0.92), y=r.uniform(0.12, 0.6), d=r.uniform(0, 0.5),
                           s=r.uniform(0.7, 1.3), rot=r.uniform(0, 360), spin=r.uniform(-200, 200),
                           vx=r.uniform(-0.08, 0.08), vy=r.uniform(0.15, 0.35),
                           c=r.choice([(255, 182, 193), (255, 222, 140), (170, 220, 255), (190, 240, 190),
                                       (230, 200, 255), (255, 255, 255)])))
        self._cache[("p", kind)] = ps
        return ps

    def reveal(self, img, dt, spots):
        kind = self.s["reveal"]
        if dt < 0 or dt > 2.4 or kind == "none":
            return
        if dt < 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 250, 240, int(80 * (1 - dt / 0.3)))))
        d = ImageDraw.Draw(img)
        if kind == "sparkles":
            for i, (sx, sy) in enumerate(spots):
                local = dt - i * 0.09
                if 0 <= local <= 0.7:
                    k = math.sin(math.pi * local / 0.7)
                    st = star(int(18 + 22 * k * (0.8 + 0.4 * ((i * 37) % 5) / 5)), k)
                    img.alpha_composite(st, (int(sx * W - st.width / 2), int(sy * H - st.height / 2)))
            return
        for p in self._particles(kind):
            lt = dt - p["d"]
            if lt < 0 or lt > 1.9:
                continue
            a = min(1, lt / 0.15) * min(1, (1.9 - lt) / 0.4)
            if kind == "hearts":  # float up and sway
                x = p["x"] * W + 30 * math.sin(lt * 3 + p["rot"])
                y = (p["y"] + 0.25) * H - lt * 260 * p["s"]
                heart(img, x, y, 34 * p["s"], (255, 140, 170), a)
            elif kind == "bubbles":
                x = p["x"] * W + 20 * math.sin(lt * 2.5 + p["rot"])
                y = (p["y"] + 0.3) * H - lt * 300 * p["s"]
                r_ = 26 * p["s"]
                d.ellipse((x - r_, y - r_, x + r_, y + r_), outline=(255, 255, 255, int(220 * a)), width=4)
                d.ellipse((x - r_ * 0.45, y - r_ * 0.6, x - r_ * 0.1, y - r_ * 0.25), fill=(255, 255, 255, int(200 * a)))
            elif kind == "confetti":  # burst out then fall
                x = W / 2 + (p["x"] - 0.5) * W * min(1, lt * 3) * 1.2
                y = H * 0.38 + (p["y"] - 0.4) * H * min(1, lt * 3) + 500 * lt * lt * p["s"]
                ang = math.radians(p["rot"] + p["spin"] * lt)
                w_, h_ = 18 * p["s"], 9 * p["s"] * abs(math.cos(ang * 2))
                pts = [(x + c * math.cos(ang) - s_ * math.sin(ang), y + c * math.sin(ang) + s_ * math.cos(ang))
                       for c, s_ in ((-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_))]
                d.polygon(pts, fill=p["c"] + (int(255 * a),))
            elif kind == "petals":  # drift down from the top
                x = p["x"] * W + 60 * math.sin(lt * 2 + p["rot"])
                y = (p["y"] - 0.35) * H + lt * 420 * p["s"]
                ang = p["rot"] + p["spin"] * lt
                petal = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
                ImageDraw.Draw(petal).ellipse((14, 4, 46, 56), fill=(255, 190, 205, int(235 * a)))
                petal = petal.rotate(ang, resample=Image.BICUBIC)
                img.alpha_composite(petal, (int(x - 30), int(y - 30)))

    # ---------- extras ----------
    def extras(self, img, t, total):
        if self.s.get("progress"):
            c = self.s["progress"]
            d = ImageDraw.Draw(img)
            y = H - 46
            d.rounded_rectangle((60, y, W - 60, y + 10), radius=5, fill=(255, 255, 255, 70))
            x1 = 60 + (W - 120) * min(1, t / total)
            d.rounded_rectangle((60, y, max(70, x1), y + 10), radius=5, fill=c + (230,))
            d.ellipse((x1 - 12, y - 7, x1 + 12, y + 17), fill=c + (255,))  # little yarn ball


def star(size, alpha):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    pts = []
    for k in range(8):
        ang = k * math.pi / 4
        r = size * 1.6 if k % 2 == 0 else size * 0.28
        pts.append((c + r * math.cos(ang - math.pi / 2), c + r * math.sin(ang - math.pi / 2)))
    d.polygon(pts, fill=(255, 250, 235, 255))
    out = Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(size * 0.5)), im)
    out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


def heart(img, x, y, size, color, alpha):
    s = int(size * 2.4)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    pts = []
    for i in range(60):
        th = 2 * math.pi * i / 60
        hx = 16 * math.sin(th) ** 3
        hy = -(13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th))
        pts.append((s / 2 + hx * size / 17, s / 2 + hy * size / 17))
    ImageDraw.Draw(im).polygon(pts, fill=color + (255,))
    im = Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(3)), im)
    im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(x - s / 2), int(y - s / 2)))
