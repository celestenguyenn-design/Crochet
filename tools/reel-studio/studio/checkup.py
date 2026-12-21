"""Engagement check: what tends to keep people watching, checked on your reel, with one-tap fixes.

Nobody can promise a reel goes viral, but the apps push reels that people watch to the end, rewatch,
comment on and share. These checks cover the parts of that an edit controls.
  checks(p, sticker_dir) -> [{id, ok, title, detail, fix (button label or None), how ("server"|"client")}]
  fix(p, ids, data_dir) -> (project, notes)    server-side fixes
"""
import re
from pathlib import Path

from .project import apply_ops, total
from .writer import no_emoji, template_hooks, wrap2

LONG_OK = {"speedrun", "tutorial", "day-in-life"}
# the parts of the screen Instagram / TikTok cover with buttons and the caption (fractions of the frame)
FIRST3 = ["hook_fast", "hook_text", "open_piece", "punch", "sound0"]   # the first 3 seconds
SAFE = dict(top=0.08, bottom=0.79, right=0.86, left=0.04)


def _hook(p):
    first = p["shots"][0]["id"] if p["shots"] else None
    return next((c for c in p["captions"] if c.get("pos", "top") == "top" and c.get("text", "").strip()
                 and (c.get("shot") == first or c["start"] < 0.5)), None)


def _sticker_size(o, sticker_dir):
    try:
        from PIL import Image
        with Image.open(Path(sticker_dir) / o["file"]) as im:
            return im.width, im.height
    except Exception:
        return 1, 1


def _ov_box(o, sticker_dir):
    w0, h0 = _sticker_size(o, sticker_dir)
    w = float(o.get("scale", 0.3))
    h = w * h0 / max(w0, 1) * 1080 / 1920
    return o["x"] - w / 2, o["y"] - h / 2, o["x"] + w / 2, o["y"] + h / 2


def _limits(p):
    fmt = (p.get("recipe") or {}).get("format") or ""
    long_ok = fmt in LONG_OK or (p.get("recipe") or {}).get("idea") in LONG_OK
    hi = 35 if long_ok else 25 if p.get("pace") == "asmr" else 20
    return 7, hi


