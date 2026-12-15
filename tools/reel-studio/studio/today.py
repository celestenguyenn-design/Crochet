"""What should I film today? One clear idea, picked for today, with the first 3 seconds spelled out.

It mixes: the season (gift season → order and reveal reels), what's trending in crochet Shorts this week,
what you haven't posted lately, and how brave you feel (face on camera is optional).
"""
import json
import random
from datetime import date
from pathlib import Path

from . import coach

# exactly what to film for the opening, and why it stops the scroll
FIRST3 = {
    "reveal-first": ("The finished {thing} filling the screen, then you move it toward the lens",
                     "The result in the very first frame is the #1 thing that makes people stop."),
    "asmr": ("A super close shot of the yarn being pulled, with the sound loud and clear",
             "Close-up texture + a satisfying sound from the first frame makes people turn the sound on."),
    "speedrun": ("A quick flash of the finished {thing} (Reel Studio adds it), then your first stitch",
                 "Showing the goal first makes people stay to watch it happen."),
    "pov-order": ("The order note or the empty box on your table, with the hook text on top",
                  "A POV puts the viewer in the story: they want to see their order made."),
    "before-after": ("Just the ball of yarn in your hand, held still for 1 second",
                     "People can't scroll away from a transformation they know is coming."),
    "tutorial": ("The mistake or the problem, up close (a hole, a wonky stitch)",
                 "Showing the problem first makes everyone who's had it watch for the fix."),
    "day-in-life": ("Your hands with a warm drink next to the yarn, morning light",
                    "Cozy and calm stands out in a loud feed; it works best with a short hook line."),
    "rate-it": ("A half-made, mysterious piece turning in your hand",
                "A guessing game: people stay to see if they were right, then comment."),
    "voice-hands": ("The finished {thing} held up to the lens while you say the hook out loud",
                    "Your voice in the first second + the result = people feel like you're talking to them."),
    "face-story": ("You, close, holding the {thing} by your cheek, saying the hook",
                   "Faces and a piece in the first frame stop thumbs. Frame it close and your room doesn't matter."),
}
SEASON_BOOST = {11: ["pov-order", "reveal-first", "rate-it"], 12: ["pov-order", "reveal-first", "rate-it", "before-after"],
                2: ["reveal-first", "pov-order"], 5: ["pov-order", "reveal-first"], 10: ["rate-it", "reveal-first"]}
FACE = {"face-story"}
VOICE = {"voice-hands", "face-story"}


def _recent_ideas(data_dir, n=6):
    out = []
    for f in sorted(Path(data_dir).glob("*/project.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:30]:
        try:
            r = json.loads(f.read_text(encoding="utf-8")).get("recipe") or {}
        except Exception:
            continue
        if r.get("idea"):
            out.append(r["idea"])
        if len(out) >= n:
            break
    return out


def pick(data_dir, thing="", skip=(), face=False, voice=True, today=None):
    today = today or date.today()
    rng = random.Random(today.toordinal() * 31 + len(skip))
    recent = _recent_ideas(data_dir)
    hot = coach.hot_topics(data_dir)
    boost = SEASON_BOOST.get(today.month, [])
    scores = {}
    for k, idea in coach.IDEAS.items():
        if k in skip or (k in FACE and not face) or (k in VOICE and not voice):
            continue
        sc = 1.0 + rng.random()
        sc += 1.2 if k in boost else 0
        sc += 0.8 if idea["level"] == "Easy" else 0
        sc -= 1.5 * recent.count(k)
        sc += 0.6 if k in VOICE else 0           # talking reels grow followers: nudge them
        scores[k] = sc
    if not scores:
        scores = {"reveal-first": 1}
    k = max(scores, key=scores.get)
    pl = coach.plan(k, thing)
    film, why3 = FIRST3.get(k, FIRST3["reveal-first"])
    pl["first3"] = dict(film=coach.fill(film, thing), why=why3, hooks=pl["hooks"][:3])
    s = coach.season(today)
    reasons = []
    if k in boost:
        reasons.append(f"It's {s['title'].lower()} season: this kind of reel does well right now.")
    if k not in recent:
        reasons.append("You haven't posted one like this lately.")
    if k in VOICE:
        reasons.append("Reels with your voice turn viewers into followers.")
    if hot.get("words"):
        reasons.append("Trending in crochet Shorts this week: " + ", ".join(hot["words"][:5]) + ".")
    pl["why_today"] = reasons
    pl["season"] = s
    pl["tiny_room"] = [
        "Film on your desk by the window: daylight from the side, ceiling light off.",
        "Stack books for an overhead phone stand; tape a mark so the phone goes back in the same spot.",
        "Frame close: a plain board, blanket or paper behind the piece hides the room.",
        "Record each shot 2-3 times. Reel Studio picks the best bits.",
    ]
    return pl
