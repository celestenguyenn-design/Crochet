"""Project model: defaults, the automatic first edit, and the edit operations.

The same operations are used by the editor's buttons and by the AI assistant, so anything you
can ask for in the chat box is also a normal, undoable edit.
"""
import copy
import time
import uuid

from .engine import FLAVORS, RAMPS, SFX_THEMES

PACES = {  # beats per step, source speed, ramp
    "calm": dict(beats=6, speed=2.0, ramp="none", hook=4, reveal=10),
    "snappy": dict(beats=4, speed=3.0, ramp="slow-end", hook=3, reveal=8),
    "asmr": dict(beats=8, speed=1.0, ramp="none", hook=4, reveal=10),
}
POSITIONS = ("top", "middle", "bottom", "bottom2")


def new_project(name):
    return dict(
        id=uuid.uuid4().hex[:10], name=name or "Untitled reel", created=time.time(), version=1,
        bpm=88, snap=True, pace="calm", flavor="marshmallow", style={},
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
    length = min(d, max(0.3, dur * speed))
    if center is None:
        center = d / 2
    a = min(max(0.0, center - length / 2), max(0.0, d - length))
    return dict(id=_sid(), media=media["name"], kind="video", **{"in": round(a, 3), "out": round(a + length, 3)},
                dur=round(dur, 4), ramp=ramp, zoom=list(zoom), focus=list(focus), gains=None)


def auto_edit(p, pace=None, max_steps=7):
    """A first draft: hook on the finished piece, the best moment of each clip in order, reveal."""
    pace = pace or p.get("pace", "calm")
    cfg = PACES.get(pace, PACES["calm"])
    p["pace"] = pace
    media = sorted(p["media"], key=lambda m: m["name"])
    if not media:
        raise ValueError("Import some clips or photos first.")
    finale = media[-1]
    middle = media[:-1] if len(media) > 1 else media
    # if there are more clips than steps, keep the best-scoring ones (still in filming order)
    if len(middle) > max_steps:
        ranked = sorted(middle, key=lambda m: -(m["highlights"][0][2] if m.get("highlights") else 0.5))
        keep = {m["name"] for m in ranked[:max_steps]}
        middle = [m for m in middle if m["name"] in keep]

    def best_center(m, rank=0):
        hl = m.get("highlights") or []
        if len(hl) > rank:
            return (hl[rank][0] + hl[rank][1]) / 2
        return m.get("duration", 0) / 2

    shots = [make_shot(p, finale, cfg["hook"], speed=1.0, center=best_center(finale, 1 if len(finale.get("highlights") or []) > 1 else 0),
                       zoom=(1.25, 1.35))]
    for m in middle:
        shots.append(make_shot(p, m, cfg["beats"], speed=cfg["speed"], center=best_center(m), ramp=cfg["ramp"],
                               zoom=(1.0, 1.06)))
    shots.append(make_shot(p, finale, cfg["reveal"], speed=1.0, center=best_center(finale), zoom=(1.1, 1.3)))
    p["shots"] = shots
    b = beat(p)
    hook_end = shots[0]["dur"]
    reveal_start = total(p) - shots[-1]["dur"]
    caps = [dict(id=_sid(), start=0.05, end=round(hook_end, 3), text="wait for the end...", pos="top")]
    t = hook_end
    for i, s in enumerate(shots[1:-1]):
        caps.append(dict(id=_sid(), start=round(t, 3), end=round(t + s["dur"], 3), text="", pos="top"))
        t += s["dur"]
    caps.append(dict(id=_sid(), start=round(reveal_start + 0.45, 3), end=round(total(p), 3), text="ta-da!", pos="bottom"))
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
            c["start"], c["end"] = round(a + c.get("lead", 0), 3), round(b, 3)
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
        allowed = {"font", "size", "anim", "transition", "reveal", "grade", "fill", "stroke", "stroke_w"}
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
