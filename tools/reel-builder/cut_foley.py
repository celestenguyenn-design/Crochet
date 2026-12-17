"""Cut real one-shot sounds (mouse clicks, taps) out of her own clip audio, cleaned of room noise.

Usage: python3 cut_foley.py CLIP.MOV OUT_NAME START_S LENGTH_S
Writes sounds/OUT_NAME.wav: high-passed (no hum/rumble), gated (silence between transients),
faded, normalized. Find candidate times with a transient scan of the clip's audio first.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
src, name, start, length = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", src, "-map", "0:a:0",
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.int16).astype(float) / 32768
x = sosfilt(butter(4, 250 / (SR / 2), "high", output="sos"), x)
w = int(SR * 0.004)
env = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same"))
floor = np.percentile(env, 20)
gate = np.clip((env - floor * 2.5) / (floor * 4), 0, 1)
gate = np.convolve(gate, np.ones(w) / w, "same")  # smooth so the gate doesn't click itself
y = x * gate
fade = int(0.02 * SR)
y[-fade:] *= np.linspace(1, 0, fade)
y = y / (np.abs(y).max() + 1e-9) * 0.85
out = Path(__file__).resolve().parent / "sounds" / f"{name}.wav"
wavfile.write(out, SR, (np.stack([y, y], 1) * 32767).astype(np.int16))
print("wrote", out)
