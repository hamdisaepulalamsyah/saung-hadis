"""
Pipeline Pembuatan Tabel harf_hadis_peta di saung_master.db
=============================================================
Memetakan hadis di Saung Hadis (tabel mukhrij) ke Harf Prophetic Sunnah Encyclopedia:
- Sumber: Harf BookTOC_Hadith + Harf AsanedHadiths
- Target: saung_master.db -> tabel harf_hadis_peta
- Skema aman: CREATE TABLE IF NOT EXISTS harf_hadis_peta
"""

import os
import sys
import struct
import sqlite3
import json
import time

sys.stdout.reconfigure(encoding='utf-8')

HARF_BASE = r'C:\Program Files (x86)\Harf\Prophetic Sunnah Encyclopedia\Data\HadithDB'
BOOKTOC_DIR = os.path.join(HARF_BASE, 'BookTOC_Hadith')
SAUNG_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'saung_master.db')
HARF_EXPORT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'harf_export.db')

def read_u32(path):
    with open(path, 'rb') as f:
        data = f.read()
    return list(struct.unpack(f'<{len(data)//4}I', data))

def read_text_col(path):
    with open(path, 'rb') as f:
        data = f.read()
    sz = len(data)
    table_pos, _ = struct.unpack('<II', data[sz - 8 : sz])
    num_records = (sz - 8 - table_pos) // 8
    pairs = struct.unpack(f'<{num_records * 2}I', data[table_pos : sz - 8])
    texts = []
    for i in range(num_records):
        off1 = pairs[i * 2]
        off2 = pairs[i * 2 + 1]
        texts.append(data[off1:off2].decode('cp1256', errors='replace').strip() if off2 > off1 else '')
    return texts

def main():
    print("=" * 70)
    print("SAUNG HADIS — PIPELINE PEMETAAN HADIS KE SILSILAH HARF")
    print(f"Target DB: {SAUNG_DB}")
    print("=" * 70)

    start_time = time.time()

    # 1. Baca data penomoran dari Harf BookTOC_Hadith
    print("\n[1/4] Membaca data penomoran dari biner Harf BookTOC_Hadith...")
    main_ids = read_u32(os.path.join(BOOKTOC_DIR, 'MainID', 'records.bin'))
    book_ids = read_u32(os.path.join(BOOKTOC_DIR, 'BookID', 'records.bin'))
    tarqeem_matboa1 = read_text_col(os.path.join(BOOKTOC_DIR, 'TarqeemMatboa1', 'records.bin'))
    tarqeem_harf = read_text_col(os.path.join(BOOKTOC_DIR, 'TarqeemHarf', 'records.bin'))

    # Peta ASLI BookID Harf ke kitab_kode Saung Hadis
    book_map = {
        1: 'bukhari',
        2: 'muslim',
        3: 'abi_dawud',
        4: 'tirmidhi',
        5: 'an_nasai',
        6: 'ibn_majah',
        7: 'malik',
        8: 'ahmad',
        9: 'darimi'
    }

    # Buat indeks Harf: (kitab_kode, nomor) -> main_id
    harf_index = {}
    for i in range(len(main_ids)):
        b_code = book_map.get(book_ids[i])
        if not b_code:
            continue
        no1 = tarqeem_matboa1[i].strip()
        no2 = tarqeem_harf[i].strip()
        mid = main_ids[i]
        if no1:
            harf_index[(b_code, no1)] = (book_ids[i], mid)
        if no2 and (b_code, no2) not in harf_index:
            harf_index[(b_code, no2)] = (book_ids[i], mid)

    print(f"      [OK] Terbaca {len(harf_index):,} entri nomor dari 9 Kitab Harf")

    # 2. Baca pemetaan sanad dari harf_export.db (harf_asaneed_hadiths)
    print("\n[2/4] Membaca sanad_id per hadith_main_id dari harf_export.db...")
    con_harf = sqlite3.connect(HARF_EXPORT_DB)
    cur_harf = con_harf.cursor()
    
    # Kelompokkan sanad_id per (book_id, hadith_main_id)
    cur_harf.execute("""
        SELECT book_id, hadith_main_id, sanad_id
        FROM harf_asaneed_hadiths
        ORDER BY book_id, hadith_main_id, sanad_id
    """)
    hadith_sanads = {}
    for b_id, h_mid, s_id in cur_harf.fetchall():
        key = (b_id, h_mid)
        if key not in hadith_sanads:
            hadith_sanads[key] = []
        if s_id not in hadith_sanads[key]:
            hadith_sanads[key].append(s_id)
            
    con_harf.close()
    print(f"      [OK] Terbaca {len(hadith_sanads):,} kombinasi (kitab, hadis) dengan silsilah sanad")

    # 3. Hubungkan ke saung_master.db
    print("\n[3/4] Mencocokkan dengan tabel mukhrij di saung_master.db...")
    con_saung = sqlite3.connect(SAUNG_DB)
    cur_saung = con_saung.cursor()

    # Buat tabel baru harf_hadis_peta jika belum ada
    cur_saung.execute("""
    CREATE TABLE IF NOT EXISTS harf_hadis_peta (
        hadis_id INTEGER PRIMARY KEY,
        kitab_kode TEXT NOT NULL,
        nomor TEXT NOT NULL,
        harf_book_id INTEGER NOT NULL,
        harf_main_id INTEGER NOT NULL,
        sanad_count INTEGER NOT NULL,
        sanad_ids TEXT NOT NULL
    );
    """)
    cur_saung.execute("CREATE INDEX IF NOT EXISTS idx_hhp_kitab_no ON harf_hadis_peta(kitab_kode, nomor);")
    cur_saung.execute("CREATE INDEX IF NOT EXISTS idx_hhp_harf_main ON harf_hadis_peta(harf_main_id);")

    # Ambil mukhrij
    mukhrij_rows = cur_saung.execute("""
        SELECT hadis_id, kitab_kode, nomor
        FROM mukhrij
        WHERE nomor IS NOT NULL AND nomor != ''
        ORDER BY hadis_id ASC
    """).fetchall()

    insert_rows = []
    matched_hadis_ids = set()

    for hid, kkode, no in mukhrij_rows:
        no_clean = no.strip()
        match = harf_index.get((kkode, no_clean))
        if match:
            h_bid, h_mid = match
            s_list = hadith_sanads.get((h_bid, h_mid), [])
            s_json = json.dumps(s_list)
            # Prioritaskan hadis_id jika satu hadis punya beberapa mukhrij
            if hid not in matched_hadis_ids:
                matched_hadis_ids.add(hid)
                insert_rows.append((hid, kkode, no_clean, h_bid, h_mid, len(s_list), s_json))

    print(f"      [OK] Berhasil mencocokkan {len(insert_rows):,} hadis unik ke silsilah Harf!")

    # 4. Tulis ke saung_master.db (menggunakan INSERT OR REPLACE)
    print("\n[4/4] Menyimpan ke tabel harf_hadis_peta...")
    cur_saung.executemany("""
        INSERT OR REPLACE INTO harf_hadis_peta
        (hadis_id, kitab_kode, nomor, harf_book_id, harf_main_id, sanad_count, sanad_ids)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, insert_rows)

    con_saung.commit()
    con_saung.close()

    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print(f"[OK] SUKSES! {len(insert_rows):,} hadis telah terpetakan ke Harf dalam {elapsed:.2f} detik.")
    print("=" * 70)

if __name__ == '__main__':
    main()
