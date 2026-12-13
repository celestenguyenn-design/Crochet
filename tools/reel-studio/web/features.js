/* Reel Studio extras: AI songs, favorite looks, auto captions, voiceover, trends, copy-a-reel. */
"use strict";
const MOOD_LABELS = { cozy: "Cozy lo-fi", cute: "Cute & bouncy", calm: "Calm ASMR", upbeat: "Upbeat pop", dreamy: "Dreamy chill" };
const X = { mood: "cute", looks: [], trends: null, ref: null, rec: null };

window.renderExtras = function () { renderAiMusic(); renderLooks(); };

// ---------------------------------------------------------------- AI music
function renderAiMusic() {
  const st = S.meta.music_ai || {};
  $("#aiMusicState").textContent = st.ready ? "ready" : st.program ? `models ${st.models}/${st.models_total}` : "not set up";
  $("#aiMusicSetup").classList.toggle("hidden", !!st.ready);
  $("#aiMusicMake").classList.toggle("hidden", !st.ready);
  const row = $("#moodRow");
  if (!row.children.length) for (const m of st.moods || Object.keys(MOOD_LABELS)) {
    const b = document.createElement("button"); b.className = "chip"; b.dataset.mood = m; b.textContent = MOOD_LABELS[m] || m;
    b.onclick = () => { X.mood = m; $$("#moodRow .chip").forEach(c => c.classList.toggle("active", c === b)); };
    row.append(b);
  }
  $$("#moodRow .chip").forEach(c => c.classList.toggle("active", c.dataset.mood === X.mood));
}
async function aiMusicSetup() {
  const bar = $("#aiMusicProgress"); bar.classList.remove("hidden");
  try {
    const j = await api("/api/music-ai/setup", { method: "POST" });
    await watchJob(j.id, (f, m) => setBar(bar, f, m));
    S.meta.music_ai = await api("/api/music-ai"); bar.classList.add("hidden"); renderAiMusic(); toast("AI music is ready ✦");
  } catch (e) { setBar(bar, 1, e.message); }
}
async function aiMusicMake() {
  const bar = $("#aiMusicProgress"); bar.classList.remove("hidden"); $("#aiMusicGo").disabled = true;
  try {
    const j = await api(`/api/projects/${S.pid}/music-ai`, { method: "POST", body: JSON.stringify({ mood: X.mood, extra: $("#aiMusicExtra").value }) });
    const r = await watchJob(j.id, (f, m) => setBar(bar, f, m));
    await reloadProject(); bar.classList.add("hidden"); toast(`New song: ${r.file} ♪ synced to your reel`);
  } catch (e) { setBar(bar, 1, e.message); }
  $("#aiMusicGo").disabled = false;
}

// ---------------------------------------------------------------- favorite looks
async function loadLooks() { X.looks = await api("/api/looks"); renderLooks(); }
function renderLooks() {
  const l = $("#lookList"); if (!l) return; l.innerHTML = "";
  if (!X.looks.length) { l.innerHTML = `<div class="muted small">Save a style you love (flavor, fonts, colors, sounds) and reuse it on any reel.</div>`; return; }
  for (const k of X.looks) {
    const d = document.createElement("div"); d.className = "look";
    d.innerHTML = `<span>★</span><span class="nm"></span><span class="muted small">${k.flavor}</span><button class="x" title="Delete">✕</button>`;
    $(".nm", d).textContent = k.name;
    d.onclick = async () => { const p = await api(`/api/projects/${S.pid}/looks/${k.id}/apply`, { method: "POST" }); commit(p, { saved: true }); toast(`Applied “${k.name}” (undo to go back)`); };
    $(".x", d).onclick = async e => { e.stopPropagation(); if (confirm(`Delete the look “${k.name}”?`)) { X.looks = await api(`/api/looks/${k.id}`, { method: "DELETE" }); renderLooks(); } };
    l.append(d);
  }
}
async function saveLook() {
  const name = prompt("Name this look", `${S.p.flavor} ${new Date().toLocaleDateString()}`); if (!name) return;
  const withMusic = S.p.music.file && confirm("Save the song with this look too?");
  X.looks = await api(`/api/projects/${S.pid}/looks`, { method: "POST", body: JSON.stringify({ name, with_music: withMusic }) });
  renderLooks(); toast("Look saved ★");
}

