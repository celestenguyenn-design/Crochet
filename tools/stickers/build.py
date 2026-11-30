#!/usr/bin/env python3
"""Mascot freebie stickers. Writes print/stickers/stickers.html + order.txt (sheets split by '---').
Then: node tools/stickers/render.mjs && python3 tools/stickers/finish.py"""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "print", "stickers"); SRC = os.path.join(OUT, "src"); os.makedirs(SRC, exist_ok=True)
ART = os.path.join(ROOT, "assets", "art")
PLUM, PINK = "#5b4463", "#e27aa8"
LAV, ROSE, MINT, BUTTER, SKY, XRED, PEACH = "#d9c6f5", "#ffd6e7", "#cdeccd", "#fbe7a1", "#cfe3f7", "#f7c1c1", "#ffdcc4"

# name: (image, caption, pill colour, style)   style "pill" = label above, "bubble" = speech bubble
SHEETS = [
  [  # cute
    ("one-more-row", "girl-sleepy.png", "just one more row…", LAV, "pill"),
    ("thank-you", "girl-thanks.png", "thank you!", "#fff", "bubble"),
    ("handmade-hugs", "stickers/girl-hug-bunny.png", "handmade hugs", ROSE, "pill"),
    ("hooked", "stickers/girl-hook-wand.png", "hooked on crochet", LAV, "pill"),
    ("happy-mail", "stickers/girl-gift-box.png", "happy mail!", "#fff", "bubble"),
    ("made-with-love", "stickers/girl-heart.png", "made with love", ROSE, "pill"),
    ("forever-flowers", "stickers/girl-tulips.png", "flowers that never wilt", MINT, "pill"),
    ("cozy-season", "stickers/girl-cocoa.png", "cozy season", PEACH, "pill"),
    ("shh-crocheting", "stickers/girl-focus-strawberry.png", "shh… I'm crocheting", SKY, "pill"),
  ],
  [  # goofy + christmas
    ("rip-it", "stickers/girl-frogging.png", "rip it, rip it…", MINT, "pill"),
    ("my-yarn", "stickers/girl-kitten-chase.png", "MY YARN!!", "#fff", "bubble"),
    ("needed-it", "stickers/girl-yarn-haul.png", "I needed it, okay?", BUTTER, "pill"),
    ("too-many-wips", "stickers/girl-too-many-wips.png", "too many WIPs", LAV, "pill"),
    ("im-fine", "stickers/girl-tangled.png", "it's fine. I'm fine.", SKY, "pill"),
    ("merry-bright", "stickers/girl-christmas-lights.png", "merry & bright", XRED, "pill"),
  ],
  [  # frog version of the goofy sheet (hand-drawn doodle style, handwritten captions)
    ("frog-rip-it", "stickers/frog/frog-rip-it.png", "ribbit… rip it, rip it", "#fff", "frog"),
    ("frog-my-yarn", "stickers/frog/frog-my-yarn.png", "MY YARN!!", "#fff", "frog"),
    ("frog-needed-it", "stickers/frog/frog-needed-it.png", "I needed it, okay?", "#fff", "frog"),
    ("frog-too-many-wips", "stickers/frog/frog-too-many-wips.png", "too many WIPs", "#fff", "frog"),
    ("frog-im-fine", "stickers/frog/frog-im-fine.png", "it's fine. I'm fine.", "#fff", "frog"),
    ("frog-merry", "stickers/frog/frog-merry.png", "merry & bright", "#fff", "frog"),
    ("frog-hooked", "stickers/frog/frog-base-b.png", "hooked on crochet", "#fff", "frog"),
  ],
  [  # sheep pack "Baa-d Crochet Habits" (new jokes, same hand-drawn style)
    ("sheep-sheared", "stickers/sheep/sheep-sheared.png", "sheared for the cause", "#fff", "frog"),
    ("sheep-counting", "stickers/sheep/sheep-counting.png", "shh… I'm counting", "#fff", "frog"),
    ("sheep-dropped-stitch", "stickers/sheep/sheep-dropped-stitch.png", "oops… dropped a stitch", "#fff", "frog"),
    ("sheep-therapy", "stickers/sheep/sheep-therapy.png", "yarn > therapy", "#fff", "frog"),
    ("sheep-snacks", "stickers/sheep/sheep-snacks.png", "will crochet for snacks", "#fff", "frog"),
    ("sheep-wheres-my-hook", "stickers/sheep/sheep-wheres-my-hook.png", "has anyone seen my hook?", "#fff", "frog"),
    ("sheep-secret-stash", "stickers/sheep/sheep-secret-stash.png", "what yarn? ewe saw nothing", "#fff", "frog"),
    ("sheep-fleece-navidad", "stickers/sheep/sheep-fleece-navidad.png", "fleece navidad", "#fff", "frog"),
  ],
  [  # otter pack "Otterly Hooked"
    ("otter-otterly-obsessed", "stickers/otter/otter-otterly-obsessed.png", "otterly obsessed", "#fff", "frog"),
    ("otter-significant-otter", "stickers/otter/otter-significant-otter.png", "my significant otter", "#fff", "frog"),
    ("otter-wip", "stickers/otter/otter-wip.png", "it's a work in progress", "#fff", "frog"),
    ("otter-nap", "stickers/otter/otter-nap.png", "nap first, crochet later", "#fff", "frog"),
    ("otter-you-otter", "stickers/otter/otter-you-otter.png", "you otter try crochet", "#fff", "frog"),
    ("otter-pocket-stash", "stickers/otter/otter-pocket-stash.png", "emergency yarn pocket", "#fff", "frog"),
    ("otter-speed", "stickers/otter/otter-speed.png", "gift deadline panic mode", "#fff", "frog"),
    ("otter-merry", "stickers/otter/otter-merry.png", "otterly merry christmas", "#fff", "frog"),
  ],
]

