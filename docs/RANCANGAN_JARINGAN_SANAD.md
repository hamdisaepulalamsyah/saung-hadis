# Rancangan: Jaringan Sanad (Isnād Bundle)

> **Status:** RANCANGAN — belum ada kode yang ditulis.
> **Tujuan:** menyajikan beberapa jalur sanad sekaligus, sehingga **titik temu**
> antar-jalur terlihat — seperti pada Jami' al-Khadim al-Haramain.
> **Prasyarat:** sudah terpenuhi (lihat §1).

---

## 0. Istilah yang Dipakai

Istilah diambil dari literatur studi hadis (**G.H.A. Juynboll**, distandarkan
**Little 2022**), lalu diterjemahkan agar mudah dipahami pengguna Indonesia.

| Istilah asli | Dipakai di aplikasi | Makna |
| --- | --- | --- |
| **Isnād bundle** | **Jaringan Sanad** | Kumpulan sanad yang **saling berpotongan** |
| **Common Link (CL)** | **Titik Temu** | Perawi tempat **≥3 jalur** bertemu |
| **Partial Common Link (PCL)** | **Titik Temu Cabang** | Perawi tempat **2 jalur** bertemu |
| **Single Strand (SS)** | **Jalur Tunggal** | Rantai yang tidak bercabang |
| **Spider** | **Jaring Semu** | Titik temu yang **belum tentu asli** — ditandai, tidak diputuskan |
| **Mutāba'ah** | **Mutāba'ah** | Penguat dari **sahabat yang sama** |
| **Syāhid** | **Syāhid** | Penguat dari **sahabat berbeda** |
| **Turuq** (طُرُق) | **Turuq / Jalur** | Jamak dari *ṭarīq* = jalur periwayatan |

> ⚠️ **Prinsip utama:** sistem **menampilkan**, bukan **menilai**.
> Kita tidak menulis "hadis ini sahih karena banyak jalurnya".
> Derajat tetap milik ulama yang tercatat (`nama_penilai`).

---

## 1. Kesiapan Data (terverifikasi di `data/saung_master.db`)

| Bahan | Jumlah | Status |
| --- | --- | --- |
| Tabel `sanad` | 253.673 baris | ✅ 100% hadis punya sanad |
| Kolom `urutan`, `peran`, `status_kanonik` | — | ✅ lengkap, bisa diurutkan |
| Tabel `rawi` | 26.002 | ✅ ada `nama_translit` + `nama_ar` |
| `PARALLEL_INDEX` (web) | 26.918 entri | ✅ 69% korpus |
| Hadis dengan ≥2 jalur | **8.881** | ✅ |
| Hadis dengan ≥3 jalur | **5.361** | ✅ |
| Hadis dengan ≥5 jalur | **2.425** | ✅ |

### Contoh nyata: hadis **#3724** — 41 jalur paralel

Sanad utamanya (dari DB, urut):

```
0. al-Rasūl Muḥammad ﷺ             Muballigh al-Wahy   ma'shum
1. ʻAbd Allāh ibn ʻAbbās           Sahabat             sahabat
2. Ubaidullah bin Abdullah         Tabi'in             tsiqah
3. Sufyan ats-Tsauri               Tabi'in             tsiqah
4. Al-Harits bin Miskin            Tabi'ut Tabi'in     tsiqah
5. Ali bin Hujr                    Guru Mushannif      tsiqah
```

Kitab mukhrijnya: **Bukhārī No. 6, Muslim No. 1, Tirmidhī No. 25,
an-Nasā'ī No. 3757**.

### Uji hitung titik temu — **BERHASIL**

Dari hadis #3724 + 8 pembandingnya, rawi yang muncul di banyak jalur:

