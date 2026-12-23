"""Reel Studio web server: run `python -m studio` (or the Start Reel Studio launcher) and open
http://127.0.0.1:8765 in your browser. It only listens on this computer unless you start it with
--lan (then your phone on the same Wi-Fi can open it too)."""
import io
import json
import os
import shutil
import threading
import time
import traceback
import urllib.error
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import aivideo, cc as wordcaps, analyze, assistant, engine, music_gen, narrator, speech, trends, update, variations, writer
from .project import PACES, apply_ops, auto_edit, film_order, new_project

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
    return json.loads((pdir(pid) / "project.json").read_text(encoding="utf-8"))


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
    from . import sfxlib
    return dict(flavors=flavors, ramps=engine.RAMP_LABELS, sfx=list(engine.SFX_THEMES), paces=list(PACES),
                library=sfxlib.listing(),
                fonts=assistant.FONTS, songs=songs(), ai=assistant.ollama_status(), speech=speech.available(),
                music_ai=music_gen.status())


# ---------------------------------------------------------------- self-update

UPD = {"t": 0, "r": None}


def _updates_off():
    return bool(os.environ.get("REEL_STUDIO_NO_UPDATE"))


@app.get("/api/update")
def update_status(refresh: bool = False):
    st = update.load_state()
    out = dict(disabled=_updates_off(), current=st.get("current"), news=[], available=False,
               just_updated=None, can_restart=bool(os.environ.get("REEL_STUDIO_LAUNCHER")))
    if st.get("news") and not st.get("news_shown"):
        out["just_updated"] = st["news"]
        st["news_shown"] = True
        update._save_state(st)
    if out["disabled"]:
        return out
    if refresh or time.time() - UPD["t"] > 600 or UPD["r"] is None:      # every 10 min (GitHub allows 60 checks an hour)
        try:
            UPD["r"] = update.check()
        except Exception as e:
            UPD["r"] = dict(available=False, error=type(e).__name__)
        UPD["t"] = time.time()
    out.update({k: v for k, v in UPD["r"].items() if k != "current"})
    return out


@app.post("/api/update")
def update_now():
    if _updates_off():
        raise HTTPException(400, "Updates are off for this copy")

    def run(prog):
        prog(0.2, "Downloading the new version…")
        r = update.apply(log=lambda m: None)
        UPD["r"] = None
        if r["updated"] and os.environ.get("REEL_STUDIO_LAUNCHER"):
            prog(0.95, "Restarting…")
            threading.Timer(1.5, lambda: os._exit(3)).start()   # the launcher starts the new version
            r["restarting"] = True
        return r
    return job("update", run)


@app.get("/fonts/{name}")
def font(name: str):
    f = engine.BUILDER / "fonts" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


@app.get("/sounds/{name}")
def sound(name: str):
    from . import sfxlib
    f = engine.SOUNDS / Path(name).name
    if not f.exists():                      # the sound library (typing, ding, shutter…): made on first use
        f = sfxlib.by_file(Path(name).name) or f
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
                        thumb=thumb, length=round(sum(s["dur"] for s in p["shots"]), 1), draft=bool(p.get("draft")),
                        clips=sum(1 for m in p["media"] if not writer.ai_made(m))))
    return out


@app.post("/api/projects")
async def create(req: Request):
    body = await req.json()
    p = new_project(body.get("name"))
    try:  # every reel gets its own flavor and sound effects: start with ones you haven't used lately
        p["flavor"], p["sfx"]["theme"] = variations.fresh_look(DATA)
    except Exception:
        pass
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


# ---------------------------------------------------------------- AI tools (captions, photos to video, backgrounds)


def _face_point(pid, m):
    """Where to zoom on a talking clip: a bit below the top of the person (their face)."""
    try:
        from . import depth
        from PIL import Image
        im = Image.open(DATA / pid / "thumbs" / m["thumb"]) if m.get("thumb") else None
        if im is None:
            return None
        st = depth.subject_top(depth.fast_mask(im))
        if not st:
            return None
        top, bottom, cx = st
        return (round(float(cx), 3), round(float(top + 0.2 * (bottom - top)), 3))
    except Exception:
        traceback.print_exc()
        return None


@app.get("/api/projects/{pid}/opener")
def get_opener(pid: str):
    from . import checkup, depth, opener
    p = load(pid)
    hooks = [h["text"] for h in ((p.get("copy") or {}).get("hooks") or [])]
    if len(hooks) < 3:
        hooks += [h["text"] for h in writer.template_hooks(p, 5, p.get("topic") or "", None)]
    seen, uniq = set(), []
    import re as _re
    for h in hooks:
        k = writer.no_emoji(h).lower().strip()
        if p.get("talk") and _re.search(writer.PROCESS_WORDS + r"|\d", k):     # talking reels aren't speedruns
            continue
        if k and k not in seen:
            seen.add(k)
            uniq.append(h)
    ck = [c for c in checkup.checks(p, DATA / pid / "stickers") if c["id"] in checkup.FIRST3]
    return dict(state=opener.state(p), hooks=uniq[:6], depth=depth.ready(), checks=ck,
                score=sum(c["ok"] for c in ck), out_of=len(ck))


@app.post("/api/projects/{pid}/opener")
async def set_opener(pid: str, req: Request):
    from . import opener
    body = await req.json()
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        opener.apply(p, body)
        p["version"] = p.get("version", 0) + 1
        save(p)
    return p


