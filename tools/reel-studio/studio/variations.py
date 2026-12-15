"""Make 3 variations: the same edit with a different flavor, pace, hook and sound effects each.

Your steps, split screens, stickers and voiceover stay; each variation changes the look (flavor:
fonts, caption entrance, transition, reveal effect, color), the pace (calm / snappy / ASMR), the hook
caption and the sound-effect set. Every variation differs from the current reel and from the other
two, and flavors you haven't used lately are picked first so your feed doesn't repeat itself.
"""
import copy
import json
import random
import uuid
from pathlib import Path

from .engine import FLAVORS, SFX_THEMES
from .project import apply_ops, total
from .writer import template_hooks, wrap2

PACE_OPS = {
    "calm": dict(ops=[{"op": "all_shots", "speed_factor": 0.8, "length_factor": 1.25, "ramp": "none"}],
                 clay=None, music=None, label="Calm"),
    "snappy": dict(ops=[{"op": "all_shots", "speed_factor": 1.4, "length_factor": 0.75, "ramp": "slow-end"}],
                   clay=None, music=None, label="Snappy"),
    "asmr": dict(ops=[{"op": "all_shots", "speed_factor": 0.6, "length_factor": 1.4, "ramp": "none"}],
                 clay=0.95, music=0.35, label="ASMR"),
}
FLAVOR_SFX = {"classic": "leaf", "marshmallow": "bubble", "sticker": "pluck", "journal": "wood", "bubbly": "bubble",
              "airy": "leaf"}


def recent_usage(data_dir, skip=None):
    """How often each flavor / sound set was used in your recent reels (newest weigh most)."""
    files = sorted(Path(data_dir).glob("*/project.json"), key=lambda f: -f.stat().st_mtime)[:12]
    fl, sx = {k: 0.0 for k in FLAVORS}, {k: 0.0 for k in SFX_THEMES}
    for rank, f in enumerate(files):
        if f.parent.name == skip:
            continue
        try:
            p = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        w = 1.0 / (1 + rank)
        if p.get("flavor") in fl:
            fl[p["flavor"]] += w
        if (p.get("sfx") or {}).get("theme") in sx:
            sx[p["sfx"]["theme"]] += w
    return fl, sx


def fresh_look(data_dir, skip=None, seed=None):
    """A flavor and sound set you haven't used much lately (for new reels)."""
    rng = random.Random(seed)
    fl, sx = recent_usage(data_dir, skip)
    flavor = min(fl, key=lambda k: (fl[k], rng.random()))
    theme = min(sx, key=lambda k: (sx[k], k != FLAVOR_SFX.get(flavor), rng.random()))
    return flavor, theme


def plan(p, data_dir, seed=None):
    rng = random.Random(seed)
    fl, sx = recent_usage(data_dir, p["id"])
    flavors = sorted((k for k in FLAVORS if k != p.get("flavor")), key=lambda k: (fl[k], rng.random()))[:3]
    themes = sorted((k for k in SFX_THEMES if k != (p.get("sfx") or {}).get("theme")), key=lambda k: (sx[k], rng.random()))
    paces = [k for k in PACE_OPS if k != p.get("pace")] + [p.get("pace") or "calm"]
    current_hook = next((c["text"] for c in p.get("captions", []) if c.get("pos") == "top" and c.get("text")), "")
    hooks = template_hooks(p, 3, seed=rng.random(), avoid=[current_hook])
    out = []
    for i in range(3):
        flavor = flavors[i % len(flavors)]
        # prefer the sound set that suits the flavor, as long as no other variation has it
        used = {v["sfx"] for v in out}
        pref = FLAVOR_SFX.get(flavor)
        theme = pref if pref in themes and pref not in used else next(t for t in themes if t not in used)
        out.append(dict(id=uuid.uuid4().hex[:6], n=i + 1, flavor=flavor, pace=paces[i % len(paces)], sfx=theme,
                        hook=hooks[i]["text"], hook_style=hooks[i]["style"]))
    return out


def build(p, v):
    """The project as this variation (a copy; the original isn't changed)."""
    q = copy.deepcopy(p)
    old_total = total(q) or 1
    pace = PACE_OPS[v["pace"]]
    ops = [{"op": "set_flavor", "name": v["flavor"]}, {"op": "set_sfx", "theme": v["sfx"]}] + pace["ops"]
    q, _ = apply_ops(q, ops)
    q["pace"] = v["pace"]
    if pace["clay"] is not None:
        q["clay_audio"] = max(q.get("clay_audio", 0.5), pace["clay"])
    if pace["music"] is not None and q["music"].get("file"):
        q["music"]["volume"] = min(q["music"].get("volume", 0.85), pace["music"])
    if q["shots"]:
        q, _ = apply_ops(q, [{"op": "caption_for_shot", "index": 0, "text": wrap2(v["hook"])}])
    k = total(q) / old_total   # keep stickers in the same place relative to the edit
    for o in q.get("overlays") or []:
        o["start"], o["end"] = round(o["start"] * k, 2), round(min(total(q), o["end"] * k), 2)
    q["variation_of"] = dict(id=p["id"], n=v["n"], hook_style=v.get("hook_style"))
    q["name"] = f"{p['name']} · v{v['n']} {v['flavor']}"
    return q
