#!/usr/bin/env python3
"""Extra Etsy listing photos (close-up, how it works, bundle upsell) for each digital pack -> print/digital/extra/*.html
Then: node tools/stickers/extra-photos.mjs"""
import os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "print", "digital")
PACKS = {
  "frog":  dict(name="froggy crochet club", emoji="🐸", folder="frog-crochet-stickers", bg="#eef6e9", accent="#6a8f55", n=7,
               big=["frog-rip-it", "frog-my-yarn", "frog-needed-it"]),
  "sheep": dict(name="baa-d crochet habits", emoji="🐑", folder="baad-crochet-habits", bg="#f6efe4", accent="#b5835a", n=8,
               big=["sheep-wheres-my-hook", "sheep-sheared", "sheep-snacks"]),
  "otter": dict(name="otterly hooked", emoji="🦦", folder="otterly-hooked", bg="#e8f2f8", accent="#4f86a8", n=8,
               big=["otter-significant-otter", "otter-speed", "otter-you-otter"]),
}
CSS = """@import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Gaegu:wght@400;700&display=swap");
*{margin:0;padding:0;box-sizing:border-box} body{background:#fff}
.m{width:1200px;height:1200px;position:relative;overflow:hidden;font-family:Fredoka;color:#4a2e22}
h1{position:absolute;top:60px;width:100%;text-align:center;font:700 64px Gaegu;transform:rotate(-1.5deg)}
.sub{position:absolute;top:150px;width:100%;text-align:center;font:600 30px Fredoka}
.close{position:absolute;top:215px;left:10px;right:10px;bottom:30px;display:flex;align-items:center;justify-content:space-between}
.close img{width:395px;max-height:900px;object-fit:contain;filter:drop-shadow(0 8px 14px rgba(74,46,34,.2))}
.close img:nth-child(2){width:420px;transform:translateY(-40px)}
.steps{position:absolute;top:250px;left:110px;right:110px;display:flex;flex-direction:column;gap:30px}
.step{background:#fff;border:4px solid #4a2e22;border-radius:34px;padding:26px 34px;display:flex;align-items:center;gap:28px;box-shadow:0 8px 0 rgba(74,46,34,.12)}
.step .num{flex:none;width:84px;height:84px;border-radius:50%;color:#fff;font:700 44px Fredoka;display:flex;align-items:center;justify-content:center}
.step b{display:block;font:700 40px Gaegu;line-height:1.05}
.step span{font:500 26px Fredoka;opacity:.85}
.foot{position:absolute;bottom:56px;width:100%;text-align:center;font:600 26px Fredoka;opacity:.8}
.mascot{position:absolute;right:40px;bottom:30px;width:200px}
.trio{position:absolute;top:250px;left:50px;right:50px;display:flex;justify-content:space-between}
.trio .p{width:350px;border-radius:30px;padding:20px 10px 26px;text-align:center;border:4px solid #4a2e22}
.trio .p img{width:310px;height:330px;object-fit:contain}
.trio .p b{display:block;font:700 36px Gaegu;margin-top:6px}
.trio .p span{font:600 24px Fredoka;opacity:.8}
.price{position:absolute;top:830px;width:100%;text-align:center}
.price .big{font:700 120px Fredoka;color:#e27aa8;line-height:1}
.price .was{font:600 38px Fredoka;opacity:.6;text-decoration:line-through;margin-left:16px}
.price .save{display:inline-block;margin-top:16px;background:#e27aa8;color:#fff;border-radius:60px;padding:12px 40px;font:700 40px Fredoka}
.brand{position:absolute;right:28px;bottom:14px;font:600 20px Fredoka;opacity:.55}
"""
def page(body): return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>'
for key, p in PACKS.items():
    big = "".join(f'<img src="../{p["folder"]}/{n}.png">' for n in p["big"])
    closeup = f'''<div class="m" id="closeup" style="background:{p["bg"]}"><h1>{p["name"]} {p["emoji"]}</h1>
      <div class="sub" style="color:{p["accent"]}">hand-drawn style · funny captions · {p["n"]} stickers</div>
      <div class="close">{big}</div><div class="brand">@hookedbyceleste</div></div>'''
    first = f'{p["folder"]}/{p["big"][0]}.png'
    how = f'''<div class="m" id="how" style="background:{p["bg"]}"><h1>how it works</h1>
      <div class="sub" style="color:{p["accent"]}">instant digital download · no physical item shipped</div>
      <div class="steps">
       <div class="step"><div class="num" style="background:{p["accent"]}">1</div><div><b>buy & download</b><span>get the ZIP file right after checkout on Etsy</span></div></div>
       <div class="step"><div class="num" style="background:{p["accent"]}">2</div><div><b>save the {p["n"]} PNG stickers</b><span>clear backgrounds, white sticker border, pre-cropped</span></div></div>
       <div class="step"><div class="num" style="background:{p["accent"]}">3</div><div><b>drop into your planner</b><span>GoodNotes · Notability · Procreate · Canva · Zinnia</span></div></div>
      </div>
      <div class="foot">personal use only ♡ thank you for supporting a small shop</div>
      <div class="brand">@hookedbyceleste</div></div>'''
    how_web = f'''<div class="m" id="howweb" style="background:{p["bg"]}"><h1>how it works</h1>
      <div class="sub" style="color:{p["accent"]}">instant digital download · no physical item shipped</div>
      <div class="steps">
       <div class="step"><div class="num" style="background:{p["accent"]}">1</div><div><b>order & pay</b><span>check out right here on my website</span></div></div>
       <div class="step"><div class="num" style="background:{p["accent"]}">2</div><div><b>download your {p["n"]} stickers</b><span>the ZIP unlocks on your order page once payment is confirmed</span></div></div>
       <div class="step"><div class="num" style="background:{p["accent"]}">3</div><div><b>drop into your planner</b><span>GoodNotes · Notability · Procreate · Canva · Zinnia</span></div></div>
      </div>
      <div class="foot">personal use only ♡ thank you for supporting a small shop</div>
      <div class="brand">@hookedbyceleste</div></div>'''
    open(os.path.join(D, "extra", f"{key}.html"), "w").write(page(closeup + how + how_web))
