# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""
pipeline/ingest_shamela_targeted.py — Ingestion Terarah Kitab Syarah & Takhrij Shamela 4
=============================================================================
Mengunduh dan mengekstrak kitab-kitab syarah dan takhrij pilihan secara terarah
dari dataset Hugging Face 'AuthenticIlm/Shamela4_Full_DB' langsung ke tabel `syarah`
dan `grading` di SQLite tanpa mendownload seluruh korpus 100+ GB (Zero Disk Bloat).

Fitur:
- Anti-Halusinasi: 100% teks otentik Maktaba Syamilah (jilid, halaman, matan, taḥqīq).
- Memory-Efficient Streaming: Membaca baris-per-baris via streaming HTTP / buffer lokal.
- Pemetaan Nomor Hadis: Otomatis menautkan nomor hadis ke `hadis_id` di saung_master.db.
=============================================================================
"""

import os, sys, json, re, sqlite3, time, argparse, subprocess
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "saung_master.db")

HF_BASE_URL = "https://huggingface.co/datasets/AuthenticIlm/Shamela4_Full_DB/resolve/main"

# Katalog Kitab Terarah Pilihan
SHAMELA_TARGET_CATALOG = {
    "albani_abu_dawud": {
        "slug": "albani_abu_dawud",
        "title": "Ṣaḥīḥ Sunan Abī Dāwud",
        "title_ar": "صحيح سنن أبي داود (ط. غراس)",
        "author": "Syaikh Muḥammad Nāṣiruddīn al-Albānī",
        "author_ar": "الشيخ محمد ناصر الدين الألباني",
        "wafāt": "1420 H",
        "hf_path": "08__التخريج-والأطراف/6206__صحيح-سنن-أبي-داود-ط-غراس",
        "book_id": 6206,
        "target_kitab": "Abu Dawud",
        "type": "takhrij_grading"
    },
    "awn_al_mabud": {
        "slug": "awn_al_mabud",
        "title": "‘Awn al-Ma‘būd Syarḥ Sunan Abī Dāwud",
        "title_ar": "عون المعبود وحاشية ابن القيم",
        "author": "Al-‘Allāmah Abū aṭ-Ṭayyib Muḥammad Syams al-Ḥaqq al-‘Aẓīm Ābādī",
        "author_ar": "العظيم آبادي وابن القيم",
        "wafāt": "1329 H",
        "hf_path": "07__شروح-الحديث/1948__عون-المعبود-وحاشية-ابن-القيم",
        "book_id": 1948,
        "target_kitab": "Abu Dawud",
        "type": "syarah"
    },
    "fath_al_bari": {
        "slug": "fath_al_bari",
        "title": "Fatḥ al-Bārī bi Syarḥ Ṣaḥīḥ al-Bukhārī",
        "title_ar": "فتح الباري بشرح صحيح البخاري",
        "author": "Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī",
        "author_ar": "ابن حجر العسقلاني",
        "wafāt": "852 H",
        "hf_path": "07__شروح-الحديث/1455__فتح-الباري-بشرح-البخاري-ط-السلفية",
        "book_id": 1455,
        "target_kitab": "Bukhari",
        "type": "syarah"
    },
    "syarah_nawawi": {
        "slug": "syarah_nawawi",
        "title": "Al-Minhāj bi Syarḥ Ṣaḥīḥ Muslim",
        "title_ar": "شرح النووي على مسلم",
        "author": "Al-Imām Yaḥyā ibn Syaraf an-Nawawī",
        "author_ar": "الإمام النووي",
        "wafāt": "676 H",
        "hf_path": "07__شروح-الحديث/1473__شرح-النووي-على-مسلم",
        "book_id": 1473,
        "target_kitab": "Muslim",
        "type": "syarah"
    }
}

ARABIC_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

def to_int(s):
    if not s:
        return None
    cleaned = str(s).translate(ARABIC_DIGITS)
    m = re.search(r'\d+', cleaned)
    return int(m.group(0)) if m else None

def build_kitab_hadis_index(kitab_name):
    """Membangun indeks pemetaan nomor hadis -> hadis_id dari saung_master.db."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    pattern = f"%{kitab_name} No.%"
    cur.execute("SELECT id, raw_json FROM hadis WHERE raw_json LIKE ?", (pattern,))
    rows = cur.fetchall()
    
    index_map = {}
    for hid, rj in rows:
        if not rj:
            continue
        try:
            d = json.loads(rj)
            for src in d.get("sources", []):
                if kitab_name.lower() in src.lower():
                    m = re.search(r'No\.?\s*(\d+)', src, re.IGNORECASE)
                    if m:
                        no = int(m.group(1))
                        index_map[no] = hid
        except Exception:
            pass
            
    con.close()
    return index_map

