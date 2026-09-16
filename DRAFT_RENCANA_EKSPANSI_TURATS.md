# DRAFT RENCANA: EKSPANSI & PELENGKAPAN HADIS DARI SUMBER TURATS ASLI
> **Status:** Draft / Backlog Tertunda (Dikerjakan setelah fitur utama 100% beres)  
> **Prinsip Mutlak:** 100% Data Primer Turats Asli (DILARANG mengarang matan/sanad menggunakan AI)

---

## 1. Latar Belakang & Audit Dataset Saat Ini
Database saung_master.db Saung Hadis saat ini memuat **38.932 hadis**. 

Tingkat kelengkapan naskah:
* **Kutubus Sittah (6 Kitab Utama):**
  * Ṣaḥīḥ al-Bukhārī: **7.300** hadis (~96.5% lengkap terhadap standar Fu'ad Abdul Baqi)
  * Ṣaḥīḥ Muslim: **6.021** hadis (100% lengkap seluruh anak cabang jalur sanad)
  * Sunan an-Nasā’ī: **5.964** hadis (100% lengkap)
  * Sunan Abī Dāwūd: **4.934** hadis (~93.5% lengkap)
  * Jāmi‘ at-Tirmidhī: **4.275** hadis (100% lengkap)
  * Sunan Ibn Mājah: **4.538** hadis (100% lengkap)
* **Kitab Tambahan Kutubut Tis'ah:**
  * Muwaṭṭa’ Mālik: **1.587** hadis (99.5% naskah Yahya bin Yahya al-Laitsi)
  * Sunan ad-Dārimī: **2.950** hadis (100% cetakan Darul Hadits)
* **Kitab Masif yang Belum Lengkap:**
  * Musnad Aḥmad: Saat ini baru **4.307** hadis (dari total asli ± 27.647 hadis tahqiq Syu'aib al-Arna'uth)
  * Ṣaḥīḥ Ibn Ḥibbān: Saat ini baru **1** hadis uji coba (dari total asli 7.491 hadis)

---

## 2. Target Ekspansi di Masa Depan

### Fase A: Melengkapi Musnad Aḥmad
* **Target:** Menambah ~23.340 hadis sisa (nomor 4.308 s/d 27.647).
* **Urgensi:** Menjadikan Saung Hadis sebagai salah satu repositori Musnad Ahmad terlengkap dengan silsilah sanad interaktif di Indonesia.

### Fase B: Menambah Kitab Shahih Lapis Kedua
1. **Ṣaḥīḥ Ibn Ḥibbān** (*Al-Iḥsān fī Taqrīb Ṣaḥīḥ Ibn Ḥibbān*) — ± 7.491 hadis.
2. **Ṣaḥīḥ Ibn Khuzaymah** — ± 3.079 hadis.
3. **Al-Mustadrak ‘alā aṣ-Ṣaḥīḥayn (Al-Ḥākim)** — ± 8.803 hadis (sangat penting untuk hadis-hadis penguat/syawāhid).

### Fase C: Kitab Tematik Fiqih & Adab Populer
1. **Riyāḍuṣ-Ṣāliḥīn (Imam An-Nawawī)** — ± 1.896 hadis (adab & akhlak harian).
2. **Bulūghul-Marām (Al-Ḥāfiẓ Ibn Ḥajar)** — ± 1.596 hadis (dalil-dalil hukum fiqih 4 madzhab).

---

## 3. Sumber Data Primer (Otentik & Terakreditasi)

Data Arab asli, sanad, dan penomoran tidak boleh dibuat oleh AI, melainkan wajib diekstrak dari sumber primer berikut:
1. **Maktabah Syamilah (shamela.ws / shamela waqfiyah):**
   * Format naskah resmi sesuai cetakan fisik (jilid, halaman, nomor hadis).
2. **Dorar as-Saniyyah (dorar.net):**
   * Rujukan verifikasi takhrij dan penilaian derajat (*hukm*) ulama mu'tamad.
3. **Sunnah.com API / Open Hadith Corpora:**
   * Naskah digital terindeks dengan kode penomoran standar internasional (Darussalam, Fu'ad Abdul Baqi).

---

## 4. Rencana Arsitektur Pipeline Ingestion (ETL Script)

Skrip Python mandiri (pipeline/turats_importer.py):
1. **Extract:** Mengunduh/membaca dump naskah turats asli (JSON / SQLite / BOK Syamilah).
2. **Transform:** 
   * Normalisasi teks Arab (mempertahankan harakat atau rasm usmani asli).
   * Parsing nama perawi dalam rantai sanad (pemisah *'an*, *haddatsana*, *akhbarana*).
   * Pemetaan ID rawi ke tabel awi (26.002 biografi perawi yang sudah ada di Saung Hadis).
3. **Load:**
   * Insert ke tabel hadis (data_status: 'terverifikasi', sumber: 'Maktabah Syamilah / Sunnah.com').
   * Insert simpul silsilah ke tabel sanad dan tabel mukhrij.
4. **Peran AI (Opsional & Terpisah):**
   * AI hanya dipanggil bila pengguna secara spesifik meminta terjemahan bahasa Indonesia atau ekstraksi fawa'id fiqhiyyah untuk hadis tersebut. Teks Arab dan sanad tetap murni 100% turats asli.

---

## 5. Checklist Kesiapan Eksekusi
- [ ] Fitur utama web & dashboard 100% stabil (Saat ini sedang berjalan)
- [ ] Takhrij & visualisasi sanad web utama siap menangani dataset > 60.000 hadis
- [ ] Eksekusi impor naskah asli Musnad Ahmad
- [ ] Eksekusi impor naskah asli Shahih Ibnu Hibban
- [ ] Re-index SQLite & regenerasi chunk IndexedDB
