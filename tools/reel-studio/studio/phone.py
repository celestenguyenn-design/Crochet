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


INBOXES = {}  # token -> {dir: Path, made, files: [names]}  (clips sent FROM the phone)
INBOX_TTL = 3 * 3600
UPLOAD_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp", ".jpg", ".jpeg", ".png", ".webp", ".heic"}
MAX_UPLOAD = 6 * 1024 ** 3

UPLOAD_PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Send clips to Reel Studio</title><style>
body{margin:0;font-family:-apple-system,system-ui,sans-serif;background:#0f0d12;color:#f3eef6;padding:20px 16px 40px}
h1{font-size:22px;margin:4px 0 6px}p{color:#b8aec4;line-height:1.5;font-size:15px}
label.pick{display:block;text-align:center;padding:22px;border-radius:16px;background:linear-gradient(135deg,#ff7eb6,#ffb37e);color:#2a1020;font-weight:800;font-size:19px;margin:18px 0}
.f{background:#17141c;border:1px solid #2c2735;border-radius:12px;padding:10px 12px;margin:8px 0;font-size:14px}
.bar{height:8px;background:#2c2735;border-radius:6px;margin-top:8px;overflow:hidden}.bar div{height:100%;width:0;background:linear-gradient(135deg,#ff7eb6,#ffb37e)}
.ok{color:#7ee0a8;font-weight:700}.err{color:#ff8a8a}#done{display:none;text-align:center;font-size:18px;margin-top:20px}
</style></head><body><h1>✦ Send clips to Reel Studio</h1>
<p>Pick your clips in any order: they get put in the order you filmed them. Keep this page open until they all say ✓.</p>
<label class="pick">📤 Choose videos &amp; photos<input id="f" type="file" accept="video/*,image/*" multiple hidden></label>
<div id="list"></div><div id="done">✓ All sent! Look at your computer.</div>
<script>
let n=0,batch='';const list=document.getElementById('list');
document.getElementById('f').onchange=async e=>{
 const num=f=>+(/(?:IMG|DSC|DSCF|MVI|PXL|VID)_?(\d{4,})/i.exec(f.name)||[])[1];
 const files=[...e.target.files];if(files.every(num))files.sort((a,b)=>num(a)-num(b));
 const D=new Date(),z=x=>String(x).padStart(2,'0');batch=z(D.getMonth()+1)+z(D.getDate())+z(D.getHours())+z(D.getMinutes())+z(D.getSeconds());e.target.value='';document.getElementById('done').style.display='none';
 for(const f of files){const d=document.createElement('div');d.className='f';d.innerHTML='<b></b> <span></span><div class=bar><div></div></div>';
  d.querySelector('b').textContent=f.name;list.append(d);f._el=d;}
 let bad=0;for(const f of files){n++;let ok=false;for(let k=0;k<3&&!ok;k++){if(k)await new Promise(r=>setTimeout(r,2000));ok=await send(f,n);}if(!ok)bad++;}
 const dn=document.getElementById('done');dn.textContent=bad?bad+' didn\u2019t send. Pick just those and try again.':'✓ All sent! Look at your computer.';dn.style.display='block';};
function send(f,i){return new Promise(res=>{const x=new XMLHttpRequest(),d=f._el,s=d.querySelector('span'),b=d.querySelector('.bar div');
 x.open('POST',location.pathname+'?n='+i+'&b='+batch+'&name='+encodeURIComponent(f.name));
 x.upload.onprogress=e=>{if(e.lengthComputable){b.style.width=(e.loaded/e.total*100)+'%';s.textContent=Math.round(e.loaded/e.total*100)+'%';}};
 x.onload=()=>{if(x.status<300){s.className='ok';s.textContent='✓';b.style.width='100%';}else{s.className='err';s.textContent=x.responseText||'failed';}res(x.status<300);};
 x.onerror=()=>{s.className='err';s.textContent='failed: is Reel Studio open, and your phone on the same Wi-Fi?';res(false);};x.send(f);});}
</script></body></html>"""


def open_inbox(folder):
    """A QR code the phone scans to send clips to this computer."""
    if not ensure_server():
        raise ValueError(_server["error"])
    ip = lan_ip()
    if not ip:
        raise ValueError("This computer doesn't seem to be on a Wi-Fi or network right now.")
    for t in [t for t, b in INBOXES.items() if time.time() - b["made"] > INBOX_TTL]:
        INBOXES.pop(t)
    token = secrets.token_urlsafe(12)
    d = Path(folder) / token
    d.mkdir(parents=True, exist_ok=True)
    INBOXES[token] = dict(dir=d, made=time.time(), files=[])
    url = f"http://{ip}:{PORT}/u/{token}"
    import segno
    svg = segno.make(url, error="m").svg_inline(scale=7, border=3, dark="#2a1020", light="#ffffff", omitsize=True)
    return dict(token=token, url=url, qr=svg, ip=ip)


def open_home(key, folder):
    """The link you save on your phone once. It doesn't expire: it works whenever Reel Studio is open, on the same Wi-Fi,
    and all it can do is add videos and photos to the drop folder."""
    if not ensure_server():
        raise ValueError(_server["error"])
    old = INBOXES.get(key)
    INBOXES[key] = old or dict(dir=Path(folder), made=float("inf"), files=[], home=True)
    ip = lan_ip()
    if not ip:
        raise ValueError("This computer doesn't seem to be on a Wi-Fi or network right now.")
    url = f"http://{ip}:{PORT}/u/{key}"
    import segno
    svg = segno.make(url, error="m").svg_inline(scale=7, border=3, dark="#2a1020", light="#ffffff", omitsize=True)
    return dict(url=url, qr=svg, folder=str(folder))


def inbox(token):
    b = INBOXES.get(token)
    if not b:
        return None
    return [dict(name=n, size=(b["dir"] / n).stat().st_size) for n in b["files"] if (b["dir"] / n).exists()]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _inbox(self, token):
        b = INBOXES.get(token)
        if not b or time.time() - b["made"] > INBOX_TTL:
            return None
        return b

    def do_POST(self):
        from urllib.parse import parse_qs, urlparse
        u = urlparse(self.path)
        parts = [unquote(p) for p in u.path.split("/") if p]
        b = self._inbox(parts[1]) if len(parts) == 2 and parts[0] == "u" else None
        if not b:
            return self._text(404, "This link has expired. Make a new QR code in Reel Studio.")
        q = parse_qs(u.query)
        name = Path(q.get("name", ["clip.mp4"])[0]).name.replace("\\", "_")[-80:] or "clip.mp4"
        if Path(name).suffix.lower() not in UPLOAD_EXT:
            return self._text(400, "Only videos and photos, please.")
        try:
            n = int(q.get("n", ["0"])[0])
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._text(400, "Bad request")
        if size <= 0 or size > MAX_UPLOAD:
            return self._text(400, "That file is too big (6 GB max).")
        batch = "".join(c for c in q.get("b", [""])[0] if c.isdigit())[:10] if b.get("home") else ""
        out = b["dir"] / f"{batch + '-' if batch else ''}{n:02d}-{name}"          # keep the order they were sent in
        tmp = out.with_suffix(out.suffix + ".part")
        left = size
        try:
            with open(tmp, "wb") as fh:
                while left > 0:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk:
                        break
                    fh.write(chunk)
                    left -= len(chunk)
        except OSError:                              # the phone went away in the middle
            pass
        if left:
            tmp.unlink(missing_ok=True)
            return self._text(400, "The upload stopped part way. Try again.")
        tmp.replace(out)
        if out.name not in b["files"]:
            b["files"].append(out.name)
        return self._text(200, "ok")

    def _share(self, token):
        s = SHARES.get(token)
        if not s or time.time() - s["made"] > TTL:
            return None
        return s

    def do_GET(self):
        parts = [unquote(p) for p in self.path.split("?")[0].split("/") if p]
        if len(parts) == 2 and parts[0] == "u":
            if not self._inbox(parts[1]):
                return self._text(404, "This link has expired. Make a new QR code in Reel Studio.")
            body = UPLOAD_PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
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
    svg = segno.make(url, error="m").svg_inline(scale=7, border=3, dark="#2a1020", light="#ffffff", omitsize=True)
    return dict(url=url, qr=svg, ip=ip, port=PORT, files=[f.name for f in files], expires_hours=TTL // 3600)


def stop():
    SHARES.clear()
    for t in [t for t, b in INBOXES.items() if not b.get("home")]:
        INBOXES.pop(t)
    if INBOXES:                   # your saved phone link keeps working
        return dict(ok=True)
    h = _server["httpd"]
    _server["httpd"] = None
    if h:
        threading.Thread(target=h.shutdown, daemon=True).start()
    return dict(ok=True)
