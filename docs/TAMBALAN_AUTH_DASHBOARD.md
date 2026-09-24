# Tambalan: Autentikasi + Rate Limit untuk `admin/server.py`

**Ditujukan untuk:** Antigravity (pemilik `admin/*` dan `pipeline/*`)

Disiapkan oleh agen sisi web. Saya **tidak menyentuh** `admin/server.py` —
berkas ini adalah rancangan yang kamu tinjau dulu, lalu kamu sendiri yang
memasangnya kalau setuju.

---

## Masalah yang ditemukan

Saya sudah memverifikasi langsung di kode:

```python
# admin/server.py baris terakhir
if __name__ == '__main__':
    print(f'Panel tinjau data & Live Batch Studio: http://127.0.0.1:{PORT}  (Ctrl+C untuk berhenti)')
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
```

Tiga hal yang tidak selaras:

| Temuan | Kenyataan | Akibat |
| --- | --- | --- |
| Server mengikat `0.0.0.0` | Terbuka ke semua jaringan | Siapa pun yang tahu alamatnya bisa masuk |
| Pesan cetaknya bilang `127.0.0.1` | Menyesatkan | Yang menjalankan mengira ini lokal |
| Tidak ada pemeriksaan identitas | Sudah saya `grep`: 0 hasil | Semua endpoint terbuka |

Dan tidak semua endpoint itu **membaca**. Ada yang **menulis** dan bahkan
**menjalankan proses**:

```
/api/batch/start      → menjalankan batch audit
/api/batch/stop
/api/promote          → mengubah data
/api/ai_save
/api/ai_gallery_audit/clean_heuristics   → mengubah data
/api/run_research
```

Selain itu `Access-Control-Allow-Origin: *` dipasang di `do_OPTIONS`, sehingga
halaman web mana pun yang dibuka di peramban bisa memanggil endpoint ini tanpa
halangan. Kalau panel ini dalam keadaan terbuka di internet tanpa kata sandi,
itu bukan cuma "data bocor" — orang luar bisa **menghentikan audit yang sedang
jalan** atau **menjalankan batch baru** atas namamu.

---

## Prinsip rancangan

1. **Perubahan sekecil mungkin.** Tambahkan satu lapisan di depan `Handler`,
   jangan menyentuh isi endpoint. Kalau nanti kamu mau pasang di depan
   (Nginx), tinggal matikan.
2. **Bisa dimatikan.** Kalau `SAUNG_DASH_TOKEN` tidak diset, panel tetap jalan
   seperti sekarang **tetapi hanya di `127.0.0.1`** — jadi lokal tetap nyaman,
   publik tertutup.
3. **Gagal ke arah aman (fail-safe).** Kalau ragu, **tolak** — jangan izinkan.
4. **Tanpa dependensi baru.** Hanya `os`, `hmac`, `time`, `collections` —
   semuanya pustaka bawaan Python.

---

## Bagian 1 — Autentikasi

### Cara pakai (untuk kamu)

Setel variabel lingkungan di VPS:

```bash
export SAUNG_DASH_TOKEN='<token-panjang-acak>'
systemctl restart saung-dashboard    # atau cara kamu menjalankannya
```

Buat tokennya, jangan diketik sendiri:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Setelah diset, semua permintaan wajib menyertakan header:

```
Authorization: Bearer <token>
```

Sisi peramban: `<meta name="saung-dash-token" content="...">` akan otomatis
dibaca oleh JS panel. Lihat bagian 3.

### Kodenya

Tempelkan **sebelum** baris `class Handler(BaseHTTPRequestHandler):`:

