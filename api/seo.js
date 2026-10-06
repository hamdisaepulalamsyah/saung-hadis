// api/seo.js — Perender SEO untuk deep-link /hadis/:id, /perawi/:kunci, /kitab/:kode.
// Menghasilkan HTML lengkap (meta per-halaman + konten statis terbaca mesin pencari
// & crawler AI) dengan aplikasi asli menyala di atasnya (window.__BOOT). Fallback: index.html.
//
// v3 (Okt 2026):
//   - Canonical & Open Graph domain disatukan ke https://www.saunghadis.com
//   - Hilangkan penomoran ganda "1. 1." pada sanad (ol sudah bernomor)
//   - Bersihkan tanda kurung kosong () pada perawi
//   - Meta description mengekstrak matan inti hadis (tidak terpotong kalimat sanad)
//   - Lengkapi halaman kitab statis dengan profil imam, biografi, & sistematika bab
//   - Sembunyikan boilerplate beranda (hero, carousel, glosarium) saat menyajikan konten statis SEO
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const BASE_URL = 'https://www.saunghadis.com';

const KITAB_DETAIL = {
  bukhari: {
    nama: 'Ṣaḥīḥ al-Bukhārī',
    imam: 'al-Imām Muḥammad ibn Ismā‘īl al-Bukhārī',
    wafat: '256 H / 870 M',
    jumlah: '±7.008 hadis (penomoran al-Alamiyyah) / 7.563 hadis (Darussalam)',
    desc: 'Kitab hadis paling sahih (Aṣaḥḥ al-Kutub) di bawah Al-Qur’an menurut ijma‘ ulama Ahlus Sunnah. Disusun selama 16 tahun melalui seleksi ketat dari 600.000 riwayat dengan syarat ketersambungan sanad (ittiṣāl) dan kebersuaan fisik (liqā’) antar perawi.',
    bab: ['Bad’ul Wahyi (Permulaan Wahyu)', 'Kitāb al-Īmān', 'Kitāb al-‘Ilm', 'Kitāb al-Wuḍū’', 'Kitāb aṣ-Ṣalāh']
  },
  muslim: {
    nama: 'Ṣaḥīḥ Muslim',
    imam: 'al-Imām Muslim ibn al-Ḥajjāj an-Naysābūrī',
    wafat: '261 H / 875 M',
    jumlah: '±3.033 hadis tanpa pengulangan / ±7.500 hadis dengan jalur berulang',
    desc: 'Rujukan sahih kedua setelah Bukhari. Memiliki keunggulan dalam keutuhan susunan matan di satu tempat tanpa pemotongan, ketelitian lafaz tahdits (ḥaddathanā vs akhbaranā), dan penataan jalur sanad yang sangat rapi.',
    bab: ['Muqaddimah Muslim', 'Kitāb al-Īmān', 'Kitāb aṭ-Ṭahārah', 'Kitāb al-Ḥayḍ', 'Kitāb aṣ-Ṣalāh']
  },
  tirmidhi: {
    nama: 'Jāmi‘ at-Tirmidhī',
    imam: 'al-Imām Abū ‘Īsā Muḥammad at-Tirmidhī',
    wafat: '279 H / 892 M',
    jumlah: '±3.956 hadis',
    desc: 'Kitab sunan-jami‘ yang kaya dengan ulasan hukum fikih madzhab dan penilaian derajat hadis (ṣaḥīḥ, ḥasan, gharīb). Menjadi pelopor standarisasi istilah hadis hasan.',
    bab: ['Kitāb aṭ-Ṭahārah', 'Kitāb aṣ-Ṣalāh', 'Kitāb al-Witr', 'Kitāb az-Zakāh', 'Kitāb aṣ-Ṣawm']
  },
  abi_dawud: {
    nama: 'Sunan Abī Dāwud',
    imam: 'al-Imām Abū Dāwud Sulaymān as-Sijistānī',
    wafat: '275 H / 889 M',
    jumlah: '±5.274 hadis',
    desc: 'Rujukan hadis hukum fikih (aḥkām) utama yang dipuji para fuqaha. Memuat hadis-hadis landasan ketetapan syariat dengan penjelasan status riwayat oleh penulisnya.',
    bab: ['Kitāb aṭ-Ṭahārah', 'Kitāb aṣ-Ṣalāh', 'Kitāb az-Zakāh', 'Kitāb al-Luqaṭah', 'Kitāb al-Manāsik']
  },
  an_nasai: {
    nama: 'Sunan an-Nasā’ī (al-Mujtabā)',
    imam: 'al-Imām Aḥmad ibn Shu‘ayb an-Nasā’ī',
    wafat: '303 H / 915 M',
    jumlah: '±5.758 hadis',
    desc: 'Kitab as-Sunan al-Mujtabā dinilai para ulama memiliki kriteria perawi paling ketat setelah Shahihain dan paling sedikit memuat riwayat dha‘if di antara sunan empat.',
    bab: ['Kitāb aṭ-Ṭahārah', 'Kitāb al-Miyāh', 'Kitāb al-Ḥayḍ', 'Kitāb al-Ghusl', 'Kitāb aṣ-Ṣalāh']
  },
  ibn_majah: {
    nama: 'Sunan Ibn Mājah',
    imam: 'al-Imām Muḥammad ibn Yazīd Ibn Mājah',
    wafat: '273 H / 887 M',
    jumlah: '±4.341 hadis',
    desc: 'Kitab pelengkap Kutubus Sittah yang masyhur dengan sistematika bab fikih yang sangat tertata rapi dan memuat hadis-hadis tambahan (zawā’id) yang tidak terdapat pada lima kitab induk lainnya.',
    bab: ['Muqaddimah', 'Kitāb aṭ-Ṭahārah wa Sunanuhā', 'Kitāb aṣ-Ṣalāh', 'Kitāb al-Adhān', 'Kitāb al-Janā’iz']
  },
  darimi: {
    nama: 'Sunan ad-Dārimī',
    imam: 'al-Imām ‘Abd Allāh ibn ‘Abd ar-Raḥmān ad-Dārimī',
    wafat: '255 H / 869 M',
    jumlah: '±3.503 hadis',
    desc: 'Koleksi musnad-sunan yang memuat hadis nabawi serta fatwa para sahabat dan tabi‘in, diawali muqaddimah tentang adab penuntut ilmu dan keutamaan as-Sunnah.',
    bab: ['Muqaddimah', 'Kitāb aṭ-Ṭahārah', 'Kitāb aṣ-Ṣalāh', 'Kitāb az-Zakāh', 'Kitāb aṣ-Ṣawm']
  },
  ahmad: {
    nama: 'Musnad Aḥmad',
    imam: 'al-Imām Aḥmad ibn Ḥanbal',
    wafat: '241 H / 855 M',
    jumlah: '±27.647 hadis',
    desc: 'Ensiklopedia hadis terbesar Ahlus Sunnah yang disusun berdasarkan musnad nama-nama sahabat (musnad Khulafaur Rasyidin, musnad sepuluh sahabat yang dijamin surga, dan musnad para sahabat lainnya).',
    bab: ['Musnad al-‘Asyrah al-Mubasysyarīn', 'Musnad Ahlil Bayt', 'Musnad al-Muktsirīn', 'Musnad al-Kūfiyyīn', 'Musnad asy-Syāmiyyīn']
  },
  malik: {
    nama: 'Muwaṭṭa’ Mālik',
    imam: 'al-Imām Mālik ibn Anas',
    wafat: '179 H / 795 M',
    jumlah: '±1.857 hadis & atsar',
    desc: 'Karya hadis dan fikih Madinah tertua yang dihimpun selama 40 tahun. Imam asy-Syafi‘i memujinya sebagai kitab paling sahih di muka bumi pada zamannya sebelum kemunculan Shahih al-Bukhari.',
    bab: ['Waqūt aṣ-Ṣalāh', 'aṭ-Ṭahārah', 'aṣ-Ṣalāh', 'as-Suhū', 'al-Jumu‘ah']
  }
};

