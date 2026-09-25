# Laporan Penyelidikan: Mencocokkan Korpus Kita dengan Sumber Luar

**Status:** penyelidikan selesai. **TIDAK ADA DATA YANG DIUBAH.**
**Perintah:** pemilik proyek meminta dikerjakan langsung oleh agen web.
Semua naskah penyelidik **hanya membaca**.

---

## RINGKASAN SATU PARAGRAF

Pencocokan korpus kita dengan `fawazahmed0/hadith-api` **bisa bekerja**, tetapi
**penyebab kegagalan awal bukan data kita — melainkan cara saya membandingkan
teks.** Setelah diperbaiki, "hadis yang tidak ketemu pasangannya" turun dari
**5,3% menjadi 0,0%**, dan kecocokan pasti naik dari **46,4% menjadi 66,9%**.
**Saya membuat empat kesalahan** selama penyelidikan ini, dan semuanya saya
catat di bagian akhir.

---

## 1. YANG TERBUKTI BENAR

| # | Temuan | Bukti |
| --- | --- | --- |
| 1 | **Edisi/pembagian kitab kita SAMA dengan API** | Susunan 20 kitab Bukhari pertama cocok satu-satu: `بدء الوحي`=Revelation, `كتاب الإيمان`=Belief, dst. Jumlah: kita 97, API 98 (selisih 1 = section "0" kosong di API) |
| 2 | **Teks kita panjangnya wajar** | Median 258 huruf. Yang <50 huruf hanya **7 dari 38.901** |
| 3 | **Tabel `bab` berpenomoran BERSIH** | 19.821 baris → **19.821 pasangan (kitab,nomor) unik**. Tidak ada satupun yang dobel |
| 4 | **Tabel `bab` benar isinya** | `bukhari no.1` → `1 - بدء الوحي` / `كيف كان بدء الوحي...` — memang hadis pertama Bukhari |
| 5 | **Sumber tabel `bab` tercatat** | `bab.sumber = "shamela_chapters.json (dataset asli)"` — klaim Maktabah Syamilah **terverifikasi** |
| 6 | **Kerusakan 29 baris U+FFFD bukan akibat AI** | Sudah ada di `raw_json.arabic` sejak awal. 0 dari 29 bisa dipulihkan dari dalam database kita |

## 2. YANG TERBUKTI SEBAGAI MASALAH

| # | Temuan | Angka |
| --- | --- | --- |
| 1 | Nomor hadis di `mukhrij` **sebagian tidak unik** | 1.118 nomor dobel. Terburuk Muslim: 310 dari 4.930 (**6,3%**) |
| 2 | **Ahmad, Mālik, Dārimī BERSIH** | 0 nomor dobel |
| 3 | Kerusakan `mukhrij.bab` | `bukhari no.1` dipakai untuk **11 hadis berbeda**, dan hanya 1 yang benar (`Permulaan Wahyu`); sisanya `Witr Prayer`, `Fasting`, `Night of Qadr`… |
| 4 | 19.105 tautan sumber palsu | `shamela.ws/search?q=...` — kotak pencarian, bukan tautan hadis |

**Kesimpulan bagian 2:** masalah penomoran itu **nyata tapi tidak seluas dugaan
saya** — paling parah 6,3%, dan tiga kitab bersih total. Ini **bukan** kerusakan
yang membatalkan seluruh korpus.

## 3. TEMUAN PALING PENTING: bedanya cuma tanda baca

Setelah membandingkan **teks berdampingan** (5 pasangan Mālik), inilah bedanya —
**dan hanya ini**:

| Beda | Kita | API |
| --- | --- | --- |
| Spasi setelah `و` | `و حدثني` | `وحدثني` |
| Koma | `عن مالك عن نافع` | `عن مالك، عن نافع` |
| Kata tergabung | `ابن يسارأنه` | `ابن يسار، أنه` |
| Nama disingkat | `قال حدثني الليثي` | `قال حدثني يحيى بن يحيى الليثي` |

**Tidak ada perbedaan kata.** Teksnya sama; hanya tanda baca, spasi, dan
sebagian nama perawi yang disingkat.

## 4. BUKTI BAHWA PENYEBABNYA ALAT, BUKAN DATA

