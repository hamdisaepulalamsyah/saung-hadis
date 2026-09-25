# LAPORAN FINALISASI FITUR TAKHRIJ
### Format sesuai instruksi bagian 22

**Versi:** v173 → **v174**
**Tanggal:** 24 September 2026
**Perintah:** MASTER COMMAND — FINALISASI FITUR TAKHRIJ SAUNG HADIS

---

## IMPLEMENTASI

File yang diubah:

- `app.js` — label istilah, keterangan jujur sanad & tasyjir, perbaikan logika kitab/bab
- `index.css` — gaya `.sanad-catatan-jujur` dan `.tasyjir-catatan-jujur`
- `index.html` — naik versi v173 → v174 (8 titik)

**Tidak ada berkas lain yang disentuh.** Tidak ada berkas di `pipeline/`,
`admin/`, atau `data/`.

---

## PERUBAHAN UI

1. **Istilah `Mutāba'ah` dan `Syāhid` DIHENTIKAN SEMENTARA** di seluruh tampilan.
   Diganti label netral: **"Riwayat Mirip"** + **"kemiripan teks X%"**.

2. **Ringkasan jalur** berubah:
   - Sebelum: `12 jalur terdata · 5 Mutāba'ah · 4 Syāhid · 3 sesumber kitab`
   - Sesudah: `12 riwayat terdata · 3 sesumber kitab · 9 matan mirip ·
     kedudukan sanadnya belum dapat dipastikan`

3. **Keterangan jujur di bawah rantai sanad** (tab Silsilah Sanad) — baru:
   > Ini adalah **jalur sanad yang tersedia di korpus Saung Hadis**. Dataset ini
   > belum memetakan sanad per kitab, sehingga rantai ini **bukan** diklaim
   > sebagai "sanad Bukhari" atau "sanad Muslim" tertentu.

4. **Keterangan jujur di bawah pohon tasyjir** — baru:
   > Tasyjir ini digambar dari **jalur sanad yang tersedia di korpus Saung Hadis**
   > saja. Dataset ini belum memetakan sanad per kitab.

5. **"N jalur penguat"** → **"N riwayat lain"** (di penunjuk tab Sanad).

6. **Label `BAB` yang menggantung dihapus.** Ditemukan dari potret gambar di HP
   320px: label tercetak padahal isinya kosong.

---

## PERUBAHAN LOGIC

### 1. Registry istilah (`TRANSLIT_REGISTRY.relations`)

Kunci lama (`mutabaah_tammah`, `mutabaah_qashirah`, `mutabaah`, `syahid`)
**tetap disediakan sebagai alias** ke label netral, supaya kode lama tidak
menghasilkan badge kosong.

### 2. Pemisahan kitab/bab — perbaikan mendasar

**Temuan:** kolom `b`, `b_translit`, `b_ar` ternyata **PARALEL** — isinya hal
yang sama dalam tiga bentuk tulisan:

```
m.b          = "Kitab Kepemimpinan"     (Indonesia)
m.b_translit = "Kitābu Alʼimārati"      (transliterasi Latin)
m.b_ar       = "كِتَابُ الإِمَارَةِ"      (Arab)
```

Versi lama memperlakukannya **berurutan**, sehingga satu hal yang sama bisa
masuk ke **kitab DAN bab** sekaligus.

**Sekarang:** tingkat (kitab/bab) ditentukan **dulu** dari field Arab, lalu
ketiga bentuk tulisan diambil untuk tingkat yang **sama**.

### 3. Normalisasi diakritik Latin (baru)

Ditambahkan `normalLatin()` — ā→a, ḥ→h, ṣ→s, ṭ→t, ẓ→z, ʻ→'.

**Kenapa perlu:** regex `/^kitab\b/i` **tidak cocok** dengan `"Kitābu"` karena
ada `ā`. Akibatnya transliterasi **nama kitab** malah dianggap **bab**.

---

## DATA YANG DIGUNAKAN

| Sumber | Dipakai untuk |
| --- | --- |
| `chunks/*.json` → `.mukhrij` | daftar kitab, bab, nomor |
| `chunks/*.json` → `.sanad` | rantai sanad |
| `parallel_index.json` | riwayat mirip (26.918 entri) |
| `chunks/*.json` → `.ulama` | penilaian |

**Tidak ada** akses tulis ke database. **Tidak ada** `JOIN mukhrij.nomor = bab.nomor`.

---

## TEST

| Test | Status | Catatan |
| --- | --- | --- |
| Single source | **PASS** | id=2 → 1 kartu, 1 nomor, konteks ada |
| Multiple source | **PASS** | id=7 → 3 sumber, 3 kartu, kitab unik 3, nomor [8, 16, 5443] |
| Missing bab | **PASS** | pernyataan "belum tersedia" muncul; tidak ada bab dipaksakan |
| Duplicate number | **PASS** | semua nomor diberi keterangan "nomor pada sumber" |
| Single sanad / multiple source | **PASS** | tidak ada klaim "Sanad Bukhari/Muslim"; rantai tetap terbangun |
| Parallel index | **PASS** | label = "Riwayat Mirip"; alias lama juga netral |
| Grading nama valid | **PASS** | `Al-Albani` tampil apa adanya (tidak di-override) |
| Anonymous grading | **PASS** | `al-Muḥaddithūn` → "Nama penilai tidak tercatat pada dataset ini." |
| Fake URL | **PASS** | `shamela.ws/search` ditolak; `dorar.net` (domain saja) ditolak; `sunnah.com/bukhari:1` diterima |
| Mobile 320px | **PASS** | scrollWidth=320, meluber=0, tombol kecil=0, kartu=300px |
| Mobile 375px | **PASS** | scrollWidth=375, meluber=0, tombol kecil=0, kartu=355px |
| Mobile 390px | **PASS** | scrollWidth=390, meluber=0, tombol kecil=0, kartu=370px |
| Mobile 430px | **PASS** | scrollWidth=430, meluber=0, tombol kecil=0, kartu=410px |

