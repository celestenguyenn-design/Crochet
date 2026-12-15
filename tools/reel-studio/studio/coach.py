"""Ideas & how to film: what's trending, and a shot-by-shot plan for filming it.

- Reel ideas: formats that keep working for crochet and clay makers, each with a shot list
  (what to film, from where, for how long, and a tip), setup tips and hooks.
- Hot right now: what the season calls for (gift season, Valentine's, spring…), plus the words that
  show up most in this week's most-watched crochet/clay Shorts (from the Trends tab's free YouTube key).
- How do I film…: type what you're making ("crochet bee", "granny square bag") and get a filming
  plan for that piece in the style you pick.
Every idea can go straight into "Make it for me" once it's filmed.
"""
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------- reel ideas (formats)
# shot: (what to film, angle, seconds to record, tip)
IDEAS = {
    "reveal-first": dict(
        name="Finished piece first", emoji="🎁", format="end-first", vibe="cute", level="Easy",
        why="The cute result in the first second stops the scroll; people stay to see how it was made.",
        length="15-25 s", film_minutes=10,
        shots=[("The finished piece, held up or turning slowly", "Eye level, close", 6, "Hold it still for 2 seconds, then rotate it. This is your hook AND your ending."),
               ("Your yarn, hook and pattern laid out", "Straight down from above", 4, "Tidy table, plain background. Yarn in the color order you'll use it."),
               ("The magic ring / first stitches", "Above, close to your hands", 10, "Slow down your hands for this one. People love the start."),
               ("Building the shape (a few rounds)", "Above", 15, "Film a little every few rounds instead of all at once."),
               ("Stuffing it", "Side, a bit above", 8, "Squish the stuffing toward the camera. Very satisfying."),
               ("Sewing on the details (eyes, ears, face)", "Close, side", 10, "The face going on is the moment people wait for."),
               ("Final reveal: placing it down or holding it to the camera", "Eye level", 6, "Move it toward the lens a little. Natural light from a window.")],
        hooks=["wait till you see how it's made", "it started as a ball of yarn…", "this took 3 hours. worth it?"]),
    "asmr": dict(
        name="Satisfying ASMR", emoji="🔊", format="asmr", vibe="asmr", level="Easy",
        why="Real sounds and slow, close shots get rewatched again and again, and rewatches push reels to more people.",
        length="15-30 s", film_minutes=15,
        shots=[("Yarn being pulled off the skein", "Very close, side", 5, "Phone 10 cm away. Quiet room: no TV, no fan."),
               ("Hook going in and out, slowly", "Macro, side", 8, "Slower than normal. The sound is the star."),
               ("Squishing the stuffing", "Close, above", 6, "Hold the phone still; let the sound do the work."),
               ("Snipping the yarn tail", "Close", 3, "Sharp scissors make a nice clean snip."),
               ("Brushing / fluffing (fuzzy yarn) or tightening the last stitch", "Close", 6, "A soft brush on fluffy yarn sounds amazing."),
               ("The finished piece being squeezed or set down", "Eye level, close", 5, "Give it a gentle squish at the end.")],
        hooks=["sound on 🔊", "the squish at the end 🤭", "the most satisfying part is the end"]),
    "speedrun": dict(
        name="Start to finish speedrun", emoji="⏱", format="speedrun", vibe="upbeat", level="Medium",
        why="A whole make in 20 seconds. The fast pace keeps people watching to the end to see it finished.",
        length="15-25 s", film_minutes=60,
        shots=[("Blank start: yarn, hook, maybe a timer showing", "Straight down from above", 4, "Put the phone on a stand above your work and DON'T move it all session."),
               ("Everything, start to end, from the same spot", "Same overhead spot the whole time", 0, "Use your phone's time-lapse mode, or record normally and the app speeds it up."),
               ("The finished piece next to the leftover yarn", "Overhead, same spot", 4, "Same framing as the first shot so the before/after hits."),
               ("Close-up of the finished piece", "Eye level", 5, "End close so the last frame is cute.")],
        hooks=["{hours} hours of work in 20 seconds", "start to finish ⏱", "speedrunning a {thing}"]),
    "order-with-me": dict(
        name="Make an order with me", emoji="🛍", format="order-with-me", vibe="cute", level="Easy",
        why="About 10 seconds: the finished piece and a big title, then the making in quick cuts. Short enough that people watch it twice.",
        length="9-12 s", film_minutes=10,
        shots=[("The finished piece held up to the camera", "Eye level, close", 4, "This is the first shot AND the last one. Hold still."),
               ("Starting it (the first rounds)", "Close to your hands", 3, "One second of each step is enough, so keep each clip short."),
               ("Stuffing it", "Close", 3, "Pull a big fluffy piece of stuffing toward the camera."),
               ("The body done, before the details", "Eye level", 3, "Same spot and light as the first shot."),
               ("Making the extras (hat, flower, bow…)", "Close", 4, "Each little part gets its own quick clip."),
               ("Sewing or tying the extras on", "Close", 4, "The moment it comes together."),
               ("The finished piece again, a little closer", "Eye level", 5, "A slow turn or a gentle wiggle.")],
        hooks=["make\nan order\nwith me"]),
    "pov-order": dict(
        name="POV: making your order", emoji="📦", format="small-biz", vibe="cozy", level="Easy",
        why="Shop reels make people feel part of your small business, and they lead to sales and follows.",
        length="15-30 s", film_minutes=15,
        shots=[("The order on screen or a handwritten note (blur names!)", "Above", 3, "Never show a customer's name or address."),
               ("Picking the yarn colors", "Above", 4, "Hold two colors up like you're choosing."),
               ("A few quick making shots", "Above / side", 10, "Short clips: 2-3 seconds each is plenty."),
               ("Wrapping: tissue, sticker, thank-you card", "Above", 10, "Your packaging is part of your brand: show the sticker close."),
               ("Sealing the package / placing it in the mail pile", "Eye level", 4, "End with the box. Optional wave goodbye."),
               ("The finished piece one last time before it goes in", "Close", 4, "A little boop or wave with it is cute.")],
        hooks=["pov: you ordered a {thing}", "packing an order with me", "making your order 🤍"]),
    "before-after": dict(
        name="Yarn to plushie (before → after)", emoji="✨", format="before-after", vibe="cute", level="Easy",
        why="Two shots, one big contrast. Very short reels loop, and loops count as extra views.",
        length="6-10 s", film_minutes=5,
        shots=[("A ball of yarn and a hook in your hand", "Eye level, hand centered", 4, "Mark where your hand is so the 'after' shot lines up."),
               ("The finished piece in the SAME hand, SAME spot", "Same exact framing", 5, "Tape the phone stand in place between the two shots. The line-up makes the magic."),
               ("Optional: a quick spin of the finished piece", "Same", 3, "A tiny wiggle sells it.")],
        hooks=["from this… to this", "yarn → {thing}", "one ball of yarn later"]),
    "tutorial": dict(
        name="Quick tip / mini tutorial", emoji="🧶", format="tutorial", vibe="calm", level="Medium",
        why="Useful reels get SAVED, and saves are one of the strongest signals for reach. Beginners search for these.",
        length="20-40 s", film_minutes=20,
        shots=[("The problem: what goes wrong (e.g. a gappy magic ring)", "Close, above", 5, "Show the 'wrong' result first; people relate."),
               ("Step 1, slowly", "Close, above, good light", 8, "Use contrasting yarn (light yarn, dark hook or table)."),
               ("Step 2, slowly", "Same", 8, "Say or caption each step in 3-5 words."),
               ("Step 3 / the trick", "Same", 8, "Do the key move twice."),
               ("The fixed result next to the 'before'", "Above", 5, "End with 'save this for later 📌'.")],
        hooks=["the magic ring trick nobody told me", "stop doing this when you crochet", "save this for later 📌"]),
    "day-in-life": dict(
        name="Day in my small shop", emoji="☕", format="end-first", vibe="cozy", level="Easy",
        why="Cozy, personal reels build fans who come back. Great when you don't have a new piece to show.",
        length="15-30 s", film_minutes=20,
        shots=[("Morning: coffee/tea next to your yarn", "Above or side", 3, "Warm window light. Steam from the mug is a bonus."),
               ("Setting up your work spot", "Side", 4, "Lights on, yarn out, a little tidy."),
               ("Working on today's piece", "Over the shoulder", 8, "Several short clips through the day."),
               ("A cute 'in progress' detail", "Close", 3, "Half-made pieces are adorable."),
               ("The day's finished pieces lined up", "Eye level", 5, "Line them up like a little family."),
               ("Lights off / cozy ending", "Wide", 3, "Optional: a wave or the pieces 'saying bye'.")],
        hooks=["a day in my tiny crochet shop", "come make cute things with me ☕", "slow day at the shop"]),
    "voice-hands": dict(
        name="Talk while you make (no face)", emoji="🎙", format="end-first", vibe="cozy", level="Easy",
        why="Your voice makes people feel like they know you, and that's what turns viewers into followers. Only your hands are on camera.",
        length="20-40 s", film_minutes=10,
        shots=[("Hold the finished {thing} up to the camera and say your hook out loud", "Eye level, close", 5, "Say it like you're telling a friend: \"this tiny {thing} took me 3 hours, look\"."),
               ("Your hands working while you talk about it", "Above or side, hands only", 20, "Talk about one thing: why you made it, a mistake you made, or who it's for. Pauses are fine: Reel Studio cuts them out."),
               ("A close-up of the best detail while you say why you love it", "Very close", 6, "The face, a tiny stitch, the texture."),
               ("The finished piece again, and a question to the viewer", "Eye level", 5, "\"would you keep it or gift it?\" gets people commenting.")],
        hooks=["this tiny {thing} took me 3 hours", "the cutest mistake i've ever made", "i made this for someone special"]),
    "face-story": dict(
        name="Face to camera: one tiny story", emoji="🙋", format="end-first", vibe="cute", level="Brave",
        why="Faces get stopped on. One short story about one piece is all it takes, and your tiny room doesn't matter: frame it close.",
        length="15-30 s", film_minutes=10,
        shots=[("You holding the {thing} next to your face, saying the hook", "Phone at eye level, arm's length", 4, "Sit facing a window. Hold the piece up by your cheek: it's in the shot from the first frame."),
               ("Tell the story in 2-3 sentences", "Same spot, close: chest up", 15, "Framed close, nobody sees your room. Say it twice if you like: Reel Studio keeps the cleanest bits and cuts the pauses."),
               ("A close-up of the piece (hands only)", "Close", 5, "Gives your face a break and shows the detail."),
               ("Back to you: a quick question for the viewer", "Same spot", 4, "\"should i make one in every color?\" Smile, done.")],
        hooks=["i almost gave up on this {thing}", "storytime: the {thing} nobody asked for", "you guys picked the color"]),
    "rate-it": dict(
        name="Guess / rate it (comment bait)", emoji="💬", format="question", vibe="cute", level="Easy",
        why="A question on screen gets comments, and comments make the app show it to more people.",
        length="8-15 s", film_minutes=10,
        shots=[("Half-made piece; you can't tell what it is yet", "Close, above", 4, "Caption: 'guess what i'm making 👀'."),
               ("A few quick progress shots", "Above", 6, "Keep it mysterious until the end."),
               ("The reveal", "Eye level, close", 5, "End on the cutest angle with a question: 'keep it or gift it?'")],
        hooks=["guess what i'm making 👀", "rate this {thing} 1-10", "keep it or gift it?"]),
}

