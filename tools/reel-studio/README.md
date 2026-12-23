# Reel Studio ✦

Your own free reel editor: CapCut-style timeline plus a Captions-style "tell it what you want" box.
It runs on your computer and opens in your browser. Your clips never leave your PC.


## Claude as the brain (optional, best results)

With a paid Claude plan, Reel Studio can use Claude instead of the small local AI. Install Claude Code, run
`claude auth login` once, and the badge says **Claude is on**. Claude looks through every clip, plans the reel
(title, moments, words, ending), then looks again at each moment it picked. It never says a piece is done when the
clips don't show it finished. Pick **Big title, calm shots** for one huge title and long quiet shots.
It counts toward your plan's normal limits. Small still pictures from your clips are sent to Claude; the videos stay
on your computer. Not signed in: Ollama or the built-in rules are used, as before.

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

**Fastest: just drop your clips anywhere on the home screen** (or send them from your phone). You get three
quick questions: **What is this?**, **What do you want this reel to be?** (finished piece first, the making
start to finish, calm and satisfying, cute, cozy, or let it decide) and **Anything I should know?** (whose
pattern it is, like "pattern by @name", which goes in your captions and never on the video, "it glows in the dark", how long). Then it makes one reel, checks it and shows it to you. **More
options** opens the full page with your answers filled in. From the phone, the questions pop up once your
clips stop arriving. Leave "What is this?" empty and it looks at the finished piece and guesses; fix the
name under the reel and click **Remake with this name** if it's wrong.

Or click **✨ Make a reel for me** to choose things yourself:

1. Drop in your clips, or click **📱 Send them from my phone**: scan the QR code, pick the clips on your
   phone and they arrive over your Wi-Fi (no cables). 3-8 short clips, or one long recording, both work.
2. Type what you made ("tiny crochet bee"), choose **how many** (1 reel · 3 to pick from · 📅 a week of
   reels), pick a vibe (Surprise me, Cute, Cozy, Satisfying ASMR, Upbeat, Calm) and, if you like, a reel idea
   and an AI voice telling the story.
3. A couple of minutes later (about one to two minutes per reel) you get the finished reel: download it, send
   it to your phone with a QR code, copy the ready-made Instagram/TikTok/YouTube captions and hashtags,
   **🔀 Make a different one**, or **✏️ Fine-tune it** in the editor.

- **3 to pick from**: three different takes on the same clips. Keep your favorite (the others are deleted)
  or keep all three.
- **📅 A week of reels**: film one piece once and get 4 *different kinds* of reel (ASMR, speedrun, order
  packing, quick tip, POV, guess-it…), each with its own look, song and hook, plus the day to post each one,
  so your feed never repeats itself. Also on the Ideas screen: **📅 Film once, get a week of reels**.
  Versions share your clips (hard links), so they take no extra disk space.
- **Smart clip picking**: it skips dark, blurry and shaky moments, turns one long recording into several
  steps (ending on the finished piece), and spots the finished-piece clip even when it isn't the last file.
- **Takes its time, checks twice**: the clip-reading AI looks at *every* candidate moment of every clip
  (three frames each: start, middle, end), not just a few. After the reel is made, Reel Studio **watches the
  finished video itself**, step by step: dark, blurry or frozen moments, a setup shot instead of your hands
  working, steps that flash by too fast, cuts that miss the beat, captions that vanish before you can read
  them, music that drops out or distorts, sound and picture ending at different times. It fixes what it finds,
  makes it again and watches again (up to three passes, on quick drafts so it stays fast), then makes the
  full-quality video once before showing you. The results page
  lists what it checked, what it fixed and anything it couldn't. It can't judge taste or hear whether the song
  fits; that's still yours. It takes a few minutes longer.
- **Smart sounds from what happens in your clips**: it watches the finished picture for moments a sound
  designer would mark. The lights go off / a blacklight comes on (found from the picture turning purple, because
  phones brighten a dark room on their own): a light-switch click, the music drops out for a moment, then the
  sparkle when the glow shows. A UV lamp coming on: its click and a quiet hum. Scissors in a step (the clip-reading
  AI spots them): a snip. Text that types itself out: keyboard typing. A caption that pops in mid-step: a soft
  click. The question at the end: a ding. Photos: a camera shutter. The text colors also suit your clips (a
  glowing piece gets night colors). The results page says what it added and why. Turn it off in Sounds →
  Smart sounds.
- **🔊 Sound library** (editor → Sounds): typing, one key, mouse click, ding, camera shutter, whoosh, pop,
  ka-ching, record scratch, boom, sparkle, riser, light switch, UV lamp hum, scissor snip. Tap one to hear it,
  **＋** drops it at the playhead, ◀ ▶ nudge it, ✕ takes it out. They're all made from scratch on your PC, so
  no copyright claims.
