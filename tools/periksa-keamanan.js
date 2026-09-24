#!/usr/bin/env node
/**
 * periksa-keamanan.js — SAST lokal untuk Saung Hadis
 * ============================================================================
 * Tujuan: menangkap risiko keamanan yang NYATA untuk proyek ini, tanpa
 * dependency, tanpa LLM, tanpa jaringan. Tidak ada kode yang keluar dari mesin.
 *
 * Kenapa bukan pentest tool (mis. Strix)?
 * Saung Hadis adalah PWA statis: tanpa backend, tanpa login, tanpa database
 * server. Tidak ada attack surface untuk di-exploit (SQLi/RCE/SSRF/IDOR).
 * Ancaman nyatanya adalah: XSS lewat data hadis, kebocoran secret, dan
 * header keamanan yang hilang. Itu semua bisa diperiksa secara statis.
 *
 * Pemakaian:
 *   node tools/periksa-keamanan.js
 *   node tools/periksa-keamanan.js --verbose
 *
 * Keluar dengan kode 1 bila ada temuan level TINGGI/SEDANG (bisa dipakai CI).
 * ============================================================================
 */

'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const VERBOSE = process.argv.includes('--verbose') || process.argv.includes('-v');

// ---------------------------------------------------------------------------
// Utilitas keluaran
// ---------------------------------------------------------------------------
const C = process.stdout.isTTY
  ? { r: '\x1b[31m', y: '\x1b[33m', g: '\x1b[32m', d: '\x1b[2m', b: '\x1b[1m', x: '\x1b[0m' }
  : { r: '', y: '', g: '', d: '', b: '', x: '' };

const findings = [];
function add(level, judul, lokasi, detail, saran) {
  findings.push({ level, judul, lokasi, detail, saran });
}

function baca(rel) {
  const p = path.join(ROOT, rel);
  if (!fs.existsSync(p)) return null;
  return fs.readFileSync(p, 'utf8');
}

function barisKe(teks, index) {
  let n = 1;
  for (let i = 0; i < index && i < teks.length; i++) if (teks[i] === '\n') n++;
  return n;
}

/** Semua kemunculan regex, dengan nomor baris. */
function semua(teks, regex) {
  const out = [];
  let m;
  const re = new RegExp(regex.source, regex.flags.includes('g') ? regex.flags : regex.flags + 'g');
  while ((m = re.exec(teks)) !== null) {
    out.push({ match: m, line: barisKe(teks, m.index) });
    if (m.index === re.lastIndex) re.lastIndex++; // hindari loop tak berujung
  }
  return out;
}

// ---------------------------------------------------------------------------
// File yang benar-benar DI-DEPLOY (sesuai .vercelignore)
// ---------------------------------------------------------------------------
const FILE_DEPLOY = [
  'index.html', 'app.js', 'anim.js', 'saranEjaan.js', 'searchWorker.js',
  'sw.js', 'index.css', 'tokens.css', 'api/seo.js',
];
const FILE_DATA_DEPLOY = [
  'hadis_search_index_slim.js', 'hadis_search_fts.js', 'rawi_index_compact.js',
  'rawi_bios.js', 'parallel_index.js', 'ai_translations_by_id.js',
];

