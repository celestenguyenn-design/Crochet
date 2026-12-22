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
  if (kind === "fade") alpha = Math.min(1, k / 0.2) * Math.min(1, (b - t) / 0.45);
  else if (kind === "pop") { const p = Math.min(1, k / 0.25); s = 0.4 + 0.6 * (1 - (1 - p) ** 3) + 0.08 * Math.sin(Math.PI * p); }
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
  const fs = $("#txFont"); for (const f of S.meta.fonts) fs.add(new Option(f.split("-")[0], f)); fs.value = "Mali-SemiBold";
  const an = $("#txAnim"); for (const [k, v] of Object.entries(OV_ANIMS)) an.add(new Option(v, k)); an.value = "bounce";
  const eg = $("#emojiGrid");
  for (const e of EMOJI) { const b = document.createElement("button"); b.textContent = e; b.onclick = async () => addOverlay(await emojiPng(e), { kind: "sticker", text: e, scale: 0.2, x: 0.78, y: 0.3, anim: "pop" }); eg.append(b); }
  const br = $("#badgeRow");
  for (const [t, st] of BADGES) { const b = document.createElement("button"); b.className = "chip"; b.textContent = t; b.onclick = () => addText(t, st, "Mali-SemiBold", "#ff7eb6", "pop"); br.append(b); }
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
      const r = await uploadSticker(await textPng(text, style, o.font || "Mali-SemiBold", color));
      const ratio = text.split("\n").reduce((m, l) => Math.max(m, l.length), 1) / o.text.split("\n").reduce((m, l) => Math.max(m, l.length), 1);
      set(x => { Object.assign(x, { text, style, color, file: r.file, scale: +clamp(x.scale * (text === o.text ? 1 : ratio), 0.05, 1.2).toFixed(3) }); });
    };
    $("#oText").onchange = redo; $("#oStyle").onchange = redo; $("#oColor").onchange = redo;
  }
};

