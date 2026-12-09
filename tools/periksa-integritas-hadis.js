#!/usr/bin/env node
// ============================================================================
// PERIKSA INTEGRITAS DATA HADIS — Saung Hadis
// ----------------------------------------------------------------------------
// Hanya MEMBACA. Tidak pernah menulis, mengubah, atau menghapus apa pun.
//
// Guna: gerbang pemeriksaan sebelum database VPS diturunkan ke lokal, dan
// sebelum chunks/ dibangun ulang untuk web. Menangkap kerusakan data
// SEBELUM sampai ke pengguna.
//
// Dipakai oleh: pipeline (Antigravity) sebagai pemeriksaan pre-sync,
//               dan siapa pun yang ingin tahu keadaan data saat ini.
//
// Cara menjalankan (dari akar repo):
//     node tools/periksa-integritas-hadis.js
//     node tools/periksa-integritas-hadis.js --db "D:\path\saung_master.db"
//     node tools/periksa-integritas-hadis.js --chunks-only
//
// Keluaran: daftar temuan + kode keluar.
//     0 = tidak ada temuan berat
//     1 = ada temuan berat (jangan lanjutkan sync)
//
// Ditulis CommonJS (bukan ESM) karena repo ini TIDAK punya package.json,
// sehingga `import` akan gagal dengan "Cannot use import statement outside
// a module". Menggunakan .cjs/.js dengan require() adalah bentuk yang aman.
//
// ----------------------------------------------------------------------------
// MENGAPA PEMERIKSAAN INI ADA
// Semua pemeriksaan di bawah berasal dari cacat NYATA yang sudah ditemukan
// di korpus ini, bukan dugaan:
//
//   1. Hadis id=1: matan_ar versi DB sudah dipotong — sanad yang ada di
//      raw_json.arabic hilang. Ketahuan saat membandingkan matan_ar vs
//      raw_json untuk seluruh 38.932 hadis.
//   2. mukhrij.b_ar ada 2.982 baris yang hanya memuat NAMA KITAB
//      (mis. "كِتَابُ الإِيمَانِ" tanpa "بَاب") tetapi dipakai sebagai "bab"
//      oleh web — sehingga tampil "bab Kitab Iman".
//   3. 31 baris matan_ar berisi karakter rusak U+FFFD.
//   4. takhrij: 428 baris berlabel 'terverifikasi' padahal itu hasil
//      heuristik otomatis, ada yang lolos dengan kesesuaian teks hanya 56%.
//   5. grading: nama penilai terpecah ("Al-Albani" vs "al-Imām al-Albānī"),
//      dan 31.516 baris memakai "al-Muḥaddithūn (Para Ulama Hadis)" yang
//      BUKAN nama orang.
//   6. kitab: 5 dari 9 kitab tidak punya kolom imam/tahun_wafat.
//
// Setiap temuan di bawah bisa ditelusuri ke salah satu cacat nyata di atas.
// ============================================================================

'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

// ---------------------------------------------------------------------------
// Lokasi
// ---------------------------------------------------------------------------
const AKAR = path.resolve(__dirname, '..');

const args = process.argv.slice(2);
function nilaiArg(nama, bawaan) {
  const i = args.indexOf(nama);
  return i >= 0 && args[i + 1] ? args[i + 1] : bawaan;
}
const CHUNKS_ONLY = args.includes('--chunks-only');
const DB_PATH = nilaiArg('--db', path.join(AKAR, 'data', 'saung_master.db'));
const DIR_CHUNKS = path.join(AKAR, 'chunks');

// ---------------------------------------------------------------------------
// Temuan
// ---------------------------------------------------------------------------
const temuan = [];
function lapor(berat, judul, rincian, contoh) {
  temuan.push({ berat, judul, rincian, contoh: contoh || [] });
}

const HARAKAT = /[\u064B-\u0652\u0653-\u065F\u0670\u0640]/g;
function normalisasiArab(s) {
  if (!s) return '';
  return String(s).replace(HARAKAT, '').replace(/[^\u0600-\u06FF\s]/g, ' ').replace(/\s+/g, ' ').trim();
}

