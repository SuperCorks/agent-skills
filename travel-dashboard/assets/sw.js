const scope = self.registration.scope;
const cachePrefix = "travel-dashboard:" + scope + ":";
const cacheName = cachePrefix + REVISION;
const indexUrl = new URL("index.html", scope).href;
const cachedUrls = new Set([indexUrl, ...FILES.map((file) => new URL(file, scope).href)]);

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName);
    const requests = [...cachedUrls].map((url) => new Request(url, { cache: "reload", redirect: "error" }));
    await cache.addAll(requests);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter((name) => name.startsWith(cachePrefix) && name !== cacheName)
      .map((name) => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (!url.href.startsWith(scope)) return;
  const isEntry = url.origin + url.pathname === scope || url.origin + url.pathname === indexUrl;
  const key = isEntry ? indexUrl : url.href;
  if (!cachedUrls.has(key)) return;

  event.respondWith(fetch(event.request).catch(async () =>
    await caches.match(key, { cacheName }) || Response.error()
  ));
});

self.addEventListener("message", (event) => {
  if (event.data !== "offline-revision") return;
  event.waitUntil((async () => {
    const cachedPage = await caches.match(indexUrl, { cacheName });
    if (cachedPage) event.source?.postMessage({ revision: REVISION });
  })());
});