@app.get("/api/projects/{pid}/peek")
def peek(pid: str, t: float = 0.8):
    """One exported frame (with depth text and everything), for previews the browser can't draw itself."""
    p = load(pid)
    d = DATA / pid
    img = engine.still(p, d / "media", t).convert("RGBA")
    from . import depth
    hook = next((c for c in p["captions"] if c.get("behind") and c["start"] <= t < c["end"]), None)
    if hook:
        dd = depth.Depth(engine.Look(p.get("flavor", "classic"), engine.BUILDER, p.get("style") or {}).fontpath,
                         (p.get("style") or {}).get("fill") or "#ffffff")
        base = img.copy()
        dd.draw(img, base, depth.fast_mask(base), dict(hook, start=t - 1), t)
    buf = io.BytesIO()
    img.convert("RGB").resize((540, 960)).save(buf, "JPEG", quality=85)
    return Response(buf.getvalue(), media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/projects/{pid}/talk")
def talk_edit(pid: str):
    """Edit the talking clips like a creator: pauses and ums cut, jump zooms, word captions."""
    from . import talk
    p = load(pid)
    if not speech.available():
        raise HTTPException(400, "Speech captions aren't installed.")

    def work(prog):
        d = DATA / pid
        vids = [m for m in p["media"] if m.get("kind") == "video" and not writer.ai_made(m)]
        talking = []
        for n, m in enumerate(vids):
            prog(0.05 + 0.6 * n / max(1, len(vids)), f"Listening to clip {n + 1} of {len(vids)}…")
            ws = talk.words_of(d / "media", d / "transcripts", m)
            if talk.is_talking(m, ws):
                talking.append((m, ws))
        if not talking:
            raise ValueError("I couldn't hear anyone talking in these clips. Talking clips need clear speech.")
        with LOCKS.setdefault(pid, threading.Lock()):
            q = load(pid)
            prog(0.7, "Cutting out the pauses…")
            talk.edit(q, d / "media", d / "transcripts", talking, {m["name"]: _face_point(pid, m) for m, _ in talking})
            prog(0.85, "Putting your words on screen…")
            speech.auto_captions(q, d / "media", d / "transcripts")
            q["cc"] = q.get("cc") or dict(wordcaps.DEFAULT)
            q["version"] = q.get("version", 0) + 1
            save(q)
        prog(1.0, "Done")
        return dict(project=load(pid), count=len(talking))
    return job("talk", work)


@app.get("/api/templates")
def list_templates():
    from . import templates
    return templates.public()


@app.get("/api/ai/status")
def ai_status():
    return dict(cutout=aivideo.status(), speech=speech.available(), voice=narrator.status(),
                cc_styles=wordcaps.STYLES, cc_colors=wordcaps.COLORS, cc_default=wordcaps.DEFAULT)


@app.post("/api/ai/setup")
def ai_setup():
    return job("ai-setup", lambda prog: aivideo.setup(prog))


@app.put("/api/projects/{pid}/cc")
async def set_cc(pid: str, req: Request):
    body = await req.json()
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        cc = dict(wordcaps.DEFAULT, **(p.get("cc") or {}))
        for k in ("style", "color", "upper", "emoji"):
            if k in body:
                cc[k] = body[k]
        if cc["style"] not in wordcaps.STYLES:
            cc["style"] = "karaoke"
        p["cc"] = cc
        if body.get("words_for_all"):        # give typed captions word timing too, so they get the style
            for c in p["captions"]:
                if c.get("text") and not c.get("words") and c.get("pos") in ("middle", None):
                    c["words"] = wordcaps.words_for(c["start"], c["end"], c["text"])
        wordcaps.tag_emoji([c for c in p["captions"] if c.get("words")])
        p["version"] = p.get("version", 0) + 1
        save(p)
    return p


def _photo_shots(p, indexes):
    out = []
    for i, s in enumerate(p["shots"]):
        if indexes is not None and i not in indexes:
            continue
        orig = s.get("orig") or (s["media"] if s["kind"] == "photo" else None)
        if orig:
            out.append((i, orig))
    return out


def _swap_media(pid, i, entry, kind, extra):
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        if entry["name"] not in {m["name"] for m in p["media"]}:
            p["media"].append(entry)
        s = p["shots"][i]
        s.setdefault("orig", s["media"] if s["kind"] == "photo" else s.get("orig"))
        s.update(media=entry["name"], kind=kind, **extra)
        p["version"] = p.get("version", 0) + 1
        save(p)


@app.post("/api/projects/{pid}/ai/alive")
async def ai_alive(pid: str, req: Request):
    """Photos become short moving clips: the piece floats forward over its own background."""
    body = await req.json()
    idx = body.get("indexes")
    motion = body.get("motion") or "float"
    p = load(pid)
    todo = _photo_shots(p, set(idx) if idx is not None else None)
    if not todo:
        raise HTTPException(400, "There are no photo steps to bring to life.")

    def work(prog):
        d = DATA / pid
        skipped = 0
        for n, (i, orig) in enumerate(todo):
            cur = load(pid)["shots"][i]
            base = cur.get("base") or (cur["media"] if cur["kind"] == "photo" else orig)   # keeps a studio background
            secs = max(4.0, float(cur["dur"]) + 0.6)
            out = d / "media" / f"alive-{motion}-{Path(base).stem}.mp4"
            if not out.exists():
                try:
                    aivideo.bring_to_life(d / "media" / base, out, secs, motion,
                                          lambda f, m: prog((n + f * 0.9) / len(todo), f"Photo {n + 1} of {len(todo)}: {m}"))
                except aivideo.NoSubject:
                    skipped += 1
                    continue
            entry = analyze.import_media(out, d)
            _swap_media(pid, i, entry, "video", dict(**{"in": 0.0, "out": round(min(entry["duration"] - 0.05, float(cur["dur"])), 3)},
                                                    zoom=[1.0, 1.0], ramp="none", alive=motion, base=base))
        prog(1.0, "Done")
        return dict(project=load(pid), count=len(todo) - skipped, skipped=skipped)
    return job("ai-alive", work)


@app.post("/api/projects/{pid}/ai/backdrop")
async def ai_backdrop(pid: str, req: Request):
    """The piece cut out and put on a studio background (photos)."""
    body = await req.json()
    kind = body.get("kind") or "blush"
    if kind not in aivideo.BACKDROPS:
        raise HTTPException(400, "Unknown background")
    idx = body.get("indexes")
    p = load(pid)
    todo = _photo_shots(p, set(idx) if idx is not None else None)
    if not todo:
        raise HTTPException(400, "Backgrounds work on photo steps: there are none here.")

    def work(prog):
        d = DATA / pid
        for n, (i, orig) in enumerate(todo):
            prog(n / len(todo), f"Photo {n + 1} of {len(todo)}: cutting out the piece…")
            out = d / "media" / f"studio-{kind}-{Path(orig).stem}.jpg"
            if not out.exists():
                aivideo.studio_photo(d / "media" / orig, out, kind)
            entry = analyze.import_media(out, d)
            cur = load(pid)["shots"][i]
            extra = dict(backdrop=kind)
            if cur.get("alive"):          # it was moving: make the studio version move too
                live = d / "media" / f"alive-{cur['alive']}-{out.stem}.mp4"
                if not live.exists():
                    try:
                        aivideo.bring_to_life(out, live, max(4.0, float(cur["dur"]) + 0.6), cur["alive"],
                                              lambda f, m: prog((n + 0.3 + 0.6 * f) / len(todo), f"Photo {n + 1}: {m}"))
                    except aivideo.NoSubject:
                        _swap_media(pid, i, entry, "photo", extra)
                        continue
                entry2 = analyze.import_media(live, d)
                _swap_media(pid, i, entry, "photo", {})
                _swap_media(pid, i, entry2, "video", dict(**{"in": 0.0, "out": round(min(entry2["duration"] - 0.05, float(cur["dur"])), 3)},
                                                          zoom=[1.0, 1.0], base=out.name, **extra))
            else:
                _swap_media(pid, i, entry, "photo", extra)
        prog(1.0, "Done")
        return dict(project=load(pid), count=len(todo))
    return job("ai-backdrop", work)


@app.post("/api/projects/{pid}/ai/original")
async def ai_original(pid: str, req: Request):
    """Undo the AI photo tools on some steps: back to the original photo."""
    body = await req.json()
    idx = body.get("indexes")
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        for i, s in enumerate(p["shots"]):
            if (idx is None or i in idx) and s.get("orig"):
                s.update(media=s["orig"], kind="photo", zoom=[1.0, 1.08])
                for k in ("alive", "backdrop", "base", "in", "out"):
                    s.pop(k, None)
                s["in"], s["out"] = 0, 0
        p["version"] = p.get("version", 0) + 1
        save(p)
    return p


@app.get("/api/library")
def library():
    """Every finished reel (the newest export of each project), newest first: the 'My reels' shelf."""
    out = []
    for d in DATA.iterdir():
        f = d / "project.json"
        rd = d / "renders"
        if not f.exists() or not rd.exists():
            continue
        done = lambda s: [v.name for v in s.glob("*.mp4") if not v.name.startswith("_")]   # "_video.mp4" = still exporting
        try:
            stamps = sorted([s for s in rd.iterdir() if s.is_dir() and done(s)], key=lambda s: s.stat().st_mtime)
        except OSError:
            continue
        if not stamps:
            continue
        last = stamps[-1]
        vids = sorted(done(last))
        main = next((v for v in vids if v.endswith("-music.mp4")), None) or next((v for v in vids if "sfx-only" not in v), vids[0])
        plain = next((v for v in vids if v.endswith("-sfx-only.mp4")), None)
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        cover = (p.get("cover") or {}).get("file")
        thumb = next((m.get("thumb") for m in reversed(p.get("media") or []) if m.get("thumb")), None)
        try:
            size = (last / main).stat().st_size
        except OSError:
            continue
        out.append(dict(pid=d.name, name=p.get("name") or "My reel", stamp=last.name, made=last.stat().st_mtime,
                        main=f"{last.name}/{main}", plain=f"{last.name}/{plain}" if plain else None,
                        cover=cover, thumb=thumb, length=round(sum(s.get("dur", 0) for s in p.get("shots", [])), 1),
                        older=len(stamps) - 1, copy=p.get("copy"), size=size))
    out.sort(key=lambda x: -x["made"])
    return out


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


# ---------------------------------------------------------------- my clips (reuse clips you already sent)


def _own_clip(m):
    return m.get("kind") in ("video", "photo") and not writer.ai_made(m) and m.get("proxy") and m.get("thumb")


@app.get("/api/clips")
def my_clips():
    """Every clip and photo you've already brought in (from your phone or your computer), newest first.
    One entry per file, even when several reels use it."""
    seen, out = set(), []
    for f in sorted(DATA.glob("*/project.json"), key=lambda f: -f.stat().st_mtime):
        try:
            p = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        for m in p.get("media", []):
            src = f.parent / "media" / m["name"]
            if not _own_clip(m) or not src.exists():
                continue
            st = src.stat()
            key = (m["name"], st.st_size)
            if key in seen:
                continue
            seen.add(key)
            out.append(dict(pid=p["id"], name=m["name"], kind=m["kind"], duration=m.get("duration", 0), size=st.st_size,
                            added=st.st_mtime, reel=p.get("name", ""), thumb=m["thumb"], proxy=m["proxy"]))
    out.sort(key=lambda c: -c["added"])
    return out


def _link_or_copy(src, dst):
    if dst.exists() or not src.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)        # same file on disk: no extra space
    except OSError:
        shutil.copy2(src, dst)


@app.post("/api/projects/{pid}/import-library")
async def import_library(pid: str, req: Request):
    """Bring clips you already sent into this reel, without uploading or processing them again."""
    body = await req.json()
    d = pdir(pid)
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        have = {m["name"] for m in p["media"]}
        for it in body.get("items") or []:
            name = Path(str(it.get("name", ""))).name
            try:
                sd = pdir(str(it.get("pid", "")))
                sm = next(m for m in load(str(it["pid"]))["media"] if m["name"] == name)
            except (HTTPException, StopIteration, KeyError):
                continue
            if name in have or not _own_clip(sm):
                continue
            _link_or_copy(sd / "media" / name, d / "media" / name)
            _link_or_copy(sd / "proxies" / sm["proxy"], d / "proxies" / sm["proxy"])
            _link_or_copy(sd / "thumbs" / sm["thumb"], d / "thumbs" / sm["thumb"])
            p["media"].append({k: v for k, v in sm.items() if k not in ("keep", "skip")})
            have.add(name)
        p["media"].sort(key=lambda m: m["name"])
        if not p["shots"] and p["media"]:
            auto_edit(p)
        p["version"] = p.get("version", 0) + 1
        return save(p)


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


