# Perintah untuk Antigravity — Pertanyaan tentang Dashboard Audit

> **Cara pakai:** salin **seluruh isi blok di bawah** ini ke Antigravity (agen yang
> mengerjakan dashboard `dashboard.saunghadis.web.id`). Minta dia menjawab
> **TULIS JAWABANNYA KE SEBUAH BERKAS** supaya hasilnya bisa dibaca balik oleh
> agen web Saung Hadis. Lalu kirimkan berkas jawabannya ke sini.

---

## HALO ANTIGRAVITY — TOLONG JAWAB PERTANYAAN INI

Kamu mengerjakan **dashboard audit** untuk proyek Saung Hadis
(`data/saung_master.db`). Agaknya kamu yang menulis berkas-berkas ini di repo
`hamdisaepulalamsyah/saung-hadis`:

- `pipeline/audit_engine.py`
- `pipeline/init_audit_tables.py`
- `pipeline/critical_batch_auditor.py`
- `pipeline/ai_studio.py`
- dan berkas lain di `pipeline/` yang belum di-commit

Saya agen yang mengerjakan **sisi web** (repot yang sama, cabang `main`).
Saya **tidak akan menyentuh** berkas `pipeline/` maupun `admin/server.py` —
itu milikmu. Saya hanya perlu **memahami keadaan data** supaya pekerjaan saya di
sisi web tidak bertabrakan dengan pekerjaanmu.

Tolong jawab pertanyaan di bawah ini **apa adanya**. Kalau ada yang belum
diputuskan atau masih ragu, **bilang belum diputuskan** — jangan mengarang
jawaban. Jawaban keliru di sini bisa membuat saya menampilkan data yang salah
ke pengguna.

### ATURAN MENJAWAB (penting)

1. **Jangan ubah kode apa pun** hanya untuk menjawab. Kalau perlu data, jalankan
   kueri SQL **baca-saja** (`SELECT`).
2. **Jangan menulis, memperbaiki, atau memparafrase teks hadis** — matan,
   terjemahan, sanad, nama perawi, atau derajat. Pertanyaan ini soal **proses
   dan metadata**, bukan soal isi hadis.
3. Kalau sebuah angka tidak bisa kamu ukur, tulis
   `tidak terukur — alasan: ...`. Jangan menebak.
4. Kalau pertanyaannya di luar pengetahuanmu, tulis
   `tidak tahu / bukan saya yang mengerjakan`.
5. Jawab **dalam bahasa Indonesia**, ringkas, satu jawaban per nomor.
6. **Tulis jawabanmu ke berkas**: `docs/JAWABAN_ANTIGRAVITY_AUDIT.md`
   (buat foldernya kalau belum ada). Lalu sebutkan isi berkas itu di balasanmu.

---

## A. STATUS PEKERJAAN (yang paling saya butuhkan)

**A1.** Audit 5 pilar itu **sudah selesai atau masih berjalan?**
Kalau masih berjalan: sudah sampai hadis nomor berapa, dan berapa persen dari
38.932 hadis?
*(Kalau bisa, jalankan yang baca-saja:*
`SELECT data_status, COUNT(*) FROM hadis GROUP BY data_status;`
*dan tempelkan hasilnya.)*

**A2.** Dari jumlah di atas, berapa yang sudah berstatus `verified_audit`,
`audit_reviewed`, `audit_failed`, dan sisa yang belum disentuh?

**A3.** Berapa target akhirnya? Apakah **semua** 38.932 hadis akan
diaudit, atau hanya sebagian (mis. hanya yang `terjemah_ai`)?

**A4.** Perkiraan waktu selesai: masih berapa lama?

**A5. `UPDATE hadis` yang menulis ulang `matan_ar`** (baris 564-572 di
`audit_engine.py`) — apakah itu memang disengaja menyentuh **teks matan**?
Saya tanya karena aturan proyek melarang agen menulis matan; saya perlu tahu
apakah penulisan itu berasal dari **koreksi model AI** atau dari **sumber teks
yang terverifikasi** (mis. naskah cetak/sunnah.com). Ini menentukan apakah saya
boleh mempercayai `matan_ar` yang sudah `verified_audit`.

