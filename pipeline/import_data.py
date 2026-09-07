#!/usr/bin/env python3
# =============================================================================
# import_data.py — Pintu masuk SATU-SATUNYA untuk data baru (Tahap 4).
#
# ATURAN:
# - Field sumber WAJIB. Tanpa sumber -> baris DITOLAK (tidak masuk database).
# - Data baru selalu masuk sebagai 'draft' (TIDAK tayang di etalase).
# - Kenaikan status draft -> perlu_verifikasi -> terverifikasi hanya lewat
#   flag --promote beserta --catatan, dan tercatat otomatis di tabel log
#   (trigger audit).
#
# Pemakaian:
#   python pipeline/import_data.py grading --file contoh.json
#   python pipeline/import_data.py rawi_bio --file bio.json
#   python pipeline/import_data.py promote grading --id 123 --status terverifikasi --catatan "Dicek thurath..." 
# Format grading.json:
#   [{"hadis_id": 1, "penilai": "Ibnu Hajar", "grade": "sahih",
#     "kutipan": "...", "kitab_rujukan": "Fath al-Bari 1/23",
#     "sumber": "Fath al-Bari, Jilid 1 hal. 23"}]
# Format rawi_bio.json:
#   [{"kunci_rawi": "umar bin al khattab", "bio": "...", "sumber": "Siyar 2/..."}]
# =============================================================================
import sqlite3, json, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')

WAJIB = {
    'grading':  {'hadis_id': int, 'penilai': str, 'grade': str, 'sumber': str},
    'rawi_bio': {'kunci_rawi': str, 'bio': str, 'sumber': str},
    'takhrij':  {'hadis_a': int, 'hadis_b': int, 'tipe': str, 'sumber': str},
    'syarah':   {'hadis_id': int, 'kitab_syarah': str, 'penulis_asli': str, 'sumber_korpus': str},
    'faidah':   {'hadis_id': int, 'teks_faidah': str, 'sumber': str},
}
OPTIONAL = {'kitab_rujukan': str, 'kutipan': str, 'jilid_halaman': str, 'bab_syarah': str, 'teks_syarah_ar': str, 'teks_syarah_id': str, 'urutan': int}