// ---------------------------------------------------------------- split screen & picture-in-picture
// A step's "layout" shows a second clip with it (mirrors studio/layouts.py; the export is exact).
const LAYOUTS = { "": "Off", "split-v": "Before / after (top & bottom)", "split-h": "Side by side", pip: "Picture-in-picture", wipe: "Before → after wipe" };
const layers2 = {};
function layer2(name) {
  if (layers2[name]) return layers2[name];
  const m = media(name); if (!m) return null;
  const el = document.createElement(m.kind === "video" ? "video" : "img"); el.src = proxyUrl(m); el.className = "second";
  if (m.kind === "video") { el.preload = "auto"; el.muted = true; el.playsInline = true; }
  $("#layers").append(el); return (layers2[name] = el);
}
const wipePos = u => { const x = clamp((u - 0.15) / 0.7, 0, 1); return 0.5 - 0.5 * Math.cos(Math.PI * x); };
window.layoutFrame = function (s, el, k, u) {
  const lay = s.layout && LAYOUTS[s.layout.mode] && s.layout.mode ? s.layout : null;
  const two = lay && lay.media2 ? layer2(lay.media2) : null;
  for (const e of Object.values(layers2)) if (e !== two) { e.style.display = "none"; if (e.tagName === "VIDEO" && !e.paused) e.pause(); }
  el.style.clipPath = "";
  if (!lay || !two) return;
  const z = el.style.transform; two.style.display = "block"; two.style.zIndex = 3;
  two.style.clipPath = ""; two.style.transformOrigin = "50% 50%"; two.style.borderRadius = ""; two.style.outline = "";
  if (lay.mode === "split-v") { el.style.clipPath = "inset(25% 0 25% 0)"; el.style.transform = `translateY(-25%) ${z}`; two.style.clipPath = "inset(25% 0 25% 0)"; two.style.transform = "translateY(25%)"; }
  else if (lay.mode === "split-h") { el.style.clipPath = "inset(0 25% 0 25%)"; el.style.transform = `translateX(-25%) ${z}`; two.style.clipPath = "inset(0 25% 0 25%)"; two.style.transform = "translateX(25%)"; }
  else if (lay.mode === "wipe") { two.style.transform = "none"; two.style.clipPath = `inset(0 ${(1 - wipePos(u)) * 100}% 0 0)`; }
  else { // pip
    const size = clamp(+lay.size || 0.36, 0.2, 0.6), c = lay.corner || "tr", r = c.includes("r"), t = c.includes("t");
    two.style.transformOrigin = `${r ? 100 : 0}% ${t ? 0 : 100}%`;
    two.style.transform = `translate(${r ? -44 / 10.8 : 44 / 10.8}%, ${t ? 164 / 19.2 : -244 / 19.2}%) scale(${size})`;
    two.style.borderRadius = 36 / size / 2 + "px"; two.style.outline = `${8 / size / 2}px solid #fff`;
  }
  if (two.tagName === "VIDEO") {
    const len = s.kind === "video" ? Math.max(0.3, s.out - s.in) : s.dur, D = (media(lay.media2) || {}).duration || len;
    const a = clamp(+lay.in2 || 0, 0, Math.max(0, D - Math.min(len, D))), want = a + Math.min(len, D) * rampPos(s.ramp || "none", u);
    if (S.playing) { two.playbackRate = clamp(Math.min(len, D) / s.dur, 0.0625, 16); if (two.paused) two.play().catch(() => {}); if (Math.abs(two.currentTime - want) > 0.3) two.currentTime = want; }
    else { if (!two.paused) two.pause(); if (Math.abs(two.currentTime - want) > 1 / 30) two.currentTime = want; }
  }
};
function drawLayoutMarks(c) {
  if (!S.p.shots.length) return;
  const st = starts(), i = shotAt(S.t), s = S.p.shots[i], lay = s.layout;
  if (!lay || !lay.mode || !lay.media2) return;
  const u = (S.t - st[i]) / s.dur, L = look(), on = lay.labels !== false && (lay.mode !== "pip" || lay.labels);
  const l1 = on ? lay.label1 ?? "before" : "", l2 = on ? lay.label2 ?? "after" : "";
  const label = (t, x, y, right) => {
    if (!t) return; c.save(); c.font = `46px '${L.font}'`; c.textBaseline = "top"; const w = c.measureText(t).width + 44;
    if (right) x -= w; c.fillStyle = "rgba(255,255,255,.92)"; c.beginPath(); c.roundRect(x, y, w, 76, 38); c.fill();
    c.fillStyle = "rgb(70,50,45)"; c.fillText(t, x + 22, y + 14); c.restore();
  };
  c.fillStyle = "#fff";
  if (lay.mode === "split-v") { c.fillRect(0, H / 2 - 4, W, 8); label(l1, 40, H / 2 - 130); label(l2, 40, H / 2 + 40); }
  else if (lay.mode === "split-h") { c.fillRect(W / 2 - 4, 0, 8, H); label(l1, 30, H * 0.62); label(l2, W / 2 + 30, H * 0.62); }
  else if (lay.mode === "wipe") {
    const x = W * wipePos(u);
    if (x > 0 && x < W) { c.fillRect(x - 4, 0, 8, H); c.beginPath(); c.arc(x, H / 2, 30, 0, 7); c.fill(); }
    if (x < W - 200) label(l1, W - 40, H * 0.62, true); if (x > 200) label(l2, 40, H * 0.62);
  } else if (on) {
    const size = clamp(+lay.size || 0.36, 0.2, 0.6), pw = W * size, ph = H * size, cr = lay.corner || "tr";
    const x = cr.includes("r") ? W - pw - 44 : 44, y = cr.includes("t") ? 164 : H - ph - 244; label(l2, x + 16, y + ph - 90);
  }
}
const baseDrawOverlays = window.drawOverlays;
window.drawOverlays = c => { drawLayoutMarks(c); baseDrawOverlays(c); };
window.shotInspectorExtras = function (el, i, s) {
  const lay = s.layout || {}, box = document.createElement("div");
  box.innerHTML = `<div class="section-title">Split screen / picture-in-picture</div>
    <div class="field"><span>Layout</span><select id="lyMode">${Object.entries(LAYOUTS).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
    <div id="lyMore" class="${lay.mode ? "" : "hidden"}">
      <div class="field"><span>${lay.mode === "pip" ? "Small clip" : "After clip"}</span><select id="lyMedia">${S.p.media.map(m => `<option></option>`).join("")}</select></div>
      <div class="source-strip" id="lyStrip" title="Click to pick the part of the clip to use"></div>
      <div class="field"><span>Labels</span><input id="lyL1" placeholder="before"><input id="lyL2" placeholder="after"></div>
      <label class="check"><input type="checkbox" id="lyLabels"> Show labels</label>
      <div class="field ${lay.mode === "pip" ? "" : "hidden"}"><span>Corner</span><select id="lyCorner"><option value="tr">Top right</option><option value="tl">Top left</option><option value="br">Bottom right</option><option value="bl">Bottom left</option></select></div>
      <div class="field ${lay.mode === "pip" ? "" : "hidden"}"><span>Size</span><input type="range" id="lySize" min="0.2" max="0.6" step="0.02"></div>
    </div>`;
  el.append(box);
  const setLay = fn => mutate(q => { const sh = q.shots[i]; sh.layout = Object.assign({}, sh.layout || {}); fn(sh.layout); if (!sh.layout.mode) delete sh.layout; });
  $("#lyMode").value = lay.mode || "";
  $("#lyMode").onchange = e => {
    const mode = e.target.value;
    setLay(l => {
      l.mode = mode;
      if (mode && !l.media2) { // default: the finished piece (or another clip) as the "after"
        const others = S.p.media.filter(m => m.name !== s.media), fin = [...S.p.media].sort((a, b) => a.name.localeCompare(b.name)).pop();
        const pick = fin && fin.name !== s.media ? fin : others[0] || media(s.media);
        l.media2 = pick.name; l.in2 = pick.highlights?.length ? Math.max(0, (pick.highlights[0][0] + pick.highlights[0][1]) / 2 - (s.out - s.in) / 2) : 0;
      }
      if (l.labels === undefined) l.labels = mode !== "pip";
    });
    seek(starts()[i] + s.dur * 0.5);
  };
  if (!lay.mode) return;
  const ms = $("#lyMedia"); S.p.media.forEach((m, k) => { ms.options[k].value = m.name; ms.options[k].textContent = m.name; }); ms.value = lay.media2 || "";
  ms.onchange = e => setLay(l => { l.media2 = e.target.value; l.in2 = 0; });
  $("#lyL1").value = lay.label1 ?? "before"; $("#lyL2").value = lay.label2 ?? "after";
  $("#lyL1").onchange = e => setLay(l => { l.label1 = e.target.value; }); $("#lyL2").onchange = e => setLay(l => { l.label2 = e.target.value; });
  $("#lyLabels").checked = lay.labels !== false && (lay.mode !== "pip" || !!lay.labels); $("#lyLabels").onchange = e => setLay(l => { l.labels = e.target.checked; });
  $("#lyCorner").value = lay.corner || "tr"; $("#lyCorner").onchange = e => setLay(l => { l.corner = e.target.value; });
  $("#lySize").value = lay.size || 0.36; $("#lySize").onchange = e => setLay(l => { l.size = +e.target.value; });
  const m2 = media(lay.media2), strip = $("#lyStrip");
  if (m2 && m2.kind === "video") {
    const D = m2.duration || 1, len = s.kind === "video" ? s.out - s.in : s.dur;
    strip.style.backgroundImage = `url('${thumbUrl(m2)}')`; strip.style.backgroundSize = "auto 100%";
    const win = document.createElement("div"); win.className = "win"; win.style.left = ((lay.in2 || 0) / D * 100) + "%"; win.style.width = Math.max(1, len / D * 100) + "%"; strip.append(win);
    strip.onclick = e => { const r = strip.getBoundingClientRect(), c = (e.clientX - r.left) / r.width * D; setLay(l => { l.in2 = +clamp(c - len / 2, 0, Math.max(0, D - len)).toFixed(3); }); seek(starts()[i] + 0.01); };
  } else strip.remove();
};