# ---------------------------------------------------------------- what to make: piece-specific filming tips
ITEMS = [
    (r"bee|bug|ladybug|butterfly|moth", "bug", ["Tiny pieces: film close (macro or 2x) and use a plain light background.",
                                              "The wings going on are the money shot: slow them down.",
                                              "End with it 'flying' toward the camera in your fingers."]),
    (r"amigurumi|plush|plushie|animal|bear|bunny|cat|frog|duck|panda|dog|octopus|whale|dino|axolotl|penguin|sheep",
     "amigurumi", ["Film the face going on: eyes in, then embroidery. That's when it comes alive.",
                   "Stuffing is satisfying: squish toward the camera.",
                   "Reveal at eye level, with it 'looking' at the camera."]),
    (r"granny|square", "granny square", ["Film from straight above: squares look best flat.",
                                         "Show each round in a new color for a fast, colorful progression.",
                                         "Finish by laying several squares into a grid (very satisfying)."]),
    (r"bag|tote|purse|pouch", "bag", ["Show it in use: putting things in, wearing it on your shoulder.",
                                      "Film the handle being attached: it's the turning point.",
                                      "Outdoor light for the final shot looks amazing on bags."]),
    (r"top|cardigan|sweater|vest|shirt|dress|skirt|wear", "wearable", ["The try-on is the reveal: mirror shot or tripod.",
                                                                       "Start the reel with you wearing it, then rewind.",
                                                                       "Show the stitch pattern up close for makers."]),
    (r"hat|beanie|scarf|mitten|glove|sock|leg warmer", "winter wear", ["End with the try-on and a cozy outdoor/window shot.",
                                                                        "Show the texture close; winter knits sell on texture.",
                                                                        "Pom-pom going on = fun moment."]),
    (r"blanket|throw", "blanket", ["Time-lapse from above; blankets take long.",
                                   "End by throwing it over a chair or bed in one move.",
                                   "Show it draped with a cup of tea: cozy sells."]),
    (r"flower|bouquet|tulip|rose|sunflower", "flowers", ["Build the bouquet stem by stem.",
                                                         "Wrapping it in paper at the end is the reveal.",
                                                         "'Flowers that never die' is a classic hook."]),
    (r"keychain|charm|earring|mini|tiny", "mini", ["Show scale: next to a coin or on your fingertip.",
                                                   "Clip it onto keys or a bag at the end.",
                                                   "Film several in different colors for a lineup."]),
    (r"ornament|christmas|santa|reindeer|snowman|gingerbread|tree", "ornament", ["End with it hanging on a tree with fairy lights.",
                                                                                 "Warm lights in the background, blurred (portrait mode).",
                                                                                 "'Handmade gift idea' captions do well in December."]),
    (r"clay|polymer|sculpt|resin", "clay", ["Film the color mixing: swirls are hypnotic.",
                                            "Shaping tiny details needs macro; use good light from the side.",
                                            "The glaze shine at the end is your reveal."]),
]

