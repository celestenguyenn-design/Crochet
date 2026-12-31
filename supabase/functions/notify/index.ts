// Sends email alerts for new orders and custom requests (via Resend).
// Called by a database trigger. Each order/request is emailed at most once
// (tracked by the notified_at column), so calling it again does nothing.
//
// Secrets (Supabase dashboard → Edge Functions → Secrets):
//   RESEND_API_KEY  – from resend.com (required)
//   OWNER_EMAIL     – where YOU get new-order alerts (required)
//   FROM_EMAIL      – e.g. "hookedbyceleste <orders@hookedbyceleste.com>" once your
//                     domain is verified in Resend. Until set, only you get emails
//                     (customer confirmations need a verified domain).
//
// Also sends Seller app push notifications to the phones the owner turned them on for
// (push_subscriptions table). The push keys are created here on first use and kept in the
// admin-only private_settings table, so they never leave the server.
//
// Paid card orders also get the owner's thank-you note (settings.thank_you_note) and, when paid
// in full, the past-customers-only code (private_settings.thank_you_code) in their email.
//
// Customer order emails show the order number in big letters and a live tracker picture that
// changes when the owner updates the order (see the order-tracker function).
import { createClient } from "jsr:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const RESEND_API_KEY = Deno.env.get("RESEND_API_KEY");
const OWNER_EMAIL = Deno.env.get("OWNER_EMAIL");
const FROM_EMAIL = Deno.env.get("FROM_EMAIL");
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "content-type, apikey, authorization, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS" };

const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const money = (c: number) => "$" + (c / 100).toFixed(2);
const first = (name: unknown) => String(name || "someone").trim().split(/\s+/)[0].slice(0, 30); // first name only, for short notifications

async function send(to: string, subject: string, html: string, replyTo?: string) {
  if (!RESEND_API_KEY || !to) return false; // email not set up: phone notifications still go out
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM_EMAIL || "Shop alerts <onboarding@resend.dev>", to: [to], subject, html, reply_to: replyTo }),
  });
  if (!res.ok) console.error("Resend error", res.status, await res.text());
  return res.ok;
}

// ---------- Seller app push notifications ----------
const b64u = (u: Uint8Array) => btoa(String.fromCharCode(...u)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = (t: string) => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), (c) => c.charCodeAt(0));
async function vapidKeys() {
  const read = async () => (await db.from("private_settings").select("vapid_public, vapid_private").eq("id", 1).maybeSingle()).data;
  const have = await read();
  if (have?.vapid_public && have?.vapid_private) return have;
  const k = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const jwk: any = await crypto.subtle.exportKey("jwk", k.privateKey);
  const pub = new Uint8Array([4, ...unb64u(jwk.x), ...unb64u(jwk.y)]);
  await db.from("private_settings").update({ vapid_public: b64u(pub), vapid_private: jwk.d }).eq("id", 1).eq("vapid_public", "");
  return await read(); // if two calls raced, both use whichever key was saved first
}
// Never lets a notification problem break the emails: errors are logged and skipped.
async function push(kind: string, msg: { title: string; body: string; url?: string; tag?: string }, s: any) {
  try { return await pushNow(kind, msg, s); } catch (e) { console.error("push error", e); return { sent: 0, devices: 0, error: String(e) }; }
}
async function pushNow(kind: string, msg: { title: string; body: string; url?: string; tag?: string }, s: any) {
  const q = db.from("push_subscriptions").select("*");
  const { data: subs } = kind === "test" ? await q : await q.contains("kinds", [kind]);
  if (!subs?.length) return { sent: 0, devices: 0 };
  const v: any = await vapidKeys();
  const webpush = (await import("npm:web-push@3.6.7")).default; // loaded only when a phone is subscribed
  webpush.setVapidDetails(String(s?.site_url || "https://hookedbyceleste.com/"), v.vapid_public, v.vapid_private);
  let sent = 0;
  await Promise.all(subs.map(async (sub: any) => {
    try { await webpush.sendNotification({ endpoint: sub.endpoint, keys: sub.keys }, JSON.stringify(msg), { TTL: 86400, urgency: "high" }); sent++; }
    catch (e: any) {
      if (e?.statusCode === 404 || e?.statusCode === 410) await db.from("push_subscriptions").delete().eq("id", sub.id); // phone unsubscribed
      else console.error("push failed", e?.statusCode, e?.body || e);
    }
  }));
  return { sent, devices: subs.length };
}
// The Seller app setup and test buttons only work for the signed-in shop owner.
async function isAdmin(req: Request) {
  const token = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!token) return false;
  const { data } = await db.auth.getUser(token);
  if (!data?.user) return false;
  const { data: a } = await db.from("admins").select("user_id").eq("user_id", data.user.id).maybeSingle();
  return !!a;
}