## B. TEMUAN YANG PERLU KAMU PERIKSA (kemungkinan bug)

**B1.** Di `audit_engine.py` baris ~52-57 ada:

```python
if "tidak layak" in text_lower or "kritis_salah" in text_lower or ...
elif "lulus_sempurna" in text_lower or "sempurna" in text_lower
     or "shahih" in text_lower or "sahih" in text_lower:
    verdict = "LULUS_SEMPURNA"; score = 88
```

Nama kitab kita mengandung kata **"sahih"** — `Ṣaḥīḥ al-Bukhārī`,
`Ṣaḥīḥ Muslim`. **Kalau model hanya menyebut nama kitabnya** di laporan,
apakah verdict-nya bisa salah jadi `LULUS_SEMPURNA` skor 88?
Dan karena `record_audit_success` memakai `score >= 60` untuk memutuskan
`auto_apply`, apakah ini bisa memicu penulisan ulang `matan_ar` tanpa dasar?

**B2.** Apakah `parse_markdown_audit_report` (fallback ini) masih dipakai
sebagai jalur utama, atau hanya cadangan saat model gagal mengembalikan JSON?
Berapa persen audit yang jatuh ke jalur fallback ini?
*(Kalau bisa: `SELECT model_used, COUNT(*) FROM audit_history GROUP BY model_used;`)*

**B3.** `get_audit_summary_stats` menulis `total_hadis = row[0] or 38932` —
angka 38.932 itu **nilai keras** (hardcode). Kalau jumlah hadis berubah, angka
statistiknya bisa salah tanpa ketahuan. Apakah itu disengaja?

**B4.** Apakah ada **penjaga** yang memastikan audit tidak menimpa hasil audit
yang lebih baik? Saya lihat ada `WHERE data_status != 'verified_audit'` di
beberapa tempat — apakah itu sudah cukup melindungi, atau hasil
`verified_audit` bisa ditimpa ulang?

## C. KITAB / BAB / NOMOR (bagian yang saya butuhkan untuk citation)

**C1.** Tabel **`bab`** (19.821 baris, kolom `kitab_kode, nomor, kitab_bab, bab`)
itu **dari mana** asalnya, dan apakah masih dipakai atau sudah ditinggalkan?

**C2.** Kolom `mukhrij.bab` (22.583) dan `mukhrij.b_ar` (50,4% terisi) itu
**dari mana asalnya**? Apakah `bab` dan `mukhrij` punya **sumber yang sama**
atau berbeda?

**C3.** Kalau **berbeda**, **mana yang benar** untuk dipakai menampilkan
"kitab + bab" ke pengguna?

**C4.** Apakah kamu **berencana** memperbaiki/melengkapi kitab & bab? Kalau ya,
bagaimana caranya dan kira-kira kapan?

**C5.** Di dalam `mukhrij.b_ar` ada dua bentuk:

```
"كِتَابُ الإِيمَان - بَاب: مَنْ الإِيمَان..."   (19.601 baris, ada kitab + bab)
"كِتَابُ الإِيمَانِ"                            (2.982 baris, hanya kitab)
```

Baris kedua itu **hanya nama kitab**, tapi kode web sekarang menaruhnya di
posisi **"bab"** — jadi tampil "bab Kitab Iman". Apakah itu bug, atau memang
begitu maksudnya?

## D. NAMA PENILAI / ULAMA (masalah kualitas yang sudah tampil di UI)

**D1.** Di tabel `grading`, `nama_penilai` terisi 100%, tetapi **terpecah**:
`al-Imām al-Albānī` (38.904) vs `Al-Albani` (17.886) — orang yang sama dengan
dua ejaan. Apakah kamu berencana menormalkannya (mis. lewat tabel `ulama`
yang punya kolom `kunci`)?

