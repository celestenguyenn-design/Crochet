/* Reel Studio front end: live preview, timeline, panels, AI chat. No build step needed. */
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const api = async (path, opts = {}) => {
  const r = await fetch(path, { headers: opts.body && !(opts.body instanceof FormData) ? { "Content-Type": "application/json" } : {}, ...opts });
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m; } catch (e) {} throw new Error(m); }
  return r.json();
};
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const fmt = t => { t = Math.max(0, t); const m = Math.floor(t / 60); return `${m}:${(t - m * 60).toFixed(1).padStart(4, "0")}`; };
function toast(msg, ms = 2600) { const t = $("#toast"); t.textContent = msg; t.classList.remove("hidden"); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.add("hidden"), ms); }

const S = {
  meta: null, p: null, pid: null, t: 0, playing: false, sel: null, // sel: {type:"shot"|"cap", id}
  hist: [], fut: [], saveTimer: null, chat: [], focusMode: false,
};
const W = 1080, H = 1920;
const FLAVOR_BLURB = {
  classic: "Cream text, sparkles", marshmallow: "Soft & round, hearts", sticker: "White labels, confetti",
  journal: "Handwritten, petals", bubbly: "Puffy, bubbles", airy: "Minimal, clean",
};
const GRADE_CSS = {
  cozy: "brightness(1.06) saturate(1.12) sepia(0.07) contrast(1.02)",
  soft: "brightness(1.09) saturate(1.0) contrast(0.94)",
  clean: "brightness(1.03) saturate(1.08) contrast(1.05)",
  film: "brightness(1.0) saturate(0.93) sepia(0.14) contrast(1.03)",
};

// ---------------------------------------------------------------- ramps (mirror of engine.py)
const RAMPS = {
  none: u => 1,
  hero: u => 1 - 0.72 * Math.exp(-(((u - 0.5) / 0.16) ** 2)),
  "slow-end": u => 1 - 0.75 * (u < 0.45 ? 0 : ((u - 0.45) / 0.55) ** 1.5),
  "slow-start": u => 1 - 0.75 * (u > 0.55 ? 0 : ((0.55 - u) / 0.55) ** 1.5),
  pulse: u => 1 - 0.6 * (0.5 + 0.5 * Math.cos(2 * Math.PI * u * 2)),
};
const rampCache = {};
function rampTable(kind) {
  if (rampCache[kind]) return rampCache[kind];
  const f = RAMPS[kind] || RAMPS.none, n = 400, w = [], cum = [0];
  for (let i = 0; i <= n; i++) w.push(Math.max(0.05, f(i / n)));
  for (let i = 1; i <= n; i++) cum.push(cum[i - 1] + (w[i] + w[i - 1]) / 2);
  const tot = cum[n], mean = tot / n;
  return (rampCache[kind] = { frac: cum.map(c => c / tot), speed: w.map(x => x / mean) });
}
function rampPos(kind, u) { const T = rampTable(kind), x = clamp(u, 0, 1) * 400, i = Math.min(399, Math.floor(x)); return T.frac[i] + (T.frac[i + 1] - T.frac[i]) * (x - i); }
function rampSpeed(kind, u) { return rampTable(kind).speed[Math.round(clamp(u, 0, 1) * 400)]; }

// ---------------------------------------------------------------- project helpers
const beat = () => 60 / (S.p.bpm || 88);
const total = () => S.p.shots.reduce((a, s) => a + s.dur, 0);
function starts() { let t = 0; return S.p.shots.map(s => { const a = t; t += s.dur; return a; }); }
function shotAt(t) { const st = starts(); for (let i = st.length - 1; i >= 0; i--) if (t >= st[i] - 1e-6) return i; return 0; }
const media = name => S.p.media.find(m => m.name === name);
const speedOf = s => s.kind === "video" ? (s.out - s.in) / s.dur : 0;
const proxyUrl = m => `/api/projects/${S.pid}/proxy/${encodeURIComponent(m.proxy)}`;
const thumbUrl = m => `/api/projects/${S.pid}/thumb/${encodeURIComponent(m.thumb)}`;
const look = () => Object.assign({}, S.meta.flavors[S.p.flavor] || S.meta.flavors.classic, S.p.style || {});

function commit(newP, opts = {}) {
  // record history for undo, then save (debounced) unless the server already saved it
  S.hist.push(JSON.stringify(S.p)); if (S.hist.length > 80) S.hist.shift();
  S.fut = [];
  S.p = newP;
  if (!opts.saved) scheduleSave();
  renderAll();
}
function mutate(fn, opts) { const q = JSON.parse(JSON.stringify(S.p)); fn(q); commit(q, opts); }
function scheduleSave() {
  $("#saveState").textContent = "Saving…";
  clearTimeout(S.saveTimer);
  S.saveTimer = setTimeout(async () => {
    try { await api(`/api/projects/${S.pid}`, { method: "PUT", body: JSON.stringify(S.p) }); $("#saveState").textContent = "Saved"; }
    catch (e) { $("#saveState").textContent = "Not saved: " + e.message; }
  }, 450);
}
function undo() { if (!S.hist.length) return; S.fut.push(JSON.stringify(S.p)); S.p = JSON.parse(S.hist.pop()); scheduleSave(); renderAll(); toast("Undone"); }
function redo() { if (!S.fut.length) return; S.hist.push(JSON.stringify(S.p)); S.p = JSON.parse(S.fut.pop()); scheduleSave(); renderAll(); }
async function serverOps(ops) {
  const r = await api(`/api/projects/${S.pid}/ops`, { method: "POST", body: JSON.stringify({ ops }) });
  commit(r.project, { saved: true });
  const skipped = r.notes.filter(n => n.startsWith("Skipped")); if (skipped.length) toast(skipped.join(" "));
  return r;
}

// ---------------------------------------------------------------- home
async function showHome() {
  stop();
  $("#editor").classList.add("hidden"); $("#home").classList.remove("hidden");
  history.replaceState(null, "", "/");
  const list = await api("/api/projects");
  const g = $("#projectGrid"); g.innerHTML = "";
  const nw = document.createElement("div"); nw.className = "pcard new"; nw.innerHTML = `<span style="font-size:30px">+</span>New reel`; nw.onclick = newProject; g.append(nw);
  for (const p of list) {
    const c = document.createElement("div"); c.className = "pcard";
    c.innerHTML = `<div class="thumb" ${p.thumb ? `style="background-image:url('/api/projects/${p.id}/thumb/${encodeURIComponent(p.thumb)}')"` : ""}>${p.thumb ? "" : "✦"}</div>
      <div class="meta"><b></b><span class="muted small">${p.draft ? `✏️ draft · ${p.clips} clip${p.clips === 1 ? "" : "s"} · tap to keep going` : `${p.shots} steps · ${p.length}s`}</span></div><button class="del" title="Delete">✕</button>`;
    $("b", c).textContent = p.name;
    c.onclick = () => p.draft && typeof mgResume === "function" ? mgResume(p.id) : openProject(p.id);
    $(".del", c).onclick = async e => { e.stopPropagation(); if (confirm(`Delete “${p.name}”? Its copied clips and exports are deleted too.`)) { await api(`/api/projects/${p.id}`, { method: "DELETE" }); showHome(); } };
    g.append(c);
  }
}
async function newProject() { const name = prompt("Name your reel", "New reel"); if (name === null) return; const p = await api("/api/projects", { method: "POST", body: JSON.stringify({ name }) }); openProject(p.id); }

async function openProject(id) {
  S.pid = id; S.p = await api(`/api/projects/${id}`); S.songs = await api(`/api/projects/${id}/songs`); S.hist = []; S.fut = []; S.t = 0; S.sel = null; S.chat = [];
  $("#home").classList.add("hidden"); $("#editor").classList.remove("hidden");
  history.replaceState(null, "", `/?p=${id}`);
  $("#chatLog").innerHTML = "";
  aiSay(S.p.shots.length ? "Hi! Tell me what to change: pacing, captions, font, music, effects… I'll edit it and you can undo anytime." :
    "Hi! Add your clips on the left (or drop them in). I'll pick the best moments and make a first edit.");
  renderAll();
}

// ---------------------------------------------------------------- render UI
function renderAll() {
  if (!S.p) return;
  $("#projectName").value = S.p.name;
  $("#emptyStage").classList.toggle("hidden", S.p.shots.length > 0);
  $("#snapBeat").checked = S.p.snap !== false;
  $("#bpmLabel").textContent = `${(+S.p.bpm).toFixed(0)} BPM`;
  renderMedia(); renderMusic(); renderStyle(); renderSounds(); renderTimeline(); renderInspector(); syncLayers(true); drawFrame();
  if (window.renderExtras) window.renderExtras();
}

function renderMedia() {
  const g = $("#mediaGrid"); g.innerHTML = "";
  const used = new Set(S.p.shots.map(s => s.media));
  for (const m of [...S.p.media].sort((a, b) => a.name.localeCompare(b.name))) {
    const d = document.createElement("div"); d.className = "mitem"; d.draggable = true; d.title = m.name;
    d.style.backgroundImage = `url('${m.kind === "video" ? thumbUrl(m) : proxyUrl(m)}')`;
    if (m.kind === "video") d.style.backgroundSize = "1200% 100%", d.style.backgroundPosition = "45% 0";
    d.innerHTML = `${used.has(m.name) ? '<span class="used">in</span>' : ""}<span class="dur">${m.kind === "video" ? fmt(m.duration) : "photo"}</span><button class="add" title="Add to timeline">+</button>`;
    $(".add", d).onclick = e => { e.stopPropagation(); addShot(m.name); };
    d.ondragstart = e => e.dataTransfer.setData("text/media", m.name);
    g.append(d);
  }
}
function addShot(name) { serverOps([{ op: "add_shot", media: name, at: Math.max(0, S.p.shots.length - 1) }]).then(() => toast(`Added ${name} before the reveal`)); }

