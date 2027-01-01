import { createClient } from "./vendor/supabase.js?v=20270101061632";
import { SUPABASE_URL, SUPABASE_KEY } from "./config.js?v=20270101061632";

// Some phones can't open animated WebP files (for example iPhones in Lockdown Mode).
// If an animation fails to load, swap in the animated-PNG copy instead.
addEventListener("error", (e) => {
  const t = e.target;
  if (t instanceof HTMLImageElement && t.dataset.fb && !t.src.endsWith(t.dataset.fb.split("/").pop())) t.src = t.dataset.fb;
}, true);

export const sb = createClient(SUPABASE_URL, SUPABASE_KEY);

// Google: pages built from a link like product.html?id=… get a canonical tag pointing at that
// clean address (only the id/slug kept, tracking bits like ?owner=1 or ?ref= dropped), so Google
// indexes this real page instead of treating it as a copy of something else.
(() => {
  if (document.querySelector('link[rel="canonical"]')) return;
  const keep = { "/product.html": "id", "/pattern.html": "p", "/category.html": "c", "/page.html": "p" }[location.pathname];
  if (!keep) return;
  const v = new URLSearchParams(location.search).get(keep);
  if (!v) return;
  const l = document.createElement("link");
  l.rel = "canonical";
  l.href = `${location.origin}${location.pathname}?${keep}=${encodeURIComponent(v)}`;
  document.head.appendChild(l);
})();

export const FONTS = {
  "Maven Pro": "sans-serif",
  "Fredoka": "sans-serif", "Comfortaa": "sans-serif", "Sniglet": "sans-serif", "Chewy": "cursive", "Grandstander": "sans-serif",
  "Fraunces": "serif", "Playfair Display": "serif", "Lora": "serif", "DM Serif Display": "serif",
  "Pacifico": "cursive", "Caveat": "cursive", "Amatic SC": "cursive", "Baloo 2": "sans-serif",
  "Nunito": "sans-serif", "Quicksand": "sans-serif", "Poppins": "sans-serif", "Inter": "sans-serif",
  "Work Sans": "sans-serif", "Josefin Sans": "sans-serif",
};

export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const money = (cents) => "$" + (cents / 100).toFixed(2);
// Allows full web links, or photos stored with the site itself (assets/photos/...)
export const safeUrl = (u) => /^https?:\/\//i.test(u || "") || /^assets\/[\w\/.-]+$/.test(u || "") ? u : "";

// ---------- Theme ----------
const loadedFonts = new Set();
function loadFont(name) {
  if (!FONTS[name] || loadedFonts.has(name)) return;
  loadedFonts.add(name);
  const l = document.createElement("link");
  l.rel = "stylesheet";
  const weights = { "Sniglet": "400;800", "Chewy": "400", "Pacifico": "400", "Caveat": "400;700", "Amatic SC": "400;700", "DM Serif Display": "400" }[name] || "400;600;700";
  l.href = `https://fonts.googleapis.com/css2?family=${encodeURIComponent(name).replace(/%20/g, "+")}:wght@${weights}&display=swap`;
  document.head.appendChild(l);
}

// Background styles (the picker in Admin → Appearance). Colors match assets/style.css.
export const BG_STYLES = {
  classic: { label: "Classic gingham (original)", swatch: "#fff6fa", pattern: "gingham" },
  easy: { label: "Gingham + white reading panel", swatch: "#fff6fa", pattern: "panel" },
  blush: { label: "Plain blush", swatch: "#fdf1f5" },
  cream: { label: "Warm cream", swatch: "#fff9f1" },
  lavender: { label: "Lavender dream", swatch: "#f5f0fc" },
  dots: { label: "Tiny polka dots", swatch: "#fceef4", pattern: "dots" },
  picnic: { label: "Picnic check", swatch: "#fffaf4", pattern: "picnic" },
  mint: { label: "Mint & cream", swatch: "#effaf4" },
  peach: { label: "Peach sorbet", swatch: "#fff1ea" },
  butter: { label: "Butter yellow", swatch: "#fffae6" },
  sky: { label: "Cloud blue", swatch: "#f0f6fd" },
  oatmeal: { label: "Oatmeal", swatch: "#f8efe6" },
  // Picture patterns (SpriteCook), each with the white reading panel so words stay easy to read.
  winter: { label: "❄️ Winter doodles (mittens, gingerbread, snow)", swatch: "#f6dcdc", image: "winter-doodles", panel: true },
  crochet: { label: "🧶 Crochet doodles (yarn, hooks, bunnies)", swatch: "#fdf7e6", image: "crochet-doodles", panel: true },
  clouds: { label: "☁️ Dreamy clouds & strawberries", swatch: "#eadcf5", image: "dreamy-clouds", panel: true },
};

export function applyTheme(s) {
  window.__holiday = holidayOf(s);
  if (!s) return;
  // Background style from Admin → Appearance (see BG_STYLES). Not on the dashboard itself.
  const style = BG_STYLES[s.bg_style] && !/admin\.html$/.test(location.pathname) ? s.bg_style : "classic", html = document.documentElement;
  Object.keys(BG_STYLES).forEach((k) => html.classList.toggle("bg-" + k, k === style));
  html.classList.toggle("readable", style !== "classic");
  html.classList.toggle("easy-read", style === "easy" || !!BG_STYLES[style].panel);
  if (BG_STYLES[style].image) html.style.setProperty("--bg-img", `url("${new URL(`art/bg/${BG_STYLES[style].image}.webp`, import.meta.url).href}")`);
  const r = document.documentElement.style;
  r.setProperty("--primary", s.color_primary);
  r.setProperty("--accent", s.color_accent);
  r.setProperty("--bg", s.color_background);
  r.setProperty("--text", s.color_text);
  r.setProperty("--card", s.color_card);
  r.setProperty("--radius", (s.corner_radius ?? 14) + "px");
  loadFont(s.font_heading); loadFont(s.font_body);
  r.setProperty("--font-heading", `"${s.font_heading}", ${FONTS[s.font_heading] || "serif"}`);
  r.setProperty("--font-body", `"${s.font_body}", ${FONTS[s.font_body] || "sans-serif"}`);
}

// Apply cached theme instantly (avoids a flash of default colors), then refresh.
// ---------- Holiday mascot (Settings → Holiday mascot) ----------
// Swaps the header logo, the homepage banner mascot and the sign-up pop-up girl for a holiday version.
export const HOLIDAYS = { "": "None (everyday mascot)", christmas: "🎅 Christmas (Santa hat logo)", valentine: "💕 Valentine's Day", easter: "🐰 Easter",
  "mothers-day": "💐 Mother's Day", "fathers-day": "👔 Father's Day", halloween: "🎃 Halloween", "new-year": "✨ New Year's" };
