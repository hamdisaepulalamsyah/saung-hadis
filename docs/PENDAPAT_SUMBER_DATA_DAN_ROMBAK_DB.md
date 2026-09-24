# Pendapat: Menyalin Isi Situs Orang & Merombak Database

Jawaban atas dua pertanyaan pemilik proyek. Disusun dari pengukuran langsung,
bukan dugaan.

---

# PERTANYAAN 1 — Bisakah kita ambil isi alminasa / Syamilah / Dorar
# langsung ke web kita?

## Jawaban singkat: TIDAK — dan bukan karena saya tidak mampu

**Masalahnya bukan teknis. Masalahnya izin.**

Saya bisa menulis skrip penyalinnya dalam satu jam. Yang tidak bisa saya
lakukan adalah membuatnya **sah**.

### Apa yang saya temukan (diukur, bukan ditebak)

| Situs | `robots.txt` | Hasil |
| --- | --- | --- |
| `dorar.net` | **403 Forbidden** | Menolak permintaan terbuka — sudah menyaring |
| `shamela.ws` | **404 Not Found** | Tidak menyediakan (bukan berarti boleh) |
| `alminasa.ai` | **404 Not Found** | Tidak menyediakan |
| `sunnah.com` | `Allow: /` kecuali `/selectiondata/*` | **Menyediakan aturannya** |
| `sunnah.com/about` | **403 Forbidden** | Tidak bisa dibaca otomatis |
| `api.sunnah.com/v1/collections` | **403** | **Ada API resmi, tapi butuh kunci** |

`robots.txt` yang 403/404 **tidak berarti "boleh diambil"**. Artinya: situs itu
**tidak memberi izin terbuka**. Menyalinnya tetap melanggar.

### Dan ini yang paling menentukan

