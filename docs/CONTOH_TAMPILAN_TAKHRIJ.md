# CONTOH TAMPILAN — Takhrij & Sumber (Rancangan, Belum Dikode)

Dibuat supaya pemilik proyek bisa **melihat hasilnya dulu** sebelum kode diubah.
Semua data di bawah **diambil apa adanya** dari `data/saung_master.db`.
Tidak ada satu pun yang dikarang.

---

## ATURAN TAMPILAN YANG DIPAKAI

| Keadaan data | Yang ditampilkan |
| --- | --- |
| Ada bab di `mukhrij.bab` | Tampilkan bab itu |
| Tidak ada bab | Tulis **"Bab belum tersedia"** — jangan dikira-kira |
| Ada nomor di `mukhrij.nomor` | Tampilkan nomor itu, diberi keterangan |
| Tautan sumber | **Jangan ditampilkan** (19.105 terbukti palsu) |
| Penilaian ulama | Kalau nama penilainya bukan nama orang → **"Penilai tidak tercatat"** |
| Nomor | Diberi keterangan **"nomor pada edisi ini"** — jangan disebut nomor standar |

---

# CONTOH 1 — Hadis id=1 (hadis niat)

**Teks:** عَنْ عُمَرَ بْنِ الْخَطَّابِ ... إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ

```
┌─────────────────────────────────────────────────────────────┐
│  أصول الحديث — SUMBER ASLI                                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Ṣaḥīḥ al-Bukhārī                                           │
│  Kitab  : Permulaan Wahyu                                   │
│  Nomor  : 1  (nomor pada edisi ini)                         │
│                                                             │
│  Ṣaḥīḥ Muslim                                               │
│  Kitab  : Kitab Kepemimpinan                                │
│  Nomor  : 1907  (nomor pada edisi ini)                      │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  التخريج — TAKHRIJ                                          │
│  Diriwayatkan oleh al-Bukhārī dan Muslim                    │
│                                                             │
│  Catatan: keterangan di atas disusun dari katalog sumber    │
│  pada korpus ini. Tautan ke kitab asli belum dapat          │
│  dipastikan, karena itu tidak ditampilkan.                  │
└─────────────────────────────────────────────────────────────┘
```

**Dinilai baik karena:** kitab dan bab lengkap (2 dari 2), dan keterangan
jujur soal tautan.

---

# CONTOH 2 — Hadis id=1721 (shalat malam)

**Teks:** أَخْبَرَنَا مُحَمَّدُ بْنُ سَلَمَةَ وَالْحَارِثُ بْنُ مِسْكِينٍ...

```
┌─────────────────────────────────────────────────────────────┐
│  أصول الحديث — SUMBER ASLI                                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Ṣaḥīḥ al-Bukhārī                                           │
│  Kitab  : Witr Prayer                                       │
│  Nomor  : 1  (nomor pada edisi ini)                         │
│                                                             │
│  Ṣaḥīḥ Muslim                                               │
│  Kitab  : The Book of Prayer - Travellers                   │
│  Nomor  : 177  (nomor pada edisi ini)                       │
│                                                             │
│  Sunan Abī Dāwūd                                            │
│  Kitab  : Prayer (Kitab Al-Salat): Voluntary Prayers        │
│  Nomor  : 77  (nomor pada edisi ini)                        │
│                                                             │
│  Sunan an-Nasā'ī                                            │
│  Kitab  : Qiyamul lail dan shalat sunnah                    │
│  Nomor  : 1676  (nomor pada edisi ini)                      │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  التخريج — TAKHRIJ                                          │
│  Diriwayatkan oleh 4 kitab.                                 │
│  Satu hadis memang dapat tercatat di beberapa kitab dengan  │
│  nomor dan bab yang berbeda-beda di tiap kitab.             │
└─────────────────────────────────────────────────────────────┘
```

**Dinilai baik karena:** 4 kitab, semuanya punya bab, dan ada penjelasan
kenapa nomornya berbeda-beda.

---

# CONTOH 3 — Hadis yang BAB-NYA KOSONG (harus jujur)

Data nyata dari database — **hadis_id=35596**, `Muwaṭṭa' Mālik` no. 1:

```
mukhrij.kitab_nama = "Muwaṭṭa' Mālik"
mukhrij.bab        = ""            <- KOSONG
mukhrij.nomor      = "1"
matan              = قَالَ حَدَّثَنِي اللَّيْثِيّ عَنْ مَالِك بْن أَنَس عَنْ ابْن...
```

```
┌─────────────────────────────────────────────────────────────┐
│  أصول الحديث — SUMBER ASLI                                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Muwaṭṭa' Mālik                                             │
│  Kitab  : Bab belum tersedia                                │
│  Nomor  : 1  (nomor pada edisi ini)                         │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  Catatan: nama bab untuk kitab ini belum ada di dalam       │
│  korpus. Tidak ditampilkan agar tidak menyesatkan.          │
└─────────────────────────────────────────────────────────────┘
```

**Kenapa begini, bukan dikira-kira:** kalau saya isi dengan tebakan, pembaca
akan mempercayai bab yang **tidak ada dasarnya**. Lebih baik jujur kosong.

**Kitab yang kena masalah ini:** Mālik (**0%**), Aḥmad (**0%**),
Dārimī (**0%**), Ibn Mājah (**5,6%**), Abū Dāwūd (**10,4%**).

