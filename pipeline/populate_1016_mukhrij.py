# -*- coding: utf-8 -*-
"""
pipeline/populate_1016_mukhrij.py
=================================
Memasukkan 1.016 rekaman mukhrij untuk hadis tambahan (#38933 - #39948)
ke tabel mukhrij di data/saung_master.db.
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
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_pre_mukhrij_1016_{int(time.time())}')

KITAB_MAP = {
    'bukhari': 'Ṣaḥīḥ al-Bukhārī',
    'abi_dawud': 'Sunan Abū Dāwud',
    'tirmidhi': 'Sunan al-Tirmidhī',
    'an_nasai': 'Sunan al-Kubrā li al-Nasā’ī',
    'ibn_majah': 'Sunan Ibn Mājah'
}

def main():
    print("=" * 65)
    print("🚀 POPULASI TABEL MUKHRIJ UNTUK 1.016 HADIS TAMBAHAN")
    print("=" * 65)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database master tidak ditemukan di {DB_PATH}")
        sys.exit(1)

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

    # Ambil 1.016 hadis
    cur.execute("""
        SELECT id, raw_json 
        FROM hadis 
        WHERE id BETWEEN 38933 AND 39948
        ORDER BY id ASC
    """)
    rows = cur.fetchall()
    print(f"\n2. Memproses {len(rows)} hadis tambahan...")

    inserted_count = 0
    now_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    for hid, rj_str in rows:
        d = json.loads(rj_str) if rj_str else {}
        src = d.get('sources', [])
        muks = d.get('mukhrij', [])
        
        book_code = None
        no_str = None
        bab_str = ""
        url_str = ""

        # Deteksi dari sources
        if src:
            s0 = src[0]
            if "Bukhari" in s0:
                book_code = 'bukhari'
            elif "Abu Dawud" in s0 or "Abu Daud" in s0:
                book_code = 'abi_dawud'
            elif "Tirmidzi" in s0 or "Tirmidhi" in s0:
                book_code = 'tirmidhi'
            elif "Nasai" in s0:
                book_code = 'an_nasai'
            elif "Ibnu Majah" in s0 or "Ibn Majah" in s0:
                book_code = 'ibn_majah'

            parts = s0.split("No.")
            if len(parts) > 1:
                no_str = parts[1].strip()

        # Fallback dari mukhrij array di raw_json
        if muks:
            m0 = muks[0]
            if not no_str:
                no_str = str(m0.get('no', '')).strip()
            bab_str = m0.get('b', '') or m0.get('b_translit', '') or m0.get('b_ar', '')
            url_str = m0.get('url', '')

            if not book_code:
                ntr = m0.get('n_translit', '').lower()
                if 'bukhari' in ntr:
                    book_code = 'bukhari'
                elif 'dawud' in ntr or 'daud' in ntr:
                    book_code = 'abi_dawud'
                elif 'tirmidh' in ntr:
                    book_code = 'tirmidhi'
                elif 'nasa' in ntr:
                    book_code = 'an_nasai'
                elif 'majah' in ntr:
                    book_code = 'ibn_majah'

        if not book_code or not no_str:
            print(f"   [WARN] Gagal memetakan Hadis ID #{hid}: book={book_code}, no={no_str}")
            continue

        book_nama = KITAB_MAP.get(book_code, book_code)

        # Cek apakah sudah ada di mukhrij
        cur.execute("SELECT id FROM mukhrij WHERE hadis_id = ? AND kitab_kode = ? AND nomor = ?", (hid, book_code, no_str))
        if cur.fetchone():
            continue

        cur.execute("""
            INSERT INTO mukhrij (hadis_id, kitab_kode, kitab_nama, bab, nomor, url, sumber)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (hid, book_code, book_nama, bab_str, no_str, url_str, 'Maktabah Syamilah (Naskah Turats)'))

        inserted_count += 1

    conn.commit()
    print(f"   [OK] Berhasil memasukkan {inserted_count} entri ke tabel mukhrij.")

    # Catat log
    log_detail = json.dumps({
        "total_inserted": inserted_count,
        "hadis_id_min": 38933,
        "hadis_id_max": 39948,
        "keterangan": "Populasi entri mukhrij resmi untuk kelengkapan 5 kitab (Bukhari, Abu Dawud, Tirmidzi, Nasai, Ibnu Majah)"
    }, ensure_ascii=False)
    cur.execute("INSERT INTO log (waktu, aksi, detail) VALUES (?, ?, ?)",
                (now_iso, 'populate_1016_mukhrij', log_detail))
    conn.commit()

    # 3. Verifikasi
    print("\n3. Verifikasi Pasca-Injeksi:")
    cur.execute("PRAGMA integrity_check;")
    chk = cur.fetchone()[0]
    print(f"   Integrity check database: {chk}")

    cur.execute("SELECT count(*) FROM hadis h WHERE NOT EXISTS (SELECT 1 FROM mukhrij m WHERE m.hadis_id = h.id)")
    orphan_hadis = cur.fetchone()[0]
    print(f"   Jumlah hadis tanpa entri mukhrij sekarang: {orphan_hadis} hadis")

    cur.execute("""
        SELECT k.kode, k.nama, count(m.id) 
        FROM kitab k 
        LEFT JOIN mukhrij m ON m.kitab_kode = k.kode 
        GROUP BY k.kode 
        ORDER BY count(m.id) DESC
    """)
    print("\n   Distribusi Coverage Kitab Terkini:")
    for r in cur.fetchall():
        print(f"   - {r[0]:<12} ({r[1]:<20}): {r[2]:>6,} hadis")

    conn.close()
    print("\n🎉 POPULASI MUKHRIJ 1.016 HADIS SELESAI 100%!")

if __name__ == '__main__':
    main()
