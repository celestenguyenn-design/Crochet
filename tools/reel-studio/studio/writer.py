"""Hook & caption writer: hooks for the first seconds, captions for each app, hashtags and a Shorts title.

Uses the free local AI (Ollama) when it's on, and good built-in templates when it isn't. Every hook
gets a style (wait, pov, question, speed, story, asmr, challenge) so the What's-working report can
compare which kinds of hooks get the most views.
"""
import json
import random
import re
import urllib.request

from .assistant import MODEL, OLLAMA, ollama_status

STYLES = {"wait": "Wait for it", "pov": "POV", "question": "Question", "speed": "Speedrun / time",
          "story": "Story", "asmr": "Sound on / ASMR", "challenge": "Challenge", "other": "Other"}

HOOKS = {
    "wait": ["wait for the end…", "the ending is too cute 🥹", "don't skip the reveal", "watch till the last second",
             "it gets cuter, i promise"],
    "pov": ["pov: you ordered a {thing}", "pov: your {thing} is being made just for you",
            "pov: you found a tiny {material} shop", "pov: you asked for a {thing} and i said yes"],
    "question": ["would you keep it or gift it?", "guess what i'm making 👀", "rate this {thing} 1-10",
                 "what should i make next?", "how long do you think this took?"],
    "speed": ["making a {thing} in {secs} seconds", "{hours} hours of work in {secs} seconds",
              "start to finish: {thing}", "{thing} speedrun ⏱"],
    "story": ["this started as a blob of {stuff}", "from {stuff} to {thing}", "i made a {thing} and…",
              "my most requested {thing}", "made this for my shop and i'm obsessed"],
    "asmr": ["sound on for this one 🔊", "the squish at the end 🤭", "satisfying {material} asmr",
             "the most satisfying part is the end"],
    "challenge": ["can i make it even tinier?", "making the tiniest {thing} ever", "first try making a {thing}",
                  "making a {thing} with only {n} colors"],
}
STUFF = {"clay": "clay", "crochet": "yarn"}
TAGS = {
    "clay": ["#polymerclay", "#clayart", "#claycharms", "#handmadecharms", "#clayartist", "#polymerclaycharms",
             "#miniatures", "#kawaiiclay", "#clay", "#cutecharms"],
    "crochet": ["#crochet", "#amigurumi", "#crochetersofinstagram", "#crochetplushie", "#crochetaddict",
                "#crochetlove", "#amigurumilove", "#yarnlove", "#crochetinspiration", "#crochetcute"],
    "shop": ["#smallbusiness", "#handmade", "#smallshop", "#supportsmallbusiness", "#etsyshop", "#handmadegifts",
             "#shopsmall", "#makersgonnamake"],
    "reach": ["#satisfying", "#asmr", "#kawaii", "#cute", "#process", "#diy", "#art", "#fyp"],
}
HANDLE = "hookedbyceleste"


def material(p, topic=""):
    text = " ".join([topic, p.get("name", ""), " ".join(m["name"] for m in p.get("media", []))]).lower()
    return "crochet" if re.search(r"crochet|yarn|amigurumi|knit|plush", text) else "clay"


def thing_of(p, topic=""):
    t = (topic or p.get("name") or "").strip()
    t = re.sub(r"\b(reel|video|test|new|final|v\d+|copy|untitled)\b", "", t, flags=re.I)
    t = re.sub(r"[_\-]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" ·-").lower()
    return t or ("crochet plushie" if material(p) == "crochet" else "clay charm")


EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍⃣]")


def no_emoji(text):
    """On-screen captions are drawn with the reel's fonts, which have no emoji (they'd show as boxes)."""
    return re.sub(r"[ \t]{2,}", " ", EMOJI_RE.sub("", text or "")).strip()


def wrap2(text, limit=20):
    """Put a long on-screen line on two balanced lines (without emoji: see no_emoji)."""
    text = no_emoji(text)
    if "\n" in text:
        return text.strip()
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    words = text.split(" ")
    best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return " ".join(words[:best]) + "\n" + " ".join(words[best:])


def style_of(hook):
    """Which kind of hook a line is (for comparing in the report)."""
    h = (hook or "").lower()
    if not h.strip():
        return "other"
    if h.startswith("pov"):
        return "pov"
    if re.search(r"wait|till the end|until the end|the end|don't skip|ending|last second", h):
        return "wait"
    if re.search(r"\d+\s*(sec|second|min|hour|h\b)|speedrun|start to finish|in \d", h):
        return "speed"
    if re.search(r"sound on|asmr|satisf|squish|crunch|listen", h):
        return "asmr"
    if re.search(r"tiniest|can i|first try|challenge|only \d|without", h):
        return "challenge"
    if h.rstrip().endswith("?") or re.search(r"^(guess|rate|would|what|which|how)\b", h):
        return "question"
    if re.search(r"started|from .* to|i made|requested|story|obsessed|made this", h):
        return "story"
    return "other"