const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

function ldJson(obj) {
  return JSON.stringify(obj).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
}

function loadChunk(idx) {
  const p = path.join(ROOT, 'chunks', `chunk_${idx}.json`);
  if (!fs.existsSync(p)) return null;
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

function stripHtml(s) {
  return String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
}

function extractMatanSummary(terjemah, fallback) {
  if (!terjemah) return stripHtml(fallback || '').slice(0, 150);
  // Ambil kutipan ucapan Rasulullah ﷺ jika tersedia di dalam tanda petik
  const match = terjemah.match(/["“]([^"”]+)["”]/);
  if (match && match[1].length > 15) {
    const text = match[1].trim();
    return text.length > 150 ? text.slice(0, 147) + '...' : text;
  }
  const clean = stripHtml(terjemah);
  return clean.length > 150 ? clean.slice(0, 147) + '...' : clean;
}

function renderHadis(id) {
  const chunk = loadChunk(Math.floor((id - 1) / 500));
  if (!chunk) return null;
  const h = chunk.find(x => String(x.id) === String(id));
  if (!h) return null;

  const mukhrij = (h.mukhrij && h.mukhrij.length > 0)
    ? h.mukhrij.map(m => `<li>${esc(m.n_translit)}${m.b || m.b_translit ? ' — ' + esc(m.b || m.b_translit) : ''}${m.no ? ', No. ' + esc(m.no) : ''}</li>`).join('')
    : '<li>Data perawi kitab induk terpetakan di korpus Saung Hadis.</li>';

  // Perbaikan: Hindari numbering ganda (ol sudah otomatis memberi nomor) dan bersihkan () kosong
  const sanad = (h.sanad || []).map((n) => {
    const meta = [n.role, n.status].filter(Boolean).join(', ');
    const metaText = meta ? ` (${esc(meta)})` : '';
    return `<li>${esc(n.name_translit)} <span lang="ar">${esc(n.name_ar)}</span>${metaText}</li>`;
  }).join('');

  const ulama = (h.ulama && h.ulama.length > 0)
    ? h.ulama.map(u => `<li><strong>${esc(u.n)}:</strong> ${esc(u.v)}</li>`).join('')
    : '';

  const kitabInduk = (h.sources && h.sources[0]) || 'Kutubut Tis‘ah';
  const rawiAwalClean = h.rawi_awal ? h.rawi_awal.replace(/رضي الله عنه|raḍiyallāhu.*$/i, '').trim() : '';
  const title = `Hadis ${esc(rawiAwalClean ? rawiAwalClean + ' · ' : '')}${esc(kitabInduk)} — Matan, Sanad & Takhrij | Saung Hadis`;
  const desc = extractMatanSummary(h.terjemah, h.arabic);

  const konten = `
<section id="seo-content" class="seo-static-container" style="max-width:820px;margin:24px auto;padding:24px 20px;font-family:'Plus Jakarta Sans',Georgia,serif;line-height:1.75;background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
  <p><a href="/" style="color:#b8860b;font-weight:600;text-decoration:none;">← Kembali ke Beranda Saung Hadis</a></p>
  <h1 style="font-size:22px;color:#18181b;margin-bottom:12px;">Hadis dari ${esc(kitabInduk)}</h1>
  <div style="background:#fafafa;border:1px solid #e4e4e7;border-radius:8px;padding:20px;margin:18px 0;">
    <p lang="ar" dir="rtl" style="font-family:'Amiri','Scheherazade New',serif;font-size:24px;line-height:2.1;color:#09090b;margin:0;">${esc(h.arabic)}</p>
  </div>
  <h2 style="font-size:17px;color:#27272a;margin-top:20px;">Terjemahan</h2>
  <p style="color:#3f3f46;font-size:15px;">${esc(h.terjemah)}</p>
  <h2 style="font-size:17px;color:#27272a;margin-top:24px;">Sanad (Rantai Transmisi Perawi)</h2>
  <ol style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${sanad}</ol>
  <h2 style="font-size:17px;color:#27272a;margin-top:24px;">Katalog Mukhrij &amp; Riwayat</h2>
  <ul style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${mukhrij}</ul>
  ${h.hukum_detail ? `<h2 style="font-size:17px;color:#27272a;margin-top:24px;">Status Hukum &amp; Derajat</h2><p style="color:#3f3f46;font-size:14.5px;background:#fefce8;border:1px solid #fef08a;padding:12px 16px;border-radius:6px;">${esc(h.hukum_detail)}</p>` : ''}
  ${ulama ? `<h2 style="font-size:17px;color:#27272a;margin-top:24px;">Penilaian Ulama Hadis</h2><ul style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${ulama}</ul>` : ''}
  <div style="margin-top:30px;padding:16px;background:#f4f4f5;border-radius:8px;font-size:13.5px;color:#71717a;">
    Buka <a href="/?hadis=${id}" style="color:#b8860b;font-weight:600;">versi aplikasi interaktif Saung Hadis</a> untuk melihat pohon silsilah sanad (Tasyjīr al-Ṭuruq), perbandingan matan kata-demi-kata, dan biografi Jarḥ wa Ta‘dīl perawi.
  </div>
</section>`;

  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'Article',
    headline: `Hadis ${rawiAwalClean ? rawiAwalClean + ' dari ' : ''}${kitabInduk}`.trim(),
    inLanguage: 'id',
    isPartOf: { '@type': 'Book', name: kitabInduk },
    publisher: { '@type': 'Organization', name: 'Saung Hadis', url: BASE_URL },
    articleBody: stripHtml(h.terjemah).slice(0, 500),
  };
  return { title, desc, konten, jsonld, boot: `window.__BOOT = { view: 'hadis', id: ${id} };` };
}

function renderKitab(kode) {
  const k = KITAB_DETAIL[kode];
  if (!k) return null;
  const title = `${k.nama} — Naskah & Koleksi Hadis | Saung Hadis`;
  const desc = `${k.nama} disusun oleh ${k.imam} (${k.wafat}). ${k.desc.slice(0, 110)}...`;

  const babList = k.bab.map(b => `<li>${esc(b)}</li>`).join('');

  const konten = `
<section id="seo-content" class="seo-static-container" style="max-width:820px;margin:24px auto;padding:24px 20px;font-family:'Plus Jakarta Sans',Georgia,serif;line-height:1.75;background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
  <p><a href="/" style="color:#b8860b;font-weight:600;text-decoration:none;">← Kembali ke Beranda Saung Hadis</a></p>
  <h1 style="font-size:24px;color:#18181b;margin-bottom:6px;">${esc(k.nama)}</h1>
  <p style="color:#71717a;font-size:14px;margin-top:0;">Disusun oleh <strong>${esc(k.imam)}</strong> (Wafat: ${esc(k.wafat)}) · ${esc(k.jumlah)}</p>
  <div style="background:#fafafa;border:1px solid #e4e4e7;border-radius:8px;padding:16px 20px;margin:18px 0;color:#3f3f46;font-size:15px;">
    ${esc(k.desc)}
  </div>
  <h2 style="font-size:17px;color:#27272a;margin-top:24px;">Sistematika Bab &amp; Kitab Pembuka</h2>
  <ul style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${babList}</ul>
  <div style="margin-top:30px;padding:16px;background:#f4f4f5;border-radius:8px;font-size:13.5px;color:#71717a;">
    Koleksi hadis dari kitab ini dapat dibaca lengkap dengan silsilah sanad dan takhrij di <a href="/?kitab=${kode}" style="color:#b8860b;font-weight:600;">Aplikasi Interaktif Saung Hadis</a>.
  </div>
</section>`;

  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'CollectionPage',
    name: `${k.nama} — Koleksi Hadis`,
    inLanguage: 'id',
    isPartOf: { '@type': 'WebSite', name: 'Saung Hadis', url: BASE_URL },
    about: { '@type': 'Book', name: k.nama, author: k.imam },
  };
  return { title, desc, konten, jsonld, boot: `window.__BOOT = { view: 'kitab', kode: '${kode}' };` };
}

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
    `<li><a href="/hadis/${id}" style="color:#b8860b;">Hadis #${id}</a></li>`).join('');

  const konten = `
<section id="seo-content" class="seo-static-container" style="max-width:820px;margin:24px auto;padding:24px 20px;font-family:'Plus Jakarta Sans',Georgia,serif;line-height:1.75;background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
  <p><a href="/" style="color:#b8860b;font-weight:600;text-decoration:none;">← Kembali ke Beranda Saung Hadis</a></p>
  <h1 style="font-size:22px;color:#18181b;margin-bottom:8px;">Perawi: ${esc(nama)}</h1>
  <p style="color:#52525b;font-size:14.5px;"><strong>Tingkatan / Peran:</strong> ${esc(role)}${cnt ? ` · <strong>Jumlah Riwayat:</strong> ${cnt} hadis` : ''}</p>
  ${books.length ? `<h2 style="font-size:17px;color:#27272a;margin-top:20px;">Kitab Hadis Terkait</h2><ul style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${daftarKitab}</ul>` : ''}
  ${contohIds.length ? `<h2 style="font-size:17px;color:#27272a;margin-top:20px;">Contoh Hadis yang Diriwayatkan</h2><ul style="color:#3f3f46;font-size:14.5px;padding-left:22px;">${daftarHadis}</ul>` : ''}
  <div style="margin-top:30px;padding:16px;background:#f4f4f5;border-radius:8px;font-size:13.5px;color:#71717a;">
    Buka <a href="/?perawi=${encodeURIComponent(kunci)}" style="color:#b8860b;font-weight:600;">Aplikasi Interaktif Saung Hadis</a> untuk melihat silsilah guru-murid dan penilaian Jarḥ wa Ta‘dīl.
  </div>
</section>`;

  const jsonld = {
    '@context': 'https://schema.org',
    '@type': 'Person',
    name: nama,
    description: role,
    inLanguage: 'id',
    isPartOf: { '@type': 'WebSite', name: 'Saung Hadis', url: BASE_URL },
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
    const pathOnly = req.url && req.url.startsWith('/') ? req.url.split('?')[0] : '';
    const canonicalUrl = `${BASE_URL}${pathOnly}`;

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

      // 3) Sisipkan CSS pembersih boilerplate beranda agar bot/crawler hanya membaca konten artikel statis.
      const seoStyles = `
  <style id="seo-mode-style">
    body.seo-rendered .topbar,
    body.seo-rendered .mobile-bottom-nav,
    body.seo-rendered footer,
    body.seo-rendered .page {
      display: none !important;
    }
    #seo-content {
      display: block !important;
    }
  </style>`;

      // 4) Sisipkan canonical + OG + JSON-LD + boot sebelum </head>.
      const headInject = [
        `<link rel="canonical" href="${canonicalUrl}">`,
        `<meta property="og:title" content="${esc(hasil.title)}">`,
        `<meta property="og:description" content="${esc(hasil.desc)}">`,
        `<meta property="og:url" content="${canonicalUrl}">`,
        hasil.jsonld ? `<script type="application/ld+json">${ldJson(hasil.jsonld)}</script>` : '',
        `<script>${hasil.boot}</script>`,
        seoStyles
      ].filter(Boolean).join('\n  ');
      html = html.replace('</head>', () => `  ${headInject}\n</head>`);

      // 5) Sisipkan kelas seo-rendered pada body dan letakkan konten statis di awal.
      html = html.replace(/(<body[^>]*class=")([^"]*)(")/, (m, p1, p2, p3) => `${p1}${p2} seo-rendered${p3}`);
      if (!html.includes('class="seo-rendered"')) {
        html = html.replace(/(<body)/, '$1 class="seo-rendered"');
      }
      html = html.replace(/(<body[^>]*>)/, (m) => m + '\n' + hasil.konten);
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