export function holidayOf(s) {
  if (!s) return "";
  const h = s.holiday_mascot == null ? (s.logo_santa ? "christmas" : "") : s.holiday_mascot; // older settings only had the Santa checkbox
  return h in HOLIDAYS ? h : "";
}
// kind "logo" = head & shoulders for the header; "full" = whole body (banner corner, pop-up). Christmas has a logo only.
export function holidayArt(kind, s) {
  const h = s ? holidayOf(s) : (window.__holiday || "");
  if (!h) return "";
  if (h === "christmas") return kind === "logo" ? new URL("art/xmas/logo-anim-santa.webp", import.meta.url).href : "";
  return new URL(`art/holiday/${h}-${kind === "logo" ? "logo-anim" : "anim"}.webp`, import.meta.url).href;
}

let cached = null;
try { cached = JSON.parse(localStorage.getItem("shop_settings")); } catch {}
applyTheme(cached);

export async function getSettings() {
  const { data, error } = await sb.from("settings").select("*").eq("id", 1).single();
  if (error) { console.error(error); return cached || {}; }
  localStorage.setItem("shop_settings", JSON.stringify(data));
  applyTheme(data);
  return data;
}

// ---------- Layout ----------
export function renderChrome(s, active, pages = null) {
  // Holiday switch (Settings → Holiday mascot): the same animated logo girl dressed for the holiday.
  const holidayLogo = holidayArt("logo", s);
  const logo = (holidayLogo
    ? `<img src="${holidayLogo}" alt="" class="logo-img logo-anim logo-santa">`
    : `<img src="${new URL("art/logo-anim.webp", import.meta.url).href}" data-fb="${new URL("art/apng/logo-anim.png", import.meta.url).href}" alt="" class="logo-img logo-anim">`) + `<span class="logo-text">${esc(s.shop_name)}</span>`;
  const link = (href, label, key) => `<a href="${href}" class="${active === key ? "active" : ""}">${label}</a>`;
  const annLink = /^(https?:\/\/|#|[a-z0-9_-]+\.html)/i.test(s.announcement_link || "") ? s.announcement_link : "";
  const annText = s.announcement_enabled && s.announcement_text
    ? (annLink ? `<a href="${esc(annLink)}">${esc(s.announcement_text)}</a>` : `<span>${esc(s.announcement_text)}</span>`) : "";
  const icons = [
    safeUrl(s.instagram_url) && `<a href="${esc(s.instagram_url)}" target="_blank" rel="noopener" aria-label="Instagram" title="Instagram">${ICONS.instagram}</a>`,
    safeUrl(s.tiktok_url) && `<a href="${esc(s.tiktok_url)}" target="_blank" rel="noopener" aria-label="TikTok" title="TikTok">${ICONS.tiktok}</a>`,
    safeUrl(s.youtube_url) && `<a href="${esc(s.youtube_url)}" target="_blank" rel="noopener" aria-label="YouTube" title="YouTube">${ICONS.youtube}</a>`,
  ].filter(Boolean).join("");
  const ann = annText || icons ? `<div class="announcement"><div class="ann-text">${annText}</div>${icons ? `<div class="ann-social">${icons}</div>` : ""}</div>` : "";
  const infoActive = ["about", "contact", "faq", "reviews", "order"].includes(active) ? "active" : "";
  const centered = (s.header_style || "centered") === "centered";
  document.getElementById("site-header").innerHTML = `${ann}
    <div class="container header-inner ${centered ? "centered" : ""}">
      <button class="menu-btn" id="menu-btn" aria-label="Menu" aria-expanded="false">☰</button>
      <a href="index.html" class="logo">${logo}</a>
      <div class="hdr-tools">
        <span class="cur-slot" data-cls="cur-top"></span>
        ${s.accounts_enabled ? `<a href="account.html" class="acct-link ${active === "account" ? "active" : ""}" aria-label="My account" title="My account">${ICONS.person}</a>` : ""}
        <a href="cart.html" class="cart-link cart-top ${active === "cart" ? "active" : ""}" aria-label="Cart">🛍️ <span class="cart-word">Cart</span> <span id="cart-count" class="badge">0</span></a>
      </div>
      <nav id="main-nav">
        ${link("index.html", "Home", "shop")}
        <div class="nav-drop">
          <a href="shop.html" class="${String(active).startsWith("cat-") || active === "shop-all" ? "active" : ""}">Shop <span class="caret">▾</span></a>
          <div class="drop" id="shop-menu"><a href="shop.html">🛍️ Shop all</a></div>
        </div>
        <span id="nav-cats" class="nav-cats"></span>
        ${link("custom.html", "Custom Orders", "custom")}
        ${link("patterns.html", "Free Patterns", "patterns")}
        <div class="nav-drop">
          <a href="page.html?p=about" class="${infoActive}">Info <span class="caret">▾</span></a>
          <div class="drop drop-info">
            <a href="page.html?p=about">💕 About me</a><a href="reviews.html">💬 Reviews</a><a href="faq.html">❓ FAQ</a>
            <a href="contact.html">💌 Contact</a><a href="order.html">📦 Check my order</a>
          </div>
        </div>
        <span class="nav-info-mobile">
          ${link("page.html?p=about", "About me", "about")}${link("reviews.html", "Reviews", "reviews")}${link("faq.html", "FAQ", "faq")}
          ${link("contact.html", "Contact", "contact")}${link("order.html", "Check my order", "order")}
        </span>
        <span class="cur-slot cur-menu-slot" data-cls="cur-menu"></span>
      </nav>
    </div>${s.header_lights ? xmasLights() : ""}`;
  const btn = document.getElementById("menu-btn"), nav = document.getElementById("main-nav");
  paintCurrency(s);
  setupTrail(s.cursor_style || (s.cursor_sparkles === false ? "off" : "sparkles"));
  setupPointer(s.pointer_style);
  setupPhotoSwap();
  if (s.currency_picker !== false) loadRates().then((changed) => changed && paintCurrency(s));
  setupMiniHeader();
  // On phones, tapping "Shop ▾" or "Info ▾" opens its list instead of leaving the page.
  nav.querySelectorAll(".nav-drop > a").forEach((a) => a.addEventListener("click", (e) => {
    if (!matchMedia("(max-width: 640px)").matches) return;
    e.preventDefault();
    const d = a.parentElement, open = !d.classList.contains("open");
    nav.querySelectorAll(".nav-drop.open").forEach((x) => x.classList.remove("open"));
    d.classList.toggle("open", open);
  }));
  btn.onclick = () => { const open = nav.classList.toggle("open"); btn.setAttribute("aria-expanded", open); btn.textContent = open ? "✕" : "☰"; };
  const socials = [
    safeUrl(s.instagram_url) && `<a href="${esc(s.instagram_url)}" target="_blank" rel="noopener">Instagram</a>`,
    safeUrl(s.tiktok_url) && `<a href="${esc(s.tiktok_url)}" target="_blank" rel="noopener">TikTok</a>`,
    safeUrl(s.youtube_url) && `<a href="${esc(s.youtube_url)}" target="_blank" rel="noopener">YouTube</a>`,
  ].filter(Boolean).join(" · ");
  const footer = document.getElementById("site-footer");
  const paint = (pg) => {
    const links = [`<a href="order.html">Order status</a>`, `<a href="reviews.html">Reviews</a>`, `<a href="faq.html">FAQ</a>`, ...(pg || []).map((p) => `<a href="page.html?p=${encodeURIComponent(p.slug)}">${esc(p.title)}</a>`)].join(" · ");
    footer.innerHTML = `<img class="footer-mascot" src="${new URL("art/girl-goodbye-anim.webp", import.meta.url).href}" data-fb="${new URL("art/apng/girl-goodbye-anim.png", import.meta.url).href}" alt="" aria-hidden="true">
      <div class="footer-tag">made with love, one stitch at a time ♡</div>
      <div class="container footer-inner">
      <div>© ${new Date().getFullYear()} ${esc(s.shop_name)}</div>
      <div class="footer-links">${links}</div>
      <div>${socials}</div></div>`;
  };
  paint(pages);
  if (!pages) sb.from("pages").select("slug,title").eq("published", true).eq("show_in_footer", true).order("sort_order").then(({ data }) => paint(data || []));
  const base = document.documentElement.dataset.baseTitle ??= document.title;
  document.title = base ? (base.includes(s.shop_name) ? base : `${base} · ${s.shop_name}`) : s.shop_name;
  animateTabIcon();
  paintCategoryMenu(active);
  trackView();
  updateCartCount();
  setupAds(s);
  setupSignupPopup(s);
  setupStats(s);
}

// ---------- Cursor trail that follows the mouse (computers only, off for "reduce motion") ----------
// Style is picked in Admin → Appearance: sparkles, gingerbread, ginger_snow, snow, stitches, glitter or off.
// Custom mouse pointer (computers only): a tiny Package Panda that follows the mouse. It bobs gently,
// tilts the way you move, gets excited over links/buttons and squishes when you click.
// With "reduce motion" turned on in the visitor's system it's a still picture instead. Text boxes keep the normal text cursor.
// Twinkling Christmas lights strung across the header, on both sides of the logo and menu (Settings → header_lights).
// The wire is an SVG stretched to the width; the bulbs are placed along it, so they never get squashed.
function xmasLights() {
  const COLORS = ["#ff4b4b", "#2fbf5b", "#ffc935", "#3d9bff", "#ff7ab6"];
  const SWAGS = 3, PER = 5, TOP = 6, SAG = 24; // per side: 3 dips, 5 bulbs in each
  let n = 0;
  const side = (cls) => {
    let wire = "", loops = "", bulbs = "";
    for (let k = 0; k < SWAGS; k++) {
      const x0 = (k / SWAGS) * 100, x1 = ((k + 1) / SWAGS) * 100, mid = (x0 + x1) / 2;
      wire += `M${x0} ${TOP} Q${mid} ${TOP + SAG * 2} ${x1} ${TOP} `;
      if (k) loops += `<span class="xl-loop" style="left:${x0}%"></span>`;
      for (let j = 1; j <= PER; j++) {
        const t = j / (PER + 1), x = x0 + (x1 - x0) * t, y = TOP + SAG * 4 * t * (1 - t);
        const tilt = Math.round((t - 0.5) * -50), c = COLORS[n % COLORS.length];
        bulbs += `<span class="xl-bulb" style="left:${x.toFixed(2)}%;top:${y.toFixed(1)}px;--c:${c};--r:${tilt}deg;animation-delay:${((n * 0.37) % 2.4).toFixed(2)}s"></span>`;
        n++;
      }
    }
    return `<div class="xl-side ${cls}"><svg viewBox="0 0 100 50" preserveAspectRatio="none"><path d="${wire}" vector-effect="non-scaling-stroke"/></svg>${loops}${bulbs}</div>`;
  };
  return `<div class="xmas-lights" aria-hidden="true">${side("xl-left")}${side("xl-right")}</div>`;
}

export const POINTERS = { off: "Normal arrow", bear: "🐻 Kiss Bear (smooth, no lag)", bear_live: "🐻 Kiss Bear (smooth + animated)", panda: "🐼 Package Panda (smooth, no lag)", panda_live: "🐼 Package Panda (smooth + animated)", panda_anim: "🐼 Package Panda (animated, can feel laggy)" };
// Real-cursor pointer sets: still picture, hover picture, animation frame names and how many frames.
const POINTER_SETS = {
  panda: { dir: "", still: "panda-cursor", hover: "panda-cursor-hover", frame: "pf", hoverFrame: "pfh", n: 8 },
  bear: { dir: "kissbear/", still: "kissbear-cursor", hover: "kissbear-cursor-hover", frame: "k", hoverFrame: "kh", n: 14 },
};
function setupPointer(style) {
  // "panda": the computer itself draws the panda as its cursor, so it moves with zero lag (a still picture,
  // which tilts over links and buttons). "panda_anim": the animated picture that follows the mouse (below).
  const setName = String(style || "").replace(/_live$/, ""), set = POINTER_SETS[setName];
  if (set && !window.__pointer && !/admin\.html$/.test(location.pathname)) {
    window.__pointer = true;
    const u = (f) => new URL("art/cursor/" + set.dir + f, import.meta.url).href;
    const cur = (f, x, y, fb) => `cursor: url("${u(f + ".png")}") ${x} ${y}, ${fb}; cursor: -webkit-image-set(url("${u(f + ".png")}") 1x, url("${u(f + "@2x.png")}") 2x) ${x} ${y}, ${fb};`;
    const HOVER = "a, button, [role=button], label, summary, select, .chip, [data-add], input[type=checkbox], input[type=radio], .btn, .opt, .pay-option, .agree, "
      + ".waive-tick, .gallery figure, .gallery-track figure, .photo-drop, .signup-tab, .menu-btn, .mini-menu, .pop-code, .rv-add, .vid-arrow, .cur-pick select";
    const st = document.createElement("style");
    st.textContent = `html, body { ${cur(set.still, 4, 3, "auto")} }
    :is(${HOVER})
      { ${cur(set.hover, 6, 4, "pointer").replaceAll(";", " !important;")} }
    input:not([type=checkbox]):not([type=radio]):not([type=submit]):not([type=button]):not([type=range]), textarea, [contenteditable] { cursor: text !important; }`;
    document.head.appendChild(st);
    // "panda_live": still a real cursor (zero lag), but its picture is swapped 8 times a second to play the bounce + blink.
    if (/_live$/.test(style) && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const N = set.n, F = set.frame, H = set.hoverFrame, rules = [];
      for (let i = 0; i < N; i++) {
        rules.push(`html.pf${i}, html.pf${i} body { ${cur(F + i, 4, 3, "auto")} }`,
          // Over links and buttons: the same bounce, tilted and a little bigger.
          `html.pf${i} :is(${HOVER}) { ${cur(H + i, 6, 4, "pointer").replaceAll(";", " !important;")} }`);
        new Image().src = u(`${F}${i}${devicePixelRatio > 1 ? "@2x" : ""}.png`); new Image().src = u(`${H}${i}${devicePixelRatio > 1 ? "@2x" : ""}.png`);
      }
      const st2 = document.createElement("style"); st2.textContent = rules.join("\n"); document.head.appendChild(st2);
      const root = document.documentElement; let i = 0; root.classList.add("pf0");
      setInterval(() => { if (document.hidden) return; root.classList.replace("pf" + i, "pf" + (i = (i + 1) % N)); }, 125);
    }
    return;
  }
  if (style !== "panda_anim" || window.__pointer || /admin\.html$/.test(location.pathname) || !matchMedia("(pointer: fine)").matches) return;
  window.__pointer = true;
  const still = new URL("art/cursor/panda-32.png", import.meta.url).href, big = new URL("art/cursor/panda-pointer.webp", import.meta.url).href;
  const st = document.createElement("style");
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    st.textContent = `html, body, a, button, label, summary, select, [role=button] { cursor: url("${still}") 2 2, auto !important; }`;
    return document.head.appendChild(st);
  }
  st.textContent = `html.pp-on, html.pp-on * { cursor: none !important; }
  html.pp-on input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=submit]):not([type=button]), html.pp-on textarea, html.pp-on [contenteditable] { cursor: text !important; }
  .pp { position: fixed; left: 0; top: 0; z-index: 2147483647; pointer-events: none; width: 36px; height: auto; will-change: transform; opacity: 0; contain: layout style; }
  .pp.show { opacity: 1; }
  .pp img { display: block; width: 100%; transform-origin: 30% 10%; animation: ppBob 1.6s ease-in-out infinite; transition: scale .15s; filter: drop-shadow(0 2px 2px rgba(0,0,0,.25)); }
  .pp.hot img { scale: 1.18; animation: ppWiggle .45s ease-in-out infinite; }
  .pp.down img { scale: .82; }
  @keyframes ppBob { 0%,100% { translate: 0 0; rotate: -4deg; } 50% { translate: 0 -3px; rotate: 4deg; } }
  @keyframes ppWiggle { 0%,100% { rotate: -10deg; } 50% { rotate: 10deg; } }`;
  document.head.appendChild(st);
  const el = document.createElement("div"); el.className = "pp"; el.setAttribute("aria-hidden", "true");
  el.innerHTML = `<img src="${big}" alt="">`; document.body.appendChild(el);
  const HOT = "a, button, [role=button], label, summary, select, .chip, [data-add], input[type=checkbox], input[type=radio]";
  // Speed: the position is written straight away on every mouse move (no waiting for the next frame), using the
  // faster "pointerrawupdate" event where the browser has it. Link/text-box checks run only when the mouse
  // enters a new element (pointerover), not on every move.
  let tilt = 0, lastX = 0, raf = 0, x = -99, y = -99;
  const place = () => { el.style.transform = `translate3d(${x - 4}px, ${y - 2}px, 0) rotate(${tilt.toFixed(1)}deg)`; };
  const settle = () => { tilt *= 0.82; place(); raf = Math.abs(tilt) > 0.3 ? requestAnimationFrame(settle) : 0; };
  const move = (e) => {
    if (e.pointerType !== "mouse") return;
    x = e.clientX; y = e.clientY; tilt = Math.max(-18, Math.min(18, tilt + (x - lastX) * 0.5)); lastX = x;
    place();
    if (!raf) raf = requestAnimationFrame(settle);
  };
  addEventListener("onpointerrawupdate" in window ? "pointerrawupdate" : "pointermove", move, { passive: true });
  addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse") return;
    const t = e.target.closest?.("input, textarea, [contenteditable]");
    const typing = !!t && !t.matches("[type=checkbox], [type=radio], [type=range], [type=submit], [type=button]");
    document.documentElement.classList.add("pp-on");
    el.classList.toggle("show", !typing); el.classList.toggle("hot", !typing && !!e.target.closest?.(HOT));
  }, { passive: true });
  addEventListener("pointerdown", () => el.classList.add("down"));
  addEventListener("pointerup", () => el.classList.remove("down"));
  document.addEventListener("mouseleave", () => el.classList.remove("show"));
  addEventListener("blur", () => el.classList.remove("show"));
}

