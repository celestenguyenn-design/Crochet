// The first 3 seconds: zoom punch, opening sound, progress bar, finished-piece tease, hook lines, depth text.
// Plus the talking-video edit in the AI tools panel.
const HK = { data: null, stopAt: null };

// ---------------------------------------------------------------- preview mirrors of the export
(function () {
  const baseZoom = zoomAt;
  zoomAt = function (s, u) {
    let z = baseZoom(s, u);
    if (s.punch) { const k = u * (s.dur || 1); z *= 1 + 0.22 * (1 - Math.min(1, k / 0.4)) ** 2; }
    return z;
  };
  const prevOv = window.drawOverlays;
  window.drawOverlays = function (cx) {
    if (prevOv) prevOv(cx);
    if (S.p && S.p.opener && S.p.opener.bar && !look().progress) {
      const T = total();
      ctx.fillStyle = "rgba(255,255,255,.27)"; rr(40, 26, W - 80, 10, 5); ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,.92)"; rr(40, 26, Math.max(10, (W - 80) * Math.min(1, S.t / T)), 10, 5); ctx.fill();
    }
    if (HK.stopAt != null && S.playing && S.t >= HK.stopAt) { HK.stopAt = null; stop(); }
  };
  const baseCap = drawCaption;
  drawCaption = function (L, c, T) {
    if (!c.behind) return baseCap(L, c, T);
    // the browser can't cut you out in real time: show the words big, the export puts them behind you
    const text = c.text.replace(/\n/g, " ").toUpperCase(), ws = text.split(" ");
    const lines = ws.length <= 2 ? [text] : [ws.slice(0, Math.ceil(ws.length / 2)).join(" "), ws.slice(Math.ceil(ws.length / 2)).join(" ")];
    ctx.save(); ctx.textAlign = "center"; ctx.textBaseline = "top";
    let size = 330; ctx.font = `${size}px '${L.font}'`;
    while (size > 90 && Math.max(...lines.map(l => ctx.measureText(l).width)) > W * 0.92) { size -= 10; ctx.font = `${size}px '${L.font}'`; }
    const k = S.t - c.start; ctx.globalAlpha = Math.min(1, k / 0.25) * 0.88;
    lines.forEach((l, n) => { ctx.fillStyle = "rgba(30,15,25,.35)"; ctx.fillText(l, W / 2 + 6, H * 0.2 + n * size * 0.95 + 10); ctx.fillStyle = L.fill || "#fff"; ctx.fillText(l, W / 2, H * 0.2 + n * size * 0.95); });
    ctx.globalAlpha = 1; ctx.font = "34px system-ui"; ctx.fillStyle = "rgba(255,255,255,.85)";
    ctx.fillText("↓ goes behind you in the export", W / 2, H * 0.2 + lines.length * size * 0.95 + 20);
    ctx.restore();
  };
})();

