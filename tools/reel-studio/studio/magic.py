"""Make it for me: drop in clips, say what it is, get a finished reel nobody else has.

A "recipe" picks every creative choice for the reel: the reel idea (format), pace, flavor, font,
caption entrance, transition, reveal effect, color look, text colors, sound-effect set, an original
song (genre + its own melody, made by studio/tunes.py), the hook and its kind, step captions, the
ending line and the stickers. Each choice favors what your recent reels have NOT used, and the whole
combination is checked against your last reels so no two come out the same.
"""
import random
import re
from pathlib import Path

from . import tunes
from .engine import FLAVORS, SFX_THEMES
from .project import MY_FONT, MY_SIZE, MY_TEXT, apply_ops, auto_edit, beat, keep_range, link_captions, retime_captions, total
from .writer import fit_name, has_pattern, material, no_emoji, thing_of, wrap2

ANIMS = ["fade", "pop", "words", "type", "bounce", "slide"]
# Make-it-for-me picks only from the calm ones: flash/zoom/whip cuts and confetti/hearts/bubbles bursts are
# what make a reel look like a template app made it. They're still in the editor (and in the templates that
# are built around them) when you choose them yourself.
TRANSITIONS = ["cut", "crossfade", "dip"]
REVEALS = ["none", "sparkles", "none", "petals"]
GRADES = ["cozy", "soft", "clean", "film"]
from .assistant import FONTS  # noqa: E402  (all the editor's fonts)
# (text fill, outline) palettes; outline None = soft shadowless text on a label
PALETTES = {
    "cream": ("#fff4e0", "#5c3c24"), "blush": ("#ffffff", "#d0587e"), "mint": ("#f2fff8", "#2f7a5c"),
    "sky": ("#ffffff", "#40608c"), "lilac": ("#fbf5ff", "#7a4fa0"), "peach": ("#fff6ee", "#c0603a"),
    "cocoa": ("#fff8f0", "#4a2f26"), "berry": ("#fff0f6", "#9c2758"),
}
STICKER_STYLES = ["bubble", "pill", "neon", "rainbow", "outline", "pop3d"]
STICKER_ANIMS = ["pop", "bounce", "spin", "slide", "wiggle", "float", "pulse"]
STICKER_COLORS = ["#ff7eb6", "#ff9f5a", "#7cc8ff", "#9b7bff", "#3fbf8f", "#ff5f7e", "#f2b705"]

VIBES = {
    "surprise": dict(label="Surprise me ✨"),
    "cute": dict(label="Cute 🎀", flavors=["marshmallow", "bubbly", "sticker"], genres=["bouncy", "musicbox", "pop"],
                 paces=["snappy", "calm"], reveals=["hearts", "confetti", "bubbles", "sparkles"],
                 transitions=["flash", "zoom", "dip", "crossfade"], palettes=["blush", "lilac", "berry", "sky", "peach"]),
    "cozy": dict(label="Cozy ☕", flavors=["classic", "journal", "airy"], genres=["lofi", "acoustic", "bossa"],
                 paces=["calm"], reveals=["sparkles", "petals", "hearts"], transitions=["crossfade", "dip", "cut", "whip"],
                 grades=["cozy", "film"], palettes=["cream", "cocoa", "peach"]),
    "asmr": dict(label="Satisfying ASMR 🔊", flavors=["airy", "classic", "journal"], genres=["musicbox", "lofi"],
                 paces=["asmr"], reveals=["sparkles", "petals", "bubbles"], transitions=["crossfade", "cut", "dip"],
                 grades=["soft", "clean", "film"]),
    "upbeat": dict(label="Upbeat & fun 🎉", flavors=["sticker", "bubbly", "journal", "marshmallow"], genres=["pop", "bouncy"],
                   paces=["snappy"], reveals=["confetti", "hearts", "bubbles"], transitions=["zoom", "whip", "flash"]),
    "calm": dict(label="Calm & aesthetic 🌿", flavors=["airy", "journal", "classic"], genres=["musicbox", "acoustic", "bossa"],
                 paces=["calm"], reveals=["sparkles", "petals"], transitions=["crossfade", "dip"], grades=["soft", "clean", "film"],
                 palettes=["mint", "cream", "sky", "lilac"]),
}
# reel ideas (studio/coach.py) -> how the edit is built
FORMATS = {
    # one huge title, then a few long calm shots and no other words (planned by Claude: studio/planner.py)
    "calm-title": dict(name="Big title, calm shots", hook_styles=["show"], pace="calm"),
    # moving words, doodles, sounds and quick zooms (planned by Claude; the look is in studio/kinetic.py)
    "fun-edit": dict(name="Moving words, sounds & doodles", hook_styles=["show"], pace="snappy"),
    "end-first": dict(name="Finished piece first", hook_styles=["wait", "story", "question"]),
    "asmr": dict(name="Satisfying ASMR", hook_styles=["asmr"], pace="asmr"),
    "speedrun": dict(name="Speedrun", hook_styles=["speed"], pace="snappy"),
    "small-biz": dict(name="Packing an order", hook_styles=["pov"]),
    "before-after": dict(name="Before → after", hook_styles=["story"], max_steps=1),
    "tutorial": dict(name="Quick tip", hook_styles=["challenge", "question"], pace="calm"),
    "question": dict(name="Guess / rate it", hook_styles=["question"]),
    "pov": dict(name="POV", hook_styles=["pov"]),
    "showcase": dict(name="Photo showcase", hook_styles=["show", "wait", "question"]),
    # "make an order with me": finished piece + stacked title, the making in fast beat cuts, a long last look
    "order-with-me": dict(name="Make an order with me", hook_styles=["order"], pace="snappy", quick=True),
}
# these tell the story of making it: they need clips of you making it, not only photos of the finished piece
PROCESS_FORMATS = {"asmr", "speedrun", "before-after", "tutorial", "small-biz", "order-with-me"}
PHOTO_FORMATS = ["showcase", "end-first", "question", "pov"]