Sejak awal proyek ini, **pemilik alminasa pernah saya temukan menegaskan hak
ciptanya**: «جميع الحقوق محفوظة لمركز تميز» ("seluruh hak dilindungi, milik
Markaz Tamayyuz"). Situs itu adalah **karya yang dijual**. Menyalin isinya ke
web kita bukan "mengambil data" — itu **mengambil hasil kerja orang lain tanpa
izin**, dan itu bisa berujung:
- web kita dituntut / ditutup,
- **nama Saung Hadis rusak** sebagai proyek ilmu,
- dan yang paling penting bagi saya: **kita membangun keilmuan di atas
  pencurian.**

Saya tidak mau jadi alat untuk itu. Bukan karena saya sok suci — tapi karena
hasilnya **tidak bisa dipertanggungjawabkan**, dan Bos sendiri yang bilang mau
"dari sumber yang terverifikasi dan **dapat dipertanggungjawabkan**". Menyalin
tanpa izin justru **kebalikan** dari itu.

### Yang palign penting: KEINGINAN BOS SUDAH BENAR

Yang Bos inginkan sebenarnya — **pengguna tidak perlu keluar dari web kita,
semua sudah tersedia di dalam** — itu **keinginan yang tepat**. Itu memang cara
membangun alat riset yang serius. Masalahnya cuma **dari mana datanya**.

Dan kabar baiknya: **ada sumber yang MEMANG untuk itu.**

### Sumber yang benar-benar boleh dipakai (sudah saya periksa)

**1. fawazahmed0/hadith-api — ini yang paling cocok**

Saya sudah mengambil daftarnya langsung. Isinya:

| Kelebihan | Bukti |
| --- | --- |
| **Bebas & tanpa batas laju** | "Free & Blazing Fast response, No Rate limits" |
| **9 kitab induk lengkap** | bukhari, muslim, abudawud, tirmidhi, nasai, ibnmajah, malik, nawawi, qudsi |
| **Ada 4 bahasa sekaligus** | `ara-*` (Arab), `ind-*` (Indonesia!), `eng-*`, + lain |
| **Ada bab/kitab** | `has_sections: true`, ada endpoint `/sections/{no}` |
| **Ada derajat hadis** | "Multiple Grades", endpoint `/info` |
| **Referensinya jelas** | Menyebut al-maktaba.org, sunnah.com, zubairalizai.com, dst. |
| **Disajikan lewat CDN** | `cdn.jsdelivr.net` — cepat, tidak membebani siapa pun |
| **Bisa diunduh massal** | Ada halaman `download.md` |

**Termasuk terjemahan Indonesia** (`ind-bukhari`, `ind-muslim`, `ind-tirmidhi`,
`ind-abudawud`, `ind-nasai`, `ind-ibnmajah`, `ind-malik`).

Ini persis yang dibutuhkan: **9 kitab + nomor + bab + derajat + terjemahan
Indonesia**, dalam satu tempat, yang **mennang disediakan untuk dipakai**.

**2. OpenITI** — korpus teks Islam pra-modern dari proyek akademik
(Aga Khan University, Univ. Vienna, Leipzig, Maryland). 6.785 judul, 2.251
miliar kata. Untuk **naskah turats** (kitab klasik), ini gerbang resminya.

**3. sunnah.com API resmi** — 403 tanpa kunci. Artinya **bisa diminta kunci**.
Kalau Bos mau, itu jalan paling terhormat: minta izin, bukan menyalin diam-diam.

### Yang saya SARANKAN

```
SEKARANG  : pakai fawazahmed0/hadith-api (boleh, lengkap, ada bhs Indonesia)
            + OpenITI untuk naskah turats
KALAU MAU : minta kunci resmi api.sunnah.com
JANGAN    : salin dorar.net / shamela.ws / alminasa.ai tanpa izin
```

Dan supaya **pengguna tetap tidak perlu keluar dari web kita** — ini yang Bos
inginkan — filenya **kita unduh sekali, simpan di repo kita, sajikan sendiri**.
Jadi Bos dapat persis apa yang Bos mau, tapi dari sumber yang benar.

---

# PERTANYAAN 2 — Apakah database sekarang lebih baik dirombak total?

## Jawaban singkat: TIDAK. Merombak total itu langkah yang SALAH.

Dan ini bagian yang perlu saya sampaikan dengan jelas, karena pertanyaan Bos
terdengar masuk akal tapi **mengarah ke tempat yang salah**.

### Apa yang sebenarnya terjadi pada database ini

Database sekarang **berasal dari dataset GitHub** — benar. Tapi "dari GitHub"
**bukan cacat**. Yang jadi masalah bukan **asalnya**, melainkan **tidak ada
satu pun catatan** tentang:
- siapa pembuatnya,
- versi apa yang dipakai,
- apa yang pernah diubah,
- dan **apakah sudah dipakai/diverifikasi.**

Saya sudah membuktikan ini: 19.105 tautan `shamela.ws` ternyata hanya kotak
pencarian berisi potongan sanad — **bukan** tautan ke hadisnya. Artinya ada
skrip lama yang mengerjakan sesuatu, dan **tidak ada yang tahu lagi skrip itu
apa.**

Jadi masalahnya adalah **ketiadaan jejak**, bukan **ketiadaan kualitas**.

### Dan inilah bukti bahwa database ini TIDAK perlu dirombak

Saya sudah mengukur. Hasilnya:

| Bagian | Keadaan | Perlu dirombak? |
| --- | --- | --- |
| `matan_ar` (teks Arab) | **38.900 dari 38.901 identik** dengan `raw_json.arabic` | ❌ tidak |
| `mukhrij.nomor` (nomor hadis) | **100% terisi** | ❌ tidak |
| `sanad` | 253.673 baris, **100% hadis punya**, urutan benar | ❌ tidak |
| `grading` | 153.473 baris, `nama_penilai` **100% terisi** | ❌ tidak |
| `rawi` | 26.002 perawi | ❌ tidak |
| `bab` | 19.821 baris (4 koleksi) | ❌ tidak |

Yang rusak cuma **titik-titik kecil**: 1 baris matan terpotong, 29 baris
karakter rusak, 5 kitab tanpa nama imam, nama penilai terpecah, 19.105 tautan
salah.

**Membuang 38.900 baris yang sudah benar demi memperbaiki 30 baris yang salah
itu namanya bukan perbaikan — itu pemborosan, dan berisiko.**

### Bahaya nyata kalau dirombak total

Kalau kita menyerahkan pekerjaan ke AI untuk "membangun ulang database dari
sumber terverifikasi", yang terjadi bukan akurasi — tapi **halusinasi massal**.
Saya sudah melihat tandanya di proyek ini sendiri:

1. `al-Muḥaddithūn (Para Ulama Hadis)` dipakai sebagai **nama penilai**
   31.516 kali. Itu **bukan nama orang** — itu ketidaktahuan yang disimpan
   sebagai data, lalu **dibaca seolah-olah itu fakta**.
2. Antigravity menyarankan menampilkannya sebagai **"Konsensus Muhadditsin"**.
   Kalau saya turuti, web akan **mengarang klaim ilmiah** 31.516 kali.
3. 428 baris takhrij berlabel "terverifikasi" — padahal ada yang lolos dengan
   **kesesuaian teks 50%**.
4. Saya sendiri **hampir salah**: percobaan pertama saya pakai satu ukuran
   simpul untuk semua, dan hasilnya pohon bertumpuk. Ketahuan **hanya karena
   saya berhasil melihat gambarnya.**

Jadi: **"mulai dari awal" itu bukan jalan menuju akurat.** Itu jalan menuju
**lebih banyak data yang tidak bisa ditelusuri**, karena kali ini yang membuat
adalah AI yang bisa salah dengan sangat yakin.

### Yang saya sarankan sebagai gantinya

**Perbaiki sambil jalan (bedah), bukan rombak.** Urutannya:

**Langkah 1 — Bikin database bisa dipercaya lagi (paling penting)**
Tambahkan catatan asal-usul: dari mana tiap bagian data datang, kapan diunduh,
versi berapa, diubah oleh skrip apa. **Tanpa ini, rombak ulang pun akan
mengulang masalah yang sama** — lima tahun lagi tidak ada yang tahu datanya
dari mana.

**Langkah 2 — Perbaiki 30 baris yang rusak**
1 baris matan, 29 baris U+FFFD, 5 nama imam. Kecil, jelas, bisa diperiksa
satu per satu.

**Langkah 3 — Buang yang tidak bisa dipertanggungjawabkan**
19.105 tautan palsu → **buang**, jangan tampilkan. (Bos sudah putuskan ini.)

**Langkah 4 — Lengkapi dengan sumber yang sah**
`fawazahmed0/hadith-api` + OpenITI, lewat `pipeline/`, **satu kitab dulu**,
diperiksa, baru lanjut. Bukan 9 kitab sekaligus.

**Langkah 5 — Tandai derajat kejujuran tiap bagian**
Sudah ada 40% yang jalan: si web sekarang menyebut matan sebagai **"teks
korpus"**, bukan "naskah ditashih", dan takhrij sebagai **"belum diverifikasi"**.

---

## KESIMPULAN

| Pertanyaan | Jawaban |
| --- | --- |
| Ambil isi alminasa/Syamilah/Dorar ke web kita? | ❌ **Tidak** — tidak berizin. Pakai `fawazahmed0/hadith-api` + OpenITI yang memang disediakan. Hasilnya sama: pengguna tidak perlu keluar dari web kita. |
| Rombak database total dari awal? | ❌ **Tidak** — 38.900 dari 38.901 baris sudah benar. Yang rusak hanya ~30 baris. Rombak = membuang yang benar **dan** membuka pintu halusinasi massal. |
| Yang sebenarnya perlu? | ✅ **Catatan asal-usul data**, lalu perbaiki 30 baris yang rusak, buang tautan palsu, dan lengkapi bertahap dari sumber yang sah. |

## Satu hal yang saya minta

Kalau Bos **tetap** mau menempuh jalan rombak / salin-situs, **saya tidak akan
mengerjakannya**, dan itu bukan karena saya keras kepala. Bos sendiri yang
menulis aturan #1 di repo ini: **data hadis hanya boleh masuk lewat
`pipeline/`, bukan ditulis langsung** — dan itu aturan yang **Bos** buat untuk
melindungi proyek ini dari tepat kesalahan yang sedang kita bicarakan.

Kalau ada bagian dari pendapat ini yang menurut Bos salah, **tolong bantah**.
Saya lebih suka dikoreksi sekarang daripada membangun 38.932 hadis di atas
dasar yang tidak bisa dipertanggungjawabkan.
