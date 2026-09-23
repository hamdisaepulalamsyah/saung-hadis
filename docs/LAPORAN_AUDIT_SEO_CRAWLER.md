# Laporan Audit — SEO, Crawler Accessibility & Keamanan Deploy

Proyek: **Saung Hadis** — https://saunghadis.web.id/
Tanggal: v150. Status: **audit + implementasi selesai (sebagian terverifikasi lokal).**

> **Batas verifikasi:** audit ini dijalankan dari environment **tanpa akses
> network/browser**. Semua pemeriksaan bersifat **statis** (membaca berkas
> konfigurasi, menguji regex di Node, mensimulasikan HTTP secara lokal).
> **Belum** ada verifikasi terhadap server produksi secara langsung.

---

## 1. ROOT CAUSE

### 1a. Deteksi bot rapuh (penyebab utama)
`vercel.json` mengarahkan crawler ke SSR (`/api/seo`) **hanya bila**
`user-agent` cocok regex:
```
.*(bot|crawler|spider|facebookexternalhit|whatsapp|twitterbot|slackbot|telegrambot).*
```
Regex ini **tidak mengenal** crawler AI modern yang namanya tanpa kata
"bot/crawler/spider".

**Bukti uji (sebelum perbaikan):**
| Crawler | Fungsi | Hasil |
|---|---|---|
| `ChatGPT-User` | ChatGPT mengambil halaman saat diminta pengguna | ❌ tanpa SSR |
| `anthropic-ai` / `Claude-Web` | Anthropic / Claude | ❌ |
| `meta-externalagent` | Meta AI | ❌ |
| `cohere-ai` | Cohere | ❌ |
| `Google-Extended` | Google AI | ❌ |

Catatan: `GPTBot` & `OAI-SearchBot` **kebetulan** lolos karena namanya
mengandung `Bot` — bukan karena sengaja didukung.

### 1b. Metadata `index.html` tidak lengkap
`canonical`, `Open Graph`, dan `Twitter Card` **tidak ada**. Ini memengaruhi
semua halaman yang di-serve dari root `index.html`.

### 1c. `<main>` tidak ada
Semantic HTML kurang satu elemen utama (`<header>`, `<nav>`×2, `<footer>` ada).

---

## 2. FILES CHANGED

| File | Perubahan |
|---|---|
| `vercel.json` | Perluas regex deteksi crawler (3 tempat) |
| `index.html` | +canonical, +OG, +Twitter Card, +robots meta |
| `robots.txt` | Ditulis ulang: eksplisit per-crawler + blokir path privat |
| `.vercelignore` | Perkecil permukaan deploy (dev/, tools/, docs/, data/, dll) |
| `app.js` | Naikkan versi worker (`?v=150`) — mengikuti bump rilis |

---

## 3. CHANGES MADE

### 3a. `vercel.json` — regex deteksi crawler diperluas
Ditambahkan: `chatgpt`, `openai`, `oai-`, `anthropic`, `claude`, `perplexity`,
`cohere`, `meta-externalagent`, `bytespider`, `applebot`, `amazonbot`,
`youbot`, `diffbot`, `google-extended`, `commoncrawl`, `linkedinbot`,
`discordbot`, `bingbot`, `googlebot`, `duckduckbot`, `yandex`, `baiduspider`,
`ia_archiver`, `semrush`, `ahrefs`.

**Uji sesudah perbaikan:** semua crawler yang tadinya gagal **kini dapat SSR**;
browser manusia tetap mendapat versi aplikasi (JS).

### 3b. `index.html` — metadata sosial & SEO
Ditambahkan: `rel="canonical"`, `meta robots (index,follow)`,
`og:type/site_name/title/description/url/image/locale`,
`twitter:card/title/description/image`.
`api/seo.js` tetap menimpa canonical/OG per-halaman untuk deep-link.

### 3c. `robots.txt` — kebijakan eksplisit
- `Allow: /` untuk semua.
- **Blokir path privat** untuk semua crawler: `/admin/`, `/api/`, `/data/`,
  `/pipeline/`, `/scratch/`, `/dev/`, `/tools/`, `/docs/`, `/force_reset.html`.
- Blok eksplisit per crawler AI (GPTBot, OAI-SearchBot, ChatGPT-User,
  ClaudeBot, Claude-Web, anthropic-ai, PerplexityBot, meta-externalagent,
  cohere-ai) — **Allow untuk konten publik, Disallow untuk path privat**.
- Mesin pencari (Googlebot, Bingbot, DuckDuckBot, Applebot): `Allow: /`.
- `Sitemap:` dicantumkan.
- **Dipastikan tidak ada `Disallow: /` telanjang.**

### 3d. `.vercelignore` — permukaan deploy diperkecil
Ditambahkan: `dev/`, `tools/`, `docs/`, `scratch/`, `pipeline/`, `data/`,
`.ngodingpakeai/`, `.ngodingpakeai_models.json`, `force_reset.html`, `*.md`.

---

## 4. SECURITY CONSIDERATIONS

Audit keamanan dijalankan **sebelum** mengubah apa pun. Hasil:

| Item | Status |
|---|---|
| `pipeline/ai_config.json` (memuat `api_key`) | ✅ **AMAN** — di-`.gitignore:21`; tidak masuk git; tidak ter-deploy |
| `data/saung_master.db` (452 MB) & backup | ✅ **AMAN** — tidak ter-track git |
| `admin/server.py` | ✅ di-`.vercelignore` |
| `.puter_token`, `.gemini_key`, `.groq_key`, `.env*` | ✅ di-`.gitignore` |
| `scratch/`, `data/` | ✅ tidak ter-track git |

