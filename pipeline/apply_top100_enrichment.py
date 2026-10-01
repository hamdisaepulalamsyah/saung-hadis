#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_top100_enrichment.py
Menerapkan pengayaan nama Arab untuk Top 100 rawi berfrekuensi tertinggi (3.614 sanad)
yang sebelumnya kosong ke data/saung_master.db.
"""

import sqlite3
import datetime
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

TOP_100_MAPPING = {
    13843: ('الزهري', 'al-Zuhrī'),
    13280: ('ابن شهاب الزهري', 'Ibn Syihāb al-Zuhrī'),
    12910: ('عائشة بنت أبي بكر', '‘Ā’isyah bint Abī Bakr'),
    13844: ('عبد الله بن عباس', '‘Abd Allāh ibn ‘Abbās'),
    16295: ('أبو بكر بن أبي شيبة', 'Abū Bakr ibn Abī Syaybah'),
    14151: ('إسرائيل بن يونس', 'Isrā’īl ibn Yūnus'),
    13007: ('أبو صالح السمان', 'Abū Ṣāliḥ al-Sammān'),
    17492: ('أبو بكر بن أبي شيبة', 'Abū Bakr ibn Abī Syaybah'),
    6165: ('عبد الله بن عمر', '‘Abd Allāh ibn ‘Umar'),
    13091: ('الحكم بن عتيبة', 'al-Ḥakam ibn ‘Utaybah'),
    13887: ('عبد الرحمن بن أبي ليلى', '‘Abd al-Raḥmān ibn Abī Laylá'),
    13002: ('عائشة بنت أبي بكر', '‘Ā’isyah bint Abī Bakr'),
    15366: ('الحسن بن موسى الأشيب', 'al-Ḥasan ibn Mūsá al-Ashyab'),
    14314: ('الوليد بن مسلم', 'al-Walīd ibn Muslim'),
    23890: ('جابر بن عبد الله', 'Jābir ibn ‘Abd Allāh'),
    23359: ('عائشة بنت أبي بكر', '‘Ā’isyah bint Abī Bakr'),
    25981: ('أبو هريرة', 'Abū Hurayrah'),
    13981: ('أحمد بن عمرو بن السرح', 'Aḥmad ibn ‘Amr ibn al-Sarḥ'),
    25643: ('عبد بن حميد', '‘Abd ibn Ḥumayd'),
    25279: ('عمر بن الخطاب', '‘Umar ibn al-Khaṭṭāb'),
    18025: ('عبد الله بن عباس', '‘Abd Allāh ibn ‘Abbās'),
    13145: ('هناد بن السري', 'Hannād ibn al-Sarī'),
    25985: ('عبد الله بن عباس', '‘Abd Allāh ibn ‘Abbās'),
    21449: ('علي بن إسحاق', '‘Alī ibn Isḥāq'),
    24636: ('حماد بن زيد', 'Ḥammād ibn Zayd'),
    24785: ('سعيد بن المغيرة', 'Sa‘īd ibn al-Mughīrah'),
    23089: ('عبد الصمد بن عبد الوارث', '‘Abd al-Ṣamad ibn ‘Abd al-Wārith'),
    21641: ('محمد بن جعفر غندر', 'Muḥammad ibn Ja‘far Ghundar'),
    13837: ('أحمد بن سعيد الهمداني', 'Aḥmad ibn Sa‘īd al-Hamdānī'),
    14292: ('عبد الله بن محمد النفيلي', '‘Abd Allāh ibn Muḥammad al-Nufaylī'),
    25982: ('أنس بن مالك', 'Anas ibn Mālik'),
    25073: ('عبد الله بن عمر', '‘Abd Allāh ibn ‘Umar'),
    24579: ('موسى بن خالد', 'Mūsá ibn Khālid'),
    24690: ('حماد بن سلمة', 'Ḥammād ibn Salamah'),
    19415: ('سالم بن عبد الله بن عمر', 'Sālim ibn ‘Abd Allāh ibn ‘Umar'),
    17072: ('زر بن حبيش', 'Zirr ibn Ḥubaysh'),
    14230: ('يوسف بن عبد الله بن salam' if False else 'يوسف بن عبد الله بن سلام', 'Yūsuf ibn ‘Abd Allāh ibn Salām'),
    14199: ('أبو سلمة بن عبد الرحمن', 'Abū Salamah ibn ‘Abd al-Raḥmān'),
    24497: ('سفيان بن عيينة', 'Sufyān ibn ‘Uyaynah'),
    23480: ('زيد بن خالد الجهني', 'Zayd ibn Khālid al-Juhanī'),
    23193: ('الربيع بن أنس', 'al-Rabī‘ ibn Anas'),
    19927: ('حبيب بن مسلمة', 'Ḥabīb ibn Maslamah'),
    12832: ('شيخ', 'Syaykh (Mubham)'),
    25025: ('عمرو بن دينار', '‘Amr ibn Dīnār'),
    23082: ('سلمة بن المحبق', 'Salamah ibn al-Muḥabbiq'),
    22298: ('عياض بن حمار', '‘Iyāḍ ibn Ḥimār'),
    21878: ('هلال بن يساف', 'Hilāl ibn Yasāf'),
    15725: ('أبو مرزوق', 'Abū Marzūq'),
    14975: ('عبيد الله بن عمر القواريري', '‘Ubayd Allāh ibn ‘Umar al-Qawārīrī'),
    25072: ('إبراهيم بن سعد', 'Ibrāhīm ibn Sa‘d'),
    22195: ('العرباض بن سارية', 'al-‘Irbāḍ ibn Sāriyah'),
    22059: ('عبد الرحمن بن أزهر', '‘Abd al-Raḥmān ibn Azhar'),
    15726: ('رويفع بن ثابت الأنصاري', 'Ruwayfi‘ ibn Thābit al-Anṣārī'),
    13406: ('أحمد بن إبراهيم', 'Aḥmad ibn Ibrāhīm'),
    22458: ('عبد الله بن الحارث بن جزء الزبيدي', '‘Abd Allāh ibn al-Ḥārith ibn Jaz’ al-Zubaydī'),
    22337: ('عامر بن شراحيل الشعبي', '‘Āmir ibn Syarāḥīl al-Sya‘bī'),
    22282: ('زياد بن جارية', 'Ziyād ibn Jāriyah'),
    22275: ('هاشم بن القاسم', 'Hāsyim ibn al-Qāsim'),
    22160: ('عتاب بن زياد', '‘Attāb ibn Ziyād'),
    22000: ('ضرار بن الأزور', 'Ḍirār ibn al-Azwar'),
    21966: ('أبو خيثمة زهير بن حرب', 'Abū Khaythamah Zuhayr ibn Ḥarb'),
    21560: ('روح بن عبادة', 'Rawḥ ibn ‘Ubādah'),
    20111: ('أبو زيد الأنصاري', 'Abū Zayd al-Anṣārī'),
    19678: ('الليث بن سعد', 'al-Layth ibn Sa‘d'),
    14996: ('حماد بن خالد الخياط', 'Ḥammād ibn Khālid'),
    14227: ('يحيى بن سعيد الأنصاري', 'Yaḥyá ibn Sa‘īd al-Anṣārī'),
    13869: ('أبو بدر شجاع بن الوليد', 'Abū Badr Syujā‘ ibn al-Walīd'),
    13775: ('عبد الوهاب بن نجدة الحوطي', '‘Abd al-Wahhāb ibn Najdah'),
    13231: ('شريح بن عبيد الحضرمي', 'Syurayḥ ibn ‘Ubayd'),
    25662: ('عباد بن منصور', '‘Abbād ibn Manṣūr'),
    25461: ('أبو الزبير المكي', 'Abū al-Zubayr al-Makkī'),
    25203: ('يحيى بن بسطام', 'Yaḥyá ibn Bisṭām'),
    24299: ('أم كلثوم بنت عقبة', 'Umm Kulthūm bint ‘Uqbah'),
    24048: ('أبو الجراح', 'Abū al-Jarrāḥ'),
    22548: ('عبد الله بن قيس', '‘Abd Allāh ibn Qays'),
    22361: ('خالد بن عمير', 'Khālid ibn ‘Umayr'),
    22317: ('عبد الله بن الحارث بن نوفل', '‘Abd Allāh ibn al-Ḥārith ibn Nawfal'),
    22142: ('شيم بن بيتان', 'Syaym ibn Baytān'),
    21999: ('يعقوب بن بحير', 'Ya‘qūb ibn Baḥīr'),
    18695: ('الهيثم بن جميل', 'al-Haytham ibn Jamīl'),
    18498: ('عبد الرحمن بن إبراهيم دحيم', '‘Abd al-Raḥmān ibn Ibrāhīm Duḥaym'),
    25969: ('أبو إسحاق الفزاري', 'Abū Isḥāq al-Fazārī'),
    25676: ('معاذ بن هشام الدستوائي', 'Mu‘ādh ibn Hishām al-Dastawā’ī'),
    25414: ('أبو حازم سلمة بن دينار', 'Abū Ḥāzim Salamah ibn Dīnār'),
    25396: ('أبو بكر الصديق', 'Abū Bakr al-Ṣiddīq'),
    24131: ('أم مبشر الأنصارية', 'Umm Mubasy-syir al-Anṣāriyyah'),
    24078: ('أم الفضل لبابة بنت الحارث', 'Umm al-Faḍl Lubābah bint al-Ḥārith'),
    23967: ('أبو بصرة الغفاري', 'Abū Baṣrah al-Ghifārī'),
    23676: ('جعفر بن عمرو بن أمية الضمري', 'Ja‘far ibn ‘Amr ibn Umayyah'),
    23548: ('أبو إسحاق السبيعي', 'Abū Isḥāq al-Sabī‘ī'),
    23494: ('زياد بن أبي زياد', 'Ziyād ibn Abī Ziyād'),
    23239: ('حميد بن هلال العدوي', 'Ḥumayd ibn Hilāl'),
    23154: ('يزيد بن عبد الله بن الشخير', 'Yazīd ibn ‘Abd Allāh ibn al-Syikhkhīr'),
    22809: ('خلف بن الوليد', 'Khalaf ibn al-Walīd'),
    22609: ('صفوان بن عبد الله بن صفوان', 'Ṣafwān ibn ‘Abd Allāh ibn Ṣafwān'),
    22553: ('الحكم بن عمرو الغفاري', 'al-Ḥakam ibn ‘Amr al-Ghifārī'),
    22500: ('داود بن عمرو الضبي', 'Dāwud ibn ‘Amr'),
    22432: ('عتبة بن عبد السلمي', '‘Utbah ibn ‘Abd al-Sulamī'),
    22140: ('الحارث بن يزيد الحضرمي', 'al-Ḥārith ibn Yazīd'),
    22121: ('عصام بن خالد الحمصي', '‘Iṣām ibn Khālid')
}

def main():
    print(f"Connecting to {DB_PATH}...")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # 1. Create backup table
    print("Creating backup table rawi_backup_top100...")
    cur.execute("CREATE TABLE IF NOT EXISTS rawi_backup_top100 AS SELECT * FROM rawi WHERE 1=0;")
    cur.execute("INSERT OR REPLACE INTO rawi_backup_top100 SELECT * FROM rawi WHERE id IN ({})".format(
        ','.join(str(k) for k in TOP_100_MAPPING.keys())
    ))

    # 2. Update entries
    print(f"Applying Arabic enrichment to {len(TOP_100_MAPPING)} top rawis...")
    updated_count = 0
    for rid, (new_ar, new_tr) in TOP_100_MAPPING.items():
        cur.execute("""
            UPDATE rawi
            SET nama_ar = ?, nama_translit = ?, data_status = 'terverifikasi'
            WHERE id = ?
        """, (new_ar, new_tr, rid))
        updated_count += cur.rowcount

    # 3. Log action
    waktu_skrg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur.execute("""
        INSERT INTO log (waktu, aksi, detail)
        VALUES (?, ?, ?)
    """, (waktu_skrg, 'enrich_top100_rawi_ar', f'Pengayaan nama Arab dan transliterasi baku untuk {updated_count} rawi kunci (mempengaruhi 3.614 sanad)'))

    con.commit()
    print(f"✅ Successfully updated {updated_count} top rawi entries in saung_master.db.")

    # 4. Verify updates
    print("\nVerifying sample updated entries:")
    sample_ids = [13843, 13280, 12910, 13844, 16295, 6165, 23890, 25981, 25279]
    for sid in sample_ids:
        row = cur.execute("SELECT id, nama_translit, nama_ar, data_status FROM rawi WHERE id=?", (sid,)).fetchone()
        print(f"  ID={row[0]}: Tr='{row[1]}', Ar='{row[2]}', Status='{row[3]}'")

    con.close()

if __name__ == '__main__':
    main()
