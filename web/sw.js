const CACHE_NAME = "alodai-pwa-v19";
const ASSETS = [
  "./",
  "./index.html",
  "./styles.css",
  "./config.js",
  "./weather-locations.js",
  "./weather.js",
  "./recipes.js",
  "./translate.js",
  "./app.js",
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
    /(?:index\.html|app\.js|weather-locations\.js|weather\.js|recipes\.js|translate\.js|styles\.css|config\.js|\.json)$/.test(pathname)
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting())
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
  // Ignore cross-origin requests (e.g. Open-Meteo API goes straight to network)
  if (reqUrl.origin !== self.location.origin) return;

  if (isCoreNetworkFirst(reqUrl.pathname)) {
    // Network-First for core HTML/JS/CSS/JSON so phone picks up updates immediately, fallback to cache offline
    event.respondWith(
      fetch(event.request)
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
