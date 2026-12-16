# Santa Gengar (polymer clay) reel: python3 build_reel.py GENGAR_DIR OUT_DIR reels/gengar.py
# GENGAR_DIR holds her iPhone clips IMG_5495 ... IMG_5508 (.MOV, HDR). Resin step comes 2026-12-17.
FLAVOR = "airy"             # slide-up text, crossfades, clean grade (purple stays purple)
STYLE = {"font": "Mali-SemiBold", "fill": (255, 255, 255), "stroke": (74, 40, 110), "stroke_w": 4,
         "size": 62, "progress": None}
BEAT = 60 / 84
MUSIC_FILE = str(HERE / "sounds" / "gengar-ai-song.mp3")  # spooky-cozy celesta + sleigh bells, 84 BPM
MUSIC_OFFSET = "auto"
MUSIC_OFFSET_NEAR = 3.2
POP_SFX = "ghost-pop.wav"        # soft "whoo" + celesta
REVEAL_SFX = "ghost-reveal.wav"  # minor celesta sparkle + sleigh bells

# Painting took most of the filming; only the last painting pass (IMG_5508, grin nearly done) is used.
N = None  # her lamp light is warm; keep it (no gray-world shift)
FOCUS = (0.47, 0.42)
SHOTS = [
    # hook: the finished face first (same moment as the reveal, so the loop is seamless)
    Clip("IMG_5508", 4, 44.6, 46.8, N, zoom=(2.3, 2.15), focus=FOCUS),
    Clip("IMG_5495", 6, 18.0, 28.0, N, zoom=(1.7, 1.75), focus=(0.48, 0.5)),    # shaping body + spikes
    Clip("IMG_5501", 6, 21.0, 33.0, N, zoom=(1.6, 1.7), focus=(0.45, 0.5)),     # santa hat goes on
    Clip("IMG_5508", 6, 4.0, 13.0, N, zoom=(1.6, 1.7), focus=(0.45, 0.48)),     # painting the grin
    # RESIN (tomorrow): Clip("IMG_xxxx", 6, a, b, N, ...) goes here
    Clip("IMG_5508", 0, 41.5, 48.0, N, zoom=(1.9, 2.1), focus=(0.47, 0.48)),           # reveal
]
b = BEAT
TOTAL = 22 * b + 7 * b   # ~20.7 s

CAPTIONS = [
    (0.05, 4 * b, "santa gengar,\nstart to finish", "top"),
    (4 * b, 10 * b, "shaping the spikes", "top"),
    (10 * b, 16 * b, "a tiny santa hat", "top"),
    (16 * b, 22 * b, "painting the grin", "top"),
    (22 * b + 0.45, TOTAL, "hi, gengar!", "bottom"),
    (22 * b + 2.1, TOTAL, "made by hookedbyceleste", "bottom2"),
]
POPS = [4 * b, 10 * b, 16 * b]
SPARKLES = [(0.32, 0.36), (0.68, 0.33), (0.74, 0.50), (0.28, 0.52), (0.58, 0.26), (0.42, 0.24)]