| Rawi | Muncul di | Tafsir |
| --- | --- | --- |
| al-Rasūl Muḥammad ﷺ | 9 jalur | Titik temu tertinggi (selalu) |
| **Malik bin Anas** | **3 jalur** | 🎯 **Titik Temu sesungguhnya** |
| **Qutaibah** | **2 jalur** | Titik Temu Cabang |
| Abdullah bin Yusuf | 3 jalur | Titik Temu Cabang |
| 'Ali bin Hujr | 2 jalur | Titik Temu Cabang |

> **Kesimpulan:** titik temu **bisa dihitung** dari data yang sudah ada,
> dan hasilnya **masuk akal secara kaidah**. Tidak perlu data baru.

---

## 2. Algoritma Titik Temu (sederhana, dapat dijelaskan)

Bukan pencocokan pintar — sekadar **berhitung perawi yang berulang**.

```
MASUKAN : id hadis utama
1. Kumpulkan jalur = [hadis utama] + hasil findParallelRiwayat(h)
   (batasi maksimum 12 jalur agar terbaca & ringan)
2. Untuk setiap jalur, ambil sanad (urutan + rawi)
3. Bangun peta: rawi_id -> daftar jalur yang memuatnya
4. Hitung:
      jumlahJalur >= 3  ->  TITIK TEMU
      jumlahJalur == 2  ->  TITIK TEMU CABANG
      jumlahJalur == 1  ->  jalur tunggal (tidak ditandai)
5. Buang al-Rasūl ﷺ dari penandaan
   (beliau selalu di semua jalur; menandainya tidak memberi informasi)
6. Titik temu TERDEKAT ke mushannif (urutan terbesar) = yang paling menonjol
```

**Batas kejujuran yang wajib dipatuhi:**

- Sistem **tidak** menentukan titik temu itu asli atau palsu. Bila
  ragu, tampilkan sebagai **"Titik temu (perlu ditinjau)"**, bukan diputuskan.
- Bila jumlah jalur hanya 2, **jangan** tampilkan pohon — tidak ada
  percabangan untuk dilihat. Cukup tabel.
- Wajib ada catatan cakupan: *"digambar dari N jalur yang telah terdata"*.

---

## 3. Struktur Data untuk Menggambar

Bentuk yang disiapkan sebelum digambar (contoh, bukan kode final):

```js
{
  jalur: [
    { id: 3724, kitab: "Ṣaḥīḥ al-Bukhārī", no: "6",  chain: "utama" },
    { id: 5554, kitab: "Ṣaḥīḥ Muslim",     no: "1",  chain: "mutabaah" },
    { id: 7268, kitab: "Jāmi‘ at-Tirmidhī",no: "25", chain: "syahid" },
    ...
  ],
  simpul: [                       // digabung per rawi
    { rawi_id: 12,  nama: "ʻAbd Allāh ibn ʻAbbās", tingkat: 1, jalur: [0,1,2] },
    { rawi_id: 340, nama: "Ubaidullah bin Abdullah",tingkat: 2, jalur: [0,1] },
    { rawi_id: 77,  nama: "Sufyan ats-Tsauri",      tingkat: 3, jalur: [0] },
    ...
  ],
  titikTemu: [
    { rawi_id: 501, nama: "Malik bin Anas", jalur: 3, jenis: "utama" },
    { rawi_id: 902, nama: "Qutaibah",       jalur: 2, jenis: "cabang" },
  ],
  kitab: [                        // ujung bawah setiap jalur
    { kode: "bukhari", nama: "Ṣaḥīḥ al-Bukhārī", no: "6" },
    { kode: "muslim",  nama: "Ṣaḥīḥ Muslim",     no: "1" },
  ]
}
```

**Prinsip bentuk data:** satu rawi = satu simpul, walau muncul di banyak
jalur. Itulah yang membuat **titik temu terlihat** — bukan digambar
berulang di setiap jalur.

---

## 4. Wireframe (rancangan tata letak)

### 4.1 Prinsip tata letak — **bertingkat, bukan acak**

Setiap **tingkat = satu generasi perawi** (kolom/baris tetap).
Simpul tidak diletakkan bebas; posisinya ditentukan tingkatnya.
Ini yang membedakan **"terencana"** dari **"acak-acakan"**.

