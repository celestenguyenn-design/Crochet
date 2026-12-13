"""Keeps Reel Studio up to date by itself, so the ZIP only ever has to be downloaded once.

It asks GitHub which files changed, downloads only those, and never deletes anything:
your projects, recordings, songs and settings live in folders GitHub doesn't have, so
they are never touched.

    python -m studio.update          # update now (Start Reel Studio does this every launch)
    python -m studio.update --check  # only say whether there is an update
"""
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO = os.environ.get("REEL_STUDIO_REPO", "celestenguyenn-design/crochet")
BRANCH = os.environ.get("REEL_STUDIO_BRANCH", "claude/ecstatic-johnson-w5a3qe")
STUDIO = Path(__file__).resolve().parents[1]          # tools/reel-studio
ROOT = STUDIO.parents[1]                               # the downloaded folder
SYNC = ("tools/reel-studio/", "tools/reel-builder/")
SKIP_PARTS = {"projects", ".venv", "ai-music", "ai-voice", "ai-cutout", "__pycache__"}
STATE = STUDIO / "projects" / "_update.json"
MAX_FILE = 40 * 1024 * 1024


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "reel-studio-updater",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _blob_sha(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_state():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def _save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, indent=1))


def latest():
    d = json.loads(_get(f"https://api.github.com/repos/{REPO}/commits/{BRANCH}"))
    return {"commit": d["sha"], "tree": d["commit"]["tree"]["sha"],
            "date": d["commit"]["committer"]["date"],
            "message": d["commit"]["message"].splitlines()[0]}


def plan(head):
    """Files whose content differs from GitHub's, as (repo path, local path)."""
    tree = json.loads(_get(f"https://api.github.com/repos/{REPO}/git/trees/{head['tree']}?recursive=1"))
    todo = []
    for e in tree.get("tree", []):
        p = e["path"]
        if e["type"] != "blob" or not p.startswith(SYNC) or e.get("size", 0) > MAX_FILE:
            continue
        if SKIP_PARTS & set(p.split("/")):
            continue
        local = ROOT / p
        if not local.exists() or _blob_sha(local) != e["sha"]:
            todo.append((p, local))
    return todo


def whats_new(old, new):
    if not old or old == new:
        return []
    try:
        d = json.loads(_get(f"https://api.github.com/repos/{REPO}/compare/{old}...{new}"))
        return [c["commit"]["message"].splitlines()[0] for c in d.get("commits", [])][-15:]
    except Exception:
        return []


def check():
    s = load_state()
    head = latest()
    todo = plan(head)
    s.update(checked=time.time(), latest=head)
    _save_state(s)
    return {"available": bool(todo), "files": len(todo), "latest": head,
            "current": s.get("current"), "news": whats_new((s.get("current") or {}).get("commit"),
                                                          head["commit"]) if todo else []}


def apply(log=print):
    s = load_state()
    head = latest()
    todo = plan(head)
    for p, local in todo:
        data = _get(f"https://raw.githubusercontent.com/{REPO}/{head['commit']}/{urllib.parse.quote(p)}", timeout=120)
        local.parent.mkdir(parents=True, exist_ok=True)
        tmp = local.with_name(local.name + ".updating")
        tmp.write_bytes(data)
        os.replace(tmp, local)
    news = whats_new((s.get("current") or {}).get("commit"), head["commit"]) if todo else []
    if todo or not s.get("current"):
        s["previous"] = s.get("current")
        s["current"] = head
        s["updated"] = time.time()
        s["news"] = news if todo else []
        s["requirements_changed"] = any(p.endswith("requirements.txt") for p, _ in todo)
    s.update(checked=time.time(), latest=head)
    _save_state(s)
    if todo:
        log(f"  Updated Reel Studio ({len(todo)} file{'s' if len(todo) != 1 else ''}): {head['message']}")
    return {"updated": len(todo), "latest": head, "news": news}


def main():
    # Only an explicit setting turns updates off. (It used to skip folders with a hidden .git folder,
    # e.g. downloaded with GitHub Desktop, and said nothing, so those copies never updated.)
    if os.environ.get("REEL_STUDIO_NO_UPDATE"):
        print("  Updates are turned off (REEL_STUDIO_NO_UPDATE is set).")
        return 0
    try:
        if "--check" in sys.argv:
            r = check()
            print("Update available" if r["available"] else "Up to date")
        else:
            print("  Checking for updates...")
            r = apply()
            if not r["updated"]:
                print("  Reel Studio is up to date.")
    except Exception as e:  # offline, GitHub busy: just start the app as it is
        print(f"  Couldn't check for updates right now ({type(e).__name__}); starting anyway.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
