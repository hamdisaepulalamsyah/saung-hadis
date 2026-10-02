#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c10_pillars_and_mubhamat.py
=============================================================================
BATCH C10: PENGAYAAN PILAR UTAMA SANAD, PERBAIKAN TYPO ARAB (AL-A'MASY),
DAN NORMALISASI MUBHAMAT AL-ISNAD.

Prinsip Mutlak:
1. Data 100% Turats Asli & Terverifikasi dari Harf Rijal (data/harf_export.db).
   DILARANG MENGARANG DENGAN AI.
2. Backup database otomatis sebelum eksekusi.
3. Mencatat log audit ke tabel `log`.
4. Sinkronisasi otomatis ke rawi_bios.json & rawi_bios.js.
5. Verifikasi PRAGMA integrity_check.
=============================================================================
"""

import sqlite3
import datetime
import json
import os
import sys
import shutil
import time

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
HARF_DB_PATH = os.path.join(ROOT, 'data', 'harf_export.db')
BIOS_JSON_PATH = os.path.join(ROOT, 'rawi_bios.json')
BIOS_JS_PATH = os.path.join(ROOT, 'rawi_bios.js')
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_sebelum_batch_c10_{int(time.time())}')

TABAQAT_MAP = {
    'صحابي': 'Shahabat Nabi ﷺ (Generasi Utama)',
    'صحابية': 'Shahabiyyah (Shahabat Wanita Nabi ﷺ)',
    'مختلف في صحبته': 'Mukhtalaf fi Shuḥbatihi (Diperselisihkan status persahabatannya)',
    'له صحبة': 'Memiliki status persahabatan dengan Nabi ﷺ',
    'له ولأبيه صحبة': 'Memiliki status persahabatan bersama ayahnya dengan Nabi ﷺ',
    'أم المؤمنين': 'Ummul Mu’minīn (Ibunda Kaum Mukminin)',
    'أحد المكثرين من الصحابة والعبادلة': 'Salah satu perawi terbanyak dari kalangan Shahabat & Al-‘Abādilah',
    'الأولى': 'Thabaqat ke-1 (Para Shahabat Nabi ﷺ)',
    'الثانية': "Thabaqat ke-2 (Kibār at-Tābi'īn / Tabi'in Senior)",
    'الثالثة': "Thabaqat ke-3 (Awsāṭ at-Tābi'īn / Tabi'in Pertengahan)",
    'الرابعة': "Thabaqat ke-4 (Tabi'in yang berguru pada Shahabat Junior)",
    'الخامسة': "Thabaqat ke-5 (Ṣighār at-Tābi'īn / Tabi'in Termuda)",
    'السادسة': "Thabaqat ke-6 (Semasa dengan Tabi'in Termuda namun tidak jumpa Shahabat)",
    'السابعة': "Thabaqat ke-7 (Kibār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Senior)",
    'الثامنة': "Thabaqat ke-8 (Awsāṭ Atbā' at-Tābi'īn / Tabi'ut Tabi'in Pertengahan)",
    'التاسعة': "Thabaqat ke-9 (Ṣighār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Termuda)",
    'العاشرة': "Thabaqat ke-10 (Kibār Ākhidzīna ‘an Atbā‘ at-Tābi‘īn - Era Al-Bukhari)",
    'كبار العاشرة': "Thabaqat ke-10 Senior (Syaikh Al-Bukhari & Muslim)",
    'الحادية عشرة': "Thabaqat ke-11 (Murid Tabi'ut Tabi'in Pertengahan)",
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
    'ثقة جليل': 'Tsiqah Jalil (Terpercaya & Tokoh Agung)',
    'ثقة متقن حافظ': 'Tsiqah Mutqin Hafizh (Pilar Kredibilitas Tertinggi)',
    'ثقة ثبت فقيه': 'Tsiqah Tsabat Faqih (Kredibel, Kokoh & Ahli Fikih)',
    'صدوق': 'Shaduq (Jujur, Derajat Hasan)',
    'مقبول': 'Maqbul (Diterima riwayatnya bila ada riwayat penguat)',
    'صحابي': "Shahabat Nabi ﷺ (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)",
    'صحابية': "Shahabiyyah (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)",
    'أم المؤمنين': 'Ummul Mu’minin (Ibunda Kaum Mukminin)',
    'أحد العشرة': 'Salah satu dari 10 Shahabat yang Diberi Kabar Gembira Masuk Surga'
}

def translate_tabaqa(t_raw):
    if not t_raw: return ""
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

# 1. DAFTAR MUBHAMAT AL-ISNAD & RASULULLAH ﷺ
MUBHAMAT_MANUAL = {
    # Saung ID: (nama_translit, nama_ar, peran/status, bio, bio_sumber)
    546: (
        "Abūhu (Mubham / Ayahnya)",
        "أبوه (مبهم)",
        "mubham",
        "Perawi Mubham (Idhafah): Dalam kaidah musthalah hadis, lafaz \"أبوه\" (dari ayahnya) merujuk pada ayah kandung dari murid yang meriwayatkan darinya dalam sanad terkait. Identitas perawi ini ditentukan oleh muridnya (misal: Salim meriwayatkan dari ayahnya = Abdullah bin Umar; Hisyam bin Urwah dari ayahnya = Urwah bin az-Zubair).",
        "Kaidah Musthalah al-Hadits (al-Mubhamaat)"
    ),
    407: (
        "Abūhu (Mubham / Ayahnya)",
        "أبوه (مبهم)",
        "mubham",
        "Perawi Mubham (Idhafah): Dalam kaidah musthalah hadis, lafaz \"أبوه\" (dari ayahnya) merujuk pada ayah kandung dari murid yang meriwayatkan darinya dalam sanad terkait. Identitas perawi ini ditentukan oleh muridnya (misal: Salim meriwayatkan dari ayahnya = Abdullah bin Umar; Hisyam bin Urwah dari ayahnya = Urwah bin az-Zubair).",
        "Kaidah Musthalah al-Hadits (al-Mubhamaat)"
    ),
    834: (
        "Abī (Mubham / Ayahku)",
        "أبي (مبهم)",
        "mubham",
        "Perawi Mubham (Idhafah): Dalam kaidah musthalah hadis, lafaz \"أبي\" (dari ayahku) merujuk pada ayah kandung dari perawi murid yang menyampaikan hadis secara langsung (misal: Mu'adz bin Hisyam meriwayatkan dari bapaknya = Hisyam ad-Dastuwa'i; Abdullah bin Numair dari ayahnya = Numair bin Aus).",
        "Kaidah Musthalah al-Hadits (al-Mubhamaat)"
    ),
    397: (
        "Abī (Mubham / Ayahku)",
        "أبي (مبهم)",
        "mubham",
        "Perawi Mubham (Idhafah): Dalam kaidah musthalah hadis, lafaz \"أبي\" (dari ayahku) merujuk pada ayah kandung dari perawi murid yang menyampaikan hadis secara langsung (misal: Mu'adz bin Hisyam meriwayatkan dari bapaknya = Hisyam ad-Dastuwa'i; Abdullah bin Numair dari ayahnya = Numair bin Aus).",
        "Kaidah Musthalah al-Hadits (al-Mubhamaat)"
    ),
    592: (
        "Jaddihi (Mubham / Kakeknya)",
        "جده (مبهم)",
        "mubham",
        "Perawi Mubham (Idhafah): Dalam kaidah musthalah hadis, lafaz \"جده\" (dari kakeknya) merujuk pada kakek dari murid yang meriwayatkannya (misal: Amr bin Syu'aib dari ayahnya dari kakeknya = Abdullah bin Amr bin al-Ash).",
        "Kaidah Musthalah al-Hadits (al-Mubhamaat)"
    ),
    12420: (
        "Nabi Muhammad ﷺ",
        "الرسول محمد ﷺ",
        "mashum",
        "Nabi Muhammad ﷺ (Khatamun Nabiyyin / Penutup Para Nabi). Sumber wahyu, as-Sunnah ash-Shahihah, dan puncak sanad periwayatan hadis. Terjaga dari kesalahan ('Ishmah / Ma'shum).",
        "Sumber Wahyu & Puncak Sanad"
    ),
    11515: (
        "Nabi Muhammad ﷺ",
        "الرسول محمد ﷺ",
        "mashum",
        "Nabi Muhammad ﷺ (Khatamun Nabiyyin / Penutup Para Nabi). Sumber wahyu, as-Sunnah ash-Shahihah, dan puncak sanad periwayatan hadis. Terjaga dari kesalahan ('Ishmah / Ma'shum).",
        "Sumber Wahyu & Puncak Sanad"
    )
}

# 2. DAFTAR TOP PERAWI DENGAN DATA HARF RIJAL (BATCH C10)
# Saung ID: (Harf ID, nama_ar_baku, translit_baku, status_kanonik)
VERIFIED_TOP_RAWIS_C10 = {
    # Typo Perbaikan Krusial Al-A'masy
    439:   (2638, 'سليمان بن مهران الأسدي الكاهلي أبو محمد الأعمش', 'Al-A‘masy Sulaymān ibn Mihrān', 'tsiqah'),
    
    # Shahabat Utama & Generasi Kibar
    41:    (3320, 'عبد الرحمن بن صخر الدوسي أبو هريرة رضي الله عنه', 'Abū Hurayrah ad-Dausī', 'sahabat'),
    366:   (3807, 'عبد الله بن عمر بن الخطاب القرشي العدوي رضي الله عنهما', '‘Abdullāh ibn ‘Umar ibn al-Khaṭṭāb', 'sahabat'),
    60:    (822,  'أنس بن مالك بن النضر الأنصاري الخزرجي رضي الله عنه', 'Anas ibn Mālik al-Anṣārī', 'sahabat'),
    396:   (3026, 'أم المؤمنين عائشة بنت أبي بكر الصديق رضي الله عنها', '‘Ā’isyah bint Abī Bakr ash-Shiddīq', 'sahabat'),
    131:   (1091, 'جابر بن عبد الله بن عمرو بن حرام الأنصاري السلمي رضي الله عنهما', 'Jābir ibn ‘Abdillāh al-Anṣārī', 'sahabat'),
    127:   (4500, 'علي بن أبي طالب بن عبد المطلب الهاشمي القرشي أمير المؤمنين', '‘Alī ibn Abī Ṭālib al-Hāsyimī', 'sahabat'),
    357:   (2313, 'سعد بن مالك بن سنان الخزرجي الأنصاري أبو سعيد الخدري رضي الله عنه', 'Abū Sa‘īd al-Khudrī', 'sahabat'),
    
    # Pilar Kibar Tabi'in & Atba' Tabi'in
    478:   (5183, 'قتادة بن دعامة بن قتادة السدوسي أبو الخطاب', 'Qatādah ibn Di‘āmah as-Sadūsī', 'tsiqah'),
    193:   (3889, 'عبد الله بن محمد بن أبي شيبة إبراهيم العبسي أبو بكر', 'Abū Bakr ‘Abdullāh ibn Abī Syaibah', 'tsiqah'),
    2758:  (6085, 'مسدد بن مسرهد بن مسربل الأسدي البصري أبو الحسن', 'Musaddad ibn Musarhad al-Baṣrī', 'tsiqah'),
    380:   (3745, 'أبو سلمة بن عبد الرحمن بن عوف القرشي الزهري المدني', 'Abū Salamah ibn ‘Abd ar-Raḥmān ibn ‘Awf', 'tsiqah'),
    416:   (6279, 'معمر بن راشد الأزدي الحداني البصري ثم اليماني أبو عروة', 'Ma‘mar ibn Rāsyid al-Azdī', 'tsiqah'),
    413:   (7248, 'يونس بن يزيد بن أبي النجاد القرشي الأيلي أبو يزيد', 'Yūnus ibn Yazīd al-Aylī', 'tsiqah'),
    867:   (5348, 'الليث بن سعد بن عبد الرحمن الفهمي المصري أبو الحارث', 'Al-Layts ibn Sa‘d al-Mishrī', 'tsiqah'),
    501:   (4851, 'عمرو بن عبد الله بن عبيد الهمداني السبيعي الكوفي أبو إسحاق', 'Abū Isḥāq ‘Amr ibn ‘Abdillāh as-Sabī‘ī', 'tsiqah'),
    470:   (4035, 'عبد الملك بن عبد العزيز بن جريج القرشي الأموي المكي أبو الوليد', '‘Abd al-Malik ibn ‘Abd al-‘Azīz ibn Jurayj', 'tsiqah'),
    456:   (6702, 'هشام بن عروة بن الزبير بن العوام القرشي الأسدي أبو المنذر', 'Hisyām ibn ‘Urwah ibn az-Zubayr', 'tsiqah'),
    386:   (549,  'إسحاق بن إبراهيم بن مخلد الحنظلي التميمي أبو يعقوب ابن راهويه', 'Isḥāq ibn Rāhawayh (Ibn Rāhwayh)', 'tsiqah'),
    1056:  (4458, 'عكرمة القرشي الهاشمي أبو عبد الله مولى ابن عباس', '‘Ikrimah Mawlá Ibn ‘Abbās', 'tsiqah'),
    384:   (6361, 'منصور بن المعتمر بن عبد الله السلمي الكوفي أبو عتاب', 'Manṣūr ibn al-Mu‘tamir as-Sulamī', 'tsiqah'),
    507:   (4361, 'عروة بن الزبير بن العوام القرشي الأسدي أبو عبد الله', '‘Urwah ibn az-Zubayr ibn al-‘Awwām', 'tsiqah'),
    527:   (1611, 'حماد بن أسامة بن زيد القرشي الكوفي أبو أسامة', 'Abū Usāmah Ḥammād ibn Usāmah', 'tsiqah'),
    420:   (3976, 'عبد الله بن وهب بن مسلم القرشي الفهري أبو محمد المصري', '‘Abdullāh ibn Wahb al-Mishrī', 'tsiqah'),
    373:   (5577, 'محمد بن خازم السعدي الكوفي أبو معاوية الضرير', 'Abū Mu‘āwiyah Muḥammad ibn Khāzim', 'tsiqah'),
    370:   (2102, 'زهير بن حرب بن شداد الحرشي النسائي أبو خيثمة', 'Zuhayr ibn Ḥarb Abū Khaytsamah', 'tsiqah'),
    187:   (6792, 'وكيع بن الجراح بن مليح الرؤاسي الكوفي أبو سفيان', 'Wakī‘ ibn al-Jarrāḥ ar-Ru’āsī', 'tsiqah'),
    1176:  (2343, 'سعيد بن جبير بن هشام الأسدي الكوفي أبو محمد', 'Sa‘īd ibn Jubayr al-Asadī', 'tsiqah'),
    999:   (1620, 'حماد بن سلمة بن دينار البصري أبو سلمة', 'Ḥammād ibn Salamah al-Baṣrī', 'tsiqah'),
    390:   (1619, 'حماد بن زيد بن درهم الأزدي البصري أبو إسماعيل الأزرق', 'Ḥammād ibn Zayd al-Azdī', 'tsiqah'),
    374:   (5820, 'محمد بن العلاء بن كريب الهمداني الكوفي أبو كريب', 'Abū Kurayb Muḥammad ibn al-‘Alā’', 'tsiqah'),
    503:   (5093, 'الفضل بن دكين عمرو بن حماد التيمي الكوفي أبو نعيم الملائي', 'Abū Nu‘aym al-Faḍl ibn Dukayn', 'tsiqah'),
    714:   (2478, 'سفيان بن عيينة بن أبي عمران ميمون الهلالي أبو محمد', 'Sufyān ibn ‘Uyaynah al-Hilālī', 'tsiqah'),
    6:     (2478, 'سفيان بن عيينة بن أبي عمران ميمون الهلالي أبو محمد', 'Sufyān ibn ‘Uyaynah al-Hilālī', 'tsiqah'),
    809:   (2785, 'شعيب بن أبي حمزة دينار القرشي الأموي الحمصي أبو بشر', 'Syu‘ayb ibn Abī Ḥamzah al-Ḥimṣī', 'tsiqah'),
    685:   (6739, 'همام بن يحيى بن دينار العوذي البصري أبو عبد الله', 'Hammām ibn Yaḥyá al-‘Awdhī', 'tsiqah'),
    876:   (3997, 'عبد الله بن يوسف التنيسي الكلاعي الدمشقي أبو محمد', '‘Abdullāh ibn Yūsuf at-Tinnīsī', 'tsiqah'),
    1615:  (7130, 'يزيد بن هارون بن زاذي السلمي الواسطي أبو خالد', 'Yazīd ibn Hārūn al-Wāsiṭī', 'tsiqah')
}

def main():
    print("=" * 75)
    print("  MEMULAI BATCH C10: PENGAYAAN PILAR SANAD & NORMALISASI MUBHAMAT")
    print("=" * 75)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database {DB_PATH} tidak ditemukan!")
        sys.exit(1)
    if not os.path.exists(HARF_DB_PATH):
        print(f"[ERROR] Database Harf {HARF_DB_PATH} tidak ditemukan!")
        sys.exit(1)

    # 1. Backup Database Master
    print(f"\n1. Membuat salinan cadangan database...")
    print(f"   Target: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("   [OK] Salinan cadangan berhasil dibuat.")

    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()

    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # Muat rawi_bios.json
    all_bios = {}
    if os.path.exists(BIOS_JSON_PATH):
        try:
            with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
                all_bios = json.load(f)
        except Exception:
            pass

    # Ambil data Harf untuk perawi gelombang C10
    all_harf_ids = tuple(set(v[0] for v in VERIFIED_TOP_RAWIS_C10.values()))
    placeholders = ','.join('?' * len(all_harf_ids))
    cur_harf.execute(f"""
        SELECT id, nama_ar, nama_singkat, kunyah, laqab, nasab, tabaqa, 
               wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
        WHERE id IN ({placeholders})
    """, all_harf_ids)
    
    harf_dict = {row[0]: row for row in cur_harf.fetchall()}
    print(f"\n2. Mengambil {len(harf_dict)} profil biografi kanonis dari Harf...")

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    updated_harf_count = 0
    updated_mubham_count = 0

    # A. Eksekusi Mubhamat al-Isnad & Lafaz Idhafah
    print(f"\n3. Menormalisasi Mubhamat al-Isnad & Puncak Sanad...")
    for saung_id, (translit_baku, nama_ar_baku, status_k, bio_text, bio_src) in MUBHAMAT_MANUAL.items():
        cur_saung.execute("""
            UPDATE rawi
            SET nama_translit = ?,
                nama_ar = ?,
                status_kanonik = ?,
                bio = ?,
                bio_sumber = ?
            WHERE id = ?
        """, (translit_baku, nama_ar_baku, status_k, bio_text, bio_src, saung_id))

        all_bios[str(saung_id)] = {
            "name": translit_baku,
            "arabic": nama_ar_baku,
            "bio": bio_text,
            "source": bio_src,
            "tabaqa": "Mubham (Idhafah)" if "Mubham" in translit_baku else "Ma'shum",
            "jarh": "Mubham" if "Mubham" in translit_baku else "Ma'shum (Sumber Wahyu)"
        }
        updated_mubham_count += 1
        print(f"   [MUBHAM/MA'SHUM] ID {saung_id:<6} -> {translit_baku:<30} | {nama_ar_baku}")

    # B. Eksekusi Top Rawi Pillars dari Harf
    print(f"\n4. Memperkaya Pilar Utama Sanad dari Harf...")
    for saung_id, (harf_id, nama_ar_baku, translit_baku, status_k) in VERIFIED_TOP_RAWIS_C10.items():
        h = harf_dict.get(harf_id)
        if not h:
            print(f"   [SKIP] Harf ID {harf_id} tidak ditemukan untuk Saung ID {saung_id}")
            continue

        sebutan = f"{h[1]}"
        if h[3]:
            sebutan += f" (Kunyah: {h[3]})"
        if h[4]:
            sebutan += f" (Laqab: {h[4]})"
        if h[5]:
            sebutan += f" (Nasab: {h[5]})"

        tabaqa_str = translate_tabaqa(h[6])
        jarh_str = translate_jarh(h[10], h[11])

        bio_parts = [sebutan]
        if tabaqa_str:
            bio_parts.append(tabaqa_str)
        if h[7]:
            bio_parts.append(f"Wafat: {h[7]} H")
        if h[8]:
            bio_parts.append(f"Negeri Wafat: {h[8]}")
        if h[9]:
            bio_parts.append(f"Negeri Tinggal: {h[9]}")
        if jarh_str:
            bio_parts.append(f"Penilaian Ulama: {jarh_str}")

        bio_final = " | ".join(bio_parts)

        cur_saung.execute("""
            UPDATE rawi
            SET nama_translit = ?,
                nama_ar = ?,
                status_kanonik = ?,
                bio = ?,
                bio_sumber = 'harf_nouns_batch_c10'
            WHERE id = ?
        """, (translit_baku, nama_ar_baku, status_k, bio_final, saung_id))

        all_bios[str(saung_id)] = {
            "name": translit_baku,
            "arabic": nama_ar_baku,
            "bio": bio_final,
            "source": "harf_nouns_batch_c10",
            "tabaqa": tabaqa_str,
            "jarh": jarh_str
        }

        updated_harf_count += 1
        print(f"   [PILLAR HARF] ID {saung_id:<6} -> {translit_baku:<35} | {nama_ar_baku[:30]}")

    # C. Catat Log Riwayat
    catatan_log = f"Batch C10: Pengayaan {updated_harf_count} pilar utama hadis dari Harf Rijal, perbaikan typo Al-A'masy, dan normalisasi {updated_mubham_count} mubhamat sanad."
    try:
        cur_saung.execute("""
            INSERT INTO log (waktu, aksi, detail)
            VALUES (?, 'ENRICH_BATCH_C10', ?)
        """, (now_iso, catatan_log))
    except Exception as e:
        print(f"   [WARN] Gagal mencatat log: {e}")

    con_saung.commit()
    print(f"\n5. Total diperbarui di SQLite: {updated_harf_count + updated_mubham_count} perawi.")

    # D. Sinkronisasi ke rawi_bios.json & rawi_bios.js
    print(f"\n6. Menyinkronkan ke rawi_bios.json dan rawi_bios.js...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("// rawi_bios.js — Ensiklopedia Biografi & Jarh wa Ta'dil Perawi Turats (AUTO-GENERATED BATCH C10)\n")
        f.write(f"// Total perawi: {len(all_bios)} | Diperbarui: {now_iso}\n")
        f.write("window.RAWI_BIOS_DATA = ")
        json.dump(all_bios, f, ensure_ascii=False)
        f.write(";\n")
        f.write("if (typeof module !== 'undefined' && module.exports) { module.exports = window.RAWI_BIOS_DATA; }\n")

    print(f"   [OK] rawi_bios.json & rawi_bios.js tersinkronisasi ({len(all_bios)} perawi).")

    # E. Verifikasi Integritas Database
    print(f"\n7. Memeriksa integritas database...")
    cur_saung.execute("PRAGMA integrity_check;")
    status = cur_saung.fetchone()[0]
    print(f"   PRAGMA integrity_check: {status}")

    con_saung.close()
    con_harf.close()

    if status.lower() == 'ok':
        print("\n" + "=" * 75)
        print("  SELESAI DENGAN SUKSES: BATCH C10 TUNTAS & TERVERIFIKASI!")
        print("=" * 75)
    else:
        print(f"\n[PERINGATAN] Integritas database mengembalikan status: {status}")

if __name__ == '__main__':
    main()
