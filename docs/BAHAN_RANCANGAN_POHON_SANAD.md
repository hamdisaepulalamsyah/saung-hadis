# Bahan Rancangan Ulang Pohon Sanad (Tasyjīr al-Ṭuruq)

> **Status:** MENUNGGU BAHAN — belum ada kode yang diubah.
> Diisi setelah pemilik mengirim tangkapan layar dari platform pembanding.

---

## 1. Dasar Ilmiah (sudah didapat — sumber tertulis)

Rancangan pohon ini **bukan kreasi sendiri**. Ia adalah langkah ke-2 dari metode
**Isnād-cum-matn analysis (ICMA)** yang dipakai di kajian hadis:

> *"Construct a **diagram to visualize the transmission process** based on the
> reported isnads. Identify **Common Links and Partial Common Links**."*
>
> — Wikipedia, *Isnad-cum-matn analysis*, mengutip Kara 2024, hlm. 16–17.

Metode ICMA dikembangkan **Harald Motzki**, **Gregor Schoeler**, dan
**Andreas Görke** (1990-an). Langkah lengkapnya 5, dan kita mengerjakan
langkah ke-2.

### Terminologi resmi (Juynboll; disusun ulang oleh Little 2022)

| Istilah | Definisi | Padanan di aplikasi kita |
| --- | --- | --- |
| **isnād bundle** | jaringan sanad yang **saling berpotongan**, muncul saat seluruh sanad sebuah hadis dihamparkan bersamaan | «Jaringan Sanad» |
| **strand** | satu potongan sanad, panjangnya bebas | — |
| **single strand (SS)** | rantai yang **tidak bercabang** (satu perawi ke satu perawi) | «Jalur tunggal» — **belum ditandai** |
| **common link (CL)** | perawi **paling awal** tempat ≥3 PCL bertemu | «Titik Temu» ✅ |
| **partial common link (PCL)** | perawi tempat **≥3** jalur bertemu | «Titik Temu» ✅ |
| **(seeming) PCL** | perawi tempat **2** jalur bertemu | «Titik Temu Cabang» ✅ |
| **key figure** | istilah umum untuk CL / PCL / SCL | — |
| **spider** | jaringan yang bertemu pada **CL palsu** | ❌ belum |
| **dive** | jalur (palsu) yang **"menyelam" melewati** PCL/CL | ❌ belum |
| **inverted common link (ICL)** | CL yang menyebut sanad kolektif, sehingga tampak seperti **leher botol** | ❌ belum |

> ⚠️ **Peringatan penting soal `spider` dan `dive`:**
> Juynboll menganggap keduanya **jalur yang dipalsukan**. Kita **tidak boleh**
> menandai sebuah jalur dengan istilah itu — itu sama dengan menuduh palsu.
> Bila ada yang mencurigakan, cukup tulis **"perlu ditinjau"**, dan keputusan
> tetap milik muhaddits.

---

## 2. Yang Sudah Ada di Aplikasi (jangan diulang)

| Elemen | Status | Letak |
| --- | --- | --- |
| Pohon bertingkat (indeks sanad = tingkat) | ✅ | `bangunPohonTasyjir()` |
| Simpul **titik temu** (≥3 jalur) | ✅ | kunci `jenis: 'utama'` |
| Simpul **titik temu cabang** (2 jalur) | ✅ | kunci `jenis: 'cabang'` |
| Rasulullah digabung jadi **satu** simpul | ✅ | `KUNCI_NABI` |
| **Simpul mushannif** di ujung bawah | ✅ | dari `mukhrij` + `TRANSLIT_REGISTRY` |
| Label tidak menimpa (jarak dihitung dari lebar nama) | ✅ | `lebarTeks()` |
| Kontrol **zoom** 40%–200% | ✅ | `zoomTasyjir()` |
| Isi dipindah ke tab **Takhrij & Tasyjīr** | ✅ | satu tempat saja |

### Kesiapan data (terverifikasi)

