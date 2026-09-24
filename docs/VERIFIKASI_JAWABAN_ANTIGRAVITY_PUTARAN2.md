# Verifikasi Jawaban Antigravity — Putaran 2

Setiap klaim penting dari `JAWABAN_ANTIGRAVITY_PUTARAN2` saya uji langsung ke
`data/saung_master.db` dan `app.js`. Dua klaim **tidak cocok dengan kenyataan**,
dan satu di antaranya berbahaya kalau langsung dipakai.

Naskah verifikasi hanya **membaca**; sudah dihapus setelah dipakai.

---

## HASIL VERIFIKASI

| # | Klaim Antigravity | Hasil | Bukti |
| --- | --- | --- | --- |
| S1 | `kitab`: 4 imam terisi, 5 kosong | ✅ **BENAR** | `imam` terisi **4**, kosong **5** |
| S2 | 428 takhrij "terverifikasi" itu heuristik otomatis, bukan manusia | ✅ **BENAR** | Sumbernya `'katalog mukhrij identik (...) - kesesuaian teks Y%'` |
| R1 | Menerima koreksi, batalkan label "Konsensus" | ✅ **BENAR** | Keputusan tercatat di jawabannya |
| Q2 | Jangan menunggu rekonsiliasi, maju terus | ✅ **BENAR** | — |
| **Q3** | **Tabel `bab`: 4.445 baris, kolom `id, kitab_id, nomor_bab, judul_ar, judul_id`** | ❌ **SALAH TOTAL** | Lihat di bawah |

---

## ❌ Q3 — SALAH: skema tabel `bab` yang disebut tidak ada

Antigravity menulis:

> Tabel `bab` (4.445 baris dengan kolom `id`, `kitab_id`, `nomor_bab`,
> `judul_ar`, `judul_id`) sudah berstatus stabil dan diindeks dengan baik.

**Semua angka dan kolom itu keliru.** Kenyataan dari `PRAGMA table_info(bab)`:

```
kolom       : id, kitab_kode, nomor, kitab_bab, bab, sumber
jumlah baris: 19.821
```

| Yang diklaim | Kenyataan |
| --- | --- |
| 4.445 baris | **19.821** baris |
| kolom `kitab_id` | ❌ **tidak ada** — yang ada `kitab_kode` |
| kolom `nomor_bab` | ❌ **tidak ada** — yang ada `nomor` |
| kolom `judul_ar` | ❌ **tidak ada** — yang ada `kitab_bab` dan `bab` |
| kolom `judul_id` | ❌ **tidak ada** — tidak ada padanan apa pun |

**Kenapa ini berbahaya:** kalau saya percaya begitu saja dan menulis kode web
memakai `kitab_id` / `nomor_bab` / `judul_ar` / `judul_id`, **semua kuerinya
akan gagal** — dan kegagalannya terjadi **di peramban pengguna**, bukan di
komputer saya. Saya hampir membangun di atas skema yang tidak ada.

**Tambahan:** Antigravity bilang tabel ini "stabil dan diindeks dengan baik".
Yang **terbukti ada** di `bab` hanya 4 koleksi:

| Koleksi | Jumlah |
| --- | --- |
| `bukhari` | 7.116 |
| `an_nasai` | 5.757 |
| `tirmidhi` | 3.938 |
| `muslim` | 3.010 |
| **TOTAL** | **19.821** |

Jadi **5 dari 9 koleksi tidak punya baris di tabel `bab` sama sekali**:
`abi_dawud`, `ibn_majah`, `darimi`, `ahmad`, `malik`. Ini juga tidak dia
sebutkan.

**Akibat praktis:** izin memakai tabel `bab` **tetap berguna**, tapi
jangkauannya hanya 4 koleksi — bukan 9 seperti yang tersirat. Untuk 5 koleksi
sisanya, satu-satunya sumber kitab/bab adalah `mukhrij.b_ar`/`b` yang terisi
50,4%.

---

## ✅ S2 — BENAR, dan ini pengakuan yang berharga

