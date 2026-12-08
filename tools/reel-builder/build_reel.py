"""Build a 9:16 cozy build-along reel from still photos and video clips.

Usage: python3 build_reel.py MEDIA_DIR OUT_DIR [REEL_CONFIG.py]
Run compose_sounds.py once first to create sounds/*.wav; make a fresh SFX set per reel with compose_sfx.py.
Edit SHOTS (photo names, beats, focus, zoom) and CAPTIONS for each new reel, or put them
in a config file (see reels/cubone.py) that overrides the defaults below.
A shot is a photo tuple, or Clip(...) for a video (iPhone HDR clips are tonemapped and
graded for warm, even lighting).
Writes reel-with-music.mp4 and reel-sfx-only.mp4 (for adding a sound in Instagram).
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
PHOTOS = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "photos"
MUSIC_DIR = HERE / "sounds"
# cozy-song.wav (real instruments, compose_song.py) or cozy-lofi-original.wav (compose_sounds.py)
MUSIC_FILE = "cozy-song.wav"
MUSIC_OFFSET = 0.0  # seconds into the music file where the reel starts, or "auto"
# "auto" (needs librosa): find the song's beats and start the reel on a downbeat near
# MUSIC_OFFSET_NEAR, so every cut, pop and the reveal land on the music's beat.
MUSIC_OFFSET_NEAR = 2.5
# sound effects: give each reel its own set (compose_sfx.py THEME), not Ivysaur's every time
POP_SFX = "leaf-pop.wav"
REVEAL_SFX = "sparkle-reveal.wav"
FONT = str(HERE / "fonts" / "Nunito-ExtraBold.ttf")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "out")
OUT.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 30
BEAT = 0.75  # 80 BPM, matches the music
CREAM = (255, 244, 224)
BROWN = (92, 60, 36)

# (photo, beats, focus_x, focus_y, zoom_from, zoom_to)
# Leaf photos 0051-0056 share one framing and don't zoom, so they play as stop-motion.
SHOTS = [
    ("HERO",     3, 0.55, 0.42, 1.12, 1.20),
    ("IMG_0051", 3, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0052", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0053", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0054", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0055", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0056", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0057", 1, 0.50, 0.45, 1.00, 1.00),
    ("IMG_0049", 2, 0.48, 0.45, 1.00, 1.05),
    ("IMG_0050", 2, 0.45, 0.45, 1.00, 1.05),
    ("IMG_0058", 2, 0.52, 0.50, 1.00, 1.05),
    ("IMG_0059", 2, 0.50, 0.48, 1.00, 1.05),
    ("IMG_0061", 2, 0.50, 0.48, 1.00, 1.05),
    ("IMG_0062", 1, 0.48, 0.45, 1.00, 1.05),
    ("IMG_0065", 1, 0.45, 0.42, 1.00, 1.03),
    ("IMG_0066", 1, 0.50, 0.42, 1.00, 1.03),
    ("IMG_0067", 1, 0.45, 0.45, 1.00, 1.03),
    ("IMG_0070", 2, 0.50, 0.42, 1.00, 1.05),
    ("HERO",     0, 0.55, 0.42, 1.12, 1.24),  # 0 = runs to the end
]
TOTAL = 25.0


class Clip:
    """A video shot: plays src_in..src_out of MEDIA_DIR/name, sped up or slowed to fill `beats`.

    gains: (r, g, b) white-balance multipliers, "auto" (gray-world, clamped), or None.
    """

    def __init__(self, name, beats, src_in=0.0, src_out=None, gains="auto"):
        self.name, self.beats, self.src_in, self.src_out, self.gains = name, beats, src_in, src_out, gains


# warm, lifted "cozy lamp" grade applied to every clip after white balance
GRADE = ("curves=all='0/0.04 0.2/0.29 0.5/0.6 0.85/0.91 1/0.985',"
         "eq=contrast=1.03:saturation=1.12,unsharp=5:5:0.35")
HLG_TO_SDR = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=203,"
              "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0:peak=4,"
              "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")

# (start, end, text, position) — position "top" or "bottom"
CAPTIONS = [
    (0.15, 2.25, "crocheting an Ivysaur\nfrom scratch", "bottom"),
    (2.25, 4.50, "it starts with\none tiny leaf", "top"),
    (4.50, 9.00, "...okay, a few more", "top"),
    (9.00, 12.00, "two big ones\nfor the bulb", "top"),
    (12.00, 13.50, "the pink bulb", "top"),
    (13.50, 15.00, "tiny ears!", "top"),
    (15.00, 16.50, "head + body", "top"),
    (16.50, 17.25, "sewing it together", "top"),
    (17.25, 18.75, "leaf collar...", "top"),
    (18.75, 19.50, "leaf collar: done", "top"),
    (19.50, 21.00, "bulb on top", "top"),
    (21.45, TOTAL, "hi, Ivysaur!", "bottom"),
    (23.10, TOTAL, "made by hookedbyceleste", "bottom2"),
]

# sound-effect cue times (seconds)
POPS = [2.25, 4.50, 5.25, 6.00, 6.75, 7.50, 8.25, 17.25, 18.00, 18.75]
SPARKLE_AT = None  # filled in below: start of the final hero shot
SPARKLES = [(0.30, 0.30), (0.72, 0.27), (0.80, 0.45), (0.25, 0.52), (0.62, 0.20),
            (0.40, 0.18), (0.85, 0.36), (0.20, 0.38)]  # around the plush (fractions of frame)

if len(sys.argv) > 3:  # per-reel config overrides everything above
    exec(compile(open(sys.argv[3]).read(), sys.argv[3], "exec"))

# ---------- timeline ----------
timeline = []
t = 0.0
for shot in SHOTS:
    beats = shot.beats if isinstance(shot, Clip) else shot[1]
    dur = beats * BEAT if beats else TOTAL - t
    if isinstance(shot, Clip):
        timeline.append((t, t + dur, shot))
    else:
        name, _, fx, fy, z0, z1 = shot
        timeline.append((t, t + dur, name, fx, fy, z0, z1))
    t += dur
SPARKLE_AT = timeline[-1][0]
CROSSFADE = 0.35  # only into the final reveal

_cache = {}


def base_image(name):
    """Load a photo once, sized so a 1.10x zoom still covers the 9:16 frame."""
    if name not in _cache:
        path = next(p for ext in (".jpg", ".jpeg", ".png", ".JPG", ".PNG", ".heic")
                    if (p := PHOTOS / f"{name}{ext}").exists())
        im = Image.open(path).convert("RGB")
        scale = max(W / im.width, H / im.height) * 1.10
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        _cache[name] = im
    return _cache[name]


def _probe(path, entries):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          entries, "-of", "json", str(path)], capture_output=True, text=True).stdout
    return json.loads(out)


def _clip_path(name):
    return next(p for ext in ("", ".MOV", ".mov", ".mp4", ".MP4")
                if (p := PHOTOS / f"{name}{ext}").is_file())


def _clip_filters(path, src_len, dur, gains):
    vf = []
    info = _probe(path, "stream=color_transfer")["streams"][0]
    speed = src_len / dur
    vf.append(f"setpts=(PTS-STARTPTS)/{speed:.5f},fps={FPS}")
    vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H}")
    if info.get("color_transfer") == "arib-std-b67":  # iPhone HDR (HLG)
        vf.append(HLG_TO_SDR)
    if gains:
        r, g, b = (min(max(x, 0.94), 1.06) for x in gains)
        vf.append(f"colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}")
    vf.append(GRADE)
    return ",".join(vf)


def auto_gains(path, src_in, src_out):
    """Gray-world white balance from a few frames (the grade clamps it to +-6%)."""
    import io
    sums = np.zeros(3)
    for k in range(3):
        ts = src_in + (src_out - src_in) * (k + 0.5) / 3
        png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(path),
                              "-vf", _clip_filters(path, 1, 1, None).replace(GRADE, "null"),
                              "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                             capture_output=True).stdout
        sums += np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), float).reshape(-1, 3).mean(0)
    return tuple(sums.mean() / sums)


class ClipReader:
    """Streams graded frames of one Clip; holds the last frame past the end."""

    def __init__(self, clip, dur):
        path = _clip_path(clip.name)
        src_out = clip.src_out
        if src_out is None:
            src_out = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                            "-of", "csv=p=0", str(path)], capture_output=True,
                                           text=True).stdout)
        gains = clip.gains
        if gains == "auto":
            gains = auto_gains(path, clip.src_in, src_out)
        self.n = round(dur * FPS)
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{clip.src_in:.3f}", "-t", f"{src_out - clip.src_in:.3f}",
             "-i", str(path), "-vf", _clip_filters(path, src_out - clip.src_in, dur, gains),
             "-frames:v", str(self.n + 2), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE)
        self.index, self.last = -1, None

    def frame(self, i):
        while self.index < i:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break  # source ran out: hold the last frame
            self.last = Image.frombytes("RGB", (W, H), buf)
            self.index += 1
        return self.last


_readers = {}


def frame_for(shot, t):
    if isinstance(shot[2], Clip):
        start, end, clip = shot
        key = id(shot)
        if key not in _readers:
            _readers[key] = ClipReader(clip, end - start)
        return _readers[key].frame(max(0, round((t - start) * FPS)))
    start, end, name, fx, fy, z0, z1 = shot
    p = (t - start) / max(end - start, 1e-6)
    p = 0.5 - 0.5 * math.cos(math.pi * min(max(p, 0), 1))  # ease in-out
    zoom = z0 + (z1 - z0) * p
    im = base_image(name)
    # crop a window of size (W,H)*1.10/zoom around the focus point
    # base image is 1.10x the "cover" size, so zoom 1.0 shows a (W,H)*1.10 window
    win_w, win_h = W * 1.10 / zoom, H * 1.10 / zoom
    cx = min(max(fx * im.width, win_w / 2), im.width - win_w / 2)
    cy = min(max(fy * im.height, win_h / 2), im.height - win_h / 2)
    box = (cx - win_w / 2, cy - win_h / 2, cx + win_w / 2, cy + win_h / 2)
    return im.resize((W, H), Image.BICUBIC, box=box)


fonts = {s: ImageFont.truetype(FONT, s) for s in (68, 46)}


def draw_caption(img, text, pos, alpha):
    size = 46 if pos == "bottom2" else 68
    font = fonts[size]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bbox = d.multiline_textbbox((0, 0), text, font=font, align="center",
                                stroke_width=7, spacing=6)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    y = {"top": int(H * 0.115), "bottom": int(H * 0.77), "bottom2": int(H * 0.835)}[pos]
    x = (W - tw) // 2
    # soft shadow
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).multiline_text((x, y + 5), text, font=font, fill=(40, 25, 15, 110),
                                          align="center", stroke_width=7,
                                          stroke_fill=(40, 25, 15, 110), spacing=6)
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    d.multiline_text((x, y), text, font=font, fill=CREAM + (255,), align="center",
                     stroke_width=7, stroke_fill=BROWN + (255,), spacing=6)
    layer = Image.alpha_composite(shadow, layer)
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    img.alpha_composite(layer)


def star(size, alpha):
    """Four-point sparkle with a soft glow, as RGBA."""
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    r_long, r_short = size * 1.6, size * 0.28
    pts = []
    for k in range(8):
        ang = k * math.pi / 4
        r = r_long if k % 2 == 0 else r_short
        pts.append((c + r * math.cos(ang - math.pi / 2), c + r * math.sin(ang - math.pi / 2)))
    d.polygon(pts, fill=(255, 250, 235, 255))
    glow = im.filter(ImageFilter.GaussianBlur(size * 0.5))
    out = Image.alpha_composite(glow, im)
    out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out



def draw_sparkles(img, t):
    dt = t - SPARKLE_AT
    if dt < 0 or dt > 1.6:
        return
    # quick soft flash
    if dt < 0.35:
        flash = Image.new("RGBA", img.size, (255, 250, 240, int(90 * (1 - dt / 0.35))))
        img.alpha_composite(flash)
    for i, (sx, sy) in enumerate(SPARKLES):
        local = dt - i * 0.09
        if 0 <= local <= 0.7:
            k = math.sin(math.pi * local / 0.7)
            size = int(18 + 22 * k * (0.8 + 0.4 * ((i * 37) % 5) / 5))
            st = star(size, k)
            img.alpha_composite(st, (int(sx * W - st.width / 2), int(sy * H - st.height / 2)))


def render(path_video):
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
         str(path_video)], stdin=subprocess.PIPE)
    n = int(TOTAL * FPS)
    for f in range(n):
        t = f / FPS
        idx = max(i for i, s in enumerate(timeline) if s[0] <= t + 1e-9)
        shot = timeline[idx]
        img = frame_for(shot, t).copy()
        # crossfade into the final reveal
        if idx == len(timeline) - 1 and t - shot[0] < CROSSFADE:
            prev = frame_for(timeline[idx - 1], t)
            img = Image.blend(prev, img, (t - shot[0]) / CROSSFADE)
        img = img.convert("RGBA")
        draw_sparkles(img, t)
        for (a, b, text, pos) in CAPTIONS:
            if a <= t < b:
                fade_in = min(1, (t - a) / 0.15)
                fade_out = 1 if b >= TOTAL else min(1, (b - t) / 0.1)
                draw_caption(img, text, pos, min(fade_in, fade_out))
        ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()


def auto_offset(music_path, near):
    """Start time in the song so reel beat 0 is a downbeat (the song must be ~BEAT apart)."""
    import librosa
    y, sr = librosa.load(str(music_path), sr=22050)
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    times = librosa.times_like(onset, sr=sr)
    _, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", start_bpm=60 / BEAT)
    period = float(np.median(np.diff(beats)))
    if abs(period / BEAT - 2) < 0.15:      # tracker locked onto half notes
        period /= 2
    if abs(period - BEAT) > 0.03:
        print(f"warning: song beat {period:.3f}s differs from reel beat {BEAT}s; sync will drift")
    end = times[-1] - TOTAL
    # best beat phase, then best downbeat (which of 4 beats is strongest)
    phases = np.arange(0, BEAT, 0.005)
    phase = max(phases, key=lambda p: np.interp(np.arange(p, end, BEAT), times, onset).sum())
    grid = np.arange(phase, end, BEAT)
    strength = np.interp(grid, times, onset)
    bar_phase = max(range(4), key=lambda k: strength[k::4].mean())
    downbeats = grid[bar_phase::4]
    best = float(downbeats[np.argmin(abs(downbeats - near))])
    print(f"music offset {best:.3f}s (beat phase {phase:.3f}s)")
    return best


def mix_audio(path_audio, with_music):
    pop, sparkle, music = (MUSIC_DIR / POP_SFX, MUSIC_DIR / REVEAL_SFX,
                           Path(MUSIC_FILE) if Path(MUSIC_FILE).is_absolute() else MUSIC_DIR / MUSIC_FILE)
    inputs, chains, labels = [], [], []
    k = 0
    if with_music:
        global MUSIC_OFFSET
        if MUSIC_OFFSET == "auto":
            MUSIC_OFFSET = auto_offset(music, MUSIC_OFFSET_NEAR)
        inputs += ["-i", str(music)]
        chains.append(f"[{k}]atrim={MUSIC_OFFSET}:{MUSIC_OFFSET + TOTAL},asetpts=PTS-STARTPTS,afade=t=out:st={TOTAL - 1.2}:d=1.2,volume=0.85[m]")
        labels.append("[m]")
        k += 1
    inputs += ["-i", str(pop)]
    pop_idx = k
    k += 1
    chains.append(f"[{pop_idx}]asplit={len(POPS)}" + "".join(f"[p{i}]" for i in range(len(POPS))))
    for i, pt in enumerate(POPS):
        ms = int(pt * 1000)
        chains.append(f"[p{i}]adelay={ms}|{ms},volume=0.55[pd{i}]")
        labels.append(f"[pd{i}]")
    inputs += ["-i", str(sparkle)]
    ms = int(SPARKLE_AT * 1000)
    chains.append(f"[{k}]adelay={ms}|{ms},volume=0.8[sp]")
    labels.append("[sp]")
    chains.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
                  f"atrim=0:{TOTAL},alimiter=limit=0.8:level=0,apad=whole_dur={TOTAL}[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains),
                    "-map", "[out]", "-c:a", "pcm_s16le", str(path_audio)], check=True)


if __name__ == "__main__":
    video = OUT / "_video.mp4"
    render(video)
    for name, with_music in (("reel-with-music.mp4", True), ("reel-sfx-only.mp4", False)):
        audio = OUT / "_audio.wav"
        mix_audio(audio, with_music)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", str(OUT / name)], check=True)
    print("done:", OUT)