def checks(p, sticker_dir):
    out = []
    T = total(p)
    if not p["shots"]:
        return out
    hook = _hook(p)
    first = p["shots"][0]["dur"]

    def add(id_, ok, title, detail, fix=None, how="server"):
        out.append(dict(id=id_, ok=bool(ok), title=title, detail=detail, fix=None if ok else fix, how=how))

    add("hook_fast", first <= 3.0 and (hook is None or hook["start"] <= 0.3),
        "Something happens in the first second",
        f"The first cut comes at {first:.1f}s. People decide in about a second whether to keep watching, "
        "so the opening should be short and the hook text should be there right away.",
        "Shorten the opening")
    words = len(no_emoji(hook["text"]).split()) if hook else 0
    add("hook_text", hook is not None and 2 <= words <= 8 and hook["text"].count("\n") <= 1,
        "A short, readable hook",
        ("There's no hook text on the opening. " if hook is None else f"Your hook is {words} words. ")
        + "A 3-8 word line at the top (\"wait till you see the end\", \"pov: …\") tells people why to stay.",
        "Write a hook")
    from . import opener
    fmt = (p.get("recipe") or {}).get("format")
    piece_first = (p["shots"][0].get("tease") or p["shots"][0]["media"] == p["shots"][-1]["media"]
                   or fmt in ("before-after", "question") or not opener.can_tease(p))
    add("open_piece", piece_first, "Shows the finished piece in the first second",
        "The cute result is what stops the scroll. Even a process reel can flash the finished piece for a second "
        "first, then jump back to the start: people stay to see how it was made.", "Open on the finished piece")
    o = p.get("opener") or {}
    add("punch", o.get("punch"), "The first frame moves",
        "A quick zoom that snaps out on the very first frame catches the eye while people are scrolling.",
        "Add a zoom punch")
    add("sound0", o.get("hit") or p.get("talk"), "A sound right at the start",
        "A little sound on the first frame (or your voice) tells people the reel has started and is worth the sound on.",
        "Add an opening sound")
    wide = [c for c in p["captions"] if c.get("text") and not c.get("auto")
            and max(len(line) for line in c["text"].split("\n")) > 24]
    add("fit", not wide, "Captions fit on the screen",
        "Long lines run off the edges on a phone. " + (f"Too long: \"{no_emoji(wide[0]['text'])[:40]}\"." if wide else ""),
        "Split them onto two lines")
    lo, hi = _limits(p)
    add("length", lo <= T <= hi, f"Short enough to finish ({lo}-{hi}s)",
        f"It's {T:.0f}s long. Shorter reels get watched to the end (and replayed) more often, and that's what "
        "the apps reward.", "Trim it to fit")
    mids = p["shots"][1:-1] or p["shots"]
    avg = sum(s["dur"] for s in mids) / len(mids)
    limit = 5.0 if p.get("pace") == "asmr" else 3.5
    add("pace", avg <= limit, "Quick cuts",
        f"Each step is on screen for about {avg:.1f}s. A new shot every 1.5-3.5s keeps attention"
        + (" (ASMR can be slower)." if p.get("pace") == "asmr" else "."), "Make it snappier")
    tail = T * 0.6
    has_q = any(c["end"] > tail and re.search(r"\?|👇|comment", c.get("text", "")) for c in p["captions"]) or any(
        o.get("end", 0) > tail and re.search(r"\?|👇|comment", o.get("text") or "") for o in p.get("overlays") or [])
    add("question", has_q, "Ends with a question",
        "A question near the end (\"keep it or gift it?\", \"rate it 1-10 👇\") gets comments, and comments "
        "make the app show your reel to more people.", "Add a question", how="client")
    add("loop", bool(p.get("loop")), "Loops back to the start",
        "When the end flows into the beginning, people often watch twice without noticing. Rewatches count a lot.",
        "Turn on the loop")
    bad = []
    if not (p.get("style") or {}).get("safe") and any(c.get("text", "").strip() and c.get("pos") in ("bottom", "bottom2")
                                                    for c in p["captions"]):
        bad.append("bottom captions")
    for o in p.get("overlays") or []:
        x0, y0, x1, y1 = _ov_box(o, sticker_dir)
        if x1 > SAFE["right"] + 0.02 or y1 > SAFE["bottom"] + 0.02 or y0 < SAFE["top"] - 0.02 or x0 < SAFE["left"] - 0.04:
            bad.append(o.get("text") or "a sticker")
    add("safe", not bad, "Text clear of the app's buttons",
        "Instagram and TikTok put the like/comment buttons on the right and your caption along the bottom. "
        + (f"These sit under them: {', '.join(bad[:4])}." if bad else ""), "Move them up")
    has_sound = bool((p.get("music") or {}).get("file")) or bool(p.get("voiceover"))
    add("sound", has_sound, "Has music or a voice",
        "Most people watch with the sound on; a reel with no music or voice feels empty. "
        "(Tip: after posting the no-music version, you can add a trending sound in the app.)",
        "Add an original song")
    return out


