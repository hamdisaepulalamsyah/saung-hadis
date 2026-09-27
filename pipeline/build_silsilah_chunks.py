"""
Generator Chunks Silsilah Pohon Sanad (Tasyjir Turuq) Harf untuk Web
=====================================================================
Membangun 10 berkas chunk silsilah:
- Target: chunks/silsilah_0.json ... chunks/silsilah_9.json (berdasarkan hadis_id % 10)
- Ukuran per chunk: ~180-200 KB mentah (~40 KB gzipped).
- Format tiap hadis:
  hadis_id: [
    [
      [rawi_id, nama_singkat, nama_latin, tabaqa],
      ...
    ],
    ... (jalur kedua jika ada)
  ]
"""

import os
import sys
import json
import sqlite3
import time

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_MASTER = os.path.join(ROOT, 'data', 'saung_master.db')
DB_HARF = os.path.join(ROOT, 'data', 'harf_export.db')
CHUNKS_DIR = os.path.join(ROOT, 'chunks')

def main():
    t0 = time.time()
    print("=" * 70)
    print("MEMBANGUN CHUNKS SILSILAH POHON SANAD UNTUK WEB SAUNG HADIS")
    print("=" * 70)

    con_m = sqlite3.connect(DB_MASTER)
    con_h = sqlite3.connect(DB_HARF)

    # 1. Muat kamus ringkas seluruh perawi dari harf_nouns
    print("[1/4] Memuat kamus perawi dari harf_nouns...")
    nouns_rows = con_h.execute("""
        SELECT id, nama_singkat, nama_ar, tabaqa
        FROM harf_nouns
    """).fetchall()

    # Muat juga transliterasi dari rawi jika ada di harf_rawi_peta
    cur_m = con_m.cursor()
    peta_rawi = cur_m.execute("""
        SELECT p.harf_id, r.nama_translit
        FROM harf_rawi_peta p
        JOIN rawi r ON p.rawi_id = r.id
        WHERE p.status = 'tunggal'
    """).fetchall()
    translit_map = {r[0]: r[1] for r in peta_rawi}

    rawi_dict = {}
    for rid, singkat, nama_ar, tabaqa in nouns_rows:
        latin = translit_map.get(rid, '')
        rawi_dict[rid] = (singkat or nama_ar or '', latin, tabaqa or '')

    print(f"      [OK] Terbaca {len(rawi_dict):,} perawi")

    # 2. Muat cache rantai sanad dari harf_asaned
    print("[2/4] Memuat rantai sanad dari harf_asaned...")
    asaned_rows = con_m.execute("SELECT id, rawi_ids FROM harf_asaned").fetchall()
    asaned_map = {}
    for sid, rids_str in asaned_rows:
        if rids_str:
            asaned_map[sid] = [int(x) for x in rids_str.split()]
    print(f"      [OK] Terbaca {len(asaned_map):,} rantai sanad")

    # 3. Muat pemetaan hadis ke sanad dari harf_hadis_peta
    print("[3/4] Memuat relasi hadis dari harf_hadis_peta...")
    peta_hadis = con_m.execute("""
        SELECT hadis_id, sanad_ids
        FROM harf_hadis_peta
        ORDER BY hadis_id ASC
    """).fetchall()
    print(f"      [OK] Terbaca {len(peta_hadis):,} hadis terpetakan")

    # 4. Susun partisi per chunk (hadis_id % 10)
    print("[4/4] Menyusun 10 berkas chunk silsilah...")
    chunks_data = {i: {} for i in range(10)}
    total_hadis_sukses = 0
    total_jalur_sukses = 0

    for hid, sids_json in peta_hadis:
        s_ids = json.loads(sids_json)
        chains = []
        for sid in s_ids:
            if sid in asaned_map:
                r_ids = asaned_map[sid]
                chain_nodes = []
                for rid in r_ids:
                    info = rawi_dict.get(rid, ('', '', ''))
                    # Simpan format ringkas: [rawi_id, nama_ar_singkat, nama_latin, tabaqa]
                    chain_nodes.append([rid, info[0], info[1], info[2]])
                if chain_nodes:
                    chains.append(chain_nodes)
                    total_jalur_sukses += 1
        if chains:
            c_idx = hid % 10
            chunks_data[c_idx][str(hid)] = chains
            total_hadis_sukses += 1

    # Tulis file silsilah_0.json ... silsilah_9.json
    for c_idx in range(10):
        out_file = os.path.join(CHUNKS_DIR, f'silsilah_{c_idx}.json')
        with open(out_file, 'w', encoding='utf-8') as f:
            json.dump(chunks_data[c_idx], f, ensure_ascii=False, separators=(',', ':'))
        sz_kb = os.path.getsize(out_file) / 1024
        print(f"      -> {os.path.basename(out_file)}: {len(chunks_data[c_idx]):,} hadis ({sz_kb:.1f} KB)")

    con_m.close()
    con_h.close()

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f"[OK] PEMBANGUNAN CHUNKS SILSILAH SUKSES 100%!")
    print(f"Total Hadis Tersedia Silsilah : {total_hadis_sukses:,} hadis")
    print(f"Total Jalur Rantai Sanad     : {total_jalur_sukses:,} jalur")
    print(f"Waktu Eksekusi               : {elapsed:.2f} detik")
    print("=" * 70)

if __name__ == '__main__':
    main()
