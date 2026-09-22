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

## D. USUL (menunggu persetujuan — TIDAK dieksekusi)

Diurutkan dari yang **paling sejalan dengan konstitusi**:

1. **Uji/hapus `.bg-glow`** — karena menyentuh 2 butir larangan
   ("Floating blobs" + "Gradient backgrounds"). Keputusan ada di pemilik
   proyek; kalau tetap dipertahankan, sebaiknya diberi alasan eksplisit
   dalam dokumen ini.
2. **Ganti emoji 📖 pada penanda matan** dengan ikon SVG agar konsisten
   dan patuh "consistent iconography".
3. **Perkaya footer** memakai divider + hierarki teks (sesuai anjuran
   konstitusi), tanpa menambah warna/gradien baru.
4. **Pembeda 9 kitab berbasis tipografi** (mis. bobot/ukuran/garis aksen
   tunggal), **bukan** warna-warni.

Setiap butir di atas **belum dikerjakan** dan menunggu keputusan Bos.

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
