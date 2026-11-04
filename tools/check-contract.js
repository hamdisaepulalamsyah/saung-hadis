#!/usr/bin/env node
/**
 * PEMERIKSAAN KONTRAK — Saung Hadis
 * ================================================================
 * Dibuat setelah bug v129–v141: `openBottomSheet()` menambah kelas `.active`
 * sedangkan CSS hanya punya aturan `.open`, sehingga 4 fitur mobile (Profil
 * Perawi, Ekspor Sitasi, Opsi Hadis, Koreksi Hadis) TIDAK PERNAH muncul.
 * Tidak ada pemeriksaan yang menangkapnya saat itu.
 *
 * Skrip ini memeriksa kontrak antar-berkas supaya bug sekelas itu tidak lolos:
 *   1. kelas yang ditambah JS (`classList.add`) harus ada di index.css
 *   2. id yang dipakai `getElementById` harus ada di index.html ATAU dibuat
 *      dinamis oleh JS (template `id="…"` / `element.id = …`)
 *   3. fungsi yang dipanggil di `onclick=` HTML harus terdefinisi di app.js
 *
 * Pakai:  node tools/check-contract.js
 * Keluar dengan kode 1 bila ada masalah (bisa dipakai di CI).
 */
'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');

const app = read('app.js') + '\n' + (fs.existsSync(path.join(ROOT, 'anim.js')) ? read('anim.js') : '');
const html = read('index.html');
const css = read('index.css');

const problems = [];
const notes = [];

