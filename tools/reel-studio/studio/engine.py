"""Reel Studio render engine: turns a project (a JSON dict) into a finished 9:16 reel.

It reuses tools/reel-builder: its flavors (fonts, caption animations, transitions, reveal
effects, color grades), fonts, songs and sound-effect generators.

Project fields used here (see studio/project.py for defaults):
  shots     [{media, kind: video|photo, in, out, dur, ramp, zoom: [from, to], focus: [x, y], gains}]
  captions  [{start, end, text, pos: top|bottom|bottom2}]
  flavor, style, bpm, music {file, offset, near, volume}, sfx {theme, volume, cuts, reveal},
  clay_audio (0..1: the clip's own sound, e.g. clay squishes, mixed under the music)
"""
import io
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]          # tools/reel-studio
BUILDER = ROOT.parent / "reel-builder"              # tools/reel-builder
SOUNDS = BUILDER / "sounds"
sys.path.insert(0, str(BUILDER))
from flavor import FLAVORS, GRADES, Look  # noqa: E402

from . import cc as wordcaps, kinetic, layouts, overlays  # noqa: E402

ENHANCE_VF = "hqdn3d=1.2:1.2:4:4,eq=contrast=1.06:brightness=0.025:saturation=1.14,unsharp=5:5:0.55"


def enhance_photo(im):
    """The photo version of ENHANCE_VF: a touch brighter, richer and crisper."""
    from PIL import ImageEnhance, ImageFilter
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Brightness(im).enhance(1.035)
    im = ImageEnhance.Color(im).enhance(1.14)
    return im.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=2))

W, H, FPS = 1080, 1920, 30
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp"}
try:  # iPhone photos (.heic)
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
HLG_TO_SDR = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=203,"
              "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0:peak=4,"
              "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
PQ_TO_SDR = HLG_TO_SDR.replace("tin=arib-std-b67", "tin=smpte2084")
# sound-effect themes: (pop file, reveal file, generator command)
SFX_THEMES = {
    "leaf": ("leaf-pop.wav", "sparkle-reveal.wav", ["compose_sounds.py"]),
    "wood": ("wood-pop.wav", "wood-reveal.wav", ["compose_sfx.py", "wood"]),
    "bubble": ("bubble-pop.wav", "bubble-reveal.wav", ["compose_sfx.py", "bubble"]),
    "pluck": ("pluck-pop.wav", "pluck-reveal.wav", ["compose_sfx.py", "pluck"]),
    "squish": ("squish-pop.wav", "squish-reveal.wav", ["compose_sfx.py", "squish", "60"]),
}
CLAY_AUDIO_MAX_SPEED = 3.0   # faster than this the real sound turns to mush, so it's muted
FINAL_CROSSFADE = 0.35
LOOP_BLEND = 0.5    # seconds the end eases back into the first frame, so the replay looks seamless

# ---------------------------------------------------------------- media info


def kind_of(path):
    ext = Path(path).suffix.lower()
    return "video" if ext in VIDEO_EXT else "photo" if ext in PHOTO_EXT else None


