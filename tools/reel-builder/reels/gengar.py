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
# v2 (2026-12-16): resin brushed over the face (IMG_5521), UV lamp (5522), keychain hole (5519),
# finished + glossy (5525) and the Ghastly magnet (5524). Clip audio is never used: music + SFX only.
N = None  # her lamp light is warm; keep it (no gray-world shift)
SHOTS = [
    Clip("IMG_5524", 4, 0.0, 2.6, N, zoom=(2.1, 2.0), focus=(0.5, 0.55)),         # hook: finished, glossy
    Clip("IMG_5495", 4, 18.0, 26.0, N, zoom=(1.7, 1.75), focus=(0.48, 0.5)),      # shaping body + spikes
    Clip("IMG_5501", 4, 22.0, 31.0, N, zoom=(1.6, 1.7), focus=(0.45, 0.5)),       # santa hat goes on
    Clip("IMG_5508", 4, 5.0, 12.0, N, zoom=(1.6, 1.7), focus=(0.45, 0.48)),       # painting the grin
    Clip("IMG_5521", 6, 7.0, 13.2, N, zoom=(1.7, 1.8), focus=(0.44, 0.52)),     # resin over the face
    Clip("IMG_5522", 3, 0.3, 4.3, N, zoom=(1.25, 1.3), focus=(0.45, 0.5)),        # UV lamp
    Clip("IMG_5519", 3, 19.5, 24.5, N, zoom=(2.3, 2.4), focus=(0.47, 0.58)),      # drilling the keychain hole
    Clip("IMG_5525", 6, 8.6, 13.6, N, zoom=(1.7, 1.75), focus=(0.47, 0.46)),         # finished: "his face looks off?"
    Clip("IMG_5524", 0, 13.8, 16.9, N, zoom=(1.45, 1.5), focus=(0.57, 0.5)),      # + ghastly magnet (reveal)
]
b = BEAT
TOTAL = 40 * b   # ~28.6 s

CAPTIONS = [
    (0.05, 4 * b, "santa gengar,\nstart to finish", "top"),
    (4 * b, 8 * b, "shaping the spikes", "top"),
    (8 * b, 12 * b, "a tiny santa hat", "top"),
    (12 * b, 16 * b, "painting the grin", "top"),
    (16 * b, 22 * b, "resin for the glossy shine", "top"),
    (22 * b, 25 * b, "cured under the uv lamp", "top"),
    (25 * b, 28 * b, "a hole for the keychain", "top"),
    (28 * b, 34 * b, "something about his face\nlooks off to me...", "top"),
    (28 * b + 1.4, 34 * b, "what do you think it is?", "bottom"),
    (34 * b + 0.3, TOTAL, "+ a ghastly magnet!", "top"),
    (34 * b + 1.6, TOTAL, "made by hookedbyceleste", "bottom2"),
]
POPS = [4 * b, 8 * b, 12 * b, 16 * b, 22 * b, 25 * b, 28 * b]
EXTRA_SFX = [
    (16 * b + 0.6, "fx-resin-shimmer.wav", 0.5),
    (22 * b + 0.15, "fx-uv-lamp.wav", 0.4),
    (25 * b + 0.25, "fx-drill.wav", 0.3),
    (28 * b + 1.4, "fx-question.wav", 0.45),
]
SPARKLES = [(0.32, 0.36), (0.68, 0.33), (0.74, 0.50), (0.28, 0.52), (0.58, 0.26), (0.42, 0.24)]
