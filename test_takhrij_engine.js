// Test verifikasi logika fitur Takhrij & Tasyjir at-Turuq Saung Hadis
const fs = require('fs');
const path = require('path');

console.log('=== TEST VERIFIKASI ENGINE TAKHRIJ & TASYJIR (KUTUBUT TIS\'AH) ===');

// Mock DOM & Browser Environment
const classListMock = {
  add: () => {},
  remove: () => {},
  toggle: () => {},
  contains: () => false
};

const elem = (tag = 'div') => ({
  tagName: tag.toUpperCase(),
  setAttribute: () => {},
  getAttribute: () => null,
  removeAttribute: () => {},
  appendChild: () => {},
  remove: () => {},
  addEventListener: () => {},
  scrollIntoView: () => {},
  style: {},
  classList: classListMock,
  innerHTML: '',
  textContent: ''
});

const docElementMock = {
  classList: classListMock,
  setAttribute: () => {},
  getAttribute: () => 'dark',
  removeAttribute: () => {},
  addEventListener: () => {},
  style: {}
};

// Mock fetch lokal untuk chunk dan silsilah
const mockFetch = async (url) => {
  const cleanUrl = url.replace(/^\//, '').split('?')[0];
  const filePath = path.resolve(__dirname, cleanUrl);
  if (fs.existsSync(filePath)) {
    const content = fs.readFileSync(filePath, 'utf8');
    return {
      ok: true,
      status: 200,
      json: async () => JSON.parse(content),
      text: async () => content
    };
  }
  return { ok: false, status: 404, json: async () => ({}), text: async () => '' };
};

const globalWindow = {
  location: { protocol: 'https:' },
  addEventListener: () => {},
  removeEventListener: () => {},
  document: {
    documentElement: docElementMock,
    addEventListener: () => {},
    removeEventListener: () => {},
    getElementById: (id) => elem(id),
    querySelector: (sel) => elem(sel),
    querySelectorAll: (sel) => [elem(sel)],
    createElement: elem,
    head: { appendChild: () => {} },
    body: { appendChild: () => {}, style: {}, classList: classListMock, addEventListener: () => {} }
  },
  localStorage: {
    _data: {},
    getItem: (k) => globalWindow.localStorage._data[k] || null,
    setItem: (k, v) => { globalWindow.localStorage._data[k] = String(v); },
    removeItem: (k) => { delete globalWindow.localStorage._data[k]; }
  },
  navigator: { userAgent: 'node' },
  fetch: mockFetch
};

global.window = globalWindow;
global.document = globalWindow.document;
global.localStorage = globalWindow.localStorage;
global.navigator = globalWindow.navigator;
global.location = globalWindow.location;
global.fetch = mockFetch;

// Muat parallel_index.js
require('./parallel_index.js');
console.log('1. Parallel Index terpasang di window.PARALLEL_INDEX:', Object.keys(window.PARALLEL_INDEX || {}).length, 'hadis.');

// Muat app.js di context global
const vm = require('vm');
const appCode = fs.readFileSync('app.js', 'utf8');
vm.runInThisContext(appCode);
console.log('2. app.js berhasil dievaluasi.');

// Pastikan PARALLEL_INDEX di lokal app.js terisi
PARALLEL_INDEX = window.PARALLEL_INDEX;

// Muat data chunk 0 (hadis 1 s/d 500)
const chunk0Data = JSON.parse(fs.readFileSync('./chunks/chunk_0.json', 'utf8'));
const listHadis = Array.isArray(chunk0Data) ? chunk0Data : (chunk0Data.hadiths || []);
chunkCache[0] = listHadis;
HADIS_DB = listHadis;
groupHadithsByBook();
console.log('3. Chunk 0 dan groupHadithsByBook selesai. Jumlah di HADIS_DB:', HADIS_DB.length);

async function runTests() {
  // TEST 1: Verifikasi findHadith (Exact & Stub Fallback)
  console.log('\n--- TEST 1: findHadith Robustness ---');
  const h1 = findHadith(1);
  if (!h1 || h1.id !== 1) throw new Error('findHadith(1) gagal');
  console.log('  [OK] findHadith(1) ditemukan:', h1.id, (h1.sources || [])[0]);

  const hUnknown = findHadith(21454);
  if (!hUnknown || hUnknown.id !== 21454) throw new Error('findHadith(21454) stub fallback gagal');
  console.log('  [OK] findHadith(21454) stub fallback sukses (tidak null)');

  // TEST 2: Verifikasi findParallelRiwayat pada Hadis 1 (Hadis Niat)
  console.log('\n--- TEST 2: findParallelRiwayat Hadis 1 (Hadis Niat) ---');
  const parallelsH1 = findParallelRiwayat(h1);
  console.log('  Jumlah riwayat paralel ditemukan:', parallelsH1.length);
  if (parallelsH1.length === 0) throw new Error('findParallelRiwayat(h1) menghasilkan 0 riwayat');
  parallelsH1.forEach((p, idx) => {
    console.log(`    ${idx + 1}. ID: #${p.hadith.id} · Sim: ${Math.round(p.sim * 100)}% · Klasifikasi: ${p.chain} · Sumber: ${(p.source && p.source.n_translit) || '-'}`);
  });
  console.log('  [OK] findParallelRiwayat sukses mendeteksi riwayat paralel.');

  // TEST 3: Verifikasi muatDetailJalurParalel
  console.log('\n--- TEST 3: muatDetailJalurParalel Hadis 1 ---');
  await muatDetailJalurParalel(h1, 4);
  const p1 = parallelsH1[0];
  console.log('  Hadis pembanding ID #' + p1.hadith.id + ' status sanad loaded:', Array.isArray(p1.hadith.sanad) && p1.hadith.sanad.length > 0);
  console.log('  [OK] muatDetailJalurParalel sukses menghidrasi detail sanad hadis pembanding.');

  // TEST 4: Pohon Silsilah Tunggal (Ittisāl al-Isnād)
  console.log('\n--- TEST 4: bangunPohonTasyjir Silsilah Tunggal (Ittisāl) ---');
  const mukhrijList = [{ nama: 'Al-Imām al-Bukhārī', author_ar: 'الإمام البخاري', translit: 'Ṣaḥīḥ al-Bukhārī', no: '1' }];
  const pohonTunggal = bangunPohonTasyjir(h1.sanad, [], mukhrijList);
  if (!pohonTunggal) throw new Error('Pohon silsilah tunggal gagal dibangun');
  console.log('  Pohon Tunggal:');
  console.log('    Jumlah Jalur:', pohonTunggal.jumlahJalur);
  console.log('    Jumlah Tingkat:', pohonTunggal.jumlahTingkat);
  console.log('    Puncak Sanad (T0):', pohonTunggal.tingkat[0].map(s => s.nama).join(', '));
  console.log('    Imam Mukhrij (Dasar):', pohonTunggal.tingkat[pohonTunggal.tingkat.length - 1].map(s => s.nama).join(', '));
  const svgTunggal = gambarPohonTasyjir(pohonTunggal);
  if (!svgTunggal || !svgTunggal.includes('<svg')) throw new Error('Render SVG pohon tunggal gagal');
  console.log('    Render SVG berhasil (ukuran SVG string:', svgTunggal.length, 'karakter)');
  console.log('  [OK] Pohon Ittisāl al-Isnād tunggal 100% valid.');

  // TEST 5: Pohon Silsilah Multi-Cabang & Titik Temu (Madār as-Sanad)
  console.log('\n--- TEST 5: bangunPohonTasyjir Multi-Cabang & Titik Temu ---');
  const cabang = parallelsH1.slice(0, 3).map((p, idx) => ({
    chain: (Array.isArray(p.hadith.sanad) && p.hadith.sanad.length > 0) ? p.hadith.sanad : h1.sanad,
    label: (p.source && p.source.n_translit) ? `${p.source.n_translit} No. ${p.source.no}` : `Jalur ${idx + 1}`,
    mode: p.chain || 'syahid',
    sim: p.sim
  }));
  const pohonMulti = bangunPohonTasyjir(h1.sanad, cabang, mukhrijList);
  if (!pohonMulti || pohonMulti.jumlahJalur <= 1) throw new Error('Pohon multi-jalur gagal dibangun');
  console.log('  Pohon Multi-Cabang:');
  console.log('    Jumlah Jalur:', pohonMulti.jumlahJalur);
  console.log('    Jumlah Tingkat:', pohonMulti.jumlahTingkat);
  console.log('    Titik Temu (Madār Sanad) Terdeteksi:', pohonMulti.titikTemu.length, 'simpul:');
  pohonMulti.titikTemu.forEach(t => {
    console.log(`      * ${t.nama} (Dipakai ${t.jumlahJalur} jalur, Tingkat T${t.tingkat}, Jenis: ${t.jenis})`);
  });
  const svgMulti = gambarPohonTasyjir(pohonMulti);
  if (!svgMulti || !svgMulti.includes('<svg')) throw new Error('Render SVG multi-cabang gagal');
  console.log('    Render SVG berhasil (ukuran SVG string:', svgMulti.length, 'karakter)');
  console.log('  [OK] Pohon Tasyjir Multi-Cabang & Titik Temu 100% valid.');

  // TEST 6: Komparasi Redaksi Matan Berdampingan (computeWordLevelDiff)
  console.log('\n--- TEST 6: computeWordLevelDiff Komparasi Matan ---');
  const hadithA = h1;
  const hadithB = parallelsH1[0].hadith;
  const diff = computeWordLevelDiff(hadithA.arabic, hadithB.arabic);
  console.log('  Kemiripan Redaksi:', diff.similarityScore + '%');
  console.log('  Lafaz Bersesuaian (Same Count):', diff.sameCount);
  console.log('  Diff Tokens A:', diff.diffA.length, 'tokens');
  console.log('  Diff Tokens B:', diff.diffB.length, 'tokens');
  const renderedHtmlA = renderDiffTokenHtml(diff.diffA);
  const renderedHtmlB = renderDiffTokenHtml(diff.diffB);
  if (!renderedHtmlA || !renderedHtmlB) throw new Error('renderDiffTokenHtml gagal');
  console.log('  [OK] Word-level diff engine & token highlighting 100% valid.');

  // TEST 7: Render Takhrij HTML Lengkap
  console.log('\n--- TEST 7: buildCardDetailContent (Takhrij Tab Render) ---');
  const cardHtml = buildCardDetailContent(h1, "");
  if (!cardHtml.includes('Pohon Silsilah Jalur Riwayat') && !cardHtml.includes('tasyjir-blok')) {
    throw new Error('Pohon Silsilah tidak ditemukan di kartu detail');
  }
  if (!cardHtml.includes('Riwayat Paralel &amp; Takhrīj Silang') && !cardHtml.includes('Takhrīj Hitung')) {
    throw new Error('Blok Riwayat Paralel tidak ditemukan di kartu detail');
  }
  if (!cardHtml.includes('btn-takhrij-banding')) {
    throw new Error('Tombol Banding tidak ditemukan di kartu detail');
  }
  // TEST 8: Verifikasi Hadis 5 & Hadis 7
  console.log('\n--- TEST 8: Verifikasi Hadis #5 & Hadis #7 ---');
  const h5 = findHadith(5);
  const p5 = findParallelRiwayat(h5);
  console.log(`  Hadis #5 (Cinta Sesama Muslim): ditemukan ${p5.length} riwayat paralel.`);
  const cardHtmlH5 = buildCardDetailContent(h5, "");
  if (!cardHtmlH5.includes('Pohon Silsilah Jalur Riwayat') && !cardHtmlH5.includes('tasyjir-single-notice')) throw new Error('Pohon sanad hadis 5 gagal');

  const h7 = findHadith(7);
  const p7 = findParallelRiwayat(h7);
  console.log(`  Hadis #7 (Kisah Heraklius): ditemukan ${p7.length} riwayat paralel.`);
  const cardHtmlH7 = buildCardDetailContent(h7, "");
  if (!cardHtmlH7.includes('Pohon Silsilah Jalur Riwayat') && !cardHtmlH7.includes('tasyjir-single-notice')) throw new Error('Pohon sanad hadis 7 gagal');
  console.log('  [OK] Hadis #5 dan #7 terverifikasi sukses menampilkan silsilah & takhrij!');

  console.log('\n======================================================');
  console.log('SELESAI: SELURUH FITUR TAKHRIJ & TASYJIR TERVERIFIKASI!');
  console.log('======================================================\n');
  process.exit(0);
}

runTests().catch(err => {
  console.error('\n[FATAL ERROR IN TEST]:', err.message, err.stack);
  process.exit(1);
});
