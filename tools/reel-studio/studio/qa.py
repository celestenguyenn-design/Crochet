"""The final check: before a reel is shown to you, Reel Studio watches the finished video itself.

It looks at every step of the export (not just the plan): dark, blurry or frozen moments, steps that
flash by too fast, cuts that miss the beat, a step that shows setup instead of the work (with the
clip-reading AI, if it's set up), captions that vanish before you can read them, music that goes
silent or distorts, and sound and picture that end at different times.
What it can fix, it fixes; then the reel is made again and checked a second time.
"""
import json
import re
import subprocess

import numpy as np

from .engine import FPS
from .project import beat, link_captions, retime_captions

SW, SH, SFPS = 108, 192, 10          # how the check watches the export: small, 10 frames a second


def _frames(video):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(video), "-vf",
                          f"fps={SFPS},scale={SW}:{SH},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    n = len(raw) // (SW * SH)
    return np.frombuffer(raw[:n * SW * SH], np.uint8).reshape(n, SH, SW).astype(np.float32)


def _sharpness(f):
    lap = f[1:-1, 1:-1] * 4 - f[:-2, 1:-1] - f[2:, 1:-1] - f[1:-1, :-2] - f[1:-1, 2:]
    return float(lap.var())


def _duration(video, stream):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
                          "stream=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout
    try:
        return float(out.strip().splitlines()[0])
    except (ValueError, IndexError):
        return None


