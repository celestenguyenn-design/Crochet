import base64, io, sys
from PIL import Image
ART = "/home/user/Crochet/assets/art/"
def b64(name, size=340):
    im = Image.open(ART + name).convert("RGBA"); im.thumbnail((size, size))
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=85)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
G = {k: b64(f"girl-{k}.png") for k in ["v2","crochet","thanks","sleepy","goodbye","cart"]}
SM = {k: b64(f"girl-{k}.png", 160) for k in ["v2","crochet","thanks","sleepy","goodbye","cart"]}

# ---------- SVG props ----------
burst = '''<svg viewBox="0 0 120 120" class="prop" style="top:4%;right:2%;width:38%"><polygon fill="#ff8fb1" stroke="#fff" stroke-width="4" points="60,4 70,30 98,20 88,48 116,60 88,72 98,100 70,90 60,116 50,90 22,100 32,72 4,60 32,48 22,20 50,30"/><text x="60" y="68" text-anchor="middle" font-family="Mali" font-weight="700" font-size="24" fill="#fff">NEW!</text></svg>'''
box = '''<svg viewBox="0 0 120 110" class="prop" style="bottom:2%;right:0;width:46%"><polygon points="10,35 60,15 110,35 60,55" fill="#e9c08f"/><polygon points="10,35 60,55 60,105 10,85" fill="#d9a46a"/><polygon points="110,35 60,55 60,105 110,85" fill="#c98f52"/><polygon points="33,26 83,46 83,52 33,32" fill="#f6e3c8"/><path d="M85 66c0-4 6-6 8-1 2-5 8-3 8 1 0 5-8 10-8 10s-8-5-8-10z" fill="#ff7aa2"/></svg>'''
openSign = '''<svg viewBox="0 0 140 90" class="prop" style="top:2%;left:30%;width:46%"><path d="M45 18 L70 2 L95 18" stroke="#8a6d5a" stroke-width="3" fill="none"/><circle cx="70" cy="3" r="3" fill="#8a6d5a"/><rect x="10" y="18" width="120" height="66" rx="14" fill="#fff" stroke="#ff8fb1" stroke-width="5"/><text x="70" y="45" text-anchor="middle" font-family="Mali" font-weight="700" font-size="16" fill="#d0577f">Custom orders</text><text x="70" y="72" text-anchor="middle" font-family="Mali" font-weight="700" font-size="22" fill="#d0577f">OPEN ✿</text></svg>'''
soldTag = '''<svg viewBox="0 0 150 70" class="prop" style="top:6%;left:2%;width:48%;transform:rotate(-8deg)"><rect x="4" y="4" width="142" height="62" rx="12" fill="#fff3f6" stroke="#b9a3c9" stroke-width="4" stroke-dasharray="7 5"/><text x="75" y="32" text-anchor="middle" font-family="Mali" font-weight="700" font-size="20" fill="#7d6a93">Sold out!</text><text x="75" y="54" text-anchor="middle" font-family="Mali" font-weight="600" font-size="13" fill="#7d6a93">back soon, promise</text></svg>'''
mailbox = '''<svg viewBox="0 0 110 130" class="prop" style="bottom:2%;right:0;width:36%"><rect x="50" y="70" width="10" height="58" fill="#8a6d5a"/><path d="M15 35a30 30 0 0 1 60 0v40H15z" fill="#a6d4f2"/><rect x="15" y="35" width="80" height="40" rx="4" fill="#8cc3ea"/><path d="M75 35v40h20V35a20 20 0 0 0-20 0z" fill="#6fb0de"/><rect x="88" y="10" width="5" height="34" fill="#ff7aa2"/><rect x="88" y="10" width="18" height="12" fill="#ff7aa2"/><rect x="25" y="47" width="36" height="22" rx="3" fill="#fff"/><path d="M25 47l18 12 18-12" stroke="#ccc" fill="none" stroke-width="2"/></svg>'''
priceTag = '''<svg viewBox="0 0 130 80" class="prop" style="top:6%;right:0;width:44%;transform:rotate(10deg)"><path d="M30 6h92a6 6 0 0 1 6 6v56a6 6 0 0 1-6 6H30L4 40z" fill="#ffe08a" stroke="#e7b84a" stroke-width="3"/><circle cx="24" cy="40" r="6" fill="#fff" stroke="#e7b84a" stroke-width="3"/><text x="78" y="36" text-anchor="middle" font-family="Mali" font-weight="700" font-size="22" fill="#9a6a14">SALE</text><text x="78" y="60" text-anchor="middle" font-family="Mali" font-weight="700" font-size="16" fill="#9a6a14">10% off</text></svg>'''

