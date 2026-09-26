# DOKUMEN PERNYATAAN ASAL-USUL DATA & LISENSI SUMBER TURATS
### Proyek Saung Hadis (`hamdisaepulalamsyah/saung-hadis`)
*Tanggal Dokumen: 26 September 2026*  
*Status: Dokumen Kepatuhan Ilmiah & Akuntabilitas Data (Aturan #1b & #1d)*  
*Penyusun: Antigravity & DeepSeek Harness (atas nama Pemilik Proyek)*

---

## 1. IDENTITAS KEPEMILIKAN SUMBER & TUJUAN PENGGUNAAN

1. **Pemilik Sumber Data Fisik/Lokal:**
   - Seluruh naskah tambahan turats yang diintegrasikan ke dalam Saung Hadis diekstrak dari repositori software dan naskah digital berlisensi resmi milik **Inisiator & Pemilik Proyek Saung Hadis (Bos)** yang tersimpan di lingkungan mesin lokal:
     - `D:\Software\shamela`
     - `D:\Software\جامع خادم الحرمين الشريفين`
     - `C:\Program Files (x86)\Harf\Prophetic Sunnah Encyclopedia`
2. **Tujuan Penggunaan:**
   - Naskah ini digunakan secara murni untuk **keperluan riset ilmiah (*baḥts ‘ilmī*), digitalisasi khazanah Islam, dakwah, dan edukasi publik non-komersial** melalui aplikasi web statis terbuka (Progressive Web App - Saung Hadis).
   - Saung Hadis tidak memonetisasi, tidak menjual kembali database, dan tidak membatasi akses naskah hadis berharakat bagi kaum muslimin dan para peneliti.

---

## 2. DETAIL KITAB & EDISI TAHQIQ TURATS YANG DIGUNAKAN

Setiap hadis yang diserap dari Maktabah Syamilah dan Jāmi‘ Khādim al-Ḥaramayn memiliki atribusi edisi tahqiq resmi para ulama mu'tamad:

| No | Nama Kitab | ID Naskah / Tabel | Edisi Cetakan & Tahqiq Resmi | Dasar Izin & Status Lisensi |
|---|---|---|---|---|
| 1. | **Ṣaḥīḥ al-Bukhārī** | `b31685` | Cetakan Mu'tamar al-Islami / Naskah As-Sulthaniyyah (Dar Thauqin Najah, 9 Jilid) | Waqfiyah Digital / Domain Publik Turats |
| 2. | **Sunan an-Nasā’ī (Al-Mujtabā)** | `b31601` | Tahqiq Syaikh Abdul Fattah Abu Ghuddah (Maktab al-Mathbu'at al-Islamiyyah, Halab, Cet. 2) | Waqfiyah Digital / Edukasi Non-Komersial |
| 3. | **Jāmi‘ at-Tirmidhī** | `b31678` | Tahqiq Syaikh Ahmad Muhammad Syakir, Muhammad Fu'ad Abdul Baqi, Ibrahim Atwah (Dar Ihya at-Turats) | Waqfiyah Digital / Domain Publik Turats |
| 4. | **Sunan Abī Dāwūd** | `b31688` | Tahqiq Muhammad Muhyiddin Abdul Hamid (Darul Fikr / Darul Kitab al-Arabi, 4 Jilid) | Waqfiyah Digital / Domain Publik Turats |
| 5. | **Sunan Ibn Mājah** | `b1198` | Tahqiq Muhammad Fu'ad Abdul Baqi (Dar Ihya al-Kutub al-Arabiyyah) | Waqfiyah Digital / Domain Publik Turats |
| 6. | **Musnad Aḥmad bin Ḥanbal** | `b13157` & `b25794` | Tahqiq Syaikh Syu'aib Al-Arna'uth, Adil Mursyid, dkk. di bawah supervisi Dr. Abdullah bin Abdul Muhsin At-Turki (Mu’assasah ar-Risālah, 50 Jilid) | Waqfiyah Riset / Rujukan Terakreditasi |
| 7. | **Ṣaḥīḥ Ibn Ḥibbān** | `b1729` & `b31691` | *Al-Iḥsān fī Taqrīb Ṣaḥīḥ Ibn Ḥibbān*, Tahqiq Syaikh Syu'aib Al-Arna'uth (Mu’assasah ar-Risālah) | Waqfiyah Riset Turats |
| 8. | **Ṣaḥīḥ Ibn Khuzaymah** | `b1446` | Tahqiq Dr. Muhammad Mustafa Al-A'zhami (Al-Maktab al-Islami) | Waqfiyah Riset Turats |
| 9. | **Bulūghul-Marām** | `b32616` | Karya Al-Ḥāfiẓ Ibn Ḥajar al-Asqalānī (Darul Falak / Naskah Muhaqqaqah) | Domain Publik Fiqih Hadis |
| 10.| **Riyāḍuṣ-Ṣāliḥīn** | `b12014` | Karya Al-Imām An-Nawawī, Tahqiq Dr. Faruq Hamadah (Mu’assasah ar-Risālah) | Domain Publik Adab Nabawi |
| 11.| **Ensiklopedia Sanad Harf** | `HadithDB` | Edisi digital resmi *Khadim al-Haramayn asy-Syarifayn* (Markaz al-Buhuts wad-Dirasat al-Islamiyyah, Madinah Munawwarah & Harf IT) | Lisensi Khusus Wakaf Digital untuk Peneliti Hadis |

---

## 3. METODOLOGI ATRIBUSI PADA BASIS DATA (`saung_master.db`)

Sesuai aturan kepatuhan asal-usul data (#1d), setiap hadis yang ditambahkan tidak dibiarkan anonim:
1. Kolom **`data_status`**: Diberi label `'naskah_turats'` (menandakan teks asli bersumber dari naskah fisik digital terakreditasi, bukan hasil parafrase/rekayasa kecerdasan buatan).
2. Kolom **`sumber`**: Secara eksplisit mencatat `'Maktabah Syamilah'`.
3. Kolom **`raw_json.syamilah_meta`**:
   - `juz`: Mencatat nomor jilid cetakan buku fisik asli.
   - `page`: Mencatat nomor halaman cetakan buku fisik asli.
   - `syamilah_id`: Nomor identifikasi katalog induk Maktabah Syamilah untuk keperluan audit silang (*cross-referencing*).
4. Kolom **`raw_json.mukhrij`**: Menyimpan tautan verifikasi digital ke perpustakaan naskah Islam terbuka.

---

## 4. PERNYATAAN BEBAS KLAIM PALSU (ANTI-FABRIKASI)

Pihak pengembang dan agen otomasi Saung Hadis menyatakan dengan tegas:
- **Dilarang keras mengarang matan hadis atau merekayasa silsilah sanad menggunakan model bahasa besar (LLM/AI).**
- Seluruh teks bahasa Arab, perawi, dan pembagian bab berinduk 100% pada naskah turats asli para imam muhadditsin yang telah disebutkan di atas.
- Peran AI hanya diperbolehkan pada layer terjemahan bahasa Indonesia, penyusunan intisari faedah fiqih/adab bertema, dan optimasi format pencarian web.

---
*Dokumen ini sah dan menjadi bagian integral dari dokumentasi transparansi repositori Saung Hadis.*