function renderMusic() {
  const l = $("#songList"); l.innerHTML = "";
  const songs = [{ file: null, name: "No music" }, ...(S.songs || S.meta.songs)];
  for (const s of songs) {
    const d = document.createElement("div"); d.className = "song" + ((S.p.music.file || null) === s.file ? " active" : "");
    d.innerHTML = `${s.file ? '<button class="play-mini">▶</button>' : '<span style="width:26px;text-align:center">∅</span>'}<span class="nm"></span>${s.source ? `<span class="src">${s.source}</span>` : ""}`;
    $(".nm", d).textContent = s.name;
    d.onclick = () => serverOps([{ op: "set_music", file: s.file }]);
    const pb = $(".play-mini", d);
    if (pb) pb.onclick = e => { e.stopPropagation(); previewSong(s.file, pb); };
    l.append(d);
  }
  $("#musicVol").value = S.p.music.volume ?? 0.85;
}
let songPreview = null;
function previewSong(file, btn) {
  if (songPreview && songPreview.dataset.file === file && !songPreview.paused) { songPreview.pause(); btn.textContent = "▶"; return; }
  if (songPreview) songPreview.pause();
  $$(".play-mini").forEach(b => b.textContent = "▶");
  songPreview = new Audio(`/api/projects/${S.pid}/music/${encodeURIComponent(file)}`); songPreview.dataset.file = file;
  songPreview.play(); btn.textContent = "❚❚";
}

function renderStyle() {
  const g = $("#flavorGrid"); g.innerHTML = "";
  for (const [name, f] of Object.entries(S.meta.flavors)) {
    const d = document.createElement("div"); d.className = "flavor" + (S.p.flavor === name ? " active" : "");
    const fill = `rgb(${f.fill})`, stroke = f.stroke ? `rgb(${f.stroke})` : "transparent";
    d.innerHTML = `<div class="sample" style="font-family:'${f.font}';color:${fill};-webkit-text-stroke:${Math.min(3, f.stroke_w / 2)}px ${stroke};paint-order:stroke fill;${f.box ? `background:rgba(${f.box[0]});padding:2px 8px;border-radius:12px;align-self:flex-start;` : ""}">tiny panda</div>
      <div class="name">${name} · ${FLAVOR_BLURB[name] || ""}</div>`;
    d.onclick = () => mutate(q => { q.flavor = name; q.style = {}; });
    g.append(d);
  }
  const L = look();
  const fs = $("#stFont"); if (!fs.options.length) for (const f of S.meta.fonts) fs.add(new Option(f.split("-")[0], f));
  fs.value = L.font; $("#stSize").value = L.size; $("#stAnim").value = L.anim; $("#stTransition").value = L.transition;
  $("#stReveal").value = L.reveal; $("#stGrade").value = L.grade;
  const hex = c => c ? "#" + c.slice(0, 3).map(v => v.toString(16).padStart(2, "0")).join("") : "#000000";
  $("#stFill").value = hex(L.fill); $("#stStroke").value = hex(L.stroke);
  $("#stHandle").value = S.p.handle || "";
}
function setStyle(key, value) { mutate(q => { q.style = Object.assign({}, q.style, { [key]: value }); }); }

function renderSounds() {
  $("#clayVol").value = S.p.clay_audio ?? 0.5;
  const g = $("#sfxGrid"); g.innerHTML = "";
  for (const t of [...S.meta.sfx, "none"]) {
    const d = document.createElement("div"); d.className = "sfx" + (S.p.sfx.theme === t ? " active" : "");
    d.innerHTML = `<span>${t}</span>${t !== "none" ? '<button class="play-mini" style="width:24px;height:24px;border-radius:50%;border:none;background:#ffffff14;cursor:pointer">▶</button>' : ""}`;
    d.onclick = () => mutate(q => { q.sfx.theme = t; });
    const b = $("button", d); if (b) b.onclick = e => { e.stopPropagation(); playSfx(t, "pop"); setTimeout(() => playSfx(t, "reveal"), 500); };
    g.append(d);
  }
  $("#sfxVol").value = S.p.sfx.volume ?? 0.55; $("#sfxCuts").checked = S.p.sfx.cuts !== false; $("#sfxReveal").checked = S.p.sfx.reveal !== false;
  $("#sfxSmart").checked = S.p.sfx.smart !== false;
  // the sound library: hear it, or drop it at the playhead
  const lib = S.meta.library || [], L = $("#sfxLib"); L.innerHTML = "";
  for (const x of lib) {
    const d = document.createElement("div"); d.className = "lib-sfx";
    d.innerHTML = `<button class="sfx-hear">${esc(x.label)}</button><button class="sfx-add" title="Add at the playhead">＋</button>`;
    $(".sfx-hear", d).onclick = () => playFile(x.file);
    $(".sfx-add", d).onclick = () => {
      mutate(q => { q.sfx.placed = (q.sfx.placed || []).concat([{ key: x.key, t: +S.t.toFixed(2) }]).sort((a, b) => a.t - b.t); });
      playFile(x.file); toast(`${x.label} at ${fmt(S.t)}`);
    };
    L.append(d);
  }
  const P = $("#sfxPlaced"); P.innerHTML = "";
  (S.p.sfx.placed || []).forEach((pl, i) => {
    const x = lib.find(y => y.key === pl.key); if (!x) return;
    const r = document.createElement("div"); r.className = "placed";
    r.innerHTML = `<button class="go">${fmt(pl.t)}</button><span>${esc(x.label)}</span><button class="nudge" data-d="-0.1" title="A bit earlier">◀</button><button class="nudge" data-d="0.1" title="A bit later">▶</button><button class="drop" title="Take it out">✕</button>`;
    $(".go", r).onclick = () => seek(pl.t);
    $$(".nudge", r).forEach(b => b.onclick = () => mutate(q => { q.sfx.placed[i].t = Math.max(0, +(q.sfx.placed[i].t + +b.dataset.d).toFixed(2)); }));
    $(".drop", r).onclick = () => mutate(q => { q.sfx.placed = q.sfx.placed.filter((_, k) => k !== i); });
    P.append(r);
  });
}

