# Reel builder

Turns a set of build-along photos into a 9:16 cozy reel (stop-motion cuts on an 80 BPM beat,
cream/brown rounded captions, leaf pops, sparkle reveal, "made by hookedbyceleste" end card).
First used for the Ivysaur reel (2026-12-08).

Needs: ffmpeg, Python 3 with numpy, scipy, pillow.

1. `python3 compose_sounds.py` creates sounds/cozy-lofi-original.wav, leaf-pop.wav and
   sparkle-reveal.wav (original audio, made from code, safe from copyright claims).
2. Name photos to match SHOTS in build_reel.py, and edit SHOTS and CAPTIONS for the new plush.
3. `python3 build_reel.py PHOTO_DIR OUT_DIR` writes reel-with-music.mp4 and reel-sfx-only.mp4
   (the second is for adding a sound from Instagram's library).

Font: Nunito ExtraBold (SIL Open Font License, see fonts/OFL-LICENSE.txt).