// ===========================================================================
// 1. HEADER KEAMANAN (vercel.json)
// ===========================================================================
function periksaHeader() {
  const mentah = baca('vercel.json');
  if (mentah === null) {
    add('SEDANG', 'vercel.json tidak ditemukan',
      'vercel.json', 'Tidak bisa memeriksa header keamanan.', 'Pastikan file ada di root.');
    return;
  }

  const WAJIB = [
    {
      header: 'X-Content-Type-Options',
      nilai: 'nosniff',
      bahaya: 'Browser boleh menebak MIME type, membuka celah sniffing konten.',
    },
    {
      header: 'X-Frame-Options',
      nilai: 'DENY atau SAMEORIGIN',
      bahaya: 'Halaman bisa di-<iframe> di situs lain -> serangan clickjacking.',
    },
    {
      header: 'Referrer-Policy',
      nilai: 'mis. strict-origin-when-cross-origin',
      bahaya: 'URL lengkap (termasuk query pencarian) bisa bocor ke situs pihak ketiga.',
    },
    {
      header: 'Permissions-Policy',
      nilai: 'mis. camera=(), microphone=(), geolocation=()',
      bahaya: 'Fitur browser sensitif tidak dibatasi; skrip pihak ketiga bisa memintanya.',
    },
    {
      header: 'Strict-Transport-Security',
      nilai: 'max-age=... ',
      bahaya: 'Koneksi bisa diturunkan ke HTTP (downgrade / MITM) pada kunjungan berikutnya.',
    },
  ];

  for (const w of WAJIB) {
    if (!mentah.includes(w.header)) {
      add('TINGGI', 'Header keamanan hilang: ' + w.header,
        'vercel.json', w.bahaya + ' Diharapkan: ' + w.nilai,
        'Tambahkan rule di "headers" untuk source "/(.*)".');
    }
  }

  // CSP diperiksa terpisah karena proyek ini punya inline script/style
  if (!mentah.includes('Content-Security-Policy')) {
    add('SEDANG', 'Content-Security-Policy belum ada',
      'vercel.json',
      'Pertahanan utama terhadap XSS tidak aktif. Proyek ini memakai inline ' +
      'script/style dan CDN Google Fonts, jadi CSP perlu disusun hati-hati ' +
      '(lihat catatan di bawah) agar tidak mematahkan halaman.',
      'Tambahkan CSP bertahap: mulai dari Content-Security-Policy-Report-Only, ' +
      'wajib sertakan frame-ancestors \'none\' dan object-src \'none\'.');
  }

  // frame-ancestors di CSP adalah pengganti modern X-Frame-Options
  if (!mentah.includes('frame-ancestors') && !mentah.includes('X-Frame-Options')) {
    add('TINGGI', 'Proteksi clickjacking tidak ada sama sekali',
      'vercel.json',
      'Tidak ada X-Frame-Options maupun CSP frame-ancestors.',
      'Tambahkan CSP "frame-ancestors \'none\'" (cara modern) atau X-Frame-Options: DENY.');
  }
}

