"""Your prompt for "Make a reel for me": say what you want and what to use, in your own words.

    "cozy reel of my snowman, only use clips 1, 3 and 5, end with clip 5, about 20 seconds,
     hook: "he needed a scarf", no music"

Turns into choices the reel maker follows: which clips to use or skip, which one is the finished piece,
the order, vibe, kind of reel, pace, length, music on/off, an AI voice, the hook and the ending line.
Uses the free local AI (Ollama) when it's on, and a built-in phrase reader when it isn't. Anything it
can't place is left to the reel maker, and you see exactly what it understood.
"""
import json
import re
import urllib.request

from . import claude
from .assistant import OLLAMA, model, ollama_status

VIBES = ("surprise", "cute", "cozy", "asmr", "upbeat", "calm")
FORMATS = ("order-with-me", "end-first", "asmr", "speedrun", "small-biz", "before-after", "tutorial", "question", "pov", "showcase")
PACES = ("calm", "snappy", "asmr")
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
       "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8}


def _nums(text, n_clips):
    """'1, 3 and 5' / '2-4' / 'three' -> [1, 3, 5] (1-based, within the clip count)."""
    out = []
    text = re.sub(r"\b(" + "|".join(NUM) + r")\b", lambda m: str(NUM[m.group(1)]), text.lower())
    for a, b in re.findall(r"(\d+)\s*(?:-|to|through)\s*(\d+)", text):
        out += list(range(int(a), int(b) + 1))
    text = re.sub(r"(\d+)\s*(?:-|to|through)\s*(\d+)", " ", text)
    out += [int(x) for x in re.findall(r"\d+", text)]
    seen = []
    for x in out:
        if 1 <= x <= n_clips and x not in seen:
            seen.append(x)
    return seen


CLIPS = r"(?:clips?|videos?|vids?|photos?|pics?|pictures?|#)\s*((?:#?\d+|one|two|three|four|five|six|seven|eight|nine|ten)" \
        r"(?:\s*(?:,|and|&|-|to|through|or)\s*#?(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten))*)"
LAST_CLIP = r"(?:the\s+)?(?:last|final)\s+(?:clip|video|one|photo)"


