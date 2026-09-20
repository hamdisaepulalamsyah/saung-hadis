// ==========================================================================
// SAUNG HADIS — SERVICE WORKER PURGE & UNREGISTER KILL-SWITCH
// This script unregisters the service worker and purges all CacheStorage
// so browsers always load fresh assets directly from the network.
// ==========================================================================

self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          console.log('[SW-KillSwitch] Deleting cache:', key);
          return caches.delete(key);
        })
      );
    }).then(() => {
      return self.clients.claim();
    }).then(() => {
      return self.registration.unregister();
    }).catch((err) => {
      console.warn('[SW-KillSwitch] Purge non-fatal error:', err);
    })
  );
});

// Pass-through all fetch requests directly to network without intercepting
self.addEventListener('fetch', (event) => {
  event.respondWith(fetch(event.request));
});
