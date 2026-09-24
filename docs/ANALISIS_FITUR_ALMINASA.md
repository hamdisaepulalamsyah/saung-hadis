# Analisis Fitur alminasa.ai — dan Peta Jalan Saung Hadis

> **Status:** ANALISIS — belum ada kode yang ditulis.
> **Sumber:** `alminasa.ai` (halaman `/about`, `/ai`, `/narrators`, `/references`),
> `shamela.ws`. `dorar.net` **tidak dapat diakses** (diblokir Cloudflare, HTTP 403),
> jadi penilaian dorar di sini **tidak ada** — bukan diabaikan, hanya tidak tersedia.
>
> **Batas kejujuran:** alminasa.ai adalah aplikasi berbasis JS. Yang dapat dibaca
> adalah HTML awal + daftar asetnya. Isi pohon takhrij mereka **tidak dapat dilihat**
> dari sini, jadi bagian visual disimpulkan dari nama berkas & deskripsi resmi —
> bukan dari melihat layarnya.

---

## 1. Fitur Resmi alminasa.ai (kutipan langsung)

Dari halaman **من نحن** mereka:

> «المنصة الحديثية ... تهدف إلى خدمة الحديث النبوي **دراية ورواية** ...
> بداية من تيسير البحث عن الأحاديث النبوية **بنصوصها ومعانيها**،
> مرورًا بـ**تشجير طرق الحديث المتعددة**، وصولًا إلى عرض هذه المعلومات
> بطريقة عصرية منظمة»

Terjemah: platform hadis yang melayani hadis secara **dirāyah** (pemahaman)
dan **riwāyah** (periwayatan); mulai dari pencarian **teks & makna**,
lalu **TASYJĪR al-ṭuruq al-muta'addidah** (pohon jalur-jalur hadis yang beragam),
hingga penyajian modern dan tertata.

### Daftar fitur (dengan nama berkas asetnya)

| # | Arab | Berkas aset | Arti |
| --- | --- | --- | --- |
| 1 | البحث التفاعلي المركب | `about_search.png` | Pencarian interaktif **majemuk** (filter bertingkat) |
| 2 | البحث الدلالي باستخدام الذكاء الإصطناعي | `about_ai_search.png` | Pencarian **semantik** berbasis AI |
| 3 | **جمع الطرق وتشجيرها ومقارنتها** | `about_tree.png` | **Kumpulkan jalur → TASYJĪR → bandingkan** |
| 4 | عرض التلاميذ والمشايخ ومروياتهم | `about_muslims.png` | Tampilkan **murid, syekh, dan riwayat** mereka |
| 5 | شروح وعلل وأحكام جميع طرق الحديث | `about_book_roads.png` | **Syarah, 'illat, hukum** untuk **semua jalur** |
| 6 | تصفح الطبعات المختلفة | `about_book_narrators.png` | Telusuri **berbagai edisi cetakan** |
| 7 | البحث في سلسلة الرواة | `about_search_narrators.png` | Cari **di dalam rantai perawi** |

### ISTILAH YANG DICARI: **تَشْجِير (TASYJĪR)**

Akar kata **شَجَرَة** = pohon. **Tasyjīr al-ṭuruq** = **pencabangan jalur-jalur**.

Inilah istilah yang dipakai platform hadis modern untuk "pohon sanad jamak".
**Jauh lebih tepat** daripada istilah akademisi Barat (*isnād bundle*) karena:
- berasal dari khazanah ilmu hadis sendiri,
- dipakai oleh platform rujukan saat ini,
- langsung dipahami penuntut ilmu.

> **Keputusan penamaan:** fitur kita sebaiknya bernama
> **«Takhrij & Tasyjīr al-Ṭuruq»** (تَخْرِيج وَتَشْجِير الطُّرُق)
> — dengan keterangan Indonesia **"Pohon Jalur Riwayat"**.

---

## 2. Pelajaran dari shamela.ws

Shamela **bukan** platform hadis — ia perpustakaan. Tapi justru di situ pelajarannya:

```
±7 juta halaman · 8.000 kitab · 3.000 penulis · 40 kategori
```