# one shared bundle-upsell photo
cards = "".join(f'''<div class="p" style="background:{p["bg"]}"><img src="../{p["folder"]}/{p["big"][0]}.png"><b>{p["name"]}</b><span>{p["n"]} stickers</span></div>''' for p in PACKS.values())
bundle = f'''<div class="m" id="bundle" style="background:#fbf6ee"><h1>get all 3 packs</h1>
  <div class="sub" style="color:#c0678f">crochet critters bundle · 23 digital stickers</div>
  <div class="trio">{cards}</div>
  <div class="price"><span class="big">$8</span><span class="was">$10.50</span><br><span class="save">save $2.50 with the bundle</span></div>
  <div class="brand">@hookedbyceleste</div></div>'''
bundle_web = bundle.replace('id="bundle"', 'id="bundleweb"').replace('<span class="big">$8</span><span class="was">$10.50</span>', '<span class="big">$7</span><span class="was">$9</span>').replace("save $2.50 with the bundle", "save $2 with the bundle")
GIRLS = ["girl-v2", "girl-crochet", "girl-thanks", "cat-crochet", "flower-gift", "clay-baker", "girl-cart", "girl-sleepy", "girl-goodbye"]
mascot = f'''<div class="m" id="mascot" style="background-color:#fff0f6;background-image:linear-gradient(90deg,rgba(226,122,168,.13) 50%,transparent 50%),linear-gradient(rgba(226,122,168,.13) 50%,transparent 50%);background-size:60px 60px">
  <h1 style="font:700 74px Fredoka;color:#e27aa8;transform:none;top:56px">cute crochet girl stickers</h1>
  <div class="sub" style="top:156px"><span style="background:#d9c6f5;border-radius:40px;padding:6px 22px;color:#fff">9 stickers</span> <span style="background:#e27aa8;border-radius:40px;padding:6px 22px;color:#fff">printable + digital</span></div>
  <div style="position:absolute;top:240px;left:50px;right:50px;bottom:60px;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(3,1fr);place-items:center">
  {"".join(f'<img src="../../../assets/art/{g}.png" style="max-width:96%;max-height:300px;filter:drop-shadow(0 0 3px #fff) drop-shadow(0 0 3px #fff) drop-shadow(0 0 3px #fff) drop-shadow(0 6px 8px rgba(91,68,99,.2))">' for g in GIRLS)}
  </div><div class="brand">hookedbyceleste ♡</div></div>'''
open(os.path.join(D, "extra", "bundle.html"), "w").write(page(bundle + bundle_web + mascot))
print("ok")
