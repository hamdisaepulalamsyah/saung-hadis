// ==========================================================================
// UJI searchWorker.js ASLI — jalankan worker sungguhan di Node,
// pastikan: (1) jumlah hasil tidak berubah, (2) isi identik, (3) urutan baru
// lebih masuk akal (nomor kecil di atas untuk query nama kitab).
// ==========================================================================
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = 'C:/Users/Pyxis/Documents/saung-hadis';

// --- muat data nyata ---
const files = fs.readdirSync(path.join(ROOT, 'chunks')).filter(f => f.endsWith('.json')).slice(0, 10);
let DB = [];
for (const f of files) {
  try {
    const r = JSON.parse(fs.readFileSync(path.join(ROOT, 'chunks', f), 'utf8'));
    DB = DB.concat(Array.isArray(r) ? r : (r.hadis || []));
  } catch (e) {}
}
// siapkan field ternormalisasi seperti app.js saat sync
const nAr = (t) => String(t || '').trim()
  .replace(/[\u064B-\u0652]/g, "").replace(/[أإآ]/g, "ا")
  .replace(/ى/g, "ي").replace(/ة/g, "ه").toLowerCase();
const nId = (t) => String(t || '').toLowerCase().replace(/[-'`’‘]/g, "")
  .replace(/[ṣḥṭḍẓ]/g, (m) => ({ 'ṣ': 's', 'ḥ': 'h', 'ṭ': 't', 'ḍ': 'd', 'ẓ': 'z' }[m]))
  .replace(/[āīū]/g, (m) => ({ 'ā': 'a', 'ī': 'i', 'ū': 'u' }[m]))
  .normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
for (const h of DB) {
  h._normArabic = nAr(h.arabic);
  h._normTerjemah = nId(h.terjemah);
  h._normRawiAwal = nId(h.rawi_awal);
  h._normSources = (h.sources || []).map(nId);
}

// --- jalankan searchWorker.js di sandbox, tangkap pesan ---
const workerSrc = fs.readFileSync(path.join(ROOT, 'searchWorker.js'), 'utf8');
let pesanTerakhir = null;
const sandbox = {
  console,
  self: {
    addEventListener: (jenis, fn) => { sandbox._handler = fn; },
    postMessage: (m) => { pesanTerakhir = m; },
  },
};
sandbox.self.self = sandbox.self;
vm.createContext(sandbox);
vm.runInContext(workerSrc, sandbox);

// init DB
sandbox._handler({ data: { type: 'INIT_DB', db: DB } });
console.log('INIT_DONE: ' + (pesanTerakhir ? pesanTerakhir.count : '?') + ' hadis');

// --- pencocokan ASLI (untuk membandingkan isi hasil) ---
function cocokAsli(h, query) {
  const normQ = nAr(query), normIdQ = nId(query);
  const hasArabic = /[\u0600-\u06FF]/.test(query);
  const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(query);
  if (hasArabic && h._normArabic && h._normArabic.includes(normQ)) return true;
  if (hasIndonesian) {
    if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) return true;
    if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) return true;
    if (h._normSources.some(s => s.includes(normIdQ))) return true;
  }
  return false;
}
function urutanAsli(query) {
  const out = [];
  for (const h of DB) if (cocokAsli(h, h._q ? '' : query)) out.push(h.id);
  return out;
}

let masalah = false;
const Q = ['Aisyah', 'Bukhari', 'Muslim', 'menceritakan', 'sabar'];
console.log('');
console.log('=== PERBANDINGAN: urutan ASLI vs urutan WORKER v149 ===');
for (const q of Q) {
  // jalankan lewat worker asli
  pesanTerakhir = null;
  sandbox._handler({ data: { type: 'SEARCH', query: q, filter: 'all', searchId: 1 } });
  const hasilWorker = pesanTerakhir ? pesanTerakhir.resultIds : [];

  // hitung urutan asli (tanpa skor)
  const asli = [];
  for (const h of DB) if (cocokAsli(h, q)) asli.push(h.id);

  const isiSama = asli.slice().sort((a, b) => a - b).join(',') === hasilWorker.slice().sort((a, b) => a - b).join(',');

  console.log('query "' + q + '": asli=' + asli.length + ' worker=' + hasilWorker.length +
    (isiSama ? '  isi IDENTIK OK' : '  ⚠️ ISI BERUBAH!'));
  console.log('   5 asli   : ' + asli.slice(0, 5).join(', '));
  console.log('   5 worker : ' + hasilWorker.slice(0, 5).join(', '));
  if (!isiSama) masalah = true;
}
console.log('');
console.log(masalah ? '>>> ⚠️ ISI HASIL BERUBAH — JANGAN DIPAKAI' : '>>> ✅ AMAN: isi identik, hanya urutan berubah');
process.exit(masalah ? 1 : 0);
