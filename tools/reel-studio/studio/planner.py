"""Claude plans the reel: it looks through every clip, decides the story, picks exact moments, writes the words,
then looks at close-together frames of what it picked and fixes anything that's off. (studio/claude.py)

The plan is checked against the real clips before anything is cut, so a bad number can't break a reel.
"""
import io
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import claude, kinetic, title
from .project import beat, close_zoom, keep_range, retime_captions, total
from .vision import frame_jpeg
from .writer import ai_made, no_emoji, wrap2

COLS, ROWS, TW, TH = 5, 3, 200, 356
MAX_FRAMES, PER_CLIP = 150, 45
CALM, FUN = "calm-title", "fun-edit"

STYLES = {
    CALM: ("CALM BIG TITLE. 15-25 seconds. Only the opening title, then no other words on screen at all. 5-8 shots, "
           "mostly 2-5 seconds each, at real speed or up to 2x, with big jumps in progress between them. The title covers the top third for the "
           "first 3 seconds, so open on something that shows what is being made with the piece below that (y over 0.45). End on the finished piece if a clip shows it, held 3-5 seconds."),
    "story": ("STORY. 20-30 seconds. A 2-3 second opening that shows the best view of the piece with a short hook, then process "
              "shots of about 3 seconds, each with a short lowercase caption about what is really happening, then a long "
              "4-7 second last shot with an ending line and a question about this exact piece."),
}

STYLES[FUN] = """FUN EDIT. 18-28 seconds, 7-11 shots of 1.5-3.5 seconds, last shot 4-6. Open on the best view of the piece with a hook of
2 to 6 words. This is a lively edit like the good ones on Captions or CapCut, but it still looks handmade. You have these effects:
- star: the one word of that shot's caption that gets big and yellow (copy it exactly from the caption, or "").
- move: how the words land: pop, drop (fall in), wave (gently float), wiggle (the star word wiggles). Mostly keep to one or two.
- hit_at: the one moment in the shot, in seconds after the shot starts in the reel, when something happens. sound, doodle and snap all land there.
- sound: none, pop, snip, sparkle, boing, ding, scribble, shutter, rise. snip only when scissors really close at that moment.
  boing for something cute or squishy. sparkle for the best view.
- doodle: none, circle, arrow, burst, sparkles, hearts: drawn by hand next to the piece for 1.5 seconds. circle and arrow point at a small detail
  the caption talks about. mark_x and mark_y are where that detail is in the clip's frame at hit_at. The piece must hold still there.
- snap: true for a quick zoom in at hit_at.
- enter: how the shot comes in: cut, whip (swipe), zoom.
The first seconds decide if people stay: give the opening shot a star word and a hit in its first second. After that leave room: at most 4
doodles, 3 snaps and 2 whips or zooms in the whole reel, never everything at once, and at least two plain shots. Give 4 to 7 shots
a caption of 2 to 6 words, and leave the most satisfying hand work with no words."""


def style_for(fmt, vibe):
    """Quiet moods stay quiet; everything else gets the moving words, sounds and doodles."""
    return CALM if fmt == CALM else FUN if fmt == FUN or vibe in ("surprise", "cute", "upbeat") and fmt != "asmr" else "story"


STR, NUM = {"type": "string"}, {"type": "number"}
SHOT = {"type": "object", "required": ["clip", "start", "seconds", "speed", "zoom", "x", "y", "caption", "why"],
        "properties": {"clip": {"type": "integer"}, "start": NUM, "seconds": NUM, "speed": NUM, "zoom": NUM,
                       "x": NUM, "y": NUM, "caption": STR, "why": STR}}
SCHEMA = {"type": "object",
          "required": ["piece", "name", "finished", "idea", "title_small", "title_big", "hook", "shots", "ending", "question", "missing"],
          "properties": {"piece": STR, "name": STR, "finished": {"type": "boolean"}, "idea": STR, "title_small": STR, "title_big": STR,
                         "hook": STR, "shots": {"type": "array", "items": SHOT}, "ending": STR, "question": STR,
                         "missing": {"type": "array", "items": STR}}}

