/* Reel Studio for beginners: "Make a reel for me" (clips in → finished, one-of-a-kind reel out)
   and "Ideas & how to film" (what's trending + a shot-by-shot filming plan). */
"use strict";
const MG = { files: [], count: 1, mode: "one", optsBy: {}, multi: null, inbox: null, poll: null, pid: null, vibe: "surprise", coach: null, busy: false, last: null, opts: {} };
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function coachData(force) {
  if (!MG.coach || force) MG.coach = await api("/api/coach");
  return MG.coach;
}

// ---------------------------------------------------------------- make a reel for me
// clips in the order they were filmed: phones number them, and that beats the order they were tapped in (like film_order in project.py)
function filmOrder(list) {
  const num = f => +(/(?:IMG|DSC|DSCF|MVI|PXL|VID)_?(\d{4,})/i.exec(f.name) || [])[1];
  return list.length && list.every(f => num(f)) ? [...list].sort((a, b) => num(a) - num(b))
    : [...list].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
}
// the clips already in this reel → the quick questions → a finished reel
async function makeFromProject(pid) {
  if (MG.busy) { $("#magicModal").classList.remove("hidden"); return; }
  const p = await api(`/api/projects/${pid}`);
  if (!p.media.length) return toast("Add your clips first");
  if (p.shots.length && !confirm("Make this reel for you from its clips?\n\nIt replaces the edit that's here now. Your clips stay.")) return;
  await openMagic({ topic: /^(my|new) reel$/i.test(p.name) ? "" : p.name });
  MG.pid = pid;
  MG.files = filmOrder(p.media.filter(m => !/^(alive-|studio-)/.test(m.name)).map(m => ({ saved: true, name: m.name, size: 0 })));
  renderMgFiles(); quickQuestions();
  $("#qkWhat").value = $("#mgTopic").value;
}
// one phone link, saved once: clips land in the drop folder
async function sendBox() {
  const box = $("#sendBox"); if (!box.classList.contains("hidden")) return box.classList.add("hidden");
  box.classList.remove("hidden"); box.innerHTML = `<p class="muted">Getting your phone link…</p>`;
  try {
    const r = await api("/api/phone/home", { method: "POST" });
    box.innerHTML = `<div class="qr">${r.qr}</div><div><b>Scan this once with your phone's camera</b>
      <ol class="small"><li>Your phone needs to be on your <b>home Wi-Fi</b>.</li>
      <li>On the page that opens, tap <b>Share → Add to Home Screen</b>. Next time just tap that icon, no code.</li>
      <li>Pick your clips and keep the page open until they all say ✓.</li>
      <li>They show up right here, ready to make a reel.</li></ol>
      <p class="muted small">Works whenever Reel Studio is open. If the icon ever stops working, scan this code again.</p></div>`;
  } catch (e) { box.innerHTML = `<p>Couldn't make the link: ${esc(e.message)}</p>`; }
}
async function dropAddTo(pid) {
  try {
    const r = await api("/api/drop/claim", { method: "POST" });
    const j = await api(`/api/projects/${pid}/import-inbox`, { method: "POST", body: JSON.stringify({ token: r.token, names: r.files.map(f => f.name) }) });
    const el = $("#dropBanner"); MG.adding = true;
    try { await watchJob(j.id, (f, m) => { el.textContent = m || "Adding your clips…"; }); } finally { MG.adding = false; }
    toast(`${r.files.length} clip${r.files.length > 1 ? "s" : ""} added ✓`); await openProject(pid);
  } catch (e) { toast(e.message, 5000); homeExtras(); }
}
function mgPage(n) {
  $$("#magicModal .mg-page").forEach(p => p.classList.toggle("hidden", +p.dataset.p !== n));
  const step = n === 5 ? 3 : n === 6 ? 2 : n;        // trimming happens just before making; quick questions = "About it"
  $$("#magicModal .mg-steps span").forEach(s => { s.classList.toggle("on", +s.dataset.s === step); s.classList.toggle("done", +s.dataset.s < step); });
}
async function openMagic(pre = {}) {
  MG.quick = false; MG.format = null; MG.phoneAsked = false; qkReset();
  if (MG.busy) { $("#magicModal").classList.remove("hidden"); return; }
  MG.files = []; MG.pid = null; $("#mgLibBox").classList.add("hidden"); MG.last = null; MG.inbox = null; MG.removed = new Set(); clearInterval(MG.poll); $("#mgPhoneBox").classList.add("hidden"); $("#mgFiles").value = ""; renderMgFiles();
  $("#magicModal").classList.remove("hidden"); mgPage(1);
  const c = await coachData();
  $("#mgTopic").value = pre.topic || ""; $("#mgPrompt").value = pre.prompt || ""; $("#mgDesign").value = pre.design_by || ""; $("#mgStory").value = pre.story || ""; $("#mgAsk").value = pre.ask || "";
  mgNoteIdeas();
  mgEyes();
  MG.count = pre.week ? 4 : 1; MG.mode = pre.week ? "week" : "one"; MG.multi = null;
  $$("#mgHowMany .chip").forEach(x => x.classList.toggle("active", x.dataset.mode === MG.mode));
  const vb = $("#mgVibes"); vb.innerHTML = ""; MG.vibe = pre.vibe || "surprise";
  for (const [k, label] of Object.entries(c.vibes)) {
    const b = document.createElement("button"); b.className = "chip" + (k === MG.vibe ? " active" : ""); b.textContent = label; b.dataset.v = k;
    b.onclick = () => { MG.vibe = k; $$(".chip", vb).forEach(x => x.classList.toggle("active", x === b)); };
    vb.append(b);
  }
  const sel = $("#mgIdea"); sel.length = 1;
  for (const i of c.ideas) sel.add(new Option(`${i.emoji} ${i.name}`, i.id));
  sel.value = pre.idea || "";
  const vs = $("#mgVoice"); if (!vs.length) for (const [k, v] of Object.entries(c.voices)) vs.add(new Option(v[0], k));
}
function closeMagic() {
  $("#magicModal").classList.add("hidden"); clearInterval(MG.poll);
  if (!MG.busy && MG.last && S.pid === MG.pid && !$("#editor").classList.contains("hidden")) openProject(S.pid);     // show the reel just made here
  if (!MG.busy && !$("#home").classList.contains("hidden")) showHome();
}
function addMgFiles(list) {
  const ok = [...list].filter(f => /^(video|image)\//.test(f.type) || /\.(mov|mp4|m4v|webm|mkv|jpe?g|png|webp|heic)$/i.test(f.name));
  const have = new Set(MG.files.map(f => f.name));
  MG.files = filmOrder(MG.files.concat(ok.filter(f => !have.has(f.name))));
  if (ok.length < list.length) toast("Skipped files that aren't videos or photos");
  renderMgFiles();
}
function renderMgFiles() {
  const el = $("#mgList"); el.innerHTML = "";
  MG.files.forEach((f, i) => {
    const d = document.createElement("div"); d.className = "mg-file" + (i === MG.files.length - 1 && MG.files.length > 1 ? " last" : "");
    d.innerHTML = `<span>${f.saved ? "✓" : f.library ? "📚" : f.remote ? "📱" : /^image|\.(jpe?g|png|webp|heic)$/i.test(f.type || f.name) ? "🖼" : "🎞"}</span><b></b><span class="muted small">${f.saved && !f.size ? "saved ✓" : (f.size / 1048576).toFixed(1) + " MB"}${i === MG.files.length - 1 && MG.files.length > 1 ? " · finished piece (hook + reveal)" : ""}</span><button class="icon-btn small" title="Remove">✕</button>`;
    $("b", d).textContent = `${i + 1}. ${f.name}`;      // the number you can use in your prompt ("use clip 2")
    $("button", d).onclick = () => { if (f.remote) (MG.removed = MG.removed || new Set()).add(f.name); MG.files.splice(i, 1); renderMgFiles(); };
    el.append(d);
    // what's happening in this clip: your words become its caption (exactly as typed, never guessed)
    const last = i === MG.files.length - 1 && MG.files.length > 1;
    const note = document.createElement("input"); note.className = "mg-note"; note.maxLength = 60; note.value = f.note || ""; note.setAttribute("list", "mgNoteIdeas");
    note.placeholder = last ? "ending text (optional), e.g. all done!" : "what's happening? (optional) e.g. adding resin";
    note.oninput = () => { f.note = note.value; };
    el.append(note);
  });
  $("#mgNext").disabled = !MG.files.length;
  $$("#mgLibBox .lib-clip").forEach(t => t.classList.toggle("on", MG.files.some(f => f.library && f.name === t.title)));
}
// clips sent from the phone (QR code → upload page on the phone → this computer)
async function mgPhone() {
  const box = $("#mgPhoneBox"); box.classList.remove("hidden"); box.innerHTML = `<p class="muted">Making your QR code…</p>`;
  try {
    const r = await api("/api/phone/inbox", { method: "POST" });
    MG.inbox = r.token;
    box.innerHTML = `<div class="qr">${r.qr}</div><div><b>Scan this with your phone's camera</b>
      <ol class="small"><li>Your phone must be on the <b>same Wi-Fi</b> as this computer.</li>
      <li>Tap <b>Choose videos &amp; photos</b>, pick your clips (in the order you filmed them), and keep that page open.</li>
      <li>They show up below as they arrive.</li>
      <li>If Windows asks whether Python can use networks, tick <b>Private networks</b> and Allow.</li></ol>
      <p class="muted small mg-wait">Waiting for clips…</p></div>`;
    clearInterval(MG.poll);
    MG.poll = setInterval(async () => {
      if ($("#magicModal").classList.contains("hidden")) return clearInterval(MG.poll);
      try {
        const got = (await api(`/api/phone/inbox/${MG.inbox}`)).files;
        const have = new Set(MG.files.map(f => f.name));
        const add = got.filter(f => !have.has(f.name) && !(MG.removed || new Set()).has(f.name)).map(f => ({ name: f.name, size: f.size, remote: true }));
        if (add.length) { MG.files = filmOrder(MG.files.concat(add)); renderMgFiles(); MG.lastArrive = Date.now(); }
        // all sent (nothing new for 5 seconds): on to the quick questions, once
        if (!MG.phoneAsked && got.length && Date.now() - (MG.lastArrive || 0) > 5000 && !$('#magicModal .mg-page[data-p="1"]').classList.contains("hidden")) {
          MG.phoneAsked = true; quickQuestions();
        } else if (!$('#magicModal .mg-page[data-p="6"]').classList.contains("hidden")) qkCount();
        const w = $(".mg-wait", box); if (w) w.textContent = got.length ? `${got.length} clip${got.length > 1 ? "s" : ""} received ✓` : "Waiting for clips…";
      } catch (e) { clearInterval(MG.poll); box.innerHTML = `<p>${esc(e.message)}</p>`; }
    }, 1500);
  } catch (e) { box.innerHTML = `<p>Couldn't make the code: ${esc(e.message)}</p>`; }
}
function uploadWithProgress(pid, files, onp) {
  return new Promise((res, rej) => {
    const fd = new FormData(); for (const f of files) fd.append("files", f, f.name);
    const x = new XMLHttpRequest(); x.open("POST", `/api/projects/${pid}/upload`);
    x.upload.onprogress = e => e.lengthComputable && onp(e.loaded / e.total);
    x.onload = () => x.status < 300 ? res(JSON.parse(x.responseText)) : rej(new Error(x.responseText || x.statusText));
    x.onerror = () => rej(new Error("Upload failed"));
    x.send(fd);
  });
}
const stageBar = (a, b) => (f, m) => { setBar($("#mgBar"), a + (b - a) * f, m); };

// home screen: clips waiting in the drop folder, and the reels approved for posting
async function homeExtras() {
  const home = $("#dropBanner"); if (!home || MG.adding || home.contains(document.activeElement) && document.activeElement.tagName === "SELECT") return;
  try {
    const d = await api("/api/drop");
    home.classList.toggle("hidden", !d.files.length);
    if (d.files.length) {
      const n = d.files.length;
      home.innerHTML = `<b>${n} new clip${n > 1 ? "s" : ""} in your drop folder.</b> ` + (d.ready
        ? `<button class="btn primary small-btn" id="dropGo">Make a reel from ${n > 1 ? "them" : "it"}</button> <select id="dropTo" class="small-btn"><option value="">…or add to a reel I started</option></select>`
        : `<span class="muted small">Still copying…</span>`) + ` <span class="muted small">${esc(d.folder)}</span>`;
      const go = $("#dropGo"); if (go) go.onclick = dropClaim;
      const to = $("#dropTo");
      if (to) { for (const p of await api("/api/projects")) to.add(new Option(p.name, p.id)); to.onchange = () => to.value && dropAddTo(to.value); }
    }
  } catch (e) { /* the app is busy or closing: try again on the next tick */ }
  try {
    const o = await api("/api/outbox"), wrap = $("#outboxWrap");
    wrap.classList.toggle("hidden", !o.items.length);
    $("#outboxList").innerHTML = o.items.map(i => `<div class="outbox-row"><b>${esc(i.name || "reel")}</b> <span class="muted small">${i.seconds}s · approved ${esc((i.approved || "").replace("T", " "))}${i.scheduled ? " · scheduled " + esc(i.scheduled) : " · not scheduled yet"}</span> <button class="btn small-btn" data-unapprove="${esc(i.pid)}">Remove</button></div>`).join("");
    $$("#outboxList [data-unapprove]").forEach(b => b.onclick = async () => { await api("/api/outbox", { method: "POST", body: JSON.stringify({ pid: b.dataset.unapprove, approve: false }) }); homeExtras(); });
  } catch (e) { /* same */ }
}
async function dropClaim() {
  try {
    const r = await api("/api/drop/claim", { method: "POST" });
    await openMagic({});
    MG.inbox = r.token;
    MG.files = filmOrder(r.files.map(f => ({ name: f.name, size: f.size, remote: true })));
    renderMgFiles();
    homeExtras();
    if (typeof quickQuestions === "function") { MG.phoneAsked = true; quickQuestions(); }
  } catch (e) { toast(e.message); }
}
window.addEventListener("load", () => { homeExtras(); setInterval(() => { if (!document.hidden) homeExtras(); }, 6000); });
// step captions to tap instead of typing: your own past ones first, then common ones
async function mgNoteIdeas() {
  try {
    const d = await api("/api/caption-ideas"), dl = $("#mgNoteIdeas");
    if (!dl) return;
    dl.innerHTML = "";
    for (const t of [...new Set([...d.mine, ...d.crochet, ...d.clay])]) { const o = document.createElement("option"); o.value = t; dl.append(o); }
  } catch (e) { console.warn("caption ideas", e); }
}
async function mgBuildOne(pid, opts, a, b, label) {
  // one finished reel: the recipe + edit (server), stickers + cover title (drawn here), then the export
  const say = m => (label ? `${label}: ` : "") + m;
  const span = (x, y) => (f, m) => setBar($("#mgBar"), a + (b - a) * (x + (y - x) * f), say(m));
  const j = await api(`/api/projects/${pid}/magic`, { method: "POST", body: JSON.stringify(Object.assign({ seed: Math.floor(Math.random() * 1e9) }, opts)) });
  const r = await watchJob(j.id, span(0, 0.25));
  S.pid = pid;
  span(0.25, 0.3)(0, "Adding stickers…");
  let p = await api(`/api/projects/${pid}`);
  const ovs = [];
  for (const st of r.stickers) {
    try {
      const blob = st.kind === "emoji" ? await emojiPng(st.text) : await textPng(st.text, st.style, st.font, st.color);
      const up = await uploadSticker(blob);
      ovs.push({ id: Math.random().toString(16).slice(2, 10), magic: true, kind: st.kind === "emoji" ? "sticker" : "text", file: up.file, text: st.text, style: st.style, font: st.font, color: st.color, x: st.x, y: st.y, scale: st.scale, rot: st.rot || 0, start: st.start, end: st.end, anim: st.anim });
    } catch (e) { console.warn("sticker", e); }
  }
  p.overlays = (p.overlays || []).filter(o => !o.magic).concat(ovs);
  await api(`/api/projects/${pid}`, { method: "PUT", body: JSON.stringify(p) });
  span(0.3, 0.32)(0, "Making the cover…");
  try {
    const T = p.shots.reduce((x, s) => x + s.dur, 0), revealAt = T - p.shots[p.shots.length - 1].dur;
    const st = r.stickers.find(s => s.kind === "text") || { style: "bubble", font: "Mali-SemiBold", color: "#ff7eb6" };
    const title = await uploadSticker(await textPng(r.hook.length > 18 ? r.hook.replace(/^(.{6,18}?)\s/, "$1\n") : r.hook, st.style, st.font, st.color));
    await api(`/api/projects/${pid}/cover`, { method: "POST", body: JSON.stringify({ t: Math.min(T - 0.3, revealAt + 1.0), title_file: title.file, title: r.hook, style: st.style, font: st.font, color: st.color, x: 0.5, y: 0.2, scale: 0.8, grid: true, stickers: false }) });
  } catch (e) { console.warn("cover", e); }
  // make it, watch the finished video, fix what's off, make it again and watch again, then show you
  const rj = await api(`/api/projects/${pid}/final-check`, { method: "POST", body: JSON.stringify({ topic: opts.topic || "" }) });
  const out = await watchJob(rj.id, span(0.32, 1));
  return Object.assign(r, { pid, files: out.files, qa: out });
}
// Copy the clips into the reel's folder: only ones not copied yet, and take out ones you removed.
// Afterwards every clip in the list is "saved", so going back, saving a draft or remaking never uploads twice.
async function mgSync() {
  const topic = $("#mgTopic").value.trim();
  if (!MG.pid) {
    setBar($("#mgBar"), 0.01, "Starting…");
    MG.pid = (await api("/api/projects", { method: "POST", body: JSON.stringify({ name: topic || "My reel" }) })).id;
  }
  const own = m => !/^(alive-|studio-)/.test(m.name);
  const want = new Set(MG.files.map(f => f.name));
  let p = await api(`/api/projects/${MG.pid}`);
  if (p.media.some(m => own(m) && !want.has(m.name))) {
    p.media = p.media.filter(m => !own(m) || want.has(m.name));
    p.shots = p.shots.filter(s => p.media.some(m => m.name === s.media));
    p = await api(`/api/projects/${MG.pid}`, { method: "PUT", body: JSON.stringify(p) });
  }
  const have = new Set(p.media.map(m => m.name));
  const todo = MG.files.filter(f => !have.has(f.name));
  const lib = todo.filter(f => f.library), remote = todo.filter(f => f.remote).map(f => f.name);
  const local = todo.filter(f => !f.remote && !f.library && !f.saved);
  if (lib.length) {
    setBar($("#mgBar"), 0.03, "Getting your saved clips…");
    await api(`/api/projects/${MG.pid}/import-library`, { method: "POST", body: JSON.stringify({ items: lib.map(f => ({ pid: f.pid, name: f.name })) }) });
  }
  if (local.length) {
    const up = await uploadWithProgress(MG.pid, local, f => setBar($("#mgBar"), 0.02 + 0.16 * f, `Copying your clips… ${Math.round(f * 100)}%`));
    await watchJob(up.id, stageBar(0.18, remote.length ? 0.26 : 0.34));
  }
  if (remote.length) {
    clearInterval(MG.poll);
    const im = await api(`/api/projects/${MG.pid}/import-inbox`, { method: "POST", body: JSON.stringify({ token: MG.inbox, names: remote }) });
    await watchJob(im.id, stageBar(local.length ? 0.26 : 0.05, 0.34));
  }
  MG.files = MG.files.map(f => ({ saved: true, name: f.name, size: f.size || 0 }));
  renderMgFiles();
}
function mgDraftInfo() {
  return { topic: $("#mgTopic").value.trim(), prompt: $("#mgPrompt").value.trim(), design_by: $("#mgDesign").value.trim(), story: $("#mgStory").value.trim(), ask: $("#mgAsk").value.trim(), vibe: MG.vibe, idea: $("#mgIdea").value,
    trim: $("#mgTrimFirst").checked, mode: MG.mode, count: MG.count, template: MG.template || null,
    notes: Object.fromEntries(MG.files.filter(f => f.note).map(f => [f.name, f.note])) };
}
// 💾 Save for later: clips copied, choices remembered; it waits under Projects as a draft
async function mgSaveDraft() {
  if (MG.busy) return;
  if (!MG.files.length) return toast("Add a clip first");
  const shown = $$("#magicModal .mg-page").find(p => !p.classList.contains("hidden"));
  const back = +(shown ? shown.dataset.p : 1);
  const info = mgDraftInfo();
  MG.busy = true; mgPage(3); $("#mgStage").textContent = "Saving your clips so you can finish later…";
  try {
    await mgSync();
    const p = await api(`/api/projects/${MG.pid}`);
    p.draft = info;
    if (info.topic) p.name = info.topic.slice(0, 60);
    await api(`/api/projects/${MG.pid}`, { method: "PUT", body: JSON.stringify(p) });
    MG.busy = false;
    $("#magicModal").classList.add("hidden"); clearInterval(MG.poll);
    toast("Saved ✓ It's under Projects on the home screen: tap it to keep going.", 5000);
    hideAllScreens(); showHome();
  } catch (e) { toast("Couldn't save: " + e.message, 5000); mgPage(back); }
  finally { MG.busy = false; }
}
async function mgResume(pid) {
  const p = await api(`/api/projects/${pid}`), d = p.draft || {};
  await openMagic({ topic: d.topic, prompt: d.prompt, design_by: d.design_by, story: d.story, ask: d.ask, vibe: d.vibe, idea: d.idea, week: d.mode === "week" });
  MG.pid = pid;
  MG.files = filmOrder(p.media.filter(m => !/^(alive-|studio-)/.test(m.name)).map(m => ({ saved: true, name: m.name, size: 0 })));
  MG.files.forEach(f => { f.note = (d.notes || {})[f.name] || ""; });
  if (d.mode) { MG.mode = d.mode; MG.count = d.count || 1; $$("#mgHowMany .chip").forEach(x => x.classList.toggle("active", x.dataset.mode === MG.mode)); }
  $("#mgTrimFirst").checked = !!d.trim;
  if (d.template) MG.template = d.template;
  renderMgFiles();
  toast("Welcome back: add more clips or tap Next", 3500);
}
async function mgMake(again) {
  if (MG.busy) return;
  MG.busy = true; mgPage(3); $("#mgStage").textContent = "This takes a minute or two. You can leave this open.";
  const topic = again ? MG.opts.topic : $("#mgTopic").value.trim();
  const opts = again ? (MG.optsBy[MG.pid] || MG.opts) : { topic, prompt: $("#mgPrompt").value.trim(), clips: MG.files.map(f => f.name), notes: MG.files.map(f => (f.note || "").trim()), vibe: MG.vibe, idea: $("#mgIdea").value, design_by: $("#mgDesign").value.trim(), story: $("#mgStory").value.trim(), ask: $("#mgAsk").value.trim(), narrate: $("#mgNarrate").checked, voice: $("#mgVoice").value,
    template: MG.template || undefined, format: MG.format || undefined, alive: !$("#mgAliveRow").classList.contains("hidden") && $("#mgAlive").checked };
  if (!again) { MG.opts = opts; MG.optsBy = {}; MG.multi = null; }
  const count = again ? 1 : MG.count;
  try {
    if (!again) {
      await mgSync();
      if ($("#mgTrimFirst").checked) {
        if (await mgTrim(MG.pid) === "back") { mgPage(1); return; }      // went back to add or take out clips
        mgPage(3);
      }
    }
    if (count === 1) {
      MG.last = await mgBuildOne(MG.pid, opts, 0.34, 1);
      if (MG.multi) { const k = MG.multi.findIndex(x => x.pid === MG.pid); if (k >= 0) MG.multi[k] = Object.assign(MG.last, { plan: MG.multi[k].plan }); }
      await showMgResult();
    } else {
      $("#mgStage").textContent = `Making ${count} different reels from your clips: about ${count}-${count * 2} minutes. You can leave this open.`;
      const plan = MG.mode === "week" ? await api(`/api/magic/week?n=${count}&pid=${MG.pid}`) : Array.from({ length: count }, (_, i) => ({ name: `version ${i + 1}` }));
      const pids = [MG.pid];
      for (let i = 1; i < count; i++) pids.push((await api(`/api/projects/${MG.pid}/clone`, { method: "POST", body: JSON.stringify({}) })).id);
      const res = [];
      for (let i = 0; i < count; i++) {
        const o = Object.assign({}, opts, { label: plan[i].name }, plan[i].format ? { format: plan[i].format, idea: "" } : {});
        MG.optsBy[pids[i]] = o;
        const a = 0.34 + 0.66 * i / count, b = 0.34 + 0.66 * (i + 1) / count;
        const built = await mgBuildOne(pids[i], o, a, b, `Reel ${i + 1} of ${count}`);
        if (built.recipe && built.recipe.label) plan[i].name = built.recipe.label;
        res.push(Object.assign(built, { plan: plan[i] }));
      }
      MG.multi = res;
      await showMgMulti();
    }
  } catch (e) {
    $("#mgStage").textContent = "Something went wrong: " + e.message + (MG.pid ? " · Your clips are saved: open the reel from the home screen to fix it." : "");
    setBar($("#mgBar"), 1, "Stopped");
  } finally { MG.busy = false; }
}
// ---------------------------------------------------------------- my clips: reuse what you already sent
async function mgLibrary() {
  const box = $("#mgLibBox");
  if (!box.classList.contains("hidden")) { box.classList.add("hidden"); return; }
  box.classList.remove("hidden"); box.innerHTML = `<p class="muted small">Loading your clips…</p>`;
  let clips;
  try { clips = await api("/api/clips"); } catch (e) { box.innerHTML = `<p>${esc(e.message)}</p>`; return; }
  if (!clips.length) { box.innerHTML = `<p class="muted small">No saved clips yet. Every clip you send or drop in is kept here for next time.</p>`; return; }
  const day = t => new Date(t * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  box.innerHTML = `<div class="lib-head"><b>📚 My clips</b><span class="muted small">Tap to add or remove · newest first</span></div><div class="lib-grid"></div>`;
  const g = $(".lib-grid", box);
  for (const c of clips) {
    const t = document.createElement("button"); t.className = "lib-clip";
    const on = () => MG.files.some(f => f.library && f.name === c.name);
    t.innerHTML = `<img loading="lazy" src="/api/projects/${c.pid}/thumb/${encodeURIComponent(c.thumb)}" alt="">
      <span class="lib-meta">${c.kind === "video" ? `🎞 ${Math.round(c.duration)}s` : "🖼"} · ${day(c.added)}</span>
      <span class="lib-reel"></span><span class="lib-tick">✓</span>`;
    $(".lib-reel", t).textContent = c.reel;
    t.title = c.name;
    t.classList.toggle("on", on());
    t.onclick = () => {
      if (on()) MG.files = MG.files.filter(f => !(f.library && f.name === c.name));
      else if (MG.files.some(f => f.name === c.name)) return toast("That clip is already in the list");
      else MG.files = MG.files.concat([{ library: true, name: c.name, pid: c.pid, size: c.size }])
        .sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
      t.classList.toggle("on", on()); renderMgFiles();
    };
    g.append(t);
  }
}

// ---------------------------------------------------------------- trim clips before making the reel
const fmtT = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
function mgTrim(pid) {
  return new Promise(async done => {
    const p = await api(`/api/projects/${pid}`);
    mgPage(5);
    const list = $("#mgTrimList"); list.innerHTML = "";
    for (const m of p.media.filter(m => m.kind === "video" || m.kind === "photo")) {
      const d = document.createElement("div"); d.className = "trim-item";
      const src = `/api/projects/${pid}/proxy/${encodeURIComponent(m.proxy)}`;
      d.innerHTML = (m.kind === "video" ? `<video src="${src}" controls muted playsinline preload="metadata"></video>` : `<img src="${src}" alt="">`) +
        `<div class="trim-side"><b>${esc(m.name)}</b>
          ${m.kind === "video" ? `<div class="trim-bar"><i></i></div><div class="trim-range"></div>
          <label class="trim-slider"><span>Start</span><input type="range" class="ts-a" min="0" step="0.1"><b class="ts-at"></b></label>
          <label class="trim-slider"><span>End</span><input type="range" class="ts-b" min="0" step="0.1"><b class="ts-bt"></b></label>
          <div class="trim-btns"><button class="btn small-btn" data-a="start">⟦ Start here</button><button class="btn small-btn" data-a="end">End here ⟧</button><button class="btn small-btn" data-a="reset">Use all</button></div>` : ""}
          <label class="check small"><input type="checkbox" class="trim-skip"> Don't use this one</label></div>`;
      const v = $("video", d);
      let D = +m.duration || 0;
      // start and end are kept separately, so setting one never undoes the other
      let A = m.keep ? m.keep[0] : 0, B = m.keep ? m.keep[1] : D;
      const save = () => {
        if (A <= 0.05 && B >= D - 0.05) delete m.keep;      // the whole clip: let Reel Studio pick the best part
        else m.keep = [+A.toFixed(2), +B.toFixed(2)];
      };
      const show = () => {
        if (!v) return;
        $(".trim-bar i", d).style.cssText = `left:${A / D * 100}%;width:${(B - A) / D * 100}%`;
        $(".trim-range", d).innerHTML = m.keep ? `Using <b>${fmtT(A)}</b> to <b>${fmtT(B)}</b> <span class="muted">(${(B - A).toFixed(1)} s of ${fmtT(D)})</span>`
          : `<span class="muted">Using the best part of all ${fmtT(D)}</span>`;
        const sa = $(".ts-a", d), sb = $(".ts-b", d);
        sa.max = sb.max = D.toFixed(1); sa.value = A; sb.value = B;
        $(".ts-at", d).textContent = fmtT(A); $(".ts-bt", d).textContent = fmtT(B);
      };
      const setA = t => {
        if (t > B - 1) { toast(`Start needs to be at least a second before the end (${fmtT(B)}). Move the video earlier, or set the end first.`, 5000); return false; }
        A = Math.max(0, t); save(); show(); return true;
      };
      const setB = t => {
        if (t < A + 1) { toast(`End needs to be at least a second after the start (${fmtT(A)}). Play a bit further, then tap End here.`, 5000); return false; }
        B = Math.min(D, t); save(); show(); return true;
      };
      if (v) {
        v.addEventListener("loadedmetadata", () => {        // trust the video's own length if it differs
          if (v.duration && isFinite(v.duration) && Math.abs(v.duration - D) > 0.3) { if (B >= D - 0.05) B = v.duration; D = v.duration; save(); show(); }
        });
        $$("[data-a]", d).forEach(btn => btn.onclick = () => {
          const t = +(+v.currentTime).toFixed(2);
          if (btn.dataset.a === "reset") { A = 0; B = D; save(); show(); }
          else if (btn.dataset.a === "start") setA(t);
          else setB(t);
        });
        $(".ts-a", d).oninput = e => { const t = +e.target.value; if (t > B - 1) { e.target.value = A; return; } A = t; save(); show(); v.pause(); v.currentTime = t; };
        $(".ts-b", d).oninput = e => { const t = +e.target.value; if (t < A + 1) { e.target.value = B; return; } B = t; save(); show(); v.pause(); v.currentTime = t; };
      }
      const sk = $(".trim-skip", d); sk.checked = !!m.skip;
      sk.onchange = () => { m.skip = sk.checked; d.classList.toggle("skipped", sk.checked); };
      d.classList.toggle("skipped", !!m.skip);
      show(); list.append(d);
    }
    const finish = async save => {
      $$("#mgTrimList video").forEach(v => v.pause());
      if (save) {
        const used = p.media.filter(m => !m.skip);
        if (!used.length) return toast("Keep at least one clip");
        await api(`/api/projects/${pid}`, { method: "PUT", body: JSON.stringify(p) });
      }
      done();
    };
    $("#mgTrimGo").onclick = () => finish(true);
    $("#mgTrimBack").onclick = async () => {        // keep the trims done so far, then go back to the clip list
      $$("#mgTrimList video").forEach(v => v.pause());
      await api(`/api/projects/${pid}`, { method: "PUT", body: JSON.stringify(p) });
      done("back");
    };
    $("#mgTrimSkip").onclick = () => finish(false);
  });
}
async function showMgMulti() {
  mgPage(4); $("#mgVideo").pause();
  $(".mg-result").classList.add("hidden"); const el = $("#mgMulti"); el.classList.remove("hidden");
  const week = MG.mode === "week";
  el.innerHTML = `<h2>${week ? "📅 Your week of reels" : "✨ Pick your favorite"}</h2>
    <p class="muted small">${week ? "Same clips, different reels: post one on each day below so your feed never repeats itself. Open one to download it, send it to your phone and copy its captions." : "Three different takes on your clips. Play them, then keep the one you like best (the others are deleted), or keep them all."}</p>
    <div class="mg-grid"></div>${week ? "" : `<div class="modal-actions" style="justify-content:flex-start"><button class="btn" id="mgKeepAll">Keep all three</button></div>`}`;
  const g = $(".mg-grid", el);
  for (const r of MG.multi) {
    const p = await api(`/api/projects/${r.pid}`);
    const main = r.files.find(f => f.endsWith("-music.mp4")) || r.files[0];
    const ck = await api(`/api/projects/${r.pid}/check`).catch(() => null);
    const pick = k => (r.about.find(a => a.k === k) || {}).v || "";
    const c = document.createElement("div"); c.className = "mg-card";
    c.innerHTML = `<video src="/api/projects/${r.pid}/renders/${main}" ${p.cover && p.cover.file ? `poster="/api/projects/${r.pid}/covers/${encodeURIComponent(p.cover.file)}"` : ""} controls playsinline loop preload="none"></video>
      <div class="mg-card-top"><b>${week ? "📅 " + esc(r.plan.day) : esc(r.plan.name)}</b>${ck ? `<span class="badge">✅ ${ck.score}/${ck.of}</span>` : ""}</div>
      <div class="muted small">${esc(pick("Idea"))} · ${esc(pick("Pace"))} · ${esc(pick("Look"))}</div>
      <div class="muted small">♪ ${esc(pick("Song").split(" in ")[0])} · “${esc(r.hook)}”</div>
      <div class="mg-card-btns"><button class="btn small-btn" data-open>Open</button>${week ? "" : `<button class="btn primary small-btn" data-keep>⭐ Keep this one</button>`}</div>`;
    $("[data-open]", c).onclick = () => { MG.pid = r.pid; MG.last = r; showMgResult(); };
    const kb = $("[data-keep]", c);
    if (kb) kb.onclick = async () => {
      if (!confirm("Keep this one and delete the other two?")) return;
      try { await api("/api/taste", { method: "POST", body: JSON.stringify({ pid: r.pid, others: MG.multi.filter(o => o.pid !== r.pid).map(o => o.pid) }) }); } catch (e) { console.warn("taste", e); }
      for (const o of MG.multi) if (o.pid !== r.pid) await api(`/api/projects/${o.pid}`, { method: "DELETE" });
      const q = await api(`/api/projects/${r.pid}`); q.name = MG.opts.topic || q.name.split(" · ")[0];
      await api(`/api/projects/${r.pid}`, { method: "PUT", body: JSON.stringify(q) });
      MG.multi = null; MG.pid = r.pid; MG.last = r; showMgResult(); toast("Kept ⭐");
    };
    g.append(c);
  }
  const ka = $("#mgKeepAll"); if (ka) ka.onclick = () => { closeMagic(); toast("All three are on your home screen"); };
}
async function showMgResult() {
  const r = MG.last, pid = MG.pid;
  S.pid = pid; S.p = await api(`/api/projects/${pid}`);
  mgPage(4); $("#mgMulti").classList.add("hidden"); $(".mg-result").classList.remove("hidden");
  $("#mgBackAll").classList.toggle("hidden", !MG.multi);
  $("#mgChange").classList.toggle("hidden", !!MG.multi);
  const main = r.files.find(f => f.endsWith("-music.mp4")) || r.files[0];
  const url = f => `/api/projects/${pid}/renders/${f}`;
  const v = $("#mgVideo"); v.src = url(main); v.play().catch(() => {});
  $("#mgDownload").href = url(main) + "?download=1";
  const plain = r.files.find(f => f.endsWith("-sfx-only.mp4"));
  $("#mgTrend").classList.toggle("hidden", !plain); if (plain) $("#mgNoMusic").href = url(plain) + "?download=1";
  $("#mgTitle").textContent = (S.p.topic || S.p.name || "Your reel") + " ✨";
  $("#mgAbout").innerHTML = r.about.map(a => `<span class="about"><small>${esc(a.k)}</small>${esc(a.v)}</span>`).join("");
  const br = (r.recipe || {}).brief, bx = $("#mgBrief");
  bx.classList.toggle("hidden", !br);
  if (br) bx.innerHTML = `<b>✍️ From what you asked:</b> ${br.understood.length ? br.understood.map(esc).join(" · ")
    : "I couldn't pick out anything specific, so I chose for you. Try naming clips by number, a vibe, or a hook in quotes."}`;
  const pb = $("#mgPlan"), pl = r.plan;
  pb.classList.toggle("hidden", !pl && !r.plan_error);
  if (pl) pb.innerHTML = `<b>🧠 Claude's plan:</b> ${esc(pl.idea)}` + ((pl.missing || []).length ? `<br><b>Would make it even better:</b> ${pl.missing.map(esc).join(" · ")}` : "");
  else if (r.plan_error) pb.innerHTML = `Claude couldn't plan this one, so the built-in rules made it. (${esc(r.plan_error)})`;
  const cp = $("#mgCopy"); cp.innerHTML = "";
  if (S.p.copy) cp.append(...copyBoxes(S.p.copy));
  $("#mgPhone").onclick = () => sendToPhone(r.files);
  const ab = $("#mgApprove");
  if (ab) {
    const paint = on => { ab.dataset.on = on ? "1" : ""; ab.textContent = on ? "✓ Approved for posting (undo)" : "✓ Ready to post"; ab.classList.toggle("primary", !!on); };
    api("/api/outbox").then(d => paint(d.items.some(i => i.pid === pid))).catch(() => paint(false));
    ab.onclick = async () => {
      const on = !ab.dataset.on;
      try { await api("/api/outbox", { method: "POST", body: JSON.stringify({ pid, approve: on, files: r.files }) }); paint(on); toast(on ? "Approved. It's under Ready to post on the home screen." : "Approval removed"); homeExtras(); }
      catch (e) { toast(e.message); }
    };
  }
  // you dropped clips without naming it: say what I think it is, with a quick way to fix it
  const nb = $("#mgName");
  if (nb) {
    nb.classList.toggle("hidden", !r.guessed && !(MG.quick && !MG.opts.topic));
    nb.innerHTML = r.guessed
      ? `I think this is a <b>${esc(r.guessed)}</b>. Wrong? <input id="mgNameIn" placeholder="what is it?"> <button class="btn small-btn" id="mgNameGo">Remake with this name</button>`
      : `What did you make? <input id="mgNameIn" placeholder="e.g. pikachu plush"> <button class="btn small-btn" id="mgNameGo">Remake with this name</button> <span class="muted small">(your captions get better with a name)</span>`;
    const go = () => { const v = $("#mgNameIn").value.trim(); if (!v) return; MG.opts.topic = v; if (MG.optsBy[MG.pid]) MG.optsBy[MG.pid].topic = v; mgMake(true); };
    $("#mgNameGo").onclick = go; $("#mgNameIn").onkeydown = e => { if (e.key === "Enter") go(); };
  }
  mgCheck().catch(() => {});
}
async function mgRecordVoice() {
  const id = MG.pid; $("#magicModal").classList.add("hidden"); $("#mgVideo").pause(); hideAllScreens();
  await openProject(id); openVo();
}
function mgEdit() { const id = MG.pid; $("#magicModal").classList.add("hidden"); $("#mgVideo").pause(); hideAllScreens(); openProject(id); }

// ---------------------------------------------------------------- ideas & how to film
const IF = { idea: "", thing: "" };
async function showIdeas() {
  $("#home").classList.add("hidden"); $("#ideas").classList.remove("hidden");
  const c = await coachData(true);
  const s = c.season;
  $("#ifSeason").innerHTML = `<div class="season-head"><span class="badge">${esc(s.month)}</span><b>${esc(s.title)}</b></div>
    <p class="muted small">What people are looking for right now. Click one for a filming plan.</p>
    <div class="chips">${s.ideas.map(i => `<button class="chip" data-t="${esc(i)}">${esc(i)}</button>`).join("")}</div>
    <p class="small">💡 ${esc(s.tip)}</p>
    <p class="muted small">Coming up next: <b>${esc(s.next_title)}</b>: ${s.next_ideas.map(esc).join(", ")}</p>`;
  $$("#ifSeason .chip").forEach(b => b.onclick = () => { $("#ifThing").value = b.dataset.t; getPlan(""); });
  renderHot(c);
  const g = $("#ifIdeas"); g.innerHTML = "";
  for (const i of c.ideas) {
    const d = document.createElement("div"); d.className = "idea-card";
    d.innerHTML = `<div class="ic-top"><span class="big">${i.emoji}</span><span class="badge">${esc(i.level)}</span></div><b>${esc(i.name)}</b><p class="muted small">${esc(i.why)}</p><div class="muted small">🎞 ${esc(i.length)} · 🎬 ~${i.film_minutes} min filming · ${i.shots} shots</div>`;
    d.onclick = () => getPlan(i.id);
    g.append(d);
  }
  const sel = $("#ifIdea"); sel.length = 1; for (const i of c.ideas) sel.add(new Option(`${i.emoji} ${i.name}`, i.id));
}
function renderHot(c) {
  const el = $("#ifHot"), h = c.hot;
  const links = `<div class="hot-links">${c.links.map(([n, u]) => `<a class="chip" href="${esc(u)}" target="_blank" rel="noopener">${esc(n)} ↗</a>`).join("")}</div><p class="muted small">${esc(c.ig_tip)}</p>`;
  if (h.have && h.videos.length) {
    el.innerHTML = `<div class="section-title" style="margin-top:0">🔥 Hot right now <span class="muted small">most-watched crochet &amp; clay Shorts from the last 2 weeks</span> <button class="small-btn btn" id="hotRefresh">↻</button></div>
      <p class="muted small">Words that keep coming up (click one for a plan):</p>
      <div class="chips">${h.words.map(w => `<button class="chip" data-t="${esc(w)}">${esc(w)}</button>`).join("")}</div>
      <div class="hot-vids">${h.videos.map(v => `<a href="${esc(v.url)}" target="_blank" rel="noopener" class="hot-vid">${v.thumb ? `<img src="${esc(v.thumb)}" alt="">` : ""}<span>${esc(v.title)}</span><small class="muted">${v.per_day.toLocaleString()} views/day · ${esc(v.channel)}</small></a>`).join("")}</div>${links}`;
    $$("#ifHot .chip[data-t]").forEach(b => b.onclick = () => { $("#ifThing").value = "crochet " + b.dataset.t; getPlan(""); });
    $("#hotRefresh").onclick = () => loadHot(true);
  } else if (c.has_key) {
    el.innerHTML = `<div class="section-title" style="margin-top:0">🔥 Hot right now</div><p class="muted small">See what's getting the most views in crochet &amp; clay this week.</p><button class="btn" id="hotLoad">Load this week's trends</button>${links}`;
    $("#hotLoad").onclick = () => loadHot(true);
  } else {
    el.innerHTML = `<div class="section-title" style="margin-top:0">🔥 Hot right now</div>
      <p class="muted small">To see this week's most-watched crochet &amp; clay Shorts, paste a free YouTube API key (one-time):
      go to <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noopener">Google Cloud ↗</a>, click <b>Enable</b>, then <b>Credentials → Create credentials → API key</b>, and paste it here. It's free and stays on this computer.</p>
      <div class="ask-row"><input id="hotKey" placeholder="paste your YouTube API key"><button class="btn" id="hotSave">Save</button></div>${links}`;
    $("#hotSave").onclick = async () => { const k = $("#hotKey").value.trim(); if (!k) return; await api("/api/settings", { method: "POST", body: JSON.stringify({ youtube_key: k }) }); loadHot(true); };
  }
}
async function loadHot(refresh) {
  $("#ifHot").insertAdjacentHTML("afterbegin", `<p class="muted small">Loading trends…</p>`);
  try {
    const t = await api(`/api/trends?refresh=${refresh ? 1 : 0}`);
    if (t.youtube && t.youtube.error) toast("YouTube said: " + t.youtube.error, 6000);
  } catch (e) { toast(e.message, 5000); }
  renderHot(await coachData(true));
}
async function getPlan(idea) {
  IF.idea = idea || $("#ifIdea").value; IF.thing = $("#ifThing").value.trim();
  const pl = await api(`/api/coach/plan?idea=${encodeURIComponent(IF.idea)}&thing=${encodeURIComponent(IF.thing)}`);
  IF.idea = pl.id; $("#ifIdea").value = pl.id;
  const el = $("#ifPlan");
  el.innerHTML = `<div class="plan-head"><span class="big">${pl.emoji}</span><div><h2>${esc(pl.name)}${pl.thing ? ` <span class="muted">· ${esc(pl.thing)}</span>` : ""}</h2>
      <div><span class="badge">${esc(pl.length)} reel</span> <span class="badge">~${pl.film_minutes} min filming</span> <span class="badge">${esc(pl.level)}</span></div></div></div>
    <p>${esc(pl.why)}</p>
    <div class="plan-actions" style="margin:0 0 8px"><button class="btn primary" id="ifSteps">▶ Step by step, with real videos</button>
    <button class="btn ex-btn ex-whole" data-q="${esc(pl.example)}" data-t="${esc(pl.name)}: real reels">👀 See real reels like this</button></div>
    <div class="section-title">🎬 Shots to film <span class="muted small">(tick them off as you go)</span></div>
    <ol class="shot-list">${pl.shots.map((s, i) => `<li><label><input type="checkbox"><span class="num">${i + 1}</span><span><b>${esc(s.what)}</b><small>📐 ${esc(s.angle)}${s.seconds ? ` · ⏱ record about ${s.seconds}s` : ""}</small><small>💡 ${esc(s.tip)}</small></span></label><button class="btn small-btn ex-btn" data-q="${esc(s.example)}" data-t="Step ${i + 1}: ${esc(s.what)}">👀 Example</button></li>`).join("")}</ol>
    <div class="section-title">🧶 Tips for this piece</div><ul class="tips">${pl.piece_tips.map(t => `<li>${esc(t)}</li>`).join("")}</ul>
    <div class="section-title">💬 Hooks for the first second <span class="muted small">(click to copy)</span></div>
    <div class="chips">${pl.hooks.map(h => `<button class="chip hook-chip">${esc(h)}</button>`).join("")}</div>
    <details class="setup"><summary>📱 Setup: light, phone, sound</summary><ul class="tips">${pl.setup.map(s => `<li><b>${esc(s.title)}:</b> ${esc(s.text)}</li>`).join("")}</ul></details>
    <div class="plan-actions"><button class="btn" id="ifPhone">📱 Shot list to my phone</button><button class="btn" id="ifPrint">🖨 Print</button><button class="btn primary" id="ifMake">✨ I filmed it: make my reel</button></div>`;
  $$(".hook-chip", el).forEach(b => b.onclick = () => { navigator.clipboard.writeText(b.textContent); toast("Hook copied"); });
  $$(".ex-btn", el).forEach(b => b.onclick = e => { e.preventDefault(); showExamples(b.dataset.q, b.dataset.t); });
  $("#ifPhone").onclick = planToPhone;
  $("#ifSteps").onclick = () => openSteps(pl);
  $("#ifPrint").onclick = () => window.open(`/api/coach/print?idea=${encodeURIComponent(IF.idea)}&thing=${encodeURIComponent(IF.thing)}`);
  $("#ifMake").onclick = () => openMagic({ topic: IF.thing, idea: IF.idea, vibe: pl.vibe });
  el.scrollTop = 0;
}
async function planToPhone() {
  $("#phoneModal").classList.remove("hidden");
  const body = $("#phoneBody"); body.innerHTML = `<p class="muted">Making your QR code…</p>`;
  try {
    const r = await api("/api/coach/phone", { method: "POST", body: JSON.stringify({ idea: IF.idea, thing: IF.thing }) });
    body.innerHTML = `<p>Point your phone's camera at this code (same Wi-Fi as this computer), then tap the shot list to open it. Tick the shots off while you film.</p>
      <div class="qr">${r.qr}</div><div class="phone-url"></div>
      <p class="muted small">The link works for ${r.expires_hours} hours or until you press Stop sharing. If Windows asks whether Python can use networks, tick <b>Private networks</b> and Allow.</p>`;
    $(".phone-url", body).textContent = r.url;
  } catch (e) { body.innerHTML = `<p>Couldn't share: ${esc(e.message)}</p>`; }
}
function hideIdeas() { $("#ideas").classList.add("hidden"); showHome(); }
function hideAllScreens() { ["#ideas", "#templates"].forEach(s => { const e = $(s); if (e) e.classList.add("hidden"); }); }

// ---------------------------------------------------------------- drop anywhere + quick questions
// Drop clips anywhere on the home screen (or send them from your phone): three short questions, then the reel.
// Your answers tell it what it's looking at; only if you leave "What is this?" empty does it look and guess.
const QK_KIND = {
  reveal: { format: "end-first" }, process: { format: "speedrun" }, order: { format: "order-with-me" },
  fun: { format: "fun-edit" }, title: { format: "calm-title" }, calm: { vibe: "asmr" }, cute: { vibe: "cute" }, cozy: { vibe: "cozy" },
};
function homeShowing() { return !$("#home").classList.contains("hidden") && $("#magicModal").classList.contains("hidden"); }
function qkCount() {
  const n = MG.files.length;
  $("#qkClips").textContent = `${n} clip${n === 1 ? "" : "s"} ready ✓ The last one is the finished piece.`;
}
function quickQuestions() { qkCount(); mgPage(6); setTimeout(() => $("#qkWhat").focus(), 50); }
async function quickReel(files) {
  await openMagic();
  addMgFiles(files);
  if (!MG.files.length) return;
  quickQuestions();
}
function qkReset() {
  $("#qkWhat").value = ""; $("#qkMore").value = "";
  $$("#qkKind .chip").forEach(c => c.classList.toggle("active", !c.dataset.k));
}
async function qkGo() {
  const kind = QK_KIND[($("#qkKind .chip.active") || {}).dataset?.k] || {};
  MG.quick = true; MG.count = 1; MG.mode = "one"; MG.template = null;
  MG.vibe = kind.vibe || "surprise";
  $("#mgTopic").value = $("#qkWhat").value.trim();
  $("#mgPrompt").value = $("#qkMore").value.trim();
  $("#mgTrimFirst").checked = false;
  MG.format = kind.format || null;
  await mgMake(false);
}
(function quickWiring() {
  $$("#qkKind .chip").forEach(c => c.onclick = () => { $$("#qkKind .chip").forEach(x => x.classList.toggle("active", x === c)); });
  $("#qkGo").onclick = qkGo;
  $("#qkWhat").onkeydown = e => { if (e.key === "Enter") $("#qkMore").focus(); };
  $("#qkMore").onkeydown = e => { if (e.key === "Enter") qkGo(); };
  $("#qkBack").onclick = () => mgPage(1);
  $("#qkMoreOpts").onclick = () => {      // the full page, with what you typed carried over
    $("#mgTopic").value = $("#qkWhat").value.trim(); $("#mgPrompt").value = $("#qkMore").value.trim();
    const kind = QK_KIND[($("#qkKind .chip.active") || {}).dataset?.k] || {};
    if (kind.vibe) $$("#mgVibes .chip").forEach(c => c.dataset.v === kind.vibe && c.click());
    mgPage(2);
  };
})();
(function dropAnywhere() {
  const veil = document.createElement("div"); veil.id = "dropVeil"; veil.className = "drop-veil hidden";
  veil.innerHTML = `<div><b>Drop your clips</b><span>Three quick questions, then I make the reel and check it.</span></div>`;
  document.body.append(veil);
  let depth = 0;
  const hasFiles = e => [...(e.dataTransfer?.types || [])].includes("Files");
  document.addEventListener("dragenter", e => { if (homeShowing() && hasFiles(e)) { depth++; veil.classList.remove("hidden"); } });
  document.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; veil.classList.add("hidden"); } });
  document.addEventListener("drop", e => {
    depth = 0; veil.classList.add("hidden");
    if (!homeShowing() || !e.dataTransfer.files.length) return;
    e.preventDefault(); quickReel(e.dataTransfer.files);
  });
})();

