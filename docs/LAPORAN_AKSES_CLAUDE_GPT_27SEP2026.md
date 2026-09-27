# Laporan: Membuat Situs Bisa Diakses Claude & GPT

Tanggal: 27 September 2026
Oleh: Agen Antigravity
Commit: `5a35b0d` (feat(seo/ai))

## Kesimpulan singkat
Situs **sudah bisa diakses** Claude & GPT sejak awal (infrastruktur AI-crawler sudah ada
dari kerjaan sebelumnya). Tugas sesi ini: **memverifikasi + menutup 4 celah** yang
membuat crawler AI kurang optimal membaca situs.

## Hasil verifikasi LIVE (dari VPS, User-Agent GPTBot & ClaudeBot)

| Endpoint | Sebelum | Sesudah |
|---|---|---|
| `/robots.txt` | 200 | 200 |
| `/hadis/1` | 200 (tapi tag duplikat) | 200, tag bersih + JSON-LD |
| `/kitab/bukhari` | 200 | 200 |
| `/perawi/abu-hurairah` | 200 | 200 |
| `/cari` | **404** | **200** |
| `/llms.txt` | **404** | **200** |

Pemeriksaan `/hadis/1` (GPTBot): canonical=1, og:title=1, og:url=1, JSON-LD=2 (WebSite + Article), seo-content=1.

## Perubahan yang dibuat

### 1. `api/seo.js` — bugfix duplikasi tag + JSON-LD
- **BUG:** `index.html` sudah punya `canonical`, `og:title`, `og:description`, `og:url`
  bawaan. Renderer sebelumnya hanya *menambah* tag per-halaman tanpa membuang yang bawaan,
  sehingga hasil untuk crawler punya **2 canonical, 2 og:title, 2 og:url** — membingungkan.
  Kini tag bawaan dibuang dulu (`regex replace`) baru tag per-halaman disisipkan.
- **BARU:** structured data JSON-LD per jenis halaman:
  - hadis → `Article`, kitab → `CollectionPage`, perawi → `Person`.
  - Hanya memakai data yang ada; tidak mengarang penulis/tanggal.
- `<base href="/">` ganda dihapus (index.html sudah punya).
- Helper `ldJson()` mengamankan karakter `<`, U+2028/2029 di dalam `<script>`.

### 2. `index.html` — JSON-LD + noscript
- JSON-LD `WebSite` + `Organization` (dengan `SearchAction`) di `<head>`.
- Blok `<noscript>` berisi ringkasan situs + tautan 9 kitab, agar crawler/LLM yang tidak
  menjalankan JavaScript tetap mendapat konten & navigasi.

### 3. `vercel.json` — rewrite SPA yang hilang
- Ditambah rewrite ke `/index.html` untuk: `/cari`, `/jelajah`, `/perawi`, `/favorit`,
  `/tentang`. Sebelumnya `/cari` **404** — padahal ini fitur pencarian & target
  deep-link `?q=` yang dipakai `doSearch()`.

### 4. `llms.txt` — konvensi baru untuk LLM
- Berisi: deskripsi situs, kebijakan akses crawler AI, cara akses terbaik
  (`/hadis/{id}`, `/kitab/{kode}`, `/perawi/{kunci}`, `/cari?q=`), daftar 9 kitab + kode,
  batasan konten, dan tautan sitemap.

## Catatan infrastruktur yang sudah ada (tidak diubah)
- `robots.txt` sudah mengizinkan: GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot,
  Claude-Web, anthropic-ai, PerplexityBot, meta-externalagent, cohere-ai — dengan path
  privat diblokir.
- `vercel.json` sudah punya rewrite berbasis User-Agent bot untuk `/hadis/:id`,
  `/kitab/:kode`, `/perawi/:kunci` → `/api/seo`.

## Rekomendasi lanjutan (opsional, menunggu keputusan Bos)
1. **Submit sitemap** ke Google Search Console & Bing Webmaster agar indeks cepat.
2. **Tambahkan `lastmod`** di `sitemap.xml` (sekarang 38.942 URL tanpa lastmod).
3. **Daftarkan** ke direktori AI: Bing Webmaster (dipakai ChatGPT), dan pastikan
   Cloudflare/Vercel tidak memblokir bot AI.
4. **Uji dengan** validator: Google Rich Results Test (JSON-LD), dan
   `https://saunghadis.web.id/llms.txt`.

## Verifikasi
- `node -c api/seo.js` → OK
- `vercel.json` → JSON valid
- JSON-LD index.html → valid (2 node)
- Simulasi transformasi → 0 duplikasi tag
- Live (GPTBot & ClaudeBot) → semua 200, tag bersih

---

# ADDENDUM (lanjutan, 27 Sep 2026)

## A. Sitemap diperbaiki + generator dibuat
- `sitemap.xml`: **39.958 URL** (naik dari 38.942) — kini mencakup **1.016 hadis baru**
  (id ≥ 38933) yang sebelumnya tidak ada. Setiap URL diberi `lastmod` (dari mtime
  `data/saung_master.db`), `changefreq`, dan `priority`. XML divalidasi.
- `tools/generate_sitemap.js`: generator read-only. Jalankan `node tools/generate_sitemap.js`
  setiap kali data berubah. Hanya memasukkan hadis yang benar-benar ada di `chunks/`.
- Catatan: URL perawi (26.002) TIDAK dimasukkan karena akan melewati batas 50.000 URL/berkas —
  perlu sitemap-index terpisah bila ingin ditambahkan.

## B. Halaman perawi diperkaya (temuan tambahan)
- Sebelumnya `/perawi/<kunci>` untuk crawler hanya 1 paragraf generik.
- Kini `api/seo.js` memuat `rawi_index_compact.json` (cache per-instance) dan menampilkan:
  nama, peran, jumlah riwayat, daftar kitab, dan 30 tautan contoh hadis. JSON-LD `Person`
  ditambah `description`. Fallback aman bila kunci tak ditemukan.

## C. Verifikasi LIVE final (GPTBot)
| Item | Hasil |
|---|---|
| `sitemap.xml` | 200, 39.958 URL, 39.958 `lastmod` |
| `/perawi/al-rasul muhammad (nabi)` | 200, "Jumlah riwayat" ada, 33 tautan hadis, ld+json=2, canonical=1 |
| `/hadis/1`, `/kitab/bukhari` | 200, canonical tunggal, ld+json=2 |

## D. Butuh tindakan pemilik (tidak bisa dikerjakan agen)
- Submit `sitemap.xml` ke **Bing Webmaster Tools** (dipakai ChatGPT) & **Google Search Console**.
- Daftar di direktori/dashboard AI bila ada, dan pastikan tidak ada WAF yang memblokir bot AI.

Commit terkait: `6e987f2` (sitemap), `3647eac` (perawi).