// ---------------------------------------------------------------- the First 3 seconds panel
async function openHook() {
  $("#hookModal").classList.remove("hidden");
  $("#hkBody").innerHTML = `<p class="muted">Loading…</p>`;
  HK.data = await api(`/api/projects/${S.pid}/opener`);
  renderHook();
}
function closeHook() { $("#hookModal").classList.add("hidden"); }
async function setOpener(patch) {
  const before = JSON.stringify(S.p);
  const p = await api(`/api/projects/${S.pid}/opener`, { method: "POST", body: JSON.stringify(patch) });
  S.p = JSON.parse(before); commit(p, { saved: true });
  HK.data = await api(`/api/projects/${S.pid}/opener`); renderHook(); seek(0.3);
}
function renderHook() {
  const d = HK.data, st = d.state, b = $("#hkBody");
  const tog = (k, label, why, on, dis) => `<label class="hk-tog${dis ? " dis" : ""}"><input type="checkbox" data-k="${k}" ${on ? "checked" : ""} ${dis ? "disabled" : ""}><span><b>${label}</b><small>${why}</small></span></label>`;
  b.innerHTML = `
    <div class="hk-score"><div class="hk-num">${d.score}<small>/${d.out_of}</small></div>
      <div>${d.checks.map(c => `<div class="hk-ck ${c.ok ? "ok" : ""}">${c.ok ? "✓" : "○"} ${esc(c.title)}</div>`).join("")}</div></div>
    <div class="section-title">How it opens</div>
    <div class="hk-open">
      <button class="hk-card${st.tease ? " active" : ""}" data-tease="1" ${st.can_tease ? "" : "disabled"}><b>🎁 Finished piece first</b><small>1 second of the result, then back to the start. Best for process reels.</small></button>
      <button class="hk-card${!st.tease ? " active" : ""}" data-tease="0"><b>▶ Straight in</b><small>Starts on your first shot.${st.can_tease ? "" : " (Your reel already opens on the piece.)"}</small></button>
    </div>
    <div class="section-title">Hook line (the words on screen)</div>
    <div class="hk-hooks">${d.hooks.map(h => `<button class="hook${h.replace(/\n/g, " ") === st.hook.replace(/\n/g, " ") ? " active" : ""}">${esc(h)}</button>`).join("")}</div>
    <div class="hk-own"><input id="hkOwn" placeholder="…or type your own (3-8 words)" maxlength="60"><button class="btn small-btn" id="hkOwnGo">Use</button></div>
    <div class="section-title">Scroll-stoppers</div>
    <div class="hk-togs">
      ${tog("punch", "Zoom punch", "the first frame snaps out from a close-up", st.punch)}
      ${tog("hit", "Opening sound", "a little sound right on frame 1", st.hit)}
      ${tog("bar", "Progress bar", "a thin bar at the top: people see it's short and stay", st.bar)}
      ${tog("behind", "Hook behind you", d.depth ? "big words behind you or your piece (AI cutout)" : "needs the AI photo tools setup (🪄 AI tools)", st.behind, !d.depth)}
    </div>
    <div class="ai-btns"><button class="btn primary" id="hkPlay">▶ Play the first 3 seconds</button>${st.behind ? `<button class="btn" id="hkPeek">👁 See the hook behind you</button>` : ""}</div>
    <img id="hkPeekImg" class="hk-peek hidden" alt="">`;
  $$("[data-tease]", b).forEach(x => x.onclick = () => setOpener({ tease: x.dataset.tease === "1" }));
  $$(".hk-hooks .hook", b).forEach(x => x.onclick = () => setOpener({ hook: x.textContent }));
  $("#hkOwnGo").onclick = () => { const v = $("#hkOwn").value.trim(); if (v) setOpener({ hook: v }); };
  $$(".hk-togs input", b).forEach(x => x.onchange = () => setOpener({ [x.dataset.k]: x.checked }));
  $("#hkPlay").onclick = () => { closeHook(); seek(0); HK.stopAt = 3.0; play(); };
  const pk = $("#hkPeek");
  if (pk) pk.onclick = () => { const im = $("#hkPeekImg"); im.classList.remove("hidden"); im.src = `/api/projects/${S.pid}/peek?t=1.0&v=${Date.now()}`; pk.textContent = "Cutting you out…"; im.onload = () => pk.textContent = "👁 See it again"; };
}
$("#hookBtn").onclick = openHook;
$("#hkClose").onclick = closeHook;

// ---------------------------------------------------------------- talking videos (AI tools panel)
(function () {
  const base = renderAI;
  renderAI = function (st) {
    base(st);
    const body = $("#aiBody"); if (!body || !S.p) return;
    const sec = document.createElement("section"); sec.className = "ai-sec";
    sec.innerHTML = `<h3>🗣 Talking video <span class="muted small">face to camera, or your voice over your hands</span></h3>
      <p class="small">Cuts out the pauses and "um"s, zooms in on you every other cut so it never sits still, puts your words on screen word by word, and keeps the music quiet under your voice.</p>
      <div class="ai-btns"><button class="btn primary" id="aiTalk" ${st.speech ? "" : "disabled"}>🗣 Edit my talking clips</button></div>
      <p class="muted small">Uses every clip where you talk, in order; your finished piece closes the reel. Undo brings the old edit back.</p>`;
    body.insertBefore(sec, body.children[1] || null);
    $("#aiTalk").onclick = () => aiJob(`/api/projects/${S.pid}/talk`, {}, "Listening to you…");
  };
})();
