# Rencana: Takhrij Multi-Jalur & Pohon Sanad Jamak

> **Status:** RENCANA (belum dikerjakan). Dokumen ini sesuai aturan
> `docs/AGENTS.md` §7: ide ditulis di docs, tidak langsung dikerjakan.
>
> **Prasyarat:** riset database ~30.000 hadis selesai (sedang dikerjakan Bos).
>
> **Standar:** setiap klaim harus mengikuti kaidah ulumul hadis & ushul takhrij,
> terverifikasi, dan dapat dipertanggungjawabkan keasliannya.

---

## 1. Definisi Kerja (harus dipahami seragam)

| Istilah | Makna |
|---|---|
| **Takhrij** | Menelusuri hadis ke sumber-sumber aslinya; menampilkan siapa (imam) yang meriwayatkan, jalur (sanad) mana, dan derajatnya dari penilai. |
| **Sanad / Isnād** | Rantai periwayat dari `muballigh al-wahy` (Nabi ﷺ) hingga `mushannif` (imam penyusun kitab). |
| **Matan** | Teks hadis itu sendiri (tanpa sanad). |
| **Mutāba'ah** | Riwayat penguat dari **sahabat yang sama** (rawi awal sama), melalui jalur berbeda. |
| **Syāhid** | Riwayat penguat dari **sahabat yang berbeda**, dengan matan serupa. |
| **'Illah / Syudzūdz** | Cacat tersembunyi / kejanggalan yang mengganggu derajat (harus ditandai, bukan diputuskan otomatis). |
| **Ittiṣāl** | Ketersambungan sanad (semua perawi terhubung tanpa gugur). |

