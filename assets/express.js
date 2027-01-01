// Express checkout buttons (Apple Pay, Google Pay, Link) at the top of the cart form.
// The server (supabase/functions/express-pay) decides whether they show, and re-checks every price before charging.
// Always pays in full. Ships within the US (other countries use the form), or PDF-only orders. Pickup uses the form.
import { SUPABASE_URL, SUPABASE_KEY } from "./config.js?v=20270101062259";

const TEST = new URLSearchParams(location.search).get("express") || undefined;
export async function expressPay(action, body = {}) {
  const res = await fetch(`${SUPABASE_URL}/functions/v1/express-pay`, { method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json", apikey: SUPABASE_KEY }, body: JSON.stringify({ action, test: TEST, ...body }) });
  return res.json();
}
const STRIPE_JS = "https://js.stripe.com/v3/";
const loadStripe = () => new Promise((ok, no) => {
  if (window.Stripe) return ok(window.Stripe);
  let t = document.querySelector(`script[src="${STRIPE_JS}"]`);  // cart.html already asks for it in its <head>
  if (t?.dataset.failed) return no(new Error("Stripe didn't load"));
  if (!t) { t = document.createElement("script"); t.src = STRIPE_JS; document.head.append(t); }
  t.addEventListener("load", () => ok(window.Stripe)); t.addEventListener("error", no);
});

// Speed: the server's answer is remembered in this browser, and other pages fetch it as soon as something is in the cart
// (prefetchExpress, called from common.js). So the cart can draw the buttons at once and double-check in the background.
// The server still refuses payments when express checkout is switched off.
const KEEP = "express_cfg2";
const remembered = () => { try { return TEST ? null : JSON.parse(localStorage.getItem(KEEP)); } catch { return null; } };
const askServer = () => expressPay("config").catch(() => null).then((c) => { try { if (!TEST && c && "enabled" in c) localStorage.setItem(KEEP, JSON.stringify({ ...c, at: Date.now() })); } catch {} return c; });
export function prefetchExpress() {
  const r = remembered();
  const js = (c) => {
    if (!c?.enabled || document.querySelector("link[data-stripe]")) return;
    const l = document.createElement("link"); l.rel = "prefetch"; l.as = "script"; l.href = STRIPE_JS; l.dataset.stripe = "1"; document.head.append(l);
  };
  if (r && Date.now() - r.at < 36e5) js(r); else askServer().then(js);
}

// Same rounding as the database: physical items after their share of the discount, plus shipping.
export function taxCents(phys, sub, off, ship, rate) {
  if (!rate || !phys || !sub) return 0;
  const [p, s, o, h, r] = [phys, sub, off, ship, Math.round(rate * 1000)].map(BigInt);
  const num = (p * s - o * p + h * s) * r, den = s * 100000n;
  return Number((2n * num + den) / (2n * den));
}

// The cart page calls this right away, before its settings are in. Nothing can be tapped until it sets ctx.live (or ctx.off).
// ctx: { live, off, items(), discount() -> {code, off}, freeShip(cents), taxFor(state, zip) -> rate, canShip(), notes(), rates(address), onPaid(order), box, err }
export async function setupExpress(ctx) {
  const known = remembered(), fresh = askServer(), js = loadStripe();
  js.catch(() => {});  // reported below
  if (known?.enabled) { ctx.box.classList.add("loading"); ctx.box.hidden = false; }
  const done = () => { ctx.box.classList.remove("loading"); ctx.box.hidden = true; };
  const cfg = known?.enabled ? known : await fresh;
  if (!cfg?.enabled) { done(); if (TEST) say(ctx, PROBLEMS[cfg?.problem] || "the payment server didn't answer. Please refresh."); return null; }
  let stripe;
  try { stripe = (await js)(cfg.key); } catch (e) { console.error(e); done(); say(ctx, "Stripe itself didn't load. An ad blocker or content blocker may be stopping it."); return null; }

  let now = null, busy = false;  // `now` = the order as shown in the payment window
  const digital = (items) => items.every((i) => i.digital);
  const sum = (items) => items.reduce((t, i) => t + i.price_cents * i.quantity, 0);
  function snapshot() {
    const items = ctx.items().map((i) => ({ ...i })), sub = sum(items), d = ctx.discount();
    return { items, sub, off: d.off, code: d.off ? d.code : null, dig: digital(items), phys: sum(items.filter((i) => !i.digital)), ship: null, tax: 0, rates: [] };
  }
  const total = (o) => o.sub - o.off + (o.ship?.amount || 0) + o.tax;
  const lines = (o) => [
    { name: o.code ? `Items (code ${o.code} applied)` : "Items", amount: o.sub - o.off },
    ...(o.ship ? [{ name: "Shipping", amount: o.ship.amount }] : []),
    ...(o.tax ? [{ name: "NY sales tax", amount: o.tax }] : []),
  ];
  const retax = (o) => { o.tax = taxCents(o.phys, o.sub, o.off, o.ship?.amount || 0, o.taxRate || 0); };

  const first = snapshot();
  // One little Stripe element per button, each in its own small box: in a shared one Stripe stretches them and stacks them.
  const row = ctx.box.querySelector("[data-express]"), slots = [];
  // Wallets show even when they aren't set up yet: Apple Pay on computers, Google Pay on Windows and Android.
  const KINDS = { applePay: "always", googlePay: /iPhone|iPad/.test(navigator.userAgent) ? "auto" : "always", link: "auto" };
  const NONE = { applePay: "never", googlePay: "never", link: "never", amazonPay: "never", paypal: "never", klarna: "never" };
  let available = false, ready = false, soon = 0;
  ctx.box.classList.add("loading"); ctx.box.hidden = false;  // hold the space while Stripe draws the buttons
  setTimeout(() => { if (!ready) { ready = true; refresh(); } }, 8000);
  function refresh() {  // called whenever the cart changes
    if (ctx.off) { ctx.box.classList.remove("loading"); ctx.box.hidden = true; return; }
    if (!ctx.live) { if (ready && available) ctx.box.classList.remove("loading"); return; }  // visible already; taps count once the prices are in
    const o = snapshot();
    const show = available && o.items.length > 0 && total(o) >= 50 && (o.dig || ctx.canShip()) && o.dig === first.dig;
    if (ready) { ctx.box.classList.remove("loading"); ctx.box.hidden = !show; }
    if (show && !now) for (const x of slots) x.elements.update({ amount: total(o) });
  }
  const explain = async (why) => {  // private test link only
    if (!TEST) return;
    const d = await expressPay("diagnose").catch(() => null);
    say(ctx, `${why} ${!d ? "" : d.secret_ok === false ? `Stripe says: ${d.message}`
      : `Website ${d.domain}: ${d.added ? "just registered, please refresh. " : ""}Apple Pay ${d.apple_pay}, Google Pay ${d.google_pay}, Link ${d.link}.`}`);
  };
  // Show the row once every button has answered, or shortly after the first one (a late button just joins the row).
  function settle(slot, ok, why) {
    slot.ok = ok; slot.box.hidden = !ok;
    if (why) slot.why = why;
    available = slots.some((x) => x.ok);
    const all = slots.every((x) => x.ok !== undefined), finish = () => { ready = true; refresh(); };
    if (all || ready) { clearTimeout(soon); finish(); } else if (ok && !soon) soon = setTimeout(finish, 700);
    if (!all) return;
    if (!available) explain(slots.find((x) => x.why)?.why || "Stripe loaded but has no buttons for this phone or browser.");
    else if (ctx.live && ctx.box.hidden) say(ctx, "the buttons are ready, but something in this cart can't be shipped or the cart is empty.");
  }

  for (const kind of Object.keys(KINDS)) addButton(kind);
  function addButton(kind) {
  const box = document.createElement("div"); box.className = "express-btn"; row.append(box);
  const elements = stripe.elements({ mode: "payment", amount: Math.max(50, total(first)), currency: "usd",
    appearance: { variables: { borderRadius: "10px" } } });
  const el = elements.create("expressCheckout", {
    emailRequired: true, shippingAddressRequired: !first.dig, ...(first.dig ? {} : { allowedShippingCountries: ["US"], shippingRates: [PENDING] }),
    paymentMethods: { ...NONE, [kind]: KINDS[kind] },
    buttonType: { applePay: "plain", googlePay: "plain" }, buttonHeight: 40, layout: { maxColumns: 1, overflow: "never" },
  });
  const slot = { kind, box, elements }; slots.push(slot);
  const mine = () => now?.by === kind;  // only the button that opened the payment window may change or pay this order
  el.on("ready", (e) => settle(slot, !!e?.availablePaymentMethods?.[kind]));
  el.on("loaderror", (e) => settle(slot, false, `Stripe couldn't load the buttons: ${e?.error?.message || "unknown reason"}.`));

  el.on("click", (e) => {
    if (busy || !ctx.live || ctx.off) return e.reject();
    ctx.err.textContent = "";
    now = { ...snapshot(), by: kind };
    elements.update({ amount: total(now) });
    e.resolve({ lineItems: lines(now), ...(now.dig ? {} : { shippingRates: [PENDING] }) });
  });
  el.on("cancel", () => { if (!busy && mine()) { now = null; refresh(); } });

  el.on("shippingaddresschange", async (e) => {
    const o = mine() ? now : null, a = e.address;
    try {
      if (o) { o.ship = null; o.zip = null; }  // until this address has its own prices
      if (!o || a.country !== "US") return e.reject();
      const zip = String(a.postal_code || "").slice(0, 5);
      const [list, rate] = await Promise.all([
        ctx.freeShip(o.sub - o.off) ? [{ id: "free", amount: 0, displayName: "Free shipping" }]
          : ctx.rates({ city: a.city, state: a.state, zip, country: "US" }).then((r) => r.map((x) => ({ id: x.id, amount: x.amount_cents, displayName: x.label,
            ...(x.days ? { deliveryEstimate: `About ${x.days} business day${x.days > 1 ? "s" : ""} after it ships` } : {}) }))),
        ctx.taxFor(a.state, zip),
      ]);
      if (o !== now) return;
      if (!list.length) return e.reject();
      Object.assign(o, { rates: list, ship: list[0], taxRate: rate, zip });
      retax(o);
      elements.update({ amount: total(o) });
      e.resolve({ shippingRates: list, lineItems: lines(o) });
    } catch (x) { console.error(x); e.reject(); }
  });
  el.on("shippingratechange", (e) => {
    const r = mine() && now.rates.find((x) => x.id === e.shippingRate.id);
    if (!r) return e.reject();
    now.ship = r; retax(now);
    elements.update({ amount: total(now) });
    e.resolve({ lineItems: lines(now) });
  });

  el.on("confirm", async (e) => {
    if (busy) return;
    busy = true;
    const o = mine() ? now : null, b = e.billingDetails || {}, sa = e.shippingAddress, ad = sa?.address;
    let pay = null;
    const fail = (msg, reason = "fail") => { e.paymentFailed({ reason }); ctx.err.textContent = msg; };
    try {
      if (!o) return fail("Please try again.");
      const zip = String(ad?.postal_code || "").slice(0, 5);
      if (!o.dig && (!ad?.line1 || !o.ship || zip !== o.zip)) return fail("Please choose your shipping address again.", "invalid_shipping_address");
      const { error: bad } = await elements.submit();
      if (bad) return fail(bad.message);
      pay = await expressPay("create", { expected_cents: total(o), order: {
        name: sa?.name || b.name || b.email, email: b.email, notes: ctx.notes(), discount_code: o.code,
        items: o.items.map((i) => ({ product_id: i.product_id, quantity: i.quantity, options: i.options || {} })),
        address: o.dig ? null : { name: sa.name, line1: ad.line1, line2: ad.line2 || "", city: ad.city, state: ad.state, zip, country: ad.country },
        ship_quote: o.ship && o.ship.id !== "free" ? o.ship.id : null } });
      if (!pay.client_secret) return fail(pay.error || "Express checkout didn't work. Please use the form below.");
      const back = new URL("order.html", location.href); back.searchParams.set("n", pay.order_number); if (TEST) back.searchParams.set("express", TEST);
      const { error, paymentIntent } = await stripe.confirmPayment({ elements, clientSecret: pay.client_secret, confirmParams: { return_url: back.href }, redirect: "if_required" });
      if (error || !["succeeded", "processing"].includes(paymentIntent?.status)) {
        // Close this payment and its order so the customer can safely try again. If it did go through after all, treat it as paid.
        const c = await expressPay("cancel", { payment_intent: pay.payment_intent, client_secret: pay.client_secret }).catch(() => null);
        if (!c?.payment_status) {
          return fail(c?.cancelled ? (error?.message || "That payment didn't go through. You weren't charged.")
            : `We couldn't confirm your payment. Please check order #${pay.order_number} on the order page before trying again.`);
        }
      }
      // Paid. Recording it can be retried later by the order page, so never show an error here.
      for (let i = 0; i < 3; i++) {
        const r = await expressPay("confirm", { payment_intent: pay.payment_intent }).catch(() => null);
        if (r?.payment_status) break;
        await new Promise((ok) => setTimeout(ok, 1200));
      }
      ctx.onPaid({ order_number: pay.order_number, total: total(o), digital: o.dig, has_digital: o.items.some((i) => i.digital), email: b.email });
    } catch (x) {
      console.error(x);
      // Lost connection part-way: don't invite a second payment when the first may have worked.
      fail(pay?.order_number ? `We lost the connection. Please check order #${pay.order_number} on the order page before trying again.`
        : "We lost the connection, and you weren't charged. Please try again, or use the form below.");
    } finally { busy = false; if (!now || now === o) now = null; refresh(); }
  });
  el.mount(box);
  }
  if (cfg === known) fresh.then((c) => { if (c && !c.enabled) { ctx.off = true; refresh(); } });  // switched off since last time
  return { refresh, mode: cfg.mode };
}
const say = (ctx, msg) => { if (TEST) ctx.err.textContent = "Test link: " + msg; };
const PROBLEMS = {
  no_code: "EXPRESS_TEST_CODE isn't saved in Supabase secrets (check the spelling of its name).",
  short_code: "the code saved in EXPRESS_TEST_CODE is shorter than 16 characters.",
  wrong_code: "the code in this link doesn't match the one saved in EXPRESS_TEST_CODE (capital letters matter).",
  no_sk: "STRIPE_TEST_SECRET_KEY isn't saved in Supabase secrets (check the spelling of its name).",
  bad_sk: "the key in STRIPE_TEST_SECRET_KEY doesn't start with sk_test_.",
  no_pk: "STRIPE_TEST_PUBLISHABLE_KEY isn't saved in Supabase secrets (check the spelling of its name).",
  bad_pk: "the key in STRIPE_TEST_PUBLISHABLE_KEY doesn't start with pk_test_.",
};
const PENDING = { id: "pending", amount: 0, displayName: "Shipping (pick your address first)" };
