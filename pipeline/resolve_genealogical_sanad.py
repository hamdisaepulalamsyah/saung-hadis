#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/resolve_genealogical_sanad.py
======================================
Meresolusi simpul sanad kata ganti residu parser ("Bapaknya", "Ayahnya", "Ibunya", dll.)
ke entitas perawi yang sah berdasarkan relasi silsilah ilmiah (genealogical relations).

Kitab Sasaran Pertama: Muwaṭṭa’ Mālik (Pilot Kitab Kecil)
"""

import sqlite3
import os
import sys
import json
import argparse
import time

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

# ============================================================================
# KAMUS SILSILAH ILMIAH (ANAK -> AYAH / IBU / KAKEK) UNTUK MUWATTA MALIK
# ============================================================================
# Format: ID_ANAK -> { 'target_nama': str, 'target_rawi_id': int, 'relasi': str }
KAMUS_GENEALOGI = {
    # 1. Hisyam bin 'Urwah (#547, #387, #456, #11) -> Urwah bin Az-Zubair (#10)
    547:   {"target_id": 10, "nama": "ʻUrwah ibn al-Zubayr", "relasi": "ayah"},
    387:   {"target_id": 10, "nama": "ʻUrwah ibn al-Zubayr", "relasi": "ayah"},
    456:   {"target_id": 10, "nama": "ʻUrwah ibn al-Zubayr", "relasi": "ayah"},
    11:    {"target_id": 10, "nama": "ʻUrwah ibn al-Zubayr", "relasi": "ayah"},
    
    # 2. Abdurrahman bin Al-Qasim (#942, #945) -> Al-Qasim bin Muhammad bin Abi Bakr (#392 / #12740)
    942:   {"target_id": 392, "nama": "al-Qāsim ibn Muḥammad ibn Abī Bakr", "relasi": "ayah"},
    945:   {"target_id": 392, "nama": "al-Qāsim ibn Muḥammad ibn Abī Bakr", "relasi": "ayah"},

    # 3. Suhail bin Abu Salih (#2607, #492) -> Abu Salih Dhakwan As-Samman (#491)
    2607:  {"target_id": 491, "nama": "Abū Ṣāliḥ al-Sammān", "relasi": "ayah"},
    492:   {"target_id": 491, "nama": "Abū Ṣāliḥ al-Sammān", "relasi": "ayah"},

    # 4. 'Alqamah bin Abu 'Alqamah (#2773) -> Ibunya: Marjanah Mawlat Aisyah (#25603)
    2773:  {"target_id": 25603, "nama": "Marjānah Mawlāt ʻĀ'ishah", "relasi": "ibu"},

    # 5. Zaid bin Aslam (#359, #506) -> Aslam Mawla Umar (#505)
    359:   {"target_id": 505, "nama": "Aslam Mawlá ʻUmar", "relasi": "ayah"},
    506:   {"target_id": 505, "nama": "Aslam Mawlá ʻUmar", "relasi": "ayah"},

    # 6. Salim bin Abdullah bin Umar (#1389, #367) -> Abdullah bin Umar (#366)
    1389:  {"target_id": 366, "nama": "'Abd Allāh ibn 'Umar", "relasi": "ayah"},
    367:   {"target_id": 366, "nama": "'Abd Allāh ibn 'Umar", "relasi": "ayah"},

    # 7. Abdullah bin Abu Bakar bin Hazm (#5435, #1115) -> Abu Bakar bin Muhammad bin 'Amr bin Hazm (#12742)
    5435:  {"target_id": 12742, "nama": "Abū Bakr ibn Muḥammad ibn ʻAmr ibn Ḥazm", "relasi": "ayah"},
    1115:  {"target_id": 12742, "nama": "Abū Bakr ibn Muḥammad ibn ʻAmr ibn Ḥazm", "relasi": "ayah"},

    # 8. Abdul Malik bin Abu Bakar bin Abdurrahman (#19977, #10064) -> Abu Bakar bin Abdurrahman bin Al-Harits (#12741)
    19977: {"target_id": 12741, "nama": "Abū Bakr ibn ʻAbd al-Raḥmān ibn al-Ḥārith ibn Hishām", "relasi": "ayah"},
    10064: {"target_id": 12741, "nama": "Abū Bakr ibn ʻAbd al-Raḥmān ibn al-Ḥārith ibn Hishām", "relasi": "ayah"},

    # 9. Al-'Ala bin Abdurrahman bin Ya'qub (#25413) -> Abdurrahman bin Ya'qub (#25414)
    25413: {"target_id": 25414, "nama": "ʻAbd al-Raḥmān ibn Yaʻqūb", "relasi": "ayah"},

    # 10. Sa'id bin Abu Sa'id Al-Maqburi (#2534, #1203) -> Kaisan Abu Sa'id Al-Maqburi (#1204)
    2534:  {"target_id": 1204, "nama": "Kaysān Abū Saʻīd al-Maqburī", "relasi": "ayah"},
    1203:  {"target_id": 1204, "nama": "Kaysān Abū Saʻīd al-Maqburī", "relasi": "ayah"},

    # 11. Abu Suhail bin Malik (#4822, #1206) -> Malik bin Abi Amir Al-Ashbahi (kakek Imam Malik) (#1207)
    4822:  {"target_id": 1207, "nama": "Mālik ibn Abī ʻĀmir al-Aṣbaḥī", "relasi": "ayah"},
    1206:  {"target_id": 1207, "nama": "Mālik ibn Abī ʻĀmir al-Aṣbaḥī", "relasi": "ayah"},

    # 12. Basyir bin Yasar (#25389) -> Rafi' bin Khadij / sahabat yang dimaksud
    # 13. Miqdam bin Syuraih (#408, #462) -> Syuraih bin Hani' (#464)
    408:   {"target_id": 464, "nama": "Syuraih bin Hani'", "relasi": "ayah"},
    462:   {"target_id": 464, "nama": "Syuraih bin Hani'", "relasi": "ayah"},

    # 14. Abdullah bin Abu Qatadah (#451) -> Abu Qatadah Al-Anshari (#390)
    451:   {"target_id": 390, "nama": "Abū Qatādah al-Anṣārī", "relasi": "ayah"},

    # 15. Nafi' bin Jubair bin Muth'im (#482) -> Jubair bin Muth'im (#483)
    482:   {"target_id": 483, "nama": "Jubayr ibn Muṭʻim", "relasi": "ayah"},

    # 16. Thalhah bin Abdullah bin Auf (#840) -> Abdullah bin Auf
    840:   {"target_id": 841, "nama": "ʻAbd Allāh ibn ʻAwf", "relasi": "ayah"},
}

PRONOM_RESIDU_IDS = {546, 407, 834, 592, 965, 25624, 25393}

def resolve_malik(apply_changes=False):
    print("=" * 70)
    print(f"  RESOLUSI SILSILAH SANAD: MUWAṬṬA' MĀLIK (Mode: {'APPLY (TULIS DB)' if apply_changes else 'DRY-RUN (SIMULASI)'})")
    print("=" * 70)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # Ambil hadis Muwatta Malik
    cur.execute("SELECT hadis_id FROM mukhrij WHERE kitab_kode = 'malik';")
    malik_hadis_ids = set(r[0] for r in cur.fetchall())
    print(f"Total hadis Muwatta Malik: {len(malik_hadis_ids)}")

    # Cari simpul sanad residu di Malik
    cur.execute(f"""
        SELECT s.hadis_id, s.urutan, s.rawi_id
        FROM sanad s
        WHERE s.hadis_id IN ({','.join(str(i) for i in malik_hadis_ids)})
          AND s.rawi_id IN ({','.join(str(i) for i in PRONOM_RESIDU_IDS)})
        ORDER BY s.hadis_id ASC, s.urutan ASC;
    """)
    residu_nodes = cur.fetchall()
    print(f"Total simpul residu yang terdeteksi di Malik: {len(residu_nodes)}")

    terpetakan = []
    belum_terpetakan = []

    for hid, urut, rid in residu_nodes:
        # Ambil rantai sanad hadis
        cur.execute("""
            SELECT s.urutan, s.rawi_id, r.nama_translit, r.nama_ar
            FROM sanad s
            LEFT JOIN rawi r ON s.rawi_id = r.id
            WHERE s.hadis_id = ?
            ORDER BY s.urutan ASC;
        """, (hid,))
        chain = cur.fetchall()

        idx = -1
        for i, item in enumerate(chain):
            if item[0] == urut:
                idx = i
                break

        prev_node = chain[idx - 1] if idx > 0 else None
        next_node = chain[idx + 1] if idx + 1 < len(chain) else None

        # Cek apakah perawi sebelumnya atau sesudahnya terdaftar di kamus genealogis
        anak_node = None
        target_info = None

        if prev_node and prev_node[1] in KAMUS_GENEALOGI:
            anak_node = prev_node
            target_info = KAMUS_GENEALOGI[prev_node[1]]
        elif next_node and next_node[1] in KAMUS_GENEALOGI:
            anak_node = next_node
            target_info = KAMUS_GENEALOGI[next_node[1]]

        if target_info:
            terpetakan.append({
                "hadis_id": hid,
                "urutan": urut,
                "rawi_lama_id": rid,
                "anak_id": anak_node[1],
                "anak_nama": anak_node[2],
                "target_rawi_id": target_info["target_id"],
                "target_nama": target_info["nama"],
                "relasi": target_info["relasi"]
            })
        else:
            belum_terpetakan.append({
                "hadis_id": hid,
                "urutan": urut,
                "rawi_lama_id": rid,
                "prev": prev_node,
                "next": next_node
            })

    print(f"\n📊 HASIL ANALISIS PEMETAAN:")
    print(f"  - Simpul BERHASIL dipetakan secara sahih: {len(terpetakan)} simpul ({round(len(terpetakan)/len(residu_nodes)*100, 1)}%)")
    print(f"  - Simpul memerlukan review manual lanjutan : {len(belum_terpetakan)} simpul ({round(len(belum_terpetakan)/len(residu_nodes)*100, 1)}%)")

    print("\nContoh 5 Hasil Pemetaan:")
    for item in terpetakan[:5]:
        print(f"  Hadis #{item['hadis_id']}: Simpul urutan {item['urutan']} (Rawi #{item['rawi_lama_id']}) "
              f"-> Di-resolve dari #{item['anak_id']} ({item['anak_nama']}) "
              f"menjadi #{item['target_rawi_id']} {item['target_nama']} [{item['relasi']}]")

    if apply_changes and terpetakan:
        print("\nMemulai penulisan resolusi ke database master...")
        for item in terpetakan:
            cur.execute("""
                UPDATE sanad 
                SET rawi_id = ?, sumber = 'resolve_genealogis' 
                WHERE hadis_id = ? AND urutan = ?;
            """, (item['target_rawi_id'], item['hadis_id'], item['urutan']))

        log_data = {
            "kitab": "malik",
            "simpul_diperbaiki": len(terpetakan),
            "waktu": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        cur.execute("INSERT INTO log (aksi, detail) VALUES ('resolve_sanad_genealogis_malik', ?)",
                    (json.dumps(log_data),))
        con.commit()
        print("  [OK] Perubahan berhasil ditulis dan dicatat ke log database!")

    con.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Resolusi silsilah sanad kata ganti Muwatta Malik")
    parser.add_argument('--apply', action='store_true', help="Terapkan perubahan ke database SQLite")
    args = parser.parse_args()
    resolve_malik(apply_changes=args.apply)
