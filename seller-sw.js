// Seller app background worker: shows push notifications for new orders, requests, waitlist signups and
// messages, and opens the dashboard when one is tapped. It does not cache or change any pages.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = { title: e.data?.text() || "hookedbyceleste" }; }
  e.waitUntil(self.registration.showNotification(d.title || "hookedbyceleste", {
    body: d.body || undefined, // one-line notifications have no second line
    icon: "assets/icon/seller-192.png",
    badge: "assets/icon/favicon-32.png",
    tag: d.tag || undefined,
    data: { url: d.url || "admin.html" },
  }));
});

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
