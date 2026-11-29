// Saves a copy of the shop's PUBLIC content (what any visitor can already see) to backups/content.json,
// so a deleted product, page or setting can be put back. Runs with the link-preview job every few hours
// (.github/workflows/seo.yml); GitHub keeps every version, so older copies stay in the history.
// Private data (orders, customers, waitlist, payment details, hidden items) is NOT included, because this
// repository is public. For a full private backup, use Admin → Payment & pickup → "Download full backup".
// Safe to run by hand: node tools/backup-content.mjs
import fs from "node:fs";
import path from "node:path";

const SUPA = "https://vujfyzsbuagarlhtyebs.supabase.co";
const KEY = "sb_publishable_9tjaNtaNfIcESjOgGWHu8g_75dS1L4R"; // public key; database rules control access
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const TABLES = ["settings", "categories", "products", "pages", "patterns", "faqs", "reviews", "gallery", "events"];

const get = async (table) => {
  const r = await fetch(`${SUPA}/rest/v1/${table}?select=*`, { headers: { apikey: KEY } });
  if (!r.ok) throw new Error(`${table}: ${r.status} ${await r.text()}`);
  return r.json();
};
const sortRows = (rows) => rows.sort((a, b) => String(a.id).localeCompare(String(b.id)));

const data = {};
for (const t of TABLES) data[t] = sortRows(await get(t));
const out = path.join(ROOT, "backups/content.json");
fs.mkdirSync(path.dirname(out), { recursive: true });
const json = JSON.stringify({ note: "Public shop content only. See tools/backup-content.mjs.", tables: data }, null, 1) + "\n";
const old = fs.existsSync(out) ? fs.readFileSync(out, "utf8") : "";
if (json !== old) fs.writeFileSync(out, json);
console.log(`Backup: ${TABLES.map((t) => `${data[t].length} ${t}`).join(", ")}${json === old ? " (no changes)" : ""}`);
