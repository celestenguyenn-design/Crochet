"""Blur the background behind the plush + hand, keeping their edges crisp.
usage: python3 tools/watermark/blur_background.py IN.jpg OUT.jpg [radius]
The background is blurred with the subject masked out (so skin/yarn colour doesn't
bleed into the grass as a halo), and the mask edge is only feathered ~1.5 px."""
import sys, numpy as np, cv2
from PIL import Image
from rembg import remove, new_session
src, out = sys.argv[1:3]
r = float(sys.argv[3]) if len(sys.argv) > 3 else 14
im = Image.open(src).convert("RGB")
m = np.array(remove(im, session=new_session("isnet-general-use"), only_mask=True)).astype(np.float32) / 255
hard = (m > 0.5).astype(np.float32)
a = np.array(im).astype(np.float32)
# normalized blur of the background only (subject pixels excluded)
bg = cv2.erode(1 - hard, np.ones((5, 5), np.uint8))
num = cv2.GaussianBlur(a * bg[..., None], (0, 0), r)
den = cv2.GaussianBlur(bg, (0, 0), r)[..., None]
b = num / np.maximum(den, 1e-3)
alpha = np.clip(cv2.GaussianBlur(hard, (0, 0), 1.5), 0, 1)[..., None]
Image.fromarray(np.clip(a * alpha + b * (1 - alpha), 0, 255).astype(np.uint8)).save(out, quality=95)
