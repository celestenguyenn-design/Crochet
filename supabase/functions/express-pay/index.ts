// Express checkout (Apple Pay, Google Pay, Link) for the buttons at the top of the cart.
//
//   {action: "config"}                       -> { enabled, key, mode } : should the cart show the buttons?
//   {action: "create", order: {...}, expected_cents} -> places the order (place_order does all the price, shipping,
//                                              tax and stock checks) and starts a Stripe payment for the full total.
//                                              If the total isn't what the customer was shown, nothing is charged.
//   {action: "confirm", payment_intent}      -> asks Stripe whether it was paid and, if so, marks the order paid
//   {action: "cancel", payment_intent, client_secret} -> the payment failed: closes it and cancels the order (restocks)
//   {action: "check", order_number, email}   -> order page: same as confirm, if the tab closed too early
//
// Secrets (Supabase dashboard -> Edge Functions -> Secrets):
//   STRIPE_SECRET_KEY (already there), STRIPE_PUBLISHABLE_KEY (pk_live_...), EXPRESS_LIVE = "on" to show it to everyone
//   Testing with pretend payments: STRIPE_TEST_SECRET_KEY, STRIPE_TEST_PUBLISHABLE_KEY, EXPRESS_TEST_CODE (16+ characters),
//   then open cart.html?express=<that code>. Without the code nobody can place test orders. Remove these when done.
import { createClient } from "jsr:@supabase/supabase-js@2";

const env = (k: string) => (Deno.env.get(k) || "").trim();
const db = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"));
const cors = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "content-type, apikey, authorization, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const json = (b: unknown, status = 200) => Response.json(b, { status, headers: cors });

type Keys = { secret: string; pub: string; mode: "live" | "test" };
function keysFor(code: unknown): Keys | null {
  const want = env("EXPRESS_TEST_CODE");
  if (typeof code === "string" && code) {
    if (want.length < 16 || code !== want) return null;
    const k = { secret: env("STRIPE_TEST_SECRET_KEY"), pub: env("STRIPE_TEST_PUBLISHABLE_KEY"), mode: "test" as const };
    return /^(sk|rk)_test_/.test(k.secret) && k.pub.startsWith("pk_test_") ? k : null;  // never a live key in test mode
  }
  const k = { secret: env("STRIPE_SECRET_KEY"), pub: env("STRIPE_PUBLISHABLE_KEY"), mode: "live" as const };
  return env("EXPRESS_LIVE") === "on" && k.secret && k.pub.startsWith("pk_live_") ? k : null;
}

// Setup help for the private test link: says what's missing, never any values. Key details only with the right code.
function testProblem(code: unknown): string {
  const want = env("EXPRESS_TEST_CODE");
  if (!want) return "no_code";
  if (want.length < 16) return "short_code";
  if (code !== want) return "wrong_code";
  const sk = env("STRIPE_TEST_SECRET_KEY"), pk = env("STRIPE_TEST_PUBLISHABLE_KEY");
  if (!sk) return "no_sk";
  if (!/^(sk|rk)_test_/.test(sk)) return "bad_sk";
  return pk ? "bad_pk" : "no_pk";
}
// Test mode only: does the secret key work, and is the website's domain registered for wallets in test mode? Registers it if not.
async function diagnose(secret: string) {
  const { data: s } = await db.from("settings").select("site_url").eq("id", 1).single();
  const domain = new URL(s!.site_url).hostname;
  try {
    const list = await stripe(secret, `payment_method_domains?domain_name=${encodeURIComponent(domain)}`);
    let d = list.data?.[0];
    const added = !d;
    if (!d) d = await stripe(secret, "payment_method_domains", { domain_name: domain });
    else if (d.apple_pay?.status !== "active") d = await stripe(secret, `payment_method_domains/${d.id}/validate`, {});
    const st = (x: any) => x?.status === "active" ? "active" : x?.status_details?.error_message || x?.status || "unknown";
    return { secret_ok: true, domain, added, enabled: d.enabled, apple_pay: st(d.apple_pay), google_pay: st(d.google_pay), link: st(d.link) };
  } catch (e) { return { secret_ok: false, message: String((e as Error).message).replace(/(sk|rk|pk)_\w+\S*/g, "[key]") }; }
}