// Kueri dibaca lewat Python bawaan (modul sqlite3 sudah termasuk di Python).
// Dipilih supaya alat ini TIDAK butuh dependensi npm apa pun.
//
// PENTING: SQL dikirim lewat BERKAS SEMENTARA, bukan lewat argumen `-c`.
// Alasannya: kutip tunggal/ganda di dalam SQL akan bertabrakan dengan kutipan
// shell (cmd.exe / PowerShell) sehingga perintahnya gagal dengan pesan
// "Command failed" yang tidak menjelaskan apa-apa. Lewat berkas, SQL apa pun
// aman dikirim tanpa perlu di-escape.
function jalankanSql(sql) {
  const os = require('node:os');
  const berkasSql = path.join(os.tmpdir(), 'saung-periksa-' + process.pid + '.sql');
  const berkasPy = path.join(os.tmpdir(), 'saung-periksa-' + process.pid + '.py');
  const skrip = [
    'import sqlite3, json, sys, io',
    "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')",
    'c = sqlite3.connect(sys.argv[1]); q = c.cursor()',
    "f = open(sys.argv[2], encoding='utf-8')",
    'q.execute(f.read())',
    'print(json.dumps([list(r) for r in q.fetchall()], ensure_ascii=False))'
  ].join('\n');
  try {
    fs.writeFileSync(berkasSql, sql, 'utf8');
    fs.writeFileSync(berkasPy, skrip, 'utf8');
    const keluaran = execFileSync('python', [berkasPy, DB_PATH, berkasSql], {
      encoding: 'utf-8',
      maxBuffer: 512 * 1024 * 1024
    });
    const baris = keluaran.trim().split('\n');
    return JSON.parse(baris[baris.length - 1]);
  } finally {
    try { fs.unlinkSync(berkasSql); } catch {}
    try { fs.unlinkSync(berkasPy); } catch {}
  }
}

