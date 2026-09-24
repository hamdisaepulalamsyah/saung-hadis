# Aturan Kerja — Saung Hadis

Ini adalah aturan tetap untuk siapa pun (manusia atau AI agent) yang mengerjakan
kode di repo ini. Baca file ini SEBELUM mengerjakan tugas apa pun.

Spesifikasi lengkap ada di `docs/00-master-spec.md`. Jangan baca seluruhnya
sekaligus — baca bagian yang relevan dengan tugas yang sedang dikerjakan.
Peta bagiannya:

- Bagian 1 (PRD) — kalau ragu fitur ini perlu/tidak, atau untuk siapa
- Bagian 2 (TRD) — arsitektur, search engine, performa, keamanan
- Bagian 3 (Appsflow) — alur pengguna, edge case
- Bagian 4 (Design System) — warna, spasi, tipografi, komponen
- Bagian 5 (Database Schema) — struktur tabel, format JSON chunk
- Bagian 6 (Roadmap) — fase mana yang sedang dikerjakan, apa yang belum boleh disentuh

---

## 🚫 Larangan Keras (jangan pernah dilanggar)

1. **Jangan menulis, melengkapi, memperbaiki, atau memparafrase teks matan,
   sanad, nama perawi, terjemahan, atau derajat hadis.** Data hadis hanya
   boleh masuk lewat pipeline Python di `pipeline/`, bukan ditulis langsung
   oleh agent. Kalau ada data yang kurang/kosong di database atau JSON,
   biarkan `NULL` atau tulis `"belum tersedia"` — jangan mengarang isinya.
1b. **Jangan menyalin isi situs orang.** `dorar.net` (robots.txt 403),
   `shamela.ws` (404), dan `alminasa.ai` (karya berbayar) **tidak memberi izin
   terbuka** — menyalinnya melanggar hak cipta dan merusak nama proyek.
   Sumber yang **boleh** dipakai: `fawazahmed0/hadith-api`, `OpenITI`, dan
   `api.sunnah.com` (butuh kunci resmi). Lihat `docs/ASAL_USUL_DATA.md` §8.
1c. **Jangan menimpa atau menghapus kolom `raw_json` di tabel `hadis`.**
   Kolom itu **satu-satunya salinan teks asli** yang tersimpan (100% terisi)
   dan satu-satunya alasan seluruh korpus masih bisa dipulihkan. Setiap
   perubahan yang tidak bisa dibatalkan adalah kerusakan permanen.
1d. **Setiap data baru WAJIB dicatat asal-usulnya di tabel `log`** — nama
   sumber, url, tanggal unduh, versi, dan lisensi. Tanpa ini, pertanyaan
   "data ini dari mana?" tidak akan bisa dijawab lima tahun lagi. Lihat
   `docs/ASAL_USUL_DATA.md` §8 untuk bentuk catatannya.
2. **Jangan pernah menampilkan derajat hadis (shahih/hasan/dhaif) tanpa
   nama penilai (`graded_by`).** Kalau `graded_by` kosong, tampilkan
   "Derajat belum tersedia", bukan menebak derajat.
3. **Jangan pakai `innerHTML` untuk konten data** (matan, terjemahan, nama
   perawi, dll). Pakai `textContent` atau bangun node DOM secara terpisah.
   Data ini berasal dari sumber eksternal dan harus diperlakukan sebagai
   input tidak tepercaya untuk mencegah XSS.
4. **Jangan menulis nilai warna/spasi/radius langsung (hardcode)** seperti
   `#A67C32` atau `16px`. Semua nilai desain wajib diambil dari
   `src/styles/tokens.css`. Kalau token yang dibutuhkan belum ada,
   tambahkan ke `tokens.css`, jangan hardcode di komponen.
5. **Jangan memasang framework CSS/JS besar** (Tailwind, Bootstrap, React,
   Vue, dll) tanpa persetujuan eksplisit dari saya. Stack ini sengaja
   Vanilla JS + CSS murni.