def _fill(tpl, p, topic, rng):
    total = sum(s["dur"] for s in p.get("shots", [])) or 20
    mat = material(p, topic)
    return tpl.format(thing=thing_of(p, topic), material=mat, stuff=STUFF[mat], secs=int(round(total)),
                      hours=rng.choice([2, 3, 4, 5]), n=rng.choice([2, 3, 4]))


def template_hooks(p, n=5, topic="", seed=None, avoid=()):
    """n hooks of different styles from the built-in templates."""
    rng = random.Random(seed)
    styles = list(HOOKS)
    rng.shuffle(styles)
    out, avoid = [], {" ".join(a.split()).lower() for a in avoid if a}
    for st in styles * 3:
        if len(out) >= n:
            break
        options = [h for h in (_fill(t, p, topic, rng) for t in HOOKS[st]) if h.lower() not in avoid]
        if not options or any(o["style"] == st for o in out) and len(out) < len(HOOKS):
            continue
        h = rng.choice(options)
        avoid.add(h.lower())
        out.append(dict(text=h, style=st))
    return out


def _ollama(prompt):
    body = json.dumps(dict(model=MODEL, messages=[dict(role="user", content=prompt)], stream=False, format="json",
                           options=dict(temperature=0.9))).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(json.load(r)["message"]["content"])


def _context(p, topic):
    steps = [c["text"].replace("\n", " ") for c in p.get("captions", []) if c.get("text") and c.get("pos") == "top"]
    said = (p.get("voiceover") or {}).get("script", "")
    return (f"The reel shows a handmade {material(p, topic)} piece: {thing_of(p, topic)}. "
            f"Length {sum(s['dur'] for s in p.get('shots', [])):.0f} s. On-screen steps: {steps[:8]}. "
            + (f"Narration: {said!r}. " if said else ""))


def write(p, topic="", seed=None, use_ai=True):
    """5 hooks + Instagram caption + TikTok caption + hashtags + YouTube Shorts title."""
    mat = material(p, topic)
    thing = thing_of(p, topic)
    rng = random.Random(seed)
    current = next((c["text"] for c in p.get("captions", []) if c.get("pos") == "top" and c.get("text")), "")
    tags = rng.sample(TAGS[mat], 5) + rng.sample(TAGS["shop"], 3) + rng.sample(TAGS["reach"], 2)
    out = None
    if use_ai and ollama_status().get("ready"):
        try:
            d = _ollama(
                "You write short-form video copy for a small handmade shop (@" + HANDLE + ") that sells crochet "
                "and polymer clay pieces. " + _context(p, topic) +
                "Reply with JSON: {\"hooks\": [5 on-screen hooks for the first 2 seconds, each under 9 words, "
                "lowercase, cute, each a different kind: wait-for-it, pov, question, speedrun/time, story, asmr, "
                "challenge], \"instagram\": \"caption: a hook line, 1-2 short cozy sentences, a question to get "
                "comments, a soft call to action (shop link in bio), 2-4 emoji, no hashtags\", "
                "\"tiktok\": \"shorter caption, casual, a question, no hashtags\", "
                "\"youtube_title\": \"Shorts title under 70 characters, searchable, no hashtags\"}")
            hooks = [str(h).strip().strip('"') for h in d.get("hooks", []) if str(h).strip()][:5]
            if len(hooks) >= 3:
                out = dict(hooks=[dict(text=h, style=style_of(h)) for h in hooks],
                           instagram=str(d.get("instagram", "")).strip(), tiktok=str(d.get("tiktok", "")).strip(),
                           youtube_title=str(d.get("youtube_title", "")).strip()[:95], engine="ai")
        except Exception:
            out = None
    if out is None:
        hooks = template_hooks(p, 5, topic, seed, avoid=[current])
        used = " ".join(h["text"] for h in hooks[:2]).lower()
        ask = rng.choice([a for a in ["would you keep it or gift it? 🤍", "which color should i make next? 👇",
                                      "what should i name this one?", "rate it 1-10 👇"] if a.split("?")[0][:12] not in used])
        cozy = rng.choice([f"every little {thing} is made by hand, one tiny detail at a time.",
                           f"this {thing} took me way longer than this video, but look at that face 🥹",
                           f"made with love (and a lot of {STUFF[mat]}) in my tiny studio."])
        out = dict(hooks=hooks,
                   instagram=f"{hooks[0]['text']} ✨\n\n{cozy}\n\n{ask}\n\nshop is linked in my bio 🛍️",
                   tiktok=f"{hooks[1]['text']} ✨ {ask}",
                   youtube_title=f"Making a {thing.title()} | Satisfying {'Crochet' if mat == 'crochet' else 'Polymer Clay'} Process"[:95],
                   engine="builtin")
    out["hashtags"] = " ".join(tags)
    out["hashtags_tiktok"] = " ".join(tags[:4] + ["#fyp"])
    out["youtube_title"] = out["youtube_title"].rstrip() + (" #shorts" if "#shorts" not in out["youtube_title"] else "")
    out["youtube_description"] = (out["instagram"].replace("shop is linked in my bio", "shop link on my channel page")
                                  + "\n\nhandmade by @" + HANDLE + "\n\n" + " ".join(tags[:6]) + " #shorts")
    out["material"], out["thing"] = mat, thing
    return out
