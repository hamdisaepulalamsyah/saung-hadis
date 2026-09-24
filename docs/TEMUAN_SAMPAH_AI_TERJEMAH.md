# Temuan: Sampah AI pada Kolom `terjemah` (2.078 hadis)

> **Status:** TEMUAN — belum diperbaiki. Perbaikan **hanya boleh** lewat `pipeline/`
> (aturan #1 `docs/AGENTS.md`). Dokumen ini untuk dilaporkan, bukan untuk dijalankan
> langsung oleh agent web.

## 1. Apa yang ditemukan

Saat memeriksa terjemahan hadis **an-Nasā'ī no. 3724**, ditemukan hal yang sama
pada **banyak hadis lain**: kolom `terjemah` memuat **kalimat pengantar bergaya
percakapan AI**, bukan terjemahan naskah.

Contoh nyata dari data:

| id | Isi (potongan) |
| --- | --- |
| 5002 | `Teks hadis tersebut adalah sebagai berikut: **Teks Arab:** أَخْبَرَنَا...` |
| 5004 | `Teks hadis tersebut adalah rangkaian sanad (rantai periwayatan) dan matan (isi) hadis...` |
| 5013 | `Teks hadis tersebut adalah sebagai berikut: **Terjemahan:** Telah mengabarkan...` |
| 5018 | `Teks hadis tersebut adalah rangkaian sanad (rantai periwayatan) dan matan...` |
| 5021 | `Teks hadis tersebut dalam bahasa Indonesia: "Telah mengabarkan kepada kami Qutaibah..."` |

Ciri yang muncul: **`**Teks Arab:**`**, **`**Terjemahan:**`** (sisa penanda markdown),
`Teks hadis tersebut adalah...`, dan penjelasan yang **tidak diminta** seperti
*"adalah rangkaian sanad (rantai periwayatan) dan matan (isi) hadis"*.

## 2. Skala masalah

Diperiksa seluruh **78 berkas** `chunks/*.json` (38.932 hadis):

| | Jumlah |
| --- | --- |
| Total hadis diperiksa | 38.932 |
| **Mengandung frasa AI** | **2.078 (5,34%)** |
| Berkas paling terdampak | `chunk_30.json` (326), `chunk_29.json` (176), `chunk_9.json` (150) |

## 3. TEMUAN TERPENTING: pembersih dashboard TIDAK akan menyentuhnya

Ini jawaban atas pertanyaan “apakah nanti dibereskan otomatis di dashboard”.

Tombol **Pengauditan & Perbaikan Galeri AI** di dashboard memanggil
`/api/ai_gallery_audit/clean_heuristics`, dan isinya:

```python
# admin/server.py:7701
SELECT id, terjemah, fawaid, raw_json FROM hadis
WHERE data_status='terjemah_ai'          # <-- HANYA status ini
```

Sementara kenyataan datanya:

| Status | Jumlah |
| --- | --- |
| `terverifikasi` | **38.924** |
| `terjemah_ai` | **8** |
| `perlu_verifikasi` | 0 |

Dan hadis-hadis yang terbukti memuat sampah AI itu berstatus **`terverifikasi`**
(sudah dicek langsung untuk id 5002, 5004, 5013, 5018, 5021).

> **Kesimpulan: tombol pembersih hanya menyentuh 8 hadis. Ke-2.078 yang tercemar
> berstatus `terverifikasi`, sehingga TIDAK akan tersentuh sama sekali.**

Masalah ini **tidak akan hilang sendiri**. Perlu tindakan tersendiri.

## 4. Temuan tambahan: teks rusak (bukan sampah AI)

Ditemukan juga kerusakan karakter pada `chunk_0.json` id=38:

```
“Hadits ini adalah riwayat yang baik (hasan), namun eJon (gharib).”
```

Kata **`eJon`** jelas rusak — seharusnya **`غريب` (gharīb)**. Ini **bukan**
sampah AI, melainkan **karakter hilang saat impor**. Jenis kerusakan berbeda,
penanganannya juga berbeda.

## 5. Yang SAH dilakukan (dan yang tidak)

### ✅ Boleh — lewat `pipeline/`

Bila pemilik ingin membersihkan, ini **harus** dikerjakan di `pipeline/`:

1. **Deteksi** — kumpulkan seluruh pola pengantar AI (bukan hanya satu frasa)
   sebagai daftar yang dapat ditinjau, bukan dihapus buta.
2. **Tinjau manual** — untuk setiap hadis, sisa terjemahan setelah pengantar
   dibuang **wajib diperiksa manusia**, sebab ada kemungkinan teks yang
   dihapus justru memuat terjemahan yang sah.
3. **Perbaiki** — ambil terjemahan dari kolom lain yang sah, atau tandai
   `perlu_verifikasi` bila tidak ada sumber tepercaya.
4. **Jangan mengarang** — aturan #1: bila tidak ada sumbernya, biarkan kosong
   atau tulis “belum tersedia”. **Jangan menyusun ulang terjemahan dengan AI**,
   karena itu justru menambah masalah yang sedang diperbaiki.

### ❌ Tidak boleh

| Larangan | Alasan |
| --- | --- |
| Menghapus kalimat tanpa memeriksa sisanya | Bisa membuang terjemahan yang sah |
| Menyusun ulang terjemahan dengan AI | Menambah karangan, melanggar aturan #1 |
| Membersihkan lewat `app.js` / berkas web | Data hanya boleh lewat `pipeline/` |
| Mengubah status menjadi `terverifikasi` | Baris ber-status `terjemah_ai` sengaja dibedakan |

## 6. Cacat pada tombol pembersih dashboard (terpisah)

Selain masalah di atas, tombol `clean_heuristics` **hanya memproses
`data_status='terjemah_ai'`** — sehingga baris yang sudah berstatus
`terverifikasi` **tidak pernah dibersihkan** meski isinya jelas tercemar.
Ini **perlu ditinjau tersendiri** oleh pemilik dashboard: apakah filter status
itu memang disengaja (mis. karena baris `terverifikasi` dianggap sudah bersih),
atau memang belum mencakup kasus ini.

**Tidak saya ubah**, karena `admin/server.py` masih memuat perubahan tim yang
belum di-commit (lihat `docs/PATCH_DASHBOARD_v1.md`), dan data hanya boleh
diubah lewat `pipeline/`.

## 7. Ringkasan untuk pemilik

| Pertanyaan | Jawaban |
| --- | --- |
| Ada sampah AI di terjemahan? | **Ya**, 2.078 hadis (5,34%) |
| Hadis yang saya cek (#3724)? | Terjemahannya **bersih** di DB; yang tercemar adalah hadis lain di sekitarnya |
| Akan dibereskan otomatis oleh dashboard? | **Tidak** — tombolnya hanya menyentuh 8 hadis ber-status `terjemah_ai` |
| Bisa dibersihkan sekalian oleh agent web? | **Tidak** — hanya boleh lewat `pipeline/`, dan perlu pemeriksaan manusia |
| Apakah ini mendesak? | **Ya** — terjemahan adalah isi utama yang dibaca pengguna, dan menyangkut naskah hadis |
