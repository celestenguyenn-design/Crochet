"""Project model: defaults, the automatic first edit, and the edit operations.

The same operations are used by the editor's buttons and by the AI assistant, so anything you
can ask for in the chat box is also a normal, undoable edit.
"""
import copy
import time
import uuid

from .engine import FLAVORS, RAMPS, SFX_THEMES

PACES = {  # beats per step, source speed, ramp
    "calm": dict(beats=6, speed=2.0, ramp="none", hook=4, reveal=10, steps=4),
    "snappy": dict(beats=4, speed=3.0, ramp="slow-end", hook=3, reveal=8, steps=6),
    "asmr": dict(beats=8, speed=1.0, ramp="none", hook=4, reveal=10, steps=3),
}
POSITIONS = ("top", "middle", "bottom", "bottom2")


# Her caption look (the glow snowman reel she approved): Gaegu Bold, white letters, pink outline.
MY_TEXT = ("#ffffff", "#d0587e", 7)   # fill, outline, outline width
MY_FONT = "Gaegu-Bold"        # every reel uses it (still changeable per reel in the editor)
MY_SIZE = 86                  # Gaegu is a small-bodied font: it needs to be set bigger than the others

def new_project(name):
    return dict(
        id=uuid.uuid4().hex[:10], name=name or "Untitled reel", created=time.time(), version=1,
        bpm=88, snap=True, pace="calm", flavor="marshmallow", style={"font": MY_FONT},
        music=dict(file=None, offset="auto", near=2.0, volume=0.85, resolved=None),
        sfx=dict(theme="squish", volume=0.55, cuts=True, reveal=True),
        clay_audio=0.5, reveal=True, voiceover=None, media=[], shots=[], captions=[],
        handle="made by hookedbyceleste",
    )


def beat(p):
    return 60.0 / float(p.get("bpm") or 88)


def total(p):
    return sum(s["dur"] for s in p["shots"])


def _sid():
    return uuid.uuid4().hex[:8]


def make_shot(p, media, beats, speed=2.0, center=None, ramp="none", zoom=(1.0, 1.0), focus=(0.5, 0.5)):
    dur = beats * beat(p)
    if media["kind"] == "photo":
        return dict(id=_sid(), media=media["name"], kind="photo", **{"in": 0.0, "out": 0.0}, dur=round(dur, 4),
                    ramp="none", zoom=[1.0, 1.08], focus=list(focus), gains=None)
    d = media["duration"]
    lo, hi = keep_range(media)            # the part you picked when trimming (or the whole clip)
    length = min(hi - lo, max(0.3, dur * speed))
    if center is None:
        center = (lo + hi) / 2
    a = min(max(lo, center - length / 2), max(lo, hi - length))
    return dict(id=_sid(), media=media["name"], kind="video", **{"in": round(a, 3), "out": round(a + length, 3)},
                dur=round(dur, 4), ramp=ramp, zoom=list(zoom), focus=list(focus), gains=None)


def sharp_zoom(m):
    """How far a clip can zoom and stay sharp: 4K portrait ~1.65, 1080p portrait ~1.12, landscape 1.0."""
    room = min(float(m.get("width") or 1080) / 1080, float(m.get("height") or 1920) / 1920)
    return max(1.0, min(1.65, 1.12 * room))


def close_zoom(m):
    """How far a close-up goes: as far as a 4K clip stays sharp, and 1.3x on a 1080p clip (a little soft,
    but it's the close-up she liked on the snowman reel)."""
    return max(1.3, sharp_zoom(m))


def keep_range(m):
    """(start, end) of the part of a clip to use: what you trimmed it to, else all of it."""
    d = float(m.get("duration") or 0)
    k = m.get("keep")
    if k and len(k) == 2 and 0 <= k[0] < k[1] <= d + 0.05 and k[1] - k[0] >= 0.5:
        return float(k[0]), min(float(k[1]), d)
    return 0.0, d


