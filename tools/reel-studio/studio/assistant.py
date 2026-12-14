"""The "tell it what you want" box.

Uses a free AI model running on your own computer through Ollama (https://ollama.com), so
there's no subscription. Install Ollama, then run `ollama pull qwen2.5:7b` once. If Ollama
isn't running, a built-in phrase matcher still understands common requests
("slower", "flavor bubbly", "caption 2: tiny ears", "louder clay sounds", ...).

The model never edits the project directly: it answers with a list of operations
(studio/project.py), which are checked and applied like any other undoable edit.
"""
import json
import os
import re
import urllib.request

from .engine import FLAVORS, RAMP_LABELS, SFX_THEMES
from .project import PACES, apply_ops, beat

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("REEL_STUDIO_MODEL", "qwen2.5:7b")
FONTS = ["Fredoka-SemiBold", "Sniglet-ExtraBold", "DynaPuff-Medium", "Chewy-Regular", "Baloo2-Bold",
         "Gaegu-Bold", "Mali-SemiBold", "Quicksand-Bold", "Nunito-ExtraBold"]

OPS_DOC = """Operations (indexes start at 0; -1 = last):
{"op":"set_flavor","name":FLAVOR}
{"op":"set_style","key":"font|size|anim|transition|reveal|grade|fill|stroke|stroke_w","value":...}
   fonts: FONTS; anim: fade|pop|bounce|slide|type|words; transition: cut|flash|dip|zoom|whip|crossfade;
   reveal: sparkles|hearts|confetti|bubbles|petals|none; grade: cozy|soft|clean|film; fill/stroke: "#rrggbb"
{"op":"set_bpm","bpm":60-140}
{"op":"set_shot","index":i, "beats":n, "speed":x (1 = real time), "ramp":RAMP, "zoom":z, "focus":[x,y], "mute":bool}
{"op":"all_shots","speed_factor":f, "length_factor":f, "ramp":RAMP}   (affects the middle steps; f<1 = slower/shorter)
{"op":"remove_shot","index":i}   {"op":"move_shot","index":i,"to":j}   {"op":"add_shot","media":NAME,"at":j}
{"op":"caption_for_shot","index":i,"text":"...","pos":"top|bottom|bottom2"}
{"op":"set_caption","index":k,"text":"...","pos":...,"start":s,"end":s}  {"op":"remove_caption","index":k}
{"op":"add_caption","start":s,"end":s,"text":"...","pos":"top"}
{"op":"set_music","file":SONG or null,"volume":0-1}
{"op":"set_clay_audio","level":0-1}    (the clips' own sounds, e.g. clay squishes; only plays on shots at <=3x)
{"op":"set_sfx","theme":SFX,"volume":0-1,"cuts":bool,"reveal":bool}
{"op":"auto_edit","pace":"calm|snappy|asmr"}   (rebuilds the whole timeline: only if asked for a fresh edit)
{"op":"set_handle","text":"made by ..."}"""

SYSTEM = """You are the editing assistant inside Reel Studio, a video editor for short 9:16 reels
(Instagram Reels, TikTok, YouTube Shorts) for a small handmade crochet and clay business.
The user tells you what they want in plain words. Reply with JSON only:
{"reply": "one or two friendly sentences saying what you changed (or a question if unclear)",
 "ops": [ ...operations... ]}
Use only these operations. Change only what was asked.
add_shot can only reuse a clip the user already uploaded (it never makes new footage): use it ONLY when the user
asks to add or include a clip. To change what a caption says, use caption_for_shot or set_caption, nothing else.
Never remove, move or add shots unless the user asks for that. Captions are short, lowercase, cute and a bit jokey.
Good short-form habits: hook in the first 2 seconds, each step 3-5 s, process clips at 1-3x so viewers
can see the work, finished piece revealed at the end on a beat.
""" + OPS_DOC


def summarize(p):
    b = beat(p)
    lines = [f"flavor={p.get('flavor')} style={json.dumps(p.get('style') or {})} bpm={p.get('bpm')} "
             f"pace={p.get('pace')} total={sum(s['dur'] for s in p['shots']):.1f}s",
             f"music={p['music'].get('file')} vol={p['music'].get('volume')} clay_audio={p.get('clay_audio')} "
             f"sfx={p['sfx'].get('theme')}",
             "shots:"]
    for i, s in enumerate(p["shots"]):
        sp = (s["out"] - s["in"]) / s["dur"] if s["kind"] == "video" else 0
        cap = next((c["text"] for c in p["captions"] if c.get("shot") == s["id"] and c.get("pos") == "top"), "")
        lines.append(f"  {i}: {s['media']} {s['dur'] / b:.0f} beats ({s['dur']:.1f}s) speed={sp:.1f}x "
                     f"ramp={s.get('ramp')} zoom={s['zoom'][0]:.2f} caption={cap!r}")
    lines.append("captions:")
    for k, c in enumerate(p["captions"]):
        lines.append(f"  {k}: {c['start']:.1f}-{c['end']:.1f}s {c.get('pos')} {c['text']!r}")
    lines.append("media: " + ", ".join(m["name"] for m in p["media"]))
    return "\n".join(lines)


