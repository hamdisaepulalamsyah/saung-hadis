# Catatan Audit — Kelas CSS "Mati" di `index.css`

Status: **LAPORAN SAJA — tidak ada kode yang diubah.**
Tanggal audit: setelah v152. Metode: pemindaian statis (tanpa browser).

---

## Ringkasan

| | Jumlah |
| --- | --- |
| Kelas unik didefinisikan di `index.css` | 439 |
| Ditemukan **hidup** (referensi literal) | 417 |
| Ditemukan **hidup** (referensi **dinamis**) | 9 |
| **Benar-benar mati** (kandidat hapus) | **13** |
| Total baris CSS yang bisa dihemat | ± 128 baris dari 4.767 baris (≈ 2,7%) |

> **Kesimpulan:** usulan "hapus 21 kelas mati" dari audit awal **keliru**.
> Angka sebenarnya **13**, dan itu pun **tidak layak dikerjakan** karena
> manfaatnya kecil sementara risikonya nyata (lihat "Pelajarannya" di bawah).

---

## ⚠️ Temuan terpenting: 9 kelas dikira mati, ternyata HIDUP

Ini bagian yang paling berharga dari audit ini.

Pemeriksaan pertama (grep sederhana) melaporkan kelas-kelas ini **tanpa
referensi apa pun**. Itu **salah**. Semuanya dibentuk **saat runtime** dari
template literal, sehingga namanya **tidak pernah muncul utuh** di kode
sumber mana pun.

### Kelompok `orb-*` — pewarnaan simpul silsilah sanad

Pembentuknya: `app.js` (`showSanadOrbs` / sejenisnya)

```js
<button class="orb${weakCls} orb-${n.kind}" ...>
```

Nilai `n.kind` dihasilkan `resolveSanadNode()` dan **hanya** bernilai:

`nabi` · `sahabat` · `mushannif` · `weakest` · `shaduq` · `tsiqah`

| Kelas | Status | Peran |
| --- | --- | --- |
| `.orb-nabi` | **HIDUP** | warna orb untuk Rasulullah ﷺ / status ma'shum |
| `.orb-sahabat` | **HIDUP** | warna orb untuk tingkat Sahabat |
| `.orb-mushannif` | **HIDUP** | warna orb untuk Imam Mukhrij (ujung rantai) |
| `.orb-shaduq` | **HIDUP** | warna orb untuk perawi berderajat shaduq/hasan |
| `.orb-tsiqah` | **HIDUP** | warna orb untuk perawi tsiqah (default) |

> `.orb-weakest` juga dibentuk via `${weakCls}` dan memang sudah terdeteksi
> hidup karena muncul sebagai string literal `' orb-weakest'`.

**Dampak bila dihapus:** seluruh **visualisasi silsilah sanad kehilangan
pewarnaan** menurut kedudukan perawi. Fitur inti aplikasi.

### Kelompok `tabaqah-*` — warna latar badge tingkat perawi

Pembentuknya: `app.js` (kartu perawi & profil perawi)

```js
<span class="rawi-tabaqah-badge tabaqah-${roleCls}">          // kartu
<span class="rawi-tabaqah-badge tabaqah-${role...}">          // profil
```

`roleCls` berasal dari `canonRole(r)` yang **hanya** memetakan ke:

`Nabi` · `Sahabat` · `Tabi'in` · `Tabi'ut Tabi'in` · `Rawi`

| Kelas | Status | Peran |
| --- | --- | --- |
| `.tabaqah-nabi` | **HIDUP** | latar badge tingkat Nabi |
| `.tabaqah-sahabat` | **HIDUP** | latar badge tingkat Sahabat |
| `.tabaqah-tabiin` | **HIDUP** | latar badge tingkat Tabi'in |
| `.tabaqah-tabiuttabiin` | **HIDUP** | latar badge tingkat Tabi'ut Tabi'in |

Semuanya dipakai sebagai **kelas kedua** pada `.rawi-tabaqah-badge`
(selector gabungan `.rawi-tabaqah-badge.tabaqah-nabi`, dst).

**Dampak bila dihapus:** badge tingkat perawi kehilangan warna latar dan
pembeda visual antar tingkatan.

### Akar penyebab kesalahan deteksi

Pencarian teks mencari `tabaqah-nabi`, tetapi kode sumber berisi
`tabaqah-${roleCls}`. **Nama kelas itu tidak pernah ada sebagai teks.**

> **Pelajaran: `grep` menemukan teks, bukan perilaku.** Setiap kelas yang
> namanya mengandung `-` dan punya "keluarga" berawalan sama **wajib**
> diperiksa apakah dibentuk dinamis, sebelum dianggap mati.

---

## 13 kelas yang benar-benar mati

Tidak ditemukan referensi literal **maupun** dinamis.

### Aman dihapus utuh (10)

