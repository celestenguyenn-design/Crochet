"""Trends: what's working right now, and copying a reel's format.

- Trending Shorts in your niche: YouTube's official Data API (free; needs your own API key, pasted
  once in the Trends tab). Ranked by views per day over the last two weeks. Refreshes every 6 hours.
- Trending sounds and hashtags: links to TikTok Creative Center (TikTok's own trend pages).
- Trend formats: proven short-form structures you can apply to your reel in one click.
- Copy a reel: drop in a screen recording of any reel; Reel Studio measures its cut rhythm,
  length and tempo (and what was said) and re-times your reel to match.
Instagram and TikTok don't offer a public way to list trending reels, so those stay links.
"""
import json
import subprocess
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .engine import probe

LINKS = [
    ("TikTok trending sounds", "https://ads.tiktok.com/business/creativecenter/inspiration/popular/music/pc/en"),
    ("TikTok trending hashtags", "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en"),
    ("TikTok top videos", "https://ads.tiktok.com/business/creativecenter/inspiration/popular/pc/en"),
    ("YouTube Shorts: polymer clay", "https://www.youtube.com/results?search_query=polymer+clay+%23shorts&sp=CAMSAhAB"),
    ("YouTube Shorts: crochet", "https://www.youtube.com/results?search_query=crochet+%23shorts&sp=CAMSAhAB"),
]
IG_TIP = "Instagram: start a reel → Audio. Songs with a ↗ arrow are trending right now."

# Proven short-form formats. "ops" are normal edits (studio/project.py).
FORMATS = {
    "end-first": dict(
        name="Finished piece first", why="Show the cute result in the first second, then rewind to how it started. Viewers stay to see it come together.",
        ops=[{"op": "caption_for_shot", "index": 0, "text": "wait till you see how it's made"},
             {"op": "caption_for_shot", "index": 1, "text": "it started as this…"}]),
    "asmr": dict(
        name="Satisfying ASMR", why="Real sounds, slow steps, soft or no music. Clay squishes and brush taps keep people watching and rewatching.",
        ops=[{"op": "auto_edit", "pace": "asmr"}, {"op": "set_clay_audio", "level": 1.0},
             {"op": "set_music", "volume": 0.35}, {"op": "set_flavor", "name": "airy"},
             {"op": "caption_for_shot", "index": 0, "text": "sound on"}]),
    "speedrun": dict(
        name="Speedrun", why="A progress bar and a ticking pace make people watch to the end. Great for longer makes.",
        ops=[{"op": "auto_edit", "pace": "snappy"}, {"op": "set_flavor", "name": "journal"},
             {"op": "caption_for_shot", "index": 0, "text": "making this in 30 seconds"}]),
    "pov": dict(
        name="POV", why="A relatable first line in the viewer's shoes. Easy to share.",
        ops=[{"op": "set_flavor", "name": "marshmallow"},
             {"op": "caption_for_shot", "index": 0, "text": "pov: you ordered a tiny handmade friend"}]),
    "question": dict(
        name="Ask a question", why="End with a question so people comment, which tells the app to show it to more people.",
        ops=[{"op": "caption_for_shot", "index": -1, "pos": "bottom", "text": "keep it or gift it?"}]),
    "small-biz": dict(
        name="Packing an order", why="Small-business order packing is a long-running favorite; people love seeing where their order comes from.",
        ops=[{"op": "set_flavor", "name": "sticker"}, {"op": "set_clay_audio", "level": 0.8},
             {"op": "caption_for_shot", "index": 0, "text": "packing an order with me"},
             {"op": "caption_for_shot", "index": -1, "pos": "bottom", "text": "thank you for supporting small shops!"}]),
    "before-after": dict(
        name="Before → after", why="A two-beat contrast: the plain start, then the finished piece. Very fast, very loopable.",
        ops=[{"op": "caption_for_shot", "index": 1, "text": "before"},
             {"op": "caption_for_shot", "index": -1, "pos": "bottom", "text": "after"}]),
}

# ---------------------------------------------------------------- settings + YouTube


def settings_path(data):
    return Path(data) / "_settings.json"


def load_settings(data):
    f = settings_path(data)
    s = json.loads(f.read_text()) if f.exists() else {}
    s.setdefault("keywords", ["polymer clay", "clay charm", "crochet amigurumi", "crochet plushie"])
    return s


def save_settings(data, s):
    settings_path(data).write_text(json.dumps(s, indent=1))


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "reel-studio"}), timeout=20) as r:
        return json.load(r)


