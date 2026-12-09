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

// extra timeline lanes and panels, drawn after the main editor redraws
const moreRenderers = [];
const baseExtras = window.renderExtras;
window.renderExtras = function () { if (baseExtras) baseExtras(); for (const f of moreRenderers) f(); };
moreRenderers.push(function voiceLane() {
  const vo = S.p.voiceover; if (!vo || !vo.file) return;
  const d = document.createElement("div"); d.className = "aud vo-lane";
  d.style.left = (vo.start || 0) * pps() + "px"; d.style.width = Math.max(40, (vo.seconds || 6) * pps()) + "px";
  d.textContent = (vo.narrator ? "🗣 " : "🎙 ") + (vo.narrator ? (vo.script || "").replace(/\s+/g, " ").slice(0, 80) : "voiceover");
  d.title = vo.narrator ? "AI narrator · click to edit" : "Voiceover · click to re-record";
  d.onclick = () => vo.narrator ? openNarrator() : openVo();
  $("#audioTrack").append(d);
});

// ---------------------------------------------------------------- wire up
(function bindMore() {
  $("#narrateBtn").onclick = openNarrator;
  $("#narrClose").onclick = () => { $("#narrModal").classList.add("hidden"); if (M.sample) M.sample.pause(); };
  $("#narrSetupBtn").onclick = narrSetup; $("#narrGo").onclick = narrGo; $("#narrIdea").onclick = narrIdea;
  $("#narrScript").oninput = countWords;
  $("#narrSpeed").oninput = e => { $("#narrSpeedVal").textContent = (+e.target.value).toFixed(2).replace(/0$/, "") + "x"; };
})();
