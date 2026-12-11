"""Media import: preview proxies, thumbnails, and automatic best-moment picking."""
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from .engine import kind_of, probe, tonemap_filter

PROXY_H = 960


def make_proxy(src, dst):
    """A small, fast-seeking SDR copy for the browser preview (keeps the clip's own sound)."""
    info = probe(src)
    tm = tonemap_filter(info)
    vf = f"scale=-2:{PROXY_H}:flags=bicubic" + (f",{tm}" if tm else "") + ",format=yuv420p"
    if info["width"] > info["height"]:
        vf = f"scale={PROXY_H}:-2:flags=bicubic" + (f",{tm}" if tm else "") + ",format=yuv420p"
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-vf", vf, "-r", "30",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-g", "8", "-keyint_min", "8",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    # iPhones add a spatial-audio track ffmpeg can't decode: keep the picture and the normal audio only
    cmd += ["-map", "0:v:0", "-map", "0:a:0", "-c:a", "aac", "-b:a", "96k"] if info["has_audio"] else ["-an"]
    subprocess.run(cmd + [str(dst)], check=True)


def make_photo_proxy(src, dst):
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((PROXY_H, PROXY_H * 2))
    im.save(dst, quality=88)


def filmstrip(src, dst, n=12):
    """n thumbnails across the clip in one strip (for the timeline and media bin)."""
    info = probe(src)
    dur = max(info["duration"], 0.1)
    tiles = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        png = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t:.3f}", "-i", str(src),
                              "-vf", "scale=90:160:force_original_aspect_ratio=increase,crop=90:160",
                              "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                             capture_output=True).stdout
        try:
            tiles.append(Image.open(io.BytesIO(png)).convert("RGB"))
        except Exception:
            tiles.append(Image.new("RGB", (90, 160), (60, 50, 55)))
    strip = Image.new("RGB", (90 * n, 160))
    for i, t in enumerate(tiles):
        strip.paste(t, (90 * i, 0))
    strip.save(dst, quality=80)


def sample_frames(src, fps=2.0, size=(72, 128)):
    """Small gray frames at `fps` for scoring."""
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(src), "-vf",
                          f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w).astype(np.float32)


def highlights(src, window=4.0, top=8, fps=2.0, stats=None):
    """Best moments of a clip: steady, sharp, bright enough, with hands actively working (not frozen,
    not chaos, not blurry or dark). Returns [(start, end, score 0..1)], best first, non-overlapping.
    If `stats` is a dict, it's filled with numbers used to spot the finished-piece shot."""
    fr = sample_frames(src, fps)
    if len(fr) < 3:
        d = probe(src)["duration"]
        return [(0.0, min(d, window), 0.5)]
    motion = np.concatenate([[0], np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))])
    lap = np.abs(fr[:, :-2, 1:-1] + fr[:, 2:, 1:-1] + fr[:, 1:-1, :-2] + fr[:, 1:-1, 2:] - 4 * fr[:, 1:-1, 1:-1])
    sharp = lap.mean(axis=(1, 2))
    # the middle of the frame should be detailed (the piece), not blank desk
    center = fr[:, 32:96, 18:54]
    detail = center.std(axis=(1, 2))
    m_lo, m_hi = np.percentile(motion, 30), np.percentile(motion, 92)
    m_target = (m_lo + m_hi) / 2
    m_score = np.exp(-((motion - m_target) / max(m_hi - m_lo, 1e-3)) ** 2)   # moderate motion is best
    m_score[motion > np.percentile(motion, 97)] *= 0.3                       # camera bumps, big hand swipes
    s_score = (sharp - sharp.min()) / max(np.ptp(sharp), 1e-3)
    d_score = (detail - detail.min()) / max(np.ptp(detail), 1e-3)
    score = 0.45 * m_score + 0.35 * s_score + 0.2 * d_score
    luma = fr.mean(axis=(1, 2))
    score *= np.clip((luma - 25) / 45, 0.15, 1.0)                  # too dark: lights off, hand over the lens
    score *= np.clip(0.35 + sharp / max(np.percentile(sharp, 75), 1e-3), 0.3, 1.0)   # blurry / out of focus
    if stats is not None:
        n = len(fr)
        tail = slice(int(n * 0.7), n)
        stats.update(motion=round(float(motion[1:].mean()), 3), tail_motion=round(float(motion[tail].mean()), 3),
                     detail=round(float(detail.mean()), 3), sharp=round(float(sharp.mean()), 3),
                     tail_detail=round(float(detail[tail].mean()), 3), brightness=round(float(luma.mean()), 1),
                     dark=round(float((luma < 40).mean()), 3))
    k = max(1, int(window * fps))
    win = np.convolve(score, np.ones(k) / k, mode="valid")
    picks, used = [], np.zeros(len(win), bool)
    for i in np.argsort(-win):
        if used[i]:
            continue
        picks.append((round(i / fps, 2), round((i + k) / fps, 2), float(win[i])))
        used[max(0, i - k): i + k] = True
        if len(picks) >= top:
            break
    best = max(p[2] for p in picks) or 1
    return [(a, b, round(s / best, 3)) for a, b, s in picks]


def import_media(src, project_dir):
    """Probe, proxy, filmstrip and score one file. Returns its media entry."""
    src = Path(src)
    kind = kind_of(src)
    pdir = Path(project_dir)
    (pdir / "proxies").mkdir(parents=True, exist_ok=True)
    (pdir / "thumbs").mkdir(parents=True, exist_ok=True)
    entry = dict(name=src.name, kind=kind)
    if kind == "video":
        info = probe(src)
        entry.update(duration=round(info["duration"], 3), width=info["width"], height=info["height"],
                     fps=info["fps"], hdr=bool(tonemap_filter(info)), has_audio=info["has_audio"])
        proxy = pdir / "proxies" / (src.stem + ".mp4")
        if not proxy.exists():
            make_proxy(src, proxy)
        strip = pdir / "thumbs" / (src.stem + ".jpg")
        if not strip.exists():
            filmstrip(proxy, strip)
        stats = {}
        entry["highlights"] = highlights(proxy, stats=stats)
        entry["stats"] = stats
    elif kind == "photo":
        proxy = pdir / "proxies" / (src.stem + ".jpg")
        if not proxy.exists():
            make_photo_proxy(src, proxy)
        im = Image.open(proxy)
        entry.update(duration=0, width=im.width, height=im.height, highlights=[])
        im.copy().resize((90, 160)).save(pdir / "thumbs" / (src.stem + ".jpg"))
    entry["proxy"] = proxy.name
    entry["thumb"] = src.stem + ".jpg"
    return entry
