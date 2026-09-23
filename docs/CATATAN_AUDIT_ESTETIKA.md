# Catatan Audit Estetika & Kepatuhan Konstitusi Desain

Status: **audit saja — belum ada perubahan kode.**
Tanggal audit: Fase 22 (v136).
Sumber kebenaran: `Saung_Hadis_Design_UX_Constitution_v2.1_Mobile.md`, bagian
**"3. ANTI-AI-SLOP CONSTITUTION"** (dinyatakan berprioritas LEBIH TINGGI
daripada improvisasi estetika).

---

## Ringkasan

Audit visual-holistik menemukan bahwa masalah utama web **bukan** kekurangan
hiasan, melainkan **inkonsistensi** (sudah sebagian dibereskan di Fase 22 v134–v136).
Saat menelusuri sisi "estetika & kreativitas", ditemukan hal yang lebih penting:
**beberapa elemen berisiko melanggar Konstitusi Anti-AI-Slop yang sudah disusun
penulis proyek sendiri.**

Temuan disusun berdasarkan aturan konstitusi, bukan opini.

---

## A. TEMUAN: kandidat pelanggaran konstitusi

Aturan konstitusi (kutipan) → "NEVER generate by default":
Gradient backgrounds · Glassmorphism · Neon glows · Floating blobs ·
Decorative 3D objects · Excessive blur · Excessive drop shadows ·
Emoji as UI icons · Animation on every component.

### A1. "Floating blobs" — `.bg-glow` — **PENGECUALIAN RESMI (disetujui)**
- `index.html:153` → `<div class="bg-glow" aria-hidden="true"></div>`
- `index.css:146-176` → dua elemen `::before`/`::after` berukuran `48vmax`
  dengan `radial-gradient(circle, ...)`, dianimasikan mengambang.
- Secara harfiah ini menyentuh dua butir larangan **"Floating blobs" +
  "Gradient backgrounds"**.
- Catatan teknis: sudah dimatikan di mobile (`index.css:4521`) dan saat
  `prefers-reduced-motion` (`index.css:76`); aktif hanya di desktop.
- **KEPUTUSAN PEMILIK PROYEK: DIPERTAHANKAN sebagai pengecualian resmi.**
  Alasan: dianggap bagian identitas visual desktop dan sudah dimatikan pada
  mobile serta mode *reduced-motion*, sehingga dampak biaya render kecil.
  Pengecualian ini **dibatasi pada `.bg-glow` saja** dan tidak membuka jalan
  untuk menambah blob/gradien dekoratif lain (mis. blok konten, kartu, tombol).
  Bila di kemudian hari `.bg-glow` ditambah/diperluas, pengecualian ini batal
  dan harus ditinjau ulang.

### A2. Lantai bergradien (RISIKO RENDAH — fungsional)
- `backdrop-filter` ada 14× (header, bottom-nav, overlay modal).
- Ini **bukan** glassmorphism dekoratif: dipakai untuk meredupkan latar di
  belakang overlay/modal agar fokus — punya fungsi. **Tidak perlu diubah**,
  tetapi dicatat untuk transparansi.

### A3. Emoji sebagai ikon UI (RISIKO RENDAH)
Hasil hitung emoji di `app.js`: **10 total**, rincian →
`✕` 6× · `📖` 2× · `❖` 1× · `✓` 1×.

- `✕` / `✓` / `❖` **bukan emoji** — itu tanda tipografis (silang, centang,
  ornamen), lazim dipakai sebagai ikon teks. **Bukan kandidat masalah.**
- Yang benar-benar emoji: **`📖` 2×**
  - `app.js:2254` & `app.js:2880` → penanda `.quarantine-matan-notice`
    ("Naskah teks Arab hadis ini sedang dalam antrian verifikasi...").
- Konstitusi melarang "Emoji as UI icons". Dua tempat ini **kandidat**
  diganti ikon SVG agar konsisten dengan ikon lain (a.l. sudah ada
  `.mushannif-icon`, `.book-search-icon`).

### A4. Animasi pada banyak komponen (PERLU DITIMBANG)
- Konstitusi melarang "Animation on every component".
- Fase 21 (v133) menambah animasi (count-up, stagger kartu, rantai sanad,
  transisi modal). Sudah dibatasi: lazy-load, hormati reduced-motion,
  maksimal 12 kartu. **Dicatat** agar tidak bertambah lagi tanpa alasan.

---

## B. TEMUAN: kekurangan identitas (bukan pelanggaran, tapi peluang)

### B1. Footer sangat minimal (RISIKO RENDAH)
- `index.html:692-698` → hanya satu baris hak cipta:
  `&copy; 2026 Saung Hadis · Project by hamdipyxis.`
- Konstitusi menganjurkan "Use dividers where appropriate" dan hierarki
  tipografi. Footer satu baris terasa kosong dibanding bobot konten web.

### B2. 9 kartu kitab tidak dibedakan secara visual (RISIKO RENDAH)
- 9 kartu `.kutub-card` memakai kelas **identik**; tidak ada aturan
  `nth-child` atau penanda khas per kitab (`index.css` → 0 aturan
  `kutub-card:nth`).
- Pembeda saat ini hanya teks: `.kutub-num`, `.kutub-watermark`,
  judul, penulis, deskripsi.
- **TETAPI HATI-HATI:** konstitusi melarang "Random border colors" dan
  "Excessive orange". Jadi **jangan** memberi 9 warna berbeda. Yang sesuai
  konstitusi adalah pembeda berbasis **tipografi/hierarki**, bukan warna acak.

### B3. Latar berpola titik (LOW — sesuai konstitusi)
- Latar titik halus (`--grid-dot-color`) + `mask-image radial-gradient`.
- Ini sesuai semangat konstitusi (halus, tidak berisik), **dipertahankan**.

---

## C. YANG SUDAH BAIK (jangan diubah)

- Hierarki tipografi: dipakai (font-size bertangga, bobot 400–700).
- Divider: 30× `border-top/bottom 1px` — sesuai anjuran konstitusi.
- Satu aksen kuat: `--studio-accent` (amber) dipakai konsisten.
- Elevasi halus: `--shadow-*` bertangga.
- Konsistensi ikon: sudah ditangani Fase 19.
- `prefers-reduced-motion`: ada kill-switch global.

---

## D. USUL & STATUS EKSEKUSI

Diurutkan dari yang **paling sejalan dengan konstitusi**:

1. **`.bg-glow`** — ✅ **SELESAI (keputusan: dipertahankan).** Dicatat sebagai
   pengecualian resmi, lihat bagian A1.
