// Google Merchant Center product feed: google-products.xml (RSS 2.0 with g: fields).
// Add it ONCE in Merchant Center → Products → Add products → "Add products from a file" → "Enter a link to your file",
// https://hookedbyceleste.com/google-products.xml, fetched daily. New/changed products then update by themselves.
// Runs with the SEO workflow (.github/workflows/seo.yml). Safe to run by hand: node tools/build-feed.mjs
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
const x = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" }[c]))
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, "");
// Plain text for Google: strip markdown and emoji-only clutter, keep sentences.
const plain = (md, n) => String(md || "").replace(/!\[[^\]]*\]\([^)]*\)/g, " ").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
  .replace(/[#*_>`~|]/g, " ").replace(/\s+/g, " ").trim().slice(0, n);

const [settings] = await get("settings?id=eq.1&select=shop_name,site_url");
const site = (settings.site_url || "https://hookedbyceleste.com/").replace(/\/?$/, "/");
const abs = (u) => !u ? "" : /^https?:\/\//.test(u) ? u : site + u.replace(/^\//, "");
const brand = settings.shop_name || "hookedbyceleste";
const products = (await get("products?active=eq.true&select=id,name,description,price_cents,image_url,images,stock,preorder,digital,allow_shipping,ship_box,external_url,categories(name)"))
  // Pre-orders are friends'/Facebook orders (often with a buyer's name), and character names get flagged
  // for trademark, so neither goes to Google Shopping. They stay on the website as they are.
  .filter((p) => !p.preorder && !/pok[eé]mon/i.test(p.name) && !p.external_url && p.image_url);

// Shipping weight by box (same boxes the live USPS rates use; see ship-rates).
const WEIGHT = { small: "5 oz", plush: "16 oz", bouquet: "16 oz" };
// Color: the color word in the product name; "Multicolor" if none (descriptions mention props, like a red gift box).
const COLORS = ["pink", "purple", "lavender", "blue", "green", "yellow", "orange", "red", "brown", "white", "black", "gray", "grey", "cream", "beige", "gold"];
const colorOf = (p) => {
  for (const t of [p.name]) {
    const m = String(t || "").toLowerCase().match(new RegExp(`\\b(${COLORS.join("|")})\\b`));
    if (m) return m[1] === "grey" ? "Gray" : m[1][0].toUpperCase() + m[1].slice(1);
  }
  return "Multicolor";
};
const inThreeWeeks = new Date(Date.now() + 21 * 864e5).toISOString().slice(0, 10) + "T12:00-05:00";

const items = products.map((p) => {
  const imgs = [p.image_url, ...(p.images || [])].filter(Boolean).map(abs);
  const avail = p.stock === 0 ? "out_of_stock" : p.preorder ? "preorder" : "in_stock";
  const cat = p.categories?.name || (p.digital ? "Digital downloads" : "Handmade");
  const desc = plain(p.description, 4900) || `${p.name}. Handmade by ${brand}.`;
  const f = [
    ["g:id", p.id.slice(0, 8)],
    ["g:title", plain(p.name, 150)],
    ["g:description", desc],
    ["g:link", `${site}product.html?id=${p.id}`],
    ["g:image_link", imgs[0]],
    ...imgs.slice(1, 11).map((u) => ["g:additional_image_link", u]),
    ["g:availability", avail],
    ...(avail === "preorder" ? [["g:availability_date", inThreeWeeks]] : []),
    ["g:price", ((p.price_cents || 0) / 100).toFixed(2) + " USD"],
    ["g:condition", "new"],
    ["g:brand", brand],
    ["g:identifier_exists", "no"], // handmade: no barcode (GTIN) or maker part number
    ["g:product_type", cat],
    ["g:color", colorOf(p)],
    ["g:custom_label_0", cat],
  ];
  if (p.digital) f.push(["g:shipping", null]); // free, nothing ships (filled below)
  else f.push(["g:shipping_weight", WEIGHT[p.ship_box] || WEIGHT.small]);
  const body = f.map(([k, v]) => k === "g:shipping"
    ? "      <g:shipping><g:country>US</g:country><g:price>0.00 USD</g:price></g:shipping>"
    : `      <${k}>${x(v)}</${k}>`).join("\n");
  return `    <item>\n${body}\n    </item>`;
});

const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">
  <channel>
    <title>${x(brand)}</title>
    <link>${x(site)}</link>
    <description>${x(brand)} handmade products</description>
${items.join("\n")}
  </channel>
</rss>
`;
fs.writeFileSync(path.join(ROOT, "google-products.xml"), xml);
console.log(`google-products.xml: ${items.length} products`);