**Perubahan TIDAK:**
- membuka `admin/`, API privat, database, atau env
- menghapus/melunakkan autentikasi
- melemahkan WAF/Cloudflare secara global
- membuat bypass khusus crawler

Perubahan **hanya**: metadata HTML, perluasan pengenalan user-agent, penulisan
robots.txt yang lebih tegas, dan **mempersempit** file yang di-deploy.

---

## 5. CRAWLER ACCESSIBILITY STATUS

| Crawler | Sebelum | Sesudah |
|---|---|---|
| Googlebot / bingbot / DuckDuckBot / Applebot | ✅ | ✅ |
| GPTBot / OAI-SearchBot | ✅ (kebetulan) | ✅ (disengaja) |
| **ChatGPT-User** | ❌ | ✅ |
| **anthropic-ai / Claude-Web / ClaudeBot** | ❌ / ✅ | ✅ |
| **meta-externalagent** | ❌ | ✅ |
| **cohere-ai** | ❌ | ✅ |
| **Google-Extended** | ❌ | ✅ |
| Browser manusia | HTML+JS | HTML+JS (tidak berubah) |

**Status:** crawler kini **diarahkan ke SSR** untuk `/hadis/:id`, `/kitab/:kode`,
`/perawi/:kunci`. Halaman itu di-render `api/seo.js` menjadi HTML berisi
**matan, terjemahan, sanad, mukhrij, dan penilaian ulama**.

---

## 6. SEO / INDEXABILITY STATUS

| Item | Status |
|---|---|
| `robots.txt` valid, tanpa `Disallow: /` | ✅ |
| `sitemap.xml` valid (XML + urlset) | ✅ |
| Jumlah URL sitemap | 38.942 (1 beranda + 9 kitab + 38.932 hadis) |
| Semua URL https & domain benar | ✅ |
| canonical | ✅ ada (per-halaman ditimpa `api/seo.js`) |
| OG & Twitter Card | ✅ |
| `lang="id"` | ✅ |
| viewport | ✅ |
| HTML tanpa JS berisi konten | ✅ **6.374 karakter** (9 kitab, judul, deskripsi) |
| `<main>` | ❌ belum ada (lihat bagian 7) |

---

## 7. REMAINING ISSUES

1. **Belum diverifikasi di server produksi.** Semua uji di sini **lokal**.
   Perlu dicek langsung: `curl -I https://saunghadis.web.id/`,
   `curl https://saunghadis.web.id/robots.txt`, dan uji dengan berbagai
   `User-Agent`.
2. **Cloudflare/WAF belum diaudit.** Konfigurasi Cloudflare **tidak tersedia**
   di repo ini. Bila ada Managed Challenge/Bot Fight Mode, crawler AI bisa
   tetap terblokir meski `vercel.json` & `robots.txt` sudah benar. **Perlu
   dicek di dashboard Cloudflare oleh pemilik.**
3. **`<main>` belum ditambahkan** — perubahan ini menyentuh struktur
   `index.html`; sebaiknya dilakukan hati-hati terpisah agar tidak mengubah
   tampilan.
4. **`/perawi/:kunci`** SSR-nya masih **minim** (hanya nama + tautan, tanpa
   daftar riwayat) — `api/seo.js:67-79`. Bisa diperkaya nanti.
5. **Ikon masih JPEG 669 KB** (dicatat di audit estetika) — memengaruhi
   `og:image` (berat saat pratinjau tautan).
6. **31 matan rusak (U+FFFD)** di `chunk_30/31` — butuh **pipeline**, bukan
   frontend. Bila crawler mengindeks hadis itu, teksnya rusak.

---

## 8. PERINTAH / UJI YANG DIPAKAI

Dijalankan dari environment ini (tanpa network):

```powershell
# Validasi JSON konfigurasi
[System.IO.File]::ReadAllText("vercel.json") | ConvertFrom-Json

# Uji regex deteksi crawler terhadap daftar user-agent nyata
# (lihat bagian 5 — hasil: crawler AI kini cocok, Chrome tidak)

# Uji lokal isi robots.txt & sitemap.xml
# - robots: ada Sitemap, ada Allow: /, TIDAK ada Disallow: / telanjang
# - sitemap: 38.942 <loc>, semua https, domain saunghadis.web.id

# Uji konten HTML tanpa JS
# - 6.374 karakter teks, memuat 'Kutubut', 'Bukhari', 'sanad'

# Suite regresi proyek
node tools/check-contract.js          # 0 pelanggaran
node tools/uji-akurasi-pencarian.js   # 9/9 lulus
node tools/uji-worker-pencarian.js    # isi hasil identik
node tools/uji-saran-ejaan.js         # 24/24 lulus
node --check app.js searchWorker.js saranEjaan.js anim.js sw.js
```

**Uji yang MASIH PERLU dijalankan pemilik (butuh network):**
```bash
curl -I https://saunghadis.web.id/
curl -s https://saunghadis.web.id/robots.txt
curl -s https://saunghadis.web.id/sitemap.xml | head -20

# Uji per user-agent (bandingkan response)
curl -s -A "Googlebot/2.1 (+http://www.google.com/bot.html)" https://saunghadis.web.id/hadis/1 | head -40
curl -s -A "ChatGPT-User/1.0" https://saunghadis.web.id/hadis/1 | head -40
curl -s -A "Mozilla/5.0" https://saunghadis.web.id/hadis/1 | head -40
```

---

## 9. ATURAN YANG TIDAK DILANGGAR

- ✅ UI tidak di-redesign; identitas visual tidak diubah
- ✅ Tidak menambah fitur yang tidak diminta
- ✅ Tidak menyentuh data hadis (aturan #1)
- ✅ Tidak mengekspos apa pun yang semula privat