| | Jumlah |
| --- | --- |
| Hadis dengan sanad ≥2 perawi | **38.847 / 38.932 (99,8%)** |
| Hadis punya jalur paralel | **26.918 (69,1%)** |
| Hadis dengan ≥2 jalur | 8.881 |
| Hadis dengan ≥5 jalur | 2.425 |

> **Pohon bekerja di semua hadis**, bukan hanya satu nomor. Sudah diuji lintas
> kitab: Bukhārī #1, Muslim #2, Nasā'ī #5001.

---

## 3. Yang Perlu Diambil dari Platform Pembanding

Pemilik akan mengirim **tangkapan layar**. Prioritas sesuai kepentingan:

### Wajib (paling menentukan)

| # | Sumber | Yang dicari |
| --- | --- | --- |
| 1 | **alminasa.ai** | Bagian **تشجير الطرق** — bentuk pohon sanad-nya. Ini pembanding utama. |
| 2 | **dorar.net** | Halaman takhrij sebuah hadis — bagaimana jalur-jalur **ditampilkan berurutan**. |
| 3 | **alminasa.ai** | Halaman **perawi** — tampilan guru & murid (untuk fitur P2 nanti). |

### Berguna (bila sempat)

| # | Sumber | Yang dicari |
| --- | --- | --- |
| 4 | shamela.ws | Tampilan halaman kitab (untuk membandingkan **keterbacaan**) |
| 5 | sunnah.com | Tampilan sanad Arab — pembanding **kesederhanaan** |
| 6 | Platform lain apa pun | Bila Bos punya rujukan lain, silakan |

### Cara mengambil

1. Buka halaman yang dimaksud (di HP **dan** desktop bila bisa — **dua-duanya penting**)
2. Screenshot **seluruh bagian pohon**, jangan terpotong
3. Kalau memungkinkan, ambil juga **saat salah satu jalur ditekan/di-hover** —
   supaya terlihat bagaimana mereka menandai jalur aktif
4. Kirim ke saya beserta **alamat halamannya** bila bisa

> **Kalau ada yang lebih bagus menurut Bos** tapi tidak ada di daftar,
> justru itu yang paling saya butuhkan.

---

## 4. Pertanyaan yang Akan Saya Jawab dari Screenshot Itu

Agar Bos tahu **kenapa** bahan itu penting:

1. **Bentuk dasar** — apakah mereka pakai pohon tegak, mendatar, atau lingkaran?
2. **Cara menandai titik temu** — warna, ukuran, garis tebal, atau label?
3. **Cara menandai jalur tunggal** — apakah dibedakan?
4. **Cara mengatasi layar sempit** — apa yang mereka potong atau ringkas?
5. **Berapa jalur yang ditampilkan sekaligus** — semua atau dibatasi?
6. **Apa yang terlihat lebih dulu** — pohon atau daftar?
7. **Istilah yang mereka pakai** — supaya kita seragam dengan kebiasaan pembaca.

---

## 5. Prinsip Rancangan (tetap berlaku)

Apa pun hasilnya nanti, hal-hal ini **tidak boleh dilanggar**:

| Prinsip | Alasan |
| --- | --- |
| Sistem **menampilkan**, bukan **menilai** | Derajat & keabsahan milik ulama tercatat |
| **Jangan menuduh** jalur palsu | `spider`/`dive` = tuduhan; cukup "perlu ditinjau" |
| **Tanpa pustaka graf** (d3, vis.js) | Aturan proyek #5 — vanilla JS + CSS |
| **Hanya token** `tokens.css` | Ikon & warna seragam, ikut tema gelap/terang |
| **Jujur soal cakupan** | Takhrij baru 69%; jangan menyiratkan data lengkap |
| **Jangan menyembunyikan** keterbatasan | Data sanad berhenti di "Guru Mushannif" untuk 15.024 hadis |
| **SIMPLE + INTENTIONAL** | Lebih baik sederhana & benar daripada ramai & mengagumkan |