Yang kuat dari Shamela **bukan fitur pintar**, melainkan:
1. **KELENGKAPAN** — 8.000 kitab, bukan 9.
2. **KATALOG RAPI** per kitab: penulis, tahun wafat, muḥaqqiq, penerbit,
   cetakan, jumlah jilid, dan penanda **«ترقيم موافق للمطبوع»**
   (penomoran halaman sesuai cetakan asli).
3. **NAVIGASI JELAS**: kategori → kitab → penulis.

> **Pelajaran:** nilai sebuah perpustakaan digital terletak pada
> **metadata yang jujur dan penomoran yang dapat dilacak ke cetakan asli** —
> bukan pada animasi atau efek visual.

---

## 3. Kesiapan Data Kita untuk Tiap Fitur

Diperiksa langsung dari `data/saung_master.db` (452 MB).

| # | Fitur | Bahan yang kita punya | Siap? |
| --- | --- | --- | --- |
| 3 | **Tasyjīr (pohon jalur)** | `sanad` **253.673** baris / **38.932** hadis (100%); `rawi` **26.002** | ✅ **SIAP — ini yang utama** |
| 4 | **Murid & syekh** | Dapat **dihitung** dari urutan `sanad` | ✅ **SIAP** (sudah diuji) |
| 7 | **Cari dalam rantai perawi** | `rawi_index_compact.js` 3,3 MB, 26.002 rawi | ✅ SIAP |
| 1 | **Pencarian majemuk** | Kolom filter ada; cakupan takhrij 69% | 🟡 sebagian |
| 5 | **Syarah & 'illat semua jalur** | `syarah` **3 baris**; `faidah` 48.592; `grading` 153.473 | 🔴 **belum** (syarah kosong) |
| 2 | **Pencarian makna (AI)** | Tidak ada embedding. FTS kata kunci ada | 🔴 **belum** |
| 6 | **Berbagai cetakan/edisi** | Tidak ada di data kita | 🔴 **belum** |

### Uji nyata — fitur #4 (murid & syekh) **berhasil**

Dihitung dari urutan sanad: rawi pada urutan *i* adalah **murid** dari rawi pada
urutan *i−1* dalam sanad yang sama.

Hasil untuk **Sufyān ats-Tsaurī** (1.776 hadis):

| GURU-nya | Jml | | MURID-nya | Jml |
| --- | --- | --- | --- | --- |
| Amru | 118 | | Ali bin Abdullah | 163 |
| Manshur | 96 | | Wakīʿ bin al-Jarrāḥ | 121 |
| **al-Aʿmasy** | 85 | | Ibnu Abu Umar | 81 |
| Abu Ishaq | 57 | | **Qutaibah** | 78 |

> **Hasilnya benar secara ilmu hadis**: al-Aʿmasy dan ʿAmr bin Dīnār memang
> guru Sufyān ats-Tsaurī; Wakīʿ bin al-Jarrāḥ dan Qutaibah memang muridnya.
> **Artinya fitur ini bisa dibangun tanpa data baru.**

---

## 4. Diagnosis: mengapa hasil kita «kurang sesuai harapan»

Perbandingan langsung untuk **fitur yang sama** (tasyjīr):

| | alminasa.ai | Saung Hadis (v158) |
| --- | --- | --- |
| Cara menyajikan | **Pohon bercabang** (تَشْجِير) | **Daftar teks** berurutan |
| Jalur bercabang | **tergambar** | harus dibaca lalu dibayangkan |
| Titik temu | **terlihat visual** | ditulis sebagai label teks |
| Kesimpulan pengguna | *"jalur ini bertemu di sini"* | *"ada tulisan 3 jalur"* |

**Akar masalah:** kita mengerjakan **pengumpulan** jalur (جمع الطرق) tetapi
**belum** mengerjakan **pencabangannya** (تشجيرها) — padahal justru bagian keduanya
yang membuat fitur ini bernilai. Nama fitur mereka pun menyebut tiga hal
berurutan: *جمعها* → *تشجيرها* → *مقارنتها*.

---

## 5. Peta Jalan yang Diusulkan

Ditata menurut **dampak terhadap pengguna** dan **kesiapan data**.

### Prioritas 1 — TASYJĪR yang sesungguhnya

