import sys, numpy as np, cv2
from PIL import Image, ImageFilter
from rembg import remove, new_session
src, out, prev = sys.argv[1:4]
im = Image.open(src).convert("RGB")
m = np.array(remove(im, session=new_session("isnet-general-use"), only_mask=True)).astype(np.float32)/255
# keep subject (plush + hand + arm) sharp; soft edge
m = cv2.GaussianBlur(m, (0,0), 3)
m = np.clip(m*1.3, 0, 1)[..., None]
a = np.array(im).astype(np.float32)
b = np.array(im.filter(ImageFilter.GaussianBlur(14))).astype(np.float32)
o = a*m + b*(1-m)
Image.fromarray(o.astype(np.uint8)).save(out, quality=95)
Image.fromarray((m[...,0]*255).astype(np.uint8)).resize((330,440)).save(prev)
