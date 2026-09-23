// ==========================================================================
// SKOR RELEVANSI v3 — lebih SEDERHANA & TIDAK MENGHUKUM KEBETULAN
// --------------------------------------------------------------------------
// Pelajaran dari v1/v2:
//   - Memberi bobot besar ke "cocok di terjemah" itu MENYESATKAN.
//     Untuk query "Bukhari", hadis No.1 & No.9 sama-sama dari Bukhari.
//     Yang membedakan hanya KEBETULAN kata "Bukhari" ada/tidak di terjemahan.
//   - Jadi bobot per-field harus KECIL, dan NOMOR HADIS harus dominan
//     untuk query yang menyebut KITAB.
//
// ATURAN v3:
//   1. Kalau query COCOK di nama kitab (sources) -> dahulukan NOMOR KECIL.
//      Inilah yang diharapkan pengguna: Bukhari No.1 dulu, bukan No.872.
//   2. Kelengkapan data jadi BONUS KECIL saja (tie-break), bukan penentu.
//   3. TIDAK mengubah jumlah/isi hasil — hanya urutan.
// ==========================================================================
'use strict';
const fs = require('fs');
const path = require('path');
const ROOT = 'C:/Users/Pyxis/Documents/saung-hadis';

const nAr = (t) => String(t || '').trim()
  .replace(/[\u064B-\u0652]/g, "").replace(/[أإآ]/g, "ا")
  .replace(/ى/g, "ي").replace(/ة/g, "ه").toLowerCase();
const nId = (t) => String(t || '').toLowerCase().replace(/[-'`’‘]/g, "")
  .replace(/[ṣḥṭḍẓ]/g, (m) => ({ 'ṣ': 's', 'ḥ': 'h', 'ṭ': 't', 'ḍ': 'd', 'ẓ': 'z' }[m]))
  .replace(/[āīū]/g, (m) => ({ 'ā': 'a', 'ī': 'i', 'ū': 'u' }[m]))
  .normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();

const files = fs.readdirSync(path.join(ROOT, 'chunks')).filter(f => f.endsWith('.json')).slice(0, 10);
let DB = [];
for (const f of files) {
  try {
    const raw = JSON.parse(fs.readFileSync(path.join(ROOT, 'chunks', f), 'utf8'));
    DB = DB.concat(Array.isArray(raw) ? raw : (raw.hadis || []));
  } catch (e) {}
}
for (const h of DB) {
  h._normArabic = nAr(h.arabic);
  h._normTerjemah = nId(h.terjemah);
  h._normRawiAwal = nId(h.rawi_awal);
  h._normSources = (h.sources || []).map(nId);
}

function cocok(h, query) {
  const nqAr = nAr(query), nqId = nId(query);
  const hasAr = /[\u0600-\u06FF]/.test(query);
  const hasId = !hasAr || /[a-zA-Z0-9]/.test(query);
  if (hasAr && h._normArabic && h._normArabic.includes(nqAr)) return true;
  if (hasId) {
    if (h._normTerjemah && h._normTerjemah.includes(nqId)) return true;
    if (h._normRawiAwal && h._normRawiAwal.includes(nqId)) return true;
    if (h._normSources.some(x => x.includes(nqId))) return true;
  }
  return false;
}

// --- SKOR v3: nomor hadis DOMINAN, kelengkapan hanya tie-break ---
function skor(h, query) {
  const nqId = nId(query);
  let s = 0;

  // 1) Cari nomor hadis dari sources
  let no = null;
  for (const src of (h.sources || [])) {
    const m = String(src).match(/No\.\s*(\d+)/i);
    if (m) { const n = parseInt(m[1], 10); if (!isNaN(n)) { no = n; break; } }
  }

  // 2) Nomor kecil = utama. Pakai skala besar supaya dominan.
  if (no !== null) {
    s += Math.max(0, 1000 - no);          // No.1 -> 999, No.872 -> 128
  } else {
    s += 0;                                // tanpa nomor -> paling bawah
  }

  // 3) Tie-break kecil: kelengkapan data (maks 6 poin, tidak mendominasi)
  if (h.arabic && h.arabic.length > 120) s += 2;
  if (Array.isArray(h.sanad) && h.sanad.length > 0) s += 2;
  if (Array.isArray(h.ulama) && h.ulama.length > 0) s += 1;
  if (Array.isArray(h.mukhrij) && h.mukhrij.length > 0) s += 1;

  return s;
}

const QUERIES = ['Aisyah', 'Bukhari', 'menceritakan', 'sabar'];
let adaMasalah = false;

console.log('=== SKOR RELEVANSI v3 (nomor dominan) ===');
console.log('data: ' + DB.length + ' hadis');
console.log('');

for (const q of QUERIES) {
  const lama = DB.filter(h => cocok(h, q)).map(h => h.id);
  const baru = DB.filter(h => cocok(h, q))
    .map(h => ({ id: h.id, s: skor(h, q) }))
    .sort((a, b) => b.s - a.s)
    .map(x => x.id);
  const samaIsi = lama.slice().sort((a, b) => a - b).join(',') === baru.slice().sort((a, b) => a - b).join(',');
  console.log('query "' + q + '": jumlah ' + lama.length + '->' + baru.length +
    (samaIsi ? '  isi IDENTIK OK' : '  ⚠️ BERUBAH'));
  console.log('   5 teratas lama : ' + lama.slice(0, 5).join(', '));
  console.log('   5 teratas baru : ' + baru.slice(0, 5).join(', '));
  if (!samaIsi) adaMasalah = true;
  console.log('');
}
console.log(adaMasalah ? '>>> ⚠️ ADA MASALAH' : '>>> ✅ AMAN & lebih masuk akal');
