// Emails a customer an update about their order (started, finished or ready for pickup, shipped).
// Called only from the dashboard. The caller must be logged in as the shop owner (is_admin),
// and the email always goes to the address saved on that order, never to one sent by the caller.
// Optional photos (up to 4): only pictures uploaded from the dashboard to this shop's own storage are allowed in the email.
// Uses the same secrets as notify: RESEND_API_KEY, FROM_EMAIL, OWNER_EMAIL.
import { createClient } from "jsr:@supabase/supabase-js@2";

const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "content-type, apikey, authorization, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const reply = (body: unknown, status = 200) => Response.json(body, { status, headers: CORS });
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  try {
    const url = Deno.env.get("SUPABASE_URL")!;
    const caller = createClient(url, Deno.env.get("SUPABASE_ANON_KEY")!, { global: { headers: { Authorization: req.headers.get("Authorization") || "" } } });
    const { data: admin } = await caller.rpc("is_admin");
    if (admin !== true) return reply({ error: "Please log in to your dashboard again." }, 403);

    const { order_id, subject, message, photos } = await req.json();
    const pics: string[] = Array.isArray(photos) ? photos.map(String) : [];
    const ours = `${url}/storage/v1/object/public/images/updates/`;
    if (pics.length > 4 || pics.some((p) => !p.startsWith(ours) || !/^[\w-]+\.jpg$/.test(p.slice(ours.length)))) return reply({ error: "Those photos couldn't be added." }, 400);
    const text = String(message || "").trim(), subj = String(subject || "").replace(/[\r\n]+/g, " ").trim();
    if (!order_id || !text || !subj || text.length > 5000 || subj.length > 200) return reply({ error: "The message is empty or too long." }, 400);
    const KEY = Deno.env.get("RESEND_API_KEY"), FROM = Deno.env.get("FROM_EMAIL");
    if (!KEY || !FROM) return reply({ error: "Customer emails aren't set up." }, 500);

    const db = createClient(url, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
    const { data: o } = await db.from("orders").select("email, order_number").eq("id", order_id).maybeSingle();
    if (!o?.email) return reply({ error: "This order has no email address." }, 400);
    const { data: s } = await db.from("settings").select("shop_name, color_primary").limit(1).maybeSingle();

    const color = esc(s?.color_primary || "#d9668b");
    const body = esc(text).replace(/https?:\/\/[^\s<]+/g, (u) => `<a href="${u}" style="color:${color}">${u}</a>`);
    const html = `<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#333;font-size:16px;line-height:1.5">
      <h2 style="color:${color}">${esc(s?.shop_name || "")}</h2><p style="white-space:pre-wrap">${body}</p>
      ${pics.map((p) => `<img src="${esc(p)}" alt="Photo of your order" width="512" style="display:block;width:100%;height:auto;border:0;border-radius:16px;margin:0 0 12px">`).join("")}</div>`;
    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${KEY}`, "Content-Type": "application/json" },
      body: JSON.stringify({ from: FROM, to: [o.email], subject: subj, html, text: [text, ...pics].join("\n\n"), reply_to: Deno.env.get("OWNER_EMAIL") || undefined }),
    });
    if (!res.ok) { console.error("Resend error", res.status, await res.text()); return reply({ error: "The email didn't send. Nothing was changed." }, 502); }
    return reply({ ok: true });
  } catch (e) {
    console.error(e);
    return reply({ error: "The email didn't send. Nothing was changed." }, 500);
  }
});
