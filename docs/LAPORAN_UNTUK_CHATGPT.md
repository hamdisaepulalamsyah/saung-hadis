# LAPORAN LENGKAP — PROYEK SAUNG HADIS
### Untuk dimintakan pendapat/analisis

**Tanggal:** 24 September 2026
**Dibuat oleh:** agen sisi web (bekerja atas perintah pemilik proyek)
**Tujuan dokumen:** meminta analisis/verifikasi pihak ketiga atas temuan, rencana,
dan **khususnya atas kesalahan yang sudah dibuat** selama pengerjaan.

> **Catatan penting untuk pembaca:** dokumen ini sengaja memuat **kesalahan saya
> sendiri** secara apa adanya. Saya sudah empat kali keliru menyimpulkan hal
> tentang data ini, dan setiap kali harus mengoreksi diri. Karena itu saya ingin
> diperiksa oleh pihak lain sebelum melangkah lebih jauh. Semua angka di bawah
> berasal dari **pembacaan langsung** `data/saung_master.db` dan berkas yang
> benar-benar diunduh — bukan dari ingatan atau dugaan.

---

## BAGIAN 1 — GAMBARAN PROYEK

**Saung Hadis** adalah PWA statis untuk riset hadis:
- **Tanpa framework** — Vanilla JS + CSS murni
- `index.html` + `index.css` + `app.js` (~8.300 baris) + 78 berkas `chunks/*.json`
- Database induk: `data/saung_master.db` (452 MB, SQLite)
- Hosting: Vercel, auto-deploy dari GitHub
- Ada dashboard admin terpisah di VPS (`dashboard.saunghadis.web.id`)

**Dua agen bekerja di repo yang sama**, dengan pembagian berkas:
- **Agen web (saya):** `index.html`, `index.css`, `app.js`, `chunks/`, `sw.js`
- **Agen dashboard ("Antigravity"):** `admin/*`, `pipeline/*`, `data/*`

Aturan repo melarang agen menulis teks hadis secara langsung — data hanya boleh
masuk lewat `pipeline/`.

---

## BAGIAN 2 — KEADAAN DATA (terukur)

### 2.1 Isi database

| Tabel | Baris | Keterangan |
| --- | --- | --- |
| `hadis` | 38.932 | `matan_ar` 99,9% · `terjemah` 100% · `raw_json` **100%** |
| `sanad` | 253.673 | 100% hadis punya sanad |
| `rawi` | 26.002 | hanya **33** yang punya biografi |
| `grading` | 153.473 | `nama_penilai` 100% terisi |
| `mukhrij` | 41.878 | `nomor` 100% · `bab` **53,9%** · `url` 100% |
| `bab` | 19.821 | 4 koleksi saja |
| `takhrij` | 23.570 | |
| `kitab` | 9 | `imam` kosong untuk 5 |
| `syarah` | 3 | praktis kosong |
| `takhrij_eksternal` | **0** | kosong |

### 2.2 Yang terbukti SEHAT

| Yang diperiksa | Hasil |
| --- | --- |
| Teks Arab vs naskah asli (`raw_json`) | **38.900 dari 38.901 identik** |
| Panjang teks | Median **258 huruf** — wajar. Yang <50 huruf hanya **7 dari 38.901** |
| Susunan kitab vs sumber luar | **Cocok.** 20 kitab Bukhari pertama sama satu-satu (kita 97, sumber 98) |
| Tabel `bab` penomoran | **BERSIH** — 19.821 baris, 19.821 nomor unik, nol dobel |
| Isi tabel `bab` | `bukhari no.1` → `1 - بدء الوحي` — **benar** (hadis pertama Bukhari) |
| Sumber tabel `bab` | Tercatat: `shamela_chapters.json (dataset asli)` |

### 2.3 Yang terbukti BERMASALAH