// ---------------------------------------------------------------- wiring
(function initMagic() {
  $("#magicBtn").onclick = () => openMagic();
  $("#sendBtn").onclick = sendBox;
  $("#makeMineBtn").onclick = () => makeFromProject(S.pid);
  $("#ideasBtn").onclick = showIdeas; $("#ideasBack").onclick = hideIdeas;
  $("#ideasWeek").onclick = () => openMagic({ topic: $("#ifThing").value.trim(), week: true });
  $("#ideasMagic").onclick = () => openMagic({ topic: $("#ifThing").value.trim(), idea: IF.idea });
  $("#ifGo").onclick = () => getPlan(""); $("#ifThing").onkeydown = e => { if (e.key === "Enter") getPlan(""); };
  $$("#magicModal [data-close]").forEach(b => b.onclick = closeMagic);
  $("#mgFiles").onchange = e => addMgFiles(e.target.files);
  const dz = $("#mgDrop");
  dz.ondragover = e => { e.preventDefault(); dz.classList.add("over"); };
  dz.ondragleave = () => dz.classList.remove("over");
  dz.ondrop = e => { e.preventDefault(); dz.classList.remove("over"); addMgFiles(e.dataTransfer.files); };
  $("#mgPhoneBtn").onclick = mgPhone;
  $("#mgLibBtn").onclick = mgLibrary;
  $("#mgBackAll").onclick = () => { $("#mgVideo").pause(); showMgMulti(); };
  $$("#mgHowMany .chip").forEach(b => b.onclick = () => {
    MG.count = +b.dataset.n; MG.mode = b.dataset.mode;
    $$("#mgHowMany .chip").forEach(x => x.classList.toggle("active", x === b));
  });
  $("#mgNext").onclick = () => { mgPage(2); $("#mgTopic").focus(); };
  $("#mgBack").onclick = () => mgPage(1);
  $$(".mg-save").forEach(b => b.onclick = mgSaveDraft);
  $("#mgChange").onclick = () => { $("#mgVideo").pause(); mgPage(1); toast("Add or take out clips, then tap Next to make it again", 4000); };
  $("#mgGo").onclick = () => mgMake(false);
  $("#mgAgain").onclick = () => { $("#mgVideo").pause(); mgMake(true); };
  $("#mgEdit").onclick = mgEdit;
  $("#mgMyVoice").onclick = mgRecordVoice;
  coachData().then(c => { $("#seasonLine").textContent = `${c.season.month}: ${c.season.title.toLowerCase()} season. What's trending, and a shot-by-shot plan for filming it.`; }).catch(() => {});
})();

