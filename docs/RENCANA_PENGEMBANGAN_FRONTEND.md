# Rencana Pengembangan Frontend — Saung Hadis

> Dokumen saran (roadmap) hasil audit UI/UX Fase 1–16 (v111 → v127).
> Status per penulisan: stabil, tanpa dependency eksternal, vanilla JS + CSS.

---

## 1. Ringkasan Kondisi Saat Ini

| Aspek | Status |
|---|---|
| Arsitektur | Static PWA, vanilla JS (`app.js` ~7.7k baris), 2 file CSS (token + index) |
| Design system | Token-driven (`tokens.css` single source of truth), 0 hardcode warna/radius |
| Aksesibilitas | `:focus-visible` global, `prefers-reduced-motion`, `aria-label` |
| Performa | Cache aktif (ETag/304), Brotli Vercel, lucide (beban mati) dihapus |
| Data | 38.932 hadis; index ringkas (< 100 char) + FTS 41 MB (lazy 60 s) |
| Script terbesar | `app.js` 355 KB (unminified) |

---

## 2. Prioritas Tinggi (berdampak besar)

### 2.1 Lazy-render kartu panjang (`content-visibility`)
Kartu hasil & daftar kitab bisa puluhan. Browser tetap merender yang offscreen.
```css
.result-card, .kutub-card, .rawi-card {
  content-visibility: auto;
  contain-intrinsic-size: 220px; /* estimasi tinggi */
}
```
**Dampak:** scroll lebih mulus, FPS naik di daftar panjang. **Risiko:** rendah.

### 2.2 Pisah `app.js` jadi modul (build step gratis, tanpa framework)
Saat ini 1 file 355 KB. Bisa dipecah: `search.js`, `sanad.js`, `rawi.js`,
`ui.js`, `data.js` lalu digabung balik lewat bundler sederhana (esbuild —
gratis, open source) **hanya untuk produksi**.
**Dampak:** kode lebih mudah dirawat; parsing awal lebih cepat bila di-split.
**Catatan:** melanggar aturan "tanpa toolchain" saat ini → **butuh persetujuan**.

### 2.3 Debounce pencarian
Tambahkan debounce 250 ms pada input search agar filter 38.932 data tidak
dijalankan tiap ketikan.
```js
let t; input.addEventListener('input', e => {
  clearTimeout(t);
  t = setTimeout(() => runSearch(e.target.value), 250);
});
```
**Dampak:** ketikan terasa ringan, hemat CPU.

### 2.4 Kritikal CSS inline (above-the-fold)
Inline-kan style hero + header agar tampilan awal muncul tanpa menunggu
`index.css` (98 KB). Setelah CSS utama termuat, sisanya dihapus.
**Dampak:** First Contentful Paint lebih cepat.

---

## 3. Prioritas Menengah (kualitas visual)

### 3.1 Sistem skeleton yang konsisten
Sudah ada `.skeleton-card`, tapi belum dipakai seragam. Terapkan skeleton
pada: hasil pencarian, kartu rawi, daftar kitab, panel sanad.

### 3.2 Empty state yang informatif
Tambahkan **aksi** pada empty state (bukan hanya pesan): "Coba kata kunci
lain", "Hapus filter", tombol ke Jelajah Bab.

### 3.3 Transisi antar halaman (view transition)
Pakai **View Transitions API** (native, gratis) untuk perpindahan halaman:
```js
if (document.startViewTransition) {
  document.startViewTransition(() => showPage(target));
}
```
**Dampak:** perpindahan terasa lebih halus & modern. Fallback otomatis.

### 3.4 Konsistensi ikon
Ada 74 SVG inline campur (sebagian `stroke-width` beda). Standarkan:
`width/height 16`, `stroke-width 2`, `viewBox 0 0 24 24`.

### 3.5 Mode baca (reading mode) yang lebih matang
Focus Mode sudah ada. Kembangkan: kontrol ukuran font persisten (localStorage),
tema sepia, dan posisi scroll tersimpan.

---

## 4. Prioritas Rendah (nice-to-have)

| Ide | Manfaat | Catatan |
|---|---|---|
| PWA offline penuh | Bisa dipakai tanpa internet | Perlu cache chunk lebih agresif |
| Pencarian suara | Input tanpa ketik | Butuh Web Speech API (gratis) |
| Riwayat baca | Kembali ke hadis terakhir | localStorage ringan |
| Keyboard Arab layout alternatif | Pengguna non-QWERTY | Opsi layout |
| Ekspor ke PDF/DOCX | Untuk riset | Butuh lib (melanggar aturan) |
| Shortcut keyboard lengkap | Navigasi cepat desktop | Sudah ada Ctrl+K |

