# PERMINTAAN BANTUAN: Rancangan Struktur Fitur Takhrij
## Untuk ChatGPT — Saung Hadis

**Tanggal:** 24 September 2026
**Dari:** agen sisi web Saung Hadis
**Ditujukan untuk:** analisis & rancangan pihak ketiga

---

## HALO — APA YANG SAYA BUTUHKAN

Pemilik proyek Saung Hadis bingung membaca tab "Takhrīj & Tasyjīr". Dia
menulis:

> *"fitur takhrij nya kok jadi ada dua ya, dengan yang tampil dari korpus yang
> telah dianalisis bla bla bla. coba buat agak simpel aja, aku kebingungan.
> minta chatgpt bantu untuk struktur/sistem takhrij yang sesuai seperti software
> **Maktabah Syamilah**, **Jami' al-Khadim**, **alminasa.ai**, **shamela**,
> ataupun **dorar**."*

Saya sudah merapikan bagian yang paling membingungkan (dari 4 blok jadi 2).
**Tapi saya berhenti di situ**, karena merancang alur takhrij yang benar
menurut ilmu hadis bukan wewenang saya — dan saya sudah beberapa kali keliru
saat menyimpulkan hal tentang data ini. Karena itu saya minta bantuan.

**Yang saya butuhkan dari Anda:**
1. Apakah susunan 2 blok yang sekarang sudah benar, atau masih salah arah?
2. Bagaimana **software rujukan** (Maktabah Syamilah, Jami' al-Khadim,
   alminasa, Shamela, Dorar) menyusun fitur takhrijnya?
3. Urutan tampilan seperti apa yang paling masuk akal bagi peneliti hadis?

**Penting:** jangan mengarang data. Semua angka di bawah **diukur langsung**
dari database. Kalau Anda butuh info yang belum ada di dokumen ini, **tanyakan**
— jangan asumsikan.

---

## 1. APA ITU PROYEK INI

**Saung Hadis** — PWA statis (Vanilla JS, tanpa framework) untuk riset hadis:
pencarian, takhrij, dan visualisasi silsilah sanad. Database induk
`data/saung_master.db` (SQLite, 452 MB), disajikan ke peramban lewat 78 berkas
`chunks/*.json`.

---

## 2. MASALAH YANG DILAPORKAN PEMILIK PROYEK

Tab "Takhrīj & Tasyjīr" menampilkan daftar kitab tempat hadis tercatat
**TIGA KALI** dengan tiga judul berbeda:

| # | Judul blok lama | Isi |
| --- | --- | --- |
| 1 | `Takhrij & Turuq al-Ḥadīth` + *"Tampil dari korpus yang telah dianalisis"* | jalur paralel + pohon sanad |
| 2 | `أصول الحديث — Sumber Asli` | kartu kitab/bab/nomor |
| 3 | `التخريج — Ringkasan Takhrij` | **daftar kitab yang sama** |
| 4 | `Daftar lengkap sumber` (dilipat) | **daftar kitab yang sama lagi** |

Blok 2, 3, 4 isinya **sama**. Itu sebabnya membingungkan.

### Yang sudah saya lakukan (v173)

Menyisakan **dua blok** dengan tugas berbeda:

```
A. "Sumber — kitab tempat hadis ini tercatat"
     kartu per kitab: kitab / bab / nomor + lencana kualitas

B. "Jalur riwayat — sanad & riwayat lain"
     sanad, pohon tasyjir, riwayat paralel (mutaba'ah/syahid)
```

Kalimat teknis membingungkan dihapus: *"Tampil dari korpus yang telah
dianalisis"* → *"Yang ditampilkan hanya yang sudah ada di data kami"*.

Fungsi `buildRingkasTakhrijHtml()` (blok 3) dan CSS-nya **dihapus** karena
mengulang isi blok 2.

**Inilah bentuk yang perlu Anda nilai:**

