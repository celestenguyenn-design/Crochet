// "What should I film today?": one idea, the first 3 seconds spelled out, the shots, then straight into Make a reel.
const TD = { skip: [], pl: null };
async function openToday(another) {
  $("#todayModal").classList.remove("hidden");
  if (!another) TD.skip = [];
  const b = $("#tdBody"); b.innerHTML = `<p class="muted">Picking today's idea…</p>`;
  const thing = $("#tdThing").value.trim(), face = $("#tdFace").checked;
  try {
    TD.pl = await api(`/api/coach/today?thing=${encodeURIComponent(thing)}&skip=${TD.skip.join(",")}&face=${face}`);
  } catch (e) { b.innerHTML = `<p>Couldn't pick an idea: ${esc(e.message)}</p>`; return; }
  const pl = TD.pl, f3 = pl.first3;
  b.innerHTML = `
    <div class="plan-head"><span class="big">${pl.emoji}</span><div><h2>${esc(pl.name)}</h2>
      <div><span class="badge">${esc(pl.length)} reel</span> <span class="badge">~${pl.film_minutes} min filming</span> <span class="badge">${esc(pl.level)}</span></div></div></div>
    ${pl.why_today.length ? `<ul class="td-why">${pl.why_today.map(w => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}
    <div class="td-first3"><div class="td-tag">🎣 Your first 3 seconds</div>
      <b>${esc(f3.film)}</b><p class="muted small">${esc(f3.why)}</p>
      <div class="muted small">Hook to put on screen${pl.id === "voice-hands" || pl.id === "face-story" ? " (and say out loud)" : ""}, tap to copy:</div>
      <div class="chips">${f3.hooks.map(h => `<button class="chip hook-chip">${esc(h)}</button>`).join("")}</div></div>
    <div class="section-title">🎬 Then film these</div>
    <ol class="shot-list">${pl.shots.map((s, i) => `<li><label><input type="checkbox"><span class="num">${i + 1}</span><span><b>${esc(s.what)}</b><small>📐 ${esc(s.angle)}${s.seconds ? ` · ⏱ about ${s.seconds}s` : ""}</small><small>💡 ${esc(s.tip)}</small></span></label><button class="btn small-btn ex-btn" data-q="${esc(s.example)}" data-t="Step ${i + 1}: ${esc(s.what)}">👀 Example</button></li>`).join("")}</ol>
    <details class="setup"><summary>🏠 Tiny room? Filming tips</summary><ul class="tips">${pl.tiny_room.map(t => `<li>${esc(t)}</li>`).join("")}</ul></details>
    <div class="plan-actions">
      <button class="btn" id="tdSteps">▶ Step by step, with real videos</button>
      <button class="btn" id="tdPhone">📱 To my phone</button>
      <button class="btn" id="tdAgain">🎲 Another idea</button>
      <button class="btn primary" id="tdMake">✨ I filmed it: make my reel</button></div>`;
  $$(".hook-chip", b).forEach(x => x.onclick = () => { navigator.clipboard.writeText(x.textContent); toast("Hook copied"); });
  $$(".ex-btn", b).forEach(x => x.onclick = e => { e.preventDefault(); showExamples(x.dataset.q, x.dataset.t); });
  $("#tdSteps").onclick = () => openSteps(pl);
  $("#tdPhone").onclick = () => { IF.idea = pl.id; IF.thing = thing; planToPhone(); };
  $("#tdAgain").onclick = () => { TD.skip.push(pl.id); openToday(true); };
  $("#tdMake").onclick = () => { $("#todayModal").classList.add("hidden"); openMagic({ topic: thing, idea: pl.id, vibe: pl.vibe }); };
}
$("#todayBtn").onclick = () => openToday();
$("#tdClose").onclick = () => $("#todayModal").classList.add("hidden");
$("#tdThing").onchange = () => openToday();
$("#tdFace").onchange = () => openToday();