async function stripe(secret: string, path: string, form?: Record<string, string>, idem?: string) {
  const res = await fetch(`https://api.stripe.com/v1/${path}`, {
    method: form ? "POST" : "GET",
    headers: { Authorization: `Bearer ${secret}`, ...(form ? { "Content-Type": "application/x-www-form-urlencoded" } : {}), ...(idem ? { "Idempotency-Key": idem } : {}) },
    body: form ? new URLSearchParams(form) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data?.error?.message || "Stripe error");
  return data;
}
const getIntent = (secret: string, id: string) => stripe(secret, `payment_intents/${encodeURIComponent(id)}?expand[]=latest_charge`);

// "Apple Pay (Visa ••4242)", "Link"... same wording as card-pay.
const WALLETS: Record<string, string> = { apple_pay: "Apple Pay", google_pay: "Google Pay", link: "Link" };
function paidWith(pi: any): string {
  const d = pi.latest_charge?.payment_method_details || {};
  if (d.type === "link") return "Link";
  const c = d.card;
  if (!c) return "Card";
  const brand = c.brand ? c.brand[0].toUpperCase() + c.brand.slice(1) : "Card";
  const card = `${brand}${c.funding === "debit" ? " debit" : ""}${c.last4 ? ` ••${c.last4}` : ""}`;
  return WALLETS[c.wallet?.type] ? `${WALLETS[c.wallet.type]} (${card})` : card;
}

// Record a successful payment on its order. Safe to run twice, even at the same moment: each payment counts once.
async function apply(pi: any) {
  const id = pi?.metadata?.order_id;
  if (!id || pi.status !== "succeeded") return null;
  const { data: o } = await db.from("orders").select("*").eq("id", id).maybeSingle();
  if (!o || o.stripe_session_id !== pi.id) return null;
  if ((o.stripe_paid_sessions || []).includes(pi.id)) return o;
  const paid = (o.amount_paid_cents || 0) + (pi.amount_received || 0);
  const { data: rows, error } = await db.from("orders").update({
    paid_with: (pi.livemode === false ? "TEST " : "") + paidWith(pi),
    amount_paid_cents: paid,
    payment_status: paid >= o.total_cents ? "paid" : "deposit_paid",
    stripe_paid_sessions: [...(o.stripe_paid_sessions || []), pi.id],
  }).eq("id", id).not("stripe_paid_sessions", "cs", `{${pi.id}}`).select("*");
  if (error) throw error;
  if (rows?.length) return rows[0];
  return (await db.from("orders").select("*").eq("id", id).single()).data;
}
const cancelOrder = (id: string) => db.from("orders").update({ status: "cancelled" }).eq("id", id).eq("payment_status", "unpaid").neq("status", "cancelled");

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  try {
    const body = await req.json();
    const k = keysFor(body.test);
    if (body.action === "config") return json(k ? { enabled: true, key: k.pub, mode: k.mode } : { enabled: false, ...(body.test ? { problem: testProblem(body.test) } : {}) });
    if (body.action === "diagnose") return k?.mode === "test" ? json(await diagnose(k.secret)) : json({ error: "bad request" }, 400);

    // Read-only: is the shop's own domain set up for Apple Pay etc. in the real Stripe account? Nothing private in the answer.
    if (body.action === "domain") {
      const { data: s } = await db.from("settings").select("site_url").eq("id", 1).single();
      const domain = new URL(s!.site_url).hostname;
      const list = await stripe(env("STRIPE_SECRET_KEY"), `payment_method_domains?domain_name=${encodeURIComponent(domain)}`);
      const d = list.data?.[0];
      return json(d ? { domain, registered: true, enabled: d.enabled, apple_pay: d.apple_pay?.status, google_pay: d.google_pay?.status, link: d.link?.status } : { domain, registered: false });
    }

    // These two must keep working for payments already made, even if the buttons get switched off.
    const secret = k?.secret || (body.test ? "" : env("STRIPE_SECRET_KEY"));
    if (!secret) return json({ error: "Express checkout isn't available." }, 503);

    if (body.action === "check") {
      const n = Number(body.order_number), email = String(body.email || "").trim().toLowerCase();
      if (!Number.isInteger(n) || !email.includes("@")) return json({ error: "bad request" }, 400);
      const { data: o } = await db.from("orders").select("email, stripe_session_id, payment_status").eq("order_number", n).maybeSingle();
      if (!o || o.email.toLowerCase() !== email) return json({ error: "Order not found" }, 404);
      if (String(o.stripe_session_id || "").startsWith("pi_") && o.payment_status === "unpaid") await apply(await getIntent(secret, o.stripe_session_id));
      return json({ ok: true });
    }

    if (body.action === "confirm" || body.action === "cancel") {
      if (!/^pi_\w+$/.test(String(body.payment_intent || ""))) return json({ error: "bad request" }, 400);
      let pi = await getIntent(secret, body.payment_intent);
      if (body.action === "cancel") {
        if (!body.client_secret || pi.client_secret !== body.client_secret) return json({ error: "bad request" }, 400);
        if (!["succeeded", "processing", "canceled"].includes(pi.status)) {
          try { await stripe(secret, `payment_intents/${pi.id}/cancel`, {}); } catch (e) { console.error(e); }
          pi = await getIntent(secret, pi.id);  // it may have gone through in the meantime
        }
        if (pi.status === "canceled" && pi.metadata?.order_id) { await cancelOrder(pi.metadata.order_id); return json({ cancelled: true }); }
      }
      const o = await apply(pi);
      return json(o ? { order_number: o.order_number, payment_status: o.payment_status } : { pending: true });
    }

    if (body.action === "create") {
      if (!k) return json({ error: "Express checkout isn't available right now. Please use the form below." }, 503);
      const r = body.order || {}, a = r.address, expected = Number(body.expected_cents);
      if (!Number.isInteger(expected) || expected < 50) return json({ error: "bad request" }, 400);
      if (a && String(a.country || "").toUpperCase() !== "US") return json({ error: "Express checkout ships within the US only. Please use the form below." }, 400);
      const { data: placed, error } = await db.rpc("place_order", {
        p_name: (k.mode === "test" ? "TEST " : "") + String(r.name || ""), p_email: String(r.email || ""), p_phone: "",
        p_payment_method: "card", p_notes: String(r.notes || ""), p_items: r.items, p_discount_code: r.discount_code || null,
        p_fulfillment: a ? "shipping" : "digital", p_pay_full: true, p_address: a || null, p_ship_quote: r.ship_quote || null,
      });
      if (error) return json({ error: error.code === "P0001" ? error.message : "Something went wrong with the order. Please use the form below." }, 400);
      const { data: o } = await db.from("orders").select("id, total_cents, email").eq("order_number", placed.order_number).single();
      try {
        if (o!.total_cents !== expected) {
          await cancelOrder(o!.id);
          return json({ error: "The total changed while you were checking out, so you weren't charged. Please refresh the page and try again." }, 409);
        }
        const { data: s } = await db.from("settings").select("shop_name").eq("id", 1).single();
        const pi = await stripe(k.secret, "payment_intents", {
          amount: String(o!.total_cents), currency: "usd",
          "automatic_payment_methods[enabled]": "true",  // card + Link, as switched on in Stripe (the old types list is gone from Stripe)
          description: `${s?.shop_name || "Order"} · Order #${placed.order_number}`,
          receipt_email: o!.email,
          "metadata[order_id]": o!.id, "metadata[order_number]": String(placed.order_number),
        }, `express-${o!.id}`);
        const { error: e2 } = await db.from("orders").update({ stripe_session_id: pi.id }).eq("id", o!.id);
        if (e2) throw e2;
        return json({ client_secret: pi.client_secret, payment_intent: pi.id, order_number: placed.order_number });
      } catch (e) { await cancelOrder(o!.id); throw e; }
    }
    return json({ error: "unknown action" }, 400);
  } catch (e) {
    console.error(e);
    return json({ error: "Express checkout didn't work right now. Please use the form below." }, 500);
  }
});
