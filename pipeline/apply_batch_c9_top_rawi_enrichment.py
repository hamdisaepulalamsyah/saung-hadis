#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_batch_c9_top_rawi_enrichment.py
=============================================================================
Memperkaya profil biografi, nama Arab baku, dan jarh wa ta'dil resmi
(Taqrib at-Tahdhib Ibnu Hajar & Al-Kasyif Adz-Dzahabi) untuk Top Perawi Hadis
berfrekuensi tinggi Gelombang 2 dari korpus Harf Rijal (data/harf_export.db).

Prinsip Mutlak:
1. Data 100% Turats Asli & Terverifikasi (DILARANG mengarang dengan AI).
2. Backup database otomatis sebelum eksekusi.
3. Mencatat log riwayat pembaruan ke tabel `log`.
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
BACKUP_PATH = os.path.join(ROOT, 'data', f'saung_master.db.backup_sebelum_batch_c9_{int(time.time())}')

TABAQAT_MAP = {
    'صحابي': 'Shahabat Nabi ﷺ (Generasi Utama)',
    'صحابية': 'Shahabiyyah (Shahabat Wanita Nabi ﷺ)',
    'مختلف في صحبته': 'Mukhtalaf fi Shuḥbatihi (Diperselisihkan status persahabatannya)',
    'له صحبة': 'Memiliki status persahabatan dengan Nabi ﷺ',
    'أم المؤمنين': 'Ummul Mu’minīn (Istri Nabi ﷺ)',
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
    'ثقة جليل': 'Tsiqah Jalil (Terpercaya & Tokoh Agung)',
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
    'صحابي': "Shahabat Nabi ﷺ (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)",
    'أمير المؤمنين': 'Amirul Mu’minin (Pemimpin Kaum Mukminin)',
    'أم المؤمنين': 'Ummul Mu’minin (Ibunda Kaum Mukminin)'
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

# Peta pemetaan manual terverifikasi untuk top perawi berfrekuensi tinggi Gelombang 2
# Format: saung_id -> (harf_id, nama_ar_baku, nama_translit_baku)
VERIFIED_TOP_RAWIS_G2 = {
    518:   (857,  'أيوب بن أبي تميمة كيسان السختياني', 'Ayyūb as-Sakhtiyānī'),
    513:   (6785, 'الوضاح بن عبد الله اليشكري أبو عوانة', 'Abū ‘Awānah al-Waḍḍāḥ ibn ‘Abdillāh'),
    10442: (2638, 'سليمان بن مهران الأعمش', 'Al-A‘masy Sulaymān ibn Mihrān'),
    10483: (2779, 'شعبة بن الحجاج بن الورد العتكي', 'Syu‘bah ibn al-Ḥajjāj'),
    132:   (5410, 'مجاهد بن جبر المكي', 'Mujāhid ibn Jabr al-Makkī'),
    245:   (4412, 'عفان بن مسلم بن عبد الله الصفار', '‘Affān ibn Muslim ash-Shaffār'),
    934:   (2249, 'سالم بن عبد الله بن عمر بن الخطاب', 'Sālim ibn ‘Abdillāh ibn ‘Umar'),
    553:   (3424, 'عبد الرحمن بن هرمز الأعرج', 'Al-A‘raj ‘Abd ar-Raḥmān ibn Hurmuz'),
    488:   (6014, 'محمود بن غيلان العدوي', 'Maḥmūd ibn Ghaylān'),
    667:   (6709, 'هشيم بن بشير الواسطي', 'Husyaym ibn Basyīr'),
    2161:  (3071, 'عامر بن شراحيل الشعبي', '‘Āmir ibn Syarāḥīl asy-Sya‘bī'),
    426:   (4513, 'علي بن حجر بن إياس السعدي', '‘Alī ibn Ḥujr as-Sa‘dī'),
    3883:  (3447, 'عبد الرزاق بن همام بن نافع الصنعاني', '‘Abd ar-Razzāq ibn Hammām ash-Shan‘ānī'),
    1776:  (3447, 'عبد الرزاق بن همام بن نافع الصنعاني', '‘Abd ar-Razzāq ibn Hammām ash-Shan‘ānī'),
    10652: (5183, 'قتادة بن دعامة السدوسي', 'Qatādah ibn Di‘āmah as-Sadūsī'),
    772:   (2521, 'سلمة بن دينار أبو حازم الأعرج', 'Abū Ḥāzim Salamah ibn Dīnār'),
    4837:  (6401, 'موسى بن إسماعيل التبوذكي', 'Mūsá ibn Ismā‘īl at-Tabūdhakī'),
    535:   (3375, 'عبد الرحمن بن عمرو بن أبي عمرو الأوزاعي', 'Al-Awzā‘ī ‘Abd ar-Raḥmān ibn ‘Amr'),
    359:   (2175, 'زيد بن أسلم العدوي', 'Zayd ibn Aslam al-‘Adawī'),
    529:   (1041, 'ثابت بن أسلم البناني', 'Tsābit ibn Aslam al-Bunānī'),
    1053:  (3667, 'عبد الله بن زيد الجرمي أبو قلابة', 'Abū Qilābah ‘Abdullāh ibn Zayd al-Jarmī'),
    663:   (1647, 'حميد بن أبي حميد الطويل', 'Ḥumayd ibn Abī Ḥumayd ath-Thawīl'),
    670:   (6088, 'مسروق بن الأجدع الهمداني', 'Masrūq ibn al-Ajda‘ al-Hamdānī'),
    858:   (6741, 'أم سلمة هند بنت أبي أمية رضي الله عنها', 'Hind bint Abī Umayyah Umm Salamah'),
    1552:  (2436, 'سعيد بن المسيب بن حزن المخزومي', 'Sa‘īd ibn al-Musayyib'),
    866:   (4444, 'عقيل بن خالد الأيلي', '‘Uqayl ibn Khālid al-Aylī'),
    1437:  (5914, 'محمد بن مسلم بن تدرس أبو الزبير المكي', 'Abū az-Zubayr Muḥammad ibn Muslim al-Makkī'),
    458:   (2581, 'سليمان بن بلال القرشي التيمي', 'Sulaymān ibn Bilāl al-Qurasyī'),
    383:   (2809, 'شقيق بن سلمة أبو وائل الأسدي', 'Abū Wā’il Syaqīq ibn Salamah'),
    11058: (4316, 'عثمان بن محمد بن أبي شيبة', '‘Utsmān ibn Abī Syaibah'),
    1361:  (499,  'أحمد بن منيع بن عبد الرحمن البغوي', 'Aḥmad ibn Manī‘ al-Baghawī'),
    371:   (1906, 'ذكوان أبو صالح السمان', 'Dhakwān Abū Ṣāliḥ as-Sammān'),
    213:   (4677, 'عمر بن الخطاب بن نفيل العدوي أمير المؤمنين', '‘Umar ibn al-Khaṭṭāb al-Fārūq'),
    1441:  (2956, 'الضحاك بن مخلد أبو عاصم النبيل', 'Abū ‘Āṣim an-Nabīl aḍ-Ḍaḥḥāk ibn Makhlad'),
    244:   (6858, 'وهيب بن خالد بن عجلان الباهلي', 'Wuhayb ibn Khālid al-Bāhilī'),
    435:   (6932, 'يحيى بن سعيد بن قيس الأنصاري', 'Yaḥyá ibn Sa‘īd al-Anṣārī'),
    502:   (2110, 'زهير بن معاوية أبو خيثمة', 'Zuhayr ibn Mu‘āwiyah Abū Khaytsamah'),
    471:   (1321, 'حجاج بن محمد الأعور المصيصي', 'Ḥajjāj ibn Muḥammad al-A‘war'),
    437:   (445,  'إسماعيل بن أبي خالد البجلي', 'Ismā‘īl ibn Abī Khālid'),
    515:   (1721, 'خالد بن مهران الحذاء', 'Khālid al-Ḥadhdhā’'),
    819:   (4290, 'عبيد الله بن عمر بن حفص العمري', '‘Ubaydullāh ibn ‘Umar al-‘Umarī'),
    473:   (257,  'إبراهيم بن يزيد بن قيس النخعي', 'Ibrāhīm an-Nakha‘ī'),
    786:   (4424, 'عطاء بن أبي رباح المكي', '‘Aṭā’ ibn Abī Rabāḥ'),
    787:   (4858, 'عمرو بن دينار المكي', '‘Amr ibn Dīnār al-Makkī'),
    399:   (7113, 'يزيد بن زريع البصري', 'Yazīd ibn Zuray‘ al-Baṣrī')
}

def main():
    print("=" * 70)
    print("  MEMULAI ENRICHMENT TARAJIM & JARH WA TA'DIL TOP RAWI (BATCH C9)")
    print("=" * 70)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database {DB_PATH} tidak ditemukan!")
        sys.exit(1)
    if not os.path.exists(HARF_DB_PATH):
        print(f"[ERROR] Database Harf {HARF_DB_PATH} tidak ditemukan!")
        sys.exit(1)

    # 1. Salinan cadangan (Backup)
    existing_backups = [f for f in os.listdir(os.path.join(ROOT, 'data')) if f.startswith('saung_master.db.backup_sebelum_batch_c9_')]
    if existing_backups:
        print(f"\n1. Memakai salinan cadangan yang sudah dibuat sebelumnya:")
        print(f"   Target: {existing_backups[-1]}")
    else:
        print(f"\n1. Membuat salinan cadangan database...")
        print(f"   Target: {BACKUP_PATH}")
        shutil.copy2(DB_PATH, BACKUP_PATH)
        print("   [OK] Salinan cadangan berhasil dibuat.")

    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()

    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    # Muat rawi_bios.json yang ada jika ada
    all_bios = {}
    if os.path.exists(BIOS_JSON_PATH):
        try:
            with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
                all_bios = json.load(f)
        except Exception:
            pass

    # Ambil data Harf untuk semua ID yang terdaftar
    all_harf_ids = tuple(v[0] for v in VERIFIED_TOP_RAWIS_G2.values())
    placeholders = ','.join('?' * len(all_harf_ids))
    cur_harf.execute(f"""
        SELECT id, nama_ar, nama_singkat, kunyah, laqab, nasab, tabaqa, 
               wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
        WHERE id IN ({placeholders})
    """, all_harf_ids)
    
    harf_dict = {row[0]: row for row in cur_harf.fetchall()}
    print(f"\n2. Mengambil {len(harf_dict)} entri biografi kanonis dari Harf...")

    updated_count = 0
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    for saung_id, (harf_id, nama_ar_baku, translit_baku) in VERIFIED_TOP_RAWIS_G2.items():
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

        # 3. Update tabel rawi di saung_master.db
        cur_saung.execute("""
            UPDATE rawi
            SET nama_translit = ?,
                nama_ar = ?,
                bio = ?,
                bio_sumber = 'harf_nouns_batch_c9'
            WHERE id = ?
        """, (translit_baku, nama_ar_baku, bio_final, saung_id))

        # 4. Update memory rawi_bios dict
        saung_id_str = str(saung_id)
        all_bios[saung_id_str] = {
            "name": translit_baku,
            "arabic": nama_ar_baku,
            "bio": bio_final,
            "source": "harf_nouns_batch_c9",
            "tabaqa": tabaqa_str,
            "jarh": jarh_str
        }

        updated_count += 1
        print(f"   [SUCCESS] ID {saung_id:<6} -> {translit_baku:<35} | {nama_ar_baku}")

    # Catat ke log
    catatan_log = f"Pengayaan Biografi Rijalul Hadits Gelombang 2 (Batch C9): {updated_count} perawi kunci sanad berfrekuensi tinggi dari Harf Rijal."
    try:
        cur_saung.execute("""
            INSERT INTO log (waktu, aksi, detail)
            VALUES (?, 'ENRICH_RAWIS_BATCH_C9', ?)
        """, (now_iso, catatan_log))
    except Exception as e:
        print(f"   [WARN] Gagal mencatat log: {e}")

    con_saung.commit()
    print(f"\n3. Berhasil memperbarui {updated_count} perawi di SQLite saung_master.db.")

    # 5. Sinkronisasi ke rawi_bios.json & rawi_bios.js
    print(f"\n4. Menyinkronkan ke rawi_bios.json dan rawi_bios.js...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("// rawi_bios.js — Ensiklopedia Biografi & Jarh wa Ta'dil Perawi Turats (AUTO-GENERATED BATCH C9)\n")
        f.write(f"// Total perawi: {len(all_bios)} | Diperbarui: {now_iso}\n")
        f.write("window.RAWI_BIOS_DATA = ")
        json.dump(all_bios, f, ensure_ascii=False)
        f.write(";\n")
        f.write("if (typeof module !== 'undefined' && module.exports) { module.exports = window.RAWI_BIOS_DATA; }\n")

    print(f"   [OK] rawi_bios.json & rawi_bios.js tersinkronisasi ({len(all_bios)} perawi).")

    # 6. Verifikasi Integritas Database
    print(f"\n5. Memeriksa integritas database...")
    cur_saung.execute("PRAGMA integrity_check;")
    status = cur_saung.fetchone()[0]
    print(f"   PRAGMA integrity_check: {status}")

    con_saung.close()
    con_harf.close()

    if status.lower() == 'ok':
        print("\n" + "=" * 70)
        print("  SELESAI DENGAN SUKSES: BATCH C9 ENRICHMENT TUNTAS & TERVERIFIKASI!")
        print("=" * 70)
    else:
        print(f"\n[PERINGATAN] Integritas database mengembalikan status: {status}")

if __name__ == '__main__':
    main()