> ⚠️ **Prinsip utama:** sistem **tidak menilai** (tidak menetapkan "ini sahih karena
> sering muncul"). Sistem hanya **menampilkan** riwayat & penilaian ulama
> **beserta sumbernya**. Penilaian akhir tetap milik ulama/muhaddits yang tercatat.

---

## 2. Tujuan Fitur

1. Menampilkan **semua kitab** (lintas Kutubut Tis'ah dan mushannaf lain) yang
   memuat matan yang sama / sangat mirip, masing-masing dengan nama imam, nomor,
   sanad, dan derajatnya (dengan `graded_by`).
2. Menampilkan **pohon sanad jamak**: bukan 1 jalur linear, melainkan beberapa
   jalur yang **bernyawa dari titik temu (common link)** — sesuai kaidah
   *isnād-cum-matn*.
3. Menyatakan jenis penguat (**mutāba'ah** vs **syāhid**) secara **jujur**,
   bukan mencampur jadi satu jalur palsu.

---

## 3. Basis Kaidah (mengapa desainnya begitu)

### 3.1 Jenis kesamaan (untuk mengelompokkan riwayat)
| Tingkat | Basis | Kepercayaan |
|---|---|---|
| A | **Rawi awal (sahabat) sama + matan mirip** | Mutāba'ah — penguat terkuat |
| B | **Sahabat berbeda + matan identik/mirip** | Syāhid — penguat dari jalur lain |
| C | Kitab & nomor sumber sama | Riwayat yang sama (duplikat) |
| D | Matan mirip **tanpa** kecocokan rawi | **Lemah** — jangan diklaim penguat |

> ⚠️ Tingkat D harus ditampilkan sebagai "kemiripan matan saja" dengan
> catatan tegas bahwa **status kepenguatannya belum tentu** — jangan dipaksa
> menjadi mutāba'ah/syāhid.

### 3.2 Rambu yang WAJIB dipatuhi
- **Jangan** menyatukan dua riwayat menjadi satu sanad tanpa bukti titik temu.
- **Jangan** menampilkan derajat hadis tanpa `graded_by` (aturan AGENTS.md #2).
- **Jangan** menulis/merapikan teks matan/sanad secara otomatis (atribut larangan #1).
- Setiap simpul penguatan harus **dapat dilacak** ke baris data asal (id hadis + nomor).

---

## 4. Rancangan Data (usulan skema, untuk didiskusikan dengan pipeline)

> Ini **usulan** untuk tim pipeline. Tidak dieksekusi dari sisi frontend.

```jsonc
// jalur.json — hasil prakomputasi pipeline (bukan dibuat di runtime)
{
  "clusterId": "matan:c72f…",        // id klaster matan (dihitung pipeline)
  "rawiAwal": "Abu Hurairah",        // sahabat
  "jalur": [
    {
      "id": "bukhari:1234",
      "imam": "al-Bukhārī",
      "kitab": "Ṣaḥīḥ al-Bukhārī",
      "no": "1234",
      "sanad": [ { "name": "…", "ar": "…", "role": "…", "status": "…" } ],
      "derajat": { "nilai": "sahih", "graded_by": "…", "sumber": "…" },
      "hubungan": "utama"           // utama | mutabaah | syahid | matan-mirip
    }
  ],
  "commonLink": { "name": "…", "tingkat": 3 },  // titik temu (jika ada)
  "catatanIlmiah": "…"               // wajib: penjelasan dasar pengelompokan
}
```

**Aturan data:**
- `graded_by` **wajib** bila `derajat.nilai` ada. Kalau kosong → frontend
  menampilkan "Derajat belum tersedia".
- `catatanIlmiah` **wajib** ada bila `hubungan = "matan-mirip"` (tingkat D).

---

## 5. Rancangan Visual (Tahap 2, setelah data siap)

### 5.1 Tampilan Utama (pohon jamak)
```
            ﷺ  al-Rasūl
             │
          ✓ Sahabat A ────────────┐   (mutāba'ah: lewat jalur lain)
           ╱        ╲              │
      Perawi B    Perawi C        Sahabat B   (syāhid)
        │            │               │
       ...          ...             ...
        │            │               │
    ▣ al-Bukhārī  ▣ Muslim      ▣ Abū Dāwud
```
- **Titik temu** (common link) diberi penanda khusus.
- Tiap jalur diwarnai berbeda + label jenisnya (mutāba'ah/syāhid).
- Klik simpul → profil perawi (sudah ada).

### 5.2 Panel Takhrij (daftar kitab)
Tabel: Kitab | Imam | No. | Derajat (+penilai) | Jalur | Jenis penguat
- Bisa difilter: "hanya mutāba'ah", "hanya syāhid", "semua".
- Tiap baris menautkan ke detail hadis asal.

### 5.3 Mode Sederhana vs Ilmiah
- **Sederhana** (default): 1 pohon + ringkasan.
- **Ilmiah** (toggle): tampilkan jalur lengkap + catatan ilmiah per klaster.

---

## 6. Urutan Pengerjaan (disarankan)

| # | Tahap | Prasyarat | Catatan |
|---|---|---|---|
| 1 | Selesaikan riset DB ~30.000 hadis | — | sedang dikerjakan Bos |
| 2 | Pipeline: hitung klaster matan + common link | DB siap | **WAJIB** di pipeline, bukan frontend |
| 3 | Pipeline: tandai `mutabaah`/`syahid`/`matan-mirip` + `catatanIlmiah` | tahap 2 | harus akurat |
| 4 | Verifikasi: audit manual sampel oleh Bos/ahli | tahap 3 | jangan langsung tayang |
| 5 | Frontend: panel Takhrij (tabel kitab) | tahap 4 | risiko rendah |
| 6 | Frontend: pohon sanad jamak | tahap 5 | risiko sedang |
| 7 | Uji kaidah: pastikan tidak ada klaim tanpa dasar | tahap 6 | checklist |

> ⚠️ **Frontend (5–7) TIDAK BOLEH dikerjakan sebelum pipeline (2–4) selesai &
> terverifikasi.** Menampilkan pengelompokan yang salah sama dengan menyebarkan
> klaim hadis yang tidak dapat dipertanggungjawabkan.

---

## 7. Checklist Verifikasi Keilmuan (sebelum tayang)

- [ ] Setiap jalur punya `id` hadis asal yang bisa dilacak
- [ ] Setiap derajat punya `graded_by` + sumber kitab
- [ ] Pemisahan mutāba'ah vs syāhid berbasis rawi awal (bukan tebak)
- [ ] Klaster "matan-mirip" tanpa bukti rawi **diberi catatan tegas**
- [ ] Tidak ada teks matan/sanad yang ditulis ulang otomatis
- [ ] Sampel acak ≥ 20 klaster diverifikasi manual
- [ ] Halaman berisi disclaimer: "Hasil takhrij ini alat bantu; keputusan
      akhir merujuk penilaian ulama yang tercatat sumbernya."

---

## 8. Risiko & Mitigasi

| Risiko | Mitigasi |
|---|---|
| Klaster salah (matan mirip dianggap sama) | Ambang kemiripan ketat + `catatanIlmiah` + verifikasi manual |
| Klaim "sahih" tanpa dasar | Wajib `graded_by`; kalau kosong → "belum tersedia" |
| Dianggap memfatwakan | Disclaimer tegas + hanya menampilkan penilaian ulama |
| Performa (jalur banyak) | Prakomputasi di pipeline; frontend hanya merender |
| Data belum lengkap | Tampilkan apa adanya, tandai "sedang dilengkapi" |

---

## 9. Yang TIDAK akan dilakukan

- ❌ Menetapkan derajat hadis sendiri (alkut/tebak)
- ❌ Menulis/memperbaiki matan, sanad, nama perawi, terjemahan
- ❌ Menyatukan jalur tanpa bukti titik temu
- ❌ Menampilkan pengelompokan tanpa `catatanIlmiah`
- ❌ Mengerjakan bagian frontend sebelum pipeline & verifikasi selesai

---

*Dokumen ini rencana, bukan spesifikasi final. Perlu persetujuan Bos dan
koordinasi dengan tim pipeline sebelum ada implementasi.*
