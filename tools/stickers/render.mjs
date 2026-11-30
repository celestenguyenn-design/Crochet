// Renders each sticker in print/stickers/stickers.html to a transparent 300 dpi PNG in print/stickers/raw/.
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import fs from "fs"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/stickers");
fs.mkdirSync(path.join(dir, "raw"), { recursive: true });
const b = await chromium.launch();
const p = await b.newPage({ deviceScaleFactor: 300 / 96, viewport: { width: 2500, height: 1600 } });
await p.goto("file://" + path.join(dir, "stickers.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
for (const id of fs.readFileSync(path.join(dir, "order.txt"), "utf8").split("\n").filter(l => l && l !== "---")) {
  await p.locator("#" + id).screenshot({ path: path.join(dir, "raw", id + ".png"), omitBackground: true });
}
await b.close(); console.log("rendered");
