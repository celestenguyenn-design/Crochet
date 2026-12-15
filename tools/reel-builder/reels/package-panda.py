# Package Panda (clay keychain) reel: python3 build_reel.py PANDA_DIR OUT_DIR reels/package-panda.py
# PANDA_DIR holds 1080x1920 30 fps copies of her iPhone clips (IMG_5192.mp4 ...).
FLAVOR = "sticker"          # white pill labels, words pop in, confetti
STYLE = {"transition": "crossfade"}  # calm crossfades instead of zoom punches (v2: slower)
BEAT = 60 / 88              # relaxed groove
MUSIC_FILE = str(HERE / "sounds" / "panda-ai-song-2.mp3")  # ukulele + marimba + snaps, 88 BPM
MUSIC_OFFSET = "auto"
MUSIC_OFFSET_NEAR = 12.68  # song's brief breath (31.75 s) lands on the glaze cut
POP_SFX = "squish-pop.wav"  # clay "boop"
REVEAL_SFX = "squish-reveal.wav"  # glockenspiel ta-da

# v2 (she found v1 too fast): 5 steps of ~4 s each, played at 1.6-2.4x so you can see the work.
N = None  # keep her pink-desk colors (no gray-world white balance)
SHOTS = [
    # hook: the finished panda first, then back to the start
    Clip("IMG_5211", 4, 33.0, 35.7, N, zoom=(1.8, 1.9), focus=(0.5, 0.5)),
    Clip("IMG_5192", 6, 5.0, 11.5, N, zoom=(1.5, 1.6), focus=(0.42, 0.58)),   # shaping with the pink tool
    Clip("IMG_5198", 6, 8.0, 16.0, N, zoom=(1.15, 1.2), focus=(0.45, 0.5)),    # painting the face
    Clip("IMG_5204", 6, 72.0, 82.0, N, zoom=(1.2, 1.25), focus=(0.45, 0.4)),   # building the box
    Clip("IMG_5208", 6, 46.0, 56.0, N, zoom=(1.5, 1.6), focus=(0.48, 0.5)),    # marker details
    Clip("IMG_5210", 6, 22.0, 32.0, N, zoom=(1.8, 1.9), focus=(0.3, 0.62)),    # glaze
    Clip("IMG_5211", 0, 36.5, 43.3, N, zoom=(1.6, 1.9), focus=(0.5, 0.5)),     # reveal
]
TOTAL = 34 * BEAT + 10 * BEAT  # 30 s

b = BEAT
CAPTIONS = [
    (0.05, 4 * b, "this tiny panda?", "top"),
    (4 * b, 10 * b, "started as a\nlump of clay", "top"),
    (10 * b, 16 * b, "painting its face", "top"),
    (16 * b, 22 * b, "building its\nlittle package", "top"),
    (22 * b, 28 * b, "all the tiny details", "top"),
    (28 * b, 34 * b, "a shiny glaze coat", "top"),
    (34 * b + 0.45, TOTAL, "meet Package Panda!", "bottom"),
    (34 * b + 2.1, TOTAL, "made by hookedbyceleste", "bottom2"),
]
POPS = [4 * b, 10 * b, 16 * b, 22 * b, 28 * b]
SPARKLES = [(0.30, 0.36), (0.70, 0.33), (0.76, 0.50), (0.27, 0.55), (0.60, 0.25),
            (0.40, 0.24), (0.80, 0.42), (0.22, 0.44)]
