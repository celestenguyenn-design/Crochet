// Etsy thumbnails are 4:3 — these 1600x1200 covers show fully in the shop grid.
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/digital");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 5000 } });
await p.goto("file://" + path.join(dir, "wide-covers.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(600);
for (const k of ["frog", "sheep", "otter", "bundle"]) await p.locator("#" + k).screenshot({ path: path.join(dir, `${k}-0-etsy-cover-wide.png`) });
await b.close();
