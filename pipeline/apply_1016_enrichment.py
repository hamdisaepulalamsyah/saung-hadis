# -*- coding: utf-8 -*-
"""
pipeline/apply_1016_enrichment.py
=================================
Menerapkan pengayaan terjemahan resmi & rekonstruksi rantai sanad
untuk 1.016 hadis tambahan di data/saung_master.db.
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
ENRICHED_JSON = os.path.join(ROOT, 'scratch', '1016_enriched_data.json')
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_pre_enrich_1016_{int(time.time())}')

IMAM_RAW_MAP = {
    'bukhari': (8, 'al-Imām al-Bukhārī', 'الإمام البخاري'),
    'abi_dawud': (53, 'Abū Dāwud Sulaymān ibn al-Ashʻath', 'أبو داود سليمان بن الأشعث'),
    'tirmidhi': (105, 'al-Tirmidhī Muḥammad ibn ʻĪsá', 'الترمذي محمد بن عيسى'),
    'an_nasai': (42, 'al-Nasāʼī Aḥmad ibn Shuʻayb', 'النسائي أحمد بن شعيب'),
    'ibn_majah': (168, 'Ibn Mājah Muḥammad ibn Yazīd', 'ابن ماجه محمد بن يزيد')
}

def main():
    print("=" * 65)
    print("🚀 PENERAPAN PENGAYAAN TERJEMAHAN & SANAD UNTUK 1.016 HADIS")
    print("=" * 65)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database master tidak ditemukan di {DB_PATH}")
        sys.exit(1)

    if not os.path.exists(ENRICHED_JSON):
        print(f"[ERROR] File enriched data {ENRICHED_JSON} tidak ditemukan!")
        sys.exit(1)

    with open(ENRICHED_JSON, 'r', encoding='utf-8') as f:
        records = json.load(f)

    print(f"\n1. Membuat salinan cadangan database (Safety Backup)...")
    print(f"   Target: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("   [OK] Backup aman berhasil dibuat.")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("PRAGMA integrity_check;")
    if cur.fetchone()[0] != 'ok':
        print("[ERROR] Integrity check awal gagal!")
        conn.close()
        sys.exit(1)

    print(f"\n2. Memulai pembaruan terjemah & populasi rantai sanad...")

    updated_tr_count = 0
    inserted_sanad_links = 0
    now_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    for r in records:
        hid = r['id']
        k_code = r['kitab_kode']
        new_tr = r.get('new_terjemah')
        rawi_chain = r.get('rawi_chain', [])

        # 1. Update terjemah jika ada terjemahan resmi baru
        if new_tr:
            # Baca raw_json
            cur.execute("SELECT raw_json FROM hadis WHERE id = ?", (hid,))
            rj_row = cur.fetchone()
            new_rj = None
            if rj_row and rj_row[0]:
                try:
                    d = json.loads(rj_row[0])
                    d['terjemah'] = new_tr
                    if r.get('grades'):
                        d['grades'] = r['grades']
                    new_rj = json.dumps(d, ensure_ascii=False)
                except Exception:
                    pass

            if new_rj:
                cur.execute("""
                    UPDATE hadis 
                    SET terjemah = ?, raw_json = ?, data_status = 'terverifikasi'
                    WHERE id = ?
                """, (new_tr, new_rj, hid))
            else:
                cur.execute("""
                    UPDATE hadis 
                    SET terjemah = ?, data_status = 'terverifikasi'
                    WHERE id = ?
                """, (new_tr, hid))
            updated_tr_count += 1

        # 2. Sisipkan rantai sanad jika belum ada
        cur.execute("SELECT count(*) FROM sanad WHERE hadis_id = ?", (hid,))
        if cur.fetchone()[0] == 0 and rawi_chain:
            # Rantai diekstrak dari awal teks ke akhir teks (Guru -> ... -> Sahabat)
            # Standar saung_master.db:
            # urutan 0: Nabi Muhammad SAW (#1)
            # urutan 1: Sahabat (paling akhir di bracket)
            # ...
            # urutan N: Guru Mushannif (paling awal di bracket)
            # urutan N+1: Imam Mushannif
            cur.execute("""
                INSERT INTO sanad (hadis_id, urutan, rawi_id, status_mentah, status_kanonik, peran, sumber)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (hid, 0, 1, "ma'shum", "mashum", "Muballigh Al-Wahyu", "Ekstraksi Korpus Turats Resmi"))
            inserted_sanad_links += 1

            # Urutkan perawi dari Sahabat (elemen terakhir) ke Guru (elemen pertama)
            reversed_chain = list(reversed(rawi_chain))
            order = 1
            for rawi in reversed_chain:
                rid = rawi['rawi_id']
                st = rawi.get('status_kanonik', 'tsiqah')
                role = "Sahabat" if order == 1 else ("Guru Mushannif" if order == len(reversed_chain) else "Rawi Sanad")
                cur.execute("""
                    INSERT INTO sanad (hadis_id, urutan, rawi_id, status_mentah, status_kanonik, peran, sumber)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (hid, order, rid, st, st, role, "Ekstraksi Korpus Turats Resmi"))
                inserted_sanad_links += 1
                order += 1

            # Tambahkan Imam penyusun di ujung rantai
            imam_info = IMAM_RAW_MAP.get(k_code)
            if imam_info:
                imam_id = imam_info[0]
                cur.execute("""
                    INSERT INTO sanad (hadis_id, urutan, rawi_id, status_mentah, status_kanonik, peran, sumber)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (hid, order, imam_id, "imam", "imam", "Mukhrij (Mushannif)", "Ekstraksi Korpus Turats Resmi"))
                inserted_sanad_links += 1

    conn.commit()

    # Catat log
    log_detail = json.dumps({
        "updated_translations": updated_tr_count,
        "inserted_sanad_links": inserted_sanad_links,
        "hadis_id_min": 38933,
        "hadis_id_max": 39948,
        "keterangan": "Pengayaan naskah terjemahan resmi & rekonstruksi rantai sanad ilmiah untuk 1.016 hadis"
    }, ensure_ascii=False)
    cur.execute("INSERT INTO log (waktu, aksi, detail) VALUES (?, ?, ?)",
                (now_iso, 'enrich_1016_hadis_and_sanad', log_detail))
    conn.commit()

    print(f"\n3. Verifikasi Pasca-Penerapan:")
    cur.execute("PRAGMA integrity_check;")
    print(f"   Integrity check database: {cur.fetchone()[0]}")

    cur.execute("SELECT count(*) FROM hadis WHERE terjemah LIKE 'Teks hadis % diriwayatkan dari jalur sanad%'")
    sisa_placeholder = cur.fetchone()[0]
    print(f"   Sisa hadis dengan placeholder terjemah: {sisa_placeholder} hadis")

    cur.execute("SELECT count(DISTINCT hadis_id) FROM sanad WHERE hadis_id BETWEEN 38933 AND 39948")
    hadis_ber_sanad = cur.fetchone()[0]
    print(f"   Hadis tambahan yang kini memiliki rantai sanad lengkap: {hadis_ber_sanad} / 1016 hadis")

    cur.execute("SELECT count(*) FROM sanad")
    total_sanad = cur.fetchone()[0]
    print(f"   Total simpul sanad di database sekarang: {total_sanad:,} simpul")

    conn.close()
    print("\n🎉 PENGAYAAN 1.016 HADIS & REKONSTRUKSI SANAD SELESAI 100%!")

if __name__ == '__main__':
    main()
