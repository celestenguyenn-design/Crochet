#!/usr/bin/env python3
"""Builds print/business-cards/cards.html (all designs) from the settings below.
Then run:  node tools/business-cards/render.mjs   to make the PNGs + PDFs.
Change a link here and re-run both to refresh every QR code."""
import os, qrcode, html

WEBSITE = "https://hookedbyceleste.com"          # works once the domain transfer finishes
ETSY    = "https://hookedbyceleste.etsy.com"
HANDLE  = "@hookedbyceleste"
CODE    = "HOOKED10"                                 # live discount code (10% off, website only)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "print", "business-cards")
os.makedirs(OUT, exist_ok=True)

PLUM, PINK, ROSE = "#5b4463", "#e27aa8", "#fff0f6"

def qr_svg(data, color=PLUM):
    """Classic square modules (most reliable to scan), dark plum on white, 4-module quiet zone."""
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=0)
    q.add_data(data); q.make(fit=True)
    m = q.get_matrix(); n = len(m); pad = 4; size = n + pad * 2
    d = "".join(f"M{c+pad} {r+pad}h1v1h-1z" for r in range(n) for c in range(n) if m[r][c])
    return (f'<svg class="qr" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">'
            f'<rect width="{size}" height="{size}" fill="#fff"/><path fill="{color}" d="{d}"/></svg>')

def pretty(u): return u.replace("https://", "").replace("www.", "")

QR_WEB, QR_ETSY = qr_svg(WEBSITE), qr_svg(ETSY)

def ruler_in(inches=3):  # bottom-edge inch ruler, 1/8" ticks
    t = []
    for i in range(inches * 8 + 1):
        x = 0.15 + i / 8
        h = .16 if i % 8 == 0 else .1 if i % 4 == 0 else .07 if i % 2 == 0 else .045
        t.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}"/>')
        if i % 8 == 0: t.append(f'<text x="{x}" y=".27">{i//8}</text>')
    t.append(f'<text x="{0.15+inches+.1}" y=".27" class="u">in</text>')
    return f'<svg class="ruler rin" viewBox="0 0 3.5 .3" width="3.5in" height=".3in">{"".join(t)}</svg>'

def ruler_cm(cms=8):  # top-edge cm ruler, mm ticks
    t = []
    for i in range(cms * 10 + 1):
        x = 0.15 + i / 25.4
        h = .14 if i % 10 == 0 else .09 if i % 5 == 0 else .05
        t.append(f'<line x1="{x:.4f}" y1=".3" x2="{x:.4f}" y2="{.3-h:.3f}"/>')
        if i % 10 == 0 and i: t.append(f'<text x="{x:.4f}" y=".11">{i//10}</text>')
    t.append(f'<text x="{0.15+cms/2.54+.12:.3f}" y=".11" class="u">cm</text>')
    return f'<svg class="ruler rcm" viewBox="0 0 3.5 .3" width="3.5in" height=".3in">{"".join(t)}</svg>'

CARD_FRONT = f'''<div class="card front">
  <div class="sparkles"></div>
  <img class="mascot" src="../../assets/art/girl-v2.png">
  <div class="ftxt">
    <div class="brand">hooked<span>by</span>celeste</div>
    <div class="tag">small-batch handmade crochet</div>
    <div class="what">plushies · keychains · flowers</div>
    <div class="handle">find me on <b>Instagram &amp; TikTok</b></div>
  </div>
</div>'''

CARD_BACK = f'''<div class="card back">
  <div class="coupon">
    <div class="off">10% off</div>
    <div class="cinfo">your next order on my website<div class="code">use code <b>{CODE}</b></div></div>
  </div>
  <div class="qrs">
    <div class="q">{QR_WEB}<b>My Website</b></div>
    <div class="mid">
      <div class="heart">♡</div>
      <div class="drops">shop drops<br>&amp;<br>commissions</div>
      <div class="keep">thank you for<br>supporting me!</div>
    </div>
    <div class="q">{QR_ETSY}<b>Etsy</b></div>
  </div>
</div>'''

