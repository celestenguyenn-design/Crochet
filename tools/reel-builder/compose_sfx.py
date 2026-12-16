"""Make a themed sound-effect set for one reel, so every reel doesn't reuse Ivysaur's sounds.

Usage: python3 compose_sfx.py THEME [KEY_ROOT_MIDI]
Writes sounds/<theme>-pop.wav (cut/step sound) and sounds/<theme>-reveal.wav (reveal sound).
Set POP_SFX and REVEAL_SFX in the reel config to use them.

Themes:
  wood    - soft marimba "tok" + harp sweep up a major chord, with a warm low swell (Cubone)
  bubble  - round water-drop blip + glassy wind chimes (water / ocean plushies)
  pluck   - kalimba pluck + music-box twinkle melody (sweet / pastel plushies)
  squish  - soft rubbery clay "boop" + glockenspiel ta-da (clay figures, Package Panda)
The reveal follows the song's key: KEY_ROOT_MIDI 62 = D (default), 60 = C, 67 = G ...
(The original Ivysaur set is compose_sounds.py: leaf-pop.wav + sparkle-reveal.wav.)
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
SOUNDS = Path(__file__).resolve().parent / "sounds"
rng = np.random.default_rng(11)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def filt(x, cutoff, kind):
    b, a = butter(2, cutoff / (SR / 2), kind)
    return lfilter(b, a, x)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def add(track, sound, at):
    i = int(at * SR)
    n = min(len(sound), len(track) - i)
    track[i:i + n] += sound[:n]


def save(name, x, width=120):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.85
    stereo = np.stack([x, np.roll(x, width)], axis=1)
    wavfile.write(SOUNDS / name, SR, (stereo * 32767).astype(np.int16))
    print("wrote", SOUNDS / name)


MAJOR = [0, 4, 7, 12, 16, 19, 24, 28]  # major-chord sweep, two octaves


def marimba(m, dur=0.6, vel=1.0):
    t = tt(dur)
    f = hz(m)
    body = np.sin(2 * np.pi * f * t) * np.exp(-t * 9) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 30)
    knock = filt(rng.standard_normal(len(t)), 1800, "low") * np.exp(-t * 180) * 0.25
    return vel * (body + knock) * np.minimum(t / 0.001, 1)


def harp(m, dur=1.4, vel=1.0):
    t = tt(dur)
    f = hz(m)
    tone = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.5 + 1.5 * k)) for k, a in
               ((1, 1.0), (2, 0.45), (3, 0.2), (4, 0.08)))
    return vel * tone * np.minimum(t / 0.004, 1)


def kalimba(m, dur=0.9, vel=1.0):
    t = tt(dur)
    f = hz(m)
    tone = np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 25)
    return vel * tone * np.minimum(t / 0.002, 1)


def glass(m, dur=1.6, vel=1.0):
    t = tt(dur)
    f = hz(m)
    tone = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.32 * t) * np.exp(-t * 3)
    return vel * tone * np.exp(-t * 2.2) * np.minimum(t / 0.003, 1)


def theme_wood(root):
    pop = marimba(root + 12, 0.35) + 0.4 * marimba(root + 19, 0.35)
    rev = np.zeros(int(2.2 * SR))
    for i, iv in enumerate(MAJOR):
        add(rev, 0.32 * harp(root + 12 + iv, vel=0.7 + 0.05 * i), i * 0.055)
    t = tt(len(rev) / SR)
    swell = (np.sin(2 * np.pi * hz(root - 12) * t) + 0.5 * np.sin(2 * np.pi * hz(root - 5) * t))
    rev += 0.12 * swell * np.minimum(t / 0.15, 1) * np.exp(-t * 1.4)
    return pop, rev


def theme_bubble(root):
    t = tt(0.16)
    freq = 500 + 1400 * t / 0.16  # rising "bloop"
    pop = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.sin(np.pi * t / 0.16) ** 2
    rev = np.zeros(int(2.4 * SR))
    for i in range(10):
        m = root + 24 + MAJOR[rng.integers(0, 5)]
        add(rev, 0.25 * glass(m, vel=rng.uniform(0.5, 1)), i * 0.09 + rng.uniform(0, 0.04))
    return pop, rev


def theme_pluck(root):
    pop = kalimba(root + 19, 0.4)
    rev = np.zeros(int(2.2 * SR))
    for i, iv in enumerate([12, 16, 19, 24, 19, 24, 28]):
        add(rev, 0.35 * kalimba(root + 12 + iv, 1.2), i * 0.11)
    return pop, rev


def glock(m, dur=1.2, vel=1.0):
    t = tt(dur)
    f = hz(m)
    tone = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)
    return vel * tone * np.exp(-t * 3.2) * np.minimum(t / 0.001, 1)


def theme_squish(root):
    t = tt(0.2)
    freq = 520 * np.exp(-t * 9) + 180  # soft rubbery "boop" bending down
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(freq) / SR)
    pop = body * np.sin(np.pi * np.minimum(t / 0.2, 1)) ** 0.6 * np.exp(-t * 10)
    rev = np.zeros(int(2.2 * SR))
    for i, (iv, at) in enumerate(((0, 0), (4, 0.09), (7, 0.18), (12, 0.32))):  # ta-da!
        add(rev, 0.4 * glock(root + 24 + iv, vel=1 if i == 3 else 0.7), at)
    add(rev, 0.25 * glock(root + 31, 1.5), 0.32)
    t2 = tt(0.6)
    swish = filt(rng.standard_normal(len(t2)), 3000, "high") * np.sin(np.pi * t2 / 0.6) ** 2 * 0.08
    add(rev, swish, 0.0)
    return pop, rev


def celesta(m, dur=1.6, vel=1.0):
    t = tt(dur)
    f = hz(m)
    tone = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 8)
    return vel * tone * np.exp(-t * 2.6) * np.minimum(t / 0.002, 1)


def sleigh(dur=0.9):
    t = tt(dur)
    jingle = np.zeros(len(t))
    for k in range(9):  # little bell cluster
        at = rng.uniform(0, dur * 0.5)
        tb = tt(0.25)
        b = sum(np.sin(2 * np.pi * fq * tb) for fq in rng.uniform(5200, 7800, 3)) * np.exp(-tb * 22)
        add(jingle, b * rng.uniform(0.4, 1), at)
    return filt(jingle, 4000, "high") * 0.12


def theme_ghost(root):
    """Gengar: a soft ghostly "whoo" (wobbly sine sliding down) + a minor-key celesta twinkle and sleigh bells."""
    t = tt(0.32)
    freq = 640 * np.exp(-t * 4) + 240 + 18 * np.sin(2 * np.pi * 11 * t)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR)
    pop = 0.8 * body * np.sin(np.pi * np.minimum(t / 0.32, 1)) ** 0.8
    add(pop, 0.35 * celesta(root + 24, 0.3), 0.02)
    rev = np.zeros(int(2.4 * SR))
    for i, (iv, at) in enumerate(((0, 0), (3, 0.1), (7, 0.2), (10, 0.3), (12, 0.42))):  # minor-7 sparkle
        add(rev, 0.4 * celesta(root + 24 + iv, vel=1 if i == 4 else 0.7), at)
    add(rev, sleigh(1.2), 0.0)
    return pop, rev


if __name__ == "__main__":
    theme = sys.argv[1] if len(sys.argv) > 1 else "wood"
    root = int(sys.argv[2]) if len(sys.argv) > 2 else 62
    pop, rev = {"wood": theme_wood, "bubble": theme_bubble, "pluck": theme_pluck, "squish": theme_squish, "ghost": theme_ghost}[theme](root)
    fade = int(0.3 * SR)
    rev[-fade:] *= np.linspace(1, 0, fade)
    save(f"{theme}-pop.wav", pop)
    save(f"{theme}-reveal.wav", rev, width=300)