---

## 5. Kualitas Kode & Pemeliharaan

1. **Satukan blok `@media (max-width: 480px)`** — saat ini ada 3 blok
   terpisah (rapikan agar mudah dicari).
2. **Audit berkala dead CSS/JS** — pakai `audit-dead.js` (sudah dibuat
   di Fase 14) setiap kali selesai fitur baru.
3. **Jaga 0-token-hantu** — setiap `var(--x)` wajib terdefinisi di
   `tokens.css` (dark + light).
4. **Selalu escape data** — `escapeHtml()` untuk teks, escape kutip untuk
   atribut `onclick` (sudah diterapkan di orb-chain).
5. **Uji 2 mode**: dark & light, desktop & mobile, reduced-motion.

---

## 6. Checklist QA Sebelum Rilis

- [ ] Brace CSS seimbang (`{` = `}`)
- [ ] `node --check app.js` lolos
- [ ] Arab utuh (hitung karakter `[\u0600-\u06FF]`)
- [ ] 0 token hantu
- [ ] Versi `?v=` sinkron di 4 titik (tokens, index.css, app.js, EXPECTED_SW)
- [ ] Cek overflow horizontal (mobile 320/360/390/414 px)
- [ ] Cek notif/toast, modal, bottom-sheet tampil wajar
- [ ] Cek pencarian Arab & Indonesia (dengan/tanpa harakat)
- [ ] Cek pohon sanad (desktop & mobile)

---

## 7. Catatan Teknis Penting (jangan diulang)

| Pernah Salah | Pelajaran |
|---|---|
| Menambah SVG buku di atas dot grid | Pahami maksud dulu sebelum eksekusi |
| `Set-Content -Encoding utf8` merusak Arab | **Wajib** `.NET WriteAllText` + `UTF8Encoding($false)` |
| `SVG` tanpa width/height | Selalu batasi ukuran (cegah kotak raksasa) |
| `transition: all` | Ganti properti spesifik (performa) |
| Kirim seluruh DB ke Worker | Kirim field yang perlu saja |
| Hapus `.json` data | **Bukan sampah** — dipakai pipeline Python |

---

## 8. CATATAN PENTING: `docs/AGENTS.md` vs Struktur Nyata

`docs/AGENTS.md` menyebut struktur `src/core/`, `src/search/`, `src/features/`,
`src/styles/tokens.css`, `public/data/`. **Struktur itu BELUM ADA** di repo ini —
yang ada saat ini **flat** di root:

```
saung-hadis/
├── app.js          # logika utama (vanilla, ~7.7k baris)
├── index.css       # gaya utama
├── tokens.css      # SATU-SATUNYA sumber nilai desain (setara src/styles/tokens.css)
├── index.html      # shell
├── searchWorker.js # pencarian (Web Worker)
├── sw.js           # service worker
├── chunks/         # data sanad per 500 hadis
├── data/           # saung_master.db (IMMUTABLE)
├── pipeline/       # Python: olah data mentah → DB
└── docs/           # dokumen
```

### Status kepatuhan aturan AGENTS.md (audit terakhir)
| Aturan | Status |
|---|---|
| #4 Tanpa hardcode warna | ✅ patuh (2 hex hanya di `mask-image`, wajib) |
| #6 Tanpa properti fisik (`left/right`) | ✅ patuh (0) |
| Teks Arab `line-height ≥ 2.2` | ✅ patuh (0 pelanggaran) |
| #3 Hindari `innerHTML` untuk data | ⚠️ `escapeHtml` dipakai 119×; perlu audit berkelanjutan |
| #5 Tanpa framework besar | ✅ patuh (vanilla murni) |
| "Satu file = satu tanggung jawab" | ⚠️ `app.js` 7.7k baris — **melanggar semangat** aturan ini |

### Rekomendasi
1. **Klarifikasi ke Bos:** apakah refactor ke struktur `src/` akan dilakukan?
   Kalau ya, ini pekerjaan besar (butuh rencana migrasi bertahap).
2. Sementara tetap flat — **jangan** buat struktur `src/` setengah-setengah.
3. Update `docs/AGENTS.md` agar mencerminkan struktur nyata, atau tandai
   bagian struktur sebagai "target / belum diterapkan".
4. Fase aktif di AGENTS.md masih tertulis "Fase 0 — Audit & Instrumentasi",
   padahal pekerjaan sudah jauh melewatinya — **perlu diperbarui**.
