// Posting pack: for each app, which file to upload, the text to paste and what to tap. Nothing is posted for you.
const PK = { files: [], tab: "instagram" };
const PLATFORMS = {
  instagram: {
    name: "Instagram", emoji: "📸", file: "either",
    fields: [["instagram", "Caption", 2200], ["hashtags", "Hashtags (paste under the caption)", 0]],
    steps: ["Upload as a Reel (＋ → Reel).",
      "Want a trending sound? Upload the \"sound effects only\" file, tap ♫ Audio, pick a song with a ↗ arrow and turn its volume down a little. Otherwise upload \"with music\".",
      "Edit cover → pick the cover Reel Studio made, and check \"Profile grid\" crop looks good.",
      "Paste the caption and hashtags. Keep \"Also share to Feed\" on.",
      "Reply to every comment in the first hour: it tells Instagram people like it."]
  },
  tiktok: {
    name: "TikTok", emoji: "🎵", file: "sfx",
    fields: [["tiktok", "Caption", 2200], ["hashtags_tiktok", "Hashtags", 0]],
    steps: ["Upload the \"sound effects only\" file (＋ → Upload).",
      "Tap Add sound → pick something from Trending, then Volume: sound effects 100%, the song about 30%.",
      "Paste the caption and hashtags (3-5 is plenty).",
      "Pick the cover: the frame with the finished piece.",
      "Got a comment question? Reply with a video: it's an easy next post."]
  },
  youtube: {
    name: "YouTube Shorts", emoji: "▶", file: "music",
    fields: [["youtube_title", "Title", 100], ["youtube_description", "Description", 5000]],
    steps: ["Upload the \"with music\" file (the song is yours, so no copyright claims).",
      "Create → Upload a video → it becomes a Short by itself (it's vertical and under 3 minutes).",
      "Paste the title (people search these words) and the description.",
      "Set it to Public and \"No, it's not made for kids\" (unless it is)."]
  },
  pinterest: {
    name: "Pinterest", emoji: "📌", file: "music",
    fields: [["pinterest_title", "Pin title", 100], ["pinterest_description", "Description", 500], ["pinterest_board", "Board name", 0]],
    steps: ["Upload the \"with music\" file as a video Pin (＋ → Pin).",
      "Pinterest is a search engine: paste the keyword title and description as they are.",
      "Add your shop or pattern link as the destination link: Pins keep sending people there for months.",
      "Save it to a board named like the one below (make it once, reuse it).",
      "Pick the cover frame with the finished piece."]
  },
};
function packFile(kind) {
  const music = PK.files.find(f => f.includes("music")), sfx = PK.files.find(f => f.includes("sfx-only"));
  const url = f => `/api/projects/${S.pid}/renders/${f}?download=1`;
  const link = (f, label) => f ? `<a class="btn small-btn ${f === music ? "primary" : ""}" href="${url(f)}">⬇ ${label}</a>` : "";
  if (kind === "music") return link(music || sfx, music ? "With music" : "Sound effects only");
  if (kind === "sfx") return link(sfx || music, sfx ? "Sound effects only" : "With music");
  return link(music, "With music") + " " + link(sfx, "Sound effects only");
}
function renderPack(el) {
  const c = S.p.copy || {}, pl = PLATFORMS[PK.tab];
  el.innerHTML = `<div class="pk-tabs">${Object.entries(PLATFORMS).map(([k, v]) => `<button class="chip${k === PK.tab ? " active" : ""}" data-k="${k}">${v.emoji} ${v.name}</button>`).join("")}</div>
    <div class="pk-file"><span class="muted small">Upload:</span> ${PK.files.length ? packFile(pl.file) : `<span class="muted small">the file above</span>`}</div>
    ${S.p.voiceover && S.p.voiceover.file ? `<p class="pk-voice">🎙 Your voice is in both files. If you add a song in the app, keep it quiet (about 15-20%) so people can hear you, or skip the song.</p>` : ""}
    <ol class="pk-steps">${pl.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol><div class="pk-fields"></div>
    <p class="muted small">Copy, then paste in the app when you post. Reel Studio never posts anything for you.</p>`;
  $$(".pk-tabs .chip", el).forEach(b => b.onclick = () => { PK.tab = b.dataset.k; renderPack(el); });
  const box = $(".pk-fields", el);
  for (const [k, label, max] of pl.fields) {
    if (!c[k]) continue;
    const d = document.createElement("div"); d.className = "copy-box";
    d.innerHTML = `<div class="lbl"><span class="muted small">${label}</span><span><span class="count"></span> <button class="small-btn btn">Copy</button></span></div><textarea></textarea>`;
    const ta = $("textarea", d), cnt = $(".count", d);
    ta.value = c[k]; ta.rows = Math.min(7, c[k].split("\n").length + (c[k].length > 60 ? 1 : 0));
    const upd = () => { cnt.textContent = max ? `${ta.value.length}/${max}` : ""; cnt.style.color = max && ta.value.length > max ? "#ff8a8a" : ""; };
    ta.oninput = () => { upd(); S.p.copy[k] = ta.value; scheduleSave(); }; upd();
    $("button", d).onclick = () => { navigator.clipboard.writeText(ta.value); toast(`Copied: paste it in ${pl.name}`); };
    box.append(d);
  }
}
window.publishKit = async function (el) {
  el.innerHTML = `<p class="muted small">Writing captions for each app…</p>`;
  try {
    let c = S.p.copy;
    if (!c || !c.pinterest_title) {
      c = await api(`/api/projects/${S.pid}/write`, { method: "POST", body: JSON.stringify({ topic: S.p.topic || "" }) });
      if (S.p.copy && S.p.copy.hooks) c.hooks = S.p.copy.hooks;
      S.p.copy = Object.assign({}, c, S.p.copy || {}, { pinterest_title: c.pinterest_title, pinterest_description: c.pinterest_description, pinterest_board: c.pinterest_board });
      scheduleSave();
    }
    PK.el = el; renderPack(el);
  } catch (e) { el.innerHTML = `<p class="muted small">Captions: open the ✍ Writer tab.</p>`; }
};
(function () {
  const prev = window.afterExport;
  window.afterExport = function (r) {
    PK.files = r.files || [];
    if (PK.el) renderPack(PK.el);
    const v = $("#exportBody video"); if (v) { v.muted = true; }     // starts silent; tap the speaker to listen
    if (prev) prev(r);
  };
})();
// the Writer tab shows the Pinterest text too
if (typeof COPY_FIELDS !== "undefined") COPY_FIELDS.push(["pinterest_title", "Pinterest title", 100], ["pinterest_description", "Pinterest description", 500]);
