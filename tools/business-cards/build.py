#!/usr/bin/env python3
"""Builds print/business-cards/cards.html (all designs) from the settings below.
Then run:  node tools/business-cards/render.mjs   to make the PNGs + PDFs.
Change a link here and re-run both to refresh every QR code."""
import os, qrcode, html

WEBSITE = "https://hookedbyceleste.com"          # works once the domain transfer finishes
ETSY    = "https://www.etsy.com/shop/HookedByCeleste"  # TODO: confirm exact Etsy shop name
HANDLE  = "@hookedbyceleste"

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

HOOKS = [("B-1","2.25"),("C-2","2.75"),("D-3","3.25"),("E-4","3.5"),("F-5","3.75"),("G-6","4"),
         ("7","4.5"),("H-8","5"),("I-9","5.5"),("J-10","6"),("K-10½","6.5"),("L-11","8"),("N/P-15","10")]

CARD_FRONT = f'''<div class="card front">
  <div class="sparkles"></div>
  <img class="mascot" src="../../assets/art/girl-v2.png">
  <div class="ftxt">
    <div class="brand">hooked<span>by</span>celeste</div>
    <div class="tag">handmade crochet with love</div>
    <div class="what">plushies · keychains · flowers · patterns</div>
    <div class="handle"><b>{HANDLE}</b><small>Instagram &amp; TikTok</small></div>
  </div>
</div>'''

CARD_BACK = f'''<div class="card back">
  {ruler_cm()}
  <div class="qrs">
    <div class="q">{QR_WEB}<b>my shop</b><small>{pretty(WEBSITE)}</small></div>
    <div class="mid">
      <div class="heart">♡</div>
      <div class="drops">shop drops<br>commissions<br>free patterns</div>
      <div class="keep">keep me! I'm a<br>pocket ruler ♡</div>
    </div>
    <div class="q">{QR_ETSY}<b>Etsy</b><small>HookedByCeleste</small></div>
  </div>
  {ruler_in()}
</div>'''

