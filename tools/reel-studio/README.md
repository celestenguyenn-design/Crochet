# Reel Studio ✦

Your own free reel editor: CapCut-style timeline plus a Captions-style "tell it what you want" box.
It runs on your computer and opens in your browser. Your clips never leave your PC.

## Start it (Windows)

1. Get this folder onto your PC: on GitHub, open the repository, switch to this branch,
   **Code → Download ZIP**, unzip it, and open `tools/reel-studio`.
2. Double-click **Start Reel Studio.bat**. The first time it installs what it needs
   (Python, if missing, opens its download page: tick "Add python.exe to PATH"; ffmpeg installs itself).
3. Your browser opens at http://127.0.0.1:8765. Keep the black window open while you edit.

**Updates install themselves:** every time you start it, Reel Studio downloads only the files
that changed (your reels, songs and settings are never touched), and while it's open a banner
offers **Update now** when something new is ready. You never need to download the ZIP again.

Mac/Linux: `./start.sh`. To edit from your phone on the same Wi-Fi: `Start Reel Studio.bat --lan`
and open the address it prints.

## Easiest: ✨ Make a reel for me

On the home screen, click **✨ Make a reel for me**:

1. Drop in your clips (3-8 short clips; the last one should show the finished piece).
2. Type what you made ("tiny crochet bee"), pick a vibe (Surprise me, Cute, Cozy, Satisfying ASMR,
   Upbeat, Calm) and, if you like, a reel idea and an AI voice telling the story.
3. A couple of minutes later you get the finished reel: download it, send it to your phone with a QR code,
   copy the ready-made Instagram/TikTok/YouTube captions and hashtags, **🔀 Make a different one**, or
   **✏️ Fine-tune it** in the editor.

Every reel comes out one of a kind. Reel Studio picks the reel idea, pace, look, font, caption animation,
transition, reveal effect, color look, text colors, sound-effect set, hook, step captions, ending question and
stickers, favoring what your recent reels **haven't** used, and checks the whole mix against your last reels.
Each one also gets its **own original song** (cozy lo-fi, cute & bouncy, dreamy music box, upbeat pop, warm
acoustic or café bossa) written for that reel in a second or two on your PC: a soft intro under the hook, the
beat during the steps and a lift right on the reveal. The songs are 100% yours, so no copyright claims.
It also makes a cover (plus the 4:5 grid crop). Nothing is ever posted for you.

## 🎬 Ideas & how to film

The second button on the home screen helps you decide what to film and how:

- **What people are looking for right now**: this month's ideas (December: ornaments, last-minute gifts,
  stocking stuffers…) and what's coming next, so you can film ahead.
- **🔥 Hot right now**: the most-watched crochet & clay Shorts from the last 2 weeks and the words that keep
  showing up in them (needs the same free YouTube API key as the Trends tab; the page shows how to get one),
  plus links to TikTok's trend pages.
- **Reel ideas that keep working** (finished piece first, satisfying ASMR, speedrun, POV order packing,
  before → after, quick tip, a day in my shop, guess/rate it), each with a **shot-by-shot plan**: what to film,
  from which angle, for how long, and a tip for each shot, plus tips for your exact piece and hook ideas.
- **How do I film…**: type what you're making ("granny square bag", "polymer clay frog") for a plan made for it.
- **📱 Shot list to my phone** opens a tick-box checklist on your phone to follow while you film; **🖨 Print** too.
- **✨ I filmed it: make my reel** goes straight into Make a reel for me with that idea.

## Making a reel yourself

1. **✏️ Edit it myself** (or the + card) → drop in your clips/photos (iPhone HDR is fixed automatically).
   Name files in filming order; the **last file should show the finished piece** (it becomes the hook and the reveal).
2. It picks the best moment from every clip (steady, sharp, hands working) and makes a first edit.
   Try **Calm / Snappy / ASMR** for a different first edit.
