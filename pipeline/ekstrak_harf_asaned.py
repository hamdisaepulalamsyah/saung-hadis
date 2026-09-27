"""
Pipeline Ekstraksi Tabel harf_asaned (250.279 Rantai Sanad Lengkap)
===================================================================
Mengekstrak rantai perawi dari Asaned/SandRwah Harf ke SQLite:
- Sumber: C:\\Program Files (x86)\\Harf\\Prophetic Sunnah Encyclopedia\\Data\\HadithDB\\Asaned
- Target: data/harf_export.db & data/saung_master.db
- Skema tabel: harf_asaned (id INTEGER PRIMARY KEY, rawi_ids TEXT, rawi_count INTEGER)
"""

import os
import sys
import struct
import sqlite3
import time

sys.stdout.reconfigure(encoding='utf-8')

HARF_BASE = r'C:\Program Files (x86)\Harf\Prophetic Sunnah Encyclopedia\Data\HadithDB\Asaned'
HARF_EXPORT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'harf_export.db')
SAUNG_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'saung_master.db')

def read_u32(path):
    with open(path, 'rb') as f:
        data = f.read()
    return list(struct.unpack(f'<{len(data)//4}I', data))

def main():
    print("=" * 70)
    print("SAUNG HADIS — EKSTRAKSI TABEL ASANED (RANTAI SANAD LENGKAP HARF)")
    print("=" * 70)

    start_time = time.time()

    # 1. Baca ID
    print("[1/3] Membaca ID Asaned...")
    ids = read_u32(os.path.join(HARF_BASE, 'ID', 'records.bin'))
    total = len(ids)
    print(f"      Total: {total:,} sanad")

    # 2. Baca SandRwah (Rantai ID Perawi)
    print("[2/3] Membaca string SandRwah...")
    path_rwah = os.path.join(HARF_BASE, 'SandRwah', 'records.bin')
    with open(path_rwah, 'rb') as f:
        data = f.read()
    sz = len(data)
    table_pos, _ = struct.unpack('<II', data[sz - 8 : sz])
    num_records = (sz - 8 - table_pos) // 8
    pairs = struct.unpack(f'<{num_records * 2}I', data[table_pos : sz - 8])

    rows = []
    for i in range(total):
        off1 = pairs[i * 2]
        off2 = pairs[i * 2 + 1]
        rwah_str = data[off1:off2].decode('cp1256', errors='replace').strip() if off2 > off1 else ''
        count = len(rwah_str.split()) if rwah_str else 0
        rows.append((ids[i], rwah_str, count))

    print(f"      Berhasil memproses {len(rows):,} rantai sanad")

    # 3. Simpan ke harf_export.db
    print(f"[3/3] Menyimpan ke harf_export.db ({HARF_EXPORT_DB})...")
    con = sqlite3.connect(HARF_EXPORT_DB)
    cur = con.cursor()
    cur.execute("PRAGMA journal_mode = OFF;")
    cur.execute("PRAGMA synchronous = 0;")
    cur.execute("CREATE TABLE IF NOT EXISTS harf_asaned (id INTEGER PRIMARY KEY, rawi_ids TEXT, rawi_count INTEGER);")
    cur.execute("DELETE FROM harf_asaned;")
    cur.executemany("INSERT INTO harf_asaned VALUES (?, ?, ?);", rows)
    con.commit()
    con.close()

    # Simpan juga ke saung_master.db
    print(f"      Menyimpan ke saung_master.db ({SAUNG_DB})...")
    con_s = sqlite3.connect(SAUNG_DB)
    cur_s = con_s.cursor()
    cur_s.execute("PRAGMA journal_mode = OFF;")
    cur_s.execute("PRAGMA synchronous = 0;")
    cur_s.execute("CREATE TABLE IF NOT EXISTS harf_asaned (id INTEGER PRIMARY KEY, rawi_ids TEXT, rawi_count INTEGER);")
    cur_s.execute("DELETE FROM harf_asaned;")
    cur_s.executemany("INSERT INTO harf_asaned VALUES (?, ?, ?);", rows)
    con_s.commit()
    con_s.close()

    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print(f"[OK] EKSTRAKSI ASANED SUKSES 100% DALAM {elapsed:.2f} DETIK!")
    print("=" * 70)

if __name__ == '__main__':
    main()
