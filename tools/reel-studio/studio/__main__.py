"""python -m studio [--lan] [--port 8765] [--no-browser]"""
import argparse
import shutil
import sys
import threading
import webbrowser


def main():
    ap = argparse.ArgumentParser(description="Reel Studio")
    ap.add_argument("--lan", action="store_true", help="also allow phones/tablets on your Wi-Fi")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} isn't installed. Windows: run `winget install Gyan.FFmpeg`, then reopen. "
                     "Mac: `brew install ffmpeg`.")
    import uvicorn
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    url = f"http://127.0.0.1:{a.port}"
    try:
        from . import update
        cur = update.load_state().get("current") or {}
        ver = f"version {cur['commit'][:7]} ({cur['date'][:10]})" if cur.get("commit") else "version: not updated yet"
    except Exception:
        ver = ""
    print(f"\n  Reel Studio is running: {url}\n  {ver}\n  (close this window to stop it)\n")
    if a.lan:
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            print(f"  On your phone (same Wi-Fi): http://{s.getsockname()[0]}:{a.port}\n")
        except OSError:
            pass
    if not a.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("studio.server:app", host=host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