SETUP = [
    ("Light", "Sit facing a window (daylight, no direct sun). Avoid mixing the ceiling light with daylight: colors go orange/blue."),
    ("Phone", "Vertical (9:16), back camera, wipe the lens. Lock focus: press and hold on your work until it says AE/AF lock."),
    ("Stand", "A cheap phone arm or a stack of books for overhead shots. The same spot every session makes edits smoother."),
    ("Background", "Plain and tidy: a wooden board, a cutting mat or a light blanket. Let the yarn colors pop."),
    ("Sound", "Quiet room if you want ASMR sounds. Turn off fans and the TV."),
    ("Clips", "Record lots of short clips (5-15 s) rather than one long one; name/keep them in filming order."),
    ("The ending", "Always film a clean final shot of the finished piece: it becomes the hook AND the reveal."),
]

# what the season calls for (month -> ideas). Gift seasons and holidays drive searches for handmade.
SEASONS = {
    1: ("New year, new hobby", ["learn to crochet tips", "beginner projects", "cozy winter makes", "organizing my yarn stash"]),
    2: ("Valentine's Day", ["crochet hearts", "a bouquet that never dies", "plushies for your person", "couple keychains"]),
    3: ("Spring is coming", ["crochet flowers", "bunnies & chicks", "pastel colors", "St. Patrick's clover"]),
    4: ("Spring & Easter", ["Easter bunnies & eggs", "flower bouquets", "spring tops", "garden bugs: bees & ladybugs"]),
    5: ("Mother's Day & summer tops", ["Mother's Day bouquets", "summer crochet tops", "market bags", "graduation gifts"]),
    6: ("Summer", ["sea creatures", "fruit coasters", "bucket hats", "beach totes"]),
    7: ("Summer", ["ice cream & fruit plushies", "summer tops", "festival accessories", "travel-size projects"]),
    8: ("Back to school", ["pencil cases & keychains", "bag charms", "cozy autumn starts", "dorm decor"]),
    9: ("Cozy autumn", ["pumpkins & mushrooms", "fall colors", "chunky scarves", "start your holiday gift list"]),
    10: ("Halloween", ["ghosts & bats", "spooky-cute plushies", "pumpkin patch", "witch hats"]),
    11: ("Gift season starts", ["Christmas ornaments", "gift ideas under $20", "market/stall prep", "cozy beanies"]),
    12: ("Holiday gifts", ["Christmas ornaments", "last-minute handmade gifts", "stocking stuffers", "gingerbread & snowmen",
                           "packing holiday orders", "winter hats & scarves"]),
}

