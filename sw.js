// Offline shell. Network first: online opens always get the newest app; offline opens get the last copy.
// Trip data never goes through this cache (Supabase calls are left alone); the app keeps its own copy of the data.
const C = "tokyo-trip-v2";
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(["./", "manifest.webmanifest", "icon-192.png", "icon-512.png"].map(u => new Request(u, {cache: "no-cache"}))))); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url); if (u.hostname.endsWith("supabase.co") || u.protocol !== "https:") return;
  // the page itself: always ask GitHub whether it changed (no-cache = revalidate), so a new version shows up right away
  const go = r.mode === "navigate" ? fetch(r.url, {cache: "no-cache"}) : fetch(r);
  e.respondWith(go.then(res => {
    if (res.ok) { const cp = res.clone(); caches.open(C).then(c => c.put(r.mode === "navigate" ? "./" : r, cp)); }
    return res;
  }).catch(() => caches.match(r.mode === "navigate" ? "./" : r).then(m => m || Response.error())));
});