// ---------------------------------------------------------------- auto captions + voiceover
async function autoCaptions() {
  if (!S.meta.speech) return toast("Auto captions finish installing the next time you start Reel Studio with the start file.", 5000);
  toast("Listening… (the first time downloads the speech model)", 8000);
  try {
    const j = await api(`/api/projects/${S.pid}/captions/auto`, { method: "POST" });
    const r = await watchJob(j.id, (f, m) => toast(m, 4000));
    await reloadProject();
    toast(r.count ? `${r.count} captions added ✦ (green on the timeline)` : "I didn't hear any talking. Record a voiceover with 🎙, or the clips may be sped up too much.", 5000);
  } catch (e) { toast(e.message, 5000); }
}
function openVo() {
  $("#voModal").classList.remove("hidden");
  $("#voCurrent").textContent = S.p.voiceover ? "You have a voiceover. Recording again replaces it." : "";
  $("#voRemove").classList.toggle("hidden", !S.p.voiceover);
}
async function startRec() {
  if (X.counting) return;
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { return toast("I couldn't use the microphone: allow it in the browser's address bar and try again.", 5000); }
  const chunks = [], rec = new MediaRecorder(stream);
  rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    stream.getTracks().forEach(t => t.stop()); stop();
    const fd = new FormData(); fd.append("file", new Blob(chunks, { type: rec.mimeType }), "voice.webm");
    toast("Saving your voiceover…");
    const p = await api(`/api/projects/${S.pid}/voiceover`, { method: "POST", body: fd });
    commit(p, { saved: true }); $("#voModal").classList.add("hidden");
    if ($("#voCaps").checked) autoCaptions(); else toast("Voiceover added 🎙");
    setTimeout(() => toast("Play it back to check it, then tap Export: the new files (and posting pack) will have your voice.", 7000), 2600);
  };
  $("#voRec").classList.add("hidden");
  X.counting = true;                       // 3-2-1, so the first words aren't cut off
  for (const n of [3, 2, 1]) { $("#voTime").textContent = `${n}…`; await new Promise(r => setTimeout(r, 800)); }
  X.counting = false;
  X.rec = rec; rec.start();
  $("#voStop").classList.remove("hidden");
  const muteMusic = S.p.music.volume; seek(0);
  if (S.p.voiceover) S.p.voiceover = null; // don't play the old take while recording
  play();
  const t0 = performance.now();
  X.timer = setInterval(() => { $("#voTime").textContent = `● ${((performance.now() - t0) / 1000).toFixed(1)}s`; if (!S.playing && X.rec?.state === "recording") stopRec(); }, 100);
}
function stopRec() {
  clearInterval(X.timer); $("#voTime").textContent = "";
  $("#voRec").classList.remove("hidden"); $("#voStop").classList.add("hidden");
  if (X.rec && X.rec.state === "recording") X.rec.stop();
}

