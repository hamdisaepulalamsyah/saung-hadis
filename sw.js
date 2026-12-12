// ==========================================================================
// SAUNG HADIS — PWA SERVICE WORKER (Network-First App Shell + Offline Cache)
// ==========================================================================
const CACHE_NAME = 'saung-hadis-v291';
const PRECACHE_URLS = [
  './',
  './index.html',
  './manifest.json',
  './brand/favicon.svg'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache giant monolithic DB files (handled via IndexedDB)
  if (
    url.pathname.endsWith('hadis_db.json') ||
    url.pathname.endsWith('hadis_search_index.json') ||
    url.pathname.endsWith('hadis_search_index.js')
  ) {
    return;
  }

  // Cache-First for immutable chunks, brand assets, and versioned data scripts
  const isImmutableChunk = url.pathname.includes('/chunks/') || url.pathname.includes('/brand/');
  if (isImmutableChunk) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req).then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy));
          }
          return res;
        });
      })
    );
    return;
  }

  // Network-First for HTML, CSS, JS, etalase/bab.json (fresh online, works offline)
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req).then((cached) => cached || caches.match('./index.html')))
  );
});
