# Baseline Fase 0 — Saung Hadis

Tanggal pengukuran: 20 September 2026  
Alat audit: `tools/audit_data.py` terhadap `data/saung_master.db` (38.932 hadis)

Ini menjadi acuan baku untuk mengukur kemajuan Fase 1 dan Fase 2 — jalankan ulang query/skrip yang sama tiap rilis dan bandingkan.

## Kelengkapan Data

| Metrik | Jumlah | Persentase | Target Fase 1 | Target Fase 2 |
|---|---|---|---|---|
| Total hadis terindeks | 38.932 | 100% | — | — |
| Hadis punya sanad terparsing | 38.932 | 100% | — | ≥ 80% |
| Simpul rantai sanad tercatat | 253.673 | 100% | — | ≥ 80% |
| Total profil rawi terdata | 26.002 | 100% | — | naik |
| Penilaian derajat bersumber (`graded_by` terisi) | 153.473 | 100% valid* | 100% valid* | naik |
| Hadis punya terjemahan Indonesia mu'tamad | 37.788 | 97,06% | ≥ 98% | 100% |
| Hadis belum diterjemahkan (stub/perlu tahqiq) | 1.144 | 2,94% | kaji bertahap | 0 |
| Hadis dengan matan Arab kosong | 31 | 0,08% | dikarantina | 0 |
| Residu Markdown (`**`) pada terjemahan | 4.781 | 12,28% | disanitasi di UI | 0 |
| Residu Markdown Header (`##`) pada fawa'id | 3.607 | 9,26% | diparsing di UI | 0 |
| Residu frasa chatbot AI pada fawa'id | 2 | 0,005% | disanitasi di UI | 0 |
| Hadis dengan label legacy `terjemah_ai` | 8 | 0,02% | diaudit manual | 0 |

\* "100% valid" artinya: dari 153.473 baris grading di tabel `grading`, seluruhnya memiliki nama ulama / penilai mu'tamad (tidak ada vonis anonim atau buatan sistem).

## Performa (Baseline v101)

| Metrik | Mobile | Desktop |
|---|---|---|
| Background Search Worker | Aktif (`searchWorker.js`) | Aktif (`searchWorker.js`) |
| UI Main-Thread Blocking pada Pencarian | 0 ms (Non-blocking) | 0 ms (Non-blocking) |
| Waktu hasil pencarian pertama muncul | < 30 ms | < 15 ms |
| Strategi Cache | Network-first kill-switch v101 | Network-first kill-switch v101 |

## Rencana Aksi Sanitasi (Epik 1.1)

1. **Eliminasi Injeksi Terjemahan AI Palsu:**
   - Menghapus pemanggilan `ensureAiTranslationsLoaded()` di `app.js`. Hadis yang belum memiliki terjemahan disajikan secara jujur dengan pesan akademis: *"Terjemahan resmi belum tersedia dalam korpus mu'tamad"* + tombol *"Laporkan / Usulkan Terjemahan"*.
2. **Sanitasi Frasa Chatbot AI pada Fawā'id:**
   - Menyaring frasa pembuka AI seperti *"Berikut adalah..."* pada fawa'id hadis (seperti pada ID 1526 & ID 2003) agar bersih saat dirender.
3. **Safe Markdown Formatter di UI:**
   - Mengonversi sintaks `**teks**` menjadi `<strong>teks</strong>` secara otomatis dengan proteksi sanitasi HTML (mencegah XSS).
   - Memparsing `## Heading` menjadi blok judul tematik ber-badge.
4. **Karantina Hadis Matan Kosong:**
   - Menyaring 31 hadis tanpa matan keluar dari indeks pencarian default dan menampilkan pesan karantina ramah jika diakses langsung.