// ---------------------------------------------------------------- trends
async function loadTrends(refresh) {
  try { X.trends = await api(`/api/trends${refresh ? "?refresh=1" : ""}`); } catch (e) { toast(e.message); return; }
  renderTrends();
}
function renderTrends() {
  const T = X.trends; if (!T) return;
  const fl = $("#formatList"); fl.innerHTML = "";
  for (const [k, f] of Object.entries(T.formats)) {
    const d = document.createElement("div"); d.className = "format"; d.innerHTML = `<b></b><span class="muted small"></span>`;
    $("b", d).textContent = f.name; $("span", d).textContent = f.why;
    d.onclick = async () => { const r = await api(`/api/projects/${S.pid}/format/${k}`, { method: "POST" }); commit(r.project, { saved: true }); toast(`Applied “${f.name}” ✦ (undo to go back)`); };
    fl.append(d);
  }
  const key = $("#trendKey");
  key.innerHTML = T.has_key ? `<div class="field"><span>Topics</span><input id="trendKw"></div>` :
    `<div class="ref-card small">To see trending Shorts here, paste a free YouTube API key once:
      <ol><li>Go to <b>console.cloud.google.com</b> → create a project.</li>
      <li>APIs &amp; Services → Library → <b>YouTube Data API v3</b> → Enable.</li>
      <li>Credentials → Create credentials → <b>API key</b>. Copy it.</li></ol>
      <div class="row"><input id="ytKey" placeholder="paste key"><button class="btn" id="ytKeySave">Save</button></div></div>`;
  if (T.has_key) { $("#trendKw").value = T.keywords.join(", "); $("#trendKw").onchange = async e => { await api("/api/settings", { method: "POST", body: JSON.stringify({ keywords: e.target.value.split(",") }) }); loadTrends(true); }; }
  else $("#ytKeySave").onclick = async () => { await api("/api/settings", { method: "POST", body: JSON.stringify({ youtube_key: $("#ytKey").value }) }); toast("Key saved"); loadTrends(true); };
  const g = $("#trendGrid"); g.innerHTML = "";
  const yt = T.youtube || {};
  if (yt.error) g.innerHTML = `<div class="muted small" style="grid-column:1/-1">Couldn't load trends: ${yt.error}</div>`;
  for (const v of yt.items || []) {
    const d = document.createElement("div"); d.className = "trend";
    d.innerHTML = `<div class="im" style="background-image:url('${v.thumb}')"><span>${fmtNum(v.views)} views · ${v.days}d</span></div><div class="t"></div>`;
    $(".t", d).textContent = v.title; d.onclick = () => openTrend(v); g.append(d);
  }
  const ln = $("#trendLinks"); ln.innerHTML = "";
  for (const [name, url] of T.links) { const a = document.createElement("a"); a.href = url; a.target = "_blank"; a.rel = "noopener"; a.textContent = name + " ↗"; ln.append(a); }
  const tip = document.createElement("div"); tip.className = "muted small"; tip.textContent = T.ig_tip; ln.append(tip);
}
const fmtNum = n => n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? Math.round(n / 1e3) + "K" : String(n);
function openTrend(v) {
  $("#trendPlayer").innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${v.id}?autoplay=1&loop=1&playlist=${v.id}" allow="autoplay; encrypted-media" allowfullscreen></iframe>`;
  $("#trendTitle").textContent = v.title;
  $("#trendMeta").textContent = `${v.channel} · ${fmtNum(v.views)} views in ${v.days} days (${fmtNum(v.per_day)}/day) · ${v.duration}s · found with “${v.keyword}”`;
  $("#trendOpen").href = v.url; $("#trendModal").classList.remove("hidden");
}
async function copyReel(file) {
  if (!file) return;
  const bar = $("#refProgress"); bar.classList.remove("hidden"); $("#refResult").innerHTML = "";
  const fd = new FormData(); fd.append("file", file);
  try {
    const j = await uploadWithProgress(`/api/projects/${S.pid}/reference`, fd, f => setBar(bar, f * 0.3, `Uploading… ${Math.round(f * 100)}%`));
    X.ref = await watchJob(j.id, (f, m) => setBar(bar, 0.3 + f * 0.7, m));
    bar.classList.add("hidden"); renderRef();
  } catch (e) { setBar(bar, 1, e.message); }
}
function renderRef() {
  const r = X.ref, el = $("#refResult"); if (!r) return;
  const tot = r.shots.reduce((a, b) => a + b, 0) || 1;
  el.innerHTML = `<div class="ref-card"><b></b><div class="muted small">${r.summary}</div>
    <div class="ref-bars">${r.shots.slice(0, 40).map(s => `<div style="flex:${s / tot}" title="${s}s"></div>`).join("")}</div>
    ${r.speech.length ? `<div class="muted small">What they said: “${r.speech.map(s => s.text).join(" ").slice(0, 220)}…”</div>` : ""}
    <button class="btn primary wide" id="refApply">Give my reel this rhythm</button></div>`;
  $("b", el).textContent = r.name;
  $("#refApply").onclick = async () => { const q = await api(`/api/projects/${S.pid}/reference/apply`, { method: "POST", body: JSON.stringify(r) }); commit(q.project, { saved: true }); toast("Matched its rhythm ✦ (undo to go back)"); };
}

