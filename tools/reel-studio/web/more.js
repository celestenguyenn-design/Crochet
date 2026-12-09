/* Reel Studio, more: AI narrator, stickers & text effects, split screen / PiP, cover maker,
   send to phone, variations, hook & caption writer, what's-working report. */
"use strict";
const M = { voice: "heart", narr: null, sample: null };

// ---------------------------------------------------------------- AI voice narrator
async function openNarrator() {
  $("#narrModal").classList.remove("hidden");
  M.narr = await api("/api/narrator");
  const vo = S.p.voiceover;
  if (vo && vo.narrator && vo.script && !$("#narrScript").value) { $("#narrScript").value = vo.script; M.voice = vo.voice || M.voice; }
  renderNarrator();
}
function renderNarrator() {
  const st = M.narr || {};
  $("#narrSetup").classList.toggle("hidden", !!st.ready);
  const g = $("#narrVoices"); g.innerHTML = "";
  for (const v of st.voices || []) {
    const d = document.createElement("div"); d.className = "voice" + (M.voice === v.id ? " active" : "");
    d.innerHTML = `<button class="play-mini" title="Hear it">▶</button><span></span>`;
    $("span", d).textContent = v.name;
    d.onclick = () => { M.voice = v.id; renderNarrator(); };
    $("button", d).onclick = e => { e.stopPropagation(); playSample(v.id, e.target); };
    g.append(d);
  }
  countWords();
}
function playSample(id, btn) {
  if (M.sample) M.sample.pause();
  btn.textContent = "…";
  M.sample = new Audio(`/api/narrator/sample/${id}?t=${M.narr.ready ? "k" : "w"}`);
  M.sample.oncanplay = () => { btn.textContent = "▶"; };
  M.sample.play().catch(() => { btn.textContent = "▶"; });
}
function countWords() {
  const n = ($("#narrScript").value.match(/\S+/g) || []).length, secs = n / 2.6, T = total();
  $("#narrCount").textContent = n ? `${n} words ≈ ${secs.toFixed(0)}s spoken · reel is ${T.toFixed(0)}s${secs > T * 1.25 ? " (a bit long: trim it or it'll be sped up)" : ""}` : "";
}
function narrIdea() {
  // a quick starter script from the reel's own captions (the ✨ writer makes fancier ones)
  const caps = S.p.captions.filter(c => c.text && c.pos === "top" && !c.auto).map(c => c.text.replace(/\n/g, " "));
  const name = S.p.name.replace(/\b(reel|test|new)\b/gi, "").trim() || "this little piece";
  const lines = [`Let's make ${/^(a|an|the|my)\b/i.test(name) ? name : "a " + name} together.`];
  for (const c of caps.slice(1, 4)) lines.push(c.charAt(0).toUpperCase() + c.slice(1) + (/[.!?]$/.test(c) ? "" : "."));
  if (lines.length < 3) lines.push("First the shape, then all the tiny details.");
  lines.push("Would you keep it, or gift it?");
  $("#narrScript").value = lines.join("\n"); countWords();
}
async function narrSetup() {
  const bar = $("#narrProgress"); bar.classList.remove("hidden");
  try { const j = await api("/api/narrator/setup", { method: "POST" }); M.narr = await watchJob(j.id, (f, m) => setBar(bar, f, m)); bar.classList.add("hidden"); renderNarrator(); toast("AI voice is ready ✦"); }
  catch (e) { setBar(bar, 1, "Setup didn't finish: " + e.message); }
}
async function narrGo() {
  const script = $("#narrScript").value.trim(); if (!script) return toast("Type what the narrator should say first");
  const bar = $("#narrProgress"); bar.classList.remove("hidden"); $("#narrGo").disabled = true;
  try {
    const j = await api(`/api/projects/${S.pid}/narrate`, { method: "POST", body: JSON.stringify({ script, voice: M.voice, speed: +$("#narrSpeed").value, fit: $("#narrFit").checked, captions: $("#narrCaps").checked }) });
    const r = await watchJob(j.id, (f, m) => setBar(bar, f, m));
    S.hist.push(JSON.stringify(S.p)); S.p = await api(`/api/projects/${S.pid}`); renderAll();
    bar.classList.add("hidden"); $("#narrModal").classList.add("hidden");
    toast(`Voiceover ready: ${r.seconds}s${r.speed > 1.01 ? ` (sped up to ${r.speed}x to fit)` : ""}${$("#narrCaps").checked ? `, ${r.captions} captions` : ""} 🗣`, 5000);
    seek(0);
  } catch (e) { setBar(bar, 1, "Didn't work: " + e.message); }
  $("#narrGo").disabled = false;
}