| # | Masalah | Angka | Tingkat |
| --- | --- | --- | --- |
| 1 | Tautan sumber palsu (`shamela.ws/search?q=...` = kotak pencarian, bukan hadis) | **19.105 / 22.755** | ✅ sudah dimatikan di UI |
| 2 | `nama_penilai` = `al-Muḥaddithūn (Para Ulama Hadis)` — bukan nama orang | **31.516 baris / 31.516 hadis** | sedang |
| 3 | Nomor dobel di `mukhrij` | **1.118** (2,7%). Terburuk Muslim 310 (6,3%) | berat |
| 4 | `mukhrij.bab` kosong | 46,1% | sedang |
| 5 | `matan_ar` berkarakter rusak U+FFFD | **29 baris** (0,07%) | kecil |
| 6 | Nama penilai terpecah (`Al-Albani` vs `al-Imām al-Albānī`) | 56.790 baris | kecil |
| 7 | `kitab.imam` & `tahun_wafat` kosong | 5 dari 9 | kecil |

### 2.4 Bagian `bab` per kitab (`mukhrij.bab` terisi)

```
Bukhari     95,7%   ✅
Tirmidhi    94,6%   ✅
an-Nasai    92,2%   ✅
Muslim      87,6%   ✅
Abi Dawud   10,4%   ⚠️
Ibn Majah    5,6%   ⚠️
Malik        0,0%   ❌
Ahmad        0,0%   ❌
Darimi       0,0%   ❌
```

---

## BAGIAN 3 — TEMUAN TEKNIS YANG PALING PENTING

### 3.1 Ada DUA sistem penomoran yang tercampur

Ini akar dari banyak kebingungan:

- **`mukhrij.nomor`** = nomor hadis **di dalam kitab/bab-nya** → **tidak unik
  secara global**. `muslim no.1` dipakai **22 kali**; `bukhari no.1` **11 kali**.
- **`bab.nomor`** = nomor hadis **di seluruh kitab induk** → **unik**.

**Akibatnya: MENYAMBUNG lewat `nomor` adalah SALAH.** Dibuktikan:

```
bukhari no.1 → 11 baris mukhrij, 8 bab berbeda
   hadis_id=1    → mukhrij.bab = "Permulaan Wahyu"   ← benar
   hadis_id=1721 → mukhrij.bab = "Witr Prayer"       ← benar
   hadis_id=2095 → mukhrij.bab = "Fasting"           ← benar

kalau disambung ke tabel bab, KETIGANYA akan diberi label
"1 - بدء الوحي" — padahal hanya hadis_id=1 yang benar.
```

### 3.2 `mukhrij.bab` justru sumber yang BENAR

Setiap **baris** `mukhrij` membawa bab-nya sendiri, dan itu konsisten. Contoh
nyata **hadis_id=1721** (satu hadis, 4 kitab, 4 bab — semuanya masuk akal):

```
Ṣaḥīḥ al-Bukhārī  | Witr Prayer                        | no. 1
Ṣaḥīḥ Muslim      | The Book of Prayer - Travellers    | no. 177
Sunan Abī Dāwūd   | Prayer (Voluntary Prayers)         | no. 77
Sunan an-Nasā'ī   | Qiyamul lail dan shalat sunnah     | no. 1676
```

**Kesimpulan:** jangan pakai tabel `bab` untuk mengisi `bab`; **pakai
`mukhrij.bab` apa adanya**.

### 3.3 Kerusakan 29 baris U+FFFD — bukan akibat AI

Sudah ada di `raw_json.arabic` sejak awal. **0 dari 29** bisa dipulihkan dari
dalam database. Seluruh 29 dari Ṣaḥīḥ Muslim.

Setelah diperiksa manual dengan pembanding luar:

| Bagian | Jumlah | Keadaan |
| --- | --- | --- |
| A — identik sempurna | 5 | aman dipulihkan |
| B — diperiksa manual | 9 | huruf hilang **bisa ditentukan** dari naskah pembanding |
| C — dibuktikan BEDA | 15 | ❌ **bukan hadis yang sama** — jangan disentuh |

