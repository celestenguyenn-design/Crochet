"""Ready-made templates (like CapCut's): pick one, drop in your clips, get that exact style.

A template fixes the creative choices that make it recognizable (format, pace, look, font, transitions,
caption style, song genre…) and leaves the rest to Make a reel for me, so two reels from the same
template still aren't identical (different hook, song, cuts and colors within the template).
"""

TEMPLATES = [
    dict(id="soft-reveal", name="Soft reveal", emoji="🎁", tag="Most popular",
         desc="Finished piece first, then how it was made, ending on a sparkly reveal. Works for anything.",
         clips="3-8 clips or photos · last one = the finished piece",
         fix=dict(format="end-first", pace="calm", flavor="airy", font="Quicksand-Bold", anim="fade", transition="crossfade",
                  reveal="sparkles", grade="soft", palette="cream", genre="musicbox", sfx="leaf", hook_style="wait"),
         cc="karaoke", preview=dict(bg=["#fff4e8", "#ffd9e4"], text="#5c3c24", accent="#ffb3c8", sample="the last part is my favorite")),
    dict(id="asmr-close", name="Satisfying ASMR", emoji="🎧", tag="Calm",
         desc="Slow close-ups with the real sound of your yarn or clay. Soft song, gentle captions.",
         clips="3-6 close-up clips with sound (phone 10 cm away)",
         fix=dict(format="asmr", pace="asmr", flavor="journal", font="Gaegu-Bold", anim="type", transition="dip",
                  reveal="petals", grade="film", palette="cocoa", genre="lofi", sfx="squish", hook_style="asmr"),
         cc="build", preview=dict(bg=["#3a2a24", "#6b4f42"], text="#fff8f0", accent="#ffcf9e", sample="sound on")),
    dict(id="speedrun", name="Speedrun", emoji="⏱", tag="Fast",
         desc="Hours of work in 15 seconds: quick beat cuts, a timer-style hook and a confetti finish.",
         clips="one long recording or 5-10 clips, same camera spot",
         fix=dict(format="speedrun", pace="snappy", flavor="bubbly", font="Chewy-Regular", anim="pop", transition="whip",
                  reveal="confetti", grade="clean", palette="sky", genre="pop", sfx="pluck", hook_style="speed"),
         cc="pop", preview=dict(bg=["#e6f3ff", "#b9dcff"], text="#40608c", accent="#ffd84d", sample="5 hours in 15 seconds")),
    dict(id="pov-order", name="POV: your order", emoji="📦", tag="Small shop",
         desc="Made-for-you story: the order, making it, wrapping it. Great for showing your shop.",
         clips="the order note, a few making clips, packing, the sealed package",
         fix=dict(format="pov", pace="snappy", flavor="sticker", font="DynaPuff-Medium", anim="bounce", transition="zoom",
                  reveal="hearts", grade="cozy", palette="peach", genre="bossa", sfx="wood", hook_style="pov"),
         cc="box", preview=dict(bg=["#fff1e6", "#ffc9a8"], text="#c0603a", accent="#ff9e5e", sample="pov: you ordered a frog")),
    dict(id="guess-it", name="Guess what it is", emoji="👀", tag="Comments",
         desc="Starts with a mystery and ends with the reveal and a question, so people comment their guesses.",
         clips="half-made piece first, progress clips, the finished piece last",
         fix=dict(format="question", pace="snappy", flavor="marshmallow", font="Sniglet-ExtraBold", anim="pop", transition="flash",
                  reveal="confetti", grade="clean", palette="berry", genre="bouncy", sfx="bubble", hook_style="question"),
         cc="karaoke", preview=dict(bg=["#ffe3f0", "#ffb8d6"], text="#9c2758", accent="#ffd84d", sample="guess what i'm making")),
    dict(id="photo-glow", name="Photo glow-up", emoji="🪄", tag="Photos only",
         desc="Just photos? Each one comes alive with AI 3D motion on a soft studio background.",
         clips="3-10 photos of the finished piece from different angles",
         fix=dict(format="showcase", pace="calm", flavor="classic", font="Fredoka-SemiBold", anim="slide", transition="zoom",
                  reveal="bubbles", grade="soft", palette="blush", genre="acoustic", sfx="leaf", hook_style="show"),
         cc="karaoke", alive=True, backdrop="blush",
         preview=dict(bg=["#ffe9f0", "#ffcde0"], text="#d0587e", accent="#ff7eb6", sample="meet my newest make")),
    dict(id="storytime", name="Storytime voice", emoji="🗣", tag="Talking",
         desc="An AI voice tells the story while big word-by-word captions light up, like a talking reel.",
         clips="3-8 clips or photos",
         fix=dict(format="end-first", pace="calm", flavor="classic", font="Baloo2-Bold", anim="fade", transition="crossfade",
                  reveal="sparkles", grade="cozy", palette="lilac", genre="lofi", sfx="leaf", hook_style="story"),
         cc="box", narrate=True,
         preview=dict(bg=["#f4ecff", "#d9c8ff"], text="#7a4fa0", accent="#c9a7ff", sample="this started as a ball of yarn")),
    dict(id="before-after", name="Before → after", emoji="✨", tag="Easy",
         desc="A ball of yarn, then the finished piece in the same spot. Two clips, big wow.",
         clips="2 clips: the yarn in your hand, then the piece in the same hand",
         fix=dict(format="before-after", pace="snappy", flavor="bubbly", font="Nunito-ExtraBold", anim="pop", transition="flash",
                  reveal="sparkles", grade="clean", palette="mint", genre="pop", sfx="bubble", hook_style="story"),
         cc="pop", preview=dict(bg=["#e9fbf2", "#bdf0d6"], text="#2f7a5c", accent="#7cf0c8", sample="from yarn to this")),
    dict(id="cozy-vlog", name="Cozy little vlog", emoji="☕", tag="Aesthetic",
         desc="A slow day in your tiny studio: warm colors, film look, soft acoustic song.",
         clips="4-8 clips: tea, setup, working, details, the finished pieces",
         fix=dict(format="end-first", pace="calm", flavor="journal", font="Mali-SemiBold", anim="words", transition="dip",
                  reveal="petals", grade="film", palette="cream", genre="acoustic", sfx="wood", hook_style="story"),
         cc="build", preview=dict(bg=["#f6ead8", "#e2c9a6"], text="#5c3c24", accent="#ffcf9e", sample="a cozy day in my studio")),
    dict(id="pattern-drop", name="Free pattern drop", emoji="📝", tag="Patterns",
         desc="Shows off the piece and tells people to comment for your pattern. Built for saves and comments.",
         clips="3-8 clips or photos of the piece",
         fix=dict(format="showcase", pace="snappy", flavor="sticker", font="Sniglet-ExtraBold", anim="bounce", transition="zoom",
                  reveal="hearts", grade="soft", palette="blush", genre="bouncy", sfx="pluck", hook_style="pattern"),
         cc="karaoke", pattern=True,
         preview=dict(bg=["#fff0f6", "#ffc2dc"], text="#d0587e", accent="#ffd84d", sample="free pattern")),
]
# fast & bold: cuts land on the beat, every cut punches in, big words pop on the beat
TEMPLATES += [
    dict(id="beat-drop", name="Beat drop", emoji="⚡", tag="Fast & bold",
         desc="A new shot on every beat, each one punching in, with huge words popping one per beat. High energy.",
         clips="5-10 clips or photos (more = more cuts)",
         fix=dict(format="end-first", pace="snappy", flavor="bubbly", font="Chewy-Regular", anim="pop", transition="flash",
                  reveal="confetti", grade="clean", palette="berry", genre="pop", sfx="pluck", hook_style="wait"),
         cc="pop", style=dict(beats=1, hook_beats=3, reveal_beats=7, punch_all=True, bold=True, bar=True),
         preview=dict(bg=["#ff4f8b", "#ffb347"], text="#ffffff", accent="#fff200", sample="wait for it")),
    dict(id="bold-words", name="Bold words", emoji="🅱", tag="Fast & bold",
         desc="Cuts every two beats while big bold words build up on screen in time with the song.",
         clips="4-8 clips or photos",
         fix=dict(format="end-first", pace="snappy", flavor="classic", font="Nunito-ExtraBold", anim="pop", transition="whip",
                  reveal="sparkles", grade="clean", palette="sky", genre="bouncy", sfx="bubble", hook_style="story"),
         cc="build", style=dict(beats=2, hook_beats=4, reveal_beats=8, punch_all=True, bold=True),
         preview=dict(bg=["#1f2a44", "#3f5d9c"], text="#ffffff", accent="#7cf0c8", sample="from yarn to this")),
    dict(id="big-title", name="Big title", emoji="🔠", tag="Fast & bold",
         desc="Opens with a giant title behind your piece (AI cutout), then quick beat cuts to the reveal.",
         clips="3-8 clips or photos · first and last should show the piece",
         fix=dict(format="end-first", pace="snappy", flavor="classic", font="Baloo2-Bold", anim="slide", transition="zoom",
                  reveal="sparkles", grade="soft", palette="cream", genre="pop", sfx="wood", hook_style="show"),
         cc="pop", style=dict(beats=2, hook_beats=6, reveal_beats=8, punch_all=True, bold=True, behind=True, short_hook=True),
         preview=dict(bg=["#f3e2c7", "#d9a978"], text="#ffffff", accent="#ff7eb6", sample="NEW MAKE")),
    dict(id="flash-recap", name="Flash recap", emoji="💥", tag="Fast & bold",
         desc="Everything you made in a few seconds: rapid flashes on the beat, then it slows down for the reveal.",
         clips="6-12 clips or photos of the whole process",
         fix=dict(format="speedrun", pace="snappy", flavor="bubbly", font="Sniglet-ExtraBold", anim="pop", transition="flash",
                  reveal="confetti", grade="clean", palette="mint", genre="pop", sfx="pluck", hook_style="speed"),
         cc="pop", style=dict(beats=1, hook_beats=2, reveal_beats=8, punch_all=True, bold=False, bar=True),
         preview=dict(bg=["#00c896", "#00a0ff"], text="#ffffff", accent="#fff200", sample="5 hours. go.")),
    dict(id="hype-pattern", name="Hype pattern drop", emoji="📣", tag="Fast & bold",
         desc="Beat cuts and big bold words that end on FREE PATTERN, so nobody has to read the description.",
         clips="3-8 clips or photos of the piece",
         fix=dict(format="showcase", pace="snappy", flavor="sticker", font="DynaPuff-Medium", anim="bounce", transition="zoom",
                  reveal="hearts", grade="soft", palette="blush", genre="bouncy", sfx="pluck", hook_style="pattern"),
         cc="box", pattern=True, style=dict(beats=2, hook_beats=4, reveal_beats=9, punch_all=True, bold=True, pattern_end=True),
         preview=dict(bg=["#ff7eb6", "#c9a7ff"], text="#ffffff", accent="#ffd84d", sample="free pattern")),
]
BY_ID = {t["id"]: t for t in TEMPLATES}


