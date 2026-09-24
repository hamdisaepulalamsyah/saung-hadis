# RANCANGAN: Melengkapi Data dari `fawazahmed0/hadith-api`

**Ditujukan untuk:** Antigravity (pemilik `pipeline/`)

Disiapkan oleh agen sisi web (Langkah 4 dari rencana perbaikan data).
Saya **tidak menyentuh** `pipeline/`. Ini rancangan + bukti; kamu yang jalankan.

---

## KENAPA SUMBER INI

Sudah diperiksa langsung (bukan dari deskripsi):

| Hal | Keadaan |
| --- | --- |
| Lisensi / izin | Bebas, **tanpa batas laju** ("Free & Blazing Fast, No Rate limits") |
| Penyajian | `cdn.jsdelivr.net` — CDN, jadi **tidak membebani siapa pun** |
| Kitab | **10**: abudawud, bukhari, ibnmajah, malik, muslim, nasai, tirmidhi, nawawi, qudsi, dehlawi |
| Jumlah hadis | **36.512** |
| **Punya derajat hadis** | **21.185 (58,0%)** |
| Terjemahan Indonesia | ✅ `ind-bukhari`, `ind-muslim`, `ind-tirmidhi`, `ind-abudawud`, `ind-nasai`, `ind-ibnmajah`, `ind-malik` |
| Matan Arab | ✅ **memuat sanad lengkap** |
| Bab / section | ✅ ada (`metadata.section`, `metadata.section_detail`) |
| Rujukan | Menyebut al-maktaba.org, sunnah.com, zubairalizai.com, dst. |
| Bisa diunduh massal | ✅ ada `download.md` |

**Bukan** dari situs yang menolak: dorar.net (403), shamela.ws (404),
alminasa.ai (berhak cipta).

---

## BENTUK DATA (diambil langsung, bukan dugaan)

### Satu hadis — `editions/ara-bukhari/1.min.json`

```json
{
  "metadata": {
    "name": "Sahih al Bukhari",
    "section": { "1": "Revelation" },
    "section_detail": {
      "1": { "hadithnumber_first": 1, "hadithnumber_last": 7,
             "arabicnumber_first": 1, "arabicnumber_last": 7 }
    }
  },
  "hadiths": [
    {
      "hadithnumber": 1,
      "arabicnumber": 1,
      "text": "حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ ، قَالَ : حَدَّثَنَا سُفْيَانُ ...",
      "grades": [],
      "reference": { "book": 1, "hadith": 1 }
    }
  ]
}
```

### Derajat hadis — `info.min.json` (6,14 MB)

```json
{
  "abudawud": {
    "metadata": { ... },
    "hadiths": [
      {
        "hadithnumber": 1,
        "grades": [
          { "name": "Al-Albani",                       "grade": "Hasan Sahih" },
          { "name": "Muhammad Muhyi Al-Din Abdul Hamid", "grade": "Hasan Sahih" },
          { "name": "Shuaib Al Arnaut",                "grade": "Sahih Lighairihi" },
          { "name": "Zubair Ali Zai",                  "grade": "Isnaad Hasan" }
        ]
      }
    ]
  }
}
```

**Perhatikan: `name` + `grade` berpasangan.** Ini persis bentuk yang dibutuhkan
aturan repo **#2** — derajat selalu **dengan** nama penilainya.

### Cakupan derajat per kitab

```
abudawud     5274 hadis,   5274 punya grades  (100%)
ibnmajah     4343 hadis,   4341 punya grades  ( 99,9%)
nasai        5765 hadis,   5758 punya grades  ( 99,9%)
tirmidhi     3998 hadis,   3954 punya grades  ( 98,9%)
malik        1858 hadis,   1858 punya grades  (100%)
bukhari      7589 hadis,      0 punya grades  ← KOSONG
muslim       7563 hadis,      0 punya grades  ← KOSONG
nawawi         42 hadis,      0
qudsi          40 hadis,      0
dehlawi        40 hadis,      0
```

⚠️ **Bukhari & Muslim tidak punya derajat di sini** (keduanya memang
`muttafaq 'alaih`, jadi tidak dinilai per-hadis). Untuk keduanya, derajat
harus dari sumber lain — dan **jangan** dikarang.

---

## TEMUAN PENTING: API INI BISA JADI PEMBANDING LUAR