def ollama_status():
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
            models = [m["name"] for m in json.load(r).get("models", [])]
        return dict(running=True, models=models, model=MODEL,
                    ready=any(m.split(":")[0] == MODEL.split(":")[0] for m in models))
    except Exception:
        return dict(running=False, models=[], model=MODEL, ready=False)


def ask_ollama(p, message, history, songs):
    doc = (SYSTEM.replace("FONTS", ", ".join(FONTS)).replace("FLAVOR", "|".join(FLAVORS))
           .replace("RAMP", "|".join(RAMP_LABELS)).replace("SFX", "|".join(list(SFX_THEMES) + ["none"]))
           .replace("SONG", "one of: " + ", ".join(songs)))
    msgs = [dict(role="system", content=doc)]
    for h in (history or [])[-6:]:
        msgs.append(dict(role=h["role"], content=h["content"]))
    msgs.append(dict(role="user", content=f"Current project:\n{summarize(p)}\n\nRequest: {message}"))
    body = json.dumps(dict(model=MODEL, messages=msgs, stream=False, format="json",
                           options=dict(temperature=0.3))).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        content = json.load(r)["message"]["content"]
    data = json.loads(content)
    ops = data.get("ops") or []
    if isinstance(ops, dict):
        ops = [ops]
    return str(data.get("reply", "Done!")), [o for o in ops if isinstance(o, dict)]


# ---------------------------------------------------------------- built-in phrases

NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
       "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def _idx(word):
    """Step number as shown on the timeline: hook = 0, step 1 = 1 ..., last/reveal = -1."""
    word = word.lower()
    if word in ("hook", "intro", "zero"):
        return 0
    if word in ("last", "reveal", "end", "final"):
        return -1
    if word in NUM:
        return NUM[word]
    return int(word)


def rule_based(p, message):
    m = message.lower().strip()
    ops, said = [], []
    # caption N: text  /  caption for shot N "text"
    cm = re.match(r"(?:change |set |make )?(?:the )?(?:caption|text)(?: for)?(?: step)?\s*(\d+|\w+)\s*(?:to|:|=)\s*[\"']?(.+?)[\"']?$",
                  message.strip(), re.I)
    if cm:
        try:
            ops.append(dict(op="caption_for_shot", index=_idx(cm.group(1)), text=cm.group(2)))
            said.append("Caption changed.")
        except ValueError:
            pass
    for name in FLAVORS:
        if re.search(rf"\b{name}\b", m):
            ops.append(dict(op="set_flavor", name=name))
            said.append(f"Switched to the {name} flavor.")
    for f in FONTS:
        if f.split("-")[0].lower() in m:
            ops.append(dict(op="set_style", key="font", value=f))
            said.append(f"Font is now {f.split('-')[0]}.")
    if re.search(r"\b(slower|slow it down|too fast|calmer|more relaxed)\b", m):
        ops.append(dict(op="all_shots", speed_factor=0.7, length_factor=1.0))
        said.append("Slowed the steps down so the work is easier to see.")
    if re.search(r"\b(faster|speed it up|too slow|snappier|quicker)\b", m):
        ops.append(dict(op="all_shots", speed_factor=1.4, length_factor=0.75))
        said.append("Made it snappier.")
    if re.search(r"\bshorter\b", m):
        ops.append(dict(op="all_shots", speed_factor=1.25, length_factor=0.75))
        said.append("Shortened every step.")
    if re.search(r"\blonger\b", m):
        ops.append(dict(op="all_shots", speed_factor=0.85, length_factor=1.33))
        said.append("Made every step longer.")
    if re.search(r"slow[- ]?mo|speed ramp|ramp", m):
        ops.append(dict(op="all_shots", ramp="hero"))
        said.append("Added slow-mo in the middle of each step.")
    if re.search(r"(louder|more|turn up).*(clay|asmr|real|original|squish)", m):
        ops.append(dict(op="set_clay_audio", level=min(1, p.get("clay_audio", 0.5) + 0.3)))
        said.append("Turned the clay sounds up.")
    if re.search(r"(quieter|less|turn down|no|mute).*(clay|asmr|real|original|squish)", m):
        ops.append(dict(op="set_clay_audio", level=0 if re.search(r"\b(no|mute)\b", m) else max(0, p.get("clay_audio", 0.5) - 0.3)))
        said.append("Turned the clay sounds down.")
    if re.search(r"\b(no|without|remove|mute) (the )?music\b", m):
        ops.append(dict(op="set_music", file=None))
        said.append("Music off.")
    if re.search(r"(quieter|lower|softer).*music|music.*(quieter|lower|softer)", m):
        ops.append(dict(op="set_music", volume=max(0.2, p["music"].get("volume", 0.85) - 0.2)))
        said.append("Music turned down.")
    for theme in SFX_THEMES:
        if re.search(rf"\b{theme}\b.*(sound|sfx|pop)|(sound|sfx|pop).*\b{theme}\b", m):
            ops.append(dict(op="set_sfx", theme=theme))
            said.append(f"Using the {theme} sound effects.")
    for r in ("hearts", "confetti", "bubbles", "petals", "sparkles"):
        if re.search(rf"\b{r}\b", m):
            ops.append(dict(op="set_style", key="reveal", value=r))
            said.append(f"The reveal now has {r}.")
    for pace in PACES:
        if re.search(rf"\b(re-?edit|fresh|new edit|start over|auto).*\b{pace}\b|\b{pace} (edit|version)", m):
            ops.append(dict(op="auto_edit", pace=pace))
            said.append(f"Made a fresh {pace} edit.")
    rm = re.search(r"(?:remove|delete|cut) (?:the )?(?:shot|step|clip) (\d+|\w+)", m)
    if rm:
        try:
            ops.append(dict(op="remove_shot", index=_idx(rm.group(1))))
            said.append(f"Removed step {rm.group(1)}.")
        except ValueError:
            pass
    bm = re.search(r"(\d{2,3})\s*bpm", m)
    if bm:
        ops.append(dict(op="set_bpm", bpm=int(bm.group(1))))
        said.append(f"Tempo {bm.group(1)} BPM.")
    if not ops:
        return ("I couldn't match that with my built-in commands. Try things like \"slower\", "
                "\"bubbly flavor\", \"caption 2: tiny ears\", \"louder clay sounds\", \"hearts\", "
                "\"fresh snappy edit\". For anything you can say in your own words, turn on the free AI "
                "(see the ✨ button)."), []
    return " ".join(said), ops