Arah pembacaan: **atas → bawah** (Nabi di atas, kitab di bawah) — sesuai
kebiasaan kitab takhrij.

### 4.2 Tampilan desktop

```
┌────────────────────────────────────────────────────────────────┐
│  JARINGAN SANAD · Hadis #3724                                  │
│  41 jalur terdata · 4 kitab · ⚠ dianalisis dari 26.918 hadis   │
├────────────────────────────────────────────────────────────────┤
│  [◉ Semua jalur]  [○ Hanya jalur bercabang]  [☐ Tandai tunggal]│
├────────────────────────────────────────────────────────────────┤
│                                                                │
│                    ┌──────────────────┐                        │
│                    │ al-Rasūl ﷺ       │   ← tingkat 0          │
│                    └────────┬─────────┘                        │
│                             │                                  │
│                    ┌────────┴─────────┐                        │
│                    │ ʻAbd Allāh ʻAbbās│   ← tingkat 1          │
│                    └────────┬─────────┘                        │
│                             │                                  │
│           ┌─────────────────┴─────────────────┐                │
│           │                                   │                │
│    ┌──────┴──────┐                     ┌──────┴──────┐         │
│    │ Ubaidullah  │                     │ Lain (jalur │         │
│    └──────┬──────┘                     │   syāhid)   │         │
│           │                            └──────┬──────┘         │
│           │                                   │                │
│  ═════════◉════════════════════════════════════│   ← TITIK TEMU  │
│           │            MALIK BIN ANAS          │      (emas,    │
│           │            (3 jalur bertemu)       │       tebal)   │
│           │                                   │                │
│     ┌─────┴─────┬──────────┐                  │                │
│     │           │          │                  │                │
│  ┌──┴──┐    ┌───┴──┐   ┌───┴──┐          ┌────┴───┐            │
│  │Bukhā│    │Muslim│   │Tirmidh│          │ an-Nasā│            │
│  │  rī │    │      │   │   ī  │          │   'ī   │            │
│  │No.6 │    │No.1  │   │No.25 │          │ No.3757│            │
│  └─────┘    └──────┘   └──────┘          └────────┘            │
│                                                                │
│  ── legenda ─────────────────────────────────────────────────  │
│  ◉ Titik Temu    ○ Titik Temu Cabang    ╌╌ Jalur Tunggal       │
│  ▬▬ Mutāba'ah (sahabat sama)   ═══ Syāhid (sahabat beda)       │
└────────────────────────────────────────────────────────────────┘
```

### 4.3 Tampilan mobile — **bukan diperkecil, tapi diubah bentuknya**

Pohon penuh **tidak terbaca** di layar 390px. Solusinya: **satu jalur
per kartu**, ditumpuk, dengan **penanda titik temu** di antara kartu.

```
┌──────────────────────────┐
│ Jaringan Sanad · #3724   │
│ 41 jalur · 4 kitab       │
│ ⚠ dari 26.918 hadis      │
├──────────────────────────┤
│ [Semua] [Bercabang] [▾]  │
├──────────────────────────┤
│ ═══◉ MALIK BIN ANAS ═══  │  ← titik temu ditonjolkan
│     3 jalur bertemu      │
├──────────────────────────┤
│ ⌄ Jalur 1 · Mutāba'ah    │
│   Ṣaḥīḥ al-Bukhārī No.6  │
│   ﷺ → Ibnu ʻAbbās → …    │
│   [Lihat] [Banding]      │
├──────────────────────────┤
│ ⌄ Jalur 2 · Mutāba'ah    │
│   Ṣaḥīḥ Muslim No.1      │
│   ﷺ → Ibnu ʻAbbās → …    │
│   [Lihat] [Banding]      │
├──────────────────────────┤
│ ⌄ Jalur 3 · Syāhid       │
│   Jāmi‘ at-Tirmidhī No.25│
│   ﷺ → Sahabat lain → …   │
└──────────────────────────┘
```