export const TRAILS = { sparkles: "✨ Pastel sparkles", gingerbread: "🍪 Gingerbread men", ginger_snow: "🍪❄️ Gingerbread + snow", snow: "❄️ Snowflakes", stitches: "✕ Little stitches", glitter: "✨ Gold dust", off: "Off" };
function setupTrail(style) {
  if (!style || style === "off" || !TRAILS[style] || window.__trail || /admin\.html$/.test(location.pathname) || !matchMedia("(pointer: fine)").matches
    || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  window.__trail = true;
  const css = getComputedStyle(document.documentElement);
  const theme = [css.getPropertyValue("--primary"), css.getPropertyValue("--accent")].map((c) => c.trim()).filter(Boolean);
  const ginger = new URL("art/gingerbread.webp", import.meta.url).href;
  if (style.startsWith("ginger")) new Image().src = ginger; // preload
  const rnd = (a, b) => a + Math.random() * (b - a), any = (a) => a[Math.floor(Math.random() * a.length)];
  // One particle: a character or a picture that drifts from (x,y) and fades out.
  const make = {
    sparkles: () => ({ text: any(["✦", "✧", "★", "♡", "✦", "·"]), size: rnd(13, 26), color: any([...theme, "#ffd76a", "#ffffff"]), glow: true, fall: [rnd(-15, 15), rnd(18, 44)], spin: rnd(-90, 90) }),
    snow: () => ({ text: any(["❄", "❅", "❆", "•"]), size: rnd(10, 18), color: "#ffffff", shadow: "0 0 3px #9cc9e8, 0 0 1px #6aa3cc", fall: [rnd(-25, 25), rnd(40, 80)], spin: rnd(-180, 180), ms: 1600 }),
    stitches: () => ({ text: "✕", size: rnd(12, 18), color: any([...theme, "#7fbfa8", "#f0b35b"]), fall: [0, 4], spin: rnd(-20, 20), ms: 1100 }),
    glitter: () => ({ dot: any(["#e8c36a", "#f5dc9a", "#ffffff", "#d4a84b"]), size: rnd(2, 5), fall: [rnd(-10, 10), rnd(10, 30)], ms: 900 }),
    gingerbread: () => ({ img: ginger, size: rnd(20, 32), fall: [rnd(-30, 30), rnd(40, 80)], spin: any([-1, 1]) * rnd(160, 360), ms: 1300 }),
    ginger_snow: () => Math.random() < 0.4 ? make.gingerbread() : make.snow(),
  };
  const gap = { glitter: 15, snow: 60, gingerbread: 90, ginger_snow: 55 }[style] || 35;
  let last = 0, alive = 0;
  addEventListener("pointermove", (e) => {
    const now = performance.now();
    if (now - last < gap || alive > 40 || e.pointerType !== "mouse") return;
    last = now; alive++;
    const p = make[style](), sp = document.createElement("span"), size = p.size;
    sp.className = "sparkle"; sp.setAttribute("aria-hidden", "true");
    let look = "";
    if (p.img) look = `width:${size}px;height:${size * 1.3}px;background:url("${p.img}") center/contain no-repeat;filter:drop-shadow(0 2px 2px rgba(90,50,20,.25));`;
    else if (p.dot) look = `width:${size}px;height:${size}px;border-radius:50%;background:${p.dot};box-shadow:0 0 6px #f5dc9a;`;
    else { sp.textContent = p.text; look = `font-size:${size}px;color:${p.color};` + (p.shadow ? `text-shadow:${p.shadow};` : p.glow ? "" : "text-shadow:none;"); }
    const x = e.clientX - size / 2, y = e.clientY - size / 2;
    sp.style.cssText = look + `animation-duration:${p.ms || 1000}ms;--x0:${x}px;--y0:${y}px;--x1:${x + p.fall[0]}px;--y1:${y + p.fall[1]}px;--r:${p.spin || 0}deg`;
    sp.addEventListener("animationend", () => { sp.remove(); alive--; });
    document.body.appendChild(sp);
  }, { passive: true });
}

// About photo with a second picture: on phones, tapping swaps it (hover does it on computers).
function setupPhotoSwap() {
  if (window.__photoSwap) return;
  window.__photoSwap = true;
  document.addEventListener("click", (e) => {
    const box = e.target.closest?.(".about-photo");
    if (box?.querySelector("img.alt")) box.classList.toggle("swap");
  });
}

// ---------- Currency picker ----------
// Prices are always charged in US dollars. Other currencies are a close estimate for visitors,
// using exchange rates that tools/build-seo.mjs saves to assets/rates.json every few hours.
export const CURRENCIES = ["USD", "CAD", "EUR", "GBP", "AUD", "NZD", "JPY", "KRW", "MXN", "PHP", "SGD"];
let fx = null;
try { fx = JSON.parse(localStorage.getItem("fx_rates")); } catch {}
export function currency() {
  const c = localStorage.getItem("currency") || "USD";
  return c !== "USD" && CURRENCIES.includes(c) && fx?.rates?.[c] ? c : "USD";
}
const fmt = (v, c, display = "symbol") => new Intl.NumberFormat("en-US", { style: "currency", currency: c, currencyDisplay: display }).format(v);
const symbol = (c) => fmt(0, c, "narrowSymbol").replace(/[\d.,\s]/g, "");
// Shows a price in the visitor's chosen currency (money() always shows US dollars).
export function price(cents) {
  const c = currency();
  return c === "USD" ? money(cents) : fmt(cents / 100 * fx.rates[c], c);
}
function paintCurrency(s) {
  const on = s.currency_picker !== false && fx?.rates, cur = currency();
  const opts = on ? CURRENCIES.filter((c) => c === "USD" || fx.rates[c])
    .map((c) => `<option value="${c}" ${c === cur ? "selected" : ""}>${c} ${esc(symbol(c))}</option>`).join("") : "";
  document.querySelectorAll(".cur-slot").forEach((slot) => {
    slot.innerHTML = on ? `<label class="cur-pick ${slot.dataset.cls}"><select aria-label="Currency">${opts}</select></label>` : "";
    const sel = slot.querySelector("select");
    if (sel) sel.onchange = () => { localStorage.setItem("currency", sel.value); location.reload(); };
  });
}
// Fetches fresh rates at most every 6 hours. Returns true if the picker needs repainting.
async function loadRates() {
  if (fx && Date.now() - (fx.fetched || 0) < 6 * 3600 * 1000) return false;
  try {
    const r = await fetch(new URL("rates.json", import.meta.url).href, { cache: "no-cache" });
    if (!r.ok) return false;
    const data = await r.json();
    if (!data?.rates) return false;
    const first = !fx;
    fx = { rates: data.rates, updated: data.updated, fetched: Date.now() };
    localStorage.setItem("fx_rates", JSON.stringify(fx));
    return first;
  } catch { return false; }
}

// ---------- Small header that slides in after you scroll past the big one ----------
// The big header never changes size (changing it made the page jump and flicker).
// Instead, once it's scrolled off screen, a separate small bar slides down on top.
function setupMiniHeader() {
  if (window.__miniWired || !("IntersectionObserver" in window)) return;
  window.__miniWired = true;
  const hdr = document.getElementById("site-header");
  const bar = document.createElement("div");
  bar.id = "mini-header"; bar.setAttribute("aria-hidden", "true");
  document.body.appendChild(bar);
  let built = false;
  const build = () => {
    const logo = hdr.querySelector(".logo")?.cloneNode(true);
    const nav = hdr.querySelector("#main-nav")?.cloneNode(true);
    const cart = hdr.querySelector(".cart-top")?.cloneNode(true);
    [logo, nav, cart].forEach((n) => n?.querySelectorAll("[id]").forEach((x) => x.removeAttribute("id")));
    nav?.removeAttribute("id"); nav?.classList.add("mini-nav");
    const menu = document.createElement("button"); menu.className = "mini-menu"; menu.type = "button"; menu.textContent = "☰"; menu.setAttribute("aria-label", "Menu");
    menu.onclick = () => { scrollTo({ top: 0, behavior: "smooth" }); setTimeout(() => document.getElementById("menu-btn")?.click(), 350); };
    bar.innerHTML = ""; bar.append(menu, logo || "", nav || "", cart || "");
    const count = document.getElementById("cart-count"), mini = bar.querySelector(".badge");
    if (count && mini) new MutationObserver(() => (mini.textContent = count.textContent)).observe(count, { childList: true, characterData: true, subtree: true });
    built = true;
  };
  new IntersectionObserver(([e]) => {
    const show = !e.isIntersecting && e.boundingClientRect.top < 0;
    if (show && !built) build();
    bar.classList.toggle("show", show); bar.setAttribute("aria-hidden", String(!show));
  }).observe(hdr);
}

// ---------- Animated browser-tab icon (mascot face; the old yarn-ball set is in icon/yarn/) ----------
// A little flip-book of the mascot's face (computers only; phones always show a still icon).
function animateTabIcon() {
  if (window.__iconTimer || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const base = new URL("icon/", import.meta.url).href;
  const frames = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `${base}f${i}.png`);
  frames.forEach((u) => { const im = new Image(); im.src = u; }); // preload
  document.querySelectorAll("link[rel=icon]").forEach((l) => l.remove());
  const link = document.createElement("link"); link.rel = "icon"; link.type = "image/png"; document.head.appendChild(link);
  let i = 0;
  window.__iconTimer = setInterval(() => { if (!document.hidden) link.href = frames[i = (i + 1) % frames.length]; }, 300);
  link.href = frames[0];
}

// ---------- Traffic (private, no cookies, no IP addresses) ----------
function trackView() {
  if (window.__viewTracked || /admin\.html$/.test(location.pathname) || location.search.includes("preview")) return;
  // "?owner=1" marks this browser as the shop owner's (link in Dashboard → Traffic); "?owner=0" undoes it.
  try {
    const o = new URLSearchParams(location.search).get("owner");
    if (o === "1") { localStorage.setItem("is_owner", "1"); setTimeout(() => alert("✅ Got it! Your visits on this browser won't be counted in your traffic."), 600); }
    if (o === "0") localStorage.removeItem("is_owner");
    if (localStorage.getItem("is_owner") === "1") return; // don't count the shop owner's own visits
  } catch {}
  // don't count robots / automated test browsers (search engine crawlers, link previews, site checks)
  if (navigator.webdriver || /HeadlessChrome|bot\b|bot\/|crawl|spider|slurp|Lighthouse|PageSpeed|Prerender|facebookexternalhit|Pinterestbot/i.test(navigator.userAgent)) return;
  window.__viewTracked = true;
  try {
    let visitor = localStorage.getItem("v_id");
    if (!visitor) { visitor = Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem("v_id", visitor); }
    // Where did this visit come from? Remember it for the whole visit.
    let source = sessionStorage.getItem("v_src");
    if (!source) {
      const qs = new URLSearchParams(location.search), ua = navigator.userAgent;
      let host = ""; try { host = new URL(document.referrer).hostname.replace(/^www\./, ""); } catch {}
      if (host === location.hostname) host = "";
      const known = [["instagram", /instagram/], ["tiktok", /tiktok/], ["facebook", /facebook|fb\.|messenger/], ["google", /google\./], ["pinterest", /pinterest|pin\.it/],
        ["etsy", /etsy/], ["youtube", /youtube|youtu\.be/], ["bing", /bing\./], ["reddit", /reddit/], ["twitter / X", /twitter|t\.co|x\.com/]];
      const tag = (qs.get("utm_source") || qs.get("ref") || "").toLowerCase();
      // Coming back from paying (Stripe, PayPal…) isn't a new source: keep where this visitor first came from.
      if (/(^|\.)(stripe\.com|paypal\.com|venmo\.com|zellepay\.com|cash\.app)$/.test(host)) source = localStorage.getItem("v_src0") || "direct";
      else source = (known.find(([, re]) => re.test(tag) || re.test(host)) || [])[0]
        || (/Instagram/.test(ua) ? "instagram" : /FBAN|FBAV|FB_IAB/.test(ua) ? "facebook" : /musical_ly|TikTok|BytedanceWebview/.test(ua) ? "tiktok" : "")
        || (host ? host.slice(0, 60) : "direct");
      sessionStorage.setItem("v_src", source);
      if (!localStorage.getItem("v_src0")) localStorage.setItem("v_src0", source);
    }
    const w = Math.min(screen.width, innerWidth);
    const device = /iPad|Tablet/i.test(navigator.userAgent) || (w >= 600 && w < 1000 && "ontouchstart" in window) ? "tablet" : w < 600 ? "phone" : "computer";
    const page = location.pathname.split("/").pop() || "index.html";
    const id = new URLSearchParams(location.search).get("id") || new URLSearchParams(location.search).get("p") || new URLSearchParams(location.search).get("c");
    sb.from("page_views").insert({ path: (page + (id ? "?" + id : "")).slice(0, 200), source, device, visitor }).then(() => {});
  } catch {}
}

// ---------- Drops ----------
export const isLocked = (p) => p?.drop_at && new Date(p.drop_at) > new Date();
export const dropLabel = (d) => new Date(d).toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
export function startCountdowns(root = document) {
  const tick = () => root.querySelectorAll("[data-countdown]").forEach((el) => {
    const ms = new Date(el.dataset.countdown) - new Date();
    if (ms <= 0) { el.textContent = "Live now! Refresh the page 🎉"; return; }
    const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60, s = Math.floor(ms / 1e3) % 60;
    el.textContent = (d ? `${d}d ` : "") + `${h}h ${String(m).padStart(2, "0")}m ${String(s).padStart(2, "0")}s`;
  });
  tick(); if (!window.__cdTimer) window.__cdTimer = setInterval(tick, 1000);
}

// ---------- Category menu (Shop ▾) ----------
function paintCategoryMenu(active) {
  const paint = (cats) => {
    const menu = document.getElementById("shop-menu"), mob = document.getElementById("nav-cats");
    if (!menu) return;
    menu.innerHTML = `<a href="shop.html">🛍️ Shop all</a>` + cats.map((c) => `<a href="category.html?c=${encodeURIComponent(c.slug)}">${esc(c.emoji || "")} ${esc(c.name)}</a>`).join("");
    // phones: category links sit right in the scrolling menu
    mob.innerHTML = `<a href="shop.html">🛍️ Shop all</a>` + cats.map((c) => `<a href="category.html?c=${encodeURIComponent(c.slug)}" class="${active === "cat-" + c.slug ? "active" : ""}">${esc(c.emoji || "")} ${esc(c.name)}</a>`).join("");
  };
  let cached = []; try { cached = JSON.parse(localStorage.getItem("menu_cats")) || []; } catch {}
  paint(cached);
  sb.from("categories").select("name,slug,emoji").eq("show_in_menu", true).not("slug", "is", null).order("sort_order").then(({ data }) => {
    if (!data) return; localStorage.setItem("menu_cats", JSON.stringify(data)); paint(data);
  });
}

// ---------- Social icons ----------
const ICONS = {
  instagram: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/></svg>`,
  person: `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c.8-4 4-6 8-6s7.2 2 8 6"/></svg>`,
  tiktok: `<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M16.6 2h-3.3v13.2a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .9.1V9a6.3 6.3 0 1 0 5.3 6.2V8.6a7.9 7.9 0 0 0 4.4 1.4V6.7a4.6 4.6 0 0 1-4.4-4.7z"/></svg>`,
  youtube: `<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.7 15V9l5.8 3-5.8 3z"/></svg>`,
};

// ---------- "10% off" sign-up pop-up + side tab ----------
// The pop-up opens once by itself for new visitors. After it's closed, a small side tab stays on screen
// so people can open it again any time. Once someone signs up, the tab shows their code instead.
function setupSignupPopup(s) {
  if (!s.signup_popup_enabled || document.getElementById("signup-tab")) return;
  if (/(admin)\.html$/.test(location.pathname) || location.search.includes("preview")) return;
  const joined = localStorage.getItem("signup_joined") === "1";
  const tab = document.createElement("button");
  tab.id = "signup-tab"; tab.className = "signup-tab";
  const paintTab = () => {
    const label = localStorage.getItem("signup_joined") === "1" ? "Your code" : offerShort(s);
    tab.innerHTML = `<span class="tab-gift">🎁</span><span class="tab-label"> ${esc(label)}</span>`; tab.setAttribute("aria-label", label);
  };
  paintTab();
  tab.onclick = () => openSignupPopup(s, paintTab);
  document.body.appendChild(tab);
  if (joined || /(cart|order)\.html$/.test(location.pathname)) return;
  const seen = Number(localStorage.getItem("signup_popup_seen") || 0);
  if (Date.now() - seen < 14 * 864e5) return; // auto-open at most once every 2 weeks
  setTimeout(() => { if (!document.querySelector("dialog[open]")) openSignupPopup(s, paintTab); }, 45000);
}
const offerShort = (s) => (s.signup_offer_title || "").match(/\d+\s*%\s*off/i)?.[0] || "Get a discount";
function openSignupPopup(s, paintTab) {
  document.getElementById("signup-pop")?.remove();
  const d = document.createElement("dialog");
  d.id = "signup-pop"; d.className = "signup-pop";
  // The code isn't in the public settings: the shop only sends it back after someone joins the list.
  let rawCode = localStorage.getItem("signup_code") || "";
  const codeFor = (c) => { const code = esc(c);
  return code
    ? `<p class="pop-thanks">You're in! 💕 Use this code at checkout:</p><button class="pop-code" title="Tap to copy">${code}</button><p class="muted" style="font-size:.85rem">Tap the code to copy it. Good for your first order.</p>`
    : `<p class="pop-thanks">You're on the list! 💌</p>`; };
  const joined = localStorage.getItem("signup_joined") === "1";
  d.innerHTML = `<button class="pop-close" aria-label="Close">✕</button>
    <img class="pop-girl" src="${holidayArt("full", s) || new URL("art/girl-welcome-anim.webp", import.meta.url).href}" alt="" width="114" height="160">
    <h2>${esc(s.signup_offer_title)}</h2>
    ${joined ? codeFor(rawCode) : `<p>${esc(s.signup_offer_text)}</p>
    <form class="pop-form"><input type="email" required placeholder="you@email.com" aria-label="Email"><button class="btn">Get my code</button></form>`}
    <button class="pop-skip">${joined ? "Keep shopping" : "No thanks"}</button>`;
  document.body.appendChild(d);
  const wireCode = () => d.querySelector(".pop-code")?.addEventListener("click", async () => { try { await navigator.clipboard.writeText(rawCode); toast("Code copied!"); } catch {} });
  wireCode();
  const close = () => { localStorage.setItem("signup_popup_seen", Date.now()); d.close(); d.remove(); };
  d.querySelector(".pop-close").onclick = close;
  d.querySelector(".pop-skip").onclick = close;
  d.addEventListener("click", (e) => { if (e.target === d) close(); });
  d.addEventListener("cancel", close);
  d.querySelector("form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector("button"); btn.disabled = true;
    const { data, error } = await sb.rpc("join_list", { p_email: e.target.querySelector("input").value.trim(), p_source: "popup" });
    if (error) { toast("Hmm, check your email address."); btn.disabled = false; return; }
    rawCode = data?.code || ""; localStorage.setItem("signup_code", rawCode);
    localStorage.setItem("signup_joined", "1");
    e.target.previousElementSibling?.remove();
    e.target.outerHTML = codeFor(rawCode);
    d.querySelector(".pop-skip").textContent = "Start shopping";
    wireCode(); paintTab?.();
  });
  d.showModal();
}

