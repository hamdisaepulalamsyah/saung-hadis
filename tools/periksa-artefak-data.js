// ==========================================================================
// SELIDIKI ARTEFAK DATA pada matan Arab
// Fokus: tanda baca/tanda kurung yang aneh di ATAS matan (bukan teks hadis).
// Tujuan: LAPOR saja. Data hadis diperbaiki hanya lewat pipeline, bukan agent.
// ==========================================================================
'use strict';
const fs = require('fs');
const path = require('path');
const ROOT = 'C:/Users/Pyxis/Documents/saung-hadis';

const files = fs.readdirSync(path.join(ROOT, 'chunks')).filter(f => f.endsWith('.json'));

// pola yang mencurigakan di dalam matan (bukan bagian teks hadis wajar)
// CATATAN PENTING (hasil penyelidikan):
//   - `{ }` kurung kurawal  = NORMAL, penanda kutipan ayat Al-Qur'an
//   - `*`   bintang         = NORMAL, pemisah antar-ayat dalam kutipan
//   - `,`   koma latin      = NORMAL, muncul setelah nama perawi
//   Jadi ketiganya TIDAK dihitung sebagai kerusakan.
//   Yang benar-benar rusak: karakter pengganti U+FFFD.
const POLA = [
  { nama: 'karakter rusak U+FFFD (HILANG/KORUP)', re: /\uFFFD/, rusak: true },
  { nama: 'tag HTML sisa', re: /<[a-z/][^>]{0,20}>/i, rusak: true },
  { nama: 'backslash / escape', re: /\\/, rusak: true },
  { nama: 'underscore', re: /_/, rusak: true },
  { nama: 'kurung ( ) di matan', re: /[()]/, rusak: false },
  { nama: 'kurung kurawal { } (NORMAL: ayat)', re: /[{}]/, rusak: false },
  { nama: 'bintang * (NORMAL: pemisah ayat)', re: /\*/, rusak: false },
  { nama: 'koma latin (NORMAL)', re: /,/, rusak: false },
];

const hitung = {};
POLA.forEach(p => hitung[p.nama] = 0);
let totalMatan = 0;
let totalRusak = 0;
const contohRusak = [];

for (const f of files) {
  let arr;
  try {
    const raw = JSON.parse(fs.readFileSync(path.join(ROOT, 'chunks', f), 'utf8'));
    arr = Array.isArray(raw) ? raw : (raw.hadis || []);
  } catch (e) { continue; }

  for (const h of arr) {
    const t = h.arabic || '';
    if (!t) continue;
    totalMatan++;
    let adaRusak = false;
    for (const p of POLA) {
      if (p.re.test(t)) {
        hitung[p.nama]++;
        if (p.rusak) {
          adaRusak = true;
          if (contohRusak.length < 10) {
            const i = t.search(p.re);
            contohRusak.push({ f, id: h.id, jenis: p.nama, cuplik: t.slice(Math.max(0, i - 25), i + 25) });
          }
        }
      }
    }
    if (adaRusak) totalRusak++;
  }
}

console.log('=== SELIDIKI ARTEFAK PADA MATAN ARAB ===');
console.log('file chunk   : ' + files.length);
console.log('total matan  : ' + totalMatan);
console.log('');
console.log('-- pola yang diperiksa --');
for (const p of POLA) {
  const n = hitung[p.nama];
  const tag = p.rusak ? (n === 0 ? '✅ bersih' : '🔴 RUSAK') : '· normal';
  console.log('  ' + p.nama.padEnd(40) + String(n).padStart(6) + '  ' + tag);
}
console.log('');
console.log('>>> MATAN MENGANDUNG KERUSAKAN: ' + totalRusak + ' dari ' + totalMatan +
  ' (' + ((totalRusak / totalMatan) * 100).toFixed(2) + '%)');
if (contohRusak.length) {
  console.log('');
  console.log('contoh kerusakan:');
  for (const c of contohRusak) {
    console.log('  ' + c.f + ' id=' + c.id + '  [' + c.jenis + ']');
    console.log('     ' + JSON.stringify(c.cuplik));
  }
}
console.log('');
console.log('CATATAN: skrip ini HANYA MELAPOR. Perbaikan data hanya lewat pipeline (aturan #1).');
