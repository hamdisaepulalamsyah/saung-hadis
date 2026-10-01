#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/apply_sanitasi_mubhamat.py
Menerapkan sanitasi untuk 115 perawi pseudo-Arab, fonetik Jawi, dan mubhamat ke data/saung_master.db.
"""

import sqlite3
import datetime
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

MAPPING_B1 = {
    # Latin in nama_ar fixes
    418: ('نافع مولى ابن عمر', "Nāfi‘ Mawlá Ibn ‘Umar"),
    1241: ('الوليد بن مسلم', 'al-Walīd ibn Muslim'),
    1907: ('إسرائيل بن يونس', 'Isrā’īl ibn Yūnus'),
    2607: ('سهيل بن أبي صالح', 'Suhayl ibn Abī Ṣāliḥ'),
    4445: ('رجل ثقة', 'Rajul Thiqah (Mubham)'),
    4890: ('علي بن أبي طالب', '‘Alī ibn Abī Ṭālib'),
    8802: ('حدثني رجل', 'Ḥaddathanī Rajul (Mubham)'),
    9846: ('إسماعيل بن موسى الفزاري ابن ابنة السدي', 'Ismā‘īl ibn Mūsá al-Fazārī'),
    9919: ('بشر بن آدم ابن ابنة أزهر السمان', 'Bishr ibn Ādam'),
    9999: ('بشر بن آدم ابن ابنة أزهر السمان', 'Bishr ibn Ādam'),
    
    # Mubhamat & Fonetik Jawi fixes
    587: ('رجل', 'Rajul (Mubham)'),
    949: ('رجل', 'Rajul (Mubham)'),
    1300: ('رجل من بني أسلم', 'Rajul min Banī Aslam'),
    1820: ('رجل من الصحابة', 'Rajul min al-Ṣaḥābah'),
    1897: ('امرأة', 'Imra’ah (Mubhamah)'),
    1979: ('رجل', 'Rajul (Mubham)'),
    2485: ('رجل من الصحابة', 'Rajul min al-Ṣaḥābah'),
    2582: ('رجل', 'Rajul (Mubham)'),
    2826: ('رجل من الصحابة', 'Rajul min al-Ṣaḥābah'),
    2905: ('أصحابنا', 'Aṣḥābunā (Mubham)'),
    2933: ('شيخ من قشير', 'Syaykh min Qushayr'),
    3163: ('رجلان', 'Rajulān (Mubham)'),
    3406: ('امرأة', 'Imra’ah (Mubhamah)'),
    3893: ('رجل من بني غفار', 'Rajul min Banī Ghifār'),
    4107: ('عبيد بن فيروز مولى بني شيبان', '‘Ubayd ibn Fayrūz Mawlá Banī Syaybān'),
    4108: ('سليمان بن عبد الرحمن مولى بني أسد', 'Sulaymān ibn ‘Abd al-Raḥmān Mawlá Banī Asad'),
    4141: ('أبو عبيد مولى ابن عوف', 'Abū ‘Ubayd Mawlá Ibn ‘Awf'),
    4185: ('رجل من الصحابة', 'Rajul min al-Ṣaḥābah'),
    4265: ('رجال من الصحابة', 'Rijāl min al-Ṣaḥābah'),
    4341: ('رجل من بني ثعلبة بن يربوع', 'Rajul min Banī Tha‘labah'),
    4343: ('رجل من بني يربوع', 'Rajul min Banī Yarbū‘'),
    4731: ('رجل لا يكذب', 'Rajul Lā Yakdhib (Mubham)'),
    4775: ('رجل ثقة', 'Rajul Thiqah (Mubham)'),
    5343: ('أم عطية الأنصارية', 'Umm ‘Aṭiyyah al-Anṣāriyyah'),
    5848: ('رجل من الموالي', 'Rajul min al-Mawālī'),
    5849: ('رجل من قريش', 'Rajul min Quraysh'),
    5860: ('طلحة بن عبد الله التيمي', 'Ṭalḥah ibn ‘Abd Allāh al-Taymī'),
    6693: ('أخي', 'Akhī (Mubham)'),
    6820: ('رجل', 'Rajul (Mubham)'),
    6890: ('رجل من الأنصار', 'Rajul min al-Anṣār'),
    6892: ('رجل من الأنصار', 'Rajul min al-Anṣār'),
    6966: ('سعيد بن فلان', 'Sa‘īd ibn Fulān'),
    7032: ('مولى أنس', 'Mawlá Anas'),
    7110: ('رجال من الصحابة', 'Rijāl min al-Ṣaḥābah'),
    7226: ('فلان', 'Fulān (Mubham)'),
    7268: ('رجل غير مسمى', 'Rajul Ghayr Musammá'),
    7462: ('رجل من بني غفار', 'Rajul min Banī Ghifār'),
    7504: ('رجل من بني عامر', 'Rajul min Banī ‘Āmir'),
    7523: ('جارية هود بن عبد الرحمن بن عوف', 'Jāriyah Hūd ibn ‘Abd al-Raḥmān'),
    7524: ('جارية عبد الرحمن بن عوف', 'Jāriyah ‘Abd al-Raḥmān ibn ‘Awf'),
    7568: ('قوم', 'Qawm (Mubham)'),
    7758: ('موسى بن فلان بن أنس', 'Mūsá ibn Fulān ibn Anas'),
    7789: ('رجل من أهل قباء', 'Rajul min Ahl Qubā’'),
    7994: ('مولاه', 'Mawlāhu (Mubham)'),
    8325: ('قوم من أهل حمص', 'Qawm min Ahl Ḥimṣ'),
    8326: ('رجل من أصحاب معاذ', 'Rajul min Aṣḥāb Mu‘ādh'),
    8374: ('حدثني رجل', 'Ḥaddathanī Rajul (Mubham)'),
    8525: ('من سمع', 'Man Sami‘a (Mubham)'),
    8653: ('رجل', 'Rajul (Mubham)'),
    8846: ('رجل من أصحابنا', 'Rajul min Aṣḥābinā'),
    8941: ('عبد الرحمن بن يزيد الأنصاري', '‘Abd al-Raḥmān ibn Yazīd al-Anṣārī'),
    8949: ('رجل من أهل مصر', 'Rajul min Ahl Miṣr'),
    9064: ('رجل من أهل المدينة', 'Rajul min Ahl al-Madīnah'),
    9251: ('رجل من قومه', 'Rajul min Qawmihi'),
    9283: ('مولى عمرو بن العاص', 'Mawlá ‘Amr ibn al-‘Āṣ'),
    9305: ('مولى أسماء', 'Mawlá Asmā’'),
    9433: ('رجل غير مسمى', 'Rajul Ghayr Musammá'),
    9437: ('بعض أصحابه', 'Ba‘ḍ Aṣḥābihi'),
    9492: ('هشام بن عروة', 'Hishām ibn ‘Urwah'),
    9511: ('رجال من الأنصار', 'Rijāl min al-Anṣār'),
    9512: ('رجل من كنانة', 'Rajul min Kinānah'),
    9513: ('رجل من ثقيف', 'Rajul min Thaqīf'),
    9531: ('شيخ', 'Syaykh (Mubham)'),
    9536: ('شيخ من أهل المدينة', 'Syaykh min Ahl al-Madīnah'),
    9545: ('رجل من بني ربيعة', 'Rajul min Banī Rabī‘ah'),
    9584: ('أعرابي', 'A‘rābī (Mubham)'),
    9608: ('زياد مولى ابن عياش', 'Ziyād Mawlá Ibn ‘Ayyāsh'),
    9611: ('صالح مولى التوأمة', 'Ṣāliḥ Mawlá al-Taw’amah'),
    9623: ('أبو عبيد مولى ابن أزهر', 'Abū ‘Ubayd Mawlá Ibn Azhar'),
    9674: ('مولى أبي سعيد', 'Mawlá Abī Sa‘īd'),
    9688: ('عمرو بن أبي عمرو مولى المطلب', '‘Amr ibn Abī ‘Amr Mawlá al-Muṭṭalib'),
    9697: ('رجل من بني سليم', 'Rajul min Banī Sulaym'),
    9720: ('مولى أبي بكر', 'Mawlá Abī Bakr'),
    9799: ('عمار مولى بني هاشم', '‘Ammār Mawlá Banī Hāshim'),
    9811: ('مولى ربعي', 'Mawlá Rib‘ī'),
    9831: ('شيخ من بني زهرة', 'Syaykh min Banī Zuhrah'),
    9882: ('زيد بن الحسن الأنماطي', 'Zayd ibn al-Ḥasan al-Anmāṭī'),
    9896: ('هلال مولى ربعي', 'Hilāl Mawlá Rib‘ī'),
    9938: ('صبيح مولى أم سلمة', 'Ṣubayḥ Mawlá Umm Salamah'),
    9978: ('غلامي', 'Ghulāmī (Mubham)'),
    9988: ('ميناء مولى عبد الرحمن بن عوف', 'Mīnā’ Mawlá ‘Abd al-Raḥmān ibn ‘Awf'),
    10051: ('عبد الله بن عبد الرحمن الدارمي', '‘Abd Allāh ibn ‘Abd al-Raḥmān al-Dārimī'),
    10053: ('تميم الداري', 'Tamīm al-Dārī'),
    10139: ('أحمد بن سعيد بن صخر الدارمي', 'Aḥmad ibn Sa‘īd ibn Ṣakhr al-Dārimī'),
    10207: ('عبد الله بن عبد الرحمن الدارمي', '‘Abd Allāh ibn ‘Abd al-Raḥmān al-Dārimī'),
    10228: ('أبو كامل الجحدري', 'Abū Kāmil al-Jaḥdarī'),
    10335: ('أحمد الدارمي', 'Aḥmad al-Dārimī'),
    10336: ('عبد الله بن رافع مولى أم سلمة', '‘Abd Allāh ibn Rāfi‘ Mawlá Umm Salamah'),
    10340: ('أحمد بن سعيد الدارمي', 'Aḥmad ibn Sa‘īd al-Dārimī'),
    10360: ('الحسن بن سعد مولى الحسن بن علي', 'al-Ḥasan ibn Sa‘d Mawlá al-Ḥasan'),
    10379: ('أبو كامل فضيل بن حسين الجحدري', 'Abū Kāmil Fuḍayl ibn Ḥusayn al-Jaḥdarī'),
    10396: ('أحمد بن سعيد بن صخر الدارمي', 'Aḥmad ibn Sa‘īd ibn Ṣakhr al-Dārimī'),
    10400: ('معاذ بن هشام الدستوائي', 'Mu‘ādh ibn Hishām al-Dastawā’ī'),
    10424: ('مولى لهم', 'Mawlá Lahum'),
    11343: ('أحمد بن سعيد بن صخر الدارمي', 'Aḥmad ibn Sa‘īd ibn Ṣakhr al-Dārimī'),
    11390: ('أبو كامل الجحدري', 'Abū Kāmil al-Jaḥdarī'),
    11419: ('أبو كامل الجحدري', 'Abū Kāmil al-Jaḥdarī'),
    11713: ('أخت', 'Ukht (Mubhamah)'),
    11714: ('أخت عمرة', 'Ukht ‘Amrah'),
    11770: ('أبو كامل فضيل بن حسين الجحدري', 'Abū Kāmil Fuḍayl ibn Ḥusayn al-Jaḥdarī'),
    11849: ('أبو كامل فضيل بن حسين الجحدري', 'Abū Kāmil Fuḍayl ibn Ḥusayn al-Jaḥdarī'),
    12334: ('عبد الله مولى أسماء بنت أبي بكر', '‘Abd Allāh Mawlá Asmā’'),
    12444: ('عامر بن سعد الداري', '‘Āmir ibn Sa‘d al-Dārī'),
    12503: ('أحمد بن سعيد بن صخر الدارمي', 'Aḥmad ibn Sa‘īd ibn Ṣakhr al-Dārimī'),
    12737: ('غير واحد من أصحابنا', 'Ghayr Wāḥid min Aṣḥābinā')
}

def main():
    print(f"Connecting to {DB_PATH}...")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # 1. Create backup table if not exists
    print("Creating backup table rawi_backup_b1...")
    cur.execute("CREATE TABLE IF NOT EXISTS rawi_backup_b1 AS SELECT * FROM rawi WHERE 1=0;")
    cur.execute("INSERT OR REPLACE INTO rawi_backup_b1 SELECT * FROM rawi WHERE id IN ({})".format(
        ','.join(str(k) for k in MAPPING_B1.keys())
    ))

    # 2. Update entries
    print(f"Applying sanitization to {len(MAPPING_B1)} entries...")
    updated_count = 0
    for rid, (new_ar, new_tr) in MAPPING_B1.items():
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
    """, (waktu_skrg, 'sanitasi_mubhamat_b1', f'Sanitasi {updated_count} perawi pseudo-Arab mubhamat ke nama Arab turats'))

    con.commit()
    print(f"✅ Successfully updated {updated_count} rawi entries in saung_master.db.")

    # 4. Verify updates
    print("\nVerifying sample updated entries:")
    sample_ids = [418, 587, 1241, 2905, 4107, 4108, 4141, 7032, 10051]
    for sid in sample_ids:
        row = cur.execute("SELECT id, nama_translit, nama_ar, data_status FROM rawi WHERE id=?", (sid,)).fetchone()
        print(f"  ID={row[0]}: Tr='{row[1]}', Ar='{row[2]}', Status='{row[3]}'")

    con.close()

if __name__ == '__main__':
    main()