// ---------------------------------------------------------------- timeline
const pps = () => +$("#tlZoom").value;
function renderTimeline() {
  const T = total(), px = pps(), width = Math.max(T * px + 200, $("#timeline").clientWidth - 24);
  $("#tlInner").style.width = width + "px";
  const r = $("#ruler"); r.innerHTML = "";
  for (let s = 0; s <= T + 4; s++) { const k = document.createElement("div"); k.className = "tick"; k.style.left = s * px + "px"; k.textContent = s % 2 === 0 || px > 60 ? `${s}s` : ""; r.append(k); }
  if (px > 30) for (let b = 0; b <= T; b += beat()) { const k = document.createElement("div"); k.className = "beat"; k.style.left = b * px + "px"; r.append(k); }
  // video
  const vt = $("#videoTrack"); vt.innerHTML = "";
  const st = starts();
  S.p.shots.forEach((s, i) => {
    const m = media(s.media) || {};
    const d = document.createElement("div"); d.className = "clip" + (S.sel?.type === "shot" && S.sel.id === s.id ? " sel" : "");
    d.style.left = st[i] * px + "px"; d.style.width = Math.max(8, s.dur * px - 3) + "px";
    if (m.thumb) d.style.backgroundImage = `url('${m.kind === "video" ? thumbUrl(m) : proxyUrl(m)}')`;
    const sp = speedOf(s), role = i === 0 ? "hook" : i === S.p.shots.length - 1 ? "reveal" : `step ${i}`;
    d.innerHTML = `${s.kind === "video" ? `<span class="spd ${sp > 3 ? "fast" : ""}">${sp.toFixed(1)}x${s.ramp && s.ramp !== "none" ? " ⤳" : ""}</span>` : ""}<div class="lbl">${role} · ${s.media}</div><div class="handle"></div>`;
    d.draggable = true;
    d.onclick = e => { select("shot", s.id); seek(st[i] + 0.01); };
    d.ondragstart = e => { e.dataTransfer.setData("text/shot", String(i)); };
    d.ondragover = e => { e.preventDefault(); d.classList.add("drag-over"); };
    d.ondragleave = () => d.classList.remove("drag-over");
    d.ondrop = e => {
      e.preventDefault(); d.classList.remove("drag-over");
      const from = e.dataTransfer.getData("text/shot"), med = e.dataTransfer.getData("text/media");
      if (from !== "") serverOps([{ op: "move_shot", index: +from, to: +from < i ? i - 1 : i }]);
      else if (med) serverOps([{ op: "add_shot", media: med, at: i }]);
    };
    $(".handle", d).onmousedown = e => dragLength(e, s, i, d);
    if (s.kind === "video") {
      const hl = document.createElement("div"); hl.className = "handle-l"; hl.title = "Drag to cut off the start of this clip";
      hl.onmousedown = e => dragTrim(e, i, "in", { px: pps() }); d.append(hl);
    }
    vt.append(d);
  });
  vt.ondragover = e => e.preventDefault();
  vt.ondrop = e => { const med = e.dataTransfer.getData("text/media"); if (med && e.target === vt) serverOps([{ op: "add_shot", media: med, at: S.p.shots.length }]); };
  // captions
  const ct = $("#captionTrack"); ct.innerHTML = "";
  S.p.captions.forEach((c, k) => {
    const d = document.createElement("div"); d.className = "cap" + (c.text ? "" : " empty") + (c.auto ? " auto" : "") + (S.sel?.type === "cap" && S.sel.id === c.id ? " sel" : "");
    d.style.left = c.start * px + "px"; d.style.width = Math.max(10, (c.end - c.start) * px - 2) + "px";
    if (c.pos === "middle") d.style.top = "22px";
    if (c.pos === "bottom2") { d.style.height = "10px"; d.style.top = "10px"; d.style.lineHeight = "9px"; d.style.fontSize = "8px"; }
    d.textContent = c.text || "+ add text";
    d.onclick = () => { select("cap", c.id); seek(c.start + 0.3); };
    ct.append(d);
  });
  const at = $("#audioTrack"); at.innerHTML = "";
  if (S.p.music.file) { const d = document.createElement("div"); d.className = "aud"; d.style.left = 0; d.style.width = T * px + "px"; d.textContent = "♪ " + S.p.music.file; at.append(d); }
  if (window.timelineExtras) window.timelineExtras();
  placePlayhead();
}
function dragLength(e, s, i, el) {
  e.preventDefault(); e.stopPropagation();
  const x0 = e.clientX, d0 = s.dur, px = pps(), sp = speedOf(s);
  let dur = d0;
  const mv = ev => {
    dur = Math.max(0.4, d0 + (ev.clientX - x0) / px);
    if (S.p.snap !== false) dur = Math.max(1, Math.round(dur / beat())) * beat();
    el.style.width = dur * px - 3 + "px";
    $(".lbl", el).textContent = `${(dur / beat()).toFixed(0)} beats · ${dur.toFixed(1)}s`;
  };
  const up = () => {
    removeEventListener("mousemove", mv); removeEventListener("mouseup", up);
    if (Math.abs(dur - d0) > 0.01) serverOps([{ op: "set_shot", index: i, seconds: dur, ...(s.kind === "video" ? { speed: sp } : {}) }]);
  };
  addEventListener("mousemove", mv); addEventListener("mouseup", up);
}
// Trim the start or end of a clip (or slide which part is used) with a live preview, like CapCut.
// The step keeps its length, so the music and every later cut stay exactly where they are:
// keeping less of the clip just plays it slower (smooth slow motion in the export).
const MIN_SPEED = 0.3;
function dragTrim(e, i, edge, opt) {
  e.preventDefault(); e.stopPropagation();
  select("shot", S.p.shots[i].id);
  const before = JSON.stringify(S.p), s = S.p.shots[i], D = (media(s.media) || {}).duration || s.out;
  const a0 = s.in, b0 = s.out, x0 = e.clientX, st = starts()[i], sp0 = speedOf(s);
  const minLen = Math.max(0.2, s.dur * MIN_SPEED);
  const toSec = dx => opt.strip ? dx / opt.strip.width * D : dx / opt.px * sp0;
  let moved = false;
  const mv = ev => {
    const d = toSec(ev.clientX - x0);
    if (Math.abs(ev.clientX - x0) > 2) moved = true;
    if (edge === "in") s.in = +clamp(a0 + d, 0, b0 - minLen).toFixed(3);
    else if (edge === "out") s.out = +clamp(b0 + d, a0 + minLen, D).toFixed(3);
    else { const len = b0 - a0, a = clamp(a0 + d, 0, Math.max(0, D - len)); s.in = +a.toFixed(3); s.out = +(a + len).toFixed(3); }
    // show the frame right at the edge being dragged
    S.t = edge === "out" ? st + s.dur - 0.04 : st + 0.001;
    showFrame(); drawFrame(); placePlayhead();
    const tip = $("#trimTip"); tip.classList.remove("hidden");
    tip.textContent = `${edge === "in" ? "Starts at" : edge === "out" ? "Ends at" : "Uses"} ${edge === "out" ? fmt(s.out) : fmt(s.in)}` +
      ` · ${speedOf(s).toFixed(2)}x${speedOf(s) < 0.8 ? " (smooth slow-mo)" : ""}`;
  };
  const up = () => {
    removeEventListener("mousemove", mv); removeEventListener("mouseup", up);
    $("#trimTip").classList.add("hidden");
    if (!moved) { S.p = JSON.parse(before); if (opt.onClick) opt.onClick(); return; }
    S.hist.push(before); if (S.hist.length > 80) S.hist.shift(); S.fut = [];
    scheduleSave(); renderAll();
  };
  addEventListener("mousemove", mv); addEventListener("mouseup", up);
}
function placePlayhead() { $("#playhead").style.left = S.t * pps() + "px"; $("#timeLabel").textContent = `${fmt(S.t)} / ${fmt(total())}`; }

