"""AI video tools that run on your computer, free:

- cut the piece out of a photo (an open "background removal" model, IS-Net, run with onnxruntime)
- bring a photo to life: the piece floats forward over its own background with gentle 3D (parallax) motion,
  saved as a real short video clip, so it previews, edits and exports like any other clip
- studio backgrounds: the piece on a soft color, pattern or blurred backdrop
- auto-reframe: crops photos to 9:16 around the piece, not just the middle

The one-time setup downloads the model (~180 MB) into tools/reel-studio/ai-cutout.
"""
import math
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "ai-cutout"
MODEL = "isnet-general-use.onnx"
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"
SIZE = 178_000_000
W, H, FPS = 1080, 1920, 30
_session = None

BACKDROPS = {   # id: (label, kind, colors)
    "blush": ("Blush pink", "grad", [(255, 233, 240), (255, 205, 222)]),
    "cream": ("Cozy cream", "grad", [(255, 250, 240), (243, 228, 207)]),
    "sky": ("Baby blue", "grad", [(232, 244, 255), (196, 222, 252)]),
    "mint": ("Mint", "grad", [(230, 250, 240), (192, 234, 212)]),
    "lilac": ("Lilac", "grad", [(244, 236, 255), (214, 198, 250)]),
    "sunset": ("Sunset", "grad", [(255, 226, 200), (255, 196, 214), (222, 200, 255)]),
    "checker": ("Pastel checks", "checker", [(255, 226, 236), (255, 246, 238)]),
    "dots": ("Polka dots", "dots", [(255, 214, 228), (255, 255, 255)]),
    "blur": ("Dreamy blur", "blur", []),
}


def status():
    return dict(ready=(DIR / MODEL).exists(), size_mb=round(SIZE / 1e6),
                backdrops=[dict(id=k, name=v[0], colors=["#%02x%02x%02x" % c for c in v[2]]) for k, v in BACKDROPS.items()])