@lru_cache(maxsize=512)
def _probe_cached(path, mtime):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height,r_frame_rate,color_transfer:"
                          "stream_side_data=rotation:stream_tags=rotate",
                          "-of", "json", path], capture_output=True, text=True).stdout
    d = json.loads(out or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    num, _, den = (v.get("r_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    w, h = v.get("width", W), v.get("height", H)
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
    if abs(rot) % 180 == 90:
        w, h = h, w
    return dict(duration=float(d.get("format", {}).get("duration", 0) or 0), fps=fps if fps < 240 else 30.0,
                width=w, height=h, transfer=v.get("color_transfer"),
                has_audio=any(s.get("codec_type") == "audio" for s in d.get("streams", [])))


def probe(path):
    path = str(path)
    return _probe_cached(path, Path(path).stat().st_mtime)


def tonemap_filter(info):
    t = info.get("transfer")
    return HLG_TO_SDR if t == "arib-std-b67" else PQ_TO_SDR if t == "smpte2084" else None


# ---------------------------------------------------------------- speed ramps
# A ramp is a speed curve over the shot: 1 = average speed. The shot still covers in..out.
RAMPS = {
    "none": lambda u: 1.0,
    "hero": lambda u: 1.0 - 0.72 * math.exp(-((u - 0.5) / 0.16) ** 2),     # fast, slow-mo middle, fast
    "slow-end": lambda u: 1.0 - 0.75 * (0 if u < 0.45 else ((u - 0.45) / 0.55) ** 1.5),  # zip, then savor
    "slow-start": lambda u: 1.0 - 0.75 * (0 if u > 0.55 else ((0.55 - u) / 0.55) ** 1.5),
    "pulse": lambda u: 1.0 - 0.6 * (0.5 + 0.5 * math.cos(2 * math.pi * u * 2)),  # slow on the beats
}
RAMP_LABELS = {"none": "Steady", "hero": "Slow-mo middle", "slow-end": "Speed then slow",
               "slow-start": "Slow then speed", "pulse": "Beat pulse"}


@lru_cache(maxsize=32)
def _ramp_table(kind):
    f = RAMPS.get(kind, RAMPS["none"])
    us = np.linspace(0, 1, 401)
    w = np.array([max(0.05, f(u)) for u in us])
    cum = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
    return us, cum / cum[-1], w / np.trapezoid(w, us) if hasattr(np, "trapezoid") else w / np.trapz(w, us)


def ramp_pos(kind, u):
    """Fraction of the source window reached at fraction u of the shot."""
    us, frac, _ = _ramp_table(kind)
    return float(np.interp(min(max(u, 0), 1), us, frac))


def ramp_peak(kind):
    return float(_ramp_table(kind)[2].max())


def ramp_floor(kind):
    """Slowest point of a ramp, relative to the shot's average speed."""
    return float(_ramp_table(kind)[2].min())


def shot_speed(shot):
    if shot.get("kind") != "video":
        return 0.0
    return max(1e-3, (shot["out"] - shot["in"])) / max(shot["dur"], 1e-3)


# ---------------------------------------------------------------- frames


def detail_factor(shot, w, h):
    """How much bigger than the reel to decode a shot, so zooming in crops real pixels instead of
    enlarging a 1080-wide picture (that's what made zoomed shots blurry). Never above the clip's own detail."""
    z0, z1 = shot.get("zoom") or (1.0, 1.0)
    want = max(1.0, z0, z1) * (1.22 if shot.get("punch") else 1.0) * (1 + kinetic.SNAP if (shot.get("hit") or {}).get("snap") else 1.0)
    room = min(w / W, h / H)                  # 4K portrait = 2.0, 1080p portrait = 1.0
    return max(1.0, min(want, room, 2.2))


def _even(x):
    return int(round(x / 2)) * 2


class VideoShot:
    """Streams graded frames of one video shot, following its speed ramp."""

    def __init__(self, path, shot, grade, preview_scale=1.0, enhance=False):
        info = probe(path)
        self.shot, self.n = shot, max(1, round(shot["dur"] * FPS))
        src_len = max(0.05, shot["out"] - shot["in"])
        peak = src_len / shot["dur"] * ramp_peak(shot.get("ramp", "none"))
        self.rate = min(info["fps"], FPS * max(1.0, peak) * 1.05)  # decode only the frames we need
        k = detail_factor(shot, info["width"], info["height"])
        self.w, self.h = (W, H) if k == 1 else (_even(W * k), _even(H * k))
        vf = [f"fps={self.rate:.4f}",
              f"scale={self.w}:{self.h}:force_original_aspect_ratio=increase:flags={'bicubic' if k == 1 else 'lanczos'},"
              f"crop={self.w}:{self.h}"]
        # Smooth slow motion: a clip played slower than about 0.8x would repeat frames and stutter,
        # so new in-between frames are made (motion interpolation) for the final export.
        slow = src_len / shot["dur"] * min(1.0, ramp_floor(shot.get("ramp", "none")))
        if preview_scale == 1.0 and slow < 0.8:
            self.rate = min(120.0, FPS / max(slow, 0.2) * 1.05)
            vf = [vf[1], f"minterpolate=fps={self.rate:.3f}:mi_mode=mci:mc_mode=aobmc:vsbmc=1"]
        tm = tonemap_filter(info)
        if tm:
            vf.append(tm)
        gains = shot.get("gains")
        if gains == "auto":
            gains = auto_gains(path, shot["in"], shot["out"], tm)
        if gains:
            r, g, b = (min(max(x, 0.94), 1.06) for x in gains)
            vf.append(f"colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}")
        bright = float(shot.get("bright") or 1.0)          # the final check lifts a step that came out too dark
        if abs(bright - 1.0) > 0.01:
            vf.append(f"eq=brightness={min(0.12, (bright - 1) * 0.35):.3f}:gamma={bright:.3f}")
        vf.append(grade)
        if enhance:
            vf.append(ENHANCE_VF)
        vf.append("format=rgb24")
        import tempfile
        self.errlog = tempfile.TemporaryFile()      # a file, not a pipe: a chatty clip can't stall the export
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{shot['in']:.3f}", "-t", f"{src_len + 0.2:.3f}",
             "-i", str(path), "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=self.errlog)
        self.path = Path(path)
        self.src_len, self.index, self.last = src_len, -1, Image.new("RGB", (self.w, self.h), (240, 220, 215))

    def frame(self, i):
        u = (min(i, self.n - 1) + 0.5) / self.n
        want = int(ramp_pos(self.shot.get("ramp", "none"), u) * self.src_len * self.rate)
        while self.index < want:
            size = self.w * self.h * 3
            buf = self.proc.stdout.read(size)
            if len(buf) < size:
                if self.index < 0:      # not one frame came out: say so instead of exporting a blank shot
                    why = ""
                    try:
                        self.proc.wait(timeout=5)
                        self.errlog.seek(0)
                        why = self.errlog.read().decode("utf-8", "replace").strip().splitlines()[-1:]
                        why = f" ({why[0][:200]})" if why else ""
                    except Exception:
                        pass
                    raise RuntimeError(f"Couldn't read {self.path.name} at {self.shot['in']:.1f}s{why}. "
                                       "Try importing that clip again, or remove it from the reel.")
                break
            self.last = Image.frombytes("RGB", (self.w, self.h), buf)
            self.index += 1
        return self.last

    def close(self):
        try:
            self.proc.kill()
        except Exception:
            pass
        try:
            self.errlog.close()
        except Exception:
            pass


def auto_gains(path, a, b, tm):
    sums = np.zeros(3)
    for k in range(3):
        ts = a + (b - a) * (k + 0.5) / 3
        vf = "scale=270:480" + (f",{tm}" if tm else "")
        png = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{ts:.3f}", "-i", str(path), "-vf", vf,
                              "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
        try:
            sums += np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), float).reshape(-1, 3).mean(0)
        except Exception:
            return None
    return tuple(sums.mean() / np.maximum(sums, 1))


class PhotoShot:
    def __init__(self, path, shot, enhance=False):
        im = Image.open(path)
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(im)
        except Exception:
            pass
        im = im.convert("RGB")
        if enhance:
            im = enhance_photo(im)
        k = detail_factor(shot, im.width, im.height)
        self.w, self.h = (W, H) if k == 1 else (_even(W * k), _even(H * k))
        scale = max(self.w / im.width, self.h / im.height)
        self.im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        self.shot, self.n = shot, max(1, round(shot["dur"] * FPS))
        x, y = (self.im.width - self.w) // 2, (self.im.height - self.h) // 2
        self.im = self.im.crop((x, y, x + self.w, y + self.h))

    def frame(self, i):
        return self.im

    def close(self):
        pass


def punch_at(shot, u):
    """The opening "zoom punch": starts zoomed in and snaps out in 0.4 s (a pattern interrupt that stops thumbs)."""
    if not shot.get("punch"):
        return 1.0
    k = u * float(shot.get("dur", 1))
    return 1.0 + 0.22 * (1 - min(1.0, k / 0.4)) ** 2


def apply_zoom(img, shot, u):
    z0, z1 = shot.get("zoom") or (1.0, 1.0)
    pz = punch_at(shot, u) * kinetic.snap_at(shot, u * float(shot.get("dur", 1)))
    iw, ih = img.size                    # may be bigger than the reel: extra detail for zooming
    if z0 == z1 == 1 and pz == 1:
        return img if (iw, ih) == (W, H) else img.resize((W, H), Image.BICUBIC)
    e = 0.5 - 0.5 * math.cos(math.pi * min(max(u, 0), 1))
    z = max(1.0, z0 + (z1 - z0) * e) * pz
    fx, fy = shot.get("focus") or (0.5, 0.5)
    cw, ch = iw / z, ih / z
    cx = min(max(fx * iw, cw / 2), iw - cw / 2)
    cy = min(max(fy * ih, ch / 2), ih - ch / 2)
    return img.resize((W, H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))


# ---------------------------------------------------------------- timeline


def timeline(project):
    out, t = [], 0.0
    for s in project["shots"]:
        out.append((t, t + s["dur"], s))
        t += s["dur"]
    return out, t


def render_video(project, media_dir, path, progress=None, draft=False):
    look = Look(project.get("flavor", "classic"), BUILDER, project.get("style") or {})
    grade = GRADES[look.s["grade"]]
    tl, total = timeline(project)
    if not tl:
        raise ValueError("The timeline is empty: add some clips first.")
    sources, seconds = {}, {}
    enh = bool((project.get("style") or {}).get("enhance"))
    cc = dict(wordcaps.DEFAULT, **(project.get("cc") or {}))
    words = wordcaps.Drawer(look.fontpath, cc, look.s.get("safe")) if cc["style"] != "plain" else None
    opener = project.get("opener") or {}
    deep = None
    if any(c.get("behind") for c in project.get("captions", [])):
        from . import depth
        deep = depth.Depth(look.fontpath, (project.get("style") or {}).get("fill") or "#ffffff")
    mask_cache = {}
    label_font = look.font(46)
    moving = kinetic.Words(look)
    swipes = {}

    def src(idx):
        if idx not in sources:
            s = tl[idx][2]
            p = Path(media_dir) / s["media"]
            sources[idx] = (VideoShot(p, s, grade, preview_scale=0.5 if draft else 1.0, enhance=enh)   # drafts skip smooth slow-mo
                            if s["kind"] == "video" else PhotoShot(p, s, enh))
        return sources[idx]

    def src2(idx):
        """The second clip of a split-screen / picture-in-picture step (or None)."""
        if idx not in seconds:
            s = tl[idx][2]
            lay = s.get("layout") or {}
            p2 = Path(media_dir) / str(lay.get("media2") or "")
            if lay.get("mode") in layouts.MODES and lay.get("media2") and p2.is_file():
                k = kind_of(p2)
                sh = layouts.second_shot(s, p2.name, probe(p2) if k == "video" else None)
                seconds[idx] = VideoShot(p2, sh, grade) if k == "video" else PhotoShot(p2, sh)
            else:
                seconds[idx] = None
        return seconds[idx]

    def frame_at(idx, t):
        start, end, s = tl[idx]
        i = max(0, round((t - start) * FPS))
        u = (t - start) / max(end - start, 1e-6)
        img = apply_zoom(src(idx).frame(i), s, u)
        two = src2(idx)
        if two is not None:
            img = layouts.compose(img, two.frame(i), s["layout"], u, label_font)
        return img

    reveal_at = tl[-1][0] if project.get("reveal", True) and len(tl) > 1 else None
    spots = [(0.30, 0.30), (0.72, 0.27), (0.80, 0.45), (0.25, 0.52), (0.62, 0.20),
             (0.40, 0.18), (0.85, 0.36), (0.20, 0.38)]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "26" if draft else "18",
                           "-preset", "ultrafast" if draft else "medium", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-colorspace", "bt709", str(path)], stdin=subprocess.PIPE)
    n = int(round(total * FPS))
    idx = 0
    loop_len = LOOP_BLEND if project.get("loop") and total > 3 else 0
    first = None
    try:
        for f in range(n):
            t = f / FPS
            while idx + 1 < len(tl) and tl[idx + 1][0] <= t + 1e-9:
                if idx - 1 in sources:          # free shots we're done with
                    sources.pop(idx - 1).close()
                if seconds.get(idx - 1) is not None:
                    seconds.pop(idx - 1).close()
                idx += 1
            img = frame_at(idx, t).copy()
            k = t - tl[idx][0]
            if idx > 0:
                if idx == len(tl) - 1 and reveal_at is not None and k < FINAL_CROSSFADE:
                    img = Image.blend(frame_at(idx - 1, t), img, k / FINAL_CROSSFADE)
                elif k < 0.3:
                    kind = tl[idx][2].get("enter")       # this shot can swipe or zoom in, whatever the rest of the reel does
                    if kind and kind not in swipes:
                        swipes[kind] = Look(project.get("flavor", "classic"), BUILDER, dict(project.get("style") or {}, transition=kind))
                    img = swipes.get(kind, look).transition(frame_at(idx - 1, t), img, k)
            img = img.convert("RGBA")
            if reveal_at is not None:
                look.reveal(img, t - reveal_at, spots)
            if deep is not None:            # depth text: the words go behind you / your piece
                live = [c for c in project["captions"] if c.get("behind") and c["start"] <= t < c["end"] and c.get("text", "").strip()]
                if live:
                    from . import depth
                    key = (idx, int((t - tl[idx][0]) * 15))
                    if key not in mask_cache:
                        mask_cache.clear()
                        mask_cache[key] = depth.fast_mask(img)
                    base = img.copy()
                    for c in live:
                        deep.draw(img, base, mask_cache[key], c, t)
            if tl[idx][2].get("hit"):
                s, k = tl[idx][2], t - tl[idx][0]
                u = k / s["dur"]
                z0, z1 = s.get("zoom") or (1.0, 1.0)
                z = max(1.0, z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * min(max(u, 0), 1))))
                kinetic.doodle(img, s, k, z * punch_at(s, u) * kinetic.snap_at(s, k))
            for c in project.get("captions", []):
                if c.get("behind") and deep is not None:
                    continue
                if c["start"] <= t < c["end"] and c.get("text", "").strip():
                    if c.get("fx") and c.get("pos") != "bottom2":
                        moving.draw(img, c, t, total)   # words that land one at a time
                    elif words is not None and c.get("words"):
                        words.draw(img, c, t)           # AI captions: the spoken word lights up
                    else:
                        look.draw_caption(img, c["text"], c.get("pos", "top"), t, c["start"], c["end"], total,
                                          accent=c.get("accent"))
            if project.get("overlays"):
                overlays.draw(img, project["overlays"], t, Path(media_dir).parent / "stickers")
            look.extras(img, t, total)
            if opener.get("bar") and not look.s.get("progress"):          # a thin progress bar: people see it's short and stay to the end
                bd = ImageDraw.Draw(img)
                bd.rounded_rectangle((40, 26, W - 40, 36), radius=5, fill=(255, 255, 255, 70))
                bd.rounded_rectangle((40, 26, 40 + max(10, (W - 80) * t / total), 36), radius=5, fill=(255, 255, 255, 235))
            out = img.convert("RGB")
            if f == 0 and loop_len:
                first = out.copy()
            if loop_len and first is not None and t > total - loop_len:   # seamless loop: ease into frame 1
                w = (t - (total - loop_len)) / loop_len
                out = Image.blend(out, first, 0.5 - 0.5 * math.cos(math.pi * w))
            ff.stdin.write(out.tobytes())
            if progress and f % 15 == 0:
                progress(0.05 + 0.85 * f / n, f"Rendering frame {f}/{n}")
    finally:
        ff.stdin.close()
        ff.wait()
        for s in list(sources.values()) + [x for x in seconds.values() if x]:
            s.close()
    return total


