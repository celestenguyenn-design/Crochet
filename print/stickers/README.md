# Freebie sticker set #2

`preview.png` shows the sheet with grey cut lines. There are 12 stickers, each about 1.5–2.25 in:
mascot logo badge, "just one more row…" (sleepy mascot), "thank you!" (waving mascot), yarn ball buddy, "hooked on you",
froggy, mushroom, "coffee & yarn" mug, "stitch happens", "handmade > mass made", bear, "shop small" gingham heart.

## Cutting on the Cricut Joy Xtra (Print Then Cut)
1. In Design Space: **Upload → `cricut-sticker-sheet-6.75x9.25in.png`**, choose **Complex**. The background is already clear, so just continue, then pick **Print Then Cut image**.
2. On the canvas, set the size to **6.75 in wide × 9.25 in tall** (lock the proportions). That's the largest Print Then Cut size on Letter paper, so the stickers print at their real size.
3. **Make It →** turn on **Add bleed**, then **Send to printer** and print on **printable sticker paper** (matte works best; glossy can confuse the sensor).
4. Material: choose your sticker paper setting (or "Printable Sticker Paper"). The Cricut cuts each sticker out along the white border.
   - Want peel-off sticker sheets instead of loose stickers? Use a "kiss cut" / lighter pressure setting so it cuts the sticker layer but not the backing.
5. Optional: a clear laminate sheet or self-adhesive overlay on top before cutting makes them waterproof. Use a thin, matte one so the Cricut can still read the marks.

Single stickers are in `individual/` if you only want to print some, or want to make them bigger or smaller.

## Rebuilding
```
python3 tools/stickers/build.py && node tools/stickers/render.mjs && python3 tools/stickers/finish.py
```