// extra timeline lanes and panels: called at the end of every timeline redraw
const laneRenderers = [];
window.timelineExtras = function () { for (const f of laneRenderers) f(); };
laneRenderers.push(function voiceLane() {
  const vo = S.p.voiceover; if (!vo || !vo.file) return;
  const d = document.createElement("div"); d.className = "aud vo-lane";
  d.style.left = (vo.start || 0) * pps() + "px"; d.style.width = Math.max(40, (vo.seconds || 6) * pps()) + "px";
  d.textContent = (vo.narrator ? "🗣 " : "🎙 ") + (vo.narrator ? (vo.script || "").replace(/\s+/g, " ").slice(0, 80) : "voiceover");
  d.title = vo.narrator ? "AI narrator · click to edit" : "Voiceover · click to re-record";
  d.onclick = () => vo.narrator ? openNarrator() : openVo();
  $("#audioTrack").append(d);
});
const inspectors = {};
window.extraInspector = el => (inspectors[S.sel.type] || (() => { S.sel = null; renderInspector(); }))(el);

// ---------------------------------------------------------------- stickers & text effects
// Every sticker is a transparent PNG on the server (emoji and styled text are drawn here in the
// browser, so they look the same in the export). ovAnim mirrors studio/overlays.py.
const OV_ANIMS = { none: "None", pop: "Pop in", bounce: "Bounce in", spin: "Spin in", slide: "Slide up", wipe: "Type on (wipe)", float: "Float", wiggle: "Wiggle", pulse: "Pulse", shake: "Shake" };
const EMOJI = ["🧶", "🐼", "💖", "✨", "🌸", "🎀", "🍓", "🧸", "⭐", "🥹", "😍", "👀", "💯", "🎁", "🛍️", "🌈", "☁️", "🍄", "🐻", "🐱", "🐰", "🦋", "🌷", "🔥", "👇", "➡️", "💬", "📦", "🪡", "🎨", "🫶", "🥺", "🐸", "🍰", "🌙", "💌"];
const BADGES = [["NEW ✨", "pill"], ["sold out!", "pop3d"], ["link in bio", "pill"], ["handmade 🤍", "bubble"], ["shop open", "neon"], ["wait for it…", "outline"], ["sound on 🔊", "pill"], ["part 2?", "rainbow"]];
const TX_STYLES = {
  bubble: "Bubble", pill: "Label", neon: "Neon", rainbow: "Rainbow", outline: "Outline", pop3d: "3D pop",
};
const ovImgs = {};
const stickerUrl = f => `/api/projects/${S.pid}/stickers/${encodeURIComponent(f)}`;
function ovImg(file) {
  if (ovImgs[file]) return ovImgs[file];
  const im = new Image(); im.onload = () => drawFrame(); im.src = stickerUrl(file); return (ovImgs[file] = im);
}
function ovAnim(o, t) {
  const a = +o.start || 0, b = +o.end || 0, k = t - a, kind = o.anim || "pop";
  let s = 1, dx = 0, dy = 0, rot = 0, wipe = 1, alpha = Math.min(1, k / 0.12) * Math.min(1, (b - t) / 0.12);
  if (kind === "pop") { const p = Math.min(1, k / 0.25); s = 0.4 + 0.6 * (1 - (1 - p) ** 3) + 0.08 * Math.sin(Math.PI * p); }
  else if (kind === "bounce") { const p = Math.min(1, k / 0.5); s = 1 + 0.25 * Math.exp(-5 * p) * Math.cos(12 * p) - 0.25 * (1 - p) ** 6; }
  else if (kind === "spin") { const p = Math.min(1, k / 0.6), e = 1 - (1 - p) ** 3; s = 0.3 + 0.7 * e; rot = -360 * (1 - e); }
  else if (kind === "slide") { const p = Math.min(1, k / 0.4); dy = 0.25 * (1 - p) ** 3; alpha *= p; }
  else if (kind === "wipe") wipe = Math.min(1, k / Math.max(0.4, Math.min(1.2, (b - a) * 0.4)));
  else if (kind === "float") dy = -0.012 * Math.sin(2 * Math.PI * k / 2.2);
  else if (kind === "wiggle") rot = 8 * Math.sin(2 * Math.PI * k * 1.6);
  else if (kind === "pulse") s = 1 + 0.07 * Math.sin(2 * Math.PI * k * 1.8);
  else if (kind === "shake") dx = 0.006 * Math.sin(2 * Math.PI * k * 9) * Math.exp(-1.2 * (k % 1.5));
  return { s, dx, dy, rot, alpha: Math.max(0, alpha), wipe };
}
function ovBox(o, im) { // un-animated size in frame pixels
  const w = W * (o.scale || 0.3), h = im && im.naturalWidth ? im.naturalHeight * w / im.naturalWidth : w;
  return { cx: o.x * W, cy: o.y * H, w, h };
}
window.drawOverlays = function (c) {
  for (const o of S.p.overlays || []) {
    const sel = S.sel?.type === "ov" && S.sel.id === o.id && !S.playing;
    const vis = S.t >= o.start && S.t < o.end;
    if (!vis && !sel) continue;
    const im = ovImg(o.file); if (!im.complete || !im.naturalWidth) continue;
    const b = ovBox(o, im);
    if (vis) {
      const A = ovAnim(o, S.t);
      if (A.alpha > 0.01 && A.wipe > 0) {
        c.save(); c.globalAlpha = A.alpha;
        c.translate((o.x + A.dx) * W, (o.y + A.dy) * H); c.rotate(((o.rot || 0) + A.rot) * Math.PI / 180); c.scale(A.s, A.s);
        if (A.wipe < 1) { c.beginPath(); c.rect(-b.w / 2, -b.h / 2, b.w * A.wipe, b.h); c.clip(); }
        c.drawImage(im, -b.w / 2, -b.h / 2, b.w, b.h); c.restore();
      }
    }
    if (sel) { // selection box with a resize corner
      c.save(); c.translate(b.cx, b.cy); c.rotate((o.rot || 0) * Math.PI / 180);
      c.setLineDash([14, 10]); c.lineWidth = 4; c.strokeStyle = vis ? "#ffd86b" : "#ffd86b77"; c.strokeRect(-b.w / 2, -b.h / 2, b.w, b.h);
      c.setLineDash([]); c.fillStyle = "#ffd86b"; c.beginPath(); c.arc(b.w / 2, b.h / 2, 22, 0, 7); c.fill(); c.restore();
    }
  }
};
// frame coordinates of a mouse event on the stage
function stagePoint(e) { const r = $("#stage").getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H, r }; }
function ovLocal(o, b, p) { // point in the overlay's own (unrotated) coordinates
  const a = -(o.rot || 0) * Math.PI / 180, dx = p.x - b.cx, dy = p.y - b.cy;
  return { x: dx * Math.cos(a) - dy * Math.sin(a), y: dx * Math.sin(a) + dy * Math.cos(a) };
}
function ovHit(p) {
  const list = (S.p.overlays || []).filter(o => (S.t >= o.start && S.t < o.end) || (S.sel?.type === "ov" && S.sel.id === o.id));
  for (let i = list.length - 1; i >= 0; i--) {
    const o = list[i], b = ovBox(o, ovImg(o.file)), l = ovLocal(o, b, p);
    const corner = S.sel?.id === o.id && Math.hypot(l.x - b.w / 2, l.y - b.h / 2) < 50;
    if (corner || (Math.abs(l.x) <= b.w / 2 + 10 && Math.abs(l.y) <= b.h / 2 + 10)) return { o, b, corner };
  }
  return null;
}
function ovPointerDown(e) {
  if (S.focusMode !== false || !S.p || e.button !== 0) return;
  const p = stagePoint(e), hit = ovHit(p); if (!hit) return;
  e.preventDefault(); e.stopPropagation();
  if (S.playing) stop();
  const id = hit.o.id; if (S.sel?.id !== id) select("ov", id);
  const before = JSON.stringify(S.p), o = S.p.overlays.find(x => x.id === id);
  const x0 = o.x, y0 = o.y, s0 = o.scale, d0 = Math.hypot(p.x - hit.b.cx, p.y - hit.b.cy) || 1;
  $("#stage").classList.add("ov-drag"); let moved = false;
  const mv = ev => {
    const q = stagePoint(ev); moved = true;
    if (hit.corner) o.scale = +clamp(s0 * Math.hypot(q.x - hit.b.cx, q.y - hit.b.cy) / d0, 0.04, 1.6).toFixed(3);
    else { o.x = +clamp(x0 + (q.x - p.x) / W, -0.1, 1.1).toFixed(4); o.y = +clamp(y0 + (q.y - p.y) / H, -0.1, 1.1).toFixed(4); }
    drawFrame();
  };
  const up = () => {
    removeEventListener("pointermove", mv); removeEventListener("pointerup", up); $("#stage").classList.remove("ov-drag");
    if (moved) { S.hist.push(before); S.fut = []; scheduleSave(); renderInspector(); }
  };
  addEventListener("pointermove", mv); addEventListener("pointerup", up);
}
function ovWheel(e) {
  if (S.sel?.type !== "ov") return;
  const hit = ovHit(stagePoint(e)); if (!hit || hit.o.id !== S.sel.id) return;
  e.preventDefault();
  const o = hit.o; o.scale = +clamp(o.scale * (e.deltaY < 0 ? 1.06 : 1 / 1.06), 0.04, 1.6).toFixed(3); drawFrame();
  clearTimeout(ovWheel.t); ovWheel.t = setTimeout(() => { scheduleSave(); renderInspector(); }, 300);
}