def _audio(video, total):
    err = subprocess.run(["ffmpeg", "-v", "info", "-nostdin", "-i", str(video), "-af",
                          "silencedetect=noise=-50dB:d=0.4,volumedetect", "-vn", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    peak = re.search(r"max_volume: (-?[\d.]+) dB", err)
    gaps = [(float(a), float(b)) for a, b in re.findall(r"silence_start: (-?[\d.]+).*?silence_end: ([\d.]+)", err, re.S)]
    # silence in the first half second or the last second is a soft start or ending, not a gap
    gaps = [(a, b) for a, b in gaps if a > 0.5 and b < total - 1.0]
    return (float(peak.group(1)) if peak else None), gaps


def _starts(p):
    t, out = 0.0, []
    for s in p["shots"]:
        out.append(t)
        t += s["dur"]
    return out


def _fast_template(p):
    return bool(p.get("template_style") or p.get("fast"))


def inspect(p, video, project_dir=None, craft="crochet"):
    """Watch the exported reel. Returns a list of findings:
    dict(id, step, ok, label, detail, fix) where fix is a small instruction fix() understands (or None)."""
    found, shots, st = [], p["shots"], _starts(p)
    total = sum(s["dur"] for s in shots)
    fr = _frames(video)
    if not len(fr):
        return [dict(id="render", step=None, ok=False, label="The video couldn't be read", detail="", fix=None)]
    bright = fr.mean(axis=(1, 2))
    sharp = np.array([_sharpness(f) for f in fr])
    diff = np.r_[99.0, np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))]
    ref = float(np.median(sharp)) or 1.0
    bt = beat(p)
    for i, s in enumerate(shots):
        role = "the hook" if i == 0 else "the reveal" if i == len(shots) - 1 else f"step {i}"
        a, b = int(st[i] * SFPS) + 1, int((st[i] + s["dur"]) * SFPS) - 1      # skip the transition frames
        seg = slice(max(0, a), max(a + 1, min(len(fr), b)))
        if s.get("kind") == "video":
            if bright[seg].size and float(np.median(bright[seg])) < 38:
                found.append(dict(id="dark", step=i, ok=False, label=f"{role.capitalize()} is too dark",
                                  detail="Brightened it.", fix=dict(op="brighten", step=i)))
            if sharp[seg].size and float(np.median(sharp[seg])) < 0.3 * ref:
                found.append(dict(id="blurry", step=i, ok=False, label=f"{role.capitalize()} is blurry",
                                  detail="Moved it to a sharper part of the clip.", fix=dict(op="next_moment", step=i)))
            # frozen: the picture doesn't change for over half a second inside a video step
            still = run = 0
            for d in diff[seg]:
                run = run + 1 if d < 0.15 else 0
                still = max(still, run)
            if still >= 6 and (s["out"] - s["in"]) / s["dur"] > 0.05:
                found.append(dict(id="frozen", step=i, ok=False, label=f"{role.capitalize()} freezes for a moment",
                                  detail="Moved it to a part of the clip where something happens.",
                                  fix=dict(op="next_moment", step=i)))
        # too fast to see what happens (your Chikorita note: "the second clip goes too fast")
        if 0 < i < len(shots) - 1 and s["dur"] < 1.3 and not _fast_template(p):
            found.append(dict(id="rushed", step=i, ok=False, label=f"{role.capitalize()} flashes by",
                              detail="Made it longer (whole beats, so the music still lines up).",
                              fix=dict(op="lengthen", step=i)))
        # an ending that drags: people swipe before the loop comes round
        if i == len(shots) - 1 and len(shots) > 1 and s["dur"] > max(5.5, 0.35 * total):
            found.append(dict(id="long_end", step=i, ok=False, label=f"The ending runs {s['dur']:.0f}s",
                              detail="Shortened it so the reel loops sooner.", fix=dict(op="shorten_end", step=i)))
        if s.get("kind") == "video" and (s["out"] - s["in"]) / s["dur"] < 0.3:
            found.append(dict(id="too_slow", step=i, ok=False, label=f"{role.capitalize()} is slowed down a lot",
                              detail="Used a bit more of the clip so it doesn't crawl.", fix=dict(op="less_slow", step=i)))
        # cuts on the beat: every step should be a whole number of beats
        if p.get("snap", True) is not False and abs(s["dur"] / bt - round(s["dur"] / bt)) > 0.06:
            found.append(dict(id="off_beat", step=i, ok=False, label=f"The cut after {role} misses the beat",
                              detail="Lined it up with the beat.", fix=dict(op="snap", step=i)))
    # what's really in each step: setup or no piece in view (needs the clip-reading AI)
    try:
        from . import vision
        vs = vision.status()
        if vs["ready"] and not p.get("plan"):          # Claude already checked each planned moment
            for i, s in enumerate(shots[1:-1], start=1):
                if s.get("kind") != "video":
                    continue
                jpgs = [j for j in (vision.frame_jpeg(video, st[i] + s["dur"] * k) for k in (0.3, 0.7)) if j]
                j = vision.judge(jpgs, vs["model"], craft, "") if jpgs else None
                if j and (j.get("setup") or j.get("work", 10) <= 2):
                    found.append(dict(id="setup", step=i, ok=False, label=f"Step {i} shows setup, not the making",
                                      detail="Swapped in a moment where your hands are working on the piece.",
                                      fix=dict(op="next_moment", step=i)))
    except Exception:
        pass
    # captions you can actually read
    for k, c in enumerate(p.get("captions") or []):
        words = len((c.get("text") or "").split())
        if words and not c.get("words") and c["end"] - c["start"] < 0.5 + 0.25 * words - 0.02:
            found.append(dict(id="caption_short", step=None, ok=False, label=f"“{c['text'][:24]}” disappears too fast",
                              detail="Kept it on screen longer.", fix=dict(op="caption_longer", cap=k)))
    # sound
    peak, gaps = _audio(video, total)
    if peak is not None and peak > -0.5:
        found.append(dict(id="loud", step=None, ok=False, label="The sound distorts at its loudest",
                          detail="Turned the music down a little.", fix=dict(op="quieter")))
    if (p.get("music") or {}).get("file"):
        for a, b in gaps[:2]:
            found.append(dict(id="silence", step=None, ok=False, label=f"The music drops out at {a:.1f}s",
                              detail="Look at the song choice or the clip's own sound there.", fix=None))
    va, aa = _duration(video, "v:0"), _duration(video, "a:0")
    if va and aa and abs(va - aa) > 0.2:
        found.append(dict(id="av_length", step=None, ok=False, label="The sound and picture end at different times",
                          detail="", fix=None))
    return found


def _move_to_next_moment(p, i, used):
    s = p["shots"][i]
    m = next((m for m in p["media"] if m["name"] == s["media"]), None)
    if not m or s.get("kind") != "video":
        return False
    length, D = s["out"] - s["in"], m.get("duration") or s["out"]
    for h in m.get("highlights") or []:
        c = (h[0] + h[1]) / 2
        a = min(max(0.0, c - length / 2), max(0.0, D - length))
        if all(abs(a - u) > length * 0.6 for u in used.get(m["name"], [])):
            s["in"], s["out"] = round(a, 3), round(a + length, 3)
            used.setdefault(m["name"], []).append(a)
            return True
    return False


