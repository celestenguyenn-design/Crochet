// AI tools: CapCut-style word captions, photos that come alive, studio backgrounds, enhance, and templates.
const AI = { status: null, tpls: null, motion: "float", tplTimers: [] };
const CC_DEFAULT = { style: "karaoke", color: "#ffd84d", upper: false, emoji: false };

async function aiStatus(refresh) {
  if (!AI.status || refresh) AI.status = await api("/api/ai/status");
  return AI.status;
}

// ---------------------------------------------------------------- word captions in the preview (same as studio/cc.py)
function ccOf() { return Object.assign({}, CC_DEFAULT, (S.p && S.p.cc) || {}); }
function drawWordCaption(L, c) {
  const cc = ccOf(), words = c.words, style = cc.style, t = S.t;
  let k = -1; words.forEach((w, i) => { if (w[1] <= t) k = i; });
  const show = style === "pop" ? [Math.max(k, 0)] : style === "build" ? words.slice(0, Math.max(k, 0) + 1).map((_, i) => i) : words.map((_, i) => i);
  const size = style === "pop" ? 128 : 94, gap = Math.round(size * 0.28), sw = Math.max(4, Math.floor(size / 9));
  ctx.save();
  ctx.font = `${size}px '${L.font}'`; ctx.textBaseline = "top"; ctx.textAlign = "left"; ctx.lineJoin = "round";
  const items = show.map(i => { const w = cc.upper ? words[i][0].toUpperCase() : words[i][0]; return { i, w, ww: ctx.measureText(w).width + 2 * sw }; });
  const lines = []; let cur = [], cw = 0;
  for (const it of items) { if (cur.length && cw + gap + it.ww > W * 0.86) { lines.push(cur); cur = []; cw = 0; } cur.push(it); cw += (cw ? gap : 0) + it.ww; }
  if (cur.length) lines.push(cur);
  const lh = Math.round(size * 1.22), cy = H * (L.safe ? 0.56 : 0.6) + size * 0.5, top = cy - lh * lines.length / 2;
  const k0 = t - c.start, enter = 0.86 + 0.14 * (1 - (1 - Math.min(1, k0 / 0.14)) ** 3);
  const outA = c.end - t > 0.08 ? 1 : Math.max(0, (c.end - t) / 0.08);
  ctx.globalAlpha = outA;
  ctx.translate(W / 2, cy); ctx.scale(enter, enter); ctx.translate(-W / 2, -cy);
  let right = 0;
  lines.forEach((line, n) => {
    const tw = line.reduce((a, it) => a + it.ww, 0) + gap * (line.length - 1);
    let x = (W - tw) / 2; const y = top + n * lh;
    for (const it of line) {
      const active = it.i === k;
      let s = 1;
      if (active && ["karaoke", "pop", "build"].includes(style)) {
        const p = Math.min(1, (t - words[it.i][1]) / 0.18);
        s = (style === "karaoke" ? 1.1 : 1) + (style === "pop" ? 0.25 : 0.08) * Math.sin(Math.PI * p) * (1 - p * 0.3);
      }
      ctx.save(); ctx.translate(x + it.ww / 2, y + size / 2); ctx.scale(s, s); ctx.translate(-(x + it.ww / 2), -(y + size / 2));
      const tx = x + sw;
      if (style === "box" && active) {
        ctx.fillStyle = cc.color; rr(x - 16, y - 8, it.ww + 32, size * 1.12 + 18, 22); ctx.fill();
        ctx.fillStyle = "rgb(36,20,32)"; ctx.fillText(it.w, tx, y);
      } else {
        ctx.lineWidth = sw * 2; ctx.strokeStyle = "rgba(20,10,20,.43)"; ctx.strokeText(it.w, tx, y + 6);
        ctx.strokeStyle = "rgb(28,16,28)"; ctx.strokeText(it.w, tx, y);
        ctx.fillStyle = active && style !== "plain" ? cc.color : "#fff"; ctx.fillText(it.w, tx, y);
      }
      ctx.restore();
      x += it.ww + gap; right = Math.max(right, x);
    }
  });
  if (cc.emoji && c.emoji) {
    const p = Math.min(1, Math.max(0, (k0 - 0.1) / 0.25));
    if (p > 0) {
      const es = 110 * (0.4 + 0.6 * p + 0.15 * Math.sin(Math.PI * p));
      ctx.font = `${es}px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif`;
      ctx.fillText(c.emoji, Math.min(W - es - 20, right - gap + 10), top - es * 0.85);
    }
  }
  ctx.restore();
}
(function () {
  const base = drawCaption;
  drawCaption = function (L, c, T) {
    if (c.words && c.words.length && ccOf().style !== "plain") return drawWordCaption(L, c);
    return base(L, c, T);
  };
  // "enhance" shows in the preview as a CSS filter (the export does the real thing)
  const prev = window.drawOverlays;
  window.drawOverlays = function (cx) {
    const on = !!(S.p && S.p.style && S.p.style.enhance), el = $("#layers");
    const f = on ? "contrast(1.06) brightness(1.035) saturate(1.14)" : "";
    if (el && el.style.filter !== f) el.style.filter = f;
    if (prev) prev(cx);
  };
})();

