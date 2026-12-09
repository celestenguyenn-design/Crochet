"""Reel Studio web server: run `python -m studio` (or the Start Reel Studio launcher) and open
http://127.0.0.1:8765 in your browser. It only listens on this computer unless you start it with
--lan (then your phone on the same Wi-Fi can open it too)."""
import json
import shutil
import threading
import time
import traceback
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import analyze, assistant, engine
from .project import PACES, apply_ops, auto_edit, new_project

ROOT = engine.ROOT
WEB = ROOT / "web"
DATA = ROOT / "projects"           # gitignored: your clips and renders stay on your computer
DATA.mkdir(exist_ok=True)
app = FastAPI(title="Reel Studio")
JOBS = {}
LOCKS = {}


def pdir(pid):
    d = DATA / pid
    if not (d / "project.json").exists():
        raise HTTPException(404, "No such project")
    return d


def load(pid):
    return json.loads((pdir(pid) / "project.json").read_text())


def save(p):
    d = DATA / p["id"]
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "project.json.tmp"
    tmp.write_text(json.dumps(p, indent=1))
    tmp.replace(d / "project.json")
    return p


def songs(pid=None):
    out = []
    skip = {"leaf-pop", "sparkle-reveal"}
    for f in sorted(engine.SOUNDS.glob("*")):
        if f.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg") and not any(
                f.stem.endswith(x) for x in ("-pop", "-reveal")) and f.stem not in skip:
            out.append(dict(file=f.name, name=f.stem.replace("-", " "), source="library"))
    if pid:
        for f in sorted((DATA / pid / "music").glob("*")):
            out.append(dict(file=f.name, name=f.stem, source="yours"))
    return out


def job(kind, fn):
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = dict(id=jid, kind=kind, progress=0.0, message="Queued", done=False, error=None, result=None)

    def prog(f, m):
        JOBS[jid].update(progress=round(f, 3), message=m)

    def run():
        try:
            JOBS[jid]["result"] = fn(prog)
        except Exception as e:
            traceback.print_exc()
            JOBS[jid]["error"] = str(e)
        JOBS[jid]["done"] = True
        JOBS[jid]["progress"] = 1.0
    threading.Thread(target=run, daemon=True).start()
    return JOBS[jid]


# ---------------------------------------------------------------- meta


@app.get("/api/meta")
def meta():
    flavors = {k: {kk: vv for kk, vv in v.items()} for k, v in engine.FLAVORS.items()}
    return dict(flavors=flavors, ramps=engine.RAMP_LABELS, sfx=list(engine.SFX_THEMES), paces=list(PACES),
                fonts=assistant.FONTS, songs=songs(), ai=assistant.ollama_status())


@app.get("/fonts/{name}")
def font(name: str):
    f = engine.BUILDER / "fonts" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


@app.get("/sounds/{name}")
def sound(name: str):
    f = engine.SOUNDS / Path(name).name
    if not f.exists() and (name.endswith("-pop.wav") or name.endswith("-reveal.wav")):
        theme = next((t for t, v in engine.SFX_THEMES.items() if name in v[:2]), None)
        if theme:
            engine.ensure_sfx(theme)
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


# ---------------------------------------------------------------- projects


@app.get("/api/projects")
def projects():
    out = []
    for f in sorted(DATA.glob("*/project.json"), key=lambda f: -f.stat().st_mtime):
        p = json.loads(f.read_text())
        thumb = p["media"][-1]["thumb"] if p["media"] else None
        out.append(dict(id=p["id"], name=p["name"], updated=f.stat().st_mtime, shots=len(p["shots"]),
                        thumb=thumb, length=round(sum(s["dur"] for s in p["shots"]), 1)))
    return out


@app.post("/api/projects")
async def create(req: Request):
    body = await req.json()
    p = new_project(body.get("name"))
    save(p)
    (DATA / p["id"] / "media").mkdir(exist_ok=True)
    return p


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    return load(pid)


@app.put("/api/projects/{pid}")
async def put_project(pid: str, req: Request):
    p = await req.json()
    p["id"] = pid
    pdir(pid)
    return save(p)


@app.delete("/api/projects/{pid}")
def delete_project(pid: str):
    shutil.rmtree(pdir(pid))
    return dict(ok=True)


@app.post("/api/projects/{pid}/upload")
async def upload(pid: str, files: list[UploadFile] = File(...)):
    """Copy files in, then make proxies and pick highlights in the background."""
    d = pdir(pid)
    (d / "media").mkdir(exist_ok=True)
    saved = []
    for uf in files:
        name = Path(uf.filename or "clip").name
        if not engine.kind_of(name):
            continue
        dst = d / "media" / name
        with open(dst, "wb") as out:
            while chunk := await uf.read(1 << 22):
                out.write(chunk)
        saved.append(dst)
    return import_job(pid, saved)