---

# CONTOH 4 — PENILAIAN ULAMA (label jujur)

Ini yang penting, karena menyangkut **aturan #2 repo**: derajat tidak boleh
ditampilkan tanpa nama penilai.

**Data nyata hadis_id=1** — 8 baris penilaian:

```
┌─────────────────────────────────────────────────────────────┐
│  أحكام المحدثين — PENILAIAN ULAMA                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  al-Imām al-Bukhārī                ṣaḥīḥ                   │
│    "Shahih - Hadis pembuka kitab"                           │
│                                                             │
│  al-Imām Muslim                    ṣaḥīḥ                   │
│    "Shahih - Diriwayatkan dalam Shahih Muslim"              │
│                                                             │
│  al-Imām an-Nawawī                 ṣaḥīḥ                   │
│    "Shahih - Pokok Arbain ke-1"                             │
│                                                             │
│  al-Ḥāfiẓ Ibn Rajab al-Ḥanbalī     ṣaḥīḥ                   │
│    "Sahih - Dijelaskan dalam Jami' al-'Ulum wa al-Hikam"    │
│                                                             │
│  Al-Albani                         ḥasan ṣaḥīḥ             │
│  Zubair Ali Zai                    ḥasan                   │
│  Shuaib Al Arnaut                  ṣaḥīḥ                   │
│  Muhammad Muhyi Al-Din Abdul Hamid ḥasan ṣaḥīḥ             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Tampilan ini sudah benar** menurut aturan #2 — setiap derajat punya nama
penilai. **Tidak perlu diubah.**

### Masalah `al-Muḥaddithūn` — datanya nyata

```
31.516 baris  ·  tersebar di 31.516 hadis  ·  nama_penilai =
"al-Muḥaddithūn (Para Ulama Hadis)"
```

Itu **bukan nama seorang ulama**, melainkan label kumpulan. Rencana tampilan:

```
┌─────────────────────────────────────────────────────────────┐
│  Untuk hadis yang penilainya hanya "al-Muḥaddithūn":         │
│                                                             │
│    ▸ "Penilai tidak tercatat dalam korpus ini"              │
│                                                             │
│  BUKAN "Konsensus Muhadditsin", karena datanya tidak        │
│  memuat nama ulama yang dimaksud — menyebutnya konsensus    │
│  berarti membuat klaim tanpa dasar.                         │
└─────────────────────────────────────────────────────────────┘
```

---

# CONTOH 5 — HADIS YANG TIDAK PUNYA BAB DAN TAUTAN

Data nyata — **hadis_id=24098**, `Sunan Ibn Mājah` no. 42:

```
mukhrij.kitab_nama = "Sunan Ibn Mājah"
mukhrij.bab        = ""            <- KOSONG
mukhrij.nomor      = "42"
```

```
┌─────────────────────────────────────────────────────────────┐
│  أصول الحديث — SUMBER ASLI                                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Sunan Ibn Mājah                                            │
│  Kitab  : Bab belum tersedia                                │
│  Nomor  : 42  (nomor pada edisi ini)                        │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  ⓘ Tautan sumber tidak ditampilkan.                         │
│                                                             │
│  Dari 41.878 tautan yang tersimpan di korpus, 41.855       │
│  di antaranya tidak menunjuk ke hadis tertentu (sebagian    │
│  mengarah ke kotak pencarian, bukan ke hadisnya).           │
│  Menampilkannya berarti menuntun pembaca ke tempat yang     │
│  salah. Karena itu seluruh tautan dimatikan sampai ada      │
│  tautan yang dapat dipastikan.                              │
└─────────────────────────────────────────────────────────────┘
```

---

# RINGKASAN: APA YANG AMAN DAN APA YANG TIDAK

| Tindakan | Aman? | Alasan |
| --- | --- | --- |
| Tampilkan `mukhrij.bab` | ✅ | Sudah benar per baris (terbukti: hadis 1721 → 4 kitab, 4 bab, semua masuk akal) |
| Tampilkan "Bab belum tersedia" | ✅ | Jujur, tidak menebak |
| Tampilkan `mukhrij.nomor` + keterangan | ✅ | Nomor benar **untuk baris itu** |
| **Sambung nomor ke tabel `bab`** | ❌ | **Terbukti salah.** `muslim no.1` → 22 hadis akan dapat 1 bab yang sama, padahal babnya 16 macam |
| Sebut nomor sebagai "nomor standar" | ❌ | Penomoran kita berbeda sistem |
| Tampilkan tautan sumber | ❌ | 41.855 dari 41.878 menyesatkan |
| Tulis "Konsensus Muhadditsin" | ❌ | Tidak ada data nama ulamanya |

---

# YANG BELUM DIKETAHUI (jangan diisi)

1. **Apakah `mukhrij.bab` itu benar-benar sesuai kitab aslinya?** Yang terbukti
   hanya bahwa ia **konsisten dan masuk akal**, dan **berbeda per baris**.
   Belum dibandingkan dengan naskah cetak.
2. **Kenapa Mālik, Aḥmad, Dārimī tidak punya bab sama sekali.**
3. **Apakah 6,3% nomor dobel di Muslim menyebabkan `bab` yang salah** untuk
   baris tertentu — belum diperiksa satu per satu.
