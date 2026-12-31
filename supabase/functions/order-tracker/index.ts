// The live order tracker picture inside customer emails.
// GET /order-tracker?o=<order id> answers with the animated picture for that order's status right now,
// so an email the customer already has shows the new step when they open it again.
// No login (email apps can't log in): the order id is a long random id, and the picture shows only the step.
// Pictures: assets/tracker/*.gif on the website, made by tools/order-tracker/make.js.
//
// POST sends the owner's one test email. It only works for the pretend order #9999, only to the
// owner's own address, and only once each time that order's admin note is set to "send tracker test".
import { createClient } from "jsr:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const SITE = "https://hookedbyceleste.com/";
const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const cache = new Map<string, Uint8Array>();

async function picture(name: string) {
  if (!cache.has(name)) {
    const r = await fetch(`${SITE}assets/tracker/${name}.gif`);
    if (!r.ok) throw new Error(`picture ${name}: ${r.status}`);
    cache.set(name, new Uint8Array(await r.arrayBuffer()));
  }
  return cache.get(name)!;
}
function pictureName(o: { status: string; fulfillment: string } | null) {
  if (!o || o.fulfillment === "digital") return "unknown";
  if (o.status === "cancelled") return "cancelled";
  const ship = o.fulfillment === "shipping";
  const status = ["shipped", "picked_up"].includes(o.status) ? (ship ? "shipped" : "picked_up") : o.status;
  return ["new", "in_progress", "ready", "shipped", "picked_up"].includes(status) ? `${ship ? "shipping" : "pickup"}-${status}` : "unknown";
}

Deno.serve(async (req) => {
  try {
    if (req.method === "POST") return await sendTest();
    const id = new URL(req.url).searchParams.get("o") || "";
    let o = null;
    if (UUID.test(id)) {
      const { data, error } = await db.from("orders").select("status, fulfillment").eq("id", id).maybeSingle();
      if (error) throw error;
      o = data;
    }
    return new Response(await picture(pictureName(o)), { headers: {
      "Content-Type": "image/gif",
      // Ask email apps to fetch it again every time instead of keeping an old copy.
      "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0", "Pragma": "no-cache", "Expires": "0",
    } });
  } catch (e) {
    console.error(e);
    return new Response("Not available", { status: 503, headers: { "Cache-Control": "no-store" } });
  }
});

async function sendTest() {
  const { data: o } = await db.from("orders").update({ admin_notes: "TEST order for the email tracker. Safe to delete." })
    .eq("order_number", 9999).eq("email", "celeste.bloop@gmail.com").eq("admin_notes", "send tracker test").select("id, order_number").maybeSingle();
  if (!o) return Response.json({ skipped: true });
  const img = `${Deno.env.get("SUPABASE_URL")}/functions/v1/order-tracker?o=${o.id}`, link = `${SITE}order.html?n=${o.order_number}`;
  const html = `<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#5b4463"><div style="background:#fff6fa;border-radius:20px;padding:24px">
    <h2 style="color:#e27aa8;margin-top:0">hookedbyceleste</h2>
    <p>Hi Celeste, thank you for your order! 💕</p>
    <p style="text-align:center;font-size:26px;font-weight:bold;color:#c9558a;margin:18px 0 10px">Order #${o.order_number}</p>
    <a href="${link}"><img src="${img}" width="512" alt="Tap to see where your order is" style="display:block;width:100%;height:auto;border:0;border-radius:16px"></a>
    <p style="text-align:center;margin:16px 0"><a href="${link}" style="display:inline-block;background:#c9558a;color:#fff;font-weight:bold;text-decoration:none;padding:12px 24px;border-radius:999px">See my order live</a></p>
    <p style="text-align:center;font-size:15px;margin:0 0 16px">It will ask for your order number, <b>#${o.order_number}</b>, and this email address.</p>
    <p style="font-size:14px">Keep this email! Open it again anytime to see where your order is. If the picture looks out of date, tap the button.</p>
    <table style="width:100%;border-collapse:collapse;font-size:15px"><tr><td><b>1 ×</b> Test plushie</td><td style="text-align:right">$0.00</td></tr></table>
    <p>Just reply to this email if you have questions!</p></div></div>`;
  const r = await fetch("https://api.resend.com/emails", { method: "POST",
    headers: { Authorization: `Bearer ${Deno.env.get("RESEND_API_KEY")}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: Deno.env.get("FROM_EMAIL"), to: ["celeste.bloop@gmail.com"], subject: "TEST: Your order #9999 from hookedbyceleste", html, reply_to: Deno.env.get("OWNER_EMAIL") }) });
  if (!r.ok) console.error("Resend error", r.status, await r.text());
  return Response.json({ sent: r.ok });
}
