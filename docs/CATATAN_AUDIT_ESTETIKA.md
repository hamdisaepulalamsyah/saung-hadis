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
4. **Pembeda 9 kitab berbasis tipografi** — ⏸️ **BELUM dikerjakan**
   (menunggu keputusan Bos).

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