def rules(prompt, clips):
    """The built-in reader: common phrasings, no AI needed."""
    t = " " + " ".join((prompt or "").split()) + " "
    n = len(clips)
    low = t.lower()
    # "the first video" / "the last clip" / "second photo" -> "clip 1" / "clip 6" / "clip 2"
    ords = dict(NUM, last=n, final=n)
    low = re.sub(r"\b(?:the\s+)?(" + "|".join(ords) + r")\s+(?:clip|video|vid|photo|pic|picture|one)\b",
                 lambda m: f"clip {ords[m.group(1)]}" if m.group(1) in ords and not m.group(1).isdigit() else m.group(0), low)
    b = {}

    def refs(pattern):
        found = []
        for m in re.finditer(pattern + r"\s*" + CLIPS, low):
            found += _nums(m.group(1), n)
        return found

    skip = refs(r"(?:skip|don'?t use|do not use|without|leave out|no|not|except|remove|cut)\s+(?:the\s+)?")
    only = refs(r"(?:only|just)\s+(?:use\s+)?(?:the\s+)?")
    use = refs(r"(?:use|using|include|including)\s+(?:the\s+)?")
    finale = refs(r"(?:end(?:ing)?\s+(?:with|on)|finish(?:ing)?\s+(?:with|on)|reveal\s+(?:with|is|on)|finished piece is|"
                  r"close\s+(?:with|on))\s+(?:the\s+)?")
    first = refs(r"(?:start(?:ing)?\s+(?:with|on)|open(?:ing)?\s+(?:with|on)|begin(?:ning)?\s+(?:with|on))\s+(?:the\s+)?")
    if only:
        b["use"] = only
    elif use and not skip:
        b["use"] = sorted(set(use + finale + first))
    if skip:
        b["skip"] = [x for x in skip if x not in finale]
    if finale:
        b["finale"] = finale[0]
    if first:
        b["first"] = first[0]
    m = re.search(r"in (?:this|that|the) order[: ]+([\d ,and&]+)", low) or re.search(r"order[: ]+([\d ,and&]+)", low)
    if m:
        order = _nums(m.group(1), n)
        if len(order) >= 2:
            b["order"] = order

    vibe = next((v for v, pat in [("asmr", r"asmr|satisfying|no talking"), ("cozy", r"cozy|cosy|warm|homey"),
                                  ("cute", r"\bcute|kawaii|adorable"), ("upbeat", r"upbeat|fun\b|energetic|hype|exciting"),
                                  ("calm", r"calm|aesthetic|chill|relaxing|soft|minimal")] if re.search(pat, low)), None)
    if vibe:
        b["vibe"] = vibe
    fmt = next((f for f, pat in [("speedrun", r"speed ?run|time ?lapse|in \d+ seconds"), ("order-with-me", r"order with me|make an order"), ("small-biz", r"pack(?:ing)?\b|order"),
                                 ("before-after", r"before (?:and|&|/) ?after"), ("tutorial", r"tutorial|how to|\btips?\b|step by step"),
                                 ("pov", r"\bpov\b"), ("question", r"guess|rate it|would you"),
                                 ("showcase", r"showcase|show ?off|just the finished|photo reel"),
                                 ("end-first", r"finished (?:piece )?first|reveal first|show the end first")] if re.search(pat, low)), None)
    if fmt:
        b["format"] = fmt
    if re.search(r"\b(slow(?:er)?|take (?:its|it's) time|relaxed|not too fast)\b", low):
        b["pace"] = "calm"
    elif re.search(r"\b(fast(?:er)?|quick(?:er)?|snappy|punchy)\b", low):
        b["pace"] = "snappy"
    m = re.search(r"(\d{1,2})\s*(?:s\b|sec\b|secs\b|seconds?)", low)
    if m and not re.search(r"in\s+" + m.group(1) + r"\s*s", low):
        b["length"] = max(8, min(60, int(m.group(1))))
    if re.search(r"\bno (?:music|song)|without (?:music|a song)|silent|just (?:the )?sounds?|only (?:the )?(?:clip|real) sounds?", low):
        b["music"] = False
    if re.search(r"\b(ai voice|narrat\w*|voice ?over)\b", low) and not re.search(r"(?:my|own) voice", low):
        b["narrate"] = True
    for key, pat in [("hook", r"(?:hook|start(?:s|ing)? with (?:the )?(?:text|words?|caption)|first (?:text|caption)|"
                              r"opening (?:text|line)|title)\s*(?:is|says?|should say|:|=)?\s*[\"“']([^\"”']{2,60})[\"”']"),
                     ("end_text", r"(?:end(?:ing)? (?:text|caption|line)|last (?:text|caption|line)|end with (?:the )?(?:text|words?)|"
                                  r"ending says?)\s*(?:is|says?|should say|:|=)?\s*[\"“']([^\"”']{2,60})[\"”']")]:
        m = re.search(pat, t, re.I)
        if m:
            b[key] = m.group(1).strip()
    if "hook" not in b:          # a lone quote, e.g. say "he needed a scarf"
        m = re.search(r"(?:say|says|saying|text|caption)\s*[:]?\s*[\"“]([^\"”]{2,60})[\"”]", t, re.I)
        if m and m.group(1) != b.get("end_text"):
            b["hook"] = m.group(1).strip()
    caps = {}
    for m in re.finditer(r"(?:clip|video|photo)\s*#?(\d+)\s*(?:is|=|:|says?|should say|caption)?\s*[:\-]?\s*[\"“]([^\"”]{2,60})[\"”]", t, re.I):
        k = int(m.group(1))
        if 1 <= k <= n:
            caps[k] = m.group(2).strip()
    if caps:
        b["captions"] = caps
        if b.get("hook") in caps.values():
            b.pop("hook")
    m = re.search(r"\b(?:reel|video|short)\s+(?:of|about|for)\s+(?:my|a|an|the|this)?\s*([a-z][a-z' ]{2,40}?)(?=[,.;!]|\s+(?:and|with|using|only|use|end|start|about|in|no)\b|$)", low) \
        or re.search(r"\b(?:made|making|make|crocheted|crocheting)\s+(?:a|an|my|the|this)\s+([a-z][a-z' ]{2,40}?)(?=[,.;!]|\s+(?:and|with|using|only|use|end|start|about|in|reel|video)\b|$)", low)
    if m:
        thing = re.split(r"\s+of\s+(?:my|a|an|the|this)?\s*", m.group(1).strip())[-1]
        thing = re.sub(r"^(?:(?:fast|quick|slow|cozy|cosy|cute|calm|chill|asmr|satisfying|upbeat|fun|speed ?run|pov|"
                       r"reel|video|short|little)\s+)+", "", thing).strip()
        if thing and not re.match(r"^(?:clip|clips|reel|video)\b", thing):
            b["thing"] = thing
    return b