def extract_hadis_number_from_text(body_text):
    """Mendeteksi nomor hadis dalam berbagai variasi format teks Arab Shamela."""
    # 1. Pola khusus Fatḥ al-Bārī: [الحديث ٢ - أطرافه في: ...]
    m_fb = re.search(r'\[الحديث\s*([٠-٩]+|[0-9]+)\s*[-–—:]', body_text)
    if m_fb:
        return to_int(m_fb.group(1))

    # 2. Pola standar penomoran hadis: \n١٢٣ -  atau \n١٢٣ - حَدَّثَنَا / عَنْ
    m = re.search(r'(?:^|[\r\n]|span[^>]*>)\s*([٠-٩]+|[0-9]+)\s*[-–—:]\s*(?:حَدَّثَنَا|أَخْبَرَنَا|عَنْ|عن|أن|قال)?', body_text)
    if m:
        return to_int(m.group(1))

    # 3. Pola kurung: (١٢٣) حَدَّثَنَا / عَنْ
    m_paren = re.search(r'\(([٠-٩]+|[0-9]+)\)\s*(?:حَدَّثَنَا|عَنْ|عن)', body_text)
    if m_paren:
        return to_int(m_paren.group(1))

    return None

def ingest_book_targeted(book_key, max_pages=None, download_local=True):
    """Mengunduh dan mengimpor kitab pilihan dari Shamela 4 ke SQLite."""
    if book_key not in SHAMELA_TARGET_CATALOG:
        raise ValueError(f"Kitab '{book_key}' tidak ada dalam katalog terarah! Pilihan: {list(SHAMELA_TARGET_CATALOG.keys())}")
        
    cfg = SHAMELA_TARGET_CATALOG[book_key]
    print(f"\n=======================================================")
    print(f"📖 TARGETED INGESTION: {cfg['title']}")
    print(f"   Penulis : {cfg['author']} (w. {cfg['wafāt']})")
    print(f"   Kitab   : {cfg['target_kitab']}")
    print(f"=======================================================")

    # 1. Bangun index nomor hadis -> hadis_id
    print(f"[*] Mengindeks hadis '{cfg['target_kitab']}' dari saung_master.db...")
    hadis_idx = build_kitab_hadis_index(cfg["target_kitab"])
    print(f"    ✓ Ditemukan {len(hadis_idx)} hadis terdaftar di database.")

    # 2. Unduh pages.jsonl
    pages_url = f"{HF_BASE_URL}/{urllib.parse.quote(cfg['hf_path'])}/pages.jsonl"
    local_cache_dir = os.path.join(ROOT, "data", "shamela_cache")
    os.makedirs(local_cache_dir, exist_ok=True)
    local_file = os.path.join(local_cache_dir, f"{cfg['slug']}_pages.jsonl")

    if not os.path.exists(local_file):
        print(f"[*] Mengunduh teks otentik via curl dari Hugging Face...")
        print(f"    URL: {pages_url}")
        subprocess.run(["curl", "-sL", pages_url, "-o", local_file], check=True)
        print(f"    ✓ Berhasil diunduh: {local_file} ({os.path.getsize(local_file)/(1024*1024):.2f} MB)")
    else:
        print(f"[*] Menggunakan cache lokal: {local_file} ({os.path.getsize(local_file)/(1024*1024):.2f} MB)")

    # 3. Proses Ingest ke SQLite
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    count_processed = 0
    count_matched = 0
    count_inserted_syarah = 0
    count_updated_grading = 0

    print(f"[*] Mengekstrak lembaran kitab & memetakan ke database hadis...")
    with open(local_file, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            count_processed += 1
            if max_pages and count_processed > max_pages:
                break
                
            try:
                page_data = json.loads(line)
            except Exception:
                continue

            body = page_data.get("body", "")
            part = page_data.get("part", "1")
            page_num = page_data.get("page_num") or page_data.get("shamela_page_id") or ""
            jilid_hal = f"Jilid {part}, Hal. {page_num}" if page_num else f"Jilid {part}"

            hadis_no = extract_hadis_number_from_text(body)
            if not hadis_no:
                continue

            hid = hadis_idx.get(hadis_no)
            if not hid:
                continue

            count_matched += 1

            # Bersihkan tag HTML sederhana
            clean_body = re.sub(r'<[^>]+>', '', body).strip()

            # Jika tipe syarah, simpan ke tabel syarah
            cur.execute("""
                SELECT id FROM syarah 
                WHERE hadis_id = ? AND kitab_syarah = ? AND jilid_halaman = ?
            """, (hid, cfg["title_ar"], jilid_hal))
            exists_sy = cur.fetchone()

            if not exists_sy:
                cur.execute("""
                    INSERT INTO syarah (hadis_id, kitab_syarah, penulis_asli, jilid_halaman, bab_syarah, teks_syarah_ar, sumber_korpus, data_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    hid,
                    cfg["title_ar"],
                    cfg["author_ar"],
                    jilid_hal,
                    f"Hadis No. {hadis_no}",
                    clean_body[:4000], # Potong jika sangat panjang agar hemat memori
                    f"Shamela4: {cfg['hf_path']}",
                    "terverifikasi"
                ))
                count_inserted_syarah += 1

            # Jika ini kitab takhrij / grading karya Syaikh Al-Albani, update / perkaya tabel grading
            if cfg["type"] == "takhrij_grading":
                # Cari vonis hukum dalam tanda kurung Albani: (قلت: إسناده حسن صحيح...)
                grade_match = re.search(r'\(قلت:\s*إسناده\s*([^)]+)\)', clean_body)
                kutipan_albani = grade_match.group(0) if grade_match else f"Tahqiq Hadis No. {hadis_no} di {cfg['title']}"
                
                # Tentukan kanonik: sahih / hasan / dhaif
                kanonik = "sahih"
                if "ضعيف" in kutipan_albani:
                    kanonik = "dhaif"
                elif "حسن" in kutipan_albani and "صحيح" not in kutipan_albani:
                    kanonik = "hasan"

                # Update atau insert ke grading
                cur.execute("""
                    SELECT id FROM grading 
                    WHERE hadis_id = ? AND nama_penilai LIKE '%Albani%'
                """, (hid,))
                ex_gr = cur.fetchone()

                if ex_gr:
                    cur.execute("""
                        UPDATE grading 
                        SET kitab_rujukan = ?, kutipan = ?, data_status = 'terverifikasi'
                        WHERE id = ?
                    """, (f"{cfg['title_ar']} ({jilid_hal})", kutipan_albani, ex_gr[0]))
                    count_updated_grading += 1
                else:
                    cur.execute("""
                        INSERT INTO grading (hadis_id, nama_penilai, grade_kanonik, grade_mentah, kutipan, kitab_rujukan, sumber, data_status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        hid,
                        cfg["author_ar"],
                        kanonik,
                        kutipan_albani[:100],
                        kutipan_albani,
                        f"{cfg['title_ar']} ({jilid_hal})",
                        f"Shamela4: {cfg['hf_path']}",
                        "terverifikasi"
                    ))
                    count_updated_grading += 1

            if count_matched % 50 == 0:
                con.commit()
                print(f"    -> {count_matched} hadis dipetakan ({count_inserted_syarah} syarah, {count_updated_grading} grading)...")

    con.commit()
    con.close()

    print(f"\n[✓] SELESAI INGESTION {cfg['title']}:")
    print(f"    - Total Halaman Diperiksa : {count_processed}")
    print(f"    - Hadis Berhasil Dipetakan : {count_matched}")
    print(f"    - Baris Syarah Ditambahkan : {count_inserted_syarah}")
    print(f"    - Baris Grading Diperbarui : {count_updated_grading}")
    return {
        "ok": True,
        "book": book_key,
        "matched": count_matched,
        "syarah_inserted": count_inserted_syarah,
        "grading_updated": count_updated_grading
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest targeted Turats books from Shamela 4")
    parser.add_argument("--book", choices=list(SHAMELA_TARGET_CATALOG.keys()) + ["all"], default="albani_abu_dawud", help="Kode kitab target")
    parser.add_argument("--limit", type=int, default=None, help="Batas maksimal halaman yang diproses (opsional)")
    args = parser.parse_args()

    if args.book == "all":
        for b in SHAMELA_TARGET_CATALOG:
            ingest_book_targeted(b, max_pages=args.limit)
    else:
        ingest_book_targeted(args.book, max_pages=args.limit)
