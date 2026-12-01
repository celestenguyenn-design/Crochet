// Renders Etsy shop banner (3360x840) and shop icon (500x500) samples from print/etsy-shop/shop.html
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../print/etsy-shop");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 3400, height: 2600 } });
await p.goto("file://" + path.join(dir, "shop.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
for (const id of ["bannerA", "bannerB", "iconA", "iconB"]) await p.locator("#" + id).screenshot({ path: path.join(dir, `${id}.png`) });
await b.close();