// ---------------------------------------------------------------- loop ending (preview)
// The export eases the last half second into the first frame so the replay looks seamless; show it here too.
const loopFrame = { key: null, img: null };
const drawBeforeLoop = window.drawOverlays;
window.drawOverlays = c => {
  drawBeforeLoop(c);
  if (!S.p || !S.p.loop || !S.p.shots.length) return;
  const T = total(), L = 0.5;
  if (T <= 3 || S.t <= T - L) return;
  const key = S.pid + ":" + S.p.shots[0].id + ":" + S.p.shots[0].in + ":" + JSON.stringify(S.p.shots[0].zoom);
  if (loopFrame.key !== key) {
    loopFrame.key = key; loopFrame.img = new Image(); loopFrame.img.onload = () => drawFrame();
    loopFrame.img.src = `/api/projects/${S.pid}/frame?t=0&w=540&stickers=1`;
  }
  if (!loopFrame.img.complete || !loopFrame.img.naturalWidth) return;
  const w = (S.t - (T - L)) / L;
  c.save(); c.globalAlpha = 0.5 - 0.5 * Math.cos(Math.PI * w); c.drawImage(loopFrame.img, 0, 0, W, H); c.restore();
};

// ---------------------------------------------------------------- engagement check
const CK = { data: null };
function checkList(d, onFix) {
  const box = document.createElement("div");
  box.innerHTML = `<div class="ck-score"><b>${d.score}/${d.of}</b><span>${d.score === d.of ? "Everything the edit controls looks great ✨" : d.score >= d.of - 2 ? "Nearly there: a fix or two will help" : "A few quick fixes will help this one"}</span></div>`;
  for (const c of d.checks) {
    const r = document.createElement("div"); r.className = "ck-row" + (c.ok ? " ok" : "");
    r.innerHTML = `<span class="ck-ic">${c.ok ? "✓" : "!"}</span><div><b></b><p class="muted small"></p></div>${c.fix ? `<button class="btn small-btn"></button>` : ""}`;
    $("b", r).textContent = c.title; $("p", r).textContent = c.detail;
    if (c.fix) { const b = $("button", r); b.textContent = c.fix; b.onclick = () => onFix([c]); }
    box.append(r);
  }
  return box;
}
async function addQuestionSticker() {
  // drawn here like any text sticker, near the end, clear of the buttons
  const qs = ["keep it or gift it?", "rate it 1-10 👇", "what should i name it?", "what should i make next?"];
  const text = S.p.question || qs[Math.floor(Math.random() * qs.length)];
  const T = total(), start = +Math.max(0, T - Math.min(4, T * 0.35)).toFixed(2);
  const blob = await textPng(text, "pill", "Mali-SemiBold", "#ff7eb6");
  const up = await uploadSticker(blob);
  const o = { id: Math.random().toString(16).slice(2, 10), kind: "text", file: up.file, text, style: "pill", font: "Mali-SemiBold", color: "#ff7eb6", x: 0.5, y: 0.2, scale: Math.min(0.68, 0.2 + 0.03 * text.length), rot: 0, start, end: +T.toFixed(2), anim: "pop" };
  S.p.overlays = (S.p.overlays || []).concat([o]);
  await api(`/api/projects/${S.pid}`, { method: "PUT", body: JSON.stringify(S.p) });
}
async function runFixes(items) {
  const server = items.filter(c => c.how === "server").map(c => c.id);
  let r = null;
  if (server.length) {
    r = await api(`/api/projects/${S.pid}/check/fix`, { method: "POST", body: JSON.stringify({ ids: server }) });
    S.p = r.project;
  }
  if (items.some(c => c.id === "question")) await addQuestionSticker();
  if (r && r.notes.length) toast(r.notes.join(" "), 4000);
}
async function openCheck() {
  $("#checkModal").classList.remove("hidden");
  const body = $("#checkBody"); body.innerHTML = `<p class="muted">Checking…</p>`;
  await api(`/api/projects/${S.pid}`, { method: "PUT", body: JSON.stringify(S.p) });     // check what's on screen now
  CK.data = await api(`/api/projects/${S.pid}/check`);
  const fix = async items => {
    const before = JSON.stringify(S.p);
    try { await runFixes(items); } catch (e) { toast("Couldn't fix: " + e.message, 5000); }
    const p = await api(`/api/projects/${S.pid}`); S.songs = await api(`/api/projects/${S.pid}/songs`);
    S.p = JSON.parse(before); commit(p, { saved: true }); openCheck();   // undoable like any edit
  };
  body.innerHTML = ""; body.append(checkList(CK.data, fix));
  $("#checkFixAll").classList.toggle("hidden", CK.data.score === CK.data.of);
  $("#checkFixAll").onclick = () => fix(CK.data.checks.filter(c => !c.ok && c.fix));
}
function qaReport(q) {
  // what the final check watched for, what it fixed before showing you, and anything it couldn't fix
  const det = document.createElement("details"); det.className = "mg-ck";
  const left = q.left || [], fixed = q.fixed || [];
  det.innerHTML = `<summary>🔍 Watched the finished video ${q.passes > 1 ? `${q.passes} times` : "before showing you"}: `
    + `<b>${left.length ? `${left.length} thing${left.length > 1 ? "s" : ""} to look at` : "nothing wrong left"}</b>`
    + `${fixed.length ? ` · fixed ${fixed.length}` : ""}${(q.ideas || []).length ? ` · ${q.ideas.length} sound idea${q.ideas.length > 1 ? "s" : ""}` : ""}</summary>`
    + ((q.ideas || []).length ? `<p class="small"><b>Ideas from what happens in your clips:</b></p><ul class="small">${q.ideas.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "")
    + (fixed.length ? `<p class="small"><b>Fixed before you saw it:</b></p><ul class="small">${fixed.map(x => `<li>${esc(x.label)}: ${esc(x.detail)}</li>`).join("")}</ul>` : "")
    + (left.length ? `<p class="small"><b>Couldn't fix on its own:</b></p><ul class="small">${left.map(x => `<li>${esc(x.label)}${x.detail ? `: ${esc(x.detail)}` : ""}</li>`).join("")}</ul>` : "")
    + `<p class="small muted">Checked: ${(q.checked || []).map(esc).join(" · ")}. It can't judge taste or hear whether the song fits; that part is still yours.</p>`;
  return det;
}
async function mgCheck() {
  const el = $("#mgCheck"); el.innerHTML = "";
  if (MG.last && MG.last.qa) el.append(qaReport(MG.last.qa));
  const d = await api(`/api/projects/${MG.pid}/check`);
  const det = document.createElement("details"); det.className = "mg-ck";
  det.innerHTML = `<summary>✅ Engagement check: <b>${d.score}/${d.of}</b> ${d.score === d.of ? "· looks great" : "· tap to see the fixes"}</summary>`;
  det.append(checkList(d, async items => {
    S.pid = MG.pid; S.p = await api(`/api/projects/${MG.pid}`);
    await runFixes(items);
    mgRerender();
  }));
  const bad = d.checks.filter(c => !c.ok && c.fix);
  if (bad.length) {
    const b = document.createElement("button"); b.className = "btn primary small-btn"; b.textContent = "Fix everything & remake the video";
    b.onclick = async () => { S.pid = MG.pid; S.p = await api(`/api/projects/${MG.pid}`); await runFixes(bad); mgRerender(); };
    det.append(b);
  }
  el.append(det);
}
async function mgRerender() {
  MG.busy = true; mgPage(3); $("#mgVideo").pause();
  try {
    const rj = await api(`/api/projects/${MG.pid}/final-check`, { method: "POST", body: "{}" });
    const out = await watchJob(rj.id, stageBar(0.05, 1));
    MG.last.files = out.files; MG.last.qa = out;
    await showMgResult();
  } catch (e) { $("#mgStage").textContent = "Something went wrong: " + e.message; }
  finally { MG.busy = false; }
}
$("#checkBtn").onclick = openCheck;
$("#checkClose").onclick = () => $("#checkModal").classList.add("hidden");

// ---------------------------------------------------------------- real examples (most-viewed Shorts)
async function showExamples(q, title) {
  const m = $("#exModal"); m.classList.remove("hidden");
  $("#exTitle").textContent = title || q;
  const body = $("#exBody"); body.innerHTML = `<p class="muted">Finding the most-viewed reels…</p>`;
  const d = await api(`/api/coach/examples?q=${encodeURIComponent(q)}`).catch(e => ({ q, items: [], links: [], error: e.message }));
  const links = `<div class="hot-links">${d.links.map(([n, u]) => `<a class="chip" href="${esc(u)}" target="_blank" rel="noopener">${esc(n)} ↗</a>`).join("")}</div>`;
  const search = `<p class="muted small">Searching for: <b>${esc(d.q)}</b></p>`;
  if (d.items.length) {
    body.innerHTML = `${search}<p class="muted small">The most-viewed Shorts for this, most views first. Click one to watch it here (sound only plays when you press play). Look at: what's on screen in the first second, how close the camera is, how long each shot lasts.</p>
      <div id="exPlayer"></div><div class="hot-vids ex-vids">${d.items.map(v => `<button class="hot-vid" data-id="${esc(v.id)}">${v.thumb ? `<img src="${esc(v.thumb)}" alt="">` : ""}<span>${esc(v.title)}</span><small class="muted">${fmtViews(v.views)} views · ${v.duration}s · ${esc(v.channel)}</small></button>`).join("")}</div>
      <p class="muted small">Same search on other apps:</p>${links}`;
    $$(".ex-vids .hot-vid", body).forEach(b => b.onclick = () => {
      $("#exPlayer").innerHTML = `<iframe src="https://www.youtube.com/embed/${encodeURIComponent(b.dataset.id)}?rel=0&playsinline=1" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>
        <a class="small muted" href="https://www.youtube.com/shorts/${encodeURIComponent(b.dataset.id)}" target="_blank" rel="noopener">Open on YouTube ↗</a>`;
      $("#exPlayer").scrollIntoView({ block: "nearest" });
    });
  } else {
    body.innerHTML = `${search}${d.error ? `<p class="small">YouTube didn't answer (${esc(d.error)}), but these searches still work:</p>` : ""}
      <p class="small">Open a search sorted by the most-viewed videos (opens in your browser):</p>${links}
      ${d.need_key ? `<details class="setup"><summary>Want to watch them right here, ranked by views?</summary><p class="muted small">Paste a free YouTube API key (one-time): go to <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noopener">Google Cloud ↗</a>, click <b>Enable</b>, then <b>Credentials → Create credentials → API key</b>. It's free and stays on this computer.</p>
      <div class="ask-row"><input id="exKey" placeholder="paste your YouTube API key"><button class="btn" id="exSave">Save</button></div></details>` : ""}`;
    const sv = $("#exSave");
    if (sv) sv.onclick = async () => { const k = $("#exKey").value.trim(); if (!k) return; await api("/api/settings", { method: "POST", body: JSON.stringify({ youtube_key: k }) }); showExamples(q, title); };
  }
}
function fmtViews(n) { return n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + "M" : n >= 1e3 ? Math.round(n / 1e3) + "K" : String(n); }
function closeExamples() { $("#exPlayer") && ($("#exPlayer").innerHTML = ""); $("#exModal").classList.add("hidden"); }   // stops the video
$("#exClose").onclick = closeExamples;
$("#exModal").onclick = e => { if (e.target.id === "exModal") closeExamples(); };

// ---------------------------------------------------------------- step by step, with a real video for each step
const SB = { pl: null, i: 0, used: new Set(), cache: {}, pick: {} };
function openSteps(pl) {
  Object.assign(SB, { pl, i: 0, used: new Set(), cache: {}, pick: {} });
  $("#stepModal").classList.remove("hidden");
  showStep();
}
function closeSteps() { try { SB.player && SB.player.destroy(); } catch (e) {} $("#sbVideo").innerHTML = ""; $("#stepModal").classList.add("hidden"); }   // stops the video
async function stepVideos(i) {
  const q = SB.pl.shots[i].example;
  if (!SB.cache[q]) SB.cache[q] = api(`/api/coach/examples?q=${encodeURIComponent(q)}&n=8`).catch(e => ({ q, items: [], links: [], error: e.message }));
  return SB.cache[q];
}
let ytReady = null;
function loadYT() {   // YouTube's own player API: it tells us when a video won't play here, so we skip to the next one
  if (!ytReady) ytReady = new Promise(res => {
    if (window.YT && YT.Player) return res();
    window.onYouTubeIframeAPIReady = res;
    const sc = document.createElement("script"); sc.src = "https://www.youtube.com/iframe_api"; document.head.append(sc);
  });
  return ytReady;
}
async function playStepVideo(v, onFail) {
  // starts muted and loops, like a GIF of the step; tap the speaker in the player for sound
  await loadYT();
  const box = $("#sbVideo"); box.innerHTML = `<div id="sbPlayer"></div>`;
  let ok = false;
  SB.player = new YT.Player("sbPlayer", {
    videoId: v.id, host: "https://www.youtube-nocookie.com",
    playerVars: { autoplay: 1, mute: 1, loop: 1, playlist: v.id, playsinline: 1, rel: 0, modestbranding: 1 },
    events: {
      onReady: e => { e.target.mute(); e.target.playVideo(); },
      onStateChange: e => { if (e.data === 1) ok = true; },
      onError: () => { if (!ok) onFail(); },
    },
  });
}
async function showStep(another) {
  const pl = SB.pl, i = SB.i, s = pl.shots[i], n = pl.shots.length;
  $("#sbDots").innerHTML = pl.shots.map((_, k) => `<span class="${k < i ? "done" : k === i ? "on" : ""}"></span>`).join("");
  $("#sbCount").textContent = `Step ${i + 1} of ${n}`;
  $("#sbWhat").textContent = s.what;
  $("#sbHow").innerHTML = `<span class="badge">📐 ${esc(s.angle)}</span>${s.seconds ? `<span class="badge">⏱ record about ${s.seconds}s</span>` : ""}`;
  $("#sbTip").textContent = "💡 " + s.tip;
  $("#sbBack").disabled = i === 0;
  const last = i === n - 1;
  $("#sbNext").textContent = last ? "🎉 Done! Make my reel" : "✓ Got it, next step";
  const box = $("#sbVideo"), info = $("#sbInfo");
  if (!another) { box.innerHTML = `<div class="sb-wait">Finding a real example…</div>`; info.innerHTML = ""; }
  const d = await stepVideos(i);
  if (SB.i !== i) return;                       // they already moved on
  if (d.items.length) {
    SB.bad = SB.bad || new Set();
    const cur = SB.pick[i];
    if (another && cur) SB.used.add(cur.id);
    const good = d.items.filter(x => !SB.bad.has(x.id));
    if (!good.length) { box.innerHTML = `<div class="sb-wait">None of the top videos for this step can play inside the app (their owners blocked it). Use the buttons below to watch them on YouTube.</div>`; }
    let v = (!another && cur && !SB.bad.has(cur.id) && cur) || good.find(x => !SB.used.has(x.id) && (!cur || x.id !== cur.id)) || good[0] || d.items[0];
    SB.pick[i] = v; SB.used.add(v.id);
    if (good.length) playStepVideo(v, () => { SB.bad.add(v.id); if (SB.i === i) { SB.pick[i] = null; showStep(true); } });
    info.innerHTML = `<b>${esc(v.title)}</b><span class="muted small">${fmtViews(v.views)} views · ${v.duration}s · ${esc(v.channel)} · plays muted, tap 🔊 in the video for sound</span>
      <div class="sb-vbtns">${d.items.length > 1 ? `<button class="btn small-btn" id="sbAnother">🔁 Show me another one</button>` : ""}<a class="btn small-btn" href="${esc(v.url)}" target="_blank" rel="noopener">Open on YouTube ↗</a></div>`;
    const an = $("#sbAnother"); if (an) an.onclick = () => showStep(true);
  } else {
    box.innerHTML = `<div class="sb-wait">${d.need_key ? "Add your free YouTube key (🔥 Hot right now, on the Ideas screen) to see a real video for each step right here." : "Couldn't load a video for this step."}</div>`;
    info.innerHTML = `<span class="muted small">Or see examples on:</span><div class="hot-links">${d.links.map(([nm, u]) => `<a class="chip" href="${esc(u)}" target="_blank" rel="noopener">${esc(nm)} ↗</a>`).join("")}</div>`;
  }
  if (!last) stepVideos(i + 1);                 // get the next step ready
}
$("#sbBack").onclick = () => { if (SB.i > 0) { SB.i--; showStep(); } };
$("#sbNext").onclick = () => {
  const cb = $$("#ifPlan .shot-list input[type=checkbox]")[SB.i]; if (cb) cb.checked = true;
  if (SB.i < SB.pl.shots.length - 1) { SB.i++; showStep(); }
  else { closeSteps(); openMagic({ topic: IF.thing, idea: IF.idea, vibe: SB.pl.vibe }); }
};
$("#sbClose").onclick = closeSteps;
document.addEventListener("keydown", e => {
  if ($("#stepModal").classList.contains("hidden")) return;
  if (e.key === "ArrowRight") $("#sbNext").click(); else if (e.key === "ArrowLeft") $("#sbBack").click(); else if (e.key === "Escape") closeSteps();
});

// ---------------------------------------------------------------- my finished reels
async function loadLibrary() {
  let list = [];
  try { list = await api("/api/library"); } catch (e) { return; }
  $("#libWrap").classList.toggle("hidden", !list.length);
  const g = $("#libGrid"); g.innerHTML = "";
  for (const r of list) {
    const img = r.cover ? `/api/projects/${r.pid}/covers/${encodeURIComponent(r.cover)}` : r.thumb ? `/api/projects/${r.pid}/thumb/${encodeURIComponent(r.thumb)}` : "";
    const c = document.createElement("button"); c.className = "lib-item";
    c.innerHTML = `<div class="lib-poster" ${img ? `style="background-image:url('${img}')"` : ""}><span class="lib-play">▶</span><span class="lib-len">${Math.round(r.length)}s</span></div>
      <b></b><small class="muted">${new Date(r.made * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</small>`;
    $("b", c).textContent = r.name;
    c.onclick = () => openLib(r);
    g.append(c);
  }
}
function openLib(r) {
  const url = f => `/api/projects/${r.pid}/renders/${f}`;
  $("#libModal").classList.remove("hidden");
  const v = $("#libVideo"); v.src = url(r.main);       // plays only when you press play
  $("#libTitle").textContent = r.name;
  $("#libMeta").textContent = `${Math.round(r.length)} seconds · made ${new Date(r.made * 1000).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} · ${(r.size / 1e6).toFixed(1)} MB`;
  $("#libDl").href = url(r.main) + "?download=1";
  $("#libPlain").classList.toggle("hidden", !r.plain); if (r.plain) $("#libPlain").href = url(r.plain) + "?download=1";
  $("#libPhone").onclick = () => { S.pid = r.pid; sendToPhone([r.main].concat(r.plain ? [r.plain] : [])); };
  $("#libEdit").onclick = () => { closeLib(); openProject(r.pid); };
  $("#libDel").onclick = async () => {
    if (!confirm(`Delete “${r.name}”? The video, its clips and its edit are removed from this computer. This can't be undone.`)) return;
    await api(`/api/projects/${r.pid}`, { method: "DELETE" });
    closeLib(); showHome(); toast("Deleted");
  };
  const cp = $("#libCopy"); cp.innerHTML = "";
  if (r.copy) { const t = document.createElement("div"); t.className = "section-title"; t.textContent = "Captions to paste when you post"; cp.append(t, ...copyBoxes(r.copy)); }
}
function closeLib() { const v = $("#libVideo"); v.pause(); v.removeAttribute("src"); v.load(); $("#libModal").classList.add("hidden"); }
$("#libClose").onclick = closeLib;
$("#libModal").onclick = e => { if (e.target.id === "libModal") closeLib(); };
(function () {        // the shelf refreshes whenever the home screen does
  const base = showHome;
  showHome = async function () { await base.apply(this, arguments); loadLibrary(); };
})();
loadLibrary();

// 👀 Accurate captions: a small vision AI (through Ollama) looks at each step so captions say what's really happening.
async function mgEyes() {
  const el = $("#mgEyes"); if (!el) return;
  let v; try { v = await api("/api/vision"); } catch { el.textContent = ""; return; }
  if (v.claude) { el.innerHTML = "🧠 Claude will look through your clips, plan the reel and check it. Small still pictures from your clips are sent to Claude; it counts toward your Claude plan."; return; }
  if (v.ready) { el.innerHTML = `👀 Reel Studio will watch your clips to pick the best moments and the finished-piece shot (${esc(v.model)}). Step captions come from the "what's happening?" boxes on the clips page.`; return; }
  if (!v.running) { el.innerHTML = `👀 Want Reel Studio to watch your clips and pick the best moments (skipping setup and dead time)? Install the free <a href="https://ollama.com/download" target="_blank" rel="noopener">Ollama app ↗</a>, open it, then come back. Step captions come from the "what's happening?" boxes on the clips page.`; return; }
  el.innerHTML = `👀 Let Reel Studio watch your clips to pick the best moments and the finished-piece shot. <button class="btn small-btn" id="mgEyesGo">Set up (one-time ~3 GB)</button>`;
  $("#mgEyesGo").onclick = async () => {
    el.innerHTML = `<div class="progress"><div></div><span>Starting the download…</span></div>`;
    try { const j = await api("/api/vision/setup", { method: "POST" }); await watchJob(j.id, (f, m) => setBar($(".progress", el), f, m)); toast("Clip reading is ready 👀"); }
    catch (e) { toast("Couldn't download it: " + (e.message || e)); }
    mgEyes();
  };
}