@app.post("/api/projects/{pid}/import-folder")
async def import_folder(pid: str, req: Request):
    """Use files straight from a folder on this computer (no copy)."""
    body = await req.json()
    folder = Path(body.get("folder", "")).expanduser()
    if not folder.is_dir():
        raise HTTPException(400, f"Folder not found: {folder}")
    d = pdir(pid)
    (d / "media").mkdir(exist_ok=True)
    linked = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and engine.kind_of(f):
            dst = d / "media" / f.name
            if not dst.exists():
                try:
                    dst.symlink_to(f)
                except OSError:  # Windows without symlink rights: copy instead
                    shutil.copy2(f, dst)
            linked.append(dst)
    return import_job(pid, linked)


def import_job(pid, paths):
    def work(prog):
        lock = LOCKS.setdefault(pid, threading.Lock())
        entries = []
        for i, f in enumerate(paths):
            prog(i / max(1, len(paths)), f"Preparing {f.name} ({i + 1}/{len(paths)})")
            entries.append(analyze.import_media(f, DATA / pid))
        with lock:
            p = load(pid)
            have = {m["name"]: k for k, m in enumerate(p["media"])}
            for e in entries:
                if e["name"] in have:
                    p["media"][have[e["name"]]] = e
                else:
                    p["media"].append(e)
            if not p["shots"] and p["media"]:
                auto_edit(p)
            p["version"] = p.get("version", 0) + 1
            save(p)
        return dict(added=[e["name"] for e in entries])
    return job("import", work)


@app.get("/api/projects/{pid}/proxy/{name}")
def proxy(pid: str, name: str):
    f = pdir(pid) / "proxies" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


@app.get("/api/projects/{pid}/thumb/{name}")
def thumb(pid: str, name: str):
    f = pdir(pid) / "thumbs" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, headers={"Cache-Control": "max-age=3600"})


@app.post("/api/projects/{pid}/music")
async def upload_music(pid: str, file: UploadFile = File(...)):
    d = pdir(pid) / "music"
    d.mkdir(exist_ok=True)
    dst = d / Path(file.filename or "song.mp3").name
    with open(dst, "wb") as out:
        out.write(await file.read())
    return dict(file=dst.name, bpm=engine.song_bpm(dst))


@app.get("/api/projects/{pid}/music/{name}")
def get_music(pid: str, name: str):
    for f in (DATA / pid / "music" / Path(name).name, engine.SOUNDS / Path(name).name):
        if f.exists():
            return FileResponse(f)
    raise HTTPException(404)


@app.post("/api/projects/{pid}/beat-sync")
def beat_sync(pid: str):
    """Find the song's tempo and the downbeat to start on."""
    p = load(pid)
    f = engine.music_path(p, DATA / pid)
    if not f:
        raise HTTPException(400, "Pick a song first")
    bpm = engine.song_bpm(f)
    ops = [dict(op="set_bpm", bpm=bpm)] if bpm else []
    q, _ = apply_ops(p, ops)
    total = sum(s["dur"] for s in q["shots"])
    q["music"]["resolved"] = engine.auto_offset(f, q["bpm"], total, q["music"].get("near", 0))
    return save(q)


@app.post("/api/projects/{pid}/ops")
async def ops(pid: str, req: Request):
    body = await req.json()
    q, notes = apply_ops(load(pid), body.get("ops", []))
    save(q)
    return dict(project=q, notes=notes)


@app.post("/api/projects/{pid}/chat")
async def chat(pid: str, req: Request):
    body = await req.json()
    p = load(pid)
    reply, q, ops_, eng = assistant.chat(p, body.get("message", ""), body.get("history"),
                                         [s["file"] for s in songs(pid)])
    save(q)
    return dict(reply=reply, project=q, ops=ops_, engine=eng)


@app.post("/api/projects/{pid}/render")
def render(pid: str):
    p = load(pid)
    d = DATA / pid
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = d / "renders" / stamp
    safe = "".join(ch if ch.isalnum() else "-" for ch in p["name"].lower()).strip("-") or "reel"

    def work(prog):
        files = engine.render(p, d / "media", out, prog, project_dir=d, name=safe)
        if p["music"].get("resolved") is not None:  # remember the beat-synced start
            with LOCKS.setdefault(pid, threading.Lock()):
                q = load(pid)
                q["music"]["resolved"] = p["music"]["resolved"]
                save(q)
        return dict(files=[f"{stamp}/{f.name}" for f in files])
    return job("render", work)


@app.get("/api/projects/{pid}/renders")
def renders(pid: str):
    d = pdir(pid) / "renders"
    out = []
    for f in sorted(d.glob("*/*.mp4"), reverse=True) if d.exists() else []:
        out.append(dict(file=f"{f.parent.name}/{f.name}", size=f.stat().st_size, when=f.parent.name))
    return out


@app.get("/api/projects/{pid}/renders/{stamp}/{name}")
def get_render(pid: str, stamp: str, name: str, download: int = 0):
    f = pdir(pid) / "renders" / Path(stamp).name / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, filename=f.name if download else None)


@app.get("/api/jobs/{jid}")
def job_status(jid: str):
    if jid not in JOBS:
        raise HTTPException(404)
    return JOBS[jid]


@app.exception_handler(ValueError)
def value_error(_, e):
    return JSONResponse(dict(detail=str(e)), status_code=400)


@app.get("/")
def index():
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/web", StaticFiles(directory=WEB), name="web")