ENTERS, SOUNDS = ("cut", "whip", "zoom"), ("none", "pop", "snip", "sparkle", "boing", "ding", "scribble", "shutter", "rise")
_FX = {"star": STR, "move": {"type": "string", "enum": list(kinetic.MOVES)}, "hit_at": NUM, "sound": {"type": "string", "enum": list(SOUNDS)},
       "doodle": {"type": "string", "enum": list(kinetic.DOODLES)}, "mark_x": NUM, "mark_y": NUM, "snap": {"type": "boolean"},
       "enter": {"type": "string", "enum": list(ENTERS)}}
FUN_SCHEMA = json.loads(json.dumps(SCHEMA))
FUN_SCHEMA["properties"]["shots"]["items"] = dict(SHOT, required=SHOT["required"] + list(_FX), properties=dict(SHOT["properties"], **_FX))

RULES = """Rules:
- Only say what you can see or what the maker told you. Never guess a step, a material, a time or a reason.
- "finished" is true only if a clip shows the piece completely put together. If it isn't, never say or hint that it's done
  (no "all done", "ta-da", "finished"): end on the best view so far, with an ending line that is honest about it.
- name is what the piece is called in 1 to 4 lowercase words ("eevee plush", "crochet critter"): use the maker's own name for it if
  there is one, a character's name only if you are sure, and never more than you can tell.
- Pick moments where the hands are working and the piece is in view. Skip setup, empty desk, blur, reaching for the phone.
- The most satisfying moments are slow pull-throughs where a strand of yarn keeps getting longer. Use them at real speed if there
  are any. Quick tugs don't count.
- Keep the making in the order it happened. Don't put two shots from the same clip and the same framing side by side unless one is closer.
- Words: lowercase, short, plain, like a real maker texting a friend. No emoji, no hype, no em dashes, no hashtags.
  title_small is a few lowercase words that lead into the name; title_big is just the piece's name (1-3 words).
  Captions say something a friend would, not a label of what the picture already shows.
  Write your own words: never "let's crochet a".
- Never offer a pattern, a sale or "want one?" unless the maker's own notes say so.
- start is in seconds inside the clip. seconds is how long the shot lasts in the reel. speed is 1 (real time) to 4.
  zoom is 1.0 (whole frame) to 1.6. x and y (0 to 1) are where the work is in the frame, from the left and top.
- caption is "" when the style says no words, or when nothing true and useful can be said.
- missing: at most 3 short, friendly notes on what footage would make this reel better. Empty if nothing important."""


def _font(size):
    return ImageFont.truetype(str(title.FONT), size)


