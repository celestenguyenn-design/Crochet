"""Send to phone: a QR code that opens your finished reel on your phone over your Wi-Fi.

A tiny separate server (port 8766) shares only the exact files you choose, each behind a random
link that stops working after 24 hours or when you press "Stop sharing". The editor itself stays
private to your computer. Nothing is uploaded anywhere: the phone downloads straight from your PC.
The first time, Windows may ask whether Python can use the network: tick "Private networks".
"""
import html
import mimetypes
import os
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

PORT = int(os.environ.get("REEL_STUDIO_PHONE_PORT", 8766))
TTL = 24 * 3600
SHARES = {}   # token -> {title, files: [Path], made}
_server = {"httpd": None, "error": None}


def lan_ip():
    """This computer's address on the Wi-Fi (no data is sent; it just asks the OS which route it'd use)."""
    for target in ("192.168.0.1", "10.255.255.255", "8.8.8.8"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((target, 1))
            ip = s.getsockname()[0]
            s.close()
            if not ip.startswith("127."):
                return ip
        except OSError:
            pass
    return None


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
body{{margin:0;font-family:-apple-system,system-ui,sans-serif;background:#0f0d12;color:#f3eef6;padding:18px 16px 40px}}
h1{{font-size:20px;margin:4px 0 14px}} .item{{background:#17141c;border:1px solid #2c2735;border-radius:16px;padding:12px;margin-bottom:16px}}
video,img{{width:100%;border-radius:12px;background:#000;display:block}} .name{{font-size:13px;color:#9b93a6;margin:8px 2px}}
a.btn{{display:block;text-align:center;padding:14px;border-radius:12px;background:linear-gradient(135deg,#ff7eb6,#ffb37e);color:#2a1020;font-weight:700;text-decoration:none;font-size:16px}}
.tip{{font-size:13px;color:#9b93a6;line-height:1.5}}</style></head><body>
<h1>✦ {title}</h1>{items}
<p class="tip"><b>iPhone:</b> tap Download, then Download again. Open the Files app → Downloads, tap the video,
then Share → <b>Save Video</b> to put it in Photos.<br><b>Android:</b> tap Download; it appears in Photos/Gallery
under Downloads.</p></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _share(self, token):
        s = SHARES.get(token)
        if not s or time.time() - s["made"] > TTL:
            return None
        return s

    def do_GET(self):
        parts = [unquote(p) for p in self.path.split("?")[0].split("/") if p]
        if len(parts) == 2 and parts[0] == "r":
            s = self._share(parts[1])
            if not s:
                return self._text(404, "This link has expired. Make a new QR code in Reel Studio.")
            if len(s["files"]) == 1 and s["files"][0].suffix.lower() == ".html":   # a shot list: open it right away
                self.send_response(302)
                self.send_header("Location", f"/f/{parts[1]}/0/{quote(s['files'][0].name)}")
                self.end_headers()
                return
            items = []
            for i, f in enumerate(s["files"]):
                url = f"/f/{parts[1]}/{i}/{quote(f.name)}"
                if f.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    media = f'<img src="{url}" alt="">'
                else:
                    media = f'<video src="{url}" controls playsinline preload="metadata"></video>'
                items.append(f'<div class="item">{media}<div class="name">{html.escape(f.name)}</div>'
                             f'<a class="btn" href="{url}?dl=1" download="{html.escape(f.name)}">⬇ Download</a></div>')
            body = PAGE.format(title=html.escape(s["title"]), items="".join(items)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if len(parts) >= 3 and parts[0] == "f":
            s = self._share(parts[1])
            try:
                f = s["files"][int(parts[2])] if s else None
            except (ValueError, IndexError):
                f = None
            if not f or not f.is_file():
                return self._text(404, "Not found")
            return self._file(f, "dl=1" in self.path)
        self._text(404, "Not found")

    def _text(self, code, msg):
        b = msg.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _file(self, f, download):
        size = f.stat().st_size
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):   # phones stream video in ranges
            a, _, b = rng[6:].split(",")[0].partition("-")
            if a:
                start, end = int(a), int(b) if b else size - 1
            else:
                start = max(0, size - int(b))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if download:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(f.name)}")
        self.end_headers()
        with open(f, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass


def ensure_server():
    if _server["httpd"]:
        return True
    try:
        httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    except OSError as e:
        _server["error"] = f"Couldn't open port {PORT}: {e}"
        return False
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    _server["httpd"], _server["error"] = httpd, None
    return True


def share(title, files):
    files = [Path(f) for f in files if Path(f).is_file()]
    if not files:
        raise ValueError("Export the reel first, then send it to your phone.")
    if not ensure_server():
        raise ValueError(_server["error"])
    ip = lan_ip()
    if not ip:
        raise ValueError("This computer doesn't seem to be on a Wi-Fi or network right now.")
    for t in [t for t, s in SHARES.items() if time.time() - s["made"] > TTL]:
        SHARES.pop(t)
    token = secrets.token_urlsafe(12)
    SHARES[token] = dict(title=title, files=files, made=time.time())
    url = f"http://{ip}:{PORT}/r/{token}"
    import segno
    svg = segno.make(url, error="m").svg_inline(scale=7, border=2, dark="#2a1020", light="#ffffff")
    return dict(url=url, qr=svg, ip=ip, port=PORT, files=[f.name for f in files], expires_hours=TTL // 3600)


def stop():
    SHARES.clear()
    h = _server["httpd"]
    _server["httpd"] = None
    if h:
        threading.Thread(target=h.shutdown, daemon=True).start()
    return dict(ok=True)
