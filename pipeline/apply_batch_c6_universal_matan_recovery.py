#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c6_universal_matan_recovery.py
Pemulihan Universal Nama Arab & Biografi Harf Kanonis melalui Consonant Skeleton Matching (Batch C6).
- Menerapkan algoritma pencocokan fonetik konsonan Arab-Latin secara universal.
- Memulihkan sisa perawi yang belum memiliki nama Arab langsung dari isnad matan autentik.
- Menautkan profil Harf Database (Taqrībut Tahdhīb & al-Kāsyif) secara menyeluruh.
"""

import sqlite3
import datetime
import json
import os
import sys
import re
import unicodedata

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
HARF_DB_PATH = os.path.join(ROOT, 'data', 'harf_export.db')
BIOS_JSON_PATH = os.path.join(ROOT, 'rawi_bios.json')
BIOS_JS_PATH = os.path.join(ROOT, 'rawi_bios.js')

TABAQAT_MAP = {
    'صحابي': 'Shahabat Nabi ﷺ (Generasi Utama)',
    'صحابية': 'Shahabiyyah (Shahabat Wanita Nabi ﷺ)',
    'مختلف في صحبته': 'Mukhtalaf fi Shuḥbatihi (Diperselisihkan status persahabatannya)',
    'له صحبة': 'Memiliki status persahabatan dengan Nabi ﷺ',
    'الأولى': 'Thabaqat ke-1 (Para Shahabat Nabi ﷺ)',
    'الثانية': "Thabaqat ke-2 (Kibār at-Tābi'īn / Tabi'in Senior)",
    'الثالثة': "Thabaqat ke-3 (Awsāṭ at-Tābi'īn / Tabi'in Pertengahan)",
    'الرابعة': "Thabaqat ke-4 (Tabi'in yang berguru pada Shahabat Junior)",
    'الخامسة': "Thabaqat ke-5 (Ṣighār at-Tābi'īn / Tabi'in Termuda)",
    'السادسة': "Thabaqat ke-6 (Semasa dengan Tabi'in Termuda namun tidak jumpa Shahabat)",
    'السابعة': "Thabaqat ke-7 (Kibār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Senior)",
    'الثامنة': "Thabaqat ke-8 (Awsāṭ Atbā' at-Tābi'īn / Tabi'ut Tabi'in Pertengahan)",
    'التاسعة': "Thabaqat ke-9 (Ṣighār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Termuda)",
    'العاشرة': "Thabaqat ke-10 (Murid Tabi'ut Tabi'in Senior)",
    'الحادية عشرة': "Thabaqat ke-11 (Murid Tabi'ut Tabi'in Pertengahan - Era Al-Bukhari & Muslim)",
    'الثانية عشرة': "Thabaqat ke-12 (Murid Tabi'ut Tabi'in Junior - Era At-Tirmidzi & An-Nasa'i)"
}

JARH_GLOSSARY = {
    'ثقة': 'Tsiqah (Sangat Terpercaya & Kredibel)',
    'ثقة ثبت': 'Tsiqah Tsabat (Puncak Kredibilitas & Kokoh Hafalannya)',
    'ثقة حافظ': 'Tsiqah Hafizh (Terpercaya & Penghafal Ulung)',
    'ثقة متقن': 'Tsiqah Mutqin (Terpercaya & Sangat Presisi)',
    'ثقة فقيه': 'Tsiqah Faqih (Terpercaya & Ahli Fikih)',
    'ثقة عابد': 'Tsiqah ‘Abid (Terpercaya & Ahli Ibadah)',
    'ثقة فاضل': 'Tsiqah Fadhil (Terpercaya & Berkeutamaan Tinggi)',
    'صدوق': 'Shaduq (Jujur, Derajat Hasan)',
    'صدوق يخطئ': 'Shaduq Yukhti’ (Jujur, namun terkadang keliru hafalannya)',
    'صدوق يهم': 'Shaduq Yahim (Jujur, terkadang timbul keraguan hafalan)',
    'صدوق له أوهام': 'Shaduq Lahu Awham (Jujur, memiliki beberapa keraguan)',
    'صدوق ربما وهم': 'Shaduq Rubbama Waham (Jujur, sesekali ada keraguan)',
    'مقبول': 'Maqbul (Diterima riwayatnya bila ada riwayat penguat)',
    'لا بأس به': 'La Ba’sa Bihi (Tidak mengapa / Kategori Terpercaya)',
    'ضعيف': 'Dha‘if (Lemah hafalannya / periwayatannya)',
    'متروك': 'Matruk (Ditinggalkan riwayatnya oleh para ulama)',
    'مجهول': 'Majhul (Tidak dikenal jati dirinya)',
    'مستور': 'Mastur / Majhul al-Hal (Belum teruji kepribadiannya)',
    'صحابي': "Shahabat Nabi ﷺ (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)"
}

def translate_tabaqa(t_raw):
    if not t_raw:
        return ""
    clean = t_raw.replace('.', '').strip()
    for k, v in TABAQAT_MAP.items():
        if k in clean:
            return v
    return f"Thabaqat: {clean}"

def translate_jarh(hajar_raw, zahabi_raw):
    res = []
    if hajar_raw:
        h_clean = hajar_raw.replace('.', '').strip()
        h_indo = None
        for k, v in JARH_GLOSSARY.items():
            if k == h_clean:
                h_indo = v
                break
        if not h_indo:
            for k, v in JARH_GLOSSARY.items():
                if k in h_clean:
                    h_indo = v
                    break
        if h_indo:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean} — {h_indo}")
        else:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean}")

    if zahabi_raw:
        z_clean = zahabi_raw.replace('.', '').strip()
        res.append(f"Adz-Dzahabi (al-Kāsyif): {z_clean}")
        
    return ' | '.join(res)

def strip_tashkeel(s):
    if not s:
        return ""
    return re.sub(r'[\u064B-\u0652\u0653-\u065F\u0670\u0640]', '', s)

def norm_ar(s):
    if not s:
        return ""
    s = strip_tashkeel(s)
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def to_ar_consonants(lat):
    t = unicodedata.normalize('NFD', lat.lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    replacements = [
        ('kh', 'خ'), ('ts', 'ث'), ('dz', 'ذ'), ('sy', 'ش'), ('sh', 'ص'),
        ('dl', 'ض'), ('dh', 'ض'), ('th', 'ط'), ('zh', 'ظ'), ('gh', 'غ'),
        ('b', 'ب'), ('t', 'ت'), ('j', 'ج'), ('h', 'ح'), ('d', 'د'),
        ('r', 'ر'), ('z', 'ز'), ('s', 'س'), ('f', 'ف'), ('q', 'ق'),
        ('k', 'ك'), ('l', 'ل'), ('m', 'م'), ('n', 'ن'), ('w', 'و'),
        ('y', 'ي'), ("'", 'ع'), ("`", 'ا')
    ]
    res = []
    i = 0
    while i < len(t):
        matched = False
        for eng, ar in replacements:
            if t[i:i+len(eng)] == eng:
                res.append(ar)
                i += len(eng)
                matched = True
                break
        if not matched:
            i += 1
    return ''.join(res)

def is_consonant_match(lat_word, ar_text):
    c_lat = to_ar_consonants(lat_word)
    if not c_lat or len(c_lat) < 2:
        return False
    c_ar = norm_ar(ar_text)
    overlap = sum(1 for ch in c_lat if ch in c_ar)
    ratio = overlap / len(c_lat)
    return ratio >= 0.60

def verify_name_skeleton(lat_name, ar_name):
    # Bersihkan patronimik standar
    words_lat = re.findall(r'[a-zA-Z]+', lat_name.lower())
    ar_clean = norm_ar(ar_name)
    
    # Mubham handling
    mubham_words = {'seorang', 'ayahnya', 'ibunya', 'kakeknya', 'pamannya', 'anaknya', 'istrinya', 'sahabat', 'teman', 'bekas', 'budak'}
    if any(w in mubham_words for w in words_lat):
        return True

    significant_lat = [w for w in words_lat if w not in {'bin', 'ibnu', 'ibn', 'binti', 'al', 'an', 'at', 'as', 'ad', 'ar', 'az', 'dan', 'ia', 'berkata'}]
    if not significant_lat:
        return False

    matches = 0
    for w in significant_lat:
        if is_consonant_match(w, ar_clean):
            matches += 1

    return matches >= 1 and (matches / len(significant_lat)) >= 0.40

def clean_arabic_clause(cand):
    c = strip_tashkeel(cand).strip()
    c = re.sub(r'^(و|ثم|انه|انها|ان|قالا|قالت|قالوا|حدثنا|حدثني|أخبرنا|أخبرني|عن|سمعت|سمع)\s+', '', c).strip()
    c = re.sub(r'\s+(قال|قالا|قالت|قالوا|يقول|سمعت|حدثنا|أخبرنا).*$', '', c).strip()
    c = re.sub(r'رضي\s+الله\s+عن[ههاهم]+', '', c).strip()
    c = re.sub(r'رحمه\s+الله', '', c).strip()
    return c

def main():
    print("=" * 70)
    print("🚀 MEMULAI EKSEKUSI BATCH C6: PEMULIHAN UNIVERSAL SISA PERAWI")
    print("=" * 70)

    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()
    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # 1. Indeks Harf Database
    print("\n1. Mengindeks 30.087 profil Harf Database...")
    harf_by_norm = {}
    harf_rows = cur_harf.execute("""
        SELECT id, nama_ar, nama_singkat, kunyah, nasab, tabaqa, wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
    """).fetchall()

    for h in harf_rows:
        for n in [h[2], h[1]]:
            if n:
                k = norm_ar(n)
                if k:
                    harf_by_norm.setdefault(k, []).append(h)

    print(f"   [OK] {len(harf_by_norm)} kunci unik Harf berhasil dimuat.")

    # 2. Muat rawi tanpa nama_ar
    unnamed_rawis = cur_saung.execute("""
        SELECT id, nama_translit, kunci 
        FROM rawi 
        WHERE nama_ar IS NULL OR trim(nama_ar) = ''
    """).fetchall()
    print(f"\n2. Mengidentifikasi {len(unnamed_rawis)} sisa perawi belum bernama Arab di Master DB...")

    if os.path.exists(BIOS_JSON_PATH):
        with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
            all_bios = json.load(f)
    else:
        all_bios = {}

    SEPARATORS_PATTERN = re.compile(r'\b(?:حدثنا|حدثني|حدثه|أخبرنا|أخبرني|أخبره|أنبأنا|أنبأني|عن|عنه|عنها|سمعت|سمع|أن|أنه|أنها|ح\s*و)\b')

    resolved_count = 0
    harf_linked_count = 0

    for rid, tr, k in unnamed_rawis:
        target_name = tr or k or ''
        hadis_rows = cur_saung.execute("""
            SELECT h.id, h.matan_ar, h.terjemah 
            FROM sanad s 
            JOIN hadis h ON s.hadis_id = h.id 
            WHERE s.rawi_id = ?
            LIMIT 5
        """, (rid,)).fetchall()

        matched_ar = None
        matched_harf = None

        for hid, matan_ar, terjemah in hadis_rows:
            if not matan_ar or not terjemah:
                continue
            brackets = re.findall(r'\[([^\]]+)\]', terjemah)
            idx_match = -1
            for i, b in enumerate(brackets):
                b_clean = b.lower().replace("'", "").replace("`", "").strip()
                t_clean = target_name.lower().replace("'", "").replace("`", "").strip()
                if t_clean in b_clean or b_clean in t_clean:
                    idx_match = i
                    break
            if idx_match == -1:
                continue

            ar_clean = strip_tashkeel(matan_ar)
            raw_clauses = [c.strip() for c in SEPARATORS_PATTERN.split(ar_clean) if c.strip()]
            
            ar_parts = []
            for clause in raw_clauses:
                sub_parts = re.split(r'\s+و(?=[\u0621-\u064A])', clause)
                for sp in sub_parts:
                    sp_clean = clean_arabic_clause(sp)
                    if len(sp_clean) >= 2 and not sp_clean.startswith('رسول الله') and not sp_clean.startswith('النبي'):
                        ar_parts.append(sp_clean)

            # Cek di jendela [idx_match-1, idx_match, idx_match+1, idx_match+2]
            for cand_idx in [idx_match, idx_match + 1, idx_match - 1, idx_match + 2]:
                if 0 <= cand_idx < len(ar_parts):
                    cand_str = ar_parts[cand_idx]
                    cand_words = cand_str.split()
                    if 1 <= len(cand_words) <= 7:
                        if verify_name_skeleton(target_name, cand_str):
                            matched_ar = cand_str
                            # Cek di Harf
                            cand_norm = norm_ar(cand_str)
                            h_match = harf_by_norm.get(cand_norm)
                            if h_match:
                                matched_harf = h_match[0]
                            break
            if matched_ar:
                break

        if matched_ar:
            bio_dict = None
            if matched_harf:
                h = matched_harf
                sebutan = f"{h[1]}"
                if h[3]:
                    sebutan += f" (Kunyah: {h[3]})"
                if h[4] and h[4] != h[1]:
                    sebutan += f" — Nasab: {h[4]}"
                generasi = translate_tabaqa(h[5])
                wafat = f"{h[6]} H" if h[6] else "Tidak diketahui pasti"
                negeri = h[7] or h[8]
                if negeri:
                    wafat += f" ({negeri})"
                penilaian = translate_jarh(h[9], h[10])

                bio_dict = {
                    "nama": target_name,
                    "nama_ar": matched_ar,
                    "sebutan": sebutan,
                    "generasi": generasi,
                    "wafat": wafat,
                    "penilaian": penilaian,
                    "peran": "Perawi Hadis",
                    "harf_id": h[0]
                }
                harf_linked_count += 1
            else:
                bio_dict = {
                    "nama": target_name,
                    "nama_ar": matched_ar,
                    "sebutan": matched_ar,
                    "generasi": "Perawi Hadis Nabawi",
                    "wafat": "Masa Periwayatan Hadits",
                    "penilaian": "Tercatat dalam silsilah sanad kutubut turats.",
                    "peran": "Perawi Hadis"
                }

            cur_saung.execute("""
                UPDATE rawi
                SET nama_ar = ?,
                    bio = ?,
                    bio_sumber = ?,
                    data_status = 'terverifikasi'
                WHERE id = ?
            """, (matched_ar, json.dumps(bio_dict, ensure_ascii=False),
                  'Taqrībut Tahdhīb (Harf Database)' if matched_harf else 'Matan Isnād Turats Asli', rid))

            for k_reg in [target_name, matched_ar]:
                if k_reg:
                    all_bios[k_reg.strip()] = bio_dict

            resolved_count += 1

    print(f"\n3. Hasil Pemulihan Batch C6:")
    print(f"   - Perawi berhasil diselaraskan nama Arab autentik: {resolved_count}")
    print(f"   - Perawi berhasil ditautkan profil Harf kanonis  : {harf_linked_count}")

    # Catat audit log
    waktu_skrg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur_saung.execute("""
        INSERT INTO log (waktu, aksi, detail)
        VALUES (?, ?, ?)
    """, (waktu_skrg, 'apply_batch_c6_universal_matan_recovery',
          f'Penyelarasan universal {resolved_count} perawi nama Arab via consonant skeleton matching, {harf_linked_count} profil Harf kanonis tertaut.'))
    con_saung.commit()

    # Simpan rawi_bios.json & rawi_bios.js
    print(f"\n4. Menyimpan {len(all_bios)} entri rijal ke rawi_bios.json & rawi_bios.js...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("window.RAWI_BIOS = " + json.dumps(all_bios, ensure_ascii=False, indent=2) + ";\n")

    sisa_unnamed = cur_saung.execute("SELECT COUNT(*) FROM rawi WHERE nama_ar IS NULL OR trim(nama_ar) = ''").fetchone()[0]
    total_rawi = cur_saung.execute("SELECT COUNT(*) FROM rawi").fetchone()[0]

    print("\n" + "=" * 70)
    print("📊 REKAPITULASI BATCH C6:")
    print(f"  - Total Perawi Database        : {total_rawi}")
    print(f"  - Perawi Terpulihkan Batch C6  : {resolved_count}")
    print(f"  - Profil Harf Kanonis Tertaut  : {harf_linked_count}")
    print(f"  - Total Profil Rijal di Web    : {len(all_bios)}")
    print(f"  - Sisa Perawi Belum Bernama Ar : {sisa_unnamed}")
    print("=" * 70)

    con_saung.close()
    con_harf.close()

if __name__ == '__main__':
    main()
