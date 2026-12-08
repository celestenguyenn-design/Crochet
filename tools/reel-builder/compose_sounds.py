"""Compose a short original cozy lo-fi loop plus two sound effects, from scratch."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
BPM = 80
BEAT = 60 / BPM            # 0.75 s per beat
BAR = 4 * BEAT
rng = np.random.default_rng(7)
from pathlib import Path
SOUNDS = Path(__file__).parent / "sounds"
SOUNDS.mkdir(exist_ok=True)


def note_hz(n):  # MIDI note -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def lowpass(x, cutoff):
    b, a = butter(2, cutoff / (SR / 2), "low")
    return lfilter(b, a, x)


def highpass(x, cutoff):
    b, a = butter(2, cutoff / (SR / 2), "high")
    return lfilter(b, a, x)


def epiano(midi, dur, vel=0.25):
    """Soft electric-piano tone: a few sine partials with gentle decay and slight detune."""
    t = np.arange(int(dur * SR)) / SR
    f = note_hz(midi)
    tone = (np.sin(2 * np.pi * f * t)
            + 0.5 * np.sin(2 * np.pi * f * 1.003 * t)
            + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3)
            + 0.08 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 6))
    env = np.minimum(t / 0.01, 1) * np.exp(-t * 1.2)
    tail = np.minimum(1, (dur - t) / 0.08)  # fade out at the end of the note
    return vel * tone * env * np.clip(tail, 0, 1)


def kick():
    t = np.arange(int(0.35 * SR)) / SR
    freq = 50 + 70 * np.exp(-t * 30)
    return 0.55 * np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 9)


def snare():
    t = np.arange(int(0.25 * SR)) / SR
    noise = lowpass(highpass(rng.standard_normal(len(t)), 900), 5000)
    return 0.12 * noise * np.exp(-t * 18)


def hat():
    t = np.arange(int(0.06 * SR)) / SR
    return 0.035 * highpass(rng.standard_normal(len(t)), 7000) * np.exp(-t * 60)


def add(track, sound, at):
    i = int(at * SR)
    j = min(len(track), i + len(sound))
    track[i:j] += sound[: j - i]


# Fmaj7 - Em7 - Dm7 - Cmaj7, a classic soft progression
CHORDS = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]
BASS = [41, 40, 38, 36]
MELODY = [  # (beat offset in bar, midi, length in beats)
    [(0, 72, 1.5), (1.5, 69, 0.5), (2, 67, 2)],
    [(0, 71, 1), (1, 67, 1), (2.5, 64, 1.5)],
    [(0, 69, 1.5), (1.5, 65, 0.5), (2, 64, 1), (3, 62, 1)],
    [(0, 64, 3), (3.5, 67, 0.5)],
]

BARS = 8
length = BARS * BAR + 2.5
music = np.zeros(int(length * SR))

for bar in range(BARS):
    start = bar * BAR
    k = bar % 4
    # chords: lazy, slightly strummed
    for n, midi in enumerate(CHORDS[k]):
        add(music, epiano(midi, BAR * 0.98, 0.12), start + n * 0.02)
    add(music, epiano(BASS[k], BAR * 0.95, 0.22), start)
    # melody from bar 3 on, so the start stays calm
    if bar >= 2:
        for off, midi, beats in MELODY[k]:
            add(music, epiano(midi, beats * BEAT, 0.15), start + off * BEAT)
    # drums from bar 2 on
    if bar >= 1:
        for b in range(4):
            if b in (0, 2):
                add(music, kick(), start + b * BEAT)
            if b in (1, 3):
                add(music, snare(), start + b * BEAT)
            add(music, hat(), start + b * BEAT + BEAT / 2)  # swung off-beat hat

# final chord ringing out
add(music, epiano(53, 2.4, 0.1), BARS * BAR)
for midi in (57, 60, 64, 67):
    add(music, epiano(midi, 2.4, 0.08), BARS * BAR + 0.03)

# lo-fi treatment: warm low-pass, soft vinyl crackle, gentle saturation
music = lowpass(music, 4200)
crackle = np.zeros_like(music)
pops = rng.integers(0, len(music), int(length * 25))
crackle[pops] = rng.uniform(-0.06, 0.06, len(pops))
crackle = lowpass(crackle, 3000) + 0.004 * lowpass(rng.standard_normal(len(music)), 1500)
music = np.tanh((music + crackle) * 1.4) / 1.4

# fade in/out
fade = int(0.6 * SR)
music[:fade] *= np.linspace(0, 1, fade)
music[-fade * 2:] *= np.linspace(1, 0, fade * 2)


def save(name, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.85
    stereo = np.stack([x, np.roll(x, 120)], axis=1)  # tiny width
    wavfile.write(SOUNDS / name, SR, (stereo * 32767).astype(np.int16))


save("cozy-lofi-original.wav", music)

# --- sparkle: rising shimmer of high bell tones ---
t_len = 1.6
sparkle = np.zeros(int(t_len * SR))
for i, midi in enumerate([84, 88, 91, 96, 100, 103, 96, 100]):
    t = np.arange(int(1.0 * SR)) / SR
    f = note_hz(midi)
    bell = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 5)
    add(sparkle, 0.3 * bell, i * 0.07)
sparkle += 0.02 * highpass(rng.standard_normal(len(sparkle)), 8000) * np.exp(-np.arange(len(sparkle)) / SR * 3)
save("sparkle-reveal.wav", sparkle)

# --- soft leaf pop: short, rounded pitched blip ---
t = np.arange(int(0.18 * SR)) / SR
freq = 900 * np.exp(-t * 12) + 300
pop = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 28) * np.minimum(t / 0.002, 1)
save("leaf-pop.wav", pop)
print("done")
