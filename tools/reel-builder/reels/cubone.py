# Cubone build-along reel: python3 build_reel.py CUBONE_DIR OUT_DIR reels/cubone.py
# CUBONE_DIR holds the iPhone clips (IMG_0392.MOV ...) and the hero photo IMG_0410.png.
# Music: an ACE-Step song (ai_song.sh), beat-synced automatically.
MUSIC_FILE = str(HERE / "sounds" / "cubone-ai-song.mp3")
MUSIC_OFFSET = "auto"

# White-balance gains measured per clip (warm desk lamp vs. cool window light).
SHOTS = [
    ("IMG_0410", 3, 0.49, 0.45, 1.10, 1.18),
    Clip("IMG_0392", 4, 0.3, 4.6, (0.922, 1.08, 1.007)),   # first stitches in white yarn
    Clip("IMG_0396", 6, 0.0, 15.5, (1.029, 1.022, 0.942)),  # sewing the skull onto the body
    Clip("IMG_0397", 3, 0.0, 6.9, (1.005, 1.05, 0.94)),
    Clip("IMG_0399", 2, 1.0, 9.0, (1.033, 1.033, 0.929)),
    Clip("IMG_0400", 4, 0.5, 12.5, (1.045, 1.013, 0.936)),  # arms + bone
    Clip("IMG_0402", 4, 0.0, 6.5, (0.987, 1.0, 1.005)),     # finishing touches by the eye
    Clip("IMG_0404", 2, 2.0, 8.0, (0.991, 1.0, 1.0)),      # turning it around
    ("IMG_0410", 0, 0.49, 0.45, 1.10, 1.26),
]
TOTAL = 25.0

CAPTIONS = [
    (0.15, 2.25, "crocheting a Cubone\nfrom scratch", "bottom"),
    (2.25, 5.25, "it starts with\nwhite yarn", "top"),
    (5.25, 9.75, "sewing on\nthe skull", "top"),
    (9.75, 13.50, "...so much sewing", "top"),
    (13.50, 16.50, "and its little bone!", "top"),
    (16.50, 19.50, "finishing touches", "top"),
    (19.50, 21.00, "almost done...", "top"),
    (21.45, TOTAL, "hi, Cubone!", "bottom"),
    (23.10, TOTAL, "made by hookedbyceleste", "bottom2"),
]

POPS = [2.25, 5.25, 13.50, 16.50]
SPARKLES = [(0.30, 0.36), (0.70, 0.33), (0.76, 0.50), (0.27, 0.55), (0.60, 0.25),
            (0.40, 0.24), (0.80, 0.42), (0.22, 0.44)]
MUSIC_OFFSET_NEAR = 2.0  # song 1: its last big downbeat (~22.9 s) lands on the reveal
POP_SFX = "wood-pop.wav"        # woody "tok", like a bone knock
REVEAL_SFX = "wood-reveal.wav"  # harp sweep in D (the songs' key)