| Uji | Normalisasi | Pasti benar | Tidak ketemu |
| --- | --- | --- | --- |
| Pertama | harakat + tanda baca, **spasi dipertahankan** | 46,4% | **5,3%** |
| **Ulang** | harakat + tanda baca + **spasi dibuang semua** | **66,9%** | **0,0%** |

Pada uji ulang, **seluruh 1.326 hadis Mālik yang diuji berhasil ditemukan
pasangannya** di API. Tidak ada yang hilang.

## 5. KEEMPAT KESALAHAN SAYA (dicatat supaya tidak terulang)

| # | Kesalahan | Yang sebenarnya |
| --- | --- | --- |
| 1 | Menyimpulkan `mukhrij` "rusak parah" | Rata-rata hanya **1,00–1,22** baris per nomor. Saya menyimpulkan dari 1 contoh ekstrem tanpa mengukur dulu |
| 2 | Menduga teks kita terpotong-potong | Median **258 huruf**, wajar. Yang <50 huruf cuma **7 dari 38.901** |
| 3 | Merancang uji "apakah `bab.nomor` bisa memperbaiki `mukhrij.bab`" | Hasilnya "0% cocok" — tapi itu **salah rancang**: `mukhrij.bab` bahasa Indonesia, `bab.bab` bahasa Arab. 0% itu wajar, bukan bukti kerusakan |
| 4 | Menyetel normalisasi teks **mempertahankan spasi** | Spasi itulah **penyebab utama** pencocokan gagal. Setelah dibuang: tidak-ketemu 5,3% → 0,0% |

**Pelajaran:** tiga dari empat kesalahan terjadi karena saya **menyimpulkan dari
satu contoh tanpa mengukur lebih luas dulu.**

## 6. KEADAAN AKHIR: 66,9% — dan saya TIDAK menyebutnya berhasil

30,6% masih berstatus "mirip, belum pasti". Itu **belum cukup** untuk dipakai
mengisi data.

**Yang saya TIDAK berani klaim:**

- Bahwa 66,9% itu benar-benar hadis yang sama (baru diukur lewat n-gram, belum
  diperiksa satu per satu).
- Bahwa cara ini bisa dipakai untuk 8 kitab lain. **Baru Mālik yang diuji.**
- Bahwa 1.326 hadis yang diuji mewakili seluruh 38.932.

**Yang bisa saya klaim dengan dasar:**

- Cara pencocokannya **bisa** bekerja (terbukti: tidak-ketemu 0,0%).
- Normalisasi yang salah adalah **penyebab utama** kegagalan sebelumnya.
- Perlu **verifikasi tambahan** sebelum 66,9% boleh dipakai.

---

## 7. SARAN

**Jangan pakai sumber luar untuk mengubah data sekarang.** Dua alasan:

1. **66,9% belum cukup.** Kalau dipakai, 3 dari 10 pengisian akan salah, dan
   kita tidak akan tahu mana yang salah.
2. **Ada sumber yang lebih baik di dalam database kita sendiri.** Tabel `bab`
   berpenomoran **bersih 19.821/19.821** dan sumbernya tercatat
   (`shamela_chapters.json`). Jadi untuk **kitab dan bab**, kita **tidak perlu**
   sumber luar sama sekali.

**Urutan yang saya sarankan:**

```
1. PAKAI tabel `bab` untuk kitab/bab 4 koleksi  (data kita sendiri, BERSIH)
2. Untuk 5 koleksi lain: belum ada, tampilkan "bab belum tersedia"  (jujur)
3. Untuk 29 baris rusak: pulihkan HANYA 14 yg terverifikasi, 15 biarkan
4. Untuk penomoran: kerjakan sebagai proyek TERSENDIRI bersama Antigravity
5. Sumber luar (fawazahmed0): pakai untuk MEMBANDINGKAN, belum untuk mengisi
```

---

## 8. YANG BELUM DIKETAHUI

1. Kenapa kita hanya punya **97** kitab Bukhari sedangkan API 98 — perlu dilihat
   kitab mana yang hilang.
2. Apakah **5 koleksi** yang tidak punya `bab` (abi_dawud, ibn_majah, darimi,
   ahmad, malik) bisa dilengkapi.
3. Kenapa `id=35596` menyingkat nama perawi jadi `الليثي` saja — apakah sengaja?
4. Apakah 30,6% "mirip belum pasti" itu benar atau salah — **belum diperiksa**.