from .writer import ai_made, photos_only  # noqa: E402  (shared with the caption writer)

HOOKS = {
    "order": ["make\nan order\nwith me"],
    "wait": ["the last part is my favorite", "it doesn't look like much yet", "keep watching for the face",
             "trust the process on this one", "the face goes on at the end"],
    "story": ["this started as {stuff}", "from {stuff} to {thing}", "someone asked for a {thing}",
              "a ball of {stuff} became this", "attempt two at a {thing}", "a {thing}, because why not"],
    "question": ["guess what this turns into", "keep it or gift it?", "how long did this take?",
                 "what would you name it?"],
    "asmr": ["sound on", "the {material} sounds are the best part", "no talking, just {material}"],
    "speed": ["{hours} hours in {secs} seconds", "making a {thing} in {secs} seconds", "start to finish: {thing}"],
    "show": ["meet the {thing}", "newest one off the hook", "had to show you this one", "look at the little face"],
    "pattern": ["free pattern below", "new free pattern", "make your own {thing} (free pattern)", "the pattern is finally up"],
    "pov": ["pov: you ordered a {thing}", "pov: your {thing} is made just for you"],
    "challenge": ["can i make it even tinier?", "first try making a {thing}", "making the tiniest {thing} i can"],
}
STEPS = {
    "crochet": [
        ["magic ring first", "round by round", "the shape shows up", "stuffing time", "now the details",
         "almost there"],
        ["picking the yarn", "chain, chain, chain", "getting round", "a little stuffing", "now the face",
         "last stitch"],
        ["choosing colors", "the first rounds", "building it up", "squish test", "sewing it together", "last bits"],
        ["yarn + hook", "keep going", "it's taking shape", "fluffing it up", "giving it a face", "one more detail"],
    ],
    "clay": [
        ["mixing the colors", "rolling the base", "shaping it", "small details", "into the oven", "glaze for the shine"],
        ["picking colors", "squish, roll, shape", "adding the little bits", "the face", "baking time", "the shine"],
        ["start with a ball", "pressing it flat", "building the shape", "the tiny bits", "baked", "finishing touch"],
    ],
}
# for photos of the finished piece: true for any photo, no claims about how it was made
SHOWCASE_LINES = ["up close", "the other side", "my new favorite", "for scale", "the little details"]
# hooks that claim it was made from scratch in the clips: only when the clips really show that
FROM_SCRATCH = re.compile(r"started as|ball of|from (yarn|clay|\w+) to|became this|start to finish|speedrun|hours in|"
                          r"in \d+ seconds|first try|magic ring|turns into|face goes on|attempt two|packing|look like much|watching for the face", re.I)
REVEAL_LINES = ["meet the {thing}", "all done", "say hi", "finished!", "here it is", "and that's a wrap"]
# never an offer ("would you want one?"): some pieces follow other makers' designs and aren't hers to sell
QUESTIONS = ["keep it or gift it?", "what should i name it?", "which color next?",
             "what should i make next?", "should i make more?"]
EMOJI_FOR = [(r"bee", "🐝"), (r"frog", "🐸"), (r"bear|teddy", "🧸"), (r"bunny|rabbit", "🐰"), (r"cat|kitty", "🐱"),
             (r"panda", "🐼"), (r"duck", "🦆"), (r"octopus", "🐙"), (r"whale", "🐳"), (r"penguin", "🐧"),
             (r"flower|tulip|rose|bouquet", "🌷"), (r"sunflower", "🌻"), (r"heart|valentine", "💖"), (r"mushroom", "🍄"),
             (r"strawberr", "🍓"), (r"christmas|ornament|tree", "🎄"), (r"snow", "⛄"), (r"santa", "🎅"),
             (r"gingerbread|cookie", "🍪"), (r"pumpkin", "🎃"), (r"ghost", "👻"), (r"butterfly", "🦋"),
             (r"cake|dessert", "🍰"), (r"bag|tote", "👜"), (r"hat|beanie", "🧢"), (r"dog|puppy", "🐶"), (r"dino", "🦖"),
             (r"axolotl", "🦎"), (r"sheep|lamb", "🐑"), (r"fox", "🦊"), (r"star", "⭐"), (r"moon", "🌙")]