// ---------------------------------------------------------------- wire up
(function bindExtras() {
  $("#aiMusicSetupBtn").onclick = aiMusicSetup; $("#aiMusicGo").onclick = aiMusicMake;
  $("#saveLook").onclick = saveLook;
  $("#autoCaps").onclick = autoCaptions; $("#recordVo").onclick = openVo;
  $("#voRec").onclick = startRec; $("#voStop").onclick = stopRec;
  $("#voClose").onclick = () => { stopRec(); $("#voModal").classList.add("hidden"); };
  $("#voRemove").onclick = async () => { const p = await api(`/api/projects/${S.pid}/voiceover`, { method: "DELETE" }); commit(p, { saved: true }); $("#voModal").classList.add("hidden"); toast("Voiceover removed"); };
  $("#trendRefresh").onclick = () => loadTrends(true);
  $("#trendClose").onclick = () => { $("#trendModal").classList.add("hidden"); $("#trendPlayer").innerHTML = ""; };
  $("#refInput").onchange = e => copyReel(e.target.files[0]);
  const rd = $("#refDrop");
  rd.addEventListener("dragover", e => { e.preventDefault(); e.stopPropagation(); rd.classList.add("over"); });
  rd.addEventListener("dragleave", () => rd.classList.remove("over"));
  rd.addEventListener("drop", e => { e.preventDefault(); e.stopPropagation(); rd.classList.remove("over"); copyReel(e.dataTransfer.files[0]); });
  document.querySelector('.tabs[data-group=left]').addEventListener("click", e => { if (e.target.dataset.tab === "trends" && !X.trends) loadTrends(false); });
  loadLooks();
})();

// ---------------------------------------------------------------- self-update
// The app checks GitHub every 10 minutes; "Update now" downloads only the changed files, then the
// launcher restarts it and this page reloads by itself. Your reels are never touched.
async function checkUpdate(refresh) {
  let u; try { u = await api("/api/update" + (refresh ? "?refresh=1" : "")); } catch (e) { return; }
  const bar = $("#updateBar"), list = bar.querySelector(".update-list");
  if (u.just_updated && u.just_updated.length) {
    showUpdateBar("✦ Reel Studio just updated", u.just_updated, false);
    return;
  }
  if (u.disabled || !u.available || sessionStorage.updateHidden === u.latest?.commit) return;
  showUpdateBar(`✦ A new version of Reel Studio is ready (${u.files} file${u.files === 1 ? "" : "s"})`, u.news, true, u);
}
function showUpdateBar(text, news, offer, u) {
  const bar = $("#updateBar"), list = bar.querySelector(".update-list");
  bar.querySelector(".update-text").textContent = text;
  list.innerHTML = ""; for (const n of news || []) { const li = document.createElement("li"); li.textContent = n; list.append(li); }
  list.classList.toggle("hidden", offer || !(news || []).length);
  $("#updateNews").classList.toggle("hidden", !offer || !(news || []).length);
  $("#updateGo").classList.toggle("hidden", !offer);
  $("#updateNews").onclick = () => list.classList.toggle("hidden");
  $("#updateHide").onclick = () => { bar.classList.add("hidden"); if (u) sessionStorage.updateHidden = u.latest?.commit; };
  $("#updateGo").onclick = () => runUpdate(u);
  bar.classList.remove("hidden");
}
async function runUpdate(u) {
  const t = $("#updateBar .update-text"); $("#updateGo").disabled = true;
  try {
    const j = await api("/api/update", { method: "POST" });
    const r = await watchJob(j.id, (f, m) => { t.textContent = m; });
    if (!r || !r.restarting) {
      t.textContent = u && !u.can_restart ? "Updated ✦ Close Reel Studio and start it again to finish." : "Updated ✦ Reloading…";
      if (u && u.can_restart) setTimeout(() => location.reload(), 1500);
      return;
    }
    t.textContent = "Restarting with the new version…";
    await new Promise(r => setTimeout(r, 3000));
    for (let i = 0; i < 120; i++) {
      try { await fetch("/api/meta", { cache: "no-store" }).then(r => { if (!r.ok) throw 0; }); location.reload(); return; }
      catch (e) { await new Promise(r => setTimeout(r, 1500)); }
    }
    t.textContent = "Close this tab and double-click Start Reel Studio to finish the update.";
  } catch (e) { t.textContent = "Update didn't work: " + e.message; $("#updateGo").disabled = false; }
}
checkUpdate(); setInterval(() => checkUpdate(), 600 * 1000);
