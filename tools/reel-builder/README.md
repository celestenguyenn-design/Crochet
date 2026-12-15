# Reel builder

Turns a set of build-along photos into a 9:16 cozy reel (stop-motion cuts on an 80 BPM beat,
cream/brown rounded captions, leaf pops, sparkle reveal, "made by hookedbyceleste" end card).
First used for the Ivysaur reel (2026-12-08).

Needs: ffmpeg, Python 3 with numpy, scipy, pillow (and fluidsynth + mido for compose_song.py).

1. `python3 compose_song.py` creates sounds/cozy-song.wav: the default music, real recorded
   instruments (FluidR3 GM soundfont via fluidsynth: `apt-get install fluidsynth fluid-soundfont-gm`,
   `pip install mido`). Structure: soft piano intro, swell, drop at 9 s, crash + strings at the
   21 s reveal. `python3 compose_sounds.py` creates sounds/cozy-lofi-original.wav, leaf-pop.wav and
   sparkle-reveal.wav (original audio, made from code, safe from copyright claims).
2. Name photos to match SHOTS in build_reel.py, and edit SHOTS and CAPTIONS for the new plush.
3. `python3 build_reel.py PHOTO_DIR OUT_DIR` writes reel-with-music.mp4 and reel-sfx-only.mp4
   (the second is for adding a sound from Instagram's library).

Font: Nunito ExtraBold (SIL Open Font License, see fonts/OFL-LICENSE.txt).

## AI-made music (optional, free)

`./ai_song.sh WORK_DIR "caption" 32` makes an instrumental with ACE-Step 1.5 (MIT license) on the CPU,
about 3-4 minutes per song after a one-time ~5 GB model download. Then set MUSIC_FILE to the mp3 (in sounds/)
and MUSIC_OFFSET = "auto" (needs `pip install librosa`): it finds the song's beats and starts the reel on
a downbeat, so cuts, pops and the reveal land on the music. Ask for 80 BPM in the prompt so it matches. The Ivysaur version used this caption:
"gentle cozy lo-fi instrumental for a crochet video. Starts very soft with only warm felt piano and music
box, no drums for the first 8 seconds, then soft brushed drums, mellow upright bass and nylon guitar come
in. Sweet glockenspiel melody, warm and calm, ends softly on a held piano chord", 32 s, 80 BPM; auto offset picked 3.815 s (sounds/ivysaur-ai-song.mp3, the version she liked).
It ignored "no drums" but ended nicely on the held chord. Results vary per run; make 2 and pick.

## Video clips (Cubone and later)

Shots can be video clips too: `Clip("IMG_0396", beats, src_in, src_out, gains)` plays that
part of the clip sped up or slowed down to fill its beats. iPhone HDR (HLG) clips are
tonemapped to normal video, then white-balanced (`gains`, or `"auto"`) and given the warm
"cozy lamp" grade (`GRADE`). Put each reel's shots, captions and music in its own config:

    python3 build_reel.py ~/cubone ~/cubone/out reels/cubone.py

`reels/cubone.py` is the example. Songs: `sounds/cubone-ai-song.mp3` (ends ~25 s, its last
chord lands on the reveal) and `sounds/cubone-ai-song-2.mp3` (runs the whole reel).

## Sound effects: a new set for each reel

Don't reuse Ivysaur's leaf pop and sparkle on every reel. `python3 compose_sfx.py THEME [ROOT]`
makes `sounds/THEME-pop.wav` and `sounds/THEME-reveal.wav` in the song's key (ROOT 62 = D):
`wood` (marimba tok + harp sweep; Cubone), `bubble` (water blip + glass chimes), `pluck`
(kalimba + music-box twinkle). Set `POP_SFX` / `REVEAL_SFX` in the reel config.

## Fixing older reels / product videos

`python3 fix_video.py IN.mp4 OUT.mp4 [--end SECONDS] [--strength 1.0] [--no-tonemap]` gives a
finished video the same warm lighting fix (iPhone HDR tonemap, gentle white balance, cozy grade)
and can cut an app end screen (`--end`). Used 2026-12-08 on the site's Mudkip (CapCut outro cut
at 35.5 s), Turtwig (`--no-tonemap`: it was edited already, only the HDR tag was wrong),
Chikorita and Leafeon reels (sent to her for posting; she does NOT want them on the website,
so assets/videos was left unchanged). Package Panda and the kissing bears were left alone: their
bright pink scenes washed out with the grade.

## Flavors: every reel gets its own look

Set `FLAVOR` in the reel config (flavor.py): `classic` (Ivysaur/Cubone look), `marshmallow`
(Fredoka like Captions AI, pop-in text, flashes, hearts), `sticker` (white pill labels, words pop
in, zoom punches, confetti), `journal` (handwritten typewriter text, whip pans, petals, film grain,
yarn progress bar), `bubbly` (puffy bouncing text, dips, bubbles), `airy` (light text sliding up,
crossfades, clean grade). Override any part with `STYLE = {...}` (font, size, fill, stroke,
anim, box, transition, reveal, grade, progress). Fonts are in fonts/ (see fonts/README.md).
Also vary the music (BEAT/BPM, instruments), the SFX theme and the intro hook per reel, and log
each reel in flavors-used.md so the next one is different.