STOP = set("""a an and the of to in on for with my your i you me is it this that from at by be are was how what why
shorts short crochet crocheting crocheted polymer clay amigurumi diy tutorial easy make making made handmade cute
asmr art viral fyp trending new video part pattern free beginner beginners satisfying yarn shop small business
idea ideas gift gifts so very just get got im its do does dont can will one first try day days vs best
minute minutes seconds hour hours time quick shortsvideo youtube tiktok reels reel""".split())


def season(today=None):
    today = today or date.today()
    title, ideas = SEASONS[today.month]
    nxt = SEASONS[today.month % 12 + 1]
    return dict(month=today.strftime("%B"), title=title, ideas=ideas, next_title=nxt[0], next_ideas=nxt[1][:3],
                tip=("Holiday reels need to go up 2-4 weeks before the day: people plan gifts early."
                     if today.month in (1, 3, 4, 9, 10, 11, 12) else
                     "Post 3-4 times a week if you can; consistency beats perfection."))


def hot_topics(data_dir):
    """Words that keep coming up in this week's most-watched crochet / clay Shorts (from the Trends cache)."""
    f = Path(data_dir) / "_trends_cache.json"
    if not f.exists():
        return dict(words=[], videos=[], have=False)
    c = json.loads(f.read_text())
    items = c.get("items", [])
    words = Counter()
    for it in items:
        seen = set()
        for w in re.findall(r"[a-z][a-z']{2,}", (it.get("title") or "").lower()):
            w = w.strip("'")
            if w not in STOP and w not in seen and not w.startswith("#"):
                words[w] += 1 + it.get("per_day", 0) / 100000
                seen.add(w)
    top = [w for w, _ in words.most_common(14)]
    return dict(words=top, have=True, at=c.get("at"),
                videos=[dict(title=i["title"], url=i["url"], thumb=i.get("thumb"), per_day=i["per_day"], channel=i["channel"])
                        for i in items[:6]])