rows = "".join(f"<tr><td>{u}</td><td>{mm} mm</td></tr>" for u, mm in HOOKS)
BM_FRONT = f'''<div class="bm bmf">
  <div class="brand v">hooked<span>by</span>celeste</div>
  <img class="mascot" src="../../assets/art/girl-crochet.png">
  <div class="bmtag">saving your place,<br>one stitch at a time</div>
  <div class="bmq">{QR_WEB}<small>{pretty(WEBSITE)}</small></div>
  <div class="handle"><b>{HANDLE}</b><small>shop drops · commissions · free patterns</small></div>
</div>'''
BM_BACK = f'''<div class="bm bmb">
  <div style="width:100%"><h3>hook size chart</h3>
  <table><tr><th>US</th><th>metric</th></tr>{rows}</table></div>
  <div><div class="tip">tip: crochet a 4" (10 cm) swatch<br>to check your gauge ♡</div>
  <img class="mini" src="../../assets/art/girl-thanks.png">
  <div class="ty">thank you for supporting<br>my little yarn shop!</div></div>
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
.front .mascot {{ position: relative; z-index:1; height: 2.05in; margin: .03in -.18in 0 -.16in; flex: none;
  filter: drop-shadow(0 0 .02in #fff) drop-shadow(0 0 .02in #fff); }}
.ftxt {{ position: relative; z-index:1; flex: 1; min-width: 0; background: rgba(255,255,255,.88); border-radius: .14in;
  margin-right: .14in; padding: .1in .08in .09in; text-align: center; border: 1.5px dashed {PINK}; }}
.brand {{ font-family: Fredoka; font-weight: 700; color: {PINK}; font-size: 15pt; line-height: 1; letter-spacing: -.3pt; }}
.brand span {{ color: {PLUM}; font-weight: 500; font-size: .78em; }}
.tag {{ font-size: 6.6pt; font-weight: 700; margin-top: .05in; }}
.what {{ font-size: 5.6pt; font-weight: 600; opacity: .8; margin-top: .045in; }}
.handle {{ margin-top: .07in; font-family: Fredoka; }}
.handle b {{ display:block; color: {PINK}; font-size: 9pt; font-weight: 600; }}
.handle small {{ font-size: 5.2pt; font-family: Quicksand; font-weight: 700; }}
.back {{ background: #fffafc; }}
.ruler {{ position: absolute; left: 0; display:block; }}
.ruler line {{ stroke: {PLUM}; stroke-width: .008; }}
.ruler text {{ font: 700 .085px Quicksand; fill: {PLUM}; text-anchor: middle; }}
.ruler text.u {{ fill: {PINK}; }}
.rin {{ bottom: 0; transform: scaleY(-1); }} .rin text {{ transform: scaleY(-1); transform-box: fill-box; transform-origin: center; }}
.rcm {{ top: 0; }}
.qrs {{ position:absolute; top:.3in; bottom:.3in; left:.12in; right:.12in; display:flex; align-items:center; justify-content:space-between; }}
.q {{ width: 1in; text-align:center; font-family: Fredoka; line-height: 1.05; }}
.q .qr {{ width: .9in; height: .9in; display:block; margin: 0 auto .02in; border-radius: .08in; border: 1.5px solid {PINK}; }}
.q b {{ color: {PINK}; font-size: 8pt; font-weight: 600; display:block; }}
.q small {{ font: 700 5pt Quicksand; }}
.mid {{ flex:1; text-align:center; }}
.mid .heart {{ color: {PINK}; font-size: 14pt; line-height: .9; }}
.drops {{ font: 600 7pt Fredoka; line-height: 1.2; }}
.keep {{ margin-top: .06in; font: 700 5pt Quicksand; color: {PINK}; line-height:1.25; }}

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

def sheet(cell_html, cols, rows, w, h, note, mirror=False):
    """Cards edge-to-edge in a grid, centred on Letter, crop marks outside."""
    gw, gh = cols * w, rows * h
    left, top = (8.5 - gw) / 2, (11 - gh) / 2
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

FOLD_CARD = (f'<div class="fold-card"><div class="foldmark" style="left:0"></div><div class="foldmark" style="right:0"></div>'
             f'{CARD_FRONT}<div class="flip">{CARD_BACK}</div></div>')
FOLD_BM = (f'<div class="fold-bm"><div class="foldmark" style="top:0"></div><div class="foldmark" style="bottom:0"></div>'
           f'{BM_FRONT}{BM_BACK}</div>')

def page(body, cls=""):
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body class="{cls}">{body}</body></html>'

files = {
  # single pieces, used for PNG export (Cricut Print Then Cut / online printers)
  "piece-card-front.html": page(CARD_FRONT),
  "piece-card-back.html": page(CARD_BACK),
  "piece-card-foldover.html": page(FOLD_CARD),
  "piece-bookmark-foldover.html": page(FOLD_BM),
  # printable sheets
  "sheet-cards-double-sided.html": page(
      sheet(CARD_FRONT, 2, 5, 3.5, 2, "FRONTS · print at 100% / Actual size on cardstock, then print page 2 on the back (flip on long edge)") +
      sheet(CARD_BACK, 2, 5, 3.5, 2, "BACKS · cut on the crop marks · the rulers are only accurate if printed at 100%")),
  "sheet-cards-foldover.html": page(
      sheet(FOLD_CARD, 2, 2, 3.5, 4, "FOLD-OVER CARDS · print at 100% · cut on the crop marks · fold backwards on the small tick marks · glue or laminate")),
  "sheet-bookmarks-foldover.html": page(
      sheet(FOLD_BM, 2, 1, 4, 6, "FOLD-OVER BOOKMARKS · print at 100% · cut on the crop marks · fold on the tick marks · laminate")),
  "preview.html": page(f'<div class="screen"><div class="rounded">{CARD_FRONT}</div><div class="rounded">{CARD_BACK}</div>'
                       f'<div class="rounded">{BM_FRONT}</div><div class="rounded">{BM_BACK}</div></div>'),
}
for name, content in files.items():
    with open(os.path.join(OUT, name), "w") as f: f.write(content)
print("wrote", len(files), "html files to", OUT)
