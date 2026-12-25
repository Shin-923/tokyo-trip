// Offline shell. Network first: online opens always get the newest app; offline opens get the last copy.
// Trip data never goes through this cache (Supabase calls are left alone); the app keeps its own copy of the data.
// Pages are cached by path (first screen, Tokyo, Seoul each keep their own copy).
const C = "tokyo-trip-v8";
const page = u => { const x = new URL(u); return x.origin + x.pathname; };
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(["./", "tokyo.html", "seoul.html", "trailer.html", "map3d.html", "map3d-extra.json", "map3d-roads.json", "map3d-near.json", "manifest.webmanifest", "icon-192.png", "icon-512.png"].map(u => new Request(u, {cache: "no-cache"}))))); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url); if (u.hostname.endsWith("supabase.co") || u.protocol !== "https:") return;
  if (/(^|\.)(kakao\.com|daumcdn\.net)$/.test(u.hostname)) return;  // Kakao map SDK, search and tiles: never cache (tiles alone would fill the phone)
  if (/(^|\.)(plateau\.reearth\.io|gsi\.go\.jp|googleapis\.com)$/.test(u.hostname) && !u.hostname.startsWith("fonts.")) return;  // 3D map tiles (map3d.html): hundreds of MB, never cache
  // the page itself: always ask GitHub whether it changed (no-cache = revalidate), so a new version shows up right away
  const nav = r.mode === "navigate", k = nav ? page(r.url) : r;
  const go = nav ? fetch(r.url, {cache: "no-cache"}) : fetch(r);
  e.respondWith(go.then(res => {
    if (res.ok) { const cp = res.clone(); caches.open(C).then(c => c.put(k, cp)); }
    return res;
  }).catch(() => caches.match(k).then(m => m || Response.error())));
});
