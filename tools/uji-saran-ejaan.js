// Uji modul saranEjaan.js ASLI (bukan prototipe).
'use strict';
const path = require('path');
global.window = global;
require(path.join('C:/Users/Pyxis/Documents/saung-hadis', 'saranEjaan.js'));
const S = global.SaungSaranEjaan;

let pass = 0, fail = 0;
const baris = [];
function cek(q, harap, ket) {
  const got = S.saranKitab(q);
  const ok = got === harap;
  ok ? pass++ : fail++;
  baris.push('  ' + (ok ? 'OK  ' : 'GAGAL') + ' "' + q + '" -> ' + (got === null ? '(null)' : got) +
    (harap === null ? '   [harap: null]' : '   [harap: ' + harap + ']') + '  ' + (ket || ''));
}

console.log('=== UJI MODUL saranEjaan.js (ASLI) ===');
console.log('kitab terdaftar: ' + S.daftarKitab.join(', '));
console.log('');
console.log('-- harus memberi saran (typo ringan) --');
cek('bukhori', 'Bukhari', 'o/u');
cek('bukhar', 'Bukhari', 'kurang i');
cek('bkhari', 'Bukhari', 'kurang u');
cek('musli', 'Muslim', 'kurang m');
cek('muslimm', 'Muslim', 'dobel m');
cek('tirmizi', 'Tirmidzi', 'dz/z');
cek('ahmat', 'Ahmad', 'd/t');
cek('darim', 'Darimi', 'kurang i');
cek('nasay', 'Nasai', 'y/i');
cek('malikk', 'Malik', 'dobel k');

console.log('');
console.log('-- JANGAN memberi saran (aman) --');
cek('maliki', null, 'MADZHAB, bukan typo');
cek('muslimin', null, 'jamak muslim');
cek('muslimah', null, 'perempuan muslim');
cek('kucing', null, 'kata lain');
cek('hadis', null, 'kata umum');
cek('sahih', null, 'kata umum');
cek('shahih', null, 'kata umum');
cek('bukhari', null, 'sudah benar');
cek('muslim', null, 'sudah benar');
cek('ahmad', null, 'sudah benar');
cek('malik', null, 'sudah benar');
cek('xyz', null, 'ngawur');
cek('', null, 'kosong');
cek(null, null, 'null');

console.log(baris.join('\n'));
console.log('');
console.log('LULUS: ' + pass + '   GAGAL: ' + fail);
process.exit(fail ? 1 : 0);