Contoh huruf hilang yang bisa ditentukan:
```
id=15661 : عَبْدِ 〖?〗〖?〗ِ اللَّهِ  →  عَبْدِ اللَّهِ        (hilang: اللَّه)
id=15536 : قَالَصَلَّى              →  قَالَ صَلَّى          (cuma spasi)
```

---

## BAGIAN 4 — KESALAHAN SAYA (bagian terpenting untuk diperiksa)

Saya **empat kali** menyimpulkan hal yang salah tentang data ini:

| # | Saya simpulkan | Kenyataan | Penyebab |
| --- | --- | --- | --- |
| 1 | "`mukhrij` rusak parah, database sebaiknya dirombak" | Rata-rata hanya **1,00–1,22** baris per nomor. Aḥmad/Mālik/Dārimī **bersih total** | Menyimpulkan dari **1 contoh ekstrem** tanpa mengukur |
| 2 | "Banyak hadis kita cuma potongan" | Median **258 huruf** — wajar | Menduga tanpa mengukur |
| 3 | "Tabel `bab` tidak bisa dipakai / `mukhrij.bab` kacau" | Terbalik: `mukhrij.bab` **benar**, tabel `bab` yang tidak boleh disambung lewat nomor | **Salah rancang uji** — membandingkan bab Indonesia vs Arab → "0% cocok" itu wajar, bukan bukti kerusakan |
| 4 | "Pencocokan gagal karena datanya salah" | Gagal karena **cara saya menormalkan teks** salah (spasi dipertahankan) | Setelah spasi dibuang: tidak-ketemu **5,3% → 0,0%** |

**Pola kesalahannya sama di 3 dari 4 kasus: mengekstrapolasi dari satu contoh
tanpa mengukur lebih luas.** Ini yang ingin saya diperiksa — apakah ada
kesimpulan lain di dokumen ini yang kena pola yang sama?

---

## BAGIAN 5 — YANG SUDAH DIKERJAKAN

| Perubahan | Berkas | Keadaan |
| --- | --- | --- |
| Tombol sumber menyesatkan dimatikan | `app.js` (v170) | ✅ live. 41.855 dari 41.878 tombol dihapus |
| Pohon sanad diperbaiki menyeluruh | `app.js`, `index.css`, `tokens.css` (v169) | ✅ live |
| Catatan asal-usul data | `docs/ASAL_USUL_DATA.md` | ✅ |
| Alat pemeriksa integritas data | `tools/periksa-integritas-hadis.js` | ✅ |
| 4 larangan baru di aturan repo | `docs/AGENTS.md` | ✅ |

**Pencocokan 5 warna kontras** diuji ke 2 tema: lolos WCAG AA.

---

## BAGIAN 6 — RENCANA YANG DIUSULKAN

### Fase berikutnya (belum dikerjakan)

**Menampilkan Sumber & Takhrij di UI**, dengan aturan:

| Keadaan data | Ditampilkan |
| --- | --- |
| Ada `mukhrij.bab` | Bab itu |
| Tidak ada | **"Bab belum tersedia"** |
| `mukhrij.nomor` | Nomor + keterangan **"nomor pada edisi ini"** |
| Tautan sumber | **Tidak ditampilkan** |
| Penilai = `al-Muḥaddithūn` | **"Penilai tidak tercatat dalam korpus ini"** |

**Prinsip:** tidak menyambung lewat nomor · tidak mengira-ngira bab yang kosong ·
tidak menyebut nomor sebagai "nomor standar" · tidak menampilkan tautan yang
belum dapat dipastikan.

Contoh tampilan lengkap ada di `docs/CONTOH_TAMPILAN_TAKHRIJ.md`.

### Yang ditolak