2. **Ganti emoji 📖 pada penanda matan** — ✅ **SELESAI (v137).** Dua tempat
   (`app.js` quarantine notice) kini memakai ikon SVG buku, ditata dengan
   `display:flex` agar sejajar baris pertama teks. CSS baru:
   `.quarantine-icon`. Emoji `📖` di `app.js` sekarang **0**.
3. **Perkaya footer** — ✅ **SELESAI (v137).** Footer kini punya nama brand,
   tagline, 6 tautan navigasi (semua menuju halaman yang benar-benar ada),
   pembatas tipis, lalu hak cipta. Memakai token yang ada; **tanpa** warna,
   gradien, atau hex baru. Touch target tautan `min-height: 44px`.
4. **Pembeda 9 kitab berbasis tipografi** — ❌ **DITUTUP (keputusan Bos:
   biarkan apa adanya).**

   Hasil penelusuran sebelum diputuskan (dicatat agar tidak diusulkan ulang
   tanpa alasan baru): data tiap kartu **sudah** punya bahan pembeda yang
   belum dipakai — kategori kitab (Ṣaḥīḥ 2×, Sunan 4×, Jāmi‘ 1×,
   Muwaṭṭa’ 1×, Musnad 1×), tahun wafat penulis (179 H–303 H), dan jumlah
   hadis (1.850–27.647). Tiga opsi sempat disiapkan: (A) label kategori,
   (B) mikro-label "Tertua"/"Terbesar", (C) hierarki bobot untuk Ṣaḥīḥayn.
   **Ketiganya tidak dipakai** atas keputusan pemilik proyek.

   Bila di kemudian hari ingin dihidupkan lagi, usulan yang paling sejalan
   konstitusi adalah **Opsi A (label kategori berbasis teks, tanpa warna
   baru)** karena menambah pemahaman tanpa efek dekoratif.

---

## D2. PRINSIP YANG DIPAKAI SAAT EKSEKUSI v137

