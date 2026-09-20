# Saung Hadis — Kitab Panduan Induk

**Master Product & Engineering Specification**
Versi 1.0 · Status: Baseline Architecture · Pemilik Produk: Hamdi Saepul Alamsyah

> *"Saung"* — tempat bernaung yang sederhana bentuknya, namun teduh, jujur, dan dekat dengan tanah. Dokumen ini adalah fondasi agar Saung Hadis tumbuh sebagai instrumen ilmiah yang presisi, bukan sekadar aplikasi hadis yang ramai fitur.

---

## Daftar Isi

1. [PRD — Product Requirements Document](#bagian-1--prd)
2. [TRD — Technical Requirements Document](#bagian-2--trd)
3. [Appsflow & User Journey Map](#bagian-3--appsflow--user-journey-map)
4. [UI/UX Design Brief & Design System](#bagian-4--uiux-design-brief--design-system)
5. [Database & Data Schema Specification](#bagian-5--database--data-schema-specification)
6. [Phased Implementation Roadmap](#bagian-6--phased-implementation-roadmap)
7. [Lampiran](#lampiran)

---

# BAGIAN 1 — PRD

## 1.1 Executive Summary

Saung Hadis adalah ensiklopedia, mesin verifikasi sanad, dan perangkat takhrīj digital berbasis **Kutubut Tis'ah**, dijalankan sepenuhnya sebagai aplikasi statis + client-side database. Produk ini menggabungkan tiga hal yang selama ini terpisah di ekosistem digital Islam Indonesia:

| Yang sudah ada di luar | Kekurangannya | Posisi Saung Hadis |
|---|---|---|
| Aplikasi hadis populer berbahasa Indonesia | Hanya matan + terjemah, tanpa sanad, tanpa derajat, tanpa takhrij | Menyediakan lapisan ilmiah penuh |
| Dorar.net / Shamela | Sangat kaya tapi berbahasa Arab penuh, UX berat, kurva belajar tinggi | UX modern, bilingual, mobile-first |
| Aplikasi hadis berbasis LLM | Rawan halusinasi; teks hadis bisa "dikarang" model | **Zero-generation policy**: tidak ada satu huruf matan pun yang berasal dari model bahasa |

**Posisi pasar:** *research-grade hadith workstation* yang tetap ramah bagi orang awam.

### Filosofi Produk: "Saung"

Empat prinsip yang mengikat semua keputusan desain dan teknis di dokumen ini:

1. **Teduh (Calm Technology).** Antarmuka tidak berteriak. Tidak ada iklan, popup, gamifikasi, notifikasi agresif. Membaca hadis adalah ibadah, bukan konsumsi konten.
2. **Jujur (Radical Provenance).** Setiap potong data punya jejak sumber yang bisa ditelusuri sampai ke kitab cetak/digital asalnya. Bila kami tidak tahu, kami tulis "belum tersedia" — bukan menebak.
3. **Presisi (Scholarly Rigor).** Istilah teknis dipakai secara tepat: *shahih li-dzatihi* ≠ *shahih li-ghairihi*; *mutāba'āt* ≠ *syawāhid*. Tidak ada penyederhanaan yang menyesatkan.
4. **Ringan (Performance as Adab).** Mayoritas pengguna memakai Android mid-range dengan kuota terbatas. Berat 1 MB yang tidak perlu adalah bentuk kelalaian terhadap pengguna.

### Vision Statement

> Dalam 24 bulan, Saung Hadis menjadi rujukan digital pertama yang dibuka mahasiswa Ilmu Hadis Indonesia ketika hendak men-takhrīj sebuah hadis untuk skripsi — karena lebih cepat daripada Shamela, lebih lengkap daripada aplikasi hadis biasa, dan cukup akurat untuk dikutip dalam karya ilmiah.

---

## 1.2 User Personas

### P1 — Rahmat, 34 · "Al-'Āmmī" (Pengguna Awam)

- **Konteks:** Karyawan swasta. Dengar hadis di WhatsApp grup, ingin cek asli atau tidak.
- **Perangkat:** Android mid-range, Chrome, koneksi 4G tidak stabil.
- **Kemampuan Arab:** Bisa membaca huruf hijaiyah, tidak paham nahwu.
- **Job to be done:** *"Hadis yang saya dengar ini shahih atau tidak, dan ada di kitab apa?"*
- **Kebutuhan kritis:** Pencarian bahasa Indonesia yang toleran typo, badge derajat yang langsung terbaca, tombol salin untuk dibagikan ulang.
- **Anti-kebutuhan:** Jangan dibanjiri istilah *jarh wa ta'dil* di layar pertama.

### P2 — Aisyah, 21 · "Ṭālibah" (Santri / Mahasiswa Syariah)

- **Konteks:** Semester 5 jurusan Ilmu Hadis. Sedang menyusun makalah takhrij.
- **Perangkat:** Laptop di kampus, HP di kosan. Sering berpindah perangkat.
- **Kemampuan Arab:** Membaca kitab gundul dengan bantuan.
- **Job to be done:** *"Saya harus men-takhrīj satu hadis: cari semua jalur periwayatannya di sembilan kitab, tulis sanadnya, nilai perawinya, lalu kutip dengan format yang benar."*
- **Kebutuhan kritis:** Takhrij lintas kitab, diff matan berdampingan, visual sanad, ekspor sitasi, catatan pribadi per hadis.
- **Anti-kebutuhan:** Data yang tidak bisa ia pertanggungjawabkan di depan dosen pembimbing.

### P3 — Ust. Firman, 45 · "Al-Bāḥits" (Peneliti / Pengajar)

- **Konteks:** Dosen/pengasuh kajian. Menyiapkan materi dan memverifikasi klaim orang lain.
- **Perangkat:** Laptop, layar besar, kadang tanpa internet saat di pesantren.
- **Kemampuan Arab:** Mahir. Membaca *syarah* langsung.
- **Job to be done:** *"Tunjukkan semua jalur, siapa yang bermasalah di sanad ini, dan apa kata ulama tentang perawi tersebut — dengan referensi halaman."*
- **Kebutuhan kritis:** Akurasi absolut, akses ke teks Arab tanpa terjemahan sebagai perantara, mode offline penuh, command palette untuk kecepatan.
- **Anti-kebutuhan:** Klaim derajat tanpa penisbatan kepada ulama yang menilai.

**Rasio prioritas desain:** P2 adalah *primary persona* (produk dioptimalkan untuknya), P1 adalah *volume persona* (mayoritas traffic), P3 adalah *credibility persona* (penentu reputasi ilmiah).

---

## 1.3 Problem Statements → Solusi

| # | Problem Statement | Dampak | Solusi Saung Hadis |
|---|---|---|---|
| PS-1 | Hadis beredar luas tanpa sanad dan tanpa derajat; masyarakat tidak punya cara cepat memverifikasi | Penyebaran hadis dhaif/maudhu' | Verifikasi satu-klik: matan → kitab → nomor → derajat → penilai |
| PS-2 | Proses takhrīj manual memakan berjam-jam membuka Shamela dan mencocokkan matan | Mahasiswa menyerah atau menyalin takhrij orang lain | Mesin takhrij otomatis lintas 9 kitab + diff matan |
| PS-3 | Data perawi tersebar di kitab *rijāl* yang tidak terdigitalisasi rapi dalam bahasa Indonesia | Penilaian sanad jadi tebak-tebakan | Ensiklopedia 26.351 perawi dengan tabaqah + *jarh wa ta'dil* terstruktur |
| PS-4 | Aplikasi hadis berbasis AI mengarang teks hadis yang tidak ada | Kerusakan epistemik, fatal secara syar'i | Korpus *immutable*; AI hanya boleh menyentuh lapisan navigasi, tidak pernah lapisan teks |
| PS-5 | Situs hadis berat, gagal saat sinyal buruk, tidak bisa dipakai di pesantren | Pengguna kembali ke Google | Arsitektur statis + PWA offline-first, chunk streaming |
| PS-6 | Teks Arab sering tampil rusak: harakat terpotong, RTL/LTR tercampur, font tidak mendukung | Salah baca, tidak nyaman | Standar tipografi Arab yang dikunci di design system |

---

## 1.4 Functional Requirements

Notasi prioritas: **M** = Must (rilis 1.0), **S** = Should, **C** = Could.

### Modul A — Pencarian (Search)

| ID | Requirement | Prio |
|---|---|---|
| FR-A1 | Pencarian teks Arab dengan atau tanpa harakat menghasilkan hasil identik | M |
| FR-A2 | Pencarian terjemahan Indonesia dengan toleransi typo (fuzzy, edit distance ≤ 2) | M |
| FR-A3 | Pencarian berdasarkan nama perawi/sahabat, termasuk *kunyah* dan *laqab* | M |
| FR-A4 | Filter kombinatorial: kitab, bab, derajat, perawi, rentang nomor hadis | M |
| FR-A5 | Virtual Arabic keyboard untuk pengguna tanpa keyboard Arab | M |
| FR-A6 | Pencarian transliterasi Latin (ALA-LC + ejaan populer Indonesia): `hadits`, `ḥadīth`, `hadis` → sama | S |
| FR-A7 | Operator lanjutan: `"frasa persis"`, `-eksklusi`, `kitab:bukhari`, `rawi:abu-hurairah` | S |
| FR-A8 | Riwayat pencarian lokal + saran query | C |

### Modul B — Baca Hadis (Reading)

| ID | Requirement | Prio |
|---|---|---|
| FR-B1 | Hadith card menampilkan: matan Arab, terjemah, kitab, bab, nomor, derajat, penisbatan derajat | M |
| FR-B2 | Kontrol ukuran font Arab dan Latin independen (A− / A+), tersimpan persisten | M |
| FR-B3 | Salin cepat dalam 3 format: Arab saja, terjemah saja, lengkap + sumber | M |
| FR-B4 | *Focus Reading Mode*: menyembunyikan seluruh kromium UI, hanya teks | M |
| FR-B5 | Tautan permanen per hadis (`/h/{book_slug}/{hadith_no}`) yang dapat dibagikan | M |
| FR-B6 | Toggle tampilkan/sembunyikan harakat | S |
| FR-B7 | Tampilan *syarah* (Fathul Bari / Syarah Nawawi) di panel terpisah | S |

### Modul C — Sanad

| ID | Requirement | Prio |
|---|---|---|
| FR-C1 | Visualisasi rantai sanad vertikal: Nabi ﷺ → Sahabat → Tabi'in → … → Mushannif | M |
| FR-C2 | Setiap simpul menampilkan nama, tabaqah, dan label *jarh wa ta'dil* dengan warna semantik | M |
| FR-C3 | Klik simpul → ringkasan perawi (bottom sheet di mobile, side panel di desktop) | M |
| FR-C4 | Menandai *mata rantai terlemah* (weakest link) pada sanad secara eksplisit | S |
| FR-C5 | Diagram multi-jalur (graph, bukan hanya linear) bila satu hadis punya beberapa sanad | C |

### Modul D — Takhrīj

| ID | Requirement | Prio |
|---|---|---|
| FR-D1 | Deteksi riwayat paralel lintas 9 kitab dengan skor kemiripan | M |
| FR-D2 | Klasifikasi eksplisit: *mutāba'āt* (jalur sama sahabat) vs *syawāhid* (sahabat berbeda) | M |
| FR-D3 | Komparasi matan berdampingan dengan *diff highlighting* level kata | M |
| FR-D4 | Ekspor hasil takhrij sebagai tabel (Markdown / DOCX-ready) | S |
| FR-D5 | Ekspor sitasi ilmiah: APA, Turabian, Chicago, serta format footnote skripsi Indonesia | S |

### Modul E — Jelajah (Browse)

| ID | Requirement | Prio |
|---|---|---|
| FR-E1 | Jelajah per kitab → per *kitāb/abwāb* → per hadis, dengan accordion | M |
| FR-E2 | Pemisahan arah teks yang benar: nomor bab LTR, judul bab RTL | M |
| FR-E3 | Ensiklopedia perawi: filter tabaqah, kota, guru/murid, status kredibilitas | M |
| FR-E4 | Halaman perawi menampilkan seluruh hadis yang ia riwayatkan (paginated) | M |
| FR-E5 | Jelajah tematik (*fawā'id* / bab fiqih lintas kitab) | S |

### Modul F — Personal Study

| ID | Requirement | Prio |
|---|---|---|
| FR-F1 | Bookmark hadis ke "Daftar Kajian" lokal | M |
| FR-F2 | Catatan pribadi per hadis (Markdown sederhana) | M |
| FR-F3 | Koleksi/folder kajian bernama, dapat diekspor JSON | S |
| FR-F4 | Sinkronisasi antar-perangkat | C |
| FR-F5 | Modul hafalan (flashcard / spaced repetition) | C |

### Modul G — Sistem

| ID | Requirement | Prio |
|---|---|---|
| FR-G1 | PWA installable, offline-ready untuk hadis yang sudah di-cache | M |
| FR-G2 | Command Palette (Ctrl/Cmd+K) untuk navigasi cepat | M |
| FR-G3 | Halaman **Sumber & Metodologi** yang menjelaskan provenans setiap dataset | M |
| FR-G4 | Mekanisme laporan kesalahan data per hadis (satu klik) | M |
| FR-G5 | Dark / Light mode dengan preferensi sistem | M |

---

## 1.5 Non-Functional Requirements

| ID | Kategori | Target | Cara ukur |
|---|---|---|---|
| NFR-1 | **Akurasi data** | 100% matan Arab identik byte-per-byte dengan sumber tervalidasi | CI checksum diff terhadap korpus sumber |
| NFR-2 | LCP (Largest Contentful Paint) | < 1,8 s pada 4G / Moto G Power | Lighthouse CI, p75 field data |
| NFR-3 | Hasil pencarian pertama tampil | < 300 ms setelah index hangat di IndexedDB | Performance mark internal |
| NFR-4 | Payload awal (HTML+CSS+JS kritis) | ≤ 180 KB gzip | Bundle budget di CI |
| NFR-5 | Memory ceiling di mobile browser | ≤ 220 MB heap saat pencarian penuh | Chrome DevTools memory profile |
| NFR-6 | Offline capability | Hadis yang pernah dibuka + index slim tersedia tanpa jaringan | Test skenario airplane mode |
| NFR-7 | Aksesibilitas | WCAG 2.1 AA; kontras ≥ 4.5:1; navigasi keyboard penuh | axe-core di CI |
| NFR-8 | Touch target | ≥ 44×44 px untuk semua elemen interaktif | Lint design system |
| NFR-9 | Integritas rilis | Setiap chunk JSON punya SHA-256 di manifest; mismatch = build gagal | Pipeline gate |
| NFR-10 | Zero-generation | Tidak ada jalur kode yang menulis teks matan/sanad dari model bahasa | Arsitektur + code review checklist |
| NFR-11 | Ketersediaan | 99,9% (mengikuti SLA CDN Vercel) | Uptime monitor |
| NFR-12 | Privasi | Tanpa cookie pihak ketiga; analitik agregat tanpa PII | Audit manual |

---

## 1.6 Non-Goals (Eksplisit Di Luar Lingkup 1.0)

Menuliskan apa yang **tidak** dikerjakan sama pentingnya dengan menuliskan apa yang dikerjakan:

- ❌ Fatwa otomatis atau penarikan hukum oleh sistem. Saung Hadis menyajikan *data*, bukan *keputusan syar'i*.
- ❌ Chatbot yang menjawab pertanyaan agama.
- ❌ Kitab di luar Kutubut Tis'ah (Mustadrak, Sunan Kubra, Mu'jam Thabrani) — ditunda ke fase lanjutan.
- ❌ User-generated content publik (komentar, forum) — risiko moderasi terlalu tinggi.
- ❌ Akun wajib. Produk harus 100% berfungsi tanpa login.
- ❌ Monetisasi berbasis iklan.

---

## 1.7 Success Metrics / KPI

### North Star Metric
**Jumlah sesi takhrij yang selesai per minggu** — didefinisikan sebagai sesi di mana pengguna: mencari hadis → membuka detail → membuka tab takhrij atau sanad. Ini mengukur nilai inti produk, bukan sekadar traffic.

| Kategori | Metrik | Target 6 bulan | Target 12 bulan |
|---|---|---|---|
| **Kualitas Data** | Laporan kesalahan data valid per 10.000 pembacaan | < 3 | < 1 |
| | Cakupan hadis bersanad lengkap | 60% | 95% |
| | Cakupan perawi ber-*jarh wa ta'dil* | 70% | 90% |
| **Performa** | LCP p75 mobile | < 2,5 s | < 1,8 s |
| | Search latency p95 | < 500 ms | < 300 ms |
| | Lighthouse Performance | ≥ 90 | ≥ 95 |
| **Engagement** | Sesi takhrij selesai / minggu | 500 | 3.000 |
| | Kedalaman sesi (halaman/sesi) | ≥ 4 | ≥ 6 |
| | Retensi D30 | 18% | 30% |
| | Rasio install PWA | 5% | 12% |
| **Usability** | Mobile bounce rate | < 45% | < 35% |
| | Tugas takhrij selesai dalam moderated test | 70% | 90% |
| **Kredibilitas** | Kutipan Saung Hadis di skripsi/jurnal (manual tracking) | 5 | 40 |

**Guardrail metric:** Bila *engagement* naik tetapi *laporan kesalahan data* juga naik, pertumbuhan dihentikan dan seluruh kapasitas dialihkan ke perbaikan data. Kredibilitas lebih mahal daripada pertumbuhan.

---

# BAGIAN 2 — TRD

## 2.1 System Architecture Overview

Saung Hadis memakai **Hybrid Static-Local Architecture**: tidak ada server aplikasi, tidak ada database server. Seluruh komputasi kueri terjadi di perangkat pengguna. Server hanya berperan sebagai *dumb CDN* yang menyajikan berkas immutable.

```mermaid
flowchart TB
    subgraph AUTHOR["🛠️ AUTHORING PLANE (Lokal, Offline)"]
        SRC["Sumber Turats<br/>Shamela · Sunnah.com · OpenITI<br/>Kitab rijāl terdigitalisasi"]
        PIPE["Python Pipeline<br/>ingest → normalize → validate → sanitize"]
        MASTER[("saung_master.db<br/>SQLite ±473 MB<br/>Single Source of Truth")]
        BUILD["Build Emitter<br/>chunker · indexer · manifest+SHA256"]
        SRC --> PIPE --> MASTER --> BUILD
    end

    subgraph DIST["☁️ DISTRIBUTION PLANE (Vercel Static CDN)"]
        SHELL["App Shell<br/>HTML · CSS · JS ≤180KB"]
        CHUNKS["chunks/chunk_0..155.json<br/>500 hadis / chunk"]
        SLIM["hadis_search_index_slim.json<br/>~14 MB"]
        RAWI["rawi_index_compact.js<br/>26.351 perawi"]
        MANIFEST["manifest.json + integrity hashes"]
    end

    subgraph CLIENT["📱 EXECUTION PLANE (Browser Pengguna)"]
        SW["Service Worker<br/>cache strategy per aset"]
        IDB[("IndexedDB<br/>index · chunk · bookmark · notes")]
        ENGINE["Search Engine Worker<br/>normalisasi + BM25 + fuzzy"]
        UI["UI Layer<br/>Vanilla JS · CSS Tokens"]
    end

    BUILD --> SHELL & CHUNKS & SLIM & RAWI & MANIFEST
    DIST -->|HTTPS fetch on-demand| SW
    SW <--> IDB
    IDB --> ENGINE --> UI
    UI -->|request chunk N| SW
```

### Keputusan Arsitektural (ADR ringkas)

| ADR | Keputusan | Alasan | Trade-off yang diterima |
|---|---|---|---|
| ADR-01 | Tanpa backend runtime | Biaya nol, tidak ada single point of failure, data tidak bisa diubah diam-diam | Tidak ada fitur real-time/kolaboratif |
| ADR-02 | Vanilla JS, bukan framework | Payload kecil, tidak ada hydration cost, kendali penuh atas RTL | Boilerplate lebih banyak, disiplin arsitektur harus manual |
| ADR-03 | CSS murni + design token | Bebas konflik layout RTL yang sering terjadi pada utility framework | Tidak ada autocompletion kelas |
| ADR-04 | SQLite sebagai master, JSON sebagai distribusi | Kueri relasional saat authoring, penyajian murah saat runtime | Perlu langkah build; data tidak live |
| ADR-05 | IndexedDB, bukan localStorage | Kapasitas besar (index 14 MB), akses asinkron, tidak memblokir main thread | API lebih verbose |
| ADR-06 | Search di Web Worker | Main thread tetap 60 fps saat BM25 berjalan | Perlu serialisasi pesan |
| ADR-07 | Chunk 500 hadis | Keseimbangan antara jumlah request dan ukuran per request (~0,3–1 MB) | Tidak optimal untuk kueri yang tersebar sangat luas |

### Struktur Repositori yang Direkomendasikan

```
saung-hadis/
├── public/
│   ├── data/
│   │   ├── chunks/chunk_0.json … chunk_155.json
│   │   ├── hadis_search_index_slim.json
│   │   ├── rawi_index_compact.js
│   │   └── manifest.json            # versi + SHA-256 tiap aset
│   ├── fonts/                        # Amiri, Scheherazade, Plus Jakarta Sans (subset)
│   └── sw.js
├── src/
│   ├── styles/
│   │   ├── tokens.css                # SATU-SATUNYA tempat nilai desain
│   │   ├── base.css  typography.css  rtl.css
│   │   └── components/*.css
│   ├── core/
│   │   ├── store.js  router.js  idb.js  fetcher.js
│   ├── search/
│   │   ├── worker.js  normalize.js  bm25.js  translit.js
│   ├── features/
│   │   ├── hadith/  sanad/  takhrij/  rawi/  library/
│   └── main.js
├── pipeline/                          # Python, TIDAK di-deploy
│   ├── ingest/  normalize/  validate/  emit/
│   └── tests/
└── docs/                              # dokumen ini + ADR
```

---

## 2.2 Data Ingestion & Sanitation Architecture

Ini adalah jantung kredibilitas produk. Aturan tunggal yang mengikat:

> **Zero-Generation Policy — teks matan, sanad, dan nama perawi TIDAK PERNAH dihasilkan, dilengkapi, diperbaiki, atau diparafrase oleh model bahasa. Model bahasa hanya boleh dipakai untuk tugas non-tekstual seperti klasifikasi kandidat yang kemudian diverifikasi manusia.**

```mermaid
flowchart LR
    S1["1 · ACQUIRE<br/>unduh sumber<br/>+ simpan raw hash"] --> S2["2 · PARSE<br/>ekstraksi terstruktur<br/>per kitab/bab/nomor"]
    S2 --> S3["3 · NORMALIZE<br/>Unicode NFC<br/>unifikasi varian huruf"]
    S3 --> S4["4 · VALIDATE<br/>cek skema, rentang nomor,<br/>referential integrity"]
    S4 --> S5["5 · SANITIZE<br/>deteksi kebocoran teks AI<br/>+ artefak OCR"]
    S5 --> S6["6 · RECONCILE<br/>cross-check ≥2 sumber<br/>independen"]
    S6 --> S7["7 · COMMIT<br/>tulis ke saung_master.db<br/>+ provenance record"]
    S5 -.gagal.-> Q["🚩 QUARANTINE<br/>antrian review manusia"]
    S6 -.konflik.-> Q
```

### Tahap 1 — Acquire
- Setiap sumber dicatat dalam tabel `sources`: nama, URL/edisi, tanggal akuisisi, lisensi, checksum arsip mentah.
- Arsip mentah **disimpan permanen** (`pipeline/_raw/`), tidak pernah ditimpa. Ini memungkinkan audit ulang kapan pun.
- Sumber yang dipakai dan urutan otoritasnya:
  1. **Tingkat A (otoritatif):** teks Arab dari Shamela/OpenITI edisi yang jelas tahqiq-nya.
  2. **Tingkat B (pendukung):** Sunnah.com untuk penomoran & terjemahan referensial.
  3. **Tingkat C (rujukan silang):** HadeethEnc, Dorar.net untuk penilaian derajat.
- Setiap *field* dalam database menyimpan `source_id` dan `source_ref` (jilid/halaman bila ada).

### Tahap 2 — Parse
- Parser deterministik per-sumber (bukan heuristik generik). Satu parser = satu format = satu file Python.
- Output antara berupa JSONL agar mudah di-diff di Git.

### Tahap 3 — Normalize (Arab)

Normalisasi dilakukan **dua lapis**: `text_original` disimpan apa adanya, `text_normalized` dihasilkan untuk pencarian.

| Operasi | Contoh | Diterapkan pada |
|---|---|---|
| Unicode NFC | — | keduanya |
| Hapus tatweel `ـ` (U+0640) | `مـحـمـد` → `محمد` | normalized |
| Hapus seluruh harakat & tanwin (U+064B–U+0652, U+0670) | `مُحَمَّدٌ` → `محمد` | normalized |
| Unifikasi alif: `أ إ آ ٱ` → `ا` | `إِنَّ` → `ان` | normalized |
| Unifikasi ya: `ى ي` → `ي` | `على` → `علي` | normalized |
| Unifikasi ta marbutah `ة` → `ه` | `صلاة` → `صلاه` | normalized |
| Unifikasi hamzah: `ؤ ئ ء` → `ء` atau dihapus (konfigurasi) | — | normalized |
| Hapus tanda baca & simbol tashih (`ﷺ`, `»«`, `[]`) | — | normalized |
| Normalisasi spasi ganda | — | keduanya |

**Kritis:** `text_original` harus mempertahankan rasm dan harakat **persis** seperti sumber. Rendering di UI selalu memakai `text_original`.

### Tahap 4 — Validate
Gerbang otomatis yang wajib lolos sebelum commit:

- Setiap hadis punya `book_id`, `hadith_no`, `text_ar` non-kosong.
- `hadith_no` unik per kitab, dan total per kitab berada dalam toleransi ±2% dari jumlah referensi (mis. Bukhari 7.563).
- Setiap `sanad_node.rawi_id` merujuk baris yang ada di `rawi`.
- Setiap `cross_takhrij.hadith_id` dan `related_hadith_id` valid dan tidak self-referential.
- Rasio karakter Arab dalam `text_ar` ≥ 85% (mendeteksi kontaminasi Latin).
- Panjang matan dalam rentang wajar (mendeteksi truncation).

### Tahap 5 — Sanitize — *AI Leakage & OCR Artifact Detection*

Pembersihan spesifik yang sudah Anda jalankan, diformalkan menjadi aturan tetap:

| Pola yang diburu | Contoh sinyal |
|---|---|
| Frasa meta model bahasa | "Berikut adalah", "Sebagai AI", "Terjemahan:", "Catatan:", "Semoga membantu" |
| Markdown liar dalam field teks | `**`, `##`, `- `, blok kode |
| Placeholder | `[...]`, `<teks>`, `lorem`, `TODO`, `N/A` |
| Artefak OCR | huruf Latin nyasar di tengah teks Arab, `|`, `ﻻ` bentuk presentasi (U+FB50–FDFF, U+FE70–FEFF) |
| Terjemahan mencurigakan | rasio panjang terjemah:matan di luar 0,6–3,0 |
| Duplikasi identik | hash matan sama persis pada kitab yang sama |

Baris yang terjaring **tidak dihapus otomatis** — masuk ke tabel `quarantine` untuk ditinjau manusia. Menghapus diam-diam sama berbahayanya dengan menambah diam-diam.

### Tahap 6 — Reconcile
- Matan yang sama dibandingkan antar ≥2 sumber independen. Perbedaan > threshold ditandai `needs_review`.
- Derajat hadis **tidak pernah** ditentukan sistem. Derajat selalu berupa **kutipan penilaian ulama**: `grade = 'shahih'` harus disertai `graded_by = 'al-Albani'` + `grade_source_id`. Bila tidak ada penilai, `grade = NULL` dan UI menampilkan "Derajat belum tersedia".

### Tahap 7 — Commit & Provenance
Setiap baris material menyimpan: `source_id`, `source_ref`, `ingested_at`, `pipeline_version`, `content_hash`. Ini memungkinkan menjawab pertanyaan: *"Dari mana persisnya teks ini?"* untuk setiap hadis, selamanya.

---

## 2.3 Search Engine Specification

### 2.3.1 Arsitektur Dua Tingkat

| Tingkat | Lokasi | Untuk apa |
|---|---|---|
| **Authoring-time** | SQLite FTS5 (BM25) di `saung_master.db` | Riset internal, pembuatan relasi takhrij, QA |
| **Runtime** | Inverted index slim di IndexedDB + Web Worker | Pencarian pengguna, offline |

### 2.3.2 Pipeline Kueri Runtime

```mermaid
flowchart LR
    Q["Input pengguna"] --> D{"Deteksi skrip"}
    D -->|Arab| NA["Normalisasi Arab<br/>(aturan Tahap 3)"]
    D -->|Latin| TR["Deteksi transliterasi<br/>ALA-LC / ejaan ID"]
    TR --> MAP["Map ke bentuk Arab<br/>via kamus translit"]
    TR --> ID["Jalur terjemahan ID<br/>(folding + stemming ringan)"]
    NA --> TOK["Tokenisasi"]
    MAP --> TOK
    ID --> TOK
    TOK --> POST["Ambil posting list<br/>dari IndexedDB"]
    POST --> SCORE["Skoring BM25<br/>+ boost field"]
    SCORE --> FUZZ{"Hasil < 5?"}
    FUZZ -->|ya| FZ["Fuzzy pass<br/>edit distance ≤2"]
    FUZZ -->|tidak| RANK
    FZ --> RANK["Ranking akhir + snippet"]
    RANK --> OUT["Render hasil"]
```

### 2.3.3 Skoring

Skor dasar BM25 (k₁ = 1.2, b = 0.75) dengan pembobotan field:

| Field | Boost | Alasan |
|---|---|---|
| `text_ar_normalized` | ×3,0 | Teks asli adalah kebenaran primer |
| `translation_id` | ×2,0 | Jalur utama persona awam |
| `rawi_names` | ×1,5 | Pencarian "hadis Abu Hurairah" |
| `chapter_title` | ×1,2 | Konteks tematik |
| `fawaid` | ×0,8 | Pendukung |

**Boost tambahan:**
- +15% bila kitab = Bukhari/Muslim (nilai kanonik lebih tinggi bagi pengguna).
- +25% bila seluruh token kueri muncul berdekatan (*phrase proximity*).
- −20% bila `grade = 'dhaif'` atau `'maudhu'` → tetap ditampilkan, tapi tidak mendominasi halaman pertama. **Tidak pernah disembunyikan.**

### 2.3.4 Stemming & Root Handling (Arab)

Stemming Arab penuh (analisis *jidzr* tiga huruf) berisiko *false positive* tinggi. Strategi bertingkat:

1. **Level 0 (wajib, rilis 1.0):** Light stemming — pelucutan afiks aman saja: `ال`, `و`, `ف`, `ب`, `ك`, `ل` di awal; `ها`, `هم`, `كم`, `نا`, `ين`, `ون`, `ات` di akhir. Hanya dilucuti bila sisa kata ≥ 3 huruf.
2. **Level 1 (fase 2):** Kamus *root* terkurasi untuk 2.000 kata paling sering dalam korpus hadis, dibuat manual — bukan algoritmik.
3. **Level 2 (opsional):** Toggle "cari serumpun" yang secara eksplisit dinyalakan pengguna, agar hasil presisi tetap jadi default.

### 2.3.5 Transliterasi

Tabel pemetaan dua arah, menangani ALA-LC **dan** ejaan populer Indonesia:

| Arab | ALA-LC | Ejaan ID umum | Diterima |
|---|---|---|---|
| ث | `th` | `ts`, `s` | ketiganya |
| ح | `ḥ` | `h` | keduanya |
| خ | `kh` | `kh` | ✔ |
| ذ | `dh` | `dz`, `z` | ketiganya |
| ص | `ṣ` | `sh`, `s` | ketiganya |
| ض | `ḍ` | `dh`, `d` | ketiganya |
| ط | `ṭ` | `th`, `t` | ketiganya |
| ظ | `ẓ` | `zh`, `z` | ketiganya |
| ع | `ʿ` | `'`, diabaikan | ketiganya |
| غ | `gh` | `gh` | ✔ |
| ق | `q` | `q`, `k` | keduanya |

Implementasi: *folding* diakritik Latin (`ḥ`→`h`, `ṣ`→`s`, `ʿ`→``) lalu pencocokan terhadap indeks nama perawi yang juga sudah difolding. Hasilnya: `Bukhari`, `Bukhārī`, `Bukhory`, `al-Bukhari` semuanya cocok.

### 2.3.6 Struktur Slim Index

Prinsip: indeks harus muat di IndexedDB tanpa membengkak. Target ≤ 14 MB (sesuai kondisi saat ini) dengan teknik:

- **Delta encoding** pada posting list ID hadis yang terurut.
- **Dictionary compression**: token disimpan sekali dalam array, posting merujuk index integer.
- **Stopword removal** Arab (`من`, `في`, `على`, `عن`, `أن`, `قال` — hati-hati: `قال` penting untuk sanad, jadi disimpan tapi diberi bobot IDF rendah alih-alih dibuang).
- **Tanpa menyimpan teks** di indeks — indeks hanya memetakan token → ID hadis. Teks diambil dari chunk saat render.

---

## 2.4 Performance & Offline-First Strategy

### 2.4.1 Anggaran Sumber Daya

| Aset | Ukuran | Kapan dimuat | Cache |
|---|---|---|---|
| App shell (HTML+CSS+JS kritis) | ≤ 180 KB gz | Kunjungan pertama | Cache-first, versi |
| Font Arab (Amiri subset) | ≤ 90 KB woff2 | Preload | Cache-first, 1 tahun |
| Font Latin (subset) | ≤ 35 KB woff2 | Preload | Cache-first, 1 tahun |
| `rawi_index_compact.js` | ~2–4 MB | Lazy, saat modul sanad/rawi dibuka | IndexedDB |
| `hadis_search_index_slim.json` | ~14 MB | Lazy + progresif saat pencarian pertama | IndexedDB, persist |
| `chunk_N.json` | 0,3–1 MB | On-demand per hadis yang dibutuhkan | IndexedDB LRU, maks 25 chunk |

### 2.4.2 Strategi Pemuatan Indeks Progresif

Mengunduh 14 MB sebelum pencarian pertama adalah pengalaman yang buruk di 4G. Solusi bertingkat:

1. **Pencarian instan (0–200 ms):** cari di `chunk` yang sudah ada di IndexedDB + indeks *hot* (top 3.000 token paling sering, ~800 KB) yang di-preload.
2. **Pencarian penuh (background):** unduh indeks slim dalam 8 shard paralel-terbatas dengan `Range` request atau file terpisah `slim_0..7.json`. Progress ditampilkan halus di bawah search bar: *"Menyiapkan pencarian mendalam… 40%"*.
3. Setelah tersimpan, indeks **tidak pernah diunduh ulang** kecuali `manifest.version` berubah.

### 2.4.3 Strategi Service Worker

| Aset | Strategi | Alasan |
|---|---|---|
| App shell | **Stale-while-revalidate** | Instan, tetap update |
| Font | **Cache-first**, immutable | Tidak pernah berubah |
| `chunks/*.json` | **Cache-first** + LRU eviction | Immutable per versi |
| `manifest.json` | **Network-first**, fallback cache | Sumber kebenaran versi |
| Navigasi | **Network-first** → fallback `offline.html` | — |

**Aturan penting:** semua aset data diberi nama berversi (`chunk_12.v4.json`) atau di-query-string dengan hash, sehingga cache invalidation menjadi trivial dan tidak perlu strategi rumit.

### 2.4.4 Memory Budget di Mobile

Android mid-range dengan Chrome sering OOM di atas ~256 MB heap per tab. Aturan yang ditegakkan:

- Indeks **tidak pernah** dimuat seluruhnya ke memori. Kueri dilakukan dengan membaca posting list per-token dari IndexedDB (object store `postings`, key = token).
- Maksimum 25 chunk aktif di memori; sisanya hanya di IndexedDB.
- Hasil pencarian: virtualized list, maksimum 40 node DOM hidup sekaligus.
- Web Worker dihentikan (`terminate()`) setelah 60 detik idle.
- Visualisasi sanad: render SVG, bukan canvas berlapis; simpul dibatasi 200 per layar dengan *progressive disclosure*.

---

## 2.5 Security, Data Integrity & Zero-Hallucination Guardrails

### 2.5.1 Integritas Data

- **Manifest bertanda tangan konten:** `manifest.json` memuat `{path, bytes, sha256}` untuk setiap aset data. Klien memverifikasi hash setelah mengunduh chunk (via SubtleCrypto) sebelum menyimpannya ke IndexedDB. Mismatch → buang, ambil ulang sekali, lalu laporkan.
- **Immutable releases:** data versi N tidak pernah diedit di tempat. Perbaikan menghasilkan versi N+1.
- **Changelog data publik:** setiap rilis data punya catatan "apa yang berubah dan mengapa" di halaman Metodologi. Ini adalah fitur kredibilitas, bukan dokumentasi internal.

### 2.5.2 Guardrail Anti-Halusinasi

Empat lapis pertahanan:

| Lapis | Mekanisme |
|---|---|
| **L1 — Arsitektur** | Tidak ada API model bahasa yang dipanggil di jalur render teks. Secara teknis mustahil bagi model untuk menulis ke `text_ar`. |
| **L2 — Pipeline** | Tahap 5 (Sanitize) memblokir pola kebocoran; Tahap 6 mewajibkan rekonsiliasi lintas sumber. |
| **L3 — Skema** | Kolom `text_ar` memiliki constraint `NOT NULL` + `source_id NOT NULL`. Tidak ada teks tanpa sumber. Derajat tanpa `graded_by` ditolak. |
| **L4 — UI** | Field yang kosong ditampilkan sebagai *"Belum tersedia"* dengan tautan "bantu lengkapi". Tidak ada placeholder yang menyerupai data. |

**Aturan penggunaan AI yang diizinkan** (untuk kejelasan, karena Anda memakai vibecoding):
- ✅ Menulis kode aplikasi, CSS, tooling.
- ✅ Mengklasifikasi kandidat relasi takhrij → **wajib diverifikasi manusia sebelum commit**.
- ✅ Menyarankan kata kunci tematik untuk indeks.
- ❌ Menulis/melengkapi/memperbaiki matan, sanad, nama perawi, terjemahan, atau derajat.
- ❌ Mengisi field kosong "agar terlihat lengkap".

### 2.5.3 Keamanan Aplikasi

- **CSP ketat:** `default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'`.
- Header tambahan: `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` membatasi semua fitur sensor.
- **Tidak ada `innerHTML`** untuk konten data. Semua teks disisipkan via `textContent`. Bila perlu highlighting, bangun node `<mark>` secara programatik. Ini mutlak karena data mengandung teks eksternal.
- Subresource Integrity untuk semua skrip.
- Tidak ada pihak ketiga: tanpa Google Fonts CDN (self-host), tanpa analytics berbasis cookie.

### 2.5.4 Privasi

Catatan kajian, bookmark, dan riwayat pencarian **tidak pernah meninggalkan perangkat** pada fase 1–3. Halaman privasi menyatakan ini secara eksplisit. Bila sinkronisasi cloud ditambahkan (Fase 4), sifatnya opt-in dengan enkripsi sisi klien.

### 2.5.5 Observability

Tanpa backend, telemetri tetap mungkin dan penting:

- Metrik performa (LCP, INP, search latency) dikirim agregat, tanpa isi kueri.
- **Kueri yang menghasilkan 0 hasil** dicatat (di-hash, tanpa PII) — ini adalah sinyal paling berharga untuk memperbaiki normalisasi dan cakupan data.
- Tingkat kegagalan verifikasi hash chunk.
- Laporan kesalahan data dari pengguna masuk ke antrian dengan konteks otomatis: hadith_id, versi data, field yang dilaporkan.

---

# BAGIAN 3 — APPSFLOW & USER JOURNEY MAP

## 3.1 Peta Situs & Routing

| Rute | Halaman | Prioritas muat |
|---|---|---|
| `/` | Beranda + search hero | Kritis |
| `/cari?q=…&kitab=…&derajat=…` | Hasil pencarian | Kritis |
| `/h/{book_slug}/{no}` | Detail hadis (tab: Matan · Sanad · Takhrij · Fawaid) | Kritis |
| `/kitab` | Daftar 9 kitab induk | Normal |
| `/kitab/{slug}` | Daftar abwāb (accordion) | Normal |
| `/kitab/{slug}/{bab_id}` | Daftar hadis dalam bab | Normal |
| `/perawi` | Ensiklopedia perawi + filter | Lazy |
| `/perawi/{rawi_id}` | Profil perawi + hadis yang diriwayatkan | Lazy |
| `/kajian` | Daftar kajian pribadi & catatan | Lazy |
| `/metodologi` | Sumber data, lisensi, changelog, kebijakan anti-halusinasi | Normal |

Routing berbasis History API dengan *view transitions* halus. Semua rute punya URL nyata dan dapat dibagikan — tidak ada state penting yang hanya hidup di memori.

## 3.2 Alur A — Pencarian → Baca → Sanad → Takhrij → Simpan

Ini adalah *golden path* persona P2 (mahasiswa takhrij).

```mermaid
flowchart TD
    A["Beranda / Ctrl+K"] --> B["Ketik kueri<br/>Arab · Indonesia · nama perawi"]
    B --> C{"Indeks siap?"}
    C -->|belum| C1["Hasil instan dari hot-index<br/>+ progress 'menyiapkan pencarian mendalam'"]
    C -->|ya| D["Hasil BM25 terurut"]
    C1 --> D
    D --> E{"Ada hasil?"}
    E -->|0 hasil| E1["Saran: koreksi ejaan,<br/>lepas harakat, ganti ke terjemahan,<br/>keyboard Arab virtual"]
    E1 --> B
    E -->|ada| F["Pilih hadis → /h/{kitab}/{no}"]
    F --> G["TAB MATAN<br/>Arab + terjemah + derajat + penisbatan"]
    G --> H{"Aksi pengguna"}
    H -->|Focus Mode| H1["UI minimal, hanya teks"]
    H -->|Salin| H2["Pilih format salin"]
    H -->|Sanad| I["TAB SANAD"]
    H -->|Takhrij| K["TAB TAKHRIJ"]
    H -->|Simpan| N["Bookmark + catatan"]
    I --> I1["Rantai vertikal Nabi ﷺ → Mushannif"]
    I1 --> I2["Klik simpul perawi"]
    I2 --> I3["Bottom sheet: tabaqah,<br/>jarh wa ta'dil, guru/murid"]
    I3 --> I4{"Telusuri perawi?"}
    I4 -->|ya| J["/perawi/{id}"]
    I4 -->|tidak| I1
    K --> K1["Daftar riwayat paralel<br/>berlabel Mutāba'āt / Syawāhid"]
    K1 --> K2["Pilih 2 riwayat → komparasi"]
    K2 --> K3["Diff matan berdampingan<br/>highlight per kata"]
    K3 --> K4{"Ekspor?"}
    K4 -->|ya| K5["Tabel takhrij + sitasi<br/>APA / Turabian / footnote skripsi"]
    K4 -->|tidak| N
    N --> N1["Pilih folder kajian<br/>+ tulis catatan"]
    N1 --> N2["Tersimpan di IndexedDB<br/>tersedia offline"]
```

**Waktu target keseluruhan alur:** dari kueri sampai hasil takhrij terekspor < 90 detik. Bandingkan dengan proses manual di Shamela yang memakan 30–60 menit. Inilah proposisi nilai inti.

## 3.3 Alur B — Jelajah Kitab Induk → Bab Tematik → Hadis

```mermaid
flowchart TD
    A["/kitab"] --> B["Grid 9 kitab induk<br/>nama Arab + Latin + jumlah hadis"]
    B --> C["/kitab/{slug}"]
    C --> D["Header kitab:<br/>biografi mushannif, metode penyusunan,<br/>jumlah bab, sumber data"]
    D --> E["Accordion daftar Kitāb (bagian besar)"]
    E --> F{"Buka bagian"}
    F --> G["Daftar Abwāb (bab)<br/>nomor LTR | judul Arab RTL"]
    G --> H["/kitab/{slug}/{bab_id}"]
    H --> I["Daftar hadis ringkas<br/>nomor + cuplikan matan + badge derajat"]
    I --> J["Buka detail → Alur A"]
    G -.->|pencarian dalam kitab| K["Filter cepat judul bab<br/>(Arab & terjemah)"]
    K --> G
```

**Catatan implementasi:** daftar abwāb Musnad Ahmad (27.647 hadis) sangat panjang. Wajib virtualized list + pencarian judul bab, jangan render seluruh accordion.

## 3.4 Alur C — Jelajah Perawi → Kredibilitas → Riwayat

```mermaid
flowchart TD
    A["/perawi"] --> B["Filter: tabaqah, negeri,<br/>status kredibilitas, guru/murid"]
    B --> C["Daftar perawi<br/>nama + kunyah + tabaqah + badge status"]
    C --> D["/perawi/{id}"]
    D --> E["Profil: nama lengkap, nasab, kunyah, laqab,<br/>tahun lahir/wafat, negeri"]
    E --> F["Panel JARH WA TA'DIL<br/>daftar penilaian per ulama<br/>+ rujukan kitab rijāl"]
    F --> G{"Kesimpulan?"}
    G --> G1["Ringkasan derajat<br/>+ CATATAN: ini kutipan penilaian ulama,<br/>bukan kesimpulan sistem"]
    E --> H["Jaringan: daftar guru · daftar murid"]
    H --> H1["Klik → profil perawi lain (rekursif)"]
    E --> I["Hadis yang diriwayatkan<br/>paginated, filter per kitab"]
    I --> J["Buka hadis → Alur A"]
    E --> K["Statistik: jumlah riwayat per kitab<br/>bar chart sederhana"]
```

## 3.5 State Machine Pencarian

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Typing: input
    Typing --> Debounce: 250 ms
    Debounce --> Typing: input baru
    Debounce --> Searching: kirim ke worker
    Searching --> Results: hasil > 0
    Searching --> Empty: hasil = 0
    Searching --> Degraded: indeks belum siap
    Degraded --> Results: hasil parsial dari hot-index
    Empty --> Suggesting: tampilkan saran koreksi
    Suggesting --> Typing: pengguna terima saran
    Results --> Refining: ubah filter
    Refining --> Searching
    Results --> Idle: bersihkan
    Searching --> Error: worker gagal / IDB penuh
    Error --> Idle: fallback pencarian linear di chunk lokal
```

## 3.6 Penanganan Edge Case

| # | Skenario | Perilaku sistem | Pesan ke pengguna |
|---|---|---|---|
| EC-1 | Koneksi putus saat membuka hadis | Cek IndexedDB; render dari cache bila ada | Banner: *"Mode offline — menampilkan data tersimpan"* |
| EC-2 | Koneksi putus, chunk belum ter-cache | Tawarkan hadis terdekat yang ada di cache | *"Hadis ini belum tersimpan di perangkat. Sambungkan internet untuk membukanya."* |
| EC-3 | Hasil pencarian 0 | Jalankan fuzzy pass, lalu saran | *"Tidak ditemukan. Coba: lepas harakat · cek ejaan · cari di terjemahan"* + tombol keyboard Arab |
| EC-4 | Kueri Arab dengan harakat lengkap tapi sumber tanpa harakat | Normalisasi otomatis menyamakan keduanya | Transparan, tanpa pesan |
| EC-5 | Varian ejaan Arab (`إنما` vs `انما`, `على` vs `علي`) | Unifikasi di normalisasi | Transparan |
| EC-6 | Nama perawi ambigu (banyak "Muhammad bin Ishaq") | Tampilkan disambiguasi: tabaqah + tahun wafat + negeri | *"3 perawi dengan nama serupa"* |
| EC-7 | Sanad tidak lengkap di data | Simpul kosong digambar sebagai garis putus-putus | *"Sebagian mata rantai belum tersedia"* + tombol lapor |
| EC-8 | Derajat hadis tidak diketahui | Badge abu-abu netral | *"Derajat belum tersedia"* — **jangan** tulis "shahih" sebagai default |
| EC-9 | IndexedDB penuh / kuota habis | Evict chunk LRU; bila tetap gagal, mode memori saja | *"Penyimpanan penuh. Beberapa fitur offline dinonaktifkan."* |
| EC-10 | Browser tidak mendukung IndexedDB / private mode | Fallback pencarian linear pada chunk yang di-fetch | *"Pencarian mendalam tidak tersedia di mode penyamaran"* |
| EC-11 | Verifikasi SHA-256 chunk gagal | Retry sekali; bila gagal, tolak data | *"Data tidak dapat diverifikasi. Coba muat ulang."* |
| EC-12 | Hadis punya >8 jalur sanad | Tampilkan 3 jalur utama + "lihat semua jalur" | — |
| EC-13 | Deep link ke hadis yang dihapus/dipindah di versi baru | Redirect ke pencarian dengan matan sebagai kueri | *"Nomor hadis berubah pada pemutakhiran data. Ini kemungkinan yang Anda cari."* |
| EC-14 | Teks Arab sangat panjang (Musnad Ahmad) | Collapse setelah 12 baris + "baca selengkapnya" | — |
| EC-15 | Pengguna menyalin dalam mode terjemah saja | Tetap sertakan atribusi sumber di clipboard | — |

---

# BAGIAN 4 — UI/UX DESIGN BRIEF & DESIGN SYSTEM

## 4.1 Filosofi Desain: *Modern Turats*

Menggabungkan dua warisan:

| Dari naskah turats klasik | Dari antarmuka modern (Linear · Raycast · shadcn) |
|---|---|
| Ruang kosong yang murah hati (margin lebar manuskrip) | Grid presisi, spasi konsisten kelipatan 4px |
| Hierarki melalui warna tinta (hitam/merah) bukan ukuran berlebihan | Palet terbatas, aksen tunggal, kontras terukur |
| Bingkai emas sebagai penanda, bukan ornamen sembarangan | Aksen dipakai hemat, hanya untuk yang penting |
| Teks sebagai protagonis | Kromium UI yang mundur ke belakang |
| Ketenangan, ritme membaca panjang | Kecepatan, keyboard-first, command palette |

**Tiga larangan keras:**
1. ❌ Gradien warna-warni, glassmorphism, neon, animasi memantul.
2. ❌ Ornamen Islami generik (bintang-bulan, arabesque stok, masjid vektor) — ini adalah estetika *template*, bukan *turats*.
3. ❌ Ilustrasi makhluk bernyawa.

**Yang menggantikan ornamen:** tipografi Arab yang dirender sempurna. Teks Arab yang indah *adalah* ornamennya.

## 4.2 Design Tokens

Seluruh nilai desain hidup di satu berkas `tokens.css`. Tidak ada nilai warna/spasi hardcoded di mana pun.

### 4.2.1 Warna — Light Mode "Warm Alabaster"

```css
:root {
  /* Surface — hangat, seperti kertas naskah */
  --color-bg:            #FAF8F4;  /* alabaster */
  --color-surface:       #FFFFFF;
  --color-surface-2:     #F3EFE8;  /* kartu bertumpuk */
  --color-surface-sunk:  #EDE8DF;  /* input, well */

  /* Border */
  --color-border:        #E2DACE;
  --color-border-strong: #CDC2B2;

  /* Teks */
  --color-text:          #1C1A17;  /* tinta hitam */
  --color-text-muted:    #5C564D;
  --color-text-subtle:   #8A8378;
  --color-text-arabic:   #14120F;  /* sedikit lebih pekat untuk Arab */

  /* Aksen — emas turats, dipakai HEMAT */
  --color-accent:        #A67C32;
  --color-accent-hover:  #8E6826;
  --color-accent-soft:   #F5EBD8;
  --color-accent-border: #DCC48C;
}
```

### 4.2.2 Warna — Dark Mode "Obsidian Slate"

```css
:root[data-theme="dark"] {
  --color-bg:            #0E0F11;
  --color-surface:       #16181B;
  --color-surface-2:     #1D2024;
  --color-surface-sunk:  #121417;

  --color-border:        #262A2F;
  --color-border-strong: #383D44;

  --color-text:          #E8E6E1;
  --color-text-muted:    #A3A19B;
  --color-text-subtle:   #6E6C67;
  --color-text-arabic:   #F2F0EB;  /* Arab butuh lebih terang di gelap */

  --color-accent:        #D4A853;
  --color-accent-hover:  #E5BB6A;
  --color-accent-soft:   #241E12;
  --color-accent-border: #4A3C22;
}
```

> **Catatan tipografi Arab di dark mode:** teks Arab tipis (Amiri) cenderung "hilang" di latar gelap. Gunakan `--color-text-arabic` yang lebih terang dan pertimbangkan `font-weight: 500` untuk Arab di dark mode saja.

### 4.2.3 Warna Semantik Derajat Hadis

Ini adalah token paling sensitif dalam sistem. Wajib memenuhi kontras AA **dan** tidak boleh mengandalkan warna saja (setiap badge punya ikon + label teks).

| Derajat | Light (bg / text / border) | Dark (bg / text / border) | Ikon |
|---|---|---|---|
| **Shahih** | `#E8F2EA` / `#1E5C36` / `#BCD9C5` | `#132218` / `#7CC698` / `#234A31` | ✓ perisai |
| **Hasan** | `#EAF0F7` / `#1F4E79` / `#C2D5E8` | `#101A24` / `#79B1E0` / `#22405C` | ✓ garis |
| **Dhaif** | `#FBF1E2` / `#8A5A12` / `#E8D2AC` | `#231A0D` / `#D8A857` / `#4A3818` | ! segitiga |
| **Maudhu'** | `#FBEBEA` / `#8C2B24` / `#EEC6C3` | `#251111` / `#E08A84` / `#4F2320` | ✕ silang |
| **Belum tersedia** | `#F0EEEA` / `#5C564D` / `#DDD7CD` | `#1A1C1F` / `#8F8D87` / `#2C3035` | ? tanya |

**Aturan UX kritis:** badge derajat **selalu** dapat diklik dan membuka penisbatan: *"Dinilai shahih oleh al-Albani dalam Silsilah Shahihah no. 123"*. Badge tanpa penisbatan tidak boleh ada.

### 4.2.4 Skala Spasi (basis 4px)

```css
--space-0: 0;      --space-1: 4px;   --space-2: 8px;
--space-3: 12px;   --space-4: 16px;  --space-5: 20px;
--space-6: 24px;   --space-8: 32px;  --space-10: 40px;
--space-12: 48px;  --space-16: 64px; --space-20: 80px;
--space-24: 96px;
```

Aturan pemakaian: spasi *dalam* komponen memakai 1–4; spasi *antar* komponen memakai 4–8; spasi *antar seksi* memakai 12–24.

### 4.2.5 Radius, Bayangan, Gerak

```css
--radius-sm: 6px;   --radius-md: 10px;  --radius-lg: 14px;
--radius-xl: 20px;  --radius-full: 9999px;

/* Bayangan sangat halus — turats tidak mengenal drop shadow tebal */
--shadow-sm: 0 1px 2px rgb(0 0 0 / .04);
--shadow-md: 0 2px 8px rgb(0 0 0 / .06);
--shadow-lg: 0 8px 28px rgb(0 0 0 / .10);

--ease-out: cubic-bezier(.22, 1, .36, 1);
--dur-fast: 120ms;  --dur-base: 200ms;  --dur-slow: 320ms;
```

Wajib menghormati `@media (prefers-reduced-motion: reduce)` → seluruh durasi menjadi `1ms`.

### 4.2.6 Layout & Breakpoint

```css
--container-reading: 68ch;   /* lebar baca optimal teks terjemah */
--container-content: 1080px;
--container-wide:    1320px; /* tampilan takhrij berdampingan */

--bp-sm: 480px;  --bp-md: 768px;  --bp-lg: 1024px;  --bp-xl: 1280px;
```

## 4.3 Standar Tipografi

### 4.3.1 Keluarga Font

```css
--font-arabic:  "Amiri", "Scheherazade New", "Traditional Arabic", serif;
--font-latin:   "Plus Jakarta Sans", "Inter", system-ui, sans-serif;
--font-mono:    "JetBrains Mono", ui-monospace, monospace;
```

Font wajib **self-hosted** (bukan Google Fonts CDN) demi CSP ketat dan privasi. Subset: Arabic + Arabic Supplement + Arabic Presentation Forms yang dipakai.

### 4.3.2 Aturan Teks Arab — Anti Harakat Terpotong

Ini adalah kegagalan paling umum pada situs hadis. Aturan wajib:

```css
.text-arabic {
  font-family: var(--font-arabic);
  direction: rtl;
  text-align: right;
  font-size: clamp(1.375rem, 1.1rem + 1.2vw, 1.875rem);
  line-height: 2.2;              /* MINIMUM. Jangan pernah < 2.0 */
  letter-spacing: 0;             /* JANGAN pernah beri letter-spacing pada Arab */
  word-spacing: .05em;
  font-feature-settings: "liga" 1, "calt" 1, "kern" 1;
  text-rendering: optimizeLegibility;
  padding-block: .25em;          /* ruang napas untuk harakat atas/bawah */
  overflow-wrap: break-word;
  hyphens: none;                 /* Arab tidak dipenggal */
}
```

**Checklist verifikasi harakat** (jalankan pada setiap perubahan tipografi):
- [ ] Harakat `ــًـ` (tanwin fathah) di baris paling atas tidak terpotong container.
- [ ] Harakat `ــٍـ` (tanwin kasrah) di baris paling bawah tidak terpotong.
- [ ] Syaddah + dhammah bertumpuk (`ـّـُ`) tampil utuh.
- [ ] Tidak ada `overflow: hidden` pada pembungkus langsung teks Arab.
- [ ] `line-height` tidak diwarisi dari parent dengan nilai kecil.

### 4.3.3 Skala Teks Latin

| Token | Ukuran | Line-height | Pemakaian |
|---|---|---|---|
| `--text-xs` | 12px | 1.5 | Meta, label, nomor bab |
| `--text-sm` | 14px | 1.6 | Caption, badge, atribusi |
| `--text-base` | 16px | 1.75 | Terjemahan (default) |
| `--text-lg` | 18px | 1.7 | Terjemahan mode nyaman |
| `--text-xl` | 22px | 1.45 | Judul kartu |
| `--text-2xl` | 28px | 1.3 | Judul halaman |
| `--text-3xl` | 36px | 1.2 | Hero |

**Hierarki dalam Hadith Card:** Arab (dominan) → jeda visual → terjemahan (`--text-base`, `--color-text-muted` agar tidak bersaing) → metadata (`--text-sm`, `--color-text-subtle`).

### 4.3.4 Penanganan RTL / LTR Campuran

Masalah klasik: nomor bab (LTR) bercampur judul Arab (RTL) menghasilkan urutan kacau.

```css
/* Pola wajib: isolasi arah per elemen, JANGAN andalkan dir pada parent */
.bab-row { display: flex; align-items: baseline; gap: var(--space-3); }
.bab-number { direction: ltr; unicode-bidi: isolate; font-variant-numeric: tabular-nums; }
.bab-title  { direction: rtl; unicode-bidi: isolate; text-align: right; flex: 1; }
```

Aturan tambahan:
- Gunakan properti logis (`margin-inline-start`, `padding-inline-end`, `border-inline-start`) di seluruh CSS, bukan `left`/`right`.
- Angka Arab-Indic vs Latin: **konsisten pakai angka Latin** untuk nomor hadis agar mudah dicari dan disalin; angka Arab-Indic hanya bila mengutip halaman kitab.
- Tanda kurung dan tanda baca di sekitar teks campuran wajib dibungkus `<bdi>`.

## 4.4 Komponen Inti

### C-1 · Hadith Card

```
┌────────────────────────────────────────────────┐
│ ⟨kitab⟩ Bukhari · Kitab Iman · Bab 3    #16   │  ← meta, --text-sm
│                                                │
│              ‹ MATAN ARAB RTL ›                │  ← --font-arabic, lh 2.2
│         (line-height lega, tanpa letter-space) │
│                                                │
│  ─────────────────────────────────────────     │  ← divider 1px --color-border
│                                                │
│  Terjemahan Indonesia dalam lebar 68ch         │  ← --text-base, muted
│                                                │
│  [✓ Shahih] · Dinilai oleh al-Albani ›         │  ← badge + penisbatan
│                                                │
│  [Sanad] [Takhrij] [Fawaid]   A− A+ ⧉ ☆ ⛶     │  ← tab + kontrol
└────────────────────────────────────────────────┘
```

Spesifikasi: padding `--space-6` (desktop) / `--space-4` (mobile); radius `--radius-lg`; border 1px `--color-border`; **tanpa** shadow di state normal, `--shadow-sm` saat hover di desktop.

### C-2 · Spec-strip Sanad

Rantai vertikal dengan garis penghubung 2px:

```
  ﷺ  Rasulullah                            [sumber]
   │
  ◆  Abu Hurairah              [Sahabat]   ← tabaqah pill
   │
  ●  Sa'id al-Maqburi          [Tsiqah]    ← hijau
   │
  ▲  Muhammad bin 'Ajlan       [Shaduq]    ← biru
   │
  ⚠  Fulan bin Fulan           [Dhaif]     ← kuning + penanda weakest link
   │
  ■  al-Bukhari                [Mushannif]
```

- Tinggi simpul ≥ 44px (touch target).
- Warna label memakai token derajat perawi (sama dengan skala derajat hadis).
- Simpul terlemah diberi penanda `⚠` + garis ke atas/bawah berwarna kuning.
- Tap simpul → Bottom Sheet (mobile) / Side Panel 380px (desktop).

### C-3 · Accordion Bab

- Header: `[nomor LTR]` + `judul Arab RTL` + `(jumlah hadis)`, tinggi 56px.
- `aria-expanded`, `aria-controls` wajib; chevron berotasi `--dur-base`.
- Hanya satu level nested (Kitāb → Abwāb). Lebih dalam dari itu, gunakan halaman terpisah.
- Virtualisasi bila > 100 item.

### C-4 · Bottom Sheet (Mobile)

- Snap points: 40% · 85% · full.
- Drag handle 36×4px, `--radius-full`, `--color-border-strong`.
- Backdrop `rgb(0 0 0 / .45)` dengan `backdrop-filter: blur(2px)` (opsional, degradasi mulus).
- Menutup dengan: swipe ke bawah, tap backdrop, tombol Esc.
- `inert` pada konten di belakang saat sheet terbuka (aksesibilitas).

### C-5 · Command Palette (Ctrl/Cmd+K)

- Overlay terpusat, lebar `min(640px, 92vw)`, muncul di 18vh dari atas.
- Grup hasil: **Hadis** · **Kitab & Bab** · **Perawi** · **Tindakan** (ganti tema, mode fokus, buka kajian).
- Navigasi penuh keyboard: `↑↓` pindah, `Enter` buka, `Tab` grup berikutnya, `Esc` tutup.
- Debounce 120ms (lebih cepat dari search biasa karena ekspektasi instan).
- Menampilkan hint tombol di sisi kanan tiap baris.

### C-6 · Badge Derajat

Struktur: `[ikon] [label] [chevron opsional]`. Tinggi 24px, padding inline `--space-2`, radius `--radius-full`, `--text-xs` dengan `font-weight: 600`. Selalu `role="button"` bila membuka penisbatan.

### C-7 · Diff Matan Berdampingan

- Desktop: dua kolom RTL berdampingan, lebar sama, scroll tersinkronisasi.
- Mobile: tumpuk vertikal dengan toggle "A / B / Gabung".
- Highlight: kata sama = normal; kata berbeda = `--color-accent-soft` background; kata hilang = teks `--color-text-subtle` dengan `text-decoration: line-through`.
- **Jangan** gunakan merah/hijau (bertabrakan dengan semantik derajat).

## 4.5 Aksesibilitas

| Aspek | Standar |
|---|---|
| Kontras | ≥ 4.5:1 teks normal, ≥ 3:1 teks besar & elemen UI |
| Fokus | Ring 2px `--color-accent` + offset 2px, terlihat di semua tema |
| Touch target | ≥ 44×44 px, jarak antar target ≥ 8px |
| Keyboard | Seluruh fungsi tercapai tanpa mouse; skip-link ke konten utama |
| Screen reader | `lang="ar"` pada elemen Arab, `lang="id"` pada terjemah. Ini krusial agar TTS tidak membaca Arab dengan fonem Indonesia |
| Landmark | `<header> <nav> <main> <aside> <footer>` eksplisit |
| Live region | Hasil pencarian diumumkan via `aria-live="polite"` |
| Motion | Hormati `prefers-reduced-motion` |

## 4.6 Do & Don't Ringkas

| ✅ Lakukan | ❌ Hindari |
|---|---|
| Biarkan teks Arab bernapas (line-height ≥ 2.2) | Memadatkan Arab agar "muat satu layar" |
| Pakai aksen emas untuk 1–2 elemen per layar | Emas di mana-mana hingga jadi kitsch |
| Tampilkan derajat dengan penisbatan | Menulis "Shahih" tanpa sumber penilai |
| Sembunyikan kompleksitas di balik tab/sheet | Menampilkan semua data sekaligus |
| Tulis "belum tersedia" dengan jujur | Mengisi kekosongan dengan tebakan |
| Angka Latin untuk nomor hadis | Mencampur angka Arab-Indic dan Latin sembarangan |

---

# BAGIAN 5 — DATABASE & DATA SCHEMA SPECIFICATION

## 5.1 Entity Relationship Diagram

```mermaid
erDiagram
    SOURCES     ||--o{ HADITHS       : "menjadi rujukan"
    SOURCES     ||--o{ RAWI          : "menjadi rujukan"
    SOURCES     ||--o{ GRADINGS      : "menjadi rujukan"
    BOOKS       ||--o{ CHAPTERS      : "memuat"
    BOOKS       ||--o{ HADITHS       : "memuat"
    CHAPTERS    ||--o{ HADITHS       : "mengelompokkan"
    CHAPTERS    ||--o{ CHAPTERS      : "sub-bab"
    HADITHS     ||--o{ SANAD_NODES   : "memiliki rantai"
    HADITHS     ||--o{ GRADINGS      : "dinilai"
    HADITHS     ||--o{ FAWAID        : "memiliki faedah"
    HADITHS     ||--o{ CROSS_TAKHRIJ : "berelasi"
    RAWI        ||--o{ SANAD_NODES   : "menjadi simpul"
    RAWI        ||--o{ RAWI_CRITIQUE : "dinilai"
    RAWI        ||--o{ RAWI_RELATIONS: "guru/murid"
    HADITHS     ||--o{ TRANSLATIONS  : "diterjemahkan"
```

## 5.2 DDL — `saung_master.db`

```sql
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ══════════════════════════════════════════════════
-- 1. PROVENANCE
-- ══════════════════════════════════════════════════
CREATE TABLE sources (
  id            INTEGER PRIMARY KEY,
  slug          TEXT NOT NULL UNIQUE,          -- 'shamela-bukhari-sultaniyya'
  title         TEXT NOT NULL,
  kind          TEXT NOT NULL CHECK (kind IN
                  ('matan','translation','grading','rijal','syarah')),
  authority     TEXT NOT NULL CHECK (authority IN ('A','B','C')),
  edition       TEXT,                          -- tahqiq / penerbit / tahun
  url           TEXT,
  license       TEXT,
  acquired_at   TEXT NOT NULL,
  raw_sha256    TEXT NOT NULL
);

-- ══════════════════════════════════════════════════
-- 2. KORPUS
-- ══════════════════════════════════════════════════
CREATE TABLE books (
  id              INTEGER PRIMARY KEY,
  slug            TEXT NOT NULL UNIQUE,        -- 'bukhari','muslim',...
  name_ar         TEXT NOT NULL,
  name_id         TEXT NOT NULL,
  author_ar       TEXT NOT NULL,
  author_id       TEXT NOT NULL,
  author_death_ah INTEGER,
  total_hadith    INTEGER NOT NULL,
  numbering_ref   TEXT,                        -- 'Fathul Bari' / 'Abdul Baqi'
  sort_order      INTEGER NOT NULL,
  description_id  TEXT
);

CREATE TABLE chapters (
  id            INTEGER PRIMARY KEY,
  book_id       INTEGER NOT NULL REFERENCES books(id),
  parent_id     INTEGER REFERENCES chapters(id),   -- Kitāb → Bāb
  chapter_no    INTEGER NOT NULL,
  title_ar      TEXT NOT NULL,
  title_id      TEXT,
  level         INTEGER NOT NULL DEFAULT 1,
  hadith_start  INTEGER,
  hadith_end    INTEGER,
  sort_order    INTEGER NOT NULL,
  UNIQUE (book_id, parent_id, chapter_no)
);
CREATE INDEX idx_chapters_book ON chapters(book_id, sort_order);

CREATE TABLE hadiths (
  id                INTEGER PRIMARY KEY,
  book_id           INTEGER NOT NULL REFERENCES books(id),
  chapter_id        INTEGER REFERENCES chapters(id),
  hadith_no         INTEGER NOT NULL,           -- nomor kanonik kitab
  hadith_no_alt     TEXT,                       -- penomoran alternatif, csv
  text_ar           TEXT NOT NULL,              -- APA ADANYA dari sumber
  text_ar_norm      TEXT NOT NULL,              -- hasil normalisasi pencarian
  matan_only_ar     TEXT,                       -- matan tanpa sanad, bila terpisah
  sanad_text_ar     TEXT,                       -- teks sanad mentah
  narrator_sahabi_id INTEGER REFERENCES rawi(id),
  source_id         INTEGER NOT NULL REFERENCES sources(id),
  source_ref        TEXT,                       -- jilid/halaman
  content_sha256    TEXT NOT NULL,
  pipeline_version  TEXT NOT NULL,
  review_status     TEXT NOT NULL DEFAULT 'ok'
                    CHECK (review_status IN ('ok','needs_review','quarantined')),
  created_at        TEXT NOT NULL,
  UNIQUE (book_id, hadith_no)
);
CREATE INDEX idx_hadiths_chapter ON hadiths(chapter_id);
CREATE INDEX idx_hadiths_sahabi  ON hadiths(narrator_sahabi_id);

CREATE TABLE translations (
  id            INTEGER PRIMARY KEY,
  hadith_id     INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  lang          TEXT NOT NULL DEFAULT 'id',
  text          TEXT NOT NULL,
  translator    TEXT,
  source_id     INTEGER NOT NULL REFERENCES sources(id),
  UNIQUE (hadith_id, lang, source_id)
);

-- ══════════════════════════════════════════════════
-- 3. PERAWI (RIJĀL)
-- ══════════════════════════════════════════════════
CREATE TABLE rawi (
  id             INTEGER PRIMARY KEY,
  slug           TEXT NOT NULL UNIQUE,
  name_ar        TEXT NOT NULL,                 -- nama masyhur
  full_name_ar   TEXT,                          -- nasab lengkap
  name_latin     TEXT NOT NULL,
  name_latin_fold TEXT NOT NULL,                -- untuk pencarian translit
  kunyah_ar      TEXT,
  laqab_ar       TEXT,
  tabaqah        INTEGER,                       -- 1..12 (skema Ibn Hajar)
  tabaqah_label  TEXT,                          -- 'Sahabat','Tabi\'in Kabir',...
  birth_ah       INTEGER,
  death_ah       INTEGER,
  birth_place    TEXT,
  residence      TEXT,
  credibility    TEXT CHECK (credibility IN
                   ('tsiqah_tsabt','tsiqah','shaduq','shaduq_yahim',
                    'maqbul','layyin','dhaif','matruk','muttaham','majhul',NULL)),
  books_narrated TEXT,                          -- kode: 'خ م د ت س ق'
  bio_id         TEXT,
  source_id      INTEGER NOT NULL REFERENCES sources(id),
  source_ref     TEXT
);
CREATE INDEX idx_rawi_tabaqah   ON rawi(tabaqah);
CREATE INDEX idx_rawi_latinfold ON rawi(name_latin_fold);

CREATE TABLE rawi_critique (          -- jarh wa ta'dil per ulama
  id           INTEGER PRIMARY KEY,
  rawi_id      INTEGER NOT NULL REFERENCES rawi(id) ON DELETE CASCADE,
  critic_name  TEXT NOT NULL,                   -- 'Ibn Hajar','adz-Dzahabi'
  verdict_ar   TEXT NOT NULL,                   -- redaksi asli penilaian
  verdict_id   TEXT,
  polarity     TEXT NOT NULL CHECK (polarity IN ('ta\'dil','jarh','netral')),
  rank         INTEGER,                         -- 1 tertinggi .. 6 terendah
  source_id    INTEGER NOT NULL REFERENCES sources(id),
  source_ref   TEXT
);

CREATE TABLE rawi_relations (         -- jaringan guru–murid
  teacher_id  INTEGER NOT NULL REFERENCES rawi(id),
  student_id  INTEGER NOT NULL REFERENCES rawi(id),
  confidence  REAL NOT NULL DEFAULT 1.0,
  derived_from TEXT,                            -- 'sanad' | 'rijal_book'
  PRIMARY KEY (teacher_id, student_id)
);

-- ══════════════════════════════════════════════════
-- 4. SANAD
-- ══════════════════════════════════════════════════
CREATE TABLE sanad_chains (          -- satu hadis bisa punya >1 jalur
  id          INTEGER PRIMARY KEY,
  hadith_id   INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  chain_index INTEGER NOT NULL DEFAULT 0,
  is_primary  INTEGER NOT NULL DEFAULT 1,
  raw_text_ar TEXT,
  UNIQUE (hadith_id, chain_index)
);

CREATE TABLE sanad_nodes (
  id            INTEGER PRIMARY KEY,
  chain_id      INTEGER NOT NULL REFERENCES sanad_chains(id) ON DELETE CASCADE,
  position      INTEGER NOT NULL,     -- 0 = mushannif, naik ke Nabi ﷺ
  rawi_id       INTEGER REFERENCES rawi(id),
  raw_name_ar   TEXT NOT NULL,        -- nama persis dalam sanad
  tahammul      TEXT,                 -- 'haddatsana','akhbarana','an',...
  resolved      INTEGER NOT NULL DEFAULT 0,  -- 1 bila rawi_id terkonfirmasi
  match_conf    REAL,
  UNIQUE (chain_id, position)
);
CREATE INDEX idx_sanad_nodes_rawi ON sanad_nodes(rawi_id);

-- ══════════════════════════════════════════════════
-- 5. DERAJAT & TAKHRIJ
-- ══════════════════════════════════════════════════
CREATE TABLE gradings (
  id            INTEGER PRIMARY KEY,
  hadith_id     INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  grade         TEXT NOT NULL CHECK (grade IN
                  ('shahih','shahih_li_ghairihi','hasan','hasan_li_ghairihi',
                   'dhaif','dhaif_jiddan','maudhu','mursal','munqathi','syadz')),
  graded_by     TEXT NOT NULL,        -- WAJIB. Tidak ada derajat anonim.
  verdict_ar    TEXT,
  source_id     INTEGER NOT NULL REFERENCES sources(id),
  source_ref    TEXT,
  is_default    INTEGER NOT NULL DEFAULT 0   -- yang ditampilkan di badge utama
);
CREATE INDEX idx_gradings_hadith ON gradings(hadith_id);

CREATE TABLE cross_takhrij (
  id               INTEGER PRIMARY KEY,
  hadith_id        INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  related_hadith_id INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  relation_type    TEXT NOT NULL CHECK (relation_type IN
                     ('mutaba_tammah','mutaba_qashirah','syahid',
                      'riwayat_bil_makna','identik')),
  similarity       REAL NOT NULL,     -- 0..1
  shared_sahabi    INTEGER NOT NULL DEFAULT 0,
  verified_by      TEXT,              -- nama verifikator manusia
  verified_at      TEXT,
  CHECK (hadith_id <> related_hadith_id),
  UNIQUE (hadith_id, related_hadith_id)
);
CREATE INDEX idx_takhrij_hadith ON cross_takhrij(hadith_id, similarity DESC);

CREATE TABLE fawaid (
  id          INTEGER PRIMARY KEY,
  hadith_id   INTEGER NOT NULL REFERENCES hadiths(id) ON DELETE CASCADE,
  kind        TEXT NOT NULL CHECK (kind IN
                ('faidah','asbab_wurud','istinbath_fiqhi','gharib_lafzh','syarah')),
  body_id     TEXT NOT NULL,
  body_ar     TEXT,
  scholar     TEXT,                  -- penulis syarah, bila ada
  source_id   INTEGER NOT NULL REFERENCES sources(id),
  source_ref  TEXT,
  sort_order  INTEGER NOT NULL DEFAULT 0
);

-- ══════════════════════════════════════════════════
-- 6. QA
-- ══════════════════════════════════════════════════
CREATE TABLE quarantine (
  id          INTEGER PRIMARY KEY,
  table_name  TEXT NOT NULL,
  row_ref     TEXT NOT NULL,
  rule_id     TEXT NOT NULL,         -- 'AI_LEAK_META','OCR_LATIN_IN_AR',...
  detail      TEXT,
  flagged_at  TEXT NOT NULL,
  status      TEXT NOT NULL DEFAULT 'open'
              CHECK (status IN ('open','fixed','false_positive'))
);

-- ══════════════════════════════════════════════════
-- 7. FULL-TEXT SEARCH (authoring-time)
-- ══════════════════════════════════════════════════
CREATE VIRTUAL TABLE hadith_fts USING fts5(
  text_ar_norm,
  translation_id,
  rawi_names,
  chapter_title,
  content = '',
  tokenize = 'unicode61 remove_diacritics 2'
);
```

**Catatan tuning FTS5:** `remove_diacritics 2` menangani diakritik Latin. Untuk harakat Arab, normalisasi sudah dilakukan di kolom `text_ar_norm` sebelum masuk index — jangan bergantung pada tokenizer bawaan untuk itu.

## 5.3 Skema JSON Chunk

`public/data/chunks/chunk_{N}.json` — memuat 500 hadis berurutan berdasarkan `hadiths.id`.

```jsonc
{
  "v": 4,                          // versi skema
  "chunk": 12,
  "range": [6000, 6499],           // rentang hadith_id
  "generated_at": "2026-09-20T00:00:00Z",
  "books": { "1": "bukhari", "2": "muslim" },   // lookup ringkas
  "items": [
    {
      "i": 6012,                   // hadith_id
      "b": 1,                      // book_id
      "n": 16,                     // hadith_no
      "c": 233,                    // chapter_id
      "ar": "حَدَّثَنَا … نص الحديث كاملاً بالحركات",
      "id": "Telah menceritakan kepada kami …",
      "s": 4,                      // sahabi rawi_id
      "g": {                       // grading default
        "gr": "shahih",
        "by": "Muttafaq 'alaih",
        "src": 3,
        "ref": "Fathul Bari 1/45"
      },
      "sn": [                      // sanad ringkas: [rawi_id, tahammul_code]
        [0, 0], [4, 1], [1287, 2], [9931, 1]
      ],
      "tx": [                      // takhrij: [related_id, type_code, sim]
        [12044, 1, 0.94], [20871, 3, 0.71]
      ],
      "fw": [                      // fawaid ringkas
        { "k": "faidah", "t": "Niat adalah syarat sahnya amal…", "src": 7 }
      ],
      "src": 1,                    // source_id matan
      "h": "a1b2c3d4"              // 8 char pertama content_sha256
    }
  ]
}
```

**Prinsip encoding:** nama field sependek mungkin (menghemat ~18% ukuran pada 38.000+ hadis), kode enum sebagai integer dengan tabel lookup di `manifest.json`. Keterbacaan manusia dikorbankan demi payload — dokumen ini menjadi kamusnya.

## 5.4 Skema Slim Search Index

Dipecah menjadi 8 shard agar bisa diunduh progresif: `slim_0.json` … `slim_7.json`, dishard berdasarkan hash token.

```jsonc
{
  "v": 3,
  "shard": 0,
  "of": 8,
  "N": 38932,                       // total dokumen (untuk IDF)
  "avgdl": 46.2,                    // rata-rata panjang dokumen
  "terms": ["صلا", "نيه", "عمل", "…"],   // dictionary
  "post": [
    // per-term: [df, [delta-encoded doc ids], [term freq], [field bitmask]]
    [1204, [12, 3, 7, 1, 44], [3,1,2,1,1], [5,1,1,3,1]]
  ]
}
```

Bitmask field: `1` = text_ar, `2` = translation_id, `4` = rawi_names, `8` = chapter_title. Nilai `5` berarti token muncul di teks Arab **dan** nama perawi.

## 5.5 Skema IndexedDB Klien

Database: `saung-hadis`, versi 4.

| Object Store | keyPath | Index | Isi |
|---|---|---|---|
| `meta` | `key` | — | versi data, timestamp sinkron, preferensi |
| `chunks` | `chunk` | `lastAccess` | payload chunk + waktu akses (untuk LRU) |
| `terms` | `term` | — | dictionary token → id internal |
| `postings` | `term` | — | posting list per token (baca selektif, bukan muat semua) |
| `rawi` | `id` | `tabaqah`, `nameFold` | data perawi |
| `bookmarks` | `id` (uuid) | `hadithId`, `folderId`, `createdAt` | daftar kajian |
| `notes` | `id` (uuid) | `hadithId`, `updatedAt` | catatan pribadi (Markdown) |
| `folders` | `id` (uuid) | `name` | koleksi kajian |
| `history` | `ts` | `query` | riwayat pencarian lokal |
| `outbox` | `id` | `kind` | laporan kesalahan menunggu koneksi |

### Contoh record `bookmarks` & `notes`

```jsonc
// bookmarks
{
  "id": "b_01J8XK…",
  "hadithId": 6012,
  "bookSlug": "bukhari",
  "hadithNo": 16,
  "folderId": "f_default",
  "snippet": "إنما الأعمال بالنيات",
  "createdAt": 1758326400000
}

// notes
{
  "id": "n_01J8XM…",
  "hadithId": 6012,
  "body": "Bandingkan dengan riwayat Muslim no. 1907.\n\nCatat: syaikh menyebut...",
  "tags": ["niat", "ushul-fiqh"],
  "updatedAt": 1758326500000
}
```

### Aturan Migrasi

- `onupgradeneeded` wajib menangani setiap lompatan versi secara eksplisit (`oldVersion` switch fall-through).
- **Store data turunan** (`chunks`, `terms`, `postings`, `rawi`) boleh dihapus dan dibangun ulang saat migrasi.
- **Store milik pengguna** (`bookmarks`, `notes`, `folders`) tidak pernah dihapus. Sebelum migrasi berisiko, ekspor otomatis ke satu blob JSON di store `meta` sebagai jaring pengaman.

## 5.6 Kamus Enum

### Tahaqah (skema Ibn Hajar, 12 tingkat)
`1` Sahabat · `2` Tabi'in kibar · `3` Tabi'in wustha · `4` Tabi'in shighar · `5` Tabi'in ashghar · `6` Sezaman tab. 5 tanpa riwayat dari sahabat · `7` Atba' tabi'in kibar · `8` Atba' tabi'in wustha · `9` Atba' tabi'in shighar · `10` Atba' atba' kibar · `11` Atba' atba' wustha · `12` Atba' atba' shighar

### Marātib Ta'dīl (peringkat 1 = tertinggi)
`1` *Tsiqah tsabt / hujjah* · `2` *Tsiqah* · `3` *Shaduq* · `4` *Shaduq yahim / laa ba'sa bih* · `5` *Maqbul* · `6` *Layyin al-hadits*

### Marātib Jarḥ (peringkat 1 = paling ringan)
`1` *Layyin* · `2` *Dha'if* · `3` *Dha'if jiddan / munkar al-hadits* · `4` *Matruk* · `5` *Muttaham bil-kadzib* · `6` *Kadzdzab / wadhdha'*

### Tahammul wa Adā' (kode di `sanad_nodes.tahammul`)
`0` — (Nabi ﷺ) · `1` *haddatsanā* · `2` *akhbaranā* · `3` *anba'anā* · `4` *'an* · `5` *sami'tu* · `6` *qāla* · `7` *dzakara* · `9` tidak diketahui

### Relation Type Takhrij (kode di chunk)
`1` *mutāba'ah tāmmah* · `2` *mutāba'ah qāshirah* · `3` *syāhid* · `4` *riwāyah bil-ma'nā* · `5` identik

---

# BAGIAN 6 — PHASED IMPLEMENTATION ROADMAP

## Prinsip Roadmap

1. **Tidak ada fitur baru di atas fondasi yang retak.** Fase 1 harus tuntas sebelum Fase 2 dimulai.
2. **Setiap fase punya *exit criteria* yang terukur**, bukan "kira-kira sudah selesai".
3. **Data lebih dulu, fitur belakangan.** Fitur cantik di atas data buruk adalah kerugian ganda.
4. Setiap fase diakhiri dengan **tag rilis + snapshot data + changelog publik**.

---

## FASE 0 — Audit & Instrumentasi (1–2 minggu)

*Belum ada di permintaan Anda, tetapi wajib: Anda tidak bisa memperbaiki apa yang tidak Anda ukur.*

| Epik | Deliverable |
|---|---|
| Baseline performa | Laporan Lighthouse mobile+desktop untuk 5 halaman kunci, angka tercatat |
| Inventaris data | Query SQL: berapa hadis punya sanad? punya derajat? punya terjemah? per kitab |
| Inventaris bug | Daftar lengkap fitur yang "masih error" dengan langkah reproduksi |
| Bundle audit | Ukuran tiap aset yang dikirim ke klien, urut dari terbesar |
| Instrumentasi | Pasang pencatatan kueri 0-hasil + metrik search latency |

**Exit criteria:** ada satu dokumen berisi angka. Tanpa ini, Fase 1 hanya menebak.

---

## FASE 1 — Fondasi & Stabilisasi (6–8 minggu)

**Tujuan:** produk yang ada sekarang menjadi *solid*, bukan bertambah besar.

### Epik 1.1 — Sanitasi Data 100%
- Jalankan aturan Tahap 5 (§2.2) pada seluruh korpus.
- Tinjau manual seluruh isi tabel `quarantine` hingga kosong atau berstatus resolved.
- Tambahkan kolom provenans (`source_id`, `source_ref`, `content_sha256`) ke seluruh baris material.
- Hapus/tandai seluruh derajat yang tidak punya `graded_by`.
- **Exit:** 0 baris quarantine berstatus `open`; 100% `hadiths` punya `source_id`.

### Epik 1.2 — Zero Layout Bug Mobile
- Audit setiap halaman pada 360px, 390px, 414px.
- Terapkan checklist harakat (§4.3.2) pada semua komponen bertesk Arab.
- Konversi seluruh CSS ke properti logis; isolasi bidi pada semua teks campuran.
- Semua touch target ≥ 44px.
- **Exit:** 0 horizontal overflow; 0 harakat terpotong; axe-core 0 violation serius.

### Epik 1.3 — Formalisasi Design System
- Ekstrak semua nilai hardcoded ke `tokens.css`.
- Bangun halaman `/dev/tokens` yang menampilkan seluruh token & komponen (style guide internal).
- Dark & light mode konsisten di semua komponen.
- **Exit:** grep repo tidak menemukan hex color di luar `tokens.css`.

### Epik 1.4 — Performa
- Terapkan anggaran §2.4.1 sebagai gate CI.
- Pindahkan pencarian ke Web Worker.
- Implementasi LRU chunk + virtualized list.
- Perbaiki Service Worker: strategi per-aset, aset berversi, offline fallback.
- **Exit:** LCP p75 mobile < 2,5 s; Lighthouse Perf ≥ 90; pencarian tidak memblokir UI.

### Epik 1.5 — Integritas & Transparansi
- `manifest.json` dengan SHA-256; verifikasi di klien.
- Halaman `/metodologi`: daftar sumber, lisensi, kebijakan anti-halusinasi, changelog.
- Tombol "Laporkan kesalahan" di setiap hadith card.
- **Exit:** halaman metodologi live; alur laporan berfungsi end-to-end.

---

## FASE 2 — Ekspansi Turats & Data Pipeline (8–12 minggu)

**Tujuan:** kedalaman data, bukan jumlah fitur.

### Epik 2.1 — Pipeline sebagai Produk
- Restrukturisasi pipeline Python menjadi tahapan modular (§2.2) dengan test.
- Perintah tunggal `make build-data` yang deterministik dan reproducible.
- Dry-run + diff report: "rilis ini mengubah 1.204 baris, berikut rinciannya".

### Epik 2.2 — Kelengkapan Korpus
- Musnad Ahmad lengkap (27.647) dengan penomoran Ihya' at-Turats + Ar-Risalah.
- Sunan ad-Dārimī lengkap.
- Rekonsiliasi penomoran lintas edisi (tabel `hadith_no_alt`).

### Epik 2.3 — Lapisan Sanad Penuh
- Parse `sanad_text_ar` → `sanad_chains` + `sanad_nodes`.
- Resolusi nama → `rawi_id` (disambiguasi berbasis tabaqah + guru/murid, diverifikasi manusia untuk kasus ambigu).
- Bangun `rawi_relations` dari sanad aktual.
- **Exit:** ≥ 80% simpul sanad `resolved = 1`.

### Epik 2.4 — Syarah & Fawaid
- Integrasi Fathul Bari & Syarah Nawawi via OpenITI, dipetakan ke `hadith_id`.
- Tab Fawaid menampilkan syarah dengan atribusi penuh.

### Epik 2.5 — Search v2
- Light stemming Arab + kamus root 2.000 kata.
- Transliterasi dua arah (§2.3.5).
- Indeks progresif 8 shard + hot-index.
- Operator lanjutan (`kitab:`, `rawi:`, `"frasa"`).
- **Exit:** kueri 0-hasil turun ≥ 60% dibanding baseline Fase 0.

---

## FASE 3 — Advanced Research Tools (10–14 minggu)

**Tujuan:** menjadi alat kerja mahasiswa dan peneliti.

### Epik 3.1 — Graf Sanad Multi-Jalur
- Visualisasi graf (bukan rantai linear) untuk hadis dengan banyak jalur.
- Penggabungan simpul: perawi yang sama muncul sekali dengan percabangan.
- Penanda titik temu (*madar al-isnad*) dan mata rantai terlemah.
- Ekspor diagram sebagai SVG/PNG untuk dipakai di makalah.

### Epik 3.2 — Komparasi Matan Otomatis
- Algoritma diff level kata dengan kesadaran morfologi Arab.
- Mode tiga kolom untuk membandingkan >2 riwayat.
- Ringkasan otomatis perbedaan: "tambahan lafaz", "pengurangan", "riwayat bil-makna".

### Epik 3.3 — Ekspor Ilmiah
- Sitasi: APA 7, Turabian, Chicago, MLA, + format footnote skripsi Indonesia.
- Ekspor tabel takhrij ke Markdown, CSV, dan DOCX-ready.
- Ekspor "berkas riset": kumpulan hadis + catatan + sanad dalam satu file.

### Epik 3.4 — Workspace Penelitian
- Folder kajian bertingkat, tag, pencarian dalam catatan.
- Ekspor/impor seluruh workspace sebagai JSON (portabilitas data pengguna).

---

## FASE 4 — Community & Personal Study (12+ minggu)

### Epik 4.1 — Audio Tilawah Matan
- Rekaman qari untuk matan (bukan TTS — **penting**: TTS pada teks hadis berisiko salah baca harakat).
- Mulai dari Arba'in Nawawi + Bulughul Maram sebagai subset terkurasi.
- Pemutar dengan sinkronisasi highlight kata.

### Epik 4.2 — Sinkronisasi Cloud (Opt-in)
- Enkripsi sisi klien; server hanya menyimpan blob terenkripsi.
- Model konflik: last-write-wins per-record dengan riwayat versi lokal.
- Tetap 100% berfungsi tanpa akun.

### Epik 4.3 — Hadith Flashcards
- Spaced repetition (SM-2) untuk hafalan matan.
- Deck bawaan: Arba'in Nawawi, hadis-hadis pokok per bab fiqih.
- Mode hafalan: sembunyikan sebagian matan, ungkap bertahap.

### Epik 4.4 — Kontribusi Terkurasi
- Alur usulan koreksi dari pengguna → antrian review → verifikator → rilis data.
- **Bukan** wiki terbuka. Setiap perubahan tetap melewati verifikasi.

---

## Risk Register

| Risiko | Dampak | Kemungkinan | Mitigasi |
|---|---|---|---|
| Lisensi sumber data bermasalah | Tinggi | Sedang | Audit lisensi di Fase 1; utamakan OpenITI & sumber yang jelas izinnya; halaman atribusi lengkap |
| Kesalahan data lolos ke publik | Sangat tinggi | Sedang | Pipeline berlapis, quarantine, tombol lapor, changelog data publik |
| Kompleksitas vanilla JS jadi tidak terkelola | Sedang | Tinggi | Struktur modul ketat (§2.1), satu file = satu tanggung jawab, style guide internal |
| Indeks 14 MB gagal di perangkat low-end | Tinggi | Sedang | Indeks progresif + hot-index + fallback pencarian linear |
| Resolusi nama perawi salah (Muhammad bin X) | Tinggi | Tinggi | Disambiguasi wajib manual untuk ambiguitas; kolom `match_conf` + tampilkan ketidakpastian ke pengguna |
| Proyek melambat karena solo developer | Sedang | Tinggi | Roadmap berfase dengan exit criteria; jangan mulai fase baru sebelum yang lama tuntas |
| Tekanan menambah fitur AI | Sedang | Tinggi | Kebijakan §2.5.2 tertulis; AI hanya di lapisan navigasi, tidak pernah di lapisan teks |

---

# LAMPIRAN

## L.1 Definition of Done (per fitur)

Sebuah fitur dianggap selesai bila **seluruh** poin terpenuhi:

- [ ] Berfungsi di 360px dan 1440px.
- [ ] Teks Arab lolos checklist harakat (§4.3.2).
- [ ] Hanya memakai token dari `tokens.css`.
- [ ] Dark & light mode diverifikasi.
- [ ] Dapat dinavigasi penuh dengan keyboard; fokus terlihat.
- [ ] Seluruh touch target ≥ 44px.
- [ ] Tidak ada `innerHTML` untuk konten data.
- [ ] Edge case relevan dari §3.6 tertangani.
- [ ] Tidak menaikkan payload kritis melewati anggaran.
- [ ] Bekerja (atau gagal dengan anggun) saat offline.
- [ ] Data yang ditampilkan punya jalur provenans.

## L.2 Konvensi Penamaan

| Ranah | Konvensi | Contoh |
|---|---|---|
| Berkas CSS | kebab-case | `hadith-card.css` |
| Kelas CSS | BEM ringkas | `.hadith-card__matan--focus` |
| Token CSS | `--{kategori}-{nama}-{varian}` | `--color-accent-hover` |
| Modul JS | camelCase | `searchWorker.js` |
| Tabel SQL | snake_case jamak | `sanad_nodes` |
| Slug kitab | lowercase ASCII | `ibn-majah` |
| Rute | lowercase, tanpa trailing slash | `/kitab/bukhari/12` |

## L.3 Glosarium

| Istilah | Makna dalam konteks produk |
|---|---|
| **Matan** | Redaksi isi hadis setelah sanad |
| **Sanad / Isnād** | Rantai periwayat |
| **Takhrīj** | Penelusuran hadis ke sumber-sumber aslinya |
| **Mutāba'āt** | Riwayat penguat dari jalur sahabat yang sama |
| **Syawāhid** | Riwayat penguat dari sahabat yang berbeda |
| **Jarḥ wa Ta'dīl** | Kritik dan rekomendasi terhadap perawi |
| **Ṭabaqāt** | Lapisan generasi perawi |
| **Tahammul wa Adā'** | Cara menerima dan menyampaikan hadis (*haddatsanā*, *'an*, dst.) |
| **Madār al-Isnād** | Titik temu jalur-jalur sanad pada satu perawi |
| **Zero-Generation Policy** | Larangan mutlak teks korpus dihasilkan model bahasa |
| **Hot-index** | Subset indeks yang di-preload untuk pencarian instan |

---

*Dokumen ini adalah baseline hidup. Setiap keputusan arsitektural baru dicatat sebagai ADR di `docs/adr/` dan dokumen ini diperbarui nomor versinya.*

**v1.0 · 20 September 2026**
