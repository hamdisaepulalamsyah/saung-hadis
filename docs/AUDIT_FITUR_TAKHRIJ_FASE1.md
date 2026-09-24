# AUDIT FITUR TAKHRIJ — Fase 1 (Audit & Arsitektur)

Sesuai `docs/AGENTS.md`: *"Kalau saya minta audit/periksa sesuatu → laporkan
temuan dulu sebagai daftar, jangan langsung ubah kode."*
Dokumen ini adalah **laporan temuan**, bukan usulan perubahan yang sudah
dikerjakan. Tidak ada kode yang diubah untuk menghasilkan laporan ini.

Angka di bawah **diukur langsung** dari `data/saung_master.db` (452 MB) dan
`app.js`. Naskah auditnya dihapus setelah dipakai supaya `data/` tetap bersih.

---

## RINGKASAN SATU KALIMAT

Data yang dibutuhkan fitur takhrij **sudah lengkap dan sudah ada** — yang belum
ada adalah **lapisan yang menyajikannya**. Beberapa di antaranya bahkan sudah
tersimpan di database tetapi **tidak pernah dipakai oleh web**.

Ini kabar baik: sebagian besar pekerjaan adalah **menampilkan yang sudah ada**,
bukan mengumpulkan data baru.

---

## A. PENCARIAN

| Yang diperiksa | Keadaan | Bukti |
| --- | --- | --- |
| Pencarian Arab berjalan? | **Ada** | `searchWorker.js` + `hadis_search_index_slim.js` |
| Harakat mengganggu? | **Tidak** — memang sengaja dibuang | Field `a` di indeks slim disimpan **tanpa harakat** |
| Pencarian sebagian teks? | **Ada** | Uji `uji-akurasi-pencarian.js` 9/9 lulus |
| Typo ringan ditoleransi? | **Ada, terbatas** | `saranEjaan.js`, uji 24/24 lulus |
| Sinonim / variasi lafaz? | **Belum jelas** | Belum ada pengujian khusus |
| Cari berdasarkan rawi? | **Ada** | Field `rawi_awal` 100% terisi |
| Cari berdasarkan kitab? | **BELUM** | Tidak ada field kitab di indeks pencarian |

**Catatan penting soal harakat:** harakat dibuang dari indeks pencarian untuk
pencarian — itu **benar** dan disengaja. Tetapi akibatnya hasil pencarian
tampil tanpa harakat, dan itu sudah ditangani dengan cara memuat harakat
belakangan untuk kartu yang terlihat saja.

---

## B. HASIL PENCARIAN (kartu hadis)

| Yang diperiksa | Keadaan |
| --- | --- |
| Teks hadis (matan) | **Ada** |
| Terjemahan | **Ada** (100%) |
| Sumber / kitab | **Ada** — dari tabel `mukhrij` |
| Bab | **Ada, sebagian** — 53,9% |
| Nomor hadis | **Ada** (100%) |
| Rawi | **Ada** |
| Sanad | **Ada** — 253.673 baris, 100% hadis punya sanad |
| Status / derajat | **Ada**, lengkap dengan nama penilai |
| Takhrij | **Ada** |
| Citation | **BELUM ADA** |

---

## C. DATABASE — kemampuan menyimpan

Tabel yang diminta oleh spesifikasi dan statusnya:

| Target | Nama di DB | Baris | Status |
| --- | --- | --- | --- |
| Hadith | `hadis` | 38.932 | ✅ ada |
| Narrator | `rawi` | 26.002 | ✅ ada |
| Chain | `sanad` | 253.673 | ✅ ada |
| ChainNode | `sanad` (+ `urutan`) | — | ✅ tergabung di tabel sanad |
| Book | `kitab` | 9 | ✅ ada |
| Chapter | `bab` | 19.821 | ✅ ada |
| Source | `mukhrij` | 41.878 | ✅ ada |
| Grading | `grading` | 153.473 | ✅ ada |
| Scholar | `ulama` | 25 | ✅ ada |
| HadithSource | `mukhrij` | — | ✅ tergabung |
| TakhrijReference | `takhrij` | 23.570 | ⚠️ **hanya hadis↔hadis internal** |
| TakhrijReference (eksternal) | `takhrij_eksternal` | **0** | ❌ **KOSONG** |
| Commentary | `syarah` | **3** | ❌ **hampir kosong** |
| HadithVariant | — | — | ❌ **belum ada tabelnya** |

