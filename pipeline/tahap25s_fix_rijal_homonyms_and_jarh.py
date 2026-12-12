import json, glob, re
from collections import defaultdict

with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

jarh = {}
for p in sorted(glob.glob('chunks/jarh_*.json')):
    d = json.load(open(p, encoding='utf-8'))
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, dict) and str(k).isdigit():
                jarh[str(k)] = v

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', str(s or ''))
    s = s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
    return re.sub(r'\s+', ' ', s).strip()

def translate_hajar_short(hj):
    if not hj:
        return ''
    h = hj.strip()
    if 'أحد العشرة' in h or 'احد العشرة' in h:
        return 'Salah satu dari 10 Sahabat yang dijamin surga (Kulluhum ‘Udūl)'
    if 'صحابي' in h:
        return 'Ṣaḥābī (Sahabat Nabi ﷺ — Kulluhum ‘Udūl)'
    if 'ثقة متقن' in h or 'ثقة ثبت' in h or 'إمام' in h or 'حجة' in h:
        return 'Tsiqah Tsabat / Hujjah (Sangat Terpercaya & Kokoh)'
    if 'ثقة' in h:
        return 'Tsiqah (Terpercaya & Kredibel)'
    if 'صدوق' in h:
        return 'Ṣadūq (Jujur, derajat hadis umumnya Ḥasan)'
    if 'مقبول' in h:
        return 'Maqbūl (Diterima bila ada penguat/mutāba‘ah)'
    if 'لين' in h:
        return 'Layyin al-Ḥadīts (Lemah ringan)'
    if 'ضعيف' in h:
        return 'Ḍa‘īf (Lemah)'
    if 'مستور' in h:
        return 'Mastūr / Majhūl al-Ḥāl'
    if 'مجهول' in h:
        return 'Majhūl (Tidak dikenal jati dirinya)'
    return h

def format_penilaian(rec):
    parts = []
    hj = str(rec.get('jarh_hajar') or rec.get('hajar') or '').strip()
    dz = str(rec.get('jarh_dzahabi') or rec.get('dzahabi') or '').strip()
    if hj:
        parts.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {hj} — {translate_hajar_short(hj)}")
    if dz:
        parts.append(f"Adz-Dzahabi (al-Kāsyif): {dz} — {translate_hajar_short(dz)}")
    if parts:
        return ' | '.join(parts)
    tab = str(rec.get('tabaqa', '')).strip()
    if 'صحابي' in tab or 'الأولى' in tab or 'عشرة' in tab:
        return "Ibnu Hajar (Taqrībut Tahdhīb): صحابي — Ṣaḥābī (Sahabat Nabi ﷺ — Kulluhum ‘Udūl)"
    return ''

def map_tabaqa(tab):
    t = str(tab or '').strip()
    if not t:
        return ''
    if 'صحابي' in t or 'الأولى' in t or 'عشرة' in t:
        return 'Thabaqat ke-1 (Shahabat Nabi ﷺ)'
    if 'الثانية' in t and 'عشرة' not in t:
        return 'Thabaqat ke-2 (Kibār at-Tābi‘īn / Tabi‘in Senior)'
    if 'الثالثة' in t:
        return 'Thabaqat ke-3 (Awsāṭ at-Tābi‘īn / Tabi‘in Pertengahan)'
    if 'الرابعة' in t:
        return 'Thabaqat ke-4 (Tabi‘in yang berguru pada Shahabat Junior)'
    if 'الخامسة' in t:
        return 'Thabaqat ke-5 (Ṣighār at-Tābi‘īn / Tabi‘in Termuda)'
    if 'السادسة' in t:
        return 'Thabaqat ke-6 (Semasa Tabi‘in Termuda)'
    if 'السابعة' in t:
        return 'Thabaqat ke-7 (Kibār Atbā‘ at-Tābi‘īn)'
    if 'الثامنة' in t:
        return 'Thabaqat ke-8 (Awsāṭ Atbā‘ at-Tābi‘īn)'
    if 'التاسعة' in t:
        return 'Thabaqat ke-9 (Ṣighār Atbā‘ at-Tābi‘īn)'
    if 'العاشرة' in t:
        return 'Thabaqat ke-10 (Kibār al-Ākhidzīn ‘an Tabi‘ al-Atbā‘)'
    if 'الحادية عشرة' in t:
        return 'Thabaqat ke-11 (Awsāṭ al-Ākhidzīn ‘an Tabi‘ al-Atbā‘)'
    if 'الثانية عشرة' in t:
        return 'Thabaqat ke-12 (Ṣighār al-Ākhidzīn ‘an Tabi‘ al-Atbā‘)'
    return ''

