#!/usr/bin/env node
/**
 * tools/probe_status.js — Probe situs dengan browser SUNGGUHAN (headless Chrome/Edge),
 * lalu hasilkan data nyata untuk /status.json.
 *
 * Prinsip: TIDAK menebak dari config. Semua angka (status rute, jumlah hasil pencarian,
 * metrik performa) diukur dari browser yang benar-benar membuka situs & menjalankan JS.
 *
 * Pemakaian:
 *   node tools/probe_status.js                 # pakai Chrome/Edge yang terdeteksi
 *   CHROME_PATH=/usr/bin/google-chrome node tools/probe_status.js
 *   BASE_URL=https://saunghadis.web.id node tools/probe_status.js
 *
 * Keluaran: menulis status.json (isi nyata) — atau path dari OUT_FILE.
 * Skrip ini TIDAK menyentuh database produksi; jumlah perawi dibaca read-only.
 */
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const BASE = process.env.BASE_URL || 'https://saunghadis.web.id';
const ROOT = path.join(__dirname, '..');
const OUT_FILE = process.env.OUT_FILE || path.join(ROOT, 'status.json');
const DB = process.env.DB_FILE || path.join(ROOT, 'data', 'saung_master.db');

const RUTE = ['/', '/cari', '/perawi', '/jelajah', '/kajian', '/metodologi'];

function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) return process.env.CHROME_PATH;
  const kandidat = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    path.join(process.env.LOCALAPPDATA || '', 'Google\\Chrome\\Application\\chrome.exe'),
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ];
  for (const p of kandidat) { try { if (p && fs.existsSync(p)) return p; } catch (e) {} }
  return null;
}

function bacaVersiBuild() {
  try {
    const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
    const m = html.match(/name="version"\s+content="([^"]+)"/);
    return m ? m[1] : null;
  } catch (e) { return null; }
}

function bacaJumlahPerawi() {
  try {
    const { DatabaseSync } = require('node:sqlite');
    const db = new DatabaseSync(DB, { readOnly: true });
    const row = db.prepare('SELECT COUNT(*) AS n FROM rawi').get();
    db.close();
    return row && row.n != null ? row.n : null;
  } catch (e) {
    return null;
  }
}

function nowIso() { return new Date().toISOString(); }

// Picu pemuatan database hadis secara eksplisit. Di situs, DB dimuat LAZY
// (baru dijalankan saat pencarian/jelajah) — jadi probe harus memanggilnya sendiri,
// kalau tidak akan menunggu selamanya.
async function picuMuatDb(page) {
  return await page.evaluate(() => {
    try {
      if (typeof loadHadisDatabase === 'function') { loadHadisDatabase(); return true; }
    } catch (e) {}
    return false;
  }).catch(() => false);
}

async function tungguDbSiap(page, timeoutMs = 180000) {
  const mulai = Date.now();
  while (Date.now() - mulai < timeoutMs) {
    const siap = await page.evaluate(() => {
      try { return (typeof isDatabaseLoaded !== 'undefined') && isDatabaseLoaded === true; }
      catch (e) { return false; }
    }).catch(() => false);
    if (siap) return true;
    await new Promise(r => setTimeout(r, 500));
  }
  return false;
}

// Jalankan pencarian & tunggu hasil nyata. HANYA dipanggil setelah DB siap,
// supaya ".empty" benar-benar berarti "0 hasil" (bukan placeholder memuat).
async function jalankanPencarian(page, kata) {
  // Reset indikator hasil sebelumnya agar tidak salah baca
  await page.evaluate((q) => {
    const inp = document.getElementById('q-search') || document.getElementById('q-home');
    if (inp) inp.value = q;
    // Tandai awal pencarian
    window.__lastProbedQuery = q;
    if (typeof runSearch === 'function') runSearch(q);
  }, kata);

  const mulai = Date.now();
  // Berikan waktu minimal 500ms agar event loop dan Web Worker mulai memproses
  await new Promise(r => setTimeout(r, 600));

  while (Date.now() - mulai < 60000) {
    const hasil = await page.evaluate(() => {
      try {
        const c = document.getElementById('results-container');
        if (!c) return { n: null, siap: false };

        // 1. Cek apakah ada label hasil (misal: "X Hadis Ditemukan untuk: ...")
        const label = c.querySelector('.section-label');
        if (label && /Hadis Ditemukan/.test(label.textContent)) {
          const m = label.textContent.match(/(\d+)\s+Hadis Ditemukan/);
          if (m) return { n: parseInt(m[1], 10), siap: true };
          if (typeof currentSearchResults !== 'undefined' && Array.isArray(currentSearchResults)) {
            return { n: currentSearchResults.length, siap: true };
          }
        }

        // 2. Cek apakah ada kartu hasil pencarian
        const cards = c.querySelectorAll('.result-card');
        if (cards && cards.length > 0) {
          const n = (typeof currentSearchResults !== 'undefined' && Array.isArray(currentSearchResults))
            ? currentSearchResults.length
            : cards.length;
          return { n, siap: true };
        }

        // 3. Cek empty state SETELAH pencarian berjalan (bukan pesan awal "Mulai Pencarian")
        const empty = c.querySelector('.empty');
        if (empty) {
          const text = empty.textContent || '';
          // Jika masih menampilkan instruksi awal atau loading, abaikan
          if (/Mulai Pencarian|Menelusuri|Memuat Database|Mengunduh/i.test(text)) {
            return { n: null, siap: false };
          }
          // Jika menampilkan "Tidak ada hadis ditemukan" atau judul empty hasil
          if (/Tidak ada|tidak ditemukan/i.test(text)) {
            return { n: 0, siap: true };
          }
        }
      } catch (e) {}
      return { n: null, siap: false };
    }).catch(() => ({ n: null, siap: false }));

    if (hasil.siap) return hasil.n;
    await new Promise(r => setTimeout(r, 400));
  }
  return null;
}

