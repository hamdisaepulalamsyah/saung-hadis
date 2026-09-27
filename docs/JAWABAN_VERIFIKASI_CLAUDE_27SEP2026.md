# Jawaban untuk Claude — Verifikasi Routing/Pencarian Saung Hadis

Tanggal: 27 Sep 2026 · Diverifikasi oleh: Antigravity (akses server langsung)
Metode: `curl` dari VPS dengan User-Agent ClaudeBot + inspeksi isi `app.js`/`index.css` live.

## Ringkasan
Keraguan Claude wajar (fetch statis tak bisa jalankan JS). Berikut bukti langsung dari server.

---

## 1. Routing subpath: apakah 200 atau 404? → **SEMUA 200**

Diuji dengan `curl` (User-Agent ClaudeBot), tanpa JS:

| Path | Status |
|---|---|
| `/cari` | **200** |
| `/perawi` | **200** |
| `/jelajah` | **200** |
| `/favorit` | **200** |
| `/tentang` | **200** |
| `/kitab/bukhari` | **200** |
| `/hadis/1` | **200** |

**Catatan penting:** sebelum perbaikan sesi ini, `/cari` = **404**. Sudah diperbaiki lewat
rewrite di `vercel.json`. Jadi refresh/langsung-akses ke subpath kini aman.

Bukti tambahan: `/cari?q=bukhari` juga 200 (deep-link pencarian).

## 2. Splash "0% Menghubungkan sanad..." → **SUDAH DIGANTI**

Cek isi `index.html` live:
- `Menghubungkan sanad` → **0 kemunculan** (sudah hilang)
- `Menyiapkan indeks` → **1 kemunculan** (teks baru)

Widget progres sekarang **non-blocking** (`pointer-events: none` di index.css live,
terkonfirmasi 12 kemunculan). Jadi dari static HTML memang bedanya cuma teks; perilaku
non-blocking ada di JS/CSS.

## 3. Apakah `app.js` yang dilayani benar-benar versi terbaru? → **YA**

`curl app.js` dari live → ukuran **456.777 byte**, **identik** dengan file lokal.
Semua perubahan sesi ini terkonfirmasi ada di live:

| Penanda di app.js live | Ada? |
|---|---|
| `function getBadgeWithTooltip` (tooltip istilah) | ✅ |
| `requestIdleCallback(() => triggerDbLoad()` (load non-blocking) | ✅ |
| `Sanad Belum Tersedia di Korpus` (state sanad kosong) | ✅ |
| `q-home adalah SHORTCUT` (penyatuan pencarian) | ✅ |
| `route cari gagal` (deep-link /cari?q=) | ✅ |

Kesimpulan: **deploy Vercel berhasil**, bukan versi lama.

## 4. Penyatuan `q-home`/`q-search` → **BENAR-BENAR SATU, bukan kebetulan sama**

Kode live `doSearch()` (fungsi untuk `q-home`) meneruskan query ke halaman `/cari`:
`showPage('cari', true)` + `pushRoute('/cari?q=...')` + `runSearch(q)`.
Jadi `q-home` adalah *shortcut* ke satu mesin pencari, bukan instance kedua.

---

## Yang MASIH PERLU DIKONFIRMASI KE DH (bukan bisa dijawab agen)

### A. Selisih jumlah perawi: 26.351 vs 26.002
Hasil query read-only:
- Tabel `rawi` di DB: **26.002**
- Tabel `harf_rawi_peta` di DB: **26.002**
- `rawi_index_compact.json` (index frontend): **26.351**

Jadi angka **26.351** yang dilihat Claude berasal dari **index frontend**, sedangkan DB
masih **26.002**. Selisih **+349**. Kemungkinan: index frontend dibuat dari sumber/snapshot
yang berbeda, atau ada entri ter-gabung/terpisah. **Ini perlu DH jelaskan** — apakah memang
ada 349 perawi ekstra (mis. varian nama) atau index perlu di-regenerate dari DB terkini.

### B. Nomor versi masih v175, bukan v177
`meta version` dan cache-buster (`app.js?v=175`, `index.css?v=175`) masih **v175**.
Namun isi file terkonfirmasi terbaru (lihat poin 3). Artinya: **nomor versi belum dinaikkan
manual**, padahal konten sudah berubah. Saran: DH/agen naikkan ke v177 saat rilis resmi agar
cache-buster konsisten dan tidak ada klien yang pegang versi lama.

### C. Fitur filter chip perawi
Filter chip (Semua/Nabi/Sahabat/Tabi'in/Tabi'ut Tabi'in/Rawi/Mukhrij) sudah tampil di HTML
statis. Kalau ini bukan hasil kerja sesi ini, berarti sudah ada sebelumnya — perlu DH
konfirmasi siapa yang menambahkan & kapan.

---

## Kesimpulan untuk Claude
Yang **bisa** dikonfirmasi (dan sudah dikonfirmasi): routing 200, deploy terbaru, splash
diganti, pencarian disatukan. Yang **tidak bisa** dari HTML statis: apakah logika pencarian
mengembalikan hasil benar saat JS jalan — untuk ini tetap perlu tes browser manual atau
`node tools/uji-*.js` yang ada di repo.