**Jadi schema-nya pada dasarnya SUDAH MAMPU.** Tiga kekurangan:
1. `takhrij_eksternal` kosong — inilah yang bikin takhrij belum bisa
   menyebut kitab di luar korpus ini.
2. `syarah` cuma 3 baris.
3. Belum ada tabel khusus varian matan (`HadithVariant`).

---

## D. KELENGKAPAN KOLOM — yang paling menentukan

### `hadis` (38.932 baris)

| Kolom | Terisi | % |
| --- | --- | --- |
| `matan_ar` | 38.901 | 99,9% |
| `terjemah` | 38.932 | 100% |
| `rawi_awal` | 38.932 | 100% |
| `fawaid` | 38.932 | 100% |
| `raw_json` | 38.932 | 100% |
| `sumber` | 38.932 | 100% |

Dicek 200 sampel: `matan_ar` **200/200 benar-benar berisi huruf Arab** (bukan
teks Latin yang salah tempat).

### `mukhrij` — sumber + nomor hadis (41.878 baris)

| Kolom | Terisi | % |
| --- | --- | --- |
| `kitab_kode` | 41.877 | 100% |
| `kitab_nama` | 41.878 | 100% |
| `nomor` | 41.878 | **100%** |
| `url` | 41.878 | 100% |
| `bab` | 22.583 | **53,9%** |

**Setiap hadis punya sumber. Setiap sumber punya nomor hadis.**
Contoh nyata dari database:
```
hadis 1 → Ṣaḥīḥ al-Bukhārī, bab "Permulaan Wahyu", nomor 1
hadis 1 → Ṣaḥīḥ Muslim,      bab "Kitab Kepemimpinan", nomor 1907
```
Ini **persis** format yang diminta di bagian 9 spesifikasi
(`أخرجه البخاري (1) ومسلم (1907)`) — dan datanya sudah ada.

### `bab` (19.821 baris) — ini temuan yang paling berguna

Kolomnya: `kitab_kode, nomor, kitab_bab, bab, sumber`

Tabel ini memuat **DUA tingkat sekaligus**:
- `kitab_bab` = nama kitab di dalam koleksi, contoh: `91 - كتاب التعبير`
- `bab` = nama bab, contoh: `باب رؤيا الليل`

Artinya, **"kitab" dan "bab" yang diminta spesifikasi (bagian 8) sudah
tersedia di sini**, untuk 4 koleksi:

| Koleksi | Jumlah bab |
| --- | --- |
| `bukhari` | 7.116 |
| `an_nasai` | 5.757 |
| `tirmidhi` | 3.938 |
| `muslim` | 3.010 |

**Ini yang paling penting dan paling menyedihkan:** tabel `bab` dan kolom
`bab` di `mukhrij` **tidak pernah dipakai oleh web saat ini.** Data kitab/bab
sudah bertahun-tahun tersimpan rapi di database, dan tidak ada satu pun tempat
di UI yang menampilkannya.

### `grading` (153.473 baris) — aturan repo #2 terpenuhi

| Kolom | Terisi | % |
| --- | --- | --- |
| `nama_penilai` | 153.473 | **100%** |
| `grade_kanonik` | 153.473 | 100% |
| `grade_mentah` | 153.473 | 100% |
| `sumber` | 153.473 | 100% |
| `kutipan` | 90.094 | 58,7% |
| `kitab_rujukan` | 63.379 | 41,3% |

Distribusi derajat: `sahih` 115.471 · `hasan` 22.411 · `dhaif` 11.352 ·
`hasan_sahih` 3.399 · `lainnya` 774 · `maudhu` 66

**`nama_penilai` 100% terisi — sesuai aturan #2 repo** (tidak pernah
menampilkan derajat tanpa penilai).

⚠️ Tetapi ada **masalah kualitas nama** yang harus dicatat:
`al-Imām al-Albānī` (38.904) dan `Al-Albani` (17.886) adalah **orang yang sama
dengan dua ejaan berbeda** — belum dinormalkan. Begitu juga
`al-Muḥaddithūn (Para Ulama Hadis)` (31.516) yang bukan nama orang melainkan
label kumpulan.

### `sanad` (253.673 baris)

