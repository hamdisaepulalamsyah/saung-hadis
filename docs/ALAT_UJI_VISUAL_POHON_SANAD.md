# Alat Uji Visual Pohon Sanad (`saung-tools`)

Alat ini dipasang **di luar repo**, di `C:\Users\Pyxis\saung-tools\`.
Sengaja di luar supaya tidak mengotori proyek: repo Saung Hadis tidak boleh
menerima dependensi baru tanpa persetujuan, dan `node_modules` untuk alat uji
ini tidak ada gunanya ikut ter-deploy (Vercel hanya menyajikan berkas statis).

---

## Kenapa alat ini ada

Sebelum ada alat ini, pohon sanad (`gambarPohonTasyjir`) ditulis **tanpa pernah
dilihat sekali pun**. Akibatnya tiga cacat nyata baru ketahuan belakangan:

1. Pohon tampil ~14 px (kena aturan global `svg:not([width]):not([height])`),
   dan tidak ada yang sadar karena tidak pernah dilihat.
2. Simpul titik temu memakai isi `--studio-bg` di atas `--studio-deck` →
   kontras **1,33:1**, ikonnya praktis lenyap (terlihat seperti kotak kosong).
3. Percobaan perbaikan berikutnya memakai satu ukuran simpul untuk semua →
   simpul jadi 87 px, lebih besar dari jarak antar tingkat, dan saling menumpuk.

Ketiganya hanya bisa ditemukan dengan **memeriksa hasilnya sebagai gambar**.
Maka alat ini memasang `sharp` untuk menggambar SVG hasil `app.js` menjadi PNG,
sehingga hasilnya bisa dilihat mata sebelum di-deploy.

---

## Isi folder

| Berkas | Guna |
| --- | --- |
| `package.json` | Menandai folder ini sebagai paket Node; berisi dependensi `sharp`. |
| `node_modules/` | Hasil `npm install` — berisi `sharp` (penggambar SVG→PNG). |
| `render-pohon.js` | Menjalankan `gambarPohonTasyjir()` dari `app.js`, menggambar ke `pohon-v168.png`. |
| `uji-kontras.js` | Mengukur rasio kontras WCAG semua pasangan warna pohon di **kedua** tema. |
| `pohon-v168.png` | Hasil render terakhir (nama berkas tidak ikut versi app). |

---

## Cara memakai

### 1. Gambar ulang pohon

```powershell
# Sekali saja: sediakan contoh sanad untuk diuji.
# Berkas ini dibaca dari %TEMP%\fixture-tasyjir.json
node C:\Users\Pyxis\saung-tools\render-pohon.js
```

Hasilnya: `C:\Users\Pyxis\saung-tools\pohon-v168.png`.
Buka berkas itu, lalu periksa: apakah ada nama yang terpotong, simpul bertumpuk,
atau teks yang menyatu dengan tepinya.

### 2. Ukur kontras

```powershell
node C:\Users\Pyxis\saung-tools\uji-kontras.js
```

Mengeluarkan rasio tiap pasangan warna dan menandai yang gagal. Ambangnya:
**4,5:1** untuk teks, **3:1** untuk tepi/garis (batas WCAG 2.x AA).

---

## PERINGATAN PENTING — jangan sampai menyesatkan diri sendiri

`render-pohon.js` memetakan token CSS (`var(--studio-gold)`) ke warna nyata
karena `sharp` tidak membaca `tokens.css`. **Peta itu harus diperbarui setiap
kali ada token baru**, kalau tidak token yang belum terdaftar akan gagal
diresolusi → warnanya transparan/hitam → gambar uji menipu.

Ini pernah terjadi: `--studio-gold` belum ada di peta, simpul mushannif tampak
hitam di PNG padahal di aplikasi sebenarnya emas. Skrip sekarang **menolak
jalan** bila menemukan token yang belum dipetakan, supaya kesalahan itu tidak
terulang diam-diam.

Hal yang sama berlaku untuk `uji-kontras.js`: nilai token tema terang **berbeda**
dari tema gelap (`--grade-accent-muttafaq` = `#10b981` di gelap, `#059669` di
terang). Memakai nilai yang salah menghasilkan laporan palsu — pernah terjadi,
dan sempat membuat saya melaporkan "8 kegagalan kontras" padahal setelah dipakai
nilai yang benar hanya tinggal **1**.

---

## Cara menghapus

Folder ini **tidak diperlukan** untuk menjalankan atau men-deploy Saung Hadis.
Menghapusnya tidak berpengaruh apa pun pada aplikasi:

```powershell
Remove-Item -Recurse -Force C:\Users\Pyxis\saung-tools
```

`sharp` dipilih (bukan Puppeteer/Playwright) justru supaya biaya ruangnya kecil:
Puppeteer/Playwright akan mengunduh Chromium ~150 MB, sedangkan `sharp` cukup
beberapa MB. `sharp` dipilih karena Node.js sudah ada di mesin ini.

---

## Cara memasangnya kembali (kalau nanti dihapus)

```powershell
mkdir C:\Users\Pyxis\saung-tools
cd C:\Users\Pyxis\saung-tools
npm init -y
npm install sharp
```

Lalu salin kembali `render-pohon.js` dan `uji-kontras.js` dari dokumen ini /
riwayat git di luar repo (keduanya **bukan** bagian dari repo Saung Hadis).

---

## Batas alat ini (jujur)

Alat ini **tidak** menggantikan pemeriksaan di peramban sungguhan. Yang tidak
bisa diuji di sini:

- Perilaku gulir dan zoom pohon di layar HP.
- Apakah pohon benar-benar muncul setelah tab Takhrīj dibuka (butuh data
  `PARALLEL_INDEX` dari IndexedDB, tidak tersedia di Node.js).
- Tema terang secara visual — `uji-kontras.js` mengukur angkanya, tetapi
  gambarnya hanya dirender untuk tema gelap.
- Animasi glow emas: `sharp` **tidak** menjalankan animasi CSS, jadi berkas PNG
  hanya menampilkan keadaan diam. Untuk memastikan denyutnya halus (dan mati
  saat `prefers-reduced-motion`), harus dicek di peramban.
