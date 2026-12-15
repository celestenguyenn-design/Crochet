"""The first 3 seconds: what decides if people keep watching.

- tease: open on ~1 s of the finished piece, then jump back to the start ("wait for it" without saying it)
- punch: the first shot starts zoomed in and snaps out (a pattern interrupt that stops the thumb)
- hit: a sound right on the first frame
- bar: a thin progress bar (people see it's short, so they stay to the end)
- behind: the hook in big letters behind you / your piece (depth text)
"""
import uuid

from .writer import no_emoji, wrap2

TEASE = 1.1
TEASE_FORMATS = {"speedrun", "asmr", "tutorial", "pov", "small-biz"}


def hook_caption(p):
    first = p["shots"][0]["id"] if p["shots"] else None
    return next((c for c in p["captions"] if c.get("pos", "top") == "top" and c.get("text", "").strip()
                 and (c.get("shot") == first or c["start"] < 0.5)), None)


def _shift(p, at, d, skip=None):
    """Move everything from time `at` on by d seconds (captions, their words, stickers, the voiceover)."""
    for c in p.get("captions", []):
        if c is skip or c["start"] < at - 1e-3:
            continue
        c["start"] = round(max(0.0, c["start"] + d), 3)
        c["end"] = round(max(c["start"] + 0.2, c["end"] + d), 3)
        if c.get("words"):
            c["words"] = [[w, round(a + d, 3), round(b + d, 3)] for w, a, b in c["words"]]
    for o in p.get("overlays") or []:
        if o.get("start", 0) >= at - 1e-3:
            o["start"] = round(max(0.0, o["start"] + d), 3)
            o["end"] = round(max(o["start"] + 0.2, o.get("end", 0) + d), 3)
    v = p.get("voiceover")
    if v and float(v.get("start", 0)) >= at - 1e-3:
        v["start"] = round(max(0.0, float(v["start"]) + d), 3)


def has_tease(p):
    return bool(p["shots"]) and bool(p["shots"][0].get("tease"))


def can_tease(p):
    sh = [s for s in p["shots"] if not s.get("tease")]
    return len(sh) > 1 and sh[0]["media"] != sh[-1]["media"]


def set_tease(p, on):
    hook = hook_caption(p)
    if on and not has_tease(p) and can_tease(p):
        fin = p["shots"][-1]
        t = dict(fin, id=uuid.uuid4().hex[:8], dur=TEASE, tease=True, ramp="none", punch=False)
        if fin["kind"] == "video":
            span = fin["out"] - fin["in"]
            a = fin["in"] + max(0.0, span * 0.55 - TEASE / 2)
            t["in"], t["out"] = round(a, 3), round(min(fin["out"], a + TEASE), 3)
            t["dur"] = round(t["out"] - t["in"], 3)
        t.pop("orig", None)
        _shift(p, 0.0, t["dur"], skip=hook)
        p["shots"].insert(0, t)
    elif not on and has_tease(p):
        t = p["shots"].pop(0)
        _shift(p, t["dur"], -t["dur"], skip=hook)
    if hook:      # the hook stays on screen through the opening
        hook.pop("shot", None)
        hook["start"] = 0.05
        first = p["shots"][0]["dur"] + (p["shots"][1]["dur"] if has_tease(p) and len(p["shots"]) > 1 else 0)
        hook["end"] = round(min(max(first, 1.6), 3.2), 3)
    return p


def set_hook(p, text, behind=None):
    hook = hook_caption(p)
    if text is not None:
        text = wrap2(no_emoji(text).strip() if behind else text.strip())
        if hook:
            hook["text"] = text
        else:
            hook = dict(id=uuid.uuid4().hex[:8], start=0.05, end=round(min(p["shots"][0]["dur"], 3.0), 3),
                        text=text, pos="top")
            p["captions"].insert(0, hook)
    if hook and behind is not None:
        hook["behind"] = bool(behind)
        if behind:
            hook["text"] = no_emoji(hook["text"]).strip()
    return p


def apply(p, opts):
    """opts: tease, punch, hit, bar (bools), hook (text), behind (bool). Missing keys are left alone."""
    if "tease" in opts:
        set_tease(p, bool(opts["tease"]))
    o = dict(p.get("opener") or {})
    for k in ("punch", "hit", "bar"):
        if k in opts:
            o[k] = bool(opts[k])
    p["opener"] = o
    if "punch" in opts and p["shots"]:
        p["shots"][0]["punch"] = bool(o.get("punch"))
    if "hook" in opts or "behind" in opts:
        set_hook(p, opts.get("hook"), opts.get("behind"))
    if p.get("sfx") is not None and o.get("hit") and p["sfx"].get("theme") in (None, "none"):
        p["sfx"]["theme"] = "pluck"
    return p


def auto(p, fmt, rng, depth_ok=False):
    """What Make a reel for me does to every reel's opening."""
    words = len(no_emoji((hook_caption(p) or {}).get("text", "")).split())
    opts = dict(punch=True, hit=True, bar=rng.random() < 0.4, tease=fmt in TEASE_FORMATS)
    if depth_ok and 1 <= words <= 5 and not p.get("fast") and rng.random() < 0.5:
        opts["behind"] = True
    return apply(p, opts)


def state(p):
    o = p.get("opener") or {}
    h = hook_caption(p)
    return dict(tease=has_tease(p), can_tease=can_tease(p) or has_tease(p), punch=bool(o.get("punch")),
                hit=bool(o.get("hit")), bar=bool(o.get("bar")), hook=(h or {}).get("text", ""),
                behind=bool((h or {}).get("behind")))
