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

// ==========================================================================
// KUTUB SHOWCASE CAROUSEL CONTROLLER (Auto-Scrolling Cards & Gestures)
// Diadaptasi dari konsep SwiftUI Card Carousel untuk 9 Kitab Induk
// ==========================================================================
(function() {
  'use strict';

  var currentIndex = 0;
  var totalCards = 9;
  var autoScrollTimer = null;
  var INTERVAL_MS = 3800;
  var isPaused = false;
  var startX = 0;
  var currentX = 0;
  var isDragging = false;

  function animateRollingCount(el, targetNum, suffix) {
    if (!el || !isFinite(targetNum)) return;
    var startNum = 0;
    var duration = 380;
    var startTime = null;

    function step(timestamp) {
      if (!startTime) startTime = timestamp;
      var progress = Math.min((timestamp - startTime) / duration, 1);
      var easeOut = 1 - Math.pow(1 - progress, 3);
      var current = Math.round(startNum + (targetNum - startNum) * easeOut);
      el.textContent = current.toLocaleString('id-ID') + (suffix ? ' ' + suffix : '');
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        el.textContent = targetNum.toLocaleString('id-ID') + (suffix ? ' ' + suffix : '');
      }
    }
    requestAnimationFrame(step);
  }

  function updateCarousel(idx, animate) {
    if (typeof animate === 'undefined') animate = true;
    var track = document.getElementById('kutub-carousel-track');
    var capsulesWrap = document.getElementById('kctrl-capsules');
    if (!track) return;

    currentIndex = (idx + totalCards) % totalCards;
    track.style.transition = animate ? 'transform 0.42s cubic-bezier(0.2, 0.9, 0.3, 1)' : 'none';
    track.style.transform = 'translate3d(-' + (currentIndex * 100) + '%, 0, 0)';

    // Motion-Primitives: Animated Sliding Number / Rolling Counter pada pill kartu aktif
    if (animate && track.children && track.children[currentIndex]) {
      var activeCard = track.children[currentIndex];
      var pill = activeCard.querySelector('.kcard-count-pill');
      if (pill) {
        var rawText = pill.getAttribute('data-raw-count') || pill.textContent;
        pill.setAttribute('data-raw-count', rawText);
        var match = String(rawText).match(/([\d.]+)\s*(.*)$/);
        if (match) {
          var targetNum = parseInt(match[1].replace(/\./g, ''), 10);
          if (isFinite(targetNum)) {
            animateRollingCount(pill, targetNum, match[2]);
          }
        }
      }
    }

    // Update kapsul dinamis
    if (capsulesWrap) {
      var capsules = capsulesWrap.querySelectorAll('.kctrl-capsule-item');
      capsules.forEach(function(cap, i) {
        if (i === currentIndex) {
          cap.classList.add('active');
          cap.setAttribute('aria-selected', 'true');
        } else {
          cap.classList.remove('active');
          cap.setAttribute('aria-selected', 'false');
        }
      });
    }
  }

  window.advanceKutubCard = function(delta, manual) {
    updateCarousel(currentIndex + delta, true);
    if (manual) restartTimer();
  };

  window.setKutubCardIndex = function(idx) {
    updateCarousel(idx, true);
    restartTimer();
  };

  function startTimer() {
    stopTimer();
    var reduceMotion = false;
    try {
      reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    } catch (_) {}
    if (reduceMotion) return;

    autoScrollTimer = setInterval(function() {
      if (!isPaused) {
        updateCarousel(currentIndex + 1, true);
      }
    }, INTERVAL_MS);
  }

  function stopTimer() {
    if (autoScrollTimer) {
      clearInterval(autoScrollTimer);
      autoScrollTimer = null;
    }
  }

  function restartTimer() {
    stopTimer();
    startTimer();
  }

  // Watermelon UI: Segmented Sliding Indicator synchronization
  function syncSlidingPill() {
    var pill = document.getElementById('kutub-sliding-pill');
    var activeBtn = document.querySelector('.kutub-view-toggles .kutub-toggle-btn.active');
    if (!pill || !activeBtn) return;
    pill.style.transform = 'translate3d(' + activeBtn.offsetLeft + 'px, 0, 0)';
    pill.style.width = activeBtn.offsetWidth + 'px';
  }

  // Pengganti tampilan: 'carousel' (Sorotan) vs 'grid' (Semua 9)
  window.setKutubView = function(mode) {
    var carWrap = document.getElementById('kutub-carousel-wrap');
    var gridStage = document.getElementById('kutub-grid-stage');
    var btnCar = document.getElementById('btn-view-carousel');
    var btnGrid = document.getElementById('btn-view-grid');
    if (!carWrap || !gridStage) return;

    if (mode === 'grid') {
      carWrap.style.display = 'none';
      gridStage.style.display = 'grid';
      if (btnCar) {
        btnCar.classList.remove('active');
        btnCar.setAttribute('aria-selected', 'false');
      }
      if (btnGrid) {
        btnGrid.classList.add('active');
        btnGrid.setAttribute('aria-selected', 'true');
      }
      syncSlidingPill();
      stopTimer();
    } else {
      carWrap.style.display = 'block';
      gridStage.style.display = 'none';
      if (btnCar) {
        btnCar.classList.add('active');
        btnCar.setAttribute('aria-selected', 'true');
      }
      if (btnGrid) {
        btnGrid.classList.remove('active');
        btnGrid.setAttribute('aria-selected', 'false');
      }
      syncSlidingPill();
      updateCarousel(currentIndex, false);
      startTimer();
    }
  };

  // Motion-Primitives: Text Loop / Morphing Subtitle
  function initHeroTextLoop() {
    var el = document.getElementById('hero-morph-text');
    if (!el) return;
    var phrases = [
      'Kajian silsilah sanad, takhrij riwayat, dan derajat hadis berdasarkan Kutubut Tis‘ah.',
      'Telusuri 62.000+ hadis dengan matan Arab otentik & terjemahan resmi.',
      'Eksplorasi biografi rawi, jarh wa ta‘dil, dan validasi sanad berstandar turāts.'
    ];
    var pIdx = 0;
    setInterval(function() {
      if (document.hidden) return;
      el.classList.add('morph-out');
      setTimeout(function() {
        pIdx = (pIdx + 1) % phrases.length;
        el.textContent = phrases[pIdx];
        el.classList.remove('morph-out');
        el.classList.add('morph-in');
        setTimeout(function() {
          el.classList.remove('morph-in');
        }, 340);
      }, 320);
    }, 4600);
  }

  // Iconly Pro: Micro-interaction animation helpers
  window.animateBookmarkPop = function(btn) {
    if (!btn) return;
    btn.classList.add('bookmarked-pop');
    setTimeout(function() {
      btn.classList.remove('bookmarked-pop');
    }, 400);
  };

  // Pasang gesture sentuh & mouse drag
  function initEvents() {
    var wrap = document.getElementById('kutub-carousel-wrap');
    if (!wrap) return;

    wrap.addEventListener('mouseenter', function() { isPaused = true; });
    wrap.addEventListener('mouseleave', function() { isPaused = false; });

    // Touch support (ponsel & tablet)
    wrap.addEventListener('touchstart', function(e) {
      isPaused = true;
      isDragging = true;
      startX = e.touches[0].clientX;
      currentX = startX;
    }, { passive: true });

    wrap.addEventListener('touchmove', function(e) {
      if (!isDragging) return;
      currentX = e.touches[0].clientX;
    }, { passive: true });

    wrap.addEventListener('touchend', function() {
      if (!isDragging) return;
      isDragging = false;
      var diff = currentX - startX;
      if (Math.abs(diff) > 36) {
        if (diff < 0) {
          advanceKutubCard(1, true); // Swipe kiri -> next
        } else {
          advanceKutubCard(-1, true); // Swipe kanan -> prev
        }
      }
      setTimeout(function() { isPaused = false; }, 1200);
    });

    // Keyboard accessibility (Panah Kiri / Kanan saat fokus di carousel)
    wrap.addEventListener('keydown', function(e) {
      if (e.key === 'ArrowRight') {
        advanceKutubCard(1, true);
        e.preventDefault();
      } else if (e.key === 'ArrowLeft') {
        advanceKutubCard(-1, true);
        e.preventDefault();
      }
    });

    window.addEventListener('resize', syncSlidingPill);
  }

  // Buat 9 kapsul indikator
  function initCapsules() {
    var wrap = document.getElementById('kctrl-capsules');
    if (!wrap) return;
    wrap.innerHTML = '';
    for (var i = 0; i < totalCards; i++) {
      (function(idx) {
        var cap = document.createElement('div');
        cap.className = 'kctrl-capsule-item' + (idx === 0 ? ' active' : '');
        cap.setAttribute('role', 'tab');
        cap.setAttribute('tabindex', '0');
        cap.setAttribute('aria-selected', idx === 0 ? 'true' : 'false');
        cap.setAttribute('aria-label', 'Pilih kitab ke-' + (idx + 1));
        cap.onclick = function() { setKutubCardIndex(idx); };
        cap.onkeydown = function(e) {
          if (e.key === 'Enter' || e.key === ' ') {
            setKutubCardIndex(idx);
            e.preventDefault();
          }
        };
        wrap.appendChild(cap);
      })(i);
    }
  }

  function init() {
    initCapsules();
    initEvents();
    updateCarousel(0, false);
    syncSlidingPill();
    initHeroTextLoop();
    startTimer();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