@app.post("/api/projects/{pid}/final-check")
async def final_check(pid: str, req: Request):
    """Make the video, watch it, fix what's wrong, make it again and watch it again (up to 3 passes),
    so what you're shown has already been checked twice."""
    from . import qa
    try:
        body = await req.json()
    except Exception:
        body = {}
    d = DATA / pid
    safe_name = lambda p: "".join(ch if ch.isalnum() else "-" for ch in p["name"].lower()).strip("-") or "reel"

    def work(prog):
        import shutil
        p = load(pid)
        craft = _craft(p, body.get("topic") or "")
        rounds, fixed, last = int(body.get("rounds") or 3), [], []
        drafts = d / "_check"            # not in renders/, so it never shows up as an export
        # watch quick drafts (fast to make), fix, watch again; then make the real video once
        for r in range(rounds):
            lo, hi = 0.62 * r / rounds, 0.62 * (r + 1) / rounds
            msg = "Making a quick version to watch" if r == 0 else f"Making it again with the fixes (pass {r + 1})"
            shutil.rmtree(drafts, ignore_errors=True)
            files = engine.render(p, d / "media", drafts, lambda f, m: prog(lo + (hi - lo) * 0.75 * f, f"{msg}… {m}"),
                                  project_dir=d, name="check", draft=True)
            prog(lo + (hi - lo) * 0.8, f"Watching it, step by step (pass {r + 1})…")
            last = qa.inspect(p, files[0], d, craft)
            fixable = [x for x in last if x.get("fix")]
            if not fixable or r == rounds - 1:
                break
            prog(lo + (hi - lo) * 0.92, f"Fixing {len(fixable)} thing{'s' if len(fixable) > 1 else ''} I found…")
            p, notes = qa.fix(p, fixable)
            fixed += [dict(label=x["label"], detail=x["detail"]) for x in fixable
                      if dict(label=x["label"], detail=x["detail"]) not in fixed]
        shutil.rmtree(drafts, ignore_errors=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        files = engine.render(p, d / "media", d / "renders" / stamp,
                              lambda f, m: prog(0.62 + 0.38 * f, f"Checked: making the final video… {m}"),
                              project_dir=d, name=safe_name(p))
        with LOCKS.setdefault(pid, threading.Lock()):
            q = load(pid)
            for k in ("shots", "captions", "music"):
                q[k] = p[k]
            save(q)
        return dict(files=[f"{stamp}/{f.name}" for f in files], passes=r + 1, checked=qa.CHECKED, fixed=fixed,
                    ideas=(p.get("_ideas") or {}).get("notes") or [],
                    left=[dict(label=x["label"], detail=x["detail"]) for x in last])
    return job("final-check", work)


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


# ---------------------------------------------------------------- favorite looks

LOOK_KEYS = ("flavor", "style", "sfx", "clay_audio", "pace", "handle")


def looks_file():
    return DATA / "_looks.json"


def all_looks():
    f = looks_file()
    return json.loads(f.read_text()) if f.exists() else []


@app.get("/api/looks")
def get_looks():
    return all_looks()


@app.post("/api/projects/{pid}/looks")
async def save_look(pid: str, req: Request):
    body = await req.json()
    p = load(pid)
    look = dict(id=uuid.uuid4().hex[:8], name=body.get("name") or "My look", saved=time.time(),
                **{k: p.get(k) for k in LOOK_KEYS})
    if body.get("with_music"):
        look["music"] = {k: p["music"].get(k) for k in ("file", "volume")}
    looks = [l for l in all_looks() if l["name"] != look["name"]] + [look]
    looks_file().write_text(json.dumps(looks, indent=1))
    return looks


@app.delete("/api/looks/{lid}")
def delete_look(lid: str):
    looks = [l for l in all_looks() if l["id"] != lid]
    looks_file().write_text(json.dumps(looks, indent=1))
    return looks


@app.post("/api/projects/{pid}/looks/{lid}/apply")
def apply_look(pid: str, lid: str):
    look = next((l for l in all_looks() if l["id"] == lid), None)
    if not look:
        raise HTTPException(404, "No such look")
    p = load(pid)
    for k in LOOK_KEYS:
        if look.get(k) is not None:
            p[k] = json.loads(json.dumps(look[k]))
    if look.get("music"):
        p["music"].update(look["music"])
        p["music"]["resolved"] = None
    for c in p["captions"]:
        if c.get("pos") == "bottom2" and look.get("handle"):
            c["text"] = look["handle"]
    p["version"] = p.get("version", 0) + 1
    return save(p)


# ---------------------------------------------------------------- voiceover + auto captions


@app.post("/api/projects/{pid}/voiceover")
async def voiceover(pid: str, file: UploadFile = File(...)):
    d = pdir(pid) / "voiceover"
    d.mkdir(exist_ok=True)
    raw = d / ("raw-" + Path(file.filename or "voice.webm").name)
    raw.write_bytes(await file.read())
    out = d / f"voice-{int(time.time())}.wav"
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(raw), "-ac", "1", "-ar", "48000",
                    "-af", "highpass=f=70,afftdn=nf=-25", str(out)], check=True)
    raw.unlink(missing_ok=True)
    p = load(pid)
    p["voiceover"] = dict(file=out.name, start=0.0, volume=1.0, seconds=round(engine.probe(out)["duration"], 2))
    p["version"] = p.get("version", 0) + 1
    return save(p)


@app.delete("/api/projects/{pid}/voiceover")
def remove_voiceover(pid: str):
    p = load(pid)
    p["voiceover"] = None
    return save(p)


@app.get("/api/projects/{pid}/voiceover/{name}")
def get_voiceover(pid: str, name: str):
    f = pdir(pid) / "voiceover" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


@app.post("/api/projects/{pid}/captions/auto")
def auto_captions(pid: str):
    if not speech.available():
        raise HTTPException(400, "Speech-to-text isn't installed: restart Reel Studio with the start file to finish setup.")

    def work(prog):
        with LOCKS.setdefault(pid, threading.Lock()):
            p = load(pid)
            d = DATA / pid
            n = speech.auto_captions(p, d / "media", d / "transcripts", engine.voiceover_path(p, d), prog)
            p["version"] = p.get("version", 0) + 1
            save(p)
        return dict(count=n)
    return job("captions", work)


# ---------------------------------------------------------------- AI music


@app.get("/api/music-ai")
def music_ai_status():
    return music_gen.status()


@app.post("/api/music-ai/setup")
def music_ai_setup():
    return job("music-setup", music_gen.setup)


@app.post("/api/projects/{pid}/music-ai")
async def music_ai_make(pid: str, req: Request):
    body = await req.json()
    p = load(pid)
    total = sum(s["dur"] for s in p["shots"]) or 30

    def work(prog):
        f = music_gen.generate(DATA / pid / "music", body.get("mood", "cute"), int(body.get("duration") or total + 8),
                               body.get("bpm"), None, body.get("extra", ""), prog)
        with LOCKS.setdefault(pid, threading.Lock()):
            q = load(pid)
            q["music"].update(file=f.name, offset="auto", near=2.0, resolved=None)
            bpm = engine.song_bpm(f)
            if bpm:
                q, _ = apply_ops(q, [dict(op="set_bpm", bpm=bpm)])
            t = sum(s["dur"] for s in q["shots"])
            q["music"]["resolved"] = engine.auto_offset(f, q["bpm"], t, 2.0)
            save(q)
        return dict(file=f.name)
    return job("music", work)


@app.get("/api/projects/{pid}/songs")
def project_songs(pid: str):
    return songs(pid)


# ---------------------------------------------------------------- trends


@app.get("/api/trends")
def get_trends(refresh: int = 0):
    try:
        yt = trends.youtube_trending(DATA, bool(refresh))
    except Exception as e:
        yt = dict(items=[], error=str(e))
    return dict(youtube=yt, links=trends.LINKS, ig_tip=trends.IG_TIP,
                formats={k: dict(name=v["name"], why=v["why"]) for k, v in trends.FORMATS.items()},
                keywords=trends.load_settings(DATA)["keywords"],
                has_key=bool(trends.load_settings(DATA).get("youtube_key")))


@app.post("/api/settings")
async def set_settings(req: Request):
    body = await req.json()
    s = trends.load_settings(DATA)
    if body.get("youtube_key") is not None:
        s["youtube_key"] = body["youtube_key"].strip()
    if body.get("keywords"):
        s["keywords"] = [k.strip() for k in body["keywords"] if k.strip()][:6]
    trends.save_settings(DATA, s)
    return dict(ok=True)


@app.post("/api/projects/{pid}/format/{key}")
def apply_format(pid: str, key: str):
    if key not in trends.FORMATS:
        raise HTTPException(404, "No such format")
    q, notes = apply_ops(load(pid), trends.FORMATS[key]["ops"])
    save(q)
    return dict(project=q, notes=notes)