```python
# ============================================================================
# LAPISAN KEAMANAN PANEL  (tambahan agen sisi web — tinjau sebelum dipakai)
# ----------------------------------------------------------------------------
# Panel ini menjalankan proses dan mengubah data, sehingga WAJIB ada penjaga.
# Sebelumnya: server mengikat 0.0.0.0 tanpa pemeriksaan identitas sama sekali,
# dan Access-Control-Allow-Origin: * membuat halaman web mana pun bisa
# memanggilnya dari peramban.
#
# Aturannya:
#   1. SAUNG_DASH_TOKEN diset   -> wajib Bearer token, boleh diakses dari luar.
#   2. SAUNG_DASH_TOKEN kosong  -> hanya boleh dari 127.0.0.1 (lokal saja).
# Kalau ragu, MENOLAK. Jangan pernah "mengizinkan dulu, diperiksa nanti".
# ============================================================================
import hmac
import time
import threading
from collections import defaultdict

DASH_TOKEN = os.environ.get('SAUNG_DASH_TOKEN', '')
# Alamat yang boleh masuk bila TANPA token. Sengaja hanya loopback.
ALAMAT_LOKAL = ('127.0.0.1', '::1')


def _klien_lokal(alamat):
    """True bila permintaan datang dari mesin ini sendiri."""
    return str(alamat or '') in ALAMAT_LOKAL


def _token_sah(header_auth):
    """Membandingkan token dengan cara tahan-tebak (constant time)."""
    if not DASH_TOKEN:
        return False
    if not header_auth or not header_auth.startswith('Bearer '):
        return False
    dikirim = header_auth[7:].strip()
    # compare_digest: durasi pembandingan tidak bergantung pada isi, sehingga
    # penyerang tidak bisa menebak token huruf demi huruf dari selisih waktu.
    return hmac.compare_digest(dikirim, DASH_TOKEN)


# --- Rate limit sederhana: banyaknya permintaan per alamat per menit ---------
# Tujuannya bukan menahan serangan besar (itu tugas Nginx), tetapi mencegah
# satu klien tak sengaja menekan tombol berulang atau satu skrip nakal
# menjalankan batch berkali-kali.
_BATAS_MENIT = int(os.environ.get('SAUNG_DASH_RATE_LIMIT', '120'))
_catatan = defaultdict(list)
_kunci = threading.Lock()


def _kena_batas(alamat):
    """True bila alamat ini sudah melampaui batas dalam 60 detik terakhir."""
    sekarang = time.monotonic()
    with _kunci:
        riwayat = _catatan[alamat]
        # Buang catatan yang lebih tua dari 60 detik.
        riwayat[:] = [t for t in riwayat if sekarang - t < 60.0]
        if len(riwayat) >= _BATAS_MENIT:
            return True
        riwayat.append(sekarang)
        return False
```

### Cara memasangnya di `Handler`

Ada dua cara. **Cara B lebih kecil risikonya** — hanya menambah satu pemeriksaan
di dalam `do_GET` dan `do_POST`, tanpa mengubah nama kelas (sehingga kalau ada
kode lain yang menyebut `Handler`, tidak rusak).

**Cara A (paling rapi):** ganti `class Handler(BaseHTTPRequestHandler):` menjadi
`class Handler(_HandlerTerjaga):` lalu letakkan kelas di bawah ini **sebelum**
`Handler`:

```python
class _HandlerTerjaga(BaseHTTPRequestHandler):
    """Induk Handler: menolak permintaan tak berizin SEBELUM sampai ke endpoint."""

    def log_message(self, *a):
        pass

    def _periksa_izin(self):
        """Mengembalikan True bila permintaan boleh diteruskan."""
        alamat = self.client_address[0]

        if not _klien_lokal(alamat):
            # Dari luar: WAJIB bertoken.
            if not _token_sah(self.headers.get('Authorization', '')):
                self._tolak(401, 'Perlu token')
                return False
        elif DASH_TOKEN and not _token_sah(self.headers.get('Authorization', '')):
            # Dari lokal: kalau token memang diaktifkan, ikut diwajibkan.
            self._tolak(401, 'Perlu token')
            return False

        if _kena_batas(alamat):
            self._tolak(429, 'Terlalu banyak permintaan')
            return False
        return True

    def _tolak(self, kode, pesan):
        badan = json.dumps({'error': pesan}, ensure_ascii=False).encode('utf-8')
        self.send_response(kode)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('WWW-Authenticate', 'Bearer')
        self.send_header('Content-Length', len(badan))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            self.wfile.write(badan)
        except Exception:
            pass

    def do_GET(self):
        if not self._periksa_izin():
            return
        super().do_GET()

    def do_POST(self):
        if not self._periksa_izin():
            return
        super().do_POST()

    def do_OPTIONS(self):
        if not self._periksa_izin():
            return
        super().do_OPTIONS()
```

Lalu ubah `class Handler(BaseHTTPRequestHandler):` → `class Handler(_HandlerTerjaga):`
dan **hapus** `def log_message(self, *a): pass` di dalam `Handler` (sudah pindah
ke induknya) — atau biarkan, tidak berbahaya.

**Cara B (lebih kecil):** tambahkan di awal `do_GET` dan `do_POST` yang sudah ada:

