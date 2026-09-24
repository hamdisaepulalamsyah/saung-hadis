# ASAL-USUL DATA SAUNG HADIS

**Dokumen ini menjawab satu pertanyaan: setiap data di database ini datang dari
mana, dan sejauh mana ia boleh dipercaya?**

Disusun dari pembacaan langsung tabel `meta`, tabel `log`, dan kolom `sumber`
di `data/saung_master.db`. **Tidak ada satu pun angka di sini yang dikarang** —
setiap baris bisa dicocokkan ke catatan di database.

Dokumen ini dibuat karena satu masalah nyata: **19.105 tautan "Buka Sumber" ke
`shamela.ws` ternyata hanya kotak pencarian berisi potongan sanad, bukan tautan
ke hadisnya.** Ada skrip lama yang mengerjakan sesuatu, dan tidak ada catatan
apa pun tentangnya. Dokumen ini mencegah hal itu terulang.

---

## 1. RINGKASAN: RANTAI ASAL-USUL

```
  DATASET ASLI  (dari mana? — TIDAK DIKETAHUI)
        │
        │  "import chunks/ (dataset asli Saung Hadis)"
        │  78 batch · 2026-09-07 07:54:10
        ▼
  saung_master.db  ── 38.932 hadis · 253.673 sanad · 41.878 mukhrij
        │
        ├── bab      19.821  ← Maktabah Syamilah (klaim Antigravity, belum pasti)
        ├── kitab         9  ← dataset + sebagian dari app.js
        ├── takhrij  23.570  ← 2.830 sesumber + 15.545 mirip_teks
        ├── syarah        3  ← "import_syarah_klasik"
        │
        ├── <diubah AI>  faidah 48.592 · terjemah (sebagian)
        │       ai_faidah_draft          10.081 baris
        │       ai_hadis_terjemah_update  9.725 baris
        │
        └── <dibersihkan> corpus_purify_ai_artifacts
                hadis_updated 6.570 · cleaned 4.096
                restored_from_raw_json 95 · restored_truncated 20
```

**Perhatikan bagian paling atas: `DATASET ASLI (dari mana? — TIDAK DIKETAHUI)`.**

Itulah lubangnya. 38.932 hadis — inti seluruh proyek — **tidak punya catatan
dari mana asalnya**. Bukan karena tidak ada, tapi karena **tidak pernah
dicatat**. Kolom `sumber` untuk seluruh baris itu hanya berbunyi:

> `"import chunks/ (dataset asli Saung Hadis)"`

Itu **menunjuk ke berkas kita sendiri**, bukan ke sumber aslinya. Jadi:
"datang dari dataset Saung Hadis" — tapi dataset Saung Hadis sendiri dari mana,
tidak ada catatannya.

---

## 2. CATATAN PER TABEL

### 2.1 `hadis` — 38.932 baris

| Bagian | Jumlah | Sumber menurut catatan | Boleh dipercaya? |
| --- | --- | --- | --- |
| Teks inti (matan, rawi, fawaid) | **38.923** | `import chunks/ (dataset asli Saung Hadis)` | ⚠️ **ASAL TIDAK DIKETAHUI** |
| Terjemah | sebagian | diubah AI (`ai_hadis_terjemah_update` 9.725) | ⚠️ sudah dibersihkan sebagian |
| Transliterasi | **9** | `9router AI (glm-5.3-free)` | ❌ hasil AI |
| 1 baris terakhir | 1 | `audit_remediation_applied` (gemini-3.8-flash) | ⚠️ lihat §4 |

**Yang terverifikasi tentang teks ini:**

- `matan_ar` **38.900 dari 38.901 identik** dengan `raw_json.arabic`.
  Artinya teks sekarang **sama** dengan teks yang tersimpan sejak awal —
  **tidak dirusak** oleh AI.
- Tetapi "sama dengan raw_json" **bukan** berarti "sesuai naskah cetak".
  Keduanya bisa saja sama-sama salah sejak awal. Perbandingan ke sumber luar
  **belum pernah dilakukan**.

### 2.2 `bab` — 19.821 baris

