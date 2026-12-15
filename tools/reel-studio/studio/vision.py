"""Watches your clips to pick the best moments (free, on your computer).

Uses a small vision AI through Ollama, the same free app as the ✨ box. It looks at a frame from each
candidate moment and answers simple questions: are hands working on the piece? is the piece in view?
is it blurry? Nothing leaves your computer.

It picks the moments (hands working on the piece, not setup or empty desk) and the clip that shows the
finished piece. Step captions come only from your own words, never from a guess.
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
    have = next((m for m in ("qwen2.5vl:32b", "qwen2.5vl:7b") if m in models), None) \
        or next((m for m in models if m.split(":")[0] == MODEL.split(":")[0]), None) \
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


ASK = ("This photo is from a video by a maker of handmade {craft} pieces. {about}"
       "Answer only from what you can clearly see. Reply with JSON only:\n"
       '{{"hands": "yes" if a person\'s hands are holding, touching or working on the handmade piece, else "no",\n'
       '"piece": "yes" if the handmade piece is clearly visible, else "no",\n'
       '"blurry": "yes" if the photo is blurry or very dark, else "no",\n'
       '"scissors": "yes" if a pair of scissors is in the photo, else "no"}}')


def _chat(model, prompt, jpegs):
    body = json.dumps(dict(model=model, stream=False, format="json", options=dict(temperature=0.0),
                           messages=[dict(role="user", content=prompt,
                                          images=[base64.b64encode(j).decode() for j in jpegs])])).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(json.load(r)["message"]["content"])


def _yes(v):
    return str(v).strip().lower() in ("yes", "true", "y", "1")


def see(jpeg, model, craft="crochet", about=""):
    """Simple questions a small vision model answers reliably: hands on the piece? piece in view? blurry?
    (Tested on real clips: it can't reliably name the step, so it never writes captions.)"""
    d = _chat(model, ASK.format(craft="crochet and clay" if craft == "both" else craft, about=about), [jpeg])
    return dict(hands=_yes(d.get("hands")), piece=_yes(d.get("piece", "yes")), blurry=_yes(d.get("blurry")),
                scissors=_yes(d.get("scissors")))


def judge(jpegs, model, craft="crochet", about=""):
    """How useful a moment is: hands working on the piece = a good step; the piece alone = the finished piece."""
    vs = [see(j, model, craft, about) for j in jpegs]          # careful mode: every frame given is looked at
    n = len(vs)
    work = sum(10.0 if v["hands"] and v["piece"] else 3.0 if v["hands"] else 0.0 for v in vs) / n
    fin = sum(10.0 if v["piece"] and not v["hands"] else 4.0 if v["piece"] else 0.0 for v in vs) / n
    return dict(work=round(work, 2), finished=round(fin, 2), setup=sum(not v["piece"] for v in vs) * 2 > n,
                blurry=sum(v["blurry"] for v in vs) * 2 > n, doing="",
                # things that make a sound (studio/moments.py SOUND_IDEAS): seen in at least 2 of the frames
                things=[k for k in ("scissors",) if sum(v.get(k, False) for v in vs) >= min(2, n)])


NAME_ASK = ("This photo is from a video by a maker of handmade {craft} pieces. What is the handmade piece? "
            "If it is a known character, say its name. Reply with JSON only: "
            '{{"name": "2 to 4 lowercase words, like \'pikachu plush\', \'snowman keychain\', \'pink tulip bouquet\'"}}')


def name_piece(p, project_dir, model, craft="crochet"):
    """A short name for what was made, from the clearest view of the finished piece (for when you didn't type one).
    Asked twice on two frames; only kept when both answers share a word, so a wild guess doesn't make it in."""
    import re
    vids = [m for m in p.get("media") or [] if m.get("kind") == "video" and m.get("proxy") and not m.get("skip")]
    if not vids:
        return None
    m = next((m for m in vids if m.get("finale") or m.get("vision_finale")), vids[-1])
    spans = (m.get("fin_highlights") or m.get("highlights") or [[0, m.get("duration", 2)]])[:1]
    a, b = spans[0][:2]
    src = Path(project_dir) / "proxies" / m["proxy"]
    names = []
    for x in (0.35, 0.7):
        j = frame_jpeg(src, a + (b - a) * x)
        if not j:
            continue
        try:
            n = str(_chat(model, NAME_ASK.format(craft="crochet and clay" if craft == "both" else craft), [j]).get("name") or "")
        except Exception:
            continue
        n = re.sub(r"[^a-z' ]", "", n.lower()).strip()
        if 1 <= len(n.split()) <= 4:
            names.append(n)
    if len(names) == 2 and set(names[0].split()) & set(names[1].split()):
        return min(names, key=len)
    return None


def pick_moments(p, project_dir, craft="crochet", topic="", progress=lambda f, m: None, per_clip=4, careful=False):
    """Look at each clip's candidate moments and re-rank them by what's really in them: hands working on the
    piece win, setup / blurry / empty moments sink. Also finds which clip shows the finished piece.
    Changes p["media"] in place; returns True if it looked."""
    st = status()
    if not st["ready"]:
        return False
    d = Path(project_dir)
    cache_f = d / "vision.json"
    try:
        cache = json.loads(cache_f.read_text())
    except (OSError, ValueError):
        cache = {}
    about = f"They say it is: {topic}. " if topic else ""
    vids = [m for m in p["media"] if m.get("kind") == "video" and m.get("proxy") and m.get("highlights")
            and not m.get("skip") and not m.get("prompt_skip")]
    if careful:          # take its time: every candidate moment, three frames each (start, middle, end)
        per_clip = 99
    tag, spots = ("judge5", (0.2, 0.5, 0.8)) if careful else ("judge3", (0.5,))
    jobs = [(m, k) for m in vids for k in range(min(per_clip, len(m["highlights"])))]
    best_fin = {}
    for n, (m, k) in enumerate(jobs):
        progress(n / max(1, len(jobs)), f"Watching your clips to pick the best moments ({n + 1}/{len(jobs)})…")
        a, b = m["highlights"][k][:2]
        key = f"{tag}:{m['name']}@{a:.1f}-{b:.1f}"
        if key not in cache:
            try:
                src = d / "proxies" / m["proxy"]
                jpgs = [j for j in (frame_jpeg(src, a + (b - a) * x) for x in spots) if j]
                cache[key] = judge(jpgs, st["model"], craft, about) if jpgs else None
            except Exception:
                cache[key] = None
            cache_f.write_text(json.dumps(cache))
    for m in vids:
        hl, boxes = list(m["highlights"]), list(m.get("boxes") or [])
        raw = m.setdefault("hl_raw", {})          # the motion score before the AI looked (so re-runs don't stack)
        for h in hl:
            raw.setdefault(f"{h[0]:.1f}-{h[1]:.1f}", float(h[2]) if len(h) > 2 else 0.5)
        scored, fin = [], []
        for k, h in enumerate(hl):
            j = cache.get(f"{tag}:{m['name']}@{h[0]:.1f}-{h[1]:.1f}") or cache.get(f"judge3:{m['name']}@{h[0]:.1f}-{h[1]:.1f}")
            sc = raw[f"{h[0]:.1f}-{h[1]:.1f}"]
            if j:
                fin.append((j["finished"] - (3 if j["blurry"] else 0) - (4 if j["setup"] else 0), h[:2]))
            if j:
                sc = 0.35 * sc + 0.65 * (j["work"] / 10) - (0.6 if j["setup"] else 0) - (0.4 if j["blurry"] else 0)
                best_fin[m["name"]] = max(best_fin.get(m["name"], 0), j["finished"] - (3 if j["blurry"] else 0))
            else:
                sc -= 0.05 if k < per_clip else 0.0     # unseen ones stay below the good seen ones
            scored.append((sc, k))
        scored.sort(key=lambda x: -x[0])
        m["highlights"] = [[hl[k][0], hl[k][1], round(sc, 3)] for sc, k in scored]
        if len(boxes) == len(hl):
            m["boxes"] = [boxes[k] for _, k in scored]
        m["seen_finished"] = round(best_fin.get(m["name"], 0), 1)
        things = {}
        for h in hl:              # what's in each moment that could have its own sound (scissors…)
            j = cache.get(f"{tag}:{m['name']}@{h[0]:.1f}-{h[1]:.1f}") or {}
            if j.get("things"):
                things[f"{h[0]:.2f}-{h[1]:.2f}"] = j["things"]
        m["things"] = things
        fin.sort(key=lambda x: -x[0])
        m["fin_highlights"] = [[a, b, 1.0] for _, (a, b) in fin]       # best view of the finished piece first
    # the finished piece: the clip that most clearly shows it done (unless you chose one)
    if not any(m.get("finale") for m in p["media"]) and best_fin:
        order = {m["name"]: k for k, m in enumerate(sorted(vids, key=lambda m: (m.get("order", 999), m["name"])))}
        score = {n: v + 3.0 * order.get(n, 0) / max(1, len(vids) - 1) for n, v in best_fin.items()}   # later clips win ties
        top = max(score, key=score.get)
        for m in p["media"]:
            m["vision_finale"] = m["name"] == top and best_fin[top] >= 8
    return True