// ---------------------------------------------------------------------------
// BAGIAN 1 — database
// ---------------------------------------------------------------------------
function periksaDatabase() {
  if (!fs.existsSync(DB_PATH)) {
    lapor('berat', 'Database tidak ditemukan', 'Tidak ada berkas: ' + DB_PATH, []);
    return;
  }

  let baris;
  try {
    baris = jalankanSql('SELECT id, matan_ar, raw_json FROM hadis');
  } catch (e) {
    lapor('berat', 'Gagal membaca tabel hadis', String(e.message).slice(0, 220), []);
    return;
  }

  // 1.1 — matan_ar terpotong dibanding raw_json.arabic ----------------------
  // Inilah cacat yang menimpa hadis id=1. Diukur ke seluruh baris.
  const terpotong = [], tanpaArab = [], rusak = [];
  let diukur = 0;
  for (const [id, matan, raw] of baris) {
    if (!raw) continue;
    let o;
    try { o = JSON.parse(raw); } catch { continue; }
    const a = normalisasiArab(matan), b = normalisasiArab(o.arabic || '');
    if (!a && !b) { tanpaArab.push(id); continue; }
    if (/\uFFFD/.test(matan || '')) rusak.push(id);
    if (!a || !b) continue;
    diukur++;
    // Bila naskah asli JAUH lebih panjang, ada bagian yang hilang.
    if (b.length > 40 && a.length < b.length * 0.75) terpotong.push([id, a.length, b.length]);
  }

  if (terpotong.length) {
    lapor('berat', 'matan_ar lebih pendek dari naskah asli (raw_json.arabic)',
      terpotong.length + ' dari ' + diukur + ' baris kehilangan >25% teks. ' +
      'Ini bentuk kerusakan yang menimpa hadis id=1 (sanad di dalam teks hilang).',
      terpotong.slice(0, 8).map(r => 'id=' + r[0] + ': matan ' + r[1] + ' huruf vs asli ' + r[2] + ' huruf'));
  }
  if (rusak.length) {
    lapor('berat', 'matan_ar memuat karakter rusak U+FFFD',
      rusak.length + ' baris. Karakter ini menandakan huruf aslinya sudah hilang.',
      rusak.slice(0, 8).map(id => 'id=' + id));
  }
  if (tanpaArab.length) {
    lapor('sedang', 'matan_ar kosong padahal raw_json ada',
      tanpaArab.length + ' baris. Perlu dicek apakah memang belum tersedia.',
      tanpaArab.slice(0, 8).map(id => 'id=' + id));
  }

  // 1.2 — mukhrij.bab: nama kitab ditaruh di posisi bab ---------------------
  // CATATAN PENTING soal nama kolom:
  //   Di DATABASE, tabel mukhrij punya kolom `bab` (teks Indonesia, mis.
  //   "Permulaan Wahyu") — TIDAK ADA kolom `b_ar` di sana.
  //   Di CHUNKS (berkas JSON yang dilihat web), barulah ada `b_ar` dan
  //   `b_translit`. Keduanya berbeda tempat, dan pernah membuat kueri di sini
  //   gagal dengan "no such column: b_ar".
  // Jadi pemeriksaan bab palsu dilakukan di BAGIAN CHUNKS, bukan di sini.
  try {
    const babKosong = jalankanSql(
      "SELECT COUNT(*) FROM mukhrij WHERE bab IS NULL OR TRIM(bab) = ''");
    const totalMk = jalankanSql('SELECT COUNT(*) FROM mukhrij');
    if (babKosong[0][0] > 0) {
      // Bukan temuan berat: kolom bab memang hanya terisi sebagian (53,9%).
      // Dicatat sebagai keterangan supaya tidak dikira kelalaian.
      console.log('  mukhrij   : ' + babKosong[0][0] + ' dari ' + totalMk[0][0] +
        ' baris tanpa kolom bab (wajar, terisi sebagian)');
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa mukhrij.bab', String(e.message).slice(0, 160), []); }

  // 1.3 — mukhrij: sumber & nomor wajib ada ---------------------------------
  try {
    const kurang = jalankanSql(
      'SELECT COUNT(*) FROM hadis h WHERE NOT EXISTS (SELECT 1 FROM mukhrij m WHERE m.hadis_id=h.id)');
    if (kurang[0][0] > 0) {
      lapor('berat', 'Hadis tanpa sumber (mukhrij)',
        kurang[0][0] + ' hadis tidak punya satu pun baris di mukhrij, ' +
        'sehingga tidak bisa dibuatkan citation.', []);
    }
    // Kolom nomor di tabel mukhrij bernama `nomor`, bukan `no`.
    const noKosong = jalankanSql(
      "SELECT hadis_id FROM mukhrij WHERE nomor IS NULL OR TRIM(nomor) = '' LIMIT 20");
    if (noKosong.length) {
      lapor('sedang', 'mukhrij tanpa nomor hadis',
        noKosong.length + '+ baris tidak punya nomor. Citation jadi tidak lengkap.',
        noKosong.slice(0, 8).map(r => 'hadis ' + r[0]));
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa mukhrij', String(e.message).slice(0, 160), []); }

  // 1.4 — grading: derajat WAJIB punya penilai (aturan #2 repo) -------------
  try {
    const tanpaPenilai = jalankanSql(
      "SELECT COUNT(*) FROM grading WHERE nama_penilai IS NULL OR TRIM(nama_penilai)=''");
    if (tanpaPenilai[0][0] > 0) {
      lapor('berat', 'Derajat hadis tanpa nama penilai',
        tanpaPenilai[0][0] + ' baris grading tidak punya nama_penilai. ' +
        'Aturan repo #2 melarang menampilkan derajat tanpa penilai.', []);
    }

    // Nama penilai terpecah: orang sama, ejaan beda.
    const namaGanda = jalankanSql(
      'SELECT nama_penilai, COUNT(*) FROM grading GROUP BY 1 ORDER BY 2 DESC LIMIT 60');
    const kunci = new Map();
    for (const r of namaGanda) {
      const k = String(r[0]).toLowerCase().replace(HARAKAT, '')
        .replace(/al-?imam|al-?hafiz|al-?muhaddithun|syaikh|para ulama hadis/g, '')
        .replace(/[^a-z]/g, '');
      if (!k) continue;
      if (!kunci.has(k)) kunci.set(k, []);
      kunci.get(k).push(r[0] + ' (' + r[1] + ')');
    }
    const ganda = [...kunci.values()].filter(g => g.length > 1);
    if (ganda.length) {
      lapor('ringan', 'Nama penilai terpecah (orang sama, ejaan beda)',
        ganda.length + ' kelompok nama terbaca sama tetapi tersimpan terpisah. ' +
        'Bila ditampilkan apa adanya, satu ulama tampak seperti dua orang.',
        ganda.slice(0, 5).map(g => g.join('  ==  ')));
    }

    // Label yang bukan nama orang.
    const bukanNama = jalankanSql(
      "SELECT nama_penilai, COUNT(*) FROM grading " +
      "WHERE lower(nama_penilai) LIKE '%para ulama%' OR lower(nama_penilai) LIKE '%muhaddithun%' " +
      'GROUP BY 1');
    if (bukanNama.length) {
      lapor('sedang', 'Nama penilai berisi label kumpulan, bukan nama orang',
        'Ini BUKAN kesepakatan ulama — ini penilai yang tidak tercatat. ' +
        'Menampilkannya sebagai "konsensus" = klaim tanpa dasar.',
        bukanNama.map(r => r[0] + ': ' + r[1] + ' baris'));
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa grading', String(e.message).slice(0, 160), []); }

  // 1.5 — takhrij: label 'terverifikasi' tidak bisa dipercaya ---------------
  try {
    const tv = jalankanSql(
      "SELECT sumber, COUNT(*) FROM takhrij WHERE data_status='terverifikasi' GROUP BY 1 LIMIT 200");
    if (tv.length) {
      let terendah = 101;
      const contohPendek = [];
      for (const r of tv) {
        const m = String(r[0]).match(/(\d+)\s*%/);
        if (m) {
          const v = Number(m[1]);
          if (v < terendah) terendah = v;
          if (v <= 60) contohPendek.push(r[0] + ' — ' + r[1] + ' baris');
        }
      }
      lapor('sedang', 'Label "terverifikasi" pada takhrij tidak konsisten',
        'Ada baris berlabel terverifikasi dengan kesesuaian teks serendah ' + terendah + '%. ' +
        'Artinya label ini hasil heuristik otomatis, BUKAN pemeriksaan manusia — ' +
        'jangan dipakai sebagai penanda kualitas di UI.',
        contohPendek.slice(0, 5));
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa takhrij', String(e.message).slice(0, 160), []); }

  // 1.6 — kitab: nama imam & tahun wafat (untuk citation) -------------------
  try {
    const kk = jalankanSql(
      "SELECT kode, CASE WHEN imam IS NULL OR TRIM(imam)='' THEN 0 ELSE 1 END, " +
      "CASE WHEN tahun_wafat IS NULL OR TRIM(tahun_wafat)='' THEN 0 ELSE 1 END FROM kitab");
    const imamKosong = kk.filter(r => !r[1]).map(r => r[0]);
    const thnKosong = kk.filter(r => !r[2]).map(r => r[0]);
    if (imamKosong.length) {
      lapor('ringan', 'kitab tanpa nama imam (citation jadi tidak lengkap)',
        imamKosong.length + ' dari ' + kk.length + ' kitab tidak punya kolom imam.', imamKosong);
    }
    if (thnKosong.length) {
      lapor('ringan', 'kitab tanpa tahun wafat imam',
        thnKosong.length + ' dari ' + kk.length + ' kitab tidak punya tahun_wafat.', thnKosong);
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa kitab', String(e.message).slice(0, 160), []); }

  // 1.7 — sanad: kelengkapan dasar ------------------------------------------
  try {
    const s = jalankanSql('SELECT COUNT(DISTINCT hadis_id) FROM sanad');
    const h = jalankanSql('SELECT COUNT(*) FROM hadis');
    if (s[0][0] < h[0][0]) {
      lapor('berat', 'Ada hadis tanpa sanad',
        (h[0][0] - s[0][0]) + ' hadis tidak punya baris sanad, sehingga pohon tasyjir ' +
        'tidak bisa digambar untuk hadis itu.', []);
    }
  } catch (e) { lapor('ringan', 'Gagal memeriksa sanad', String(e.message).slice(0, 160), []); }
}

// ---------------------------------------------------------------------------
// BAGIAN 2 — berkas chunks/ (yang benar-benar dilihat pengguna)
// ---------------------------------------------------------------------------
function periksaChunks() {
  if (!fs.existsSync(DIR_CHUNKS)) {
    lapor('ringan', 'Folder chunks/ tidak ada', 'Tidak ada: ' + DIR_CHUNKS, []);
    return;
  }
  const berkas = fs.readdirSync(DIR_CHUNKS).filter(f => /^chunk_\d+\.json$/.test(f));
  let totalHadis = 0, tanpaMukhrij = 0, tanpaBAr = 0, sumberAneh = 0, babPalsu = 0;
  const contohSumberAneh = [];
  const contohBabPalsu = [];
  const SUMBER_DIKENAL = /dorar\.net|sunnah\.com|al-maktaba\.org/i;

  for (const f of berkas) {
    let arr;
    try { arr = JSON.parse(fs.readFileSync(path.join(DIR_CHUNKS, f), 'utf8')); }
    catch {
      lapor('berat', 'chunk tidak bisa dibaca: ' + f, 'JSON rusak — web akan gagal memuatnya.', []);
      continue;
    }
    if (!Array.isArray(arr)) continue;
    for (const h of arr) {
      totalHadis++;
      const mk = Array.isArray(h.mukhrij) ? h.mukhrij : [];
      if (!mk.length) tanpaMukhrij++;
      for (const m of mk) {
        if (!m.b_ar) tanpaBAr++;
        const u = String(m.url || '');
        if (u && !SUMBER_DIKENAL.test(u)) {
          sumberAneh++;
          if (contohSumberAneh.length < 6) contohSumberAneh.push('hadis ' + h.id + ': ' + u);
        }
        // Bab palsu: `b_ar` memuat NAMA KITAB, bukan bab.
        // Cacat nyata: web menaruh nilai ini di posisi bab, sehingga pembaca
        // melihat "bab Kitab Iman" — padahal itu nama kitabnya.
        const t = normalisasiArab(m.b_ar);
        if (t && !t.includes('باب') && t.indexOf('كتاب') === 0) {
          babPalsu++;
          if (contohBabPalsu.length < 6) {
            contohBabPalsu.push('hadis ' + h.id + ' (' + (m.n_translit || '?') + '): ' + String(m.b_ar).slice(0, 45));
          }
        }
      }
    }
  }

  console.log('  chunks/   : ' + berkas.length + ' berkas, ' + totalHadis + ' hadis');
  console.log('  mukhrij   : ' + tanpaBAr + ' baris tanpa b_ar (wajar, bukan temuan)');

  if (tanpaMukhrij) {
    lapor('berat', 'Hadis di chunk tanpa sumber',
      tanpaMukhrij + ' hadis di chunks/ tidak punya mukhrij.', []);
  }
  if (babPalsu) {
    lapor('sedang', 'chunk: b_ar memuat NAMA KITAB di posisi bab',
      babPalsu + ' baris diawali "كتاب" tanpa kata "باب". ' +
      'Karena web menaruh nilai ini di posisi bab, pembaca melihat ' +
      '"bab Kitab Iman" — padahal itu nama kitabnya, bukan babnya.',
      contohBabPalsu);
  }
  if (sumberAneh) {
    lapor('ringan', 'Tautan sumber di luar daftar yang dikenal',
      sumberAneh + ' baris mukhrij punya url yang bukan dorar.net/sunnah.com/al-maktaba.org. ' +
      'PERIKSA: sebagian tautan shamela.ws ternyata hanya kotak pencarian ' +
      '(berisi potongan sanad), BUKAN tautan ke hadis nomornya.', contohSumberAneh);
  }
}

// ---------------------------------------------------------------------------
// JALANKAN
// ---------------------------------------------------------------------------
console.log('');
console.log('='.repeat(74));
console.log('PERIKSA INTEGRITAS DATA HADIS — Saung Hadis');
console.log('='.repeat(74));
console.log('  mode   : ' + (CHUNKS_ONLY ? 'chunks saja' : 'database + chunks'));
if (!CHUNKS_ONLY) console.log('  db     : ' + DB_PATH);
console.log('');

if (!CHUNKS_ONLY) {
  console.log('--- Database ---');
  periksaDatabase();
}
console.log('--- Chunks (yang dilihat pengguna) ---');
periksaChunks();

console.log('');
console.log('='.repeat(74));
console.log('TEMUAN');
console.log('='.repeat(74));

if (!temuan.length) {
  console.log('  Tidak ada temuan.');
} else {
  const urut = { berat: 0, sedang: 1, ringan: 2 };
  temuan.sort((a, b) => urut[a.berat] - urut[b.berat]);
  for (const t of temuan) {
    const tanda = t.berat === 'berat' ? '!!' : t.berat === 'sedang' ? ' !' : '  ';
    console.log(tanda + ' [' + t.berat.toUpperCase() + '] ' + t.judul);
    console.log('      ' + t.rincian);
    for (const c of t.contoh) console.log('        · ' + c);
    console.log('');
  }
}

const nBerat = temuan.filter(t => t.berat === 'berat').length;
const nSedang = temuan.filter(t => t.berat === 'sedang').length;
const nRingan = temuan.filter(t => t.berat === 'ringan').length;
console.log('  Ringkasan: ' + nBerat + ' berat · ' + nSedang + ' sedang · ' + nRingan + ' ringan');
console.log('');
console.log('  Catatan: alat ini HANYA MEMBACA. Perbaikan data tetap harus');
console.log('  lewat pipeline/ (aturan #1 repo), bukan dari skrip ini.');
console.log('');

process.exit(nBerat > 0 ? 1 : 0);
