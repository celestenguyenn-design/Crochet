// Renders print/reel/reel.html frame by frame (30 fps) -> print/reel/frames/*.jpg, then ffmpeg -> mp4.
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright");
import path from "path"; import fs from "fs"; import { fileURLToPath } from "url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../print/reel");
const out = process.argv[2] || "/tmp/reel-frames"; fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
const etsy = process.argv[3] === "etsy"; await p.goto("file://" + path.join(dir, "reel.html") + (etsy ? "?etsy=1" : "")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
const D = await p.evaluate(() => window.DURATION); const fps = 30;
for (let f = 0; f * 1000 / fps <= D; f++) {
  await p.evaluate((t) => window.render(t), f * 1000 / fps);
  await p.screenshot({ path: path.join(out, `f${String(f).padStart(4, "0")}.jpg`), type: "jpeg", quality: 92 });
}
await b.close(); console.log("frames", out);
