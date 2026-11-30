// Renders print/business-cards/*.html to 300 dpi PNGs (Cricut Print Then Cut) and Letter PDFs.
// Run after build.py:  node tools/business-cards/render.mjs
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/business-cards");
const browser = await chromium.launch();
const url = f => "file://" + path.join(dir, f);

// 96 CSS px per inch -> 300 dpi
const png = await browser.newPage({ deviceScaleFactor: 300 / 96, viewport: { width: 900, height: 900 } });
const pieces = [
  ["piece-card-front.html", "card-front-300dpi.png", true],
  ["piece-card-back.html", "card-back-300dpi.png", true],
  ["piece-card-foldover.html", "cricut-card-foldover-300dpi.png", true],
  ["piece-bookmark-foldover.html", "cricut-bookmark-foldover-300dpi.png", true],
  ["piece-card-front.html", "card-front-square-corners-300dpi.png", false],
  ["piece-card-back.html", "card-back-square-corners-300dpi.png", false],
];
for (const [src, out, round] of pieces) {
  await png.goto(url(src)); await png.evaluate(() => document.fonts.ready);
  await png.addStyleTag({ content: `body{background:transparent!important}` + (round ? `body>div{border-radius:.125in;overflow:hidden}` : "") });
  await png.waitForTimeout(300);
  await png.locator("body > div").first().screenshot({ path: path.join(dir, out), omitBackground: true });
  console.log("png", out);
}
const prev = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 1000, height: 700 } });
await prev.goto(url("preview.html")); await prev.evaluate(() => document.fonts.ready); await prev.waitForTimeout(300);
await prev.screenshot({ path: path.join(dir, "preview.png"), fullPage: true });

const pdf = await browser.newPage();
for (const name of ["sheet-cards-double-sided", "sheet-cards-foldover", "sheet-bookmarks-foldover"]) {
  await pdf.goto(url(name + ".html")); await pdf.evaluate(() => document.fonts.ready); await pdf.waitForTimeout(300);
  await pdf.pdf({ path: path.join(dir, name + ".pdf"), width: "8.5in", height: "11in", printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  console.log("pdf", name);
}
await browser.close();
