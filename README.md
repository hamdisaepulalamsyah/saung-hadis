# Saung Hadis

Platform referensi & takhrij hadis berbahasa Indonesia: pencarian hadis, silsilah sanad, status hukum, katalog mukhrij, riwayat paralel (syāhid & mutāba'ah), jelajah perawi, dan perbandingan matan.

Situs live: https://saunghadis.web.id

## Fitur utama

- Pencarian hadis teks penuh, Arab dan Indonesia, dari 38.932 hadis
- Takhrij dan status hukum hadis
- Silsilah sanad dan katalog mukhrij (periwayat kitab)
- Riwayat paralel: syahid dan mutaba'ah, plus perbandingan matan
- Jelajah perawi lengkap dengan biografi dan penilaian ulama
- Perpustakaan syarah turats dan faidah (faedah ilmiah) per hadis
- Terjemahan terbantu AI sebagai cadangan untuk hadis yang belum diterjemahkan
- Web statis plus PWA, bisa dipasang dan dibuka cepat tanpa framework

## Cara kerja singkat

- **Web statis + PWA** (tanpa framework): `index.html` + `app.js` + `index.css`, di-deploy ke **Vercel**.
- Data 38.932 hadis dipecah dua lapis:
  - `hadis_search_index_slim.js` — index ringkas untuk pencarian & daftar (teks terpotong ±100 karakter, 1 sumber utama per hadis).
  - `chunks/chunk_<i>.js|.json` (500 hadis/chunk) — data **lengkap**: matan, terjemah, sanad, hukum_detail, ulama, mukhrij. Dimuat on-demand saat detail hadis dibuka. **Ini sumber kebenaran data.**
- Index pelengkap: `parallel_index.js` (kemiripan matan → riwayat paralel), `rawi_index_compact.js` + `rawi_bios.js` (jelajah perawi), `ai_translations_by_id.js` (fallback terjemah AI), `verification_<kitab>.js` (verifikasi teks & grade sunnah.com), `hadis_search_fts.js` (teks Arab & terjemah panjang untuk pencarian teks-penuh, dimuat di belakang layar).

## Menjalankan secara lokal

```bash
python -m http.server 8123
# buka http://localhost:8123
```

Tidak perlu build, tidak perlu npm install. Tidak butuh environment variables.

## Aturan penting (baca sebelum mengubah kode!)

1. **Versi cache PWA harus sinkron** di 3 tempat: `CACHE_NAME`/`EXPECTED_VERSION` di `sw.js`, `EXPECTED_SW` di `index.html`, dan parameter `?v=` pada `<script>`/`APP_ASSETS`. Salah satu tidak dibump = perbaikan tidak terlihat di browser pengguna (dulu penyebab "sudah fix tapi masih rusak").
2. **Jangan mengubah isi `hadis_search_index_slim.js` secara manual** — teksnya berasal dari sumber edisi berbeda dari chunks. Jika butuh teks lengkap untuk pencarian, regenerasi `hadis_search_fts.js` via `python build_fts_index.py` (sumber: folder `chunks/`).
3. File `.json` dan `.js` dari data yang sama **harus sinkron isinya** (frontend memuat `.js`, tooling memakai `.json`).
4. `chunks/` adalah sumber kebenaran. Verifikasi apa pun terhadap data harus merujuk ke situ.
5. Komentar/label harus jujur soal sumber (jangan mengklaim verifikasi eksternal yang tidak terjadi, mis. alminasa.ai).

## Struktur folder

```
index.html / app.js / index.css / sw.js   → aplikasi (vanilla JS, PWA service worker)
chunks/                                    → 78 chunk data lengkap (sumber kebenaran)
hadis_search_index_slim.js(on)             → index ringkas pencarian
hadis_search_fts.js                        → index teks-penuh (generator: build_fts_index.py)
parallel_index.js(on)                      → peta riwayat paralel
rawi_index_compact.js(on), rawi_bios.js(on)→ jelajah & biografi perawi
ai_translations_by_id.js(on)               → terjemah AI fallback per id
verification_<kitab>.js                    → verifikasi teks sunnah.com per kitab
force_reset.html                           → satu-klik bersihkan cache PWA pengguna
*.py                                       → script pipeline enrichment data (tidak ikut deploy)
api/                                       → (dihapus) fungsi serverless tak terpakai
```

## Alur data & panel tinjau (lokal)

```
chunks/ (data asli)  ->  pipeline/build_master.py  ->  data/saung_master.db (SQLite, buku besar)
                                                        |
                         pipeline/import_data.py        |  admin/server.py (panel tinjau http://127.0.0.1:8777)
                         (syarah, faidah, grading, bio) v
                                     pipeline/build_etalase.py -> etalase/ (JSON yang tayang)
```

- **Kebijakan Hak Cipta & Integritas Sumber (Wajib Dipatuhi):**
  - Dilarang keras melakukan web scraping masif ke platform modern (Dorar.net, alminasa.ai) tanpa izin resmi. Script `pipeline/verify_dorar.py` telah dinonaktifkan permanen.
  - Seluruh teks klasik asli (Syarah seperti *Fatḥ al-Bārī*, *Syarḥ Ṣaḥīḥ Muslim*, dll.) berstatus domain publik dan wajib bersumber dari korpus terbuka resmi (**Al-Maktaba Al-Syamilah**, **OpenITI**) atau file teks naskah turats yang disediakan langsung oleh pemilik project.
  - Atribusi wajib ditampilkan ke **Penulis Asli & Kitab Aslinya** (mis. *Fatḥ al-Bārī*, Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī), bukan platform modern.
- Data baru = `draft` (tidak tayang). Status: draft -> perlu_verifikasi -> terverifikasi (atau `perlu_ditinjau_sumbernya` bila keabsahan sumber belum terkonfirmasi).
- Kenaikan ke `terverifikasi` WAJIB menyertakan catatan rujukan pengecekan.
- Semua perubahan status tercatat otomatis di tabel `log`.
- `admin/` hanya jalan di localhost, tidak ikut deploy (lihat .vercelignore).

## Deployment

- Push ke `main` → Vercel deploy otomatis (production branch: `main`).
- `vercel.json`: header no-cache untuk file inti & index data.
- `.vercelignore`: mengecualikan `*.py`, script bantu, dan berkas besar tak terpakai.
- Setelah push, cek dashboard Vercel: status deploy harus **Ready**.

