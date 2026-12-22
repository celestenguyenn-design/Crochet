"""Sound and look ideas from what really happens in your clips.

After the picture is made, Reel Studio watches it for moments a sound designer would mark:
  - the lights go off / a blacklight comes on (the picture turns purple or dark): a light-switch click,
    and the music drops out for a beat so the glow lands
  - the lights come back on inside a step: a click
It also reads the colors of your clips, so the text colors suit them (a glow-in-the-dark piece gets
night colors, a warm desk gets warm ones).
Phones brighten a dark room on their own, so "lights off" is found from the color change, not only
from the picture getting darker. Each idea is written down so the results page can say what it did and why.
"""
import subprocess
import wave
from pathlib import Path

import numpy as np

W, H, F = 27, 48, 10        # watch the picture tiny, 10 frames a second: plenty to find a light change


def _rgb(video, seconds=None):
    cmd = ["ffmpeg", "-v", "error", "-nostdin"] + (["-t", str(seconds)] if seconds else []) + [
        "-i", str(video), "-vf", f"fps={F},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw[:n * W * H * 3], np.uint8).reshape(n, H, W, 3).astype(np.float32)


def _signals(fr):
    rgb = fr.mean(axis=(1, 2))
    y = rgb.mean(axis=1) + 1e-3
    purple = (rgb[:, 2] - rgb[:, 1]) / y           # blacklight / UV / night: blue over green
    return y, purple


def light_changes(video, cuts=()):
    """Moments where the light changes and stays changed: [(t, 'off'|'on', how_sure)]."""
    fr = _rgb(video)
    if len(fr) < F:
        return []
    y, pu = _signals(fr)
    out, i, hold = [], F // 2, int(0.6 * F)
    while i < len(y) - hold:
        a = slice(max(0, i - 4), i)                  # the 0.4 s before
        b = slice(i + 1, i + 1 + hold)               # the 0.6 s after: it has to stay that way
        d_pu = float(np.median(pu[b]) - np.median(pu[a]))
        d_y = float(np.median(y[b]) / np.median(y[a]) - 1)
        before, after = float(np.median(pu[a])), float(np.median(pu[b]))
        # into purple (blacklight / glow), or really darker; "less yellow" alone isn't a light switch
        turned_off = (d_pu > 0.10 and after > 0.02) or d_y < -0.28
        turned_on = (d_pu < -0.10 and before > 0.02) or d_y > 0.35
        if turned_off or turned_on:
            # the exact frame: where the change between two frames is biggest
            w = np.arange(max(1, i - 3), min(len(y), i + hold + 1))
            step = np.abs(np.diff(pu))[w - 1] + np.abs(np.diff(y / y.mean()))[w - 1]
            k = int(w[int(np.argmax(step))])
            t = k / F
            sure = min(1.0, max(abs(d_pu) / 0.2, abs(d_y) / 0.5))
            at_cut = any(abs(t - c) < 0.2 for c in cuts)
            if t > 0.3 and (turned_off or not at_cut):    # back to normal on a cut: the cut's own sound covers it
                kind = "on"
                if turned_off:
                    px = fr[k + 1:k + 1 + hold]
                    blue = float(np.mean((px[..., 2] > px[..., 0] + 40) & (px[..., 2] > px[..., 1] + 40)))
                    kind = "uv" if blue > 0.06 else "off"     # patches of strong blue = a UV curing lamp; magenta/dark = lights off
                out.append((round(t, 2), kind, round(sure, 2)))
            i = k + hold
        else:
            i += 1
    return out


SOUNDS_DIR = Path(__file__).resolve().parent.parent / "sounds"      # made once, on your PC


def _write(path, x, sr=44100):
    x = np.clip(x, -1, 1)
    st = (np.stack([x, x], axis=1) * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(st.tobytes())


def switch_click(sr=44100):
    """A wall light switch: a plastic snap (bright tick + a small hollow body), then the softer release."""
    f = SOUNDS_DIR / "light-switch.wav"
    if f.exists():
        return f
    rng = np.random.default_rng(7)
    n = int(0.16 * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)

    def snap(at, gain, tone):
        k = int(at * sr)
        m = n - k
        tt = t[:m]
        noise = rng.standard_normal(m)
        # bright tick: noise, high-passed by differencing, gone in a few ms
        tick = np.diff(np.r_[0.0, noise]) * np.exp(-tt / 0.0025)
        body = np.sin(2 * np.pi * tone * tt) * np.exp(-tt / 0.012)           # the hollow plastic body
        thock = np.sin(2 * np.pi * 140 * tt) * np.exp(-tt / 0.02) * 0.5      # the wall plate
        out[k:] += gain * (0.55 * tick + 0.5 * body + thock)
    snap(0.004, 1.0, 1900)
    snap(0.052, 0.45, 2300)
    out *= 0.9 / (np.abs(out).max() + 1e-9)
    fade = np.ones(n)
    fade[-int(0.03 * sr):] = np.linspace(1, 0, int(0.03 * sr))
    _write(f, out * fade, sr)
    return f


def uv_hum(sr=44100):
    """A UV curing lamp switching on: a small click, then a quiet electric hum that fades."""
    f = SOUNDS_DIR / "uv-lamp.wav"
    if f.exists():
        return f
    n = int(1.6 * sr)
    t = np.arange(n) / sr
    hum = sum(np.sin(2 * np.pi * 120 * h * t) / h ** 1.3 for h in (1, 2, 3, 5, 7))
    hum *= 0.22 * np.minimum(1, t / 0.08) * np.exp(-np.maximum(0, t - 0.5) / 0.45)
    rng = np.random.default_rng(3)
    k = np.diff(np.r_[0.0, rng.standard_normal(int(0.03 * sr))]) * np.exp(-np.arange(int(0.03 * sr)) / sr / 0.003)
    hum[:len(k)] += 0.7 * k
    _write(f, hum / (np.abs(hum).max() + 1e-9) * 0.8, sr)
    return f


def scissor_snip(sr=44100):
    """Craft scissors closing on yarn: the blades sliding (a short bright rasp), then the little metal click."""
    f = SOUNDS_DIR / "scissor-snip.wav"
    if f.exists():
        return f
    rng = np.random.default_rng(11)
    n = int(0.22 * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    m = int(0.07 * sr)                                   # the blades sliding past each other
    noise = np.convolve(np.diff(np.r_[0.0, rng.standard_normal(m)]), np.ones(4) / 4, "same")   # a 2-6 kHz rasp
    env = np.sin(np.linspace(0, np.pi, m)) ** 2
    out[int(0.01 * sr):int(0.01 * sr) + m] += 0.35 * noise * env
    k = int(0.075 * sr)                                   # they meet: a small metallic click with a ring
    tt = t[: n - k]
    ring = (np.sin(2 * np.pi * 3100 * tt) + 0.6 * np.sin(2 * np.pi * 4700 * tt)) * np.exp(-tt / 0.018)
    tick = np.convolve(np.diff(np.r_[0.0, rng.standard_normal(n - k)]), np.ones(3) / 3, "same") * np.exp(-tt / 0.002)
    out[k:] += 0.6 * ring + 0.8 * tick
    out *= 0.85 / (np.abs(out).max() + 1e-9)
    _write(f, out, sr)
    return f


# what the clip-reading AI can see in a moment → the sound it makes. Add new ones here
# (one yes/no question in studio/vision.py ASK + a sound maker above).
SOUND_IDEAS = {
    "scissors": dict(sound=scissor_snip, volume=0.75, note="Scissors in {role}: added a snip on the cut"),
}


def _things_in(project, s):
    """What the clip-reading AI saw in the part of the clip a step uses."""
    m = next((m for m in project.get("media") or [] if m["name"] == s.get("media")), None)
    out = set()
    for rng, things in ((m or {}).get("things") or {}).items():
        a, b = (float(x) for x in rng.split("-"))
        if min(b, s.get("out", 0)) - max(a, s.get("in", 0)) > 0.3:     # overlaps what the step shows
            out.update(things)
    return out


def plan(project, video, cuts=(), tl=None):
    """What to add, from what's in the finished picture. Returns dict(events, notes)."""
    events, notes = [], []
    if (project.get("sfx") or {}).get("smart") is False:       # smart sounds off: only the ones you placed
        from . import sfxlib
        for pl in (project.get("sfx") or {}).get("placed") or []:
            f = sfxlib.path(pl.get("key"))
            if f:
                events.append(dict(t=round(float(pl.get("t", 0)), 3), sound=str(f), volume=float(pl.get("volume", 0.8)),
                                   dip=False, mine=True))
        return dict(events=events, notes=[])
    for t, kind, sure in light_changes(video, cuts):
        if sure < 0.45:
            continue
        if kind == "uv":
            events.append(dict(t=t, sound=str(uv_hum()), volume=0.55, dip=False))
            notes.append(f"The UV lamp comes on at {t:.1f}s: added its click and a quiet hum")
            continue
        events.append(dict(t=t, sound=str(switch_click()), volume=0.9, dip=kind == "off"))
        notes.append(f"The lights {'go off' if kind == 'off' else 'come on'} at {t:.1f}s: added a light-switch click"
                     + (" and let the music drop for a beat so the glow lands" if kind == "off" else ""))
    from . import kinetic, sfxlib
    for t, key, vol in kinetic.sounds(project, tl):       # swipes, doodles and big words Claude planned
        f = sfxlib.path(key)
        if f and all(abs(t - e["t"]) > 0.12 for e in events):
            events.append(dict(t=round(t, 3), sound=str(f), volume=vol, dip=False))
    # text that types itself out: a key for every letter (one sound file per caption)
    style = project.get("style") or {}
    caps = [c for c in project.get("captions") or [] if (c.get("text") or "").strip()]
    if style.get("anim") == "type":
        for n, c in enumerate(caps):
            if c.get("pos") == "bottom2" or c.get("words"):
                continue
            text = c["text"]
            a, b = float(c["start"]), float(c["end"])
            step = min(0.04, max(0.015, (b - a) * 0.4 / max(1, len(text))))
            rng = np.random.default_rng(n)
            track = np.zeros(int((len(text) * step + 0.1) * 44100))
            for j, ch in enumerate(text):
                if ch == "\n" or (j % 2 and step < 0.03):       # very fast typing: every other letter is enough
                    continue
                k = sfxlib._key(rng, 0.6 if ch == " " else rng.uniform(0.85, 1.2)) * rng.uniform(0.55, 1.0)
                sfxlib._place(track, j * step, k)
            f = Path(video).parent / f"_typing{n}.wav"
            _write(f, track / (np.abs(track).max() + 1e-9) * 0.8)
            events.append(dict(t=round(a, 3), sound=str(f), volume=0.45, dip=False))
        if caps:
            notes.append("Your text types itself out: added keyboard typing under it")
    elif style.get("anim") in ("pop", "bounce", "slide"):
        # a caption that pops in partway through a step (not on a cut, where the cut's sound already plays)
        n0 = len(events)
        for c in caps:
            if c.get("pos") == "bottom2" or any(abs(float(c["start"]) - x) < 0.25 for x in (0.0, *cuts)):
                continue
            events.append(dict(t=round(float(c["start"]), 3), sound=str(sfxlib.path("click")), volume=0.5, dip=False))
        if len(events) > n0:
            notes.append("Captions that pop in mid-step get a soft click")
    # the question at the end: a little ding, like a notification asking them to answer
    if tl:
        reveal_at = tl[-1][0]
        q = next((c for c in caps if c["text"].strip().endswith("?") and float(c["start"]) >= reveal_at - 0.05), None)
        if q and all(abs(float(q["start"]) - e["t"]) > 0.3 for e in events):
            events.append(dict(t=round(float(q["start"]), 3), sound=str(sfxlib.path("ding")), volume=0.4, dip=False))
            notes.append("The question at the end gets a soft ding, like a message asking them to answer")
        # photos: a camera shutter as each one appears
        shots = [(a, s) for (a, b, s) in tl if s.get("kind") == "photo"]
        n0 = len(events)
        for a, s in shots[:4]:
            if all(abs(a - e["t"]) > 0.2 for e in events):
                events.append(dict(t=round(a + 0.02, 3), sound=str(sfxlib.path("shutter")), volume=0.55, dip=False, cut=True))
        if len(events) > n0:
            notes.append("Photos get a camera shutter as they appear")
    # sounds you placed yourself (Sounds tab → Sound library)
    for pl in (project.get("sfx") or {}).get("placed") or []:
        f = sfxlib.path(pl.get("key"))
        if f:
            events.append(dict(t=round(float(pl.get("t", 0)), 3), sound=str(f), volume=float(pl.get("volume", 0.8)), dip=False,
                               mine=True))
    # things the clip-reading AI saw (scissors…): their sound on the moment with the most movement in that step
    fr = None
    for i, (a, b, s) in enumerate(tl or []):
        if s.get("kind") != "video":
            continue
        for thing in sorted(_things_in(project, s)):
            idea = SOUND_IDEAS.get(thing)
            if not idea:
                continue
            if fr is None:
                fr = _rgb(video).mean(axis=3)
            lo, hi = int(a * F) + 2, int(b * F) - 2
            if hi - lo < 3:
                continue
            motion = np.abs(np.diff(fr[lo:hi + 1], axis=0)).mean(axis=(1, 2))
            t = (lo + 1 + int(np.argmax(motion))) / F
            if any(abs(t - e["t"]) < 0.4 for e in events):
                continue
            events.append(dict(t=round(t, 2), sound=str(idea["sound"]()), volume=idea["volume"], dip=False))
            role = "the hook" if i == 0 else "the reveal" if i == len(tl) - 1 else f"step {i}"
            notes.append(idea["note"].format(role=role) + f" ({t:.1f}s)")
    return dict(events=events, notes=notes)


# ---------------------------------------------------------------- colors of your clips → text colors

def clip_mood(video, seconds=40):
    """'night' (blacklight / glow / dark), 'warm', 'cool' or 'bright', from a clip's colors."""
    fr = _rgb(video, seconds)
    if not len(fr):
        return None
    y, pu = _signals(fr)
    if float(np.mean((pu > 0.12) | (y < 55))) > 0.2:
        return "night"
    rgb = fr.mean(axis=(0, 1, 2))
    if rgb.mean() > 175:
        return "bright"
    return "warm" if rgb[0] - rgb[2] > 25 else "cool"


# palettes (studio/magic.py PALETTES) that suit each mood
MOOD_PALETTES = {"night": ["lilac", "sky", "berry"], "warm": ["cream", "peach", "cocoa", "blush"],
                 "cool": ["mint", "sky", "lilac"], "bright": ["cocoa", "berry", "mint", "blush"]}
MOOD_WORDS = {"night": "glow / blacklight", "warm": "warm light", "cool": "cool light", "bright": "bright and airy"}


def reel_mood(p, project_dir):
    """The mood of a reel's clips (night wins if any clip glows: that's the moment people remember)."""
    seen = []
    for m in p.get("media") or []:
        if m.get("kind") != "video" or m.get("skip") or not m.get("proxy"):
            continue
        try:
            seen.append(clip_mood(Path(project_dir) / "proxies" / m["proxy"]))
        except Exception:
            pass
    seen = [s for s in seen if s]
    if not seen:
        return None
    if "night" in seen:
        return "night"
    return max(set(seen), key=seen.count)