def card(img, props, title, note, cls=""):
    return f'''<div class="card {cls}"><div class="stage"><img src="{img}" alt="">{props}</div><h3>{title}</h3><p>{note}</p></div>'''

moments = "".join([
 card(G["v2"], burst, "“New listing!”", "Posts and reels when something new goes up. On the real one she’d be <b>holding up</b> the new item."),
 card(G["cart"], box, "“Order packed 📦”", "Packing-day posts and Stories. Real one: she’s taping a box shut with a heart sticker."),
 card(G["crochet"], openSign, "“Custom orders open”", "For when you reopen requests after Dec 21. Real one: she’s flipping a little shop sign."),
 card(G["thanks"], soldTag, "“Sold out”", "Website badge on sold-out items + a “back soon” post. Real one: an empty basket, still smiling."),
 card(G["goodbye"], mailbox, "“Shipping day”", "“Your orders are on their way!” posts. Real one: she’s dropping boxes in a mailbox."),
 card(G["v2"], priceTag, "“Sale!”", "For sales and the HOOKED10 / sign-up codes. Real one: she’s hugging a giant price tag."),
])

have = "".join(f'<figure><img src="{SM[k]}" alt=""><figcaption>{n}</figcaption></figure>' for k,n in
  [("v2","Main"),("crochet","Crocheting"),("thanks","Thank you"),("sleepy","Sleepy"),("goodbye","Waving"),("cart","Shopping")])

hearts = "".join(f'<span class="heart" style="left:{l}%;animation-delay:{d}s;font-size:{s}px">♥</span>' for l,d,s in
  [(8,0,22),(22,1.2,16),(78,.6,26),(88,1.8,18),(50,2.4,20),(65,.3,14)])
bears = '''<svg viewBox="0 0 220 170" style="width:100%;height:100%"><g><circle cx="65" cy="62" r="34" fill="#c99a72"/><circle cx="40" cy="34" r="12" fill="#c99a72"/><circle cx="90" cy="34" r="12" fill="#c99a72"/><circle cx="40" cy="34" r="6" fill="#f2c4b0"/><circle cx="90" cy="34" r="6" fill="#f2c4b0"/><ellipse cx="65" cy="74" rx="14" ry="10" fill="#f1dcc6"/><circle cx="54" cy="58" r="3.5" fill="#3b2b25"/><circle cx="76" cy="58" r="3.5" fill="#3b2b25"/><ellipse cx="65" cy="70" rx="4" ry="3" fill="#3b2b25"/><circle cx="46" cy="70" r="5" fill="#ffb3c6" opacity=".7"/><circle cx="84" cy="70" r="5" fill="#ffb3c6" opacity=".7"/><ellipse cx="65" cy="128" rx="30" ry="34" fill="#c99a72"/><ellipse cx="65" cy="132" rx="17" ry="20" fill="#f1dcc6"/></g>
<g><circle cx="155" cy="62" r="34" fill="#f3efe9"/><circle cx="130" cy="34" r="12" fill="#f3efe9"/><circle cx="180" cy="34" r="12" fill="#f3efe9"/><circle cx="130" cy="34" r="6" fill="#ffc9d6"/><circle cx="180" cy="34" r="6" fill="#ffc9d6"/><ellipse cx="155" cy="74" rx="14" ry="10" fill="#fff"/><path d="M140 58q4-5 8 0M162 58q4-5 8 0" stroke="#3b2b25" stroke-width="3" fill="none" stroke-linecap="round"/><ellipse cx="155" cy="70" rx="4" ry="3" fill="#3b2b25"/><circle cx="136" cy="70" r="5" fill="#ffb3c6" opacity=".8"/><circle cx="174" cy="70" r="5" fill="#ffb3c6" opacity=".8"/><ellipse cx="155" cy="128" rx="30" ry="34" fill="#f3efe9"/><ellipse cx="155" cy="132" rx="17" ry="20" fill="#fff"/></g>
<path d="M92 118q18 12 36 0" stroke="#b58b66" stroke-width="12" fill="none" stroke-linecap="round"/><path d="M110 92c0-8 11-11 14-2 3-9 14-6 14 2 0 10-14 18-14 18s-14-8-14-18z" transform="translate(-14 -12)" fill="#ff5d8f"/></svg>'''
cursor_svg = "data:image/svg+xml;utf8," + '''<svg xmlns='http://www.w3.org/2000/svg' width='40' height='40' viewBox='0 0 40 40'><path d='M2 2 L14 30 L18 18 L30 14 Z' fill='%23ff5d8f' stroke='white' stroke-width='2'/><path d='M24 28c0-3 4-4 5-1 1-3 5-2 5 1 0 4-5 7-5 7s-5-3-5-7z' fill='%23ff5d8f' stroke='white' stroke-width='1.5'/></svg>'''