CSS = f'''
@import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Quicksand:wght@500;600;700&display=swap");
@page {{ size: 8.5in 11in; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: Quicksand, sans-serif; color: {PLUM}; background: #eee; }}
.gingham {{ background-color: {ROSE};
  background-image: linear-gradient(90deg, rgba(226,122,168,.13) 50%, transparent 50%),
                    linear-gradient(rgba(226,122,168,.13) 50%, transparent 50%);
  background-size: .25in .25in; }}
.card {{ width: 3.5in; height: 2in; position: relative; overflow: hidden; }}
.front {{ display: flex; align-items: center; }}
.front::before {{ content:""; position:absolute; inset:0; z-index:0; background-color:{ROSE};
  background-image: linear-gradient(90deg, rgba(226,122,168,.12) 50%, transparent 50%),
                    linear-gradient(rgba(226,122,168,.12) 50%, transparent 50%); background-size:.25in .25in; }}
.front .mascot {{ position: relative; z-index:1; height: 1.7in; margin: 0 -.16in 0 -.14in; align-self: center; flex: none;
  filter: drop-shadow(0 0 .02in #fff) drop-shadow(0 0 .02in #fff); }}
.ftxt {{ position: relative; z-index:1; flex: 1; min-width: 0; background: rgba(255,255,255,.88); border-radius: .14in;
  margin-right: .12in; padding: .1in .06in .09in; text-align: center; border: 1.5px dashed {PINK}; }}
.brand {{ font-family: Fredoka; font-weight: 700; color: {PINK}; font-size: 16pt; line-height: 1; letter-spacing: -.2pt; }}
.brand span {{ color: inherit; }}
.tag {{ font-size: 8.5pt; font-weight: 700; margin-top: .06in; line-height: 1.15; }}
.what {{ font-size: 7.5pt; font-weight: 700; opacity: .85; margin-top: .05in; line-height: 1.2; white-space: nowrap; }}
.handle {{ margin-top: .1in; font: 700 7.5pt Quicksand; white-space: nowrap; }}
.handle b {{ color: {PINK}; font: 600 8.5pt Fredoka; }}
.handle small {{ font-size: 7.5pt; font-family: Quicksand; font-weight: 700; }}
.back {{ background: #fffafc; }}
.ruler {{ position: absolute; left: 0; display:block; }}
.ruler line {{ stroke: {PLUM}; stroke-width: .008; }}
.ruler text {{ font: 700 .085px Quicksand; fill: {PLUM}; text-anchor: middle; }}
.ruler text.u {{ fill: {PINK}; }}
.rin {{ bottom: 0; transform: scaleY(-1); }} .rin text {{ transform: scaleY(-1); transform-box: fill-box; transform-origin: center; }}
.rcm {{ top: 0; }}
.coupon {{ position:absolute; top:.1in; left:.14in; right:.14in; height:.56in; border:1.5px dashed {PINK}; border-radius:.1in;
  background:{ROSE}; display:flex; align-items:center; justify-content:center; gap:.12in; }}
.coupon .off {{ font: 700 19pt Fredoka; color:{PINK}; line-height:1; }}
.coupon .cinfo {{ font: 700 8pt Quicksand; line-height:1.3; }}
.coupon .code b {{ font: 600 11pt Fredoka; color:{PINK}; letter-spacing:.6pt; background:#fff; padding:0 .05in; border-radius:.04in; }}
.qrs {{ position:absolute; top:.7in; bottom:.08in; left:.14in; right:.14in; display:flex; align-items:center; justify-content:space-between; }}
.q {{ width: 1.06in; text-align:center; font-family: Fredoka; line-height: 1.05; }}
.q .qr {{ width: .96in; height: .96in; display:block; margin: 0 auto .02in; border-radius: .08in; border: 1.5px solid {PINK}; }}
.q b {{ color: {PINK}; font-size: 10pt; font-weight: 600; display:block; }}
.q small {{ font: 700 4.6pt Quicksand; white-space: nowrap; }}
.mid {{ flex:1; text-align:center; }}
.mid .heart {{ color: {PINK}; font-size: 14pt; line-height: .9; }}
.drops {{ font: 600 9pt Fredoka; line-height: 1.2; }}
.keep {{ margin-top: .06in; font: 700 8pt Quicksand; color: {PINK}; line-height:1.25; }}

.bm {{ width: 2in; height: 6in; position: relative; overflow: hidden; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:space-between; }}
.bm > * {{ flex: none; }}
.bmf {{ background-color:{ROSE};
  background-image: linear-gradient(90deg, rgba(226,122,168,.12) 50%, transparent 50%),
                    linear-gradient(rgba(226,122,168,.12) 50%, transparent 50%); background-size:.25in .25in;
  padding: .28in 0 .3in; }}
.bmf .brand {{ font-size: 15pt; background:#fff; width: 1.72in; padding: .07in 0; border-radius:.12in; border:1.5px dashed {PINK}; }}
.bmf .mascot {{ width: 2.1in; margin: .02in -.05in -.1in; filter: drop-shadow(0 0 .02in #fff) drop-shadow(0 0 .02in #fff); }}
.bmtag {{ font: 600 8pt Fredoka; line-height: 1.25; margin-top:.02in; }}
.bmq {{ margin: .12in auto 0; width: 1.05in; background:#fff; border-radius:.1in; padding:.06in; border:1.5px solid {PINK}; }}
.bmq .qr {{ width: .9in; height:.9in; display:block; margin:0 auto; }}
.bmq small {{ font: 700 5.4pt Quicksand; }}
.bmf .handle {{ margin-top: .08in; }}
.bmb {{ background:#fffafc; padding: .28in .2in .3in; }}
.bmb h3 {{ font: 700 12pt Fredoka; color:{PINK}; }}
.bmb table {{ width:100%; border-collapse:collapse; margin-top:.06in; font-size: 7.4pt; font-weight:700; }}
.bmb th {{ font: 600 7.4pt Fredoka; color:{PINK}; border-bottom:1.5px solid {PINK}; padding-bottom:.02in; }}
.bmb td {{ padding: .03in 0; border-bottom: 1px dotted rgba(91,68,99,.3); }}
.bmb tr:nth-child(odd) td {{ background: rgba(226,122,168,.08); }}
.tip {{ font: 700 6pt Quicksand; margin-top:.1in; line-height:1.3; }}
.mini {{ width: 1.45in; margin: .04in auto 0; }}
.ty {{ font: 600 7pt Fredoka; color:{PINK}; line-height:1.2; margin-top:-.02in; }}

/* fold-over versions: one piece, fold in half, no double-sided printing needed */
.fold-card {{ width: 3.5in; height: 4in; position: relative; }}
.fold-card .flip {{ transform: rotate(180deg); }}
.fold-bm {{ width: 4in; height: 6in; display:flex; position: relative; }}
.foldmark {{ position:absolute; background:{PLUM}; opacity:.35; }}
.fold-card .foldmark {{ width:.08in; height:1px; top:2in; }}
.fold-bm .foldmark {{ height:.08in; width:1px; left:2in; }}

/* sheets */
.sheet {{ width: 8.5in; height: 11in; position: relative; background:#fff; page-break-after: always; overflow:hidden; }}
.grid {{ position:absolute; display:grid; }}
.crop {{ position:absolute; background:#000; }}
.note {{ position:absolute; bottom:.12in; left:0; right:0; text-align:center; font: 600 7pt Quicksand; color:#999; }}
.screen {{ padding: 30px; display:flex; flex-wrap:wrap; gap: 30px; align-items:flex-start; }}
.screen > div {{ box-shadow: 0 4px 18px rgba(0,0,0,.18); }}
.rounded {{ border-radius: .125in; overflow:hidden; }}
'''

