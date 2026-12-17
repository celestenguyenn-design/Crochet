"""One-off process sounds for reels (EXTRA_SFX in a reel config).

Usage: python3 compose_fx.py
Writes sounds/fx-resin-shimmer.wav (glossy pour + glint), fx-uv-lamp.wav (lamp hum + ding),
fx-drill.wav (tiny soft pen-drill whirr), fx-question.wav (curious "hmm?" two-note celesta).
"""
import numpy as np
from compose_sfx import SR, add, celesta, filt, rng, save, tt

# resin: a slow airy swell (filtered noise) like something glossy sliding on, then a bright glint
t = tt(2.2)
noise = filt(filt(rng.standard_normal(len(t)), 900, "high"), 5000, "low")
swell = noise * np.sin(np.pi * np.minimum(t / 2.0, 1)) ** 1.5 * 0.25
add(swell, 0.6 * celesta(98, 1.0), 1.55)
add(swell, 0.4 * celesta(105, 0.8), 1.62)
save("fx-resin-shimmer.wav", swell, width=260)

# uv lamp: a soft electric hum that fades in, then a little "ding" when it's done
t = tt(2.0)
hum = sum(np.sin(2 * np.pi * f * t) / (i + 1) for i, f in enumerate((120, 240, 360)))
hum = 0.22 * hum * np.minimum(t / 0.25, 1) * np.minimum((2.0 - t) / 0.3, 1)
add(hum, 0.7 * celesta(86, 1.0), 1.0)
save("fx-uv-lamp.wav", hum)

# drill: short buzzy whirr that spins up and down (kept soft)
t = tt(0.9)
f = 180 + 140 * np.sin(np.pi * t / 0.9)
saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
drill = filt(saw, 1800, "low") * np.sin(np.pi * t / 0.9) ** 0.6 * 0.35
save("fx-drill.wav", drill)

# "hmm?": two rising celesta notes, a question mark in sound
q = np.zeros(int(1.6 * SR))
add(q, 0.6 * celesta(74, 1.2), 0.0)
add(q, 0.7 * celesta(79, 1.4), 0.22)
save("fx-question.wav", q, width=200)

# --- cut sounds with variety (v2 feedback: the same beep on every cut was too loud and samey) ---
# light switch: a clear plastic rocker "click" (v3's was too short and quiet to hear):
# a sharp tick, the rocker's knock 25 ms later, each with a short woody body resonance
t = tt(0.35)
sw = np.zeros(len(t))
for at, amp in ((0.0, 0.8), (0.025, 1.0)):
    tc = tt(0.12)
    tick = filt(filt(rng.standard_normal(len(tc)), 1500, "high"), 9000, "low") * np.exp(-tc * 180)
    body = (np.sin(2 * np.pi * 1150 * tc) + 0.6 * np.sin(2 * np.pi * 2600 * tc)) * np.exp(-tc * 70)
    knock = np.sin(2 * np.pi * 220 * tc) * np.exp(-tc * 55)
    add(sw, amp * (0.9 * tick + 0.5 * body + 0.6 * knock), at)
save("fx-switch.wav", sw)

# paper swish: a short filtered-noise whoosh that sweeps up
t = tt(0.4)
n = rng.standard_normal(len(t))
sweep = filt(n, 1200, "high") * np.sin(np.pi * t / 0.4) ** 2
save("fx-swish.wav", filt(sweep, 6000, "low") * 0.5)

# soft clay boop: round low sine with a quick pitch drop (no bright attack)
t = tt(0.22)
f = 300 * np.exp(-t * 9) + 140
save("fx-boop.wav", np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.minimum(t / 0.22, 1)) ** 0.7)

# wood tok: a dry little block tap
t = tt(0.18)
tok = (np.sin(2 * np.pi * 820 * t) + 0.4 * np.sin(2 * np.pi * 2300 * t)) * np.exp(-t * 45)
save("fx-tok.wav", tok)