// ---------------------------------------------------------------- cover / thumbnail maker
const CV = { style: "bubble", x: 0.5, y: 0.24, blob: null, url: null, ar: 3 };
function openCover() {
  if (!S.p.shots.length) return toast("Add clips first");
  stop();
  const c = S.p.cover || {}, T = total(), st = starts();
  $("#coverModal").classList.remove("hidden");
  const fs = $("#cvFont"); if (!fs.options.length) for (const f of S.meta.fonts) fs.add(new Option(f.split("-")[0], f));
  fs.value = c.font || look().font; $("#cvColor").value = c.color || "#ff7eb6"; $("#cvSize").value = c.scale || 0.8;
  CV.style = c.style || "bubble"; CV.x = c.x ?? 0.5; CV.y = c.y ?? 0.24;
  $("#cvTitle").value = c.title ?? (S.p.captions.find(x => x.pos === "top" && x.text && !x.auto)?.text || S.p.name);
  $("#cvStickers").checked = c.stickers !== false;
  const slider = $("#cvT"); slider.max = (T - 0.05).toFixed(2);
  const reveal = st[st.length - 1], fin = S.p.shots[S.p.shots.length - 1];
  slider.value = c.t ?? Math.min(T - 0.05, reveal + fin.dur * 0.6);
  const jumps = [["Hook", 0.3], ["Reveal", reveal + fin.dur * 0.6], ["Now (playhead)", S.t]];
  const m = media(fin.media); if (m?.highlights?.length) jumps.splice(1, 0, ["★ Best moment", reveal + fin.dur * clamp(((m.highlights[0][0] + m.highlights[0][1]) / 2 - fin.in) / Math.max(0.1, fin.out - fin.in), 0, 0.98)]);
  const jr = $("#cvJump"); jr.innerHTML = "";
  for (const [label, t] of jumps) { const b = document.createElement("button"); b.className = "chip"; b.textContent = label; b.onclick = () => { slider.value = clamp(t, 0, T - 0.05); coverBg(); }; jr.append(b); }
  $("#cvResult").innerHTML = "";
  coverStyles(); coverBg(); coverTitle();
}
function coverBg() {
  clearTimeout(CV.bgT);
  CV.bgT = setTimeout(() => {
    $("#coverLoading").classList.remove("hidden");
    const im = $("#coverBg"); im.onload = () => $("#coverLoading").classList.add("hidden");
    im.src = `/api/projects/${S.pid}/frame?t=${(+$("#cvT").value).toFixed(2)}&stickers=${$("#cvStickers").checked ? 1 : 0}&w=720&v=${S.p.version || 0}`;
  }, 120);
}
async function coverTitle() {
  const text = $("#cvTitle").value.trim(), im = $("#coverTitle");
  if (!text) { im.classList.add("hidden"); CV.blob = null; return; }
  const blob = await textPng(text, CV.style, $("#cvFont").value, $("#cvColor").value);
  CV.blob = blob; if (CV.url) URL.revokeObjectURL(CV.url); CV.url = URL.createObjectURL(blob);
  im.onload = placeCoverTitle; im.src = CV.url; im.classList.remove("hidden");
}
function placeCoverTitle() {
  const im = $("#coverTitle"), w = +$("#cvSize").value * 100;
  im.style.width = w + "%"; im.style.left = CV.x * 100 + "%"; im.style.top = CV.y * 100 + "%";
}
async function coverStyles() {
  const g = $("#cvStyles"), key = $("#cvFont").value + $("#cvColor").value; if (g.dataset.key === key) return; g.dataset.key = key; g.innerHTML = "";
  for (const [k, label] of Object.entries(TX_STYLES)) {
    const d = document.createElement("div"); d.className = "tx-style" + (CV.style === k ? " active" : ""); d.title = label;
    d.onclick = () => { CV.style = k; $$("#cvStyles .tx-style").forEach(x => x.classList.toggle("active", x === d)); coverTitle(); };
    g.append(d); textPng("Aa", k, $("#cvFont").value, $("#cvColor").value).then(b => { const im = new Image(); im.src = URL.createObjectURL(b); d.append(im); });
  }
}
function coverDrag(e) {
  e.preventDefault(); const r = $("#coverStage").getBoundingClientRect(), x0 = e.clientX, y0 = e.clientY, a = CV.x, b = CV.y;
  const mv = ev => { CV.x = clamp(a + (ev.clientX - x0) / r.width, 0.05, 0.95); CV.y = clamp(b + (ev.clientY - y0) / r.height, 0.04, 0.96); placeCoverTitle(); };
  const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); };
  addEventListener("pointermove", mv); addEventListener("pointerup", up);
}
async function saveCover() {
  const btn = $("#cvSave"); btn.disabled = true; btn.textContent = "Saving…";
  try {
    let title_file = null;
    if (CV.blob) title_file = (await uploadSticker(CV.blob, "cover-title.png")).file;
    const body = { t: +$("#cvT").value, title: $("#cvTitle").value, style: CV.style, font: $("#cvFont").value, color: $("#cvColor").value,
      x: CV.x, y: CV.y, scale: +$("#cvSize").value, stickers: $("#cvStickers").checked, grid: $("#cvGrid").checked, title_file };
    const r = await api(`/api/projects/${S.pid}/cover`, { method: "POST", body: JSON.stringify(body) });
    S.p.cover = Object.assign({}, body, { file: r.files[0] });
    const url = f => `/api/projects/${S.pid}/covers/${encodeURIComponent(f)}`;
    $("#cvResult").innerHTML = `<div class="cover-result">${r.files.map(f => `<a class="btn ${f.includes("4x5") ? "" : "primary"}" href="${url(f)}?download=1">⬇ ${f.includes("4x5") ? "4:5 grid crop" : "Cover 1080×1920"}</a>`).join("")}</div>
      <p class="muted small">Saved in your reel's covers folder too. In Instagram: Edit cover → Add from camera roll. TikTok: Select cover → upload. YouTube Shorts: pick the frame in the app or upload it in YouTube Studio.</p>`;
    toast("Cover saved 🖼");
  } catch (e) { toast("Cover didn't save: " + e.message, 5000); }
  btn.disabled = false; btn.textContent = "Save JPG";
}