def _tile(data, text):
    im = Image.new("RGB", (TW, TH), (40, 40, 40))
    if data:
        f = Image.open(io.BytesIO(data)).convert("RGB")
        f.thumbnail((TW, TH))
        im.paste(f, ((TW - f.width) // 2, (TH - f.height) // 2))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, TW, 30), fill=(0, 0, 0))
    d.text((6, 0), text, font=_font(26), fill="white")
    return im


def _sheets(tiles, prefix):
    out, n = [], COLS * ROWS
    for k in range(0, len(tiles), n):
        part = tiles[k:k + n]
        rows = (len(part) + COLS - 1) // COLS
        s = Image.new("RGB", (COLS * TW, rows * TH))
        for i, t in enumerate(part):
            s.paste(t, ((i % COLS) * TW, (i // COLS) * TH))
        b = io.BytesIO()
        s.save(b, "JPEG", quality=82)
        out.append((f"{prefix}-{k // n + 1}.jpg", b.getvalue()))
    return out


def _frame(m, d, t):
    f = d / "proxies" / m["proxy"]
    if m["kind"] == "photo":
        return f.read_bytes()
    return frame_jpeg(f, t, 260)


def usable(p):
    ms = [m for m in p["media"] if not ai_made(m) and m.get("proxy") and not m.get("skip") and not m.get("prompt_skip")]
    return sorted(ms, key=lambda m: (m.get("order", 999), m["name"]))


def _look(clips, d, prog):
    """Contact sheets of every clip, with the time written on each frame."""
    secs = {m["name"]: keep_range(m)[1] - keep_range(m)[0] for m in clips if m["kind"] == "video"}
    all_s = sum(secs.values()) or 1
    jobs = []
    for i, m in enumerate(clips, 1):
        if m["kind"] == "photo":
            jobs.append((i, m, 0.0))
            continue
        lo, hi = keep_range(m)
        n = int(max(4, min(PER_CLIP, (hi - lo) / 1.0, MAX_FRAMES * (hi - lo) / all_s)))
        jobs += [(i, m, lo + (hi - lo) * (k + 0.5) / n) for k in range(n)]
    prog(0.0, f"Claude is looking through your {len(clips)} clips…")
    with ThreadPoolExecutor(6) as ex:
        data = list(ex.map(lambda j: _frame(j[1], d, j[2]), jobs))
    out = []
    for i, m in enumerate(clips, 1):
        tiles = [_tile(b, f"clip {i}  " + ("photo" if m["kind"] == "photo" else f"{t:.1f}s"))
                 for (k, _, t), b in zip(jobs, data) if k == i]
        out += _sheets(tiles, f"clip{i:02d}")
    return out


def _clean(plan, clips, style):
    """Keep only shots that really exist in the clips."""
    shots = []
    for s in plan.get("shots") or []:
        k = int(s["clip"])
        if not 1 <= k <= len(clips):
            continue
        m = clips[k - 1]
        secs = max(0.8, min(8.0, float(s["seconds"])))
        speed = max(0.5, min(4.0, float(s["speed"])))
        a = 0.0
        if m["kind"] == "video":
            lo, hi = keep_range(m)
            if hi - lo < 0.5:
                continue
            speed = min(speed, max(0.5, (hi - lo) / secs))
            secs = min(secs, (hi - lo) / speed)
            a = max(lo, min(float(s["start"]), hi - secs * speed))
        shots.append(dict(s, clip=k, start=round(a, 2), seconds=round(secs, 2), speed=round(speed, 2),
                          zoom=max(1.0, min(close_zoom(m), float(s["zoom"]))),
                          x=max(0.0, min(1.0, float(s["x"]))), y=max(0.0, min(1.0, float(s["y"]))),
                          caption="" if style == CALM else no_emoji(str(s["caption"])).strip()[:60]))
    if style == FUN:
        left = dict(doodle=4, snap=3, enter=2)
        for i, s in enumerate(shots):
            s["hit_at"] = round(max(0.1, min(s["seconds"] - 0.5, float(s.get("hit_at") or 0))), 2)
            s["mark_x"], s["mark_y"] = (max(0.0, min(1.0, float(s.get(k, 0.5)))) for k in ("mark_x", "mark_y"))
            for k, off, ok in (("doodle", "none", kinetic.DOODLES), ("enter", "cut", ENTERS), ("snap", False, (True, False))):
                if s.get(k) not in ok or s[k] != off and (left[k] <= 0 or k == "enter" and i == 0):
                    s[k] = off
                left[k] -= s[k] != off
    if len(shots) < min(3, len(clips)):
        raise claude.ClaudeError("Claude's plan didn't have enough usable shots.")
    return dict(plan, shots=shots[:14])


def _review(plan, clips, d, base, prog):
    """Look again at start / middle / end of every picked shot, and fix what's wrong."""
    prog(0.6, "Claude is double-checking the moments it picked…")
    tiles = []
    for n, s in enumerate(plan["shots"], 1):
        m = clips[s["clip"] - 1]
        for x in ((0.5,) if m["kind"] == "photo" else (0.05, 0.35, 0.65, 0.95)):
            t = s["start"] + s["seconds"] * s["speed"] * x
            tiles.append(_tile(_frame(m, d, t), f"shot {n}  {t:.1f}s"))
        if s.get("doodle", "none") != "none" or s.get("sound", "none") != "none":        # the exact moment, with a circle on the spot
            t = s["start"] + s["hit_at"] * s["speed"]
            tile = _tile(_frame(m, d, t) if m["kind"] == "video" else _frame(m, d, 0), f"shot {n} HIT {t:.1f}s")
            x, y, dr = s["mark_x"] * TW, s["mark_y"] * TH, ImageDraw.Draw(tile)
            r = kinetic.R / kinetic.W * TW * 1.1 / s["zoom"]            # as big as the doodle will really be
            dr.ellipse((x - r, y - r, x + r, y + r), outline="red", width=3)
            dr.ellipse((x - 3, y - 3, x + 3, y + 3), fill="red")
            tiles.append(tile)
    return claude.ask(base + "\n\nThis is the plan so far:\n" + json.dumps(plan)
                      + "\n\nThe pictures now show what each planned shot really contains. Return the whole corrected plan. Replace or "
                        "move shots that are blurry, empty, hidden by hands, or not what the words say. Aim x, y and zoom at the "
                        "piece. HIT pictures show the moment of a sound or doodle, with a red circle where the doodle goes: the detail "
                        "must be right in the middle of it, so move mark_x, mark_y or hit_at if it is off center, or if the sound doesn't fit. Make sure every word is true of what is on screen. Keep whatever is already good.",
                      FUN_SCHEMA if plan["shots"][0].get("move") else SCHEMA, _sheets(tiles, "check"))


def make_plan(p, project_dir, style="story", topic="", notes=None, extra="", prog=lambda f, m: None):
    """Returns the checked plan. notes: {clip number in this list: her words}."""
    d = Path(project_dir)
    clips = usable(p)
    if not clips:
        raise claude.ClaudeError("There are no clips to plan from.")
    lines = []
    for i, m in enumerate(clips, 1):
        lo, hi = keep_range(m)
        lines.append(f"clip {i}: " + ("photo" if m["kind"] == "photo" else f"video, use only {lo:.1f}s to {hi:.1f}s")
                     + (f'. The maker says: "{(notes or {}).get(m["name"])}"' if (notes or {}).get(m["name"]) else ""))
    base = ("You are the editor for a small handmade crochet and polymer clay shop, planning one vertical reel (Instagram, TikTok, "
            "Shorts) from the maker's own clips.\n\nClips, in filming order:\n" + "\n".join(lines)
            + (f"\n\nThe maker says the piece is: {topic}" if topic else "")
            + (f"\n\nThe maker called this project: {p['name']}"
               if not topic and str(p.get("name") or "").strip().lower() not in ("", "my reel", "untitled reel") else "")
            + (f"\n\nThe maker's notes: {extra}" if extra else "")
            + f"\n\nStyle: {STYLES.get(style, STYLES['story'])}\n\n{RULES}")
    pics = _look(clips, d, prog)
    prog(0.2, "Claude is planning your reel…")
    plan = _clean(claude.ask(base + "\n\nThe pictures are frames from the clips with their times. Plan the best reel you can.",
                             FUN_SCHEMA if style == FUN else SCHEMA, pics, 420), clips, style)
    try:
        plan = _clean(_review(plan, clips, d, base, prog), clips, style)
        plan["checked"] = True
    except claude.ClaudeError:
        plan["checked"] = False                  # the first plan is still a good one
    plan["style"] = style
    plan["clips"] = [m["name"] for m in clips]
    return plan


def magic_word(text):
    from .magic import pick_accent
    return pick_accent(text) or ""


def _title_y(s):
    """Where the title goes: near the top, or under the piece when the piece is up there."""
    z, half = s["zoom"], 0.5 / s["zoom"]
    top = max(half, min(1 - half, s["y"])) - half
    return 0.24 if (s["y"] - top) * z >= 0.44 else 0.62


def apply(q, plan, project_dir, hook="", ending="", ask="", credit=""):
    """Turn the plan into the reel's shots, words and title. Her own words (hook, ending, ask) always win."""
    media = {m["name"]: m for m in q["media"]}
    b, calm, fun = beat(q), plan["style"] == CALM, plan["style"] == FUN
    shots, caps, t = [], [], 0.0
    sid = lambda: uuid.uuid4().hex[:8]           # noqa: E731
    n = len(plan["shots"])
    for i, s in enumerate(plan["shots"]):
        m = media[plan["clips"][s["clip"] - 1]]
        dur = max(1, round(s["seconds"] / b)) * b
        z = round(s["zoom"], 2)
        a = e = 0.0
        if m["kind"] == "video":
            lo, hi = keep_range(m)
            dur = min(dur, (hi - lo) / s["speed"])
            a = max(lo, min(s["start"], hi - dur * s["speed"]))
            e = a + dur * s["speed"]
        x = dict(id=sid(), media=m["name"], kind=m["kind"], **{"in": round(a, 3), "out": round(e, 3)}, dur=round(dur, 4),
                 ramp="none", zoom=[z, round(z + 0.05, 2)], focus=[s["x"], s["y"]], gains=None)
        if fun:
            if any(s[k] not in ("none", False) for k in ("sound", "doodle", "snap")):
                x["hit"] = dict(at=round(max(0.0, min(s["hit_at"], dur - 0.4)), 2), sound=s["sound"], doodle=s["doodle"],
                                x=round(s["mark_x"], 3), y=round(s["mark_y"], 3), snap=s["snap"])
            if s["enter"] != "cut":
                x["enter"] = s["enter"]
            x["punch"] = i == 0
        shots.append(x)

        def cap(text, pos="top", lead=0.0, hold=None, **k):
            text = no_emoji(str(text or "")).strip()
            if text:
                c = dict(id=sid(), start=round(t + lead, 3), end=round(t + dur, 3), text=text if "\n" in text else wrap2(text),
                         pos=pos, shot=x["id"], lead=lead, **k)
                if hold:
                    c["hold"] = hold
                if fun and pos != "bottom2":
                    c["fx"] = dict(move=s["move"], star=s["star"].strip() if text and s["star"].strip() and kinetic.norm(s["star"]) in map(kinetic.norm, text.split()) else magic_word(text))
                caps.append(c)
        if not calm:
            if i == 0:
                cap(hook or plan["hook"])
            elif i < n - 1:
                cap(s["caption"])
            else:
                end, q_ = ending or plan["ending"], ask or plan["question"]
                hold = round(max(1.5, min(2.6, dur * 0.42)), 2)
                if end and q_ and dur >= 3.4:
                    cap(end, lead=0.3, hold=hold, role="reveal")
                    cap(q_, lead=round(0.45 + hold, 2), role="question")
                else:
                    cap(q_ or end, lead=0.3, role="question")
        if i == n - 1 and q.get("handle"):
            cap(q["handle"] + (f"\n{credit}" if credit else ""), pos="bottom2", lead=min(1.0, round(dur * 0.3, 2)))
        t += dur
    q["shots"], q["captions"] = shots, caps
    retime_captions(q, None)
    q["overlays"] = [o for o in q.get("overlays") or [] if not o.get("magic")]
    if calm:
        q["overlays"].append(title.overlay(hook or plan["title_small"], plan["title_big"] or plan["piece"],
                                           Path(project_dir) / "stickers", min(3.2, total(q)),
                                           _title_y(plan["shots"][0])))
        q["no_step_captions"] = True
        q["style"].update(transition="cut", reveal="none")
        q["sfx"].update(cuts=False, reveal=False)
    if fun:
        q["style"].update(transition="cut", anim="fade")
        if q["style"].get("grade") == "film":       # bright and clear, so the drawings and colors pop
            q["style"]["grade"] = "clean"
        q["sfx"].update(cuts=False)
        q["opener"] = dict(q.get("opener") or {}, punch=True)
    q["reveal"] = bool(q.get("reveal")) and plan["finished"] and not calm
    q["question"] = ask or plan["question"]
    q["plan"] = {k: plan.get(k) for k in ("piece", "finished", "idea", "missing", "style", "checked")}
    q["plan"]["shots"] = [dict(clip=s["clip"], why=s["why"]) for s in plan["shots"]]
    return q
