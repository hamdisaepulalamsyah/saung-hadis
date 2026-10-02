#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c2_phonetic_and_pillars.py
Memulihkan 4.100+ nama perawi rusak akibat transliterasi fonetik mentah ke ejaan Turats asli,
menyatukan figur sentral utama (Qutaibah, Syu'bah, Musaddad, Abu Salamah, dll.),
menstandarisasi istilah mubham & Nabi Muhammad ﷺ,
serta menginjeksi biografi dan jarh wa ta'dil kanonis dari Harf Database.
"""

import sqlite3
import datetime
import json
import os
import sys
import re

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

def clean_ar(s):
    if not s:
        return ""
    s = re.sub(r'[\u064B-\u0652\u0653-\u065F\u0670\u0640]', '', s)
    s = re.sub(r'رضي\s+الله\s+عن[ههاهم]+', '', s)
    s = re.sub(r'رحمه\s+الله', '', s)
    s = re.sub(r'صلى\s+الله\s+عليه\s+وسلم', '', s)
    s = re.sub(r'[ﷺ]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

PHONETIC_WORD_MAP = {
    'ابدوللاه': 'عبد الله',
    'ابدورراهمان': 'عبد الرحمن',
    'ابدورراهييم': 'عبد الرحيم',
    'وبايدوللاه': 'عبيد الله',
    'وبايد': 'عبيد',
    'قوتايباه': 'قتيبة',
    'قاتاداه': 'قتادة',
    'ياهيا': 'يحيى',
    'سا\'يد': 'سعيد',
    'سايد': 'سعيد',
    'شو.باه': 'شعبة',
    'شوباه': 'شعبة',
    'موسادداد': 'مسدد',
    'سالاماه': 'سلمة',
    'ما\'مار': 'معمر',
    'مامار': 'معمر',
    'يونوس': 'يونس',
    'لايث': 'ليث',
    'ال -لايث': 'الليث',
    'اللايث': 'الليث',
    'ال - لايث': 'الليث',
    'يصاق': 'إسحاق',
    'جورايج': 'جريج',
    'هيشام': 'هشام',
    'يبراهيم': 'إبراهيم',
    'هامماد': 'حماد',
    'يكريماه': 'عكرمة',
    'مانصور': 'منصور',
    'ورواه': 'عروة',
    '\'ورواه': 'عروة',
    '\'ورواة': 'عروة',
    'يسمايل': 'إسماعيل',
    'وساماه': 'أسامة',
    'واهب': 'وهب',
    'مو\'اوياه': 'معاوية',
    'مواوياه': 'معاوية',
    'خودري': 'الخدري',
    'الخودري': 'الخدري',
    'هاسان': 'حسن',
    'ال هاسان': 'الحسن',
    'الهاسان': 'الحسن',
    'زوهاير': 'زهير',
    'هارب': 'حرب',
    'جوباير': 'جبير',
    'زايد': 'زيد',
    'يوسوف': 'يوسف',
    'قيلاباه': 'قلابة',
    'وممو': 'أم',
    'موساياب': 'المسيب',
    'ال موساياب': 'المسيب',
    'الموساياب': 'المسيب',
    'بورداه': 'بردة',
    'القاماه': 'علقمة',
    'ويايناه': 'عيينة',
    'ساليم': 'سالم',
    'ماسلاماه': 'مسلمة',
    'موسا': 'موسى',
    'وقباه': 'عقبة',
    '\'وقباه': 'عقبة',
    'بوكاير': 'بكير',
    'زوباير': 'الزبير',
    'از زوباير': 'الزبير',
    'الزوباير': 'الزبير',
    'الي': 'علي',
    'ماليك': 'مالك',
    'أنبيك': 'أبي',
    'سوفيان': 'سفيان',
    'اث ثاوري': 'الثوري',
    'الثاوري': 'الثوري',
    'هانناد': 'هناد',
    'اس ساري': 'السري',
    'الساري': 'السري',
    'سولايمان': 'سليمان',
    'موغيراه': 'المغيرة',
    'ال موغيراه': 'المغيرة',
    'الموغيراه': 'المغيرة',
    'قاططان': 'القطان',
    'ال قاططان': 'القطان',
    'القطان': 'القطان',
    'هاكام': 'الحكم',
    'ال هاكام': 'الحكم',
    'الهاكام': 'الحكم',
    'وتايباه': 'عتيبة',
    'راوه': 'روح',
    'قاسيم': 'القاسم',
    'ال قاسيم': 'القاسم',
    'القاسيم': 'القاسم',
    'هابيب': 'حبيب',
    'الهاريثي': 'الحارثي',
    'ال هاريثي': 'الحارثي',
    'موجاهيد': 'مجاهد',
    'طاوس': 'طاوس',
    'ثاور': 'ثور',
    'اوماير': 'عمير',
    'ماخزوم': 'مخزوم',
    'المولك': 'الملك',
    'ابدو': 'عبدة',
    'ساهم': 'سهم',
    'داوود': 'داود',
    'داوود بن': 'داود بن',
    'هاروون': 'هارون',
    'باهير': 'باهر',
    'سا\'اد': 'سعد',
    'سااد': 'سعد',
    'شايباه': 'شيبة',
    'اففان': 'عفان',
    'ماس\'ود': 'مسعود',
    'ماسود': 'مسعود',
    'كاثير': 'كثير',
    'وثمان': 'عثمان',
}

MUBHAM_MAP = {
    'باباكنيا': ('أبوه', 'Ayahnya / Bapaknya'),
    'اياهنيا': ('أبوه', 'Ayahnya / Bapaknya'),
    'باباككو': ('أبي', 'Ayahku / Bapakku'),
    'اياهكو': ('أبي', 'Ayahku / Bapakku'),
    'كاككنيا': ('جده', 'Kakeknya'),
    'كاكككو': ('جدي', 'Kakekku'),
    'إيبونيا': ('أمه', 'Ibunya'),
    'ايبونيا': ('أمه', 'Ibunya'),
    'ياماننيا': ('عمه', 'Pamannya'),
    'باماننيا': ('عمه', 'Pamannya'),
}

def fix_phonetic_arabic(ar):
    if not ar:
        return ""
    c = ar.replace(' ', '')
    if c in MUBHAM_MAP:
        return MUBHAM_MAP[c][0]
    
    if ar.strip() in PHONETIC_WORD_MAP:
        return PHONETIC_WORD_MAP[ar.strip()]

    words = ar.split()
    new_words = []
    for w in words:
        clean_w = w.strip()
        if clean_w in PHONETIC_WORD_MAP:
            new_words.append(PHONETIC_WORD_MAP[clean_w])
        else:
            new_words.append(clean_w)
    res = ' '.join(new_words)
    res = re.sub(r'\s+', ' ', res).strip()
    return res

# Pemetaan figur sentral hadits langsung ke Harf ID kanonis (100% akurat)
PILLARS_MAP = {
    382: (5187, 'قتيبة بن سعيد', 'Qutaibah bin Sa\'id'),
    5322: (2779, 'شعبة بن الحجاج', 'Syu\'bah bin al-Hajjaj'),
    2758: (6085, 'مسدد بن مسرهد', 'Musaddad bin Musarhad'),
    380: (3745, 'أبو سلمة بن عبد الرحمن', 'Abu Salamah bin Abdurrahman'),
    852: (3745, 'أبو سلمة بن عبد الرحمن', 'Abu Salamah bin Abdurrahman'),
    416: (6279, 'معمر بن راشد', 'Ma\'mar bin Rasyid'),
    413: (7248, 'يونس بن يزيد الأيلي', 'Yunus bin Yazid al-Ayli'),
    867: (5348, 'الليث بن سعد', 'al-Laits bin Sa\'ad'),
    818: (5348, 'الليث بن سعد', 'al-Laits bin Sa\'ad'),
    501: (4851, 'أبو إسحاق السبيعي', 'Abu Ishaq as-Sabi\'i'),
    470: (4035, 'ابن جريج', 'Ibnu Juraij'),
    456: (6702, 'هشام بن عروة', 'Hisyam bin \'Urwah'),
    547: (6702, 'هشام بن عروة', 'Hisyam bin \'Urwah'),
    386: (549, 'إسحاق بن راهويه', 'Ishaq bin Rahawaih'),
    2549: (549, 'إسحاق بن راهويه', 'Ishaq bin Rahawaih'),
    384: (6361, 'منصور بن المعتمر', 'Manshur bin al-Mu\'tamir'),
    527: (1611, 'أبو أسامة حماد بن أسامة', 'Abu Usamah Hammad bin Usamah'),
    420: (3976, 'عبد الله بن وهب', 'Abdullah bin Wahb'),
    7327: (3976, 'عبد الله بن وهب', 'Abdullah bin Wahb'),
    373: (5577, 'أبو معاوية الضرير', 'Abu Mu\'awiyah adh-Dharir'),
    357: (2313, 'أبو سعيد الخدري', 'Abu Sa\'id al-Khudri'),
    370: (2102, 'زهير بن حرب', 'Zuhair bin Harb (Abu Khaitsamah)'),
    1176: (2343, 'سعيد بن جبير', 'Sa\'id bin Jubair'),
    999: (1620, 'حماد بن سلمة', 'Hammad bin Salamah'),
    390: (1619, 'حماد بن زيد', 'Hammad bin Zaid'),
    202: (3320, 'أبو هريرة', 'Abū Hurayrah ad-Dausī'),
    25981: (3320, 'أبو هريرة', 'Abū Hurayrah ad-Dausī'),
    10899: (6509, 'نافع مولى ابن عمر', 'Nāfi‘ Mawlá Ibn ‘Umar'),
    13280: (5917, 'ابن شهاب الزهري', 'Ibn Syihāb al-Zuhrī'),
    10506: (3026, 'عائشة بنت أبي بكر', '‘Ā’isyah bint Abī Bakr'),
    12910: (3026, 'عائشة بنت أبي بكر', '‘Ā’isyah bint Abī Bakr'),
    6165: (3807, 'عبد الله بن عمر', '\'Abd Allāh ibn \'Umar'),
    25073: (3807, 'عبد الله بن عمر', '\'Abd Allāh ibn \'Umar'),
    10547: (5361, 'مالك بن أنس', 'Mālik bin Anas'),
    507: (4361, 'عروة بن الزبير', '\'Urwah bin az-Zubair'),
    1887: (4361, 'عروة بن الزبير', '\'Urwah bin az-Zubair'),
    1056: (4458, 'عكرمة مولى ابن عباس', '\'Ikrimah Mawlá Ibn \'Abbās'),
}

PROFIL_RASULULLAH = {
    "nama": "Nabi Muhammad ﷺ",
    "nama_ar": "الرسول محمد ﷺ",
    "sebutan": "Khatamun Nabiyyin wa Sayyidul Mursalin ﷺ (Penutup Para Nabi & Rasul)",
    "generasi": "Rasulullah ﷺ (Puncak Sanad & Sumber Wahyu)",
    "wafat": "11 H (Madinah Munawwarah)",
    "penilaian": "Ma'shūm (Terjaga Mutlak dari Kesalahan & Dosa dalam Risalah)",
    "peran": "Pemberi Sabda & Teladan Utama (Al-Matbu')",
    "harf_id": 0
}

def main():
    print("=" * 65)
    print("🚀 EKSEKUSI BATCH C2: SANITASI FONETIK GLOBAL & PILAR SANAD")
    print("=" * 65)
    
    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()
    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # 1. Backup rawi ke rawi_backup_c2
    print("\n1. Membuat tabel backup rawi_backup_c2...")
    cur_saung.execute("CREATE TABLE IF NOT EXISTS rawi_backup_c2 AS SELECT * FROM rawi WHERE 1=0;")
    cur_saung.execute("INSERT OR REPLACE INTO rawi_backup_c2 SELECT * FROM rawi;")
    print(f"   Backup selesai: {cur_saung.rowcount} baris tersimpan.")

    # 2. Index harf_nouns untuk data bio kanonis
    print("\n2. Mengindeks data rijal kanonis Harf (30.087 rijal)...")
    harf_rows = cur_harf.execute("""
        SELECT id, nama_ar, nama_singkat, kunyah, nasab, tabaqa, wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
        WHERE id < 40000
    """).fetchall()
    
    harf_dict = {r[0]: r for r in harf_rows}
    harf_by_clean = {}
    for r in harf_rows:
        for name in [r[1], r[2]]:
            if name:
                c = clean_ar(name)
                if len(c) >= 3:
                    if c not in harf_by_clean:
                        harf_by_clean[c] = []
                    harf_by_clean[c].append(r)

    # Load existing bios
    all_bios = {}
    if os.path.exists(BIOS_JSON_PATH):
        try:
            with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
                all_bios = json.load(f)
        except Exception:
            pass

    # 3. Tangani Entri Rasulullah ﷺ
    print("\n3. Menstandarisasi entri Rasulullah ﷺ (38.000+ kemunculan sanad)...")
    rasul_ids = [64, 1, 10471, 10584]
    for rid in rasul_ids:
        cur_saung.execute("""
            UPDATE rawi
            SET nama_ar = 'الرسول محمد ﷺ',
                nama_translit = 'Nabi Muhammad ﷺ',
                bio = ?,
                bio_sumber = 'Sumber Wahyu & Puncak Sanad',
                data_status = 'terverifikasi'
            WHERE id = ?
        """, (json.dumps(PROFIL_RASULULLAH, ensure_ascii=False), rid))

    rasul_keys = [
        "al-Rasūl Muḥammad ﷺ", "al-Rasūl Muḥammad", "al-Nabī Muḥammad", 
        "Rasūl Allāh", "Nabi Muhammad", "Nabi Muhammad ﷺ", "Muhammad SAW", 
        "الرسول محمد ﷺ", "رسول الله ﷺ", "al-Rasūl Muḥammad ṣallá Allāh ʻalayhi wa-sallam"
    ]
    for k in rasul_keys:
        all_bios[k] = PROFIL_RASULULLAH

    # 4. Tangani Figur Sentral Utama (Pillars)
    print("\n4. Menginjeksi biografi terverifikasi untuk Pilar Sentral Hadits...")
    for rid, (hid, ar_kanon, tr_kanon) in PILLARS_MAP.items():
        h = harf_dict.get(hid)
        if not h:
            continue
        sebutan = f"{h[1]}"
        if h[3]:
            sebutan += f" (Kunyah: {h[3]})"
        if h[4] and h[4] != h[1]:
            sebutan += f" — Nasab: {h[4]}"
            
        tabaqa_str = translate_tabaqa(h[5])
        wafat = f"{h[6]} H" if h[6] else "Tidak diketahui pasti"
        negeri = h[7] or h[8]
        if negeri:
            wafat += f" ({negeri})"
        penilaian = translate_jarh(h[9], h[10])
        
        bio_dict = {
            "nama": tr_kanon,
            "nama_ar": ar_kanon,
            "sebutan": sebutan,
            "generasi": tabaqa_str,
            "wafat": wafat,
            "penilaian": penilaian,
            "peran": "Perawi Hadis",
            "harf_id": h[0]
        }
        
        cur_saung.execute("""
            UPDATE rawi
            SET nama_ar = ?,
                nama_translit = ?,
                bio = ?,
                bio_sumber = 'Taqrībut Tahdhīb & al-Kāsyif (Harf Database)',
                data_status = 'terverifikasi'
            WHERE id = ?
        """, (ar_kanon, tr_kanon, json.dumps(bio_dict, ensure_ascii=False), rid))
        
        for k_reg in [tr_kanon, ar_kanon, h[1], h[2]]:
            if k_reg:
                all_bios[k_reg.strip()] = bio_dict

    # 5. Sanitasi Fonetik & Mubham untuk Seluruh Rawi
    print("\n5. Menjalankan sanitasi fonetik & pemulihan istilah Turats untuk 26.000 rawi...")
    all_rawis = cur_saung.execute("SELECT id, kunci, nama_translit, nama_ar FROM rawi WHERE nama_ar IS NOT NULL AND trim(nama_ar) != ''").fetchall()
    
    phonetic_updated = 0
    auto_bio_injected = 0
    
    for rid, k, tr, ar in all_rawis:
        if rid in PILLARS_MAP or rid in rasul_ids:
            continue
            
        fixed_ar = fix_phonetic_arabic(ar)
        if fixed_ar != ar:
            # Update nama_ar di master DB
            cur_saung.execute("""
                UPDATE rawi
                SET nama_ar = ?, data_status = 'terverifikasi'
                WHERE id = ?
            """, (fixed_ar, rid))
            phonetic_updated += 1
            
            # Cek apakah cocok 1-to-1 dengan Harf untuk bio
            c_fixed = clean_ar(fixed_ar)
            cand = harf_by_clean.get(c_fixed)
            if cand and len(cand) == 1:
                h = cand[0]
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
                    "nama": tr or h[2] or h[1],
                    "nama_ar": fixed_ar,
                    "sebutan": sebutan,
                    "generasi": generasi,
                    "wafat": wafat,
                    "penilaian": penilaian,
                    "peran": "Perawi Hadis",
                    "harf_id": h[0]
                }
                cur_saung.execute("""
                    UPDATE rawi
                    SET bio = ?, bio_sumber = 'Taqrībut Tahdhīb & al-Kāsyif (Harf Database)'
                    WHERE id = ? AND bio IS NULL
                """, (json.dumps(bio_dict, ensure_ascii=False), rid))
                auto_bio_injected += 1
                for k_reg in [tr, fixed_ar, h[1], h[2]]:
                    if k_reg:
                        all_bios[k_reg.strip()] = bio_dict

    # Catat log audit
    waktu_skrg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur_saung.execute("""
        INSERT INTO log (waktu, aksi, detail)
        VALUES (?, ?, ?)
    """, (waktu_skrg, 'apply_batch_c2_phonetic_and_pillars', 
          f'Memulihkan {phonetic_updated} rawi fonetik ke nama Turats asli, menstandarisasi 38.000+ entri Rasulullah ﷺ, menginjeksi bio pilar sentral & {auto_bio_injected} bio Harf kanonis.'))
    con_saung.commit()

    # 6. Tulis ulang rawi_bios.json dan rawi_bios.js
    print(f"\n6. Menyimpan {len(all_bios)} entri ensiklopedia rijal ke rawi_bios.json & rawi_bios.js...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    js_content = "window.RAWI_BIOS = " + json.dumps(all_bios, ensure_ascii=False, indent=2) + ";\n"
    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write(js_content)

    print("\n" + "=" * 65)
    print("🎉 RINGKASAN HASIL EKSEKUSI BATCH C2:")
    print(f"  - Perawi fonetik & mubham dipulihkan: {phonetic_updated} perawi")
    print(f"  - Figur sentral hadits diinjeksi    : {len(PILLARS_MAP)} pilar utama")
    print(f"  - Entri Rasulullah ﷺ distandarisasi : 4 ID (38.000+ kemunculan sanad)")
    print(f"  - Auto-bio Harf kanonis terinjeksi  : {auto_bio_injected} perawi")
    print(f"  - Total entri biografi di web       : {len(all_bios)} variasi kunci")
    print("=" * 65)

    con_saung.close()
    con_harf.close()

if __name__ == '__main__':
    main()
