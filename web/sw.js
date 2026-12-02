const CACHE_NAME = "alodai-pwa-v29";
const PRECACHE_URLS = [
  "./",
  "./index.html",
  "./styles.css?v=29",
  "./config.js?v=29",
  "./weather-locations.js?v=29",
  "./weather.js?v=29",
  "./recipes.js?v=29",
  "./translate.js?v=29",
  "./feedback.js?v=29",
  "./notes.js?v=29",
  "./app.js?v=29",
  "./manifest.webmanifest",
  "./icon.svg",
  "./icons/apple-touch-icon.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./fonts/Nunito-600.woff2",
  "./fonts/Nunito-800.woff2",
  "./fonts/NotoSansTC-400.woff2",
  "./fonts/NotoSansTC-700.woff2",
  "./data/phrases.json",
  "./data/emergency.json",
  "./data/emergency_routing.json",
  "./data/slots.json",
  "./data/recipes.json",
];

function isCoreNetworkFirst(pathname) {
  return (
    pathname.endsWith("/") ||
    /(?:index\.html|app\.js|weather-locations\.js|weather\.js|recipes\.js|translate\.js|feedback\.js|notes\.js|styles\.css|config\.js|\.json)$/.test(
      pathname
    )
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const reqUrl = new URL(event.request.url);
  // Ignore cross-origin requests (Open-Meteo, dl-gold-beta.vercel.app, Google Translate, MyMemory, Apps Script, Umami)
  if (reqUrl.origin !== self.location.origin) return;

  if (isCoreNetworkFirst(reqUrl.pathname)) {
    // Unified Network-First strategy for HTML/CSS/JS/JSON so HTML and its CSS/JS stay strictly in sync
    event.respondWith(
      fetch(event.request, { cache: "no-cache" })
        .then((resp) => {
          if (resp && resp.status === 200 && resp.type === "basic") {
            const clone = resp.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return resp;
        })
        .catch(() =>
          caches.match(event.request).then((cached) => cached || caches.match("./index.html"))
        )
    );
    return;
  }

  // Cache-First for immutable fonts & icons
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((resp) => {
        if (resp && resp.status === 200 && resp.type === "basic") {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        }
        return resp;
      });
    })
  );
});
