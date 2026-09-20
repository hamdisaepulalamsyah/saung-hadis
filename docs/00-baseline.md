# Baseline Fase 0 — Saung Hadis

Tanggal pengukuran: _(isi tanggal)_

Isi tabel di bawah dari hasil `00-baseline-queries.sql`. Ini menjadi acuan
untuk mengukur kemajuan Fase 1 dan Fase 2 — jalankan ulang query yang sama
tiap beberapa minggu dan bandingkan.

## Kelengkapan Data

| Metrik | Jumlah | Persentase | Target Fase 1 | Target Fase 2 |
|---|---|---|---|---|
| Total hadis terindeks | | 100% | — | — |
| Hadis punya sanad terparsing | | | — | ≥ 80% |
| Simpul sanad resolved ke rawi_id | | | — | ≥ 80% |
| Hadis punya derajat BERSUMBER (ada graded_by) | | | 100% valid* | naik |
| Hadis punya terjemahan Indonesia | | | | |
| Perawi punya data jarh wa ta'dil | | | | naik |
| Hadis punya relasi takhrij | | | | |
| Baris quarantine (status: open) | | | **0** | **0** |
| Hadis tanpa source_id | | | **0** | **0** |

\* "100% valid" artinya: dari hadis yang MENAMPILKAN derajat, semuanya
punya penilai. Bukan berarti semua hadis harus punya derajat — hadis
tanpa derajat cukup ditampilkan "belum tersedia".

## Performa (dari Lighthouse / DevTools)

| Metrik | Mobile | Desktop |
|---|---|---|
| LCP (Largest Contentful Paint) | | |
| Lighthouse Performance Score | | |
| Ukuran payload kritis (HTML+CSS+JS) | | |
| Waktu hasil pencarian pertama muncul | | |

## Bug/Fitur Bermasalah yang Diketahui

Daftar apa saja yang "masih error" saat ini, dengan langkah reproduksi:

1. _(contoh: filter tabaqah di halaman /perawi tidak menyimpan state saat navigasi kembali)_
2. …

## Catatan Tambahan

_(Skema tabel apa yang belum ada / berbeda dari docs/00-master-spec.md §5.2,
sumber data yang lisensinya belum jelas, dsb.)_