// ---------------------------------------------------------------- send to phone
async function sendToPhone(files) {
  $("#phoneModal").classList.remove("hidden");
  const body = $("#phoneBody"); body.innerHTML = `<p class="muted">Making your QR code…</p>`;
  try {
    const r = await api(`/api/projects/${S.pid}/phone`, { method: "POST", body: JSON.stringify(files ? { files } : {}) });
    body.innerHTML = `<p>Point your phone's camera at this code. Your phone must be on the <b>same Wi-Fi</b> as this computer.</p>
      <div class="qr">${r.qr}</div>
      <div class="phone-url"></div>
      <p class="muted small">Sharing ${r.files.length} file${r.files.length === 1 ? "" : "s"}: ${r.files.map(f => f.replace(/^.*?-(music|sfx-only)\.mp4$/, (m, k) => k === "music" ? "reel with music" : "sound-effects-only version").replace(/\.jpg$/, " (cover)")).join(", ")}. The link works for ${r.expires_hours} hours or until you press Stop sharing. Nothing is uploaded anywhere.</p>
      <ol><li>If Windows asks whether Python can use networks, tick <b>Private networks</b> and click Allow.</li>
      <li>Phone says it can't connect? Check it's on the same Wi-Fi (not mobile data), then make a new code.</li></ol>`;
    $(".phone-url", body).textContent = r.url;
  } catch (e) { body.innerHTML = `<p>Couldn't share: ${e.message}</p>`; }
}
window.afterExport = r => {
  const box = $(".export-files"); if (!box) return;
  const b = document.createElement("button"); b.className = "btn"; b.textContent = "📱 Send to phone (QR code)";
  b.onclick = () => sendToPhone(r.files); box.insertBefore(b, $(".section-title", box));
};