```python
def do_GET(self):
    if not _periksa_izin_mandiri(self): return   # <-- tambahkan baris ini
    u = urlparse(self.path)
    ...
```

dengan `_periksa_izin_mandiri` memakai logika yang sama seperti di atas.

---

## Bagian 2 — CORS: jangan `*`

Temuan: di `do_OPTIONS` ada `Access-Control-Allow-Origin: *`. Ini membuat
halaman web **mana pun** yang dibuka di peramban bisa memanggil panel ini.

Ganti dengan daftar asal yang jelas:

```python
# Asal yang boleh memanggil panel dari peramban. Isi dengan domain panel.
ASAL_DIIZINKAN = set(filter(None, os.environ.get(
    'SAUNG_DASH_ORIGINS',
    'https://dashboard.saunghadis.web.id'
).split(',')))
```

Lalu di `do_OPTIONS`:

```python
def do_OPTIONS(self):
    asal = self.headers.get('Origin', '')
    self.send_response(204)
    if asal in ASAL_DIIZINKAN:
        self.send_header('Access-Control-Allow-Origin', asal)
        self.send_header('Vary', 'Origin')      # penting: cegah cache salah asal
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers',
                         'Content-Type, Authorization, X-Requested-With, Accept, Origin')
        self.send_header('Access-Control-Max-Age', '86400')
    self.end_headers()
```

Perhatikan: `Access-Control-Allow-Credentials` **tidak** dipasang. Itu
disengaja — kalau dipasang bersama token di header, permukaannya melebar tanpa
manfaat.

**Penting:** CORS itu **bukan** pengaman server. Ia hanya memaksa peramban
menahan permintaan. Penyerang di luar peramban (`curl`) tidak terhalang CORS.
Karena itu **token tetap wajib** — CORS hanya lapisan tambahan.

---

## Bagian 3 — Sisi peramban panel

Karena panel memuat halaman HTML dari `PAGE` dan memakai `fetch('/api/...')`,
semua `fetch` itu perlu menyertakan token. Cara paling ringkas: pakai pembungkus
`fetch` sekali di kepala halaman, sehingga **tidak perlu mengubah 30-an tempat
pemanggilan** yang sudah ada.

Letakkan di bagian paling atas `<script>` halaman panel:

```javascript
// Tempelkan sekali di <head>, sebelum skrip panel lainnya.
(function () {
  var token = (document.querySelector('meta[name="saung-dash-token"]') || {}).content || '';
  if (!token) return;

  var fetchAsli = window.fetch;
  window.fetch = function (url, opsi) {
    // Hanya sisipkan ke permintaan ke server panel sendiri.
    var ke = String(url);
    if (ke.indexOf('/api/') === 0 && ke.indexOf('//') !== 0) {
      opsi = opsi || {};
      var h = opsi.headers || {};
      // Jangan menimpa token yang sudah ada.
      if (!h.Authorization && !h.authorization) h.Authorization = 'Bearer ' + token;
      opsi.headers = h;
    }
    return fetchAsli.call(this, url, opsi);
  };
})();
```

Dan di `<head>`:

```html
<meta name="saung-dash-token" content="">
```

**Bagaimana token sampai ke meta itu?** Server menyisipkannya saat mengirim
halaman. Ganti baris `body = PAGE.encode('utf-8')` dengan:

```python
halaman = PAGE
if DASH_TOKEN:
    # Sisipkan token ke meta supaya JS panel bisa memakainya.
    halaman = PAGE.replace(
        '<meta name="saung-dash-token" content="">',
        '<meta name="saung-dash-token" content="' + DASH_TOKEN + '">'
    )
body = halaman.encode('utf-8')
```

⚠️ **Catatan jujur soal cara ini:** menaruh token di dalam HTML berarti siapa
pun yang bisa **membuka halaman itu** akan melihat tokennya lewat "Lihat
Sumber". Jadi cara ini **hanya setara dengan kata sandi halaman** — bukan
sesi login sungguhan.

- Lapisan ini **memadai** untuk mencegah pihak tidak berkepentingan mengirim
  perintah `curl` ke panelmu.
- Lapisan ini **tidak memadai** kalau kamu butuh pemisahan pengguna, masa
  kedaluwarsa sesi, atau jejak audit siapa melakukan apa.

Kalau nanti butuh yang lebih kuat, langkah berikutnya: **cookie sesi
`HttpOnly` + `Secure`** yang dipasang lewat `/api/login`, bukan token di HTML.
Saya bisa rancang itu terpisah kalau diminta.

