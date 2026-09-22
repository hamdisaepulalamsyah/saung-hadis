// ==========================================================================
// SAUNG HADIS — ANIMASI (Fase 21, v133)
// --------------------------------------------------------------------------
// Anime.js v4 dimuat LAZY (dinamis, setelah halaman tampil) supaya:
//   1) first paint tetap cepat — 0 KB di jalur kritis
//   2) offline tetap aman — kalau gagal unduh, animasi dilewati (no-op)
//   3) bisa dimatikan total tanpa mengganggu app.js
//
// Aturan proyek yang dipatuhi:
//   - Hormati prefers-reduced-motion (aksesibilitas, WAJIB).
//   - Tidak menyentuh warna/ukuran data — hanya opacity & transform.
//   - Tidak ada animasi yang menghalangi pembacaan matan/sanad.
// ==========================================================================
(function () {
  'use strict';

  var ANIME_URL = 'https://cdn.jsdelivr.net/npm/animejs@4.0.0/+esm';

  // ---- Gerbang aksesibilitas & kondisi lingkungan --------------------------
  function userPrefersReducedMotion() {
    try {
      return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    } catch (_) {
      return false;
    }
  }

  // Kalau ada tab tersembunyi / halaman tidak aktif, animasi tetap jalan
  // saat kembali terlihat — tapi kita hindari kerja berlebih.
  var reduced = userPrefersReducedMotion();
  if (reduced) {
    // Tidak ada animasi sama sekali. Semua fungsi jadi no-op.
    var noopApi = {
      enabled: false,
      reason: 'prefers-reduced-motion',
      countUp: function () {},
      staggerCards: function () {},
      revealOrbChain: function () {},
      openTransition: function () {},
      closeTransition: function (el, done) { if (typeof done === 'function') done(); },
      refresh: function () {},
      ready: Promise.resolve(false)
    };
    window.SaungAnim = noopApi;
    return;
  }

  // ---- Unduh anime.js saat idle (tidak menghambat render) ----------------
  var anime = null;
  var loadPromise = null;
  var loaded = false;

  function loadAnime() {
    if (loadPromise) return loadPromise;
    loadPromise = import(ANIME_URL)
      .then(function (mod) {
        anime = mod;
        loaded = true;
        // Tandai <html> supaya CSS mematikan animasi cadangan (.orb-enter-css)
        // — mencegah animasi ganda yang saling bertabrakan.
        try { document.documentElement.classList.add('anim-js'); } catch (_) {}
        return true;
      })
      .catch(function (err) {
        // Offline / CDN gagal / CSP blokir → animasi dilewati, web tetap utuh.
        // Animasi cadangan CSS (.orb-enter-css) tetap jalan karena <html>
        // TIDAK diberi kelas .anim-js.
        try { console.warn('[SaungAnim] anime.js gagal dimuat, animasi dilewati:', err && err.message); } catch (_) {}
        return false;
      });
    return loadPromise;
  }

  // Mulai unduh setelah halaman selesai render (idle) — tidak blokir apa pun.
  function scheduleLoad() {
    var run = function () { loadAnime(); };
    if ('requestIdleCallback' in window) {
      requestIdleCallback(run, { timeout: 4000 });
    } else {
      setTimeout(run, 1600);
    }
  }

  // ---- Bila anime.js belum siap, JANGAN hilangkan konten ------------------
  // Animasi bersifat "pemanis": elemen harus sudah terlihat tanpa JS.
  // Jadi semua fungsi di bawah hanya berjalan bila anime.js benar-benar siap.
  function ready(fn) {
    if (loaded) { fn(); return; }
    var p = loadPromise || loadAnime(); // mulai unduh bila belum dijadwalkan
    p.then(function (ok) { if (ok && loaded) fn(); });
  }

  // ---- Efek 1: hitung naik angka kitab (.kutub-count) --------------------
  // Teks asli: "7.563 Hadis" → angka naik dari 0, suffix "Hadis" dipertahankan.
  var countedSet = typeof WeakSet === 'function' ? new WeakSet() : null;

  function parseCountText(text) {
    var m = String(text || '').match(/([\d.]+)\s*(.*)$/);
    if (!m) return null;
    var num = parseInt(m[1].replace(/\./g, ''), 10);
    if (!isFinite(num)) return null;
    return { num: num, suffix: (m[2] || '').trim() };
  }

  function countUp(root) {
    if (reduced) return;
    var scope = root || document;
    var els = scope.querySelectorAll('.kutub-count');
    if (!els.length) return;
    ready(function () {
      els.forEach(function (el) {
        if (countedSet && countedSet.has(el)) return;
        var parsed = parseCountText(el.textContent);
        if (!parsed) return;
        if (countedSet) countedSet.add(el);
        // Simpan teks final supaya pembaca layar / tanpa-JS tetap benar.
        el.setAttribute('data-count-final', el.textContent);
        var obj = { v: 0 };
        anime.animate(obj, {
          v: parsed.num,
          duration: 1100,
          ease: anime.eases.outCubic || 'out(3)',
          onUpdate: function () {
            var n = Math.round(obj.v);
            el.textContent = n.toLocaleString('id-ID') + (parsed.suffix ? ' ' + parsed.suffix : '');
          },
          onComplete: function () {
            el.textContent = parsed.num.toLocaleString('id-ID') + (parsed.suffix ? ' ' + parsed.suffix : '');
          }
        });
      });
    });
  }

  // ---- Efek 2: hasil pencarian muncul berurutan (stagger) ----------------
  function staggerCards(root, selector) {
    if (reduced) return;
    var scope = root || document;
    var cards = scope.querySelectorAll(selector || '.result-card');
    if (!cards.length) return;
    // Batasi jumlah agar daftar panjang tidak terasa lambat.
    var list = Array.prototype.slice.call(cards, 0, 12);
    ready(function () {
      anime.animate(list, {
        opacity: [0, 1],
        translateY: [10, 0],
        duration: 360,
        delay: anime.stagger(46),
        ease: 'out(2)'
      });
    });
  }

  // ---- Efek 3: rantai sanad tumbuh bertahap ------------------------------
  function revealOrbChain(root) {
    if (reduced) return;
    var scope = root || document;
    var nodes = scope.querySelectorAll('.orb-node');
    if (!nodes.length) return;
    ready(function () {
      anime.animate(nodes, {
        opacity: [0, 1],
        translateY: [8, 0],
        duration: 320,
        delay: anime.stagger(52),
        ease: 'out(2)'
      });
    });
  }

  // ---- Efek 4: transisi buka/tutup (mode baca, bottom sheet) -------------
  // Hanya memakai opacity + transform, dan SELALU mengakhiri di keadaan
  // "terlihat" supaya tidak pernah menyembunyikan konten.
  function openTransition(el) {
    if (reduced || !el) return;
    ready(function () {
      anime.animate(el, {
        opacity: [0, 1],
        scale: [0.985, 1],
        duration: 240,
        ease: 'out(2)'
      });
    });
  }

  function closeTransition(el, done) {
    if (reduced || !el || typeof done !== 'function') {
      if (typeof done === 'function') done();
      return;
    }
    ready(function () {
      anime.animate(el, {
        opacity: [1, 0],
        scale: [1, 0.99],
        duration: 160,
        ease: 'in(2)',
        onComplete: done
      });
    });
  }

  // ---- Pemicu ulang setelah konten dinamis muncul ------------------------
  function refresh() {
    if (reduced) return;
    countUp();
    revealOrbChain();
  }

  // ---- API publik --------------------------------------------------------
  var api = {
    enabled: true,
    reason: null,
    countUp: countUp,
    staggerCards: staggerCards,
    revealOrbChain: revealOrbChain,
    openTransition: openTransition,
    closeTransition: closeTransition,
    refresh: refresh
  };
  // `ready` harus selalu mencerminkan unduhan yang sebenarnya — bukan nilai
  // yang dikunci saat skrip dimuat. Pakai getter supaya panggilan awal
  // (sebelum scheduleLoad jalan) tetap menunggu unduhan yang benar.
  Object.defineProperty(api, 'ready', {
    enumerable: true,
    get: function () { return loadPromise || loadAnime(); }
  });
  window.SaungAnim = api;

  // Kalau pengguna mengubah preferensi OS, hormati seketika.
  try {
    var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    var onChange = function (e) {
      reduced = e.matches;
      if (window.SaungAnim) window.SaungAnim.enabled = !reduced;
    };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  } catch (_) {}

  scheduleLoad();
})();
