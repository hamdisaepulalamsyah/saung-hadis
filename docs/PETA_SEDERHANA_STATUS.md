# PETA SEDERHANA — Apa yang Sudah Beres, Apa yang Belum

Ditulis ulang supaya **mudah dibaca**. Tanpa istilah rumit.

---

## KABAR BAIKNYA DULU

Aku sudah memeriksa data Bos. **Datanya jauh lebih baik dari yang aku kira
sendiri.** Aku yang tadinya menebak macam-macam, dan tebakanku salah.

Yang terbukti **BENAR** tentang data Bos:

| Yang diperiksa | Hasil |
| --- | --- |
| Teks Arab hadis | ✅ **Wajar.** Panjangnya normal (median 258 huruf) |
| Susunan kitab | ✅ **Sama dengan sumber luar.** 20 kitab Bukhari pertama cocok satu-satu |
| Tabel bab | ✅ **BERSIH.** 19.821 baris, semua nomornya unik, tidak ada yang dobel |
| Isi bab | ✅ **Benar.** Bukhari no.1 = "بدء الوحي" (wahyu pertama) — memang itu hadis pertamanya |
| Sumber bab | ✅ **Tercatat** — dari `shamela_chapters.json` (Maktabah Syamilah) |
| Teks asli tersimpan | ✅ **100%** — semua hadis menyimpan salinan aslinya |

**Jadi data Bos tidak rusak.** Aku yang salah menduga.

---

## YANG MEMANG BERMASALAH (cuma 5, tidak menakutkan)

| # | Masalah | Besarnya | Susah? |
| --- | --- | --- | --- |
| 1 | 29 hadis punya huruf rusak (�) | 29 dari 38.932 = **0,07%** | Sedang — 14 bisa dipulihkan, 15 belum |
| 2 | 19.105 tombol "Buka Sumber" palsu | 19.105 dari 41.878 | ✅ **SUDAH SAYA MATIKAN** |
| 3 | 1.118 nomor hadis dobel di `mukhrij` | 1.118 dari 41.878 = **2,7%** | Susah — perlu waktu |
| 4 | Nama penilai terpecah (`Al-Albani` vs `al-Imām al-Albānī`) | 56.790 baris | ✅ Mudah — tinggal dirapikan di tampilan |
| 5 | 31.516 baris pakai "al-Muḥaddithūn" yang bukan nama orang | 31.516 | ✅ Mudah — tinggal diganti label jujur |

**Nomor 1, 4, dan 5 kecil dan mudah.** Nomor 3 memang berat, tapi itu
**2,7%** — dan tiga kitab (Ahmad, Mālik, Dārimī) **bersih total**.

---

## KENAPA AKU BIKIN BOS BINGUNG

Aku menebak 4 kali, dan **4 kali tebakanku salah.** Ini yang sebenarnya
terjadi:

| Aku bilang | Ternyata |
| --- | --- |
| "Database ini kacau, sebaiknya dirombak" | ❌ Tidak kacau. Aku menyimpulkan dari 1 contoh |
| "Banyak hadis cuma potongan" | ❌ Tidak. Panjangnya wajar |
| "Tabel bab tidak bisa dipakai" | ❌ Bisa. Malah paling bersih |
| "Pencocokan gagal karena datanya salah" | ❌ Gagal karena **caraku** membandingkan yang salah |

**Aku minta maaf.** Seharusnya aku mengukur dulu, baru bicara.

Tapi ada gunanya juga: **sekarang aku tahu persis keadaan data Bos** — bukan
tebakan lagi. Dan hasilnya: **datanya sehat.**

---

## JAWABAN PERTANYAAN BOS YANG LAMA

### "Ambil isi alminasa/Syamilah/Dorar ke web kita?"
❌ **Tidak boleh** — tidak berizin. Tapi ada sumber yang **boleh**
(`fawazahmed0`). Dan penting: **kitab & bab tidak perlu sumber luar** —
kita sudah punya sendiri, dan bersih.

### "Rombak database dari awal?"
❌ **Jangan.** Datanya sehat. Merombak = membuang yang benar.
Yang perlu cuma perbaikan kecil di 5 titik di atas.

---

## YANG PALING PENTING: APA YANG BISA DIKERJAKAN SEKARANG

Ini yang bikin bingungnya hilang. **Fitur yang Bos minta sejak awal bisa
dikerjakan SEKARANG** — tidak menunggu apa pun:

> **Fase 3: menampilkan kitab & bab + nomor hadis di web**

Kenapa bisa? Karena:

| Yang dibutuhkan | Keadaan |
| --- | --- |
| Kitab | ✅ Ada, 9 kitab, lengkap |
| Bab | ✅ Ada, tabel `bab` **BERSIH** |
| Nomor hadis | ✅ Ada, 100% terisi |
| Sumbernya jelas | ✅ Ada, tercatat |

**Tidak perlu menunggu Antigravity. Tidak perlu menyentuh data.**
Cukup menampilkan yang sudah ada, dengan label jujur.

---

## URUTAN KERJA YANG JELAS

```
SEKARANG  ──> Fase 3: tampilkan kitab + bab + nomor di web
              (pakai tabel `bab` kita yang bersih)
              (label jujur: "belum diverifikasi", bukan "terverifikasi")
                      │
                      ▼
BERIKUT    ──> Rapikan label (nama penilai, "Penilai tidak tercatat")
              (mudah, cuma tampilan)
                      │
                      ▼
LALU       ──> Perbaiki 14 baris rusak yg terverifikasi
              (15 sisanya dibiarkan + ditandai)
                      │
                      ▼
TERAKHIR   ──> Soal penomoran (2,7%) - proyek besar, bersama Antigravity
              Nomor hadis ditampilkan apa adanya + keterangan jujur
```

---

## KALAU BOS CUMA INGAT SATU HAL

**Data Bos sehat. Yang bikin ribet itu analisaku, bukan datanya.**
Dan fitur yang Bos minta bisa mulai dikerjakan sekarang.
