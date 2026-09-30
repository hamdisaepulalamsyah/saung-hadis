# -*- coding: utf-8 -*-
"""
pipeline/apply_muslim_31_patch.py
==================================
Menyuntikkan perbaikan 31 naskah hadis Shahih Muslim yang sebelumnya kosong
ke database master data/saung_master.db dengan jaminan integritas & backup otomatis.
"""
import sqlite3
import shutil
import json
import time
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
PATCH_JSON = os.path.join(ROOT, 'scratch', 'patch_31_muslim.json')
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_pre_patch_31_{int(time.time())}')

def main():
    print("=" * 65)
    print("🛡️  PENERAPAN PATCH 31 HADIS SHAHIH MUSLIM KE MASTER DB")
    print("=" * 65)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database master tidak ditemukan di {DB_PATH}")
        sys.exit(1)

    if not os.path.exists(PATCH_JSON):
        print(f"[ERROR] File patch {PATCH_JSON} tidak ditemukan!")
        sys.exit(1)

    with open(PATCH_JSON, 'r', encoding='utf-8') as f:
        patch_data = json.load(f)

    print(f"\n1. Membuat salinan cadangan database (Safety Backup)...")
    print(f"   Target: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("   [OK] Backup aman berhasil dibuat.")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Pastikan koneksi sehat
    cur.execute("PRAGMA integrity_check;")
    chk = cur.fetchone()[0]
    if chk != 'ok':
        print(f"[ERROR] Integrity check gagal: {chk}")
        conn.close()
        sys.exit(1)

    print(f"\n2. Memulai injeksi pembaruan untuk {len(patch_data)} hadis...")
    updated_count = 0
    now_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    for hid_str, data in patch_data.items():
        hid = int(hid_str)
        ar = data['arabic'].strip()
        tr = data['terjemah'].strip()

        # Baca raw_json saat ini
        cur.execute("SELECT raw_json FROM hadis WHERE id=?", (hid,))
        row = cur.fetchone()
        if not row:
            print(f"   [WARN] Hadis ID #{hid} tidak ditemukan di database!")
            continue

        raw_json_str = row[0]
        new_raw_json = None
        if raw_json_str:
            try:
                rj = json.loads(raw_json_str)
                rj['arabic'] = ar
                rj['terjemah'] = tr
                new_raw_json = json.dumps(rj, ensure_ascii=False)
            except Exception as e:
                new_raw_json = raw_json_str

        # Update hadis
        if new_raw_json:
            cur.execute("""
                UPDATE hadis 
                SET matan_ar = ?, terjemah = ?, raw_json = ?, data_status = 'terverifikasi'
                WHERE id = ?
            """, (ar, tr, new_raw_json, hid))
        else:
            cur.execute("""
                UPDATE hadis 
                SET matan_ar = ?, terjemah = ?, data_status = 'terverifikasi'
                WHERE id = ?
            """, (ar, tr, hid))

        # Catat ke log
        log_detail = json.dumps({
            "hadis_id": hid,
            "nomor": data.get("nomor"),
            "kitab": "muslim",
            "ar_len": len(ar),
            "tr_len": len(tr),
            "sumber": "Sunnah.com & Maktabah Syamilah (Fu'ad Abdul Baqi)"
        }, ensure_ascii=False)
        cur.execute("INSERT INTO log (waktu, aksi, detail) VALUES (?, ?, ?)", 
                    (now_iso, 'patch_31_hadis_muslim', log_detail))

        updated_count += 1
        print(f"   [✓] Hadis ID #{hid:5d} (Muslim No. {data.get('nomor'):4s}) berhasil diperbarui.")

    conn.commit()

    print(f"\n3. Verifikasi pasca-injeksi...")
    cur.execute("PRAGMA integrity_check;")
    chk_post = cur.fetchone()[0]
    print(f"   Integrity check database: {chk_post}")

    cur.execute("SELECT count(*) FROM hadis WHERE matan_ar IS NULL OR length(trim(matan_ar)) < 15")
    sisa_kosong = cur.fetchone()[0]
    print(f"   Sisa hadis dengan matan_ar kosong/pendek di database: {sisa_kosong} hadis")

    conn.close()

    print(f"\n🎉 SELESAI! {updated_count} hadis Shahih Muslim telah dipulihkan dengan naskah otentik.")

if __name__ == '__main__':
    main()