def fix(p, ids, data_dir, pid):
    """Apply the server-side fixes. Returns (project, notes)."""
    ids = set(ids)
    q = p
    notes = []
    T = total(q)
    if "hook_fast" in ids and q["shots"]:
        q, n = apply_ops(q, [{"op": "set_shot", "index": 0, "seconds": min(q["shots"][0]["dur"], 2.2)}])
        h = _hook(q)
        if h:
            h["start"] = 0.05
        notes.append("The opening is now quicker.")
    if "hook_text" in ids and q["shots"]:
        cur = _hook(q)
        hooks = (q.get("copy") or {}).get("hooks") or template_hooks(q, 5, (q.get("topic") or ""), None)
        good = [h["text"] for h in hooks if 2 <= len(no_emoji(h["text"]).split()) <= 8
                and (not cur or no_emoji(h["text"]) != no_emoji(cur["text"]).replace("\n", " "))]
        if good:
            q, _ = apply_ops(q, [{"op": "caption_for_shot", "index": 0, "text": wrap2(good[0])}])
            notes.append(f"New hook: {no_emoji(good[0])}")
    if ids & {"open_piece", "punch", "sound0"}:
        from . import opener
        opener.apply(q, {k: True for k, i in (("tease", "open_piece"), ("punch", "punch"), ("hit", "sound0")) if i in ids})
        notes.append("The first 3 seconds are punchier now.")
    lo, hi = _limits(q)
    T = total(q)
    if "length" in ids and q["shots"] and not lo <= T <= hi:
        target = (hi - 3) if T > hi else lo + 3
        ends = q["shots"][0]["dur"] + (q["shots"][-1]["dur"] if len(q["shots"]) > 1 else 0)
        mid = max(0.1, T - ends)
        k = max(0.3, min(3.0, (target - ends) / mid)) if len(q["shots"]) > 2 else 1
        # ASMR is about the real sound: show less of each step instead of speeding it (and its sound) up
        asmr = q.get("pace") == "asmr"
        q, _ = apply_ops(q, [{"op": "all_shots", "length_factor": k, "speed_factor": 1 / k if k < 1 and not asmr else 1}])
        if total(q) > hi and len(q["shots"]) > 1:      # still long: shorten the reveal too
            over = total(q) - (hi - 2)
            last = q["shots"][-1]
            q, _ = apply_ops(q, [{"op": "set_shot", "index": -1, "seconds": max(2.5, last["dur"] - over)}])
        notes.append(f"Now {total(q):.0f}s long.")
    if "pace" in ids:
        q, _ = apply_ops(q, [{"op": "all_shots", "speed_factor": 1.0 if q.get("pace") == "asmr" else 1.3, "length_factor": 0.72}])
        notes.append("Steps are quicker now.")
    if "fit" in ids:
        for c in q["captions"]:
            if c.get("text") and not c.get("auto") and max(len(x) for x in c["text"].split("\n")) > 24:
                c["text"] = wrap2(c["text"].replace("\n", " "), 20)
        notes.append("Long captions now fit.")
    if "loop" in ids:
        q["loop"] = True
        notes.append("Loop is on.")
    if "safe" in ids:
        q.setdefault("style", {})["safe"] = True
        sd = Path(data_dir) / pid / "stickers"
        for o in q.get("overlays") or []:
            x0, y0, x1, y1 = _ov_box(o, sd)
            room = SAFE["right"] - SAFE["left"]
            if x1 - x0 > room:                     # too wide to fit: shrink it
                o["scale"] = round(float(o.get("scale", 0.3)) * room / (x1 - x0), 3)
                x0, y0, x1, y1 = _ov_box(o, sd)
            w, h = x1 - x0, y1 - y0
            o["x"] = round(min(max(o["x"], SAFE["left"] + w / 2), SAFE["right"] - w / 2), 3)
            o["y"] = round(min(max(o["y"], SAFE["top"] + h / 2), SAFE["bottom"] - h / 2), 3)
        notes.append("Text moved clear of the buttons.")
    if "sound" in ids and q["shots"]:
        import random
        from . import tunes
        genre = random.choice(list(tunes.GENRES))
        seed = random.randrange(1, 10 ** 6)
        name = f"original-{genre}-{seed}.wav"
        md = Path(data_dir) / pid / "music"
        md.mkdir(parents=True, exist_ok=True)
        T = total(q)
        song = tunes.make(md / name, genre, T, T - q["shots"][-1]["dur"], seed=seed, bpm=q.get("bpm"))
        q["music"] = dict(file=name, offset=0.0, near=0.0, volume=0.8, resolved=0.0)
        notes.append(f"Added an original {song['label'].lower()} song.")
    return q, notes