// ---------------------------------------------------------------- inspector
function select(type, id) {
  S.sel = { type, id };
  $$(".tabs[data-group=right] button").forEach(b => b.classList.toggle("active", b.dataset.tab === "inspect"));
  $$(".panel.right .tab-body").forEach(b => b.classList.toggle("hidden", b.dataset.body !== "inspect"));
  renderTimeline(); renderInspector();
}
function renderInspector() {
  const el = $("#inspector");
  if (!S.sel) { el.innerHTML = `<div class="insp-empty">Click a step or caption on the timeline to edit it.<br><br>Tip: drag steps to reorder, drag a step's right edge to make it longer.</div>`; return; }
  if (S.sel.type !== "shot" && S.sel.type !== "cap" && window.extraInspector) return window.extraInspector(el);
  if (S.sel.type === "cap") return renderCapInspector(el);
  const i = S.p.shots.findIndex(s => s.id === S.sel.id); const s = S.p.shots[i];
  if (!s) { S.sel = null; return renderInspector(); }
  const m = media(s.media) || {}, sp = speedOf(s), beats = s.dur / beat();
  const role = i === 0 ? "Hook" : i === S.p.shots.length - 1 ? "Reveal" : `Step ${i}`;
  const cap = S.p.captions.find(c => c.shot === s.id && (c.pos || "top") === "top") || S.p.captions.find(c => Math.abs(c.start - starts()[i]) < 0.2 && c.pos === "top");
  el.innerHTML = `<h3>${role} <span class="tag">${s.media}</span></h3>
    ${s.kind === "video" ? `<div class="source-strip" id="srcStrip" title="Click to move this step to that part of the clip"></div>
    <div class="muted small">Using ${fmt(s.in)}–${fmt(s.out)} of ${fmt(m.duration || 0)}${sp < 0.8 ? " · smooth slow-mo" : ""}. Drag the yellow edges to cut the start or end; the step keeps its length so the music doesn't move.</div>
    <div class="moments" id="moments"></div>` : ""}
    <div class="field"><span>Caption</span><textarea id="iCap" rows="2" placeholder="type a caption…"></textarea></div>
    <div class="field"><span>Length</span><input type="range" id="iBeats" min="1" max="16" step="1"><span class="val">${beats.toFixed(0)} beats</span></div>
    ${s.kind === "video" ? `
    <div class="field"><span>Speed</span><input type="range" id="iSpeed" min="-2" max="4.3" step="0.05"><span class="val">${sp.toFixed(1)}x</span></div>
    <div class="field"><span>Speed ramp</span><select id="iRamp">${Object.entries(S.meta.ramps).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div>
    <label class="check"><input type="checkbox" id="iMute"> Mute this clip's own sound</label>` : ""}
    <div class="field"><span>Zoom</span><input type="range" id="iZoom" min="1" max="2.5" step="0.05"><span class="val">${s.zoom[0].toFixed(2)}x</span></div>
    <div class="field"><span>Push-in</span><input type="range" id="iPush" min="0" max="0.4" step="0.01"></div>
    <div class="insp-actions">
      <button class="btn" id="iFocus">◎ Set zoom spot</button>
      <button class="btn" id="iDup">Duplicate</button>
      <button class="btn" id="iDel">Delete</button>
    </div>`;
  $("#iCap").value = cap ? cap.text : "";
  $("#iCap").onchange = e => serverOps([{ op: "caption_for_shot", index: i, text: e.target.value }]);
  $("#iBeats").value = Math.round(beats);
  $("#iBeats").onchange = e => serverOps([{ op: "set_shot", index: i, beats: +e.target.value, ...(s.kind === "video" ? { speed: sp } : {}) }]);
  $("#iZoom").value = s.zoom[0]; $("#iPush").value = s.zoom[1] - s.zoom[0];
  const zoomCh = () => mutate(q => { const z = +$("#iZoom").value; q.shots[i].zoom = [z, z + +$("#iPush").value]; });
  $("#iZoom").onchange = zoomCh; $("#iPush").onchange = zoomCh;
  $("#iFocus").onclick = () => { S.focusMode = i; $("#stage").classList.add("focus-mode"); $("#focusHint").classList.remove("hidden"); seek(starts()[i] + s.dur / 2); };
  $("#iDup").onclick = () => mutate(q => { const c = JSON.parse(JSON.stringify(s)); c.id = Math.random().toString(16).slice(2, 10); q.shots.splice(i + 1, 0, c); });
  $("#iDel").onclick = () => { serverOps([{ op: "remove_shot", index: i }]); S.sel = null; };
  if (window.shotInspectorExtras) window.shotInspectorExtras(el, i, s);
  if (s.kind === "video") {
    $("#iSpeed").value = Math.log2(sp);
    $("#iSpeed").oninput = e => { $("#iSpeed").nextElementSibling.textContent = (2 ** +e.target.value).toFixed(1) + "x"; };
    $("#iSpeed").onchange = e => serverOps([{ op: "set_shot", index: i, speed: 2 ** +e.target.value }]);
    $("#iRamp").value = s.ramp || "none";
    $("#iRamp").onchange = e => mutate(q => { q.shots[i].ramp = e.target.value; });
    $("#iMute").checked = !!s.mute; $("#iMute").onchange = e => mutate(q => { q.shots[i].mute = e.target.checked; });
    const strip = $("#srcStrip"), D = m.duration || 1;
    strip.style.backgroundImage = `url('${thumbUrl(m)}')`;
    strip.style.backgroundSize = `auto 100%`;
    const win = document.createElement("div"); win.className = "win"; win.style.left = (s.in / D * 100) + "%"; win.style.width = Math.max(1, (s.out - s.in) / D * 100) + "%";
    win.title = "Drag to use a different part of the clip";
    win.innerHTML = `<div class="th l" title="Drag to change where this clip starts"></div><div class="th r" title="Drag to change where this clip ends"></div>`;
    strip.append(win);
    const box = () => strip.getBoundingClientRect();
    win.onmousedown = e => dragTrim(e, i, e.target.classList.contains("l") ? "in" : e.target.classList.contains("r") ? "out" : "slide", { strip: box() });
    win.onclick = e => e.stopPropagation();
    for (const [a, b, sc] of m.highlights || []) { const h = document.createElement("div"); h.className = "hl"; h.style.left = a / D * 100 + "%"; h.style.width = (b - a) / D * 100 + "%"; h.style.opacity = 0.4 + 0.6 * sc; strip.append(h); }
    strip.onclick = e => { const r = strip.getBoundingClientRect(), c = (e.clientX - r.left) / r.width * D; moveWindow(i, c); };
    const mo = $("#moments");
    (m.highlights || []).slice(0, 5).forEach(([a, b, sc], k) => {
      const ch = document.createElement("button"); ch.className = "chip"; ch.textContent = `${k === 0 ? "★ best" : "moment"} ${fmt(a)}`;
      ch.onclick = () => moveWindow(i, (a + b) / 2); mo.append(ch);
    });
  }
}
function moveWindow(i, center) {
  mutate(q => { const s = q.shots[i], len = s.out - s.in, D = (media(s.media) || {}).duration || len; const a = clamp(center - len / 2, 0, Math.max(0, D - len)); s.in = +a.toFixed(3); s.out = +(a + len).toFixed(3); });
  seek(starts()[i] + 0.01);
}
function renderCapInspector(el) {
  const k = S.p.captions.findIndex(c => c.id === S.sel.id), c = S.p.captions[k];
  if (!c) { S.sel = null; return renderInspector(); }
  el.innerHTML = `<h3>Caption</h3>
    <textarea id="cText" rows="3" style="width:100%;max-width:none"></textarea>
    <p class="muted small">Press Enter for a new line. Keep it short: 2-5 words reads best.</p>
    <div class="field"><span>Big word</span><select id="cAccent"></select></div>
    <div class="field"><span>Position</span><select id="cPos"><option value="top">Top</option><option value="middle">Lower (speech)</option><option value="bottom">Bottom</option><option value="bottom2">Small, bottom</option></select></div>
    <div class="field"><span>Starts</span><input type="number" id="cStart" step="0.1"></div>
    <div class="field"><span>Ends</span><input type="number" id="cEnd" step="0.1"></div>
    <div class="insp-actions"><button class="btn" id="cDel">Delete caption</button></div>`;
  const fillAccent = () => {
    const rows = c.text.split("\n").map(l => l.trim()).filter(l => l.includes(" "));      // a whole line can be the big words (stacked title)
    const words = [...new Set(rows.concat(c.text.match(/[A-Za-z][A-Za-z']*/g) || []))];
    $("#cAccent").innerHTML = `<option value="">None</option>` + words.map(w => `<option>${esc(w)}</option>`).join("");
    $("#cAccent").value = words.includes(c.accent) ? c.accent : "";
  };
  fillAccent();
  $("#cAccent").onchange = e => mutate(q => { const x = q.captions.find(y => y.id === c.id); if (x) { if (e.target.value) x.accent = e.target.value; else delete x.accent; } });
  $("#cText").addEventListener("change", fillAccent);
  $("#cText").value = c.text; $("#cPos").value = c.pos || "top"; $("#cStart").value = c.start.toFixed(2); $("#cEnd").value = c.end.toFixed(2);
  $("#cText").oninput = e => { c.text = e.target.value; drawFrame(); };
  $("#cText").onchange = e => serverOps([{ op: "set_caption", index: k, text: e.target.value }]);
  $("#cPos").onchange = e => serverOps([{ op: "set_caption", index: k, pos: e.target.value }]);
  $("#cStart").onchange = e => serverOps([{ op: "set_caption", index: k, start: +e.target.value }]);
  $("#cEnd").onchange = e => serverOps([{ op: "set_caption", index: k, end: +e.target.value }]);
  $("#cDel").onclick = () => { serverOps([{ op: "remove_caption", index: k }]); S.sel = null; };
}

// ---------------------------------------------------------------- preview engine
const layers = {}; // media name -> element
function layerFor(name) {
  if (layers[name]) return layers[name];
  const m = media(name); if (!m) return null;
  let el;
  if (m.kind === "video") { el = document.createElement("video"); el.src = proxyUrl(m); el.preload = "auto"; el.muted = false; el.playsInline = true; el.volume = 0; el.preservesPitch = true; }
  else { el = document.createElement("img"); el.src = proxyUrl(m); }
  $("#layers").append(el); layers[name] = el; return el;
}
function syncLayers(force) {
  // preload the current and next shots
  if (!S.p.shots.length) return;
  const i = shotAt(S.t);
  for (const k of [i - 1, i, i + 1, i + 2]) if (S.p.shots[k]) layerFor(S.p.shots[k].media);
  $("#stage").style.filter = GRADE_CSS[look().grade] || "";
}
let lastIdx = -1, music = null, clock0 = 0, t0 = 0;
function sourceTime(s, t, st) { const u = (t - st) / s.dur; return s.in + (s.out - s.in) * rampPos(s.ramp || "none", u); }
function zoomAt(s, u) { const [z0, z1] = s.zoom || [1, 1]; const e = 0.5 - 0.5 * Math.cos(Math.PI * clamp(u, 0, 1)); return Math.max(1, z0 + (z1 - z0) * e); }
function showFrame() {
  if (!S.p.shots.length) return;
  const st = starts(), i = shotAt(S.t), s = S.p.shots[i], u = (S.t - st[i]) / s.dur;
  const el = layerFor(s.media); if (!el) return;
  for (const e of Object.values(layers)) if (e !== el && !e._fadeOut) { e.classList.remove("on"); if (e.tagName === "VIDEO" && !e.paused) e.pause(); }
  el.classList.add("on");
  const L = look(), k = S.t - st[i];
  // transitions (approximate, the export is exact)
  let scaleExtra = 1, prevEl = null, prevAlpha = 0;
  const isReveal = i === S.p.shots.length - 1 && i > 0 && S.p.reveal !== false;
  if (i > 0 && (isReveal ? k < 0.35 : (L.transition === "crossfade" || L.transition === "whip") && k < 0.22)) {
    const ps = S.p.shots[i - 1]; prevEl = layerFor(ps.media);
    if (prevEl && prevEl !== el) { prevAlpha = 1 - k / (isReveal ? 0.35 : 0.22); prevEl.classList.add("on"); prevEl.style.opacity = prevAlpha; prevEl.style.zIndex = 2; prevEl._fadeOut = true; }
  }
  for (const e of Object.values(layers)) if (e !== prevEl && e._fadeOut) { e._fadeOut = false; e.style.opacity = ""; e.style.zIndex = ""; e.classList.remove("on"); }
  if (i > 0 && L.transition === "zoom" && k < 0.22 && !isReveal) scaleExtra = 1 + 0.14 * (1 - k / 0.22) ** 2;
  const z = zoomAt(s, u) * scaleExtra, [fx, fy] = s.focus || [0.5, 0.5];
  el.style.transformOrigin = `${fx * 100}% ${fy * 100}%`; el.style.transform = `scale(${z})`; el.style.zIndex = 1;
  if (el.tagName === "VIDEO") {
    const want = sourceTime(s, S.t, st[i]);
    const sp = speedOf(s) * rampSpeed(s.ramp || "none", u);
    const clayOn = (S.p.clay_audio || 0) > 0 && !s.mute && speedOf(s) <= 3;
    el.volume = clayOn ? clamp(S.p.clay_audio, 0, 1) : 0;
    if (S.playing && sp <= 16) {
      el.playbackRate = clamp(sp, 0.0625, 16);
      if (el.paused) el.play().catch(() => {});
      if (Math.abs(el.currentTime - want) > 0.25) el.currentTime = want;
    } else {
      if (!el.paused && !S.playing) el.pause();
      if (S.playing && !el.paused) el.pause();
      if (Math.abs(el.currentTime - want) > 1 / 30 && !el.seeking) el.currentTime = want;
    }
  }
  if (window.layoutFrame) window.layoutFrame(s, el, k, u);
  if (S.playing && i !== lastIdx && lastIdx !== -1) {
    if (i === S.p.shots.length - 1 && S.p.sfx.reveal !== false) playSfx(S.p.sfx.theme, "reveal");
    else if (i > 0 && S.p.sfx.cuts !== false) playSfx(S.p.sfx.theme, "pop");
  }
  lastIdx = i;
}

// overlay: captions, flashes, reveal particles, progress bar
const ctx = $("#overlay").getContext("2d");
const fontsLoaded = new Set();
function ensureFont(name) {
  if (fontsLoaded.has(name)) return; fontsLoaded.add(name);
  const f = new FontFace(name, `url(/fonts/${name}.ttf)`); f.load().then(ff => { document.fonts.add(ff); drawFrame(); renderStyle(); }).catch(() => {});
}
function drawFrame() {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, 540, 960);
  if (!S.p || !S.p.shots.length) return;
  ctx.setTransform(0.5, 0, 0, 0.5, 0, 0);
  const L = look(), T = total(), st = starts(), i = shotAt(S.t), k = S.t - st[i];
  ensureFont(L.font);
  if (i > 0 && k < 0.22 && i < S.p.shots.length - 1) {
    const p = k / 0.22;
    if (L.transition === "flash") { ctx.fillStyle = `rgba(255,252,245,${0.55 * (1 - p) ** 2})`; ctx.fillRect(0, 0, W, H); }
    if (L.transition === "dip") { ctx.fillStyle = `rgba(255,240,235,${p < 0.5 ? p * 2 : 2 - p * 2})`; ctx.fillRect(0, 0, W, H); }
  }
  if (S.p.shots.length > 1 && S.p.reveal !== false) drawReveal(L, S.t - st[st.length - 1]);
  for (const c of S.p.captions) if (S.t >= c.start && S.t < c.end && c.text && c.text.trim()) drawCaption(L, c, T);
  if (window.drawOverlays) window.drawOverlays(ctx);
  if (L.progress) {
    const c = L.progress, y = H - 46, x1 = 60 + (W - 120) * Math.min(1, S.t / T);
    ctx.fillStyle = "rgba(255,255,255,.27)"; rr(60, y, W - 120, 10, 5); ctx.fill();
    ctx.fillStyle = `rgba(${c},.9)`; rr(60, y, Math.max(10, x1 - 60), 10, 5); ctx.fill();
    ctx.beginPath(); ctx.arc(x1, y + 5, 12, 0, 7); ctx.fillStyle = `rgb(${c})`; ctx.fill();
  }
}
function rr(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h); }
function accentLines(text, accent) {
  // the caption with its big word moved onto a line of its own (same rule as the export)
  if (!accent) return null;
  const bare = l => l.replace(/[^\w' ]/g, "").trim().toLowerCase(), all = text.split("\n");
  const mid = all.slice(0, -1).findIndex(l => bare(l) && bare(l) === bare(accent));
  if (mid >= 0) return all.map((l, j) => [j === mid ? l.trim() : l.trim().toUpperCase(), j === mid]).filter(([l]) => l);   // stacked title
  const re = new RegExp(`(?<![\\w'])${accent.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![\\w'])[!?.…]*`, "i");
  let took = false; const out = [];
  for (let line of text.split("\n")) {
    if (!took) { const m = line.match(re); if (m) { took = true; accent = m[0]; line = (line.slice(0, m.index) + line.slice(m.index + m[0].length)).trim().replace(/\s{2,}/g, " "); } }
    if (line) out.push([line, false]);
  }
  if (!took) return null;
  const rows = [];      // small words rewrapped, so no lonely word is left on a line (same as the export)
  for (const w of out.map(([l]) => l).join(" ").split(/\s+/).filter(Boolean)) {
    if (rows.length && rows[rows.length - 1].length + 1 + w.length <= 20) rows[rows.length - 1] += " " + w; else rows.push(w);
  }
  return rows.map(r => [r, false]).concat([[accent, true]]);
}
function drawAccentCaption(L, c, T, lines) {
  const stack = lines.some(([, b]) => b) && !lines[lines.length - 1][1];
  const pos = c.pos || "top", size = L.size * (stack ? 0.78 : 1), big = L.size * (stack ? 2.0 : 1.8), k = S.t - c.start, anim = L.anim;
  const n = lines.reduce((a, [l]) => a + l.length + 1, 0);
  let scale = 1, dy = 0, alpha = Math.min(1, k / 0.15), shown = Infinity;
  if (anim === "pop") { const p = Math.min(1, k / 0.22); scale = 0.7 + 0.3 * (1 - (1 - p) ** 3) + 0.06 * Math.sin(Math.PI * p); alpha = Math.min(1, k / 0.1); }
  else if (anim === "bounce") { const p = Math.min(1, k / 0.45); scale = 1 + 0.18 * Math.exp(-6 * p) * Math.cos(14 * p) - 0.18 * (1 - p) ** 6; alpha = Math.min(1, k / 0.08); }
  else if (anim === "slide") { const p = Math.min(1, k / 0.3); dy = 50 * (1 - p) ** 3; alpha = p; }
  else if (anim === "type" || anim === "words") { const step = anim === "type" ? Math.min(0.04, Math.max(0.015, (c.end - c.start) * 0.4 / n)) : 0.024; shown = Math.floor(k / step) + 1; alpha = 1; }
  if (c.end < T - 0.01) alpha *= Math.min(1, (c.end - S.t) / 0.1);
  if (alpha <= 0) return;
  const fill = L.fill, stroke = L.stroke && L.stroke_w ? L.stroke : null;
  const afill = stroke || [255, 216, 77], astroke = stroke ? fill : [60, 40, 30];
  const Y0 = (L.safe ? { top: H * 0.115, middle: H * 0.68, bottom: H * 0.66 } : { top: H * 0.115, middle: H * 0.74, bottom: H * 0.77 })[pos] ?? H * 0.115;
  const heights = lines.map(([, b]) => (b ? big : size) * 1.12), blockH = heights.reduce((a, b) => a + b + 16, -16);
  const Y = pos === "top" ? Y0 : Y0 - (blockH - L.size * 1.2);
  ctx.save(); ctx.globalAlpha = alpha; ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.lineJoin = "round";
  ctx.translate(W / 2, Y + blockH / 2 + dy); ctx.scale(scale, scale); ctx.translate(-W / 2, -(Y + blockH / 2));
  let y = Y, left = shown;
  lines.forEach(([line, isBig], i) => {
    const part = line.slice(0, Math.max(0, left)); left -= line.length + 1;
    const fs = isBig ? big : size; ctx.font = `${fs}px '${L.font}'`;
    if (L.box && !isBig && part) { const w = ctx.measureText(line).width + 44, [col, rad] = L.box; ctx.fillStyle = `rgba(${col[0]},${col[1]},${col[2]},${(col[3] ?? 255) / 255})`; rr(W / 2 - w / 2, y - 10, w, fs * 1.12 + 20, rad); ctx.fill(); }
    if (part) {
      const fullW = ctx.measureText(line).width, partW = ctx.measureText(part).width, x = W / 2 - fullW / 2 + partW / 2;
      const [f_, s_] = isBig ? [afill, astroke] : [fill, stroke];
      if (s_ && (isBig || stroke)) { ctx.strokeStyle = `rgb(${s_})`; ctx.lineWidth = (L.stroke_w || 4) * 2 * fs / L.size; ctx.strokeText(part, x, y); }
      ctx.fillStyle = `rgb(${f_})`; ctx.fillText(part, x, y);
    }
    y += heights[i] + 16;
  });
  ctx.restore();
}
function drawCaption(L, c, T) {
  const lines = (c.pos || "top") !== "bottom2" && accentLines(c.text, c.accent);
  if (lines) return drawAccentCaption(L, c, T, lines);
  const pos = c.pos || "top", size = L.size * (pos === "bottom2" ? 0.68 : 1), k = S.t - c.start;
  const anim = pos === "bottom2" ? "fade" : L.anim;
  let scale = 1, dy = 0, alpha = Math.min(1, k / 0.15), text = c.text;
  if (anim === "pop") { const p = Math.min(1, k / 0.22); scale = 0.7 + 0.3 * (1 - (1 - p) ** 3) + 0.06 * Math.sin(Math.PI * p); alpha = Math.min(1, k / 0.1); }
  else if (anim === "bounce") { const p = Math.min(1, k / 0.45); scale = 1 + 0.18 * Math.exp(-6 * p) * Math.cos(14 * p) - 0.18 * (1 - p) ** 6; alpha = Math.min(1, k / 0.08); }
  else if (anim === "slide") { const p = Math.min(1, k / 0.3); dy = 50 * (1 - p) ** 3; alpha = p; }
  else if (anim === "type") { const n = c.text.length, per = Math.min(0.04, Math.max(0.015, (c.end - c.start) * 0.4 / n)); text = c.text.slice(0, Math.min(n, Math.floor(k / per) + 1)); alpha = 1; }
  else if (anim === "words") { const words = c.text.replace(/\n/g, " \n ").split(" "); text = words.slice(0, Math.floor(k / 0.12) + 1).join(" ").replace(/ \n /g, "\n"); alpha = 1; }
  if (c.end < T - 0.01) alpha *= Math.min(1, (c.end - S.t) / 0.1);
  if (alpha <= 0) return;
  const Y = (L.safe ? { top: H * 0.115, middle: H * 0.68, bottom: H * 0.66, bottom2: H * 0.735 } : { top: H * 0.115, middle: H * 0.74, bottom: H * 0.77, bottom2: H * 0.835 })[pos];
  const full = c.text.split("\n"), shown = text.split("\n"), lh = size * 1.18 + 8;
  ctx.save(); ctx.globalAlpha = alpha;
  ctx.font = `${size}px '${L.font}'`; ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.lineJoin = "round";
  const blockH = full.length * lh;
  ctx.translate(W / 2, Y + blockH / 2 + dy); ctx.scale(scale, scale); ctx.translate(-W / 2, -(Y + blockH / 2));
  full.forEach((line, n) => {
    const y = Y + n * lh, part = shown[n] ?? "";
    if (L.box) {
      const w = ctx.measureText(line).width + 56, [col, rad] = L.box;
      ctx.fillStyle = `rgba(${col[0]},${col[1]},${col[2]},${(col[3] ?? 255) / 255})`; rr(W / 2 - w / 2, y - 12, w, size * 1.18 + 14, rad); ctx.fill();
    }
    if (!part) return;
    const fullW = ctx.measureText(line).width, partW = ctx.measureText(part).width, x = W / 2 - fullW / 2 + partW / 2;
    if (L.stroke && L.stroke_w) { ctx.strokeStyle = `rgb(${L.stroke})`; ctx.lineWidth = L.stroke_w * 2 * size / L.size; ctx.strokeText(part, x, y); }
    ctx.fillStyle = `rgb(${L.fill})`; ctx.fillText(part, x, y);
  });
  ctx.restore();
}
const PCOLORS = ["255,182,193", "255,222,140", "170,220,255", "190,240,190", "230,200,255", "255,255,255"];
const particles = Array.from({ length: 60 }, (_, i) => { const r = n => { const x = Math.sin(i * 12.9898 + n * 78.233) * 43758.5453; return x - Math.floor(x); }; return { x: 0.08 + 0.84 * r(1), y: 0.12 + 0.48 * r(2), d: 0.5 * r(3), s: 0.7 + 0.6 * r(4), rot: 360 * r(5), spin: -200 + 400 * r(6), c: PCOLORS[Math.floor(r(7) * 6)] }; });
function drawReveal(L, dt) {
  const kind = L.reveal; if (dt < 0 || dt > 2.4 || kind === "none") return;
  if (dt < 0.3) { ctx.fillStyle = `rgba(255,250,240,${0.31 * (1 - dt / 0.3)})`; ctx.fillRect(0, 0, W, H); }
  const n = { sparkles: 8, hearts: 14, confetti: 60, bubbles: 18, petals: 22 }[kind] || 8;
  for (const p of particles.slice(0, n)) {
    const lt = dt - p.d; if (lt < 0 || lt > 1.9) continue;
    const a = Math.min(1, lt / 0.15) * Math.min(1, (1.9 - lt) / 0.4);
    ctx.save(); ctx.globalAlpha = a;
    if (kind === "sparkles") { const k = Math.sin(Math.PI * Math.min(1, lt / 0.7)); if (lt > 0.7) { ctx.restore(); continue; } star(p.x * W, p.y * H, 30 * k + 10); }
    else if (kind === "hearts") { heart(p.x * W + 30 * Math.sin(lt * 3 + p.rot), (p.y + 0.25) * H - lt * 260 * p.s, 34 * p.s); }
    else if (kind === "bubbles") { const x = p.x * W + 20 * Math.sin(lt * 2.5 + p.rot), y = (p.y + 0.3) * H - lt * 300 * p.s, r = 26 * p.s; ctx.strokeStyle = "rgba(255,255,255,.86)"; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.stroke(); }
    else if (kind === "confetti") { const x = W / 2 + (p.x - 0.5) * W * Math.min(1, lt * 3) * 1.2, y = H * 0.38 + (p.y - 0.4) * H * Math.min(1, lt * 3) + 500 * lt * lt * p.s; ctx.translate(x, y); ctx.rotate((p.rot + p.spin * lt) * Math.PI / 180); ctx.fillStyle = `rgb(${p.c})`; ctx.fillRect(-18 * p.s, -9 * p.s, 36 * p.s, 18 * p.s * Math.abs(Math.cos(lt * 6))); }
    else if (kind === "petals") { const x = p.x * W + 60 * Math.sin(lt * 2 + p.rot), y = (p.y - 0.35) * H + lt * 420 * p.s; ctx.translate(x, y); ctx.rotate((p.rot + p.spin * lt) * Math.PI / 180); ctx.fillStyle = "rgb(255,190,205)"; ctx.beginPath(); ctx.ellipse(0, 0, 16, 26, 0, 0, 7); ctx.fill(); }
    ctx.restore();
  }
}
function star(x, y, r) { ctx.fillStyle = "rgba(255,248,220,.95)"; ctx.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, rr_ = i % 2 ? r * 0.25 : r; ctx.lineTo(x + Math.cos(a) * rr_, y + Math.sin(a) * rr_); } ctx.fill(); }
function heart(x, y, s) { ctx.fillStyle = "rgb(255,140,170)"; ctx.beginPath(); ctx.moveTo(x, y + s * 0.35); ctx.bezierCurveTo(x - s, y - s * 0.4, x - s * 0.4, y - s, x, y - s * 0.4); ctx.bezierCurveTo(x + s * 0.4, y - s, x + s, y - s * 0.4, x, y + s * 0.35); ctx.fill(); }

// sound effects in preview
let actx = null; const sfxBuf = {};
async function playSfx(theme, which) {
  if (!theme || theme === "none") return;
  const files = { leaf: ["leaf-pop.wav", "sparkle-reveal.wav"] }[theme] || [`${theme}-pop.wav`, `${theme}-reveal.wav`];
  const file = files[which === "pop" ? 0 : 1];
  try {
    actx = actx || new AudioContext();
    if (!sfxBuf[file]) sfxBuf[file] = await actx.decodeAudioData(await (await fetch(`/sounds/${file}`)).arrayBuffer());
    const src = actx.createBufferSource(), g = actx.createGain(); g.gain.value = (S.p.sfx.volume ?? 0.55) * (which === "pop" ? 1 : 1.45);
    src.buffer = sfxBuf[file]; src.connect(g).connect(actx.destination); src.start();
  } catch (e) {}
}

async function playFile(file, vol = 0.8) {
  try {
    actx = actx || new AudioContext();
    if (!sfxBuf[file]) sfxBuf[file] = await actx.decodeAudioData(await (await fetch(`/sounds/${file}`)).arrayBuffer());
    const src = actx.createBufferSource(), g = actx.createGain(); g.gain.value = vol;
    src.buffer = sfxBuf[file]; src.connect(g).connect(actx.destination); src.start();
  } catch (e) {}
}
let lastSfxT = 0;
function placedSounds(t) {      // your library sounds, as the playhead passes them
  if (!S.playing) { lastSfxT = t; return; }
  if (t < lastSfxT) lastSfxT = t - 0.001;
  const lib = (S.meta && S.meta.library) || [];
  for (const pl of (S.p.sfx.placed || []).concat(window.momentSounds ? momentSounds() : [])) {
    if (pl.t > lastSfxT && pl.t <= t) { const x = lib.find(y => y.key === pl.key); if (x) playFile(x.file, pl.volume ?? 0.8); }
  }
  lastSfxT = t;
}

// transport
function musicOffset() { const m = S.p.music; return m.offset === "auto" ? (m.resolved ?? m.near ?? 0) : +m.offset; }
function play() {
  if (!S.p.shots.length) return;
  if (S.t >= total() - 0.05) S.t = 0;
  S.playing = true; $("#playBtn").textContent = "❚❚"; lastIdx = shotAt(S.t);
  if (S.p.music.file) {
    if (!music || music.dataset.file !== S.p.music.file) { music = new Audio(`/api/projects/${S.pid}/music/${encodeURIComponent(S.p.music.file)}`); music.dataset.file = S.p.music.file; }
    music.volume = clamp(S.p.music.volume ?? 0.85, 0, 1); music.currentTime = musicOffset() + S.t; music.play().catch(() => {});
  }
  if (S.p.voiceover && S.p.voiceover.file) {
    const vf = S.p.voiceover.file;
    if (!S.vo || S.vo.dataset.file !== vf) { S.vo = new Audio(`/api/projects/${S.pid}/voiceover/${encodeURIComponent(vf)}`); S.vo.dataset.file = vf; }
    const vt = S.t - (S.p.voiceover.start || 0);
    if (vt >= 0) { S.vo.currentTime = vt; S.vo.play().catch(() => {}); }
    if (music) music.volume = clamp((S.p.music.volume ?? 0.85) * 0.45, 0, 1);
  }
  clock0 = performance.now(); t0 = S.t; requestAnimationFrame(tick);
}
function stop() { S.playing = false; $("#playBtn").textContent = "▶"; if (music) music.pause(); if (S.vo) S.vo.pause(); for (const e of Object.values(layers)) if (e.tagName === "VIDEO") e.pause(); }
function tick() {
  if (!S.playing) return;
  S.t = music && S.p.music.file && !music.paused && music.currentTime > 0 ? music.currentTime - musicOffset() : t0 + (performance.now() - clock0) / 1000;
  if (S.t >= total()) { S.t = total(); stop(); }
  placedSounds(S.t);
  syncLayers(); showFrame(); drawFrame(); placePlayhead(); followPlayhead();
  if (S.playing) requestAnimationFrame(tick);
}
function seek(t) { S.t = clamp(t, 0, Math.max(0, total() - 0.001)); if (S.playing) { stop(); play(); } syncLayers(); showFrame(); drawFrame(); placePlayhead(); }
function followPlayhead() { const tl = $("#timeline"), x = S.t * pps(); if (x > tl.scrollLeft + tl.clientWidth - 80 || x < tl.scrollLeft) tl.scrollLeft = x - 120; }

// ---------------------------------------------------------------- AI chat
function aiSay(text, undoable) {
  const d = document.createElement("div"); d.className = "msg ai"; d.textContent = text;
  if (undoable) { const u = document.createElement("span"); u.className = "undo-link"; u.textContent = "↶ undo this"; u.onclick = () => { undo(); u.remove(); }; d.append(u); }
  $("#chatLog").append(d); $("#chatLog").scrollTop = 1e9; return d;
}
const SUGGEST = ["make it slower", "cuter font", "add hearts at the end", "louder clay sounds", "fresh snappy edit", "caption 2: the teeniest ears"];
function renderSuggestions() {
  const g = $("#suggestions"); g.innerHTML = "";
  for (const s of SUGGEST) { const c = document.createElement("button"); c.className = "chip"; c.textContent = s; c.onclick = () => sendChat(s); g.append(c); }
}
async function sendChat(text) {
  text = text.trim(); if (!text) return;
  const u = document.createElement("div"); u.className = "msg user"; u.textContent = text; $("#chatLog").append(u);
  const th = aiSay("Thinking…"); th.classList.add("thinking");
  try {
    const r = await api(`/api/projects/${S.pid}/chat`, { method: "POST", body: JSON.stringify({ message: text, history: S.chat }) });
    th.remove();
    S.chat.push({ role: "user", content: text }, { role: "assistant", content: r.reply });
    if (r.ops.length) commit(r.project, { saved: true });
    aiSay(r.reply, r.ops.length > 0);
  } catch (e) { th.remove(); aiSay("Sorry, that didn't work: " + e.message); }
}
async function refreshAi() {
  try { S.meta.ai = (await api("/api/meta")).ai; } catch (e) {}
  const a = S.meta.ai, el = $("#aiStatus");
  el.innerHTML = a.claude ? `<span class="dot on"></span> Claude is on` : a.ready ? `<span class="dot on"></span> Free AI on · ${a.model}` : a.running ? `<span class="dot"></span> Ollama is running. Run <b>ollama pull ${a.model}</b> to finish setup` : `<span class="dot"></span> Built-in commands · <u>turn on the free AI</u>`;
  el.onclick = () => $("#aiModal").classList.remove("hidden");
}

// ---------------------------------------------------------------- import & export
async function uploadFiles(files) {
  files = [...files].filter(f => /^(video|image)\//.test(f.type) || /\.(mov|mp4|m4v|jpe?g|png|heic|webp)$/i.test(f.name));
  if (!files.length) return;
  const fd = new FormData(); for (const f of files) fd.append("files", f);
  const bar = $("#importProgress"); bar.classList.remove("hidden"); setBar(bar, 0, `Uploading ${files.length} file${files.length > 1 ? "s" : ""}…`);
  try {
    const j = await uploadWithProgress(`/api/projects/${S.pid}/upload`, fd, f => setBar(bar, f * 0.3, `Uploading… ${Math.round(f * 100)}%`));
    await watchJob(j.id, (f, m) => setBar(bar, 0.3 + f * 0.7, m));
    await reloadProject(); toast("Clips ready ✦ first edit made"); bar.classList.add("hidden");
  } catch (e) { setBar(bar, 1, "Import failed: " + e.message); }
}
function uploadWithProgress(url, fd, onp) {
  return new Promise((res, rej) => {
    const x = new XMLHttpRequest(); x.open("POST", url);
    x.upload.onprogress = e => e.lengthComputable && onp(e.loaded / e.total);
    x.onload = () => x.status < 300 ? res(JSON.parse(x.responseText)) : rej(new Error(x.responseText));
    x.onerror = () => rej(new Error("network error")); x.send(fd);
  });
}
// phone → this reel: scan the code, pick clips, and they land in Media (nothing is made for you)
const PC = { run: 0 };
function closePhoneClips() { PC.run++; $("#phoneClipsBox").classList.add("hidden"); $("#phoneClipsBox").innerHTML = ""; }
async function phoneClips() {
  const box = $("#phoneClipsBox");
  if (!box.classList.contains("hidden")) return closePhoneClips();
  const run = ++PC.run, pid = S.pid, live = () => run === PC.run && S.pid === pid && !$("#editor").classList.contains("hidden");
  box.classList.remove("hidden"); box.innerHTML = `<p class="muted small">Making your QR code…</p>`;
  let token;
  try {
    const r = await api("/api/phone/inbox", { method: "POST" });
    if (!live()) return;
    token = r.token;
    box.innerHTML = `<div class="qr">${r.qr}</div><b>Scan this with your phone's camera</b>
      <p class="muted small">Same Wi-Fi as this computer. Pick your clips and keep that page open until they all say ✓. If Windows asks about networks, allow <b>Private networks</b>.</p>
      <p class="small pc-status">Waiting for clips…</p><button class="btn small-btn pc-close">Done</button>`;
    $(".pc-close", box).onclick = closePhoneClips;
  } catch (e) { if (live()) box.innerHTML = `<p class="small">Couldn't make the code: ${e.message}</p>`; return; }
  const say = t => { const el = live() && $(".pc-status", box); if (el) el.textContent = t; };
  let seen = 0, quiet = 0, total = 0, misses = 0;
  while (live()) {
    await new Promise(r => setTimeout(r, 1500));
    if (!live()) break;
    try {
      const got = (await api(`/api/phone/inbox/${token}`)).files;
      misses = 0;
      if (got.length !== seen) { seen = got.length; quiet = 0; say(`${total + seen} received…`); continue; }
      if (!got.length || ++quiet < 2) continue;                 // wait until nothing new has come for a moment
      const j = await api(`/api/projects/${pid}/import-inbox`, { method: "POST", body: JSON.stringify({ token, names: got.map(f => f.name) }) });
      const res = await watchJob(j.id, (f, m) => say(m));
      total += res.added.length; seen = 0; quiet = 0;
      if (S.pid === pid) await reloadProject();
      say(`${total} clip${total === 1 ? "" : "s"} added ✓ You can send more.`);
    } catch (e) {
      if (++misses < 3) continue;
      if (live()) { say("Stopped: " + e.message + " Click the button again for a new code."); PC.run++; }
    }
  }
  if (run === PC.run) closePhoneClips();                        // left the reel: put the code away
}
function setBar(bar, f, msg) { $("div", bar).style.width = f * 100 + "%"; $("span", bar).textContent = msg; }
async function watchJob(id, onp) {
  for (;;) {
    const j = await api(`/api/jobs/${id}`); onp(j.progress, j.message);
    if (j.done) { if (j.error) throw new Error(j.error); return j.result; }
    await new Promise(r => setTimeout(r, 700));
  }
}
async function reloadProject() { S.songs = await api(`/api/projects/${S.pid}/songs`); const p = await api(`/api/projects/${S.pid}`); commit(p, { saved: true }); }

async function doExport() {
  stop();
  const m = $("#exportModal"), body = $("#exportBody"); m.classList.remove("hidden");
  body.innerHTML = `<p>Rendering your reel in full quality (1080×1920). Leave this window open.</p><div class="progress" id="expBar"><div></div><span>Starting…</span></div>`;
  try {
    const j = await api(`/api/projects/${S.pid}/render`, { method: "POST" });
    const r = await watchJob(j.id, (f, msg) => setBar($("#expBar"), f, msg));
    const url = f => `/api/projects/${S.pid}/renders/${f}`;
    body.innerHTML = `<div class="export-result"><video src="${url(r.files[0])}" controls autoplay muted loop playsinline></video>
      <div class="export-files">${r.files.map(f => `<a class="btn ${f.includes("music") ? "primary" : ""}" href="${url(f)}?download=1">⬇ ${f.includes("sfx-only") ? "Sound effects only (add a trending sound in the app)" : "With music"}</a>`).join("")}
      <div class="section-title">Publish kit</div><div id="kit"></div></div></div>`;
    publishKit($("#kit"));
    if (window.afterExport) window.afterExport(r);
  } catch (e) { body.innerHTML = `<p>Export failed: ${e.message}</p>`; }
}
function publishKit(el) {
  // ready-to-paste text for each app (posting itself stays manual or via the app's free scheduler)
  const caps = S.p.captions.filter(c => c.text && c.pos === "top").map(c => c.text.replace(/\n/g, " "));
  const hook = caps[0] || S.p.name, name = S.p.name;
  const tags = ["#clayart", "#polymerclay", "#handmade", "#smallbusiness", "#asmr"];
  const kit = {
    "Instagram / TikTok caption": `${hook} ✨\n\n${caps.slice(1).join(" → ")}\n\nwould you keep it or gift it? 🤍\n\n${tags.join(" ")}`,
    "YouTube Shorts title": `${name} | satisfying handmade process #shorts`.slice(0, 100),
  };
  el.innerHTML = "";
  for (const [k, v] of Object.entries(kit)) {
    const box = document.createElement("div"); box.innerHTML = `<div class="muted small" style="margin:6px 0 3px">${k}</div><textarea rows="${v.split("\n").length + 1}" style="width:100%;max-width:none"></textarea><button class="btn">Copy</button>`;
    $("textarea", box).value = v; $("button", box).onclick = () => { navigator.clipboard.writeText($("textarea", box).value); toast("Copied"); };
    el.append(box);
  }
}

// ---------------------------------------------------------------- wire up
function bind() {
  $("#newProject").onclick = newProject; $("#backHome").onclick = showHome;
  $("#projectName").onchange = e => mutate(q => { q.name = e.target.value || "Untitled reel"; });
  $("#undo").onclick = undo; $("#redo").onclick = redo;
  $("#playBtn").onclick = () => S.playing ? stop() : play(); $("#toStart").onclick = () => seek(0);
  $("#exportBtn").onclick = doExport; $("#closeExport").onclick = () => $("#exportModal").classList.add("hidden");
  $("#closeAi").onclick = () => { $("#aiModal").classList.add("hidden"); refreshAi(); };
  $$(".tabs").forEach(nav => nav.onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    $$("button", nav).forEach(x => x.classList.toggle("active", x === b));
    $$(".tab-body", nav.parentElement).forEach(x => x.classList.toggle("hidden", x.dataset.body !== b.dataset.tab));
  });
  // media
  $("#fileInput").onchange = e => uploadFiles(e.target.files);
  $("#phoneClipsBtn").onclick = phoneClips;
  const dz = $("#dropZone");
  ["dragover", "dragenter"].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => dz.addEventListener(ev, () => dz.classList.remove("over")));
  dz.addEventListener("drop", e => { e.preventDefault(); uploadFiles(e.dataTransfer.files); });
  document.addEventListener("dragover", e => e.preventDefault());
  document.addEventListener("drop", e => { if (S.pid && !$("#editor").classList.contains("hidden") && e.dataTransfer.files.length && !e.target.closest(".drop")) { e.preventDefault(); uploadFiles(e.dataTransfer.files); } });
  $("#folderBtn").onclick = async () => {
    const bar = $("#importProgress"); bar.classList.remove("hidden");
    try { const j = await api(`/api/projects/${S.pid}/import-folder`, { method: "POST", body: JSON.stringify({ folder: $("#folderPath").value }) }); await watchJob(j.id, (f, m) => setBar(bar, f, m)); await reloadProject(); bar.classList.add("hidden"); toast("Folder imported ✦"); }
    catch (e) { setBar(bar, 1, e.message); }
  };
  $$("[data-pace]").forEach(b => b.onclick = () => serverOps([{ op: "auto_edit", pace: b.dataset.pace }]).then(() => toast(`Fresh ${b.dataset.pace} edit ✦ (undo to go back)`)));
  // music
  $("#musicVol").onchange = e => mutate(q => { q.music.volume = +e.target.value; });
  $("#musicInput").onchange = async e => {
    const f = e.target.files[0]; if (!f) return; const fd = new FormData(); fd.append("file", f);
    const r = await api(`/api/projects/${S.pid}/music`, { method: "POST", body: fd });
    S.songs = await api(`/api/projects/${S.pid}/songs`);
    await serverOps([{ op: "set_music", file: r.file }]); toast(r.bpm ? `Song added (${r.bpm} BPM). Tap “Sync cuts” to match it.` : "Song added");
  };
  $("#beatSync").onclick = async () => { toast("Listening for the beat…", 6000); try { const p = await api(`/api/projects/${S.pid}/beat-sync`, { method: "POST" }); commit(p, { saved: true }); toast(`Synced to ${(+p.bpm).toFixed(0)} BPM ♪`); } catch (e) { toast(e.message); } };
  // style
  $("#stFont").onchange = e => setStyle("font", e.target.value);
  $("#stSize").onchange = e => setStyle("size", +e.target.value);
  $("#stAnim").onchange = e => setStyle("anim", e.target.value);
  $("#stTransition").onchange = e => setStyle("transition", e.target.value);
  $("#stReveal").onchange = e => setStyle("reveal", e.target.value);
  $("#stGrade").onchange = e => setStyle("grade", e.target.value);
  const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  $("#stFill").onchange = e => setStyle("fill", rgb(e.target.value));
  $("#stStroke").onchange = e => setStyle("stroke", rgb(e.target.value));
  $("#stHandle").onchange = e => mutate(q => { q.handle = e.target.value; const c = q.captions.find(c => c.pos === "bottom2"); if (c) c.text = e.target.value; });
  // sounds
  $("#clayVol").onchange = e => mutate(q => { q.clay_audio = +e.target.value; });
  $("#sfxVol").onchange = e => mutate(q => { q.sfx.volume = +e.target.value; });
  $("#sfxCuts").onchange = e => mutate(q => { q.sfx.cuts = e.target.checked; });
  $("#sfxReveal").onchange = e => mutate(q => { q.sfx.reveal = e.target.checked; });
  $("#sfxSmart").onchange = e => mutate(q => { q.sfx.smart = e.target.checked; });
  // timeline
  $("#snapBeat").onchange = e => mutate(q => { q.snap = e.target.checked; });
  $("#tlZoom").oninput = renderTimeline;
  $("#ruler").onmousedown = e => {
    const go = ev => { const r = $("#tlInner").getBoundingClientRect(); seek((ev.clientX - r.left) / pps()); };
    go(e); const up = () => { removeEventListener("mousemove", go); removeEventListener("mouseup", up); };
    addEventListener("mousemove", go); addEventListener("mouseup", up);
  };
  $("#addCaption").onclick = () => serverOps([{ op: "add_caption", start: +S.t.toFixed(2), end: +Math.min(total(), S.t + 2.5).toFixed(2), text: "new caption", pos: "top" }]).then(() => { const c = S.p.captions[S.p.captions.length - 1]; select("cap", c.id); });
  $("#splitBtn").onclick = splitAtPlayhead;
  // focus picking on the stage
  $("#stage").onclick = e => {
    if (S.focusMode === false) return;
    const r = $("#stage").getBoundingClientRect(), i = S.focusMode;
    const fx = clamp((e.clientX - r.left) / r.width, 0, 1), fy = clamp((e.clientY - r.top) / r.height, 0, 1);
    S.focusMode = false; $("#stage").classList.remove("focus-mode"); $("#focusHint").classList.add("hidden");
    mutate(q => { q.shots[i].focus = [+fx.toFixed(3), +fy.toFixed(3)]; if (q.shots[i].zoom[0] < 1.2) q.shots[i].zoom = [1.35, 1.45]; });
  };
  // chat
  $("#chatForm").onsubmit = e => { e.preventDefault(); const t = $("#chatText").value; $("#chatText").value = ""; sendChat(t); };
  $("#chatText").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#chatForm").requestSubmit(); } };
  // keys
  addEventListener("keydown", e => {
    if (!S.pid || $("#editor").classList.contains("hidden") || e.target.matches("input,textarea,select")) return;
    if (e.code === "Space") { e.preventDefault(); S.playing ? stop() : play(); }
    else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? redo() : undo(); }
    else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") { e.preventDefault(); redo(); }
    else if (e.key === "ArrowRight") seek(S.t + (e.shiftKey ? beat() : 1 / 30));
    else if (e.key === "ArrowLeft") seek(S.t - (e.shiftKey ? beat() : 1 / 30));
    else if (e.key.toLowerCase() === "s") splitAtPlayhead();
    else if ((e.key === "Delete" || e.key === "Backspace") && S.sel) {
      if (S.sel.type === "shot") { const i = S.p.shots.findIndex(s => s.id === S.sel.id); if (i >= 0) serverOps([{ op: "remove_shot", index: i }]); }
      else { const k = S.p.captions.findIndex(c => c.id === S.sel.id); if (k >= 0) serverOps([{ op: "remove_caption", index: k }]); }
      S.sel = null;
    }
  });
  addEventListener("resize", () => S.p && renderTimeline());
}
function splitAtPlayhead() {
  const i = shotAt(S.t), st = starts(), s = S.p.shots[i]; if (!s) return;
  let k = S.t - st[i];
  if (S.p.snap !== false) { const kb = Math.round(k / beat()) * beat(); if (kb >= 0.3 && s.dur - kb >= 0.3) k = kb; }  // keep both halves on the beat
  if (k < 0.3 || s.dur - k < 0.3) return toast("Move the playhead inside a step to split it");
  mutate(q => {
    const a = q.shots[i], b = JSON.parse(JSON.stringify(a)), u = k / a.dur;
    const mid = a.in + (a.out - a.in) * rampPos(a.ramp || "none", u);
    b.id = Math.random().toString(16).slice(2, 10); b.dur = +(a.dur - k).toFixed(4); b.in = +mid.toFixed(3);
    a.dur = +k.toFixed(4); a.out = +mid.toFixed(3);
    q.shots.splice(i + 1, 0, b);
  });
  toast("Split ✂ Click the part you don't want and press Delete");
}

(async function init() {
  bind();
  S.meta = await api("/api/meta");
  renderSuggestions(); refreshAi(); setInterval(() => S.pid && refreshAi(), 30000);
  for (const f of S.meta.fonts) ensureFont(f);
  const id = new URLSearchParams(location.search).get("p");
  if (id) { try { await openProject(id); return; } catch (e) {} }
  showHome();
})();
