// ==========================================================================
// SARAN PERBAIKAN EJAAN NAMA KITAB — Saung Hadis
// ==========================================================================
// Tujuan: membantu pengguna yang salah ketik nama kitab (mis. "bukhori"),
//         TANPA pernah mengubah/mencampur hasil pencarian.
//
// PRINSIP KESELAMATAN (kesepakatan pemilik proyek):
//   1. HANYA menyasar 9 NAMA KITAB yang pasti (Kutubut Tis'ah).
//   2. TIDAK menyentuh nama perawi — mencampur nama (Hasan/Husain) merusak
//      integritas sanad.
//   3. HANYA memberi SARAN teks (informatif). Tidak pernah memfilter/mengubah
//      daftar hasil. Pengguna yang memutuskan.
//   4. Ada daftar PENGECUALIAN untuk kata yang mirip nama kitab tapi berbeda
//      makna (mis. "maliki" = madzhab, bukan typo "Malik").
//
// Dipakai oleh app.js saat hasil pencarian KOSONG.
// ==========================================================================
(function (global) {
  'use strict';

  // 9 kitab Kutubut Tis'ah — diambil dari field `sources` data nyata.
  var KITAB = [
    'Abu Dawud', 'Ahmad', 'Bukhari', 'Darimi',
    'Ibnu Majah', 'Malik', 'Muslim', 'Nasai', 'Tirmidzi'
  ];

  // kata yang MIRIP nama kitab tapi MAKNANYA BEDA -> jangan pernah disarankan.
  var PENGECUALIAN = [
    'maliki',    // Madzhab Maliki
    'muslimah',  // perempuan muslim
    'muslimin',  // jamak muslim
    'ahmadiyah'  // nama kelompok
  ];

  // kunci pembanding: buang diakritik & tanda, rapikan spasi.
  // SENGAJA tidak mengubah huruf vokal (agar identitas tidak tercampur).
  function kunci(t) {
    if (t === null || t === undefined) return '';
    return String(t).toLowerCase().trim()
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9\s]/g, '')
      .replace(/\s+/g, ' ');
  }

  // jarak edit Levenshtein (untuk mendeteksi typo ringan)
  function lev(a, b) {
    var m = a.length, n = b.length;
    if (!m) return n;
    if (!n) return m;
    var prev = [];
    for (var i = 0; i <= n; i++) prev[i] = i;
    for (var r = 1; r <= m; r++) {
      var cur = [r];
      for (var c = 1; c <= n; c++) {
        cur[c] = Math.min(
          prev[c] + 1,
          cur[c - 1] + 1,
          prev[c - 1] + (a[r - 1] === b[c - 1] ? 0 : 1)
        );
      }
      prev = cur;
    }
    return prev[n];
  }

  var KUNCI_KITAB = KITAB.map(function (k) { return { resmi: k, kunci: kunci(k) }; });
  var SET_PENGECUALIAN = {};
  PENGECUALIAN.forEach(function (k) { SET_PENGECUALIAN[kunci(k)] = true; });

  /**
   * Beri saran nama kitab bila `query` terlihat seperti typo.
   * @param {string} query
   * @returns {string|null} nama kitab resmi, atau null bila tidak ada saran aman
   */
  function saranKitab(query) {
    var q = kunci(query);
    if (!q || q.length < 3) return null;
    if (SET_PENGECUALIAN[q]) return null;
    var terbaik = null, jarakTerbaik = 99;
    for (var i = 0; i < KUNCI_KITAB.length; i++) {
      var k = KUNCI_KITAB[i];
      if (k.kunci === q) return null;            // sudah benar, tak perlu saran
      var d = lev(q, k.kunci);
      // syarat KETAT: jarak <= 2 dan selisih panjang <= 1
      if (d <= 2 && Math.abs(q.length - k.kunci.length) <= 1 && d < jarakTerbaik) {
        jarakTerbaik = d;
        terbaik = k.resmi;
      }
    }
    return terbaik;
  }

  global.SaungSaranEjaan = {
    saranKitab: saranKitab,
    daftarKitab: KITAB.slice(),
    // diekspos untuk pengujian
    _kunci: kunci,
    _lev: lev
  };
})(typeof window !== 'undefined' ? window : globalThis);
