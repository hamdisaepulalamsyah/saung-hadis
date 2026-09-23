// ==========================================================================
// BASELINE UJI AKURASI PENCARIAN — Saung Hadis
// ==========================================================================
// Tujuan: merekam perilaku pencarian SEKARANG (sebelum diubah), memakai
// LOGIKA ASLI dari searchWorker.js. Baseline ini jadi patokan: setiap
// perubahan nanti TIDAK BOLEH menurunkan hasil yang sudah benar di sini.
//
// Prinsip: lebih baik 0 hasil daripada hasil SALAH (alat takhrij ilmiah).
// ==========================================================================
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = 'C:/Users/Pyxis/Documents/saung-hadis';

// ---------- logika ASLI dari searchWorker.js (disalin apa adanya) ----------
function normalizeArabic(text) {
  if (!text) return "";
  if (typeof text !== 'string') text = String(text);
  return text.trim()
    .replace(/[\u064B-\u0652]/g, "")
    .replace(/[أإآ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه")
    .toLowerCase();
}
function normalizeIndonesian(text) {
  if (!text) return "";
  if (typeof text !== 'string') text = String(text);
  if (!/[^\x20-\x7E]/.test(text)) {
    return text.toLowerCase().replace(/[-'`’‘]/g, "");
  }
  return text.toLowerCase().replace(/[-'`’‘]/g, "")
    .replace(/ṣ/g, "s").replace(/ḥ/g, "h").replace(/ṭ/g, "t").replace(/ḍ/g, "d").replace(/ẓ/g, "z")
    .replace(/ā/g, "a").replace(/ī/g, "i").replace(/ū/g, "u")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
}

// ---------- muat data nyata ----------
const chunkFiles = fs.readdirSync(path.join(ROOT, 'chunks')).filter(f => f.endsWith('.json'));
let DB = [];
for (const f of chunkFiles.slice(0, 3)) {   // 3 chunk pertama cukup untuk baseline
  try {
    const raw = JSON.parse(fs.readFileSync(path.join(ROOT, 'chunks', f), 'utf8'));
    const arr = Array.isArray(raw) ? raw : (raw.hadis || []);
    DB = DB.concat(arr);
  } catch (e) { /* lewati */ }
}
// siapkan field ternormalisasi (seperti yang dilakukan app.js saat sync)
for (const h of DB) {
  h._normArabic = normalizeArabic(h.arabic || '');
  h._normTerjemah = normalizeIndonesian(h.terjemah || '');
  h._normRawiAwal = normalizeIndonesian(h.rawi_awal || '');
  h._normSources = (h.sources || []).map(s => normalizeIndonesian(String(s)));
}

// ---------- mesin pencari: LOGIKA ASLI searchWorker ----------
function search(query, filter) {
  const normQ = normalizeArabic(query);
  const normIdQ = normalizeIndonesian(query);
  const hasArabic = /[\u0600-\u06FF]/.test(query);
  const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(query);
  const activeFilter = filter || 'all';
  const out = [];
  for (const h of DB) {
    const hasMatan = !!(h.arabic && h.arabic.trim());
    const hasTerjemah = !!(h.terjemah && h.terjemah.trim() && !h.terjemah.toLowerCase().includes('belum tersedia'));
    if (!hasMatan && !hasTerjemah) continue;
    let matchQ = false;
    if (hasArabic) {
      if (h._normArabic && h._normArabic.includes(normQ)) matchQ = true;
    }
    if (!matchQ && hasIndonesian) {
      if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) matchQ = true;
      else if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) matchQ = true;
      else if (h._normSources.some(s => s.includes(normIdQ))) matchQ = true;
    }
    if (matchQ) out.push(h.id);
  }
  return out;
}

// ---------- KASUS UJI ----------
// Tiap kasus: query, apa yang DIHARAPKAN, dan tingkat kepentingan.
const CASES = [
  // --- HARUS COCOK (kalau gagal = pengguna rugi) ---
  { q: 'عبد الله',        hope: 'match',  why: 'ada di banyak matan Bukhari' },
  { q: 'حدثنا',           hope: 'match',  why: 'potongan sanad paling umum' },
  { q: 'Bukhari',         hope: 'match',  why: 'nama kitab, tertulis di sources' },
  { q: 'menceritakan',    hope: 'match',  why: 'kata umum dalam terjemah' },
  { q: 'Aisyah',          hope: 'match',  why: 'nama perawi awal, ada di rawi_awal' },

  // --- HARUS TIDAK COCOK (kalau cocok = BAHAYA, hasil palsu) ---
  { q: 'zzzqqqxx',        hope: 'nomatch', why: 'kata tak ada, tidak boleh muncul apa pun' },
  { q: 'عبدالله',         hope: 'nomatch', why: 'ejaan tanpa spasi — SENGAJA belum didukung' },
  { q: 'bukhori',         hope: 'nomatch', why: 'ejaan awam — SENGAJA belum didukung' },

  // --- KASUS BATAS: harus COCOK karena memang ADA di teks (bukan fuzzy!) ---
  // 'shahih' muncul karena tertulis sungguhan: "Shahih Muslim", "keshahihannya".
  // Kalau ini berubah jadi nomatch, berarti normalisasi terlalu agresif = RUSAK.
  { q: 'shahih',          hope: 'match',  why: 'ADA di terjemah (bukan fuzzy) — lihat id=198,247' },
];

// ---------- jalankan ----------
const rows = [];
let pass = 0, fail = 0;
for (const c of CASES) {
  const res = search(c.q, 'all');
  const got = res.length > 0 ? 'match' : 'nomatch';
  const ok = got === c.hope;
  ok ? pass++ : fail++;
  rows.push({ q: c.q, hope: c.hope, got, n: res.length, ok, why: c.why });
}

// ---------- laporan ----------
console.log('=== BASELINE UJI AKURASI PENCARIAN (SEBELUM PERUBAHAN) ===');
console.log('data diuji : ' + DB.length + ' hadis (3 chunk pertama)');
console.log('kasus      : ' + CASES.length + '   LULUS: ' + pass + '   GAGAL: ' + fail);
console.log('');
console.log('q'.padEnd(20) + 'harap'.padEnd(10) + 'hasil'.padEnd(10) + 'n'.padEnd(6) + 'status');
console.log('-'.repeat(72));
for (const r of rows) {
  console.log(
    r.q.padEnd(20) + r.hope.padEnd(10) + r.got.padEnd(10) +
    String(r.n).padEnd(6) + (r.ok ? 'OK' : 'BEDA') + '  ' + r.why
  );
}
console.log('');
console.log('CATATAN: baris "BEDA" = perilaku yang DIKETAHUI & disengaja sekarang.');
console.log('Setelah perbaikan, baris ber-harap "match" tidak boleh berubah jadi nomatch.');