def grab_frame(path, src_t, grade, gains=None):
    """One graded W×H frame of a video at src_t seconds (same look as the export)."""
    info = probe(path)
    vf = [f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H}"]
    tm = tonemap_filter(info)
    if tm:
        vf.append(tm)
    if gains == "auto":
        gains = auto_gains(path, max(0, src_t - 0.5), src_t + 0.5, tm)
    if gains:
        r, g, b = (min(max(x, 0.94), 1.06) for x in gains)
        vf.append(f"colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}")
    vf += [grade, "format=rgb24"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(0, src_t):.3f}", "-i", str(path),
                          "-vf", ",".join(vf), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    if len(raw) < W * H * 3:
        return Image.new("RGB", (W, H), (240, 220, 215))
    return Image.frombytes("RGB", (W, H), raw[:W * H * 3])


def still(project, media_dir, t, stickers=True):
    """The reel's picture at time t, without captions (for covers and thumbnails). RGBA."""
    look = Look(project.get("flavor", "classic"), BUILDER, project.get("style") or {})
    grade = GRADES[look.s["grade"]]
    tl, total = timeline(project)
    if not tl:
        raise ValueError("The timeline is empty: add some clips first.")
    t = min(max(0.0, t), total - 1e-3)
    idx = max(i for i, (a, _, _) in enumerate(tl) if a <= t + 1e-9)
    a, b, s = tl[idx]
    u = (t - a) / max(b - a, 1e-6)

    def pic(shot, path):
        if shot["kind"] == "video":
            return grab_frame(path, shot["in"] + (shot["out"] - shot["in"]) * ramp_pos(shot.get("ramp", "none"), u),
                              grade, shot.get("gains"))
        return PhotoShot(path, shot).frame(0)
    img = apply_zoom(pic(s, Path(media_dir) / s["media"]), s, u)
    lay = s.get("layout") or {}
    p2 = Path(media_dir) / str(lay.get("media2") or "")
    if lay.get("mode") in layouts.MODES and lay.get("media2") and p2.is_file():
        k = kind_of(p2)
        img = layouts.compose(img, pic(layouts.second_shot(s, p2.name, probe(p2) if k == "video" else None), p2),
                              lay, u, look.font(46))
    img = img.convert("RGBA")
    if stickers and project.get("overlays"):
        held = [dict(o, start=t - 5, end=t + 5) for o in project["overlays"] if o.get("start", 0) <= t < o.get("end", 0)]
        overlays.draw(img, held, t, Path(media_dir).parent / "stickers")  # fully shown, not mid-animation
    return img


