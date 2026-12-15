"""Original songs made on your PC in a second or two: every reel gets its own.

Each song is built from a seed: key, tempo, chord progression, melody, instruments and groove all
come from it, so no two reels share a soundtrack. The song is written to the reel: a soft intro
while you show the hook, the full groove during the steps, and a lift (crash + fuller sound) right on
the reveal, then a gentle ending. 100% original and free to post anywhere (no copyright claims).

  make(out_wav, genre, seconds, reveal_at, seed) -> dict(file, genre, bpm, key, ...)
"""
import math
import random
import wave

import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
GENRES = {
    # name: (label, bpm range, instruments)
    "lofi": ("Cozy lo-fi", (72, 88)),
    "bouncy": ("Cute & bouncy", (100, 118)),
    "musicbox": ("Dreamy music box", (66, 80)),
    "pop": ("Upbeat pop", (108, 124)),
    "acoustic": ("Warm acoustic", (84, 100)),
    "bossa": ("Café bossa", (90, 104)),
}
NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
# progressions as scale degrees (0-based) in a major key; 7ths added by the voicing
PROGRESSIONS = [[0, 5, 3, 4], [0, 4, 5, 3], [3, 4, 2, 5], [0, 3, 4, 3], [5, 3, 0, 4], [0, 2, 3, 4],
                [3, 0, 4, 5], [0, 5, 1, 4], [1, 4, 0, 5], [0, 3, 5, 4]]
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _lp(x, cut, order=2):
    b, a = butter(order, min(0.99, cut / (SR / 2)), "low")
    return lfilter(b, a, x)


def _hp(x, cut, order=2):
    b, a = butter(order, min(0.99, cut / (SR / 2)), "high")
    return lfilter(b, a, x)