def item_tips(thing):
    t = (thing or "").lower()
    if re.search(r"clay|polymer|resin", t):
        return "clay", ITEMS[-1][2]
    for pat, kind, tips in ITEMS:
        if re.search(pat, t):
            return kind, tips
    return "piece", ["Film the moment it 'becomes' the thing (the face, the last detail).",
                     "Show scale: in your hand or next to something familiar.",
                     "End on a clean, close, well-lit shot of the finished piece."]


def fill(text, thing):
    if thing and " the " in thing:          # "chunny the panda" reads as "the panda" in sentences
        thing = thing.split(" the ", 1)[1]
    return text.replace("{thing}", thing or "plushie").replace("{hours}", "3")


def ideas_list():
    return [dict(id=k, name=v["name"], emoji=v["emoji"], why=v["why"], level=v["level"], length=v["length"],
                 film_minutes=v["film_minutes"], vibe=v["vibe"], format=v["format"], shots=len(v["shots"]))
            for k, v in IDEAS.items()]


def plan(idea_id, thing=""):
    """A filming plan: the idea's shot list, adapted to what you're making."""
    idea = IDEAS.get(idea_id) or IDEAS["reveal-first"]
    thing = (thing or "").strip()
    kind, tips = item_tips(thing)
    clay = kind == "clay" or re.search(r"clay|polymer|resin", thing.lower() or "")
    shots = []
    for what, angle, secs, tip in idea["shots"]:
        if clay:   # swap the yarn words for clay ones
            what = (what.replace("yarn, hook and pattern", "clay, tools and colors").replace("ball of yarn", "block of clay")
                    .replace("The magic ring / first stitches", "Mixing and conditioning the clay")
                    .replace("Building the shape (a few rounds)", "Shaping the base")
                    .replace("Stuffing it", "Adding the small details").replace("Sewing on the details", "Adding the face details")
                    .replace("Yarn being pulled off the skein", "Clay being squished and rolled")
                    .replace("Hook going in and out, slowly", "Tools pressing into the clay, slowly")
                    .replace("Squishing the stuffing", "Cutting a clean slice")
                    .replace("Snipping the yarn tail", "Tapping it out of the mold")
                    .replace("Brushing / fluffing (fuzzy yarn) or tightening the last stitch", "Smoothing it with a fingertip or soft brush")
                    .replace("yarn", "clay"))
            tip = tip.replace("yarn", "clay").replace("Yarn", "Clay")
        shots.append(dict(what=fill(what, thing), angle=angle, seconds=secs, tip=fill(tip, thing)))
    ex_whole, ex_shots = example_queries(idea_id, thing)
    for s, q in zip(shots, ex_shots + [ex_whole] * len(shots)):
        s["example"] = q
    return dict(id=idea_id if idea_id in IDEAS else "reveal-first", name=idea["name"], emoji=idea["emoji"], example=ex_whole,
                why=idea["why"], length=idea["length"], level=idea["level"], film_minutes=idea["film_minutes"],
                vibe=idea["vibe"], format=idea["format"], thing=thing, kind=kind, shots=shots, piece_tips=tips,
                hooks=[fill(h, thing or ("clay charm" if clay else "plushie")) for h in idea["hooks"]],
                setup=[dict(title=a, text=b) for a, b in SETUP])