def apply_style(q, tpl):
    """The fast & bold look: beat-length shots, a punch on every cut, big words on the beat."""
    import re
    import uuid
    from . import opener
    from .project import beat, link_captions, retime_captions
    from .writer import no_emoji
    st = (tpl or {}).get("style")
    if not st or not q.get("shots"):
        return q
    b = beat(q)
    media = {m["name"]: m for m in q["media"]}
    link_captions(q)
    shots = q["shots"]
    n = len(shots)
    for i, s in enumerate(shots):
        if s.get("tease"):
            continue
        first = i == 0 or (i == 1 and shots[0].get("tease"))
        beats = st.get("hook_beats", 3) if first else st.get("reveal_beats", 8) if i == n - 1 else st.get("beats", 2)
        dur = round(beats * b, 4)
        if s["kind"] == "video":
            sp = min(3.0, max(0.6, (s["out"] - s["in"]) / max(s["dur"], 1e-3)))
            total = float((media.get(s["media"]) or {}).get("duration") or (s["out"] + 1))
            length = min(dur * sp, total - 0.05)
            mid = (s["in"] + s["out"]) / 2
            a = min(max(0.0, mid - length / 2), max(0.0, total - 0.05 - length))
            s["in"], s["out"] = round(a, 3), round(a + length, 3)
        s["dur"] = dur
        if st.get("punch_all"):
            s["punch"] = True
    retime_captions(q, None)
    T = sum(s["dur"] for s in shots)
    reveal_at = T - shots[-1]["dur"]
    hook = opener.hook_caption(q)
    hook_end = sum(s["dur"] for s in shots[:2 if shots[0].get("tease") else 1])
    if hook:
        hook["start"], hook["end"] = 0.05, round(hook_end, 3)
        if st.get("short_hook"):
            words = no_emoji(hook["text"]).replace("\n", " ").split()
            hook["text"] = " ".join(words[:3]) if len(words) > 3 else " ".join(words)
    if st.get("bold"):
        steps = [c for c in q["captions"] if c is not hook and c.get("pos", "top") == "top" and c.get("text", "").strip()
                 and hook_end - 0.01 <= c["start"] < reveal_at]
        phrases = [[w for w in re.sub(r"[^\w\s'!?.,-]", "", no_emoji(c["text"])).replace("\n", " ").split() if w] for c in steps]
        phrases = [ph for ph in phrases if ph]
        q["captions"] = [c for c in q["captions"] if c not in steps]
        limit = reveal_at + 0.01
        if st.get("pattern_end"):            # the last words land on the reveal
            limit = reveal_at - 6 * b + 0.01
        t = hook_end
        for ph in phrases:                   # whole phrases only, one word per beat
            if t + len(ph) * b > limit:
                break
            for k in range(0, len(ph), 3):
                part = ph[k:k + 3]
                ws = [[w, round(t + j * b, 3), round(t + (j + 1) * b, 3)] for j, w in enumerate(part)]
                q["captions"].append(dict(id=uuid.uuid4().hex[:8], start=ws[0][1], end=ws[-1][2], pos="middle",
                                          text=" ".join(part), words=ws, auto=False))
                t += len(part) * b
        if st.get("pattern_end"):
            t = max(t, reveal_at - 6 * b)
            for part in (["FREE", "PATTERN"], ["LINK", "ON", "MY", "PROFILE"]):
                ws = [[w, round(t + j * b, 3), round(t + (j + 1) * b, 3)] for j, w in enumerate(part)]
                last = part is not None and part[0] == "LINK"
                q["captions"].append(dict(id=uuid.uuid4().hex[:8], start=ws[0][1],
                                          end=round(T if last else ws[-1][2] + b, 3), pos="middle",
                                          text=" ".join(part), words=ws, auto=False))
                t += (len(part) + 1) * b
    cc = dict(q.get("cc") or {})
    cc.update(style=tpl.get("cc") or cc.get("style") or "pop", upper=True, emoji=False)
    q["cc"] = cc
    o = {}
    if st.get("bar"):
        o["bar"] = True
    if st.get("behind"):
        from . import depth
        if depth.ready():
            o["behind"] = True
    if o:
        opener.apply(q, o)
    return q


def public():
    return [{k: t[k] for k in ("id", "name", "emoji", "tag", "desc", "clips", "preview")}
            | dict(cc=t.get("cc"), narrate=bool(t.get("narrate")), alive=bool(t.get("alive")), backdrop=t.get("backdrop"),
                   font=t["fix"]["font"], anim=t["fix"]["anim"], transition=t["fix"]["transition"], reveal=t["fix"]["reveal"],
                   genre=t["fix"]["genre"], pace=t["fix"]["pace"], fast=bool(t.get("style")))
            for t in TEMPLATES]