def norm(s):
    import unicodedata
    t = str(s).lower()
    for c in ['-', "'", '`', '\u2019', '.']: t = t.replace(c, '')
    t = unicodedata.normalize('NFD', t)
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    return ' '.join(t.split())

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    jenis, sumber_file = sys.argv[1], sys.argv[2]
    if jenis == 'promote':
        # promote <tabel> --id N --status S --catatan "..."
        tabel = sys.argv[2]; args = sys.argv[3:]
        idv = int(args[args.index('--id') + 1]); status = args[args.index('--status') + 1]
        catatan = args[args.index('--catatan') + 1] if '--catatan' in args else ''
        if status not in ('perlu_verifikasi', 'terverifikasi', 'draft', 'perlu_ditinjau_sumbernya'):
            print('status tidak valid (harus: perlu_verifikasi, terverifikasi, draft, perlu_ditinjau_sumbernya)'); sys.exit(1)
        if status == 'terverifikasi' and not catatan:
            print('DITOLAK: kenaikan ke terverifikasi wajib menyertakan --catatan (rujukan kitab/pengecekan)'); sys.exit(1)
        con = sqlite3.connect(DB)
        cur = con.execute(f'UPDATE {tabel} SET data_status=? WHERE id=?', (status, idv))
        con.execute("INSERT INTO log (aksi, detail) VALUES ('promote_manual', ?)",
                    (json.dumps({'tabel': tabel, 'id': idv, 'ke': status, 'catatan': catatan}, ensure_ascii=False),))
        con.commit()
        print(f'{cur.rowcount} baris -> {status} (tercatat di log)')
        con.close(); return

    if jenis not in WAJIB:
        print('jenis harus salah satu dari:', ', '.join(WAJIB), 'atau promote'); sys.exit(1)
    data = json.load(open(sumber_file, encoding='utf-8-sig'))
    con = sqlite3.connect(DB)
    masuk = ditolak = 0
    for i, row in enumerate(data, 1):
        hilang = [k for k in WAJIB[jenis] if k not in row or row[k] in ('', None)]
        if hilang:
            print(f'  DITOLAK baris {i}: field wajib kosong: {hilang}'); ditolak += 1; continue
        if jenis == 'grading':
            hid = int(row['hadis_id'])
            if not con.execute('SELECT 1 FROM hadis WHERE id=?', (hid,)).fetchone():
                print(f'  DITOLAK baris {i}: hadis_id {hid} tidak ada'); ditolak += 1; continue
            con.execute('''INSERT INTO grading (hadis_id,nama_penilai,grade_kanonik,grade_mentah,kutipan,kitab_rujukan,sumber,data_status)
                           VALUES (?,?,?,?,?,?,?, 'draft')''',
                        (hid, str(row['penilai']), str(row['grade']), str(row.get('grade', '')),
                         str(row.get('kutipan', '')), str(row.get('kitab_rujukan', '')),
                         f"{row['sumber']} (input manual)", ))
        elif jenis == 'rawi_bio':
            k = norm(row['kunci_rawi'])
            cur = con.execute('SELECT id FROM rawi WHERE kunci=?', (k,)).fetchone()
            if not cur:
                print(f'  DITOLAK baris {i}: rawi "{row["kunci_rawi"]}" tidak ditemukan'); ditolak += 1; continue
            con.execute('UPDATE rawi SET bio=?, bio_sumber=?, data_status=? WHERE id=?',
                        (str(row['bio']), str(row['sumber']) + ' (input manual)', 'draft', cur[0]))
        elif jenis == 'takhrij':
            a, b = int(row['hadis_a']), int(row['hadis_b'])
            if a == b or not con.execute('SELECT 1 FROM hadis WHERE id=?', (a,)).fetchone() \
               or not con.execute('SELECT 1 FROM hadis WHERE id=?', (b,)).fetchone():
                print(f'  DITOLAK baris {i}: id tidak valid'); ditolak += 1; continue
            con.execute('''INSERT OR IGNORE INTO takhrij (hadis_a,hadis_b,tipe,skor,sumber,data_status)
                           VALUES (?,?,?,?,?, 'draft')''',
                        (min(a, b), max(a, b), str(row['tipe']), float(row.get('skor', 1)),
                         f"{row['sumber']} (input manual)"))
        elif jenis == 'syarah':
            hid = int(row['hadis_id'])
            if not con.execute('SELECT 1 FROM hadis WHERE id=?', (hid,)).fetchone():
                print(f'  DITOLAK baris {i}: hadis_id {hid} tidak ada'); ditolak += 1; continue
            sumber = str(row['sumber_korpus']).strip()
            # Cek kepatuhan hak cipta: tolak klaim scraping platform modern
            is_scraped_modern = any(s in sumber.lower() for s in ['dorar.net', 'alminasa', 'shamela.ws/scrape', 'api.'])
            status = 'perlu_ditinjau_sumbernya' if is_scraped_modern else 'draft'
            if is_scraped_modern:
                print(f'  PERINGATAN baris {i}: sumber terindikasi scraping modern, status disetel "perlu_ditinjau_sumbernya"')
            con.execute('''INSERT INTO syarah (hadis_id,kitab_syarah,penulis_asli,jilid_halaman,bab_syarah,teks_syarah_ar,teks_syarah_id,sumber_korpus,data_status,catatan)
                           VALUES (?,?,?,?,?,?,?,?,?,?)''',
                        (hid, str(row['kitab_syarah']), str(row['penulis_asli']),
                         str(row.get('jilid_halaman', '')), str(row.get('bab_syarah', '')),
                         str(row.get('teks_syarah_ar', '')), str(row.get('teks_syarah_id', '')),
                         sumber, status, str(row.get('catatan', 'input manual sah'))))
        elif jenis == 'faidah':
            hid = int(row['hadis_id'])
            if not con.execute('SELECT 1 FROM hadis WHERE id=?', (hid,)).fetchone():
                print(f'  DITOLAK baris {i}: hadis_id {hid} tidak ada'); ditolak += 1; continue
            urutan = int(row.get('urutan', 1))
            con.execute('''INSERT INTO faidah (hadis_id,urutan,teks_faidah,kitab_rujukan,penulis_asli,sumber,data_status)
                           VALUES (?,?,?,?,?,?, 'draft')''',
                        (hid, urutan, str(row['teks_faidah']), str(row.get('kitab_rujukan', '')),
                         str(row.get('penulis_asli', '')), f"{row['sumber']} (input manual)"))
        masuk += 1
    con.execute("INSERT INTO log (aksi, detail) VALUES ('import_manual', ?)",
                (json.dumps({'jenis': jenis, 'file': sumber_file, 'masuk': masuk, 'ditolak': ditolak}, ensure_ascii=False),))
    con.commit(); con.close()
    print(f'SELESAI: {masuk} baris masuk sebagai DRAFT (belum tayang), {ditolak} ditolak')

if __name__ == '__main__':
    main()
