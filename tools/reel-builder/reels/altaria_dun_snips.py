"""Altaria yarn pulls + a scissor snip on every "dun" (timing approved by Celeste 2026-12-23).

  python altaria_dun_snips.py CLIPS_DIR SONG.wav SNIP.wav FONT.ttf OUT_DIR

CLIPS_DIR has 56xx.mov (the iPhone clips) and 5684.jpg. SONG.wav is the screen recording's sound from 0.925 s on
(44.1 kHz mono), never cut. The scissors' snap in each clip was found from the clip's own sound.
"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

CLIPS, SONG, SNIP, FONT, OUT = map(Path, sys.argv[1:6])
FPS, W, H, END = 30, 1080, 1920, 563
DUNS = [5.925, 6.345, 6.755, 6.955, 12.955, 13.155, 13.365]
HIT = [round(t * FPS) for t in DUNS]
# (clip, second the blades snap, frames shown before the snap, zoom, focus)
SNIPS = [("5652", 2.37, 5, 1.25, (.40, .56)), ("5655", 5.75, 5, 1.25, (.40, .56)), ("5657", 4.03, 5, 1.2, (.42, .55)),
         ("5656", 4.02, 3, 1.15, (.44, .43)), ("5654", 7.61, 5, 1.25, (.40, .56)), ("5658", 3.47, 3, 1.25, (.40, .56)),
         ("5664", 4.36, 3, 1.2, (.45, .50))]
# (clip, start second, zoom from, zoom to, focus, first frame, last frame + 1)
PULLS = [("5662", 2.90, 1.10, 1.18, (.48, .42), 0, 91), ("5660", 42.20, 1.20, 1.27, (.5, .4), 91, HIT[0] - 5),
         ("5663", 2.80, 1.30, 1.38, (.55, .42), 218, 303), ("5666", 4.05, 1.25, 1.32, (.5, .45), 303, HIT[4] - 5)]
REVEAL = 418
XF = 3                                   # soft fade between two pulls: this many frames each side of the cut
CREAM, BLUE = (255, 246, 229), (44, 98, 156)

def take(clip, start, n, z, f):
    """n frames from the 4K clip, already cropped to the zoom, a little bigger than the reel so it can push in."""
    w, h = int(2160 / z) // 2 * 2, int(3840 / z) // 2 * 2
    x = int(min(max(f[0] * 2160 - w / 2, 0), 2160 - w)); y = int(min(max(f[1] * 3840 - h / 2, 0), 3840 - h))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(start, 0):.4f}", "-i", str(CLIPS / f"{clip}.mov"), "-frames:v", str(n),
                          "-vf", f"fps={FPS},crop={w}:{h}:{x}:{y},scale=1188:2112:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 2112, 1188, 3)
    assert len(a) == n, (clip, len(a), n)
    return a

def push(img, s, cx=.5, cy=.5):
    h, w = img.shape[:2]; k = max(W / w, H / h) * s
    M = np.float32([[k, 0, -(w * k - W) * cx], [0, k, -(h * k - H) * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

def text(img, s, size, top, age):
    grow = [.82, 1.05, 1.0][min(age, 2)]                                     # one small pop
    p = Image.fromarray(img); d = ImageDraw.Draw(p); f = ImageFont.truetype(str(FONT), round(size * grow))
    d.multiline_text((W / 2, top), s, font=f, fill=CREAM, stroke_width=9, stroke_fill=BLUE, anchor="ma", align="center", spacing=-14)
    return np.asarray(p)

frames = [None] * END
for c, st, z0, z1, fo, a, b in PULLS:
    pre = XF if a in (91, 303) else 0; post = XF if b in (91, 303) else 0
    clip = take(c, st - pre / FPS, b - a + pre + post, z0, fo)
    for i, im in enumerate(clip):
        n = a - pre + i; im = push(im, 1 + (z1 / z0 - 1) * i / len(clip), fo[0], fo[1])
        if frames[n] is None: frames[n] = im
        else: frames[n] = cv2.addWeighted(im, (i + .5) / (2 * XF), frames[n], 1 - (i + .5) / (2 * XF), 0)
for k, (c, snap, lead, z, fo) in enumerate(SNIPS):
    a = HIT[k] - lead; b = {3: 218, 6: REVEAL}.get(k) or HIT[k + 1] - SNIPS[k + 1][2]
    for i, im in enumerate(take(c, snap - lead / FPS, b - a, z, fo)): frames[a + i] = push(im, 1)
photo = np.asarray(Image.open(CLIPS / "5684.jpg").convert("RGB"))
for n in range(REVEAL, END):
    t = (n - REVEAL) / (END - REVEAL); frames[n] = push(photo, 1.02 + .08 * t, .52, .5)

CAP = [(0, 47, "pick the best\nyarn pull", 112, 230), (47, 91, "number 1", 124, 240), (91, HIT[0] - 5, "number 2", 124, 240),
       (218, 303, "number 3", 124, 240), (303, HIT[4] - 5, "number 4", 124, 240),
       (REVEAL + 2, 488, "all for\nthis fluffball", 112, 215), (488, END, "so... 1, 2,\n3 or 4?", 112, 215)]
for g, end in ((HIT[:4], 218), (HIT[4:], REVEAL)):
    CAP += [(h, g[i + 1] if i + 1 < len(g) else end, " ".join(["snip"] * (i + 1)), 104, 245) for i, h in enumerate(g)]
for a, b, s, size, top in CAP:
    for n in range(a, b): frames[n] = text(frames[n], s, size, top, n - a)

OUT.mkdir(parents=True, exist_ok=True)
song, sr = sf.read(SONG); x, r2 = sf.read(SNIP); assert sr == r2 == 44100
x = x if x.ndim == 1 else x.mean(1)
L = END * sr // FPS; song = song[:L]; fx = np.zeros(L); pk = int(np.argmax(np.abs(x))); x = x / np.abs(x).max()
for t in DUNS: i = int(t * sr) - pk; fx[i:i + len(x)] += x
fade = np.ones(L); fade[-sr // 5:] = np.linspace(1, 0, sr // 5)
sf.write(OUT / "mix.wav", np.clip((song * .75 + fx * .55) * fade, -.98, .98), sr); sf.write(OUT / "fx.wav", fx * .45, sr)
v = OUT / "video.mp4"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(v)], stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); assert p.wait() == 0
for wav, name in (("mix.wav", "PREVIEW with song.mp4"), ("fx.wav", "POST THIS (add the song in Instagram).mp4")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(OUT / wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(OUT / name)], check=True)