CUTE_EMOJI = ["✨", "💖", "🥹", "🌸", "🎀", "🫶", "⭐", "🤍", "🧶", "💫"]


def recent_recipes(data_dir, skip=None, n=15):
    import json
    out = []
    for f in sorted(Path(data_dir).glob("*/project.json"), key=lambda f: -f.stat().st_mtime)[:n + 1]:
        if f.parent.name == skip:
            continue
        try:
            p = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        r = dict(p.get("recipe") or {})
        r.setdefault("flavor", p.get("flavor"))
        r.setdefault("sfx", (p.get("sfx") or {}).get("theme"))
        st = p.get("style") or {}
        for k in ("font", "anim", "transition", "reveal", "grade"):
            r.setdefault(k, st.get(k) or (FLAVORS.get(p.get("flavor")) or {}).get(k))
        out.append(r)
    return out[:n]


TASTE = {}     # what the versions you kept had in common (filled by recipe() from projects/_taste.json)


def taste_file(data_dir):
    return Path(data_dir) / "_taste.json"


def load_taste(data_dir):
    """{choice: {value: weight}} from the versions you picked with "Keep this one" (newest count most)."""
    import json
    try:
        kept = json.loads(taste_file(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for rank, r in enumerate(reversed(kept[-30:])):
        for k in TASTE_KEYS:
            if r.get(k) is not None:
                d = out.setdefault(k, {})
                d[str(r[k])] = d.get(str(r[k]), 0.0) + 1.0 / (1 + rank * 0.25)
    return out


TASTE_KEYS = ("format", "pace", "flavor", "anim", "transition", "reveal", "grade", "palette", "genre", "hook_style", "cc_style")


def remember_kept(data_dir, project, rejected=()):
    """You kept this version out of three: remember its choices (and what the other two had instead)."""
    import json, time
    r = project.get("recipe") or {}
    if not r:
        return 0
    try:
        kept = json.loads(taste_file(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        kept = []
    kept.append(dict({k: r.get(k) for k in TASTE_KEYS}, at=time.time(), thing=r.get("thing"),
                     over=[{k: (x or {}).get(k) for k in TASTE_KEYS} for x in rejected]))
    f = taste_file(data_dir)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(kept[-100:], indent=1), encoding="utf-8")
    tmp.replace(f)
    return len(kept)


def _pick(rng, options, key, recent, prefer=None):
    """Least-used-lately option (newest reels weigh most), with a little randomness; `prefer` first.
    Choices the versions you kept had in common get a head start (never so much that every reel is the same)."""
    use = {o: 0.0 for o in options}
    for o in options:
        use[o] -= min(0.9, 0.3 * (TASTE.get(key) or {}).get(str(o), 0.0))
    for rank, r in enumerate(recent):
        v = r.get(key)
        if v in use:
            use[v] += 1.0 / (1 + rank * 0.5)
    pref = set(prefer or [])
    return min(options, key=lambda o: (use[o] + (0 if not pref or o in pref else 2.5) + rng.random() * 0.6))


def fingerprint(r):
    return "|".join(str(r.get(k)) for k in ("flavor", "font", "transition", "reveal", "genre", "sfx", "pace"))


CC_STYLES = ["karaoke", "box", "pop", "build"]
CC_FOR_PALETTE = {"cream": "#ffcf9e", "blush": "#ff7eb6", "mint": "#7cf0c8", "sky": "#8fd3ff", "lilac": "#c9a7ff",
                  "peach": "#ff9e5e", "cocoa": "#ffd84d", "berry": "#ffd84d"}


def recipe(p, data_dir, vibe="surprise", idea=None, seed=None, topic="", fmt=None, template=None):
    from . import coach
    rng = random.Random(seed)
    recent = recent_recipes(data_dir, p["id"])
    TASTE.clear()
    TASTE.update(load_taste(data_dir))
    if p.get("recipe"):           # "make a different one": the version you just saw counts as the newest
        recent.insert(0, p["recipe"])
    v = VIBES.get(vibe) or VIBES["surprise"]
    thing = thing_of(p, topic)
    if not idea:
        idea = coach.suggest_idea(thing) if vibe == "surprise" and rng.random() < 0.5 else None
    from .templates import BY_ID
    tpl = BY_ID.get(template or "")
    if tpl:
        fmt = tpl["fix"]["format"]
    fmt_key = fmt if fmt in FORMATS else (coach.IDEAS.get(idea) or {}).get("format") if idea else None
    photos = photos_only(p)
    if photos and fmt_key in PROCESS_FORMATS:     # photos can't show the making: pick a format that fits photos
        fmt_key = None
    # no sound in any clip: an ASMR reel ("the clay sounds are the best part") would be a lie
    silent = not any(m.get("has_audio") for m in p.get("media") or [] if m.get("kind") == "video" and not m.get("skip"))
    if silent and fmt_key == "asmr":
        fmt_key = None
    if not fmt_key:
        fmt_key = _pick(rng, PHOTO_FORMATS if photos else ["end-first", "question", "pov", "speedrun"] + ([] if silent else ["asmr"]),
                        "format", recent,
                        {"asmr": ["asmr"], "upbeat": ["speedrun", "pov", "question"], "calm": ["end-first", "asmr"],
                         "cozy": ["end-first", "pov"], "cute": ["end-first", "question", "pov"]}.get(vibe))
    fmt = FORMATS[fmt_key]
    seen = {fingerprint(r) for r in recent}
    for attempt in range(12):
        r = dict(vibe=vibe, idea=idea, format=fmt_key, format_name=fmt["name"])
        r["pace"] = fmt.get("pace") or _pick(rng, ["calm", "snappy"] + ([] if silent else ["asmr"]), "pace", recent,
                                             [x for x in v.get("paces") or [] if not (silent and x == "asmr")] or None)
        r["flavor"] = _pick(rng, list(FLAVORS), "flavor", recent, v.get("flavors"))
        base = FLAVORS[r["flavor"]]
        # mix the flavor with fresh pieces so it's not the same preset every time
        r["font"] = MY_FONT              # her font on every reel; the rest of the look still changes
        r["anim"] = _pick(rng, ANIMS, "anim", recent)
        r["transition"] = _pick(rng, TRANSITIONS, "transition", recent, v.get("transitions"))
        r["reveal"] = _pick(rng, REVEALS, "reveal", recent, v.get("reveals"))
        # colors that suit what's in your clips (a glowing piece gets night colors, a warm desk warm ones)
        mood = p.get("mood")
        grades, pals = v.get("grades"), v.get("palettes")
        if mood:
            from .moments import MOOD_PALETTES
            pals = [x for x in (pals or PALETTES) if x in MOOD_PALETTES[mood]] or MOOD_PALETTES[mood]
            if mood == "night":       # a warm grade would turn the glow brown
                grades = [g for g in (grades or GRADES) if g in ("clean", "soft")] or ["clean", "soft"]
        r["grade"] = _pick(rng, GRADES, "grade", recent, grades)
        r["palette"] = _pick(rng, list(PALETTES), "palette", recent, pals)
        genres = v.get("genres")
        if r["pace"] == "asmr":          # slow, close-up reels get a soft song
            genres = [g for g in (genres or ["musicbox", "lofi", "acoustic"]) if g in ("musicbox", "lofi", "acoustic")] or ["musicbox"]
        r["genre"] = _pick(rng, list(tunes.GENRES), "genre", recent, genres)
        r["sfx"] = _pick(rng, list(SFX_THEMES), "sfx", recent)
        styles = fmt["hook_styles"]
        if has_pattern(topic) and rng.random() < 0.5:
            styles = ["pattern"]
        r["hook_style"] = _pick(rng, styles, "hook_style", recent)
        r["sticker_style"] = _pick(rng, STICKER_STYLES, "sticker_style", recent)
        r["sticker_anim"] = _pick(rng, STICKER_ANIMS, "sticker_anim", recent)
        r["step_set"] = rng.randrange(100)
        r["song_seed"] = rng.randrange(1, 10 ** 6)
        if fingerprint(r) not in seen:
            break
    if tpl:      # the template's signature choices win; the rest stays fresh
        fixed = {k: v for k, v in tpl["fix"].items() if k not in ("format", "font")}
        if fixed.get("hook_style") not in fmt["hook_styles"] + ["pattern"]:
            fixed.pop("hook_style", None)
        r.update(fixed)
        r["template"], r["template_name"] = tpl["id"], tpl["name"]
    r["accent"] = _pick(rng, [True, False, True], "accent", recent)     # most reels, not all: variety
    cc_style = (tpl or {}).get("cc") or _pick(rng, CC_STYLES, "cc_style", recent)
    r["cc_style"] = cc_style
    r["cc"] = dict(style=cc_style, color=CC_FOR_PALETTE.get(r["palette"], "#ffd84d"), emoji=False,
                   upper=cc_style == "pop" or rng.random() < 0.2)
    for k in ("alive", "backdrop", "narrate"):
        if tpl and tpl.get(k):
            r[k] = tpl[k]
    r["thing"] = thing
    r["mood"] = p.get("mood")
    r["material"] = material(p, topic)
    r["pattern"] = has_pattern(topic) or ("yes" if tpl and tpl.get("pattern") else "")
    r["fingerprint"] = fingerprint(r)
    return r


WEEK_FORMATS = ["asmr", "speedrun", "small-biz", "question", "end-first", "tutorial", "before-after", "pov"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def week_plan(data_dir, n=4, today=None, seed=None, photos=False):
    """n different kinds of reel from one filming session, spread over the week (fresh ones first)."""
    from datetime import date, timedelta
    rng = random.Random(seed)
    recent = recent_recipes(data_dir, n=20)
    pool = PHOTO_FORMATS if photos else WEEK_FORMATS
    use = {f: 0.0 for f in pool}
    for rank, r in enumerate(recent):
        if r.get("format") in use:
            use[r["format"]] += 1 / (1 + rank * 0.5)
    fmts = sorted(pool, key=lambda f: (use[f], rng.random()))[:n]
    # mix it up: a calm one, a fast one, a shop one, a comment one… in an order that alternates
    order = {"asmr": 0, "speedrun": 1, "small-biz": 2, "question": 3, "end-first": 4, "tutorial": 5, "before-after": 6, "pov": 7, "showcase": 8}
    fmts.sort(key=lambda f: order[f])
    today = today or date.today()
    gap = 6 / max(1, n - 1)          # spread from tomorrow to a week from now
    days = [today + timedelta(days=1 + int(i * gap + 0.5)) for i in range(n)]
    return [dict(format=f, name=FORMATS[f]["name"], day=DAY_NAMES[d.weekday()], date=d.isoformat())
            for f, d in zip(fmts, days)]


def _fill(t, thing, mat, secs, rng):
    stuff = "yarn" if mat == "crochet" else "clay"
    thing = re.sub(r"^(crochet|crocheted|clay|polymer clay|handmade|resin)\s+(?=\w)", "", thing or "") or thing   # "meet the mudkip"
    return fit_name(t.format(thing=thing, material=mat, stuff=stuff, secs=int(round(secs)), hours=rng.choice([2, 3, 4, 5])), thing)


def hook_for(r, p, rng, avoid=()):
    secs = total(p) or 20
    opts = [_fill(h, r["thing"], r["material"], secs, rng) for h in HOOKS[r["hook_style"]]]
    opts = [o for o in opts if o.lower() not in {a.lower() for a in avoid}] or opts
    if not r.get("from_scratch"):     # not seen being made from the start: don't say it was
        opts = [o for o in opts if not FROM_SCRATCH.search(o)] or \
               [_fill(h, r["thing"], r["material"], secs, rng) for h in HOOKS["show"]]
    if photos_only(p):        # the first picture already shows the finished piece
        opts = [o for o in opts if "guess what" not in o.lower()] or opts
    return rng.choice(opts)


def emoji_for(thing, rng):
    for pat, e in EMOJI_FOR:
        if re.search(pat, thing.lower()):
            return e
    return rng.choice(CUTE_EMOJI)


ACCENT_SKIP = set("the a an and or but of to in on at for with my your our his her its it this that these those is are was "
                  "be been i i'm im you me we they he she so just very really how what when who why which can will do "
                  "does did not no yes all one some more most into from".split())


def pick_accent(text):
    """The word that carries the line ("this tiny snowman has a secret" → secret): the last real word."""
    import re
    words = re.findall(r"[A-Za-z][A-Za-z']*", text or "")
    if len(words) < 3:            # a two-word caption is already short and punchy
        return None
    w = words[-1]                 # only the last word: moving one out of the middle breaks the sentence
    return w if w.lower() not in ACCENT_SKIP and len(w) >= 4 else None


def T_reveal(q):
    return sum(s["dur"] for s in q["shots"][:-1])


def quick_cuts(q):
    """Fast "order with me" timing: the hook ~1.4 s, each step about a second (whole beats, same speed,
    just less of the clip), the finished piece held ~2.6 s at the end."""
    link_captions(q)
    bt = beat(q)
    shots = q["shots"]
    for i, s in enumerate(shots):
        want = 1.4 if i == 0 else 2.6 if i == len(shots) - 1 else (0.9 if i % 2 else 1.2)
        n = max(1, round(want / bt))
        f_s = n * bt / s["dur"]
        if s.get("kind") == "video" and f_s < 1:
            span = (s["out"] - s["in"]) * f_s
            c = (s["in"] + s["out"]) / 2
            s["in"], s["out"] = round(c - span / 2, 3), round(c + span / 2, 3)
        elif s.get("kind") == "video":      # a short clip: keep it, the step just ends a little sooner
            n = max(1, int(s["dur"] / bt))
        s["dur"] = round(n * bt, 4)
    retime_captions(q, None)
    q["fast"] = True          # the final check leaves short steps alone on this one


def stacked(text):
    """The big words of a three-line title ("make / an order / with me" → "an order")."""
    rows = [x.strip() for x in (text or "").split("\n") if x.strip()]
    return rows[1] if len(rows) == 3 else None


def write_song(q, r, music_dir):
    """An original song, written to this reel: soft intro, groove, lift on the reveal."""
    T = total(q)
    Path(music_dir).mkdir(parents=True, exist_ok=True)
    name = f"original-{r['genre']}-{r['song_seed']}.wav"
    song = tunes.make(Path(music_dir) / name, r["genre"], T, T - q["shots"][-1]["dur"], seed=r["song_seed"], bpm=q["bpm"])
    vol = 0.3 if r["pace"] == "asmr" else 0.5 if r["format"] == "tutorial" else 0.8
    q["music"] = dict(file=name, offset=0.0, near=0.0, volume=vol, resolved=0.0)
    song["file"] = name
    return song


def build(p, r, seed=None, music_dir=None):
    """Apply a recipe to the project (a new copy). Returns (project, extras for the editor/stickers)."""
    rng = random.Random(seed if seed is not None else r.get("song_seed"))
    q = dict(p)
    q = apply_ops(q, [])[0]
    fmt = FORMATS[r["format"]]
    # the song decides the tempo, so cuts land on its beat
    lo, hi = tunes.GENRES[r["genre"]][1]
    bpm = rng.randint(lo, hi)
    q["bpm"] = bpm
    auto_edit(q, r["pace"], max_steps=fmt.get("max_steps", 7))
    if r.get("length") and len(q["shots"]) > 2:      # "about 20 seconds": stretch/shrink the steps, keep hook + reveal
        T0 = total(q)
        ends = q["shots"][0]["dur"] + q["shots"][-1]["dur"]
        mid = T0 - ends
        want = max(len(q["shots"][1:-1]) * 1.2, float(r["length"]) - ends)
        if mid > 0 and abs(want - mid) > 0.8:
            f = want / mid
            link_captions(q)
            bt = beat(q)
            for s in q["shots"][1:-1]:
                # whole beats only (cuts land on the music), and no step longer than ~5 s: a long reel
                # comes from more moments, never from one shot dragging on
                n = max(2, min(round(s["dur"] * f / bt), max(4, int(5.5 / bt))))
                f_s = n * bt / s["dur"]
                s["dur"] = round(n * bt, 4)
                if s.get("kind") == "video":     # keep the speed the same: show more (or less) of the clip
                    lo, hi = keep_range(next((m for m in q["media"] if m["name"] == s["media"]), {}))
                    span = min(hi - lo, (s["out"] - s["in"]) * f_s)
                    c = (s["in"] + s["out"]) / 2
                    a = max(lo, min(c - span / 2, hi - span))
                    s["in"], s["out"] = round(a, 3), round(a + span, 3)
            retime_captions(q, None)
    if fmt.get("quick") and len(q["shots"]) > 2:
        quick_cuts(q)
    if FLAVORS[r["flavor"]].get("box"):     # her text never sits in a box
        r["flavor"] = "marshmallow"
    ops = [{"op": "set_flavor", "name": r["flavor"]}]
    for k in ("font", "anim", "transition", "reveal", "grade"):
        ops.append({"op": "set_style", "key": k, "value": r[k]})
    # her caption look on every reel: white Gaegu letters with a pink outline
    ops += [{"op": "set_style", "key": "size", "value": MY_SIZE},
            {"op": "set_style", "key": "fill", "value": MY_TEXT[0]},
            {"op": "set_style", "key": "stroke", "value": MY_TEXT[1]},
            {"op": "set_style", "key": "stroke_w", "value": MY_TEXT[2]}]
    ops.append({"op": "set_sfx", "theme": r["sfx"], "volume": 0.5 if r["pace"] == "asmr" else 0.6})
    q, _ = apply_ops(q, ops)
    q["flavor"] = r["flavor"]

    # captions: hook, a line per step (not every step: some breathing room), reveal and a question
    hook = r.get("hook_text") or hook_for(r, q, rng)      # your own hook from the prompt wins
    mat = r["material"]
    sets = STEPS["crochet" if mat == "crochet" else "clay"]
    lines = sets[r["step_set"] % len(sets)]
    mids = len(q["shots"]) - 2
    cap_ops = [{"op": "caption_for_shot", "index": 0, "text": wrap2(hook)}]
    if r["format"] == "before-after":
        cap_ops += [{"op": "caption_for_shot", "index": 1, "text": "before"},
                    {"op": "caption_for_shot", "index": -1, "pos": "bottom", "text": "after"}]
    else:
        if r["format"] == "tutorial":
            picked = [f"step {i + 1}" for i in range(mids)]
        else:
            # No guessing what happens in a step: a canned "start with a ball" on a clip of resin going on
            # a finished piece is worse than no caption. Steps get real captions later, from what the
            # vision AI sees in each clip (studio/vision.py) or what you wrote in your prompt.
            picked = [""] * mids
            # a photo of the finished piece gets a showcase line (true of any photo of it)
            show = rng.sample(SHOWCASE_LINES, len(SHOWCASE_LINES))
            for k in range(mids):
                if q["shots"][k + 1].get("kind") == "photo":
                    picked[k] = show[k % len(show)]
        for i, text in enumerate(picked[:mids]):
            cap_ops.append({"op": "caption_for_shot", "index": i + 1, "text": wrap2(text)})
        reveal = r.get("end_text") or _fill(rng.choice(REVEAL_LINES), r["thing"], mat, 0, rng)
        cap_ops.append({"op": "caption_for_shot", "index": -1, "pos": "bottom", "text": wrap2(reveal)})
    if fmt.get("quick"):        # just the title, over the first two shots; no step or ending captions
        cap_ops = [{"op": "caption_for_shot", "index": 0, "text": hook if "\n" in hook else wrap2(hook)}]
    q, _ = apply_ops(q, cap_ops)
    q["hook_style"] = r["hook_style"]
    if fmt.get("quick"):
        # only the title (and your little "made by" line): no "all done" on the ending
        q["captions"] = [c for c in q["captions"] if (c.get("text") or "").strip()
                         and (c.get("start", 0) < 0.3 or c.get("pos") == "bottom2")]
        for c in q["captions"][:1]:
            c.pop("shot", None); c.pop("lead", None)
            c["start"], c["end"] = 0.0, round(min(T_reveal(q), max(2.2, q["shots"][0]["dur"])), 3)
            c["accent"] = stacked(c["text"]) or pick_accent(c["text"])
        q["no_step_captions"] = True
    # the big word (Captions-style: "has a *secret*"): on the hook and the reveal, on the reels that get it
    if r.get("accent") and not fmt.get("quick"):
        for c in q["captions"]:
            if c.get("pos", "top") in ("top", "bottom") and (c.get("text") or "").strip() and c.get("start", 0) < 0.3 \
                    or c.get("pos") == "bottom" and c.get("start", 0) >= T_reveal(q) - 0.05:
                w = pick_accent(c["text"])
                if w:
                    c["accent"] = w

    # format extras
    if r["format"] == "asmr" or r["pace"] == "asmr":
        q["clay_audio"] = 0.95
    elif r["format"] in ("small-biz", "tutorial"):
        q["clay_audio"] = 0.7

    song = write_song(q, r, music_dir) if music_dir is not None else None

    # stickers for the editor to draw (it has the fonts and emoji): one by the hook, one on the reveal
    question = rng.choice(QUESTIONS)
    ask = " ".join(str(r.get("ask") or "").split())[:60]
    if credit_line(r.get("design_by")):     # not her pattern: don't offer it (the credit goes in the captions, not on the video)
        r["pattern"] = ""
    for c in q["captions"]:                 # reels made before this had the credit under her handle
        if c.get("pos") == "bottom2":
            c["text"] = re.sub(r"\n(?:design|pattern) by .*$", "", c.get("text") or "", flags=re.S)
    if r.get("pattern"):          # they offer a pattern: that's the comment magnet
        question = "want the free pattern?" if r["pattern"] == "free" else "want the pattern?"
    if ask:                       # her own question about this piece beats any stock one
        question = ask
    color = rng.choice(STICKER_COLORS)
    font = MY_FONT
    hook_end = q["shots"][0]["dur"]
    # no floating emoji stickers: they make every reel look like the same template app made it
    stickers = []
    if r["format"] == "asmr":
        stickers.append(dict(kind="text", text="sound on", style="pill", font=font, color=color,
                             start=round(hook_end, 2), end=round(hook_end + 2.5, 2), x=0.5, y=0.21, scale=0.4, anim="pop", rot=0))
    if not fmt.get("quick"):       # the order reel ends clean, on the piece
        end_on_question(q, question)
    q["overlays"] = [o for o in (q.get("overlays") or []) if not o.get("magic")]
    q["recipe"] = r
    q["cc"] = r.get("cc")
    q["question"] = question
    q.setdefault("style", {})["safe"] = True     # text clear of the app's buttons and caption
    q["loop"] = True        # the end eases back into the start: people rewatch without noticing
    return q, dict(hook=hook, stickers=stickers, song=song, question=question)


OWN = ("me", "mine", "my own", "myself", "no", "none", "n/a", "hookedbyceleste")
_BY = re.compile(r"(?:\b(?:the|a|this|it'?s|it is|is)\s+)*\b(?:(?:free\s+)?(?:pattern|design)\s*(?:(?:is|was)\s+)?(?:made\s+)?(?:by|from|:)|"
                 r"designed\s+by|credits?\s*(?:to|:))\s*"
                 r"(@[\w.]+|[a-z][\w'&.-]*(?:\s+[\w'&.-]+){0,3}?(?=\s*(?:[,;·!?\n(]|\.(?:\s|$)|$|\s-\s|"
                 r"\s(?:and|but|it|its|it's|with|about|under|for|on|in|make|use|no)\b)))", re.I)


def split_credit(text):
    """'glows in the dark · pattern by @bunny' -> ('glows in the dark', '@bunny'). Her own pattern is left alone."""
    text = str(text or "")
    m = _BY.search(text)
    if not m or not credit_line(m.group(1)):
        return text, ""
    left, right = text[:m.start()].rstrip(" ,;·-(\n"), text[m.end():].lstrip(" ,;·-).!\n")
    return (f"{left}, {right}" if left and right else left or right), m.group(1).strip(" .")[:40]


def credit_line(name):
    """'pattern by yuebun' for a piece that follows someone else's pattern ('' if it's her own)."""
    name = re.sub(r"^(?:(?:pattern|design(?:ed)?)\s+)?by\s+", "", " ".join(str(name or "").split()), flags=re.I).strip(" .")[:40]
    if not name or name.lower().lstrip("@") in OWN:
        return ""
    return f"pattern by {name}"


def credit_copy(copy, name):
    """Credit the designer in each app's caption (never on the video). The piece itself is still hers to sell,
    so the shop lines stay; only an offer of the pattern goes, because that isn't hers to give."""
    line = credit_line(name)
    if not line or not copy:
        return copy
    for k in ("instagram", "tiktok", "youtube_description", "pinterest_description"):
        text = (copy.get(k) or "").strip()
        if not text:
            continue
        text = text.replace("pattern + shop linked", "shop is linked")
        if line.lower() not in text.lower():
            text = re.sub(r"[^.!?\n]*\bpattern\b[^.!?\n]*[.!?]*", "", text, flags=re.I)
            text = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)^[ \t]+", "", text)).strip()
            m = re.search(r"(?:^|\s)(#\w+(?:\s+#\w+)*)$", text)      # above the hashtags, where people see it
            body, tags = (text[:m.start()].rstrip(), m.group(1)) if m else (text, "")
            end = "\n\n" + line + ("\n\n" + tags if tags else "")
            if k == "pinterest_description":
                body = body[:500 - len(end)].rstrip()
            text = (body + end).strip()
        copy[k] = text
    return copy


def end_on_question(q, question):
    """The ending, the way her own edits do it: the reveal line at the top in her caption look, then the
    question takes its place. (It used to be a rainbow / neon sticker that spun in at an angle, which is
    the kind of thing that makes a reel look like a template app made it.)"""
    last = q["shots"][-1]
    a = total(q) - last["dur"]
    rev = next((c for c in q["captions"] if c.get("shot") == last["id"] and c.get("pos") == "bottom"), None)
    lead = 0.45
    if rev is not None and (rev.get("text") or "").strip():
        if last["dur"] < 3.4:          # no room for two lines one after the other: keep the reveal line
            rev.update(pos="top", role="reveal")
            return
        hold = round(max(1.5, min(2.6, last["dur"] * 0.42)), 2)
        rev.update(pos="top", role="reveal", lead=lead, hold=hold, start=round(a + lead, 3), end=round(a + lead + hold, 3))
        lead = round(lead + hold + 0.15, 2)
    elif rev is not None:
        q["captions"].remove(rev)
    q["captions"].append(dict(id=__import__("uuid").uuid4().hex[:8], start=round(a + lead, 3), end=round(total(q), 3),
                              text=wrap2(question), pos="top", shot=last["id"], lead=lead, role="question"))


def describe(r, song=None):
    """The 'why it's one of a kind' chips."""
    from .project import PACES  # noqa: F401
    from .moments import MOOD_WORDS
    out = [("Idea", r["format_name"]), ("Pace", {"asmr": "ASMR"}.get(r["pace"], r["pace"].title())), ("Look", r["flavor"].title()),
           ("Font", r["font"].split("-")[0]), ("Captions", r["anim"]), ("Transition", r["transition"]),
           ("Reveal", r["reveal"]), ("Color", r["grade"]),
           ("Text colors", r["palette"] + (f" (to suit the {MOOD_WORDS[r['mood']]} in your clips)"
                                           if r.get("mood") else "")),
           ("Sound effects", r["sfx"]), ("Hook", r["hook_style"]),
           ("Song", (song or {}).get("label", tunes.GENRES[r["genre"]][0]) + (f" in {song['key']}, {song['bpm']:.0f} BPM" if song else ""))]
    return [dict(k=k, v=v) for k, v in out]


def narration(r, q, hook):
    """A short voiceover script that matches the reel."""
    caps = [c["text"].replace("\n", " ") for c in q["captions"] if c.get("pos") == "top" and c.get("text")][1:4]
    h = no_emoji(hook).strip(" .…")
    lines = [h[:1].upper() + h[1:] + ("" if h.endswith(("?", "!")) else ".")]
    for c in caps:
        c = re.sub(r"[^\w\s,'!?.-]", "", c).strip()
        if c:
            lines.append(c[0].upper() + c[1:] + ("" if c.endswith((".", "!", "?")) else "."))
    lines.append(re.sub(r"[^\w\s,'!?.-]", "", q.get("question") or "would you keep it or gift it?").strip().capitalize()
                 .rstrip("?") + "?")
    out = []
    for ln in lines:
        ln = re.sub(r"\bi\b", "I", ln)
        # a cliffhanger hook ("i made it and…") reads oddly out loud: end it cleanly
        ln = re.sub(r"[\s,]+(and|but|so|then|or|because)\s*[.…!]*$", ".", ln, flags=re.I)
        out.append(ln)
    return "\n".join(out)