// ---------------------------------------------------------------- the AI tools panel (editor)
async function openAI() {
  $("#aitoolsModal").classList.remove("hidden");
  const st = await aiStatus(true);
  renderAI(st);
}
function aiBusy(on, msg) {
  const b = $("#aiBar"); b.classList.toggle("hidden", !on);
  if (on) setBar(b, 0.02, msg || "Working…");
  $$("#aiBody button").forEach(x => x.disabled = on);
}
async function aiJob(url, body, label) {
  aiBusy(true, label);
  try {
    const j = await api(url, { method: "POST", body: JSON.stringify(body || {}) });
    const r = await watchJob(j.id, (f, m) => setBar($("#aiBar"), f, m));
    if (r && r.project) { commit(r.project, { saved: true }); }
    if (r && r.skipped) toast(`${r.skipped} photo${r.skipped > 1 ? "s" : ""} stayed still: the AI couldn't tell which part is your piece. Try a studio background first.`, 7000);
    else if (r && r.count) toast("Done ✨ press play to see it", 3000);
    return r;
  } catch (e) { toast("Couldn't do that: " + e.message, 6000); }
  finally { aiBusy(false); renderAI(AI.status); }
}
async function setCC(patch, extra) {
  const before = JSON.stringify(S.p);
  const p = await api(`/api/projects/${S.pid}/cc`, { method: "PUT", body: JSON.stringify(Object.assign({}, patch, extra || {})) });
  S.p = JSON.parse(before); commit(p, { saved: true });
  renderAI(AI.status);
}
function renderAI(st) {
  const body = $("#aiBody"); if (!st || !S.p) return;
  const cc = ccOf(), photos = S.p.shots.map((s, i) => [s, i]).filter(([s]) => s.kind === "photo" || s.orig);
  const spoken = S.p.captions.filter(c => c.words && c.words.length).length;
  const typed = S.p.captions.filter(c => c.text && !c.words && (c.pos === "middle" || !c.pos)).length;
  const sel = S.sel != null && S.p.shots[S.sel] ? S.sel : null;
  const selPhoto = sel != null && (S.p.shots[sel].kind === "photo" || S.p.shots[sel].orig);
  body.innerHTML = `
    <section class="ai-sec">
      <h3>💬 AI captions <span class="muted small">word by word, the spoken word lights up</span></h3>
      <div class="cc-styles">${Object.entries(st.cc_styles).map(([k, v]) => `<button class="cc-style${cc.style === k ? " active" : ""}" data-k="${k}"><span class="cc-demo cc-${k}" style="--acc:${cc.color}"><i>so</i> <i>cute</i> <i>omg</i></span><small>${esc(v)}</small></button>`).join("")}</div>
      <div class="cc-row"><span class="muted small">Highlight color</span>${st.cc_colors.map(c => `<button class="cc-dot${cc.color === c ? " active" : ""}" data-c="${c}" style="background:${c}"></button>`).join("")}
        <label class="check small"><input type="checkbox" id="ccUpper" ${cc.upper ? "checked" : ""}> ALL CAPS</label>
        <label class="check small"><input type="checkbox" id="ccEmoji" ${cc.emoji ? "checked" : ""}> Auto emoji</label></div>
      <p class="muted small">${spoken ? `${spoken} spoken caption${spoken > 1 ? "s use" : " uses"} this style.` : "No spoken captions yet: make some below."}</p>
      <div class="ai-btns">
        <button class="btn" id="aiAuto" ${st.speech ? "" : "disabled"}>CC From what's said in my clips</button>
        <button class="btn" id="aiVoice">🗣 AI voice + captions</button>
        ${typed ? `<button class="btn" id="aiTyped">Give my ${typed} middle caption${typed > 1 ? "s" : ""} this style</button>` : ""}
      </div>
    </section>
    <section class="ai-sec">
      <h3>🪄 Bring photos to life <span class="muted small">the piece floats toward you with 3D depth</span></h3>
      ${st.cutout.ready ? `
      <div class="cc-row"><span class="muted small">Motion</span>${[["float", "Float"], ["rise", "Rise up"], ["orbit", "Slow turn"]].map(([k, v]) => `<button class="chip${AI.motion === k ? " active" : ""}" data-m="${k}">${v}</button>`).join("")}</div>
      <div class="ai-btns">
        <button class="btn primary" id="aiAlive" ${photos.length ? "" : "disabled"}>🪄 Bring ${photos.length ? `all ${photos.length} photo${photos.length > 1 ? "s" : ""}` : "photos"} to life</button>
        ${selPhoto ? `<button class="btn" id="aiAliveOne">Just step ${sel + 1}</button>` : ""}
      </div>
      <p class="muted small">${photos.length ? "Takes about 10 seconds per photo. Each one becomes a short video clip you can trim like any other." : "There are no photo steps in this reel. Add photos to use this."}</p>` : aiSetupCard(st)}
    </section>
    <section class="ai-sec">
      <h3>🎨 Studio background <span class="muted small">AI cuts the piece out and puts it on a clean backdrop</span></h3>
      ${st.cutout.ready ? `
      <div class="bd-grid">${st.cutout.backdrops.map(b => `<button class="bd" data-b="${b.id}" title="${esc(b.name)}" style="background:${b.id === "blur" ? "linear-gradient(135deg,#d9cfc8,#f4ece6)" : b.id === "checker" ? `repeating-conic-gradient(${b.colors[0]} 0 25%, ${b.colors[1]} 0 50%) 0 0/24px 24px` : b.id === "dots" ? `radial-gradient(${b.colors[1]} 22%, transparent 24%) 0 0/18px 18px, ${b.colors[0]}` : `linear-gradient(${b.colors.join(",")})`}"><span>${esc(b.name)}</span></button>`).join("")}</div>
      <p class="muted small">${photos.length ? (selPhoto ? `Applies to step ${sel + 1} (the selected step). Select no step to change all ${photos.length} photos.` : `Applies to all ${photos.length} photo step${photos.length > 1 ? "s" : ""}. Select a step first to change just that one.`) : "Works on photo steps."}</p>` : `<p class="muted small">Uses the same one-time AI setup as above.</p>`}
      ${S.p.shots.some(s => s.orig) ? `<button class="btn small-btn" id="aiOrig">↩ Back to my original photos</button>` : ""}
    </section>
    <section class="ai-sec">
      <h3>✨ Enhance <span class="muted small">a touch brighter, richer color, crisper, less grain</span></h3>
      <label class="check"><input type="checkbox" id="aiEnh" ${S.p.style && S.p.style.enhance ? "checked" : ""}> Enhance every clip and photo</label>
    </section>`;
  $$(".cc-style", body).forEach(b => b.onclick = () => setCC({ style: b.dataset.k }));
  $$(".cc-dot", body).forEach(b => b.onclick = () => setCC({ color: b.dataset.c }));
  $("#ccUpper").onchange = e => setCC({ upper: e.target.checked });
  $("#ccEmoji").onchange = e => setCC({ emoji: e.target.checked });
  $("#aiAuto").onclick = () => { closeAI(); autoCaptions(); };
  $("#aiVoice").onclick = () => { closeAI(); $("#narrateBtn").click(); };
  const ty = $("#aiTyped"); if (ty) ty.onclick = () => setCC({}, { words_for_all: true });
  $$("[data-m]", body).forEach(b => b.onclick = () => { AI.motion = b.dataset.m; renderAI(st); });
  const al = $("#aiAlive"); if (al) al.onclick = () => aiJob(`/api/projects/${S.pid}/ai/alive`, { motion: AI.motion }, "Bringing your photos to life…");
  const a1 = $("#aiAliveOne"); if (a1) a1.onclick = () => aiJob(`/api/projects/${S.pid}/ai/alive`, { motion: AI.motion, indexes: [sel] }, "Bringing it to life…");
  $$(".bd", body).forEach(b => b.onclick = () => aiJob(`/api/projects/${S.pid}/ai/backdrop`, Object.assign({ kind: b.dataset.b }, selPhoto ? { indexes: [sel] } : {}), "Cutting out the piece…"));
  const og = $("#aiOrig"); if (og) og.onclick = async () => { const before = JSON.stringify(S.p); const p = await api(`/api/projects/${S.pid}/ai/original`, { method: "POST", body: JSON.stringify({}) }); S.p = JSON.parse(before); commit(p, { saved: true }); renderAI(st); };
  $("#aiEnh").onchange = e => mutate(q => { q.style = q.style || {}; q.style.enhance = e.target.checked; });
  const su = $("#aiSetup"); if (su) su.onclick = async () => { await aiJob("/api/ai/setup", {}, "Downloading the AI cutout model…"); AI.status = await aiStatus(true); renderAI(AI.status); };
}
function aiSetupCard(st) {
  return `<div class="ai-setup"><p class="small">One-time setup: downloads a free AI model that finds your piece in a photo (about ${st.cutout.size_mb} MB). It runs on your computer: nothing is uploaded.</p><button class="btn primary" id="aiSetup">Set up AI photo tools</button></div>`;
}
function closeAI() { $("#aitoolsModal").classList.add("hidden"); }