const wrap = (s: any, body: string) => `<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:${esc(s.color_text)}">
  <div style="background:${esc(s.color_background)};border-radius:20px;padding:24px">
  <h2 style="color:${esc(s.color_primary)};margin-top:0">${esc(s.shop_name)}</h2>${body}</div></div>`;

Deno.serve(async (req) => {
  try {
    if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
    const { type, id, samples } = await req.json();
    const { data: s } = await db.from("settings").select("*").eq("id", 1).single();

    // Seller app: give the dashboard the public push key / send a test notification (owner only)
    if (type === "vapid" || type === "test") {
      if (!(await isAdmin(req))) return Response.json({ error: "not allowed" }, { status: 403, headers: CORS });
      if (type === "vapid") return Response.json({ public_key: (await vapidKeys() as any).vapid_public }, { headers: CORS });
      if (samples) { // one made-up example of each kind, so the owner can see how they look
        const list = [
          { title: "🧶 New order from Jenny for $45.00!", body: "" },
          { title: "✨ New custom request from Jenny", body: "" },
          { title: "📝 Jenny joined your waitlist", body: "" },
          { title: "💌 New message from Jenny", body: "" },
        ];
        let sent = 0;
        for (const [i, m] of list.entries()) { sent += (await push("test", { ...m, url: "admin.html", tag: `sample-${i}` }, s)).sent ? 1 : 0; await new Promise((r) => setTimeout(r, 1500)); }
        return Response.json({ sent }, { headers: CORS });
      }
      const r = await push("test", { title: "🧶 Your seller app is working!", body: "", url: "admin.html", tag: "test" }, s);
      return Response.json(r, { headers: CORS });
    }

    if (type === "order") {
      // Card orders: wait until Stripe says it's paid (a second trigger calls this again then),
      // so an abandoned card checkout never sends a "new order" alert.
      const { data: pre } = await db.from("orders").select("payment_method, payment_status").eq("id", id).maybeSingle();
      if (pre?.payment_method === "card" && pre.payment_status === "unpaid") return Response.json({ skipped: "waiting for card payment" });
      // Claim the order atomically so it's only ever emailed once.
      const { data: o } = await db.from("orders").update({ notified_at: new Date().toISOString() })
        .eq("id", id).is("notified_at", null).select("*, order_items(*)").maybeSingle();
      if (!o) return Response.json({ skipped: "already notified" });
      const pm = { zelle: "Zelle", venmo: "Venmo", paypal: "PayPal", pickup: "Pay at pickup", card: "card (it marks itself paid when it goes through)" }[o.payment_method as string];
      const ship = o.fulfillment === "shipping";
      const paidCard = o.payment_method === "card" && o.payment_status !== "unpaid";
      const td = "padding:4px 0", tr = (l: string, v: string, b = false) =>
        `<tr><td style="${td}${b ? ";font-weight:bold;border-top:1px solid #ddd" : ""}">${l}</td><td style="${td};text-align:right${b ? ";font-weight:bold;border-top:1px solid #ddd" : ""}">${v}</td></tr>`;
      const items = o.order_items.map((i: any) => tr(`<b>${i.quantity} ×</b> ${esc(i.name)}`, money(i.price_cents * i.quantity))).join("");
      const rest = o.total_cents - (o.deposit_cents || 0);
      const moneyTable = `<table style="width:100%;border-collapse:collapse;font-size:15px">${items}
        <tr><td colspan="2" style="height:8px"></td></tr>
        ${tr("Subtotal", money(o.subtotal_cents ?? o.total_cents))}
        ${o.discount_cents ? tr(`Discount (${esc(o.discount_code)})`, "−" + money(o.discount_cents)) : ""}
        ${ship ? tr("Shipping", o.shipping_cents ? money(o.shipping_cents) : "Free") : ""}
        ${o.tax_cents ? tr("NY sales tax", money(o.tax_cents)) : ""}
        ${tr("Total", money(o.total_cents), true)}
        ${o.deposit_cents && rest > 0 ? tr(`Deposit due now`, money(o.deposit_cents)) + tr(ship ? "Rest, before shipping" : "Rest, at pickup", money(rest)) : ""}</table>`;
      const a = o.ship_address;
      const addr = ship && a ? `<p><b>📦 Ship to:</b><br>${[a.name, a.line1, a.line2, `${a.city}, ${a.state} ${a.zip}`].filter(Boolean).map(esc).join("<br>")}</p>` : o.fulfillment === "digital" ? `<p><b>📄 Digital pattern.</b> Mark the order <b>Paid in full</b> to unlock their download.</p>` : `<p><b>📍 Local pickup</b></p>`;

      await send(OWNER_EMAIL!, `${paidCard ? "💳 New paid order" : "🧶 New order"} #${o.order_number} · ${money(o.total_cents)}${ship ? " (ship)" : o.fulfillment === "digital" ? " (pattern)" : " (pickup)"}`, wrap(s, `
        <p><b>${esc(o.customer_name)}</b> placed order <b>#${o.order_number}</b>.</p>
        ${moneyTable}
        ${paidCard ? `<p style="background:#dff5e3;color:#1e6b34;padding:8px 12px;border-radius:10px;font-weight:bold">💳 Paid ${money(o.amount_paid_cents || 0)} by card${o.payment_status === "paid" ? " (paid in full)" : " (deposit)"}.</p>`
          : `<p style="background:#fde0e0;color:#a32020;padding:8px 12px;border-radius:10px;font-weight:bold">Nothing paid yet. ${o.deposit_cents && rest > 0 ? `Waiting for ${money(o.deposit_cents)} deposit` : `Waiting for ${money(o.total_cents)}`} by ${pm}</p>`}
        ${addr}
        <p>Email: ${esc(o.email)}${o.phone ? `<br>Phone: ${esc(o.phone)}` : ""}</p>
        ${o.customer_notes ? `<p><i>Note:</i> ${esc(o.customer_notes)}</p>` : ""}`), o.email);
      await push("order", { title: paidCard ? `💳 New paid order from ${first(o.customer_name)} for ${money(o.total_cents)}!` : `🧶 New order from ${first(o.customer_name)} for ${money(o.total_cents)}!`, body: "", url: "admin.html", tag: `order-${o.order_number}` }, s);

      if (FROM_EMAIL) {
        const orderLink = String(s.site_url || "").replace(/\/?$/, "/") + `order.html?n=${o.order_number}`;
        const due = o.deposit_cents || o.total_cents, what = o.deposit_cents && rest > 0 ? "deposit" : "payment";
        // Payment handles live in the admin-only private_settings table (not public).
        const { data: ps } = await db.from("private_settings").select("zelle_handle, venmo_handle, paypal_email, thank_you_code").eq("id", 1).maybeSingle();
        const h: any = ps || {};
        let pay = `You'll pay <b>${money(o.total_cents)}</b> at pickup.`;
        if (o.payment_method === "zelle") pay = `Please send your <b>${money(due)} ${what}</b> by Zelle to <b>${esc(h.zelle_handle)}</b> with <b>Order #${o.order_number}</b> in the memo.`;
        if (o.payment_method === "paypal") pay = `Please send your <b>${money(due)} ${what}</b> by PayPal to <b>${esc(h.paypal_email)}</b> with <b>Order #${o.order_number}</b> in the note.`;
        if (paidCard) pay = `Your card payment of <b>${money(o.amount_paid_cents || 0)}</b> went through. Thank you!`;
        else if (o.payment_method === "card") pay = `If your card payment didn't finish, you can pay your <b>${money(due)} ${what}</b> by card anytime from your order page (order #${o.order_number}).`;
        if (o.payment_method === "venmo") pay = `Please send your <b>${money(due)} ${what}</b> by Venmo to <b>@${esc(String(h.venmo_handle || "").replace(/^@/, ""))}</b> with <b>Order #${o.order_number}</b> in the note.`;
        const left = o.total_cents - (o.amount_paid_cents || 0);
        const color = esc(s.color_primary);
        const tracker = o.fulfillment === "digital" ? "" : `<a href="${esc(orderLink)}"><img src="${Deno.env.get("SUPABASE_URL")}/functions/v1/order-tracker?o=${o.id}" width="512" alt="Tap to see where your order is" style="display:block;width:100%;height:auto;border:0;border-radius:16px"></a>
          <p style="text-align:center;font-size:14px;margin:8px 0 18px">Keep this email! The picture updates as I work on your order, so open it again anytime.</p>`;
        await send(o.email, `Your order #${o.order_number} from ${s.shop_name}`, wrap(s, `
          <p>Hi ${esc(o.customer_name)}, thank you for your order! 💕</p>
          <p style="text-align:center;font-size:26px;font-weight:bold;color:${color};margin:18px 0 10px">Order #${o.order_number}</p>
          ${tracker}
          ${moneyTable}
          ${paidCard ? `<p style="background:#dff5e3;color:#1e6b34;padding:8px 12px;border-radius:10px;font-weight:bold">${o.payment_status === "paid" || left <= 0 ? "✅ Paid in full" : `✅ Deposit paid · ${money(left)} left to pay ${ship ? "before it ships" : "before pickup"}`}</p>` : ""}
          ${o.deposit_cents && !paidCard ? `<p style="background:#fff3cd;padding:8px 12px;border-radius:10px"><b>Your order isn't confirmed until your ${what} is received.</b></p>` : ""}
          <p>${pay}</p>
          ${o.fulfillment === "digital" ? `<p>📄 Your pattern download will appear on your order page (order #${o.order_number}) as soon as your payment is confirmed.</p>` : ship ? addr : `<p><b>📍 Pickup:</b> the address and details are on <a href="${esc(orderLink)}">your order page</a> (sign in with this email).</p>`}
          ${s.order_note ? `<p>⏳ ${esc(s.order_note)}</p>` : ""}
          ${paidCard && s.thank_you_note ? `<div style="background:#fff;border:2px dashed ${esc(s.color_primary)};border-radius:14px;padding:12px 16px;margin:14px 0">
            <p style="margin:0 0 6px"><b>💌 A note from me</b></p><p style="white-space:pre-wrap;margin:0">${esc(s.thank_you_note)}</p>
            ${o.payment_status === "paid" && h.thank_you_code ? `<p style="margin:10px 0 0">Your code: <b style="font-size:18px;letter-spacing:1px;color:${esc(s.color_primary)}">${esc(h.thank_you_code)}</b></p>` : ""}</div>` : ""}
          <p style="text-align:center;margin:18px 0 6px"><a href="${esc(orderLink)}" style="display:inline-block;background:${color};color:#fff;font-weight:bold;text-decoration:none;padding:12px 24px;border-radius:999px">See my order live</a></p>
          <p style="text-align:center;font-size:14px;margin:0 0 16px">It will ask for your order number, <b>#${o.order_number}</b>, and this email address.</p>
          <p>Just reply to this email if you have questions!</p>`), OWNER_EMAIL);
      }
      return Response.json({ ok: true });
    }

    if (type === "request") {
      const { data: r } = await db.from("custom_requests").update({ notified_at: new Date().toISOString() })
        .eq("id", id).is("notified_at", null).select("*").maybeSingle();
      if (!r) return Response.json({ skipped: "already notified" });
      await send(OWNER_EMAIL, `✨ New custom request from ${r.name}${r.kind ? " · " + r.kind : ""}`, wrap(s, `
        <p><b>${esc(r.name)}</b> (${esc(r.email)}${r.phone ? ", " + esc(r.phone) : ""}) wants${r.kind ? ` a <b>${esc(r.kind)}</b> piece` : ""}:</p>
        <p style="white-space:pre-wrap">${esc(r.description)}</p>
        <p>${[r.colors && "Colors: " + esc(r.colors), r.size && "Size: " + esc(r.size), r.budget && "Budget: " + esc(r.budget), r.needed_by && "Needed by: " + esc(r.needed_by)].filter(Boolean).join("<br>")}</p>
        ${(r.photo_paths || []).length ? `<p>📷 ${r.photo_paths.length} photo${r.photo_paths.length > 1 ? "s" : ""} attached. See the Custom Requests tab in your dashboard.</p>` : ""}`), r.email);
      await push("request", { title: `✨ New custom request from ${first(r.name)}`, body: "", url: "admin.html", tag: `request-${r.id}` }, s);
      if (FROM_EMAIL) {
        await send(r.email, `We got your custom request! 💕 ${s.shop_name}`, wrap(s, `
          <p>Hi ${esc(r.name)}, thanks for your custom request! 💕 I'll get back to you soon with a quote.</p>
          <p style="white-space:pre-wrap"><i>${esc(r.description)}</i></p>`), OWNER_EMAIL);
      }
      return Response.json({ ok: true });
    }
    if (type === "contact") {
      const { data: m } = await db.from("contact_messages").update({ notified_at: new Date().toISOString() })
        .eq("id", id).is("notified_at", null).select("*").maybeSingle();
      if (!m) return Response.json({ skipped: "already notified" });
      await send(OWNER_EMAIL, `💌 ${m.subject || "New message"} from ${m.name}`, wrap(s, `
        <p><b>${esc(m.name)}</b> (${esc(m.email)}${m.phone ? ", " + esc(m.phone) : ""}) sent a message from your Contact page:</p>
        <p><b>${esc(m.subject)}</b></p>
        <p style="white-space:pre-wrap">${esc(m.message)}</p>
        <p style="color:#888">Just hit Reply to answer them.</p>`), m.email);
      await push("contact", { title: `💌 New message from ${first(m.name)}`, body: "", url: "admin.html", tag: `contact-${m.id}` }, s);
      return Response.json({ ok: true });
    }
    if (type === "waitlist") {
      const { data: w } = await db.from("custom_waitlist").update({ notified_at: new Date().toISOString() })
        .eq("id", id).is("notified_at", null).select("*").maybeSingle();
      if (!w) return Response.json({ skipped: "already notified" });
      const { count } = await db.from("custom_waitlist").select("id", { count: "exact", head: true }).eq("status", "waiting");
      await send(OWNER_EMAIL, `💌 ${w.name} joined your custom order waitlist (${count ?? "?"} waiting)`, wrap(s, `
        <p><b>${esc(w.name)}</b> (${esc(w.email)}${w.instagram ? ", " + esc(w.instagram) : ""}) joined your waitlist.</p>
        ${w.idea ? `<p style="white-space:pre-wrap"><i>${esc(w.idea)}</i></p>` : ""}
        <p>When a spot opens, tap <b>Invite</b> in the Custom Requests tab of your dashboard.</p>`), w.email);
      await push("waitlist", { title: `📝 ${first(w.name)} joined your waitlist`, body: "", url: "admin.html", tag: `waitlist-${w.id}` }, s);
      if (FROM_EMAIL) {
        await send(w.email, `You're on the waitlist! 💕 ${s.shop_name}`, wrap(s, `
          <p>Hi ${esc(w.name)}, thank you for joining my custom order waitlist! 💕</p>
          <p>When a spot opens up, I'll email you a link to the custom order form. Thank you so much for your patience!</p>`), OWNER_EMAIL);
      }
      return Response.json({ ok: true });
    }
    return Response.json({ error: "unknown type" }, { status: 400 });
  } catch (e) {
    console.error(e);
    return Response.json({ error: "failed" }, { status: 500 });
  }
});