// ===========================================================================
// 2. XSS — innerHTML tanpa escape
// ===========================================================================
function periksaXSS() {
  const AMAN = /\b(escapeHtml|escapeJsString|escapeAttr|textContent|highlightIndonesian)\b/;

  // Interpolasi yang jelas tidak berbahaya: angka/hitung sederhana, atau
  // nama variabel yang secara konvensi menyimpan nilai numerik/terkontrol.
  const AMAN_INTERPOLASI = /^\s*(?:[A-Za-z_$][\w$.\[\]]*\s*[+\-*/%]\s*)*\d*\s*$/;

  /**
   * Ambil isi setiap ${...} pada sebuah template literal, dengan memperhatikan
   * kurung kurawal bersarang (mis. ${fn({ a: 1 })}).
   */
  function ambilInterpolasi(stmt) {
    const hasil = [];
    for (let i = 0; i < stmt.length - 1; i++) {
      if (stmt[i] !== '$' || stmt[i + 1] !== '{') continue;
      let depth = 0, j = i + 1, isi = '';
      for (; j < stmt.length; j++) {
        const ch = stmt[j];
        if (ch === '{') { depth++; if (depth === 1) continue; }
        else if (ch === '}') { depth--; if (depth === 0) break; }
        isi += ch;
      }
      hasil.push(isi.trim());
      i = j;
    }
    return hasil;
  }

  // Variabel yang di-clamp secara numerik tidak bisa memuat markup.
  // Dikumpulkan dari pola: nama = Math.max(a, Math.min(b, ...))
  function kumpulkanNumerikTerbatas(teks) {
    const set = new Set();
    const re = /(?:let|const|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:Math\.(?:max|min|round|floor|ceil)\b|\d)/g;
    let m;
    while ((m = re.exec(teks)) !== null) set.add(m[1]);
    // juga tangkap penugasan ulang dengan clamp
    const re2 = /([A-Za-z_$][\w$]*)\s*=\s*Math\.(?:max|min)\s*\(/g;
    while ((m = re2.exec(teks)) !== null) set.add(m[1]);
    return set;
  }

  /** Sebuah ekspresi dianggap berisiko bila memuat pengambilan properti/variabel. */
  function berisiko(expr, numerik) {
    if (!expr) return false;
    if (AMAN.test(expr)) return false;                       // sudah di-escape
    if (AMAN_INTERPOLASI.test(expr)) return false;            // jelas numerik
    if (numerik.has(expr)) return false;                      // hasil clamp Math.*
    return true;
  }

  for (const rel of FILE_DEPLOY) {
    const teks = baca(rel);
    if (teks === null) continue;
    const numerik = kumpulkanNumerikTerbatas(teks);

    for (const hit of semua(teks, /\.(innerHTML|outerHTML)\s*=/)) {
      const mulai = hit.match.index;
      // ambil pernyataan sampai `;` di luar template, batasi panjangnya
      let akhir = teks.indexOf(';', mulai);
      if (akhir === -1 || akhir - mulai > 6000) akhir = Math.min(teks.length, mulai + 6000);
      const stmt = teks.slice(mulai, akhir);

      if (!stmt.includes('${')) continue;
      if (AMAN.test(stmt)) continue;

      const ragu = ambilInterpolasi(stmt).filter(e => berisiko(e, numerik));
      if (!ragu.length) continue;

      add('TINGGI', 'innerHTML dengan interpolasi tanpa escape',
        rel + ':' + hit.line,
        'Interpolasi berikut tidak lewat escapeHtml(): ' +
        ragu.map(e => '${' + e.slice(0, 60) + '}').join(', ') +
        '. Bila nilainya berasal dari data hadis/perawi/input, ini celah XSS.',
        'Bungkus dengan escapeHtml(...) atau bangun DOM lewat textContent.');
    }
  }
}

// ===========================================================================
// 3. KODE DINAMIS BERBAHAYA
// ===========================================================================
function periksaKodeDinamis() {
  const PAKSA = [
    { re: /\bdocument\.write\s*\(/g, nama: 'document.write', level: 'TINGGI' },
    { re: /\bnew\s+Function\s*\(/g, nama: 'new Function', level: 'TINGGI' },
    { re: /\bsetTimeout\s*\(\s*['"]/g, nama: "setTimeout dengan string", level: 'SEDANG' },
    { re: /\bsetInterval\s*\(\s*['"]/g, nama: "setInterval dengan string", level: 'SEDANG' },
    { re: /\binsertAdjacentHTML\s*\(/g, nama: 'insertAdjacentHTML', level: 'CATATAN' },
  ];

  for (const rel of FILE_DEPLOY) {
    const teks = baca(rel);
    if (teks === null) continue;

    for (const p of PAKSA) {
      for (const hit of semua(teks, p.re)) {
        add(p.level, 'Pemakaian ' + p.nama,
          rel + ':' + hit.line,
          p.nama + ' bisa mengeksekusi kode dari string. Berisiko bila string ' +
          'itu sebagian atau seluruhnya berasal dari input pengguna/data eksternal.',
          'Ganti dengan pemanggilan fungsi langsung, atau createElement/textContent.');
      }
    }

    // eval — dievaluasi manual karena sering wajar (baca variabel global)
    for (const hit of semua(teks, /\beval\s*\(/g)) {
      const barisTeks = (teks.split(/\r?\n/)[hit.line - 1] || '').trim();
      const arg = (barisTeks.match(/eval\s*\(\s*([^)]*)/) || [])[1] || '';
      const literalSaja = /^['"][A-Za-z_$][\w$.]*['"]$/.test(arg.trim());
      if (literalSaja) {
        if (VERBOSE) {
          add('CATATAN', 'eval() dengan nama literal (rendah risiko)',
            rel + ':' + hit.line,
            'Argumen eval berupa string literal "' + arg.trim() + '", bukan input ' +
            'pengguna. Namun eval tetap pola yang sebaiknya dihindari.',
            'Ganti dengan akses langsung: window["NAMA"] atau typeof-check.');
        }
      } else {
        add('TINGGI', 'eval() dengan argumen tidak pasti',
          rel + ':' + hit.line,
          'Argumen eval bukan literal tetap: ' + (arg || '(tidak terbaca)'),
          'Hapus eval. Bila perlu membaca variabel dinamis, pakai objek map eksplisit.');
      }
    }
  }
}

// ===========================================================================
// 4. KEBOCORAN SECRET
// ===========================================================================
function periksaSecret() {
  const POLA = [
    { re: /\bsk-[A-Za-z0-9]{16,}/g, nama: 'API key bergaya OpenAI (sk-...)' },
    { re: /\bsk-ant-[A-Za-z0-9_-]{16,}/g, nama: 'API key Anthropic' },
    { re: /\bAIza[0-9A-Za-z_-]{30,}/g, nama: 'API key Google' },
    { re: /\bghp_[A-Za-z0-9]{30,}/g, nama: 'GitHub personal token' },
    { re: /\bgithub_pat_[A-Za-z0-9_]{30,}/g, nama: 'GitHub fine-grained token' },
    { re: /\bxox[baprs]-[A-Za-z0-9-]{10,}/g, nama: 'Slack token' },
    { re: /\bAKIA[0-9A-Z]{16}\b/g, nama: 'AWS access key id' },
    { re: /-----BEGIN [A-Z ]*PRIVATE KEY-----/g, nama: 'Private key' },
    { re: /\bBearer\s+[A-Za-z0-9._-]{25,}/g, nama: 'Token Bearer' },
    { re: /(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['"][^'"\s]{12,}['"]/gi, nama: 'Nilai rahasia ter-hardcode' },
  ];

  // hanya berkas yang DI-DEPLOY — file pipeline memang memuat kredensial lokal
  const kandidat = [...FILE_DEPLOY, ...FILE_DATA_DEPLOY, 'vercel.json', 'manifest.json'];

  for (const rel of kandidat) {
    const teks = baca(rel);
    if (teks === null) continue;

    for (const p of POLA) {
      for (const hit of semua(teks, p.re)) {
        const nilai = hit.match[0];
        // jangan cetak rahasianya — cukup sidik jari
        const sidik = nilai.slice(0, 8) + '…(' + nilai.length + ' karakter)';
        add('TINGGI', 'Kemungkinan rahasia di berkas yang di-deploy: ' + p.nama,
          rel + ':' + hit.line,
          'Ditemukan pola ' + p.nama + ' — sidik: ' + sidik,
          'Hapus dari berkas yang di-deploy. Kredensial hanya boleh hidup di ' +
          'environment variable (Vercel) atau berkas yang masuk .gitignore.');
      }
    }
  }

  // pastikan berkas sensitif memang terabaikan
  const gi = baca('.gitignore');
  if (gi === null) {
    add('SEDANG', '.gitignore tidak ditemukan',
      '.gitignore', 'Tidak ada pengaman terhadap commit berkas sensitif.',
      'Tambahkan .gitignore dan daftarkan berkas kredensial.');
  } else {
    const WAJIB_ABAIKAN = ['node_modules', '.env', 'pipeline/ai_config.json'];
    for (const w of WAJIB_ABAIKAN) {
      const baris = gi.split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('#'));
      const tercakup = baris.some(b => w.startsWith(b.replace(/\*+$/, '')) || b.includes(w) || b === w);
      if (!tercakup) {
        add('SEDANG', '.gitignore mungkin belum mencakup: ' + w,
          '.gitignore', 'Pola "' + w + '" tidak terlihat di .gitignore.',
          'Tambahkan pola untuk berkas ini agar tidak ikut ter-commit.');
      }
    }
  }
}

// ===========================================================================
// 5. PERMUKAAN TAMBAHAN YANG SERING TERLUPA
// ===========================================================================
function periksaTambahan() {
  const html = baca('index.html');
  if (html) {
    // target=_blank tanpa rel=noopener
    for (const hit of semua(html, /<a\b[^>]*target\s*=\s*["']_blank["'][^>]*>/gi)) {
      if (!/rel\s*=\s*["'][^"']*noopener/i.test(hit.match[0])) {
        add('SEDANG', 'target="_blank" tanpa rel="noopener"',
          'index.html:' + hit.line,
          'Tab baru bisa mengakses window.opener dan mengalihkan halaman kita ' +
          '(reverse tabnabbing).',
          'Tambahkan rel="noopener noreferrer".');
      }
    }

    // mixed content
    for (const hit of semua(html, /\b(?:src|href)\s*=\s*["']http:\/\/[^"']+/gi)) {
      const nilai = hit.match[0];
      if (/fonts\.googleapis|localhost|127\.0\.0\.1/i.test(nilai)) continue;
      add('SEDANG', 'Sumber daya via HTTP (mixed content)',
        'index.html:' + hit.line, nilai,
        'Ganti ke https:// agar tidak diblokir browser dan tidak bisa disadap.');
    }

    // inline event handler dengan data — pengingat, bukan vonis
    const inlineEv = semua(html, /\son(?:click|change|input|submit)\s*=\s*["']/gi);
    if (inlineEv.length && VERBOSE) {
      add('CATATAN', 'Banyak inline event handler (' + inlineEv.length + ')',
        'index.html',
        'Handler inline memaksa CSP memakai unsafe-inline bila nanti dipasang.',
        'Bila suatu saat memasang CSP ketat, pindahkan handler ke addEventListener.');
    }
  }

  const robots = baca('robots.txt');
  if (robots) {
    for (const jalan of ['/pipeline/', '/data/', '/tools/', '/docs/', '/.env']) {
      if (!robots.includes(jalan)) {
        if (VERBOSE) {
          add('CATATAN', 'robots.txt belum memblokir ' + jalan,
            'robots.txt',
            'Bukan pengaman keamanan (hanya etika crawler), tetapi menutup ' +
            'jalan agar tidak terindeks adalah kebiasaan baik.',
            'Tambahkan Disallow: ' + jalan);
        }
      }
    }
  }
}

// ===========================================================================
// Jalankan semua pemeriksaan
// ===========================================================================
console.log(C.b + '\n=== PEMERIKSAAN KEAMANAN — SAUNG HADIS ===' + C.x);
console.log(C.d + 'SAST lokal: tanpa jaringan, tanpa LLM, tanpa dependency.' + C.x + '\n');

periksaHeader();
periksaXSS();
periksaKodeDinamis();
periksaSecret();
periksaTambahan();

// ===========================================================================
// Laporan
// ===========================================================================
const URUT = { TINGGI: 0, SEDANG: 1, CATATAN: 2 };
findings.sort((a, b) => (URUT[a.level] ?? 9) - (URUT[b.level] ?? 9));

const kelompok = { TINGGI: [], SEDANG: [], CATATAN: [] };
for (const f of findings) (kelompok[f.level] || kelompok.CATATAN).push(f);

const LABEL = {
  TINGGI: C.r + '■ TINGGI' + C.x,
  SEDANG: C.y + '■ SEDANG' + C.x,
  CATATAN: C.d + '■ CATATAN' + C.x,
};

let ditampilkan = 0;
for (const level of ['TINGGI', 'SEDANG', 'CATATAN']) {
  const arr = kelompok[level];
  if (!arr.length) continue;
  console.log(LABEL[level] + ' (' + arr.length + ')\n');
  for (const f of arr) {
    ditampilkan++;
    console.log('  ' + f.judul);
    console.log('    ' + C.d + 'lokasi  : ' + C.x + f.lokasi);
    console.log('    ' + C.d + 'kenapa  : ' + C.x + f.detail);
    console.log('    ' + C.d + 'saran   : ' + C.x + f.saran);
    console.log('');
  }
}

if (!ditampilkan) {
  console.log(C.g + '✅ Tidak ditemukan masalah keamanan pada pemeriksaan ini.' + C.x + '\n');
}

const nTinggi = kelompok.TINGGI.length;
const nSedang = kelompok.SEDANG.length;
const nCatatan = kelompok.CATATAN.length;

console.log(C.b + '--- RINGKASAN ---' + C.x);
console.log('  TINGGI  : ' + nTinggi);
console.log('  SEDANG  : ' + nSedang);
console.log('  CATATAN : ' + nCatatan);
console.log('');

console.log(C.d +
  'CATATAN PENTING:\n' +
  '  • Tool ini STATIS. Ia menemukan POLA, bukan membuktikan eksploitasi.\n' +
  '  • Temuan TINGGI belum tentu celah nyata; tetap perlu ditelusuri manual.\n' +
  '  • Untuk XSS, jalur data (apakah benar berasal dari input?) harus\n' +
  '    dipastikan oleh manusia — tool tidak bisa tahu asal variabel.\n' +
  '  • Header keamanan TIDAK bisa diverifikasi di tool ini karena butuh\n' +
  '    respons server sungguhan (curl -I ke domain produksi).' + C.x);

if (nTinggi || nSedang) {
  process.exitCode = 1;
}
