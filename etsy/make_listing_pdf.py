import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, Preformatted, KeepTogether

out, photos = sys.argv[1], sys.argv[2:]
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=20, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, spaceBefore=12, spaceAfter=4, textColor=colors.HexColor("#7a3e9d"))
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=10.5, leading=14)
NOTE = ParagraphStyle("n", parent=B, backColor=colors.HexColor("#fff4d6"), borderPadding=6, borderColor=colors.HexColor("#e8c36a"), borderWidth=0.6, spaceBefore=4, spaceAfter=8)
COPY = ParagraphStyle("c", parent=ss["Code"], fontName="Helvetica", fontSize=10, leading=13.5, backColor=colors.HexColor("#f4f1f8"), borderPadding=8, leftIndent=4, rightIndent=4)

title = "Confused Duck Clay Keychain, Blue Penguin Keychain, Handmade Polymer Clay Charm, Cute Bag Charm, Kawaii Duck Gift, Stocking Stuffer"
desc = """Tiny handmade polymer clay keychains, in yellow and blue.

Pick your favorite: the Confused Duck (sunny yellow, wide-eyed, with his little tuft of hair) or the Cute Penguin (soft blue with rosy cheeks and a tiny bow). Or get both and share one with a friend.

DETAILS
• Hand-sculpted from polymer clay, painted and glazed by hand for a glossy finish
• Size: about [SIZE] tall (charm only)
• Comes ready to hang on keys, bags or backpacks
• Made to order, so each one is a little unique and may vary slightly from the photos

GREAT FOR
• Stocking stuffers and small gifts
• Matching keychains with a friend or partner
• Bag, backpack and pencil-case charms

PROCESSING & SHIPPING
• Made to order. Please allow [PROCESSING TIME] before it ships
• Packed with care in a small box so it arrives safely

CARE
• Polymer clay is sturdy but not unbreakable. Avoid dropping it on hard floors
• Wipe clean with a soft, dry cloth

Not a toy. Contains small parts, not suitable for children under 3.

Thank you for supporting my small shop!
More handmade plushies, keychains and patterns: @hookedbyceleste"""
tags = ["duck keychain", "penguin keychain", "clay keychain", "polymer clay charm", "kawaii keychain", "cute bag charm",
        "yellow duck gift", "blue penguin", "handmade keychain", "stocking stuffer", "gift for friend", "clay figurine", "backpack charm"]

s = [Paragraph("Etsy listing: Confused Duck &amp; Cute Penguin Clay Keychain", H1),
     Paragraph("For: Claude in the browser, creating a new listing in the hookedbyceleste Etsy shop.", B),
     Paragraph("<b>Instructions for Claude:</b> open Etsy Shop Manager, go to Listings, then <b>Add a listing</b>. Fill in each field "
               "exactly as written below. Copy the text in the shaded boxes word for word. Where a field says <b>ASK CELESTE</b>, "
               "stop and ask her, and don't guess. Do <b>not</b> click Publish: save it as a <b>draft</b> and let Celeste review it first.", NOTE),
     Paragraph("1. Photos", H2),
     Paragraph("Upload these 3 photos in this order (Celeste has them as files with these names; ask her to attach them if you can't reach them). Photo 1 is the thumbnail.", B),
     Spacer(1, 6)]
cells, caps = [], []
names = ["Photo 1: duck-penguin-1-both-watermarked.jpg", "Photo 2: duck-penguin-2-duck-watermarked.jpg", "Photo 3: duck-penguin-3-penguin-watermarked.jpg"]
for p in photos:
    cells.append(Image(p, width=2.1 * inch, height=2.1 * inch))
caps = [Paragraph(n.replace(": ", ":<br/>"), ParagraphStyle("cap", parent=B, fontSize=8, leading=10)) for n in names]
t = Table([cells, caps], colWidths=[2.3 * inch] * 3)
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
s += [t, Paragraph("Alt text for each photo: \"Handmade polymer clay keychain held in a hand\" (photo 1: \"yellow duck and blue penguin clay keychains\", photo 2: \"yellow duck clay keychain\", photo 3: \"blue penguin clay keychain\").", B)]

s += [Paragraph("2. Title", H2), Preformatted(title, COPY, maxLineLength=95)]
s += [Paragraph("3. About this listing", H2),
      Table([["Who made it?", "I did"], ["What is it?", "A finished product"], ["When was it made?", "Made to order"],
             ["Category", "Accessories > Keychains & Lanyards > Keychains"], ["Type", "Physical item"]],
            colWidths=[1.8 * inch, 4.9 * inch], style=TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 10)]))]
s += [Paragraph("4. Description", H2),
      Paragraph("Before pasting, replace <b>[SIZE]</b> and <b>[PROCESSING TIME]</b>: ASK CELESTE for both (for example \"1.25 in / 3 cm\" and \"3 to 5 business days\").", NOTE),
      Preformatted(desc, COPY, maxLineLength=100)]
s += [Paragraph("5. Price, quantity and variation", H2),
      Table([["Price", "$15.00 (same for both characters)"], ["Quantity", "ASK CELESTE (made to order; e.g. 5)"],
             ["Variation", "Add a variation called \"Character\" with two options: \"Confused Duck\" and \"Cute Penguin\". Same price for both. Link photo 2 to Confused Duck and photo 3 to Cute Penguin."],
             ["SKU", "leave blank"], ["Personalization", "off"]],
            colWidths=[1.8 * inch, 4.9 * inch], style=TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 10)]))]
s[-1]._argW = [1.8 * inch, 4.9 * inch]
# wrap long cell text
rows = s[-1]._cellvalues
for r in rows:
    r[1] = Paragraph(r[1], ParagraphStyle("cell", parent=B, fontSize=10, leading=12.5))
s += [Paragraph("6. Tags (13)", H2), Paragraph("Add each of these as its own tag:", B), Preformatted("\n".join(f"{i+1}. {t}" for i, t in enumerate(tags)), COPY)]
s += [KeepTogether([Paragraph("7. Materials", H2), Preformatted("polymer clay, acrylic paint, resin glaze, metal keychain ring", COPY)])]
s += [Paragraph("8. Shipping", H2), Paragraph("Use Celeste's existing shipping profile for small items if she has one; otherwise ASK CELESTE. Processing time: ASK CELESTE (same as in the description).", B)]
s += [Paragraph("Market check (Etsy, Dec 2026)", H2),
      Paragraph("Similar handmade clay keychains on Etsy: a polymer clay sad-duck keychain around $9, clay penguin keychains $12-$13 "
                "(EUR 12.99), a clay penguin bag charm around $20 (EUR 19.02), and crochet or resin duck keychains $14-$15. "
                "Most sit between $12 and $15, so <b>$15</b> is at the top of the usual range, which fits a hand-painted, resin-glazed piece. "
                "Sellers who do well avoid trademarked names and describe the character instead "
                "(for example \"Pocket Monster\" or \"Pip Penguin\"), which is why this listing says \"confused duck\" and \"blue penguin\".", B)]
s += [Paragraph("9. Before saving", H2),
      Paragraph("Do <b>not</b> put Pokémon character names (or the word \"Pokemon\") in the title, tags or description. Etsy removes listings for "
                "trademarked names, so the listing says \"confused duck\" and \"blue penguin\" on purpose. "
                "Then click <b>Save as draft</b> (not Publish) and tell Celeste it's ready to review.", NOTE)]
SimpleDocTemplate(out, pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                  title="Etsy listing - Confused Duck & Cute Penguin Clay Keychain").build(s)
print("wrote", out)
