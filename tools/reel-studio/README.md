# Reel Studio ✦

Your own free reel editor: CapCut-style timeline plus a Captions-style "tell it what you want" box.
It runs on your computer and opens in your browser. Your clips never leave your PC.

## Start it (Windows)

1. Get this folder onto your PC: on GitHub, open the repository, switch to this branch,
   **Code → Download ZIP**, unzip it, and open `tools/reel-studio`.
2. Double-click **Start Reel Studio.bat**. The first time it installs what it needs
   (Python, if missing, opens its download page: tick "Add python.exe to PATH"; ffmpeg installs itself).
3. Your browser opens at http://127.0.0.1:8765. Keep the black window open while you edit.

Mac/Linux: `./start.sh`. To edit from your phone on the same Wi-Fi: `Start Reel Studio.bat --lan`
and open the address it prints.

## Making a reel

1. **New reel** → drop in your clips/photos (iPhone HDR is fixed automatically).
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
- Projects (copied clips, previews, exports) live in `projects/`, which is not uploaded to GitHub.
