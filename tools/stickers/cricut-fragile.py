import sys, cv2, numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
pg = np.array(Image.open(src).convert("RGB")).astype(int)
H = pg.shape[0]
nonwhite = (np.abs(pg - 255).sum(2) > 24).astype(np.uint8) * 255
nonwhite[int(H*0.95):] = 0  # drop footer text
nonwhite = cv2.morphologyEx(nonwhite, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
cs, _ = cv2.findContours(nonwhite, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cs = sorted([c for c in cs if cv2.contourArea(c) > 100000], key=lambda c: cv2.boundingRect(c)[1]*10+cv2.boundingRect(c)[0])
print("stickers found:", len(cs))
c = cs[0]; x, y, w, h = cv2.boundingRect(c)
m = np.zeros(pg.shape[:2], np.uint8); cv2.drawContours(m, [c], -1, 255, -1)
m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))  # trim off the grey cut line
m = cv2.GaussianBlur(m, (0, 0), 1.2)
rgba = np.dstack([pg.astype(np.uint8), m])[y:y+h, x:x+w]
st = Image.fromarray(rgba, "RGBA"); st = st.crop(st.getbbox())
print("sticker in:", st.width/300, st.height/300)
DPI = 300; SW, SH = int(6.75*DPI), int(9.25*DPI)
best = None
for cols in (3, 4):
    for rows in (4, 5, 6):
        gx, gy = 0.15*DPI, 0.15*DPI
        s = min((SW - gx*(cols-1))/cols/st.width, (SH - gy*(rows-1))/rows/st.height, 1.0)
        if s < 0.9: continue
        n = cols*rows
        if not best or n > best[0] or (n == best[0] and s > best[1]): best = (n, s, cols, rows)
n, s, cols, rows = best
im = st.resize((round(st.width*s), round(st.height*s)), Image.LANCZOS)
gx = (SW - cols*im.width)/(cols-1); gy = (SH - rows*im.height)/(rows-1)
sheet = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
for r in range(rows):
    for k in range(cols):
        sheet.alpha_composite(im, (round(k*(im.width+gx)), round(r*(im.height+gy))))
bb = sheet.getbbox(); print("count", n, "scale", round(s,3), "each in", im.width/DPI, im.height/DPI, "content in", (bb[2]-bb[0])/DPI, (bb[3]-bb[1])/DPI, "gaps in", gx/DPI, gy/DPI)
sheet.save(out, dpi=(DPI, DPI))
pv = Image.new("RGB", sheet.size, (236, 228, 240)); pv.paste(sheet, (0, 0), sheet)
pv.save(out.replace(".png", "-preview.png"))
