const CACHE_NAME = 'saung-hadis-cache-v13';
const ASSETS_TO_CACHE = [
  './',
  './index.html',
  './index.css',
  './app.js',
  './manifest.json',
  './hadith_library_bg.webp',
  './icon_512.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(ASSETS_TO_CACHE);
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    })
  );
  self.clients.claim();
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  
  // Network-first untuk index.html/root dengan cache-bust (?swv) agar tidak pernah menyajikan
  // copy lama (mem-bypass cache/proxy). Tidak di-cache agar selalu fresh saat online.
  if (url.pathname === '/' || url.pathname.endsWith('/index.html') || url.pathname === '/index.html') {
    const bustedUrl = e.request.url + (e.request.url.includes('?') ? '&' : '?') + 'swv=13';
    e.respondWith(
      fetch(bustedUrl).then((networkResponse) => {
        return networkResponse;
      }).catch(() => {
        return caches.match(e.request);
      })
    );
    return;
  }

  // Dynamic cache for chunks and external hadith APIs
  if (url.pathname.includes('/chunks/') || url.pathname.includes('/books/')) {
    e.respondWith(
      caches.open(CACHE_NAME).then((cache) => {
        return cache.match(e.request).then((cachedResponse) => {
          if (cachedResponse) return cachedResponse;
          return fetch(e.request).then((networkResponse) => {
            if (networkResponse && networkResponse.status === 200) {
              cache.put(e.request, networkResponse.clone());
            }
            return networkResponse;
          }).catch(() => {
            // Fallback response when offline
            return new Response(JSON.stringify({ error: "Offline" }), {
              headers: { 'Content-Type': 'application/json' }
            });
          });
        });
      })
    );
    return;
  }
  
  // NETWORK-FIRST untuk aset statis utama (app.js, index.css, manifest, dll)
  // -> pembaruan langsung terlihat saat online; fallback cache saat offline
  e.respondWith(
    fetch(e.request).then((networkResponse) => {
      if (e.request.method === 'GET' && networkResponse.status === 200 && !url.protocol.startsWith('chrome-extension')) {
        const responseClone = networkResponse.clone();
        caches.open(CACHE_NAME).then((cache) => {
          cache.put(e.request, responseClone);
        });
      }
      return networkResponse;
    }).catch(() => {
      return caches.match(e.request).then((cachedResponse) => {
        if (cachedResponse) return cachedResponse;
        return new Response('', { status: 503, statusText: 'Offline' });
      });
    })
  );
});
