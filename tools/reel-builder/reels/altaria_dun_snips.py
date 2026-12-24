"""Altaria yarn pulls + a scissor snip on every "dun" (timing approved by Celeste 2026-12-23).

  python altaria_dun_snips.py CLIPS_DIR SONG.wav REEL_STUDIO_DIR GAEGU_BOLD.ttf OUT_DIR

CLIPS_DIR has 56xx.mov (the iPhone clips), 5684.jpg and alt1.jpg (finished photos). SONG.wav is the screen recording's sound from 0.925 s on
(44.1 kHz mono), never cut. The scissors' snap in each clip was found from the clip's own sound,
and that real snap is what plays on the dun. Words, doodles and font are Reel Studio's (studio/kinetic.py, Gaegu Bold).
"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
from PIL import Image, ImageDraw, ImageFont

CLIPS, SONG, STUDIO, FONT, OUT = map(Path, sys.argv[1:6])
sys.path.insert(0, str(STUDIO / "studio"))
import kinetic as K
FPS, W, H, END = 30, 1080, 1920, 563
DUNS = [5.925, 6.345, 6.755, 6.955, 12.955, 13.155, 13.365]
HIT = [round(t * FPS) for t in DUNS]
# (clip, second the blades snap, frames shown before the snap, zoom, focus)
SNIPS = [("5652", 2.37, 5, 1.25, (.40, .56)), ("5655", 5.75, 5, 1.25, (.40, .56)), ("5657", 4.03, 5, 1.2, (.42, .55)),
         ("5656", 4.02, 3, 1.15, (.44, .43)), ("5654", 7.61, 5, 1.25, (.40, .56)), ("5658", 3.47, 3, 1.25, (.40, .56)),
         ("5664", 4.36, 3, 1.2, (.45, .50))]
OPEN = 54                                # the finished bird comes first (4 beats: wide, then her face), then the pulls
# One steady pull each, shown in pieces: (clip, start second, label's place across, [(first frame, zoom from, to, focus)], end)
# The pull a first viewer noticed most (5663) goes first. The close-ups keep the same moment going, just tighter.
PULLS = [("5663", 2.80, .27, [(OPEN, 1.30, 1.36, (.55, .42)), (75, 2.5, 2.65, (.60, .38))], 116),
         ("5660", 42.20, .27, [(116, 1.20, 1.25, (.5, .4)), (134, 2.5, 2.65, (.56, .29))], HIT[0] - 5),
         ("5666", 4.05, .27, [(218, 1.25, 1.30, (.5, .45)), (234, 2.5, 2.65, (.56, .31)), (270, 1.6, 1.7, (.55, .36))], 303),
         ("5662", 2.85, .72, [(303, 1.10, 1.16, (.48, .42)), (320, 2.5, 2.65, (.47, .33)), (355, 1.6, 1.7, (.47, .37))], HIT[4] - 5)]
REVEAL = 418
XF = 3                                   # soft fade between two pulls: this many frames each side of the cut
BLUE = (44, 98, 156)

OUT.mkdir(parents=True, exist_ok=True)
def real_snap(clip, at):
    """The scissors closing in this clip, cleaned of room noise. Returns it with its peak's position."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at - .3:.3f}", "-t", "0.6", "-i", str(CLIPS / f"{clip}.mov"), "-vn", "-ac", "1",
                          "-ar", "44100", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    y = sosfiltfilt(butter(3, 1400, "high", fs=44100, output="sos"), np.frombuffer(raw, np.int16) / 32768)
    # the snap is the sharpest broadband click, so look for it above 9 kHz
    z = np.abs(sosfiltfilt(butter(3, 9000, "high", fs=44100, output="sos"), y)); c = 13230; i = c - 2646 + int(np.argmax(z[c - 2646:c + 2646]))
    a, b = i - 660, i + 2400; y = y[a:b] / np.abs(y[i - 200:i + 200]).max()
    env = np.ones(len(y)); env[:440] = np.linspace(0, 1, 440); env[900:] = np.exp(-np.arange(len(y) - 900) / 500)
    y = np.tanh(2.2 * y) * env                                      # a bit denser, so it carries over the song
    print(clip, "snap at %.3f s" % (at - .3 + i / 44100)); return y / np.abs(y).max(), 660