6. **Jangan pakai properti CSS `left`/`right`/`margin-left`/`padding-right`.**
   Pakai properti logis: `inset-inline-start`, `margin-inline-end`,
   `padding-inline-start`, dst. Ini wajib karena UI harus benar untuk teks
   Arab (RTL) dan Latin (LTR) sekaligus.
7. **Jangan menambah fitur yang tidak diminta**, walau menurutmu bagus.
   Kalau punya ide, tulis di `docs/ideas.md`, jangan langsung dikerjakan.
8. **Jangan menghapus atau menimpa data pengguna** (`bookmarks`, `notes`,
   `folders` di IndexedDB) saat migrasi skema.

## ✅ Wajib Dipatuhi

- **Teks Arab:** `line-height` minimal 2.2, `letter-spacing: 0`, tidak ada
  `overflow: hidden` pada elemen pembungkus langsung. Font: Amiri/Scheherazade
  New. Lihat `docs/00-master-spec.md` §4.3.2 untuk checklist lengkap.
- **Teks campuran RTL/LTR** (contoh: nomor bab + judul Arab): setiap elemen
  diberi `unicode-bidi: isolate` dan `direction` eksplisit sendiri-sendiri.
  Jangan andalkan `dir` di elemen induk saja.
- **Touch target** minimal 44×44px untuk semua elemen yang bisa diklik/tap.
- **Search selalu berjalan di Web Worker**, tidak pernah di main thread.
- **Setiap chunk data (`chunks/*.json`) diverifikasi SHA-256** sebelum
  disimpan ke IndexedDB, sesuai `manifest.json`.
- **Kontras warna minimal AA** (4.5:1 teks normal, 3:1 elemen UI besar) di
  light mode dan dark mode.
- **Satu file = satu tanggung jawab.** Jangan gabungkan logic search,
  render, dan storage dalam satu file besar.

## 📐 Skala Spasi — dan Pengecualian yang Disengaja

> Ditambahkan setelah audit v151/v152. **Baca ini sebelum "merapikan" angka
> padding/margin apa pun.**

Aturan dasarnya: spacing **layout** memakai kelipatan 4px
(`--space-1` … `--space-24` di `tokens.css`). Ini berlaku untuk padding
container, gap antar-section, dan margin antar-blok.

**Namun tidak semua angka ganjil itu kelalaian.** Audit menemukan 142 nilai
di luar kelipatan 4px di `index.css`, dan **0 di antaranya aman diubah** —
semuanya punya alasan. Yang **sengaja dipertahankan**:

| Nilai | Dipakai untuk | Kenapa jangan "dibulatkan" ke 4px |
| --- | --- | --- |
| `2px` | padding vertikal badge/pill (`2px 8px`) | Badge jadi 17px → 21px (+23%), terlihat gemuk & berat di sebelah teks 11px |
| `5px` | padding vertikal input kecil | Menyeimbangkan `border: 2px` — mengubahnya membuat kontrol terlihat tidak simetris |
| `6px` | gap ikon ↔ teks (47 tempat) | 6→8px melebarkan hampir semua baris UI; UI terasa longgar/"bloated" |
| `7px` | padding vertikal `.nav a` | Dipilih agar tinggi nav tepat 44px dengan font 14px |
| `10px` | padding horizontal kontrol | 10→12px melebarkan tombol secara seragam |
| `14px` | padding horizontal tombol | 14→16px melebarkan tombol secara seragam |
| `1px` | hairline & offset negatif (`margin: -1px`) | Mengubahnya menggeser garis/tepi 1px |

**Aturan praktisnya:** kalau angka ganjil itu muncul karena **ada bilangan
ganjil lain di persamaan** (mis. `border: 2px`, tinggi target `44px`) atau
karena **proporsi optis** (badge ramping, gap rapat), maka **itu benar** —
jangan diubah. Normalisasi buta ke 4px justru **merusak** keseimbangan yang
sudah dipikirkan.

Kalau memang menemukan spacing yang salah, ubah **hanya yang itu**, jelaskan
alasannya, jangan sekalian menyapu seluruh file.

## 📁 Struktur yang Dipakai

