"""Automatic captions: free speech-to-text (Whisper, via faster-whisper) running on your computer.

The first use downloads a small model (~250 MB). Transcripts are cached per clip.
"""
import json
import re
import os
import subprocess
import uuid
from pathlib import Path

from .engine import probe, ramp_pos, shot_speed

MODEL = os.environ.get("REEL_STUDIO_WHISPER", "small")
_model = None
MAX_SPEECH_SPEED = 1.6   # faster than this, speech is unintelligible, so no captions for it


def available():
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def _whisper():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(MODEL, device="auto", compute_type="int8")
    return _model


def transcribe(path, cache_dir):
    """Words with times: [{w, a, b}] (cached)."""
    path = Path(path)
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = cache_dir / (path.name + ".v2.json")      # v2: stricter speech check (old caches had noise as words)
    if cache.exists() and cache.stat().st_mtime >= path.stat().st_mtime:
        return json.loads(cache.read_text())
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    if audio.size < 1600:
        cache.write_text("[]")
        return []
    segments, _ = _whisper().transcribe(audio, word_timestamps=True, vad_filter=True,
                                        vad_parameters=dict(threshold=0.6, min_speech_duration_ms=300),
                                        condition_on_previous_text=False)
    words = []
    for seg in segments:
        # Whisper "hears" words in yarn rustle, clay tapping and music. Keep only segments it is sure are speech.
        if seg.no_speech_prob > 0.45 or seg.avg_logprob < -0.9 or seg.compression_ratio > 2.4:
            continue
        if HALLUCINATION.match(seg.text or ""):
            continue
        for w in seg.words or []:
            t = w.word.strip()
            if t and (w.probability or 0) >= 0.45 and re.search(r"[A-Za-z0-9]", t):
                words.append(dict(w=t, a=round(w.start, 3), b=round(w.end, 3)))
    if not real_speech(words, audio.size / 16000):
        words = []
    cache.write_text(json.dumps(words))
    return words


# what Whisper typically invents over background noise or music
HALLUCINATION = re.compile(r"^\W*(thank(s| you)( so much)?( for watching)?|thanks for watching|you|bye|okay|oh|"
                           r"(please )?subscribe.*|like and subscribe.*|music|applause|laughter|silence|"
                           r"\[.*\]|\(.*\)|[\s♪♫.…]*)\W*$", re.I)


def real_speech(words, dur):
    """Someone is actually talking: enough words, spread over enough time, and not one word on repeat."""
    if len(words) < 4:
        return False
    spoken = sum(w["b"] - w["a"] for w in words)
    if dur > 0 and spoken / dur < 0.08 and len(words) < 10:
        return False
    uniq = {re.sub(r"\W", "", w["w"].lower()) for w in words}
    return len(uniq) >= max(3, 0.35 * len(words))


def chunk(words, max_words=3, max_gap=0.6, max_len=1.6):
    """Group words into short punchy caption chunks (Captions-style)."""
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["a"] - cur[-1]["b"] > max_gap or w["b"] - cur[0]["a"] > max_len
                    or cur[-1]["w"][-1:] in ".?!,"):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [dict(text=" ".join(x["w"] for x in c).strip(" ,"), a=c[0]["a"], b=c[-1]["b"],
                 words=[(x["w"].strip(" ,"), x["a"], x["b"]) for x in c]) for c in out]


def _source_to_output(s, start, src_t):
    """Where a moment of the source clip lands on the timeline (inverse of the speed ramp)."""
    if not (s["in"] <= src_t <= s["out"]):
        return None
    target = (src_t - s["in"]) / max(1e-6, s["out"] - s["in"])
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if ramp_pos(s.get("ramp", "none"), mid) < target:
            lo = mid
        else:
            hi = mid
    return start + lo * s["dur"]


def auto_captions(p, media_dir, cache_dir, voiceover_path=None, progress=None):
    """Replace earlier auto captions with fresh ones from the voiceover and/or speech in the clips."""
    progress = progress or (lambda f, m: None)
    caps = []
    if voiceover_path:
        progress(0.1, "Listening to your voiceover…")
        off = float(p.get("voiceover", {}).get("start", 0))
        for c in chunk(transcribe(voiceover_path, cache_dir)):
            caps.append((c["a"] + off, c["b"] + off, c["text"], [[w, round(a + off, 3), round(b + off, 3)] for w, a, b in c["words"]]))
    else:
        t = 0.0
        shots = p["shots"]
        for i, s in enumerate(shots):
            progress(0.05 + 0.9 * i / max(1, len(shots)), f"Listening to step {i + 1}…")
            path = Path(media_dir) / s["media"]
            if s["kind"] == "video" and not s.get("mute") and shot_speed(s) <= MAX_SPEECH_SPEED and probe(path)["has_audio"]:
                inside = [w for w in transcribe(path, cache_dir) if s["in"] - 0.05 <= w["a"] < s["out"]]
                if len(inside) < 3:        # a stray word or two in this step: not someone talking
                    inside = []
                for c in chunk(inside):
                    a = _source_to_output(s, t, max(c["a"], s["in"]))
                    b = _source_to_output(s, t, min(c["b"], s["out"]))
                    if a is not None and b is not None and b - a > 0.15:
                        ws = []
                        for w, wa, wb in c["words"]:
                            oa = _source_to_output(s, t, min(max(wa, s["in"]), s["out"]))
                            ob = _source_to_output(s, t, min(max(wb, s["in"]), s["out"]))
                            if oa is not None and ob is not None:
                                ws.append([w, round(oa, 3), round(ob, 3)])
                        caps.append((a, b, c["text"], ws))
            t += s["dur"]
    p["captions"] = [c for c in p["captions"] if not c.get("auto")]
    for k, (a, b, text, ws) in enumerate(caps):
        nxt = caps[k + 1][0] if k + 1 < len(caps) else b + 0.4
        p["captions"].append(dict(id=uuid.uuid4().hex[:8], start=round(a, 3), end=round(min(nxt, b + 0.4), 3),
                                  text=text, pos="middle", auto=True, words=ws))
    from .cc import tag_emoji
    tag_emoji([c for c in p["captions"] if c.get("auto")])
    progress(1.0, f"{len(caps)} captions")
    return len(caps)