song, sr = sf.read(SONG); assert sr == 44100
L = END * sr // FPS; song = song[:L]; fx = np.zeros(L)
for t, sn in zip(DUNS, SNIPS): x, pk = real_snap(sn[0], sn[1]); i = int(t * sr) - pk; fx[i:i + len(x)] += x
soft = np.zeros(L)                       # quiet extras, each one different: a pop per number (rising), swishes, a sparkle, a ding
import sfxlib
def add(key, frame, vol, pitch=1.0):
    y, r0 = sf.read(sfxlib.path(key)); y = y if y.ndim == 1 else y.mean(1); y = y / np.abs(y).max()
    y = np.interp(np.arange(0, len(y) - 1, pitch * r0 / sr), np.arange(len(y)), y); i = int(frame / FPS * sr); y = y[:L - i]; soft[i:i + len(y)] += y * vol
for i, q in enumerate(PULLS): add("pop", q[3][0][0], .5, (1, 1.125, 1.25, 1.5)[i])
add("whoosh", 27, .3); add("whoosh", REVEAL - 3, .4, .85); add("sparkle", REVEAL + 8, .35); add("ding", 490, .45)
fade = np.ones(L); fade[-sr // 5:] = np.linspace(1, 0, sr // 5)
loud = lambda g, top: top * np.tanh(fx * g / top)      # louder snips: the click's body comes up, its peak rounds off instead of distorting
sf.write(OUT / "mix.wav", np.clip((song * .36 + loud(1.2, .44) + soft * .32) * .7 * fade, -.98, .98), sr); sf.write(OUT / "fx.wav", (loud(1.3, .5) + soft * .3) * .88, sr)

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

class Look:
    fontpath, s = str(FONT), dict(size=86, fill=(255, 255, 255), stroke=BLUE, stroke_w=7, safe=True)
WORDS = K.Words(Look); K.PINK = BLUE            # doodles get the same blue outline

frames = [None] * END
for c, st, _, segs, end in PULLS:
    first_f = segs[0][0]
    for j, (a, z0, z1, fo) in enumerate(segs):
        b = segs[j + 1][0] if j + 1 < len(segs) else end
        pre = XF if a in (116, 303) else 0; post = XF if b in (116, 303) else 0
        clip = take(c, st + (a - first_f - pre) / FPS, b - a + pre + post, z0, fo)
        for i, im in enumerate(clip):
            n = a - pre + i; im = push(im, 1 + (z1 / z0 - 1) * i / len(clip), fo[0], fo[1])
            if frames[n] is None: frames[n] = im
            else: frames[n] = cv2.addWeighted(im, (i + .5) / (2 * XF), frames[n], 1 - (i + .5) / (2 * XF), 0)
for k, (c, snap, lead, z, fo) in enumerate(SNIPS):
    a = HIT[k] - lead; b = {3: 218, 6: REVEAL}.get(k) or HIT[k + 1] - SNIPS[k + 1][2]
    for i, im in enumerate(take(c, snap - lead / FPS, b - a, z, fo)): frames[a + i] = push(im, 1)
photo = np.asarray(Image.open(CLIPS / "5684.jpg").convert("RGB"))
first = np.asarray(Image.open(CLIPS / "alt1.jpg").convert("RGB"))         # watermarked-photos/altaria-1.jpg
for n in range(29): frames[n] = push(first, 1.02 + .2 * (1 - (1 - min(1, n / 8)) ** 3) + .02 * n / 29, .5, 0)
for n in range(29, OPEN): frames[n] = push(first, 1.62 + .05 * (n - 29) / 25, .5, .17)
for n in range(REVEAL, END):
    t = (n - REVEAL) / (END - REVEAL); frames[n] = push(photo, 1.02 + .08 * t, .52, .5)

# the finished bird zooms in, like the other theme song reel
for i in range(9):
    frames[REVEAL + i] = push(photo, 1.02 + .5 * (1 - (i + 1) / 9) ** 3, .52, .5)

for n in range(451, 488): frames[n] = push(first, 1.62 + .05 * (n - 451) / 37, .5, .17)      # one more look up close
K.step_of = lambda n, a, b: .07                  # words land fast, so they stay up longer
sec = lambda n: n / FPS
cap = lambda a, b, text, star, move="pop": dict(start=sec(a), end=sec(b), text=text, pos="top", fx=dict(move=move, star=star))
CAPS = [cap(0, OPEN, "pick the best\nyarn pull", "best"), cap(REVEAL + 3, 488, "all for\nthis fluffball", "fluffball"), cap(488, END, "so... 1, 2,\n3 or 4?", "4?", "wiggle")]
NUMBERS = [(cap(p[3][0][0], p[4], f"number {i + 1}", str(i + 1)), int((p[2] - .5) * W)) for i, p in enumerate(PULLS)]   # beside the yarn, not on it
# where the blades meet on screen (0-1), for the shots that show them: a little burst goes off there
BLADES = {2: (.17, .72), 3: (.09, .745), 5: (.09, .68), 6: (.27, .68)}
def burst(im, k, x, y):
    lines = [[(x * W + px * 105, y * H + py * 105) for px, py in ln] for ln in K.shape("burst", k + .1, False)[0]]
    K._strokes(im, lines, K.STAR, BLUE, 9, max(0.0, min(1.0, (.3 - k) / .1)))
def snips(im, t, g):
    """One word per dun, each in its own place, popping in on the hit; the newest is yellow."""
    names = " ".join(["snip"] * len(g)); places = WORDS.layout(names, "", "top"); hit = [i for i, h in enumerate(g) if t >= sec(h) - 1e-6]
    for i in hit:
        hot = i == hit[-1]; w = WORDS.word("snip", hot)[0]; s, dy, rot, al = K.word_state("pop", i, hot, t - sec(g[i]) + .06)
        w = w.rotate(-rot, resample=Image.BICUBIC, expand=True); s *= .78 if hot else 1
        w = w.resize((int(w.width * s), int(w.height * s)), Image.BICUBIC)
        K._paste(im, w, places[i][2] - w.width / 2, places[i][3] + dy - w.height / 2, al)
small = ImageFont.truetype(str(FONT), 66)
for n in range(END):
    t = sec(n); im = Image.fromarray(frames[n]).convert("RGBA")
    if n >= REVEAL: K.doodle(im, dict(focus=(.5, .5), hit=dict(at=.25, doodle="hearts", x=.5, y=.40)), t - sec(REVEAL), 1.0) if n < 451 else None
    for k, h in enumerate(HIT):
        if k in BLADES and 0 <= n - h < min(9, ({3: 218, 6: REVEAL}.get(k) or HIT[k + 1] - SNIPS[k + 1][2]) - h): burst(im, (n - h) / FPS, *BLADES[k])
    for c in CAPS:
        if c["start"] <= t < c["end"] - 1e-6: WORDS.draw(im, c, t, sec(END))
    for c, dx in NUMBERS:
        if c["start"] <= t < c["end"] - 1e-6:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); WORDS.draw(lay, c, t, sec(END) if t < c["end"] - .04 else c["end"]); K._paste(im, lay, dx, 0)
    for g, a, b in ((HIT[:4], HIT[0], 218), (HIT[4:], HIT[4], REVEAL)):
        if a <= n < b: snips(im, t, g)
    if n >= 500:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).multiline_text((W / 2, H * .80), "made by\nhookedbyceleste", font=small, fill=(255, 255, 255, 255), stroke_width=6,
                                           stroke_fill=BLUE + (255,), anchor="ma", align="center", spacing=0)
        K._paste(im, lay, 0, 0, min(1.0, (n - 499) / 9))
    frames[n] = np.asarray(im.convert("RGB"))

v = OUT / "video.mp4"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
     "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(v)], stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); assert p.wait() == 0
for wav, name in (("mix.wav", "PREVIEW with song.mp4"), ("fx.wav", "POST THIS (add the song in Instagram).mp4")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(OUT / wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(OUT / name)], check=True)
