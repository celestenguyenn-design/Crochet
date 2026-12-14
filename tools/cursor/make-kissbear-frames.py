# Turns the SpriteCook kiss-bear animation into real-cursor frames (like the panda's pf0-7).
# Plays forward then back (0..7..1 = 14 frames) so the loop is smooth.
from PIL import Image, ImageSequence
SRC = "assets/art/originals/kissbear-anim.webp"; OUT = "assets/art/cursor/kissbear/"
import os; os.makedirs(OUT, exist_ok=True)
fr = [f.convert("RGBA") for f in ImageSequence.Iterator(Image.open(SRC))]
# One shared crop box so the bear doesn't jump around between frames.
box = None
for f in fr:
    b = f.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
fr = [f.crop(box) for f in fr]
seq = list(range(len(fr))) + list(range(len(fr) - 2, 0, -1))
def fit(im, s, tilt=0):
    if tilt: im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    im = im.copy(); im.thumbnail((s, s), Image.LANCZOS)
    c = Image.new("RGBA", (s, s)); c.paste(im, ((s - im.width) // 2, 0), im); return c
for n, i in enumerate(seq):
    for s, suf in [(48, ""), (96, "@2x")]:
        fit(fr[i], s).save(f"{OUT}k{n}{suf}.png")
        fit(fr[i], s * 56 // 48, tilt=12).save(f"{OUT}kh{n}{suf}.png")
# Still versions (frame 0) for the no-animation option.
for s, suf in [(48, ""), (96, "@2x")]:
    fit(fr[0], s).save(f"{OUT}kissbear-cursor{suf}.png"); fit(fr[0], s * 56 // 48, tilt=12).save(f"{OUT}kissbear-cursor-hover{suf}.png")
# Web preview of the animation.
web = [fit(fr[i], 320) for i in seq]
web[0].save(OUT + "kissbear-anim.webp", save_all=True, append_images=web[1:], duration=125, loop=0, quality=85)
print(len(seq), "frames")
