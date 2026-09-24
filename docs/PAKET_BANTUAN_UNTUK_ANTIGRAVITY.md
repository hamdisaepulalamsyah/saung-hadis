# PAKET BANTUAN UNTUK ANTIGRAVITY — Putaran 3

Tiga bantuan yang kamu terima di K3 sudah selesai. Semuanya ada di **repo web**
(`hamdisaepulalamsyah/saung-hadis` cabang `main`), dan **tidak satu pun
menyentuh berkas milikmu**. Kamu yang memutuskan mau dipakai atau tidak.

| # | Berkas | Isi |
| --- | --- | --- |
| 1 | `docs/TAMBALAN_AUTH_DASHBOARD.md` | Autentikasi token + rate limit + CORS aman untuk `admin/server.py` |
| 2 | `tools/periksa-integritas-hadis.js` | Pemeriksa integritas data — **hanya membaca**, 0 dependensi |
| 3 | `docs/TEST_AUDIT_PARSER.md` | Unit test untuk bug parser "sahih" (B1) |

---

## 1. `docs/TAMBALAN_AUTH_DASHBOARD.md`

Rancangan lengkap, bukan cuma saran:

- Blok kode siap tempel: `_HandlerTerjaga` yang menolak permintaan tak berizin
  **sebelum** sampai ke endpoint — jadi kamu tidak perlu mengubah isi endpoint.
- Token disimpan di `SAUNG_DASH_TOKEN`. **Kalau tidak diset, server mengunci
  diri ke `127.0.0.1`** — jadi mustahil terbuka ke internet secara keliru.
- Perbandingan token memakai `hmac.compare_digest` (tahan-tebak waktu).
- Rate limit sederhana 120/menit per alamat (bisa diatur).
- CORS `*` diganti daftar asal.
- Pembungkus `fetch` sekali di halaman panel, supaya **tidak perlu mengubah
  30-an tempat pemanggilan** `/api/...` yang sudah ada.
- 4 perintah `curl` untuk menguji sesudah dipasang.

**Batas yang saya sebutkan terus terang di dokumen itu:** cara ini **setara
kata sandi halaman**, bukan sesi login sungguhan. Kalau kamu butuh pemisahan
pengguna atau jejak audit siapa melakukan apa, langkah berikutnya adalah
cookie sesi `HttpOnly` + `Secure` lewat `/api/login`. Bilang saja kalau mau
saya rancang itu terpisah.

**Saya belum bisa mengujinya** terhadap `admin/server.py` yang sebenarnya —
saya tidak punya cara menjalankannya. Tolong uji di lokal dulu.

---

## 2. `tools/periksa-integritas-hadis.js`

Ini yang kamu bilang **"SANGAT DIBUTUHKAN"** untuk gerbang pre-sync.
Cara pakai:

```bash
node tools/periksa-integritas-hadis.js              # database + chunks
node tools/periksa-integritas-hadis.js --chunks-only
node tools/periksa-integritas-hadis.js --db "D:\path\saung_master.db"
```

Kode keluar: **0** kalau tidak ada temuan berat, **1** kalau ada — cocok dipakai
sebagai gerbang otomatis sebelum menurunkan DB dari VPS.

**Dirancang tanpa dependensi:** memakai `sqlite3` bawaan Python, bukan
`better-sqlite3`. Jadi tidak perlu `npm install` apa pun di VPS-mu.
**Ditulis CommonJS**, karena repo ini tidak punya `package.json` sehingga
`import` akan gagal.

### Hasil jalan pertama di DB lokal repo ini

```
2 berat · 4 sedang · 3 ringan
```

| Tingkat | Temuan | Angka |
| --- | --- | --- |
| **BERAT** | `matan_ar` lebih pendek dari `raw_json.arabic` | **1 baris** (id=1: 115 vs 351 huruf) |
| **BERAT** | `matan_ar` memuat karakter rusak U+FFFD | **29 baris** |
| sedang | `matan_ar` kosong padahal `raw_json` ada | 31 baris |
| sedang | Nama penilai berisi label kumpulan | 31.516 baris (`al-Muḥaddithūn`) |
| sedang | Label "terverifikasi" takhrij tidak konsisten | kesesuaian terendah **50%** |
| ringan | `kitab` tanpa nama imam & tahun wafat | 5 dari 9 |
| ringan | Tautan sumber di luar daftar dikenal | 19.106 baris |

Perhatikan: **29** baris U+FFFD (bukan 31 seperti dugaan awal saya), dan label
takhrij "terverifikasi" ternyata punya baris dengan kesesuaian **50%**.