// drawing text styles and emoji into PNGs
async function fontReady(font) { ensureFont(font); try { await document.fonts.load(`120px '${font}'`); } catch (e) {} }
const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const shade = (h, f) => "rgb(" + hexRgb(h).map(v => Math.round(f < 1 ? v * f : v + (255 - v) * (f - 1))).join(",") + ")";
async function textPng(text, style, font, color) {
  await fontReady(font);
  const size = 130, lines = text.split("\n"), lh = size * 1.15, pad = 70;
  const cv = document.createElement("canvas"), c = cv.getContext("2d");
  c.font = `${size}px '${font}'`;
  const tw = Math.max(...lines.map(l => c.measureText(l).width), 10);
  cv.width = Math.ceil(tw + pad * 2 + 40); cv.height = Math.ceil(lines.length * lh + pad * 2);
  c.font = `${size}px '${font}'`; c.textAlign = "center"; c.textBaseline = "middle"; c.lineJoin = "round";
  const cx = cv.width / 2, y0 = pad + lh / 2;
  const each = fn => lines.forEach((l, i) => fn(l, cx, y0 + i * lh));
  if (style === "pill") {
    lines.forEach((l, i) => { const w = c.measureText(l).width + 80, y = y0 + i * lh; c.fillStyle = "#fff"; c.beginPath(); c.roundRect(cx - w / 2, y - lh / 2 + 6, w, lh - 12, 46); c.fill(); });
    c.fillStyle = color; each((l, x, y) => c.fillText(l, x, y + 4));
  } else if (style === "neon") {
    c.shadowColor = color; c.fillStyle = shade(color, 1.75);
    for (const blur of [60, 34, 14]) { c.shadowBlur = blur; each((l, x, y) => c.fillText(l, x, y)); }
  } else if (style === "rainbow") {
    const g = c.createLinearGradient(cx - tw / 2, 0, cx + tw / 2, 0);
    ["#ff8fb1", "#ffc27a", "#fff08a", "#9be8a6", "#8fd3ff", "#c6a4ff"].forEach((col, i, a) => g.addColorStop(i / (a.length - 1), col));
    c.lineWidth = 26; c.strokeStyle = "#fff"; each((l, x, y) => c.strokeText(l, x, y));
    c.fillStyle = g; each((l, x, y) => c.fillText(l, x, y));
  } else if (style === "outline") {
    c.lineWidth = 22; c.strokeStyle = shade(color, 0.35); each((l, x, y) => c.strokeText(l, x, y));
    c.fillStyle = "#fff"; each((l, x, y) => c.fillText(l, x, y));
  } else if (style === "pop3d") {
    c.fillStyle = shade(color, 0.45); for (let k = 12; k > 0; k -= 2) each((l, x, y) => c.fillText(l, x + k, y + k));
    c.lineWidth = 8; c.strokeStyle = shade(color, 0.45); each((l, x, y) => c.strokeText(l, x, y));
    c.fillStyle = color; each((l, x, y) => c.fillText(l, x, y));
  } else { // bubble
    c.shadowColor = "rgba(60,30,40,.35)"; c.shadowBlur = 18; c.shadowOffsetY = 10;
    c.lineWidth = 30; c.strokeStyle = "#fff"; each((l, x, y) => c.strokeText(l, x, y));
    c.shadowColor = "transparent"; c.fillStyle = color; each((l, x, y) => c.fillText(l, x, y));
  }
  return new Promise(r => cv.toBlob(r, "image/png"));
}
function emojiPng(ch) {
  const cv = document.createElement("canvas"); cv.width = cv.height = 512; const c = cv.getContext("2d");
  c.font = "400px 'Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji',sans-serif"; c.textAlign = "center"; c.textBaseline = "middle";
  c.fillText(ch, 256, 280);
  return new Promise(r => cv.toBlob(r, "image/png"));
}
async function uploadSticker(blob, name = "sticker.png") {
  const fd = new FormData(); fd.append("file", blob, name);
  return api(`/api/projects/${S.pid}/stickers`, { method: "POST", body: fd });
}
async function addOverlay(blob, extra) {
  if (!S.p.shots.length) return toast("Add clips first");
  const r = await uploadSticker(blob);
  const start = +Math.min(S.t, Math.max(0, total() - 0.5)).toFixed(2);
  const o = Object.assign({ id: Math.random().toString(16).slice(2, 10), file: r.file, x: 0.5, y: 0.42, scale: 0.3, rot: 0, start, end: +Math.min(total(), start + 3).toFixed(2), anim: "pop" }, extra);
  mutate(q => { q.overlays = (q.overlays || []).concat([o]); });
  select("ov", o.id); drawFrame();
  return o;
}
const txState = { style: "bubble" };
async function renderTxStyles() {
  const g = $("#txStyles"); if (!g || g.dataset.font === $("#txFont").value + $("#txColor").value) return;
  g.dataset.font = $("#txFont").value + $("#txColor").value; g.innerHTML = "";
  for (const [k, label] of Object.entries(TX_STYLES)) {
    const d = document.createElement("div"); d.className = "tx-style" + (txState.style === k ? " active" : ""); d.title = label;
    d.onclick = () => { txState.style = k; $$(".tx-style").forEach(x => x.classList.toggle("active", x === d)); };
    g.append(d);
    textPng("Aa", k, $("#txFont").value, $("#txColor").value).then(b => { const im = new Image(); im.src = URL.createObjectURL(b); d.append(im); });
  }
}
function initStickerPanel() {
  const fs = $("#txFont"); for (const f of S.meta.fonts) fs.add(new Option(f.split("-")[0], f)); fs.value = "Sniglet-ExtraBold";
  const an = $("#txAnim"); for (const [k, v] of Object.entries(OV_ANIMS)) an.add(new Option(v, k)); an.value = "bounce";
  const eg = $("#emojiGrid");
  for (const e of EMOJI) { const b = document.createElement("button"); b.textContent = e; b.onclick = async () => addOverlay(await emojiPng(e), { kind: "sticker", text: e, scale: 0.2, x: 0.78, y: 0.3, anim: "pop" }); eg.append(b); }
  const br = $("#badgeRow");
  for (const [t, st] of BADGES) { const b = document.createElement("button"); b.className = "chip"; b.textContent = t; b.onclick = () => addText(t, st, "Sniglet-ExtraBold", "#ff7eb6", "pop"); br.append(b); }
  $("#txAdd").onclick = () => { const t = $("#txText").value.trim(); if (!t) return toast("Type some text first"); addText(t, txState.style, $("#txFont").value, $("#txColor").value, $("#txAnim").value); };
  $("#txFont").onchange = renderTxStyles; $("#txColor").onchange = renderTxStyles;
  $("#stickerInput").onchange = async e => { const f = e.target.files[0]; if (!f) return; await addOverlay(f, { kind: "sticker", text: f.name, scale: 0.3 }); e.target.value = ""; };
  document.querySelector('.tabs[data-group=left]').addEventListener("click", e => { if (e.target.dataset.tab === "stickers") renderTxStyles(); });
}
async function addText(text, style, font, color, anim) {
  toast("Adding text…", 1200);
  return addOverlay(await textPng(text, style, font, color), { kind: "text", text, style, font, color, anim, scale: Math.min(0.85, 0.16 + 0.035 * Math.max(...text.split("\n").map(l => l.length))), y: 0.3 });
}
laneRenderers.push(function overlayLane() {
  const tr = $("#ovTrack"); if (!tr) return; tr.innerHTML = ""; const px = pps();
  (S.p.overlays || []).forEach((o, n) => {
    const d = document.createElement("div"); d.className = "ovbar" + (S.sel?.type === "ov" && S.sel.id === o.id ? " sel" : "");
    d.style.left = o.start * px + "px"; d.style.width = Math.max(14, (o.end - o.start) * px - 2) + "px";
    d.innerHTML = `<img src="${stickerUrl(o.file)}"><span></span><div class="handle"></div>`;
    $("span", d).textContent = o.kind === "text" ? o.text.replace(/\n/g, " ") : "";
    d.onpointerdown = e => {
      e.preventDefault(); const edge = e.target.classList.contains("handle"), x0 = e.clientX, a0 = o.start, b0 = o.end, before = JSON.stringify(S.p); let moved = false;
      if (S.sel?.id !== o.id) select("ov", o.id);
      const q = S.p.overlays.find(x => x.id === o.id);
      const mv = ev => {
        const dt = (ev.clientX - x0) / px; moved = Math.abs(ev.clientX - x0) > 2;
        if (edge) q.end = +clamp(b0 + dt, a0 + 0.3, total()).toFixed(2);
        else { const len = b0 - a0; q.start = +clamp(a0 + dt, 0, total() - len).toFixed(2); q.end = +(q.start + len).toFixed(2); }
        const bar = $$("#ovTrack .ovbar")[n]; if (bar) { bar.style.left = q.start * px + "px"; bar.style.width = Math.max(14, (q.end - q.start) * px - 2) + "px"; }
      };
      const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); if (moved) { S.hist.push(before); S.fut = []; scheduleSave(); renderInspector(); seek(q.start + 0.35); } else seek(o.start + 0.35); };
      addEventListener("pointermove", mv); addEventListener("pointerup", up);
    };
    tr.append(d);
  });
});
inspectors.ov = function (el) {
  const k = (S.p.overlays || []).findIndex(o => o.id === S.sel.id), o = S.p.overlays?.[k];
  if (!o) { S.sel = null; return renderInspector(); }
  const isText = o.kind === "text";
  el.innerHTML = `<h3>${isText ? "Text" : "Sticker"} <span class="tag">${isText ? TX_STYLES[o.style] || "" : o.text || ""}</span></h3>
    ${isText ? `<div class="field"><span>Text</span><textarea id="oText" rows="2"></textarea></div>
    <div class="field"><span>Style</span><select id="oStyle">${Object.entries(TX_STYLES).map(([a, b]) => `<option value="${a}">${b}</option>`).join("")}</select></div>
    <div class="field two"><span>Color</span><input type="color" id="oColor"></div>` : ""}
    <div class="field"><span>Animation</span><select id="oAnim">${Object.entries(OV_ANIMS).map(([a, b]) => `<option value="${a}">${b}</option>`).join("")}</select></div>
    <div class="field"><span>Size</span><input type="range" id="oScale" min="0.04" max="1.2" step="0.01"></div>
    <div class="field"><span>Tilt</span><input type="range" id="oRot" min="-45" max="45" step="1"><span class="val">${Math.round(o.rot || 0)}°</span></div>
    <div class="field"><span>Starts</span><input type="number" id="oStart" step="0.1"></div>
    <div class="field"><span>Ends</span><input type="number" id="oEnd" step="0.1"></div>
    <div class="insp-actions"><button class="btn" id="oAll">Whole reel</button><button class="btn" id="oCenter">Center</button><button class="btn" id="oDup">Duplicate</button><button class="btn" id="oDel">Delete</button></div>
    <p class="muted small">Drag it on the preview to move it; drag the yellow corner or scroll over it to resize.</p>`;
  const set = (fn, redraw) => mutate(q => fn(q.overlays.find(x => x.id === o.id)));
  $("#oAnim").value = o.anim || "none"; $("#oAnim").onchange = e => { set(x => { x.anim = e.target.value; }); seek(o.start + 0.01); setTimeout(() => !S.playing && play(), 50); };
  $("#oScale").value = o.scale; $("#oScale").oninput = e => { o.scale = +e.target.value; drawFrame(); }; $("#oScale").onchange = e => set(x => { x.scale = +e.target.value; });
  $("#oRot").value = o.rot || 0; $("#oRot").oninput = e => { o.rot = +e.target.value; e.target.nextElementSibling.textContent = o.rot + "°"; drawFrame(); }; $("#oRot").onchange = e => set(x => { x.rot = +e.target.value; });
  $("#oStart").value = (+o.start).toFixed(2); $("#oEnd").value = (+o.end).toFixed(2);
  $("#oStart").onchange = e => set(x => { x.start = clamp(+e.target.value, 0, x.end - 0.2); });
  $("#oEnd").onchange = e => set(x => { x.end = clamp(+e.target.value, x.start + 0.2, total()); });
  $("#oAll").onclick = () => set(x => { x.start = 0; x.end = +total().toFixed(2); });
  $("#oCenter").onclick = () => set(x => { x.x = 0.5; x.y = 0.5; x.rot = 0; });
  $("#oDup").onclick = () => { const c = JSON.parse(JSON.stringify(o)); c.id = Math.random().toString(16).slice(2, 10); c.x = Math.min(0.9, o.x + 0.06); c.y = Math.min(0.9, o.y + 0.04); mutate(q => q.overlays.push(c)); select("ov", c.id); };
  $("#oDel").onclick = () => { mutate(q => { q.overlays = q.overlays.filter(x => x.id !== o.id); }); S.sel = null; renderInspector(); };
  if (isText) {
    $("#oText").value = o.text; $("#oStyle").value = o.style || "bubble"; $("#oColor").value = o.color || "#ff7eb6";
    const redo = async () => {
      const text = $("#oText").value.trim() || o.text, style = $("#oStyle").value, color = $("#oColor").value;
      const r = await uploadSticker(await textPng(text, style, o.font || "Sniglet-ExtraBold", color));
      const ratio = text.split("\n").reduce((m, l) => Math.max(m, l.length), 1) / o.text.split("\n").reduce((m, l) => Math.max(m, l.length), 1);
      set(x => { Object.assign(x, { text, style, color, file: r.file, scale: +clamp(x.scale * (text === o.text ? 1 : ratio), 0.05, 1.2).toFixed(3) }); });
    };
    $("#oText").onchange = redo; $("#oStyle").onchange = redo; $("#oColor").onchange = redo;
  }
};

// ---------------------------------------------------------------- wire up
(function bindMore() {
  $("#narrateBtn").onclick = openNarrator;
  $("#narrClose").onclick = () => { $("#narrModal").classList.add("hidden"); if (M.sample) M.sample.pause(); };
  $("#narrSetupBtn").onclick = narrSetup; $("#narrGo").onclick = narrGo; $("#narrIdea").onclick = narrIdea;
  $("#narrScript").oninput = countWords;
  $("#narrSpeed").oninput = e => { $("#narrSpeedVal").textContent = (+e.target.value).toFixed(2).replace(/0$/, "") + "x"; };
  $("#stage").addEventListener("pointerdown", ovPointerDown, true);
  $("#stage").addEventListener("wheel", ovWheel, { passive: false });
  addEventListener("keydown", e => {
    if (S.sel?.type !== "ov" || e.target.matches("input,textarea,select") || !(e.key === "Delete" || e.key === "Backspace")) return;
    e.stopImmediatePropagation(); const id = S.sel.id; S.sel = null; mutate(q => { q.overlays = q.overlays.filter(x => x.id !== id); });
  }, true);
  (async function waitMeta() { while (!S.meta) await new Promise(r => setTimeout(r, 100)); initStickerPanel(); })();
})();