// ---------- Visitor stats (GoatCounter, no cookies) ----------
function setupStats(s) {
  const code = (s.goatcounter_code || "").trim();
  if (!/^[a-z0-9-]+$/.test(code) || document.getElementById("gc-script") || location.pathname.endsWith("admin.html") || location.search.includes("preview")) return;
  const sc = document.createElement("script");
  sc.id = "gc-script"; sc.async = true; sc.src = "https://gc.zgo.at/count.js";
  sc.dataset.goatcounter = `https://${code}.goatcounter.com/count`;
  document.body.appendChild(sc);
}

// ---------- Email sign-up forms ----------
// Any <form class="signup-form" data-source="..."> with an email input becomes a working sign-up.
export function wireSignup(root = document) {
  root.addEventListener("submit", async (e) => {
    const form = e.target.closest(".signup-form"); if (!form) return;
    e.preventDefault();
    const email = form.querySelector("input[type=email]").value.trim();
    const btn = form.querySelector("button"); btn.disabled = true;
    const { error } = await sb.rpc("join_list", { p_email: email, p_source: form.dataset.source || "" });
    if (error) { toast("Hmm, that didn't work. Check your email address."); btn.disabled = false; return; }
    form.innerHTML = `<p class="signup-done">You're on the list! 💌</p>`;
  });
}

