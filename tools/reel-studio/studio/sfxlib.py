"""The sound library: the effects people use on reels, made from scratch on your PC (so they're 100% yours,
no copyright claims). Each one is synthesized once and saved in reel-studio/sounds/.

Used two ways:
  - you drop any of them on the timeline (Sounds tab → Sound library)
  - Reel Studio adds some by itself where something on screen calls for it (studio/moments.py):
    typing on text that types itself out, a click when a caption pops in, a ding on the question at the end,
    a shutter on photos, a light switch when the lights go off, a snip on scissors…
"""
from pathlib import Path

import numpy as np

SR = 44100
DIR = Path(__file__).resolve().parent.parent / "sounds"
_rng = np.random.default_rng


def _write(name, x):
    import wave
    f = DIR / name
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.85, -1, 1)
    st = (np.stack([x, x], axis=1) * 32767).astype("<i2")
    DIR.mkdir(parents=True, exist_ok=True)
    with wave.open(str(f), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())
    return f


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _lp(x, k):          # a gentle low-pass (moving average)
    return np.convolve(x, np.ones(k) / k, "same")


def _hp(x):
    return np.diff(np.r_[0.0, x])


def _place(out, at, x, gain=1.0):
    k = int(at * SR)
    n = min(len(x), len(out) - k)
    if n > 0:
        out[k:k + n] += gain * x[:n]


def _key(rng, tone=1.0):
    """One keyboard key: a plastic tick, the key bottoming out, a tiny rattle."""
    t = _t(0.06)
    tick = _lp(_hp(rng.standard_normal(len(t))), 2) * np.exp(-t / 0.0015)
    body = np.sin(2 * np.pi * 380 * tone * t) * np.exp(-t / 0.008) * 0.6
    thock = _lp(rng.standard_normal(len(t)), 12) * np.exp(-t / 0.01) * 1.2
    return tick + body + thock


def key_click():
    return _key(_rng(21))


def typing():
    """About a second of quick typing, a little uneven like real fingers, with a spacebar in the middle."""
    rng = _rng(22)
    out = np.zeros(int(1.2 * SR))
    at = 0.0
    for i in range(14):
        k = _key(rng, rng.uniform(0.85, 1.2)) * rng.uniform(0.6, 1.0)
        if i == 6:
            k = _key(rng, 0.6) * 1.1          # spacebar: lower and a bit louder
        _place(out, at, k)
        at += rng.uniform(0.055, 0.095)
    return out


def mouse_click():
    """A mouse button: press and release, very short."""
    rng = _rng(31)
    out = np.zeros(int(0.12 * SR))
    for at, g, f in ((0.0, 1.0, 2400), (0.045, 0.55, 2800)):
        t = _t(0.03)
        x = _lp(_hp(rng.standard_normal(len(t))), 3) * np.exp(-t / 0.0012) + np.sin(2 * np.pi * f * t) * np.exp(-t / 0.003) * 0.6
        _place(out, at, x, g)
    return out


def ding():
    """A soft notification ding (two bell tones)."""
    out = np.zeros(int(1.0 * SR))
    for at, f in ((0.0, 1318.5), (0.11, 1760.0)):
        t = _t(0.85)
        x = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.08)) * np.exp(-t / 0.28)
        _place(out, at, x * np.minimum(1, t / 0.002))
    return out


def shutter():
    """A camera shutter: the click, the mirror, the second click."""
    rng = _rng(41)
    out = np.zeros(int(0.25 * SR))
    for at, g, d in ((0.0, 1.0, 0.004), (0.02, 0.5, 0.03), (0.09, 0.8, 0.005)):
        t = _t(0.08)
        x = _lp(_hp(rng.standard_normal(len(t))), 3) * np.exp(-t / d) + np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.01) * 0.3
        _place(out, at, x, g)
    return out


def whoosh():
    """Air moving past: filtered noise that swells and fades, with a slight rise."""
    rng = _rng(51)
    t = _t(0.55)
    n = rng.standard_normal(len(t))
    lo, hi = _lp(n, 40), _lp(n, 6)
    mix = np.linspace(0, 1, len(t)) ** 1.5           # gets brighter as it passes
    env = np.sin(np.pi * np.minimum(1, t / 0.55)) ** 2
    return (lo * (1 - mix) * 3 + hi * mix) * env


def pop():
    """A bubble pop: a quick pitch drop."""
    t = _t(0.09)
    f = 900 * np.exp(-t / 0.02) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.025)


