"""Claude, as Reel Studio's brain.

Runs through Claude Code (the free program from Anthropic) signed in with your own Claude plan, on this
computer, for your own reels. There's no key and no separate bill: it counts toward your plan's normal limits.
Small still pictures from your clips are sent to Claude when it looks at them; the videos themselves are not.

If Claude Code isn't installed or signed in, Reel Studio falls back to the free local AI (Ollama), then to
its built-in rules, so nothing here is ever required.
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

MODEL = os.environ.get("REEL_STUDIO_CLAUDE_MODEL", "sonnet")
OFF = os.environ.get("REEL_STUDIO_NO_CLAUDE")
_st = dict(t=0.0, v=None)
_lock = threading.Lock()


class ClaudeError(RuntimeError):
    pass


def exe():
    home = Path.home() / ".local" / "bin"
    for c in (home / "claude.exe", home / "claude"):
        if c.exists():
            return str(c)
    return shutil.which("claude")


def _env():
    # an API key in the environment would be used instead of the plan, and billed separately
    drop = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
    return {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("CLAUDE")}


def _run(args, stdin="", timeout=60, cwd=None):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run([exe()] + args, input=stdin, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, cwd=cwd, env=_env(), creationflags=flags)


def status(refresh=False):
    """{installed, ready}: ready = signed in. Remembered for a minute (10 s while not ready)."""
    if OFF:
        return dict(installed=False, ready=False, model=MODEL)
    with _lock:
        keep = 60 if (_st["v"] or {}).get("ready") else 10
        if not refresh and _st["v"] and time.time() - _st["t"] < keep:
            return dict(_st["v"])
        v = dict(installed=bool(exe()), ready=False, model=MODEL)
        if v["installed"]:
            try:
                v["ready"] = bool(json.loads(_run(["auth", "status"], timeout=20).stdout).get("loggedIn"))
            except Exception:
                pass
        _st.update(t=time.time(), v=v)
        return dict(v)


def ready():
    return status()["ready"]


def ask(prompt, schema, images=(), timeout=240):
    """Ask Claude for an answer shaped like `schema`. images: [(file name, jpeg bytes)], which Claude opens itself.
    It can only read those pictures: no other tools, no settings, nothing saved."""
    if not exe():
        raise ClaudeError("Claude Code isn't installed.")
    with tempfile.TemporaryDirectory(prefix="reel-claude-") as d:
        for name, data in images:
            (Path(d) / name).write_bytes(data)
        if images:
            prompt = ("First open every one of these pictures with the Read tool: "
                      + ", ".join(str(Path(d) / n) for n, _ in images) + "\n\n" + prompt)
        args = ["-p", "--model", MODEL, "--output-format", "json", "--json-schema", json.dumps(schema),
                "--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--permission-mode", "dontAsk",
                "--tools", "Read" if images else ""]
        if images:
            args += ["--allowedTools", "Read"]
        try:
            r = _run(args, prompt, timeout, d)
        except subprocess.TimeoutExpired:
            raise ClaudeError("Claude took too long to answer.")
    try:
        out = json.loads(r.stdout)
    except ValueError:
        raise ClaudeError((r.stderr or r.stdout or "Claude didn't answer.").strip()[:300])
    if out.get("is_error") or not isinstance(out.get("structured_output"), dict):
        _st["t"] = 0.0                       # maybe signed out: look again next time
        raise ClaudeError(str(out.get("result") or "Claude didn't give a usable answer.")[:300])
    return out["structured_output"]