def _iso_dur(s):
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def youtube_trending(data, refresh=False, days=14):
    s = load_settings(data)
    key = s.get("youtube_key")
    if not key:
        return dict(items=[], need_key=True)
    cache = Path(data) / "_trends_cache.json"
    if cache.exists() and not refresh:
        c = json.loads(cache.read_text())
        if time.time() - c.get("at", 0) < 6 * 3600 and c.get("keywords") == s["keywords"]:
            return c
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = {}
    for kw in s["keywords"][:6]:
        q = urllib.parse.urlencode(dict(part="snippet", type="video", videoDuration="short", order="viewCount",
                                        publishedAfter=after, q=f"{kw} #shorts", maxResults=15, key=key))
        for it in _get(f"https://www.googleapis.com/youtube/v3/search?{q}").get("items", []):
            ids.setdefault(it["id"]["videoId"], kw)
    items = []
    idl = list(ids)
    for i in range(0, len(idl), 50):
        q = urllib.parse.urlencode(dict(part="snippet,statistics,contentDetails", id=",".join(idl[i:i + 50]), key=key))
        for v in _get(f"https://www.googleapis.com/youtube/v3/videos?{q}").get("items", []):
            dur = _iso_dur(v["contentDetails"].get("duration"))
            if dur > 180:
                continue
            pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            age = max(0.5, (datetime.now(timezone.utc) - pub).total_seconds() / 86400)
            views = int(v["statistics"].get("viewCount", 0))
            thumbs = v["snippet"].get("thumbnails", {})
            items.append(dict(id=v["id"], title=v["snippet"]["title"], channel=v["snippet"]["channelTitle"],
                              views=views, likes=int(v["statistics"].get("likeCount", 0)), days=round(age, 1),
                              per_day=int(views / age), duration=dur, keyword=ids[v["id"]],
                              thumb=(thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url"),
                              url=f"https://www.youtube.com/shorts/{v['id']}"))
    items.sort(key=lambda x: -x["per_day"])
    out = dict(items=items[:40], at=time.time(), keywords=s["keywords"])
    cache.write_text(json.dumps(out))
    return out


# ---------------------------------------------------------------- copy a reel's format


def analyze_reference(path, cache_dir=None, prog=None):
    prog = prog or (lambda f, m: None)
    info = probe(path)
    dur = info["duration"]
    prog(0.1, "Finding the cuts…")
    shots = find_shots(path, dur)
    bpm = None
    if info["has_audio"]:
        prog(0.4, "Listening for the tempo…")
        from .engine import song_bpm
        bpm = song_bpm(path)
    speech = []
    if info["has_audio"] and cache_dir:
        try:
            from . import speech as sp
            if sp.available():
                prog(0.6, "Listening for words…")
                speech = sp.chunk(sp.transcribe(path, cache_dir))
        except Exception:
            speech = []
    prog(1.0, "Done")
    avg = sum(shots) / len(shots) if shots else dur
    return dict(name=Path(path).name, duration=round(dur, 2), shots=shots, cuts=len(shots), avg_shot=round(avg, 2),
                bpm=bpm, speech=speech[:30],
                summary=(f"{dur:.0f}s long, {len(shots)} shots, about {avg:.1f}s each"
                         + (f", ~{bpm:.0f} BPM" if bpm else "")
                         + (", talking/voiceover" if speech else "")))


def _color_frames(path, fps, w=48, h=86):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vf",
                          f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)


def find_shots(path, dur, fps=10.0):
    """Shot lengths, from jumps in the frame's colors (hand movement barely changes them; a cut does).
    The caption areas at the top and bottom are ignored so text popping in isn't counted."""
    import numpy as np
    fr = _color_frames(path, fps)
    if len(fr) < 6:
        return [round(dur, 2)]
    band = fr[:, 16:62] // 64
    idx = band[..., 0].astype(int) * 16 + band[..., 1] * 4 + band[..., 2]
    hist = np.stack([np.bincount(x.ravel(), minlength=64) for x in idx]).astype(float)
    hist /= hist.sum(1, keepdims=True)
    d = np.zeros(len(hist))
    d[1:] = np.abs(hist[1:] - hist[:-1]).sum(1)
    thresh = max(np.median(d) * 5, 0.45)
    win = int(fps * 0.4)
    cuts, last = [], -1e9
    for i in range(1, len(d)):
        if d[i] >= thresh and d[i] >= d[max(1, i - win):i + win + 1].max():
            t = (i - 0.5) / fps
            if t - last > 0.6 and 0.3 < t < dur - 0.3:
                cuts.append(t)
                last = t
    bounds = [0.0] + cuts + [dur]
    return [round(b - a, 2) for a, b in zip(bounds, bounds[1:]) if b - a > 0.15]


