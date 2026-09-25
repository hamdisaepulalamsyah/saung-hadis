# RANCANGAN: Mengumpulkan Sanad Per-Kitab

**Ditujukan untuk:** Antigravity (pemilik `pipeline/`)
**Alasan dibuat:** permintaan pemilik proyek — supaya sanad bisa ditampilkan
**per sumber** (Sanad Bukhari vs Sanad Muslim), bukan satu rantai gabungan.

Saya **tidak menyentuh** `pipeline/`. Ini rancangan + hasil pengukuran; kamu
yang membangun dan menjalankannya.

---

## MASALAH YANG INGIN DIPECAHKAN

Instruksi pemilik proyek (bagian 25) meminta:

```
Sanad Bukhari
...
Sanad Muslim
...
```

**Tapi data kita tidak bisa memenuhinya.** Saya sudah mengukur:

| Menurut | Kenyataan |
| --- | --- |
| Tabel `sanad` punya kolom kitab? | ❌ **TIDAK.** Kolomnya: `hadis_id, urutan, rawi_id, status_mentah, status_kanonik, peran, sumber` |
| Satu hadis punya berapa rantai? | **SATU.** hadis id=1: urutan 0..7 = satu rantai utuh |
| Berapa hadis punya ≥2 sumber? | **1.925 hadis** |
| Ujung rantai hadis id=1 | `al-Imām al-Bukhārī` → jadi sanad ini **versi Bukhari** |

**Kesimpulan:** sanad kita = satu rantai. Menampilkan `al-Imām al-Bukhārī` di
bawah judul "Sanad Muslim" akan **menyesatkan**. Karena itu sanad per-kitab
**tidak bisa** dibuat dari data sekarang — perlu dikumpulkan.

---

## HASIL PENGUKURAN: apakah sanad per-kitab bisa dikumpulkan?

Diukur ke **7.580 hadis Bukhari** dari `fawazahmed0/hadith-api`.

### Kabar baik

| Yang diperiksa | Hasil |
| --- | --- |
| Teks API memuat sanad | ✅ **98,7%** punya penanda `حدثنا`/`أخبرنا` |
| Ada rantai (`عن`) | ✅ **93,2%** |
| Median panjang teks | 458 huruf |

Kemunculan penanda di seluruh kitab:

```
عن        19.991      حدثني    2.163      قالت    1.409
قال       17.432      أخبرنا   2.099      أخبرني    981
حدثنا     14.843      سمعت     1.592
```

### Kabar buruknya

**Ekstraksi sederhana BELUM cukup.** Saya coba dengan pola
`(?:حدثنا|عن|قال|سمعت)\s+<nama>` lalu periksa hasilnya. Untuk hadis no.1 hasilnya
**benar** — tapi untuk hadis no.4 **kacau**:

```
hadis no.4 hasil ekstraksi:
  فترة الوحى، فقال  في حديثه         <- INI BUKAN NAMA
  صوتا، من السماء، فرفعت بصري        <- INI BUKAN NAMA
  الزهري. وقال يونس ومعمر  " بوادره  <- INI BUKAN NAMA
```

**Sebabnya:** penanda `قال`, `عن`, `سمعت` juga muncul **di dalam matan**, bukan
cuma di sanad. Jadi pemotongan dengan pola sederhana akan mengambil potongan
matan dan mengira itu nama perawi.

---

## TEMUAN PALING PENTING: sanad kita LEBIH BAIK dari yang bisa diekstrak

Perbandingan **hadis Bukhari no.1**:

```
TABEL `sanad` KITA (hadis_id=1) — 8 tingkat, urutan lengkap:
  0. al-Rasūl Muḥammad ﷺ
  1. ʻUmar ibn al-khiṭāb
  2. ʻAlqamah ibn Waqqāṣ al-Laythī
  3. Muḥammad ibn Ibrāhīm al-Taymī
  4. Yaḥyá ibn Saʻīd al-Anṣārī
  5. Sufyān ibn ʻUyaynah
  6. al-Ḥumaydī ʻAbd Allāh ibn al-Zubayr
  7. al-Imām al-Bukhārī

EKSTRAKSI SAYA dari teks API — 5 tingkat, ʻAlqamah HILANG:
  al-Ḥumaydī -> Sufyān -> Muḥammad ibn Ibrāhīm -> ʻUmar -> Rasulullah
```

**Tabel `sanad` kita lebih lengkap.** Artinya:

1. Tabel `sanad` yang ada **bukan** hasil ekstraksi sederhana — sudah dikerjakan
   lebih teliti.
2. Parser buatan saya **lebih buruk** dari yang sudah ada. Jadi **jangan ganti**
   tabel `sanad` yang ada.
3. Yang dibutuhkan bukan "mengganti", melainkan **menambah penanda kitab** dan
   **mengumpulkan rantai untuk kitab lain** (Muslim, Abū Dāwūd, dst).

---

## RANCANGAN

### Prinsip

