# Laporan Kerja Antigravity — JALUR 1 (Frontend) & JALUR 2 (Ekstraksi)

Tanggal: 27 September 2026
Oleh: Agen Antigravity (frontend + ekstraksi, **bukan** penulis DB)
Aturan yang dipatuhi: single-writer (hanya DH yang menulis DB), log setiap perubahan (#1d),
tidak mengarang data (#1), tidak menyentuh skema DB / keputusan `urutan_kekuatan`.

---

## CATATAN PENTING SEBELUM MEMBACA

1. **Dokumen rujukan `docs/SPEK_ARSITEKTUR_SAUNG_HADIS.md` (v4) TIDAK DITEMUKAN** di repo.
   Sudah dicek dengan `Test-Path` → `False`. Yang ada hanya dokumen lama
   (`HANDOVER_KE_DEEPSEEK_HARNESS.md`, `LAPORAN_PEMBARUAN_UNTUK_DEEPSEEK_HARNESS.md`, dst).
   Pekerjaan sesi ini mengacu pada brief Bos + audit kode langsung. **Mohon DH mengunggah
   dokumen v4 tersebut** agar rujukan sinkron.

2. **Hash DB berbeda dari yang disebut di brief.** Brief menyebut md5 DB = `021fc17c9a3ece59909d78dc6ff3743f`.
   Hasil pengukuran nyata di `data/saung_master.db`:

   | File | MD5 | Ukuran | Terakhir diubah |
   |---|---|---|---|
   | `saung_master.db` | `f16e3276c62ad102845fdf8327c67b40` | 488.042.496 B | 2026-09-27 12:45 |
   | `saung_master_backup_pre_purge.db` | `1fdff257600c7cc6fde066b6a40ab622` | 488.034.304 B | 2026-09-27 10:25 |
   | `saung_master_backup_pre_patch.db` | `48146231db1fbfc6cfaf13e40b93a538` | 473.997.312 B | 2026-09-21 16:22 |
   | `saung_master_backup.db` | `72aba061a25a284d882c5464c33910b7` | 473.989.120 B | 2026-09-14 15:31 |
   | `harf_export.db` | `8440b9cdada06c0f38a62e4dcec5a999` | 115.916.800 B | 2026-09-27 10:25 |
   | `patch_1016.db` | `525105613c94304ef4b7aeff08d7b26a` | 4.202.496 B | 2026-09-26 16:20 |

   Selama sesi ini **DB hanya dibuka mode read-only** (`file:...?mode=ro`), tidak ada penulisan.
   Kemungkinan besar hash di brief sudah usang (DB pernah diubah DH setelah hash itu dicatat),
   atau hash merujuk snapshot lain. **Mohon DH konfirmasi hash baseline yang benar.**

---

## JALUR 1 — Perbaikan Frontend (SELESAI)

File yang diubah: `app.js`, `index.html`, `index.css`. Semua lolos `node -c app.js`.

### #1 Satukan kotak pencarian ganda (SELESAI)
- `q-home` kini **shortcut**, bukan mesin pencari independen. `doSearch()` (app.js ~2887)
  meneruskan query ke halaman `/cari` via `showPage('cari', true)` + `pushRoute('/cari?q=...')`
  lalu menjalankan `runSearch(q)`.
- Ditambah penanganan deep-link `/cari?q=...` di `openRoute()` (app.js ~8957) memakai
  `URLSearchParams(location.search).get('q')` — sinkronkan `q-search` lalu `runSearch`.
- Placeholder dibedakan jelas:
  - `rawi-search-input` (index.html 497) → **"Saring daftar perawi ini (nama perawi saja)…"**
  - `palette-search-input` (index.html 805) → **"Perintah cepat: buka hadis, kitab, perawi, atau halaman… (Esc batal)"**

### #2 Splash → skeleton non-blocking (SELESAI)
- Beranda (9 kartu kitab) sudah tampil dari HTML statis; indeks 7,1 MB tidak lagi memblokir.
- Pre-warm diubah dari `setTimeout(triggerDbLoad, 15000)` menjadi
  `requestIdleCallback(() => triggerDbLoad(), { timeout: 15000 })` (fallback `setTimeout 8000`)
  di `initializeApp()` (app.js ~8895). Indeks dimuat diam-diam saat browser idle.
- Widget progres (`#db-loading-overlay`) diberi `pointer-events: none` (index.css 3498)
  agar **tidak pernah memblokir klik** ke konten di belakangnya.
- Teks status awal diganti dari "Menghubungkan sanad..." → **"Menyiapkan indeks pencarian…"**
  (index.html 191) supaya tidak terkesan proses berat/gagal.

### #3 State "Sanad belum tersedia" (SELESAI)
- `buildCardDetailContent()` (app.js ~4062) menghitung `hasSanadData`.
- Jika tidak ada sanad → kartu keterangan **"Sanad Belum Tersedia di Korpus"** dengan ikon SVG
  (bukan emoji), menjelaskan bahwa ini bukan error dan bukan berarti sanadnya tidak ada,
  hanya belum terpetakan pada dataset. Berlaku untuk 1.016 hadis baru (id ≥ 38933).

### #4 Tooltip istilah teknis (SELESAI)
- Helper baru `getBadgeWithTooltip(status, withArabic)` (app.js ~2864) membungkus badge derajat
  dengan `title`/`data-tooltip` berisi definisi dari `TRANSLIT_REGISTRY.grades[norm].definition`.
- Istilah teknis **tetap ditampilkan** (mis. "Mawḍū‘"), hanya diberi penjelasan singkat.
- Diterapkan di header kartu hasil pencarian (app.js ~3540).

### #5 Deteksi input Arab → FTS segera (SELESAI)
- Pada listener `input` (app.js ~8831), bila regex `/[\\u0600-\\u06FF]/` cocok,
  `ensureFtsIndexLoaded()` dipanggil **segera** (idempoten, aman berulang), tidak menunggu
  timer 60 detik `scheduleFtsLoad()`. Menghindari hasil meleset karena index ringkas hanya
  menyimpan ±100 karakter pertama.

---

## JALUR 2 — Ekstraksi / Audit Residu Parser (SELESAI — keluaran FILE, bukan tulis DB)

Skrip (read-only, di `scratch/`):
- `audit_schema.py` — dump skema DB (read-only).
- `audit_rawi_peran.py` — distribusi `peran`.
- `audit_residu_parser.py` — deteksi residu kata ganti Arab di `nama_ar`/`nama_translit` + residu peran.
- `ekstrak_kandidat_residu.py` — ekstraksi kandidat.

**Keluaran deliverable untuk DH:** `data/kandidat_residu_parser.json`

### Angka hasil
- Total rawi diperiksa: **26.002**
- Total baris kandidat residu: **272** (semua `status_tinjauan: "perlu_tinjauan"`)
- Rincian statistik:
  - `nama_ar` mengandung kata ganti (Arab): **50**
  - `nama_translit` mengandung kata ganti (ter-garbling ke Indonesia, mis. "Ayahku", "Bapaknya"): **120**
  - residu kolom `peran` (`An`, `Haddatsana`, `Raw`, `Tab'i`, dll.): **36**
  - mengandung `mawla` (perlu cek, **bukan** residu — "mawla" komponen nama sah): **112**
  - nama asli berhasil diselamatkan (mis. setelah pemisah koma): **48**

### Contoh pola garbling
- `اياهكو` → "Ayahku"; `باباكنيا` → "Bapaknya"; `كاككنيا` → "Kakeknya".
- Baris campuran (kata ganti + nama asli), mis. "Ayahnya, Jubair bin Nufair" → nama setelah koma
  diekstrak sebagai **KANDIDAT**, tidak diasumsikan benar.

### Catatan kepatuhan
- **Tidak ada** baris yang dipromosikan/ditulis ke DB. Semua ditandai `perlu_tinjauan`.
- `mawla` dipisahkan dari deteksi kata ganti karena legit (mis. "Nafi' mawla Ibn Umar").

---

## JALUR 2 #3 — Kelayakan Wikidata untuk bio kosong
Belum dijalankan (di luar prioritas). 99,9% dari 26.002 rawi belum punya bio. Rencana: hanya
fakta biografis netral, laporkan sampel dulu, **tanpa integrasi**. Menunggu keputusan Bos/DH.

---

## STATUS DB
- **Tidak ada penulisan** ke `data/*.db` selama sesi ini.
- Skema DB, migrasi, dan keputusan `urutan_kekuatan` **tidak disentuh**.

## PERMINTAAN KE DH
1. Unggah `docs/SPEK_ARSITEKTUR_SAUNG_HADIS.md` (v4) — belum ada di repo.
2. Konfirmasi hash baseline DB yang benar (lihat tabel di atas).
3. Serap `data/kandidat_residu_parser.json` lewat pipeline; verifikasi manual sebelum promosi.
