"""Three redo reels from footage and photos already on the website (2026-12-30): leaf, mud, pick.

  python redo_three.py leaf|mud|pick REPO_DIR TOOLS_DIR OUT_DIR
TOOLS_DIR is the tools/ folder from branch claude/ecstatic-johnson-w5a3qe (words, sounds, songs, Gaegu Bold).
Every cut is on the song's beat and the song plays uncut from its start point. No character names on screen (Instagram).
"""
import subprocess, sys, math
from pathlib import Path
import cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
WHICH = sys.argv[1]; REPO, TOOLS, OUT = map(Path, sys.argv[2:5]); OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(TOOLS / "reel-studio/studio"), str(TOOLS / "reel-builder")]
import kinetic as K, sfxlib
FPS, W, H, SR = 30, 1080, 1920, 44100
FONT = TOOLS / "reel-builder/fonts/Gaegu-Bold.ttf"
SONGS, PH = TOOLS / "reel-builder/sounds", REPO / "assets/photos"
# shot: (first beat, last beat, source, start second, playback speed, zoom, focus (x, y), zoom added by the end)
# caption: (first beat, last beat, text, yellow word, place)
R = dict(
 leaf=dict(song="cubone-ai-song-2.mp3", t0=.779, beat=.74971, edge=(38, 92, 58), clip="leafeon", bright=1.12, theme="pluck",
  # filmed close already, so no crop (she found v1's 1.29 zoom too close); "words" = clip with old words to paint out
  shots=[(0, 3, "words", .1, .97, 1.0, (.5, .455), .02), (3, 6, "v", 2.85, 1, 1.0, (.5, .5), .03), (6, 9, "v", 7.9, 1, 1.0, (.5, .5), .03),
         (9, 11, "v", 10.75, 1, 1.0, (.5, .5), .03), (11, 13, "v", 12.4, .88, 1.0, (.5, .5), .03), (13, 18, "words", 14.1, 1, 1.0, (.5, .455), .02)],
  caps=[(0, 3, "every leaf is\nsewn on by hand", "leaf", "top"), (3, 6, "would you have\nthe patience?", "patience", "top"), (6, 9, "tiny paws", "paws", "top"),
        (9, 11, "his sleepy eyes", "sleepy", "top"), (11, 13, "and a bit of blush", "blush", "top"), (13, 18, "so...\nyes or no?", "no", "top")],
  inset=(3, 13), fx=[("whoosh", 3, .22, 1), ("pluck", 6, .3, 1), ("scribble", 9, .3, 1), ("scribble", 11, .25, 1.2), ("reveal", 13, .4, 1), ("ding", 15, .25, 1)]),
 mud=dict(song="panda-ai-song.mp3", t0=1.01206 + 3 * .631486, beat=.631486, edge=(28, 66, 150), clip="mudkip", bright=1.06, theme="bubble",
  shots=[(0, 2, "blue-mudfish-mini.jpg", 0, 1, 1.55, (.5, .42), .08), (2, 4, "v", 22.0, 1, 1.15, (.5, .4), .04), (4, 6, "v", 4.7, 1, 1.0, (.45, .4), .04),
         (6, 8, "v", 5.96, 1, 1.35, (.4, .5), .04), (8, 10, "v", 9.0, 1, 1.0, (.4, .4), .04), (10, 12, "v", 13.0, 1, 1.12, (.5, .4), .04),
         (12, 16, "v", 17.25, 1, 1.15, (.5, .35), .06), (16, 19, "v", 26.4, 1, 1.1, (.4, .45), .04), (19, 23, "v", 32.7, 1, 1.12, (.55, .45), .04)],
  caps=[(0, 4, "guess how long\nhe took me", "long", "top"), (4, 8, "1 hour? 3? 6?", "6", "top"), (8, 12, "two tiny eyes", "tiny", "top"),
        (12, 16, "squishy cheeks", "squishy", "top"), (16, 23, "so what's\nyour guess?", "guess", "top")],
  fx=[("bubble", 2, .3, 1), ("whoosh", 4, .2, 1.1), ("bubble", 8, .3, 1.2), ("pop", 10, .2, .8), ("boing", 12, .3, 1), ("boing", 14, .22, 1.2), ("reveal", 16, .35, 1)]),
 pick=dict(song="panda-ai-song-2.mp3", t0=1.42138 + .68179, beat=.68179, edge=(150, 74, 40), bright=1.0, theme=None,
  shots=[(0, 2, "purple-ghost-plush.jpg", 0, 1, 1.0, (0.52, 0.478), .03), (2, 4, "grid", 0, 1, 1, (.5, .5), 0),
         (4, 6, "yellow-duck-plush-large.jpg", 0, 1, 1.0, (0.517, 0.515), .03), (6, 8, "orange-dragon-mini.jpg", 0, 1, 1.12, (0.505, 0.465), .03),
         (8, 10, "snow-fox-mini.jpg", 0, 1, 1.15, (0.518, 0.5), .03), (10, 12, "blue-penguin-mini.jpg", 0, 1, 1.3, (0.52, 0.49), .03),
         (12, 14, "orange-dragon-plush.jpg", 0, 1, 1.0, (0.51, 0.448), .03), (14, 16, "purple-ghost-plush.jpg", 0, 1, 1.0, (0.52, 0.478), .03), (16, 23, "grid", 0, 1, 1, (.5, .5), 0)],
  caps=[(0, 4, "pick one to\ntake home", "one", "top")] + [(4 + 2 * i, 6 + 2 * i, f"number {i + 1}", str(i + 1), "top") for i in range(6)] + [(16, 23, "which one's yours?", "yours", "top")],
  fx=[("shutter", 2, .3, 1), ("shutter", 4, .22, 1.1), ("whoosh", 6, .2, 1.1), ("shutter", 8, .22, .95), ("whoosh", 10, .2, .9), ("shutter", 12, .22, 1.15), ("whoosh", 14, .2, 1.2), ("ding", 16, .3, 1)]),
)[WHICH]
B = R["beat"]; fr = lambda b: round(b * B * FPS); END = fr(R["shots"][-1][1]); EDGE = R["edge"]

