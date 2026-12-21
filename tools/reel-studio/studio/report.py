"""What's working: your posted reels' views, compared by style, hook and posting time.

You log each post (which reel, where, when, views...). YouTube numbers fill in and refresh
themselves from the video link with your free YouTube API key (the same one the Trends tab uses);
Instagram and TikTok don't let apps read your stats for free, so you type those in.

Each post keeps a snapshot of the reel's style when you logged it (flavor, pace, hook and its kind,
sound effects, length, voice, split screens, stickers), so later edits don't change the history.
Views are compared as "x your usual": a post's views divided by your median on that platform, so
Instagram, TikTok and YouTube posts can be compared together fairly.
"""
import json
import re
import statistics
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

from .writer import STYLES, style_of

PLATFORMS = {"instagram": "Instagram", "tiktok": "TikTok", "youtube": "YouTube"}
NUMS = ("views", "likes", "comments", "shares", "saves")
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
TIMES = [("morning", "Morning (6-11)", 6, 11), ("midday", "Midday (11-15)", 11, 15),
         ("afternoon", "Afternoon (15-18)", 15, 18), ("evening", "Evening (18-22)", 18, 22),
         ("late", "Late (22-6)", 22, 30)]


def posts_file(data):
    return Path(data) / "_posts.json"


def load(data):
    try:
        return json.loads(posts_file(data).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save(data, posts):
    f = posts_file(data)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(posts, indent=1), encoding="utf-8")
    tmp.replace(f)


def snapshot(p):
    """The reel's style right now."""
    hook = next((c["text"] for c in p.get("captions", []) if c.get("pos") == "top" and c.get("text")), "")
    vo = p.get("voiceover") or {}
    total = sum(s["dur"] for s in p.get("shots", []))
    return dict(flavor=p.get("flavor"), pace=p.get("pace"), sfx=(p.get("sfx") or {}).get("theme"),
                hook=hook.replace("\n", " "), hook_style=p.get("hook_style") or style_of(hook),
                length=round(total, 1), music=bool((p.get("music") or {}).get("file")),
                voice="narrator" if vo.get("narrator") else "recorded" if vo.get("file") else "none",
                split=any(s.get("layout") for s in p.get("shots", [])), stickers=len(p.get("overlays") or []),
                variation=(p.get("variation_of") or {}).get("n"))