**Alasan:** di HP, **daftar bertumpuk lebih terbaca** daripada pohon sempit.
Pengguna tetap melihat titik temunya (kartu emas di atas) dan tetap bisa
membedakan Mutāba'ah vs Syāhid.

### 4.4 Aturan visual (supaya tidak acak-acakan)

| Elemen | Aturan |
| --- | --- |
| **Titik Temu** | Lingkaran **emas** + garis **tebal** — **satu** penekanan, paling mencolok |
| **Titik Temu Cabang** | Lingkaran kecil, aksen lebih muda |
| **Jalur Tunggal** | Garis putus-putus, **hanya bila** sakelar dinyalakan |
| **Mutāba'ah** | Garis lurus, warna hijau lembut |
| **Syāhid** | Garis lurus, warna berbeda (biru lembut) |
| **Kitab** | Label teks di ujung, **warna kitab** yang sudah dipakai di aplikasi |
| **Hover simpul** | Jalur itu **menyala**, sisanya **meredup** (memfokuskan perhatian) |
| **Klik simpul** | Panel samping: nama, peran, status, bio rawi |
| **Warna** | **Hanya token `tokens.css`** — tidak ada warna baru |
| **Animasi** | Hanya `opacity`/`stroke-dashoffset`. **Hormati `prefers-reduced-motion`** |

**Yang sengaja dihindari** (melanggar Konstitusi Anti-AI-Slop):
gradien dekoratif · kaca/blur berlebih · cahaya neon · simpul mengambang
tanpa makna · ikon acak per simpul.

---

## 5. Rencana Bertahap

Setiap tahap **bisa dipakai** — bukan setengah jadi.

| Tahap | Isi | Risiko | Bisa diuji? |
| --- | --- | --- | --- |
| **A** | Fungsi `bangunJaringanSanad(h)` → struktur data (§3). **Belum digambar.** Diverifikasi lewat Node. | 🟢 rendah | ✅ lewat log |
| **B** | Tampilan **daftar bertumpuk** (mobile dulu) + penanda titik temu | 🟢 rendah | ✅ di HP |
| **C** | Versi **pohon SVG** untuk desktop | 🟡 sedang | ✅ di desktop |
| **D** | Interaksi: klik simpul → panel rawi; hover → sorot jalur | 🟡 sedang | ✅ |
| **E** | Sakelar: hanya bercabang / tandai jalur tunggal | 🟢 rendah | ✅ |

**Usulan saya mulai dari A → B.** Alasan: tahap A bisa **diverifikasi
tanpa browser** (saya hanya punya kode statis), dan tahap B sudah
**berguna penuh di HP** — perangkat utama pengguna.

---

## 6. Yang TIDAK Akan Dilakukan

| Larangan | Alasan |
| --- | --- |
| Menyimpulkan derajat dari jumlah jalur | Menyalahi kaidah & aturan proyek #2 |
| Memutuskan titik temu itu asli/palsu | Itu wewenang muhaddits. Kita hanya menandai |
| Menggambar jalur palsu agar "terlihat penuh" | Mengarang data |
| Menambah pustaka graf (d3, vis.js) | Melanggar aturan #5 (tanpa framework) |
| Menyembunyikan keterbatasan cakupan | Menyesatkan pengguna |
| Menggambar bila jalur hanya 2 | Tidak ada percabangan untuk dilihat — cukup tabel |

---

## 7. Pertanyaan untuk Pemilik Proyek

1. **Tahap mana dulu** — A→B (daftar bertumpuk, mobile) atau langsung C (pohon SVG)?
2. **Batas jumlah jalur** yang digambar: 12 sudah cukup, atau mau lebih?
3. Untuk **titik temu yang meragukan**, lebih suka:
   (a) tetap digambar dengan label "perlu ditinjau", atau (b) disembunyikan?
4. Apakah **nama istilah** di §0 sudah cocok, atau ada yang mau diubah?