Sumber tidak tercatat per baris. Dari laporan Antigravity: diimpor dari
`shamela_chapters.json` (Maktabah Syamilah). **Tapi saya belum bisa
memverifikasi klaim itu** — harus dipastikan dengan membaca berkas tersebut.

Yang **bisa** saya pastikan: tabel ini hanya memuat **4 koleksi**
(`bukhari` 7.116 · `an_nasai` 5.757 · `tirmidhi` 3.938 · `muslim` 3.010).
**5 koleksi lain tidak ada**: `abi_dawud`, `ibn_majah`, `darimi`, `ahmad`,
`malik`.

⚠️ **Antigravity memberi skema tabel ini dengan salah** (diklaim 4.445 baris
dan kolom `kitab_id/nomor_bab/judul_ar/judul_id`; kenyataannya 19.821 baris
dan kolom `kitab_kode/nomor/kitab_bab/bab`). Karena itu klaim asalnya pun
**belum boleh dipercaya** sampai diperiksa langsung.

### 2.3 `mukhrij` — 41.878 baris (sumber kitab + nomor hadis)

Seluruh 41.878 baris bersumber sama: `import chunks (dataset asli)`.

| Kolom | Terisi |
| --- | --- |
| `kitab_nama`, `nomor`, `url` | **100%** |
| `bab` | 53,9% |

🚨 **CACAT YANG SUDAH DIKETAHUI:** 19.105 dari 22.755 tautan `url` mengarah ke
`shamela.ws/search?q=...` — **bukan tautan ke hadis**, melainkan **kotak
pencarian** yang isinya potongan sanad permulaan hadis:

```
Hadis 78 → Sunan an-Nasā'ī no. 1
url     : https://shamela.ws/search?q=أخبرنا قتيبة سعيد قال
                                    (= "telah mengabarkan kepada kami
                                       Qutaibah, Sa'īd berkata...")
```

Pengguna yang menekan tombol itu **tidak dibawa ke hadis nomor 1**. Karena itu
**semua tombol sumber disembunyikan** di web sampai ada tautan yang benar.

### 2.4 `grading` — 153.473 baris

| Bagian | Jumlah | Sumber menurut catatan |
| --- | --- | --- |
| Penilaian dasar | **90.094** | `'dataset lama Saung Hadis (sumber kitab belum dicatat)'` |
| Verifikasi sunnah.com | tambahan | `import_verifikasi_sunnah` → `{grading: 63379, terverifikasi: 2026}` |

Catatan: total 90.094 + 63.379 = **153.473**, cocok dengan jumlah baris tabel.
Jadi pembagiannya bersih: 58,7% dari dataset lama, 41,3% dari sunnah.com.

🚨 **CACAT:** 31.516 baris memakai `nama_penilai` =
`al-Muḥaddithūn (Para Ulama Hadis)`. **Itu bukan nama orang.** Itu label
kumpulan — artinya **penilainya tidak diketahui**, bukan "konsensus ulama".

⚠️ Dan kolom `sumber` untuk 90.094 baris itu berbunyi sendiri:
**"sumber kitab belum dicatat"**. Catatan itu jujur, tapi artinya **58,7%
penilaian hadis di proyek ini tidak diketahui asalnya**.

### 2.5 `sanad` — 253.673 baris

100% dari `import chunks (dataset asli)`. Urutannya benar menurut ilmu hadis
(sudah saya periksa hadis id=1: 8 tingkat, Rasulullah → al-Bukhārī).

⚠️ Tetapi: `Mukhrij (Mushannif)` hanya ada di **35** baris. Jadi nama mushannif
**tidak bisa** diambil dari tabel ini — harus dari `mukhrij`.

### 2.6 `takhrij` — 23.570 baris

| Tahap | Tanggal | Jumlah |
| --- | --- | --- |
| `import_takhrij` | 2026-09-07 | `sesumber` 2.830 + `mirip_teks>=0.5` 15.545 |
| `enrich_sanad_takhrij` | 2026-09-12 | +5.195 baru, 3.384 diperbarui, **615 "terverifikasi"** |

🚨 **CACAT:** dari 23.570 baris, **23.142 berstatus `perlu_verifikasi`** dan
hanya 428 `terverifikasi`. Dan **428 itu pun bukan verifikasi manusia** —
sumbernya berbentuk `"katalog mukhrij identik (...) - kesesuaian teks Y%"`,
dengan Y **serendah 50%**. Jadi label itu **tidak bisa dipakai sebagai penanda
kualitas**.

