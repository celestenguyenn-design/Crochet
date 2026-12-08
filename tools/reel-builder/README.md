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
about 3-4 minutes per song after a one-time ~5 GB model download. Then set MUSIC_FILE to the mp3's path
and MUSIC_OFFSET to where the reel should start in it. The Ivysaur version used this caption:
"gentle cozy lo-fi instrumental for a crochet video. Starts very soft with only warm felt piano and music
box, no drums for the first 8 seconds, then soft brushed drums, mellow upright bass and nylon guitar come
in. Sweet glockenspiel melody, warm and calm, ends softly on a held piano chord", 32 s, offset 2.7 s.
It ignored "no drums" but ended nicely on the held chord. Results vary per run; make 2 and pick.