Ini inti masalahnya. Mengganti penyajian "daftar titik temu" menjadi **pohon
bertingkat** yang benar-benar terlihat bercabang dan bertemu.

**Bentuk yang diusulkan:**

```
                    al-Rasūl ﷺ
                         │
                 ʻAbd Allāh ʻAbbās          ← sahabat (rawi awal)
                         │
          ┌──────────────┼──────────────┐
        Ubaidullāh     Sufyān        (jalur lain)
          │              │
   ═══════◉══════════════◉══════════════   ← TITIK TEMU (digambar, bukan ditulis)
        al-Aʿmasy        Mālik
          │              │
   ┌──────┴───┬──────────┴──────┐
 Bukhārī   Muslim   Tirmidhī   Nasā'ī      ← mushannif (ujung bawah)
```

**Aturan yang harus dipatuhi:**
- Satu tingkat = satu generasi perawi (**posisi tetap, bukan acak**).
- Titik temu = simpul yang **dilalui banyak garis** — terlihat, bukan diberi label.
- **Hanya token `tokens.css`**; tanpa pustaka graf (aturan #5).
- Bila jalur hanya 2 → tidak perlu pohon (tidak ada percabangan).
- Batasi jumlah jalur yang digambar (mis. 8–12) agar tetap terbaca.
- Sediakan bentuk alternatif untuk layar sempit (daftar bertingkat per jalur).

**Data:** ✅ siap.

### Prioritas 2 — Murid & Syekh (fitur #4)

Per halaman perawi, tampilkan:
- **Syuyūkh** (guru) — dihitung dari rawi di atasnya
- **Talāmīdz** (murid) — dihitung dari rawi di bawahnya
- Jumlah hadis untuk tiap hubungan

**Data:** ✅ siap (sudah diuji, hasilnya akurat).

### Prioritas 3 — Pencarian dalam rantai perawi (fitur #7)

Mencari **rangkaian** perawi, bukan satu perawi. Mis. cari `Sufyān → Mālik`
untuk menemukan jalur yang memuat keduanya berurutan.

**Data:** ✅ siap.

### Prioritas 4 — Pencarian majemuk (fitur #1)

Filter bertingkat: kitab + derajat + sahabat + jumlah jalur.
**Ditunda** sampai cakupan takhrij cukup — filter di atas data 69% berisiko
menyembunyikan data yang sebenarnya ada.

### Belum dapat dikerjakan (tanpa data baru)

| Fitur | Syarat |
| --- | --- |
| Syarah & 'illat semua jalur (#5) | Naskah syarah — `syarah` baru 3 baris |
| Pencarian makna/AI (#2) | Embedding + model — butuh sumber daya besar |
| Berbagai cetakan (#6) | Metadata edisi cetak — tidak ada di korpus |

---

## 6. Yang TIDAK akan kita tiru

Hasil analisis juga menunjukkan hal yang **sengaja tidak diikuti**:

| Tidak diikuti | Alasan |
| --- | --- |
| Menyimpulkan derajat dari banyaknya jalur | Menyalahi kaidah & aturan proyek #2 |
| Memutuskan titik temu asli/palsu | Wewenang muhaddits, bukan sistem |
| Pencarian AI yang mengarang jawaban | Prinsip proyek: menampilkan, bukan mereka-reka |
| Mengejar kelengkapan 8.000 kitab | Di luar cakupan; fokus kita Kutubut Tis'ah + jalur |

---

## 7. Ringkasan Satu Halaman

| Pertanyaan | Jawaban |
| --- | --- |
| Istilah yang benar untuk pohon sanad jamak? | **تَشْجِير الطُّرُق — Tasyjīr al-Ṭuruq** |
| Fitur apa yang paling bernilai untuk ditiru? | **Tasyjīr** (pohon jalur) — fitur #3 mereka |
| Datanya siap? | ✅ `sanad` 253.673 baris untuk 38.932 hadis |
| Apa yang salah pada v158? | Menyajikan pohon sebagai **daftar teks** |
| Fitur mana lagi yang murah & siap? | **Murid & Syekh** (fitur #4) — sudah diuji akurat |
| Fitur mana yang belum mungkin? | Syarah (3 baris), AI semantik, berbagai cetakan |