def _ollama(prompt, clips):
    listing = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(clips))
    ask = (
        "A small handmade crochet shop is making a short vertical reel in a video app. Their clips, numbered in order:\n"
        f"{listing}\n\nWhat they asked for: {prompt!r}\n\n"
        "Reply with JSON only, leaving out anything they didn't ask for:\n"
        '{"use": [clip numbers to use, only if they limited it], "skip": [clip numbers to leave out], '
        '"finale": clip number showing the finished piece (only if they said), "first": clip number to start with, '
        '"order": [clip numbers in the order they asked, only if they gave one], '
        f'"vibe": one of {list(VIBES)}, "format": one of {list(FORMATS)}, "pace": one of {list(PACES)}, '
        '"length": seconds, "music": false only if they said no music, "narrate": true only if they asked for an AI voice, '
        '"captions": {clip number: the exact caption they gave for that clip}, '
        '"hook": the exact opening text if they gave one, "end_text": the exact ending text if they gave one, '
        '"thing": what they made, in a few words}')
    if claude.ready():
        return claude.ask(ask, {"type": "object"})
    body = json.dumps(dict(model=model(), messages=[dict(role="user", content=ask)], stream=False, format="json",
                           options=dict(temperature=0.1))).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(json.load(r)["message"]["content"])


def clean(b, n):
    """Keep only valid values."""
    out = {}
    for k in ("use", "skip", "order"):
        v = [int(x) for x in (b.get(k) or []) if str(x).lstrip("#").isdigit() and 1 <= int(str(x).lstrip("#")) <= n] \
            if isinstance(b.get(k), list) else []
        if v:
            out[k] = list(dict.fromkeys(v))
    for k in ("finale", "first"):
        try:
            v = int(str(b.get(k)).lstrip("#"))
            if 1 <= v <= n:
                out[k] = v
        except (TypeError, ValueError):
            pass
    for k, allowed in (("vibe", VIBES), ("format", FORMATS), ("pace", PACES)):
        if b.get(k) in allowed:
            out[k] = b[k]
    try:
        if b.get("length"):
            out["length"] = max(8, min(60, int(float(b["length"]))))
    except (TypeError, ValueError):
        pass
    if b.get("music") is False:
        out["music"] = False
    if b.get("narrate") is True:
        out["narrate"] = True
    if isinstance(b.get("captions"), dict):
        caps = {}
        for k, v in b["captions"].items():
            try:
                k = int(str(k).lstrip("#"))
            except ValueError:
                continue
            v = " ".join(str(v).split())[:60]
            if 1 <= k <= n and v:
                caps[k] = v
        if caps:
            out["captions"] = caps
    for k in ("hook", "end_text", "thing"):
        v = " ".join(str(b.get(k) or "").split())[:70]
        if v:
            out[k] = v
    if "use" in out and "skip" in out:
        out["skip"] = [x for x in out["skip"] if x not in out["use"]] or None
        if not out["skip"]:
            out.pop("skip")
    keep = set(out.get("use") or range(1, n + 1)) - set(out.get("skip") or [])
    if not keep:                       # never leave the reel with nothing
        out.pop("use", None)
        out.pop("skip", None)
    return out


