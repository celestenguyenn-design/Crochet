import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/digital/extra");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 2400 } });
for (const k of ["frog", "sheep", "otter"]) {
  await p.goto("file://" + path.join(dir, k + ".html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.locator("#closeup").screenshot({ path: path.join(dir, `${k}-3-closeup.png`) });
  await p.locator("#how").screenshot({ path: path.join(dir, `${k}-4-how-it-works.png`) });
  await p.locator("#howweb").screenshot({ path: path.join(dir, `${k}-4-how-it-works-website.png`) });
}
await p.goto("file://" + path.join(dir, "bundle.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
await p.locator("#bundle").screenshot({ path: path.join(dir, "all-5-bundle-deal.png") });
await p.locator("#bundleweb").screenshot({ path: path.join(dir, "all-5-bundle-deal-website.png") });
await p.locator("#mascot").screenshot({ path: path.join(dir, "mascot-pack-cover-square.png") });
await b.close();