def kaching():
    """A cash register: the drawer's metal clunk, then the bell."""
    rng = _rng(61)
    out = np.zeros(int(1.2 * SR))
    t = _t(0.12)
    _place(out, 0.0, _lp(rng.standard_normal(len(t)), 8) * np.exp(-t / 0.02) * 1.5 + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.04))
    t = _t(1.0)
    bell = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((2093, 1.0), (2637, 0.6), (3136, 0.4), (5274, 0.2)))
    _place(out, 0.1, bell * np.exp(-t / 0.3), 0.8)
    return out


def scratch():
    """A record scratch: noisy, pitched back-and-forth."""
    rng = _rng(71)
    t = _t(0.45)
    sweep = np.where(t < 0.18, 1 - t / 0.18, (t - 0.18) / 0.27)
    f = 200 + 1400 * sweep
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3
    noise = _lp(rng.standard_normal(len(t)), 3) * (0.3 + 0.7 * sweep)
    return (tone + noise) * np.exp(-t / 0.3)


def boom():
    """A deep boom for a big reveal: a low drop with a soft hit on top."""
    rng = _rng(81)
    t = _t(1.1)
    f = 55 + 70 * np.exp(-t / 0.06)
    low = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    hit = _lp(rng.standard_normal(len(t)), 20) * np.exp(-t / 0.03) * 0.8
    return low * 1.4 + hit


def sparkle():
    """A little sparkle: quick high chimes going up."""
    out = np.zeros(int(1.0 * SR))
    for i, f in enumerate((2093, 2637, 3136, 4186, 5274)):
        t = _t(0.6)
        _place(out, i * 0.045, np.sin(2 * np.pi * f * t) * np.exp(-t / 0.12) * (0.9 - i * 0.1))
    return out


def rise():
    """A short riser into a reveal: noise and a tone climbing."""
    rng = _rng(91)
    t = _t(0.9)
    f = 300 + 900 * (t / 0.9) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4
    air = _lp(rng.standard_normal(len(t)), 4) * 0.5
    return (tone + air) * (t / 0.9) ** 2 * np.minimum(1, (0.9 - t) / 0.03 + 0.001)


def boing():
    """A springy cartoon boing, for something cute."""
    t = _t(0.5)
    f = 210 + 90 * np.sin(2 * np.pi * 11 * t) * np.exp(-t / 0.18) + 120 * t
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return (x + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / 0.16) * np.minimum(1, t / 0.004)


def scribble():
    """A pencil making a quick circle on paper: three soft strokes."""
    rng = _rng(101)
    t = _t(0.42)
    n = _lp(_hp(rng.standard_normal(len(t))), 5)
    return n * (0.25 + np.abs(np.sin(2 * np.pi * 3.6 * t)) ** 1.5) * np.minimum(1, t / 0.02) * np.minimum(1, (0.42 - t) / 0.06)


# key → (label shown in the editor, file, maker)
LIBRARY = {
    "typing": ("⌨️ Typing", "typing.wav", typing),
    "key": ("⌨️ One key", "key-click.wav", key_click),
    "click": ("🖱 Mouse click", "mouse-click.wav", mouse_click),
    "ding": ("🔔 Ding", "ding.wav", ding),
    "shutter": ("📸 Camera shutter", "shutter.wav", shutter),
    "whoosh": ("💨 Whoosh", "whoosh.wav", whoosh),
    "pop": ("🫧 Pop", "pop.wav", pop),
    "kaching": ("💰 Ka-ching", "kaching.wav", kaching),
    "scratch": ("💿 Record scratch", "record-scratch.wav", scratch),
    "boom": ("💥 Boom", "boom.wav", boom),
    "sparkle": ("✨ Sparkle", "sparkle.wav", sparkle),
    "rise": ("📈 Riser", "riser.wav", rise),
    "boing": ("🪀 Boing", "boing.wav", boing),
    "scribble": ("✏️ Pencil scribble", "scribble.wav", scribble),
    "switch": ("💡 Light switch", "light-switch.wav", None),
    "uv": ("🔦 UV lamp hum", "uv-lamp.wav", None),
    "snip": ("✂️ Scissor snip", "scissor-snip.wav", None),
}
_FROM_MOMENTS = {"switch": "switch_click", "uv": "uv_hum", "snip": "scissor_snip"}


def path(key):
    """The sound's file, made the first time it's needed."""
    if key not in LIBRARY:
        return None
    label, name, make = LIBRARY[key]
    f = DIR / name
    if not f.exists():
        if make is None:
            from . import moments
            return Path(getattr(moments, _FROM_MOMENTS[key])())
        _write(name, make())
    return f


def by_file(name):
    k = next((k for k, v in LIBRARY.items() if v[1] == name), None)
    return path(k) if k else None


def listing():
    return [dict(key=k, label=v[0], file=v[1]) for k, v in LIBRARY.items()]