@app.post("/api/projects/{pid}/reference")
async def reference(pid: str, file: UploadFile = File(...)):
    d = pdir(pid) / "reference"
    d.mkdir(exist_ok=True)
    f = d / Path(file.filename or "reference.mp4").name
    with open(f, "wb") as out:
        while chunk := await file.read(1 << 22):
            out.write(chunk)
    return job("reference", lambda prog: trends.analyze_reference(f, DATA / pid / "transcripts", prog))


@app.post("/api/projects/{pid}/reference/apply")
async def reference_apply(pid: str, req: Request):
    ref = await req.json()
    p = load(pid)
    q, notes = apply_ops(p, trends.format_ops(p, ref))
    save(q)
    return dict(project=q, notes=notes)


# ---------------------------------------------------------------- AI voice narrator


@app.get("/api/narrator")
def narrator_status():
    return narrator.status()


@app.get("/api/vision")
def vision_status():
    from . import claude, vision
    return dict(vision.status(), claude=claude.status()["ready"])


@app.post("/api/vision/setup")
def vision_setup():
    from . import vision
    return job("vision-setup", vision.setup)


@app.post("/api/narrator/setup")
def narrator_setup():
    return job("voice-setup", narrator.setup)


@app.get("/api/narrator/sample/{voice}")
def narrator_sample(voice: str):
    if voice not in narrator.VOICES:
        raise HTTPException(404)
    d = narrator.DIR / "samples"
    tag = "kokoro" if narrator.status()["ready"] else "windows"
    f = d / f"{voice}-{tag}.wav"
    if not f.exists():
        w, _, _, _ = narrator.narrate("Hi! I made this tiny clay friend just for you.", voice, 1.0, None, d)
        w.replace(f)
        Path(str(w) + ".json").unlink(missing_ok=True)
    return FileResponse(f)


@app.post("/api/projects/{pid}/narrate")
async def narrate(pid: str, req: Request):
    body = await req.json()
    p = load(pid)
    fit = sum(s["dur"] for s in p["shots"]) - 0.6 if body.get("fit", True) and p["shots"] else None

    def work(prog):
        wav, caps, secs, speed = narrator.narrate(body.get("script", ""), body.get("voice", "heart"),
                                                  float(body.get("speed", 1.0)), fit, DATA / pid / "voiceover", prog)
        with LOCKS.setdefault(pid, threading.Lock()):
            q = load(pid)
            q["voiceover"] = dict(file=wav.name, start=0.0, volume=1.0, narrator=True, seconds=round(secs, 2),
                                  script=body.get("script", ""), voice=body.get("voice", "heart"))
            if body.get("captions", True):
                q["captions"] = [c for c in q["captions"] if not c.get("auto")]
                end = sum(s["dur"] for s in q["shots"]) or secs
                for a, b, text in caps:
                    if a < end:
                        q["captions"].append(dict(id=uuid.uuid4().hex[:8], start=a, end=round(min(b, end), 3),
                                                  text=text, pos="middle", auto=True, words=wordcaps.words_for(a, b, text)))
                wordcaps.tag_emoji([c for c in q["captions"] if c.get("auto")])
            q["version"] = q.get("version", 0) + 1
            save(q)
        return dict(seconds=round(secs, 1), speed=round(speed, 2), captions=len(caps),
                    reel=round(sum(s["dur"] for s in p["shots"]), 1))
    return job("narrate", work)


# ---------------------------------------------------------------- stickers & text effects


@app.post("/api/projects/{pid}/stickers")
async def upload_sticker(pid: str, file: UploadFile = File(...)):
    """A sticker PNG: an emoji or styled text drawn by the editor, or your own picture."""
    from PIL import Image, ImageOps
    import io
    d = pdir(pid) / "stickers"
    d.mkdir(exist_ok=True)
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(await file.read()))).convert("RGBA")
    except Exception:
        raise HTTPException(400, "That file isn't a picture I can use (try a PNG).")
    bbox = im.getchannel("A").getbbox()          # trim empty margins so it sits where you put it
    if bbox:
        im = im.crop(bbox)
    if max(im.size) > 1400:
        im.thumbnail((1400, 1400), Image.LANCZOS)
    name = f"st-{uuid.uuid4().hex[:8]}.png"
    im.save(d / name)
    return dict(file=name, w=im.width, h=im.height)


@app.get("/api/projects/{pid}/stickers/{name}")
def get_sticker(pid: str, name: str):
    f = pdir(pid) / "stickers" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, headers={"Cache-Control": "max-age=86400"})


# ---------------------------------------------------------------- cover / thumbnail maker


