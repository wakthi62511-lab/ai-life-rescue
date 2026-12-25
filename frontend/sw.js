// AI LIFE RESCUE service worker (v12.7): app-shell cache only.
// API calls are never cached (auth/chat data must stay live and private).
const CACHE = "alr-shell-v12.9-bundle4";
const SHELL = ["/", "/static/app.css?v=12.7.0", "/static/app.js?v=12.7.0",
  "/static/icons/icon-192.png", "/static/icons/icon-512.png",
  "/manifest.webmanifest", "/static/emergency.html"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.pathname.startsWith("/api/")) return;
  if (e.request.mode === "navigate") {
    // Offline: app shell first; emergency page is cached separately so
    // 999 tap-to-call works with no connection after first visit.
    e.respondWith(fetch(e.request).catch(() =>
      caches.match("/").then(hit => hit || caches.match("/static/emergency.html"))));
    return;
  }
  if (url.pathname === "/static/app.js" || url.pathname === "/static/app.css") {
    // Network-first: never serve stale UI code after a deploy.
    e.respondWith(fetch(e.request).then(resp => {
      if (resp.ok) { const copy = resp.clone();
        caches.open(CACHE).then(c => c.put(e.request, copy)); }
      return resp;
    }).catch(() => caches.match(e.request, {ignoreSearch: true})));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit =>
    hit || fetch(e.request).then(resp => {
      if (resp.ok && url.pathname.startsWith("/static/")) {
        const copy = resp.clone();
        caches.open(CACHE).then(c => c.put(e.request, copy));
      }
      return resp;
    })));
});
