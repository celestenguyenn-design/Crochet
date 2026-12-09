"""AI voice narrator: type a script and a free AI voice reads it as the reel's voiceover.

Uses Kokoro (https://github.com/thewh1teagle/kokoro-onnx), a small open voice model that runs on
your computer: free, private, no account. The one-time setup downloads the model (~330 MB) into
tools/reel-studio/ai-voice. Until then (or if it fails), Windows' own built-in voice is used.

Captions come with it: each sentence is generated separately, so we know exactly when it is
spoken, and the words are split into short Captions-style chunks timed inside each sentence.
"""
import json
import re
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "ai-voice"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": 310_000_000, "voices-v1.0.bin": 26_000_000}
SR = 24000
VOICES = {  # id: (label, kokoro voice, language)
    "heart": ("Warm & friendly (Heart)", "af_heart", "en-us"),
    "bella": ("Bright & cheerful (Bella)", "af_bella", "en-us"),
    "nicole": ("Soft ASMR whisper (Nicole)", "af_nicole", "en-us"),
    "sky": ("Light & airy (Sky)", "af_sky", "en-us"),
    "emma": ("British, gentle (Emma)", "bf_emma", "en-gb"),
    "michael": ("Calm male (Michael)", "am_michael", "en-us"),
}
_tts = None


def status():
    have = [f for f in FILES if (DIR / f).exists()]
    try:
        import kokoro_onnx  # noqa: F401
        lib = True
    except ImportError:
        lib = False
    return dict(ready=lib and len(have) == len(FILES), lib=lib, files=len(have), files_total=len(FILES),
                windows_voice=sys.platform == "win32",
                voices=[dict(id=k, name=v[0]) for k, v in VOICES.items()])


def setup(progress=None):
    progress = progress or (lambda f, m: None)
    DIR.mkdir(exist_ok=True)
    total = sum(FILES.values())
    done = 0
    for name, size in FILES.items():
        dst = DIR / name
        if dst.exists():
            done += size
            continue
        tmp = dst.with_suffix(dst.suffix + ".part")
        req = urllib.request.Request(BASE + name, headers={"User-Agent": "reel-studio"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as out:
            got = 0
            while chunk := r.read(1 << 20):
                out.write(chunk)
                got += len(chunk)
                progress(min(0.99, (done + got) / total), f"Downloading the AI voice… {(done + got) / 1e6:.0f} MB")
        tmp.replace(dst)
        done += size
    progress(1.0, "AI voice is ready")
    return status()


def _kokoro():
    global _tts
    if _tts is None:
        from kokoro_onnx import Kokoro
        _tts = Kokoro(str(DIR / "kokoro-v1.0.onnx"), str(DIR / "voices-v1.0.bin"))
    return _tts


def sentences(script):
    """Split a script into sentences (each line break also ends one)."""
    out = []
    for line in script.replace("\r", "").split("\n"):
        line = line.strip()
        if not line:
            continue
        out += [s.strip() for s in re.split(r"(?<=[.!?…])\s+", line) if s.strip()]
    return out


def _windows_say(text, speed):
    """Windows' built-in voice (free, offline) as a fallback: returns float32 mono at SR."""
    wav = DIR / f"_say-{uuid.uuid4().hex[:6]}.wav"
    DIR.mkdir(exist_ok=True)
    rate = int(round((speed - 1) * 10))
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          f"$s.Rate = {max(-10, min(10, rate))}; "
          "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Gender -eq 'Female' } | Select-Object -First 1; "
          "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
          f"$s.SetOutputToWaveFile('{wav}'); $s.Speak([Console]::In.ReadToEnd()); $s.Dispose()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=text, text=True, check=True,
                   capture_output=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(wav), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    wav.unlink(missing_ok=True)
    return np.frombuffer(raw, np.float32)


def _say(text, voice, speed):
    if status()["ready"]:
        _, kv, lang = VOICES.get(voice, VOICES["heart"])
        samples, sr = _kokoro().create(text, voice=kv, speed=float(speed), lang=lang)
        return np.asarray(samples, np.float32)
    if sys.platform == "win32":
        return _windows_say(text, speed)
    raise RuntimeError("Set up the AI voice first (one-time download).")


def _trim(a, thresh=0.01):
    idx = np.where(np.abs(a) > thresh)[0]
    if not len(idx):
        return a[:0]
    return a[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.06 * SR)]


def chunk_words(text, start, end, max_words=3):
    """Split one spoken sentence into short caption chunks, timed by how long each chunk is to say."""
    words = text.split()
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w[-1:] in ",;:":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    weights = [sum(len(re.sub(r"\W", "", w)) + 2 for w in g) for g in groups]
    tot = sum(weights) or 1
    out, t = [], start
    for g, wt in zip(groups, weights):
        d = (end - start) * wt / tot
        out.append((round(t, 3), round(t + d, 3), " ".join(g).strip(" ,;:")))
        t += d
    return out


def narrate(script, voice="heart", speed=1.0, fit=None, out_dir=None, progress=None):
    """Speak the script. Returns (wav path, captions [(start, end, text)], seconds).

    fit: target length in seconds. If the voice runs long, it is sped up (up to 1.3x) to fit.
    """
    progress = progress or (lambda f, m: None)
    sents = sentences(script)
    if not sents:
        raise ValueError("Type what the narrator should say first.")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def speak_all(sp):
        parts = []
        for i, s in enumerate(sents):
            progress(0.05 + 0.8 * i / len(sents), f"Speaking line {i + 1} of {len(sents)}…")
            parts.append(_trim(_say(s, voice, sp)))
        return parts

    speed = float(speed or 1.0)
    parts = speak_all(speed)
    gap = int(0.28 * SR)
    lead = int(0.35 * SR)
    length = (lead + sum(len(p) for p in parts) + gap * (len(parts) - 1)) / SR
    if fit and length > fit and speed < 1.3:
        speed2 = min(1.3, speed * length / fit)
        progress(0.5, "A little long for the reel: speeding the voice up to fit…")
        parts = speak_all(speed2)
        speed = speed2
    audio, caps, t = [np.zeros(lead, np.float32)], [], lead / SR
    for i, (s, p) in enumerate(zip(sents, parts)):
        d = len(p) / SR
        caps += chunk_words(s, t, t + d)
        audio.append(p)
        t += d
        if i < len(parts) - 1:
            audio.append(np.zeros(gap, np.float32))
            t += gap / SR
    a = np.concatenate(audio)
    a = a / max(1e-6, float(np.abs(a).max())) * 0.89
    wav = out_dir / f"narrator-{uuid.uuid4().hex[:6]}.wav"
    pcm = (a * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-ar", "48000", str(wav)], input=pcm, check=True)
    (out_dir / (wav.name + ".json")).write_text(json.dumps(dict(script=script, voice=voice, speed=speed)))
    progress(0.95, "Voice ready")
    return wav, caps, len(a) / SR, speed
