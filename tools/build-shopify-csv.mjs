// Product file for Shopify (Agentic plan / Shop app): shopify/shop-app-products.csv
// First batch = no character lookalikes, and only items whose choices Shopify can take (no "type your text" boxes).
// Everything imports as a DRAFT, so nothing sells until it is set to Active in Shopify.
// Run by hand: node tools/build-shopify-csv.mjs   (add a product: put the first 8 characters of its id in PICKS)
import fs from "node:fs";
import path from "node:path";

const SUPA = "https://vujfyzsbuagarlhtyebs.supabase.co";
const KEY = "sb_publishable_9tjaNtaNfIcESjOgGWHu8g_75dS1L4R"; // public key; database rules control access
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const SITE = "https://hookedbyceleste.com/";
const PICKS = ["1144715f", "fe31f404", "ff4dce13", "0869017b", "cfb824a6", "6f69278d"];
const MADE = "📦 Made to order: please allow up to 2 weeks for your order to be made and shipped.";
// Same weights the website's live USPS rates use (5 oz / 16 oz).
const GRAMS = { small: 142, plush: 454, bouquet: 454 };
// These only work with the website's notes box, so they are left out here.
const SKIP_OPTION = /handwritten note/i;
const SKIP_VALUE = /^mixed/i;
const SKIP_LINE = /mixed colors|handwritten note|checkout|up to 15 words|^- Example:|message for requests/i;

const r = await fetch(`${SUPA}/rest/v1/products?active=eq.true&select=id,name,description,price_cents,stock,options,image_url,images,ship_box,categories(name)`, { headers: { apikey: KEY } });
if (!r.ok) throw new Error(`products: ${r.status} ${await r.text()}`);
const all = await r.json();
const abs = (u) => /^https?:\/\//.test(u) ? u : SITE + u.replace(/^\//, "");
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const html = (d) => {
  const lines = d.replace(", set in a white shadow box frame with a handwritten note.", ", set in a white shadow box frame.").replace(/\[(\d+)\]/g, "$1").split("\n").map((s) => s.trim()).filter((s) => !SKIP_LINE.test(s));
  const out = [];
  let list = [];
  const flush = () => {
    if (list.length) out.push(`<ul>${list.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>`);
    list = [];
  };
  for (const l of [...lines, "", MADE]) {
    if (/^[-•] /.test(l)) list.push(l.slice(2));
    else { flush(); if (l) out.push(`<p>${esc(l)}</p>`); }
  }
  flush();
  return out.join("");
};

const H = ["Title", "URL handle", "Description", "Vendor", "Type", "Tags", "Published on online store", "Status", "SKU",
  "Option1 name", "Option1 value", "Option2 name", "Option2 value", "Price", "Charge tax", "Inventory tracker",
  "Inventory quantity", "Continue selling when out of stock", "Weight value (grams)", "Weight unit for display",
  "Requires shipping", "Fulfillment service", "Product image URL", "Image position", "Image alt text", "Gift card"];
const rows = [];
for (const id of PICKS) {
  const p = all.find((q) => q.id.startsWith(id));
  if (!p) throw new Error(`product ${id} is not active`);
  if (p.stock === 0) { console.log(`skipped (sold out): ${p.name}`); continue; }
  const opts = (p.options || []).filter((o) => !SKIP_OPTION.test(o.name));
  if (opts.some((o) => o.type === "text" && o.required)) throw new Error(`${p.name} needs a text box`);
  const ch = opts.filter((o) => o.values?.length).map((o) => ({ name: o.name, values: o.values.filter((v) => !SKIP_VALUE.test(v.label)) }));
  if (ch.length > 2) throw new Error(`${p.name}: more than 2 choices`);
  let vars = [[]];
  for (const o of ch) vars = vars.flatMap((v) => o.values.map((x) => [...v, x]));
  const handle = p.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const imgs = [...new Set([p.image_url, ...(p.images || [])].filter(Boolean).map(abs))];
  for (let i = 0; i < Math.max(vars.length, imgs.length); i++) {
    const o = { "URL handle": handle };
    if (i === 0) Object.assign(o, {
      Title: p.name, Description: html(p.description || ""), Vendor: "hookedbyceleste",
      Type: p.categories?.name || "Handmade", Tags: "handmade, made to order",
      "Published on online store": "TRUE", Status: "Draft", "Gift card": "FALSE",
    });
    const v = vars[i];
    if (v) {
      Object.assign(o, {
        SKU: `${id}-${i + 1}`,
        "Option1 name": i ? "" : ch[0]?.name || "Title", "Option1 value": v[0]?.label || "Default Title",
        "Option2 name": i ? "" : ch[1]?.name || "", "Option2 value": v[1]?.label || "",
        Price: ((p.price_cents + v.reduce((s, x) => s + (x.price_delta_cents || 0), 0)) / 100).toFixed(2),
        "Charge tax": "TRUE", "Continue selling when out of stock": "DENY",
        "Weight value (grams)": GRAMS[p.ship_box] || GRAMS.small, "Weight unit for display": "oz",
        "Requires shipping": "TRUE", "Fulfillment service": "manual",
      });
      // Blank tracker = always available (made to order). A counted item would need its stock split across choices.
      if (p.stock != null) {
        if (vars.length > 1) throw new Error(`${p.name}: has a stock count and choices`);
        Object.assign(o, { "Inventory tracker": "shopify", "Inventory quantity": p.stock });
      }
    }
    if (imgs[i]) Object.assign(o, { "Product image URL": imgs[i], "Image position": i + 1, "Image alt text": p.name });
    rows.push(o);
  }
  console.log(`${p.name}: $${p.price_cents / 100}, ${vars.length} variant(s), ${imgs.length} photo(s)`);
}
const q = (s) => { s = String(s ?? ""); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
fs.mkdirSync(path.join(ROOT, "shopify"), { recursive: true });
fs.writeFileSync(path.join(ROOT, "shopify/shop-app-products.csv"),
  [H, ...rows.map((o) => H.map((h) => o[h]))].map((a) => a.map(q).join(",")).join("\n") + "\n");