### 2.7 `kitab` — 9 baris

Kolom `sumber`-nya jujur sekali, dan itu contoh yang bagus:

- **4 baris**: `'app.js BOOK_INFO (dataset asli)'` → `imam` dan `tahun_wafat` terisi
- **5 baris**: `'nama dari dataset; profil imam belum tersedia'` → kosong

Catatan `log`: `import_kitab {"jumlah": 9}` (2026-09-07 07:52:37).

### 2.8 `rawi` — 26.002 baris

⚠️ **Tabel ini TIDAK punya kolom `sumber`.** Kolomnya: `id, kunci,
nama_translit, nama_ar, peran, status_mentah, status_kanonik, bio,
bio_sumber, data_status`. Jadi asal-usul per baris **tidak tercatat sama
sekali** — hanya bisa ditebak dari `log`.

Catatan `log`: `import_bio {"terpakai": 19}` (2026-09-07 07:54:16).

Saya periksa langsung berapa perawi yang benar-benar punya isi biografi:
**33 dari 26.002** (0,13%). Angka ini berbeda dari `19` di catatan `log`, dan
`enrich_sanad_takhrij` juga melaporkan `bio_terpetakan: 25` — jadi ada **tiga
angka berbeda** (19 · 25 · 33) yang **belum bisa dijelaskan**. Perlu ditelusuri
lebih lanjut sebelum dipakai.

Sisanya, **25.969 perawi hanya punya nama** — tanpa keterangan siapa mereka.

### 2.9 `syarah` — 3 baris

`import_syarah_klasik {"jumlah": 3}`. Sudah diputuskan **tidak dipakai**
(dihapus dari cakupan).

---

## 3. SEMUA PERUBAHAN OLEH AI — DAFTAR LENGKAP

Ini bagian terpenting, karena inilah yang **tidak boleh diklaim sebagai naskah
asli**:

| Aksi | Tanggal | Jumlah | Model |
| --- | --- | --- | --- |
| `ai_faidah_draft` | 2026-09-12 | **10.081** | Multi-Agent Research Suite |
| `ai_hadis_terjemah_update` | 2026-09-12 | **9.725** | (tidak dicatat) |
| `ai_multi_worker_update` | 2026-09-12 | 4 | (tidak dicatat) |
| `corpus_purify_ai_artifacts` | 2026-09-20 | **6.570 diubah** | (pembersihan) |
| `audit_remediation_applied` | 2026-09-21 | **1** | `ag/gemini-3.8-flash-high` |

Dan **9 baris** `hadis` yang seluruh isinya dari AI (`9router`), dengan
`data_status` `terjemah_ai` / `terverifikasi`.

**Jadi: `terjemah` dan `fawaid` di database ini SEBAGIAN BESAR hasil AI.**
Matan Arab-nya **tidak** (sudah terbukti 38.900/38.901 identik), tetapi
terjemahan dan faedahnya **ya**.

### 3.1 Yang menyelamatkan: `corpus_purify_ai_artifacts`

Aksi ini (**2026-09-20**) adalah contoh kerja yang benar. Laporannya:

```
hadis_updated : 6.570
tr_stats      : { unchanged: 34.721, cleaned: 4.096,
                  restored_from_raw_json: 95,
                  restored_truncated_from_raw_json: 20 }
```

Artinya ada **115 baris yang "dipulihkan dari `raw_json`"** — dikembalikan ke
teks asli setelah ketahuan pernah diubah AI. **Inilah cara yang benar**: bukan
mempercayai AI, tapi **memulihkan dari naskah asli**.

`id=1` yang kita temukan terpotong itu **termasuk** dalam proses ini, dan
sekarang sudah diketahui asalnya: `audit_remediation_applied` pada 2026-09-21
memakai `gemini-3.8-flash-high` dan **memotong sanad** dari teks (351 → 115
huruf).

---

## 4. JARING PENGAMAN TERBESAR PROYEK INI: `raw_json`