**Hasil: 13 PASS / 0 FAIL** — dijalankan di Chromium sungguhan dengan data nyata
(38.932 hadis dimuat).

Uji tambahan:

| Uji | Hasil |
| --- | --- |
| `check-contract` | ✅ tanpa pelanggaran |
| akurasi pencarian | ✅ 9/9 |
| saran ejaan | ✅ 24/24 |
| brace `index.css` | ✅ 790/790 |
| integritas data | ✅ **tidak berubah** (2 berat · 4 sedang · 3 ringan) |

### Ukur ulang korpus (41.878 baris sumber)

| Keadaan | Jumlah | % |
| --- | --- | --- |
| hanya kitab | **38** | 0,1% |
| hanya bab | **28** | 0,1% |
| kitab & bab | 22.517 | 53,8% |
| kosong | 19.295 | 46,1% |
| **`bab` == `kitab` (bug)** | **0** | **BERSIH** |

---

## HAL YANG TIDAK DIUBAH

Dinyatakan eksplisit — **tidak ada satu pun** dari ini yang disentuh:

- ❌ **database schema** — tidak ada migrasi, tidak ada tabel baru
- ❌ **`raw_json`** — tidak disentuh (masih 100% terisi)
- ❌ **teks hadis** — tidak ada satu huruf pun ditulis/diubah
- ❌ **data sanad** — tidak diubah
- ❌ **data grading** — tidak diubah
- ❌ **data sumber (`mukhrij`)** — tidak diubah
- ❌ **`pipeline/`** dan **`admin/`** — tidak disentuh (milik tim lain)

Semua perubahan **hanya di lapisan tampilan** (`app.js`, `index.css`,
`index.html`).

---

## TEMUAN BARU

Dilaporkan **tanpa** diperbaiki (sesuai bagian 21):

### 1. 🔴 `parallel_index` kemiripannya terlalu rendah untuk pelabelan sanad

```
total pasangan    : 84.848
median kemiripan  : 0,419    ← separuh lebih di bawah 42%
terendah          : 0,250
di bawah 0,70     : 75.095 (88,5%)
```

**Ini alasan utama istilah Mutāba'ah/Syāhid dihentikan.** Angka ini menunjukkan
indeks riwayat paralel kita **lebih longgar** dari yang diasumsikan kode lama.

**Tidak saya perbaiki** — memperbaiki berarti mengubah data, dan itu bukan
wewenang saya. Yang saya lakukan hanya **berhenti mengklaim**.

### 2. 🟡 `mukhrij.bab` tidak merata antar kitab

```
Bukhari     95,7%   ✅
Tirmidhi    94,6%   ✅
an-Nasai    92,2%   ✅
Muslim      87,6%   ✅
Abi Dawud   10,4%   ⚠️
Ibn Majah    5,6%   ⚠️
Malik        0,0%   ❌
Ahmad        0,0%   ❌
Darimi       0,0%   ❌
```

**Tidak diperbaiki** — mengisinya berarti menebak.

### 3. 🟡 Tiga field bab/kitab sebenarnya paralel

`b`, `b_translit`, `b_ar` adalah **satu informasi dalam tiga tulisan**, bukan
tiga informasi. Siapa pun yang membaca dataset ini **harus tahu itu** — kalau
tidak, dia akan mengulang kekeliruan yang saya lakukan (memprosesnya berurutan
sehingga satu hal masuk ke dua tempat).

### 4. 🟡 Regex yang tidak tahan diakritik berulang tiga kali

Ini kekeliruan **saya sendiri**, dan terjadi tiga kali dalam pekerjaan ini:
pencocokan nama kitab, pencocokan `كتاب` berharakat, dan pencocokan `Kitābu`.
**Polanya sama:** saya lupa bahwa dataset ini memakai diakritik di mana-mana.
Saya catat di sini supaya pekerjaan berikutnya tidak mengulanginya.

---

## CATATAN JUJUR

- **13 PASS / 0 FAIL itu bukan jaminan semuanya benar.** Sebelumnya uji kode
  saya 10/10 lulus, tetapi **3 cacat nyata** lolos — dan ketiganya hanya
  ketahuan setelah **gambarnya dilihat**. Karena itu semua uji di laporan ini
  dijalankan di Chromium sungguhan, bukan hanya di kode.
- **Belum diuji di perangkat nyata** dengan mata manusia. Yang sudah: Chromium
  headless pada 4 lebar layar. Perilaku sentuh nyata dan penilaian rasa tetap
  perlu dari pemilik proyek.
- **Belum menguji interaksi tekan-tombol sungguhan** dari awal (membuka tab
  Takhrij lewat klik, bukan menyisipkan HTML).
- **Belum menguji lewat jaringan nyata** — hanya `127.0.0.1`, sehingga berkas
  yang bergantung CDN (font, `parallel_index.js`) belum teruji.
