"""Make 1000x1500 Pinterest pins: full-bleed photos, no frame (2026-12-16: she said the framed style got fewer clicks).
Usage: python3 tools/pins/make_pins.py   (writes assets/pins/<slug>.jpg for every PIN below)
"""
import io, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "tools/pins/Fredoka-SemiBold.ttf"
MASCOT = ROOT / "assets/art/mascot.webp"
BG, INK, PINK, MUTED = (253, 236, 243), (84, 52, 70), (226, 98, 150), (150, 120, 150)
SUPA = "https://vujfyzsbuagarlhtyebs.supabase.co/storage/v1/object/public/images/"

# slug, photo (repo path or URL), title lines, subtitle, crop focus y (0 top .. 1 bottom)
PINS = [
    ("package-panda-keychain", "assets/products/clay/package-panda-2.jpg", ["Package Panda", "Clay Keychain"], "Handmade polymer clay", 0.5),
    ("leafy-fox-keychain", "assets/products/crochet/leafy-fox-keychain-photo.jpg", ["Leafy Fox", "Keychain"], "Handmade crochet", 0.5),
    ("duck-penguin-clay", SUPA + "products/clay/duck-penguin-2-duck.jpg", ["Confused Duck", "Clay Keychain"], "Handmade polymer clay", 0.5),
    ("leafy-monsta", SUPA + "products/clay/leafy-monsta-1.jpg", ["Green Leafy", "Monsta"], "Handmade crochet", 0.5),
    ("rose-bouquet", "assets/photos/flower-bouquet-lavender-roses-garden.jpg", ["Crochet Rose", "Bouquet"], "Flowers that never wilt", 0.5),
    ("daisy-bouquet", "assets/photos/flower-bouquet-pink-daisies-garden.jpg", ["Crochet Daisy", "Bouquet"], "Flowers that never wilt", 0.5),
]


def load(src):
    if src.startswith("http"):
        data = urllib.request.urlopen(src, timeout=60).read()
        return ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    return ImageOps.exif_transpose(Image.open(ROOT / src)).convert("RGB")


def rounded(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    return m


def dashed_round_rect(d, box, r, color, w=4, dash=14, gap=10):
    x0, y0, x1, y1 = box
    tmp = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1), 0)
    ImageDraw.Draw(tmp).rounded_rectangle([0, 0, tmp.width - 1, tmp.height - 1], r, outline=255, width=w)
    px = tmp.load()
    # keep dashes along the perimeter by masking with a stripe pattern on x+y
    for yy in range(tmp.height):
        for xx in range(tmp.width):
            if px[xx, yy] and ((xx + yy) % (dash + gap)) >= dash:
                px[xx, yy] = 0
    d._image.paste(Image.new("RGB", tmp.size, color), (x0, y0), tmp)


def make(slug, src, lines, sub, fy):
    """Full-bleed photo pin, no frame or label (she found the framed pins got fewer clicks).
    Covers that are mostly text (pattern covers) are shown whole over a blurred copy of themselves."""
    W, H = 1000, 1500
    im = load(src)
    if abs(im.width / im.height - W / H) < 0.25 or "pattern" not in slug:
        pin = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, fy))
    else:
        from PIL import ImageFilter, ImageEnhance
        pin = ImageOps.fit(im, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
        pin = ImageEnhance.Brightness(pin).enhance(0.9)
        fg = ImageOps.contain(im, (W, H), Image.LANCZOS)
        pin.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    out = ROOT / "assets/pins" / f"{slug}.jpg"
    pin.save(out, quality=90)
    print("wrote", out)


if __name__ == "__main__":
    for p in PINS:
        make(*p)