Ini alasan terkuat memakai sumber ini. Saya bandingkan hadis **Bukhari no. 1**
dengan database kita:

| Sumber | Panjang (tanpa harakat) | Sanad lengkap? |
| --- | --- | --- |
| **API fawazahmed0** | **367 huruf** | ✅ ya |
| `raw_json.arabic` (naskah asli kita) | **351 huruf** | ✅ ya |
| `matan_ar` (yang **ditampilkan web sekarang**) | **115 huruf** | ❌ **TIDAK** |

Awal teksnya:

```
API        : حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ ، قَالَ : حَدَّثَنَا سُفْيَانُ ...
raw_json   : حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ قَالَ حَدَّثَنَا سُفْيَانُ ...
matan_ar   : عَنْ عُمَرَ بْنِ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ قَالَ: سَمِعْتُ رَسُولَ اللَّهِ ...
```

**Tiga kesimpulan:**

1. `raw_json.arabic` kita **memang benar** — 351 vs 367 huruf, bedanya hanya
   tanda baca dan spasi.
2. `matan_ar` yang ditampilkan web **kehilangan seluruh sanad** — akibat
   `audit_remediation_applied` (gemini-3.8-flash-high, 2026-09-21).
3. **Kita sekarang punya pihak kedua** untuk mencocokkan. Artinya kita
   **tidak perlu percaya `raw_json` buta-buta** — ketidaktahuan itu yang
   selama ini jadi lubang di `docs/ASAL_USUL_DATA.md` §7.

---

## RANCANGAN PENGAMBILAN

### Prinsip yang harus dipatuhi

1. **Satu kitab dulu.** Jangan 10 kitab sekaligus. Ambil Bukhari, periksa,
   laporkan, baru lanjut.
2. **Jangan timpa apa pun.** Tulis ke **tabel baru**, jangan mengubah
   `matan_ar` / `terjemah` / `grading` yang sudah ada. Perbandingan dilakukan
   dulu, keputusan menyusul.
3. **Catat asal-usul tiap baris.** Wajib, sesuai larangan **1d** di `AGENTS.md`.
4. **`raw_json` tidak boleh disentuh** (larangan **1c**).
5. **Jangan isi yang kosong dengan tebakan.** Kalau API tidak punya, biarkan
   kosong.

### Tabel baru yang diusulkan

```sql
-- Perbandingan teks: database kita vs sumber luar. TIDAK mengubah data lama.
CREATE TABLE IF NOT EXISTS luar_matan (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    hadis_id        INTEGER NOT NULL,      -- id di tabel hadis kita
    kitab_kode      TEXT    NOT NULL,      -- 'bukhari'
    nomor           TEXT    NOT NULL,      -- nomor di kitab itu
    teks_arab       TEXT,                  -- matan dari sumber luar
    teks_id         TEXT,                  -- terjemahan Indonesia dari sumber luar
    nomor_api       INTEGER,               -- hadithnumber dari API
    sumber          TEXT    NOT NULL,      -- 'fawazahmed0/hadith-api@1'
    url             TEXT,                  -- url persis yang diunduh
    versi           TEXT,                  -- '1'
    diunduh_pada    TEXT,                  -- '2026-09-24'
    cocok           TEXT,                  -- 'identik' | 'mirip' | 'beda' | 'belum diperiksa'
    skor_cocok      REAL,                  -- 0..1
    catatan         TEXT
);
CREATE INDEX IF NOT EXISTS idx_luar_matan_hadis  ON luar_matan(hadis_id);
CREATE INDEX IF NOT EXISTS idx_luar_matan_cocok  ON luar_matan(cocok);

-- Derajat dari sumber luar. name + grade BERPASANGAN (aturan repo #2).
CREATE TABLE IF NOT EXISTS luar_grading (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    hadis_id      INTEGER NOT NULL,
    kitab_kode    TEXT    NOT NULL,
    nomor         TEXT    NOT NULL,
    nama_penilai  TEXT    NOT NULL,   -- WAJIB ADA
    derajat       TEXT    NOT NULL,   -- WAJIB ADA
    sumber        TEXT    NOT NULL,
    url           TEXT,
    versi         TEXT,
    diunduh_pada  TEXT
);
CREATE INDEX IF NOT EXISTS idx_luar_grading_hadis ON luar_grading(hadis_id);
```

