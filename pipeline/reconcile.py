#!/usr/bin/env python3
# =============================================================================
# reconcile.py — Rekonsiliasi otomatis berbasis BUKTI TEKS (tanpa tebakan).
# 1. Pasangan takhrij 'sesumber' (kitab+nomor identik) diuji ulang: bila matan
#    kedua sisi TIDAK mirip, status diturunkan ke 'perlu_verifikasi' — karena
#    nomor sama dengan redaksi berbeda jauh patut dicurigai salah petakan.
# 2. Pasangan 'mirip_teks' ber-status terverifikasi tidak ada (semua sudah
#    perlu_verifikasi secara bawaan) — tidak disentuh.
# Semua penurunan status tercatat di tabel log.
# =============================================================================
import sqlite3, re, difflib, os, json, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')

def norm_ar(s):
    if not s: return ''
    out = []
    for ch in str(s).strip():
        o = ord(ch)
        if 0x64B <= o <= 0x652: continue
        if ch in 'أإآٱ': ch = 'ا'
        elif ch == 'ى': ch = 'ي'
        elif ch == 'ة': ch = 'ه'
        out.append(ch.lower())
    return ''.join(out)

def similar(a, b):
    a, b = norm_ar(a)[:400], norm_ar(b)[:400]
    if not a or not b: return 0.0
    if a in b or b in a: return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()

con = sqlite3.connect(DB)
# trigger audit otomatis untuk perubahan status (Tahap 4: log perubahan)
con.executescript('''
CREATE TRIGGER IF NOT EXISTS log_grading_status AFTER UPDATE OF data_status ON grading
BEGIN INSERT INTO log (aksi, detail) SELECT 'status_grading', json_object('id', NEW.id, 'dari', OLD.data_status, 'ke', NEW.data_status, 'hadis', NEW.hadis_id); END;
CREATE TRIGGER IF NOT EXISTS log_takhrij_status AFTER UPDATE OF data_status ON takhrij
BEGIN INSERT INTO log (aksi, detail) SELECT 'status_takhrij', json_object('id', NEW.id, 'dari', OLD.data_status, 'ke', NEW.data_status); END;
CREATE TRIGGER IF NOT EXISTS log_rawi_status AFTER UPDATE OF data_status ON rawi
BEGIN INSERT INTO log (aksi, detail) SELECT 'status_rawi', json_object('id', NEW.id, 'dari', OLD.data_status, 'ke', NEW.data_status); END;
''')

rows = con.execute("""SELECT t.id, t.hadis_a, t.hadis_b, t.skor FROM takhrij t
                      WHERE t.tipe='sesumber' AND t.data_status='terverifikasi'""").fetchall()
turun = 0; tapi = 0; skor_rendah = []
for tid, a, b, skor in rows:
    ma = con.execute('SELECT matan_ar FROM hadis WHERE id=?', (a,)).fetchone()[0]
    mb = con.execute('SELECT matan_ar FROM hadis WHERE id=?', (b,)).fetchone()[0]
    sim = similar(ma, mb)
    tapi += 1
    if sim < 0.55:
        con.execute('''UPDATE takhrij SET data_status='perlu_verifikasi',
                       sumber = sumber || ' | CATATAN: matan kedua sisi kemiripannya rendah (' || ? || '%) — perlu tinjauan'
                       WHERE id=?''', (round(sim*100), tid))
        turun += 1
        if len(skor_rendah) < 10: skor_rendah.append({'id': tid, 'a': a, 'b': b, 'sim': round(sim, 2)})
con.execute("INSERT INTO log (aksi, detail) VALUES ('rekonsiliasi_sesumber', ?)",
            (json.dumps({'diuji': tapi, 'diturunkan': turun, 'contoh': skor_rendah}, ensure_ascii=False),))
con.commit()
print(f'sesumber diuji: {tapi} | diturunkan ke perlu_verifikasi: {turun}')
print('ringkasan takhrij sekarang:')
for r in con.execute("SELECT tipe, data_status, COUNT(*) FROM takhrij GROUP BY 1,2"):
    print(' ', r)
con.close()