def view(img, z, f, center=False):
    """9:16 window of the picture, z times closer than the widest one, around the focus point."""
    h, w = img.shape[:2]; ch = min(h, w * H / W) / z; cw = ch * W / H
    x = min(max(f[0] * w - cw / 2, 0), w - cw); y = min(max(f[1] * h - ch / 2, 0), h - ch); k = H / ch
    if center: x, y = f[0] * w - cw / 2, f[1] * h - ch / 2          # the piece lands exactly in the middle; soft background mirrors past the edge
    return cv2.warpAffine(img, np.float32([[k, 0, -x * k], [0, k, -y * k]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101 if center else cv2.BORDER_REPLICATE)
def finish(im):
    im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.2), -.35, 0)          # the clips are 720p: bring the yarn's edge back
    if R["bright"] != 1: im = (255 * (im / 255.) ** (1 / R["bright"])).astype(np.uint8)
    return im
def clip(t, n, speed):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(REPO / f"assets/videos/{R['clip']}.mp4"), "-frames:v", str(n),
        "-vf", f"setpts=PTS/{speed},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 1280, 720, 3); assert len(a) == n, (t, len(a), n); return a
def no_words(pics):
    """Paint out the old white words at the top of the website clip (they never move, the desk does)."""
    top = np.stack([q[60:290] for q in pics[::4]]).min(3) > 215; m = np.zeros((1280, 720), np.uint8); m[60:290][top.mean(0) > .9] = 255
    m = cv2.dilate(m, np.ones((23, 23), np.uint8)); out = []
    for q in pics: z = q.copy(); z[:330] = cv2.inpaint(q[:330], m[:330], 5, cv2.INPAINT_TELEA); out.append(z)
    return out
photo = lambda n: np.asarray(Image.open(PH / n).convert("RGB"))
PICKS = [(s[2], s[6]) for s in R["shots"][2:8]] if WHICH == "pick" else []
CROP = [(.517, .515, .70), (.505, .465, .52), (.518, .50, .50), (.52, .49, .31), (.51, .448, .72), (.52, .478, .72)]     # middle and width of each piece
GX, GY, GW = (310, 770), (715, 1135, 1555), 400
def grid(hot=None, grow=0.0):
    """All six with their numbers; the hot one swells a little with a yellow edge."""
    im = Image.new("RGB", (W, H), (250, 241, 226)); f = ImageFont.truetype(str(FONT), 92)
    for i, (n, _) in sorted(enumerate(PICKS), key=lambda q: q[0] == hot):
        G = round(GW * (1 + (.09 * grow if i == hot else 0)))
        p = Image.open(PH / n).convert("RGB"); w, h = p.size; cx, cy, s = CROP[i]; s *= w / 2
        t = p.crop((int(cx * w - s), int(cy * h - s), int(cx * w + s), int(cy * h + s))).resize((G, G), Image.LANCZOS)
        m = Image.new("L", (GW * 2, GW * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, GW * 2 - 1, GW * 2 - 1), 90, fill=255)
        x, y = GX[i % 2] - G // 2, GY[i // 2] - G // 2; m = m.resize((G, G), Image.LANCZOS)
        if i == hot and grow > .05: e = round(10 * grow); im.paste((255, 216, 77), (x - e, y - e), m.resize((G + 2 * e, G + 2 * e)))
        im.paste(t, (x, y), m)
        ImageDraw.Draw(im).text((x + 24, y - 8), str(i + 1), font=f, fill=(255, 255, 255), stroke_width=8, stroke_fill=EDGE)
    return np.asarray(im)

