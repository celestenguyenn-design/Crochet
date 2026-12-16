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
