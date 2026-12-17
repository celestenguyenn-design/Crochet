# Santa Gengar (polymer clay) reel: python3 build_reel.py GENGAR_DIR OUT_DIR reels/gengar.py
# GENGAR_DIR holds her iPhone clips IMG_5495 ... IMG_5508 (.MOV, HDR). Resin step comes 2026-12-17.
FLAVOR = "airy"             # slide-up text, crossfades, clean grade (purple stays purple)
STYLE = {"font": "Baloo2-Bold", "fill": (255, 255, 255), "stroke": (74, 40, 110), "stroke_w": 4,
         "size": 64, "progress": None}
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
# v3 (2026-12-17): longer shots near real speed (v2 switched too fast), painting pass dropped,
# quieter and varied cut sounds instead of one beep, light-switch click for the UV lamp, Baloo 2 captions.
SHOTS = [
    Clip("IMG_5524", 4, 0.172, 2.86, (0.94, 0.94, 0.94), zoom=(1.3, 1.25), focus=(0.5, 0.55)),  # hook: her pick 0.172-2.86 s, a touch darker (light looked too bright); zoomed out so no resin bubbles
    Clip("IMG_5495", 5, 19.0, 23.6, N, zoom=(1.7, 1.75), focus=(0.48, 0.5)),      # shaping body + spikes
    Clip("IMG_5502", 5, 17.5, 22.0, N, zoom=(1.55, 1.6), focus=(0.38, 0.5)),     # painting his face (hat already on; 5501 placed the hat somewhere it did not stay)
    Clip("IMG_5521", 7, 7.0, 13.2, N, zoom=(1.7, 1.8), focus=(0.44, 0.52)),       # resin over the face
    Clip("IMG_5522", 5, 0.3, 4.3, N, zoom=(1.25, 1.3), focus=(0.45, 0.5)),        # UV lamp
    Clip("IMG_5519", 5, 19.6, 23.8, N, zoom=(2.3, 2.4), focus=(0.47, 0.58)),      # drilling the keychain hole
    Clip("IMG_5525", 6, 8.6, 13.6, N, zoom=(1.7, 1.75), focus=(0.47, 0.46)),      # finished: "his face looks off?"
    Clip("IMG_5524", 0, 13.6, 16.9, N, zoom=(1.45, 1.5), focus=(0.57, 0.5)),      # + ghastly magnet (reveal)
]
b = BEAT
TOTAL = 42 * b   # ~30 s

CAPTIONS = [
    (0.05, 4 * b, "santa gengar,\nstart to finish", "top"),
    (4 * b, 9 * b, "shaping the spikes", "top"),
    (9 * b, 14 * b, "painting his face", "top"),
    (14 * b, 21 * b, "resin for the glossy shine", "top"),
    (21 * b, 26 * b, "cured under the uv lamp", "top"),
    (26 * b, 31 * b, "a hole for the keychain", "top"),
    (31 * b, 37 * b, "something about his face\nlooks off to me...", "top"),
    (31 * b + 1.4, 37 * b, "what do you think it is?", "bottom"),
    (37 * b + 0.3, TOTAL, "+ a ghastly magnet!", "top"),
    (37 * b + 1.6, TOTAL, "made by hookedbyceleste", "bottom2"),
]
POPS = []          # every cut sound is in EXTRA_SFX, so they can differ
REVEAL_VOL = 0.5   # the Ghastly sparkle, softer than v2
EXTRA_SFX = [      # (time, sound, volume). real-* sounds are cut from her own clips (cut_foley.py)
    (4 * b, "ghost-pop.wav", 0.28),           # whoo
    (9 * b, "ghost-pop.wav", 0.28),           # painting his face: the beep (click didn't match, her call)
    (14 * b, "ghost-pop.wav", 0.28),          # resin: the beep (swish + shimmer didn't match, her call)
    (21 * b + 1.0, "real-click-a.wav", 1.0),  # UV lamp switch: her real single mouse click, 1 s into the lamp shot (her pick)
    (26 * b, "real-drill-pen.wav", 1.6),      # the real drill pen from IMG_5519, matched to the shot's speed
    (31 * b, "real-click-b.wav", 0.7),
    (31 * b + 1.4, "fx-question.wav", 0.3),   # "hmm?"
    (37 * b + 1.6, "real-click-c.wav", 0.6),  # under "made by hookedbyceleste"
]
SPARKLES = [(0.32, 0.36), (0.68, 0.33), (0.74, 0.50), (0.28, 0.52), (0.58, 0.26), (0.42, 0.24)]
