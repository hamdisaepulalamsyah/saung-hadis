#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c1_phonetic_clean.py
Memulihkan 416 perawi yang nama Arabnya rusak akibat transliterasi fonetik mentah,
dicocokkan secara unambiguous 1-to-1 dengan data kanonis Harf Rijal (30.087 rijal).
"""

import sqlite3
import datetime
import os
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
HARF_DB_PATH = os.path.join(ROOT, 'data', 'harf_export.db')

def deduplicate_consonants(s):
    return re.sub(r'(.)\1+', r'\1', s)

def norm_for_cmp(text):
    if not text:
        return ""
    s = text.lower()
    s = re.sub(r'\bradliallahu\s+anh[au]?(?:ma)?\b', '', s)
    s = re.sub(r'\bummul\s+mu[\'`]?minin\b', '', s)
    s = re.sub(r'\byaitu\b', '', s)
    s = re.sub(r'\bibnu\b|\bibn\b|\bbin\b|\bbinti\b', 'bn', s)
    s = re.sub(r'\babu\s+bakar\b', 'abu bakr', s)
    s = re.sub(r'\b(?:al|as|ad|at|az|an|ar|asy|ath|adh)\s+', '', s)
    s = re.sub(r'[\'`’‘\-.,()/?]', ' ', s)
    s = s.replace('sy', 's').replace('sh', 's').replace('ts', 's')
    s = s.replace('kh', 'h').replace('ch', 'h')
    s = s.replace('dh', 'd').replace('dz', 'd')
    s = s.replace('th', 't')
    s = s.replace('zh', 'z')
    s = s.replace('gh', 'g')
    s = s.replace('q', 'k')
    s = re.sub(r'[aeiouwy\s]', '', s)
    return deduplicate_consonants(s)

def ar_to_norm_cmp(ar_text):
    if not ar_text:
        return ""
    s = re.sub(r'[\u064B-\u0652\u0653-\u065F\u0670\u0640]', '', ar_text)
    s = re.sub(r'\bال', '', s)
    
    AR_MAP = {
        'ا': '', 'أ': '', 'إ': '', 'آ': '', 'ء': '', 'ئ': '', 'ؤ': '', 'ى': '',
        'ب': 'b', 'ت': 't', 'ث': 's', 'ج': 'j', 'ح': 'h', 'خ': 'h',
        'د': 'd', 'ذ': 'd', 'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 's',
        'ص': 's', 'ض': 'd', 'ط': 't', 'ظ': 'z', 'ع': '', 'غ': 'g',
        'ف': 'f', 'ق': 'k', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
        'ه': 'h', 'ة': 'h', 'و': '', 'ي': ''
    }
    res = []
    for ch in s:
        res.append(AR_MAP.get(ch, ''))
    txt = ''.join(res)
    txt = re.sub(r'[aeiouwy\s]', '', txt)
    return deduplicate_consonants(txt)

def main():
    print("Menghubungkan ke database...")
    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()

    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # Bangun index harf
    harf_rows = cur_harf.execute("SELECT id, nama_ar, nama_singkat FROM harf_nouns").fetchall()
    harf_index = {}
    for h_id, h_ar, h_skt in harf_rows:
        for candidate in [h_skt, h_ar]:
            if not candidate:
                continue
            key = ar_to_norm_cmp(candidate)
            if len(key) >= 4:
                if key not in harf_index:
                    harf_index[key] = []
                if not any(x[0] == h_id for x in harf_index[key]):
                    harf_index[key].append((h_id, h_skt, h_ar))

    # Ambil rawi fonetik bermasalah
    rows_to_check = cur_saung.execute("""
        SELECT id, kunci, nama_translit, nama_ar 
        FROM rawi 
        WHERE nama_ar LIKE '%ابدوللاه%' 
           OR nama_ar LIKE '%شايباه%'
           OR nama_ar LIKE '%وثمان%'
           OR nama_ar LIKE '%وبايد%'
           OR nama_ar LIKE '%يسمايل%'
           OR nama_ar LIKE '%ياهيا%'
    """).fetchall()

    matched_1 = []
    for rid, k, tr, ar in rows_to_check:
        key_k = norm_for_cmp(k)
        key_tr = norm_for_cmp(tr)
        
        candidates = harf_index.get(key_k) or harf_index.get(key_tr)
        if candidates and len(candidates) == 1:
            best_ar = candidates[0][1] or candidates[0][2]
            matched_1.append((rid, best_ar, candidates[0][0]))

    print(f"Ditemukan {len(matched_1)} perawi cocok 1-to-1 secara definitif.")

    # Simpan backup ke rawi_backup_c1
    cur_saung.execute("CREATE TABLE IF NOT EXISTS rawi_backup_c1 AS SELECT * FROM rawi WHERE 1=0;")
    placeholders = ','.join(str(m[0]) for m in matched_1)
    cur_saung.execute(f"INSERT OR REPLACE INTO rawi_backup_c1 SELECT * FROM rawi WHERE id IN ({placeholders});")

    # Terapkan update nama_ar
    updated_cnt = 0
    for rid, new_ar, h_id in matched_1:
        cur_saung.execute("""
            UPDATE rawi 
            SET nama_ar = ?, data_status = 'terverifikasi' 
            WHERE id = ?
        """, (new_ar, rid))
        updated_cnt += cur_saung.rowcount

    # Catat log
    waktu_skrg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur_saung.execute("""
        INSERT INTO log (waktu, aksi, detail)
        VALUES (?, ?, ?)
    """, (waktu_skrg, 'phonetic_clean_batch_c1', f'Memulihkan {updated_cnt} nama Arab perawi dari ejaan fonetik mentah ke nama Turats asli via Harf Nouns 1-to-1'))

    con_saung.commit()
    print(f"✅ Berhasil memulihkan {updated_cnt} perawi ke nama Arab Turats asli!")

    con_saung.close()
    con_harf.close()

if __name__ == '__main__':
    main()