valentine = f'''
<div class="card"><div class="stage vday">{hearts}<img src="{G["thanks"]}" alt=""></div><h3>Mascot in love</h3><p>For the homepage banner + the sign-up pop-up in February. Real one: she’s hugging a big heart with your couple keychain on it.</p></div>
<div class="card"><div class="stage vday" style="padding:14px">{bears}</div><h3>Couple bears</h3><p>Matches your bestselling couple keychain set. Works as a freebie sticker in orders and an Instagram post.</p></div>
<div class="card"><div class="stage vday cursorDemo" style="cursor:url(&quot;{cursor_svg}&quot;) 2 2, auto"><div class="hoverme">Move your mouse<br>over this box 💕</div></div><h3>Valentine’s mouse pointer</h3><p>Like your Package Panda pointer, swapped in for February. Real one: a tiny bear carrying a heart, animated.</p></div>
'''

anim = f'''
<div class="card"><div class="stage"><div class="popwrap"><img class="pop" src="{G["v2"]}" alt="">{burst.replace('class="prop"','class="prop burstanim"')}</div></div><h3>Reel intro: “New listing!”</h3><p>2-second clip at the start of a reel. Real one moves frame by frame: she jumps up and the sign pops.</p></div>
<div class="card"><div class="stage"><img class="wave" src="{G["goodbye"]}" alt="">{mailbox.replace('class="prop"','class="prop slidein"')}</div><h3>Reel ending: “Shipping day”</h3><p>Closing shot: “Orders are on their way!” Real one: she waves while the box slides into the mailbox.</p></div>
'''

def tile(theme):
    if theme=="a":
        s = '''<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><rect width='160' height='160' fill='#fdf7ef'/>
<g transform='translate(30 34)'><path d='M0 18v-8q4-12 8-6 4-6 8 6v8q-8 6-16 0z' fill='#ffb3c6'/><path d='M8 18v22' stroke='#8fc49a' stroke-width='3'/><path d='M8 32q-8-6-10 2' stroke='#8fc49a' stroke-width='3' fill='none'/></g>
<g transform='translate(110 100)'><path d='M0 18v-8q4-12 8-6 4-6 8 6v8q-8 6-16 0z' fill='#ffe08a'/><path d='M8 18v22' stroke='#8fc49a' stroke-width='3'/></g>
<g transform='translate(112 28)'><circle r='14' fill='#c9b8ea'/><path d='M-12-5q12 6 24 0M-13 4q13 6 26 0M-6-12q6 12 0 24' stroke='#fff' stroke-width='2' fill='none'/><path d='M12 8q14 10 4 20' stroke='#c9b8ea' stroke-width='2' fill='none'/></g>
<g transform='translate(40 118)'><circle r='12' fill='#a8dcc8'/><path d='M-10-4q10 5 20 0M-11 4q11 5 22 0' stroke='#fff' stroke-width='2' fill='none'/></g>
<circle cx='80' cy='80' r='3' fill='#ffb3c6'/><circle cx='150' cy='150' r='2.5' fill='#c9b8ea'/><circle cx='12' cy='86' r='2.5' fill='#a8dcc8'/></svg>'''
    else:
        s = '''<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><rect width='140' height='140' fill='#f4fbf6'/>
<g transform='translate(35 35)' fill='#ffc9d6'><circle cx='0' cy='-9' r='8'/><circle cx='9' cy='0' r='8'/><circle cx='0' cy='9' r='8'/><circle cx='-9' cy='0' r='8'/><circle r='5' fill='#ffe08a'/></g>
<g transform='translate(105 105)' fill='#d6ccf2'><circle cx='0' cy='-8' r='7'/><circle cx='8' cy='0' r='7'/><circle cx='0' cy='8' r='7'/><circle cx='-8' cy='0' r='7'/><circle r='4' fill='#ffe08a'/></g>
<path d='M95 30q10-14 20 0q-10 8-20 0z' fill='#a8dcc8'/><path d='M25 100q10-14 20 0q-10 8-20 0z' fill='#a8dcc8'/>
<circle cx='70' cy='70' r='2.5' fill='#ffb3c6'/><circle cx='120' cy='60' r='2' fill='#c9b8ea'/></svg>'''
    return "data:image/svg+xml;utf8," + s.replace("#","%23").replace("\n","")