// ---------- Ads (Google AdSense) ----------
// Any element with class "ad-slot" becomes an ad once an AdSense ID is saved in Admin → Appearance.
function setupAds(s) {
  const client = (s.adsense_client || "").trim();
  if (!/^ca-pub-\d+$/.test(client)) return;
  const sc = document.createElement("script");
  sc.async = true; sc.crossOrigin = "anonymous";
  sc.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${client}`;
  document.head.appendChild(sc);
  document.querySelectorAll(".ad-slot").forEach((el) => {
    el.innerHTML = `<ins class="adsbygoogle" style="display:block" data-ad-client="${client}" data-ad-format="auto" data-full-width-responsive="true"></ins>`;
    el.classList.add("on");
    (window.adsbygoogle = window.adsbygoogle || []).push({});
  });
}

// A signed-in CUSTOMER (for filling in their details). Never your own admin login, and nothing until
// customer accounts are turned on in Admin → Appearance.
export async function customerSession(s) {
  if (!s?.accounts_enabled) return null;
  const { data: { session } } = await sb.auth.getSession();
  if (!session) return null;
  const { data: isAdmin } = await sb.rpc("is_admin");
  return isAdmin ? null : session;
}

// ---------- Cart (stored in the visitor's browser) ----------
export const cart = {
  get() { try { return JSON.parse(localStorage.getItem("cart")) || []; } catch { return []; } },
  save(items) { localStorage.setItem("cart", JSON.stringify(items)); updateCartCount(); },
  // options: { Size: "Small", Color: "Pink" }. Same product + same options = same cart line.
  add(p, qty = 1, options = {}) {
    const items = cart.get();
    const key = p.id + JSON.stringify(options);
    const ex = items.find((i) => (i.key || i.product_id + "{}") === key);
    let price = p.price_cents;
    for (const o of p.options || []) {
      const v = (o.values || []).find((x) => x.label === options[o.name]);
      if (v) price += Number(v.price_delta_cents) || 0;
    }
    const isText = (k) => (p.options || []).some((o) => o.name === k && o.type === "text");
    const label = Object.entries(options).map(([k, v]) => isText(k) ? `${k}: ${v}` : v).join(", ");
    if (ex) ex.quantity = p.digital ? 1 : ex.quantity + qty;
    else items.push({ key, product_id: p.id, name: p.name + (label ? ` (${label})` : ""), options, price_cents: price, image_url: p.image_url, quantity: p.digital ? 1 : qty, digital: !!p.digital });
    cart.save(items);
    warmCart();
  },
  countOf(productId) { return cart.get().filter((i) => i.product_id === productId).reduce((n, i) => n + i.quantity, 0); },
  clear() { cart.save([]); },
};
// Something in the cart: get the express checkout buttons ready in the background, so they're quick when the cart opens.
function warmCart() {
  if (/(cart|admin)\.html$/.test(location.pathname) || !cart.get().length) return;
  import("./express.js?v=20270101061632").then((m) => m.prefetchExpress()).catch(() => {});
}
if (document.readyState === "complete") setTimeout(warmCart, 1500); else addEventListener("load", () => setTimeout(warmCart, 1500));
export function updateCartCount() {
  const el = document.getElementById("cart-count");
  if (el) el.textContent = cart.get().reduce((n, i) => n + i.quantity, 0);
}

// "Added to your cart" pop-out (like Shopify's): photo, name, options, View cart / Check out / Continue shopping.
export function addedPopup(p, label = "") {
  document.querySelector(".added-pop")?.remove();
  const n = cart.get().reduce((t, i) => t + i.quantity, 0);
  const img = safeUrl(p.image_url || (p.images || [])[0] || "");
  const box = document.createElement("div");
  box.className = "added-pop"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "Item added to your cart");
  box.innerHTML = `<button class="added-x" aria-label="Close">×</button>
    <p class="added-ok">✓ Item added to your cart</p>
    <div class="added-item">${img ? `<img src="${esc(img)}" alt="">` : ""}<div><b>${esc(p.name)}</b>${label ? `<br><span class="muted">${esc(label)}</span>` : p.preorder ? `<br><span class="muted">Pre-order</span>` : ""}</div></div>
    <a class="btn secondary" href="cart.html">View cart (${n})</a>
    <a class="btn" href="cart.html#form">Check out</a>
    <button class="added-more">Continue shopping</button>`;
  document.body.appendChild(box);
  const close = () => { box.remove(); document.removeEventListener("keydown", onKey); document.removeEventListener("click", onOut, true); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  const onOut = (e) => { if (!box.contains(e.target)) close(); };
  box.querySelector(".added-x").onclick = close;
  box.querySelector(".added-more").onclick = close;
  document.addEventListener("keydown", onKey);
  setTimeout(() => document.addEventListener("click", onOut, true), 0);
  box.querySelector(".btn").focus({ preventScroll: true });
}

// "You might also like": picks products to suggest. Products marked "Suggest first" come first.
// mode "cart" favours small add-ons (cheap, best sellers); mode "product" favours OTHER categories, so shoppers
// discover things they didn't come for. digital (true/false) favours PDFs/stickers vs finished pieces. Skips sold-out, locked drops and anything excluded (already in the cart / this page).
export function pickSuggestions(products, { exclude = [], cats = [], mode = "product", limit = 4, digital = null } = {}) {
  const skip = new Set(exclude);
  return (products || [])
    .filter((p) => p.active !== false && !skip.has(p.id) && p.stock !== 0 && !isLocked(p))
    .map((p) => ({ p, score: (p.suggest_first ? 6 : 0) + (cats.includes(p.category_id) ? (mode === "cart" ? 1 : 0) : (mode === "product" ? 3 : 0))
      + (p.featured ? 2 : 0) + (mode === "cart" && p.price_cents <= 1500 ? 2 : 0) + (digital !== null && !!p.digital === digital ? 3 : 0) + Math.random() * 1.5 }))
    .sort((a, b) => b.score - a.score).slice(0, limit).map((x) => x.p);
}

export function toast(msg) {
  const t = document.createElement("div");
  t.className = "toast"; t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2500);
}
