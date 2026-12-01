// Etsy order receipt banners (760x100 ratio) at 1x, 2x and 3x from print/etsy-shop/receipt.html
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../print/etsy-shop");
const b = await chromium.launch();
for (const s of [1, 2, 3]) {
  const p = await b.newPage({ viewport: { width: 800, height: 300 }, deviceScaleFactor: s });
  await p.goto("file://" + path.join(dir, "receipt.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  for (const id of ["rA", "rB"]) await p.locator("#" + id).screenshot({ path: path.join(dir, `receipt-banner-${id.slice(1)}-${760 * s}x${100 * s}.png`) });
}
await b.close();