# what to search to see real reels of each idea, and of each of its shots
EXAMPLES = {
    "reveal-first": ("{m} amigurumi reveal", ["{m} finished plushie reveal", "{m} flat lay supplies", "{m} magic ring close up",
                     "{m} amigurumi process", "{m} stuffing amigurumi", "{m} sewing eyes amigurumi", "{m} plushie reveal"]),
    "asmr": ("{m} asmr", ["yarn asmr", "{m} asmr close up", "stuffing amigurumi asmr", "cutting yarn asmr",
             "{m} brushing fuzzy yarn", "squishy plushie asmr"]),
    "speedrun": ("{m} timelapse", ["{m} timelapse start", "{m} amigurumi timelapse", "{m} finished piece with leftover yarn",
                 "{m} finished plushie close up"]),
    "pov-order": ("pov packing {m} order", ["pov you ordered {m} small business", "{m} picking yarn colors for an order", "{m} small business making an order process",
                  "packing {m} order small business", "packing orders asmr small business", "{m} order packing reveal"]),
    "before-after": ("yarn to plushie transition", ["yarn to plushie transition", "{m} hand transition before after",
                     "{m} plushie spin"]),
    "tutorial": ("{m} tip", ["{m} mistake fix", "{m} tutorial slow", "{m} tutorial step by step", "{m} hack",
                 "{m} before after tip"]),
    "day-in-life": ("day in the life {m} small business", ["morning {m} coffee", "{m} work space setup", "{m} small business day",
                    "{m} work in progress close up", "{m} market prep pieces", "cozy {m} night"]),
    "voice-hands": ("{m} talking while crocheting voiceover", ["{m} finished plushie reveal", "{m} voiceover process",
                    "{m} close up detail", "{m} plushie reveal"]),
    "face-story": ("{m} storytime talking to camera", ["{m} holding plushie talking", "{m} storytime", "{m} close up detail",
                   "{m} plushie reveal"]),
    "rate-it": ("guess what i'm making {m}", ["guess what i'm making {m}", "{m} progress", "{m} reveal rate it"]),
}


def example_queries(idea_id, thing=""):
    """(search for the whole reel idea, [search per shot]) adapted to crochet or clay."""
    kind, _ = item_tips(thing)
    m = "polymer clay" if kind == "clay" or re.search(r"clay|polymer|resin", (thing or "").lower()) else "crochet"
    whole, shots = EXAMPLES.get(idea_id) or EXAMPLES["reveal-first"]
    if m != "crochet":
        shots = [s.replace("magic ring", "conditioning").replace("sewing eyes amigurumi", "adding face details").replace("brushing fuzzy yarn", "smoothing").replace("yarn", "clay").replace("amigurumi", "clay").replace("plushie", "charm").replace("stuffing", "sculpting")
                 for s in shots]
        whole = whole.replace("amigurumi", "charm").replace("yarn to plushie", "clay to charm")
    tidy = lambda t: " ".join(w for k, w in enumerate(t.format(m=m).split()) if k == 0 or w != t.format(m=m).split()[k - 1])  # no "clay clay"
    return tidy(whole), [tidy(s) for s in shots]


