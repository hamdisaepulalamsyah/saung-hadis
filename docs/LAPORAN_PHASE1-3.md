# LAPORAN AKHIR — PHASE 1-3 (Provenance, Source Mapping, Takhrij UI)

Dijalankan atas instruksi **MASTER EXECUTION PROMPT V2** dari pemilik proyek.
Format laporan mengikuti bagian 58 dokumen tersebut.

**Versi:** v170 → **v171**
**Lingkup yang dikerjakan:** PHASE 1, 2, 3 (+ audit PHASE 0)
**Lingkup yang TIDAK dikerjakan:** PHASE 4, 5, 6, 8, 9 — alasannya di bagian 11

---

## 1. AUDIT (PHASE 0)

### Baseline prompt — 9/9 COCOK

Semua angka di V2 diperiksa ulang ke `data/saung_master.db`:

| Tabel | Prompt | Nyata | |
| --- | --- | --- | --- |
| hadis | 38.932 | 38.932 | ✅ |
| sanad | 253.673 | 253.673 | ✅ |
| rawi | 26.002 | 26.002 | ✅ |
| grading | 153.473 | 153.473 | ✅ |
| mukhrij | 41.878 | 41.878 | ✅ |
| bab | 19.821 | 19.821 | ✅ |
| takhrij | 23.570 | 23.570 | ✅ |
| kitab | 9 | 9 | ✅ |
| syarah | 3 | 3 | ✅ |

7 dokumen dasar yang diminta semuanya ada.

### Satu instruksi yang TIDAK BISA dijalankan

**Bagian 25 & PHASE 4 minta sanad per sumber** (`Sanad Bukhari` vs `Sanad Muslim`).
Diperiksa:

- Tabel `sanad` **tidak punya** kolom `kitab`/`kitab_kode`/`mukhrij_id`
- Setiap hadis punya **SATU** rantai sanad. hadis id=1: urutan 0..7 = satu rantai
- **1.925 hadis** punya ≥2 sumber, tetapi sanadnya tetap satu
- Ujung rantai hadis id=1 = `al-Imām al-Bukhārī` → itu sanad **versi Bukhari**

Kalau dipaksakan: sanad Bukhari akan tampil sebagai "Sanad Muslim" (**menyesatkan**).
Kalau dibuat: **mengarang sanad** (dilarang bagian 40 & Final Command).

**Keputusan:** tidak dikerjakan. Dirancang cara mengumpulkannya di
`docs/RANCANGAN_SANAD_PER_KITAB.md`.

---

## 2. IMPLEMENTED

### PHASE 1 — Provenance

Dipasang di `app.js`, ditampilkan di UI:

- `PROVENANCE_KORPUS` — asal-usul **terukur** untuk 7 bagian data
  (teks Arab, terjemahan, sanad, kitab/bab, nomor, tautan, penilaian).
- `STATUS_KUALITAS` — 7 tingkat: `verified`, `partially_verified`,
  `unverified`, `needs_review`, `damaged`, `unavailable`, `not_recorded`.
- `provenanceBadgeHtml()` + `tampilkanProvenance()` — lencana yang bisa
  ditekan untuk melihat keterangan lengkap (tanpa "confidence score" AI).
- `badgeKualitasHtml()` — tiga lencana per sumber: **Bab**, **Nomor**, **Tautan**.

**Yang TIDAK dilakukan:** teks Arab **tidak** ditandai "verified", karena
provenance asalnya belum diketahui. Ditandai `partially_verified` dengan catatan
jujur: sudah dibandingkan dengan naskah asli tersimpan (38.900 dari 38.901
identik) **tetapi belum pernah dibandingkan dengan naskah cetak**.

### PHASE 2 — Source Mapping

`susunDaftarSumber(h)` — menyusun daftar sumber per hadis, **siap dirender**.

**Aturan yang dipatuhi (bagian 4, 5, 7):**

- `mukhrij.nomor` **tidak** dipakai sebagai pengenal global
- `mukhrij.bab` dipakai **apa adanya** — tidak ada `JOIN bab ON nomor = nomor`
- Satu hadis = banyak sumber, **masing-masing** punya kitab/bab/nomor sendiri
- Tidak ada bab → `"Bab belum tersedia"`, tidak dikira-kira