def youtube_id(url):
    m = re.search(r"(?:shorts/|v=|youtu\.be/|embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else (url if re.fullmatch(r"[A-Za-z0-9_-]{11}", url or "") else None)


def youtube_stats(ids, key):
    out = {}
    ids = [i for i in ids if i]
    for k in range(0, len(ids), 50):
        q = urllib.parse.urlencode(dict(part="snippet,statistics", id=",".join(ids[k:k + 50]), key=key))
        req = urllib.request.Request(f"https://www.googleapis.com/youtube/v3/videos?{q}",
                                     headers={"User-Agent": "reel-studio"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
        for v in d.get("items", []):
            st = v.get("statistics", {})
            pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00")).astimezone()
            out[v["id"]] = dict(views=int(st.get("viewCount", 0)), likes=int(st.get("likeCount", 0)),
                                comments=int(st.get("commentCount", 0)), title=v["snippet"]["title"],
                                posted=pub.strftime("%Y-%m-%dT%H:%M"))
    return out


def add(data, body, project=None, key=None):
    plat = body.get("platform", "instagram")
    if plat not in PLATFORMS:
        raise ValueError("Pick Instagram, TikTok or YouTube.")
    post = dict(id=uuid.uuid4().hex[:8], platform=plat, url=(body.get("url") or "").strip(),
                pid=project["id"] if project else None, title=body.get("title") or (project or {}).get("name", "reel"),
                posted=body.get("posted") or datetime.now().strftime("%Y-%m-%dT%H:%M"), updated=time.time(),
                style=snapshot(project) if project else body.get("style") or {})
    for n in NUMS:
        post[n] = int(float(body.get(n) or 0))
    if plat == "youtube":
        vid = youtube_id(post["url"])
        post["video_id"] = vid
        if vid and key:
            st = youtube_stats([vid], key).get(vid)
            if st:
                post.update({k: st[k] for k in ("views", "likes", "comments", "posted")})
                post["yt_title"] = st["title"]
    posts = load(data) + [post]
    save(data, posts)
    return post


def update(data, pid, body):
    posts = load(data)
    for p in posts:
        if p["id"] == pid:
            for n in NUMS:
                if n in body:
                    p[n] = int(float(body[n] or 0))
            for k in ("posted", "url", "platform", "title"):
                if k in body:
                    p[k] = body[k]
            p["updated"] = time.time()
    save(data, posts)
    return posts


def remove(data, pid):
    posts = [p for p in load(data) if p["id"] != pid]
    save(data, posts)
    return posts


def import_posts(data, items):
    """Add or update posts that came from outside (your scheduler's history): matched by their outside id,
    so importing again only refreshes the numbers."""
    posts = load(data)
    by_ext = {p.get("ext_id"): p for p in posts if p.get("ext_id")}
    added = updated = 0
    for it in items:
        plat = str(it.get("platform") or "").lower()
        ext = str(it.get("ext_id") or "")
        if plat not in PLATFORMS or not ext:
            continue
        p = by_ext.get(ext)
        if p is None:
            p = dict(id=uuid.uuid4().hex[:8], ext_id=ext, platform=plat, pid=None, style={})
            posts.append(p)
            by_ext[ext] = p
            added += 1
        else:
            updated += 1
        p.update(title=str(it.get("title") or p.get("title") or "post")[:80], url=str(it.get("url") or p.get("url") or ""),
                 posted=str(it.get("posted") or p.get("posted") or "")[:16], updated=time.time(), source=it.get("source") or "import")
        for n in NUMS:
            p[n] = int(float(it.get(n) or 0))
        for k in ("watch", "reach"):          # average seconds watched, people reached
            if it.get(k) is not None:
                p[k] = round(float(it[k]), 2)
        if it.get("length"):
            p.setdefault("style", {})["length"] = round(float(it["length"]), 1)
        if it.get("kind"):
            p["kind"] = it["kind"]
    save(data, posts)
    return dict(added=added, updated=updated, total=len(posts))


def what_holds(data):
    """Plain findings from the posts that report watch time: which ones people stayed on longest."""
    posts = [p for p in load(data) if p.get("watch") and p.get("views", 0) > 0]
    if len(posts) < 4:
        return dict(count=len(posts), best=[], worst=[], median=None)
    posts.sort(key=lambda p: -p["watch"])
    row = lambda p: dict(title=p.get("title"), platform=p["platform"], watch=p["watch"], views=p["views"],
                         comments=p.get("comments", 0), posted=p.get("posted"))
    return dict(count=len(posts), median=round(statistics.median(p["watch"] for p in posts), 1),
                best=[row(p) for p in posts[:5]], worst=[row(p) for p in posts[-3:]])


def refresh_youtube(data, key):
    posts = load(data)
    ids = [p.get("video_id") for p in posts if p["platform"] == "youtube" and p.get("video_id")]
    if not ids:
        return 0
    st = youtube_stats(ids, key)
    n = 0
    for p in posts:
        s = st.get(p.get("video_id"))
        if s:
            p.update(views=s["views"], likes=s["likes"], comments=s["comments"], updated=time.time())
            p.setdefault("posted", s["posted"])
            n += 1
    save(data, posts)
    return n


def _when(p):
    try:
        return datetime.fromisoformat(p["posted"])
    except (KeyError, ValueError):
        return None


def time_bucket(dt):
    h = dt.hour if dt.hour >= 6 else dt.hour + 24
    return next(k for k, _, a, b in TIMES if a <= h < b)


LENGTHS = [("short", "Under 15 s", 0, 15), ("mid", "15-30 s", 15, 30), ("long", "30-60 s", 30, 60), ("xl", "Over 60 s", 60, 1e9)]
DIMENSIONS = [
    ("flavor", "Flavor (look)", lambda p: p["style"].get("flavor"), None),
    ("hook_style", "Kind of hook", lambda p: p["style"].get("hook_style"), STYLES),
    ("pace", "Pace", lambda p: p["style"].get("pace"), {"calm": "Calm", "snappy": "Snappy", "asmr": "ASMR"}),
    ("sfx", "Sound effects", lambda p: p["style"].get("sfx"), None),
    ("day", "Day posted", lambda p: DAYS[_when(p).weekday()] if _when(p) else None, None),
    ("time", "Time posted", lambda p: time_bucket(_when(p)) if _when(p) else None, {k: v for k, v, _, _ in TIMES}),
    ("length", "Length", lambda p: next((k for k, _, a, b in LENGTHS if a <= (p["style"].get("length") or 0) < b), None),
     {k: v for k, v, _, _ in LENGTHS}),
    ("voice", "Voice", lambda p: p["style"].get("voice"), {"none": "No voice", "narrator": "AI narrator", "recorded": "Your voice"}),
    ("platform", "Platform", lambda p: p["platform"], PLATFORMS),
]


def compute(data):
    posts = [p for p in load(data) if p.get("views", 0) > 0]
    med = {}
    for plat in PLATFORMS:
        v = [p["views"] for p in posts if p["platform"] == plat]
        med[plat] = statistics.median(v) if v else 0
    for p in posts:
        p["index"] = p["views"] / med[p["platform"]] if med[p["platform"]] else 1.0
        eng = sum(p.get(n, 0) for n in ("likes", "comments", "shares", "saves"))
        p["engagement"] = eng / p["views"] if p["views"] else 0
    dims = []
    for key, title, fn, labels in DIMENSIONS:
        groups = {}
        for p in posts:
            g = fn(p)
            if g:
                groups.setdefault(g, []).append(p)
        rows = [dict(key=g, label=(labels or {}).get(g, g), n=len(ps), index=round(statistics.median(x["index"] for x in ps), 2),
                     views=int(statistics.median(x["views"] for x in ps)),
                     engagement=round(statistics.mean(x["engagement"] for x in ps), 4)) for g, ps in groups.items()]
        rows.sort(key=lambda r: (-r["index"], -r["n"]))
        if key == "platform":
            rows.sort(key=lambda r: -r["views"])
        dims.append(dict(key=key, title=title, rows=rows))
    tips = []
    for d in dims:
        if d["key"] == "platform":
            continue
        sure = [r for r in d["rows"] if r["n"] >= 2]
        if len(sure) >= 2 and sure[0]["index"] >= 1.15 * sure[-1]["index"]:
            tips.append(f"{d['title']}: **{sure[0]['label']}** does best ({sure[0]['index']:.1f}× your usual over "
                        f"{sure[0]['n']} posts) vs {sure[-1]['label']} ({sure[-1]['index']:.1f}×).")
    top = sorted(posts, key=lambda p: -p["index"])[:5]
    return dict(count=len(posts), medians=med, dims=dims, tips=tips, holds=what_holds(data),
                top=[dict(id=p["id"], title=p["title"], platform=p["platform"], views=p["views"],
                          index=round(p["index"], 2), hook=p["style"].get("hook"), flavor=p["style"].get("flavor"))
                     for p in top])
