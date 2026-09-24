# Hasil Penyelidikan: Jarak `matan_ar` (versi AI) dengan Naskah Asli

Dijalankan sebagai jawaban atas pilihan Bos: *"Selidiki dulu: seberapa jauh
perubahannya."*

**Metode:** membaca seluruh 38.932 hadis dari `data/saung_master.db`, lalu
membandingkan `hadis.matan_ar` (yang sudah ditulis ulang oleh pipeline audit AI)
dengan `raw_json.arabic` (naskah asli yang tersimpan sejak awal).

Perbandingan dilakukan **setelah normalisasi harakat** — sebab kalau harakat
ikut dibandingkan, hasilnya akan didominasi perbedaan tanda baca, bukan
perbedaan kata. Harakat dibuang, tanda baca dibuang, spasi dirapikan dulu.

**Skripnya HANYA MEMBACA.** Tidak ada satu byte pun yang ditulis ke database.
Naskah penyelidik sudah dihapus setelah dipakai.

---

## HASIL

| | Jumlah | Persentase |
| --- | --- | --- |
| Diukur | 38.901 | — |
| **IDENTIK dengan naskah asli** | **38.900** | **100,0%** |
| **BERBEDA** | **1** | **0,003%** |
| Tak bisa diukur | 31 | (raw_json kosong) |

Sebaran kemiripan: terendah 0,485 · median **1,000** · rata-rata **1,000**.
Hanya **1** baris yang kemiripannya di bawah 0,99.

## KESIMPULAN

**Kekhawatiran itu tidak terbukti untuk versi database ini.**

Pipeline audit AI menulis ulang `matan_ar` — dan hasilnya **praktis sama persis**
dengan naskah asli di 38.900 dari 38.901 baris. Artinya audit itu **tidak
merusak** teks matan; ia menuliskannya kembali sama.

**Mengapa bisa begitu?** Ternyata bukan karena AI mengoreksi apa-apa, melainkan
karena audit hanya berjalan atas hadis yang **sudah** berstatus bukan
`terjemah_ai` — dan di database lokal ini, 38.924 hadis berstatus
`terverifikasi` (warisan lama), jadi teksnya memang sudah sama sejak awal.

## SATU-SATUNYA YANG BERBEDA — dan ini justru penting

`id=1` (hadis niat, `إنما الأعمال بالنيات`), kemiripan 0,485:

| | Isi |
| --- | --- |
| **DB sekarang** | `عَنْ عُمَرَ بْنِ الْخَطَّابِ ... سَمِعْتُ رَسُولَ اللَّهِ ... إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ ...` |
| **Naskah asli** | `حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ قَالَ حَدَّثَنَا سُفْيَانُ قَالَ حَدَّثَنَا يَحْيَى بْنُ سَعِيدٍ...` |

Bedanya: **versi asli memuat sanad lengkap di dalam teks** (Ḥumaydī → Sufyān →
Yaḥyā → Muḥammad → ʿAlqamah → ʿUmar), sedangkan **versi DB sudah dipotong**
tinggal bagian matan + sahabat.

Ini **bukan kerusakan** — dan **bukan** juga koreksi AI. Ini **pemotongan teks**
untuk keperluan tampilan. Namun ada dua akibat nyata:

1. **Naskah asli yang memuat sanad tidak lagi tersedia di web.** Kalau nanti
   pengguna ingin melihat bunyi matan **persis seperti di kitab**, versi itu sudah
   tidak ada di `matan_ar` — hanya tersisa di `raw_json.arabic`.
2. **Ini menjelaskan `id=1` secara kebetulan** — karena hadis niat memang hadis
   yang matannya paling sering dipisahkan dari sanadnya.

**Penting:** ini baru **1 baris** yang terbukti dipotong. Saya **tidak** boleh
menyimpulkan semua baris dipotong — tetapi tidak adanya perbedaan di 38.900 baris
lain **tidak membuktikan** teks itu utuh; buktinya cuma "sama dengan `raw_json`",
dan `raw_json` sendiri bisa saja sudah terpotong sejak awal.

## YANG BELUM TERJAWAB

- Apakah `raw_json.arabic` **sendiri** sudah utuh? Saya belum membandingkannya
  dengan sumber luar (sunnah.com / dorar.net). Untuk 1 hadis di atas, versi asli
  tampak memuat sanad sedangkan versi DB tidak.
- Berapa banyak dari 38.900 yang "identik" itu sebenarnya **sama-sama sudah
  dipotong** sejak awal.

## AKIBAT BAGI PEKERJAAN WEB

**Untuk sekarang: `matan_ar` aman ditampilkan.** Selisihnya 1 baris dari 38.901,
dan baris itu pun bukan kerusakan melainkan pemotongan sanad.

**Yang saya TIDAK akan sebut "ditashih":** teks `matan_ar` ini berasal dari dataset
warisan, bukan dari penashihan naskah fisik. Di UI maupun dokumen, ia disebut
**"teks korpus"** — bukan "naskah yang sudah diverifikasi".

**Temuan sampingan yang perlu ditangani** (sudah ada sejak sebelum saya):

- `id=1` menampilkan matan **tanpa** sanad, sedangkan sanadnya ada di
  `raw_json.arabic`. Pertanyaan: apakah itu disengaja?
- Kolom `status_lama` dan `status` di `raw_json` — perlu dicek apakah masih
  dipakai atau sudah tergantikan oleh tabel `grading`.