# 1. Exact verified harf_id corrections for homonymous (muttafiq wa muftariq) narrators
EXACT_HID_FIXES = {
    # Sahabat & famous Imams hijacked by majhul/dhaif homonyms
    'طلحة بن عبيد الله': '3000',
    'Ṭalḥah ibn ʿUbayd Allāh': '3000',
    'talhah ibn ubayd allah': '3000',
    'عبد الرحمن بن أبي بكر': '3222',
    'عبد الرحمن بن ابي بكر': '3222',
    'ʻAbd al-Raḥmān ibn Abī Bakr': '3222',
    'abd alrahman ibn abi bakr': '3222',
    'عبد الله بن عمرو': '3823',
    'عبد الله بن عمر': '3807',
    'معاوية بن الحكم': '6231',
    'معاوية بن الحكم السلمي الصحابي الجليل': '6231',
    "Mu'awiyah bin Al Hakam As Sulami": '6231',
    'عبد الله بن حوالة الأزدي': '3632',
    'سلمة': '2512',
    'أبو مسعود': '4435',
    'ابو مسعود': '4435',
    'أبو حميد': '11234',
    'ابو حميد': '11234',
    'عمرو بن دينار': '4822',
    'عبد الله بن دينار': '3644',
    'أبو النعمان': '5877',
    'ابو النعمان': '5877',
    'حفص بن غياث': '1556',
    'عبيد الله بن سعيد': '4168',
    'أحمد بن عيسى': '476',
    'احمد بن عيسى': '476',
    'حرملة بن يحيى': '1355',
    'Harmalah bin Yahya bin Abdullah bin Harmalah bin Imran At Tujibi': '1355',
    'حارمالاح بن يحيى بن عبد الله بن حارمالاح بن يمران ات توجيبي': '1355',
    'يحيى بن سعيد': '6931',
    'يحيي بن سعيد': '6931',
    'عبد الله بن معقل': '3933',
    'محمد بن عمرو': '5849',
    'Yahya bin Hamzah': '6913',
    'yahya bin hamzah': '6913',
}

# Also add normalized Arabic forms of EXACT_HID_FIXES
norm_hid_fixes = {norm_ar(k): v for k, v in EXACT_HID_FIXES.items()}

fixed_homonyms = 0
for k, v in rawi.items():
    target_hid = EXACT_HID_FIXES.get(k) or norm_hid_fixes.get(norm_ar(k))
    if target_hid and target_hid in jarh:
        rec = jarh[target_hid]
        v['harf_id'] = int(target_hid)
        v['nama_ar'] = rec.get('nama_ar', v.get('nama_ar', ''))
        pen = format_penilaian(rec)
        if pen:
            v['penilaian'] = pen
        gen = map_tabaqa(rec.get('tabaqa', ''))
        if gen:
            v['generasi'] = gen
        if rec.get('wafat'):
            v['wafat'] = f"{rec['wafat']} H"
        fixed_homonyms += 1