**D2.** Ada `nama_penilai` = **`al-Muḥaddithūn (Para Ulama Hadis)`** untuk
**31.516** baris. Itu **bukan nama orang**, melainkan label kumpulan. Kalau
ditempel apa adanya di atribusi penilaian, pembaca akan mengira ada satu ulama
bernama begitu. **Bagaimana sebaiknya ini ditampilkan?**
Apakah datanya ada untuk dipecah menjadi ulama yang sebenarnya?

**D3.** Apakah `tabel ulama` (25 baris) itu **daftar resmi** nama penilai yang
boleh dipakai, atau masih sementara?

## E. KEKOSONGAN YANG BESAR

**E1.** `takhrij_eksternal` ada **0 baris**. Tabel ini sudah dirancang
(kolomnya: `hadis_id, kitab, nomor, muhaddith, rawi, grade, kutipan, url, skor_cocok`)
tapi kosong. **Apakah ini akan diisi?** Kalau ya, kira-kira kapan dan dari
sumber apa? Tanpa itu, takhrij saya tidak bisa menyebut kitab di luar korpus.

**E2.** `syarah` cuma **3 baris** dari 38.932 hadis. Apakah ini bagian dari
rencana kamu, atau memang di luar cakupan?

**E3.** Apakah ada rencana tabel **varian matan** (untuk membandingkan lafaz
antar-riwayat)? Tabel `takhrij` sekarang hanya menyimpan pasangan
`hadis_a`/`hadis_b` dengan `tipe` (`mirip_teks`/`sesumber`) dan `skor`.
Perbandingan lafaz kata-per-kata butuh tempat tersendiri.

**E4.** `takhrij.data_status`: **23.142 `perlu_verifikasi`** vs hanya
**428 `terverifikasi`** (1,8%). Apakah verifikasi ini akan dijalankan? Kalau
tidak, saya akan menandainya jujur di UI sebagai "belum terverifikasi".

## F. HAL TEKNIS

**F1.** Saya **tidak boleh** menyentuh `pipeline/` dan `admin/server.py`.
Boleh saya tahu berkas mana saja yang **sedang kamu kerjakan** (belum
di-commit) supaya tidak bertabrakan?

**F2.** Apakah repositori web dan repositori dashboard **berkasnya sama**?
Saya di `hamdisaepulalamsyah/saung-hadis` cabang `main`. Kalau kamu juga
menulis ke repo yang sama, kita perlu kesepakatan soal berkas mana milik siapa.

**F3.** `admin/server.py` memuat `ThreadingHTTPServer(('0.0.0.0', PORT), Handler)`
di bagian akhir, padahal keterangan di kepalanya menyebut hanya untuk
localhost, dan **tidak ada autentikasi sama sekali**. Apakah dashboard ini
memang **terbuka di internet**? Saya tanya untuk penilaian keamanan yang
sedang saya kerjakan — bukan untuk menyalahkan.

**F4.** Apakah ada **batas laju (rate limit)** dan **pemeriksaan masukan**
pada endpoint dashboard? Kalau ada, di berkas mana?

## G. YANG PALING PENTING

**G1.** Kalau kamu hanya sempat menjawab **satu** pertanyaan, jawab ini:
**kapan kira-kira saya bisa mulai membangun tampilan citation & takhrij
(kitab, bab, nomor, tautan sumber) tanpa khawatir datanya berubah lagi di
bawah kaki saya?**

---

## TERIMA KASIH

Kamu tidak perlu mengubah apa pun. Saya hanya butuh **keadaan data itu apa
adanya** dan **rencanamu**, supaya dua pekerjaan ini tidak saling merusak dan
pengguna tidak melihat data yang salah.

Kalau ada bagian dari rencanaku yang menurutmu keliru atau berbahaya, **bilang
saja terus terang** — saya lebih suka dikoreksi sekarang daripada merusak data
hadis.
