# FRAGILE box stickers

- **`cricut-fragile-big-6.75x9.25in.png` ← use this one (chosen 2026-12-07):** big red FRAGILE bar, 20 stickers (about 1.57 × 1.66 in each), Cricut Print Then Cut, clear background
- `fragile-samples.png`: the options shown (small stamp, big stamp, separate labels A/B/C; label PNGs not made into sheets)
- `cricut-fragile-sheet-6.75x9.25in.png`: Cricut Joy Xtra Print Then Cut, 20 stickers (about 1.56 × 1.73 in each), clear background
- `box-sticker-sheet.pdf` / `.png`: Letter sheet to print and cut by hand (20, grey cut lines)

Cricut: Upload → Complex → Print Then Cut image → size **6.75 × 9.25 in** → Make It → bleed on → print on matte printable sticker paper.

Rebuild the Cricut sheet: `python3 tools/stickers/cricut-fragile.py print/stickers/fragile/box-sticker-sheet.png print/stickers/fragile/cricut-fragile-sheet-6.75x9.25in.png`

Rebuild the big-stamp sheet (needs @fontsource/fredoka + chewy unpacked in a fonts folder; edit the path at the top of tools/stickers/fragile/samples.py and the art path S): `python3 tools/stickers/fragile/opt1_sheet.py`
