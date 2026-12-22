"""Hook & caption writer: hooks for the first seconds, captions for each app, hashtags and a Shorts title.

Uses the free local AI (Ollama) when it's on, and good built-in templates when it isn't. Every hook
gets a style (wait, pov, question, speed, story, asmr, challenge) so the What's-working report can
compare which kinds of hooks get the most views.
"""
import json
import random
import re
import urllib.request

from . import claude
from .assistant import OLLAMA, model, ollama_status

STYLES = {"wait": "Wait for it", "pov": "POV", "question": "Question", "speed": "Speedrun / time",
          "story": "Story", "asmr": "Sound on / ASMR", "challenge": "Challenge", "other": "Other"}

HOOKS = {
    "wait": ["the last part is my favorite", "keep watching for the face", "it doesn't look like much yet",
             "trust the process on this one", "the face goes on at the end"],
    "pov": ["pov: you ordered a {thing}", "pov: your {thing} is being made just for you",
            "pov: you asked for a {thing} and i said yes"],
    "question": ["would you keep it or gift it?", "guess what this turns into", "what would you name it?",
                 "how long do you think this took?", "what should i make next?"],
    "speed": ["{hours} hours of work in {secs} seconds", "start to finish: {thing}"],
    "story": ["this started as a ball of {stuff}", "from {stuff} to {thing}", "someone asked for a {thing}",
              "attempt two at a {thing}", "a {thing}, because why not"],
    "asmr": ["sound on for this one", "the {material} sounds are the best part", "no talking, just {material}"],
    "challenge": ["can i make it even tinier?", "first try making a {thing}", "making a {thing} with only {n} colors"],
}

# Lines that read as generic AI / template copy. Anything the AI writes that hits one is thrown out.
SLOP = re.compile(r"too cute|don'?t skip|wait for (it|the end)|watch (till|until|to) the (end|last)|"
                  r"i'?m obsessed|obsessed with|you won'?t believe|game.?changer|elevate|unleash|"
                  r"must.?see|level up|a labou?r of love|made with love|look at that face|every little detail|"
                  r"tiny detail at a time|it gets cuter|the ending|ta-?da|magic happens|journey|"
                  r"perfect (gift|addition)|cozy vibes|vibes|delve|\bstunning\b|\bslay\b|"
                  r"[\u2014]", re.I)


def sloppy(text):
    """True when a line sounds like generic AI copy, or crams in emoji."""
    return bool(SLOP.search(text or "")) or len(EMOJI_RE.findall(text or "")) > 1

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


CLAY_WORDS = r"\b(clay|polymer|resin|sculpt\w*|fimo|sculpey|air[ -]?dry|oven|baked?|baking)\b"
CROCHET_WORDS = r"crochet|yarn|amigurumi|knit|plush|pattern|stitch|hook|granny|beanie|chunky|chenille"


def material(p, topic=""):
    """Crochet is the default (it's the main craft here); clay only when the words say clay."""
    text = " ".join([topic, p.get("name", ""), " ".join(m["name"] for m in p.get("media", []))]).lower()
    if re.search(CROCHET_WORDS, text):
        return "crochet"
    return "clay" if re.search(CLAY_WORDS, text) else "crochet"


def is_name(thing):
    """'chunny the panda' is a character's name: no "a"/"this" in front of it."""
    return bool(re.match(r"^[a-z]+ the [a-z]+", thing or ""))


def fit_name(text, thing):
    if not is_name(thing):
        return text
    text = re.sub(r"\b(a|an|this|that|your|my)\s+(" + re.escape(thing) + r")", r"\2", text, flags=re.I)
    return re.sub(r"\bmy most requested\b", "everyone's favorite:", text)


def has_pattern(topic):
    """'free pattern by me' in the description: the reel should point people to it."""
    t = (topic or "").lower()
    return "free" if re.search(r"free\s+pattern", t) else "yes" if "pattern" in t else ""