- 100% hadis punya sanad; `rawi_id` dan `peran` terisi 100%.
- Distribusi peran: `Rawi` 81.420 · `Tabi'in` 41.551 · `Sahabat` 40.362 ·
  `Muballigh Al-Wahyu` 38.796 · `Tabi'ut Tabi'in` 31.235 ·
  `Guru Mushannif` 15.231 · `Ayah (dari perawi sebelumnya)` 4.227 ·
  `Kakek (dari perawi sebelumnya)` 309 · `Sahabiyyah` 64 ·
  `Mukhrij (Mushannif)` hanya **35**
- Contoh hadis 1 **urutan lengkap dari Rasulullah sampai al-Bukhārī** — 8
  tingkat, dan urutannya benar menurut ilmu hadis.

### `takhrij` (23.570 pasangan)

`mirip_teks` 15.545 · `sesumber` 8.025.
⚠️ **`data_status`: 23.142 `perlu_verifikasi` vs hanya 428 `terverifikasi`
(1,8%).** Artinya 98,2% pasangan yang saat ini ditampilkan di pohon **belum
pernah diverifikasi manusia.** Perlu dikatakan jujur di UI.

### `kitab` (9 baris) — siap untuk citation

`bukhari`, `muslim`, `tirmidhi`, `abi_dawud`, `an_nasai`, `ibn_majah`,
`darimi`, `ahmad`, `malik` — lengkap dengan `nama`, `nama_ar`, `imam`,
`tahun_wafat`. Contoh: `Ṣaḥīḥ al-Bukhārī` — `al-Imām Muḥammad ibn Ismā'īl
al-Bukhārī` — `256 H / 870 M`.

Tapi ⚠️: `imam` dan `tahun_wafat` **kosong untuk 5 dari 9 kitab** — bisa
dilihat di laporan, `tirmidhi`, `abi_dawud`, `an_nasai`, `darimi`, `malik`
tidak punya `imam`.

### `ulama` (25 baris)

Nama + `kunci` (bentuk tanpa harakat) — siap dipakai untuk pencarian nama
ulama dan atribusi.

---

## E. YANG SUDAH ADA DI DATABASE TAPI BELUM DIPAKAI WEB

Ini daftar paling berguna dari audit ini — **pekerjaan yang tinggal
menampilkan, bukan mengumpulkan**:

| Data tersedia | Dipakai web? |
| --- | --- |
| Nomor hadis per kitab (41.878, 100%) | ❌ belum |
| Bab hadis (22.583 di `mukhrij`) | ❌ belum |
| Nama kitab dalam koleksi (`kitab_bab`, 19.821) | ❌ belum |
| Bab per koleksi (`bab`, 19.821) | ❌ belum |
| `imam` + `tahun_wafat` kitab (4 dari 9) | ❌ belum |
| `kutipan` penilaian ulama (90.094) | ❌ belum |
| `kitab_rujukan` penilaian (63.379) | ❌ belum |
| `url` sumber (41.878) | ⚠️ sebagian (tombol sumber) |
| 25 `ulama` sebagai acuan atribusi | ⚠️ sebagian |

---

## F. YANG BELUM ADA / KOSONG

| Kurang | Akibat pada fitur |
| --- | --- |
| `takhrij_eksternal` = 0 baris | Takhrij belum bisa menyebut kitab di luar korpus |
| `syarah` = 3 baris | Tab "Syarah Turāts" hampir selalu kosong |
| Tabel varian matan | Perbandingan matan (bagian 15) belum punya tempat |
| Tabel perawi: `jarh`/`ta'dil` per ulama | Riwayat Jarh wa Ta'dil (bagian 13) belum bisa |
| `kitab.imam` untuk 5 kitab | Citation untuk 5 koleksi tidak lengkap |
| Nama penilai belum dinormalkan | Dua ejaan orang yang sama tampil terpisah |
| Halaman / volume / edisi | Citation tinggal sampai tingkat hadis, belum halaman |

---

## G. HASIL UJI 8 SKENARIO (bagian 38 spesifikasi)

| # | Skenario | Keadaan sekarang |
| --- | --- | --- |
| 1 | `إنما الأعمال بالنيات` | ✅ ditemukan, ada Bukhari+Muslim** |
| 2 | Potongan `الأعمال بالنيات` | ✅ lulus (uji akurasi 9/9) |
| 3 | Input berharakat | ✅ lulus |
| 4 | Input tanpa harakat | ✅ lulus |
| 5 | Input nama rawi | ✅ ada (`rawi_awal`) |
| 6 | Hadis banyak jalur → cabang tampil | ⚠️ 26.918 punya jalur paralel; pohon jalan; **belum diuji di peramban** |
| 7 | Beda matan → perbandingan tampil | ❌ **belum ada** (tidak ada tabel varian) |
| 8 | Sumber tidak ditemukan → tidak mengarang | ✅ prinsip sudah dipatuhi |