def fix(p, findings):
    """Apply what can be fixed. Returns (project, notes)."""
    q = json.loads(json.dumps(p))
    q.setdefault("captions", [])
    link_captions(q)                     # captions stay on their step if a step gets longer
    bt, notes, later = beat(q), [], []
    used = {}
    for s in q["shots"]:
        used.setdefault(s["media"], []).append(s.get("in", 0))
    for f in findings:
        fx = f.get("fix")
        if not fx:
            continue
        i = fx.get("step")
        s = q["shots"][i] if i is not None and i < len(q["shots"]) else None
        op, done = fx["op"], False
        if op == "next_moment" and s and q.get("plan"):
            continue                     # planned moments go with the words: don't swap them for a guess
        if op == "next_moment" and s:
            used[s["media"]] = [u for u in used.get(s["media"], []) if abs(u - s["in"]) > 1e-3]
            done = _move_to_next_moment(q, i, used)
        elif op == "brighten" and s:
            s["gains"] = "auto"
            s["bright"] = round(min(1.35, float(s.get("bright") or 1.0) + 0.15), 2)
            done = True
        elif op in ("lengthen", "snap") and s:
            sp = (s["out"] - s["in"]) / s["dur"] if s.get("kind") == "video" else None
            beats = max(3 if op == "lengthen" else 1, round(s["dur"] / bt))
            s["dur"] = round(beats * bt, 4)
            if sp:
                m = next((m for m in q["media"] if m["name"] == s["media"]), {})
                D = m.get("duration") or s["out"]
                length = min(D, s["dur"] * sp)
                c = (s["in"] + s["out"]) / 2
                a = min(max(0.0, c - length / 2), max(0.0, D - length))
                s["in"], s["out"] = round(a, 3), round(a + length, 3)
            done = True
        elif op == "shorten_end" and s:
            keep = max(2, round(4.5 / bt)) * bt
            if s.get("kind") == "video":
                sp = (s["out"] - s["in"]) / s["dur"]
                s["out"] = round(s["in"] + keep * sp, 3)      # same speed, the first part of the shot
            s["dur"] = round(keep, 4)
            done = True
        elif op == "less_slow" and s:
            m = next((m for m in q["media"] if m["name"] == s["media"]), {})
            D = m.get("duration") or s["out"]
            length = min(D, s["dur"] * 0.45)
            s["out"] = round(min(D, s["in"] + length), 3)
            s["in"] = round(max(0.0, s["out"] - length), 3)
            done = True
        elif op == "caption_longer":
            later.append(fx["cap"])
            done = True
        elif op == "quieter":
            q["music"]["volume"] = round(float(q["music"].get("volume", 0.85)) * 0.8, 3)
            done = True
        if done:
            notes.append(f["detail"])
    if any(f.get("fix") and f["fix"]["op"] in ("lengthen", "snap", "shorten_end") for f in findings):
        retime_captions(q, None)
        q["music"]["resolved"] = None
    caps, end = q["captions"], sum(x["dur"] for x in q["shots"])
    for k in later:                      # after the steps settle: give each short caption its reading time
        c = caps[k] if k < len(caps) else None
        if not c:
            continue
        need = 0.5 + 0.25 * len(c["text"].split())
        nxt = min([o["start"] for o in caps if o is not c and o.get("pos") == c.get("pos") and o["start"] > c["start"]
                   and (o.get("text") or "").strip()] + [end])          # an empty caption doesn't block it
        c["end"] = round(min(nxt, c["start"] + need), 3)
        if c["end"] - c["start"] < need:             # no room where it is: start it a little earlier
            c["start"] = round(max(0.0, c["end"] - need), 3)
        c.pop("shot", None)
        c.pop("lead", None)
    return q, notes


CHECKED = ["every step's picture: dark, blurry or frozen moments", "steps long enough to see what happens",
           "an ending that doesn't drag",
           "cuts on the beat", "captions on screen long enough to read", "music steady (no drop-outs or distortion)",
           "sound and picture the same length"]