// ---------------------------------------------------------------- templates
async function showTemplates() {
  $("#home").classList.add("hidden"); $("#templates").classList.remove("hidden");
  AI.tpls = AI.tpls || await api("/api/templates");
  const st = await aiStatus().catch(() => null);
  const g = $("#tplGrid"); g.innerHTML = "";
  AI.tplTimers.forEach(clearInterval); AI.tplTimers = [];
  for (const t of AI.tpls) {
    ensureFont(t.font);
    const c = document.createElement("button"); c.className = "tpl-card" + (t.fast ? " fast" : "");
    const p = t.preview, words = p.sample.split(" ");
    c.innerHTML = `<div class="tpl-phone tr-${t.transition}" style="background:linear-gradient(160deg,${p.bg[0]},${p.bg[1]});--acc:${p.accent};--txt:${p.text}">
        <div class="tpl-hook" style="font-family:'${t.font}';color:${p.text}">${words.map(w => `<i>${esc(w)}</i>`).join(" ")}</div>
        <div class="tpl-piece">🧶</div><div class="tpl-flash"></div>
        <div class="tpl-cc cc-${t.cc}" style="--acc:${p.accent}"><i>so</i> <i>cute</i> <i>omg</i></div>
        ${t.tag ? `<span class="tpl-tag">${esc(t.tag)}</span>` : ""}</div>
      <b>${t.emoji} ${esc(t.name)}</b><span class="muted small">${esc(t.desc)}</span>`;
    c.onclick = () => openTemplate(t, st);
    g.append(c);
    // the little previews play: the hook's words, the caption style, and a cut every couple of seconds
    let n = 0;
    AI.tplTimers.push(setInterval(() => {
      n++;
      const hw = $$(".tpl-hook i", c), cw = $$(".tpl-cc i", c);
      hw.forEach((x, i) => x.classList.toggle("on", t.anim === "words" || t.anim === "type" ? i <= n % (hw.length + 2) : true));
      cw.forEach((x, i) => x.classList.toggle("on", i === n % 3));
      $(".tpl-cc", c).classList.toggle("built", t.cc === "build");
      if (n % (t.fast ? 1 : 5) === 0) { const ph = $(".tpl-phone", c); ph.classList.remove("cut"); void ph.offsetWidth; ph.classList.add("cut"); }
    }, 420));
  }
}
function hideTemplates() { AI.tplTimers.forEach(clearInterval); AI.tplTimers = []; $("#templates").classList.add("hidden"); showHome(); }
function openTemplate(t, st) {
  const m = $("#tplModal"); m.classList.remove("hidden");
  $("#tplTitle").textContent = `${t.emoji} ${t.name}`;
  const needsAI = t.alive && !(st && st.cutout.ready);
  $("#tplBody").innerHTML = `<p>${esc(t.desc)}</p>
    <p class="small"><b>What to film:</b> ${esc(t.clips)}</p>
    <div class="chips">${[`♪ ${t.genre} song`, `${t.pace} pace`, `${t.transition} cuts`, `${t.reveal} reveal`, `captions: ${t.cc}`].concat(t.narrate ? ["🗣 AI voice"] : []).concat(t.alive ? ["🪄 photos come alive"] : []).concat(t.backdrop ? [`🎨 ${t.backdrop} background`] : []).map(x => `<span class="badge">${esc(x)}</span>`).join(" ")}</div>
    ${needsAI ? `<p class="muted small">This one uses the AI photo tools: the one-time setup (about 180 MB) runs when you open 🪄 AI tools in the editor. Without it, photos get a gentle zoom instead.</p>` : ""}
    <p class="muted small">Same template, different reel every time: the hook, song, cuts and some colors change so your feed never repeats.</p>`;
  $("#tplUse").onclick = () => { m.classList.add("hidden"); openMagic({ template: t.id, templateName: `${t.emoji} ${t.name}`, narrate: t.narrate, alive: t.alive }); };
}
$("#tplBtn").onclick = showTemplates;
$("#tplBack").onclick = hideTemplates;
$("#tplClose").onclick = () => $("#tplModal").classList.add("hidden");
$("#aiBtn").onclick = openAI;
$("#aiClose").onclick = closeAI;

// the wizard remembers the template and the AI photo choice
(function () {
  const base = openMagic;
  openMagic = async function (pre = {}) {
    await base(pre);
    MG.template = pre.template || null;
    const tb = $("#mgTpl"); tb.classList.toggle("hidden", !MG.template);
    if (MG.template) { $("#mgTplName").textContent = pre.templateName || pre.template; }
    if (pre.narrate !== undefined) $("#mgNarrate").checked = !!pre.narrate;
    const st = await aiStatus().catch(() => null);
    $("#mgAliveRow").classList.toggle("hidden", !(st && st.cutout.ready));
    $("#mgAlive").checked = pre.alive !== undefined ? !!pre.alive : true;
  };
  $("#mgTplClear").onclick = () => { MG.template = null; $("#mgTpl").classList.add("hidden"); };
})();
