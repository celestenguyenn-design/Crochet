// Builds link-preview pages (photo + title + price when shared on Messenger, Facebook,
// iMessage, Pinterest…), plus sitemap.xml and robots.txt for Google.
// Runs automatically every few hours via .github/workflows/seo.yml. Safe to run by hand: node tools/build-seo.mjs
import fs from "node:fs";
import path from "node:path";

const SUPA = "https://vujfyzsbuagarlhtyebs.supabase.co";
const KEY = "sb_publishable_9tjaNtaNfIcESjOgGWHu8g_75dS1L4R"; // public key; database rules control access
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");

const get = async (q) => {
  const r = await fetch(`${SUPA}/rest/v1/${q}`, { headers: { apikey: KEY } });
  if (!r.ok) throw new Error(`${q}: ${r.status} ${await r.text()}`);
  return r.json();
};
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const plain = (md, n = 180) => String(md || "").replace(/[#*_>`\[\]()!-]/g, " ").replace(/\s+/g, " ").trim().slice(0, n);
const money = (c) => "$" + (c / 100).toFixed(2);

const [settings] = await get("settings?id=eq.1&select=*");
const site = (settings.site_url || "https://celestenguyenn-design.github.io/Crochet/").replace(/\/?$/, "/");
const abs = (u) => !u ? "" : /^https?:\/\//.test(u) ? u : site + u.replace(/^\//, "");
const sections = settings.home_sections || [];
// Pages without their own photo (home, shop, FAQ…) use a 1200×630 share card, the size Facebook/iMessage expect.
const defaultImage = abs("assets/share-cover.jpg") || abs(
  sections.find((s) => s.type === "image_banner" && s.enabled)?.settings?.image ||
  sections.find((s) => s.type === "hero" && s.enabled)?.settings?.image || settings.logo_url || "assets/photos/orange-dragon-plush.jpg");
const shop = settings.shop_name || "My Shop";
const tagline = "Handmade crochet plushies, pipe cleaner flower bouquets and polymer clay. Custom orders welcome!";

const [allProducts, categories, patterns, pages] = await Promise.all([
  get("products?active=eq.true&select=id,name,description,price_cents,image_url,images,stock,drop_at,preorder"),
  get("categories?slug=not.is.null&show_in_menu=is.true&select=name,slug,description,image_url,emoji"),
  get("patterns?published=eq.true&select=slug,title,summary,cover_image_url,body,updated_at"),
  get("pages?published=eq.true&select=slug,title,body,updated_at"),
]);

// Private pre-orders with no spots left (friends' orders, often with their names) are hidden from the shop,
// so keep them out of Google too: no preview page, not in the sitemap.
const products = allProducts.filter((p) => !(p.preorder && p.stock === 0));

const og = ({ title, desc, image, url, canonical = url, type = "website", price }) => `<!--og-->
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${esc(canonical)}">
<meta property="og:site_name" content="${esc(shop)}">
<meta property="og:type" content="${type}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${esc(url)}">
${image && image.endsWith("assets/share-cover.jpg") ? `<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n` : ""}${image ? `<meta property="og:image" content="${esc(image)}">\n<meta name="twitter:image" content="${esc(image)}">` : ""}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}">
${price ? `<meta property="product:price:amount" content="${(price / 100).toFixed(2)}">\n<meta property="product:price:currency" content="USD">` : ""}
<!--/og-->`;

// A tiny page that shows a preview to link-preview bots and instantly sends people to the real page.
// Its canonical tag points Google at the real page, so only that one gets indexed.
const stub = (meta, target) => { meta = { ...meta, canonical: site + target.replace(/^\.\.\//, "") }; return `<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(meta.title)}</title>
${og(meta)}
<meta http-equiv="refresh" content="0; url=${esc(target)}">
<script>location.replace(${JSON.stringify(target)})</script>
</head><body><p><a href="${esc(target)}">${esc(meta.title)}</a></p></body></html>
`; };

const written = new Set();
const write = (rel, content) => {
  const f = path.join(ROOT, rel);
  fs.mkdirSync(path.dirname(f), { recursive: true });
  if (!fs.existsSync(f) || fs.readFileSync(f, "utf8") !== content) fs.writeFileSync(f, content);
  written.add(rel);
};

// Product, pattern & category preview pages
for (const p of products) {
  const img = abs([p.image_url, ...(p.images || [])].find(Boolean)) || defaultImage;
  const status = p.drop_at && new Date(p.drop_at) > new Date() ? "Dropping soon · " : p.stock === 0 ? "Sold out · " : "";
  write(`p/${p.id}.html`, stub({ title: `${p.name} – ${money(p.price_cents)} | ${shop}`, desc: status + (plain(p.description) || `Handmade by ${shop}`),
    image: img, url: site + `p/${p.id}.html`, type: "product", price: p.price_cents }, `../product.html?id=${p.id}`));
}
for (const p of patterns) {
  write(`pt/${p.slug}.html`, stub({ title: `${p.title} – free crochet pattern | ${shop}`, desc: p.summary || plain(p.body),
    image: abs(p.cover_image_url) || defaultImage, url: site + `pt/${p.slug}.html`, type: "article" }, `../pattern.html?p=${encodeURIComponent(p.slug)}`));
}
for (const c of categories) {
  write(`c/${c.slug}.html`, stub({ title: `${c.name} | ${shop}`, desc: c.description || tagline, image: abs(c.image_url) || defaultImage,
    url: site + `c/${c.slug}.html` }, `../category.html?c=${encodeURIComponent(c.slug)}`));
}
// Remove preview pages for things that were deleted
for (const dir of ["p", "pt", "c"]) {
  const d = path.join(ROOT, dir);
  if (fs.existsSync(d)) for (const f of fs.readdirSync(d)) if (!written.has(`${dir}/${f}`)) fs.unlinkSync(path.join(d, f));
}

// Previews for the main pages
const main = {
  "index.html": [shop, tagline],
  "patterns.html": [`Free crochet patterns | ${shop}`, "Free crochet patterns with step-by-step photos."],
  "shop.html": [`Shop All | ${shop}`, "Handmade crochet plushies, pipe cleaner flowers, polymer clay and crochet patterns."],
  "custom.html": [`Custom orders | ${shop}`, "Request a custom crochet plushie, flower bouquet or polymer clay piece."],
  "contact.html": [`Contact | ${shop}`, `Questions about an order or a custom piece? Get in touch with ${shop}.`],
  "faq.html": [`FAQ | ${shop}`, "Pickup, shipping, payments and custom orders, all answered."],
  "reviews.html": [`Reviews | ${shop}`, "What customers say about their handmade crochet, flowers and keychains."],
  "markets.html": [`Markets | ${shop}`, `Where to find ${shop} at upcoming craft markets and pop-ups.`],
};
for (const [file, [title, desc]] of Object.entries(main)) {
  const f = path.join(ROOT, file);
  let html = fs.readFileSync(f, "utf8");
  let block = og({ title, desc, image: defaultImage, url: site + (file === "index.html" ? "" : file) });
  if (file === "index.html") {
    // Tells Google the shop's name (also as "Hooked by Celeste", with spaces) and its social accounts,
    // so a search for the business name finds this site.
    const ld = {
      "@context": "https://schema.org",
      "@graph": [
        { "@type": "WebSite", "@id": site + "#website", url: site, name: shop, alternateName: ["Hooked by Celeste", "Hooked By Celeste Crochet"] },
        { "@type": "Organization", "@id": site + "#org", url: site, name: shop, alternateName: "Hooked by Celeste",
          logo: abs("assets/icon/apple-touch.png"), description: tagline,
          sameAs: ["https://www.instagram.com/hookedbyceleste/", "https://www.tiktok.com/@hookedbyceleste"],
          // Store-wide return policy for Google Shopping (matches Shop Policies: handmade, all sales final).
          hasMerchantReturnPolicy: { "@type": "MerchantReturnPolicy", applicableCountry: "US",
            returnPolicyCategory: "https://schema.org/MerchantReturnNotPermitted", merchantReturnLink: site + "page.html?p=shop-policies" } },
      ],
    };
    block = block.replace("<!--/og-->", `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>\n<!--/og-->`);
    html = html.replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(shop)}</title>`);
  }
  html = /<!--og-->[\s\S]*?<!--\/og-->/.test(html) ? html.replace(/<!--og-->[\s\S]*?<!--\/og-->/, block) : html.replace("</head>", block + "\n</head>");
  fs.writeFileSync(f, html);
}

// Google: sitemap + robots
const urls = [
  ...["", "shop.html", "patterns.html", "markets.html", "custom.html", "contact.html", "faq.html", "reviews.html", "page.html?p=about"].map((u) => site + u),
  ...categories.map((c) => site + `category.html?c=${encodeURIComponent(c.slug)}`),
  ...products.map((p) => site + `product.html?id=${p.id}`),
  ...patterns.map((p) => site + `pattern.html?p=${encodeURIComponent(p.slug)}`),
  ...pages.filter((p) => p.slug !== "about").map((p) => site + `page.html?p=${encodeURIComponent(p.slug)}`),
];
write("sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map((u) => `  <url><loc>${esc(u)}</loc></url>`).join("\n")}
</urlset>
`);
write("robots.txt", `User-agent: *\nAllow: /\nDisallow: /admin.html\nDisallow: /cart.html\nDisallow: /account.html\n\nSitemap: ${site}sitemap.xml\n`);

// Exchange rates for the header's currency picker (prices are estimates; customers pay in USD).
// Free rates from ExchangeRate-API (open.er-api.com, no key needed). If it's down, the old file is kept.
const CURRENCIES = ["CAD", "EUR", "GBP", "AUD", "NZD", "JPY", "KRW", "MXN", "PHP", "SGD"];
try {
  const r = await fetch("https://open.er-api.com/v6/latest/USD");
  const data = await r.json();
  if (data?.result !== "success") throw new Error(data?.["error-type"] || "bad response");
  const rates = Object.fromEntries(CURRENCIES.filter((c) => data.rates?.[c] > 0).map((c) => [c, data.rates[c]]));
  const file = path.join(ROOT, "assets/rates.json");
  const old = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : null;
  // Only rewrite when a rate moved by 0.5% or more, so the site isn't republished for tiny changes.
  const moved = !old?.rates || CURRENCIES.some((c) => rates[c] && Math.abs(rates[c] / (old.rates[c] || 1) - 1) >= 0.005);
  if (moved) fs.writeFileSync(file, JSON.stringify({ base: "USD", updated: data.time_last_update_utc, source: "https://www.exchangerate-api.com", rates }, null, 1) + "\n");
} catch (e) { console.warn("Exchange rates not updated:", e.message); }
console.log(`Built ${products.length} product, ${patterns.length} pattern, ${categories.length} category previews; ${urls.length} sitemap URLs. Site: ${site}`);
