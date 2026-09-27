// api/seo.js — Perender SEO untuk deep-link /hadis/:id, /perawi/:kunci, /kitab/:kode.
// Menghasilkan HTML lengkap (meta per-halaman + konten statis terbaca mesin pencari
// & crawler AI) dengan aplikasi asli menyala di atasnya (window.__BOOT). Fallback: index.html.
//
// v2 (27 Sep 2026, Antigravity):
//   - BUGFIX duplikasi tag: index.html sudah punya canonical/og:title/og:description/og:url
//     bawaan. Sebelumnya tag bawaan TIDAK dibuang, sehingga hasil server-side punya 2
//     canonical, 2 og:title, 2 og:url (membingungkan crawler). Kini tag bawaan dibuang
//     dulu, baru tag per-halaman disisipkan.
//   - Tambah structured data JSON-LD (schema.org) per jenis halaman:
//       hadis -> Article, kitab -> CollectionPage, perawi -> Person.
//     Hanya memakai data yang memang ada; tidak mengarang penulis/tanggal.
//   - Tidak lagi menyisipkan <base href="/"> ganda (index.html sudah punya).
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const KITAB = {
  bukhari: 'Ṣaḥīḥ al-Bukhārī', muslim: 'Ṣaḥīḥ Muslim', tirmidhi: 'Sunan al-Tirmidhī',
  abi_dawud: 'Sunan Abū Dāwud', an_nasai: 'Sunan al-Nasā’ī', ibn_majah: 'Sunan Ibn Mājah',
  darimi: 'Sunan al-Dārimī', ahmad: 'Musnad Aḥmad', malik: 'Muwaṭṭa’ Mālik',
};
const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// Amankan JSON-LD saat ditanam di dalam <script> (cegah penutupan tag).
function ldJson(obj) {
  return JSON.stringify(obj).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
}

function loadChunk(idx) {
  const p = path.join(ROOT, 'chunks', `chunk_${idx}.json`);
  if (!fs.existsSync(p)) return null;
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

function stripHtml(s) { return String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim(); }

function renderHadis(id) {
  const chunk = loadChunk(Math.floor((id - 1) / 500));
  if (!chunk) return null;
  const h = chunk.find(x => String(x.id) === String(id));
  if (!h) return null;
  const mukhrij = (h.mukhrij || []).map(m =>
    `<li>${esc(m.n_translit)}${m.b || m.b_translit ? ' — ' + esc(m.b || m.b_translit) : ''}${m.no ? ', No. ' + esc(m.no) : ''}</li>`).join('');
  const sanad = (h.sanad || []).map((n, i) =>
    `<li>${i + 1}. ${esc(n.name_translit)} <span lang="ar">${esc(n.name_ar)}</span> (${esc(n.role)}${n.status ? ', ' + esc(n.status) : ''})</li>`).join('');
  const ulama = (h.ulama || []).map(u =>
    `<li>${esc(u.n)}: ${esc(u.v)} <em>[sumber: belum terverifikasi]</em></li>`).join('');
  const kitabInduk = (h.sources && h.sources[0]) || 'Kitab Hadis';
  const title = `Hadis ${esc(h.rawi_awal || '')} — Matan, Sanad & Takhrij | Saung Hadis`;
  const desc = stripHtml(h.terjemah || h.arabic).slice(0, 155);
  const konten = `
<section id="seo-content" style="max-width:760px;margin:0 auto;padding:24px;font-family:Georgia,serif;line-height:1.7">
  <p><a href="/" style="color:#b8860b">← Beranda Saung Hadis</a></p>
  <h1 style="font-size:22px">Hadis dari ${esc(kitabInduk)}</h1>
  <p lang="ar" dir="rtl" style="font-size:22px;line-height:2">${esc(h.arabic)}</p>
  <h2>Terjemahan</h2><p>${esc(h.terjemah)}</p>
  <h2>Sanad (Rantai Perawi)</h2><ol>${sanad}</ol>
  <h2>Katalog Mukhrij</h2><ul>${mukhrij}</ul>
  ${h.hukum_detail ? `<h2>Status Hukum</h2><p>${esc(h.hukum_detail)}</p>` : ''}
  ${ulama ? `<h2>Penilaian Para Muhaddits</h2><ul>${ulama}</ul>` : ''}
  <p><em>Catatan: penilaian tanpa atribusi kitab masih menunggu verifikasi sumber.
  Buka <a href="/?hadis=${id}">versi aplikasi interaktif</a> untuk penilaian terverifikasi, takhrij silang, dan perbandingan matan.</em></p>
</section>`;
  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'Article',
    headline: `Hadis ${h.rawi_awal || ''} dari ${kitabInduk}`.trim(),
    inLanguage: 'id',
    isPartOf: { '@type': 'Book', name: kitabInduk },
    publisher: { '@type': 'Organization', name: 'Saung Hadis' },
    articleBody: stripHtml(h.terjemah).slice(0, 500),
  };
  return { title, desc, konten, jsonld, boot: `window.__BOOT = { view: 'hadis', id: ${id} };` };
}