- **Loop ending**: the last half second flows back into the first frame, so people rewatch without noticing.
- **✅ Engagement check** (on the results and as **✅ Check** in the editor): a quick opening, a short readable
  hook, captions that fit, the right length, quick cuts, a question at the end, the loop, text clear of the
  apps' buttons, and sound, each explained in plain words with a one-tap fix (or **Fix everything**). Make
  a reel for me already fixes what it can. Nobody can promise a reel goes viral; these are the parts an edit
  controls.
- **🎵 Trending sounds**: the results page explains how to post the **no-music version** and add a trending
  sound inside Instagram/TikTok, which usually helps reach there.

Every reel comes out one of a kind. Reel Studio picks the reel idea, pace, look, font, caption animation,
transition, reveal effect, color look, text colors, sound-effect set, hook, step captions, ending question and
stickers, favoring what your recent reels **haven't** used, and checks the whole mix against your last reels.
Each one also gets its **own original song** (cozy lo-fi, cute & bouncy, dreamy music box, upbeat pop, warm
acoustic or café bossa) written for that reel in a second or two on your PC: a soft intro under the hook, the
beat during the steps and a lift right on the reveal. The songs are 100% yours, so no copyright claims.
It also makes a cover (plus the 4:5 grid crop). Nothing is ever posted for you.

**🛍 Make an order with me:** a ~10 second reel: the finished piece with a stacked title (small MAKE, big
"an order", small WITH ME), the making in quick one-second cuts on the beat, then a long last look. Pick it
in the quick questions, the Reel idea list, or just write "make an order with me". Film the finished piece
first and last, and one short clip per step.

**Big word titles:** some reels put the last word of the hook or ending caption on its own line, bigger
and in swapped colors (still Mali). Change or turn it off on any caption: **Big word** in the caption panel.

**Loudness:** every export is set to -14 LUFS, the level TikTok, Reels and Shorts play at, so yours isn't
quieter than the next video (or turned down by the app).

## 📅 What should I film today?

