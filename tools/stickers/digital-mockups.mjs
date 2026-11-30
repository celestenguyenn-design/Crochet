// Renders the Etsy listing photos for the digital sticker packs.
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/digital");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 2400 } });
for (const [html, prefix] of [["mockups.html", "listing"], ["mockups-sheep.html", "sheep-listing"], ["mockups-otter.html", "otter-listing"]]) {
  await p.goto("file://" + path.join(dir, html)); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.locator("#cover").screenshot({ path: path.join(dir, prefix + "-1-cover.png") });
  await p.locator("#ipad").screenshot({ path: path.join(dir, prefix + "-2-planner.png") });
}
await b.close();