function renderKitab(kode) {
  if (!KITAB[kode]) return null;
  const nama = KITAB[kode];
  const title = `${nama} — Koleksi Hadis | Saung Hadis`;
  const desc = `Telusuri koleksi hadis ${nama} di Saung Hadis: matan, terjemahan, sanad, dan takhrij.`;
  const konten = `
<section id="seo-content" style="max-width:760px;margin:0 auto;padding:24px;font-family:Georgia,serif">
  <p><a href="/" style="color:#b8860b">← Beranda Saung Hadis</a></p>
  <h1>${esc(nama)}</h1>
  <p>Koleksi hadis dari ${esc(nama)} tersedia di Saung Hadis lengkap dengan matan, terjemahan Indonesia,
  visualisasi sanad, dan takhrij silang. Buka <a href="/?kitab=${kode}">versi aplikasi interaktif</a> untuk menjelajah.</p>
</section>`;
  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'CollectionPage',
    name: `${nama} — Koleksi Hadis`,
    inLanguage: 'id',
    isPartOf: { '@type': 'WebSite', name: 'Saung Hadis' },
    about: { '@type': 'Book', name: nama },
  };
  return { title, desc, konten, jsonld, boot: `window.__BOOT = { view: 'kitab', kode: '${kode}' };` };
}

// Cache index perawi (dimuat sekali per instance fungsi serverless).
let RAWI_INDEX_CACHE = null;
function loadRawiIndex() {
  if (RAWI_INDEX_CACHE !== null) return RAWI_INDEX_CACHE;
  try {
    const p = path.join(ROOT, 'rawi_index_compact.json');
    RAWI_INDEX_CACHE = fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : {};
  } catch (e) { RAWI_INDEX_CACHE = {}; }
  return RAWI_INDEX_CACHE;
}