def sheet(cell_html, cols, rows, w, h, note, mirror=False, shift_y=0.0):
    """Cards edge-to-edge in a grid, centred on Letter, crop marks outside."""
    gw, gh = cols * w, rows * h
    left, top = (8.5 - gw) / 2, (11 - gh) / 2 + shift_y
    cells = []
    for r in range(rows):
        for c in range(cols):
            cells.append(cell_html)
    marks = []
    xs = [left + i * w for i in range(cols + 1)]
    ys = [top + i * h for i in range(rows + 1)]
    for x in xs:
        marks.append(f'<div class="crop" style="left:{x}in;top:{top-.35}in;width:.5pt;height:.25in"></div>')
        marks.append(f'<div class="crop" style="left:{x}in;top:{top+gh+.1}in;width:.5pt;height:.25in"></div>')
    for y in ys:
        marks.append(f'<div class="crop" style="top:{y}in;left:{left-.35}in;height:.5pt;width:.25in"></div>')
        marks.append(f'<div class="crop" style="top:{y}in;left:{left+gw+.1}in;height:.5pt;width:.25in"></div>')
    return (f'<div class="sheet"><div class="grid" style="left:{left}in;top:{top}in;'
            f'grid-template-columns:repeat({cols},{w}in);grid-template-rows:repeat({rows},{h}in)">'
            f'{"".join(cells)}</div>{"".join(marks)}<div class="note">{note}</div></div>')

def page(body, cls=""):
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body class="{cls}">{body}</body></html>'

files = {
  # single pieces, used for PNG export (Cricut Print Then Cut / online printers)
  "piece-card-front.html": page(CARD_FRONT),
  "piece-card-back.html": page(CARD_BACK),
  # printable sheets
  # Her HP prints the FRONT side about 1/4 in too low on cardstock (photo check 2026-12-01), so this version
  # moves the whole front page (cards + crop marks) up 0.25 in to land in line with the back.
  "sheet-cards-double-sided-front-up-0.25in.html": page(
      sheet(CARD_FRONT, 2, 5, 3.5, 2, "", shift_y=-0.25) +
      sheet(CARD_BACK, 2, 5, 3.5, 2, "BACKS · cut on the crop marks")),
  # 2nd photo check (cut strip): back ~0.2-0.3 in too high vs the front (two photos), so back moved down 0.25 in.
  "sheet-cards-double-sided-cardstock-v2.html": page(
      sheet(CARD_FRONT, 2, 5, 3.5, 2, "", shift_y=-0.25) +
      sheet(CARD_BACK, 2, 5, 3.5, 2, "", shift_y=0.25)),
  "sheet-cards-double-sided.html": page(
      sheet(CARD_FRONT, 2, 5, 3.5, 2, "FRONTS · print at 100% / Actual size on cardstock, then print page 2 on the back (flip on long edge)") +
      sheet(CARD_BACK, 2, 5, 3.5, 2, "BACKS · cut on the crop marks · the rulers are only accurate if printed at 100%")),
  "preview.html": page(f'<div class="screen"><div class="rounded">{CARD_FRONT}</div><div class="rounded">{CARD_BACK}</div>'
                       '</div>'),
}
for name, content in files.items():
    with open(os.path.join(OUT, name), "w") as f: f.write(content)
print("wrote", len(files), "html files to", OUT)
