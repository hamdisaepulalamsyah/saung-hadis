# Catatan: Temuan Audit Kaidah Ilmu Hadis (MENUNGGU RISET)

> **Status:** DITUNDA atas keputusan Bos — akan dikerjakan **setelah riset
> audit hadis ±30.000 selesai**, agar penyesuaiannya sekali jalan dan
> selaras dengan hasil riset (beberapa aspek di riset perlu ditiru/disesuaikan).
>
> Dicatat: Fase 17 (v128). Jangan lupa dicek ulang saat riset selesai.

---

## Konteks

Saat mengerjakan Fase 17, ditemukan beberapa titik di kode yang **berisiko
kurang sesuai kaidah ilmu hadis**. Temuan ini **belum diubah** — hanya dicatat.

---

## 🟠 Temuan 1 — `isMuttafaqAlayh()` Terlalu Longgar

**Lokasi:** `app.js` (fungsi `isMuttafaqAlayh`)

**Isi saat ini (ringkas):**
```js
const hasBukhari = allStr.includes('bukhari') || allStr.includes('بخاري');
const hasMuslim  = allStr.includes('muslim')  || allStr.includes('مسلم');
return hasBukhari && hasMuslim;
```

**Masalah keilmuan:**
Muttafaqun 'Alayh (متفق عليه) mensyaratkan hadis diriwayatkan oleh **al-Bukhārī
dan Muslim dari RAWAI AWAL (sahabat) YANG SAMA**, dengan matan yang sama.

Hanya "ada Bukhari" + "ada Muslim" **belum cukup** — bisa jadi dua hadis
berbeda (sahabat beda) yang kebetulan diriwayatkan kedua imam.

**Usulan perbaikan (saat riset selesai):**
- Bandingkan **rawi awal** (sahabat) dari jalur Bukhari vs jalur Muslim.
- Jika sama → boleh klaim **Muttafaqun 'Alayh**.
- Jika beda → gunakan istilah netral: **"Diriwayatkan oleh al-Bukhārī & Muslim"**
  (bukan Muttafaqun 'Alayh).
- Jika data rawi awal belum lengkap → **jangan klaim apa pun**.

---

## 🟠 Temuan 2 — Klaim "Ittiṣāl (Kulluhum Tsiqāt)" Otomatis

**Lokasi:** `app.js` (fungsi `analyzeSanadWeakestLink` → badge `statusSanadBadge`)

**Masalah:**
Badge "Ittiṣāl (Kulluhum Tsiqāt)" = "bersambung & semua perawi tsiqah"
dihasilkan dari **perhitungan skor sistem**, bukan dari penilaian ulama.

**Risiko:** pembaca bisa menyangka ini vonis derajat resmi.

**Usulan perbaikan:**
- Beri label jelas, mis.: **"Analisis Sistem: indikasi ittiṣāl"**.
- Tambah disclaimer kecil: *"Penilaian derajat resmi merujuk penilaian ulama
  yang tercatat sumbernya."*
- Bahasa yang lebih hati-hati: "indikasi", "perlu verifikasi" — bukan vonis.

---

## 🟡 Temuan 3 — Istilah "Kutubut Tis'ah"

**Lokasi:** `index.html` (judul seksi & teks hero), teks lain

**Fakta:**
- 9 kitab yang ditampilkan: Bukhari, Muslim, Tirmidzi, Abu Dawud, Nasa'i,
  Ibnu Majah, **Malik**, **Ahmad**, **Darimi**.
- Ini **sesuai konvensi umum** "Kutubut Tis'ah" (Kutubus Sittah + 3).
- **Namun** sebagian ulama memilih kitab ke-9 yang berbeda
  (mis. Sunan ad-Dāraquthnī, Shahih Ibnu Khuzaimah).

**Usulan perbaikan:**
- Tambahkan catatan kecil: *"Susunan 9 kitab mengikuti satu konvensi umum;
  sebagian ulama menyusunnya berbeda."*
- Atau sebutkan eksplisit kitab ke-7/8/9 yang dipakai.
- **Jangan** mengubah daftar kitab tanpa dasar data.

---

## ✅ Yang Sudah Baik (pertahankan!)

| Aspek | Status |
|---|---|
| Setiap baris penilaian membawa `penilai` (graded_by) | ✅ sudah ada |
| Teks matan/sanad TIDAK ditulis ulang otomatis | ✅ patuh |
| Teks Arab `line-height ≥ 2.2` | ✅ patuh |
| Rendering orb sanad memakai `escapeHtml` | ✅ aman |
| Tanda "Derajat belum tersedia" bila data kosong | ✅ perlu dicek konsisten |

---

## Rencana Saat Riset Selesai

1. Cocokkan tiap temuan di atas dengan **aspek hasil riset**.
2. Perbaiki kode agar selaras (sekali jalan).
3. Uji ulang: pastikan tidak ada klaim derajat tanpa dasar.
4. Update dokumen ini → tandai "SELESAI" dengan tanggal.

---

*Dokumen ini pengingat, bukan spesifikasi. Perlu keputusan Bos & koordinasi
dengan hasil riset audit hadis.*