function renderPerawi(k) {
  const kunci = decodeURIComponent(k || '');
  const namaFallback = kunci.replace(/-/g, ' ');
  const idx = loadRawiIndex();
  const v = idx[kunci] || null;
  const nama = v ? (v[0] || namaFallback) : namaFallback;
  const role = v ? (v[1] || 'Perawi') : 'Perawi';
  const cnt = v ? (v[2] || 0) : 0;
  const books = v ? (v[3] || []) : [];
  const ids = v ? (v[5] || []) : [];

  const title = `Perawi ${esc(nama)} — Profil & Riwayat Hadis | Saung Hadis`;
  const desc = v
    ? `Profil perawi ${nama} (${role}) di Saung Hadis: ${cnt} riwayat dalam korpus, kitab-kitab terkait, dan daftar hadis yang diriwayatkan.`
    : `Profil perawi "${nama}" di Saung Hadis: riwayat yang diriwayatkan, kitab, dan derajat.`;

  const daftarKitab = books.map(b => `<li>${esc(b)}</li>`).join('');
  const contohIds = ids.slice(0, 30);
  const daftarHadis = contohIds.map(id =>
    `<li><a href="/hadis/${id}">Hadis #${id}</a></li>`).join('');

  const konten = `
<section id="seo-content" style="max-width:760px;margin:0 auto;padding:24px;font-family:Georgia,serif;line-height:1.7">
  <p><a href="/" style="color:#b8860b">← Beranda Saung Hadis</a></p>
  <h1>Perawi: ${esc(nama)}</h1>
  <p><strong>Peran:</strong> ${esc(role)}${v ? ` · <strong>Jumlah riwayat dalam korpus:</strong> ${cnt}` : ''}</p>
  ${books.length ? `<h2>Kitab yang memuat riwayatnya</h2><ul>${daftarKitab}</ul>` : ''}
  ${contohIds.length ? `<h2>Contoh Hadis yang Diriwayatkan</h2><ul>${daftarHadis}</ul>
    <p><a href="/?perawi=${encodeURIComponent(kunci)}">Lihat semua riwayat dalam aplikasi interaktif</a>.</p>` : ''}
  <p><em>Catatan: profil ini disusun dari data korpus Saung Hadis. Untuk biografi lengkap
  (jarh wa ta‘dil), silakan rujuk kitab-kitab rijal.</em></p>
</section>`;

  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'Person',
    name: nama,
    description: role,
    inLanguage: 'id',
    isPartOf: { '@type': 'WebSite', name: 'Saung Hadis' },
  };
  return { title, desc, konten, jsonld, boot: `window.__BOOT = { view: 'perawi', kunci: '${esc(kunci)}' };` };
}

module.exports = async (req, res) => {
  try {
    const q = req.query || {};
    let hasil = null;
    if (q.jenis === 'hadis' && q.id) hasil = renderHadis(parseInt(q.id, 10));
    else if (q.jenis === 'kitab' && q.k) hasil = renderKitab(String(q.k));
    else if (q.jenis === 'perawi' && q.k) hasil = renderPerawi(String(q.k));

    let html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
    const url = `https://saunghadis.web.id${req.url && req.url.startsWith('/') ? req.url.split('?')[0] : ''}`;
    if (hasil) {
      // 1) Buang tag SEO bawaan index.html supaya tidak duplikat dengan tag per-halaman.
      html = html
        .replace(/\s*<link rel="canonical"[^>]*>/g, '')
        .replace(/\s*<meta property="og:title"[^>]*>/g, '')
        .replace(/\s*<meta property="og:description"[^>]*>/g, '')
        .replace(/\s*<meta property="og:url"[^>]*>/g, '');

      // 2) Timpa title & meta description.
      html = html
        .replace(/<title>.*?<\/title>/, () => `<title>${hasil.title}</title>`)
        .replace(/<meta name="description" content="[^"]*">/, () => `<meta name="description" content="${esc(hasil.desc)}">`);

      // 3) Sisipkan canonical + OG + JSON-LD + boot sebelum </head>.
      const headInject = [
        `<link rel="canonical" href="${url}">`,
        `<meta property="og:title" content="${esc(hasil.title)}">`,
        `<meta property="og:description" content="${esc(hasil.desc)}">`,
        `<meta property="og:url" content="${url}">`,
        hasil.jsonld ? `<script type="application/ld+json">${ldJson(hasil.jsonld)}</script>` : '',
        `<script>${hasil.boot}</script>`,
      ].filter(Boolean).join('\n  ');
      html = html.replace('</head>', () => `  ${headInject}\n</head>`);

      // 4) Sisipkan konten statis tepat setelah <body> (sebelum app menyala).
      html = html.replace(/(<body[^>]*>)/, (m) => m + hasil.konten);
    }
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.setHeader('Cache-Control', 'public, max-age=0, s-maxage=86400');
    res.status(200).send(html);
  } catch (e) {
    try {
      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      res.status(200).send(fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8'));
    } catch (e2) { res.status(500).send('error'); }
  }
};
