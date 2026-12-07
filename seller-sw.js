// Seller app background worker: shows push notifications for new orders, requests, waitlist signups and
// messages, and opens the dashboard when one is tapped. It does not cache or change any pages.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = { title: e.data?.text() || "hookedbyceleste" }; }
  e.waitUntil(Promise.all([
    self.registration.showNotification(d.title || "hookedbyceleste", {
      body: d.body || undefined, // one-line notifications have no second line
      icon: "assets/icon/seller-192.png",
      badge: "assets/icon/favicon-32.png",
      tag: d.tag || undefined,
      data: { url: d.url || "admin.html" },
    }),
    /^(order-|test$)/.test(String(d.tag || "")) ? bumpBadge() : null, // orders, plus the "Send test" button so the badge can be checked
    /^order-/.test(String(d.tag || "")) ? tellOpenDashboards() : null, // open dashboards check for the new order and play the cha-ching
  ]));
});

async function tellOpenDashboards() {
  const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  wins.forEach((w) => w.postMessage({ type: "order-push" }));
}

// Red number on the app icon: one per new order since the dashboard was last opened.
// The count lives in a tiny cache entry so the dashboard can reset it (see clearSellerBadge in admin.html).
async function bumpBadge() {
  try {
    const c = await caches.open("seller-badge");
    const r = await c.match("/__badge");
    const n = (r ? parseInt(await r.text()) || 0 : 0) + 1;
    await c.put("/__badge", new Response(String(n)));
    if (self.navigator.setAppBadge) await self.navigator.setAppBadge(n);
  } catch (err) { console.warn("badge", err); }
}

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || "admin.html", self.registration.scope).href;
  e.waitUntil((async () => {
    const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    const open = wins.find((w) => w.url.includes("admin.html"));
    if (open) { await open.focus(); return open.navigate ? open.navigate(url) : null; }
    return self.clients.openWindow(url);
  })());
});
