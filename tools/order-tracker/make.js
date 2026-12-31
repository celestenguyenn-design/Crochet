// Renders the animated order-tracker pictures into assets/tracker/. Run: node tools/order-tracker/make.js
const { chromium } = require("playwright"), { execFileSync } = require("child_process"), fs = require("fs"), path = require("path"), os = require("os");
const N = 24, out = path.join(__dirname, "../../assets/tracker");
const NAMES = { shipping: ["new", "in_progress", "ready", "shipped"], pickup: ["new", "in_progress", "ready", "picked_up"], other: ["unknown", "cancelled"] };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1120, height: 430 } });
  await p.goto("file://" + path.join(__dirname, "tracker.html"));
  for (const [set, names] of Object.entries(NAMES)) for (let i = 0; i < names.length; i++) {
    const d = fs.mkdtempSync(path.join(os.tmpdir(), "trk")), n = set === "other" ? 1 : N;
    for (let f = 0; f < n; f++) {
      await p.evaluate(([s, i, t]) => draw(s, i, t), [set, i, f / N]);
      if (!f) await p.evaluate(() => document.fonts.ready);
      await p.screenshot({ path: `${d}/${String(f).padStart(2, "0")}.png` });
    }
    const file = path.join(out, set === "other" ? `${names[i]}.gif` : `${set}-${names[i]}.gif`);
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", "12.5", "-i", `${d}/%02d.png`, "-vf", "split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", file]);
    fs.rmSync(d, { recursive: true });
  }
  console.log(await p.evaluate(() => [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family).join()));
  await b.close();
})();