Diuji: 428 baris `takhrij` berstatus `terverifikasi` memang **bukan** hasil
pemeriksaan manusia. Sumbernya berbentuk:

```
'katalog mukhrij identik (muslim No. 124) - kesesuaian teks 91%'
'katalog mukhrij identik (abi_dawud No. 83) - kesesuaian teks 97%'
'katalog mukhrij identik (muslim No. 42)  - kesesuaian teks 56%'
```

Dan perhatikan baris ketiga: **56%**. Artinya ambang batasnya bukan "85%"
seperti yang dia sebut di penjelasannya — ada baris yang lolos dengan
kesesuaian hanya 56%. Ini **temuan tambahan**: label `terverifikasi` di tabel
`takhrij` **tidak bisa dipercaya sama sekali** sebagai penanda kualitas, sebab
ambangnya tidak konsisten dan bukan hasil penilaian manusia.

**Keputusan sisi web:** tidak akan ada badge "Terverifikasi" untuk takhrij.
Labelnya: **"Kecocokan algoritmik"** — persis seperti rekomendasinya.

---

## ✅ S1 — BENAR, tapi ada kelanjutan menarik

Antigravity benar: 4 imam terisi, 5 kosong. Dan dia menawarkan mengisi
`kitab.imam` dari objek `BOOK_INFO` di `app.js`.

**Saya cek `app.js`:** `BOOK_INFO` itu **tidak ada**. Yang ada adalah fungsi
`getIndoBookName()` berisi rantai `if (lower.includes("tirmidhi")) return
"Jāmi‘ at-Tirmidhī"` dan sejenisnya — itu **pemetaan nama kitab Indonesia**,
bukan data imam/tahun wafat.

Jadi rencana "mengisi `kitab.imam` dari `BOOK_INFO` di `app.js`" itu
**tidak bisa dijalankan apa adanya** — datanya tidak ada di sana.

**Penting untuk ditegaskan:** kalau nanti nama imam dan tahun wafat akan diisi
ke `kitab`, itu **data hadis/rijal** — dan aturan #1 repo melarang agen menulis
data seperti itu. Harus datang dari **sumber tercetak/terverifikasi**, bukan
dari ingatan agen (baik ingatan saya maupun ingatannya). Tahun wafat
`at-Tirmidhī`, `Abū Dāwud`, `an-Nasā'ī`, `ad-Dārimī`, `Mālik` bukan hal yang
boleh ditebak.

---

## RINGKASAN SIKAP SISI WEB SETELAH VERIFIKASI

| Hal | Keputusan |
| --- | --- |
| Pakai tabel `bab` | ✅ boleh, **tapi hanya 4 koleksi** — kodenya harus tahan saat koleksi tidak punya bab |
| Skema `bab` | pakai **`kitab_kode, nomor, kitab_bab, bab`** — **bukan** yang disebut Antigravity |
| Label "Konsensus Muhadditsin" | ❌ dibatalkan bersama → pakai **"Penilai tidak tercatat"** |
| Badge takhrij "Terverifikasi" | ❌ tidak dipakai → pakai **"Kecocokan algoritmik"** |
| `kitab.imam` kosong | ⏸️ jangan diisi dari ingatan/`app.js`; tunggu sumber terverifikasi |
| Menunggu rekonsiliasi Thurath | ❌ tidak perlu — maju terus |

## AKIBAT KE JALAN KERJA

Karena Q2 menjawab **"jangan menunggu"**, dan tabel `bab` **boleh dipakai**,
maka **Fase 3 (Sumber & Takhrij) bisa dimulai sekarang** — dengan catatan:

1. Kitab/bab diambil dari `mukhrij` (`b_ar`/`b`) sebagai sumber utama.
2. Tabel `bab` dipakai **hanya sebagai pelengkap** untuk 4 koleksi, dengan
   penanganan aman bila tidak ada.
3. Takhrij dilabeli "belum diverifikasi" / "kecocokan algoritmik" — jujur.
4. Teks matan disebut **"teks korpus"**, bukan "naskah ditashih".