Satu hal yang **sangat melegakan** dan perlu dicatat sebagai aset:

```
raw_json terisi: 38.932 dari 38.932  (100%)
```

Setiap baris `hadis` menyimpan **salinan teks aslinya** di `raw_json.arabic`.
Ini artinya:

- **Tidak ada perubahan yang tidak bisa dibatalkan.** Apa pun yang dilakukan
  AI pada `matan_ar`, teks aslinya **masih ada**.
- Skrip `corpus_purify_ai_artifacts` sudah **membuktikan** ini bekerja — ia
  memulihkan **115 baris** dari `raw_json`.
- Yang kita temukan pada `id=1` **bisa dikembalikan** kapan saja dari
  `raw_json.arabic` (351 huruf) menggantikan versi terpotong (115 huruf).

**Karena itu: JANGAN PERNAH menghapus atau menimpa kolom `raw_json`.**
Ia adalah satu-satunya alasan proyek ini masih bisa dipulihkan sepenuhnya.

---

## 5. ARTI "TERVERIFIKASI" DI PROYEK INI

Ini perlu ditegaskan, karena kata "terverifikasi" **berbeda-beda artinya** di
tiap tabel:

| Tabel | Kata | Artinya sebenarnya |
| --- | --- | --- |
| `hadis` | `terverifikasi` (38.924) | **warisan lama**, belum pernah diperiksa ulang |
| `hadis` | `verified_audit` (0 di lokal) | sudah lewat audit 5 pilar — **ada di VPS**, belum turun |
| `hadis` | `terjemah_ai` | terjemah hasil AI |
| `takhrij` | `terverifikasi` (428) | **cocok algoritmik**, kesesuaian serendah 50% |
| `grading` | — | `nama_penilai` 100% terisi, **tetapi sebagian bukan nama orang** |

**Tidak ada satu pun** kategori di atas yang berarti "sudah diperiksa manusia
dan sesuai naskah cetak".

---

## 6. ATURAN TAMPILAN YANG LAHIR DARI DOKUMEN INI

Dari semuanya di atas, ini yang **wajib dipatuhi** di web:

1. **Matan Arab** disebut **"teks korpus"** — bukan "naskah ditashih",
   bukan "sesuai cetakan".
2. **Terjemahan dan fawaid** wajib diberi keterangan **"bantuan AI"**, karena
   memang hasil AI (20.806 baris terjemah/faidah).
3. **Tombol sumber disembunyikan** selama 19.105 tautan itu masih palsu.
4. **Takhrij** disebut **"kecocokan algoritmik"** — **jangan** "terverifikasi".
5. **`al-Muḥaddithūn`** ditampilkan sebagai **"Penilai tidak tercatat"** —
   **jangan** "konsensus ulama".
6. **Rawi tanpa bio** (25.983 dari 26.002) ditampilkan sebagai **"biografi
   belum tersedia"** — jangan diisi karangan.

---

## 7. YANG BELUM DIKETAHUI (dan jangan diisi dengan tebakan)

Ini daftar lubang yang **harus dibiarkan kosong** sampai ada buktinya:

1. **Dari mana 38.932 hadis itu asalnya?** Sumber nyatanya belum pernah
   dicatat. Ini lubang terbesar.
