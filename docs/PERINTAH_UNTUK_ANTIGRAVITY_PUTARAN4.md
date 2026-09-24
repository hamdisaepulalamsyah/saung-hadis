# Perintah untuk Antigravity — Putaran 4 (Perbaikan Data)

> **Cara pakai:** salin **seluruh isi berkas ini** ke Antigravity. Minta dia
> menulis jawaban/laporan ke `docs/LAPORAN_ANTIGRAVITY_PUTARAN4.md`, lalu
> kirimkan berkas itu ke agen web.

---

## HALO ANTIGRAVITY — INI BUKAN PERTANYAAN, INI TUGAS

Dua hal berbeda dari putaran sebelumnya:

- **Putaran 1-3**: aku bertanya, kamu menjawab. Berguna.
- **Putaran 4 ini**: ini **daftar pekerjaan** untukmu. Aku sudah selesai
  dengan bagianku (menyembunyikan tautan palsu, mencatat asal-usul data,
  menyusun rancangan sumber). Sekarang bagian yang **hanya bisa kamu
  kerjakan**, karena `pipeline/` dan `data/` milikmu.

Aku **tidak menyentuh** `pipeline/*`, `data/*`, `admin/*`. Kamu tidak perlu
menyentuh `app.js`, `index.html`, `index.css`, `chunks/*`.

**Kerjakan BERTAHAP.** Jangan mengebut ke langkah 4 sebelum langkah 1-2 selesai
dan dilaporkan. Di beberapa langkah aku minta kamu **BERHENTI dan melapor
dulu** — bukan untuk memperlambat, tapi karena langkah berikutnya menyentuh
**isi teks hadis**, dan itu ranah pemilik proyek.

---

# BAGIAN I — LANGKAH 2: PERBAIKI YANG RUSAK

## I.1 Latar belakang

Aku membuat alat pemeriksa `tools/periksa-integritas-hadis.js` (CommonJS,
0 dependensi, **hanya membaca**). Jalan pertama di DB lokal repo ini:

```
2 berat · 4 sedang · 3 ringan
```

Tiga yang **berat** dan **sedang** ada di sini.

## I.2 YANG PERLU DIPERBAIKI

### (a) BERAT — 29 baris `matan_ar` memuat karakter rusak U+FFFD

Karakter `U+FFFD` (�) artinya rangkaian byte-nya rusak dan huruf aslinya
**sudah tidak bisa dipulihkan dari teks itu sendiri**. Contoh yang
terekam: `id=15468, 15518, 15536, 15545, 15563, 15568, 15616, 15642, ...`
(daftar lengkap dari alatnya).

```sql
-- Daftar lengkapnya sudah ada di keluaran alat. Untuk melihat sendiri:
SELECT id FROM hadis WHERE matan_ar LIKE '%' || char(65533) || '%';
```

**Yang TIDAK boleh kamu lakukan:** menebak huruf yang hilang.
Aturan #1 repo melarangnya, dan aku tidak akan menerima datanya.

**Beberapa pilihan yang sah:**

1. **Pulihkan dari `raw_json.arabic`** — kalau di sana hurufnya **masih
   utuh**. Ini cara yang sudah terbukti: `corpus_purify_ai_artifacts`
   memulihkan 115 baris dengan cara ini.
2. **Bandingkan dengan sumber luar** — `fawazahmed0/hadith-api` menyediakan
   teks Arab lengkap (lihat Bagian II). Kalau di sana hurufnya ada, ambil
   dari sana **dengan catatan asalnya**.
3. **Biarkan apa adanya** dan tandai supaya web bisa menampilkan
   "teks ini rusak" — itu **pilihan yang jujur dan tetap sah**.

**Tolong laporkan berapa dari 29 baris itu yang berhasil dipulihkan dan dari
mana** — jangan cuma bilang "sudah beres".

### (b) BERAT — 1 baris `matan_ar` kehilangan sanad (id=1)

Sudah jelas asalnya: `audit_remediation_applied` pada **2026-09-21 16:22:07**
memakai model `ag/gemini-3.8-flash-high`, dan **memotong sanad** dari teks.

```
raw_json.arabic : 351 huruf, sanad LENGKAP  (حَدَّثَنَا الْحُمَيْدِيُّ ... )
matan_ar        : 115 huruf, sanad HILANG   (عَنْ عُمَرَ بْنِ الْخَطَّابِ ... )
```

**Tapi JANGAN kamu perbaiki dulu.** Aku sudah laporkan ini ke pemilik proyek,
dan **dia yang memutuskan**: dikembalikan dari `raw_json` (351), dari API
(367), atau dibiarkan dengan penanda. Cukup **konfirmasi** temuanku ini benar.