\*\* angka "ada Bukhari + Muslim" diambil dari **database**, bukan dari web —
di web belum diuji.

---

## H. MASALAH YANG SAYA TEMUKAN (bukan diminta, tapi harus dilaporkan)

1. **98,2% pasangan takhrij belum terverifikasi** tetapi ditampilkan seolah
   setara dengan yang sudah diverifikasi. Perlu label jujur di UI.
2. **Nama penilai tidak konsisten** — `Al-Albani` vs `al-Imām al-Albānī`.
3. **`al-Muḥaddithūn (Para Ulama Hadis)`** dipakai sebagai `nama_penilai`
   padahal itu bukan nama orang. Kalau ditampilkan apa adanya sebagai
   "penilai: al-Muḥaddithūn", itu **menyesatkan** — seolah ada satu ulama
   bernama itu.
4. **`kitab.imam` kosong untuk 5 koleksi** → 5 dari 9 citation tidak lengkap.
5. **`bab` hanya 53,9%** di `mukhrij` — tapi tabel `bab` (19.821) jauh lebih
   lengkap. Ada dua sumber kebenaran yang bisa bertabrakan.
6. **Peran `Ayah (dari perawi sebelumnya)` 4.227** dan
   `Kakek (dari perawi sebelumnya)` 309 — ini bukan nama peran yang lazim
   dipakai dalam ilmu hadis; perlu ditinjau apakah pantas ditampilkan.
7. **`Mukhrij (Mushannif)` hanya 35** — nama mushannif harus diambil dari
   `mukhrij`, bukan dari `sanad` (sudah ditangani di pohon).

---

## I. KESIMPULAN & URUTAN YANG SAYA SARANKAN

Keadaan mampu mendukung **P0 hampir seluruhnya** dan **P1 sebagian besar**
tanpa mengumpulkan data baru:

- **P0 siap dikerjakan sekarang:** identifikasi, sumber asli, nomor hadis,
  kitab & bab, rawi, sanad, penilaian, citation, link sumber, riwayat
  alternatif.
- **P1 siap sebagian:** jaringan sanad ✅, mutaba'at/syawahid ⚠️ (perlu
  kejelasan metode), hadis serupa ✅, rijal ⚠️ (hanya status, tanpa
  jarh/ta'dil per ulama), perbandingan matan ❌ (perlu tabel baru).
- **P2 belum:** semuanya.

**Urutan yang saya sarankan** (mengikuti fase di spesifikasi, tapi disusun
ulang sesuai apa yang datanya sudah siap):

1. **Fase 3 (Sources + Takhrij)** — data paling siap, hasil cepat terasa.
   Menampilkan kitab, bab, nomor, url, dan citation.
2. **Fase 1 lanjutan (Database)** — normalkan nama penilai; isi `kitab.imam`
   yang kosong; putuskan satu sumber kebenaran untuk kitab/bab.
3. **Fase 7 (Grading)** — tampilkan `kutipan` + `kitab_rujukan` (aturan #2:
   derajat selalu dengan penilai **dan sumbernya**).
4. **Fase 4 (Sanad)** — pohon sudah jalan, tinggal diuji di peramban.
5. **Fase 6 (Matan variants)** — perlu tabel baru; data mentah ada
   (`matan_ar` 99,9%) tetapi belum dikelompokkan.
6. **Fase 2 (Search)** — tambah filter kitab/rawi/status.
7. Sisanya (5, 8, 9, 10) setelah di atas beres.

---

## J. YANG BELUM BISA SAYA KLAIM

Saya **tidak** memeriksa langsung di peramban: apakah pohon benar-benar muncul
untuk hadis dengan banyak jalur, apakah pencarian kitab/rawi sudah enak dipakai,
apakah tab Syarah kosong di produksi. Yang di atas diukur dari database dan
pembacaan kode, bukan dari mencoba webnya.

Saya juga **belum** memutuskan apa pun soal mengubah database — itu keputusan
Bos, dan sesuai aturan #1 repo, perubahan data harus lewat `pipeline/`.