3. Edit:
   - **Timeline**: click a step to edit it, drag to reorder, drag its right edge to make it longer, `S` splits.
   - **Edit panel**: caption, length (in beats), speed, **speed ramp** (slow-mo middle, speed then slow…),
     zoom, push-in, **Set zoom spot** (click the piece on the preview), jump to the ★ best moments.
   - **Style**: 6 flavors plus font, text entrance, transition, reveal effect, color look, text colors.
   - **Music**: pick or upload a song, then **Sync cuts to this song's beat**.
   - **Sounds**: real clay/ASMR sound from your clips, sound-effect sets.
   - **✨ Ask AI**: type what you want ("slow down step 2", "cuter font", "caption 3: tiny ears",
     "add hearts at the end", "fresh snappy edit"). Every change can be undone (Ctrl+Z).
4. **Export** → full-quality 1080×1920 with music, plus a sound-effects-only version for adding
   a trending sound inside Instagram/TikTok, and a **publish kit** (captions, hashtags, Shorts title).

Keys: Space play/pause · ←/→ one frame (Shift: one beat) · Ctrl+Z / Ctrl+Shift+Z · Delete.

## New: captions, voiceover, AI songs, looks, trends

- **CC Auto captions** (timeline toolbar): turns what's said in your clips (at normal speed) or your
  voiceover into short word-by-word captions in the middle of the screen. Free speech-to-text that runs
  on your PC; the first use downloads a ~250 MB model. Auto captions are green on the timeline;
  running it again replaces them.
- **🎙 Voiceover**: press record, the reel plays and you talk over it. The music ducks under your voice.
- **Music → ✨ Make an AI song**: pick a mood (cozy, cute, calm ASMR, upbeat, dreamy), optionally
  describe it, and get an original song made to your reel's length, beat-synced automatically.
  The one-time **Set up AI music** downloads the free ACE-Step program and models (~6 GB). If the
  automatic download of the program fails on Windows, it tells you where to get it and where to unzip it.
  About 3-5 minutes per song on a laptop, much faster with a graphics card.
- **Style → ★ Favorite looks**: save a flavor + fonts + colors + sounds and reuse it on any reel.
- **Trends tab**:
  - *Trending formats*: one-click structures that work (finished piece first, satisfying ASMR,
    speedrun, POV, ask a question, packing an order, before → after).
  - *Copy a reel*: drop in a screen recording of any reel; it measures the cuts, timing, length and
    tempo (and what was said) and gives your reel the same rhythm.
  - *Trending Shorts in your niche*: the most-watched recent Shorts for your topics, refreshed every
    6 hours. Needs a free YouTube API key (the tab shows how to get one in 3 steps).
  - Links to TikTok's trending sounds/hashtags/videos pages. Instagram and TikTok don't offer a way for
    apps to list trending reels, so those open in your browser.

## New: more tools

- **🗣 AI narrator** (timeline toolbar): type a script, pick one of 6 voices (▶ to hear each), and a free
  AI voice reads it as your voiceover, with captions timed to it. It fits itself to the reel's length
  (speeds up to 1.3x if needed). The one-time **Set up AI voice** downloads Kokoro (~330 MB, runs on your
  PC); until then Windows' built-in voice is used. Click the purple 🗣 bar on the timeline to change it.
- **Stickers tab**: animated text in 6 styles (bubble, label, neon, rainbow, outline, 3D pop), quick badges
  ("NEW ✨", "sold out!", "link in bio"…), 36 emoji, or upload your own PNG. Each one is added at the
  playhead for 3 s: drag it on the preview to move it, drag the yellow corner (or scroll) to resize, set
  tilt and animation (pop, bounce, spin, slide, type-on, float, wiggle, pulse, shake) in the Edit panel,
  and drag its orange bar on the timeline to change when it shows. They're in the export exactly as previewed.
