#!/usr/bin/env python3
"""Freebie sticker set #2. Writes print/stickers/stickers.html (one <div class=st> per sticker).
Then: node tools/stickers/render.mjs && python3 tools/stickers/finish.py"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "print", "stickers"); os.makedirs(OUT, exist_ok=True)
ART = "../../assets/art/"
PLUM, PINK, ROSE = "#5b4463", "#e27aa8", "#fff0f6"
SAGE, SAGE_D, BUTTER, SKY, SKY_D, BROWN, CREAM, RED, LAV = "#a8d5a2", "#6fae6a", "#f7d774", "#a9cdee", "#6f9fd0", "#b88a6a", "#fff8ec", "#ef6f62", "#c9b3ec"
O = f'stroke="{PLUM}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"'

def face(cx, cy, s=1, blush=True, mouth="smile"):
    e = f'<ellipse cx="{cx-14*s}" cy="{cy}" rx="{4.2*s}" ry="{5.5*s}" fill="{PLUM}"/><ellipse cx="{cx+14*s}" cy="{cy}" rx="{4.2*s}" ry="{5.5*s}" fill="{PLUM}"/>'
    e += f'<circle cx="{cx-12.6*s}" cy="{cy-2*s}" r="{1.5*s}" fill="#fff"/><circle cx="{cx+15.4*s}" cy="{cy-2*s}" r="{1.5*s}" fill="#fff"/>'
    if blush: e += f'<ellipse cx="{cx-24*s}" cy="{cy+8*s}" rx="{6*s}" ry="{3.5*s}" fill="#f6a3b8" opacity=".8"/><ellipse cx="{cx+24*s}" cy="{cy+8*s}" rx="{6*s}" ry="{3.5*s}" fill="#f6a3b8" opacity=".8"/>'
    if mouth == "smile": e += f'<path d="M{cx-5*s} {cy+6*s} q{5*s} {6*s} {10*s} 0" fill="none" stroke="{PLUM}" stroke-width="{2.6*s}" stroke-linecap="round"/>'
    if mouth == "open": e += f'<path d="M{cx-6*s} {cy+6*s} q{6*s} {9*s} {12*s} 0 z" fill="#d9576e" stroke="{PLUM}" stroke-width="{2.2*s}" stroke-linejoin="round"/>'
    return e

def svg(body, w=200, h=200): return f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">{body}</svg>'

S = {}

# 1. round logo badge with the mascot
S["badge"] = ("2.1in", svg(f'''
<defs><clipPath id="c1"><circle cx="100" cy="100" r="64"/></clipPath>
<path id="top" d="M 24 100 A 76 76 0 0 1 176 100"/><path id="bot" d="M 17 100 A 83 83 0 0 0 183 100"/>
<pattern id="gh" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="{ROSE}"/><rect width="8" height="16" fill="#f9d3e3" opacity=".7"/><rect width="16" height="8" fill="#f9d3e3" opacity=".7"/></pattern></defs>
<circle cx="100" cy="100" r="96" fill="{PINK}" {O}/>
<circle cx="100" cy="100" r="64" fill="url(#gh)"/>
<image href="{ART}girl-v2.png" x="-46" y="4" width="292" height="292" clip-path="url(#c1)"/>
<circle cx="100" cy="100" r="64" fill="none" stroke="#fff" stroke-width="4"/>
<text font-family="Fredoka" font-weight="700" font-size="21" fill="#fff" letter-spacing="1"><textPath href="#top" startOffset="50%" text-anchor="middle">hookedbyceleste</textPath></text>
<text font-family="Fredoka" font-weight="600" font-size="13" fill="#fff" letter-spacing="1.5"><textPath href="#bot" startOffset="50%" text-anchor="middle">♡ handmade with love ♡</textPath></text>
'''))

# 2. sleepy mascot: just one more row
S["one-more-row"] = ("2.1in", f'''<div class="combo"><div class="pill" style="background:{LAV}">just one more row…</div>
<img src="{ART}girl-sleepy.png" style="width:1.85in;margin-top:-.05in"></div>''')

# 3. waving mascot + thank you bubble
S["thank-you"] = ("2.1in", f'''<div class="combo"><div class="bubble">thank you!</div>
<img src="{ART}girl-thanks.png" style="width:1.8in;margin-top:-.02in"></div>''')

# 4. yarn ball buddy (blue)
S["yarn-buddy"] = ("1.9in", svg(f'''
<path d="M150 150 q30 10 22 32 q-6 14 -24 6" fill="none" stroke="{PLUM}" stroke-width="9" stroke-linecap="round"/>
<path d="M150 150 q30 10 22 32 q-6 14 -24 6" fill="none" stroke="{SKY_D}" stroke-width="4" stroke-linecap="round"/>
<circle cx="96" cy="98" r="76" fill="{SKY}" {O}/>
<g fill="none" stroke="{SKY_D}" stroke-width="4" stroke-linecap="round">
<path d="M34 70 q60 -20 110 40"/><path d="M28 98 q70 -25 122 50"/><path d="M50 150 q40 -60 105 -80"/>
<path d="M70 30 q-20 60 10 140"/><path d="M110 24 q30 30 50 54"/></g>
<rect x="130" y="14" width="10" height="110" rx="5" fill="{LAV}" {O} transform="translate(22 -14) rotate(32 135 70)"/>
<path d="M150 22 q10 -10 18 0" fill="none" {O} transform="translate(22 -14) rotate(32 135 70)"/>
<g transform="translate(0 6)">{face(92,108,1.25,True,"open")}</g>'''))

# 5. hooked on you heart
S["hooked-on-you"] = ("2in", svg(f'''
<rect x="94" y="8" width="11" height="130" rx="5.5" fill="{LAV}" {O} transform="rotate(-28 100 80)"/>
<path d="M98 10 q-9 -10 -18 -2" fill="none" {O} transform="rotate(-28 100 80)"/>
<path d="M100 150 C 30 105 30 50 66 46 C 86 44 96 58 100 66 C 104 58 114 44 134 46 C 170 50 170 105 100 150 Z" fill="{RED}" {O}/>
<path d="M60 70 q4 -12 16 -12" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity=".8"/>
{face(100,96,1.05,True,"smile")}
<rect x="22" y="152" width="156" height="38" rx="19" fill="{CREAM}" {O}/>
<text x="100" y="179" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="22" fill="{PLUM}">hooked on you</text>'''))

# 6. froggy with a tiny yarn ball
S["froggy"] = ("1.9in", svg(f'''
<ellipse cx="100" cy="128" rx="80" ry="58" fill="{SAGE}" {O}/>
<circle cx="62" cy="68" r="26" fill="{SAGE}" {O}/><circle cx="138" cy="68" r="26" fill="{SAGE}" {O}/>
<circle cx="62" cy="68" r="15" fill="#fff" {O}/><circle cx="138" cy="68" r="15" fill="#fff" {O}/>
<circle cx="64" cy="70" r="7" fill="{PLUM}"/><circle cx="136" cy="70" r="7" fill="{PLUM}"/>
<circle cx="66" cy="67" r="2.3" fill="#fff"/><circle cx="138" cy="67" r="2.3" fill="#fff"/>
<ellipse cx="44" cy="112" rx="10" ry="6" fill="#f6a3b8" opacity=".85"/><ellipse cx="156" cy="112" rx="10" ry="6" fill="#f6a3b8" opacity=".85"/>
<path d="M78 106 q22 18 44 0" fill="none" stroke="{PLUM}" stroke-width="4" stroke-linecap="round"/>
<ellipse cx="100" cy="150" rx="44" ry="26" fill="#d6edd2"/>
<circle cx="100" cy="158" r="20" fill="{BUTTER}" {O}/>
<path d="M84 152 q16 -6 32 4 M86 166 q14 -12 28 -4" stroke="#d9a93a" stroke-width="3" fill="none"/>
<ellipse cx="74" cy="160" rx="13" ry="9" fill="{SAGE}" {O}/><ellipse cx="126" cy="160" rx="13" ry="9" fill="{SAGE}" {O}/>'''))

# 7. mushroom friend
S["mushroom"] = ("1.8in", svg(f'''
<path d="M66 110 q-6 60 6 72 h56 q12 -12 6 -72 z" fill="{CREAM}" {O}/>
<path d="M18 112 C 18 40 182 40 182 112 C 150 124 50 124 18 112 Z" fill="{RED}" {O}/>
<g fill="#fff"><circle cx="66" cy="78" r="11"/><circle cx="112" cy="70" r="8"/><circle cx="146" cy="92" r="10"/><circle cx="40" cy="102" r="6"/><circle cx="94" cy="100" r="6"/></g>
{face(100,146,0.95,True,"smile")}'''))

# 8. coffee & yarn mug
S["coffee-yarn"] = ("2in", svg(f'''
<path d="M70 40 q-10 -12 0 -24 M100 36 q-10 -12 0 -24 M130 40 q-10 -12 0 -24" fill="none" stroke="#c7b8a8" stroke-width="5" stroke-linecap="round"/>
<path d="M150 80 q34 0 34 30 q0 30 -38 30" fill="none" stroke="{PLUM}" stroke-width="16" stroke-linecap="round"/>
<path d="M150 80 q34 0 34 30 q0 30 -38 30" fill="none" stroke="{BUTTER}" stroke-width="8" stroke-linecap="round"/>
<path d="M36 58 h128 l-10 112 q-2 16 -18 16 h-72 q-16 0 -18 -16 z" fill="{BUTTER}" {O}/>
<ellipse cx="100" cy="58" rx="64" ry="10" fill="#8b5e45" {O}/>
{face(100,112,1,True,"smile")}
<text x="100" y="160" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="17" fill="{PLUM}">coffee &amp; yarn</text>'''))

# 9. stitch happens (text)
S["stitch-happens"] = ("2.1in", svg(f'''
<text x="100" y="80" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="48" fill="{SAGE}" stroke="{PLUM}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">stitch</text>
<text x="100" y="132" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="44" fill="{BUTTER}" stroke="{PLUM}" stroke-width="5" paint-order="stroke" stroke-linejoin="round">happens</text>
<path d="M30 152 h140" stroke="{PLUM}" stroke-width="4" stroke-dasharray="12 8" stroke-linecap="round"/>
<path d="M150 150 q16 -14 26 2" fill="none" stroke="{PLUM}" stroke-width="4" stroke-linecap="round"/>''', 200, 165))

# 10. handmade > mass made
S["handmade"] = ("2.1in", svg(f'''
<rect x="8" y="20" width="184" height="80" rx="40" fill="{SKY}" {O}/>
<text x="100" y="56" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="25" fill="{PLUM}">handmade</text>
<text x="100" y="84" text-anchor="middle" font-family="Fredoka" font-weight="600" font-size="17" fill="#fff" stroke="{PLUM}" stroke-width="3.5" paint-order="stroke">&gt; mass made</text>''', 200, 120))

# 11. bear buddy (amigurumi style)
S["bear"] = ("1.8in", svg(f'''
<circle cx="46" cy="52" r="26" fill="{BROWN}" {O}/><circle cx="154" cy="52" r="26" fill="{BROWN}" {O}/>
<circle cx="46" cy="52" r="12" fill="#e9c6a8"/><circle cx="154" cy="52" r="12" fill="#e9c6a8"/>
<ellipse cx="100" cy="110" rx="82" ry="74" fill="{BROWN}" {O}/>
<ellipse cx="100" cy="134" rx="32" ry="24" fill="#e9c6a8"/>
<ellipse cx="100" cy="124" rx="8" ry="6" fill="{PLUM}"/>
<path d="M92 138 q8 7 16 0" fill="none" stroke="{PLUM}" stroke-width="3.5" stroke-linecap="round"/>
<ellipse cx="68" cy="102" rx="5" ry="6.5" fill="{PLUM}"/><ellipse cx="132" cy="102" rx="5" ry="6.5" fill="{PLUM}"/>
<circle cx="70" cy="99" r="1.8" fill="#fff"/><circle cx="134" cy="99" r="1.8" fill="#fff"/>
<ellipse cx="52" cy="124" rx="9" ry="5" fill="#f6a3b8" opacity=".85"/><ellipse cx="148" cy="124" rx="9" ry="5" fill="#f6a3b8" opacity=".85"/>
<g stroke="#9c6f52" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".7"><path d="M100 40 v10 M100 58 v8"/><path d="M40 110 h8 M152 110 h8"/></g>'''))

# 12. shop small heart
S["shop-small"] = ("1.7in", svg(f'''
<defs><pattern id="gh2" width="18" height="18" patternUnits="userSpaceOnUse"><rect width="18" height="18" fill="#fff"/><rect width="9" height="18" fill="{PINK}" opacity=".45"/><rect width="18" height="9" fill="{PINK}" opacity=".45"/></pattern></defs>
<path d="M100 184 C 14 128 10 52 58 44 C 82 40 96 56 100 66 C 104 56 118 40 142 44 C 190 52 186 128 100 184 Z" fill="url(#gh2)" {O}/>
<rect x="34" y="92" width="132" height="44" rx="22" fill="#fff" {O}/>
<text x="100" y="122" text-anchor="middle" font-family="Fredoka" font-weight="700" font-size="22" fill="{PINK}">shop small</text>'''))

CSS = f'''@import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&display=swap");
*{{margin:0;padding:0;box-sizing:border-box}} body{{background:transparent;font-family:Fredoka;padding:20px;display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}}
.st{{display:inline-block}} .st svg{{display:block;width:100%;height:auto}}
.combo{{display:flex;flex-direction:column;align-items:center}}
.combo img{{display:block}}
.pill{{font:700 13pt Fredoka;color:{PLUM};padding:.05in .14in;border-radius:99px;border:2.5px solid {PLUM};white-space:nowrap;position:relative;z-index:2}}
.bubble{{font:700 15pt Fredoka;color:{PINK};background:#fff;padding:.04in .16in;border-radius:.2in;border:2.5px solid {PLUM};position:relative;z-index:2}}
.bubble::after{{content:"";position:absolute;left:58%;bottom:-.1in;width:.13in;height:.13in;background:#fff;border-right:2.5px solid {PLUM};border-bottom:2.5px solid {PLUM};transform:rotate(45deg)}}'''
html = "".join(f'<div class="st" id="{k}" style="width:{w}">{v}</div>' for k, (w, v) in S.items())
open(os.path.join(OUT, "stickers.html"), "w").write(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{html}</body></html>')
open(os.path.join(OUT, "order.txt"), "w").write("\n".join(S))
print(len(S), "stickers")
