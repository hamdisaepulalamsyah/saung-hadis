const CACHE_NAME = "saung-hadis-cache-v39";

// Core app shell — cached at install so the PWA opens instantly, even offline.
const APP_ASSETS = [
  './',
  './index.html',
  './index.css?v=32',
  './app.js?v=36',
  './hadis_search_index_slim.js?v=3',
  './parallel_index.js?v=3',
  './rawi_index_compact.js?v=3',
  './rawi_bios.js?v=3',
  './ai_translations_by_id.js?v=3',
  './manifest.json',
  './hadith_library_bg.webp',
  './icon_512.png'
];

// Cross-origin origins that should be cached for a fully styled offline experience.
const FONT_ORIGINS = ['https://fonts.googleapis.com', 'https://fonts.gstatic.com'];

// Huge data files are handled by the app via IndexedDB — never let the SW cache
// them, otherwise we duplicate ~115 MB and risk exhausting the storage quota.
const NO_CACHE_PATTERNS = ['/hadis_db.json', '/hadis_search_index.json'];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            console.log('[SW] Deleting old cache:', key);
            return caches.delete(key);
          }
        })
      );
    }).then(() => {
      // Force all open tabs to reload with new assets
      return self.clients.matchAll().then(clients => {
        clients.forEach(client => client.navigate(client.url));
      });
    }).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);

  // Big database files: let the request pass through untouched (IndexedDB owns them).
  if (NO_CACHE_PATTERNS.some((p) => url.pathname.endsWith(p))) {
    return;
  }

  // Web fonts: stale-while-revalidate so offline keeps the real typography.
  if (FONT_ORIGINS.includes(url.origin)) {
    e.respondWith(staleWhileRevalidate(req, CACHE_NAME));
    return;
  }

  // HTML navigations: network-first, fall back to the cached app shell when offline.
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).catch(() =>
        caches.match('./index.html').then((r) => r || offlineFallback())
      )
    );
    return;
  }

  // Sanad/hadith detail chunks: cache-first (works offline for previously opened hadiths).
  if (url.pathname.includes('/chunks/')) {
    e.respondWith(cacheFirst(req, CACHE_NAME));
    return;
  }

  // Static assets (app.js, index.css, images): network-first with cache fallback.
  e.respondWith(networkFirst(req, CACHE_NAME));
});

async function networkFirst(req, cacheName) {
  const cache = await caches.open(cacheName);
  try {
    const network = await fetch(req);
    if (network && network.status === 200) {
      cache.put(req, network.clone());
    }
    return network;
  } catch (err) {
    const cached = await cache.match(req);
    return cached || new Response('', { status: 503, statusText: 'Offline' });
  }
}

async function cacheFirst(req, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(req);
  if (cached) return cached;
  try {
    const network = await fetch(req);
    if (network && network.status === 200) {
      cache.put(req, network.clone());
    }
    return network;
  } catch (err) {
    // Let the app's own IndexedDB fallback handle missing chunks cleanly.
    return new Response('', { status: 503, statusText: 'Offline' });
  }
}

async function staleWhileRevalidate(req, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(req);
  const network = fetch(req)
    .then((res) => {
      if (res && (res.status === 200 || res.type === 'opaque')) {
        cache.put(req, res.clone());
      }
      return res;
    })
    .catch(() => cached);
  return cached || network;
}

function offlineFallback() {
  return new Response(
    '<!DOCTYPE html><html lang="id"><head><meta charset="UTF-8">' +
    '<meta name="viewport" content="width=device-width, initial-scale=1.0">' +
    '<title>Saung Hadis — Offline</title>' +
    '<style>body{font-family:system-ui,sans-serif;background:#f5f5f7;color:#1d1d1f;' +
    'display:flex;min-height:100vh;align-items:center;justify-content:center;text-align:center;margin:0}' +
    '.box{padding:2rem;max-width:360px}.em{font-size:3rem;margin-bottom:1rem}</style></head>' +
    '<body><div class="box"><div class="em">📴</div>' +
    '<h1>Sedang Offline</h1>' +
    '<p>Sambungan internet terputus. Buka kembali Saung Hadis saat Anda kembali online, ' +
    'atau gunakan hadis yang sudah dimuat sebelumnya.</p></div></body></html>',
    { headers: { 'Content-Type': 'text/html; charset=utf-8' }, status: 503, statusText: 'Offline' }
  );
}