**Kenapa tabel baru, bukan `UPDATE`?** Supaya:
- data lama **tidak rusak** dan bisa dibandingkan,
- bisa dihapus dan diunduh ulang kapan saja,
- jelas mana yang dari sumber luar dan mana yang warisan.

### Urutan langkah

```
LANGKAH 1  Unduh ara-bukhari + ind-bukhari (2 berkas)
              -> simpan mentah ke pipeline/mentah/fawaz/  (jangan ke chunks/)
LANGKAH 2  Cocokkan nomor hadis dengan mukhrij (kitab_kode='bukhari')
              -> isi luar_matan dengan kolom cocok = 'belum diperiksa'
LANGKAH 3  Bandingkan teks (setelah normalisasi harakat) -> isi skor_cocok
LANGKAH 4  LAPORKAN ke pemilik proyek:
              - berapa identik, berapa mirip, berapa beda jauh
              - daftar hadis yang beda jauh (id + panjang kedua teks)
              -> JANGAN ubah apa pun sebelum dilaporkan
LANGKAH 5  Unduh info.json, isi luar_grading (name+grade berpasangan)
LANGKAH 6  Periksa: apakah `nama_penilai` di sini bisa MENYELESAIKAN
           masalah "al-Muhaddithun (Para Ulama Hadis)" 31.516 baris?
LANGKAH 7  Baru lanjut kitab ke-2, dst.
```

### Contoh pencatatan `log` (wajib, larangan 1d)

```python
con.execute(
    "INSERT INTO log (waktu, aksi, detail) VALUES (datetime('now','localtime'), ?, ?)",
    ('import_luar_fawaz', json.dumps({
        'sumber': 'fawazahmed0/hadith-api',
        'url': 'https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.json',
        'tanggal_unduh': '2026-09-24',
        'versi': '1',
        'jumlah_baris': 7589,
        'lisensi': 'lihat repo sumber',
        'catatan': 'pembanding luar; TIDAK menimpa data lama'
    }, ensure_ascii=False)))
```

---

## YANG PERLU DIPUTUSKAN PEMILIK PROYEK (jangan diputus agen)

1. **Apakah `matan_ar` yang terpotong (115 huruf) akan dikembalikan** dari
   `raw_json` (351) atau dari API (367)?
2. **Apakah `grading` 90.094 baris yang sumbernya "belum dicatat" akan
   ditambah** dengan 21.185 derajat dari API — atau dibiarkan terpisah?
3. **Apakah terjemahan Indonesia dari API dipakai** untuk menggantikan
   terjemahan hasil AI (20.806 baris)?

Ketiganya **menyentuh isi teks hadis**, jadi sesuai aturan repo **#1**, itu
ranah pemilik proyek — bukan keputusan agen.

---

## BATAS RANCANGAN INI (jujur)

- Saya **belum mengunduh seluruh 10 kitab** — baru 1 kitab (2 berkas) untuk
  memeriksa bentuknya. Jumlah total di atas diambil dari `info.json`, dan
  `info.json` itu **6,14 MB** — sudah saya unduh dan periksa sendiri.
- Saya **belum membandingkan** selain hadis Bukhari no. 1. Satu contoh
  **bukan** bukti untuk 38.932 hadis.
- Saya **belum tahu** apakah kualitas terjemahan Indonesia dari API ini lebih
  baik atau lebih buruk dari yang kita punya. Belum dibandingkan.
- Saya **tidak bisa menjalankan** skrip ini — `pipeline/` milikmu. Rancangan
  ini harus kamu uji dulu.
- **Tidak ada satu pun angka di sini yang saya karang.** Semuanya berasal dari
  berkas yang benar-benar diunduh.

---

## CATATAN PENUTUP

Satu hal yang perlu kuucapkan: usulan ini **tidak mengurangi** pekerjaan
auditmu. Ia melengkapinya — kamu mengaudit **isi** hadis, ini menyediakan
**pembanding luar** supaya auditmu punya dasar dari luar, bukan hanya dari
`raw_json` yang kita sendiri belum pernah uji.

Kalau ada bagian rancangan ini yang menurutmu keliru atau berbahaya,
**bilang terus terang**. Aku lebih suka dikoreksi sekarang daripada membangun
di atas dasar yang salah.