The first card on the home screen. It picks one idea for today (the season, what's trending in crochet Shorts,
what you haven't posted lately) and spells out **exactly what to film for the first 3 seconds** plus the hook
line, then the other shots with timings, real example videos and tiny-room filming tips. "Another idea" if it
doesn't click, "To my phone" for the shot list, "I filmed it" goes straight to Make a reel for me.
Face on camera is optional: tick "I'm up for showing my face" to include those ideas. "Talk while you make"
reels use your voice with only your hands on camera.

## 🎣 The first 3 seconds

Every reel Make a reel for me builds now opens with a **zoom punch** (the first frame snaps out from a
close-up), a **sound on the first frame**, and for process reels a **1-second flash of the finished piece**
before jumping back to the start. Sometimes a progress bar, and sometimes the hook in big letters
**behind you or your piece** (depth text). The 🎣 First 3 sec button in the editor shows a 3-second score and
lets you change all of it: how it opens, the hook line (or type your own), each scroll-stopper, "Play the
first 3 seconds", and a preview of the text-behind effect. The engagement check scores the opening too.

## 🗣 Talking videos (your face or your voice)

Drop in clips where you talk and Make a reel for me notices: it cuts out the pauses and "um"s (jump cuts),
zooms in a little on every other cut so the picture keeps changing, puts your words on screen word by word,
keeps the music quiet under your voice, and closes on your finished piece. In the editor: 🪄 AI tools →
🗣 Edit my talking clips. Your own voice always wins over the AI voice.

## 📦 Posting pack (after you export)

Tabs for Instagram, TikTok, YouTube Shorts and Pinterest: which file to upload (with music, or sound
effects only so you can add a trending sound in the app), the caption, hashtags, title and description for
that app (Pinterest gets a keyword title, description and board name), and what to tap. Nothing is ever
posted for you.

## 📐 Templates

Like CapCut's templates: pick a ready-made style on the home screen, drop in your clips, done. Each card
plays a little preview of its look. There are 10: Soft reveal, Satisfying ASMR, Speedrun, POV: your order,
Guess what it is, Photo glow-up (photos only), Storytime voice, Before → after, Cozy little vlog and
Free pattern drop. A template fixes what makes the style recognizable (format, pace, look, font, cuts,
caption style, song type, effects) and Make a reel for me fills in the rest, so two reels from the same
template still never look identical. Each card says what to film for it.

**Fast & bold** (5 more): Beat drop, Bold words, Big title, Flash recap and Hype pattern drop. The cuts land
exactly on the song's beat (every beat or every two), every cut punches in, and big bold words pop on screen
one per beat. Big title puts a giant title behind your piece; Hype pattern drop ends on FREE PATTERN /
LINK ON MY PROFILE right on screen.

## 🪄 AI tools (in the editor, top bar)

- **AI captions**, CapCut style: spoken words show in short chunks and the word being said lights up.
  Styles: Karaoke, Highlight box, One word at a time, Words appear as said, Plain. Pick a highlight
  color, ALL CAPS and auto emoji (a matching emoji pops in next to some lines: 🐼 🧶 ✨ …).
  They come from what's said in your clips (CC) or from the AI voice. "Give my middle captions this
  style" applies it to captions you typed. Make a reel for me picks a caption style for every reel.
- **Bring photos to life**: an AI finds your piece in each photo and makes a short video where it floats
  toward you with 3D depth (the background is filled in behind it). Motions: Float, Rise up, Slow turn.
  About 10 seconds a photo. Make a reel for me does this by itself when your clips are photos.
- **Studio background**: the piece is cut out and put on a clean backdrop (blush, cream, baby blue, mint,
  lilac, sunset, pastel checks, polka dots, or your own photo blurred). If the AI can't tell which part of
  a photo is your piece (say it's small in a corner of a big blanket), that photo becomes a framed photo
  card on the backdrop instead of a wrong cutout. "Back to my original photos" undoes it all.
- **Enhance**: a touch brighter, richer color, crisper and less grainy, for every clip and photo.
- **Smart framing**: photo push-ins zoom toward the piece instead of the middle.
- **AI voice + captions** (Revid-style): tick "Add an AI voice" in Make a reel for me (or use the Storytime
  template). It writes a short script from the reel, reads it with the free voice and turns it into
  word-by-word captions.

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

**▶ Step by step, with real videos:** one step at a time, in big letters (what to film, the angle, how long, the
tip), next to a real Short of someone filming that kind of shot. Videos start muted and loop; **🔁 Show me another
one** swaps it, and videos that can't play inside the app are skipped. **✓ Got it, next step** ticks it off; the last
step opens Make a reel for me. With the key, the phone shot list also gets a "Watch a real example" link per step.

**👀 Real examples:** every filming plan has **See real reels like this**, and every shot has a **👀 Example**
button, so you can see how other creators film that exact step. With a free YouTube key (the same one Hot right
now uses) you get the most-viewed Shorts for it and can watch them right in the app; without one, the buttons
open YouTube (sorted by most viewed), TikTok and Pinterest searches. Instagram doesn't let apps search its reels,
so YouTube Shorts stands in; many creators post the same reels on both.

## Making a reel yourself

1. **✏️ Edit it myself** (or the + card) → drop in your clips/photos (iPhone HDR is fixed automatically).
   Name files in filming order; the **last file should show the finished piece** (it becomes the hook and the reveal).
2. It picks the best moment from every clip (steady, sharp, hands working) and makes a first edit.
   Try **Calm / Snappy / ASMR** for a different first edit.
3. Edit:
   - **Timeline**: click a step to edit it, drag to reorder, drag its right edge to make it longer.
     **Cut like CapCut**: drag a clip's **left edge** to cut off its start, or the **yellow edges** on the clip strip
     in the Edit panel to choose exactly where it starts and ends (drag the middle to use a different part). The
     preview shows the exact frame while you drag. The step keeps its length, so your music and every later cut
     stay put: keeping less of a clip plays it in smooth slow motion (new in-between frames in the export).
     `S` or ✂ splits at the playhead (snapped to the beat); click the part you don't want and press Delete.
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
- **📱 Send from my phone** (editor → Media): scan the QR code, pick clips on your phone and they land in the reel
  you have open, over your Wi-Fi. Use it with **✏️ Edit it myself** to add clips a few at a time as you film.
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

The AI tools above need no Ollama. Captions use Whisper and the voice uses Kokoro, both on your PC. The
photo tools use a free cutout model (IS-Net, about 180 MB, plus U2-Net-p, 5 MB, for text behind you; both in `ai-cutout/`), downloaded once the first
time you open 🪄 AI tools. Everything runs on your computer: nothing is uploaded, no account, no cost.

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
  `studio/checkup.py`: the engagement check. `studio/phone.py`: QR sharing both ways.
  `studio/coach.py`: ideas, seasons, trending words and shot lists. `web/magic.js`: those screens.
- `studio/opener.py`: the first 3 seconds. `studio/depth.py`: text behind you (small fast cutout model).
  `studio/talk.py`: the talking-video edit. `studio/today.py`: what to film today.
  `web/hook.js`, `web/post.js`, `web/today.js`: those screens.
- `studio/cc.py`: word-by-word AI captions (the preview's copy is `web/ai.js`).
  `studio/aivideo.py`: cutout, photos to video, studio backgrounds, smart framing.
  `studio/templates.py`: the templates. `web/ai.js`: the AI tools panel and the templates screen.
- Projects (copied clips, previews, exports) live in `projects/`, which is not uploaded to GitHub.

### Moving words, sounds and doodles

"🎉 Moving words, sounds & doodles" (and "You decide", when Claude is on) makes a livelier edit: words that land one at
a time with one big yellow word, hand-drawn circles, arrows, sparkles and hearts, quick zooms and swipes, and a sound on
the moment it belongs to. The drawing is in `studio/kinetic.py`, with the same math in `web/kinetic.js` for the preview.