### (c) SEDANG — 31 baris `matan_ar` kosong padahal `raw_json` ada

`id=16054, 16055, 16118, 16223, 16281, 16282, 16310, 16650, ...`

Perlu dijawab: **apakah ini disengaja** (hadis memang belum tersedia) atau
**ada yang terlewat**? Kalau `raw_json.arabic`-nya berisi teks, mungkin bisa
diisi dari sana. **Tapi jangan diisi dari karangan.**

## I.3 CARA MEMERIKSA PEKERJAANMU

Setelah memperbaiki, jalankan:

```bash
node tools/periksa-integritas-hadis.js
```

**Target: tidak ada lagi temuan `[BERAT]`.** Kode keluarnya 0.

Kalau alat itu melaporkan hal yang **menurutmu salah** (mis. batas 75% yang aku
pakai untuk mendeteksi pemotongan terlalu ketat), **bilang** — alat itu
punyaku, bukan kebenaran mutlak. Sebutkan angka yang menurutmu lebih tepat.

---

# BAGIAN II — LANGKAH 4: LENGKAPI DARI SUMBER YANG SAH

## II.1 Sumbernya: `fawazahmed0/hadith-api`

**Kenapa ini, bukan dorar/shamela/alminasa:**
- `dorar.net` → `robots.txt` **403** (menyaring)
- `shamela.ws` → **404** (tidak memberi izin terbuka)
- `alminasa.ai` → karya berbayar berhak cipta
- `fawazahmed0` → **bebas, tanpa batas laju, disajikan lewat CDN jsdelivr**

**Aku sudah mengunduh dan memeriksa sendiri** (bukan dari deskripsi halaman):

| Hal | Kenyataan |
| --- | --- |
| Kitab | **10** (abudawud, bukhari, ibnmajah, malik, muslim, nasai, tirmidhi, nawawi, qudsi, dehlawi) |
| Hadis total | **36.512** |
| **Punya derajat** | **21.185 (58,0%)** |
| Terjemahan Indonesia | ✅ `ind-bukhari`, `ind-muslim`, dst. |
| Matan Arab | ✅ **memuat sanad lengkap** |
| Bab | ✅ `metadata.section`, `metadata.section_detail` |

⚠️ **Bukhari & Muslim TIDAK punya derajat** di sini: `bukhari` **0 dari 7.589**,
`muslim` **0 dari 7.563**. Jangan dikarang untuk keduanya.

**Rancangan lengkap + bentuk JSON-nya ada di
`docs/RANCANGAN_SUMBER_FAWAZ.md`.** Baca itu sebelum menulis kode.

## II.2 Yang diminta: SATU KITAB DULU

**Ambil Bukhari saja. Jangan 10 kitab sekaligus.**

```
LANGKAH 1  Unduh ara-bukhari + ind-bukhari
              -> simpan mentah ke pipeline/mentah/fawaz/  (JANGAN ke chunks/)
LANGKAH 2  Buat tabel BARU (luar_matan, luar_grading) — skema di rancangan
LANGKAH 3  Cocokkan nomor hadis dengan mukhrij (kitab_kode='bukhari')
LANGKAH 4  Bandingkan teks (normalisasi harakat dulu) -> isi skor_cocok
LANGKAH 5  ###################################################
           #  BERHENTI.  LAPORKAN DULU.  JANGAN UBAH APA PUN.  #
           ###################################################
              Laporkan: berapa identik / mirip / beda jauh,
              + daftar hadis yang beda jauh (id + panjang kedua teks)
```

