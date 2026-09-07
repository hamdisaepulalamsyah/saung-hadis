const CACHE_NAME = "saung-hadis-cache-v64";
const EXPECTED_VERSION = "saung-hadis-cache-v64";

// Core app shell — lightweight assets only (zero render blocking)
const APP_ASSETS = [
  './',
  './index.html',
  './index.css?v=64',
  './app.js?v=64',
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

// ACTIVATE: delete old caches + force all tabs to reload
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
      return self.clients.matchAll().then(clients => {
        clients.forEach(client => {
          // Tell the client to check its version
          client.postMessage({ type: 'SW_UPDATED', version: EXPECTED_VERSION });
          client.navigate(client.url);
        });
      });
    }).then(() => self.clients.claim())
  );
});

// FETCH: handle different request types
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Big database files: pass through (IndexedDB owns them)
  if (NO_CACHE_PATTERNS.some((p) => url.pathname.endsWith(p))) return;

  // Web fonts: stale-while-revalidate
  if (FONT_ORIGINS.includes(url.origin)) {
    e.respondWith(staleWhileRevalidate(req, CACHE_NAME));
    return;
  }

  // HTML navigations: network-first (always get latest index.html)
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then(res => {
          if (res && res.status === 200) {
            const resCopy = res.clone();
            caches.open(CACHE_NAME).then(c => {
              c.put('./index.html', resCopy).catch(() => {});
            }).catch(() => {});
          }
          return res;
        })
        .catch(() => caches.match('./index.html').then((r) => r || offlineFallback()))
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