**Temuan penting saat pengujian:** kolom `bab`/`b_ar` memuat **EMPAT bentuk
berbeda** (diukur ke seluruh 41.878 baris):

| Bentuk | Jumlah | % |
| --- | --- | --- |
| `"كتاب الإيمان - باب: ..."` (kitab + bab) | 19.601 | 46,8% |
| kosong | 19.295 | 46,1% |
| `"كِتَابُ الإِمَارَةِ"` (hanya kitab) | 2.957 | 7,1% |
| `"بَدْءُ الوَحْيِ"` (hanya bab) | 20 | 0,05% |
| `"بَابُ مَا جَاءَ..."` (hanya bab) | 5 | 0,01% |

Karena itu penanganannya **tiga cabang**, bukan dua. Ini ditemukan lewat
pengujian, bukan dari membaca kode.

### PHASE 3 — Takhrij UI

- `buildKartuSumberHtml(h)` — kartu **أصول الحديث / Sumber Asli**, satu kartu
  per kitab, dengan Kitab / Bab / Nomor sebagai **tiga fakta terpisah**.
- `buildRingkasTakhrijHtml(h)` — **التخريج / Ringkasan Takhrij**, hanya kitab
  yang benar-benar ada. Tidak menambah kitab karena "AI tahu".
- `labelNomorSumber(s)` — `No. X (nomor pada sumber Ṣaḥīḥ al-Bukhārī)`.
  **Tidak pernah** menampilkan nomor seolah nomor global (bagian 6 & 14).
- `formatAcademicScholarName()` diperketat: `al-Muḥaddithūn (Para Ulama Hadis)`
  → **"Nama penilai tidak tercatat pada dataset ini"** (bagian 22).
- Penanda sumber lengkap dipindah ke `<details>` (dilipat) supaya tidak
  berdesakan di layar HP.

### CSS