@app.get("/api/projects/{pid}/frame")
def frame(pid: str, t: float = 0.0, stickers: int = 1, w: int = 540):
    """A picture of the reel at time t (no captions), for picking a cover."""
    import io
    from starlette.responses import Response
    p = load(pid)
    im = engine.still(p, DATA / pid / "media", t, bool(stickers)).convert("RGB")
    if w < engine.W:
        im = im.resize((w, round(w * engine.H / engine.W)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return Response(buf.getvalue(), media_type="image/jpeg")


@app.post("/api/projects/{pid}/cover")
async def make_cover(pid: str, req: Request):
    """Frame + title (a PNG the editor drew) → a 1080×1920 JPG in the project's covers folder."""
    from PIL import Image
    body = await req.json()
    p = load(pid)
    d = DATA / pid
    img = engine.still(p, d / "media", float(body.get("t", 0)), bool(body.get("stickers", True)))
    if body.get("title_file"):
        o = dict(file=body["title_file"], x=float(body.get("x", 0.5)), y=float(body.get("y", 0.2)),
                 scale=float(body.get("scale", 0.8)), rot=float(body.get("rot", 0)), start=-5, end=5, anim="none")
        from . import overlays
        overlays.draw(img, [o], 0, d / "stickers")
    out = d / "covers"
    out.mkdir(exist_ok=True)
    safe = "".join(ch if ch.isalnum() else "-" for ch in p["name"].lower()).strip("-") or "reel"
    f = out / f"{safe}-cover-{time.strftime('%Y%m%d-%H%M%S')}.jpg"
    img.convert("RGB").save(f, "JPEG", quality=93)
    if body.get("grid"):  # also the 4:5 crop the profile grid shows
        img.convert("RGB").crop((0, 285, engine.W, 285 + 1350)).save(f.with_name(f.stem + "-4x5.jpg"), "JPEG", quality=93)
    with LOCKS.setdefault(pid, threading.Lock()):
        q = load(pid)
        q["cover"] = {k: body.get(k) for k in ("t", "title", "style", "font", "color", "x", "y", "scale", "stickers")}
        q["cover"]["file"] = f.name
        save(q)
    files = [f.name] + ([f.stem + "-4x5.jpg"] if body.get("grid") else [])
    return dict(files=files)


@app.get("/api/projects/{pid}/covers/{name}")
def get_cover(pid: str, name: str, download: int = 0):
    f = pdir(pid) / "covers" / Path(name).name
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, filename=f.name if download else None)


# ---------------------------------------------------------------- send to phone


@app.post("/api/projects/{pid}/phone")
async def send_to_phone(pid: str, req: Request):
    """QR code for the newest export (or the given files) and the latest cover."""
    body = await req.json()
    from . import phone
    p = load(pid)
    d = DATA / pid
    files = []
    if body.get("files"):
        for f in body["files"]:
            stamp, _, name = f.partition("/")
            files.append(d / "renders" / Path(stamp).name / Path(name).name)
    else:
        latest = sorted((d / "renders").glob("*/*.mp4"), reverse=True) if (d / "renders").exists() else []
        if latest:
            folder = latest[0].parent
            files = sorted(folder.glob("*.mp4"), key=lambda f: ("sfx-only" in f.name, f.name))
    if body.get("cover", True) and (p.get("cover") or {}).get("file"):
        files.append(d / "covers" / p["cover"]["file"])
    return phone.share(p["name"], files)


@app.post("/api/phone/inbox")
def phone_inbox():
    """QR code to send clips from the phone to this computer."""
    from . import phone
    return phone.open_inbox(DATA / "_inbox")


def _phone_home(new=False):
    """The phone link you save once: anything sent to it lands in the drop folder."""
    from . import phone
    f, d = DATA / "_phone.json", drop_dir()
    if d is None:
        raise ValueError("Couldn't open the drop folder.")
    try:
        key = json.loads(f.read_text())["key"]
    except (OSError, ValueError, KeyError):
        if not new:
            return None
        import secrets
        key = secrets.token_urlsafe(16)
        f.write_text(json.dumps(dict(key=key)))
    return phone.open_home(key, d)


@app.post("/api/phone/home")
def phone_home():
    try:
        return _phone_home(new=True)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.on_event("startup")
def _phone_link_on():
    """Once you've set up the phone link, it works whenever Reel Studio is open."""
    try:
        _phone_home()
    except Exception as e:
        print("phone link:", e)


@app.get("/api/phone/inbox/{token}")
def phone_inbox_files(token: str):
    from . import phone
    files = phone.inbox(token)
    if files is None:
        raise HTTPException(404, "That phone link expired: make a new QR code.")
    return dict(files=files)


@app.post("/api/projects/{pid}/import-inbox")
async def import_inbox(pid: str, req: Request):
    """Move the clips the phone sent into this reel (in the order they were picked)."""
    from . import phone
    body = await req.json()
    b = phone.INBOXES.get(body.get("token", ""))
    if not b:
        raise HTTPException(404, "That phone link expired: make a new QR code.")
    d = pdir(pid)
    (d / "media").mkdir(exist_ok=True)
    moved = []
    want = set(body.get("names") or b["files"])
    for n in sorted(x for x in b["files"] if x in want):
        src = b["dir"] / n
        if src.exists() and engine.kind_of(src):
            dst = d / "media" / n
            shutil.move(str(src), dst)
            moved.append(dst)
    b["files"] = [n for n in b["files"] if (b["dir"] / n).exists()]
    return import_job(pid, moved)


@app.delete("/api/phone")
def stop_phone():
    from . import phone
    return phone.stop()


# ---------------------------------------------------------------- 3 variations


@app.post("/api/projects/{pid}/variations/plan")
async def variations_plan(pid: str, req: Request):
    body = await req.json()
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        if not p["shots"]:
            raise HTTPException(400, "Add clips first.")
        p["variations"] = dict(plan=variations.plan(p, DATA, body.get("seed")), files={})
        save(p)
    return p["variations"]


@app.post("/api/projects/{pid}/variations/render")
def variations_render(pid: str):
    p = load(pid)
    vs = (p.get("variations") or {}).get("plan")
    if not vs:
        raise HTTPException(400, "Plan the variations first.")
    d = DATA / pid
    stamp = time.strftime("%Y%m%d-%H%M%S")
    safe = "".join(ch if ch.isalnum() else "-" for ch in p["name"].lower()).strip("-") or "reel"

    def work(prog):
        files = {}
        for i, v in enumerate(vs):
            q = variations.build(p, v)
            span = (i / len(vs), (i + 1) / len(vs))
            fs = engine.render(q, d / "media", d / "renders" / f"{stamp}-v{v['n']}",
                               lambda f, m: prog(span[0] + (span[1] - span[0]) * f, f"Variation {v['n']} of {len(vs)}: {m}"),
                               project_dir=d, name=f"{safe}-v{v['n']}-{v['flavor']}")
            files[v["id"]] = [f"{stamp}-v{v['n']}/{f.name}" for f in fs]
        with LOCKS.setdefault(pid, threading.Lock()):
            q = load(pid)
            if (q.get("variations") or {}).get("plan"):
                q["variations"]["files"] = files
                save(q)
        return dict(files=files)
    return job("variations", work)


@app.post("/api/projects/{pid}/variations/{vid}/use")
def variations_use(pid: str, vid: str):
    with LOCKS.setdefault(pid, threading.Lock()):
        p = load(pid)
        v = next((v for v in (p.get("variations") or {}).get("plan", []) if v["id"] == vid), None)
        if not v:
            raise HTTPException(404, "No such variation")
        q = variations.build(p, v)
        q["name"], q["id"] = p["name"], p["id"]
        q.pop("variation_of", None)
        q["hook_style"] = v.get("hook_style")
        return save(q)


# ---------------------------------------------------------------- hook & caption writer


@app.post("/api/projects/{pid}/write")
async def write_copy(pid: str, req: Request):
    body = await req.json()
    p = load(pid)
    topic = (body.get("topic") if body.get("topic") is not None else p.get("topic")) or ""
    from . import magic
    topic, by = magic.split_credit(topic)
    by = by or (p.get("recipe") or {}).get("design_by") or ""
    out = magic.credit_copy(writer.write(p, topic, body.get("seed"), use_ai=body.get("ai", True)), by)
    with LOCKS.setdefault(pid, threading.Lock()):
        q = load(pid)
        q["topic"], q["copy"] = topic, out
        if magic.credit_line(by):
            q["recipe"] = dict(q.get("recipe") or {}, design_by=by)
        save(q)
    return out


@app.post("/api/projects/{pid}/hook")
async def use_hook(pid: str, req: Request):
    """Put a hook on the first step (2 balanced lines) and remember its style for the report."""
    body = await req.json()
    text = writer.wrap2(str(body.get("text", "")).strip())
    q, notes = apply_ops(load(pid), [{"op": "caption_for_shot", "index": 0, "text": text}])
    q["hook_style"] = body.get("style") or writer.style_of(text)
    save(q)
    return dict(project=q, notes=notes)


# ---------------------------------------------------------------- what's working report


def _yt_key():
    return trends.load_settings(DATA).get("youtube_key")


@app.get("/api/posts")
def list_posts():
    from . import report
    reels = [dict(id=p["id"], name=p["name"]) for p in projects()]
    return dict(posts=sorted(report.load(DATA), key=lambda p: p.get("posted", ""), reverse=True),
                reels=reels, has_key=bool(_yt_key()), platforms=report.PLATFORMS)


@app.post("/api/posts")
async def add_post(req: Request):
    from . import report
    body = await req.json()
    proj = load(body["pid"]) if body.get("pid") and (DATA / body["pid"] / "project.json").exists() else None
    try:
        return report.add(DATA, body, proj, _yt_key())
    except urllib.error.HTTPError as e:
        raise HTTPException(400, f"YouTube didn't answer ({e.code}). Check the API key in the Trends tab.")


@app.put("/api/posts/{post_id}")
async def edit_post(post_id: str, req: Request):
    from . import report
    return report.update(DATA, post_id, await req.json())


@app.delete("/api/posts/{post_id}")
def delete_post(post_id: str):
    from . import report
    return report.remove(DATA, post_id)


@app.post("/api/posts/refresh")
def refresh_posts():
    from . import report
    if not _yt_key():
        raise HTTPException(400, "Add your free YouTube API key first (Trends tab or the box on this page).")
    return dict(updated=report.refresh_youtube(DATA, _yt_key()))


@app.get("/api/report")
def get_report():
    from . import report
    return report.compute(DATA)


# ---------------------------------------------------------------- make it for me


def _craft(p, topic):
    """crochet / clay when the words say so, else both lists of steps (the AI picks from either)."""
    import re as _re
    text = " ".join([topic, p.get("name", ""), " ".join(m["name"] for m in p.get("media", []))]).lower()
    if _re.search(writer.CROCHET_WORDS, text):
        return "crochet"
    return "clay" if _re.search(writer.CLAY_WORDS, text) else "both"


def _caption_what_happens(q, pid, topic, b, prog):
    """Step captions in your own words (the "what's happening?" boxes and clip N: "..." in your prompt).
    Nothing is guessed: a step you didn't describe gets no caption, because a wrong one is worse than none.
    The note on the clip the reel ends on becomes the ending text."""
    from .writer import no_emoji, wrap2
    caps = (b or {}).get("captions") or {}
    if caps:
        names = [m["name"] for m in film_order(m for m in q["media"] if not writer.ai_made(m))]
        clips = (b or {}).get("_clips") or names
        t = 0.0
        for i, s in enumerate(q["shots"]):
            k = clips.index(s["media"]) + 1 if s["media"] in clips else None
            if k in caps and 0 < i < len(q["shots"]) - 1:
                hit = [c for c in q["captions"] if c.get("pos", "top") == "top" and abs(c["start"] - t) < 0.3]
                if hit:
                    hit[0]["text"] = wrap2(no_emoji(caps[k]))
                else:
                    q["captions"].append(dict(id=uuid.uuid4().hex[:8], start=round(t, 3), end=round(t + s["dur"], 3),
                                              text=wrap2(no_emoji(caps[k])), pos="top"))
            t += s["dur"]
        last = q["shots"][-1] if q["shots"] else None
        k = clips.index(last["media"]) + 1 if last and last["media"] in clips else None
        if k in caps and not (b or {}).get("end_text"):
            end = [c for c in q["captions"] if c.get("shot") == last["id"] and (c.get("role") == "reveal" or c.get("pos") == "bottom")]
            if end:
                end[0]["text"] = wrap2(no_emoji(caps[k]))
    return q


@app.post("/api/projects/{pid}/magic")
async def make_it_for_me(pid: str, req: Request):
    """Build a finished, one-of-a-kind reel from the clips: edit, look, original song, captions, copy."""
    from . import magic
    body = await req.json()
    p = load(pid)
    if not p["media"]:
        raise HTTPException(400, "Add your clips first.")
    topic = str(body.get("topic") or "").strip()
    prompt = str(body.get("prompt") or "").strip()[:1000]
    # "pattern by @someone" typed in the notes or the name counts the same as the "Whose pattern is it?" box
    prompt, by_prompt = magic.split_credit(prompt)
    topic, by_topic = magic.split_credit(topic)
    design_by = " ".join(str(body.get("design_by") or by_prompt or by_topic).split())[:40]

    guessed = [None]

    def work(prog):
        nonlocal topic
        import random as _r
        seed = body.get("seed") or _r.randrange(1 << 30)
        from . import brief, depth, opener, talk
        # your prompt: what to make and which clips to use
        b = {}
        if prompt:
            prog(0.01, "Reading what you asked for…")
            clips = [str(c) for c in (body.get("clips") or [])] or [m["name"] for m in film_order(m for m in load(pid)["media"] if not writer.ai_made(m))]
            b = brief.understand(prompt, clips)
            b["_clips"] = clips
            with LOCKS.setdefault(pid, threading.Lock()):
                p1 = load(pid)
                brief.apply_to_media(p1, b, clips)
                save(p1)
            if not topic and b.get("thing"):
                topic = b["thing"]
        else:       # no prompt this time: forget the clips an earlier prompt skipped / ended on / reordered
            with LOCKS.setdefault(pid, threading.Lock()):
                p1 = load(pid)
                if any(k in m for m in p1["media"] for k in ("prompt_skip", "finale", "order")):
                    brief.apply_to_media(p1, {}, [])
                    save(p1)
        notes = body.get("notes") or []
        clip_names = [str(c) for c in (body.get("clips") or [])]
        if any(str(n).strip() for n in notes) and clip_names:
            b.setdefault("_clips", clip_names)
            caps = dict(b.get("captions") or {})
            for k, (name, n) in enumerate(zip(clip_names, notes)):
                n = str(n).strip()[:60]
                if not n:
                    continue
                caps.setdefault(b["_clips"].index(name) + 1 if name in b["_clips"] else k + 1, n)
            if caps:
                b["captions"] = caps
        # talking clips (face to camera, or your voice over your hands) get the talking edit
        talking = []
        if body.get("talking", True) and speech.available():
            vids = [m for m in load(pid)["media"] if m.get("kind") == "video" and not writer.ai_made(m) and not m.get("skip")]
            for n, m in enumerate(vids):
                prog(0.02 + 0.03 * n / max(1, len(vids)), f"Listening to your clips ({n + 1}/{len(vids)})…")
                ws = talk.words_of(DATA / pid / "media", DATA / pid / "transcripts", m)
                if m.get("keep"):          # only the part you kept when trimming
                    from .project import keep_range
                    lo, hi = keep_range(m)
                    ws = [w for w in ws if lo <= w["a"] and w["b"] <= hi]
                if talk.is_talking(m, ws):
                    talking.append((m, ws))
        prog(0.05, "Choosing a style your recent reels haven't used…")
        with LOCKS.setdefault(pid, threading.Lock()):
            p0 = load(pid)
            if any([analyze.rescore(m, DATA / pid) for m in p0["media"]]):
                save(p0)          # older imports: re-pick their best moments and framing with the current rules
            try:                  # the clip-reading AI watches each candidate moment and re-ranks them
                from . import claude, vision
                if not claude.ready() and vision.status()["ready"]:      # Claude does its own looking, below
                    if vision.pick_moments(p0, DATA / pid, _craft(p0, topic), topic,
                                           lambda f, m: prog(0.06 + 0.13 * f, m), careful=True):
                        save(p0)
                    if not topic and not body.get("no_guess"):      # you just dropped clips in: name it from the clips
                        prog(0.19, "Looking at the finished piece to see what you made…")
                        g = vision.name_piece(p0, DATA / pid, vision.status()["model"], _craft(p0, ""))
                        if g:
                            topic = guessed[0] = g
            except Exception:
                traceback.print_exc()
            if topic:
                p0["name"] = topic[:60]
            vibe = b.get("vibe") or body.get("vibe") or "surprise"
            if vibe not in magic.VIBES:
                vibe = "surprise"
            try:                  # read the colors of your clips so the look suits them
                from . import moments
                p0["mood"] = moments.reel_mood(p0, DATA / pid)
            except Exception:
                traceback.print_exc()
            r = magic.recipe(p0, DATA, vibe, None if b.get("format") else body.get("idea") or None, seed, topic,
                             b.get("format") or body.get("format"), body.get("template"))
            if b.get("pace"):
                r["pace"] = b["pace"]
            for k, rk in (("length", "length"), ("hook", "hook_text"), ("end_text", "end_text")):
                if b.get(k):
                    r[rk] = b[k]
            if b.get("narrate"):
                r["narrate"] = True
            story = " ".join(str(body.get("story") or "").split())[:90]
            if story:          # why she made it ("for my UPS driver"): the hook, when it's short enough to read
                r["story"] = story
                p0["story"] = story
                if not b.get("hook") and len(story.split()) <= 9:
                    r["hook_text"] = story
            ask = " ".join(str(body.get("ask") or "").split())[:60]
            if ask:
                r["ask"] = ask
            if magic.credit_line(design_by):       # someone else's pattern: credit them in the captions, don't offer it
                r["design_by"] = design_by
                r["pattern"] = ""
                if r.get("hook_style") == "pattern":     # no "free pattern below" on someone else's
                    r["hook_style"] = "story"
            if b:
                r["brief"] = dict(prompt=prompt, understood=brief.summary(b, []))
            if body.get("label"):
                label = r["format_name"] if body.get("format") and body["format"] != r["format"] else body["label"]
                p0["name"] = f"{writer.thing_of(p0, topic)} · {label}"[:70]
                r["label"] = label
            prog(0.2, "Finding the best moments and writing an original song…")
            from . import claude, planner
            plan, plan_error = None, None
            if claude.ready() and not talking and not body.get("template") and not magic.FORMATS[r["format"]].get("quick") \
                    and not magic.photos_only(p0) and r["format"] != "before-after":
                try:
                    names = b.get("_clips") or []
                    said = {names[k - 1]: v for k, v in (b.get("captions") or {}).items() if k <= len(names)}
                    more = [prompt, f"Why they made it: {story}" if story else "",
                            "The pattern is by another designer: never offer the pattern or mention a designer on screen." if magic.credit_line(design_by) else "",
                            f"They asked for about {b['length']} seconds." if b.get("length") else "",
                            f"They like this kind of reel: {r['format_name']}." if body.get("format") else "",
                            f"Mood: {vibe}." if vibe != "surprise" else ""]
                    plan = planner.make_plan(p0, DATA / pid, planner.style_for(r["format"], vibe), topic, said,
                                             " ".join(x for x in more if x), lambda f, m: prog(0.2 + 0.3 * f, m))
                    if not topic and not body.get("no_guess") and plan["name"].strip():
                        topic = guessed[0] = " ".join(plan["name"].lower().split()[:4])
                        p0["name"] = topic
                except Exception as e:
                    traceback.print_exc()
                    plan_error = str(e)[:200]
            q, extra = magic.build(p0, r, seed, None if plan else DATA / pid / "music")
            q.pop("plan", None)
            if plan:
                q = planner.apply(q, plan, DATA / pid, hook=r.get("hook_text") or "", ending=r.get("end_text") or "",
                                  ask=r.get("ask") or "")
                extra.update(hook=r.get("hook_text") or (f"{plan['title_small']} {plan['title_big']}" if plan["style"] == planner.CALM
                                                         else plan["hook"]), question=q["question"], stickers=[])
                prog(0.52, "Writing an original song to fit…")
                extra["song"] = magic.write_song(q, r, DATA / pid / "music")
            if b.get("music") is False:          # "no music": just the clips' own sounds (and your voice)
                q["music"]["file"] = None
                q["clay_audio"] = max(float(q.get("clay_audio") or 0), 0.9)
            if not plan and not q.get("no_step_captions"):
                q = _caption_what_happens(q, pid, topic, b, prog)
            prog(0.6, "Writing your hook, captions and hashtags…")
            try:
                q["copy"] = writer.write(q, topic, seed, use_ai=True)
                magic.credit_copy(q["copy"], r.get("design_by"))
                q["copy"]["hooks"].insert(0, dict(text=extra["hook"], style=r["hook_style"]))
                q["copy"]["hooks"] = q["copy"]["hooks"][:5]
            except Exception:
                traceback.print_exc()
            q["topic"] = topic
            q.pop("draft", None)         # it's a finished reel now, not a draft
            rng = _r.Random(seed)
            if talking:
                prog(0.62, "Cutting out the pauses and putting your words on screen…")
                focus = {m["name"]: _face_point(pid, m) for m, _ in talking}
                if talk.edit(q, DATA / pid / "media", DATA / pid / "transcripts", talking, focus):
                    speech.auto_captions(q, DATA / pid / "media", DATA / pid / "transcripts")
                    q["cc"] = dict(r.get("cc") or wordcaps.DEFAULT)
                    r["talking"] = True
                    # a talking reel isn't a speedrun: pick a hook that fits someone telling a story
                    import re as _re
                    fit = [h["text"] for h in (q.get("copy") or {}).get("hooks") or []
                           if not _re.search(writer.PROCESS_WORDS + r"|\d", h["text"].lower())
                           and 2 <= len(writer.no_emoji(h["text"]).split()) <= 7]
                    if fit:
                        opener.set_hook(q, fit[0])
            if not plan:
                opener.auto(q, "talk" if r.get("talking") else r["format"], rng, depth_ok=depth.ready())
            from . import checkup     # run the engagement fixes it can do on its own
            bad = [c["id"] for c in checkup.checks(q, DATA / pid / "stickers") if not c["ok"] and c["how"] == "server"
                   and c["id"] != "sound" and not (r.get("talking") and c["id"] in ("pace", "length", "hook_fast"))
                   and not (b.get("length") and c["id"] in ("length", "pace"))       # you asked for this length
                   and not ((b.get("hook") or r.get("story")) and c["id"] == "hook_text")               # and this hook
                   and not (q.get("fast") and c["id"] in ("pace", "length", "hook_fast", "hook_text", "question"))]
            if bad and not plan:          # a planned reel was already looked at, shot by shot
                q, _ = checkup.fix(q, bad, DATA, pid)
            from . import templates as _tp      # fast & bold templates: beat cuts, punches, big words
            _tpl = _tp.BY_ID.get(r.get("template") or "")
            if _tpl and _tpl.get("style") and not r.get("talking"):
                _tp.apply_style(q, _tpl)
            save(q)
        # AI photo tools: photos come alive (and get a studio background if the template has one)
        want_alive = body.get("alive", r.get("alive", False))
        if want_alive and aivideo.status()["ready"] and magic.photos_only(load(pid)):
            cur = load(pid)
            idx = [i for i, s in enumerate(cur["shots"]) if s["kind"] == "photo"]
            bd = body.get("backdrop", r.get("backdrop"))
            d = DATA / pid
            longest = {}
            for i in idx:
                m = cur["shots"][i]["media"]
                longest[m] = max(longest.get(m, 0), float(cur["shots"][i]["dur"]))
            made = {}
            for n, i in enumerate(idx):
                s = load(pid)["shots"][i]
                prog(0.64 + 0.05 * n / len(idx), f"Bringing photo {n + 1} of {len(idx)} to life (AI)…")
                base, orig = s["media"], s["media"]
                if bd in aivideo.BACKDROPS:
                    st = d / "media" / f"studio-{bd}-{Path(base).stem}.jpg"
                    if not st.exists():
                        aivideo.studio_photo(d / "media" / base, st, bd)
                    _swap_media(pid, i, analyze.import_media(st, d), "photo", dict(backdrop=bd))
                    base = st.name
                if base not in made:
                    out = d / "media" / f"alive-float-{Path(base).stem}.mp4"
                    try:
                        if not out.exists():
                            aivideo.bring_to_life(d / "media" / base, out, max(2.5, longest[orig] + 0.5), "float")
                        made[base] = analyze.import_media(out, d)
                    except aivideo.NoSubject:
                        made[base] = None
                e2 = made[base]
                if e2 is None:          # the AI couldn't tell what the piece is: keep the photo (gentle zoom)
                    continue
                _swap_media(pid, i, e2, "video", dict(**{"in": 0.0, "out": round(min(e2["duration"] - 0.05, float(s["dur"])), 3)},
                                                     zoom=[1.0, 1.0], ramp="none", alive="float", base=base))
        if aivideo.status()["ready"]:       # smart framing: photo push-ins aim at the piece
            try:
                prog(0.69, "Framing your photos on the piece (AI)…")
                with LOCKS.setdefault(pid, threading.Lock()):
                    cur = load(pid)
                    seen = {}
                    for s in cur["shots"]:
                        if s["kind"] != "photo":
                            continue
                        if s["media"] not in seen:
                            seen[s["media"]] = aivideo.subject_point(DATA / pid / "media" / s["media"])
                        pt = seen[s["media"]]
                        if pt:
                            s["focus"] = [float(v) for v in pt]
                            z = s.get("zoom") or [1.0, 1.0]
                            if max(z) <= 1.0:
                                s["zoom"] = [1.0, 1.1]
                    save(cur)
            except Exception:
                traceback.print_exc()
        if body.get("narrate", r.get("narrate", False)) and not r.get("talking"):     # your own voice wins
            prog(0.7, "Recording the AI voiceover…")
            script = magic.narration(r, q, extra["hook"])
            fit = sum(s["dur"] for s in q["shots"]) - 0.6
            wav, caps, secs, _ = narrator.narrate(script, body.get("voice") or "heart", 1.0, fit, DATA / pid / "voiceover",
                                                  lambda f, m: prog(0.7 + 0.25 * f, m))
            with LOCKS.setdefault(pid, threading.Lock()):
                q = load(pid)
                q["voiceover"] = dict(file=wav.name, start=0.0, volume=1.0, narrator=True, seconds=round(secs, 2),
                                      script=script, voice=body.get("voice") or "heart")
                q["music"]["volume"] = min(q["music"].get("volume", 0.8), 0.6)
                # the voice tells the story: its words become the captions (CapCut style), so the step
                # captions go (the hook stays at the top for the first second)
                end = sum(s["dur"] for s in q["shots"])
                hook_end = q["shots"][0]["dur"] if q["shots"] else 0
                q["captions"] = [c for c in q["captions"] if c.get("auto") is not True and
                                 (c.get("start", 0) < hook_end - 0.01 and c.get("pos") == "top")]
                for a, b, text in caps:
                    if a < end:
                        q["captions"].append(dict(id=uuid.uuid4().hex[:8], start=max(a, 0.0), end=round(min(b, end), 3),
                                                  text=text, pos="middle", auto=True, words=wordcaps.words_for(a, b, text)))
                wordcaps.tag_emoji([c for c in q["captions"] if c.get("auto")])
                q["cc"] = dict(wordcaps.DEFAULT, **(r.get("cc") or {}))
                save(q)
        prog(1.0, "Done")
        return dict(recipe=r, about=magic.describe(r, extra["song"]), stickers=extra["stickers"], hook=extra["hook"],
                    guessed=guessed[0], plan=load(pid).get("plan"), plan_error=plan_error,
                    question=extra["question"])
    return job("magic", work)


# ---------------------------------------------------------------- drop folder + ready to post


def drop_dir():
    """A normal folder on the computer: put clips in it and the home screen offers to make a reel from them."""
    d = Path(os.environ.get("REEL_STUDIO_DROP") or (ROOT.parents[1].parent / "Drop clips here"))
    try:
        d.mkdir(parents=True, exist_ok=True)
        note = d / "How this works.txt"
        if not note.exists():
            note.write_text("Put the clips and photos for ONE reel in this folder.\n"
                            "Reel Studio's home screen will offer to make a reel from them.\n"
                            "When you say yes, they move into that reel's own folder, so this one is empty again.\n",
                            encoding="utf-8")
    except OSError:
        return None
    return d


def _drop_files(d, settle=8.0):
    """Clips in the drop folder, and whether they've finished copying (untouched for a few seconds)."""
    out, ready = [], True
    now = time.time()
    if any(now - f.stat().st_mtime < 60 for f in d.glob("*.part")):       # the phone is still sending one
        ready = False
    for f in sorted(d.iterdir(), key=lambda f: f.name.lower()):
        try:
            if not f.is_file() or not engine.kind_of(f):
                continue
            st = f.stat()
        except OSError:
            continue
        if st.st_size == 0 or now - st.st_mtime < settle:
            ready = False
        out.append(dict(name=f.name, size=st.st_size))
    return out, ready and bool(out)


@app.get("/api/drop")
def drop_status():
    d = drop_dir()
    if d is None:
        return dict(folder=None, files=[], ready=False)
    files, ready = _drop_files(d)
    return dict(folder=str(d), files=files, ready=ready)


@app.post("/api/drop/claim")
def drop_claim():
    """Move the dropped clips into an inbox (the same kind the phone upload uses), ready to become a reel."""
    import secrets
    from . import phone
    d = drop_dir()
    files, ready = _drop_files(d) if d else ([], False)
    if not ready:
        raise HTTPException(400, "The clips are still copying into the folder. Try again in a few seconds.")
    token = secrets.token_urlsafe(12)
    box = DATA / "_inbox" / token
    box.mkdir(parents=True, exist_ok=True)
    moved = []
    for f in files:
        try:
            shutil.move(str(d / f["name"]), box / f["name"])
            moved.append(f)
        except OSError:
            traceback.print_exc()          # one stubborn file (still open somewhere) doesn't stop the rest
    if not moved:
        raise HTTPException(400, "Couldn't move the clips out of the drop folder. Close anything that has them open.")
    phone.INBOXES[token] = dict(dir=box, made=time.time(), files=[f["name"] for f in moved])
    return dict(token=token, files=moved)


def _outbox_file():
    return DATA / "_outbox.json"


def _outbox():
    try:
        return json.loads(_outbox_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


@app.get("/api/outbox")
def outbox_list():
    """Reels you approved for posting, each with its file and captions. Nothing here posts by itself."""
    return dict(items=[i for i in _outbox() if Path(i.get("file", "")).is_file()])


@app.post("/api/outbox")
async def outbox_set(req: Request):
    """Approve a finished reel for posting (or take the approval back)."""
    body = await req.json()
    pid = str(body.get("pid") or "")
    items = [i for i in _outbox() if i.get("pid") != pid]
    if body.get("approve", True):
        p = load(pid)
        d = DATA / pid / "renders"
        rel = [str(f) for f in body.get("files") or []]
        paths = [d / f for f in rel if (d / f).is_file()]
        if not paths:        # no file named: the newest export
            paths = sorted(d.glob("*/*.mp4"), key=lambda f: -f.stat().st_mtime)[:2]
        main = next((f for f in paths if f.name.endswith("-music.mp4")), paths[0] if paths else None)
        if main is None:
            raise HTTPException(400, "Export the reel first.")
        plain = next((f for f in paths if f.name.endswith("-sfx-only.mp4")), None)
        cover = (p.get("cover") or {}).get("file")
        copy = p.get("copy") or {}
        items.append(dict(pid=pid, name=p.get("topic") or p.get("name"), approved=time.strftime("%Y-%m-%dT%H:%M"),
                          file=str(main), no_music_file=str(plain) if plain else None,
                          cover=str(DATA / pid / "covers" / cover) if cover else None,
                          seconds=round(sum(s["dur"] for s in p.get("shots", [])), 1),
                          design_by=(p.get("recipe") or {}).get("design_by"),
                          captions={k: copy.get(k) for k in ("instagram", "tiktok", "youtube_title", "youtube_description",
                                                              "hashtags", "hashtags_tiktok") if copy.get(k)},
                          scheduled=None))
    f = _outbox_file()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=1), encoding="utf-8")
    tmp.replace(f)
    return dict(items=items)