async function main() {
  const catatan = [];
  const out = {
    versi_build: bacaVersiBuild(),
    waktu_deploy_terakhir: null,
    waktu_status_dihasilkan: nowIso(),
    cek_rute: {},
    cek_pencarian_indonesia: {},
    cek_pencarian_arab: {},
    waktu_interaktif_ms: null,
    waktu_first_contentful_paint_ms: null,
    jumlah_perawi_sekarang: bacaJumlahPerawi(),
    catatan: '',
  };

  const chromePath = findChrome();
  const launchOpts = {
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
  };
  if (chromePath) launchOpts.executablePath = chromePath;

  let browser;
  try {
    browser = await puppeteer.launch(launchOpts);
  } catch (e) {
    out.catatan = 'GAGAL meluncurkan browser: ' + e.message;
    fs.writeFileSync(OUT_FILE, JSON.stringify(out, null, 2) + '\n', 'utf8');
    console.error(out.catatan);
    process.exit(1);
  }

  try {
    for (const rute of RUTE) {
      const page = await browser.newPage();
      await page.setCacheEnabled(false); // hindari 304 dari cache; paksa respons asli
      try {
        const resp = await page.goto(BASE + rute, { waitUntil: 'domcontentloaded', timeout: 45000 });
        let kode = resp ? resp.status() : null;
        // 304 = cache edge Vercel; perlakukan sebagai sehat (200) tapi catat.
        if (kode === 304) { kode = 200; catatan.push(`rute ${rute} mengembalikan 304 (cache) — dihitung 200`); }
        out.cek_rute[rute] = kode;
      } catch (e) {
        out.cek_rute[rute] = 'ERROR: ' + e.message.slice(0, 80);
        catatan.push(`rute ${rute} gagal: ${e.message.slice(0, 80)}`);
      } finally {
        await page.close();
      }
    }

    const page = await browser.newPage();
    await page.setCacheEnabled(false);
    await page.goto(BASE + '/cari', { waitUntil: 'networkidle2', timeout: 60000 }).catch(() => {});

    const perf = await page.evaluate(() => {
      const res = { fcp: null, interactive: null };
      try {
        const paints = performance.getEntriesByType('paint');
        const fcp = paints.find(p => p.name === 'first-contentful-paint');
        if (fcp) res.fcp = Math.round(fcp.startTime);
        const nav = performance.getEntriesByType('navigation')[0];
        if (nav && nav.domInteractive) res.interactive = Math.round(nav.domInteractive);
      } catch (e) {}
      return res;
    }).catch(() => ({ fcp: null, interactive: null }));
    out.waktu_first_contentful_paint_ms = perf.fcp;
    out.waktu_interaktif_ms = perf.interactive;

    // PICU pemuatan DB (lazy) lalu tunggu siap.
    const dipicu = await picuMuatDb(page);
    if (!dipicu) catatan.push('fungsi loadHadisDatabase tidak ditemukan di halaman');
    const siap = await tungguDbSiap(page);
    if (!siap) catatan.push('database hadis tidak terdeteksi siap dalam batas waktu; hasil pencarian mungkin null');

    if (siap) {
      for (const kata of ['shalat', 'umar', 'allah']) {
        const n = await jalankanPencarian(page, kata);
        out.cek_pencarian_indonesia[kata] = n;
        if (n === null) catatan.push(`pencarian "${kata}" tidak menghasilkan angka`);
      }

      const ftsOk = await page.evaluate(async () => {
        try {
          if (typeof ensureFtsIndexLoaded === 'function') {
            await ensureFtsIndexLoaded();
            const mulai = Date.now();
            while (Date.now() - mulai < 120000) {
              try { if (typeof HADIS_FTS !== 'undefined' && HADIS_FTS && Object.keys(HADIS_FTS).length) return true; } catch (e) {}
              await new Promise(r => setTimeout(r, 500));
            }
          }
        } catch (e) {}
        return false;
      }).catch(() => false);
      if (!ftsOk) catatan.push('FTS tidak termuat dalam batas waktu; pencarian Arab mungkin kurang akurat');

      const nArab = await jalankanPencarian(page, 'صلاة');
      out.cek_pencarian_arab['صلاة'] = nArab;
      if (nArab === null) catatan.push('pencarian Arab "صلاة" tidak menghasilkan angka');
    } else {
      for (const kata of ['shalat', 'umar', 'allah']) out.cek_pencarian_indonesia[kata] = null;
      out.cek_pencarian_arab['صلاة'] = null;
    }

    await page.close();

    try {
      const p2 = await browser.newPage();
      await p2.setCacheEnabled(false);
      const r = await p2.goto(BASE + '/', { waitUntil: 'domcontentloaded', timeout: 45000 });
      const lm = r && r.headers() ? (r.headers()['last-modified'] || r.headers()['date']) : null;
      if (lm) out.waktu_deploy_terakhir = new Date(lm).toISOString();
      await p2.close();
    } catch (e) {
      catatan.push('gagal ambil header deploy: ' + e.message.slice(0, 60));
    }
  } finally {
    await browser.close();
  }

  out.catatan = catatan.length ? catatan.join(' | ') : '';
  fs.writeFileSync(OUT_FILE, JSON.stringify(out, null, 2) + '\n', 'utf8');
  console.log('status.json ditulis ke', OUT_FILE);
  console.log(JSON.stringify(out, null, 2));
}

main().catch(e => { console.error('probe gagal:', e); process.exit(1); });
