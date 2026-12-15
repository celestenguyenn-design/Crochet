"""Talking videos (face to camera, or your voice over your hands): edited like the big creators do.

- the pauses and "um"s are cut out (jump cuts), so it never drags
- every other cut zooms in a little on you, so the picture keeps changing while you talk
- your words become the AI captions (word by word), music sits quietly under your voice
"""
import re
import uuid

from . import speech

FILLERS = {"um", "uh", "uhm", "erm", "hmm", "mm", "ah", "eh"}
GAP = 0.38          # a pause longer than this gets cut
PAD_IN, PAD_OUT = 0.06, 0.14


def words_of(media_dir, cache_dir, m):
    if m.get("kind") != "video":
        return []
    try:
        return speech.transcribe(media_dir / m["name"], cache_dir)
    except Exception:
        return []


def is_talking(m, words):
    """Mostly someone speaking (not a couple of stray words over yarn sounds)."""
    dur = float(m.get("duration") or 0)
    if dur < 3 or len(words) < 6:
        return False
    spoken = sum(w["b"] - w["a"] for w in words)
    return spoken / dur > 0.3


def segments(words, dur):
    """Speech pieces with the pauses and fillers taken out: [(in, out, [words])]."""
    out, cur = [], []
    for w in words:
        clean = re.sub(r"[^a-z]", "", w["w"].lower())
        if clean in FILLERS:
            if cur:
                out.append(cur)
            cur = []
            continue
        if cur and w["a"] - cur[-1]["b"] > GAP:
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    segs = []
    for c in out:
        a = max(0.0, c[0]["a"] - PAD_IN)
        b = min(dur - 0.02, c[-1]["b"] + PAD_OUT)
        if b - a >= 0.25:
            segs.append((round(a, 3), round(b, 3), c))
    # tiny pieces read as glitches: glue them to the one before
    merged = []
    for s in segs:
        if merged and (s[1] - s[0] < 0.6) and s[0] - merged[-1][1] < 0.8:
            a, _, ws = merged[-1]
            merged[-1] = (a, s[1], ws + s[2])
        else:
            merged.append(s)
    return merged


def edit(p, media_dir, cache_dir, talking, focus=None, max_len=58.0):
    """Rebuild the timeline from the talking clips (in order). Other clips: the finished piece goes last,
    the rest are dropped in between as short cutaways while the voice-less moments would be."""
    shots = []
    n = 0
    t = 0.0
    for m, words in talking:
        for a, b, ws in segments(words, float(m["duration"])):
            if t + (b - a) > max_len:
                break
            close = n % 2 == 1          # every other cut: a little closer
            fx, fy = (focus or {}).get(m["name"]) or (0.5, 0.42)
            shots.append(dict(id=uuid.uuid4().hex[:8], media=m["name"], kind="video", **{"in": a, "out": b},
                              dur=round(b - a, 3), ramp="none", zoom=[1.14, 1.14] if close else [1.0, 1.03],
                              focus=[fx, fy], talk=True, mute=False, gains=None))
            t += b - a
            n += 1
    if not shots:
        return False
    names = {m["name"] for m, _ in talking}
    others = [m for m in sorted(p["media"], key=lambda m: m["name"]) if m["name"] not in names
              and not str(m["name"]).startswith(("alive-", "studio-"))]
    if others:      # the piece itself closes the reel (no voice there, the music comes up)
        fin = others[-1]
        if fin["kind"] == "video":
            hl = (fin.get("highlights") or [[0, min(3.0, fin["duration"])]])[0]
            a, b = float(hl[0]), min(float(hl[0]) + 3.0, float(fin["duration"]) - 0.05)
            shots.append(dict(id=uuid.uuid4().hex[:8], media=fin["name"], kind="video", **{"in": a, "out": b},
                              dur=round(b - a, 3), ramp="none", zoom=[1.0, 1.06], focus=[0.5, 0.5], mute=True, gains=None))
        else:
            shots.append(dict(id=uuid.uuid4().hex[:8], media=fin["name"], kind="photo", **{"in": 0, "out": 0},
                              dur=2.6, ramp="none", zoom=[1.0, 1.1], focus=[0.5, 0.5], gains=None))
    p["shots"] = shots
    p["talk"] = True
    p["clay_audio"] = 1.0
    p["captions"] = [c for c in p["captions"] if c.get("pos") in ("top",) and c.get("start", 0) < 0.5]
    p["music"]["volume"] = min(p["music"].get("volume", 0.8), 0.55)
    return True