@app.on_event("startup")
def _keep_trends_fresh():
    """What's trending in crochet and clay Shorts is re-read by itself every 6 hours while the app is open
    (it used to refresh only when you opened the Trends tab)."""
    def loop():
        time.sleep(25)
        while True:
            try:
                if _yt_key():
                    from . import trends
                    trends.youtube_trending(DATA)
            except Exception:
                traceback.print_exc()
            time.sleep(6 * 3600)
    threading.Thread(target=loop, daemon=True).start()


@app.get("/api/caption-ideas")
def caption_ideas():
    """Short step captions to tap instead of typing: the ones you've used before first, then common ones."""
    import re as _re
    from . import magic
    mine, seen = [], set()
    files = sorted(DATA.glob("*/project.json"), key=lambda f: -f.stat().st_mtime)[:40]
    for f in files:
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for c in p.get("captions") or []:
            t = " ".join(str(c.get("text") or "").split())
            if (c.get("pos", "top") != "top" or c.get("auto") or c.get("start", 0) < 0.5 or not 3 <= len(t) <= 30
                    or t != t.lower() or _re.search(r"[?!]|\bour\b|\bwe\b|let's|introducing|watch as|with love", t)):
                continue          # only her kind of line: short, lowercase, no ad-speak
            if t not in seen:
                seen.add(t)
                mine.append(t)
    common = dict(crochet=[], clay=[])
    for k in common:
        for group in magic.STEPS[k]:
            common[k] += [t for t in group if t not in common[k]]
    return dict(mine=mine[:30], crochet=common["crochet"], clay=common["clay"])


