import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import samples as SM
D = SM.D
from PIL import Image
D.CUT = (255, 255, 255, 255)          # no grey line: Cricut cuts the outer edge
st = SM.option1(); st = st.crop(st.getbbox())
DPI = 300; SW, SH = int(6.75 * DPI), int(9.25 * DPI); G = 0.15 * DPI
best = None
for cols in (3, 4):
    for rows in (4, 5, 6):
        s = min((SW - G * (cols - 1)) / cols / st.width, (SH - G * (rows - 1)) / rows / st.height)
        w_in = st.width * s / DPI
        if w_in < 1.5: continue
        if not best or cols * rows > best[0] or (cols * rows == best[0] and s > best[1]): best = (cols * rows, s, cols, rows)
n, s, cols, rows = best
im = st.resize((round(st.width * s), round(st.height * s)), Image.LANCZOS)
gx = (SW - cols * im.width) / (cols - 1); gy = (SH - rows * im.height) / (rows - 1)
sheet = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
for r in range(rows):
    for k in range(cols):
        sheet.alpha_composite(im, (round(k * (im.width + gx)), round(r * (im.height + gy))))
out = SM.S / "cricut-fragile-big-6.75x9.25in.png"
sheet.save(out, dpi=(DPI, DPI))
pv = Image.new("RGB", sheet.size, (236, 228, 240)); pv.paste(sheet, (0, 0), sheet); pv.save(str(out).replace(".png", "-preview.png"))
im.save(SM.S / "fragile-big-single.png", dpi=(DPI, DPI))
print(n, cols, rows, "each in", round(im.width / DPI, 2), round(im.height / DPI, 2), "gaps", round(gx / DPI, 2), round(gy / DPI, 2), "bbox", sheet.getbbox())