```
saung-hadis/
├── public/data/          # chunks, search index, manifest — hasil build, jangan edit manual
├── src/styles/tokens.css # SATU-SATUNYA sumber nilai desain
├── src/core/             # store, router, idb, fetcher
├── src/search/           # worker, normalize, bm25, translit
├── src/features/         # hadith/ sanad/ takhrij/ rawi/ library/
├── pipeline/             # Python, mengolah data mentah → saung_master.db
└── docs/                 # dokumen ini, master spec, ADR, baseline
```

## 🔄 Cara Kerja yang Diharapkan

1. Kalau saya minta audit/periksa sesuatu → **laporkan temuan dulu sebagai
   daftar, jangan langsung ubah kode.**
2. Kalau saya minta perbaikan → **kerjakan satu hal spesifik**, jangan
   sekalian "membereskan" hal lain yang tidak diminta.
3. Setelah selesai satu perubahan, sebutkan file apa saja yang diubah,
   supaya saya bisa cek sebelum lanjut ke perubahan berikutnya.
4. Kalau permintaan saya bertentangan dengan aturan di atas, **beri tahu
   saya dulu**, jangan diam-diam dilanggar atau diam-diam diubah supaya
   "terlihat sesuai".

## ✂️ Perubahan Bedah (Surgical Changes)

> Diadaptasi dari prinsip *andrej-karpathy-skills* (MIT) — disesuaikan dengan
> aturan Saung Hadis.

**Sentuh hanya yang perlu. Bersihkan hanya kekacauanmu sendiri.**

- **Uji setiap baris:** setiap baris yang diubah harus bisa dilacak langsung
  ke permintaan saya. Kalau tidak bisa — jangan diubah.
- **Jangan "memperbaiki" kode sebelahnya.** Jangan rapikan kode, komentar,
  atau format di sekitar perubahan hanya karena sekilas "kurang bagus".
- **Jangan refaktor yang tidak rusak.** Ikuti gaya yang sudah ada, walaupun
  kamu akan menulisnya berbeda.
- **Kalau menemukan kode mati/kode aneh yang tidak berhubungan → sebutkan,
  jangan hapus.** (Sudah sejalan dengan aturan #7: ide/temuan ditulis, tidak
  langsung dikerjakan.)
- **Kalau perubahanmu MEMBUAT kode jadi yatim** (variabel/fungsi/kelas yang
  jadi tidak terpakai gara-gara editmu) → **hapus milikmu itu**, itu tanggung
  jawabmu. Tapi **jangan** hapus kode mati yang sudah ada sebelumnya kecuali
  saya minta.

## ✅ Kriteria Sukses & Verifikasi

> Diadaptasi dari prinsip "Goal-Driven Execution" — melengkapi aturan #3
> (sebutkan file yang diubah).

Sebelum menyatakan pekerjaan selesai, sertakan **cara membuktikannya**:

- **Untuk tugas dengan langkah:** tulis ringkas `langkah → cara verifikasi`,
  lalu jalankan verifikasinya, jangan hanya diklaim.
- **Untuk perbaikan bug:** sebutkan cara memastikan bug-nya benar-benar pergi
  (mis. skenario yang tadi gagal, sekarang berhasil).
- **Untuk perubahan tampilan/CSS:** jalankan pemeriksaan yang tersedia di repo
  ini (`node tools/check-contract.js`, `node --check`, cek brace seimbang,
  hitung teks Arab agar tidak hilang).
- **Jangan mengklaim "sudah beres" tanpa bukti.** Kalau tidak bisa
  memverifikasi sendiri (mis. butuh mata manusia / browser), **katakan terus
  terang** apa yang belum terverifikasi dan apa yang harus saya cek.
- **Kalau verifikasi gagal → laporkan apa adanya**, jangan dibulatkan jadi
  "berhasil sebagian".

## 📌 Fase Saat Ini

> Update baris ini setiap kali pindah fase.

**Fase aktif:** Fase 0 — Audit & Instrumentasi
**Fokus:** mengukur kondisi data dan performa sebelum mengubah apa pun.
**Belum boleh dikerjakan:** fitur baru apa pun dari Fase 2–4 di roadmap.