// ---------------------------------------------------------------- 3 variations
const PACE_LABEL = { calm: "Calm", snappy: "Snappy", asmr: "ASMR" };
async function openVariations(reshuffle) {
  if (!S.p.shots.length) return toast("Add clips first");
  stop(); $("#varModal").classList.remove("hidden");
  if (reshuffle || !S.p.variations?.plan) {
    $("#varCards").innerHTML = `<p class="muted">Planning…</p>`;
    S.p.variations = await api(`/api/projects/${S.pid}/variations/plan`, { method: "POST", body: JSON.stringify({ seed: Math.random() }) });
  }
  renderVariations();
}
function renderVariations() {
  const V = S.p.variations || {}, files = V.files || {}, g = $("#varCards"); g.innerHTML = "";
  for (const v of V.plan || []) {
    const f = S.meta.flavors[v.flavor] || {}, out = files[v.id] || [];
    ensureFont(f.font);
    const d = document.createElement("div"); d.className = "vcard";
    d.innerHTML = `<div class="vhead"><span>Variation ${v.n}</span><span class="tag">${v.flavor}</span></div>
      ${out.length ? `<video src="/api/projects/${S.pid}/renders/${out[0]}" controls playsinline preload="metadata"></video>` : `<div class="vsample"></div>`}
      <div class="vrow">Hook: <b class="vhook"></b></div>
      <div class="vrow">Pace <b>${PACE_LABEL[v.pace] || v.pace}</b> · Sounds <b>${v.sfx}</b> <button class="chip vplay" title="Hear the sound set">▶</button></div>
      <div class="vrow">${FLAVOR_BLURB[v.flavor] || ""}</div>
      ${out.length ? `<div class="vacts">${out.map(x => `<a class="btn" href="/api/projects/${S.pid}/renders/${x}?download=1">⬇ ${x.includes("sfx-only") ? "No music" : "With music"}</a>`).join("")}
        <button class="btn vphone">📱</button><button class="btn primary vuse">Use this one</button></div>` : ""}`;
    $(".vhook", d).textContent = "“" + v.hook + "”";
    const sm = $(".vsample", d);
    if (sm) { sm.textContent = v.hook; sm.style.fontFamily = `'${f.font}'`; sm.style.color = `rgb(${f.fill})`; if (f.stroke) sm.style.webkitTextStroke = `1px rgb(${f.stroke})`; if (f.box) sm.style.background = `rgba(${f.box[0].slice(0, 3)},${(f.box[0][3] ?? 255) / 255})`; }
    $(".vplay", d).onclick = () => { playSfx(v.sfx, "pop"); setTimeout(() => playSfx(v.sfx, "reveal"), 450); };
    if (out.length) {
      $(".vphone", d).onclick = () => sendToPhone(out);
      $(".vuse", d).onclick = async () => {
        if (!confirm(`Switch this reel to variation ${v.n} (${v.flavor}, ${PACE_LABEL[v.pace]})? You can undo it.`)) return;
        const q = await api(`/api/projects/${S.pid}/variations/${v.id}/use`, { method: "POST" });
        commit(q, { saved: true }); $("#varModal").classList.add("hidden"); toast(`Now using variation ${v.n} ✦ (undo to go back)`);
      };
    }
    g.append(d);
  }
  $("#varGo").textContent = Object.keys(files).length ? "Render again" : "Render all 3";
}
async function renderVariationsJob() {
  const bar = $("#varProgress"); bar.classList.remove("hidden"); $("#varGo").disabled = $("#varShuffle").disabled = true;
  try {
    const j = await api(`/api/projects/${S.pid}/variations/render`, { method: "POST" });
    const r = await watchJob(j.id, (f, m) => setBar(bar, f, m));
    S.p.variations.files = r.files; bar.classList.add("hidden"); renderVariations(); toast("3 variations ready ✦");
  } catch (e) { setBar(bar, 1, "Didn't finish: " + e.message); }
  $("#varGo").disabled = $("#varShuffle").disabled = false;
}

// ---------------------------------------------------------------- hook & caption writer
const HOOK_STYLE = { wait: "wait for it", pov: "POV", question: "question", speed: "speedrun", story: "story", asmr: "sound on", challenge: "challenge", other: "other" };
const COPY_FIELDS = [["instagram", "Instagram caption", 2200], ["hashtags", "Hashtags (Instagram)", 0], ["tiktok", "TikTok caption", 2200],
  ["hashtags_tiktok", "Hashtags (TikTok)", 0], ["youtube_title", "YouTube Shorts title", 100], ["youtube_description", "YouTube description", 5000]];