@app.post("/api/posts/import")
async def import_posts(req: Request):
    """Bring in posts with their real numbers (from Buffer or any export): views, likes, comments, watch time."""
    from . import report
    body = await req.json()
    return report.import_posts(DATA, body.get("posts") or [])


@app.post("/api/taste")
async def taste_keep(req: Request):
    """"Keep this one": remember what the version you kept had (and the ones you passed on), so the
    next reels lean toward what you actually pick."""
    from . import magic
    body = await req.json()
    try:
        kept = load(str(body.get("pid") or ""))
    except Exception:
        raise HTTPException(404, "No such reel.")
    rejected = []
    for o in body.get("others") or []:
        try:
            rejected.append(load(str(o)).get("recipe") or {})
        except Exception:
            pass
    return dict(kept=magic.remember_kept(DATA, kept, rejected))


@app.get("/api/magic/week")
def magic_week(n: int = 4, pid: str = ""):
    from . import magic
    photos = bool(pid) and magic.photos_only(load(pid))
    return magic.week_plan(DATA, max(2, min(7, n)), photos=photos)


@app.post("/api/projects/{pid}/clone")
async def clone_project(pid: str, req: Request):
    """A new reel with the same clips (linked, not copied: no extra disk space), ready for its own edit."""
    body = await req.json()
    src = load(pid)
    q = new_project(body.get("name") or src["name"])
    q["media"] = src["media"]
    q["topic"] = src.get("topic")
    d0, d1 = DATA / pid, DATA / q["id"]
    for sub in ("media", "proxies", "thumbs"):
        (d1 / sub).mkdir(parents=True, exist_ok=True)
        for f in (d0 / sub).glob("*") if (d0 / sub).exists() else []:
            if f.is_file():
                try:
                    os.link(f, d1 / sub / f.name)
                except OSError:
                    shutil.copy2(f, d1 / sub / f.name)
    save(q)
    return q


