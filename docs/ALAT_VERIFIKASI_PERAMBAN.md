# Alat Verifikasi Peramban — `saung-tools`

Alat ini dipasang atas permintaan pemilik proyek: *"pasang tools biar bisa akses
browser"*. Dipasang **di luar repo** (`C:\Users\Pyxis\saung-tools`), sama seperti
alat render pohon sanad.

---

## Kenapa alat ini dipasang

Sebelum ada alat ini, seluruh pekerjaan sisi web hanya diuji dengan **uji kode**
— membaca AST, memanggil fungsi, menghitung keluaran. Uji itu **10 dari 10 lulus**.

Lalu hasilnya diperiksa dengan **mata** di peramban sungguhan, dan **3 cacat
nyata** langsung ketahuan:

| # | Cacat | Kenapa lolos dari uji kode |
| --- | --- | --- |
| 1 | `KITAB: Belum tersedia` padahal babnya ada | Uji kode hanya memeriksa fungsi mengembalikan nilai, bukan **apakah tampilannya masuk akal** |
| 2 | Label tercetak **tanpa isi** (menggantung) | Tidak ada uji yang menghitung "label vs isi" |
| 3 | Teks Arab tidak muncul, hanya transliterasi | Uji kode tidak membaca **urutan render** |

**Pelajaran:** uji kode menjawab *"apakah fungsinya jalan"*. Ia **tidak**
menjawab *"apakah hasilnya benar dibaca orang"*. Dua hal berbeda.

---

## Isi folder

| Berkas | Guna |
| --- | --- |
| `package.json` | Dependensi: `playwright`, `sharp` |
| `node_modules/` | Chromium tidak di sini; ada di `%LOCALAPPDATA%\ms-playwright` |
| `verifikasi-browser.js` | Pemeriksa utama: memuat web, menguji 5 hal, ambil gambar |
| `potret-kartu.js` | Memotret **khusus** kartu sumber v171+ (bukan halaman beranda) |
| `render-pohon.js` | Menggambar pohon sanad ke PNG (lihat `docs/ALAT_UJI_VISUAL_POHON_SANAD.md`) |
| `uji-kontras.js` | Mengukur rasio kontras WCAG kedua tema |
| `hasil-verifikasi/` | Gambar hasil potret |

---

## CARA PAKAI — ada langkah wajib yang mudah terlupa

### Langkah 1: nyalakan server HTTP dulu

Web ini **TIDAK BISA** diuji lewat `file://`. `index.html` memakai
`<base href="/">` dan memuat berkas dengan path dari akar domain
(`tokens.css`, `app.js`, `chunks/...`). Lewat `file://` semua berkas itu gagal
dimuat — dan **seluruh pemeriksaan sesudahnya ikut gagal** karena fungsinya
memang belum ada.

Gejalanya di keluaran: `file:///C:/tokens.css?v=172 — ERR_FILE_NOT_FOUND`.

```powershell
cd C:\Users\Pyxis\Documents\saung-hadis
python -m http.server 8791 --bind 127.0.0.1
```

Biarkan jendela itu terbuka. (Percobaan pertama saya lupa ini, dan hasilnya
14 temuan "BERAT" — **semuanya cacat alat, bukan cacat web.**)

### Langkah 2: jalankan verifikasi

```powershell
node C:\Users\Pyxis\saung-tools\verifikasi-browser.js
```

Yang diperiksa:

1. halaman termuat tanpa galat konsol
2. versi yang aktif benar (bukan cache lama)
3. lima fungsi v171+ tersedia di peramban
4. `al-Muḥaddithūn` → "tidak tercatat", dan nama ulama asli **tidak** ikut terlabeli
5. URL palsu ditolak, URL sah diterima
6. kartu sumber ter-render dengan Kitab/Bab/Nomor terpisah
7. tombol sumber ≥44px, tidak ada elemen meluber di layar HP 360px

Gambar tersimpan di `hasil-verifikasi/`. **Lihat gambarnya** — itu bagian
terpentingnya.

### Langkah 3 (kalau perlu): potret khusus kartu

```powershell
node C:\Users\Pyxis\saung-tools\potret-kartu.js
```

Menghasilkan tiga gambar: desktop gelap, desktop terang, dan HP.

⚠️ Skrip ini bisa **timeout** saat memotret layar HP karena server
`http.server` bawaan Python hanya satu utas. Kalau itu terjadi, gambar desktop
sudah tersimpan duluan — pakai saja itu, atau jalankan ulang.

---

## Peringatan: jangan tertipu alat sendiri

**1. Alat ini bisa "menemukan" cacat yang sebenarnya cacat alat.**
Percobaan pertama menghasilkan 14 temuan BERAT. Semuanya berasal dari satu
sebab: lupa menyalakan server. **Selalu tanya dulu:** apakah gejalanya masuk
akal? `ERR_FILE_NOT_FOUND` pada `tokens.css` itu mustahil terjadi di produksi.

**2. Service worker mengganggu pengukuran.** Web ini punya kill-switch SW,
tetapi pendaftarannya masih bisa memicu reload di tengah pengukuran
(`Execution context was destroyed`). Alat ini memakai `serviceWorkers: 'block'`
— itu penyesuaian alat uji, **bukan** cacat web.

**3. Chromium headless tidak memuat font eksternal dengan baik.**
Pada potret awal, teks Arab tampil sebagai transliterasi. Itu **bukan** karena
kodenya salah — melainkan karena font Amiri belum termuat. Di peramban asli
dengan jaringan normal, font akan termuat.

---

## Cara memasang ulang (kalau folder dihapus)

```powershell
mkdir C:\Users\Pyxis\saung-tools
cd C:\Users\Pyxis\saung-tools
npm init -y
npm install playwright sharp
npx playwright install chromium
```

Ukuran Chromium sekitar 150 MB, tersimpan di `%LOCALAPPDATA%\ms-playwright`
(bukan di folder ini).

## Cara menghapus

```powershell
Remove-Item -Recurse -Force C:\Users\Pyxis\saung-tools
Remove-Item -Recurse -Force C:\Users\Pyxis\AppData\Local\ms-playwright
```

Menghapusnya **tidak berpengaruh** pada aplikasi Saung Hadis.

---

## Batas alat ini (jujur)

- **Headless**, bukan peramban sungguhan dengan mata manusia. Animasi, perilaku
  gulir di perangkat sentuh nyata, dan performa di HP kelas bawah tetap perlu
  diuji manual.
- **Belum menguji interaksi.** Alat ini menyisipkan HTML langsung ke DOM; ia
  tidak menekan tombol sungguhan untuk membuka tab Takhrij dari awal.
- **Belum menguji di jaringan nyata**, hanya `127.0.0.1`. Yang bergantung pada
  CDN (font, `parallel_index.js`) belum teruji.
- Hasil potret gambar saya yang baca, bukan pemilik proyek. Kalau ada yang
  terasa janggal bagi manusia, itu tetap lebih penting dari apa pun yang
  dikatakan alat ini.
