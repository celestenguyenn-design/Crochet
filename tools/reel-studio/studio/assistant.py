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

from . import claude
from .engine import FLAVORS, RAMP_LABELS, SFX_THEMES
from .project import PACES, apply_ops, beat

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("REEL_STUDIO_MODEL", "qwen2.5:7b")
# bigger = smarter (and slower): the best one installed is used automatically
BETTER = ["qwen2.5:32b", "qwen2.5:14b", "qwen3:14b", "qwen2.5:7b"]
_best = {"t": 0.0, "m": MODEL}


def model():
    """The smartest text model you've downloaded (checked every 30 s)."""
    import time
    if os.environ.get("REEL_STUDIO_MODEL"):
        return MODEL
    if time.time() - _best["t"] > 30:
        _best["t"] = time.time()
        try:
            with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
                have = {m["name"] for m in json.load(r).get("models", [])}
            _best["m"] = next((m for m in BETTER if m in have or m + ":latest" in have), MODEL)
        except Exception:
            pass
    return _best["m"]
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
{"op":"set_handle","text":"made by ..."}
{"op":"fix_quality"}   (sharper, less blurry video: brings zooms back within each clip's own resolution)"""

SYSTEM = """You are the editing assistant inside Reel Studio, a video editor for short 9:16 reels
(Instagram Reels, TikTok, YouTube Shorts) for a small handmade crochet and clay business.
The user tells you what they want in plain words. Reply with JSON only:
{"reply": "one or two friendly sentences saying what you changed (or a question if unclear)",
 "ops": [ ...operations... ]}
Use only these operations. Change only what was asked.
add_shot can only reuse a clip the user already uploaded (it never makes new footage): use it ONLY when the user
asks to add or include a clip. To change what a caption says, use caption_for_shot or set_caption, nothing else.
Never remove, move or add shots unless the user asks for that.
Numbering: the timeline shows Hook (index 0), Step 1 (index 1), Step 2 (index 2) ... and Reveal (the last, index -1).
"step 2" means index 2. "the end"/"the finished piece"/"the reveal" means index -1. "the beginning"/"the hook"/"the
first text" means index 0. "clip 2" means the second uploaded clip (see the clips list).
If the request can't be done with these operations, return no ops and say so in reply.
Examples:
"step 2 should say adding resin" -> {"reply":"...","ops":[{"op":"caption_for_shot","index":2,"text":"adding resin"}]}
"make the hook text say pov: you ordered a snowman" -> {"ops":[{"op":"caption_for_shot","index":0,"text":"pov: you ordered a snowman"}]}
"slow down step 3" -> {"ops":[{"op":"set_shot","index":3,"speed":1}]}
"zoom in more on step 1" -> {"ops":[{"op":"set_shot","index":1,"zoom":1.4}]}
"bigger text" -> {"ops":[{"op":"set_style","key":"size","value":1.2}]}
"no music" -> {"ops":[{"op":"set_music","file":null}]}
"take out step 4" -> {"ops":[{"op":"remove_shot","index":4}]}
"the last words should be ready to ship" -> {"ops":[{"op":"set_caption","index":<k from the Hint>,"text":"ready to ship"}]}
Use the user's exact words for any text, never shorten or reword them.
When the user names a part by what happens in it ("the resin part"), use the step whose caption mentions it (see Hint).
"put clip 3 right before the end" -> {"ops":[{"op":"add_shot","media":"<clip 3 NAME>","at":-1}]} Captions are short, lowercase, cute and a bit jokey.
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
    clipno = {m["name"]: k + 1 for k, m in enumerate(p["media"])}
    for i, s in enumerate(p["shots"]):
        sp = (s["out"] - s["in"]) / s["dur"] if s["kind"] == "video" else 0
        cap = next((c["text"] for c in p["captions"] if c.get("shot") == s["id"] and c.get("pos", "top") == "top"), "")
        lines.append(f"  index {i} = {label(p, i)}: clip {clipno.get(s['media'], '?')} ({s['media']}) {s['dur'] / b:.0f} beats "
                     f"({s['dur']:.1f}s) speed={sp:.1f}x ramp={s.get('ramp')} zoom={s['zoom'][0]:.2f} top caption={cap!r}")
    lines.append("captions (index k for set_caption/remove_caption):")
    for k, c in enumerate(p["captions"]):
        lines.append(f"  {k}: {c['start']:.1f}-{c['end']:.1f}s {c.get('pos')} {c['text']!r}")
    lines.append("clips the user uploaded (NAME for add_shot): " + ", ".join(f"clip {k + 1} = {m['name']}" for k, m in enumerate(p["media"])))
    return "\n".join(lines)


def label(p, i):
    """What the timeline calls shot i: Hook, Step 1, Step 2 ... Reveal."""
    n = len(p["shots"])
    i = i % n if n else 0
    return "Hook" if i == 0 else "Reveal" if i == n - 1 else f"Step {i}"


def ollama_status():
    """The AI that answers: Claude when it's signed in, else the free local one."""
    c = claude.status()
    if c["ready"]:
        return dict(running=True, models=[], model="Claude", ready=True, claude=True, installed=True)
    return dict(_local_status(), claude=False, installed=c["installed"])


def _local_status():
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
            models = [m["name"] for m in json.load(r).get("models", [])]
        best = model()
        return dict(running=True, models=models, model=best,
                    ready=any(m.split(":")[0] == best.split(":")[0] for m in models))
    except Exception:
        return dict(running=False, models=[], model=MODEL, ready=False)


def ask_ollama(p, message, history, songs):
    doc = (SYSTEM.replace("FONTS", ", ".join(FONTS)).replace("FLAVOR", "|".join(FLAVORS))
           .replace("RAMP", "|".join(RAMP_LABELS)).replace("SFX", "|".join(list(SFX_THEMES) + ["none"]))
           .replace("SONG", "one of: " + ", ".join(songs)))
    msgs = [dict(role="system", content=doc)]
    for h in (history or [])[-6:]:
        msgs.append(dict(role=h["role"], content=h["content"]))
    msgs.append(dict(role="user", content=f"Current project:\n{summarize(p)}\n\nRequest: {message}{hints(p, message)}"))
    if claude.ready():
        data = claude.ask("\n\n".join(f"[{m['role']}]\n{m['content']}" for m in msgs),
                          {"type": "object", "required": ["reply", "ops"], "properties": {
                              "reply": {"type": "string"}, "ops": {"type": "array", "items": {"type": "object"}}}})
    else:
        body = json.dumps(dict(model=model(), messages=msgs, stream=False, format="json",
                               options=dict(temperature=0.1))).encode()
        req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(json.load(r)["message"]["content"])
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


COMMON = set("the this that with your make change caption text should part step clip shot take into from more less "
             "slower faster bigger smaller wrong right also have want just like it's there here what when about "
             "ending start first last music".split())


def hints(p, message):
    """Point the AI at the step a request is about ("the resin part" -> the step whose text mentions resin)."""
    words = {w for w in re.findall(r"[a-z']{4,}", message.lower()) if w not in COMMON}
    out = []
    for w in sorted(words):
        hit = [i for i, s in enumerate(p["shots"])
               if any(w in c["text"].lower() for c in p["captions"] if c.get("shot") == s["id"])]
        if len(hit) == 1:
            out.append(f'"{w}" matches {label(p, hit[0])} (index {hit[0] if hit[0] < len(p["shots"]) - 1 else -1})')
    caps = p["captions"]
    n = len(p["shots"])
    if n and re.search(r"\b(end|ending|last|final|reveal|closing)\b", message, re.I):
        last = p["shots"][-1]["id"]
        k = next((k for k, c in enumerate(caps) if c.get("shot") == last and c.get("pos") == "bottom"), None)
        if k is None:
            k = next((k for k, c in enumerate(caps) if c.get("shot") == last and c["text"]), None)
        if k is not None:
            out.append(f'"the ending text" is caption {k} ("{caps[k]["text"]}"): change it with set_caption index {k}, '
                       f'do not remove it')
    if n and re.search(r"\b(hook|first text|opening|beginning|intro)\b", message, re.I):
        out.append("the hook text is caption_for_shot index 0")
    return ("\nHint: " + "; ".join(out) + ".") if out else ""


def split_asks(message):
    """A long prompt -> its separate requests, so the small AI handles one thing at a time."""
    parts = re.split(r"\n+|;|(?<=[.!?])\s+(?=[A-Za-z])|,?\s+(?:and also|also|and then|then|plus)\s+|,?\s+and\s+(?=(?:make|change|add|remove|take|put|move|use|set|turn|zoom|slow|speed|delete|cut|swap|switch)\b)|,\s+(?:and\s+)?(?=(?:make|change|add|remove|take|put|move|use|set|turn|zoom|slow|speed|delete|cut|swap|give|switch|have|let|i want|can you)\b)",
                     message.strip(), flags=re.I)
    asks = []
    for part in (x.strip(" ,.-•*") for x in parts if x):
        if not part:
            continue
        if asks and len(part.split()) < 2:       # "too", "please" ... belongs to the one before
            asks[-1] += " " + part
        else:
            asks.append(part)
    return asks[:10] or [message]


def describe(p, op):
    """What an edit really did, in plain words (checked after applying, never the AI's own claim)."""
    k = op.get("op")
    try:
        i = int(op.get("index", -1))
    except (TypeError, ValueError):
        i = -1
    where = label(p, i) if p["shots"] else ""
    if k == "caption_for_shot":
        return f'{where} text now says "{op.get("text", "")}"'
    if k == "set_caption":
        old = p["captions"][i]["text"] if -len(p["captions"]) <= i < len(p["captions"]) else ""
        return (f'"{old}" now says "{op["text"]}"' if op.get("text") else f'Changed the text "{old}"')
    if k == "add_caption":
        return f'Added text "{op.get("text", "")}"'
    if k == "remove_caption":
        old = p["captions"][i]["text"] if -len(p["captions"]) <= i < len(p["captions"]) else ""
        return f'Removed the text "{old}"' 
    if k == "set_shot":
        bits = [w for w, key in (("speed", "speed"), ("length", "beats"), ("zoom", "zoom"), ("slow-mo", "ramp"),
                                 ("sound", "mute"), ("framing", "focus")) if key in op]
        return f"{where}: changed {', '.join(bits) or 'the shot'}"
    if k == "all_shots":
        f = op.get("speed_factor") or op.get("length_factor") or 1
        return "All steps " + ("slower" if f < 1 else "faster" if f > 1 else "updated")
    if k == "remove_shot":
        return f"Took out {where}"
    if k == "move_shot":
        try:
            to = int(op.get("to", 0))
        except (TypeError, ValueError):
            to = 0
        n = len(p["shots"])
        to = n + to if to < 0 else to
        return f"Moved {where} " + ("to the start" if to <= 0 else "to the end" if to >= n - 1 else f"to be step {to}")
    if k == "add_shot":
        return f"Added another piece of {op.get('media')}"
    if k == "set_style":
        return f"Text {op.get('key')}: {op.get('value')}"
    if k == "set_flavor":
        return f"Look: {op.get('name')}"
    if k == "set_bpm":
        return f"Tempo {op.get('bpm')} BPM"
    if k == "set_music":
        return "Music off" if "file" in op and not op["file"] else "Music changed"
    if k == "set_clay_audio":
        return "Clip sounds adjusted"
    if k == "set_sfx":
        return "Sound effects changed"
    if k == "auto_edit":
        return "Made a fresh edit"
    if k == "fix_quality":
        return "Made the video sharper"
    if k == "set_handle":
        return f'Handle: {op.get("text")}'
    return k or "a change"


QUALITY = r"\b(quality|blurr?y|blur|fuzzy|grainy|pixel\w*|sharp\w*|crisp\w*|resolution|hd|4k|low.?res|soft)\b"


def chat(p, message, history=None, songs=()):
    """Returns (reply, new_project, ops, engine) ."""
    if re.search(QUALITY, message, re.I) and not re.search(r"\b(text|caption|font|words|music|song|sound)\b", message, re.I):
        q, notes = apply_ops(p, [{"op": "fix_quality"}])     # a quality request: no AI guessing, do the real fix
        tip = ("\nThe preview here is a smaller copy, so it always looks a bit softer: export to see the real quality. "
               "If it's still soft, the clips themselves may be low resolution (filming in 4K helps zoomed shots).")
        return "✓ " + notes[0] + tip, q, [{"op": "fix_quality"}], "builtin"
    try:
        ai = ollama_status()["running"]
    except Exception:
        ai = False
    if not ai:
        return _chat_one(p, message, history, songs, False)
    asks = split_asks(message)
    if len(asks) == 1:
        return _chat_one(p, message, history, songs, True)
    q, all_ops, lines = p, [], []
    for a in asks:
        try:
            _, ops = ask_ollama(q, a, None, list(songs))
        except Exception:
            ops = []
        ops, _ = guard(ops, a)
        done = []
        for op in ops:
            q2, notes = apply_ops(q, [op])
            if notes and not notes[0].startswith("Skipped"):
                done.append(describe(q, op))
                q = q2
                all_ops.append(op)
        lines.append(("✓ " + "; ".join(done)) if done else f'✗ Couldn\'t do: "{a}"')
    miss = sum(1 for x in lines if x.startswith("✗"))
    tail = ("\nFor the ✗ ones, try saying it a different way, with the step number (like \"step 2 should say adding resin\")."
            if miss else "")
    return f"Here's what I changed ({len(asks) - miss} of {len(asks)}):\n" + "\n".join(lines) + tail + where_shots_went(p, q), q, all_ops, "ai"


def _chat_one(p, message, history, songs, ai):
    engine = "builtin"
    try:
        if ai:
            reply, ops = ask_ollama(p, message, history, list(songs))
            engine = "ai"
        else:
            reply, ops = rule_based(p, message)
    except Exception as e:  # model error or bad JSON: fall back
        reply, ops = rule_based(p, message)
        reply = f"(The AI had trouble: {e}. Used built-in commands.) " + reply
    ops, dropped = guard(ops, message)
    if engine == "ai":                 # say what really changed, not what the AI claims
        done, q, applied = [], p, []
        for op in ops:
            q2, notes = apply_ops(q, [op])
            if notes and not notes[0].startswith("Skipped"):
                done.append(describe(q, op))
                q = q2
                applied.append(op)
        ops = applied
        if not ops:
            return (reply or "I couldn't do that one.") + " Nothing was changed.", p, [], engine
        return ("✓ " + "; ".join(done) if done else "✗ Nothing changed: try saying it with the step number.") + \
            ("\n(I left the shots as they were: say \"add clip 2 as step 3\" if you want one added.)" if dropped else "") + \
            where_shots_went(p, q), q, ops, engine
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
    "remove_caption": r"\b(remove|delete|take out|get rid|no (text|caption)|without)\b",
    "auto_edit": r"\b(fresh|redo|re-do|start over|from scratch|rebuild|new edit|re-edit|remake)\b",
}


def guard(ops, message):
    """Drop timeline changes nobody asked for (e.g. "fix the resin caption" must not add a shot)."""
    keep, dropped = [], []
    timing = re.search(r"\b(second|seconds|sec|longer|shorter|earlier|later|sooner|stay|time|timing|when)\b", message, re.I)
    placing = re.search(r"\b(top|bottom|higher|lower|middle|position|move the (text|caption|words))\b", message, re.I)
    for o in ops:
        if o.get("op") == "set_style" and o.get("key") in ("fill", "stroke", "stroke_w", "font", "size", "anim") and not \
                re.search(r"\b(text|caption|captions|font|words|letters|color|colour|outline|bigger|smaller|size|"
                          r"pink|white|black|red|blue|green|yellow|orange|purple|brown|cute|animation|animate)\b", message, re.I):
            dropped.append(o)
            continue
        if o.get("op") in ("set_caption", "caption_for_shot"):     # changing words must not shift or move the text
            o = {k: v for k, v in o.items() if (timing or k not in ("start", "end")) and (placing or k != "pos")}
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