1. **Jangan ganti tabel `sanad` yang ada.** Ia lebih lengkap dari yang bisa
   diekstrak. Tambahkan saja.
2. **Tulis ke tabel baru**, jangan `UPDATE`.
3. **Pakai sumber berizin** — `fawazahmed0/hadith-api` (bebas, tanpa batas laju).
4. **Catat asal-usul** tiap baris (larangan 1d di `AGENTS.md`).
5. **Jangan isi dengan tebakan.** Kalau ekstraksi tidak yakin, tandai `ragu`.

### Skema tabel baru

```sql
CREATE TABLE IF NOT EXISTS sanad_sumber (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    hadis_id       INTEGER NOT NULL,
    kitab_kode     TEXT    NOT NULL,   -- 'bukhari' | 'muslim' | dst
    nomor_sumber   TEXT    NOT NULL,   -- nomor DI KITAB ITU (bukan nomor global)
    urutan         INTEGER NOT NULL,   -- 0 = Rasulullah
    nama_ar        TEXT,               -- apa adanya dari sumber
    rawi_id        INTEGER,            -- hasil pencocokan ke tabel `rawi`, NULL bila tak yakin
    kecocokan      REAL,               -- 0..1, seberapa yakin pencocokan nama
    keyakinan      TEXT    NOT NULL,   -- 'yakin' | 'ragu' | 'tidak_yakin'
    sumber         TEXT    NOT NULL,   -- 'fawazahmed0/hadith-api'
    url            TEXT NOT NULL,
    versi          TEXT,
    diunduh_pada   TEXT
);
CREATE INDEX IF NOT EXISTS idx_sanad_sumber_hadis ON sanad_sumber(hadis_id, kitab_kode);
```

### Urutan kerja

```
1  Unduh ara-<kitab> + ind-<kitab>, simpan ke pipeline/mentah/fawaz/
      (JANGAN ke chunks/)
2  Ekstrak rantai perawi dari teks -> tabel sanad_sumber
      kolom `keyakinan` WAJIB diisi; kalau ragu tulis 'ragu'
3  Cocokkan nama ke tabel `rawi` (26.002 perawi)
      pakai normalisasi harakat + nisbah; simpan skor kecocokan
4  ###############################################################
   #  BERHENTI.  LAPORKAN.  JANGAN UBAH `sanad` YANG ADA.        #
   ###############################################################
      Laporkan: berapa yakin / ragu / tidak yakin, dan 10 contoh
      berdampingan dengan sanad kita supaya bisa diperiksa
5  Setelah pemilik proyek memutuskan, baru dipertimbangkan
   menggabungkan
```

### Yang membedakan rancangan ini dari percobaan saya

Saya gagal karena memotong dengan pola sederhana. Yang dibutuhkan:

1. **Batasi ke AWAL teks saja.** Sanad ada di depan; matan di belakang. Kalau
   sudah melewati **keluarnya sahabat** (بعد الصحابي), berhenti — jangan ambil lagi.
2. **Pakai daftar nama dari tabel `rawi`** untuk mencocokkan, bukan
   menebak dari pola. Ada 26.002 nama — itu kamus yang kuat.
3. **Batasi panjang nama** (2–8 kata) dan tolak kalau memuat kata matan
   (`قال`, `فقال`, `صلى`, `عليه`).
4. **Verifikasi silang**: kalau rantai-nya tidak berujung ke `al-Imām al-Bukhārī`
   (untuk kitab Bukhari), maka ekstraksinya patut dicurigai.

---

## URUTAN PRIORITAS KITAB

| Kitab | Hadis di API | Alasan |
| --- | --- | --- |
| **Muslim** | 7.563 | Sudah ada sanad Bukhari; Muslim melengkapinya |
| **Abū Dāwūd** | 5.274 | |
| **Tirmidhī** | 3.998 | |
| **an-Nasā'ī** | 5.765 | |
| **Ibn Mājah** | 4.343 | |
| **Mālik** | 1.858 | |

**Bukhari sudah ada** — kalau tetap di-ekstrak, itu untuk **memverifikasi**
sanad yang ada, bukan menggantinya.

---

## BATAS RANCANGAN INI (jujur)

- Saya **baru mengukur Bukhari**, belum kitab lain.
- Parser percobaan saya **gagal** pada hadis panjang (no.4). Angka "98,7% punya
  penanda" itu **bukan** jaminan ekstraksinya benar.
- Saya **belum tahu** berapa persen yang bisa diekstrak dengan benar. Butuh uji
  dengan kamus `rawi` dulu.
- **Perbedaan nomor** masih jadi masalah: nomor kita beda dari API (sudah
  dibuktikan sebelumnya). Jadi pencocokan hadis **jangan lewat nomor** —
  pakai kemiripan teks dengan normalisasi yang sudah terbukti bekerja
  (buang SEMUA spasi + tanda baca).
- **Belum ada satu baris pun yang ditulis.** Ini rancangan.