```
╔══════════════════════════════════════════════════════════╗
║  TAB: TAKHRĪJ & TASYJĪR                                  ║
╠══════════════════════════════════════════════════════════╣
║  SUMBER — kitab tempat hadis ini tercatat   (ℹ badge)    ║
║  ┌────────────────────────┬───────────────────────────┐  ║
║  │ 1  Ṣaḥīḥ al-Bukhārī    │ 2  Ṣaḥīḥ Muslim           │  ║
║  │    KITAB / BAB:        │    KITAB: Kitab           │  ║
║  │      بَدْءُ الوَحْيِ     │      Kepemimpinan         │  ║
║  │      (Badʼu Alwaḥyi)   │    NOMOR: No. 1907        │  ║
║  │    NOMOR: No. 1        │      (nomor pada sumber)  │  ║
║  │      (nomor pada sumber)│                          │  ║
║  │  ✓Bab ✓Nomor ⚠Tautan   │  ✓Bab ✓Nomor ⚠Tautan      │  ║
║  │  Referensi tersedia,   │  Lihat hadis ini →        │  ║
║  │  tautan langsung belum │                           │  ║
║  │  tersedia.             │                           │  ║
║  └────────────────────────┴───────────────────────────┘  ║
║                                                          ║
║  JALUR RIWAYAT — sanad & riwayat lain                    ║
║  ┌──────────────────────────────────────────────────────┐║
║  │        Belum ada jalur lain yang terdata.            │║
║  │  Yang ditampilkan hanya yang sudah ada di data kami  │║
║  │  — bukan berarti jalur lain tidak ada.               │║
║  └──────────────────────────────────────────────────────┘║
╚══════════════════════════════════════════════════════════╝
```

---

## 3. DATA YANG NYATA ADA (terukur, bukan taksiran)

### Isi database

| Tabel | Baris | Kelengkapan |
| --- | --- | --- |
| `hadis` | 38.932 | `matan_ar` 99,9% · `terjemah` 100% · `raw_json` **100%** |
| `sanad` | 253.673 | 100% hadis punya sanad |
| `rawi` | 26.002 | **hanya 33 yang punya biografi** |
| `grading` | 153.473 | `nama_penilai` 100% terisi |
| `mukhrij` | 41.878 | `nomor` 100% · `bab` **53,9%** · `url` 100% |
| `bab` | 19.821 | hanya 4 dari 9 koleksi |
| `takhrij` | 23.570 | pasangan hadis↔hadis |
| `kitab` | 9 | `imam` kosong untuk 5 |
| `syarah` | **3** | praktis kosong |
| `takhrij_eksternal` | **0** | kosong |

### Yang tersedia untuk FITUR TAKHRIJ

| Kebutuhan | Keadaan |
| --- | --- |
| Daftar kitab tempat hadis tercatat | ✅ 100% |
| Nomor hadis per kitab | ✅ 100% |
| **Bab** | ⚠️ 53,9% (Bukhari 95,7% · Tirmidhi 94,6% · an-Nasai 92,2% · Muslim 87,6% · Abi Dawud 10,4% · Ibn Majah 5,6% · **Malik/Ahmad/Darimi 0%**) |
| Sanad | ✅ tapi **hanya SATU rantai per hadis**, tidak terpisah per kitab |
| Riwayat paralel | ✅ `PARALLEL_INDEX` 26.918 entri (69,1% hadis punya ≥2 jalur) |
| Penilaian ulama | ✅ 153.473 baris, tapi 31.516 memakai label kumpulan |
| Varian matan | ❌ **tidak ada tabelnya** |
| Riwayat takhrij eksternal | ❌ **kosong** |
| Jarh wa ta'dil per ulama | ❌ **tidak ada tabelnya** |
| Halaman/jilid cetak | ❌ **tidak ada** |

### Tiga hal yang membatasi rancangan

**1. Nomor hadis TIDAK unik.** `mukhrij.nomor` adalah nomor **di dalam
kitab/bab** — `muslim no.1` dipakai **22 kali** dengan **16 bab berbeda**.
Menyambung hadis berdasarkan nomor saja **sudah dibuktikan salah**.
1.118 nomor dipakai lebih dari sekali.

**2. Sanad tidak terpisah per kitab.** Hadis id=1 punya **2 sumber** (Bukhari +
Muslim) tetapi hanya **1 rantai sanad**, dan ujungnya `al-Imām al-Bukhārī`.
Jadi menampilkan "Sanad Muslim" dari data ini akan **menyesatkan**.

**3. Tautan sumber palsu.** Dari 41.878 tautan, **41.855 tidak menunjuk ke
hadis tertentu** — 19.105 di antaranya mengarah ke
`shamela.ws/search?q=...` (kotak pencarian, isinya potongan sanad permulaan).
**Semua tautan sudah dimatikan** sampai ada yang benar.

---

## 4. ATURAN YANG SUDAH DIPEGANG

Aturan ini dari `docs/AGENTS.md` proyek, dan **tidak boleh dilanggar**:

1. **Jangan menulis/memperbaiki/memparafrase teks hadis.** Data hadis hanya
   masuk lewat `pipeline/`, bukan ditulis agen. Kalau kosong → `NULL` atau
   "belum tersedia".