Ditambahkan di `index.css` (~170 baris): kartu sumber, ringkasan takhrij,
lencana provenance, lembar keterangan. **Semua warna dari token tema**
(larangan #4) dan **semua arah memakai properti logis** (larangan #6).

---

## 3. DATABASE

**Tidak ada perubahan schema.** Tidak ada migrasi. Tidak ada tabel baru.

Bagian 35 mengizinkan migrasi kecil (`source`, `provenance`, `quality_flag`),
tetapi itu **ranah `pipeline/`** — bukan berkas yang saya pegang. Rancangannya
ada di `docs/RANCANGAN_SANAD_PER_KITAB.md` untuk dikerjakan Antigravity.

---

## 4. SOURCE / PROVENANCE

| Bagian | Status | Keterangan |
| --- | --- | --- |
| Teks Arab | `partially_verified` | 38.900/38.901 identik dgn naskah asli tersimpan; **belum** dibanding naskah cetak |
| Terjemahan | `needs_review` | sebagian hasil AI (9.725 baris) |
| Sanad | `partially_verified` | urutan benar; hanya 1 rantai per hadis |
| Kitab & bab | `partially_verified` | 4 koleksi punya bab; 5 tidak |
| Nomor | `needs_review` | 1.118 nomor dobel, tidak unik |
| Tautan | `needs_review` | 41.855 dari 41.878 tidak menunjuk hadis |
| Penilaian | `partially_verified` | 31.516 baris memakai label kumpulan |

**Yang masih belum diketahui:** dari mana 38.932 hadis itu asalnya. Kolom
`sumber` hanya berbunyi `"import chunks/ (dataset asli Saung Hadis)"` — menunjuk
ke berkas kita sendiri.

---

## 5. TAKHRIJ — yang sudah berfungsi

| Fitur | Keadaan |
| --- | --- |
| Daftar sumber per hadis | ✅ |
| Nama kitab | ✅ 22.555 dari 41.878 baris (53,9%) |
| Kitab (nama kitab di dalam koleksi) | ✅ dari `mukhrij.b_ar` |
| Bab | ✅ 22.583 baris (53,9%); sisanya "Bab belum tersedia" |
| Nomor per sumber + keterangan | ✅ 100% |
| Tautan | ✅ dimatikan untuk 41.855 baris yang tidak menunjuk hadis |
| Ringkasan takhrij | ✅ |
| Tautan ke hadis lain di web kita | ✅ 23 baris yang sumbernya benar-benar cocok |

---

## 6. SANAD

**Tidak diubah.** Pohon sanad yang sudah ada (v169) tetap berjalan.
Sanad **tidak** dilabeli per kitab, karena datanya tidak mendukung.

---

## 7. GRADING

| Fitur | Keadaan |
| --- | --- |
| Nama penilai per hadis | ✅ |
| Penilai `al-Muḥaddithūn` → "tidak tercatat" | ✅ **DIPERBAIKI** |
| Nama ulama sungguhan tetap tampil | ✅ diuji tidak ikut terlabeli |
| Kutipan penilaian (58,7%) | ⚠️ belum ditampilkan |

---

## 8. VARIANTS

**Tidak dikerjakan.** Belum ada tabel varian matan (bagian 20 melarang mengisi
dengan tebakan). Tabel `takhrij` hanya menyimpan pasangan
`hadis_a`/`hadis_b` + tipe + skor — tidak cukup untuk perbandingan lafaz.

---

## 9. TEST — hasil

### Uji wajib (bagian 49) — 10 dari 10 lulus

```
LULUS  TEST 1   Search exact Arabic — modul pencarian utuh
LULUS  TEST 5   Hadis dengan beberapa sumber — semua ditampilkan
LULUS  TEST 8   Nomor sumber sama, record berbeda -> tidak digabung
LULUS  TEST 9   mukhrij.bab kosong -> "Bab belum tersedia"
LULUS  TEST 10  al-Muhaddithun -> "nama penilai tidak tercatat"
LULUS  TEST 11  URL tidak valid -> tidak ditampilkan
LULUS  TEST 12  Record bermasalah -> tidak ada perubahan otomatis
LULUS  TEST 14  Label nomor menyebutkan kitabnya
LULUS  TEST B1  bab dan kitab tidak pernah tertukar (41.878 baris)
LULUS  TEST B2  Provenance tersedia dan berstatus jujur
```

### Uji korpus penuh — 41.878 baris sumber

| Diperiksa | Hasil |
| --- | --- |
| ada nama kitab | 22.555 (53,9%) |
| ada bab | 22.583 (53,9%) |
| ada nomor | **41.878 (100%)** |
| tautan ditampilkan | 23 |
| **`bab` == `kitab` (bug)** | **0 — BERSIH** |

### Uji lain

| Uji | Hasil |
| --- | --- |
| `check-contract` | ✅ tanpa pelanggaran |
| akurasi pencarian | ✅ 9/9 |
| saran ejaan | ✅ 24/24 |
| worker pencarian (regression) | ✅ aman |
| skor relevansi | ✅ aman |
| brace `index.css` | ✅ 790/790 |

---

## 10. REGRESSION

Fitur lama yang diperiksa masih berjalan:

- ✅ Pencarian (9 kasus uji lulus)
- ✅ Worker pencarian (isi identik)
- ✅ Pohon sanad (tidak disentuh)
- ✅ Saran ejaan (24/24)
- ✅ Kontrak DOM (`check-contract`)

**Integritas data TIDAK berubah:**

```
SEBELUM: 2 berat · 4 sedang · 3 ringan
SESUDAH: 2 berat · 4 sedang · 3 ringan
```

Tidak ada satu baris pun di `data/saung_master.db` yang diubah.

---

## 11. REMAINING ISSUES

### Saya membuat 2 kekeliruan saat mengerjakan ini — keduanya saya catat

**1. Pengaman dua-cabang mengosongkan bab yang BENAR.**
Saya membuat pengaman "kalau tidak ada kata `باب`, berarti itu nama kitab".
Akibatnya `بَدْءُ الوَحْيِ` (bab yang **benar** untuk Bukhari no.1) jadi kosong.
Ketahuan saat menguji dengan data nyata. Diperbaiki jadi tiga cabang.

**2. Regex tidak tahan harakat.**
Pola `^\s*كتاب` (tanpa harakat) **tidak cocok** dengan `كِتَابُ` (berharakat).
Akibatnya nama kitab Muslim ikut diperlakukan sebagai bab — sehingga `kitab`
dan `bab` **isinya sama**. Ketahuan saat membandingkan keluaran. Diperbaiki
dengan membuang harakat sebelum mencocokkan.

**Dan satu kekeliruan pada kode uji saya** (bukan pada aplikasi): saya
mencocokkan nama kitab dengan `String.includes('bukhari')`, padahal
`n_translit` memuat diakritik (`Ṣaḥīḥ al-Bukhārī`). Sempat membuat saya
menduga `chunks` dan database tidak sinkron — **ternyata sinkron**; aplikasinya
sudah benar memakai `classifyMukhrijBook`.

### Masalah data yang tetap ada

| # | Masalah | Jumlah |
| --- | --- | --- |
| 1 | Tautan sumber tidak menunjuk hadis | 41.855 |
| 2 | Penilai `al-Muḥaddithūn` (ditampilkan jujur, tapi datanya tetap kurang) | 31.516 |
| 3 | Nomor dobel di `mukhrij` | 1.118 |
| 4 | `mukhrij.bab` kosong | 46,1% |
| 5 | `matan_ar` berkarakter rusak U+FFFD | 29 |
| 6 | Nama penilai terpecah | 56.790 |
| 7 | `kitab.imam` kosong | 5 dari 9 |
| 8 | `rawi` tanpa biografi | 25.969 dari 26.002 |

### Yang belum diverifikasi

- **Belum diuji di peramban.** Saya tidak punya akses browser. Yang perlu
  diperiksa pemilik proyek: apakah kartu sumber tampil rapi di HP, apakah
  lencana provenance bisa ditekan, apakah teks Arab tetap terbaca.
- **Tema terang belum dilihat.** Kontras dihitung dari token, tetapi gambarnya
  belum diperiksa mata.

---

## 12. NEXT PRIORITY (maksimal 5)

1. **Uji di peramban + HP** (pemilik proyek) — kartu sumber, lencana provenance,
   tab Takhrij. Kalau ada yang janggal, saya perbaiki.
2. **Antigravity:** tambahkan kolom `audit_version` + `audit_timestamp`, lalu
   **turunkan DB VPS → lokal** (menurut jawabannya, ~3-4 jam lagi). Ini akan
   menyelesaikan ketidakselarasan `data_status`.
3. **Antigravity:** perbaiki 14 baris U+FFFD yang **sudah terverifikasi**
   (5 identik + 9 diperiksa manual). 15 sisanya dibiarkan + ditandai.
4. **Antigravity:** bangun pengumpul sanad per-kitab sesuai
   `docs/RANCANGAN_SANAD_PER_KITAB.md` — **berhenti di langkah 4** untuk lapor.
5. **Rekonsiliasi penomoran** (1.118 dobel) — pekerjaan tersendiri. Selama ini
   belum beres, fitur citation nomor **tidak boleh** disebut "nomor standar".

---

## LAMPIRAN — CARA MEMERIKSA ULANG

```bash
node tools/periksa-integritas-hadis.js          # integritas data (hanya baca)
node tools/check-contract.js                    # kontrak DOM
node tools/uji-akurasi-pencarian.js             # 9 kasus pencarian
node C:\Users\Pyxis\saung-tools\uji-12-skenario.js   # 10 skenario V2
```

Dokumen terkait:
- `docs/RANCANGAN_SANAD_PER_KITAB.md` — PHASE 4 (untuk Antigravity)
- `docs/ASAL_USUL_DATA.md` — asal-usul data
- `docs/CONTOH_TAMPILAN_TAKHRIJ.md` — rancangan tampilan
- `docs/LAPORAN_PENYELIDIKAN_PENCOCOKAN_SUMBER.md` — penyelidikan + 4 kekeliruan awal
