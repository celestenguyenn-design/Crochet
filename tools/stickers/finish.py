#!/usr/bin/env python3
"""Adds a white die-cut border to each raw sticker and lays them out for Cricut Print Then Cut."""
import os, cv2, numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "print", "stickers"); RAW = os.path.join(D, "raw"); IND = os.path.join(D, "individual")
os.makedirs(IND, exist_ok=True)
DPI = 300; BORDER = int(.07 * DPI); PAD = BORDER + 6
names = open(os.path.join(D, "order.txt")).read().split()

def diecut(path):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.split()[3].point(lambda a: 255 if a > 8 else 0).getbbox())
    w, h = im.size
    canvas = Image.new("RGBA", (w + 2 * PAD, h + 2 * PAD), (0, 0, 0, 0)); canvas.paste(im, (PAD, PAD))
    a = (np.array(canvas)[:, :, 3] > 40).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * BORDER + 1, 2 * BORDER + 1))
    m = cv2.dilate(a, k)
    m = cv2.GaussianBlur(m, (0, 0), BORDER / 3); m = (m > 128).astype(np.uint8) * 255
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)  # one outline, no holes
    m = np.zeros_like(m); cv2.drawContours(m, cs, -1, 255, -1)
    white = Image.new("RGBA", canvas.size, (255, 255, 255, 0)); white.putalpha(Image.fromarray(m))
    out = Image.alpha_composite(white, canvas)
    out.putalpha(Image.fromarray(m))  # crisp outer edge
    return out, cs

stickers = {}
for n in names:
    s, cs = diecut(os.path.join(RAW, n + ".png"))
    s.save(os.path.join(IND, n + ".png"), dpi=(DPI, DPI)); stickers[n] = (s, cs)

# Print Then Cut sheet: max 6.75 x 9.25 in on Letter for Cricut Joy Xtra
SW, SH, GAP = int(6.75 * DPI), int(9.25 * DPI), int(.2 * DPI)
sheet = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); place = []
rows = [names[i:i + 3] for i in range(0, len(names), 3)]
rh = [max(stickers[n][0].height for n in r) for r in rows]
y = (SH - sum(rh) - GAP * (len(rows) - 1)) // 2
assert y >= 0, f"sheet too tall by {-y*2/DPI:.2f} in"
for r, h in zip(rows, rh):
    ws = [stickers[n][0].width for n in r]; gap = (SW - sum(ws)) // (len(r) + 1); x = gap
    assert gap >= GAP // 2, "row too wide: " + str(r)
    for n, w in zip(r, ws):
        im = stickers[n][0]; yy = y + (h - im.height) // 2
        sheet.alpha_composite(im, (x, yy)); place.append((n, x, yy)); x += w + gap
    y += h + GAP
sheet.save(os.path.join(D, "cricut-sticker-sheet-6.75x9.25in.png"), dpi=(DPI, DPI))

# preview with grey cut lines
pv = Image.new("RGBA", (SW, SH), (238, 232, 238, 255)); pv.alpha_composite(sheet)
arr = np.array(pv)
for n, x, yy in place:
    cs = [c + np.array([x, yy]) for c in stickers[n][1]]
    cv2.drawContours(arr, cs, -1, (150, 150, 160, 255), 3)
Image.fromarray(arr).convert("RGB").resize((SW // 3, SH // 3), Image.LANCZOS).save(os.path.join(D, "preview.png"))
print("sheet ok;", ", ".join(f"{n} {stickers[n][0].width/DPI:.2f}x{stickers[n][0].height/DPI:.2f}in" for n in names))