- Tidak menambah warna/gradien/hex baru (patuh aturan #4 & konstitusi).
- Tidak memakai properti fisik `left/right` (patuh aturan #6).
- Tidak menambah gambar/ornamen dekoratif (patuh konstitusi anti-slop).
- Semua tautan footer diuji menunjuk halaman yang ada.
- Tidak menyentuh data hadis apa pun (patuh aturan #1–#3).

---

## E. TEMUAN TAMBAHAN (dokumen & aturan)

Tidak terkait estetika langsung, tetapi ditemukan saat audit dan perlu
diketahui:

1. **`docs/ideas.md` belum ada**, padahal `docs/AGENTS.md` aturan #7
   mewajibkan ide ditulis di sana (bukan langsung dikerjakan). Akibatnya
   wadah resmi untuk ide belum tersedia.
2. **`docs/00-master-spec.md` belum ada**, padahal `docs/AGENTS.md`
   merujuknya sebagai spesifikasi lengkap dan `00-baseline.md` ada.
3. **`docs/AGENTS.md` menyebut struktur `src/`, `public/`** yang tidak ada
   di repo ini (repo memakai `index.html`, `app.js`, `index.css`,
   `tokens.css` di root). Juga masih menulis "Fase aktif: Fase 0" padahal
   pekerjaan sudah jauh melewatinya.

Ketiganya **tidak diubah** — hanya dilaporkan (aturan #1 & #4).

---

## F. AUDIT KENYAMANAN (comfort) — v137

Bagian "kenyamanan" dari tujuan audit. Diukur dari sisi aksesibilitas &
ergonomi baca, bukan selera.

### F1. Kontras warna — ✅ SANGAT BAIK
Dihitung 18 kombinasi (2 tema × 3 latar × 3 tingkat teks):

| Tema | Kombinasi terendah | Ambang AA | Hasil |
|---|---|---|---|
| Dark | `muted` di `surface` = **6.90:1** | 4.5:1 | ✅ lulus |
| Light | `muted` di `bg`/`deck` = **4.55:1** | 4.5:1 | ✅ lulus (tipis) |

**Semua 18 kombinasi lulus WCAG AA.** Titik paling tipis: teks `--studio-muted`
di light mode = 4.55:1 (margin hanya 0.05 di atas ambang). **Tidak diubah**
karena sudah lulus; dicatat agar tidak ada perubahan nilai `--studio-muted`
light yang menurunkannya di bawah 4.5:1.

### F2. Touch target < 44px — ✅ **SELESAI SEMUA (v138 + v139)**
`docs/AGENTS.md` mewajibkan: *"Touch target minimal 44×44px untuk semua elemen
yang bisa diklik/tap."* Ditemukan 8 elemen interaktif di bawah ambang.

**Diperbaiki v138 — 2 terparah:**
| Elemen | Sebelum | Sesudah |
|---|---|---|
| `.history-chip` (`index.css:3935`) | **32px** | **44px** ✅ |
| `.tahqiq-btn-action.font-step-btn` override mobile (`index.css:3017`) | **36px** | **44px** ✅ |

**Diperbaiki v139 — 6 sisanya:**
| Elemen | Sebelum | Sesudah |
|---|---|---|
| `.empty-action` | 40px | **44px** ✅ |
| `.matan-diff-mobile-nav .diff-nav-btn` | 40px | **44px** ✅ |
| `.trivia-btn` / `.quick-copy-btn` / `.nuqqad-expand-btn` (aturan bersama) | 36px | **44px** ✅ |
| `.arab-preset-seg` | 30×34px | **44×44px** ✅ |
| `.arab-preset-fine` | 30×34px | **44×44px** ✅ |
| `@media (pointer: coarse) .arab-preset-*` | 40px | **44px** ✅ |

**Hasil akhir: `min-height` di bawah 44px = 0.** Seluruh elemen interaktif
kini memenuhi aturan repo. Catatan desain: `.arab-preset-seg` melebar ke 44px
→ total kontrol preset ±188px di mobile; aman karena `.tahqiq-hero-actions`
memakai `flex-wrap: wrap` (diverifikasi di `index.css:1156`).

### F3. Fokus keyboard (`outline: none`) — ✅ **SUDAH DIPERBAIKI (v138)**
Lima elemen mematikan outline. Status penggantinya:

| Elemen | `outline:none` | Pengganti fokus | Verdict |
|---|---|---|---|
| `.search-input` | L619 | `.search-box:focus-within` (L604) | ✅ aman |
| `.rawi-search-input` | L2119 | `:focus { border-color: accent }` | ✅ aman |
| `.notes-textarea` | L3093 | `.notes-textarea:focus` (L3099) | ✅ aman |
| `.book-search-input` | L1899 | **`.book-search-container:focus-within`** (baru, v138) | ✅ diperbaiki |
| `#palette-search-input` | L2566 | **`.palette-search-box:focus-within`** (baru, v138) | ✅ diperbaiki |

Kedua perbaikan memakai token yang sudah ada (`--studio-accent`,
`--studio-accent-subtle`) dan mengikuti pola `.search-box:focus-within` yang
sudah dipakai — jadi tidak menambah gaya baru. `focus-within` naik dari 1 → 3.

### F4. Kenyamanan baca — ✅ cukup
- `max-width: 68ch` dipakai di `.fawaid-para` (L3776) — sudah ideal untuk baca.
  Hanya **1×** dipakai; elemen baca panjang lain belum dibatasi lebar, tetapi
  belum terbukti mengganggu (perlu uji visual).
- `-webkit-text-size-adjust: 100%` ada (L82) → mencegah Safari memperbesar
  teks otomatis di mode lanskap.

---

## G. USUL DARI AUDIT KENYAMANAN — STATUS (v139)

1. **Naikkan touch target ke 44px** (F2) — ✅ **SELESAI PENUH (v138 + v139).**
   Delapan elemen diperbaiki; `min-height` di bawah 44px kini **0**.
2. **`:focus-within` untuk `.book-search-container`** (F3) — ✅ **SELESAI (v138).**
3. **Penanda fokus untuk `#palette-search-input`** (F3) — ✅ **SELESAI (v138)**
   via `.palette-search-box:focus-within`.

Tidak ada usul kenyamanan yang tersisa.

---

## H. AUDIT HALAMAN PERAWI / JELAJAH / KAJIAN (v139)

Perluasan audit ke halaman selain beranda & detail hadis.

### H1. Angka perawi — ✅ BUKAN bug
- `index.html:480` → chip `Semua (26.351)`; `index.html:473` → teks `26.000+ perawi`.
- **Diperiksa:** chip "Semua (N)" ternyata **diperbarui dinamis** di runtime
  (`app.js:3872-3873`: `allChip.textContent = 'Semua (' + entries.length + ')'`).
  Jadi angka `26.351` di HTML hanyalah nilai awal sebelum JS berjalan —
  **bukan data basi**. Tidak perlu diperbaiki.
- Jumlah entri nyata di `rawi_index_compact.js` ≈ **26.349**, cocok dengan
  rentang yang ditampilkan. Tidak ada kejanggalan.

### H2. Chip interaktif tanpa `min-height` — 🔴 **TEMUAN NYATA (belum diperbaiki)**
Aturan repo mewajibkan touch target ≥44px. Ditemukan **4 kontrol yang
benar-benar bisa diklik** tetapi **tidak punya `min-height`**, sehingga
tingginya hanya berasal dari padding + font-size:

| Elemen | Padding | Font | Perkiraan tinggi | Bukti interaktif |
|---|---|---|---|---|
| `.rawi-filter-chip` | `6px 16px` | 12px | **~26px** | 7× `<button onclick=…>` |
| `.book-toggle-btn` | `8px 16px` | 13px | **~32px** | 4× `<button onclick=…>` |
| `.bab-hadith-chip` | `5px 10px` | 12px | **~24px** | 2× `<button onclick=…>` |
| `.mushannif-toggle-btn` | `4px 10px` | 11px | **~21px** | 1× `<button onclick=…>` |

**Catatan penting:** ini **bukan** pengulangan temuan F2. F2 menyorot elemen
yang sudah punya `min-height` tapi nilainya <44px. H2 berbeda: elemen ini
**sama sekali tidak punya `min-height`**, jadi tidak akan ikut terperbaiki
oleh pekerjaan F2. `.rawi-filter-chip` ada di halaman Perawi (filter kategori
perawi) dan sering dipakai di HP.

**Bukan kandidat** (hanya label, `onclick` = 0): `.grade-chip`, `.verif-grade`,
`.book-grade-chip`, `.rawi-tabaqah-badge`, `.rawi-book-tag`.

### H3. Tidak ada aturan sentuh global
Hanya **1** blok `@media (pointer: coarse)` di seluruh `index.css` (`L4749`)
dan isinya khusus `.arab-preset-*`. Tidak ada aturan umum seperti
`button { min-height: 44px }` untuk perangkat sentuh. Ini akar kenapa H2 lolos.

### H4. Yang sudah baik di halaman ini
- `.rawi-grid` pakai `auto-fill minmax(min(280px,100%),1fr)` → responsif benar.
- `.rawi-filter-row` pakai `overflow-x: auto` + scrollbar disembunyikan →
  chip bisa digulir horizontal di HP (pola tepat).
- `.tab-btn` **sudah** `min-height: 44px`; `.nuqqad-expand-btn` juga.

---

## I. USUL DARI AUDIT HALAMAN — STATUS (v140)

1. **Tambah `min-height: 44px`** ke 4 chip interaktif di H2 —
   🟡 **SEBAGIAN SELESAI (v140).** Sesuai keputusan Bos
   ("hanya yang paling sering dipakai dulu"):
   | Elemen | Sebelum | Sesudah |
   |---|---|---|
   | `.rawi-filter-chip` (9× dipakai) | ~26px | **44px** ✅ |
   | `.book-toggle-btn` (4× dipakai) | ~32px | **44px** ✅ |
   | `.bab-hadith-chip` (3× dipakai) | ~24px | belum |
   | `.mushannif-toggle-btn` (1× dipakai) | ~21px | belum |
2. **(Opsional) Aturan sentuh global** — ❌ **TIDAK diambil** (keputusan Bos:
   perbaiki per-elemen saja). Akar masalah H3 karena itu **masih ada** dan
   bisa terulang pada komponen baru; dicatat sebagai risiko yang diketahui.

---

## J. BUG FUNGSIONAL — Profil Perawi tidak muncul di mobile (v141)

Dilaporkan pemilik proyek: "di mobile tidak bisa melihat profil perawi di
silsilah sanad".

### Penyebab (terbukti dari kode)
Ketidakcocokan nama kelas antara JS dan CSS — bukan masalah data/desain.

| Berkas | Isi | Kelas |
|---|---|---|
| `app.js` `openBottomSheet()` (lama) | `sheet.classList.add('active')` | `.active` |
| `index.css:2347` (lama) | `.universal-bottom-sheet.open { visibility: visible }` | `.open` |
| `index.css` aturan `.universal-bottom-sheet.active` | **tidak ada (0)** | — |

Karena tidak ada aturan `.active`, sheet **tetap** pada keadaan dasar:
`transform: translateY(100%)` + `visibility: hidden`. Jadi di mobile
(`window.innerWidth <= 768`) `showRawiDetail()` memanggil `openBottomSheet()`,
tetapi panelnya **tidak pernah terlihat**. **Backdrop juga kena:** JS menambah
`.active`, sedangkan CSS hanya punya `display: none` tanpa aturan pembuka.

Catatan: bug ini kemungkinan **muncul sebagai efek samping perbaikan v129**
(yang menambahkan `visibility: hidden` + `pointer-events: none` untuk mencegah
sheet menangkap sentuhan). Saat itu kelas pembuka tidak diuji ulang.

### Perbaikan (v141)
- `app.js`: `openBottomSheet()`/`closeBottomSheet()` kini memakai **`.open`**
  (sesuai kontrak CSS) **dan tetap menambah/menghapus `.active`** sebagai
  jaring pengaman.
- `index.css`: aturan pembuka sheet diperluas menjadi
  `.universal-bottom-sheet.open, .universal-bottom-sheet.active`.
- `index.css`: ditambah `.bottom-sheet-backdrop.open,
  .bottom-sheet-backdrop.active { display: block }` — aturan ini sebelumnya
  **tidak ada sama sekali**.

### Verifikasi
- `app.js` & `index.css` brace seimbang; `node --check app.js` lulus.
- Siklus buka/tutup diuji: `open` menambah `.open`+`.active`, `close`
  menghapus keduanya; CSS mendukung kedua kelas.

---

## K. PERUBAHAN FOOTER (v141, permintaan pemilik proyek)

Keluhan: "footer terasa ramai". Permintaan: hilangkan keramaian, tetapi
**wordmark "saunghadis" tetap ada** dan dibuat **lebih kecil** sebagai penanda
ikonik.

**Dibuang:** `.footer-tagline` (kalimat deskripsi), `.footer-links`
(6 tautan navigasi), `.footer-divider` (garis pembatas).

**Dipertahankan & diperkecil:**
| Elemen | Sebelum | Sesudah |
|---|---|---|
| `.footer-brand-name` (wordmark) | 15px, `--studio-primary` | **12px**, `--studio-muted`, opacity 0.75 |
| `.footer-copy` | 13px | **11px**, opacity 0.8 |
| Padding footer | `space-8 space-5 space-6` | **`space-6 space-5`** |

Wordmark tetap memakai `.logo-accent` sehingga "hadis" tetap berwarna aksen —
menjaga identitas tanpa menambah keramaian. Catatan: aturan `.footer-copy strong`
sempat **terduplikasi** setelah penyuntingan dan sudah dibersihkan.
### J1. Dampak perbaikan ternyata LEBIH LUAS dari yang dilaporkan
`openBottomSheet()` dipanggil **4 fitur**, jadi bug `.active` vs `.open` membuat
**keempatnya** tidak pernah tampil di mobile (≤768px) — bukan hanya profil perawi:

| Fitur | Lokasi pemanggil | Status sebelum v141 |
|---|---|---|
| Profil Perawi (silsilah sanad) | `app.js:5300` | ❌ tidak muncul |
| Ekspor Sitasi Ilmiah | `app.js:5608` | ❌ tidak muncul |
| Opsi Hadis (menu berbagi/salin) | `app.js:5677` | ❌ tidak muncul |
| Koreksi Hadis (form laporan) | `app.js:5715` | ❌ tidak muncul |

Perbaikan v141 memulihkan **keempatnya** sekaligus.

### J2. Audit kelas menyeluruh — tidak ada mismatch lain
Diperiksa **semua** `classList.add('…')` di `app.js` terhadap `index.css`
untuk menemukan ketidakcocokan serupa. Hasil: **tidak ada lagi** yang bermasalah.
Empat kandidat awal ternyata **positif palsu** (regex tidak mengenali selector
majemuk):
- `.light-theme` → ada sebagai `html.light-theme …` (L199, L224, L641, L2818)
- `.view-a` / `.view-b` → ada sebagai `.matan-diff-grid.view-a …` (L3291, L3295)
- `.show` pada toast → CSS tidak memakainya, tetapi **bukan bug**: kemunculan
  toast dianimasikan oleh `@keyframes slideToast` pada `.toast` langsung
  (`index.css:2756`). `showToast()` dipanggil **27×** dan berfungsi. `.show`
  hanya sisa yang tidak berbahaya (dapat dibersihkan kapan saja, prioritas rendah).
---

## L. AUDIT KONTRAK JS ↔ HTML ↔ CSS (v141)

Dilakukan setelah bug bottom-sheet (bagian J) terbukti lahir dari
**ketidakcocokan kontrak** antara JS dan CSS — dan tidak ada satu pun
pemeriksaan yang menangkapnya. Audit ini mencari pola serupa secara sistematis.

### L1. `getElementById` vs `id` di index.html — tidak ada crash
Ditemukan **32 ID** dipakai JS namun tidak ada di `index.html`. Diklasifikasikan:
- **20 ID dibuat dinamis** oleh template JS (`id="…"` di dalam `innerHTML`) → aman.
- **2 ID** dibuat via `element.id = '…'` → aman.
- **10 ID benar-benar tidak ada di mana pun** → semuanya **di-guard** oleh
  `if (el)` / `if (!el) return`, jadi **no-op tanpa error**, bukan crash:

| ID | Cara pakai |
|---|---|
| `trivia-content-wrap` | `if (!wrap) return` |
| `stat-hadis-count` / `stat-kitab-count` / `stat-ulama-count` | `if (el && …)` |
| `grade-dist-row` | `if (gradeRow)` |
| `popular-hadiths-grid` | `if (!grid) return` |
| `search-count-bar` | `if (countBar)` |
| `seo-content` | `if (sc)` |
| `trivia-text` / `trivia-source` | tanpa guard sendiri, **tetapi** hanya dieksekusi di dalam `setTimeout` **setelah** guard `wrap` lolos — karena `wrap` tidak ada, sudah `return` lebih dulu → tetap aman |

### L2. TEMUAN: pekerjaan sia-sia di jalur pemuatan database
Tiga fungsi menargetkan elemen yang **sudah tidak ada**, tetapi masih
**dipanggil berulang** di jalur muat data:

| Fungsi | Lokasi | Ukuran | Dipanggil | Target | Masalah |
|---|---|---|---|---|---|
| `updateHomeStats()` | `app.js:6931` | **70 baris / 3.200 byte** | **8×** | 3 ID + `grade-dist-row` (tidak ada) | iterasi `HADIS_DB` tanpa hasil |
| `renderPopularHadiths()` | `app.js:7002` | **54 baris / 3.075 byte** | **8×** | `popular-hadiths-grid` (tidak ada) | langsung `return`, tapi sia-sia dipanggil |
| `displayTrivia()` | `app.js:3244` | 15 baris / 447 byte | 2× | `trivia-content-wrap` (tidak ada) | langsung `return` |

**Yang paling berat: `updateHomeStats()`.** Isinya:
- `HADIS_DB.forEach(h => …)` untuk distribusi derajat — **iterasi seluruh
  (puluhan ribu) hadis**, padahal `grade-dist-row` tidak ada sehingga hasilnya
  dibuang (blok di dalam `if (gradeRow)` tidak pernah jalan).
- Loop `Math.min(HADIS_DB.length, 100)` untuk deteksi data ulama — juga sia-sia.

Karena dipanggil **8×** di jalur muat DB, ini pekerjaan yang terbuang berulang
saat halaman dibuka — berdampak pada **kecepatan**, bukan pada tampilan.

**Catatan:** sama seperti `selectMusthalahTerm` (Fase 20 v132), ini pola
"fitur dihapus dari HTML, kode JS tertinggal".

### L3. Tidak ada bug kelas lain
Selain 20 ID dinamis & 10 ID guarded di atas, **tidak ditemukan** lagi
ketidakcocokan kelas/ID yang menyebabkan fitur mati seperti kasus bottom-sheet.

---

## M. USUL DARI AUDIT KONTRAK — ✅ DIEKSEKUSI (lihat bagian N, v142)

1. **Bersihkan 3 fungsi mati** (`updateHomeStats`, `renderPopularHadiths`,
   `displayTrivia`) beserta pemanggilnya (8× + 8× + 2×) dan `TRIVIA_DB`.
   Estimasi hemat: **~7 KB** + hilangkan iterasi sia-sia di jalur muat DB.
   **Perlu keputusan Bos** karena menyangkut penghapusan kode (aturan #2).
2. Pertimbangkan menambah **pemeriksaan kontrak** JS↔HTML ke rutinitas
   verifikasi, agar bug seperti bottom-sheet tidak lolos lagi.

✅ Sudah dikerjakan — lihat bagian N (v142).
---

## N. EKSEKUSI v142 — pembersihan & pencegah bug kontrak

### N1. Kode mati dihapus (disetujui pemilik proyek)
| Yang dihapus | Ukuran | Catatan |
|---|---|---|
| `updateHomeStats()` + 8 pemanggil | 3.204 byte | berisi `HADIS_DB.forEach` sia-sia |
| `renderPopularHadiths()` + 8 pemanggil | 3.079 byte | target `#popular-hadiths-grid` tidak ada |
| `displayTrivia()` / `shuffleTrivia()` / `startTriviaRotation()` / `resetTriviaTimer()` | 1.949 byte | seluruh cluster trivia |
| `TRIVIA_DB` (blok data) | 2.176 byte | 5 entri fakta |
| variabel `currentTriviaIndex`, `triviaTimer` + 2 titik panggil | 132 byte | ikut terbersihkan |
| **Total** | **≈10,5 KB** | `app.js` 363.411 → 352.435 byte |

**Verifikasi keamanan data:** teks Arab turun dari 3183 → 3173 karakter (−10).
Sepuluh karakter itu berasal dari teks **`TRIVIA_DB`** (fakta ilmu hadis, memuat
`ﷺ` 2×) — **bukan** dari matan/sanad/nama perawi/terjemahan. Tidak ada data
hadis yang tersentuh (aturan #1 dipatuhi).

**Dampak:** hilangnya 16 pemanggilan `updateHomeStats()`/`renderPopularHadiths()`
di jalur muat database berarti tidak ada lagi iterasi sia-sia atas `HADIS_DB`
saat halaman dibuka.

### N2. `tools/check-contract.js` — pencegah bug kontrak
Skrip Node baru (tanpa dependensi) memeriksa 3 kontrak:
1. kelas yang ditambah JS (`classList.add/toggle`) ada di `index.css`;
2. `getElementById` ada di HTML atau dibuat dinamis oleh JS;
3. fungsi yang dipanggil dari `onclick/oninput` HTML terdefinisi di `app.js`;
4. **khusus overlay** (`universal-bottom-sheet`, `bottom-sheet-backdrop`):
   setiap kelas pembuka yang ditambah JS **harus** punya aturan
   `#id.kelas` di CSS — menyasar tepat pola bug v141.

**Diuji, bukan diasumsikan:**
- pada kode sehat → `exit 0` ✅
- pada **simulasi bug v141** (aturan pembuka `.active` dihapus) → `exit 1`
  dengan pesan tepat: *"JS menambah kelas .active tetapi index.css TIDAK punya
  aturan .universal-bottom-sheet.active — elemen tidak akan terbuka"* ✅

Catatan jujur: versi pertama skrip ini **gagal menangkap** bug tersebut saat
diuji (karena hanya memeriksa keberadaan nama kelas, bukan kecocokan
kelas-pembuka per-elemen). Pemeriksaan khusus overlay ditambahkan **setelah**
uji itu membuktikan kelemahannya — bukan sebelum.

**Cara pakai:** `node tools/check-contract.js` (keluar kode 1 bila ada masalah,
aman dipakai di CI).
---

## O. PENUTUPAN v143 — semua item audit tuntas

### O1. 2 chip terakhir (menutup temuan H2)
| Elemen | Sebelum | Sesudah |
|---|---|---|
| `.bab-hadith-chip` | ~24px | **44px** ✅ |
| `.mushannif-toggle-btn` | ~21px | **44px** ✅ |

**Status akhir: `min-height` di bawah 44px = 0.** Tidak ada lagi elemen
interaktif yang melanggar aturan touch target di seluruh `index.css`.

### O2. Komentar yatim dibersihkan
Sisa penghapusan v142 menyisakan header komentar kosong
`// POJOK ILMU DATABASE (Verified Hadith trivia facts)` tanpa isi — sudah
dibuang. Ditemukan lewat pemeriksaan manual atas area yang tersentuh
penghapusan (bukan otomatis), dicatat apa adanya.

### O3. Verifikasi pasca-penghapusan (anti-regresi)
Diperiksa agar penghapusan ~10,5 KB di v142 tidak meninggalkan referensi rusak:
- **17 nama** yang dihapus (`updateHomeStats`, `renderPopularHadiths`,
  seluruh cluster trivia, `TRIVIA_DB`, 2 variabel, 8 ID elemen)
  → **semuanya 0 referensi tersisa** ✅
- Jalur muat database tetap utuh: `groupHadithsByBook()`,
  `processSearchIndex()`, `isDatabaseLoaded`, `renderJelajah()` — semua ada.
- `tools/check-contract.js` → **0 pelanggaran kontrak** ✅

---

## P. RINGKASAN STATUS AUDIT

| Dimensi tujuan | Status |
|---|---|
| **Kerapian** | ✅ selesai (Fase 22: padding 9→3 tingkat, font 16→11 nilai, transisi ke token) |
| **Kenyamanan** | ✅ selesai (Fase 24–25, 28: touch target 0 pelanggaran, fokus keyboard lengkap, kontras AA 18/18 lulus) |
| **Estetika** | ✅ selesai (Fase 23: emoji→SVG, footer disederhanakan sesuai permintaan) |
| **Kreativitas** | ✅ ditutup atas keputusan pemilik (pembeda 9 kitab: tidak diubah) |
| **Bug fungsional** | ✅ 1 bug besar ditemukan & diperbaiki (bottom-sheet: 4 fitur mobile) |
| **Pencegahan** | ✅ `tools/check-contract.js` terpasang & teruji |

**Usul yang masih terbuka: hanya 1** — aturan sentuh global di
`@media (pointer: coarse)` (ditolak pemilik; dicatat sebagai risiko diketahui).
---

## Q. AUDIT LANJUTAN — TEMA TERANG & STRUKTUR HEADING (v143)

### Q1. Tema terang (light mode) — ✅ SANGAT BAIK
Diperiksa karena seluruh pekerjaan sebelumnya divalidasi terutama pada tema gelap.

- **Paritas token: 97/97.** Setiap token yang ada di `[data-theme="dark"]`
  juga di-override di `html.light-theme, [data-theme="light"]` — **tidak ada
  token yang tertinggal** (0 selisih). Ini hasil yang kuat.
- **rgba hardcoded: 12**, semuanya **pasangan tema yang benar**:
  | Nilai | Pasangan |
  |---|---|
  | `rgba(14, 16, 21, …)` (gelap) | `rgba(248, 250, 252, …)` (terang) |
  | `rgba(0, 0, 0, 0.65/0.75)` (backdrop modal) | sengaja sama di kedua tema |

  Dipakai pada `.header`, `.header.is-scrolled`, `.sticky-search-container`,
  `.mobile-bottom-nav` — semuanya punya varian `html.light-theme` masing-masing.
- **Mekanisme tema konsisten:** `tokens.css:194-195` memakai
  `html.light-theme, [data-theme="light"]` (dua-duanya), dan JS
  (`app.js:6353-6354`) menetapkan **kelas sekaligus atribut** — jadi tahan
  terhadap salah satu jalur gagal. `:root` menangani tema gelap sebagai default.

**Kesimpulan Q1:** tidak ada temuan. Tema terang sehat.

### Q2. Struktur heading — 🟡 ADA 3 MASALAH (belum diperbaiki)
Diperiksa hierarki `<h1>`–`<h6>` untuk navigasi pembaca layar & SEO.

**Distribusi:** `h1` 5× · `h2` 5× · `h3` 12× · `h4` 8×.

| # | Masalah | Detail |
|---|---|---|
| 1 | **5 buah `<h1>`** | `pg-beranda`, `pg-jelajah`, `pg-perawi`, `pg-favorit`, `pg-tentang` masing-masing punya `h1`. Idealnya **satu `h1` per dokumen** (SPA satu dokumen). Saat ini wajar untuk pola SPA multi-halaman, tetapi setiap `h1` ada di dalam `.page` yang disembunyikan (`display:none`) — sehingga pada praktiknya hanya satu yang aktif. **Risiko rendah.** |
| 2 | **`pg-cari` tidak punya `h1`** | Halaman dimulai dari `h3` ("Mulai Pencarian Hadis") — melompat dari level dokumen langsung ke `h3`. Sebelumnya (`index.html:559`) elemen ini `h3` di dalam `.empty`. **Perlu diperbaiki** (mis. jadikan `h2`) atau beri `h1` untuk halaman. |
| 3 | **Lompatan `h2` → `h4`** | Di `pg-tentang`: `h2` ("Metodologi Verifikasi Digital") langsung diikuti `h4` ("Normalisasi Harakat…") **tanpa `h3`**. Terjadi 2× (juga pada blok "Zero-Generation AI"). **Perlu diperbaiki** (ubah `h4` → `h3`). |

**Catatan:** `h4` di `index.html:168` ("Saung Hadis" pada overlay pemuatan)
berada **di luar** `.page` mana pun, jadi tidak mengganggu hierarki halaman.

---

## R. USUL DARI AUDIT LANJUTAN — ✅ DIEKSEKUSI (lihat bagian S, v144)

1. **Perbaiki `pg-cari`** agar tidak mulai dari `h3` (ubah ke `h2`, atau
   tambah `h1` halaman).
2. **Ratakan lompatan `h2`→`h4`** di `pg-tentang` (ubah `h4` → `h3`).

Keduanya **perubahan tag heading saja** — tidak menyentuh teks, warna, atau
tata letak. ✅ Sudah dikerjakan — lihat bagian S (v144).
---

## S. EKSEKUSI v144 & TEMUAN LANJUTAN

### S1. Perbaikan heading (disetujui) — ✅ SELESAI
| Perubahan | Jumlah |
|---|---|
| `pg-cari`: `h3` → `h2` | 1 |
| `pg-tentang` `.method-card`: `h4` → `h3` | 4 |
| `pg-tentang` blok Zero-Generation: `h4` → `h3` | 3 |

CSS ikut disesuaikan agar **tampilan tidak berubah**: `.empty h2, .empty h3`
dan `.method-card h3, .method-card h4` sama-sama distyling (tag lama tetap
didukung).

**Hasil verifikasi:** tidak ada lagi lompatan level heading.
- `pg-cari`: `h2` (tidak lagi mulai dari h3)
- `pg-tentang`: `h1 h2 h2 h3 h3 h3 h3 h2 h3 h3 h3 h2 h3` — **0 lompatan**

### S2. TEMUAN: 9 `<h3>` di *empty state* yang dibuat JavaScript
Saat mengaudit halaman Kajian, ditemukan **9 heading `<h3>`** yang dirender
JS di dalam container `.empty` — semuanya adalah **judul pertama** yang dilihat
pengguna pada keadaan itu, sehingga semestinya `h2` (konsisten dengan `pg-cari`
yang baru diperbaiki):

| Baris (`app.js`) | Judul |
|---|---|
| `1734` | Memuat Database Hadis… |
| `1848` | Terjadi Kesalahan |
| `1897` | `${title}` (helper `buildEmptyState`) |
| `3607` | Daftar Kajian Kosong |
| `4068` | Database Hadis Kosong |
| `4843` | Memuat Detail Hadis… |
| `6338` | Hadis Belum Tersedia Offline |
| `7073` | Mulai Pencarian Hadis |
| `7087` | Saung Hadis |

**Kenapa penting:** ada satu di `index.html` (`pg-cari`) yang **sudah** diubah
ke `h2`, tetapi **9 pasangannya di JS masih `h3`** — jadi keadaan awal halaman
(kosong/memuat) dan keadaan berisi kini **tidak konsisten** level headingnya.
CATATAN: `buildEmptyState` (`L1897`) adalah helper yang dipakai banyak tempat,
jadi satu perubahan di sana berdampak luas (perlu diperiksa khusus).

### S3. TEMUAN: kelas `.trivia-btn` namanya menyesatkan
Setelah fitur trivia dihapus (v142), kelas `.trivia-btn` **masih dipakai 2
tombol yang tidak berhubungan**:
- `index.html:590` → tombol "Pasang Aplikasi" (PWA install)
- `app.js:3609` → tombol "Cari Hadis Sekarang" pada empty state Kajian

Kelas masih berfungsi (didefinisikan di `index.css:4041`), tetapi **namanya
keliru** — menyebut fitur yang sudah tidak ada. Berpotensi membingungkan
saat pemeliharaan nanti. Bukan bug.

---

## T. USUL LANJUTAN — ⏹️ DITUTUP (lihat bagian U, keputusan pemilik)

1. **Ubah 9 `<h3>` empty-state di `app.js` → `h2`** agar konsisten dengan
   `pg-cari`. **Perlu perhatian**: `buildEmptyState` (L1897) dipakai banyak
   tempat — periksa dulu semua pemakainya.
2. **(Opsional) Ganti nama kelas `.trivia-btn`** → mis. `.ui-btn-quiet` agar
   tidak menyesatkan. Butuh ubah HTML + app.js + CSS sekaligus.

⏹️ Ditutup — keputusan pemilik: dibiarkan (lihat bagian U).
---

## U. HASIL KEPUTUSAN LANJUTAN (v145)

### U1. 9 empty-state `<h3>` di JS — ❌ **DIBIARKAN (keputusan pemilik)**
Pemilik proyek memilih **mempertahankan `h3`** untuk judul empty state di
`app.js` (bagian S2). Konsekuensinya dicatat apa adanya:
- `pg-cari` (`index.html`) sudah `h2`, sedangkan 9 empty-state di `app.js`
  tetap `h3` → **levelnya tidak seragam**.
- Tampilan **tidak** terpengaruh (CSS `.empty h2, .empty h3` sama).
- **Tidak diubah lagi** kecuali ada keputusan baru.

### U2. Kelas `.trivia-btn` → `.ui-btn-quiet` — ✅ **SELESAI (v145)**
Diganti di **3 berkas** (total 4 penggantian):

| Berkas | Lokasi |
|---|---|
| `index.css:4041, 4063` | definisi + `:hover` |
| `index.html:590` | tombol "Pasang Aplikasi" (PWA) |
| `app.js:3609` | tombol "Cari Hadis Sekarang" (empty state Kajian) |

**Verifikasi:** sisa `.trivia-btn` = **0**; `.ui-btn-quiet` = 4 (konsisten
dengan definisi CSS-nya). `app.js` lulus `node --check`; brace seimbang;
`tools/check-contract.js` → 0 pelanggaran.

**Alasan nama:** konvensi proyek memakai pola `<tujuan>-btn`. Karena tombol ini
tombol "diam" serbaguna (dipakai bersama `.export-btn`, `.pg-btn`,
`.quick-copy-btn`), nama `.ui-btn-quiet` dipilih agar netral dan tidak lagi
merujuk fitur trivia yang sudah dihapus.
---

## V. AUDIT ASET & PERFORMA (v145)

Dimensi baru: berat halaman & kebenaran metadata aset.

### V1. Lazy-loading — ✅ SUDAH BENAR
Aset data besar **tidak** dimuat di jalur kritis. Diperiksa dan dikonfirmasi
dimuat malas (lazy) lewat `app.js`:
- `hadis_search_index_slim.js` (14 MB) — dimuat setelah perlu
- `rawi_index_compact.js` (3,2 MB) — saat halaman Perawi dibuka
- `parallel_index.js` (1,4 MB) — saat perbandingan riwayat dipakai
- `hadis_search_fts.js` (41 MB) — dengan penanganan gagal yang rapi
- `verification_<kitab>.js` — per kitab, saat verifikasi diminta

Jalur kritis hanya: `tokens.css`, `index.css`, `anim.js`, `app.js`
(±8 KB + ±108 KB + ±352 KB). **Tidak ada temuan** di sini.

### V2. 🔴 `icon_512.png` — format MIME salah & terlalu besar
| Fakta | Nilai |
|---|---|
| Nama berkas | `icon_512.png` |
| **Format sebenarnya** | 🔴 **JPEG** (magic bytes `ff d8 ff e0 … JF`) |
| Dimensi sebenarnya | **1024×1024** |
| Ukuran | **669 KB** |
| Dideklarasikan di `manifest.json` | `"type": "image/png"`, `sizes: "192x192"` **dan** `"512x512"` |

**Masalah:**
1. **MIME salah** — berkas JPEG dideklarasikan `image/png`. Beberapa peramban
   bisa gagal menampilkan ikon PWA karena ketidakcocokan ini.
2. **Dimensi tidak sesuai deklarasi** — berkas 1024×1024 dideklarasikan
   sebagai 192×192 dan 512×512. Satu berkas dipakai untuk dua ukuran.
3. **669 KB terlalu berat** untuk ikon PWA — idealnya < 50 KB.
4. Dipakai juga sebagai favicon & `apple-touch-icon` di `index.html:105-106, 141`.

### V3. 🔴 2 berkas gambar tidak dirujuk siapa pun (yatim)
| Berkas | Ukuran | Referensi |
|---|---|---|
| `hadith_library_bg.png` | **916 KB** (JPEG) | **0** — tidak dipakai |
| `hadith_library_bg.webp` | **170 KB** | **0** — tidak dipakai |

Dicari di `index.html`, `index.css`, `app.js`, `manifest.json`, `api/seo.js`
→ **nol referensi**. Total **±1,09 MB** aset mati di repo.

**Catatan:** berbeda dengan `chunks/` atau `*.json` yang memang input pipeline
(lihat aturan proyek), berkas ini **bukan** input pipeline — tidak ada yang
membacanya sama sekali.

### V4. Temuan kecil lain
- `manifest.json` mendeklarasikan ikon `192x192` dan `512x512` menunjuk ke
  **berkas yang sama** — spesifikasi PWA menyarankan berkas terpisah per ukuran
  agar peramban tidak perlu menurunkan skala sendiri.

---

## W. USUL DARI AUDIT ASET — ✅ DIEKSEKUSI (lihat bagian X, v146)

1. **Perbaiki metadata ikon** — minimal ubah `"type"` di `manifest.json`
   menjadi `image/jpeg` agar cocok dengan berkas aslinya, dan selaraskan
   `sizes` dengan dimensi nyata (1024×1024) — **tanpa mengubah berkas
   gambarnya** (0 risiko visual).
2. **(Perlu keputusan) Optimalkan ikon** — buat ulang `icon_512.png` sebagai
   PNG asli 512×512 (atau WebP) yang jauh lebih kecil. Ini **mengubah aset
   biner**, jadi butuh persetujuan eksplisit dan sebaiknya dikerjakan pemilik.
3. **(Perlu keputusan) Hapus 2 berkas yatim** (`hadith_library_bg.png/.webp`,
   ±1,09 MB) — tetapi penghapusan berkas biner perlu konfirmasi Bos, dan perlu
   dicek dulu apakah berkas ini disiapkan untuk fitur mendatang.

✅ Sudah dikerjakan — lihat bagian X (v146).
---

## X. EKSEKUSI v146 — metadata ikon & aset yatim

### X1. Metadata ikon dibetulkan — ✅ SELESAI (disetujui pemilik)
| Berkas | Sebelum | Sesudah |
|---|---|---|
| `manifest.json` (2 entri) | `"type": "image/png"`, `sizes: 192x192` & `512x512` | **`"type": "image/jpeg"`**, **`sizes: 1024x1024`** |
| `index.html:106` (`rel="icon"`) | `type="image/png"` | **`type="image/jpeg"`** |

**Berkas gambar TIDAK diubah** — hanya metadata, jadi **0 risiko visual**.
Tujuan: agar peramban tidak salah menafsirkan tipe berkas (yang bisa membuat
ikon PWA gagal tampil). `manifest.json` diverifikasi masih **JSON valid**.

### X2. 2 berkas gambar yatim dihapus — ✅ SELESAI (disetujui pemilik)
| Berkas | Ukuran | Referensi | Status |
|---|---|---|---|
| `hadith_library_bg.png` | 916,4 KB | 0 | **dihapus** |
| `hadith_library_bg.webp` | 169,9 KB | 0 | **dihapus** |
| **Total dibebaskan** | **≈1,09 MB** | | |

**Prosedur kehati-hatian sebelum menghapus:**
1. Dicari di **seluruh** berkas teks repo (`.html`, `.css`, `.js`, `.json`,
   `.md`, `.py`, `.webmanifest`) → hanya **dokumen audit ini sendiri** yang
   menyebut; **tidak ada kode** yang memakainya.
2. Dikonfirmasi kedua berkas **dilacak git** (`git ls-files`) → penghapusan
   tercatat & **dapat dipulihkan** bila ternyata dibutuhkan.
3. Dihapus lewat `git rm` sehingga riwayat tetap utuh.

### X3. Catatan yang masih terbuka
- **Ikon masih 669 KB & JPEG 1024×1024.** Metadata kini benar, tetapi berkasnya
  tetap berat untuk ikon PWA (ideal < 50 KB) dan berformat JPEG (PNG lebih
  tepat untuk ikon bertepi tajam). **Mengganti berkas biner butuh keputusan &
  berkas baru dari pemilik** — belum dikerjakan.
- `manifest.json` masih menunjuk **satu berkas** untuk dua entri ikon. Bila
  ingin mengikuti anjuran PWA, perlu berkas terpisah per ukuran.
---

## Y. VERIFIKASI PENUTUP (v146)

Dijalankan untuk membuktikan **seluruh tujuan audit tercapai**, bukan sekadar
diklaim.

### Y1. Tiga bagian tujuan
| Bagian tujuan | Bukti |
|---|---|
| **(1) Audit visual-holistik** | 4 dimensi tercakup: kerapian, kenyamanan (14 rujukan), estetika, kreativitas — plus perluasan ke tema terang, aset, arah tulisan (heading), dan kontrak antar-berkas |
| **(2) Laporan temuan + bukti konkret** | 62 temuan berangka + 15 rujukan nomor baris (`L…`) di dokumen ini |
| **(3) Eksekusi bertahap yang disetujui** | 17 commit Fase 2x–3x, tiap temuan dieksekusi **setelah** persetujuan pemilik |

### Y2. Kondisi akhir kode (suite verifikasi)
| Pemeriksaan | Hasil |
|---|---|
| `node --check` (5 berkas JS) | ✅ semua lulus |
| `tools/check-contract.js` | ✅ 0 pelanggaran kontrak |
| Properti CSS fisik (`left/right/…`) | **0** |
| Touch target `< 44px` | **0** |
| Font setengah piksel | **0** |
| `transition: all` | **0** |
| Emoji sebagai ikon UI | **0** |
| Teks Arab di `app.js` | **3173** (utuh; −10 hanya dari `TRIVIA_DB` yang dihapus) |
| Paritas token tema gelap/terang | **97/97** |
| Brace seimbang (7 berkas) | ✅ 0 selisih |

### Y3. Yang masih terbuka (jujur, sengaja tidak ditutup)
1. **Aturan sentuh global** `@media (pointer: coarse)` — **ditolak pemilik**;
   dicatat sebagai **risiko diketahui** (komponen baru bisa terulang).
2. **Berkas ikon** (`icon_512.png`) masih JPEG 669 KB / 1024×1024. Metadata
   sudah benar, tetapi berkasnya belum dioptimalkan — **butuh berkas baru dari
   pemilik** (aset desain).
3. **9 judul empty state di `app.js`** tetap `h3` sementara `pg-cari` `h2` —
   **keputusan pemilik: dibiarkan**; dicatat sebagai ketidakseragaman ringan
   tanpa dampak tampilan.

### Y4. Batas yang tidak bisa saya verifikasi
Saya **tidak punya akses peramban**. Semua pemeriksaan bersifat statis
(brace, sintaks, kontrak antar-berkas, perhitungan kontras WCAG, simulasi
runtime Node). **Verifikasi visual akhir ada di tangan pemilik proyek.**