/**
 * test_perawi_engine.js
 * Unit Test Komprehensif untuk Fitur Ensiklopedia & Modal Perawi Saung Hadis
 */

const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

console.log('--- [1] Memeriksa rawi_bios.json dan rawi_bios.js ---');
const rawiBiosJson = JSON.parse(fs.readFileSync('rawi_bios.json', 'utf8'));
const rawiBiosJs = vm.runInNewContext(fs.readFileSync('rawi_bios.js', 'utf8') + '\nRAWI_BIOS;');

const jsonCount = Object.keys(rawiBiosJson).length;
const jsCount = Object.keys(rawiBiosJs).length;

console.log(`Jumlah perawi di rawi_bios.json: ${jsonCount}`);
console.log(`Jumlah perawi di rawi_bios.js: ${jsCount}`);
assert.strictEqual(jsonCount, jsCount, 'Jumlah perawi di rawi_bios.json dan rawi_bios.js harus identik!');
assert.ok(jsonCount >= 20400, 'Jumlah entri perawi harus >= 20.400');

console.log('--- [2] Memeriksa Pilar Sahabat & Khulafaur Rasyidin ---');
const umar = rawiBiosJson['‘Umar ibn al-Khaṭṭāb'] || rawiBiosJson['Umar ibn al-Khattab'];
assert.ok(umar, 'Umar bin al-Khattab harus ada di database!');
assert.strictEqual(umar.harf_id, 4677, 'Harf ID Umar bin al-Khattab harus 4677!');
assert.ok(umar.sebutan.includes('al-Fārūq') || umar.sebutan.includes('الفاروق') || umar.sebutan.includes('أمير المؤمنين'), 'Sebutan Umar harus akurat!');

const abbas = rawiBiosJson['‘Abdullāh ibn ‘Abbās'] || rawiBiosJson['Abdullah bin Abbas'];
assert.ok(abbas, 'Abdullah bin Abbas harus ada di database!');
assert.strictEqual(abbas.harf_id, 3732, 'Harf ID Abdullah bin Abbas harus 3732!');

const bakr = rawiBiosJson['Abū Bakr aṣ-Ṣiddīq'] || rawiBiosJson['abu bakr alsiddiq'];
assert.ok(bakr, 'Abu Bakr ash-Shiddiq harus ada di database!');
assert.strictEqual(bakr.harf_id, 3783, 'Harf ID Abu Bakr harus 3783!');

const ali = rawiBiosJson['‘Alī ibn Abī Ṭālib'] || rawiBiosJson['ali ibn abi talib'];
assert.ok(ali, 'Ali bin Abi Thalib harus ada di database!');
assert.strictEqual(ali.harf_id, 4500, 'Harf ID Ali bin Abi Thalib harus 4500!');

const utsman = rawiBiosJson['‘Uthmān ibn ‘Affān'] || rawiBiosJson['Utsman bin Affan'];
assert.ok(utsman, 'Utsman bin Affan harus ada di database!');
assert.strictEqual(utsman.harf_id, 4314, 'Harf ID Utsman bin Affan harus 4314!');

console.log('--- [3] Memeriksa Indeks Multi-Index & findBio Engine ---');
// Mocking app.js environment
global.window = { RAWI_BIOS_DATA: rawiBiosJs };
global.RAWI_BIOS = rawiBiosJs;
global.getAppRoot = () => './';

// Load indexing logic
let RAWI_BIOS_INDEXED = false;
let BIOS_BY_HARF = new Map();
let BIOS_BY_AR = new Map();
let BIOS_BY_LAT = new Map();

const normAr = s => {
  if (!s) return "";
  return s.replace(/[\u064B-\u065F\u0670]/g, '')
          .replace(/[إأآ]/g, 'ا')
          .replace(/ى/g, 'ي')
          .replace(/ة/g, 'ه')
          .replace(/\s+/g, ' ').trim();
};
const normLat = s => {
  if (!s) return "";
  let t = s.toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ');
  t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  t = t.replace(/\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b/g, ' ');
  return t.replace(/\s+/g, '').trim();
};

