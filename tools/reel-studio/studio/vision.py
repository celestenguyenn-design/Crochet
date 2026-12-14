"""Looks at your clips so captions say what's really happening (free, on your computer).

Uses a small vision AI through Ollama, the same free app as the ✨ box. One frame from each step
goes to the model, which says what the hands are doing ("adding resin", "sewing on the ears") and
whether the piece is still being made or already finished. Nothing leaves your computer.

Without it, Reel Studio no longer guesses: steps get no made-up captions (a wrong caption is worse
than none), and hooks don't claim it "started as a ball of yarn".
"""
import base64
import json
import re
import subprocess
import urllib.request
from pathlib import Path

from .assistant import OLLAMA

MODEL = "qwen2.5vl:3b"            # ~3 GB, good at describing what's in a photo
KNOWN = ("qwen2.5vl", "qwen2.5-vl", "llava", "moondream", "minicpm-v", "gemma3", "llama3.2-vision", "llava-phi3",
         "bakllava", "granite3.2-vision", "mistral-small3.1")


def _tags():
    with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
        return [m["name"] for m in json.load(r).get("models", [])]


def status():
    try:
        models = _tags()
    except Exception:
        return dict(running=False, ready=False, model=None, want=MODEL)
    have = next((m for m in models if m.split(":")[0] == MODEL.split(":")[0]), None) \
        or next((m for m in models if any(m.startswith(k) for k in KNOWN)), None)
    return dict(running=True, ready=bool(have), model=have, want=MODEL)


def setup(progress=lambda f, m: None):
    """Download the vision model through Ollama (one time)."""
    body = json.dumps(dict(model=MODEL, stream=True)).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/pull", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("error"):
                raise RuntimeError(d["error"])
            if d.get("total"):
                progress(d.get("completed", 0) / d["total"], f"Downloading the clip-reading AI… {d.get('completed', 0) / 1e9:.1f} of {d['total'] / 1e9:.1f} GB")
    return status()


def frame_jpeg(video, t, width=448):
    """One small frame of a clip (from its preview copy: fast and already color-corrected)."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(0.0, t):.3f}", "-i", str(video),
                          "-frames:v", "1", "-vf", f"scale={width}:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "4", "-"],
                         capture_output=True).stdout
    return out or None


ASK = ("This is one frame from a short video by a maker of handmade {craft} pieces. {about}"
       "Look only at what you can actually see. Reply with JSON only: "
       '{{"doing": "what the hands are doing right now, 2 to 5 lowercase words, e.g. \\"adding resin\\", '
       '\\"sewing on the ears\\", \\"stuffing the body\\", or \\"\\" if nobody is working on it", '
       '"stage": "making" (the piece is clearly unfinished: loose yarn, parts not joined, raw clay) or "finishing" '
       '(the piece looks complete and they are adding a last touch like resin, glaze, paint, a bow, eyes) or "finished" '
       '(the complete piece is just being shown), "setup": true if they are only arranging, sticking it down, '
       'or reaching for the camera}}')


def look(jpeg, model, craft="crochet", about=""):
    body = json.dumps(dict(model=model, stream=False, format="json", options=dict(temperature=0.1),
                           messages=[dict(role="user", content=ASK.format(craft=craft, about=about),
                                          images=[base64.b64encode(jpeg).decode()])])).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(json.load(r)["message"]["content"])
    doing = re.sub(r"[^a-z' ,-]", "", str(d.get("doing", "")).lower()).strip(" ,-")
    if len(doing.split()) > 6:
        doing = " ".join(doing.split()[:5])
    stage = d.get("stage") if d.get("stage") in ("making", "finishing", "finished") else "making"
    return dict(doing=doing, stage=stage, setup=bool(d.get("setup")))


def read_shots(p, project_dir, craft="crochet", topic="", progress=lambda f, m: None):
    """What's happening in each step: [{doing, stage, setup}] (None where it couldn't look). Cached per moment."""
    st = status()
    if not st["ready"]:
        return None
    d = Path(project_dir)
    cache_f = d / "vision.json"
    try:
        cache = json.loads(cache_f.read_text())
    except (OSError, ValueError):
        cache = {}
    media = {m["name"]: m for m in p["media"]}
    about = f"They say it is: {topic}. " if topic else ""
    out = []
    for i, s in enumerate(p["shots"]):
        progress(i / max(1, len(p["shots"])), f"Looking at step {i + 1} of {len(p['shots'])}…")
        m = media.get(s["media"])
        if not m or not m.get("proxy"):
            out.append(None)
            continue
        t = 0.0 if s["kind"] == "photo" else (s["in"] + s["out"]) / 2
        key = f"{s['media']}@{t:.1f}"
        if key not in cache:
            try:
                jpg = frame_jpeg(d / "proxies" / m["proxy"], t)
                cache[key] = look(jpg, st["model"], craft, about) if jpg else None
            except Exception:
                cache[key] = None
        out.append(cache[key])
    cache_f.write_text(json.dumps(cache))
    return out