frames = []
for a, b, src, t, sp, z, f, more in R["shots"]:
    n = fr(b) - fr(a)
    pics = clip(t, n, sp) if src == "v" else no_words(clip(t, n, sp)) if src == "words" else [grid() if src == "grid" else finish(photo(src))] * n
    if src == "grid" and a > 2:                          # a beat on each one, 1 to 6
        for j in range(6):
            for k in range(fr(a + j + 1) - fr(a), fr(a + j) - fr(a), -1):
                q = (k - 1 - (fr(a + j) - fr(a))) / FPS; g = min(1, q / .12) * min(1, max(0, (B - q) / .12)); pics[k - 1] = grid(j, g)
    for i, p in enumerate(pics):
        if src == "grid": frames.append(p); continue
        punch = .12 * (1 - min(1, i / 7)) ** 3 if src.endswith("jpg") else 0          # photos land with a small settle
        frames.append((view(finish(p) if src in ("v", "words") else p, z * (1 + more * i / n + punch), f, WHICH == "pick" or src == "words")))
assert len(frames) == END
if WHICH == "leaf":                                     # the finished face stays in a corner while she's making him
    face = Image.fromarray(finish(clip(14.2, 1, 1)[0])).crop((60, 270, 540, 750)).resize((250, 250), Image.LANCZOS)
    m = Image.new("L", (1000, 1000), 0); ImageDraw.Draw(m).ellipse((0, 0, 999, 999), fill=255); face.putalpha(m.resize((250, 250), Image.LANCZOS))
    ring = Image.new("RGBA", (1080, 1080), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse((0, 0, 1079, 1079), fill=(255, 255, 255, 255)); INSET = ring.resize((270, 270), Image.LANCZOS); INSET.alpha_composite(face, (10, 10))

class Look: fontpath, s = str(FONT), dict(size=86, fill=(255, 255, 255), stroke=EDGE, stroke_w=7, safe=True)
WORDS = K.Words(Look); K.PINK = EDGE; K.step_of = lambda n, a, b: .07
CAPS = [dict(start=fr(a) / FPS, end=fr(b) / FPS, text=t, pos=p, fx=dict(move=("pop", "drop", "wave", "wiggle")[i % 4], star=s)) for i, (a, b, t, s, p) in enumerate(R["caps"])]
small = ImageFont.truetype(str(FONT), 60); last = R["shots"][-1][0]; sign = fr(last + 2.5); sy = .19 if WHICH == "pick" else .79
for n in range(END):
    t = n / FPS; im = Image.fromarray(frames[n]).convert("RGBA")
    if WHICH == "leaf" and fr(R["inset"][0]) <= n < fr(R["inset"][1]):
        s = min(1, (n - fr(R["inset"][0]) + 1) / 8); q = INSET.resize((int(270 * s), int(270 * s)), Image.BICUBIC) if s < 1 else INSET; K._paste(im, q, 205 - q.width / 2, 1420 - q.height / 2)
    for c in CAPS:
        if c["start"] <= t < c["end"] - 1e-6: WORDS.draw(im, c, t, END / FPS)
    if n >= sign:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((W / 2, H * sy + (60 if WHICH == "pick" else 0)), "made by hookedbyceleste", font=small, fill=(255, 255, 255, 255), stroke_width=6, stroke_fill=EDGE + (255,), anchor="ma")
        K._paste(im, lay, 0, 0, min(1, (n - sign + 1) / 9))
    frames[n] = np.asarray(im.convert("RGB"))

L = round(END / FPS * SR)
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{R['t0']:.4f}", "-i", str(SONGS / R["song"]), "-t", f"{END / FPS:.4f}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
song = np.frombuffer(raw, np.float32).copy(); song = np.pad(song, (0, max(0, L - len(song))))[:L]
song[:400] *= np.linspace(0, 1, 400); k = int(SR * 1.2); song[-k:] *= np.linspace(1, 0, k)
fx = np.zeros(L)
for key, beat, vol, pitch in R["fx"]:
    f = SONGS / f"{R['theme']}-{'reveal' if key == 'reveal' else 'pop'}.wav" if key in ("pluck", "bubble", "reveal") else sfxlib.path(key)
    y, r0 = sf.read(f); y = y if y.ndim == 1 else y.mean(1); y = y / np.abs(y).max(); y = np.interp(np.arange(0, len(y) - 1, pitch * r0 / SR), np.arange(len(y)), y)
    i = int(fr(beat) / FPS * SR); y = y[:L - i]; fx[i:i + len(y)] += y * vol
sf.write(OUT / f"{WHICH}-mix.wav", np.clip(song / np.abs(song).max() * .8 + fx * .5, -.98, .98), SR); sf.write(OUT / f"{WHICH}-fx.wav", np.clip(fx * 1.3, -.98, .98), SR)
v = OUT / f"{WHICH}-video.mp4"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(v)], stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); assert p.wait() == 0
for wav, name in (("mix", "with music"), ("fx", "no music")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(OUT / f"{WHICH}-{wav}.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(OUT / f"{WHICH} ({name}).mp4")], check=True)
print(WHICH, END / FPS, "s")
