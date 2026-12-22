// Moving captions, doodles and quick zooms in the preview. Same math as studio/kinetic.py: change both together.
const KN = { star: "#ffd84d", R: 185, S: 1.5 };
const knNorm = w => String(w).replace(/[^\p{L}\p{N}_]/gu, "").toLowerCase();
const knStep = (n, c) => Math.min(0.16, Math.max(0.05, (c.end - c.start) * 0.35 / Math.max(1, n)));
function knWord(move, i, star, k) {
  if (k < 0) return null;
  const p = Math.min(1, k / 0.26); let s = 1, dy = 0, rot = (i % 2 ? -1 : 1) * (1.4 + (i * 37 % 10) / 7);
  if (move === "drop") dy = -90 * Math.exp(-6 * p) * Math.cos(9 * p) * (1 - p);
  else s = 0.3 + 0.7 * (1 - (1 - p) ** 3) + 0.22 * Math.sin(Math.PI * p) * (star ? 1.3 : 1);
  if (move === "wave") dy += 7 * Math.sin(2 * Math.PI * k * 0.9 - i * 0.8) * p;
  if (move === "wiggle" && star) rot += 5 * Math.sin(2 * Math.PI * k * 2.2) * Math.exp(-0.9 * k);
  return [s, dy, rot, Math.min(1, k / 0.07)];
}
function knLines(lines, color, edge, width, fill) {
  ctx.lineCap = ctx.lineJoin = "round";
  for (const [col, w] of [[edge, width * 2], [color, width]]) for (const ln of lines) {
    ctx.beginPath(); ln.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.strokeStyle = ctx.fillStyle = col; ctx.lineWidth = w; if (fill) ctx.fill(); ctx.stroke();
  }
}
function knCaption(L, c, T) {
  L = Object.assign({}, L, { size: Math.floor(L.size * 1.24) });
  const gap = Math.floor(L.size * 0.3), rows = []; let used = false;
  const wide = (w, hot) => { ctx.font = `${Math.floor(L.size * (hot ? 1.36 : 1))}px '${L.font}'`; return ctx.measureText(w).width; };
  ctx.save();
  for (const line of c.text.trim().split("\n")) {
    let cur = [], cw = 0;
    for (const w of line.split(/\s+/).filter(Boolean)) {
      const hot = !used && !!c.fx.star && knNorm(w) === knNorm(c.fx.star); used = used || hot;
      const ww = wide(w, hot);
      if (cur.length && cw + gap + ww > W * 0.88) { rows.push(cur); cur = []; cw = 0; }
      cur.push({ w, hot, ww, size: Math.floor(L.size * (hot ? 1.36 : 1)) }); cw += ww + (cw ? gap : 0);
    }
    if (cur.length) rows.push(cur);
  }
  const Y = (L.safe ? { top: 0.115, middle: 0.68, bottom: 0.66 } : { top: 0.115, middle: 0.74, bottom: 0.77 })[c.pos || "top"] ?? 0.115;
  let y = H * Y, i = 0; const n = rows.reduce((a, r) => a + r.length, 0), st = knStep(n, c), k0 = S.t - c.start;
  const out = c.end >= T ? 1 : Math.max(0, Math.min(1, (c.end - S.t) / 0.1));
  const edge = `rgb(${L.stroke || "208,88,126"})`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
  for (const row of rows) {
    const size = Math.max(...row.map(r => r.size)); let x = (W - row.reduce((a, r) => a + r.ww, 0) - gap * (row.length - 1)) / 2;
    for (const r of row) {
      const cx = x + r.ww / 2, cy = y + (size - r.size) * 0.8 + r.size * 0.65, s = knWord(c.fx.move, i, r.hot, k0 - i * st);
      if (s) {
        ctx.globalAlpha = s[3] * out;
        const p = Math.min(1, Math.max(0, (k0 - i * st - 0.22) / 0.3));
        if (r.hot && p > 0) knLines([Array.from({ length: 15 }, (_, u) => [cx - r.ww / 2 + r.ww * u / 14 * p, cy + r.size * 0.5 + 6 * Math.sin(u * p * 1.5)])], "#fff", edge, 8);
        ctx.save(); ctx.translate(cx, cy + s[1]); ctx.rotate(s[2] * Math.PI / 180); ctx.scale(s[0], s[0]);
        ctx.font = `${r.size}px '${L.font}'`; ctx.lineWidth = ((L.stroke_w || 7) + (r.hot ? 2 : 0)) * 2; ctx.strokeStyle = edge; ctx.strokeText(r.w, 0, 0);
        ctx.fillStyle = r.hot ? KN.star : `rgb(${L.fill})`; ctx.fillText(r.w, 0, 0); ctx.restore();
      }
      x += r.ww + gap; i++;
    }
    y += size * 1.12;
  }
  ctx.restore();
}
function knShape(kind, k, flip) {
  const p = Math.min(1, k / 0.38), f = flip ? -1 : 1, P = Math.PI;
  if (kind === "circle") return [[Array.from({ length: Math.floor(48 * p) + 2 }, (_, i) => { const a = -2.2 + 2 * P * 1.1 * i / 48; return [(1.15 + 0.05 * Math.sin(3 * a)) * Math.cos(a), (1 + 0.05 * Math.cos(2 * a) + 0.012 * i / 5) * Math.sin(a)]; })], false];
  if (kind === "arrow") {
    const out = [Array.from({ length: Math.floor(20 * Math.min(1, p * 1.4)) + 2 }, (_, i) => { const u = Math.min(1, i / 20), v = 1 - u; return [f * (v * v * 2 + 2 * u * v * 1.9 + u * u * 0.8), v * v * -1.5 + 2 * u * v * -0.5 + u * u * -0.35]; })];
    if (p > 0.7) out.push([[f * 1.18, -0.72], [f * 0.8, -0.35], [f * 1.28, -0.12]]);
    return [out, false];
  }
  if (kind === "burst") return [Array.from({ length: 10 }, (_, i) => { const a = 2 * P * i / 10 + 0.2, r = 1.05 + (i % 2 ? 0.42 : 0.6) * p; return [[Math.cos(a) * 1.05, Math.sin(a) * 1.05], [Math.cos(a) * r, Math.sin(a) * r]]; }), false];
  const out = [];
  if (kind === "sparkles") [[1.1, -0.8, 0.36], [-1.15, -0.55, 0.26], [0.95, 0.75, 0.22], [-0.8, 0.95, 0.3]].forEach(([x, y, r], i) => {
    const q = k - i * 0.1; if (q <= 0) return; r *= Math.min(1, q / 0.18) + 0.18 * Math.sin(q * 7);
    out.push(Array.from({ length: 9 }, (_, a) => [x + Math.cos(a * P / 4) * (a % 2 ? r * 0.34 : r), y + Math.sin(a * P / 4) * (a % 2 ? r * 0.34 : r)]));
  });
  if (kind === "hearts") [[0.75, -0.6, 0.26], [-0.85, -0.4, 0.2], [0.1, -1.05, 0.22]].forEach(([x, y, r], i) => {
    const q = k - i * 0.13; if (q <= 0) return; r *= Math.min(1, q / 0.18); x += 0.07 * Math.sin(q * 5 + i); y -= q * 0.35;
    out.push(Array.from({ length: 25 }, (_, j) => { const a = 2 * P * j / 24; return [x + r * Math.sin(a) ** 3, y - r * (13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 16]; }));
  });
  return [out, true];
}
function knDoodle() {
  const i = shotAt(S.t), s = S.p.shots[i], h = s && s.hit; if (!h || !h.doodle || h.doodle === "none") return;
  const k = S.t - starts()[i], q = k - h.at; if (q < 0 || q >= KN.S) return;
  const z = Math.max(1, zoomAt(s, k / s.dur)), hf = 0.5 / z, [fx, fy] = s.focus || [0.5, 0.5], cl = v => Math.min(Math.max(v, hf), 1 - hf);
  const cx = ((h.x - cl(fx)) * z + 0.5) * W, cy = ((h.y - cl(fy)) * z + 0.5) * H, b = Math.floor(q * 8);
  const [lines, fill] = knShape(h.doodle, q, cx > W * 0.5);
  ctx.save(); ctx.globalAlpha = Math.min(1, (KN.S - q) / 0.2);
  knLines(lines.map(ln => ln.map(([x, y], j) => [cx + x * KN.R + 2.5 * Math.sin(j * 2.1 + b * 1.7), cy + y * KN.R + 2.5 * Math.cos(j * 1.3 + b * 2.3)])),
    h.doodle === "sparkles" ? KN.star : h.doodle === "hearts" ? "rgb(255,160,190)" : "#fff", h.doodle === "hearts" ? "#fff" : "rgb(208,88,126)", fill ? 5 : 11, fill);
  ctx.restore();
}
// the planned sounds, for the preview (same picks as sounds() in studio/kinetic.py)
window.momentSounds = function () {
  const out = [], st = starts(), auto = { circle: "scribble", arrow: "scribble", burst: "pop", sparkles: "sparkle", hearts: "pop" };
  if (!S.p || (S.p.sfx || {}).smart === false) return out;
  const vol = { snip: 0.75, sparkle: 0.35, scribble: 0.5, whoosh: 0.45, boing: 0.4, ding: 0.4, rise: 0.35, boom: 0.5, shutter: 0.5 };
  S.p.shots.forEach((s, i) => {
    const h = s.hit;
    if (h) { const key = h.sound && h.sound !== "none" ? h.sound : auto[h.doodle] || (h.snap ? "pop" : null); if (key) out.push({ key, t: st[i] + h.at, volume: vol[key] || 0.45 }); }
    if (i && ["whip", "zoom"].includes(s.enter)) out.push({ key: "whoosh", t: st[i] - 0.08, volume: 0.45 });
  });
  for (const c of S.p.captions) if (c.fx && c.fx.star && c.text) {
    const ws = c.text.split(/\s+/).filter(Boolean), i = ws.findIndex(w => knNorm(w) === knNorm(c.fx.star)), t = c.start + i * knStep(ws.length, c);
    if (i >= 0 && out.every(o => Math.abs(o.t - t) > 0.35)) out.push({ key: "pop", t, volume: 0.28 });
  }
  return out;
};
(function () {
  const z0 = zoomAt;
  zoomAt = function (s, u) {
    const h = s.hit, k = u * (s.dur || 1);
    return z0(s, u) * (h && h.snap && k >= h.at ? 1 + 0.16 * (1 - (1 - Math.min(1, (k - h.at) / 0.18)) ** 3) : 1);
  };
  const cap = drawCaption;
  drawCaption = function (L, c, T) { return c.fx && c.pos !== "bottom2" ? knCaption(L, c, T) : cap(L, c, T); };
  const ov = window.drawOverlays;
  window.drawOverlays = function (cx) { knDoodle(); if (ov) ov(cx); };
})();