def kept_highlights(m, window=4.0):
    """The clip's best moments inside the part you kept (made up evenly if none fall inside)."""
    hl = list(m.get("highlights") or [])
    if not m.get("keep") or m.get("kind") != "video":
        return hl
    lo, hi = keep_range(m)
    inside = [w for w in hl if lo - 0.5 <= w[0] and w[1] <= hi + 0.5]
    if inside:
        return inside
    n = max(1, int((hi - lo) // window))
    step = (hi - lo) / n
    return [[round(lo + i * step, 2), round(lo + (i + 1) * step, 2), 0.6] for i in range(n)]


def film_order(media):
    """Clips in the order they were filmed. Phones number them (IMG_5603, IMG_5604…), and that beats the order they
    were tapped in, which is often newest first. Any clip without a number: by name. Your prompt's order wins."""
    import re
    media = list(media)
    nums = {m["name"]: re.search(r"(?:IMG|DSC|DSCF|MVI|PXL|VID)_?(\d{4,})", m["name"], re.I) for m in media}
    if media and all(nums.values()):
        return sorted(media, key=lambda m: (m.get("order", 999), int(nums[m["name"]][1]), m["name"]))
    return sorted(media, key=lambda m: (m.get("order", 999), m["name"]))


def finale_of(media):
    """Which file shows the finished piece. Usually the last one, but a photo or a calm, detailed clip
    (the piece held still, turning slowly) near the end wins if it clearly looks more like a reveal."""
    if len(media) == 1:
        return media[0]
    n = len(media)
    vids = [m for m in media if m.get("stats")]
    lo = {k: min(m["stats"][k] for m in vids) for k in ("tail_motion", "tail_detail")} if vids else {}
    hi = {k: max(m["stats"][k] for m in vids) for k in ("tail_motion", "tail_detail")} if vids else {}

    def norm(m, k):
        return (m["stats"][k] - lo[k]) / max(hi[k] - lo[k], 1e-6)

    def score(i, m):
        order = i / (n - 1)
        if m["kind"] == "photo":
            return 0.55 + 0.45 * order
        if not m.get("stats") or len(vids) < 2:
            return 0.6 * order
        return 0.45 * order + 0.35 * (1 - norm(m, "tail_motion")) + 0.2 * norm(m, "tail_detail") - m["stats"].get("dark", 0)

    scores = [score(i, m) for i, m in enumerate(media)]
    best = max(range(n), key=lambda i: scores[i])
    return media[best] if scores[best] > scores[-1] + 0.15 else media[-1]


def auto_edit(p, pace=None, max_steps=7):
    """A first draft: hook on the finished piece, the best moment of each clip in order, reveal."""
    pace = pace or p.get("pace", "calm")
    cfg = PACES.get(pace, PACES["calm"])
    p["pace"] = pace
    # your own clips only (not the moving photos / studio backgrounds the AI tools made)
    media = film_order(m for m in p["media"] if not str(m["name"]).startswith(("alive-", "studio-"))
                    and not m.get("skip") and not m.get("prompt_skip"))       # your prompt's order, else filming order
    media = [dict(m, highlights=kept_highlights(m), all_highlights=m.get("highlights") or []) for m in media]     # only what you kept when trimming
    if not media:
        raise ValueError("Import some clips or photos first.")
    finale = (next((m for m in media if m.get("finale")), None)            # "end with clip 5"
              or next((m for m in media if m.get("vision_finale")), None)   # the clip the AI saw the finished piece in
              or finale_of(media))
    single = len(media) == 1 and finale["kind"] == "video"
    middle = [m for m in media if m is not finale] or [finale]
    # if there are more clips than steps, keep the best-scoring ones (still in filming order)
    if len(middle) > max_steps:
        ranked = sorted(middle, key=lambda m: -(m["highlights"][0][2] if m.get("highlights") else 0.5))
        keep = {m["name"] for m in ranked[:max_steps]}
        middle = [m for m in middle if m["name"] in keep]

    def center(w):
        return (w[0] + w[1]) / 2

    def framing(m, w, base, close=False):
        """Zoom in on the work when the clip is too wide (desk edges, the piece small in the middle)."""
        boxes = {(round(h[0], 2), round(h[1], 2)): b for h, b in zip(m.get("all_highlights") or [], m.get("boxes") or [])}
        key = (round(w[0], 2), round(w[1], 2)) if w else None
        x, y, z = boxes.get(key, (0.5, 0.5, 1.0)) if w else (0.5, 0.5, 1.0)
        z0 = max(base[0], min(sharp_zoom(m), z))   # zooming past the clip's own detail = blurry
        if close and key in boxes:                 # only when we know where the work is in the frame
            z0 = max(z0, close_zoom(m))
        return dict(zoom=(round(z0, 2), round(z0 + (base[1] - base[0]), 2)), focus=(x, y))

    # the finished piece: the hook and the reveal (one long recording: look near its end)
    lo_f, hi_f = keep_range(finale)
    fin_hl = [w for w in finale.get("fin_highlights") or [] if lo_f - 0.5 <= w[0] and w[1] <= hi_f + 0.5] \
        or list(finale.get("highlights") or [])
    reveal_w = fin_hl[0] if fin_hl else None
    hook_w = fin_hl[1] if len(fin_hl) > 1 else reveal_w
    reveal_c = center(reveal_w) if reveal_w else finale.get("duration", 0) / 2
    hook_c = center(hook_w) if hook_w else reveal_c
    if single:   # one long recording: it ends on the finished piece
        lo, dur = keep_range(finale)
        mid = (lo + dur) / 2
        reveal_c, hook_c = max(mid, dur - 2.8), max(mid, dur - 5.5)
        reveal_w = hook_w = None

    # steps: one per clip, and long clips (one long recording, a time-lapse) get several, in time order
    want = min(max_steps, max(len(middle), cfg.get("steps", 5)))
    alloc = {m["name"]: 1 for m in middle}
    longest = sorted((m for m in middle if m["kind"] == "video"), key=lambda m: -m.get("duration", 0))
    extra = want - len(middle)
    while extra > 0 and longest:
        grew = False
        for m in longest:
            if extra <= 0:
                break
            if m.get("duration", 0) >= 10 * (alloc[m["name"]] + 1) and len(m.get("highlights") or []) > alloc[m["name"]]:
                alloc[m["name"]] += 1
                extra -= 1
                grew = True
        if not grew:
            break
    shots = [make_shot(p, finale, cfg["hook"], speed=1.0, center=hook_c, **framing(finale, hook_w, (1.25, 1.35)))]
    for m in middle:
        hl = list(m.get("highlights") or [])
        src_len = cfg["beats"] * beat(p) * cfg["speed"]
        if single:   # don't reuse the ending
            hl = [w for w in hl if center(w) + src_len / 2 <= keep_range(m)[1] * 0.85] or hl[:1]
        top = max((w[2] for w in hl), default=0)
        k, picks = alloc[m["name"]], []
        for w in hl:                       # best first, only good moments, never overlapping
            if w[2] >= 0.55 * top and all(abs(center(w) - center(x)) >= src_len for x in picks):
                picks.append(w)
            if len(picks) >= k:
                break
        picks = sorted(picks, key=lambda w: w[0]) or [None]
        for w in picks:
            # one long recording from one angle: every other shot of the same clip is a close-up,
            # so two shots in a row never look like the same picture
            prev = shots[-1]
            close = m["kind"] == "video" and prev["media"] == m["name"] and not prev.get("close") and len(shots) > 1
            shots.append(make_shot(p, m, cfg["beats"], speed=cfg["speed"], center=center(w) if w else None,
                                   ramp=cfg["ramp"], **framing(m, w, (1.0, 1.06), close)))
            if close and shots[-1]["zoom"][0] >= 1.29:
                shots[-1]["close"] = True
    shots.append(make_shot(p, finale, cfg["reveal"], speed=1.0, center=reveal_c, **framing(finale, reveal_w, (1.1, 1.3))))
    p["shots"] = shots
    b = beat(p)
    hook_end = shots[0]["dur"]
    reveal_start = total(p) - shots[-1]["dur"]
    caps = [dict(id=_sid(), start=0.05, end=round(hook_end, 3), text="had to show you this one", pos="top")]
    t = hook_end
    for i, s in enumerate(shots[1:-1]):
        caps.append(dict(id=_sid(), start=round(t, 3), end=round(t + s["dur"], 3), text="", pos="top"))
        t += s["dur"]
    caps.append(dict(id=_sid(), start=round(reveal_start + 0.45, 3), end=round(total(p), 3), text="all done", pos="bottom"))
    if p.get("handle"):
        caps.append(dict(id=_sid(), start=round(reveal_start + 3 * b, 3), end=round(total(p), 3),
                         text=p["handle"], pos="bottom2"))
    p["captions"] = caps
    if pace == "asmr":
        p["clay_audio"] = max(p.get("clay_audio", 0.5), 0.8)
    p["music"]["resolved"] = None
    return p


def retime_captions(p, old_starts):
    """After shot changes, move step captions so they still sit on their shots."""
    starts, t = {}, 0.0
    for s in p["shots"]:
        starts[s["id"]] = (t, t + s["dur"])
        t += s["dur"]
    for c in p["captions"]:
        sid = c.get("shot")
        if sid in starts:
            a, b = starts[sid]
            c["start"] = round(a + c.get("lead", 0), 3)
            c["end"] = round(min(b, c["start"] + c["hold"]) if c.get("hold") else b, 3)
        c["start"] = min(c["start"], t)
        c["end"] = min(max(c["end"], c["start"] + 0.2), t)


def link_captions(p):
    """Remember which shot each caption belongs to (by start time), so they move together."""
    t = 0.0
    for s in p["shots"]:
        for c in p["captions"]:
            if t - 0.01 <= c["start"] < t + s["dur"] - 0.01 and "shot" not in c:
                c["shot"], c["lead"] = s["id"], round(c["start"] - t, 3)
        t += s["dur"]


# ---------------------------------------------------------------- operations


class OpError(ValueError):
    pass


def _shot(p, i):
    try:
        i = int(i)
        if i < 0:
            i += len(p["shots"])
        return p["shots"][i]
    except (ValueError, IndexError, TypeError):
        raise OpError(f"There's no shot {i}.")


def _cap(p, i):
    try:
        i = int(i)
        if i < 0:
            i += len(p["captions"])
        return p["captions"][i]
    except (ValueError, IndexError, TypeError):
        raise OpError(f"There's no caption {i}.")


def set_speed(p, s, speed):
    if s["kind"] != "video":
        return
    m = next((m for m in p["media"] if m["name"] == s["media"]), None)
    d = m["duration"] if m else s["out"]
    c = (s["in"] + s["out"]) / 2
    length = min(d, max(0.3, s["dur"] * max(0.25, min(float(speed), 60))))
    a = min(max(0.0, c - length / 2), max(0.0, d - length))
    s["in"], s["out"] = round(a, 3), round(a + length, 3)


def apply_op(p, op):
    """Apply one edit. Returns a short description of what changed."""
    kind = op.get("op")
    link_captions(p)
    b = beat(p)
    if kind == "set_flavor":
        name = op.get("name")
        if name not in FLAVORS:
            raise OpError(f"Unknown flavor {name!r}; try {', '.join(FLAVORS)}.")
        p["flavor"], p["style"] = name, {}
        return f"Flavor is now {name}."
    if kind == "set_style":
        key, val = op.get("key"), op.get("value")
        allowed = {"font", "size", "anim", "transition", "reveal", "grade", "fill", "stroke", "stroke_w", "safe", "enhance"}
        if key not in allowed:
            raise OpError(f"Can't change {key!r}.")
        if key in ("fill", "stroke") and isinstance(val, str) and val.startswith("#"):
            val = [int(val[i:i + 2], 16) for i in (1, 3, 5)]
        p.setdefault("style", {})[key] = val
        return f"Set {key} to {val}."
    if kind == "set_bpm":
        old = beat(p)
        p["bpm"] = float(op["bpm"])
        for s in p["shots"]:
            s["dur"] = round(s["dur"] / old * beat(p), 4)
        p["music"]["resolved"] = None
        retime_captions(p, None)
        return f"Tempo set to {p['bpm']:g} BPM."
    if kind == "set_shot":
        s = _shot(p, op.get("index"))
        if "beats" in op:
            speed = (s["out"] - s["in"]) / s["dur"] if s["kind"] == "video" else 0
            s["dur"] = round(max(0.5, float(op["beats"])) * b, 4)
            if s["kind"] == "video" and "speed" not in op and not op.get("keep_source"):
                set_speed(p, s, speed)
        if "seconds" in op:
            s["dur"] = round(max(0.3, float(op["seconds"])), 4)
        for key in ("in", "out"):
            if key in op:
                s[key] = round(max(0.0, float(op[key])), 3)
        if "speed" in op:
            set_speed(p, s, op["speed"])
        if "ramp" in op:
            if op["ramp"] not in RAMPS:
                raise OpError(f"Unknown ramp {op['ramp']!r}.")
            s["ramp"] = op["ramp"]
        if "zoom" in op:
            z = op["zoom"]
            s["zoom"] = [float(z), float(z) * 1.06] if not isinstance(z, (list, tuple)) else [float(z[0]), float(z[1])]
        if "focus" in op:
            s["focus"] = [float(op["focus"][0]), float(op["focus"][1])]
        if "mute" in op:
            s["mute"] = bool(op["mute"])
        if "media" in op:
            s["media"] = op["media"]
        retime_captions(p, None)
        return f"Updated shot {int(op.get('index')) + 1 if int(op.get('index')) >= 0 else 'last'}."
    if kind == "all_shots":
        factor = float(op.get("speed_factor", 1))
        beats_factor = float(op.get("length_factor", 1))
        for s in p["shots"][1:-1] if op.get("middle_only", True) else p["shots"]:
            speed = (s["out"] - s["in"]) / s["dur"] if s["kind"] == "video" else 0
            s["dur"] = round(max(2, round(s["dur"] / b * beats_factor)) * b, 4)
            if s["kind"] == "video":
                set_speed(p, s, speed * factor)
            if "ramp" in op:
                s["ramp"] = op["ramp"]
        retime_captions(p, None)
        p["music"]["resolved"] = None
        return "Updated every step."
    if kind == "remove_shot":
        s = _shot(p, op.get("index"))
        p["shots"].remove(s)
        p["captions"] = [c for c in p["captions"] if c.get("shot") != s["id"]]
        retime_captions(p, None)
        return "Removed a shot."
    if kind == "move_shot":
        s = _shot(p, op.get("index"))
        p["shots"].remove(s)
        to = int(op.get("to", 0))
        if to < 0:
            to = len(p["shots"]) + 1 + to
        p["shots"].insert(min(max(to, 0), len(p["shots"])), s)
        retime_captions(p, None)
        return "Moved a shot."
    if kind == "add_shot":
        m = next((m for m in p["media"] if m["name"] == op.get("media")), None)
        if not m:
            raise OpError(f"No media named {op.get('media')!r}.")
        center = op.get("center")
        if center is None and m.get("highlights"):
            center = sum(m["highlights"][0][:2]) / 2
        s = make_shot(p, m, float(op.get("beats", PACES[p.get("pace", "calm")]["beats"])),
                      speed=float(op.get("speed", 2.0)), center=center)
        at = int(op.get("at", max(0, len(p["shots"]) - 1)))
        if at < 0:                       # -1 = just before the reveal
            at = len(p["shots"]) + at
        p["shots"].insert(min(max(at, 0), len(p["shots"])), s)
        retime_captions(p, None)
        return f"Added {m['name']}."
    if kind == "set_caption":
        c = _cap(p, op.get("index"))
        for key in ("text", "pos", "start", "end"):
            if key in op:
                c[key] = op[key] if key in ("text", "pos") else round(float(op[key]), 3)
        if "start" in op or "end" in op:
            c.pop("shot", None)
        return "Caption updated."
    if kind == "caption_for_shot":
        s = _shot(p, op.get("index"))
        c = next((c for c in p["captions"] if c.get("shot") == s["id"] and c.get("pos", "top") == op.get("pos", "top")), None)
        if c is None:
            t = sum(x["dur"] for x in p["shots"][: p["shots"].index(s)])
            c = dict(id=_sid(), start=round(t, 3), end=round(t + s["dur"], 3), pos=op.get("pos", "top"),
                     shot=s["id"], lead=0)
            p["captions"].append(c)
        c["text"] = op.get("text", "")
        return "Caption set."
    if kind == "add_caption":
        c = dict(id=_sid(), start=round(float(op.get("start", 0)), 3), end=round(float(op.get("end", 2)), 3),
                 text=op.get("text", ""), pos=op.get("pos", "top"))
        p["captions"].append(c)
        return "Caption added."
    if kind == "remove_caption":
        p["captions"].remove(_cap(p, op.get("index")))
        return "Caption removed."
    if kind == "set_music":
        m = p["music"]
        for key in ("file", "volume", "near", "offset"):
            if key in op:
                m[key] = op[key]
        m["resolved"] = None
        return "Music updated." if m.get("file") else "Music off."
    if kind == "set_clay_audio":
        p["clay_audio"] = min(max(float(op.get("level", 0.5)), 0), 1)
        return f"Clip sound at {round(p['clay_audio'] * 100)}%."
    if kind == "set_sfx":
        sfx = p["sfx"]
        if "theme" in op:
            if op["theme"] not in SFX_THEMES and op["theme"] != "none":
                raise OpError(f"Unknown sound set {op['theme']!r}.")
            sfx["theme"] = op["theme"]
        for key in ("volume", "cuts", "reveal"):
            if key in op:
                sfx[key] = op[key]
        return "Sound effects updated."
    if kind == "auto_edit":
        auto_edit(p, op.get("pace"))
        return f"Made a fresh {p['pace']} edit."
    if kind == "fix_quality":
        # zooming past a clip's own detail enlarges pixels (soft, blurry video): bring each zoom back within it
        media = {m["name"]: m for m in p["media"]}
        changed = set()
        for s in p["shots"]:
            m = media.get(s["media"]) or {}
            cap = sharp_zoom(m)
            z0, z1 = s.get("zoom") or (1.0, 1.0)
            if max(z0, z1) > cap + 0.01:
                k = (cap - 1.0) / max(max(z0, z1) - 1.0, 1e-6)          # shrink the zoom, keep its gentle drift
                s["zoom"] = [round(1.0 + (z0 - 1.0) * k, 3), round(1.0 + (z1 - 1.0) * k, 3)]
                changed.add(s["id"])
            if s.get("punch") and cap < 1.2:
                s["punch"] = False
                changed.add(s["id"])
        n = len(changed)
        return (f"Made {n} shot{'s' if n != 1 else ''} sharper: each one now zooms only as far as your clip's "
                f"own detail allows.") if n else "Every shot is already as sharp as your clips allow."
    if kind == "set_handle":
        p["handle"] = op.get("text", "")
        return "Handle updated."
    raise OpError(f"Unknown edit {kind!r}.")


def apply_ops(p, ops):
    """Apply edits to a copy; returns (new project, [messages]). Bad edits are skipped and reported."""
    q = copy.deepcopy(p)
    notes = []
    for op in ops or []:
        try:
            notes.append(apply_op(q, op))
        except (OpError, KeyError, ValueError, TypeError) as e:
            notes.append(f"Skipped one change: {e}")
    q["version"] = q.get("version", 0) + 1
    return q, notes