# ---------------------------------------------------------------- audio


def music_path(project, project_dir=None):
    f = (project.get("music") or {}).get("file")
    if not f:
        return None
    for cand in (Path(f), Path(project_dir or ".") / "music" / f, SOUNDS / f):
        if cand.is_file():
            return cand
    return None


def auto_offset(path, bpm, total, near):
    """Start time in the song so the reel starts on a downbeat near `near` seconds."""
    try:
        import librosa
    except ImportError:
        return float(near or 0)
    beat = 60 / bpm
    y, sr = librosa.load(str(path), sr=22050)
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    times = librosa.times_like(onset, sr=sr)
    end = max(beat, times[-1] - total)
    phases = np.arange(0, beat, 0.005)
    phase = max(phases, key=lambda p: np.interp(np.arange(p, end, beat), times, onset).sum())
    grid = np.arange(phase, end, beat)
    if len(grid) < 4:
        return 0.0
    strength = np.interp(grid, times, onset)
    bar = max(range(4), key=lambda k: strength[k::4].mean())
    downs = grid[bar::4]
    return float(downs[np.argmin(abs(downs - (near or 0)))])


def song_bpm(path):
    try:
        import librosa
        y, sr = librosa.load(str(path), sr=22050, duration=60)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        bpm = float(np.atleast_1d(tempo)[0])
        while bpm > 140:
            bpm /= 2
        while bpm < 60:
            bpm *= 2
        return round(bpm, 1)
    except Exception:
        return None