def _env(n, a=0.005, d=0.3, s=0.0, r=0.05, hold=None):
    """ADSR envelope, n samples long."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-3)))
    if hold is not None:
        rel = t > hold
        e[rel] *= np.exp(-(t[rel] - hold) / max(r, 1e-3))
    return e


# ---------------------------------------------------------------- instruments (mono numpy arrays)


def epiano(f, dur, vel=0.6):
    n = int((dur + 0.8) * SR)
    t = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * f * t) + 0.35 * np.exp(-t * 3) * np.sin(2 * np.pi * 2 * f * t)
            + 0.12 * np.exp(-t * 8) * np.sin(2 * np.pi * 3.01 * f * t))
    trem = 1 + 0.06 * np.sin(2 * np.pi * 4.5 * t)
    return vel * tone * trem * _env(n, 0.004, 1.2, 0.0, 0.25, hold=dur)


def bell(f, dur, vel=0.5):
    n = int((dur + 1.5) * SR)
    t = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) + 0.45 * np.sin(2 * np.pi * f * 2.756 * t) * np.exp(-t * 5)
            + 0.2 * np.sin(2 * np.pi * f * 5.404 * t) * np.exp(-t * 9))
    return vel * tone * np.minimum(1, t / 0.002)


def pluck(f, dur, vel=0.5, bright=0.5, rng=None):
    """Karplus-Strong string (ukulele / guitar), vectorised one period at a time."""
    rng = rng or np.random
    n = int((dur + 0.6) * SR)
    p = max(2, int(SR / f))
    y = np.zeros(n + p + 1)
    y[: p + 1] = _lp(rng.uniform(-1, 1, p + 1), 2000 + 6000 * bright, 1)
    damp = 0.996 if f < 300 else 0.993
    k = p + 1
    while k < len(y):
        m = min(p, len(y) - k)
        y[k:k + m] = damp * 0.5 * (y[k - p:k - p + m] + y[k - p - 1:k - p - 1 + m])
        k += m
    y = y[p + 1:]
    t = np.arange(n) / SR
    rel = t > dur
    y[rel] *= np.exp(-(t[rel] - dur) / 0.08)
    return vel * y / (np.abs(y).max() + 1e-9)


def pad(freqs, dur, vel=0.25, rng=None):
    rng = rng or np.random
    n = int((dur + 0.6) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ph = rng.uniform(0, 2 * np.pi)
            ff = f * 2 ** (det / 12)
            out += 2 * ((ff * t + ph / (2 * np.pi)) % 1) - 1   # saw
    out = _lp(out / (3 * len(freqs)), 1400)
    return vel * out * _env(n, 0.35, 10, 1.0, 0.4, hold=dur)


def synth_pluck(f, dur, vel=0.4):
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    sq = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t) * 0.5
    return vel * _lp(sq, 2600) * _env(n, 0.003, 0.18, 0.0)


def bass(f, dur, vel=0.6):
    n = int((dur + 0.1) * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return vel * np.tanh(1.4 * x) * _env(n, 0.006, 0.9, 0.55, 0.06, hold=dur)


def kick(vel=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 45 + 85 * np.exp(-t * 28)
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)


def snare(vel=0.6, rng=None):
    rng = rng or np.random
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    noise = _hp(_lp(rng.uniform(-1, 1, n), 7000), 900) * np.exp(-t * 16)
    return vel * (0.8 * noise + 0.4 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 25))


def clap(vel=0.5, rng=None):
    rng = rng or np.random
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    noise = _hp(_lp(rng.uniform(-1, 1, n), 5000), 1000)
    e = sum(np.exp(-np.maximum(0, t - d) * 60) * (t >= d) for d in (0, 0.011, 0.022)) + 0.6 * np.exp(-t * 14)
    return vel * noise * e / 2


def hat(vel=0.25, open_=False, rng=None):
    rng = rng or np.random
    n = int((0.25 if open_ else 0.06) * SR)
    t = np.arange(n) / SR
    return vel * _hp(rng.uniform(-1, 1, n), 7000) * np.exp(-t * (12 if open_ else 70))


def shaker(vel=0.18, rng=None):
    rng = rng or np.random
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    return vel * _hp(rng.uniform(-1, 1, n), 4500) * np.sin(np.pi * t / t[-1]) ** 2


def crash(vel=0.35, rng=None):
    rng = rng or np.random
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    return vel * _hp(rng.uniform(-1, 1, n), 3500) * np.exp(-t * 1.8)


def rim(vel=0.35):
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return vel * np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 90)


# ---------------------------------------------------------------- composition


class Track:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.bus = {k: np.zeros(self.n) for k in ("keys", "lead", "bass", "drums", "pad")}

    def add(self, bus, t, x, gain=1.0):
        a = int(t * SR)
        if a >= self.n or a < 0:
            return
        b = min(self.n, a + len(x))
        self.bus[bus][a:b] += gain * x[: b - a]


def chord_notes(root, degree, seventh=True):
    """MIDI notes of the diatonic chord on `degree` (triad or 7th), around middle C."""
    idx = [degree, degree + 2, degree + 4] + ([degree + 6] if seventh else [])
    out = []
    for i in idx:
        o, d = divmod(i, 7)
        out.append(root + 48 + 12 * o + MAJOR[d])
    while min(out) > root + 55:
        out = [m - 12 for m in out]
    return out


def scale_note(root, step):
    o, d = divmod(step, 7)
    return root + 72 + 12 * o + MAJOR[d]


def make_motif(rng, beats_per_bar=4):
    """A short rhythm (onsets in beats) + scale steps, repeated with variation for a catchy melody."""
    grids = [[0, 1, 1.5, 2, 3], [0, 0.5, 1, 2.5, 3], [0, 1.5, 2, 3.5], [0, 0.75, 1.5, 2, 3], [0.5, 1, 2, 2.5, 3.5],
             [0, 1, 2, 2.5, 3, 3.5]]
    rhythm = rng.choice(grids)
    steps = [0]
    for _ in rhythm[1:]:
        steps.append(steps[-1] + rng.choice([-2, -1, -1, 1, 1, 2, 3, -3, 0]))
    return rhythm, steps


def make(out_wav, genre="lofi", seconds=20.0, reveal_at=None, seed=None, bpm=None, key=None):
    rng = random.Random(seed)
    nrng = np.random.default_rng(rng.randrange(1 << 30))
    genre = genre if genre in GENRES else rng.choice(list(GENRES))
    lo, hi = GENRES[genre][1]
    bpm = float(bpm or rng.randint(lo, hi))
    root = int(key if key is not None else rng.randrange(12))
    root = root - 12 if root > 6 else root          # keep the range comfortable
    prog = rng.choice(PROGRESSIONS)
    swing = 0.12 if genre in ("lofi", "bossa") else 0.0
    b = 60.0 / bpm
    bar = 4 * b
    total = seconds + 1.2
    tr = Track(total)
    reveal_at = reveal_at if reveal_at is not None else seconds * 0.75
    reveal_bar = max(1, round(reveal_at / bar))
    intro_bars = 1 if reveal_at < 6 else 2
    nbars = int(math.ceil(seconds / bar)) + 1
    rhythm, steps = make_motif(rng)
    rhythm2, steps2 = make_motif(rng)
    lead_kind = {"lofi": "epiano", "bouncy": "bell", "musicbox": "bell", "pop": "synth", "acoustic": "pluck",
                 "bossa": "pluck"}[genre]
    lead_kind = rng.choice([lead_kind, lead_kind, "bell" if lead_kind != "bell" else "pluck"])
    sw = lambda beat_pos: beat_pos + (swing if (beat_pos * 2) % 2 == 1 else 0)  # noqa: E731

    for bi in range(nbars):
        t0 = bi * bar
        deg = prog[bi % len(prog)]
        ch = chord_notes(root, deg, seventh=genre in ("lofi", "bossa", "musicbox") or rng.random() < 0.4)
        lift = bi >= reveal_bar
        intro = bi < intro_bars
        ending = t0 > seconds - 0.2
        if ending:      # final chord rings out
            for m in ch:
                tr.add("keys", t0, epiano(hz(m), bar, 0.28) if genre != "musicbox" else bell(hz(m + 12), bar, 0.25))
            tr.add("bass", t0, bass(hz(root + 36 + MAJOR[prog[0]]), bar * 0.8, 0.5))
            break
        # --- harmony
        if genre in ("lofi", "bossa"):
            hits = [0, 1.5, 2.5] if genre == "bossa" else [0, 2.5]
            for h in hits:
                for k, m in enumerate(ch):
                    tr.add("keys", t0 + sw(h) * b + k * 0.012, epiano(hz(m), b * 1.4, 0.22))
        elif genre in ("bouncy", "acoustic"):
            pattern = [0, 1, 1.5, 2.5, 3] if genre == "bouncy" else [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]
            for j, h in enumerate(pattern):
                notes = ch if genre == "bouncy" else [ch[j % len(ch)] + (12 if j % 4 == 3 else 0)]
                for k, m in enumerate(notes):
                    tr.add("keys", t0 + h * b + k * 0.008, pluck(hz(m + 12), b * 0.6, 0.16 if genre == "bouncy" else 0.22,
                                                                  bright=0.6, rng=nrng))
        elif genre == "musicbox":
            for j in range(8):
                m = ch[(j * 2 + bi) % len(ch)] + 24
                tr.add("keys", t0 + j * b / 2, bell(hz(m), b, 0.12))
            tr.add("pad", t0, pad([hz(m) for m in ch], bar, 0.22, rng=nrng))
        elif genre == "pop":
            for j in range(8):
                m = ch[j % len(ch)] + 12
                tr.add("keys", t0 + j * b / 2, synth_pluck(hz(m), b * 0.4, 0.16))
            if lift:
                tr.add("pad", t0, pad([hz(m) for m in ch], bar, 0.18, rng=nrng))
        if lift and genre not in ("musicbox", "pop"):
            tr.add("pad", t0, pad([hz(m + 12) for m in ch], bar, 0.12, rng=nrng))
        # --- bass
        if not intro or genre == "musicbox":
            r = root + 36 + MAJOR[deg % 7]
            if genre == "musicbox":
                tr.add("bass", t0, bass(hz(r), bar * 0.9, 0.3))
            elif genre == "bossa":
                for h, m in ((0, r), (1.5, r + 7), (2, r + 7), (3.5, r)):
                    tr.add("bass", t0 + h * b, bass(hz(m), b * 0.45, 0.45))
            elif genre == "pop":
                for j in range(8):
                    tr.add("bass", t0 + j * b / 2, bass(hz(r), b * 0.4, 0.42))
            else:
                for h in ([0, 2.5] if genre == "lofi" else [0, 1.5, 2, 3]):
                    tr.add("bass", t0 + sw(h) * b, bass(hz(r), b * 0.9, 0.5))
        # --- melody (motif A A B A, an octave up on the lift)
        if not intro or genre == "musicbox":
            use_r, use_s = (rhythm2, steps2) if bi % 4 == 2 else (rhythm, steps)
            shift = MAJOR.index(MAJOR[deg % 7]) if rng.random() < 0.5 else 0
            for h, st in zip(use_r, use_s):
                m = scale_note(root, st + shift) + (12 if lift and genre != "musicbox" else 0)
                t = t0 + sw(h) * b
                v = 0.32
                note = {"epiano": lambda: epiano(hz(m), b * 0.8, v * 0.9), "bell": lambda: bell(hz(m), b, v * 0.8),
                        "synth": lambda: synth_pluck(hz(m), b * 0.6, v * 0.8),
                        "pluck": lambda: pluck(hz(m), b * 0.8, v, bright=0.8, rng=nrng)}[lead_kind]()
                tr.add("lead", t, note)
        # --- drums
        if intro or genre == "musicbox":
            if genre == "musicbox" and lift:
                for j in range(8):
                    tr.add("drums", t0 + j * b / 2, shaker(0.12, rng=nrng))
            continue
        if genre == "lofi":
            for h in (0, 2.5):
                tr.add("drums", t0 + sw(h) * b, kick(0.8))
            for h in (1, 3):
                tr.add("drums", t0 + h * b, snare(0.4, rng=nrng))
            for j in range(8):
                tr.add("drums", t0 + sw(j / 2) * b, hat(0.12 if j % 2 else 0.18, rng=nrng))
        elif genre == "bouncy":
            for h in (0, 1.5, 2):
                tr.add("drums", t0 + h * b, kick(0.75))
            for h in (1, 3):
                tr.add("drums", t0 + h * b, clap(0.5, rng=nrng))
            for j in range(8):
                tr.add("drums", t0 + j * b / 2, shaker(0.16 if j % 2 else 0.1, rng=nrng))
        elif genre == "pop":
            for h in range(4):
                tr.add("drums", t0 + h * b, kick(0.85))
            for h in (1, 3):
                tr.add("drums", t0 + h * b, clap(0.55, rng=nrng))
            for j in range(8):
                tr.add("drums", t0 + (j / 2 + 0.25) * b, hat(0.16, open_=j % 2 == 1, rng=nrng))
        elif genre == "acoustic":
            for h in (0, 2):
                tr.add("drums", t0 + h * b, kick(0.5))
            for j in range(8):
                tr.add("drums", t0 + j * b / 2, shaker(0.14, rng=nrng))
            tr.add("drums", t0 + 3 * b, rim(0.3))
        elif genre == "bossa":
            for h in (0, 1.5, 2, 3.5):
                tr.add("drums", t0 + h * b, kick(0.45))
            for h in (0, 0.75, 1.5, 2.5, 3.25):
                tr.add("drums", t0 + h * b, rim(0.22))
            for j in range(8):
                tr.add("drums", t0 + j * b / 2, shaker(0.1, rng=nrng))
        if bi == reveal_bar:
            tr.add("drums", t0, crash(0.3, rng=nrng))
        if bi == reveal_bar - 1 and genre in ("pop", "bouncy"):     # little snare roll into the reveal
            for j in range(8):
                tr.add("drums", t0 + (2 + j / 4) * b, snare(0.12 + 0.04 * j, rng=nrng))

    # balance the instruments by loudness (measured over the main part), so nothing drowns the rest
    target = dict(keys=0.12, lead=0.13, bass=0.11, drums=0.10, pad=0.05)
    if genre == "musicbox":
        target.update(keys=0.10, lead=0.15, bass=0.06, pad=0.07)
    if genre in ("lofi", "bossa"):
        target.update(drums=0.085)
    a, z = int(intro_bars * bar * SR), int(min(seconds, reveal_bar * bar) * SR)
    mix = np.zeros(tr.n)
    for k, v in tr.bus.items():
        body = v[a:z] if z - a > SR else v
        r = float(np.sqrt((body ** 2).mean())) if len(body) else 0
        if r > 1e-5:
            mix += v * min(6.0, target[k] / r)
    if genre != "lofi":
        mix = _lp(mix, 11000)
    if genre == "lofi":     # warm, dusty
        mix = _lp(mix, 5200)
        crackle = (nrng.random(tr.n) > 0.9993) * nrng.uniform(-0.25, 0.25, tr.n)
        mix += _lp(crackle, 3000) + 0.004 * _lp(nrng.uniform(-1, 1, tr.n), 1500)
    # gentle fade in/out and a soft limiter
    t = np.arange(tr.n) / SR
    mix *= np.minimum(1, t / 0.08) * np.clip((total - t) / 1.0, 0, 1)
    mix = np.tanh(1.15 * mix / (np.percentile(np.abs(mix), 99.9) + 1e-9)) * 0.89
    stereo = np.stack([mix, _lp(mix, 9000) * 0.98 + 0.02 * np.roll(mix, int(0.012 * SR))], 1)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(stereo, -1, 1) * 32000).astype("<i2").tobytes())
    return dict(file=str(out_wav), genre=genre, label=GENRES[genre][0], bpm=bpm,
                key=f"{NOTE_NAMES[root % 12]} major", seed=seed)