spring = f'''
<div class="card wide"><div class="stage site" style="background-image:url(&quot;{tile("a")}&quot;)"><div class="panel"><b>hookedbyceleste</b><span>Handmade crochet, clay &amp; flowers</span><div class="fakebtn">Shop now</div></div></div><h3>Spring option A: tulips &amp; yarn</h3><p>Warm cream with tulips and little yarn balls. Your shop stays readable on the white panel, like the gingham one now.</p></div>
<div class="card wide"><div class="stage site" style="background-image:url(&quot;{tile("b")}&quot;)"><div class="panel"><b>hookedbyceleste</b><span>Handmade crochet, clay &amp; flowers</span><div class="fakebtn">Shop now</div></div></div><h3>Spring option B: soft blossoms</h3><p>Mint with little blossoms and leaves. Calmer and lighter.</p></div>
'''

html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SpriteCook credit plan: free preview</title>
<link href="https://fonts.googleapis.com/css2?family=Mali:wght@500;600;700&display=swap" rel="stylesheet">
<style>
body{{margin:0;font-family:Mali,system-ui,sans-serif;background:#fbf6f2;color:#4a3b38;font-size:17px;line-height:1.5}}
main{{max-width:1080px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-size:32px;margin:0 0 6px}} h2{{font-size:25px;margin:44px 0 4px}} .lead{{margin:0 0 6px;font-size:18px}}
.cost{{display:inline-block;background:#ffe3ea;color:#a8486b;border-radius:99px;padding:2px 14px;font-weight:700;font-size:15px;margin-left:8px;vertical-align:middle}}
.note{{background:#fff;border:2px dashed #e8cfd6;border-radius:16px;padding:14px 18px;margin:14px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px;margin-top:16px}}
.card{{background:#fff;border-radius:20px;padding:16px;box-shadow:0 4px 18px #00000010}} .card.wide{{grid-column:span 1}}
.card h3{{margin:12px 0 4px;font-size:20px}} .card p{{margin:0;font-size:16px;color:#6b5a56}}
.stage{{position:relative;height:280px;border-radius:14px;background:#fff7f9;overflow:hidden;display:flex;align-items:flex-end;justify-content:center}}
.stage img{{height:96%;position:relative}} .prop{{position:absolute;filter:drop-shadow(0 3px 4px #0002)}}
.have{{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}} .have figure{{margin:0;background:#fff;border-radius:14px;padding:8px;text-align:center;width:120px}}
.have img{{width:100%}} .have figcaption{{font-size:15px}}
.vday{{background:linear-gradient(#ffe9ef,#fff5f7)}} .heart{{position:absolute;bottom:-20px;color:#ff6f9a;animation:float 4.5s linear infinite;z-index:2}}
@keyframes float{{0%{{transform:translateY(0);opacity:0}}15%{{opacity:1}}100%{{transform:translateY(-300px);opacity:0}}}}
.cursorDemo{{align-items:center}} .hoverme{{font-size:20px;font-weight:700;color:#c2557d;text-align:center}}
.popwrap{{position:relative;height:96%;display:flex;justify-content:center}} .pop{{height:100%;animation:pop 2.6s ease-in-out infinite}}
@keyframes pop{{0%{{transform:translateY(40px) scale(.85);opacity:0}}20%{{transform:translateY(-14px) scale(1.02);opacity:1}}30%,85%{{transform:translateY(0) scale(1)}}100%{{opacity:1}}}}
.burstanim{{animation:burst 2.6s ease-in-out infinite}} @keyframes burst{{0%,25%{{transform:scale(0) rotate(-40deg)}}38%{{transform:scale(1.2) rotate(8deg)}}45%,100%{{transform:scale(1) rotate(0)}}}}
.wave{{transform-origin:50% 100%;animation:wave 1.6s ease-in-out infinite}} @keyframes wave{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(-3deg)}}}}
.slidein{{animation:slide 3s ease-in-out infinite}} @keyframes slide{{0%{{transform:translateX(120%)}}30%,90%{{transform:translateX(0)}}100%{{transform:translateX(0);opacity:0}}}}
.site{{background-size:160px;align-items:center}} .panel{{background:#fff;border-radius:16px;padding:10px 22px;max-width:62%;font-size:14px;text-align:center;box-shadow:0 4px 16px #0001;display:flex;flex-direction:column;gap:6px}}
.panel b{{font-size:19px;color:#d0577f}} .fakebtn{{background:#ff8fb1;color:#fff;border-radius:99px;padding:6px 18px;font-weight:700;margin-top:6px}}
.total{{background:#fff;border-radius:20px;padding:18px 22px;margin-top:40px;box-shadow:0 4px 18px #00000010}} .total td{{padding:4px 14px 4px 0}}
</style></head><body><main>
<h1>Your SpriteCook credit plan: free preview</h1>
<p class="lead">These are rough mock-ups I put together from your existing mascot art plus simple drawn props. <b>No credits were used.</b></p>
<div class="note">🖍️ <b>How to read this:</b> the props (signs, boxes, hearts) are pasted on top. In the real SpriteCook versions she’d be <b>drawn actually holding or doing</b> the thing, in the same soft style as your mascot.</div>

<h2>Poses you already have <span class="cost">already paid for</span></h2>
<p>These are all done and animated, so I took them <b>out</b> of the plan:</p>
<div class="have">{have}</div>

<h2>1. Mascot “shop moments” <span class="cost">6 new poses · ~96 credits</span></h2>
<p>Ready-made pictures for the things you post over and over. Use them in reels, Instagram/Facebook posts, Stories, YouTube Shorts and on the website.</p>
<div class="grid">{moments}</div>

<h2>2. Valentine’s pack <span class="cost">~116 credits</span></h2>
<p>Valentine’s is your next big gift season, and the couple keychain is your bestseller.</p>
<div class="grid">{valentine}</div>

<h2>3. Animated clips for reels <span class="cost">4 clips · ~80 credits</span></h2>
<p>Moving versions of the new poses, for reel intros and endings. The two below are just my wiggle effects. The real ones move properly.</p>
<div class="grid">{anim}</div>

<h2>4. Spring website background <span class="cost">2 patterns · ~32 credits</span></h2>
<p>For after the holidays, so the site doesn’t look Christmassy in March. Same idea as your winter one, but spring.</p>
<div class="grid">{spring}</div>

<div class="total"><h2 style="margin-top:0">Total</h2><table>
<tr><td>Shop moments (6 pictures)</td><td>~96</td></tr><tr><td>Valentine’s pack (5–6 pictures + pointer)</td><td>~116</td></tr>
<tr><td>Animated reel clips (4)</td><td>~80</td></tr><tr><td>Spring backgrounds (2)</td><td>~32</td></tr>
<tr><td><b>Total</b></td><td><b>~324 of your 360</b></td></tr></table>
<p>About 36 credits would be left, enough for 2 extra pictures of your choice (for example another Valentine’s pose or an Easter one). Costs are estimates from what earlier pictures cost.</p></div>
</main></body></html>'''
out = sys.argv[1]; open(out,"w").write(html); print(len(html)//1024, "KB")
