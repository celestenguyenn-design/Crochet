# Package Panda (clay keychain) reel: python3 build_reel.py PANDA_DIR OUT_DIR reels/package-panda.py
# PANDA_DIR holds 1080x1920 30 fps copies of her iPhone clips (IMG_5192.mp4 ...).
FLAVOR = "sticker"          # white pill labels, words pop in, zoom punches, confetti
BEAT = 60 / 96              # bouncier than the 80 BPM cozy reels
MUSIC_FILE = str(HERE / "sounds" / "panda-ai-song.mp3")  # ukulele + marimba + claps, 96 BPM
MUSIC_OFFSET = "auto"
MUSIC_OFFSET_NEAR = 7.3     # skip the stop-start intro (and the dropout at 5 s)
POP_SFX = "squish-pop.wav"  # clay "boop"
REVEAL_SFX = "squish-reveal.wav"  # glockenspiel ta-da

N = None  # keep her pink-desk colors (no gray-world white balance)
SHOTS = [
    # hook: flash of the finished panda first, then rewind to the start
    Clip("IMG_5211", 2, 36.0, 37.3, N, zoom=(1.8, 1.9), focus=(0.5, 0.47)),
    Clip("IMG_5192", 4, 1.0, 9.0, N, zoom=(1.3, 1.35), focus=(0.42, 0.55)),
    Clip("IMG_5194", 4, 30.0, 110.0, N, zoom=(1.3, 1.3), focus=(0.45, 0.55)),
    Clip("IMG_5195", 4, 40.0, 70.0, N, zoom=(1.15, 1.15), focus=(0.5, 0.5)),
    Clip("IMG_5196", 4, 95.0, 135.0, N, zoom=(1.1, 1.1), focus=(0.5, 0.45)),
    Clip("IMG_5198", 4, 5.0, 80.0, N),
    Clip("IMG_5202", 4, 100.0, 200.0, N, zoom=(1.35, 1.35), focus=(0.55, 0.62)),
    Clip("IMG_5204", 3, 75.0, 105.0, N, zoom=(1.1, 1.1), focus=(0.5, 0.45)),
    Clip("IMG_5208", 3, 0.0, 25.0, N, zoom=(1.5, 1.5), focus=(0.38, 0.55)),
    Clip("IMG_5210", 4, 15.0, 140.0, N, zoom=(1.5, 1.5), focus=(0.32, 0.6)),
    Clip("IMG_5210", 2, 395.0, 440.0, N, zoom=(1.2, 1.2), focus=(0.4, 0.5)),
    Clip("IMG_5211", 0, 33.0, 39.5, N, zoom=(1.6, 1.9), focus=(0.5, 0.5)),  # reveal
]
TOTAL = 38 * BEAT + 10 * BEAT  # 30 s

b = BEAT
CAPTIONS = [
    (0.05, 2 * b, "this tiny panda?", "top"),
    (2 * b, 6 * b, "started as a\nlump of clay", "top"),
    (6 * b, 10 * b, "shaping the body", "top"),
    (10 * b, 14 * b, "the teeniest ears", "top"),
    (14 * b, 18 * b, "...it has a face now", "top"),
    (18 * b, 22 * b, "painting the\nblack patches", "top"),
    (22 * b, 26 * b, "now: its little\npackage", "top"),
    (26 * b, 29 * b, "box assembly", "top"),
    (29 * b, 32 * b, "tiny details", "top"),
    (32 * b, 36 * b, "a shiny glaze coat", "top"),
    (36 * b, 38 * b, "UV lamp, go!", "top"),
    (38 * b + 0.45, TOTAL, "meet Package Panda!", "bottom"),
    (38 * b + 2.1, TOTAL, "made by hookedbyceleste", "bottom2"),
]
POPS = [2 * b, 6 * b, 10 * b, 14 * b, 22 * b, 26 * b, 29 * b]
SPARKLES = [(0.30, 0.36), (0.70, 0.33), (0.76, 0.50), (0.27, 0.55), (0.60, 0.25),
            (0.40, 0.24), (0.80, 0.42), (0.22, 0.44)]