def chat(p, message, history=None, songs=()):
    """Returns (reply, new_project, ops, engine) ."""
    engine = "builtin"
    try:
        if ollama_status()["running"]:
            reply, ops = ask_ollama(p, message, history, list(songs))
            engine = "ai"
        else:
            reply, ops = rule_based(p, message)
    except Exception as e:  # model error or bad JSON: fall back
        reply, ops = rule_based(p, message)
        reply = f"(The AI had trouble: {e}. Used built-in commands.) " + reply
    ops, dropped = guard(ops, message)
    q, notes = apply_ops(p, ops)
    skipped = [n for n in notes if n.startswith("Skipped")]
    if skipped:
        reply += " " + " ".join(skipped)
    if dropped:          # the model's reply may mention what it wanted to do: say plainly what really happened
        reply = re.sub(r"(,?\s*(and |then |also |plus )*|^|(?<=[.!?])\s*)(i |i've |i have )?(added|removed|moved|rebuilt|inserted)\b[^.!?]*", "", reply, flags=re.I).strip()
        reply = re.sub(r"\s+([.!?])", r"\1", reply)
        reply = re.sub(r"([.!?])[.!?]+", r"\1", reply).strip(" ,.")
        if len(re.sub(r"[^a-z]", "", reply.lower())) < 3:
            reply = "Done."
        elif reply[-1] not in ".!?":
            reply += "."
        reply = (reply + " " if reply else "") + "(I left the shots as they were: say \"add clip 2 as step 3\" if you want one added.)"
    reply += where_shots_went(p, q)
    return reply, q, ops, engine


ASKS = {
    "add_shot": r"\b(add|include|insert|put in|another|extra|one more|use (clip|the|my)|bring back)\b",
    "remove_shot": r"\b(remove|delete|cut|drop|take out|get rid|skip|lose)\b",
    "move_shot": r"\b(move|swap|switch|reorder|order|before|after|first|last|end with|start with|put)\b",
    "auto_edit": r"\b(fresh|redo|re-do|start over|from scratch|rebuild|new edit|re-edit|remake)\b",
}


def guard(ops, message):
    """Drop timeline changes nobody asked for (e.g. "fix the resin caption" must not add a shot)."""
    keep, dropped = [], []
    for o in ops:
        rule = ASKS.get(o.get("op"))
        (dropped if rule and not re.search(rule, message, re.I) else keep).append(o)
    return keep, dropped


def where_shots_went(p, q):
    """Say exactly where an added shot is, so it can be found in the timeline."""
    before = {s["id"] for s in p["shots"]}
    out = []
    for i, s in enumerate(q["shots"]):
        if s["id"] not in before:
            out.append(f" The added shot is step {i + 1} of {len(q['shots'])} in the timeline: another piece of your clip "
                       f"{s['media']} (it reuses clips you already added; it can't make new footage).")
    return "".join(out)