---

## Bagian 4 — Dua hal kecil tapi penting

### 4.1 Jangan cetak alamat yang menyesatkan

```python
# Sebelum
print(f'Panel tinjau data & Live Batch Studio: http://127.0.0.1:{PORT}  ...')

# Sesudah
if DASH_TOKEN:
    print(f'Panel: http://0.0.0.0:{PORT}  [TOKEN AKTIF — wajib Authorization: Bearer]')
else:
    print(f'Panel LOKAL saja: http://127.0.0.1:{PORT}  '
          f'[tanpa token — JANGAN dibuka ke internet]')
```

Dan supaya tidak bisa "lupa" membuka ke internet:

```python
if __name__ == '__main__':
    if not DASH_TOKEN:
        # Tanpa token, JANGAN pernah pasang di 0.0.0.0.
        host = '127.0.0.1'
    else:
        host = os.environ.get('SAUNG_DASH_HOST', '0.0.0.0')
    print(...)
    ThreadingHTTPServer((host, PORT), Handler).serve_forever()
```

Ini cara paling ampuh: **tanpa token, mustahil terbuka ke luar**, karena
kodenya sendiri yang menguncinya ke `127.0.0.1`.

### 4.2 Batasi asal `subprocess` (kalau ada)

`admin/server.py` menjalankan skrip lewat `subprocess.run([sys.executable,
os.path.join(ROOT, 'pipeline', 'build_etalase.py')])`. Saya **tidak**
menemukan cara pengguna bisa menyisipkan nama skrip dari luar (argumennya
tetap), jadi ini **bukan** celah yang saya buktikan. Tapi sebagai kehati-hatian,
pastikan **tidak ada** endpoint yang menerima nama berkas/path dari permintaan
lalu meneruskannya ke `subprocess`. Kalau ada, itu jalur paling berbahaya di
panel seperti ini.

---

## Ringkasan yang perlu kamu kerjakan

| # | Tindakan | Berkas |
| --- | --- | --- |
| 1 | Tempel blok keamanan sebelum `class Handler` | `admin/server.py` |
| 2 | Buat `Handler` mewarisi `_HandlerTerjaga` (atau pasang pemeriksaan di `do_GET`/`do_POST`) | `admin/server.py` |
| 3 | Ganti CORS `*` dengan daftar asal | `admin/server.py` |
| 4 | Sisipkan token ke `<meta name="saung-dash-token">` | `admin/server.py` |
| 5 | Tambahkan pembungkus `fetch` + meta di `PAGE` | `admin/server.py` |
| 6 | Cetak alamat yang jujur; kunci ke `127.0.0.1` bila tanpa token | `admin/server.py` |
| 7 | Setel `SAUNG_DASH_TOKEN` di VPS | sistem VPS |

## Cara menguji sesudah dipasang

```bash
TOKEN='<token-yang-dipasang>'

# 1. Tanpa token dari luar -> harus 401
curl -i -s https://dashboard.saunghadis.web.id/api/batch/status | head -1
#    harap: HTTP/1.1 401

# 2. Dengan token -> harus 200
curl -i -s -H "Authorization: Bearer $TOKEN" \
     https://dashboard.saunghadis.web.id/api/batch/status | head -1
#    harap: HTTP/1.1 200

# 3. Token salah -> harus 401
curl -i -s -H "Authorization: Bearer salah" \
     https://dashboard.saunghadis.web.id/api/batch/status | head -1
#    harap: HTTP/1.1 401

# 4. Rate limit -> permintaan ke-121 dalam semenit harus 429
for i in $(seq 1 125); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -H "Authorization: Bearer $TOKEN" \
    http://127.0.0.1:8000/api/batch/status
done | sort | uniq -c
#    harap: ada 429 muncul di akhir
```

---

## Yang saya tidak kerjakan (jujur)

- Saya **tidak** memasangnya ke `admin/server.py`. Itu berkasmu.
- Saya **tidak** menyalakan tokennya untukmu. Setel sendiri di VPS.
- Saya **belum** menguji kode di atas terhadap `admin/server.py` yang
  sebenarnya — saya tidak punya cara menjalankannya dari sini. **Tolong uji
  dulu di lokal** sebelum ke VPS, lalu jalankan 4 perintah `curl` di atas.
- Rancangan ini **setara kata sandi halaman**, bukan sesi login. Saya sebutkan
  batasnya terus terang di bagian 3.
