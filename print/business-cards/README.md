# hookedbyceleste business cards & bookmarks

Open `preview.png` to see every design.

## What's on them
- **Card front:** the chibi mascot, hookedbyceleste, "handmade crochet with love", what you make, @hookedbyceleste (Instagram & TikTok)
- **Card back:** QR codes for **my shop** (hookedbyceleste.com) and **Etsy**, plus "shop drops · commissions · free patterns".
  The top and bottom edges are a **cm ruler and an inch ruler**, so the card is a pocket ruler people keep in their project bag.
- **Bookmark (2 × 6 in):** front has the crocheting mascot and a QR code to the website. Back has a **US ↔ mm hook size chart** and a thank-you note. Crocheters keep these.

## Files
| File | Use it for |
|---|---|
| `sheet-cards-foldover.pdf` | **Easiest at home.** 4 cards per page, one side only. Cut on the crop marks, fold each card backwards on the little tick marks, then glue or laminate. Both sides always line up. |
| `sheet-cards-double-sided.pdf` | 10 cards per sheet. Page 1 = fronts, page 2 = backs. Print two-sided, flip on long edge. Cut on the crop marks with a paper trimmer. |
| `sheet-bookmarks-foldover.pdf` | 2 bookmarks per page, fold-over like the cards. |
| `cricut-card-foldover-300dpi.png` | Cricut **Print Then Cut** (3.5 × 4 in, rounded corners). The Cricut cuts the outline, you fold it in half. |
| `cricut-bookmark-foldover-300dpi.png` | Cricut **Print Then Cut** (4 × 6 in). The Cricut cuts it out, you fold it in half. |
| `card-front-300dpi.png`, `card-back-300dpi.png` | Single sides with rounded corners. |
| `card-*-square-corners-300dpi.png` | Single sides with square corners, for ordering from an online printer later. |

## Printing tips
- Always print at **100% / "Actual size"**, not "Fit to page". Otherwise the rulers are wrong and the cards come out the wrong size.
- Use **matte white cardstock**, 65–80 lb (glossy paper confuses the Cricut's sensor). Set the printer to "best" quality and paper type "cardstock" or "matte".
- **Cricut Joy Xtra:** in Design Space, upload the PNG as a **Print Then Cut** image and set the size to exactly 3.5 × 4 in (card) or 4 × 6 in (bookmark). Turn bleed on. Design Space fits as many as it can on a sheet (its Print Then Cut area is about 6.75 × 9.25 in).
- **Laminating:** cut and fold first, *then* laminate. Leave about 1/8 in of space between pieces in the pouch, then trim so a thin clear sealed edge stays around each one. Round the corners with scissors or a corner punch. Don't put laminated sheets through the Cricut: the shine stops it from reading the cut marks.
- **Bookmark tassel:** punch a hole near the top after laminating and loop through a little yarn tassel in your colours. Adding your own yarn makes it a keeper.

## Changing a link
Edit `WEBSITE` / `ETSY` at the top of `tools/business-cards/build.py`, then run:
```
python3 tools/business-cards/build.py && node tools/business-cards/render.mjs
```