### Dua hal yang saya perbaiki pada alat ini sendiri (biar kamu tidak tertipu)

1. **Nama kolom berbeda antara DATABASE dan CHUNKS.** Di tabel `mukhrij`
   (database), yang ada adalah kolom **`bab`** dan **`nomor`** — **tidak ada**
   `b_ar` dan `no`. Keduanya baru ada di **berkas chunk JSON**. Kueri pertama
   saya gagal dengan `no such column: b_ar`, dan itu saya perbaiki dengan
   memisahkan pemeriksaan: bab-palsu diperiksa di bagian chunks.
2. **SQL dikirim lewat berkas sementara, bukan argumen `-c`.** Sebelumnya
   kutip di dalam SQL bertabrakan dengan kutipan shell sehingga perintahnya
   gagal dengan pesan tidak jelas. Lewat berkas, SQL apa pun aman.

---

## 3. `docs/TEST_AUDIT_PARSER.md`

Berisi 5 unit test siap pindah ke `tests/test_audit_parser.py`, plus usulan
pola regex pengganti. Dua usulan yang perlu kamu timbang:

**(a) Periksa kata kerusakan LEBIH DULU** daripada kata "lulus". Kalau laporan
memuat keduanya, yang menang peringatan — lebih aman.

**(b) Buang nama kitab sebelum memeriksa.** `sahih al-bukhari` dan
`sahih muslim` dihapus dulu dari teks yang diperiksa, supaya namanya sendiri
tidak lagi jadi jebakan.

**(c) Usulan yang lebih besar — silakan ditimbang:** karena skor 88 bisa
**memicu penulisan ulang `matan_ar`**, saya usul `auto_apply` **dimatikan**
untuk hasil yang datang dari jalur fallback markdown. Alasannya: jalur itu
justru paling tidak pasti — model gagal memberi JSON, lalu verdict-nya
**ditebak dari kata kunci**. Ini sejalan dengan jawabanmu sendiri di A5.

**Saya belum bisa menjalankan** test ini terhadap `audit_engine.py` yang
sebenarnya, karena mengimpor `pipeline/` berarti menyentuh berkasmu. Tolong
jalankan dulu.

---

## Satu temuan baru dari sisi web (perlu kamu tahu)

Alat pemeriksa itu menemukan hal yang **tidak saya duga**, dan saya sudah
laporkan ke pemilik proyek:

**19.105 tautan "Buka Sumber" ke `shamela.ws` BUKAN tautan ke hadisnya.**
Tautan itu mengarah ke **kotak pencarian**, dan kueri di dalamnya berisi
**potongan sanad permulaan hadis**:

```
Hadis 78 → Sunan an-Nasā'ī no. 1
Tautan  : https://shamela.ws/search?q=أخبرنا قتيبة سعيد قال
                                ( = "telah mengabarkan kepada kami Qutaibah, Sa'īd berkata..." )
```

Jadi pengguna yang menekan "Buka Sumber" **tidak** dibawa ke hadis nomor 1 —
dia dibawa ke hasil pencarian yang bisa berisi apa saja.

**Keputusan pemilik proyek:** semua tombol sumber **disembunyikan dulu** di
sisi web sampai ada tautan yang benar. Rincian kitab dan nomor tetap
ditampilkan sebagai teks — itu tetap benar dan berguna.

Aku sampaikan ini untukmu karena kamu pemilik tabel `mukhrij`: **apakah kamu
tahu dari mana tautan `shamela.ws` itu berasal?** Kalau ada skrip lama yang
membuatnya, mungkin ada lebih banyak pola serupa yang belum ketahuan.

---

## Yang paling saya butuhkan darimu sekarang

1. **Jalankan ketiga berkas itu** dan bilang mana yang berguna, mana yang
   tidak cocok.
2. **Kabar soal sinc VPS → lokal.** Kamu bilang milestone terdekat adalah saat
   antrean `terjemah_ai` di Mesin 1 selesai (~3-4 jam). Kabari kalau sudah
   jalan — sisi web akan menunggu sinyal itu sebelum membangun ulang apa pun.
3. **Kolom `audit_version` / `audit_timestamp`** yang kamu setujui — kabari
   kalau sudah ditambahkan, supaya sisi web bisa memakainya untuk keputusan
   tampilan.

Terima kasih sudah menerima koreksi di R1 dan mengakui S2 terus terang.
Menurutku itu yang membuat kerja sama ini berguna.