# 2. Ambiguous single-word / bare kunyah names in rawi_bios that were wrongly attached to a Majhul
AMBIGUOUS_SHORT_KEYS = {
    'عبد الله': ('‘Abdullāh (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada salah satu sahabat atau perawi tsiqah terkenal (seperti ‘Abdullāh ibn Mas‘ūd, ‘Abdullāh ibn ‘Umar, ‘Abdullāh ibn ‘Abbās, atau ‘Abdullāh ibn al-Mubārak). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'يحيى': ('Yaḥyā (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada perawi tsiqah terkenal (seperti Yaḥyā ibn Sa‘īd al-Qaṭṭān, Yaḥyā ibn Ma‘īn, atau Yaḥyā ibn Abī Katsīr). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'يحيي': ('Yaḥyā (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada perawi tsiqah terkenal (seperti Yaḥyā ibn Sa‘īd al-Qaṭṭān, Yaḥyā ibn Ma‘īn, atau Yaḥyā ibn Abī Katsīr). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'سفيان': ('Sufyān (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada salah satu dari dua imam besar tsiqah: Sufyān ats-Tsaurī atau Sufyān ibn ‘Uyaynah. Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'سعيد': ('Sa‘īd (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada perawi tsiqah terkenal (seperti Sa‘īd ibn al-Musayyab, Sa‘īd ibn Jubayr, atau Sa‘īd ibn Abī ‘Arūbah). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'عبيد الله': ('‘Ubaydullāh (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada perawi tsiqah terkenal (seperti ‘Ubaydullāh ibn ‘Umar al-‘Umarī atau ‘Ubaydullāh ibn ‘Abdillāh ibn ‘Utbah). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'أبو سلمة': ('Abū Salamah (Kunyah)', 'Umumnya merujuk kepada Abū Salamah ibn ‘Abdirraḥmān ibn ‘Auf (Tābi‘īn tsiqah terkemuka di Madinah), atau perawi lain sesuai qarinah sanad.'),
    'ابو سلمه': ('Abū Salamah (Kunyah)', 'Umumnya merujuk kepada Abū Salamah ibn ‘Abdirraḥmān ibn ‘Auf (Tābi‘īn tsiqah terkemuka di Madinah), atau perawi lain sesuai qarinah sanad.'),
    'أبو سعيد': ('Abū Sa‘īd (Kunyah)', 'Umumnya merujuk kepada Sahabat Nabi ﷺ Abū Sa‘īd al-Khudrī (Sa‘d ibn Mālik, Kulluhum ‘Udūl), atau perawi lain sesuai qarinah sanad.'),
    'ابو سعيد': ('Abū Sa‘īd (Kunyah)', 'Umumnya merujuk kepada Sahabat Nabi ﷺ Abū Sa‘īd al-Khudrī (Sa‘d ibn Mālik, Kulluhum ‘Udūl), atau perawi lain sesuai qarinah sanad.'),
    'أبو بكر': ('Abū Bakr (Kunyah)', 'Kunyah ringkas yang dapat merujuk kepada Abū Bakr aṣ-Ṣiddīq (Sahabat) atau Abū Bakr ibn Abī Syaibah / perawi lain sesuai qarinah guru dan murid pada sanad terkait.'),
    'ابو بكر': ('Abū Bakr (Kunyah)', 'Kunyah ringkas yang dapat merujuk kepada Abū Bakr aṣ-Ṣiddīq (Sahabat) atau Abū Bakr ibn Abī Syaibah / perawi lain sesuai qarinah guru dan murid pada sanad terkait.'),
}

fixed_ambiguous = 0
for k, v in rawi.items():
    nk = norm_ar(k)
    info = AMBIGUOUS_SHORT_KEYS.get(k) or AMBIGUOUS_SHORT_KEYS.get(nk)
    if info:
        v['generasi'] = info[0]
        v['penilaian'] = info[1]
        v.pop('harf_id', None)
        fixed_ambiguous += 1

# 3. Clean up remaining AI personal notes & check belum_penilaian in jarh_*.json
fixed_ai_notes = 0
filled_from_jarh = 0
for k, v in rawi.items():
    pen = str(v.get('penilaian', ''))
    if 'terjemah pribadi ai' in pen.lower():
        v['penilaian'] = re.sub(r'\s*(?:Catatan:\s*)?terjemah pribadi AI[^.]*\.?', '', pen, flags=re.I).strip()
        fixed_ai_notes += 1
    if 'Belum tercatat penilaian' in pen:
        hid = str(v.get('harf_id', ''))
        if hid in jarh:
            new_pen = format_penilaian(jarh[hid])
            if new_pen:
                v['penilaian'] = new_pen
                filled_from_jarh += 1

# 4. Harmonize any harf_id entries where an alias had a stale penilaian
by_hid_best = {}
for k, v in rawi.items():
    hid = v.get('harf_id')
    if hid and 'Belum tercatat penilaian' not in str(v.get('penilaian', '')):
        # Prefer entries that don't have fatal contradictions
        p = str(v.get('penilaian', ''))
        if hid not in by_hid_best or len(p) > len(by_hid_best[hid]):
            by_hid_best[hid] = p

harmonized = 0
for k, v in rawi.items():
    hid = v.get('harf_id')
    if hid and hid in by_hid_best and 'Belum tercatat penilaian' in str(v.get('penilaian', '')):
        v['penilaian'] = by_hid_best[hid]
        harmonized += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25s selesai: fixed_homonyms={fixed_homonyms}, fixed_ambiguous={fixed_ambiguous}, fixed_ai_notes={fixed_ai_notes}, filled_from_jarh={filled_from_jarh}, harmonized={harmonized}")