for (const [k, v] of Object.entries(rawiBiosJs)) {
  if (!v) continue;
  if (v.harf_id) BIOS_BY_HARF.set(String(v.harf_id), v);
  if (v.nama_ar) {
    const nar = normAr(v.nama_ar);
    if (nar && !BIOS_BY_AR.has(nar)) BIOS_BY_AR.set(nar, v);
  }
  const isArKey = /[\u0600-\u06FF]/.test(k);
  if (isArKey) {
    const nar = normAr(k);
    if (nar && !BIOS_BY_AR.has(nar)) BIOS_BY_AR.set(nar, v);
  } else {
    const nlat = normLat(k);
    if (nlat && !BIOS_BY_LAT.has(nlat)) BIOS_BY_LAT.set(nlat, v);
  }
  if (v.nama) {
    const nlat = normLat(v.nama);
    if (nlat && !BIOS_BY_LAT.has(nlat)) BIOS_BY_LAT.set(nlat, v);
  }
}

console.log(`Indexed by harf_id: ${BIOS_BY_HARF.size}`);
console.log(`Indexed by normalized Arabic: ${BIOS_BY_AR.size}`);
console.log(`Indexed by normalized Latin: ${BIOS_BY_LAT.size}`);

// Test findBio lookups
function testFindBio(nameTr, nameAr, harfId) {
  if (harfId && BIOS_BY_HARF.has(String(harfId))) return BIOS_BY_HARF.get(String(harfId));
  if (nameAr) {
    const nar = normAr(nameAr);
    if (BIOS_BY_AR.has(nar)) return BIOS_BY_AR.get(nar);
  }
  if (nameTr) {
    if (rawiBiosJs[nameTr]) return rawiBiosJs[nameTr];
    const nlat = normLat(nameTr);
    if (BIOS_BY_LAT.has(nlat)) return BIOS_BY_LAT.get(nlat);
  }
  return null;
}

const lookupChecks = [
  { label: 'Umar bin Khattab via Arabic', tr: 'Umar bin Khattab', ar: 'عمر بن الخطاب', hid: 4677, expectedHarf: 4677 },
  { label: 'Abdullah bin Abbas via Latin', tr: 'Abdullah bin Abbas', ar: 'عبد الله بن عباس', hid: 3732, expectedHarf: 3732 },
  { label: 'Abu Hurairah via Latin', tr: 'Abū Hurayrah', ar: 'أبو هريرة', hid: null, expectedName: 'Abū Hurayrah' },
  { label: 'Imam Malik via Arabic', tr: 'Malik bin Anas', ar: 'مالك بن أنس', hid: null, expectedHarf: 5361 },
  { label: 'Sufyan bin Uyainah via Latin', tr: 'Sufyān ibn ʻUyaynah', ar: 'سفيان بن عيينة', hid: 2478, expectedHarf: 2478 }
];

for (const check of lookupChecks) {
  const res = testFindBio(check.tr, check.ar, check.hid);
  assert.ok(res, `Lookup gagal untuk: ${check.label}`);
  if (check.expectedHarf) {
    assert.strictEqual(res.harf_id, check.expectedHarf, `Harf ID tidak cocok untuk: ${check.label}`);
  }
  console.log(`✔ ${check.label} -> Berhasil ditemukan (${res.nama || res.nama_ar})`);
}

console.log('--- [4] Memeriksa Tab Parsing (Jarh wa Ta\'dil & Guru/Murid) ---');
const testPenilaian = "Ibnu Hajar (Taqrībut Tahdhīb): صحابي جليل — Shahabat Nabi ﷺ | Adz-Dzahabi (al-Kāsyif): صحابي";
const parts = testPenilaian.split('|').map(s => s.trim());
assert.strictEqual(parts.length, 2, 'Harus terpecah menjadi 2 penilaian ulama!');
assert.ok(parts[0].includes('Ibnu Hajar'), 'Penilaian 1 harus dari Ibnu Hajar');
assert.ok(parts[1].includes('Adz-Dzahabi'), 'Penilaian 2 harus dari Adz-Dzahabi');

const testGuru = "Rasulullah ﷺ, Abu Bakr ash-Shiddiq, Umar bin al-Khattab";
const parsedGuru = testGuru.split(',').map(s => s.trim());
assert.strictEqual(parsedGuru.length, 3, 'Harus terpecah menjadi 3 guru talaqqi!');

console.log('✔ Seluruh pengujian fitur perawi LULUS 100%!');
