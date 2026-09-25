# Pemeriksaan Manual: 29 Baris `matan_ar` Berkarakter Rusak

**Status: LAPORAN PEMERIKSAAN — BELUM ADA DATA YANG DIUBAH.**

Diperiksa oleh agen web atas perintah langsung pemilik proyek. Naskah
pemeriksa **hanya membaca**; tidak ada satu byte pun yang ditulis ke database.

---

## TEMUAN AWAL: kerusakan ini BUKAN akibat AI

Yang paling penting lebih dulu. Kerusakan `U+FFFD` (�) **sudah ada di
`raw_json.arabic`** — naskah asli yang tersimpan sejak awal:

```
id=15468   matan_ar rusak: 2   raw_json rusak: 2
id=15536   matan_ar rusak: 2   raw_json rusak: 2
id=15642   matan_ar rusak: 4   raw_json rusak: 4
```

**Dari 29 baris: 0 bisa dipulihkan dari `raw_json`.** Kerusakannya asli sejak
data itu masuk — bukan dibuat pipeline audit. Ini penting karena:

- **Pipeline audit TIDAK bersalah** atas kerusakan ini.
- **Tidak bisa dipulihkan dari dalam database kita sendiri.** Satu-satunya
  harapan adalah sumber luar.

Dan **seluruh 29 baris berasal dari Ṣaḥīḥ Muslim**.

## PENEMUAN YANG MENCEGAH KERUSAKAN LEBIH BESAR

Saat mencocokkan dengan `fawazahmed0/hadith-api`, saya uji **menggunakan
nomor hadis**. Hasilnya:

```
id=15536   nomor kita 104   ->  kemiripan  0.056   ← HADIS BERBEDA
id=15758   nomor kita 336   ->  kemiripan  0.016   ← HADIS BERBEDA
id=15468   nomor kita 25    ->  API tidak punya nomor itu
```

**Penomoran Muslim di korpus kita BERBEDA dari penomoran API.**

Kalau saya menyalin berdasarkan nomor, **24 dari 29 baris akan dipasangi hadis
yang salah** — jauh lebih buruk daripada membiarkan 29 baris rusak. Karena itu
saya melakukan verifikasi ulang sebelum menulis apa pun.

---

## HASIL PEMERIKSAAN SATU PER SATU

Metode: untuk tiap baris, saya ambil **potongan teks yang masih utuh**
(memisahkan pada karakter rusaknya), lalu mencari padanannya di seluruh
**7.563 hadis** Muslim pada API.

### A. TERVERIFIKASI SEMPURNA — kemiripan 1.000 (5 baris)

Ini **identik**, bukan mirip. Aman dipulihkan.

| id kita | nomor kita | nomor API | kemiripan |
| --- | --- | --- | --- |
| 16951 | 1522 | 1522 | **1.000** |
| 17792 | 2363 | 2363 | **1.000** |
| 18055 | 2626 | 2626 | **1.000** |
| 18419 | 2990 | 2990 | **1.000** |
| 19516 | 4087 | 4087 | **1.000** |

**Catatan:** kelimanya **nomornya juga sama** — jadi pada bagian korpus ini,
penomoran kita dan API memang cocok. Yang tidak cocok adalah bagian awal
(no. 25–741).

### B. TERVERIFIKASI — potongan utuh COCOK (9 baris)

Diperiksa **manual** berdampingan (teks kita vs kandidat), bukan cuma skor.
Hasil: **9 dari 9 cocok**, dan **huruf yang hilang bisa ditentukan**.

| id kita | Kandidat API | Yang rusak | Yang hilang (dari pembanding) |
| --- | --- | --- | --- |
| 15468 | 118 | 2 | tanda baca saja |
| 15536 | 231 | 2 | **spasi** — `قَالَصَلَّى` → `قَالَ صَلَّى` |
| 15659 | 403 | 2 | **spasi** — `أَخْبَرَتْهُأَنَّهَا` → `أَخْبَرَتْهُ أَنَّهَا` |
| **15661** | **409** | 2 | **`اللَّه`** — `عَبْدِ 〖?〗〖?〗ِ اللَّهِ` → `عَبْدِ اللَّهِ` |
| 15695 | 454 | 2 | **spasi** — `الْخُدْرِيِّأَنَّ` → `الْخُدْرِيِّ، أَنَّ` |
| 15710 | 480 | 2 | tanda baca saja |
| **15779** | **574** | 2 | bagian `الْمِطْهَرَةِ` — `الْم〖?〗〖?〗طْهَرَةِ` → `الْمِطْهَرَةِ` |
| 15825 | 625 | 2 | (potongan cocok penuh) |
| 15837 | 642 | 2 | (potongan cocok penuh) |

**Temuan penting:** sebagian besar dari 29 baris itu **tidak kehilangan huruf** —
hanya **spasi yang tergabung** (`قَالَصَلَّى`). Hanya 2 baris yang benar-benar
kehilangan huruf (`15661` hilang `اللَّه`, `15779` hilang bagian
`الْمِطْهَرَةِ`), dan **keduanya bisa ditentukan pasti** karena naskah
pembandingnya ada.

### C. TIDAK TERVERIFIKASI — 15 baris, **dibuktikan bukan pasangan yang benar**

**Ini bukan lagi soal skor rendah — ini bukti positif bahwa kandidatnya SALAH.**

Uji yang dipakai: apakah **potongan utuh terpanjang** dari teks kita benar-benar
**ada** (sebagai rangkaian huruf yang sama persis) di dalam teks kandidat?

