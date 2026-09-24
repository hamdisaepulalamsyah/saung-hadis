#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
periksa-dashboard.py — Pemeriksa keamanan & performa Studio Dashboard
=====================================================================
Memeriksa `admin/server.py` (panel operator Saung Hadis) terhadap masalah
yang sudah diverifikasi manual, tanpa menyentuh file itu sendiri.

Jalankan:
    python tools/periksa-dashboard.py
    python tools/periksa-dashboard.py --verbose

Keluar dengan kode 1 bila ada temuan KRITIS/TINGGI (bisa dipakai CI).

KENAPA SCRIPT INI ADA
---------------------
Panel dashboard adalah satu file 7.800+ baris: 6.300 baris frontend terkunci
di dalam string Python, +- 1.500 baris backend. Karena itu tidak bisa di-lint
dengan linter JS maupun Python biasa. Script ini menutup celah tersebut.

CATATAN: script ini HANYA MEMBACA. Tidak ada perubahan file.
"""

import os
import re
import sys

# Windows console default (cp1252) tidak bisa mencetak karakter seperti ■ atau ✔.
# Paksa stdout/stderr ke UTF-8 agar tool berjalan sama di semua platform.
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# ---------------------------------------------------------------------------
# Lokasi file
# ---------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, 'admin', 'server.py')

VERBOSE = '--verbose' in sys.argv or '-v' in sys.argv

# ---------------------------------------------------------------------------
# Utilitas keluaran
# ---------------------------------------------------------------------------
TTY = sys.stdout.isatty()
def _c(code):
    return code if TTY else ''
R, Y, G, D, B, X = _c('\033[31m'), _c('\033[33m'), _c('\033[32m'), _c('\033[2m'), _c('\033[1m'), _c('\033[0m')

temuan = []


def tambah(level, judul, lokasi, detail, saran):
    temuan.append({
        'level': level, 'judul': judul, 'lokasi': lokasi,
        'detail': detail, 'saran': saran,
    })


def baca(path):
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        return f.read()


# ---------------------------------------------------------------------------
# 1. BIND ADDRESS — server mengaku localhost tapi bind semua interface
# ---------------------------------------------------------------------------
def periksa_bind(teks):
    pola_bind = re.findall(r"ThreadingHTTPServer\(\s*\(\s*['\"]([^'\"]+)['\"]\s*,", teks)
    if not pola_bind:
        tambah('CATATAN', 'Tidak menemukan pemanggilan ThreadingHTTPServer',
               'admin/server.py', 'Pola bind address tidak terdeteksi.',
               'Periksa manual bagaimana server dijalankan.')
        return

    for host in pola_bind:
        if host in ('0.0.0.0', '', '::'):
            tambah(
                'KRITIS',
                "Server bind ke '%s' (semua network interface)" % host,
                'admin/server.py (baris terakhir, __main__)',
                "Panel ini mengaku 'HANYA LOCALHOST' di komentar & pesan startup, "
                "tetapi mengikat ke semua interface. Bila port 8777 terjangkau "
                "jaringan, SIAPA PUN dapat memanggil endpoint mutasi database, "
                "menjalankan/menghentikan worker (membakar kuota LLM berbayar), "
                "dan membaca seluruh data - tanpa autentikasi apa pun.",
                "Ganti ke '127.0.0.1' lalu akses lewat SSH tunnel: "
                "ssh -L 8777:localhost:8777 user@vps. Ini menutup port dari "
                "internet sepenuhnya tanpa perlu autentikasi.",
            )
        else:
            if VERBOSE:
                tambah('CATATAN', "Bind address: '%s' (aman)" % host,
                       'admin/server.py', 'Tidak mengikat ke semua interface.',
                       'Tidak ada tindakan diperlukan.')


# ---------------------------------------------------------------------------
# 2. AUTENTIKASI
# ---------------------------------------------------------------------------
def periksa_auth(teks):
    # Cari indikasi verifikasi token/sesi pada level routing (bukan komentar UI)
    kode = re.sub(r'PAGE = r\'\'\'.*?\'\'\'', '', teks, flags=re.S)  # buang blok frontend
    punya_auth = bool(re.search(
        r'check_token|verify_token|require_auth|X-Admin-Token|Authorization',
        kode, re.I))

    if not punya_auth:
        tambah(
            'KRITIS',
            'Tidak ada autentikasi pada endpoint API',
            'admin/server.py — class Handler (do_GET / do_POST)',
            "Seluruh endpoint (termasuk POST untuk menjalankan worker dan "
            "mengubah database) dapat dipanggil tanpa kredensial apa pun. "
            "Ini berbahaya terutama bila server tidak bind ke localhost.",
            "Cukup andalkan bind 127.0.0.1 + SSH tunnel (paling sederhana & aman). "
            "Bila harus tetap terbuka, tambahkan token wajib pada header "
            "X-Admin-Token dan tolak request tanpa token yang sah.",
        )


# ---------------------------------------------------------------------------
# 3. CORS WILDCARD
# ---------------------------------------------------------------------------
def periksa_cors(teks):
    if "Access-Control-Allow-Origin', '*'" in teks or 'Access-Control-Allow-Origin", "*"' in teks:
        tambah(
            'TINGGI',
            "CORS memakai wildcard '*'",
            'admin/server.py — do_OPTIONS',
            "Wildcard CORS pada server yang punya endpoint mutasi berarti situs "
            "mana pun dapat memicu request dari browser korban.",
            "Setelah server di-bind ke 127.0.0.1, wildcard ini tidak lagi "
            "bermakna. Jangan diperbaiki terpisah - bereskan bind address dulu.",
        )


# ---------------------------------------------------------------------------
# 4. ROTASI LOG
# ---------------------------------------------------------------------------
def periksa_log(teks):
    # readlines() penuh untuk mengambil baris terakhir = O(ukuran file)
    penuh = re.findall(r'readlines\(\)\[-(\d+):\]', teks)
    if penuh:
        tambah(
            'TINGGI',
            "Membaca SELURUH file log untuk mengambil %s baris terakhir" % penuh[0],
            'admin/server.py — get_audit_batch_status_data()',
            "readlines() memuat seluruh isi file ke memori sebelum memotong "
            "%s baris terakhir. Dipanggil tiap 2 detik oleh dashboard. "
            "Saat worker berjalan berjam-jam, log tumbuh dan biaya baca naik "
            "terus - O(ukuran file) per poll." % penuh[0],
            "Baca hanya ekor file: f.seek(0, 2) lalu f.seek(-64KB, 2) lalu "
            "ambil baris terakhir dari potongan itu. Mengubah biaya menjadi "
            "O(64 KB) tetap, berapa pun besar lognya.",
        )

    # Deteksi rotasi log di seluruh modul pipeline + server
    ada_rotasi = False
    for folder, _, files in os.walk(ROOT):
        if any(x in folder for x in ('.git', 'node_modules', '__pycache__')):
            continue
        for fn in files:
            if not fn.endswith('.py'):
                continue
            isi = baca(os.path.join(folder, fn)) or ''
            if re.search(r'RotatingFileHandler|rotate_logs|maxBytes\s*=', isi):
                ada_rotasi = True
                break
        if ada_rotasi:
            break

    if not ada_rotasi:
        tambah(
            'TINGGI',
            'Tidak ada rotasi log di mana pun',
            'admin/server.py + pipeline/*.py',
            "File log worker (audit_worker.log, audit_resolver.log, dll) tumbuh "
            "tanpa batas. Worker yang berjalan lama dapat memenuhi disk VPS, "
            "yang membuat worker berhenti.",
            "Tambahkan rotasi: potong saat melewati mis. 5 MB, simpan 2 cadangan. "
            "Bisa berupa fungsi sederhana yang dipanggil worker sebelum menulis, "
            "atau RotatingFileHandler bila pencatatan log dipindah ke modul logging.",
        )


# ---------------------------------------------------------------------------
# 5. XSS — innerHTML dengan nilai dari luar tanpa esc()
# ---------------------------------------------------------------------------
def periksa_xss(teks):
    # Hanya periksa blok frontend (di dalam PAGE)
    m = re.search(r"PAGE = r'''(.*)'''", teks, re.S)
    if not m:
        return
    js = m.group(1)
    baris_js = js.split('\n')
    offset = teks[:m.start(1)].count('\n')  # supaya nomor baris cocok dgn file

    # Pola nilai yang berasal dari luar (error API, pesan exception, judul config)
    BERISIKO = re.compile(
        r'\$\{\s*('
        r'(?:d|r|res|resp)\.(?:error|message|detail)'
        r'|e(?:rr)?\.message'
        r'|wCfg\.title'
        r')\s*(?:\|\|[^}]*)?\}'
    )

    hasil = []
    for i, baris in enumerate(baris_js):
        if 'innerHTML' not in baris:
            continue
        if 'esc(' in baris:
            continue
        for hit in BERISIKO.finditer(baris):
            hasil.append((offset + i + 1, hit.group(0)))

    for line_no, expr in hasil:
        tambah(
            'TINGGI',
            'innerHTML menyisipkan nilai eksternal tanpa esc(): ' + expr,
            'admin/server.py:%d' % line_no,
            "Nilai ini bisa berasal dari respons API model atau pesan exception. "
            "Bila berisi markup (mis. <img src=x onerror=...>), markup itu "
            "tereksekusi di browser operator.",
            "Bungkus dengan esc(...): ${esc(%s)}" % expr[2:-1].strip(),
        )


# ---------------------------------------------------------------------------
# 6. LOG DOM DITULIS ULANG SETIAP POLL
# ---------------------------------------------------------------------------
def periksa_dom(teks):
    # textContent tanpa guard -> invalidate layout, lalu scrollHeight memaksa reflow
    pola = re.findall(
        r'(\w+)\.textContent\s*=\s*DUAL_LOGS\.\w+\s*;',
        teks)

    if pola:
        # Cek apakah ada guard "!==" di sekitarnya
        ada_guard = bool(re.search(
            r'if\s*\(\s*\w+\.textContent\s*!==', teks))
        if not ada_guard:
            tambah(
                'SEDANG',
                'textContent konsol log ditulis setiap poll tanpa pemeriksaan',
                'admin/server.py — pollBatchAuditStatus() bagian 5',
                "Isi log ditulis ulang tiap 2 detik walaupun tidak berubah, lalu "
                "scrollTop = scrollHeight memaksa reflow sinkron. Terjadi 2x "
                "per poll (Mesin 1 dan Mesin 2). Bukan kebocoran memori, "
                "tetapi pemborosan CPU dan layout thrash.",
                "Bungkus dengan pemeriksaan perubahan:\n"
                "    if(box.textContent !== DUAL_LOGS.x){\n"
                "      box.textContent = DUAL_LOGS.x;\n"
                "      if(autoScroll) box.scrollTop = box.scrollHeight;\n"
                "    }",
            )


# ---------------------------------------------------------------------------
# 7. POLLING IDLE
# ---------------------------------------------------------------------------
def periksa_polling(teks):
    interval = re.findall(r'setInterval\([^,]+,\s*(\d+)\)', teks)
    if not interval:
        return

    # Cari jeda saat idle (kalau tidak ada worker jalan)
    ada_idle_backoff = bool(re.search(
        r'(document\.hidden|visibilitychange|idle|backoff|slowMode)', teks, re.I))
    ada_pause_hidden = bool(re.search(r'document\.hidden', teks))

    if not ada_idle_backoff:
        tambah(
            'SEDANG',
            'Polling tetap 2-2,5 detik walaupun tidak ada worker berjalan',
            'admin/server.py — setInterval(pollBatchAuditStatus, 2000) '
            '& batchPollInterval (2500)',
            "Saat idle (kasus paling sering - operator membuka panel tapi tidak "
            "ada audit berjalan), dua poll jaringan tetap jalan terus: "
            "sekitar 22-48 MB/jam hanya untuk membaca log yang tidak berubah.",
            "Dua perbaikan murah:\n"
            "1. Saat tidak ada worker jalan, ubah interval menjadi 10 detik "
            "(beban turun 5x).\n"
            "2. Saat document.hidden, hentikan poll dan lanjutkan pada "
            "event visibilitychange (hemat hampir 100% saat operator pindah tab).",
        )

    if not ada_pause_hidden:
        tambah(
            'SEDANG',
            'Polling tidak berhenti saat tab tidak aktif',
            'admin/server.py — semua setInterval',
            "Browser di latar belakang tetap memanggil API dan menyentuh DOM, "
            "membuang CPU dan bandwidth tanpa manfaat karena panelnya tidak terlihat.",
            "Tambahkan: document.addEventListener('visibilitychange', ...) untuk "
            "menghentikan interval saat document.hidden bernilai true.",
        )


# ---------------------------------------------------------------------------
# 8. WARNA MENTAH DI JS (menembus design token -> rusak di dark mode)
# ---------------------------------------------------------------------------
def periksa_warna_mentah(teks):
    m = re.search(r"PAGE = r'''(.*)'''", teks, re.S)
    if not m:
        return
    js = m.group(1)
    offset = teks[:m.start(1)].count('\n')

    pola = re.compile(r"\.style\.(background|color|borderColor)\s*=\s*'#([0-9a-fA-F]{3,8})'")
    hit = []
    for i, baris in enumerate(js.split('\n')):
        for mt in pola.finditer(baris):
            hit.append((offset + i + 1, mt.group(0)))

    if hit:
        contoh = '; '.join('L%d' % h[0] for h in hit[:6])
        tambah(
            'SEDANG',
            '%d penetapan warna mentah lewat .style di JS' % len(hit),
            'admin/server.py — %s' % contoh,
            "Warna hex ditulis langsung ke elemen, tidak lewat design token. "
            "Karena nilainya tetap terang, badge ini TIDAK menyesuaikan diri "
            "saat mode gelap - tampak menyala dan mengurangi keterbacaan.",
            "Ganti ke token yang sudah ada (var(--emerald-light), var(--err), "
            "dst) atau tambahkan token baru di :root dan html.dark. "
            "Jangan menulis hex di JS.",
        )


# ---------------------------------------------------------------------------
# 9. UKURAN FILE
# ---------------------------------------------------------------------------
def periksa_ukuran(teks):
    jumlah_baris = teks.count('\n') + 1
    m = re.search(r"PAGE = r'''(.*)'''", teks, re.S)
    baris_frontend = m.group(1).count('\n') + 1 if m else 0

    if baris_frontend > 3000:
        tambah(
            'CATATAN',
            'Frontend %d baris terkunci di dalam string Python' % baris_frontend,
            'admin/server.py — PAGE = r\'\'\'...\'\'\'',
            "Total file %d baris, sekitar %.0f%% di antaranya frontend di dalam "
            "satu string. Akibatnya: tidak ada sorotan sintaks, tidak ada "
            "autocomplete, tidak ada linting, tidak ada format otomatis; satu "
            "tanda kutip salah dapat merusak seluruh halaman; dan halaman tidak "
            "dapat di-cache browser sehingga 368 KB HTML dikirim ulang tiap buka."
            % (jumlah_baris, 100.0 * baris_frontend / max(1, jumlah_baris)),
            "Pindahkan frontend ke admin/static/{index.html,app.css,app.js} dan "
            "layani sebagai berkas statis dengan Cache-Control + penanda versi. "
            "Ini pekerjaan terpisah, bukan perbaikan sekali jalan.",
        )


# ---------------------------------------------------------------------------
# Jalankan
# ---------------------------------------------------------------------------
print(B + '\n=== PEMERIKSAAN DASHBOARD — admin/server.py ===' + X)
print(D + 'Hanya membaca. Tidak mengubah file apa pun.' + X + '\n')

if not os.path.exists(TARGET):
    print(R + 'GAGAL: %s tidak ditemukan.' % TARGET + X)
    sys.exit(1)

teks = open(TARGET, 'r', encoding='utf-8', errors='replace').read()
print(D + 'file    : admin/server.py' + X)
print(D + 'baris   : %d' % (teks.count('\n') + 1) + X)
print(D + 'ukuran  : %.1f KB\n' % (len(teks.encode('utf-8')) / 1024.0) + X)

periksa_bind(teks)
periksa_auth(teks)
periksa_cors(teks)
periksa_log(teks)
periksa_xss(teks)
periksa_dom(teks)
periksa_polling(teks)
periksa_warna_mentah(teks)
periksa_ukuran(teks)

# ---------------------------------------------------------------------------
# Laporan
# ---------------------------------------------------------------------------
urutan = {'KRITIS': 0, 'TINGGI': 1, 'SEDANG': 2, 'CATATAN': 3}
temuan.sort(key=lambda t: urutan.get(t['level'], 9))

label = {
    'KRITIS': R + '■ KRITIS' + X,
    'TINGGI': R + '■ TINGGI' + X,
    'SEDANG': Y + '■ SEDANG' + X,
    'CATATAN': D + '■ CATATAN' + X,
}

counts = {}
for t in temuan:
    counts[t['level']] = counts.get(t['level'], 0) + 1

if not temuan:
    print(G + 'Tidak ditemukan masalah pada pemeriksaan ini.' + X + '\n')
else:
    for lv in ('KRITIS', 'TINGGI', 'SEDANG', 'CATATAN'):
        grup = [t for t in temuan if t['level'] == lv]
        if not grup:
            continue
        print(label[lv] + ' (%d)\n' % len(grup))
        for t in grup:
            print('  ' + t['judul'])
            print('    ' + D + 'lokasi  : ' + X + t['lokasi'])
            print('    ' + D + 'kenapa  : ' + X + t['detail'])
            print('    ' + D + 'saran   : ' + X + t['saran'])
            print('')

print(B + '--- RINGKASAN ---' + X)
for lv in ('KRITIS', 'TINGGI', 'SEDANG', 'CATATAN'):
    print('  %-8s: %d' % (lv, counts.get(lv, 0)))

print('')
print(D +
      'CATATAN:\n'
      '  - Pemeriksaan ini statis; ia menemukan POLA, bukan membuktikan eksploitasi.\n'
      '  - Bind address & firewall TIDAK dapat diverifikasi dari sini.\n'
      '    Uji di VPS: ss -tlnp | grep 8777   (harus 127.0.0.1, bukan 0.0.0.0)\n'
      '  - Jalankan --verbose untuk melihat item yang sudah aman.' + X)

sys.exit(1 if (counts.get('KRITIS') or counts.get('TINGGI')) else 0)