function renderWriter() {
  const c = S.p.copy, el = $("#wrCopy"), hl = $("#wrHooks");
  if (document.activeElement !== $("#wrTopic")) $("#wrTopic").value = S.p.topic || "";
  hl.innerHTML = ""; el.innerHTML = "";
  if (!c) { hl.innerHTML = `<div class="muted small">Say what it is (or leave it: I'll use the reel's name) and press ✨ Write.</div>`; $("#wrEngine").textContent = ""; return; }
  $("#wrEngine").textContent = c.engine === "ai" ? "Written by your free local AI." : "Built-in writer (turn on the free AI in ✨ Ask AI for more original lines).";
  const cur = (S.p.captions.find(x => x.pos === "top" && x.text) || {}).text || "";
  for (const h of c.hooks || []) {
    const b = document.createElement("button"); b.className = "hook" + (cur.replace(/\n/g, " ") === h.text ? " active" : "");
    b.innerHTML = `<span></span><span class="tag">${HOOK_STYLE[h.style] || h.style}</span>`; $("span", b).textContent = h.text;
    b.onclick = async () => { const r = await api(`/api/projects/${S.pid}/hook`, { method: "POST", body: JSON.stringify(h) }); commit(r.project, { saved: true }); seek(0.4); toast("Hook set ✦ (undo to go back)"); };
    hl.append(b);
  }
  el.append(...copyBoxes(c));
}
function copyBoxes(c) {
  return COPY_FIELDS.filter(([k]) => c[k]).map(([k, label, max]) => {
    const box = document.createElement("div"); box.className = "copy-box";
    box.innerHTML = `<div class="lbl"><span class="muted small">${label}</span><span><span class="count"></span> <button class="small-btn btn">Copy</button></span></div><textarea></textarea>`;
    const ta = $("textarea", box), cnt = $(".count", box);
    ta.value = c[k]; ta.rows = Math.min(8, c[k].split("\n").length + (c[k].length > 60 ? 1 : 0));
    const upd = () => { cnt.textContent = max ? `${ta.value.length}/${max}` : `${(ta.value.match(/#/g) || []).length} tags`; cnt.style.color = max && ta.value.length > max ? "#ff8a8a" : ""; };
    ta.oninput = () => { upd(); if (S.p.copy) { S.p.copy[k] = ta.value; scheduleSave(); } }; upd();
    $("button", box).onclick = () => { navigator.clipboard.writeText(ta.value); toast("Copied: paste it in the app when you post"); };
    return box;
  });
}
async function writeCopy() {
  const btn = $("#wrGo"); btn.disabled = true; btn.textContent = "Writing…";
  try {
    const c = await api(`/api/projects/${S.pid}/write`, { method: "POST", body: JSON.stringify({ topic: $("#wrTopic").value.trim(), seed: Math.random() }) });
    S.p.copy = c; S.p.topic = $("#wrTopic").value.trim(); renderWriter();
  } catch (e) { toast("Couldn't write: " + e.message, 5000); }
  btn.disabled = false; btn.textContent = "✨ Write";
}
// the publish kit after an export uses the writer too (copy-paste only: nothing is ever posted for you)
window.publishKit = async function (el) {
  el.innerHTML = `<p class="muted small">Writing captions…</p>`;
  try {
    const c = S.p.copy || await api(`/api/projects/${S.pid}/write`, { method: "POST", body: JSON.stringify({}) });
    S.p.copy = c; el.innerHTML = ""; el.append(...copyBoxes(c));
    const p = document.createElement("p"); p.className = "muted small"; p.textContent = "Paste these in Instagram, TikTok or YouTube when you post. More hooks and new versions: the ✍ Writer tab."; el.append(p);
  } catch (e) { el.innerHTML = `<p class="muted small">Captions: open the ✍ Writer tab.</p>`; }
};