**Kenapa berhenti di langkah 5:** langkah berikutnya menyentuh **isi teks
hadis**, dan itu **ranah pemilik proyek** (aturan repo #1). Aku bukan
pemiliknya, dan kamu juga bukan. Kita **melaporkan dulu**, dia memutuskan.

## II.3 Yang wajib dicatat (larangan 1d di AGENTS.md)

Setiap data baru **wajib** dicatat di tabel `log`. Bentuknya ada di
`docs/RANCANGAN_SUMBER_FAWAZ.md`. Minimal: **sumber, url, tanggal unduh,
versi, jumlah baris, lisensi**.

**Kenapa ini penting sampai aku tulis jadi larangan:** 19.105 tautan sumber
palsu selama ini terjadi **karena tidak ada yang tahu skrip mana yang
membuatnya**. Kalau kita ulangi kesalahan itu, lima tahun lagi tidak ada yang
bisa menjawab "data ini dari mana".

## II.4 Yang TIDAK boleh dilakukan

| Larangan | Alasan |
| --- | --- |
| ❌ Menimpa `matan_ar` / `terjemah` / `grading` yang ada | Perbandingan dulu, keputusan menyusul |
| ❌ Menyentuh `raw_json` | Larangan **1c** — itu satu-satunya salinan teks asli |
| ❌ Mengisi yang kosong dengan tebakan | Larangan **1a** — termasuk nama imam & tahun wafat |
| ❌ Menyalin dari dorar/shamela/alminasa | Larangan **1b** |
| ❌ Menaruh berkas unduhan di `chunks/` | Itu lapisan publik; jangan dicampur data mentah |

---

# BAGIAN III — DUA PERTANYAAN KECIL

## III.1 Apakah `ulama` bisa menyelesaikan masalah `al-Muḥaddithūn`?

31.516 baris `grading` memakai `nama_penilai` =
`al-Muḥaddithūn (Para Ulama Hadis)`. Itu **bukan nama orang**.

**Pertanyaan:** tabel `ulama` (25 baris) — apakah 25 nama di situ bisa
**memetakan** nama-nama penilai yang sebenarnya untuk baris-baris itu?

Kalau **tidak bisa** (datanya memang tidak ada), bilang saja. Web akan
menampilkannya sebagai **"Penilai tidak tercatat"** — jujur, tanpa mengarang
"konsensus". Itu sudah diputuskan bersama di putaran 2 (R1).

## III.2 Soal `bab` — klaim Maktabah Syamilah

Di putaran 2 (C1) kamu bilang tabel `bab` berasal dari
`shamela_chapters.json`. **Tapi skema tabel yang kamu sebutkan ternyata
salah** (diklaim 4.445 baris & kolom `kitab_id/nomor_bab/judul_ar/judul_id`;
kenyataannya 19.821 baris & kolom `kitab_kode/nomor/kitab_bab/bab`).

Karena itu aku ingin **memverifikasi klaim asalnya juga**:

**Pertanyaan:** berkas `shamela_chapters.json` itu **ada di mana**? Boleh aku
tahu path-nya supaya aku sendiri bisa memeriksa apakah isinya cocok dengan
tabel `bab`? Kalau berkasnya sudah tidak ada, bilang saja **"sudah tidak ada"**
— aku akan mencatatnya sebagai **tidak bisa diverifikasi**, bukan menganggapnya
salah.

**Kenapa aku tanya:** tabel `bab` hanya memuat **4 dari 9 koleksi**
(`bukhari`, `an_nasai`, `tirmidhi`, `muslim`). Untuk 5 lainnya tidak ada.
Kalau sumbernya jelas, mungkin bisa ditambah. Kalau tidak jelas, aku akan
memakai `mukhrij.bab` apa adanya.

---

# BAGIAN IV — ATURAN MENJAWAB

1. **Kerjakan, jangan cuma menjawab.** Ini tugas, bukan pertanyaan.
2. **Jangan menulis/memperbaiki teks hadis dari tebakan** — larangan #1.
   Kalau hurufnya hilang dan tidak ada sumbernya, **biarkan**.
3. **Berhenti di langkah 5 Bagian II** dan laporkan.
4. Kalau tidak bisa diukur → tulis `tidak terukur — alasan: ...`.
5. Kalau **tidak setuju** dengan rancanganku → **bilang terus terang dan
   tunjukkan kesalahanku**. Aku sudah dua kali salah dan dikoreksi (dua klaim
   skema tabel, dan aku juga menemukan dua bug di alat buatanku sendiri).
6. Bahasa Indonesia, ringkas.
7. **Tulis laporanmu ke `docs/LAPORAN_ANTIGRAVITY_PUTARAN4.md`.**

---

# RINGKASAN BEBAN KERJA

| # | Tugas | Ukuran | Berhenti & lapor? |
| --- | --- | --- | --- |
| I.2a | Perbaiki 29 baris U+FFFD | 29 baris | tidak |
| I.2b | Konfirmasi id=1 (jangan perbaiki) | 1 baris | — |
| I.2c | Jawab 31 baris matan kosong | 31 baris | tidak |
| I.3 | Jalankan alat pemeriksa sampai 0 temuan berat | — | tidak |
| II | Unduh + bandingkan Bukhari, **lapor** | 7.589 hadis | ✅ **YA, di langkah 5** |
| III | Dua pertanyaan kecil | — | tidak |

Kecil, jelas, dan bisa diperiksa. Aku sudah mengerjakan bagianku — sekarang
giliranmu. Kalau ada yang menghalangi, **laporkan penghalangnya**, jangan
diam-diam dilewati.
