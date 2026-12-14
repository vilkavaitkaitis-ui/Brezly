/* Monge telefonui: programėlės karkasas ir atmintinė veikia be interneto. AI užklausos į talpyklą nededamos. */
const VERSIJA = "monge-tel-2.2-e6421910f0";     // tikrą versiją įrašo irankiai/telefonas.py
const FAILAI = ["./", "index.html", "app.js?v=2.2-e6421910f0", "stilius.css?v=2.2-e6421910f0", "manifest.webmanifest", "duomenys.json", "sriftai/Gelasio-Italic-var.woff", "sriftai/Lato-Regular.woff", "sriftai/Lato-Bold.woff", "sriftai/SplineSansMono-var.woff", "ikonos/ikona-192.png", "ikonos/apple-touch-icon.png"];                   // pilną sąrašą įrašo irankiai/telefonas.py
self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSIJA).then(c => c.addAll(FAILAI)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("monge-tel") && k !== VERSIJA).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;          // AI ir kitos svetainės - tiesiai į tinklą
  e.respondWith(fetch(e.request).then(res => {          // tinklas pirma - kad atnaujinimai ateitų
    if (res.ok) { const k = res.clone(); caches.open(VERSIJA).then(c => c.put(e.request, k)); }
    return res;
  }).catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match("./"))));
});