def setup(progress=None):
    progress = progress or (lambda f, m: None)
    DIR.mkdir(exist_ok=True)
    dst = DIR / MODEL
    if not dst.exists():
        tmp = dst.with_suffix(".part")
        req = urllib.request.Request(URL, headers={"User-Agent": "reel-studio"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as out:
            got = 0
            total = int(r.headers.get("Content-Length") or SIZE)
            while chunk := r.read(1 << 20):
                out.write(chunk)
                got += len(chunk)
                progress(min(0.99, got / total), f"Downloading the AI cutout model… {got / 1e6:.0f} of {total / 1e6:.0f} MB")
        tmp.replace(dst)
    try:                       # the small, fast model for text behind you (5 MB)
        from . import depth
        depth.setup()
    except Exception:
        pass
    progress(1.0, "AI cutout is ready")
    return status()


def _sess():
    global _session
    if _session is None:
        if not (DIR / MODEL).exists():
            raise ValueError("Set up the AI cutout first (one-time download, about 180 MB).")
        import onnxruntime as ort
        _session = ort.InferenceSession(str(DIR / MODEL), providers=["CPUExecutionProvider"])
    return _session


def mask_of(img):
    """Soft mask (L, same size) of the main subject: 255 = the piece, 0 = background."""
    s = _sess()
    x = np.asarray(img.convert("RGB").resize((1024, 1024), Image.BILINEAR), np.float32)
    x = x / max(1.0, float(x.max())) - 0.5
    x = x.transpose(2, 0, 1)[None]
    out = s.run(None, {s.get_inputs()[0].name: x})[0][0, 0]
    out = (out - out.min()) / max(1e-6, float(out.max() - out.min()))
    out = np.clip((out - 0.25) / 0.5, 0, 1)            # crisper edge, no grey haze
    m = Image.fromarray((out * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)
    return m.filter(ImageFilter.GaussianBlur(1.2))


def _open(path):
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    return im.convert("RGB")


def _box(m, thresh=100):
    a = np.asarray(m) > thresh
    if not a.any():
        return None
    ys, xs = np.where(a)
    return xs.min(), ys.min(), xs.max(), ys.max(), float(xs.mean()), float(ys.mean())


def reframe(im, m=None):
    """Crop to 9:16 around the piece (AI reframe) and scale to 1080x1920. Returns (image, mask or None)."""
    target = W / H
    cx, cy = im.width / 2, im.height / 2
    if m is not None:
        b = _box(m)
        if b:
            cx, cy = b[4], b[5]
    if im.width / im.height > target:       # too wide: choose which columns to keep
        cw = im.height * target
        x0 = min(max(cx - cw / 2, 0), im.width - cw)
        box = (x0, 0, x0 + cw, im.height)
    else:
        ch = im.width / target
        y0 = min(max(cy - ch / 2, 0), im.height - ch)
        box = (0, y0, im.width, y0 + ch)
    out = im.resize((W, H), Image.LANCZOS, box=box)
    return out, (m.resize((W, H), Image.BILINEAR, box=box) if m is not None else None)


class NoSubject(ValueError):
    """The AI isn't sure which thing in the photo is the piece."""


def mask_ok(m):
    """Is this cutout trustworthy? A piece that runs into the photo's edge or a blurry, unsure mask
    usually means the AI grabbed the wrong thing (a pillow instead of the panda)."""
    a = np.asarray(m, dtype=np.float32) / 255
    on = a > 0.5
    n = on.sum()
    if n < 0.004 * a.size:
        return False
    ys, xs = np.nonzero(on)
    h, w = a.shape
    edge = 0.02
    if xs.min() < w * edge or ys.min() < h * edge or xs.max() > w * (1 - edge) or ys.max() > h * (1 - edge):
        return False
    unsure = ((a > 0.15) & (a < 0.85)).sum() / n
    return unsure < 0.3 and n < 0.6 * a.size


def subject_point(path):
    """Where the piece is in the reel's center-cropped 9:16 frame (x, y as 0-1), or None if unsure.
    Used to aim photo push-ins at the piece instead of the middle."""
    im = _open(path)
    small = im.copy()
    small.thumbnail((640, 640))
    m = mask_of(small)
    if not mask_ok(m):
        return None
    a = np.asarray(m, dtype=np.float32)
    ys, xs = np.nonzero(a > 127)
    cx, cy = xs.mean(), ys.mean()
    w, h = small.size
    sc = max(W / w, H / h)
    x = (cx * sc - (w * sc - W) / 2) / W
    y = (cy * sc - (h * sc - H) / 2) / H
    return (round(min(max(x, 0.05), 0.95), 3), round(min(max(y, 0.05), 0.95), 3))


def subject_focus(path):
    """Where the piece is in the 9:16 frame (x, y as 0-1), for push-ins that zoom onto it."""
    im = _open(path)
    small = im.copy()
    small.thumbnail((640, 640))
    fr, m = reframe(small, mask_of(small))
    b = _box(m)
    return (round(b[4] / fr.width, 3), round(b[5] / fr.height, 3)) if b else (0.5, 0.5)


def _fill_behind(img, m):
    """The background with the piece removed (filled in from its surroundings), so it can move on its own."""
    sw, sh = img.width // 4, img.height // 4
    small = np.asarray(img.resize((sw, sh), Image.BILINEAR), np.float32)
    hole = np.asarray(m.resize((sw, sh), Image.BILINEAR).filter(ImageFilter.MaxFilter(15)), np.float32) / 255
    known = (hole < 0.03).astype(np.float32)
    out = small.copy()
    for r in (4, 10, 24, 48):
        k = Image.fromarray((known * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
        num = [np.asarray(Image.fromarray((small[..., c] * known).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)
               for c in range(3)]
        den = np.asarray(k, np.float32)[..., None]
        est = np.stack(num, -1) / np.maximum(den, 1) * 255      # average of the known pixels nearby
        need = (known < 0.5)[..., None] & (den > 8)
        out = np.where(need, est, out)
        small = out                                              # filled pixels help fill the rest
        known = np.maximum(known, (den[..., 0] > 8).astype(np.float32))
    filled = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)
    filled = filled.filter(ImageFilter.GaussianBlur(3))
    soft = m.point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.MaxFilter(41)).filter(ImageFilter.GaussianBlur(10))
    return Image.composite(filled, img, soft)


def _shadow(m, blur=22, alpha=0.38):
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) * alpha
    sh = Image.new("RGBA", m.size, (40, 25, 30, 0))
    sh.putalpha(Image.fromarray(a.astype(np.uint8)))
    return sh


def _scaled(img, s, cx, cy, resample=Image.BICUBIC):
    """img scaled by s around (cx, cy), same canvas size."""
    if abs(s - 1) < 1e-4:
        return img
    w, h = img.size
    cw, ch = w / s, h / s
    cx = min(max(cx, cw / 2), w - cw / 2)        # stay inside the picture
    cy = min(max(cy, ch / 2), h - ch / 2)
    return img.resize((w, h), resample, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))


def bring_to_life(src, out_mp4, seconds=5.0, motion="float", progress=None):
    """A photo becomes a short video: the piece floats toward you while the background drifts back."""
    progress = progress or (lambda f, m: None)
    progress(0.05, "Finding the piece in the photo…")
    im = _open(src)
    work = im.copy()
    work.thumbnail((1600, 1600))
    card = Path(str(src) + ".card.png")
    if card.exists():          # a photo card on a studio background: the card itself floats
        bg = Image.open(str(src) + ".bg.jpg").convert("RGB")
        fg = Image.open(card).convert("RGBA")
        m = fg.getchannel("A")
        b = _box(m)
        cx, cy = (b[4], b[5]) if b else (W / 2, H / 2)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.alpha_composite(_shadow(m, 30, 0.32), (6, 20))
        b = None
    else:
        m0 = mask_of(work)
        if not mask_ok(m0):
            raise NoSubject("Couldn't tell which part of this photo is the piece.")
        img, m = reframe(work, m0)
        b = _box(m)
        cx, cy = (b[4], b[5]) if b else (W / 2, H / 2)
        progress(0.2, "Filling in behind it…")
        bg = _fill_behind(img, m)
        fg = img.convert("RGBA")
        fg.putalpha(m)
        sh = Image.new("RGBA", (W, H), (50, 30, 35, 0))         # soft contact shadow under the piece only
    if b:
        cs = Image.new("L", (W, H), 0)
        bw = b[2] - b[0]
        ImageDraw.Draw(cs).ellipse((b[0] + bw * 0.1, b[3] - 18, b[2] - bw * 0.1, b[3] + 34), fill=90)
        sh.putalpha(cs.filter(ImageFilter.GaussianBlur(20)))
    n = max(2, int(round(seconds * FPS)))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19",
                           "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)],
                          stdin=subprocess.PIPE)
    try:
        for f in range(n):
            u = f / (n - 1)
            e = 0.5 - 0.5 * math.cos(math.pi * u)
            if motion == "orbit":                       # a slow sideways turn
                bs, fs, dx, dy = 1.06 + 0.02 * e, 1.03 + 0.03 * e, -26 + 52 * e, -6 * math.sin(math.pi * u)
            elif motion == "rise":                      # lifts up toward the camera
                bs, fs, dx, dy = 1.03 + 0.03 * e, 1.0 + 0.1 * e, 0, -34 * e
            else:                                       # float: gentle push with depth
                bs, fs, dx, dy = 1.04 + 0.03 * e, 1.0 + 0.075 * e, 10 * math.sin(math.pi * u), -16 * e
            frame = _scaled(bg, bs, cx - dx * 0.4, cy).convert("RGBA")
            s_layer = _scaled(sh, fs, cx, cy)
            frame.alpha_composite(s_layer, (int(dx * 0.6), int(6 + 8 * e)))
            frame.alpha_composite(_scaled(fg, fs, cx, cy), (int(dx), int(dy)))
            ff.stdin.write(frame.convert("RGB").tobytes())
            if f % 15 == 0:
                progress(0.25 + 0.75 * f / n, f"Bringing it to life… {int(100 * f / n)}%")
    finally:
        ff.stdin.close()
        ff.wait()
    progress(1.0, "Done")
    return Path(out_mp4)


def backdrop_image(kind, src_img=None):
    label, style, cols = BACKDROPS.get(kind, BACKDROPS["blush"])
    if style == "blur" and src_img is not None:
        bg = src_img.resize((W // 6, H // 6)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
        return Image.blend(bg, Image.new("RGB", (W, H), (255, 245, 248)), 0.25)
    y = np.linspace(0, 1, H)[:, None]
    if style == "grad" or not cols:
        stops = cols or [(255, 233, 240), (255, 205, 222)]
        seg = (len(stops) - 1)
        yy = y[:, 0]
        idx = np.minimum((yy * seg).astype(int), seg - 1)
        t = (yy * seg - idx)[:, None]
        a = np.array(stops, np.float32)
        rgb = a[idx] * (1 - t) + a[idx + 1] * t                 # (H, 3)
        img = Image.fromarray(np.repeat(rgb[:, None, :], W, axis=1).astype(np.uint8))
    elif style == "checker":
        img = Image.new("RGB", (W, H), cols[1])
        d = ImageDraw.Draw(img)
        sq = 120
        for r in range(H // sq + 1):
            for c in range(W // sq + 1):
                if (r + c) % 2 == 0:
                    d.rectangle((c * sq, r * sq, c * sq + sq, r * sq + sq), fill=cols[0])
        img = img.filter(ImageFilter.GaussianBlur(1.5))
    else:   # dots
        img = Image.new("RGB", (W, H), cols[0])
        d = ImageDraw.Draw(img)
        for r in range(H // 110 + 1):
            for c in range(W // 110 + 2):
                x = c * 110 + (55 if r % 2 else 0)
                d.ellipse((x - 16, r * 110 - 16 + 55, x + 16, r * 110 + 16 + 55), fill=cols[1])
    # a soft light spot behind the piece
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W * 0.1, H * 0.28, W * 0.9, H * 0.72), fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    return Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), img, glow)


def studio_photo(src, out_jpg, kind="blush"):
    """The piece, cut out and placed on a studio backdrop (with a soft shadow)."""
    im = _open(src)
    work = im.copy()
    work.thumbnail((1800, 1800))
    m = mask_of(work)
    b = _box(m, 60)
    if not b or not mask_ok(m):
        return photo_card(work, out_jpg, kind)
    x0, y0, x1, y1 = b[:4]
    pad = 12
    crop = (max(0, x0 - pad), max(0, y0 - pad), min(work.width, x1 + pad), min(work.height, y1 + pad))
    piece = work.crop(crop).convert("RGBA")
    pm = m.crop(crop)
    piece.putalpha(pm)
    s = min(W * 0.78 / piece.width, H * 0.5 / piece.height)
    piece = piece.resize((max(1, int(piece.width * s)), max(1, int(piece.height * s))), Image.LANCZOS)
    pm = piece.getchannel("A")
    bg = backdrop_image(kind, reframe(work)[0]).convert("RGBA")
    px, py = (W - piece.width) // 2, int(H * 0.52 - piece.height / 2)
    # contact shadow (an ellipse under it) + a soft drop shadow
    cs = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cs).ellipse((px + piece.width * 0.12, py + piece.height - 26, px + piece.width * 0.88, py + piece.height + 30), fill=110)
    cs = cs.filter(ImageFilter.GaussianBlur(18))
    shade = Image.new("RGBA", (W, H), (60, 35, 45, 0))
    shade.putalpha(cs)
    bg.alpha_composite(shade)
    ds = _shadow(pm, 26, 0.3)
    bg.alpha_composite(ds, (px + 8, py + 22))
    bg.alpha_composite(piece, (px, py))
    bg.convert("RGB").save(out_jpg, quality=93)
    return Path(out_jpg)


def photo_card(work, out_jpg, kind="blush"):
    """When the AI can't safely cut the piece out: the whole photo as a rounded card on the backdrop."""
    fr = reframe(work)[0].convert("RGB")
    cw = int(W * 0.8)
    ch = int(cw * 16 / 11.5)
    card = ImageOps.fit(fr, (cw, ch), Image.LANCZOS, centering=(0.5, 0.45)).convert("RGBA")
    r = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(r).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=46, fill=255)
    card.putalpha(r)
    bg = backdrop_image(kind, fr).convert("RGBA")
    plain = bg.copy()
    px, py = (W - cw) // 2, int(H * 0.5 - ch / 2)
    pad = 80
    rp = Image.new("L", (cw + 2 * pad, ch + 2 * pad), 0)
    rp.paste(r, (pad, pad))
    bg.alpha_composite(_shadow(rp, 30, 0.32), (px - pad + 6, py - pad + 26))
    rim = Image.new("RGBA", (cw + 24, ch + 24), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle((0, 0, cw + 23, ch + 23), radius=56, fill=(255, 255, 255, 255))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))     # kept so "bring to life" can float the card
    layer.alpha_composite(rim, (px - 12, py - 12))
    layer.alpha_composite(card, (px, py))
    bg.alpha_composite(layer)
    bg.convert("RGB").save(out_jpg, quality=93)
    layer.save(str(out_jpg) + ".card.png")
    plain.convert("RGB").save(str(out_jpg) + ".bg.jpg", quality=92)
    return Path(out_jpg)
