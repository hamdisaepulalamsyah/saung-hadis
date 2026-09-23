# Catatan Audit Mesin Pencarian — Saung Hadis

Status: **temuan audit + rencana. Belum semua dieksekusi.**
Terakhir diperbarui: v149.

---

## Ringkasan

Audit mesin pencarian dilakukan bertahap. Setiap perubahan **wajib lulus
baseline akurasi** (`tools/uji-akurasi-pencarian.js`) dan uji worker asli
(`tools/uji-worker-pencarian.js`).

**Prinsip yang disepakati pemilik proyek:** web ini **alat takhrīj ilmiah**.
*Lebih baik 0 hasil daripada hasil SALAH.* Toleransi ejaan hanya boleh untuk
ejaan Latin (nama kitab/perawi), **tidak** untuk matan Arab.

---

## 1. Baseline & Alat Uji (selesai)

| Berkas | Fungsi |
|---|---|
| `tools/uji-akurasi-pencarian.js` | 9 kasus patokan. Kondisi awal: **9/9 lulus.** |
| `tools/uji-worker-pencarian.js` | Menjalankan `searchWorker.js` **asli** di Node; membandingkan urutan lama vs baru. |
| `tools/uji-saran-ejaan.js` | 24 kasus saran ejaan (semua lulus). |
| `tools/periksa-artefak-data.js` | Memeriksa artefak/kerusakan di matan. |

---

## 2. Toleransi Ejaan — ❌ DIBATALKAN (berbahaya)

**Diuji, hasilnya bahaya.** Toleransi agresif (vokal o/u, kh/h, dll) berisiko
**mencampur nama perawi yang sebenarnya BERBEDA**:

| Nama A | Nama B | Risiko |
|---|---|---|
| Hasan | Husain | hampir tersatu |
| Salim | Salam | berisiko |
| Sa'id | Sa'ad | berisiko |

> `Ḥasan bin ‘Alī` dan `Ḥusain bin ‘Alī` **dua orang berbeda** (keduanya cucu
> Nabi ﷺ). Mencampur mereka = **merusak kajian sanad**.

**Keputusan:** tidak dipakai. Diganti fitur **saran ejaan** (di bawah).

---

## 3. Saran Ejaan Nama Kitab — ✅ SELESAI (v148)

Berkas: `saranEjaan.js` — dipakai `app.js` saat hasil KOSONG.

- Hanya menyasar **9 nama kitab** (daftar pasti dari data).
- **Tidak pernah** mengubah/mencampur hasil — hanya memberi **saran teks**.
- Ada **daftar pengecualian**: `maliki` (madzhab) tidak disarankan `Malik`,
  `muslimin`/`muslimah`/`ahmadiyah` juga dikecualikan.
- Syarat ketat: jarak edit ≤ 2 **dan** selisih panjang ≤ 1.

**Contoh:** ketik `bukhori` → muncul *"Mungkin maksud Anda: Bukhari?"*.

---

## 4. Urutan Relevansi — ✅ SELESAI (v149)

Di `searchWorker.js`: fungsi `hitungSkorRelevansi()`.

**Prinsip:** dahulukan **NOMOR HADIS KECIL** (urutan kitab asli). Kelengkapan
data hanya tie-break kecil.

> Pelajaran: versi awal memberi bobot besar ke "cocok di terjemahan" → query
> `Bukhari` malah memunculkan No. 872 di atas No. 1. Dua versi gagal sebelum
> ketemu yang benar.

**Bukti keamanan:** 5 query pada 5.000 hadis → **isi hasil IDENTIK**, hanya
urutan berubah. Tidak ada hadis hilang/bertambah.

---

## 5. 🔴 FILTER — ADA BUG, DITUNDA (keputusan pemilik)

### 5a. Filter derajat saat ini RUSAK
| Bagian | Status |
|---|---|
| `setFilter()` (`app.js:1623`) | ada |
| Logika filter di worker (`activeFilter`) | ada |
| Variabel `activeFilter` | ada |
| **Elemen `<button class="chip" data-filter=...>`** | 🔴 **TIDAK ADA di HTML (0 buah)** |

**Akibatnya:**
1. Pengguna **tidak bisa** memfilter sahih/hasan/dhaif — tombolnya tak pernah muncul.
2. Tombol **"Hapus Filter Derajat"** di empty state (`app.js:1938`) menarget
   `.chip[data-filter="all"]` yang **tidak ada** → **tombol mati**.
3. Teks empty state menyebut *"ubah filter derajat hadis"* padahal filter itu
   **tidak ada di UI** → membingungkan pengguna.
4. `setFilter()` menjadi **kode mati** (hanya dipanggil dari tombol rusak).

### 5b. Keputusan pemilik proyek (dicatat apa adanya)
- **Filter (derajat & kitab) DITUNDA** — alasan: **database belum lengkap**.
- **Tombol rusak DIBIARKAN** dulu — karena filter akan dibangun.
- **Kode filter DISIMPAN** (`setFilter`, `activeFilter`, logika worker) sebagai
  fondasi untuk pembangunan nanti — bukan dihapus.

### 5c. Rencana bila filter dibangun nanti
Bentuk yang disiapkan: satu baris filter **Derajat + Kitab** (chip, bisa digulir
horizontal di HP seperti `.rawi-filter-row`), dengan jumlah per filter.
**Perhatian aturan `AGENTS.md` #2:** jangan menampilkan derajat tanpa `graded_by`.

---

## 6. ⚠️ Kerusakan Data — 31 matan (butuh PIPELINE, bukan frontend)

`tools/periksa-artefak-data.js` menemukan, dari **38.901 matan** (78 chunk):

| Pemeriksaan | Hasil |
|---|---|
| **Karakter rusak U+FFFD (�)** | 🔴 **29 matan** |
| Underscore | 2 matan |
| **TOTAL matan rusak** | **31 (0,08%)** |
| Kurung kurawal `{ }` | 2.218 — ✅ **NORMAL** (penanda ayat Al-Qur'an) |
| Bintang `*` | 31 — ✅ **NORMAL** (pemisah antar-ayat) |
| Tag HTML, backslash | 0 — ✅ bersih |

**Terpusat di `chunk_30` & `chunk_31`.** Contoh:
`عَبْ��ِ الرَّحْمَنِ` (rusak) — seharusnya `عَبْدِ الرَّحْمَنِ`.

**Tidak diperbaiki oleh agent** (aturan #1: data hadis hanya lewat `pipeline/`).
**Perlu ditangani tim pipeline.**

---

## 7. Yang Belum Dikerjakan

| # | Item | Catatan |
|---|---|---|
| 1 | Filter derajat + kitab | **ditunda** (data belum lengkap) |
| 2 | Bersihkan tombol "Hapus Filter Derajat" yang mati | **ditunda** (menunggu filter) |
| 3 | Kemiripan matan (fondasi takhrij multi-jalur) | belum dimulai |
| 4 | 31 matan rusak | **pipeline**, bukan frontend |