| id kita | panjang potongan utuh | ada di kandidat? |
| --- | --- | --- |
| 15518 | **1.549 huruf** | ❌ **TIDAK** |
| 15568 | 725 huruf | ❌ TIDAK |
| 15844 | 457 huruf | ❌ TIDAK |
| 15616 | 398 huruf | ❌ TIDAK |
| 15857 | 366 huruf | ❌ TIDAK |
| … 10 lainnya | 108–309 huruf | ❌ TIDAK |
| **15 dari 15** | | **❌ SEMUA TIDAK** |

**Kenapa ini membuktikan kandidatnya salah:** `id=15518` punya potongan utuh
**1.549 huruf** — itu hampir seluruh isi hadis. Kalau kandidat `no. 202` benar,
potongan sepanjang itu **mustahil tidak ketemu**. Karena tidak ketemu, maka
`no. 202` **bukan hadis yang sama**.

Jadi 15 baris ini **bukan** "hadis itu tapi teksnya rusak" — melainkan
**hadis yang berbeda**. Memulihkannya dengan kandidat itu = **memasang hadis
yang salah ke nomor yang salah**.

Daftar lengkap bagian C:

| id kita | nomor kita | kandidat (salah) |
| --- | --- | --- |
| 15518 | 86 | 202 |
| 15545 | 113 | 240 |
| 15563 | 135 | 1769 |
| 15568 | 140 | 277 |
| 15616 | 188 | 340 |
| 15642 | 214 | 378 |
| 15731 | 309 | 2589 |
| 15733 | 311 | 514 |
| 15758 | 336 | 544 |
| 15808 | 386 | 607 |
| 15835 | 413 | 5111 |
| 15844 | 422 | 653 |
| 15857 | 435 | 4678 |
| 15911 | 494 | 741 |
| 15938 | 521 | 4674 |

---

## KESIMPULAN

| Bagian | Jumlah | Keadaan | Boleh dipulihkan? |
| --- | --- | --- | --- |
| A — identik sempurna | **5** | kemiripan 1.000 | ✅ **ya**, sudah pasti |
| B — diperiksa manual | **9** | potongan utuh cocok, huruf hilang bisa ditentukan | ✅ **ya**, huruf hilang diketahui |
| C — dibuktikan berbeda | **15** | potongan utuh **tidak ada** di kandidat | ❌ **tidak** — bukan hadis yang sama |

**14 dari 29 bisa dipulihkan dengan dasar yang bisa dipertanggungjawabkan.**
Sisanya 15 **tidak boleh** disentuh dengan data yang ada sekarang.

**Yang saya rekomendasikan:**

1. **Bagian A + B (14 baris):** pulihkan dari API, **wajib** dicatat di `log`
   dengan sumber + url + versi + tanggal. Untuk B, huruf yang diisi **bukan
   tebakan** — ada naskah pembandingnya, dan penggantinya bisa ditunjukkan
   berdampingan.
2. **Bagian C (15 baris):** **jangan dipulihkan.** Biarkan rusak, dan
   **tampilkan penanda di web** supaya pembaca tahu teksnya tidak lengkap.
   Untuk menemukan pasangan yang benar, perlu sumber lain (bukan penomoran
   API ini) — itu pekerjaan terpisah.
3. **Jangan hapus, jangan timpa `raw_json`** untuk 29 baris ini.

## MASALAH YANG LEBIH BESAR DI BALIK INI

Temuan bagian C **jauh lebih penting** daripada 29 baris itu sendiri:

**Penomoran Muslim di korpus kita BERBEDA dari penomoran API** — dan
perbedaannya **tidak berpola rapi**. Buktinya:

- 5 baris (bagian A) nomornya **sama persis** (1522, 2363, 2626, 2990, 4087).
- 9 baris (bagian B) nomornya beda dengan selisih **tidak tetap**.
- 15 baris (bagian C) hadisnya **tidak ketemu sama sekali** lewat penomoran.

Artinya: **"Muslim no. X" di korpus kita bisa menunjuk hadis yang berbeda**
di edisi lain. Akibat nyata:

- **19.105 tautan sumber palsu** yang ditemukan kemarin **mungkin sebagian
  karena masalah yang sama** — nomor kita tidak sama dengan nomor di situs
  tujuan, jadi skrip lama "mencari" dengan cara lain (dan caranya salah,
  menghasilkan tautan kotak pencarian).
- **Setiap citation "Muslim no. X" berpotensi menyesatkan** sampai penomoran
  ini direkonsiliasi.

Ini menjelaskan **mengapa** Antigravity menulis "rekonsiliasi nomor hadis"
sebagai proyek tersendiri di `DRAFT_RENCANA_EKSPANSI_TURATS.md`. Sekarang
kekhawatiran itu punya **bukti nyata**, bukan dugaan.

## BATAS LAPORAN INI

- Saya **hanya memeriksa Muslim** (`ara-muslim`). Untuk 8 kitab lain, apakah
  penomorannya sama atau beda — **belum diperiksa**.
- Bagian A diverifikasi dengan kemiripan teks **1.000** (identik).
- Bagian B diverifikasi **manual, berdampingan, satu per satu** — saya melihat
  sendiri teksnya, bukan mengandalkan skor.
- Bagian C diverifikasi dengan uji **potongan utuh harus ada di kandidat** —
  dan 15 dari 15 gagal. Itu bukti positif kandidatnya salah.
- Bagian C **tetap punya kemungkinan**: hadisnya mungkin ada di API, tetapi
  dengan nomor lain yang belum ketemu. Saya **tidak** menyimpulkan hadisnya
  tidak ada — hanya menyimpulkan **kandidatnya salah**.
- **Saya belum mengubah apa pun.** Menunggu keputusan pemilik proyek.