def cropped(rel):
    name = os.path.basename(rel)
    im = Image.open(os.path.join(ART, rel)).convert("RGBA")
    im = im.crop(im.split()[3].point(lambda a: 255 if a > 20 else 0).getbbox())
    im.save(os.path.join(SRC, name)); return "src/" + name, im.size

parts = []
for sheet in SHEETS:
    for key, img, cap, col, style in sheet:
        src, (w, h) = cropped(img)
        # same visual size: fit inside 1.95in x 1.9in
        scale = min(1.95 / w, 1.9 / h)
        cls = {"bubble": "bubble", "pill": "pill", "frog": "pill frog"}[style]
        lab = f'<div class="{cls}" style="background:{col}">{cap}</div>'
        parts.append(f'<div class="st" id="{key}">{lab}<img src="{src}" style="width:{w*scale:.3f}in;height:{h*scale:.3f}in"></div>')

CSS = f'''@import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Gaegu:wght@700&display=swap");
*{{margin:0;padding:0;box-sizing:border-box}} body{{background:transparent;padding:20px;display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start;width:2400px}}
.st{{display:flex;flex-direction:column;align-items:center}} .st img{{display:block;margin-top:-.04in}}
.pill{{font:700 12.5pt Fredoka;color:{PLUM};padding:.04in .14in;border-radius:99px;border:2.5px solid {PLUM};white-space:nowrap;position:relative;z-index:2}}
.frog{{font:700 15pt Gaegu;color:#4a2e22;border-color:#4a2e22;padding:.02in .14in .04in;border-radius:.16in;transform:rotate(-2deg)}}
.bubble{{font:700 14pt Fredoka;color:{PINK};padding:.03in .16in;border-radius:.2in;border:2.5px solid {PLUM};position:relative;z-index:2;white-space:nowrap}}
.bubble::after{{content:"";position:absolute;left:58%;bottom:-.08in;width:.12in;height:.12in;background:inherit;border-right:2.5px solid {PLUM};border-bottom:2.5px solid {PLUM};transform:rotate(45deg)}}'''
open(os.path.join(OUT, "stickers.html"), "w").write(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(parts)}</body></html>')
open(os.path.join(OUT, "order.txt"), "w").write("\n---\n".join("\n".join(s[0] for s in sh) for sh in SHEETS))
print(sum(map(len, SHEETS)), "stickers on", len(SHEETS), "sheets")