// ---------------------------------------------------------------- what's working report
const RP = { data: null };
const NUMS = [["views", "Views"], ["likes", "Likes"], ["comments", "Comments"], ["shares", "Shares"], ["saves", "Saves"]];
const localNow = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
async function showReport() {
  stop(); $("#home").classList.add("hidden"); $("#editor").classList.add("hidden"); $("#report").classList.remove("hidden");
  history.replaceState(null, "", "/?report=1");
  if (!$("#rpNums").children.length) $("#rpNums").innerHTML = NUMS.map(([k, l]) => `<label>${l}<input type="number" min="0" id="rpN_${k}"></label>`).join("");
  $("#rpWhen").value = localNow();
  await loadReport();
}
function hideReport() { $("#report").classList.add("hidden"); showHome(); }
async function loadReport() {
  const [d, r] = await Promise.all([api("/api/posts"), api("/api/report")]);
  RP.data = d; RP.report = r;
  const sel = $("#rpReel"), keep = sel.value; sel.innerHTML = "";
  for (const x of d.reels) sel.add(new Option(x.name, x.id)); sel.add(new Option("(not made in Reel Studio)", ""));
  if (keep !== "" && [...sel.options].some(o => o.value === keep)) sel.value = keep;
  rpHint(); renderPosts(); renderInsights();
  $("#rpKey").innerHTML = d.has_key ? "" : `<p class="muted small">For YouTube numbers to fill in by themselves, add your free YouTube API key (the Trends tab shows how to get one in 3 steps):</p><div class="row"><input id="rpKeyIn" placeholder="paste key"><button class="btn" id="rpKeySave">Save</button></div>`;
  if (!d.has_key) $("#rpKeySave").onclick = async () => { await api("/api/settings", { method: "POST", body: JSON.stringify({ youtube_key: $("#rpKeyIn").value }) }); toast("Key saved"); loadReport(); };
}
function rpHint() {
  const yt = $("#rpPlat").value === "youtube";
  $("#rpHint").textContent = yt ? (RP.data?.has_key ? "Paste the Short's link: views, likes, comments and the posting time fill in by themselves (and refresh with ↻)." : "Paste the Short's link. With a YouTube API key (below), the numbers fill in by themselves.")
    : "Instagram and TikTok don't share stats with apps for free: type them from the app's Insights. Update them any time below.";
  $("#rpNums").style.opacity = yt && RP.data?.has_key ? 0.5 : 1;
}
async function addPost() {
  const body = { pid: $("#rpReel").value, platform: $("#rpPlat").value, url: $("#rpUrl").value.trim(), posted: $("#rpWhen").value };
  for (const [k] of NUMS) body[k] = +$("#rpN_" + k).value || 0;
  if (body.platform === "youtube" && !body.url && !body.views) return toast("Paste the YouTube link (or type the views)");
  if (body.platform !== "youtube" && !body.views) return toast("Type how many views it has (you can update it later)");
  const btn = $("#rpAdd"); btn.disabled = true;
  try { await api("/api/posts", { method: "POST", body: JSON.stringify(body) }); $("#rpUrl").value = ""; for (const [k] of NUMS) $("#rpN_" + k).value = ""; toast("Post logged 📈"); await loadReport(); }
  catch (e) { toast(e.message, 5000); }
  btn.disabled = false;
}
function renderPosts() {
  const l = $("#rpList"); l.innerHTML = "";
  if (!RP.data.posts.length) { l.innerHTML = `<div class="muted small">After you post a reel, log it here. Update the views a day or two later, then again after a week.</div>`; return; }
  for (const p of RP.data.posts) {
    const d = document.createElement("div"); d.className = "rp-row"; const st = p.style || {};
    const when = p.posted ? new Date(p.posted).toLocaleString([], { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "";
    d.innerHTML = `<div class="top"><b></b><span><span class="plat ${p.platform}">${RP.data.platforms[p.platform]}</span> <button class="x" title="Delete">✕</button></span></div>
      <div class="meta">${when}${st.flavor ? ` · ${st.flavor} · ${st.pace || ""} · ${HOOK_STYLE[st.hook_style] || ""} hook` : ""}${p.url ? ` · <a href="" target="_blank" rel="noopener">open ↗</a>` : ""}</div>
      <div class="nums">${NUMS.map(([k, l]) => `<label>${l}<input type="number" min="0" data-k="${k}" value="${p[k] || 0}"></label>`).join("")}</div>`;
    $("b", d).textContent = p.title; if (p.url) $("a", d).href = p.url;
    $$("input", d).forEach(inp => inp.onchange = async () => { await api(`/api/posts/${p.id}`, { method: "PUT", body: JSON.stringify({ [inp.dataset.k]: +inp.value || 0 }) }); RP.report = await api("/api/report"); renderInsights(); toast("Updated"); });
    $(".x", d).onclick = async () => { if (confirm(`Remove “${p.title}” (${RP.data.platforms[p.platform]}) from the report?`)) { await api(`/api/posts/${p.id}`, { method: "DELETE" }); loadReport(); } };
    l.append(d);
  }
}
function renderInsights() {
  const r = RP.report, tips = $("#rpTips"), dims = $("#rpDims");
  const fmtV = n => n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e4 ? Math.round(n / 1e3) + "K" : n >= 1e3 ? (n / 1e3).toFixed(1) + "K" : String(n);
  const bold = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  if (r.count < 2) { tips.innerHTML = `<div class="tips"><h3>Log a few posts to see what works</h3>Each post remembers its reel's flavor, pace, hook, sound effects and length. With 2+ posts per style, this page shows which ones get you the most views and the best day and time to post. Make <b>✨ 3 variations</b> of a reel and post them on different days to learn fastest.</div>`; dims.innerHTML = ""; if (!r.count) return; }
  else tips.innerHTML = `<div class="tips"><h3>✦ What's working (${r.count} posts)</h3>${r.tips.length ? r.tips.map(t => "• " + bold(t)).join("<br>") : "No clear winner yet: keep logging posts (2+ per style) and mixing styles."}${r.holds && r.holds.best.length ? `<div style="margin-top:8px"><b>Where people stayed longest</b> <span class="muted small">(average seconds watched; your usual is ${r.holds.median}s over ${r.holds.count} posts)</span><br>${r.holds.best.map(h => `• ${esc(h.title)} <span class="muted small">${esc(RP.data.platforms[h.platform] || h.platform)} · ${h.watch}s watched · ${fmtV(h.views)} views · ${h.comments} comments</span>`).join("<br>")}</div>` : ""}
    <div class="muted small" style="margin-top:6px">“1.5×” = 1.5 times your usual views on that platform (your usual: ${Object.entries(r.medians).filter(([, v]) => v).map(([k, v]) => `${RP.data.platforms[k]} ${fmtV(Math.round(v))}`).join(", ")}).</div></div>`;
  dims.innerHTML = "";
  for (const d of r.dims) {
    if (!d.rows.length) continue;
    const plat = d.key === "platform", max = Math.max(...d.rows.map(x => plat ? x.views : x.index), 0.01);
    const box = document.createElement("div"); box.className = "dim";
    box.innerHTML = `<h3>${d.title}</h3>` + d.rows.map(x => `<div class="bar-row"><span class="lab" title="${x.label}">${x.label}</span>
      <div class="track2"><div class="fill ${x.n < 2 ? "weak" : ""}" style="width:${Math.max(3, (plat ? x.views : x.index) / max * 100)}%"></div></div>
      <span class="num">${plat ? fmtV(x.views) : x.index.toFixed(1) + "×"}</span>
      <span class="sub">${x.n} post${x.n === 1 ? "" : "s"} · median ${fmtV(x.views)} views · ${(x.engagement * 100).toFixed(1)}% engagement${x.n < 2 ? " · too few to be sure" : ""}</span></div>`).join("");
    dims.append(box);
  }
  if (r.top.length) {
    const box = document.createElement("div"); box.className = "dim";
    box.innerHTML = `<h3>Your best posts</h3>` + r.top.map(t => `<div class="bar-row"><span class="lab"></span><span class="muted small"></span><span class="num">${t.index.toFixed(1)}×</span></div>`).join("");
    $$(".bar-row", box).forEach((row, i) => { $(".lab", row).textContent = r.top[i].title; $(".muted", row).textContent = `${RP.data.platforms[r.top[i].platform]} · ${fmtV(r.top[i].views)} · “${r.top[i].hook || ""}”`; });
    dims.append(box);
  }
}

// ---------------------------------------------------------------- wire up
(function bindMore() {
  $("#reportBtn").onclick = showReport; $("#reportBack").onclick = hideReport; $("#rpAdd").onclick = addPost; $("#rpPlat").onchange = rpHint;
  $("#ytRefresh").onclick = async () => { try { const r = await api("/api/posts/refresh", { method: "POST" }); toast(`Refreshed ${r.updated} YouTube post${r.updated === 1 ? "" : "s"}`); loadReport(); } catch (e) { toast(e.message, 5000); } };
  if (new URLSearchParams(location.search).get("report")) setTimeout(showReport, 400);
  $("#wrGo").onclick = writeCopy; $("#wrTopic").onkeydown = e => { if (e.key === "Enter") writeCopy(); };
  $("#wrTopic").onchange = e => { S.p.topic = e.target.value.trim(); scheduleSave(); };
  document.querySelector('.tabs[data-group=right]').addEventListener("click", e => { if (e.target.dataset.tab === "writer") renderWriter(); });
  const baseExtras = window.renderExtras;
  window.renderExtras = () => { if (baseExtras) baseExtras(); if (!$("#writer").classList.contains("hidden")) renderWriter(); };
  $("#varBtn").onclick = () => openVariations(false); $("#varShuffle").onclick = () => openVariations(true);
  $("#varClose").onclick = () => $("#varModal").classList.add("hidden"); $("#varGo").onclick = renderVariationsJob;
  $("#phoneBtn").onclick = () => sendToPhone(); $("#phoneClose").onclick = () => $("#phoneModal").classList.add("hidden");
  $("#phoneStop").onclick = async () => { await api("/api/phone", { method: "DELETE" }); $("#phoneModal").classList.add("hidden"); toast("Stopped sharing: the phone links no longer work"); };
  $("#coverBtn").onclick = openCover; $("#cvClose").onclick = () => $("#coverModal").classList.add("hidden");
  $("#cvT").oninput = coverBg; $("#cvStickers").onchange = coverBg;
  $("#cvTitle").oninput = () => { clearTimeout(CV.tt); CV.tt = setTimeout(coverTitle, 250); };
  $("#cvFont").onchange = () => { coverStyles(); coverTitle(); }; $("#cvColor").onchange = () => { coverStyles(); coverTitle(); };
  $("#cvSize").oninput = placeCoverTitle; $("#coverTitle").onpointerdown = coverDrag; $("#cvSave").onclick = saveCover;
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
