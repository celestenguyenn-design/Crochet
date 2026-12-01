import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../print/etsy-shop");
const b = await chromium.launch();
for (const s of [1,2]) { const p = await b.newPage({ viewport: { width: 800, height: 300 }, deviceScaleFactor: s });
  await p.goto("file://" + path.join(dir, "receipt.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  for (const id of ["rA","rB"]) await p.locator("#"+id).screenshot({ path: `${dir}/receipt-banner-${id.slice(1)}${s===2?"-2x-1520x200":"-760x100"}.png` }); }
await b.close();