def suggest_idea(thing):
    """Best idea for a piece when you don't pick one."""
    kind, _ = item_tips(thing)
    return {"blanket": "speedrun", "granny square": "speedrun", "wearable": "reveal-first", "winter wear": "reveal-first",
            "mini": "before-after", "bug": "reveal-first", "ornament": "rate-it", "flowers": "reveal-first",
            "clay": "asmr"}.get(kind, "reveal-first")


def shotlist_html(pl):
    """A phone-friendly page with tick boxes, for filming."""
    import html
    e = html.escape
    def ex(s):
        v = s.get("video")
        if not v:
            return ""
        views = f"{v['views'] / 1e6:.1f}M" if v["views"] >= 1e6 else f"{round(v['views'] / 1e3)}K" if v["views"] >= 1e3 else str(v["views"])
        img = f"<img src='{e(v['thumb'])}' alt=''>" if v.get("thumb") else ""
        return (f"<a class=ex href='{e(v['url'])}'>{img}"
                f"<span>▶ Watch a real example<br><small>{views} views · {v['duration']}s</small></span></a>")
    rows = "".join(f"<li><label><input type=checkbox><span><b>Step {i + 1}: {e(s['what'])}</b><br><small>📐 {e(s['angle'])}"
                   f"{' · ⏱ ' + str(s['seconds']) + ' s' if s['seconds'] else ''}<br>💡 {e(s['tip'])}</small></span></label>{ex(s)}</li>"
                   for i, s in enumerate(pl["shots"]))
    tips = "".join(f"<li>{e(t)}</li>" for t in pl["piece_tips"])
    setup = "".join(f"<li><b>{e(s['title'])}:</b> {e(s['text'])}</li>" for s in pl["setup"])
    hooks = "".join(f"<li>{e(h)}</li>" for h in pl["hooks"])
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Shot list: {e(pl['name'])}</title>
<style>body{{font:16px system-ui;margin:0;padding:18px;background:#fff7f9;color:#3a2230}}h1{{font-size:22px;margin:0 0 4px}}
h2{{font-size:17px;margin:22px 0 8px}}ol,ul{{padding-left:20px}}li{{margin:10px 0}}label{{display:flex;gap:10px;align-items:flex-start}}
input{{width:22px;height:22px;margin-top:2px;accent-color:#e05a9a}}input:checked+span{{opacity:.45;text-decoration:line-through}}
small{{color:#6d5260}}a.ex{{display:flex;gap:10px;align-items:center;margin:8px 0 0 32px;padding:6px;background:#ffe1ee;border-radius:12px;color:#3a2230;text-decoration:none;font-weight:600}}
a.ex img{{width:72px;height:72px;object-fit:cover;border-radius:8px}}.pill{{display:inline-block;background:#ffe1ee;border-radius:99px;padding:3px 10px;font-size:13px;margin:2px}}</style>
<h1>{e(pl['emoji'])} {e(pl['name'])}{(' · ' + e(pl['thing'])) if pl['thing'] else ''}</h1>
<span class=pill>{e(pl['length'])} reel</span><span class=pill>~{pl['film_minutes']} min filming</span><span class=pill>{e(pl['level'])}</span>
<p>{e(pl['why'])}</p><h2>🎬 Shots (tick as you go)</h2><ol style="list-style:none;padding:0">{rows}</ol>
<h2>🧶 For this piece</h2><ul>{tips}</ul><h2>💬 Hook ideas</h2><ul>{hooks}</ul><h2>📱 Setup</h2><ul>{setup}</ul>
<p><small>Made with Reel Studio. When you're done, drop the clips into ✨ Make it for me.</small></p>"""