def understand(prompt, clips):
    """prompt + clip names (in the order you see them) -> the choices to follow."""
    prompt = (prompt or "").strip()
    if not prompt:
        return {}
    b = rules(prompt, clips)
    if ollama_status().get("ready"):
        try:
            ai = _ollama(prompt, clips)
            # the AI reads loose wording better; the rules are surer about exact quotes and clip numbers
            b = dict(ai, **{k: v for k, v in b.items() if k in ("hook", "end_text", "use", "skip", "finale", "length", "captions")})
            b = only_your_words(b, prompt, set(rules(prompt, clips)))
        except Exception:
            pass
    return clean(b, len(clips))


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def only_your_words(b, prompt, from_rules):
    """The AI may only pass on text you actually typed. A caption, hook or ending it made up itself
    ("watch as we transform a simple snowman into a magical masterpiece!") is thrown away, and so is a
    length you never asked for."""
    said = _norm(prompt)
    for k in ("hook", "end_text"):
        if k in b and k not in from_rules and _norm(b[k]) not in said:
            b.pop(k)
    if isinstance(b.get("captions"), dict) and "captions" not in from_rules:
        caps = {k: v for k, v in b["captions"].items() if _norm(v) and _norm(v) in said}
        if caps:
            b["captions"] = caps
        else:
            b.pop("captions")
    if "length" in b and "length" not in from_rules and not re.search(
            r"\d+\s*(s|sec|secs|seconds?|min|mins|minutes?)\b|\b(a|one|half a) minute\b|\b(short|shorter|long|longer|quick)\b",
            prompt, re.I):
        b.pop("length")
    return b


def apply_to_media(p, b, clips):
    """Mark the clips: skipped by your prompt, the finished piece, and the order. (Your own trims stay.)"""
    by_name = {m["name"]: m for m in p["media"]}
    for m in p["media"]:
        for k in ("prompt_skip", "finale", "order"):
            m.pop(k, None)
    names = [c for c in clips if c in by_name]
    if not b or not names:
        return
    num = {i + 1: by_name[nm] for i, nm in enumerate(names)}
    if b.get("use"):
        for i, m in num.items():
            if i not in b["use"] and i != b.get("finale"):
                m["prompt_skip"] = True
    for i in b.get("skip") or []:
        num[i]["prompt_skip"] = True
    if b.get("finale"):
        num[b["finale"]]["finale"] = True
        num[b["finale"]].pop("prompt_skip", None)
    order = b.get("order") or (b["use"] if b.get("use") and len(b["use"]) > 1 and b["use"] != sorted(b["use"]) else None)
    if b.get("first"):
        order = [b["first"]] + [x for x in (order or sorted(num)) if x != b["first"]]
    if order:
        for k, i in enumerate(order):
            num[i]["order"] = k


def summary(b, clips):
    """What it understood, in plain words, to show on the result screen."""
    out = []
    c = lambda xs: ", ".join(str(x) for x in xs)
    if b.get("use"):
        out.append(f"only clip{'s' if len(b['use']) > 1 else ''} {c(b['use'])}")
    if b.get("skip"):
        out.append(f"skipped clip{'s' if len(b['skip']) > 1 else ''} {c(b['skip'])}")
    if b.get("first"):
        out.append(f"starts with clip {b['first']}")
    if b.get("order"):
        out.append(f"in the order {c(b['order'])}")
    if b.get("finale"):
        out.append(f"ends on clip {b['finale']}")
    names = {"order-with-me": "make an order with me", "end-first": "finished piece first", "small-biz": "packing an order", "before-after": "before → after",
             "tutorial": "quick tip", "question": "guess / rate it", "pov": "POV", "showcase": "photo showcase",
             "speedrun": "speedrun", "asmr": "satisfying ASMR"}
    if b.get("format"):
        out.append(names.get(b["format"], b["format"]))
    if b.get("vibe"):
        out.append(f"{b['vibe']} vibe")
    if b.get("pace"):
        out.append({"calm": "slower pace", "snappy": "faster pace", "asmr": "slow ASMR pace"}[b["pace"]])
    if b.get("length"):
        out.append(f"about {b['length']} s")
    if b.get("music") is False:
        out.append("no music")
    if b.get("narrate"):
        out.append("AI voice")
    if b.get("hook"):
        out.append(f"hook “{b['hook']}”")
    if b.get("end_text"):
        out.append(f"ending “{b['end_text']}”")
    if b.get("captions"):
        out += [f"clip {k}: “{v}”" for k, v in sorted(b["captions"].items())]
    if b.get("thing"):
        out.append(f"it's a {b['thing']}")
    return out
