# Mascot freebie stickers

- **Sheet 1, cute (9):** just one more row… · thank you! · handmade hugs · hooked on crochet · happy mail! · made with love · flowers that never wilt · cozy season · shh… I'm crocheting
- **Sheet 2, goofy + Christmas (6):** rip it, rip it… (frogging) · MY YARN!! · I needed it, okay? · too many WIPs · it's fine. I'm fine. · merry & bright
- **Sheet 3, frog version (7):** the same jokes with a hand-drawn frog ("ribbit… rip it, rip it") plus "hooked on crochet". 
- **Sheet 4, sheep "Baa-d Crochet Habits" (8):** sheared for the cause · shh… I'm counting · oops… dropped a stitch · yarn > therapy · will crochet for snacks · has anyone seen my hook? · what yarn? ewe saw nothing · fleece navidad

- **Sheet 5, otters "Otterly Hooked" (8):** otterly obsessed · my significant otter · it's a work in progress · nap first, crochet later · you otter try crochet · emergency yarn pocket · gift deadline panic mode · otterly merry christmas

📮 **How to pack and mail them:** see [SHIPPING.md](SHIPPING.md).

Each sticker is about 2.4 in tall. `preview-sheet-1.png`, `preview-sheet-2.png`, `preview-sheet-3.png`, `preview-sheet-4.png` and `preview-sheet-5.png` show the grey cut lines.

## Cutting on the Cricut Joy Xtra (Print Then Cut)
1. In Design Space: **Upload → `cricut-sticker-sheet-1-6.75x9.25in.png`** (do sheets 2–5 the same way), choose **Complex**. The background is already clear, so just continue, then pick **Print Then Cut image**.
2. On the canvas, set the size to **6.75 in wide × 9.25 in tall** (lock the proportions) so the stickers print at their real size.
3. **Make It →** turn on **Add bleed → Send to printer**, and print on **matte printable sticker paper**.
4. Pick your sticker paper as the material. The Cricut cuts each sticker out along the white border.
   For peel-off sheets instead of loose stickers, use a "kiss cut" / lighter setting.
5. Optional: a thin matte self-adhesive laminate on top before cutting makes them waterproof.

Single stickers are in `individual/` if you want to print just a few, or make them bigger or smaller.

The mascot art lives in `assets/art/stickers/` (SpriteCook IDs in `assets/art/spritecook-assets.json`).

## Rebuilding
```
python3 tools/stickers/build.py && node tools/stickers/render.mjs && python3 tools/stickers/finish.py
```
