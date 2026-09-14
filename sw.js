const CACHE_NAME = "saung-hadis-cache-v78";
const EXPECTED_VERSION = "saung-hadis-cache-v78";

// Core app shell — lightweight assets only (zero render blocking)
const APP_ASSETS = [
  './',
  './index.html',
  './index.css?v=78',
  './app.js?v=78',
  './manifest.json',
  './hadith_library_bg.webp',
  './icon_512.png'
];

const FONT_ORIGINS = ['https://fonts.googleapis.com', 'https://fonts.gstatic.com'];
const NO_CACHE_PATTERNS = ['/hadis_search_index_slim.json'];

// INSTALL: cache each asset individually so one failure doesn't kill the whole install
self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        return Promise.allSettled(
          APP_ASSETS.map((url) =>
            cache.add(url).catch((err) => {
              console.warn('[SW] Failed to cache:', url, err.message);
            })
          )
        );
      })
      .then(() => self.skipWaiting())
  );
});

// ACTIVATE: delete old caches immediately and take control
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => {
        return Promise.all(
          keys
            .filter((k) => k !== CACHE_NAME)
            .map((k) => {
              console.log('[SW] Deleting old cache:', k);
              return caches.delete(k);
            })
        );
      })
      .then(() => self.clients.claim())
      .then(() => {
        return self.clients.matchAll({ type: 'window' }).then((clients) => {
          clients.forEach((c) => c.postMessage({ type: 'SW_UPDATED', version: EXPECTED_VERSION }));
        });
      })
  );
});

// FETCH: custom routing strategies
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // CRITICAL: NEVER intercept cross-origin requests (e.g. dashboard.saunghadis.web.id)
  // Let the browser handle external requests natively!
  if (url.origin !== self.location.origin && !FONT_ORIGINS.includes(url.origin)) {
    return;
  }

  // Big database files: pass through (IndexedDB owns them)
  if (NO_CACHE_PATTERNS.some((p) => url.pathname.endsWith(p))) return;

  // Web fonts: stale-while-revalidate
  if (FONT_ORIGINS.includes(url.origin)) {
    e.respondWith(staleWhileRevalidate(req, CACHE_NAME));
    return;
  }

  // HTML navigations: serve cached index.html immediately (instant TTFB < 5ms), update in background
  if (req.mode === 'navigate') {
    e.respondWith(
      caches.match('./index.html').then((cached) => {
        const netFetch = fetch('./index.html').then((networkRes) => {
          if (networkRes && networkRes.status === 200) {
            const resCopy = networkRes.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put('./index.html', resCopy).catch(() => {}));
          }
          return networkRes;
        }).catch(() => null);

        if (cached) {
          return cached;
        }
        return netFetch.then((res) => res || offlineFallback());
      })
    );
    return;
  }

  // Chunks: cache-first with background update (so old data doesn't persist forever)
  if (url.pathname.includes('/chunks/')) {
    e.respondWith(cacheFirstWithUpdate(req, CACHE_NAME));
    return;
  }

  // Static assets (app.js, index.css, images): network-first
  e.respondWith(networkFirst(req, CACHE_NAME));
});

async function networkFirst(req, cacheName) {
  try {
    const network = await fetch(req);
    if (network && network.status === 200) {
      const copy = network.clone();
      caches.open(cacheName).then(cache => cache.put(req, copy).catch(() => {})).catch(() => {});
    }
    return network;
  } catch (err) {
    const cached = await caches.match(req);
    return cached || new Response('', { status: 503, statusText: 'Offline' });
  }
}

// Cache-first but also update in background so stale data doesn't persist
async function cacheFirstWithUpdate(req, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(req);
  if (cached) {
    fetch(req).then(network => {
      if (network && network.status === 200) {
        cache.put(req, network).catch(() => {});
      }
    }).catch(() => {});
    return cached;
  }
  // No cache yet — wait for network
  try {
    const network = await fetch(req);
    if (network && network.status === 200) {
      const copy = network.clone();
      cache.put(req, copy).catch(() => {});
    }
    return network;
  } catch (err) {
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
    '<style>body{font-family:system-ui,sans-serif;background:#fafafa;color:#09090b;' +
    'display:flex;min-height:100vh;align-items:center;justify-content:center;text-align:center;margin:0}' +
    '.box{padding:2rem;max-width:360px}.em{font-size:3rem;margin-bottom:1rem}</style></head>' +
    '<body><div class="box"><div class="em">📴</div>' +
    '<h1>Sedang Offline</h1>' +
    '<p>Sambungan internet terputus. Buka kembali Saung Hadis saat Anda kembali online.</p></div></body></html>',
    { headers: { 'Content-Type': 'text/html; charset=utf-8' }, status: 503, statusText: 'Offline' }
  );
}
