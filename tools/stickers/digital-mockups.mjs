import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/digital");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 2400 } });
await p.goto("file://" + dir + "/mockups.html"); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
await p.locator("#cover").screenshot({ path: dir + "/listing-1-cover.png" });
await p.locator("#ipad").screenshot({ path: dir + "/listing-2-planner.png" });
await b.close();