def voiceover_path(project, project_dir):
    v = project.get("voiceover") or {}
    f = Path(project_dir or ".") / "voiceover" / v.get("file", "") if v.get("file") else None
    return f if f and f.is_file() else None


def ensure_sfx(theme):
    pop, rev, cmd = SFX_THEMES.get(theme, SFX_THEMES["squish"])
    if not (SOUNDS / pop).exists() or not (SOUNDS / rev).exists():
        subprocess.run([sys.executable, str(BUILDER / cmd[0]), *cmd[1:]], cwd=str(BUILDER), check=True)
    return SOUNDS / pop, SOUNDS / rev


def _atempo(speed):
    parts = []
    while speed > 2.0:
        parts.append("atempo=2.0")
        speed /= 2.0
    while speed < 0.5:
        parts.append("atempo=0.5")
        speed /= 0.5
    parts.append(f"atempo={speed:.4f}")
    return ",".join(parts)


def mix_audio(project, media_dir, out_wav, total, with_music=True, project_dir=None):
    tl, _ = timeline(project)
    sfx = project.get("sfx") or {}
    inputs, chains, labels = [], [], []
    events = (project.get("_ideas") or {}).get("events") or []

    def add_input(path, extra=()):
        inputs.extend([*extra, "-i", str(path)])
        return len(inputs) // 2 - 1 if not extra else None

    k = 0
    fade_out = 0.4 if project.get("loop") else 1.2   # a looping reel shouldn't dip to silence before it replays
    music = music_path(project, project_dir) if with_music else None
    if music:
        m = project["music"]
        off = m.get("offset", "auto")
        if off == "auto":
            off = m.get("resolved")
            if off is None:
                off = auto_offset(music, project.get("bpm", 88), total, m.get("near", 0))
                m["resolved"] = off
        duck = 0.45 if voiceover_path(project, project_dir) else 1.0   # keep your voice on top
        if project.get("talk"):
            duck = min(duck, 0.28)
        inputs += ["-i", str(music)]
        # the lights go off: the music drops out for a beat, then comes back, so the glow lands
        bt = min(0.6, 60.0 / float(project.get("bpm") or 88))     # a beat, but never a long gap
        dips = "".join(f",volume='if(between(t,{e['t']:.3f},{e['t'] + bt:.3f}),0.15,"
                       f"if(between(t,{e['t'] + bt:.3f},{e['t'] + bt + 0.35:.3f}),0.15+0.85*(t-{e['t'] + bt:.3f})/0.35,1))'"
                       f":eval=frame" for e in events if e.get("dip"))
        chains.append(f"[{k}]atrim={off:.3f}:{off + total:.3f},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d=0.05,afade=t=out:st={max(0, total - fade_out):.3f}:d={fade_out:.2f},"
                      f"volume={m.get('volume', 0.85) * duck:.3f}{dips}[m]")
        labels.append("[m]")
        k += 1
    vo = voiceover_path(project, project_dir)
    if vo:
        v = project["voiceover"]
        ms = int(float(v.get("start", 0)) * 1000)
        inputs += ["-i", str(vo)]
        chains.append(f"[{k}]aformat=channel_layouts=stereo,highpass=f=80,"
                      f"acompressor=threshold=0.1:ratio=3:attack=5:release=120,"
                      f"volume={float(v.get('volume', 1.0)) * 1.4:.3f},adelay={ms}|{ms}[vo]")
        labels.append("[vo]")
        k += 1
    # the clips' own sound (clay squishes, brush taps), only where it isn't sped up into mush
    clay = float(project.get("clay_audio", 0) or 0)
    if clay > 0:
        for i, (a, b, s) in enumerate(tl):
            if s["kind"] != "video" or s.get("mute"):
                continue
            p = Path(media_dir) / s["media"]
            info = probe(p)
            sp = shot_speed(s)
            if not info["has_audio"] or sp > CLAY_AUDIO_MAX_SPEED:
                continue
            inputs += ["-ss", f"{s['in']:.3f}", "-t", f"{s['out'] - s['in'] + 0.1:.3f}", "-i", str(p)]
            ms = int(a * 1000)
            d = b - a
            chains.append(f"[{k}:a]aformat=channel_layouts=stereo,{_atempo(sp)},atrim=0:{d:.3f},"
                          f"afade=t=in:d=0.08,afade=t=out:st={max(0, d - 0.12):.3f}:d=0.12,"
                          + ("highpass=f=80,acompressor=threshold=0.08:ratio=3:attack=5:release=150,volume=1.9,"
                             if s.get("talk") else f"highpass=f=90,volume={clay * 1.6:.3f},")
                          + f"adelay={ms}|{ms}[c{i}]")
            labels.append(f"[c{i}]")
            k += 1
    if sfx.get("theme") and sfx.get("theme") != "none":
        pop, rev = ensure_sfx(sfx["theme"])
        vol = float(sfx.get("volume", 0.55))
        cuts = [a for (a, b, s) in tl[1:-1]] if len(tl) > 2 else []
        cuts = [c for c in cuts if all(abs(c - e["t"]) > 0.2 for e in events
                                        if not e.get("mine") and "_typing" not in e["sound"])]   # a moment's own sound wins
        if sfx.get("cuts", True) and cuts:
            inputs += ["-i", str(pop)]
            chains.append(f"[{k}]asplit={len(cuts)}" + "".join(f"[p{i}]" for i in range(len(cuts))))
            for i, t0 in enumerate(cuts):
                ms = int(t0 * 1000)
                chains.append(f"[p{i}]adelay={ms}|{ms},volume={vol:.3f}[pd{i}]")
                labels.append(f"[pd{i}]")
            k += 1
        if (project.get("opener") or {}).get("hit"):      # a sound right on the first frame
            inputs += ["-i", str(rev)]
            chains.append(f"[{k}]volume={min(1, vol * 1.2):.3f}[hit]")
            labels.append("[hit]")
            k += 1
        if sfx.get("reveal", True) and len(tl) > 1:
            inputs += ["-i", str(rev)]
            at = tl[-1][0]
            for e in events:        # the lights go off right at the reveal: click, a beat of quiet, then the sparkle
                if e.get("dip") and abs(e["t"] - at) < 0.4:
                    at = e["t"] + min(0.6, 60.0 / float(project.get("bpm") or 88))
            ms = int(at * 1000)
            chains.append(f"[{k}]adelay={ms}|{ms},volume={min(1, vol * 1.45):.3f}[sp]")
            labels.append("[sp]")
            k += 1
    for n, e in enumerate(events):          # light switch, UV lamp…: right on the frame it happens
        if not Path(e["sound"]).is_file():
            continue
        inputs += ["-i", str(e["sound"])]
        ms = int(e["t"] * 1000)
        chains.append(f"[{k}]aformat=channel_layouts=stereo,adelay={ms}|{ms},volume={float(e.get('volume', 0.8)):.3f}[ev{n}]")
        labels.append(f"[ev{n}]")
        k += 1
    if not labels:
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=44100:cl=stereo", "-t", f"{total:.3f}", str(out_wav)], check=True)
        return
    chains.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
                  f"atrim=0:{total:.3f},alimiter=limit=0.8:attack=1:release=50:level=0,"
                  f"apad=whole_dur={total:.3f}[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *inputs, "-filter_complex", ";".join(chains),
                    "-map", "[out]", "-ar", "44100", "-c:a", "pcm_s16le", str(out_wav)], check=True)