- **Split screen / picture-in-picture** (Edit panel of any step → *Split screen*): before/after top &
  bottom, side by side, a before → after wipe, or a small clip in a corner. Pick the second clip, click
  its strip to choose which part plays, and edit the before/after labels.
- **🖼 Cover** (top bar): slide to any frame (or jump to the hook, best moment or reveal), type a title in
  one of the 6 text styles, drag it into place, and **Save JPG** (1080×1920, plus the 4:5 crop your profile
  grid shows). Covers are kept in the reel's `covers` folder.
- **📱 Phone** (top bar, or *Send to phone* after an export): a QR code that opens your newest export and cover
  on your phone over your Wi-Fi, with Download buttons (iPhone: Files → Downloads → Share → Save Video).
  Only those files are shared, behind a random link that expires after 24 hours or when you press
  *Stop sharing*; the editor itself stays private to your PC and nothing is uploaded anywhere. The first time,
  Windows may ask whether Python can use networks: tick **Private networks** and Allow.
- **✨ 3 variations** (top bar): three versions of the same edit, each with its own flavor, pace (calm,
  snappy, ASMR), hook and sound-effect set, all different from the current reel and from each other
  (flavors you haven't used lately come first). 🔀 Shuffle for new ideas, **Render all 3**, then download,
  send to your phone, or **Use this one** (undoable). New reels also start with a flavor and sound set you
  haven't used lately, so every reel gets its own.
- **✍ Writer** (right panel): say what it is ("tiny clay panda charm") and press ✨ Write: 5 hooks of
  different kinds (wait-for-it, POV, question, speedrun, story, sound-on, challenge; click one to put it on
  the first step), an Instagram caption, a TikTok caption, hashtags for each, and a YouTube Shorts title and
  description, each with a Copy button and a character count. Uses the free local AI when it's on, built-in
  templates when it isn't. The publish kit after an export uses it too. Nothing is ever posted for you.
- **📈 What's working** (home screen): log each post (reel, platform, link, when, views, likes, comments,
  shares, saves). YouTube numbers and posting time fill in from the link and refresh with ↻ (needs the same
  free YouTube API key as Trends); Instagram and TikTok numbers you type from their Insights and can update
  any time. Each post remembers the reel's style, and the report compares flavor, kind of hook, pace, sound
  effects, length, voice, day and time posted, as "× your usual views" on each platform (so all three can be
  mixed fairly), plus engagement and your best posts. Styles with fewer than 2 posts are marked as unsure.

## The free AI

The ✨ box understands common requests out of the box. For anything in your own words, install
**Ollama** (ollama.com, free) and run `ollama pull qwen2.5:7b` once (about 4.7 GB); the badge turns
green. It runs on your PC: no subscription, nothing sent anywhere. A different model:
set `REEL_STUDIO_MODEL` (e.g. `llama3.1:8b`) before starting.

## Posting

Exports come with a publish kit to paste into each app. Free ways to schedule:
Meta Business Suite (Instagram + Facebook), TikTok's desktop scheduler, YouTube Studio (Shorts).

## How it's built

- `studio/engine.py`: renderer (reuses `../reel-builder`: flavors, fonts, songs, sound effects),
  speed ramps, HDR tonemap, clay-sound mix, beat sync.
- `studio/analyze.py`: preview proxies, filmstrips, best-moment scoring.
- `studio/project.py`: project format, auto edit, and the edit operations (shared by buttons and AI).
- `studio/assistant.py`: Ollama prompt + built-in phrase matcher.
- `studio/server.py`: local web server. `web/`: the editor (plain HTML/CSS/JS, no build step).
- `studio/magic.py`: Make a reel for me (the one-of-a-kind recipe). `studio/tunes.py`: original songs.
  `studio/coach.py`: ideas, seasons, trending words and shot lists. `web/magic.js`: those screens.
- Projects (copied clips, previews, exports) live in `projects/`, which is not uploaded to GitHub.
