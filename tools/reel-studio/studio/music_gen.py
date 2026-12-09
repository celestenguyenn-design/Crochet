"""AI songs inside the app: ACE-Step 1.5 (free, MIT license) through acestep.cpp, on your own computer.

One-time setup (the "Set up AI music" button):
- Windows: downloads the ready-made acestep.cpp program from its author's site
  (https://www.serveurperso.com/temp/acestep.cpp-win64/). If that can't be done automatically,
  the app shows where to download it by hand and where to unzip it.
- Mac/Linux: builds acestep.cpp from source (needs git, cmake and a C++ compiler).
- Then downloads the models (~5.6 GB) from Hugging Face (Serveurperso/ACE-Step-1.5-GGUF).
A song then takes about 3-4 minutes on a laptop CPU, or seconds with a graphics card.
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from .engine import ROOT

HOME = Path(os.environ.get("ACESTEP_DIR") or (ROOT / "ai-music"))
MODELS = ["Qwen3-Embedding-0.6B-Q8_0.gguf", "acestep-5Hz-lm-1.7B-Q8_0.gguf",
          "acestep-v15-turbo-Q8_0.gguf", "vae-BF16.gguf"]
HF = "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/"
WIN_URL = "https://www.serveurperso.com/temp/acestep.cpp-win64/"
EXE = ".exe" if os.name == "nt" else ""

# mood presets: (caption, bpm, key)
MOODS = {
    "cozy": ("gentle cozy lo-fi instrumental, warm felt piano and music box, soft brushed drums, mellow bass, "
             "sweet glockenspiel melody, calm and warm, ends softly on a held chord", 80, "D major"),
    "cute": ("cute bouncy instrumental for a satisfying craft video, ukulele and marimba melody, finger snaps, "
             "light claps, warm round bass, playful and happy, steady groove, no breaks, ends on a happy chord", 96, "F major"),
    "calm": ("soft relaxing instrumental for an asmr craft video, airy pads, gentle kalimba and harp, very light "
             "percussion, peaceful, steady, ends on a soft held chord", 72, "C major"),
    "upbeat": ("upbeat trendy pop instrumental for a short video, punchy drums, bright synth plucks, bass, catchy "
               "hook, energetic but cute, big ending hit", 110, "G major"),
    "dreamy": ("dreamy lo-fi chillhop instrumental, dusty drums, jazzy rhodes chords, vinyl crackle, soft bass, "
               "nostalgic and cozy, ends on a held chord", 85, "A minor"),
}


def _find(name):
    for base in (HOME, HOME / "bin", HOME / "acestep.cpp" / "build"):
        if base.exists():
            for p in [base / (name + EXE), *base.rglob(name + EXE)]:
                if p.is_file():
                    return p
    return None


def models_dir():
    for d in (HOME / "models", HOME / "acestep.cpp" / "models"):
        if all((d / m).exists() for m in MODELS):
            return d
    return HOME / "models"


def status():
    lm, synth = _find("ace-lm"), _find("ace-synth")
    md = models_dir()
    have = [m for m in MODELS if (md / m).exists()]
    return dict(ready=bool(lm and synth and len(have) == len(MODELS)), program=bool(lm and synth),
                models=len(have), models_total=len(MODELS), folder=str(HOME), windows_url=WIN_URL,
                moods=list(MOODS))


def _download(url, dst, prog=None, label=""):
    dst = Path(dst)
    tmp = dst.with_suffix(dst.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "reel-studio"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        size = int(r.headers.get("Content-Length") or 0)
        got = 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            got += len(chunk)
            if prog and size:
                prog(got / size, f"{label} {got / 1e9:.2f} / {size / 1e9:.2f} GB")
    tmp.replace(dst)


def setup(prog):
    HOME.mkdir(parents=True, exist_ok=True)
    if not (_find("ace-lm") and _find("ace-synth")):
        if os.name == "nt":
            prog(0.01, "Downloading the AI music program…")
            html = urllib.request.urlopen(urllib.request.Request(WIN_URL, headers={"User-Agent": "reel-studio"}),
                                          timeout=30).read().decode("utf-8", "ignore")
            links = re.findall(r'href="([^"?]+\.zip)"', html)
            if not links:
                raise RuntimeError(f"Couldn't find the download automatically. Open {WIN_URL}, download the .zip, "
                                   f"and unzip it into {HOME / 'bin'}; then click Set up again.")
            url = urllib.request.urljoin(WIN_URL, sorted(links)[-1])
            z = HOME / "acestep-win64.zip"
            _download(url, z, lambda f, m: prog(0.01 + 0.08 * f, m), "Program")
            with zipfile.ZipFile(z) as zf:
                zf.extractall(HOME / "bin")
            z.unlink()
        else:
            prog(0.01, "Building the AI music program (a few minutes)…")
            src = HOME / "acestep.cpp"
            if not src.exists():
                subprocess.run(["git", "clone", "-q", "--depth", "1", "--recurse-submodules", "--shallow-submodules",
                                "https://github.com/ServeurpersoCom/acestep.cpp", str(src)], check=True)
            b = src / "build"
            b.mkdir(exist_ok=True)
            subprocess.run(["cmake", ".."], cwd=b, check=True, capture_output=True)
            subprocess.run(["cmake", "--build", ".", "--config", "Release", "-j", str(os.cpu_count() or 4)],
                           cwd=b, check=True, capture_output=True)
        if not (_find("ace-lm") and _find("ace-synth")):
            raise RuntimeError(f"The program files weren't found in {HOME}.")
    md = models_dir()
    md.mkdir(parents=True, exist_ok=True)
    for i, m in enumerate(MODELS):
        if not (md / m).exists():
            _download(HF + m, md / m, lambda f, msg, i=i: prog(0.1 + 0.9 * (i + f) / len(MODELS), msg),
                      f"Model {i + 1}/{len(MODELS)}")
    prog(1.0, "AI music is ready")
    return status()


def generate(out_dir, mood="cute", duration=40, bpm=None, key=None, extra="", prog=None):
    """Make one instrumental. Returns the mp3 path."""
    prog = prog or (lambda f, m: None)
    lm, synth = _find("ace-lm"), _find("ace-synth")
    if not (lm and synth):
        raise RuntimeError("AI music isn't set up yet: click “Set up AI music” first.")
    caption, d_bpm, d_key = MOODS.get(mood, MOODS["cute"])
    if extra:
        caption = extra.strip().rstrip(".") + ", " + caption
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = HOME / "work"
    work.mkdir(parents=True, exist_ok=True)
    n = len(list(out_dir.glob("ai-song-*.mp3"))) + 1
    stem = f"job{os.getpid()}"
    req = work / f"{stem}.json"
    req.write_text(json.dumps(dict(lm_model=MODELS[1], synth_model=MODELS[2], caption=caption,
                                   lyrics="[Instrumental]", duration=int(duration), bpm=int(bpm or d_bpm),
                                   keyscale=key or d_key, timesignature="4", inference_steps=8,
                                   guidance_scale=1.0, shift=3.0), indent=2))
    md = str(models_dir())
    prog(0.05, "Writing the melody (step 1 of 2)…")
    subprocess.run([str(lm), "--models", md, "--request", str(req)], cwd=work, check=True, capture_output=True)
    prog(0.5, "Playing the instruments (step 2 of 2)…")
    subprocess.run([str(synth), "--models", md, "--request", str(work / f"{stem}0.json")], cwd=work,
                   check=True, capture_output=True)
    made = work / f"{stem}00.mp3"
    if not made.exists():
        cands = sorted(work.glob(f"{stem}0*.mp3")) or sorted(work.glob(f"{stem}*.wav"))
        if not cands:
            raise RuntimeError("The AI didn't produce a song; try again.")
        made = cands[0]
    dst = out_dir / f"ai-song-{n}-{mood}{made.suffix}"
    shutil.move(str(made), dst)
    for f in work.glob(f"{stem}*"):
        f.unlink(missing_ok=True)
    prog(1.0, "Song ready")
    return dst
