# hookedbyceleste business cards

Open `preview.png` to see the front and back.

- **Front:** the chibi mascot, hookedbyceleste, "handmade crochet with love", what you make, @hookedbyceleste (Instagram & TikTok).
- **Back:** a **10% off coupon, code HOOKED10** (website only, so people keep the card until they use it), QR codes labelled **My Website** (hookedbyceleste.com) and **Etsy** (hookedbyceleste.etsy.com), "shop drops & commissions", and a thank-you note.
- HOOKED10 is a live discount code in the shop (Admin → Marketing → Discount codes): 10% off any website order, unlimited uses, no expiry. Turning it off there makes the printed code stop working.

## Files
| File | Use it for |
|---|---|
| `sheet-cards-double-sided.pdf` | **Print at home.** 10 cards per sheet. Page 1 = fronts, page 2 = backs. |
| `card-front-300dpi.png`, `card-back-300dpi.png` | One card side each, rounded corners. |
| `card-*-square-corners-300dpi.png` | One card side each, square corners, for ordering from an online printer (Vistaprint, etc.). |

## Printing at home (double-sided)
1. Use **matte white cardstock** (65–110 lb, whatever your printer takes).
2. Print **page 1 only** at **100% / "Actual size"** (not "Fit to page", or the cards come out the wrong size).
3. Put the same sheet back in the printer so page 2 prints on the **back**, flipped on the **long edge**. Do a test on plain paper first and hold it up to a window to check the two sides line up.
4. Cut along the crop marks with a paper trimmer (or a ruler + craft knife). Cut each line all the way across the sheet.
5. Optional: laminate. Leave about 1/8 in between cards in the pouch, then trim so a thin clear sealed edge stays around each card. Round the corners with a corner punch or scissors.

The fronts are pink to the very edge and everything important sits away from the edges, so a little misalignment between the two sides won't show.

## Changing a link
Edit `WEBSITE` / `ETSY` / `CODE` at the top of `tools/business-cards/build.py`, then run:
```
python3 tools/business-cards/build.py && node tools/business-cards/render.mjs
```
