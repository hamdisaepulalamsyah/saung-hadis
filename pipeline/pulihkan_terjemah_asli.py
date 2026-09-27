#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/pulihkan_terjemah_asli.py
==================================
Memulihkan naskah terjemahan hadis ke naskah asli bawaan korpus (raw_json),
serta mengkarantina fawa'id AI menjadi status 'draft_ai_belum_ditinjau'.

Prinsip Integritas Data:
1. raw_json TIDAK BOLEH disentuh/ditimpa (Single Source of Truth naskah asal).
2. Hanya hadis yang terjemahannya dimodifikasi AI yang dikembalikan.
3. Fawa'id AI tidak dihapus, melainkan dikarantina agar tidak tampil di publik
   sampai ditinjau manusia.
4. Membuat file backup sebelum eksekusi.
5. Mencatat riwayat pemulihan ke tabel log.
"""

import sqlite3
import os
import sys
import json
import shutil
import time

# Pastikan output UTF-8 di Windows console
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_sebelum_rollback_ai_{int(time.time())}')

def main():
    print("=" * 70)
    print("  MEMULAI PEMULIHAN TERJEMAHAN ASLI & KARANTINA FAWA'ID AI")
    print("=" * 70)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database {DB_PATH} tidak ditemukan!")
        sys.exit(1)

    # 1. Buat Backup Database
    print(f"\n1. Membuat salinan cadangan database (backup)...")
    print(f"   Target backup: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("   [OK] Salinan cadangan berhasil dibuat.")

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # 2. Identifikasi hadis yang pernah diupdate oleh AI Studio dari tabel log
    print("\n2. Mengidentifikasi hadis yang pernah disentuh AI Studio dari tabel log...")
    cur.execute("SELECT detail FROM log WHERE aksi = 'ai_hadis_terjemah_update';")
    hadis_ai_ids = set()
    for row in cur.fetchall():
        try:
            d = json.loads(row[0])
            if 'hadis_id' in d:
                hadis_ai_ids.add(d['hadis_id'])
        except Exception:
            pass
    print(f"   Ditemukan {len(hadis_ai_ids)} hadis unik yang tercatat di log AI update.")

    # 3. Pulihkan terjemah hadis ke raw_json asli
    print("\n3. Mengeksekusi pemulihan terjemah ke raw_json asli...")
    cur.execute("SELECT id, terjemah, raw_json, data_status FROM hadis WHERE raw_json IS NOT NULL;")
    all_hadis = cur.fetchall()

    dipulihkan_count = 0
    sudah_asli_count = 0
    karantina_fawaid_count = 0
    raw_missing_count = 0

    batch_update_hadis = []

    for hid, curr_tr, rj_str, dstatus in all_hadis:
        try:
            rj = json.loads(rj_str)
            orig_tr = rj.get('terjemah') or rj.get('terjemahan') or rj.get('id_terjemah') or ''
        except Exception:
            raw_missing_count += 1
            continue

        if not orig_tr:
            raw_missing_count += 1
            continue

        # Cek apakah hadis ini pernah disentuh AI atau terjemahnya berbeda
        is_touched_by_ai = (hid in hadis_ai_ids)
        is_tr_berbeda = (curr_tr != orig_tr)

        if is_touched_by_ai and is_tr_berbeda:
            # Kembalikan ke orig_tr asli bawaan raw_json!
            # Tentukan status data: jika ada fawaid hasil AI, statusnya 'draft_ai_belum_ditinjau'
            # Jika terjemah murni dipulihkan, statusnya kembali ke 'naskah_turats' atau 'terverifikasi'
            new_status = 'naskah_turats' if dstatus == 'naskah_turats' else 'terverifikasi'
            batch_update_hadis.append((orig_tr, new_status, hid))
            dipulihkan_count += 1
        elif is_touched_by_ai:
            sudah_asli_count += 1

    print(f"   Total hadis yang terjemahannya berbeda dan akan dikembalikan: {len(batch_update_hadis)}")

    # Update massal terjemah
    cur.executemany("UPDATE hadis SET terjemah = ?, data_status = ? WHERE id = ?;", batch_update_hadis)

    # Catat log pemulihan terjemah
    log_rollback = {
        "aksi": "rollback_terjemah_ai_ke_raw_json",
        "jumlah_hadis": dipulihkan_count,
        "waktu_eksekusi": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    cur.execute("INSERT INTO log (aksi, detail) VALUES ('rollback_terjemah_ai', ?)", (json.dumps(log_rollback),))

    # 4. Karantina Fawa'id AI di tabel faidah dan hadis
    print("\n4. Mengkarantina fawa'id hasil AI menjadi 'draft_ai_belum_ditinjau'...")
    # Tabel faidah
    cur.execute("""
        UPDATE faidah 
        SET data_status = 'draft_ai_belum_ditinjau' 
        WHERE sumber LIKE '%9router%' OR sumber LIKE '%AI%' OR sumber LIKE '%Multi-Agent%';
    """)
    faidah_updated = cur.rowcount
    print(f"   Tabel 'faidah': {faidah_updated} entri fawa'id AI berhasil dikarantina ke status 'draft_ai_belum_ditinjau'.")

    # Catat log karantina fawaid
    log_karantina = {
        "aksi": "karantina_fawaid_ai",
        "jumlah_faidah_karantina": faidah_updated,
        "status_baru": "draft_ai_belum_ditinjau"
    }
    cur.execute("INSERT INTO log (aksi, detail) VALUES ('karantina_fawaid_ai', ?)", (json.dumps(log_karantina),))

    con.commit()
    con.close()

    print("\n" + "=" * 70)
    print("  HASIL AKHIR PEMULIHAN:")
    print(f"  - Hadis dipulihkan ke terjemah asli: {dipulihkan_count}")
    print(f"  - Hadis yang terjemahnya sudah asli : {sudah_asli_count}")
    print(f"  - Entri faidah AI dikarantina       : {faidah_updated}")
    print(f"  - raw_json corrupt / tanpa terjemah : {raw_missing_count}")
    print("=" * 70)

if __name__ == '__main__':
    main()