2. **`bab` benar dari Maktabah Syamilah?** Klaim ada, buktinya belum diperiksa.
3. **`imam` dan `tahun_wafat` untuk 5 kitab** — harus dari sumber tercetak,
   **tidak boleh dari ingatan agen** (aturan #1 repo).
4. **Riwayat takhrij** — dari skrip mana, versi berapa.
5. **`terjemah` mana yang AI mana yang bukan** — per baris tidak jelas, hanya
   diketahui dari catatan aksi global.
6. **Angka 19 vs 25 vs 33** untuk bio perawi.

### 7.1 Lubang yang SUDAH ADA JALAN KELUARNYA (2026-09-24)

Sejak `docs/RANCANGAN_SUMBER_FAWAZ.md`, hal berikut sudah punya jalan keluar —
**tetapi belum dikerjakan**, masih sebatas rancangan:

- **Pembanding luar untuk matan** — `fawazahmed0/hadith-api` menyediakan
  naskah Arab dengan **sanad lengkap**. Bukti pada Bukhari no. 1:
  API **367** huruf · `raw_json` kita **351** huruf · `matan_ar` yang
  ditampilkan web **115** huruf.

  Artinya: **`raw_json` kita memang benar**, dan **`matan_ar` kehilangan
  sanad** akibat `audit_remediation_applied`. Kita sekarang punya pihak
  kedua untuk mencocokkan, jadi tidak perlu percaya `raw_json` buta-buta.

- **Derajat hadis dengan nama penilai** — API menyediakan **21.185 derajat**
  berbentuk pasangan `name` + `grade`, cocok untuk melengkapi tabel `grading`.
- **Terjemahan Indonesia** — tersedia (`ind-bukhari`, `ind-muslim`, dst).

**Yang BELUM terjawab walau ada rancangannya:**

- Apakah isi tabel `bab` (klaim dari Maktabah Syamilah) benar?
  **Belum diperiksa.**
- Dari mana asal 38.932 hadis mula-mula? **Masih tidak diketahui.**
- Apakah terjemahan API lebih baik dari yang kita punya? **Belum dibandingkan.**
- Apakah 21.185 derajat itu bisa menyelesaikan masalah
  `al-Muḥaddithūn` (31.516 baris)? **Belum diperiksa.**


---

## 8. CARA MENAMBAH DATA BARU (agar masalah ini tidak terulang)

Setiap kali data baru masuk lewat `pipeline/`, **wajib** dicatat di tabel `log`:

```python
con.execute(
    "INSERT INTO log (waktu, aksi, detail) VALUES (datetime('now','localtime'), ?, ?)",
    ('import_NAMA_SUMBER', json.dumps({
        'sumber': 'contoh: fawazahmed0/hadith-api@1',
        'url': 'https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.json',
        'tanggal_unduh': '2026-09-24',
        'versi': '1',
        'jumlah_baris': 7008,
        'lisensi': 'lihat LICENSE repo sumber',
        'catatan': 'apa pun yang perlu diketahui nanti'
    }, ensure_ascii=False)))
```

**Empat hal yang tidak boleh lupa:**

1. **`sumber`** — nama nyata sumbernya, bukan "dataset asli".
2. **`url`** — agar bisa diunduh ulang dan diperiksa.
3. **`versi`** — agar tahu kapan sumbernya berubah.
4. **`lisensi`** — agar tahu kita **boleh** memakainya.

Dan di kolom `sumber` **per baris**, tulis sumber nyatanya — **bukan**
`import chunks/ (dataset asli Saung Hadis)`, karena itu menunjuk ke diri sendiri.

### Sumber yang boleh dipakai (sudah diperiksa)

| Sumber | Boleh? | Alasan |
| --- | --- | --- |
| `fawazahmed0/hadith-api` | ✅ | Bebas, tanpa batas laju, 9 kitab, ada terjemahan Indonesia |
| `OpenITI` | ✅ | Korpus akademik (Aga Khan, Vienna, Leipzig, Maryland) |
| `api.sunnah.com` | ⚠️ | Ada API resmi, **butuh kunci** — minta izin dulu |
| `dorar.net` | ❌ | `robots.txt` 403 — tidak memberi izin terbuka |
| `shamela.ws` | ❌ | `robots.txt` 404 — tidak memberi izin terbuka |
| `alminasa.ai` | ❌ | Karya berbayar berhak cipta |

---

## 9. CATATAN JUJUR TENTANG DOKUMEN INI

Dokumen ini disusun dari **`meta`, `log`, dan kolom `sumber`** — bukan dari
membaca ulang seluruh 38.932 hadis. Jadi ia mencatat **apa yang pernah
dicatat oleh skrip yang berjalan**, dan itu **hanya sebaik kualitas
pencatatannya**.

Kalau ada skrip yang pernah mengubah data **tanpa menulis ke `log`**, jejaknya
**tidak akan ada di sini** — dan kita **tidak akan pernah tahu**, kecuali
menemukannya dengan pemeriksaan seperti yang menemukan 19.105 tautan palsu itu.

Ini bukan dokumen yang menyelesaikan masalah. Ini dokumen yang membuat masalah
**kelihatan**.