# ---------------------------------------------------------------- engagement check


@app.get("/api/projects/{pid}/check")
def engagement_check(pid: str):
    from . import checkup
    cs = checkup.checks(load(pid), DATA / pid / "stickers")
    return dict(checks=cs, score=sum(c["ok"] for c in cs), of=len(cs))


@app.post("/api/projects/{pid}/check/fix")
async def engagement_fix(pid: str, req: Request):
    from . import checkup
    body = await req.json()
    with LOCKS.setdefault(pid, threading.Lock()):
        q, notes = checkup.fix(load(pid), body.get("ids") or [], DATA, pid)
        q["version"] = q.get("version", 0) + 1
        save(q)
    cs = checkup.checks(q, DATA / pid / "stickers")
    return dict(project=q, notes=notes, checks=cs, score=sum(c["ok"] for c in cs), of=len(cs))


# ---------------------------------------------------------------- ideas & how to film


@app.get("/api/coach")
def coach_home():
    from . import coach, magic
    return dict(ideas=coach.ideas_list(), season=coach.season(), hot=coach.hot_topics(DATA),
                has_key=bool(trends.load_settings(DATA).get("youtube_key")), links=trends.LINKS, ig_tip=trends.IG_TIP,
                vibes={k: v["label"] for k, v in magic.VIBES.items()}, voices=narrator.VOICES)


@app.get("/api/coach/examples")
def coach_examples(q: str, n: int = 8):
    try:
        return trends.examples(DATA, q, max(1, min(12, n)))
    except Exception as e:      # bad key, no internet, quota: still give the search links
        return dict(q=q, items=[], links=trends.example_links(q), error=str(e)[:200])


@app.get("/api/coach/print")
def coach_print(idea: str = "", thing: str = ""):
    from starlette.responses import HTMLResponse
    from . import coach
    pl = coach.plan(idea or coach.suggest_idea(thing), thing)
    return HTMLResponse(coach.shotlist_html(pl).replace("</title>", "</title><script>onload=()=>print()</script>", 1))


@app.get("/api/coach/plan")
def coach_plan(idea: str = "", thing: str = ""):
    from . import coach
    return coach.plan(idea or coach.suggest_idea(thing), thing)


@app.get("/api/coach/today")
def coach_today(thing: str = "", skip: str = "", face: bool = False, voice: bool = True):
    from . import today
    return today.pick(DATA, thing, [x for x in skip.split(",") if x], face, voice)


@app.post("/api/coach/phone")
async def coach_phone(req: Request):
    """The shot list as a tick-box page on your phone (same QR sharing as exports)."""
    from . import coach, phone
    body = await req.json()
    pl = coach.plan(body.get("idea") or coach.suggest_idea(body.get("thing", "")), body.get("thing", ""))
    if trends.load_settings(DATA).get("youtube_key"):      # one real example per step, tap to watch in the YouTube app
        used = set()
        for s in pl["shots"]:
            try:
                items = trends.examples(DATA, s["example"], 6)["items"]
            except Exception:
                break
            pick = next((v for v in items if v["id"] not in used), None)
            if pick:
                used.add(pick["id"]); s["video"] = pick
    d = DATA / "_shotlists"
    d.mkdir(exist_ok=True)
    safe = "".join(ch if ch.isalnum() else "-" for ch in (pl["thing"] or pl["name"]).lower()).strip("-")[:40] or "reel"
    f = d / f"shot-list-{safe}.html"
    f.write_text(coach.shotlist_html(pl), encoding="utf-8")
    return phone.share(f"Shot list: {pl['name']}", [f])


@app.exception_handler(ValueError)
def value_error(_, e):
    return JSONResponse(dict(detail=str(e)), status_code=400)


@app.get("/")
def index():
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})


class FreshFiles(StaticFiles):
    """The app's own code: the browser must check for a newer copy every time (updates arrive from the branch)."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers["Cache-Control"] = "no-cache"
        return r


app.mount("/web", FreshFiles(directory=WEB), name="web")