/* ---------- 1. Kelas: classList.add('x') vs index.css ---------- */
{
  const added = new Map();
  for (const m of app.matchAll(/([\w.]+)\.classList\.(?:add|toggle)\(\s*'([a-z][\w-]*)'/g)) {
    const [, el, cls] = m;
    if (!added.has(cls)) added.set(cls, new Set());
    added.get(cls).add(el);
  }
  for (const [cls, els] of added) {
    // dukung selector majemuk: .x, `.foo.x`, `html.x`, dsb.
    const re = new RegExp(`\\.${cls}(?![\\w-])`);
    if (!re.test(css)) {
      // Kelas yang dikenal tidak butuh aturan CSS sendiri (niat, bukan bug):
      // `.show` pada toast — kemunculan diatur @keyframes slideToast pada .toast.
      const IGNORE = new Set(['show']);
      if (IGNORE.has(cls)) {
        notes.push(`kelas .${cls} diabaikan (dianimasikan lewat @keyframes, bukan aturan kelas)`);
        continue;
      }
      problems.push(
        `kelas .${cls} ditambahkan JS (${[...els].join(',')}) ` +
        `tetapi TIDAK ada di index.css`
      );
    }
  }
  notes.push(`kelas diperiksa: ${added.size}`);
}

/* ---------- 1b. KELAS PEMBUKA OVERLAY — cek yang SEBENARNYA penting ----------
 * Pelajaran dari bug v141: masalahnya BUKAN kelas tidak ada di CSS, melainkan
 * JS menambah `.active` sementara aturan pembuka hanya untuk `.open` — jadi
 * elemen yang tersembunyi default (visibility/display/transform) tidak pernah
 * terlihat. Pemeriksaan di bawah menyasar tepat pola itu.
 * ------------------------------------------------------------------------- */
{
  // elemen yang "terbuka" lewat kelas
  const OVERLAY_IDS = ['universal-bottom-sheet', 'bottom-sheet-backdrop'];
  for (const id of OVERLAY_IDS) {
    // kelas yang ditambah JS untuk elemen ini
    const addRe = new RegExp(`getElementById\\(\\s*['"]${id}['"]\\s*\\)[\\s\\S]{0,200}?classList\\.add\\(\\s*'([a-z][\\w-]*)'`, 'g');
    const addedClasses = new Set();
    for (const m of app.matchAll(new RegExp(`\\b(sheet|backdrop)\\b[\\s\\S]{0,300}?classList\\.add\\(\\s*'([a-z][\\w-]*)'`, 'g'))) {
      addedClasses.add(m[2]);
    }
    // kelas apa saja yang punya aturan pembuka .<id>.<cls>
    const openRules = new Set();
    for (const m of css.matchAll(new RegExp(`\\.${id}\\.([a-z][\\w-]*)`, 'g'))) openRules.add(m[1]);
    // pastikan setiap kelas yang ditambah JS punya aturan .<id>.<cls>
    const relevant = [...addedClasses].filter((c) => /^(open|active|show|visible|is-\w+)$/.test(c));
    for (const cls of relevant) {
      if (!openRules.has(cls)) {
        problems.push(
          `overlay #${id}: JS menambah kelas .${cls} tetapi index.css ` +
          `TIDAK punya aturan .${id}.${cls} — elemen tidak akan terbuka ` +
          `(inilah bug v141 yang membuat 4 fitur mobile mati)`
        );
      }
    }
    // dan sebaliknya: aturan CSS yang tak pernah dipakai JS (indikasi salah nama)
    for (const cls of openRules) {
      if (!addedClasses.has(cls)) {
        problems.push(
          `overlay #${id}: index.css punya .${id}.${cls} tetapi JS tidak ` +
          `pernah menambah kelas .${cls} — kemungkinan salah nama kelas`
        );
      }
    }
  }
}

/* ---------- 2. ID: getElementById vs index.html ---------- */{
  const htmlIds = new Set([...html.matchAll(/id="([^"]+)"/g)].map((m) => m[1]));
  // id yang dibuat JS secara dinamis
  const dyn = new Set([
    ...[...app.matchAll(/\.id\s*=\s*['"]([^'"]+)['"]/g)].map((m) => m[1]),
    ...[...app.matchAll(/id="([^"${}]+)"/g)].map((m) => m[1]),
  ]);
  const used = new Set(
    [...app.matchAll(/getElementById\(\s*['"]([^'"]+)['"]/g)].map((m) => m[1])
  );
  let missing = 0;
  for (const id of used) {
    if (!htmlIds.has(id) && !dyn.has(id)) {
      // tidak fatal: banyak yang di-guard `if (el)`. Catat sebagai catatan.
      missing++;
      notes.push(`id #${id} dipakai JS, tidak ada di HTML/CSS (pastikan di-guard)`);
    }
  }
  notes.push(`id diperiksa: ${used.size}, tidak ditemukan: ${missing}`);
}

/* ---------- 3. Handler inline: onclick="fn(...)" vs app.js ---------- */
{
  const defined = new Set([
    ...[...app.matchAll(/function\s+([A-Za-z_$][\w$]*)\s*\(/g)].map((m) => m[1]),
    ...[...app.matchAll(/(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function|\()/g)].map((m) => m[1]),
  ]);
  const called = new Set();
  for (const m of html.matchAll(/on(?:click|input|change|submit)\s*=\s*["']([^"']+)["']/g)) {
    for (const c of m[1].matchAll(/([A-Za-z_$][\w$]*)\s*\(/g)) called.add(c[1]);
  }
  const builtins = new Set([
    'return','if','else','for','while','event','this','window','document',
    'showToast','alert','console','Math','JSON','parseInt','parseFloat',
    'String','Number','Boolean','Array','Object','setTimeout','location','encodeURIComponent',
    // metode bawaan objek/event yang lazim di handler inline
    'stopPropagation','preventDefault','querySelector','querySelectorAll',
    'getElementById','setAttribute','classList','toLowerCase','trim','replace',
    'focus','blur','open','close','reload','pushState','scrollTo','innerHTML',
  ]);
  for (const fn of called) {
    if (builtins.has(fn)) continue;
    if (!defined.has(fn)) {
      problems.push(`onclick/oninput memanggil ${fn}() tetapi tidak terdefinisi di app.js`);
    }
  }
  notes.push(`handler inline diperiksa: ${called.size}`);
}

/* ---------- Laporan ---------- */
console.log('=== PEMERIKSAAN KONTRAK (JS ↔ HTML ↔ CSS) ===');
notes.forEach((n) => console.log('  · ' + n));
if (problems.length) {
  console.log('\n❌ MASALAH DITEMUKAN (' + problems.length + '):');
  problems.forEach((p) => console.log('  - ' + p));
  process.exit(1);
} else {
  console.log('\n✅ Tidak ada pelanggaran kontrak.');
  process.exit(0);
}