# ---------------------------------------------------------------- export


LOUDNESS = -14.0      # what Instagram, TikTok and YouTube aim for (LUFS); louder gets turned down, quieter up


def loudness_filter(wav):
    """Measure the mix, then one even volume change to the apps' level (no squashing), with a safe peak."""
    import json as _json
    err = subprocess.run(["ffmpeg", "-v", "info", "-nostdin", "-i", str(wav), "-af",
                          f"loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    try:
        m = _json.loads(err[err.rindex("{"):err.rindex("}") + 1])
        if float(m["input_i"]) < -60:            # silence: nothing to level
            return None
        return (f"loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11:linear=true:measured_I={m['input_i']}:"
                f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
                f"offset={m['target_offset']},aresample=44100")
    except (ValueError, KeyError):
        return None


def render(project, media_dir, out_dir, progress=None, project_dir=None, name="reel", draft=False):
    """draft=True: a quick version for the final check to watch (no smooth slow-mo, fast encoding, one mix)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    progress = progress or (lambda f, m: None)
    progress(0.02, "Starting")
    video = out_dir / "_video.mp4"
    total = render_video(project, media_dir, video, progress, draft=draft)
    try:                     # watch the picture for moments that deserve their own sound (lights off, UV lamp…)
        from . import moments
        progress(0.88, "Listening for moments that need a sound")
        tl, _ = timeline(project)
        project["_ideas"] = moments.plan(project, video, [a for (a, b, s) in tl[1:]], tl)
    except Exception as e:
        print("moments:", e)
        project["_ideas"] = dict(events=[], notes=[])
    results = []
    variants = [("music", True), ("sfx-only", False)] if music_path(project, project_dir) else [("sfx-only", False)]
    if draft:
        variants = variants[:1]
    for i, (label, with_music) in enumerate(variants):
        progress(0.9 + 0.05 * i, f"Mixing audio ({label})")
        wav = out_dir / "_audio.wav"
        mix_audio(project, media_dir, wav, total, with_music, project_dir)
        out = out_dir / f"{name}-{label}.mp4"
        level = loudness_filter(wav) if project.get("loudness", True) is not False else None
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(video), "-i", str(wav),
                        *(["-af", level] if level else []),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                        str(out)], check=True)
        results.append(out)
        wav.unlink(missing_ok=True)
    video.unlink(missing_ok=True)
    for f in out_dir.glob("_*.wav"):        # typing tracks made for this export
        f.unlink(missing_ok=True)
    progress(1.0, "Done")
    return results


if __name__ == "__main__":  # python3 -m studio.engine PROJECT.json MEDIA_DIR OUT_DIR
    proj = json.load(open(sys.argv[1]))
    for p in render(proj, sys.argv[2], sys.argv[3], lambda f, m: print(f"{f:5.0%} {m}", flush=True)):
        print(p)
