# Patch Dashboard — Panduan Penerapan

**File yang dipatch:** `admin/server.py`
**Status patch:** terverifikasi bisa diterapkan (`git apply --check` = lolos)
**Sifat:** HANYA menambah/mengganti baris. Tidak menghapus fitur apa pun.

---

## Kenapa patch, bukan `admin/server.py` langsung?

`admin/server.py` sedang punya **±2.597 baris perubahan yang belum di-commit**
(kerja tim yang belum disimpan). Bila saya mengedit file itu dan
meng-commit-nya, perubahan saya akan **tercampur** dengan pekerjaan mereka,
dan `git diff` tidak lagi bisa dipakai untuk memeriksa patch ini.

Jadi patch ini disiapkan terpisah: **Bos bisa review dulu**, baru diterapkan
saat `admin/server.py` sudah bersih.

---

## Isi patch

| Kode | Berkas/fungsi | Perubahan | Alasan |
| --- | --- | --- | --- |
| **P0-1** | `__main__` (baris terakhir) | `('0.0.0.0', PORT)` → `('127.0.0.1', PORT)` | Menutup panel dari seluruh jaringan. Sebelumnya terbuka TANPA autentikasi. |
| **P0-2** | 7 titik di `PAGE` (JS) | `${...}` → `${esc(...)}` | Mencegah XSS dari pesan error API & judul worker. |
| **P1-1a** | sebelum `get_audit_batch_status_data()` | tambah `_baca_ekor_log()` | Pengganti `readlines()` yang memuat seluruh file. |
| **P1-1b** | log primary | `readlines()[-35:]` → `_baca_ekor_log(...)` | Biaya baca jadi tetap, tidak ikut membesar. |
| **P1-1c** | log resolver | idem | idem. |
| **P1-4** | `pollBatchAuditStatus()` bagian 5 | tambah pemeriksaan `textContent !==` | Hindari tulis DOM + reflow sinkron saat log tidak berubah. |

**Total:** 12 hunk, +1.281 karakter (hanya menambah).

### Titik P0-2 (7 lokasi)

| Baris | Nilai |
| --- | --- |
| 3736 | `${wCfg.title \|\| wid}` |
| 6158 | `${d.error}` |
| 6235 | `${err.message}` |
| 6335 | `${d.error \|\| 'Kesalahan server'}` |
| 6405 | `${err.message}` |
| 6423 | `${d.error \|\| 'Data tidak ditemukan'}` |
| 6482 | `${err.message}` |

---

## Cara menerapkan

### Pilihan 1 — `git apply` (disarankan)

```bash
cd /path/ke/saung-hadis

# Lihat isi patch dulu
cat docs/PATCH_DASHBOARD_v1_CRLF.diff

# Uji tanpa mengubah berkas
git apply --check docs/PATCH_DASHBOARD_v1_CRLF.diff

# Terapkan
git apply docs/PATCH_DASHBOARD_v1_CRLF.diff
```

### Pilihan 2 — `patch` (Linux/macOS)

```bash
patch -p1 < docs/PATCH_DASHBOARD_v1_CRLF.diff
```

### Pilihan 3 — pakai berkas hasil yang sudah dipatch

Berkas `docs/PATCH_DASHBOARD_v1_HASIL.py` adalah `admin/server.py` **yang sudah
dipatch**. Bos bisa langsung menyalinnya:

```bash
cp docs/PATCH_DASHBOARD_v1_HASIL.py admin/server.py
```

> ⚠️ **Perhatian:** pilihan 3 menimpa berkas. Gunakan hanya bila perubahan
> yang belum di-commit sudah diamankan (`git add` / commit / stash) lebih dulu.

---

## Perbedaan dua berkas patch

| Berkas | Line ending | Cara pakai |
| --- | --- | --- |
| `PATCH_DASHBOARD_v1_CRLF.diff` | CRLF (sesuai berkas asli) | `git apply` langsung |
| `PATCH_DASHBOARD_v1.diff` | LF | `git apply --ignore-whitespace` |

`admin/server.py` memakai CRLF, jadi versi CRLF lebih aman. Versi LF disediakan
untuk perkakas yang menormalkan line ending.

---

## Setelah menerapkan — verifikasi

```bash
# 1. Berkas masih Python yang sah
python -m py_compile admin/server.py

# 2. Patch benar-benar berlaku
python tools/periksa-dashboard.py

# 3. Cek port benar-benar loopback saja (di VPS)
ss -tlnp | grep 8777
#    Harus: 127.0.0.1:8777      (BUKAN 0.0.0.0:8777)

# 4. Restart service
sudo systemctl restart saung-dashboard

# 5. Pastikan panel tetap bisa diakses dari komputer sendiri
curl -I http://127.0.0.1:8777/
```

### Akses dari komputer lain lewat SSH tunnel

Setelah P0-1 diterapkan, panel tidak lagi terjangkau dari luar. Untuk mengaksesnya:

```bash
ssh -L 8777:localhost:8777 user@IP_VPS
```

Lalu buka `http://127.0.0.1:8777` di browser komputer sendiri.
Di Windows bisa juga: `ssh -N -L 8777:localhost:8777 user@IP_VPS`

---

## Yang BELUM dikerjakan (sengaja)

| Item | Alasan ditunda |
| --- | --- |
| **CORS wildcard `*`** (L6540) | Jadi tidak bermakna setelah bind ke loopback. Jangan diperbaiki terpisah. |
| **57 warna mentah di JS** | Merusak tampilan mode gelap. Perlu keputusan token baru dulu. |
| **Polling idle & tab tidak aktif** | Butuh perubahan alur, lebih dari sekadar patch. |
| **Rotasi log** | Sebaiknya dikerjakan bersama pipeline worker (bukan berkas ini). |
| **Pisah `static/` (6.900 baris frontend)** | Pekerjaan tersendiri, bukan patch sekali jalan. |

Semua item di atas tercatat di `tools/periksa-dashboard.py` supaya bisa
diperiksa ulang kapan saja.

---

## Kalau patch ditolak (tidak apply)

Kemungkinan `admin/server.py` sudah berubah. Solusi:

1. Pakai **pilihan 3** (salin `PATCH_DASHBOARD_v1_HASIL.py`), **atau**
2. Terapkan manual — perubahannya kecil dan lokasinya sudah didaftar di tabel
   atas, **atau**
3. Minta saya membuat ulang patch dari versi terbaru berkas.