| Usulan | Alasan penolakan |
| --- | --- |
| Menyalin isi `alminasa.ai` / `shamela.ws` / `dorar.net` | Tidak berizin. `dorar.net` robots 403, `shamela.ws` 404, `alminasa` karya berbayar |
| Merombak database dari awal | Data terbukti **sehat** (median wajar, teks identik dengan naskah asli, susunan kitab cocok). Merombak = membuang yang benar |

### Sumber luar yang BOLEH dipakai

`fawazahmed0/hadith-api` — bebas, tanpa batas laju, 10 kitab, 36.512 hadis,
21.185 punya derajat, **ada terjemahan Indonesia**, disajikan lewat CDN.

⚠️ Tetapi: **Bukhari & Muslim tidak punya derajat** di sana (0 dari 7.589 dan
0 dari 7.563).

---

## BAGIAN 7 — PERTANYAAN YANG INGIN SAYA AJUKAN

1. **Apakah kesimpulan "data ini sehat" sudah cukup berdasar?** Saya sudah
   salah 4 kali, jadi saya ingin diperiksa.

2. **Apakah rencana memakai `mukhrij.bab` apa adanya itu benar?** Atau ada
   risiko yang saya lewatkan?

3. **Apakah ada cara yang lebih baik** untuk menangani dua sistem penomoran
   yang tercampur (Bagian 3.1) — tanpa merombak data?

4. **Untuk 15 baris yang terbukti "hadis berbeda"** (Bagian 3.3): pendekatan
   apa yang tepat? Saya saat ini berencana membiarkannya rusak + menandainya.

5. **Apakah keputusan menolak menyalin dari situs berhak cipta itu tepat**,
   jika tujuannya membangun alat riset yang lengkap?

6. **Apakah label "Penilai tidak tercatat dalam korpus ini"** sudah tepat untuk
   31.516 baris yang memakai `al-Muḥaddithūn`?

---

## BAGIAN 8 — YANG BELUM DIKETAHUI (jangan diisi dengan tebakan)

1. **Dari mana 38.932 hadis itu asalnya?** Kolom `sumber` hanya berbunyi
   `"import chunks/ (dataset asli Saung Hadis)"` — menunjuk ke berkas kita
   sendiri. Sumber nyatanya belum pernah dicatat.
2. Apakah `bab` (Maktabah Syamilah) isinya benar — baru terbukti **konsisten**,
   belum dibandingkan naskah cetak.
3. Kenapa Mālik/Aḥmad/Dārimī tidak punya bab sama sekali.
4. Apakah `imam`/`tahun_wafat` 5 kitab bisa diisi dari sumber sah.
5. Angka jumlah bio perawi: catatan `log` menyebut 19, `enrich` menyebut 25,
   kenyataan **33** — belum bisa dijelaskan.
6. Apakah penomoran `mukhrij` yang dobel menyebabkan `bab` yang salah pada
   baris tertentu — belum diperiksa satu per satu.

---

## LAMPIRAN — CARA MENGULANG PENGUKURAN

Semua angka di dokumen ini bisa diperiksa ulang:

```bash
# Pemeriksa integritas (hanya membaca, 0 dependensi)
node tools/periksa-integritas-hadis.js

# Pohon sanad: render ke PNG untuk diperiksa mata
node C:\Users\Pyxis\saung-tools\render-pohon.js
```

Dokumen pendukung di `docs/`:
- `ASAL_USUL_DATA.md` — dari mana setiap data berasal
- `LAPORAN_PENYELIDIKAN_PENCOCOKAN_SUMBER.md` — penyelidikan pencocokan + 4 kesalahan saya
- `LAPORAN_PERIKSA_29_BARIS_RUSAK.md` — pemeriksaan manual 29 baris
- `PETA_SEDERHANA_STATUS.md` — ringkasan bahasa sederhana
- `CONTOH_TAMPILAN_TAKHRIJ.md` — rancangan tampilan
- `AUDIT_FITUR_TAKHRIJ_FASE1.md` — audit awal