def format_ops(p, ref):
    """Edits that give your reel the reference's rhythm: same length, same shot pattern, same tempo."""
    ops = []
    if len(ref.get("shots") or []) < 2:
        return ops + ([{"op": "set_bpm", "bpm": ref["bpm"]}] if ref.get("bpm") else [])
    if ref.get("bpm"):
        ops.append({"op": "set_bpm", "bpm": ref["bpm"]})
    lengths = ref["shots"] or [ref["duration"]]
    n = len(p["shots"])
    if n:
        if n >= 2:
            body = lengths[:-1] if len(lengths) > 1 else lengths
            for i in range(n - 1):
                sh = p["shots"][i]
                keep = {"speed": (sh["out"] - sh["in"]) / sh["dur"]} if sh["kind"] == "video" else {}
                ops.append({"op": "set_shot", "index": i, "seconds": max(0.4, body[i % len(body)]), **keep})
            rest = max(2.0, ref["duration"] - sum(body[i % len(body)] for i in range(n - 1)))
            ops.append({"op": "set_shot", "index": n - 1, "seconds": min(rest, max(lengths[-1], 2.5))})
        else:
            ops.append({"op": "set_shot", "index": 0, "seconds": ref["duration"]})
    return ops


def example_links(q):
    """Searches that work without any key, sorted by views where the site allows it."""
    e = urllib.parse.quote_plus
    return [("YouTube Shorts (most viewed)", f"https://www.youtube.com/results?search_query={e(q + ' #shorts')}&sp=CAM%253D"),
            ("TikTok", f"https://www.tiktok.com/search/video?q={e(q)}"),
            ("Pinterest", f"https://www.pinterest.com/search/videos/?q={e(q)}")]


def examples(data, q, n=8):
    """The most-viewed short videos for a search: real reels to learn a format or a shot from."""
    q = " ".join((q or "").split())[:80]
    out = dict(q=q, links=example_links(q), items=[])
    key = load_settings(data).get("youtube_key")
    if not key or not q:
        out["need_key"] = not key
        return out
    cache_f = Path(data) / "_examples_cache.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    hit = cache.get("v4:" + q.lower())
    if hit and time.time() - hit["at"] < 7 * 86400:
        out["items"] = hit["items"][:n]
        return out
    # YouTube's "relevance" keeps it on topic; then the most-viewed of those come first
    s = urllib.parse.urlencode(dict(part="snippet", type="video", videoDuration="short", order="relevance",
                                    videoEmbeddable="true", q=f"{q} #shorts", maxResults=25, key=key))
    ids = [it["id"]["videoId"] for it in _get(f"https://www.googleapis.com/youtube/v3/search?{s}").get("items", [])]
    items = []
    if ids:
        v = urllib.parse.urlencode(dict(part="snippet,statistics,contentDetails", id=",".join(ids), key=key))
        for it in _get(f"https://www.googleapis.com/youtube/v3/videos?{v}").get("items", []):
            dur = _iso_dur(it["contentDetails"].get("duration"))
            if not dur or dur > 180:
                continue
            th = it["snippet"].get("thumbnails", {})
            items.append(dict(id=it["id"], title=it["snippet"]["title"], channel=it["snippet"]["channelTitle"],
                              views=int(it["statistics"].get("viewCount", 0)), duration=dur,
                              _desc=it["snippet"].get("description", "")[:300],
                              thumb=(th.get("high") or th.get("medium") or th.get("default") or {}).get("url"),
                              url=f"https://www.youtube.com/shorts/{it['id']}"))
    # on topic first (how many of the step's words are in the title/description), then most views
    import math, re as _re
    generic = {"crochet", "polymer", "clay", "the", "a", "an", "for", "with", "your", "you", "i", "my", "of", "to",
               "and", "small", "business", "shorts", "close", "up"}
    words = [w for w in _re.findall(r"[a-z']+", q.lower()) if w not in generic]
    craft = (["crochet", "yarn", "amigurumi", "knit", "plush"] if _re.search(r"crochet|yarn|amigurumi|plush", q.lower())
             else ["clay", "sculpt", "charm"] if "clay" in q.lower() else [])
    def fit(x):
        text = (x["title"] + " " + x.pop("_desc", "")).lower()
        hits = sum(1 for w in words if w[:5] in text)
        on_craft = not craft or any(c in text for c in craft)
        return hits / max(1, len(words)) - (0 if on_craft else 2)
    for x in items:
        x["fit"] = round(fit(x), 2)
    items.sort(key=lambda x: -(x["fit"] * 3 + math.log10(x["views"] + 10)))
    cache = {k: v for k, v in cache.items() if k.startswith("v4:")}
    cache["v4:" + q.lower()] = dict(at=time.time(), items=items)
    cache_f.write_text(json.dumps(cache))
    out["items"] = items[:n]
    return out