| Kelas | Lokasi blok | Catatan |
| --- | --- | --- |
| `.direction-label` | L1313–L1318 | sisa UI lama |
| `.font-step-btn` | L2946–L2949 | sisa kontrol ukuran font versi lama |
| `.grade-chip` | L3730–L3738 | digantikan `.badge`/`.rawi-cred` |
| `.qc-desc` | L4036–L4038 | sisa kartu "Qur'an Center" |
| `.qc-arabic` | L4039–L4046 | sisa kartu "Qur'an Center" |
| `.sanad-graph-head` | L4291–L4300 | sisa graf sanad versi lama |
| `.sanad-graph-title` | L4301–L4310 | sisa graf sanad versi lama |
| `.sanad-spec-item` | L1288–L1292 | sisa strip spesifikasi sanad |
| `.spec-label` | L1294–L1297 | sisa strip spesifikasi sanad |
| `.spec-separator` | L1308–L1311, L3092–L3094 | sisa strip spesifikasi sanad |

### ⚠️ Butuh penanganan khusus (3)

**1. `.font-step-btn` di dalam selector gabungan**

```css
/* L3054 — JANGAN hapus baris ini utuh! */
.tahqiq-btn-action.font-step-btn { ... }
```

`.tahqiq-btn-action` **HIDUP** (9 pemakaian di `app.js`: tombol salin,
sitasi, mode fokus, menu aksi, lapor koreksi, dll).
Tindakan yang benar: buang hanya bagian `.font-step-btn` dari selector,
sisakan `.tahqiq-btn-action`, **atau** biarkan saja.

**2. `.qc-icon` dan `.qc-title`**

```css
/* L4020-4035 individual; L4123-4124 gabungan dua-duanya mati */
.qc-title,
.qc-icon { flex-shrink: 0; }
```

Dua-duanya mati, jadi blok gabungan itu boleh hilang seluruhnya —
tetapi `.qc-title`/`.qc-icon` juga muncul di blok lain (L4026, L4123).

**3. `.qc-icon svg` di dalam grup ber-koma (L4643–L4648)**

```css
.toast-icon svg,
.qc-icon svg,        /* <-- satu-satunya yang mati */
.empty-icon svg,
.empty-search-icon svg,
.mushannif-icon svg,
.book-search-icon svg { ... }
```

Lima selector lain di grup itu **HIDUP**. Tindakan yang benar: buang
**hanya baris `.qc-icon svg,`**, jangan bloknya.

---

## Verifikasi yang sudah dilakukan

- Definisi kelas diambil dari `index.css` (komentar CSS dibuang lebih dulu).
- Referensi dicari di **7 sumber**: `index.html`, `app.js`, `anim.js`,
  `saranEjaan.js`, `sw.js`, `searchWorker.js`, `api/seo.js`.
- Pemakaian **dinamis** dideteksi lewat pola `${...}` dan `'x-' + y`
  untuk **setiap** prefiks kelas.
- Nilai runtime diverifikasi dengan membaca fungsi pembentuknya:
  `resolveSanadNode()` (nilai `kind`) dan `canonRole()` (nilai role).
- Selector gabungan dipetakan per-baris agar kelas yang HIDUP di baris yang
  sama tidak ikut terhapus.
- **Belum diverifikasi di browser** — lingkungan kerja ini tanpa browser.

---

## Rekomendasi

**Jangan dihapus.** Alasannya:

1. **Manfaat kecil** — ± 128 baris dari 4.767 (≈ 2,7%). Setelah minifikasi/gzip,
   penghematannya hanya beberapa ratus byte. Tidak berdampak pada performa.
2. **Risiko nyata** — 3 dari 13 kelas berada di selector gabungan. Salah
   sunting sedikit saja bisa mematikan `.tahqiq-btn-action` (9 tombol) atau
   5 ikon lain di grup ber-koma.
3. **Nilai bersih negatif** — tidak ada bug yang diperbaiki, tidak ada fitur
   yang ditingkatkan, hanya menambah riwayat perubahan di area yang sensitif.
4. **Sebagian maybe-sisa, bukan pasti-sisa** — `.qc-*` dan `.sanad-graph-*`
   menyerupai sisa fitur. Sebelum dihapus, lebih baik dipastikan dulu fitur
   itu memang sudah pensiun, bukan sedang menunggu dikerjakan lagi.

Kalau nanti memang ingin dibersihkan, kerjakan **satu kelas per commit**
dengan pemeriksaan di browser, bukan sekali sapu.

---

## Pelajaran untuk penulis berikutnya

1. **Jangan percaya `grep` untuk menentukan kode mati.** Cari juga bentuk
   dinamis: `"prefix-" + x`, `` `prefix-${x}` ``, `classList.add(var)`,
   `className = var`, `[class*="prefix-"]`.
2. **Periksa "keluarga kelas".** Kalau `.foo-bar` dan `.foo-baz` sama-sama
   tampak mati, curigai ada pembentuk `.foo-${...}`.
3. **Petakan selector gabungan** sebelum menghapus. Satu baris CSS bisa
   memuat beberapa kelas dengan nasib berbeda.
4. **Menghapus kode mati bukan prestasi.** Kode mati tidak menimbulkan bug;
   salah hapus menimbulkan bug. Utamakan **SIMPLE + INTENTIONAL**: kalau
   tidak ada masalah nyata yang diselesaikan, jangan diubah.