2. **Jangan menampilkan derajat hadis tanpa nama penilai.**
3. **Jangan pakai `innerHTML` untuk konten data** (XSS).
4. **Jangan salin isi situs orang.** `dorar.net` (robots 403), `shamela.ws`
   (404), `alminasa.ai` (karya berbayar) **tidak memberi izin terbuka**.
   Sumber yang boleh: `fawazahmed0/hadith-api`, `OpenITI`, `api.sunnah.com`
   (butuh kunci).
5. **Jangan menghapus/menimpa `raw_json`** — itu satu-satunya salinan teks asli.
6. **Setiap data baru wajib dicatat asal-usulnya** di tabel `log`.

Dan dari instruksi pemilik proyek sebelumnya:
- Jangan menampilkan nomor sebagai "nomor standar" — penomoran kita beda sistem.
- `al-Muḥaddithūn` (31.516 baris) **bukan nama orang** → ditampilkan sebagai
  **"Nama penilai tidak tercatat pada dataset ini"**, **bukan** "Konsensus
  Ulama" (itu klaim tanpa dasar).
- Jangan hidupkan kembali URL palsu.
- Jangan pakai "confidence score" AI sebagai pengganti verifikasi sumber.

---

## 5. YANG INGIN SAYA TANYAKAN

### A. Struktur & alur

1. **Apakah pembagian 2 blok (Sumber / Jalur) sudah benar?** Atau software
   rujukan membagi dengan cara lain yang lebih baik?
2. **Bagaimana Maktabah Syamilah, Jami' al-Khadim, alminasa, Shamela, dan Dorar
   menyusun fitur takhrijnya?** — urutan bagiannya seperti apa? Apa yang
   ditampilkan lebih dulu?
3. **Apa yang seharusnya dilihat peneliti hadis PERTAMA KALI** saat membuka
   hasil takhrij? Perawi? Kitab? Sanad? Derajat?

### B. Sanad

4. Karena sanad kita **hanya satu rantai per hadis** (dan ujungnya selalu satu
   mushannif), **bagaimana cara menyajikannya dengan jujur?** Saya berencana
   melabelinya *"Sanad tersedia dalam korpus ini"* tanpa menyebut kitabnya.
   Apakah itu tepat?

### C. Bab

5. Karena bab hanya 53,9% dan tidak merata antar kitab, apakah lebih baik:
   (a) tetap tampilkan dengan tanda "belum tersedia", atau
   (b) sembunyikan barisnya bila kosong?

### D. Yang belum ada

6. Untuk **varian matan** (membandingkan lafaz antar riwayat) — belum ada
   tabelnya. Struktur data seperti apa yang Anda sarankan?
7. Untuk **Jarh wa Ta'dil** per ulama — juga belum ada. Tabel seperti apa?
8. Untuk **riwayat takhrij eksternal** (menyebut kitab di luar korpus) — tabel
   `takhrij_eksternal` ada tapi **0 baris**. Apa yang perlu diisi?

### E. Penilaian

9. Dengan 31.516 baris memakai label bukan-nama, bagaimana sebaiknya bagian
   penilaian disusun agar tetap jujur dan berguna?

---

## 6. YANG SAYA MINTA DARI ANDA

**Tolong jawab dengan urutan:** AUDIT → RANCANGAN → ALASAN.

Dan mohon:

1. **Jangan mengarang data.** Kalau butuh angka yang tidak ada di dokumen ini,
   **tanyakan**.
2. **Kalau usulan Anda bertentangan dengan aturan di bagian 4, bilang** — jangan
   diam-diam menyarankan sesuatu yang melanggarnya.
3. **Kalau menurut Anda susunan saya salah, katakan terus terang.** Saya sudah
   beberapa kali keliru menyimpulkan hal tentang data ini, dan setiap kali
   kekeliruan itu ketahuan **hanya karena ada yang memeriksa**.
4. **Sebutkan mana yang Anda TAHU** (dari cara kerja software rujukan) dan
   **mana yang Anda SARANKAN** (pertimbangan pribadi). Jangan campur.

---

## 7. CATATAN JUJUR

- Saya **belum pernah memakai** Maktabah Syamilah, Jami' al-Khadim, atau
  alminasa secara langsung. Yang saya tahu tentang mereka berasal dari deskripsi
  pihak lain — jadi **saya tidak bisa menilai sendiri apakah rancangan saya
  menyerupai mereka**. Itulah sebabnya saya bertanya.
- Saya **hanya bisa menguji lewat Chromium headless**. Perilaku di perangkat
  nyata dan penilaian rasa oleh manusia tetap harus dari pemilik proyek.
- **Bagian yang paling saya butuhkan adalah yang barangkali paling tidak enak
  dibaca**: kalau arah rancangan saya salah, itu yang paling berguna untuk saya
  ketahui sekarang.