def thing_of(p, topic=""):
    t = (topic or p.get("name") or "").strip()
    t = re.split(r"[.!?|,;\n]| - | · ", t)[0]            # first part only: "chunny the panda with a hat. free pattern" -> name
    t = re.sub(r"\b(free\s+)?pattern\b.*$", "", t, flags=re.I)
    t = re.sub(r"\b(by me|made by me|i made|my)\b", "", t, flags=re.I)
    t = re.sub(r"\b(reel|video|test|new|final|v\d+|copy|untitled)\b", "", t, flags=re.I)
    t = re.sub(r"[_\-]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" ·-").lower()
    words = t.split()
    if len(words) > 7:                       # "chunny the panda with a hat and bamboo" is fine; longer gets trimmed
        cut = next((i for i, w in enumerate(words) if w in ("with", "and", "for", "in") and i >= 2), 7)
        t = " ".join(words[:min(cut, 7)])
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


def ai_made(m):
    """Media the AI photo tools made (moving photos, studio backgrounds), not the user's own clips."""
    return str(m.get("name", "")).startswith(("alive-", "studio-"))


def photos_only(p):
    """(Nearly) all photos: nothing shows the making, so no process/ASMR/speedrun lines."""
    media = [m for m in (p.get("media") or []) if not ai_made(m)]
    return bool(media) and sum(m.get("kind") == "photo" for m in media) >= 0.75 * len(media)


FROM_SCRATCH_WORDS = r"started as|ball of|from (yarn|clay|\w+) to|became this|start to finish|speedrun|hours of work|first try|turns into|packing"
PROCESS_WORDS = r"squish|start to finish|speedrun|seconds|hours in|sound on|asmr|satisfying|guess what|tinier|first try|trick"


def template_hooks(p, n=5, topic="", seed=None, avoid=()):
    """n hooks of different styles from the built-in templates."""
    rng = random.Random(seed)
    styles = list(HOOKS)
    if photos_only(p):
        styles = [s for s in styles if s not in ("asmr", "speed", "speedrun", "challenge")] or styles
    rng.shuffle(styles)
    out, avoid = [], {" ".join(a.split()).lower() for a in avoid if a}
    for st in styles * 3:
        if len(out) >= n:
            break
        options = [h for h in (_fill(t, p, topic, rng) for t in HOOKS[st]) if h.lower() not in avoid
                   and not (photos_only(p) and re.search(PROCESS_WORDS, h.lower()))
                   and not (not p.get("from_scratch") and re.search(FROM_SCRATCH_WORDS, h.lower()))]
        if not options or any(o["style"] == st for o in out) and len(out) < len(HOOKS):
            continue
        h = rng.choice(options)
        avoid.add(h.lower())
        out.append(dict(text=h, style=st))
    return out


def _ollama(prompt):
    if claude.ready():
        return claude.ask(prompt, {"type": "object"})
    body = json.dumps(dict(model=model(), messages=[dict(role="user", content=prompt)], stream=False, format="json",
                           options=dict(temperature=0.9))).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(json.load(r)["message"]["content"])


def _context(p, topic):
    steps = [c["text"].replace("\n", " ") for c in p.get("captions", []) if c.get("text") and c.get("pos") == "top"]
    said = (p.get("voiceover") or {}).get("script", "")
    return (f"The reel shows a handmade {material(p, topic)} piece: {thing_of(p, topic)}. "
            f"Length {sum(s['dur'] for s in p.get('shots', [])):.0f} s. On-screen steps: {steps[:8]}. "
            + (f"Narration: {said!r}. " if said else "")
            + (f"The maker's own reason for making it (use it, in her words): {p['story']!r}. " if p.get("story") else ""))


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
                "lowercase, each a different kind: wait-for-it, pov, question, speedrun/time, story, asmr, "
                "challenge], \"instagram\": \"caption: a hook line, 1-2 short plain sentences, a question to get "
                "comments, a soft call to action (shop link in bio), at most 1 emoji, no hashtags\", "
                "\"tiktok\": \"shorter caption, casual, a question, no hashtags\", "
                "\"youtube_title\": \"Shorts title under 70 characters, searchable, no hashtags\"}. "
                "Write like a real maker texting a friend: specific, a little dry or jokey, about THIS piece. "
                "It must not sound like AI or ad copy: no 'too cute', 'obsessed', 'wait for it', 'don't skip', "
                "'made with love', 'ta-da', 'vibes', 'elevate', 'journey', no em dashes, no hype words, no emoji "
                "in the hooks.")
            hooks = [str(h).strip().strip('"') for h in d.get("hooks", []) if str(h).strip() and not sloppy(str(h))][:5]
            for k in ("instagram", "tiktok", "youtube_title"):
                if sloppy(str(d.get(k, ""))):
                    d[k] = ""
            if len(hooks) >= 3 and all(d.get(k) for k in ("instagram", "tiktok", "youtube_title")):
                out = dict(hooks=[dict(text=h, style=style_of(h)) for h in hooks],
                           instagram=str(d.get("instagram", "")).strip(), tiktok=str(d.get("tiktok", "")).strip(),
                           youtube_title=str(d.get("youtube_title", "")).strip()[:95], engine="ai")
        except Exception:
            out = None
    if out is None:
        hooks = template_hooks(p, 5, topic, seed, avoid=[current])
        used = " ".join(h["text"] for h in hooks[:2]).lower()
        ask = rng.choice([a for a in ["would you keep it or gift it?", "which color should i make next?",
                                      "what should i name this one?", "what should i make next?"]
                          if a.split("?")[0][:12] not in used] or ["what should i make next?"])
        cozy = rng.choice([f"{'made by hand, one stitch at a time' if mat == 'crochet' else 'made by hand, one piece at a time'}. the {'face' if mat == 'crochet' else 'shine'} always takes the longest.",
                           f"this {thing} took longer than i'd like to admit.",
                           f"this {thing} took a lot of {STUFF[mat]} and one very patient me."])
        pat = has_pattern(topic)
        if pat:          # the pattern is what people will come back for
            ask = "want the free pattern? comment PATTERN and i'll send it" if pat == "free" else "want the pattern? comment PATTERN"
        out = dict(hooks=hooks,
                   instagram=f"{hooks[0]['text']}\n\n{cozy}\n\n{ask}\n\n" + ("pattern + shop linked in my bio 🧶" if pat else "shop is linked in my bio 🧶"),
                   tiktok=hooks[1]["text"] if hooks[1]["text"].endswith("?") else hooks[1]["text"] + ". " + ask,
                   youtube_title=f"Making a {thing.title()} | Satisfying {'Crochet' if mat == 'crochet' else 'Polymer Clay'} Process"[:95],
                   engine="builtin")
    out["hashtags"] = " ".join(tags)
    out["hashtags_tiktok"] = " ".join(tags[:4] + ["#fyp"])
    out["youtube_title"] = out["youtube_title"].rstrip() + (" #shorts" if "#shorts" not in out["youtube_title"] else "")
    out["youtube_description"] = (out["instagram"].replace("shop is linked in my bio", "shop link on my channel page")
                                  + "\n\nhandmade by @" + HANDLE + "\n\n" + " ".join(tags[:6]) + " #shorts")
    # Pinterest is a search engine: plain keywords, what it is, where to get it (no chatty hook)
    kw = thing.split(" the ", 1)[-1].strip() if " the " in thing else thing
    craft = "Crochet" if mat == "crochet" else "Polymer Clay"
    kind = "Amigurumi" if mat == "crochet" else "Charm"
    out["pinterest_title"] = f"{craft} {kw.title()} {kind} | Cute Handmade {('Plushie' if mat == 'crochet' else 'Clay')} Idea"[:100]
    pat = has_pattern(topic)
    out["pinterest_description"] = (
        f"A cute handmade {craft.lower()} {kw}, made from start to finish. "
        + (f"Free {craft.lower()} {kw} pattern: link in the pin. " if pat == "free" else f"{craft} {kw} pattern: link in the pin. " if pat else
           f"Shop handmade {craft.lower()} gifts at the link. ")
        + f"Easy {craft.lower()} project idea for beginners, cozy gift idea and {kind.lower()} inspiration. "
        + " ".join(t for t in tags[:5]))[:500]
    out["pinterest_board"] = f"{craft} {kind} Ideas"
    for k in ("instagram", "tiktok", "youtube_title"):
        out[k] = fit_name(out[k], thing)
    for h in out["hooks"]:
        h["text"] = fit_name(h["text"], thing)
    out["material"], out["thing"] = mat, thing
    return out
