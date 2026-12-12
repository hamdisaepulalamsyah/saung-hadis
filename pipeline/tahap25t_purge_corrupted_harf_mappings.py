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
        return 'Ṣaḥābī / Ṣaḥābiyyah (Sahabat Nabi ﷺ — Kulluhum ‘Udūl)'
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

def apply_hid(v, hid):
    rec = jarh.get(str(hid))
    if not rec:
        return False
    v['harf_id'] = int(hid)
    v['nama_ar'] = rec.get('nama_ar', v.get('nama_ar', ''))
    pen = format_penilaian(rec)
    if pen:
        v['penilaian'] = pen
    gen = map_tabaqa(rec.get('tabaqa', ''))
    if gen:
        v['generasi'] = gen
    if rec.get('wafat'):
        v['wafat'] = f"{rec['wafat']} H"
    return True

# Build jarh lookup by normalized nama_singkat & nama_ar
jarh_by_name = defaultdict(list)
for hid, r in jarh.items():
    ns = norm_ar(r.get('nama_singkat', ''))
    na = norm_ar(r.get('nama_ar', ''))
    if ns:
        jarh_by_name[ns].append((hid, r))
    if na and na != ns:
        jarh_by_name[na].append((hid, r))

def cand_score(item):
    chid, r = item
    cnt = int(r.get('cnt_hadis') or 0)
    hj = str(r.get('jarh_hajar') or r.get('hajar') or '')
    tab = str(r.get('tabaqa') or '')
    is_sah = ('صحابي' in hj or 'صحابي' in tab or 'الأولى' in tab or 'عشرة' in hj)
    is_tsiqah = any(w in hj for w in ['ثقة', 'إمام', 'حافظ', 'ثبت', 'حجة'])
    is_bad = any(w in hj for w in ['مجهول', 'مستور', 'ضعيف', 'متروك', 'كذاب'])
    return (1 if is_sah else 0, 1 if is_tsiqah else 0, -1 if is_bad else 0, cnt)

# 1. Explicit verified fixes for all discovered homonyms
EXACT_FIXES = {
    "Abdullah bin 'Umar radliallahu 'anhu": '3807',
    'Abdurrahman bin Dinar': '3644',
    'Yazid bin Al Akhnas': '2640',
    'سليمان بن موسى': '2640',
    'عبد الله بن مرة': '3909',
    'مرثد بن عبد الله': '6046',
    'Martsad bin Abdullah': '6046',
    "Murtsid bin 'Abdullah": '6046',
    'عمرو بن عامر': '4847',
    'الأغر': '738',
    'Aghar': '738',
    'يحيى بن الحارث': '6903',
    'أبو يزيد': '391',
    'إبراهيم بن سعيد': '51',
    'Ziyad bin Jariyah At Tamimi': '7133',
    'يزيد بن يزيد بن جابر': '7133',
    'بشر بن منصور': '944',
    'الوليد بن عتبة': '6818',
    'محمد بن يزيد': '5991',
    'Muslim bin Abdullah': '6124',
    'مسلم بن عبد الله': '6124',
    'أبو الحسن': '174',
    'موسى بن أبي عثمان التبان': '6396',
    'أبو مسلم': '364',
    'عطاء': '4384',
    'فضيل بن عياض': '5116',
    'يونس بن محمد': '7244',
    'أبو المغيرة': '3509',
    'ابو المغيره': '3509',
    'محمد بن إبراهيم': '5443',
    'محمد بن ابراهيم': '5443',
    'عبد الله بن عثمان بن خوثايم': '3786',
    'عبد الله بن عثمان بن خثيم': '3786',
    'أسماء بنت يزيد': '627',
    'اسماء بنت يزيد': '627',
    "Abdullah bin 'Amr bin Abu Al Hajjaj Abu Ma'mar": '3817',
    'عبد الله بن عمرو بن أبو ال حاججاج أبو مامار': '3817',
    'عبد الله بن عمرو بن أبي الحجاج أبو معمر': '3817',
    'عتبة بن غزوان': '4248',
    'Qutaibah bin Sa\'id bin Jamil bin Tharif bin \'Abdullah Ats Tsaqafi': '5187',
    'قوتايباح بن سعيد بن جاميل بن طاريف بن عبد الله اث ثاقافي': '5187',
    'Ishaq bin Abdullah bin Abu Thalhah Al-Anshari': '364', # will check below
}
# Correct Ishaq bin Abdullah bin Abu Thalhah -> find in jarh if present, else don't guess
del EXACT_FIXES["Ishaq bin Abdullah bin Abu Thalhah Al-Anshari"]

norm_exact_fixes = {norm_ar(ek): ev for ek, ev in EXACT_FIXES.items()}
fixed_exact = 0
for k, v in rawi.items():
    target = EXACT_FIXES.get(k) or norm_exact_fixes.get(norm_ar(k))
    if target:
        if apply_hid(v, target):
            fixed_exact += 1

# 2. Auto-upgrade ALL remaining rawi_bios where current harf_id is weak/low-cnt AND jarh_by_name has a >=3x stronger candidate
fixed_auto_homonym = 0
for k, v in rawi.items():
    hid = str(v.get('harf_id', ''))
    if not hid or hid not in jarh:
        continue
    cur_r = jarh[hid]
    cur_cnt = int(cur_r.get('cnt_hadis') or 0)
    cur_hj = str(cur_r.get('jarh_hajar') or cur_r.get('hajar') or '')
    cur_bad = any(w in cur_hj for w in ['مجهول', 'مستور', 'ضعيف', 'متروك', 'كذاب', 'مقبول', 'لين'])
    nk = norm_ar(k) if any('\u0600'<=c<='\u06FF' for c in k) else norm_ar(v.get('nama_ar', ''))
    cands = jarh_by_name.get(nk, [])
    if len(cands) <= 1:
        continue
    best_hid, best_r = max(cands, key=cand_score)
    best_cnt = int(best_r.get('cnt_hadis') or 0)
    if best_hid != hid and (cur_bad or cur_cnt < 10) and best_cnt >= max(20, cur_cnt * 3):
        if apply_hid(v, best_hid):
            fixed_auto_homonym += 1

# 3. Clean up the "3523 virus" (entries wrongly attached to harf_id 3523 whose name isn't 3523's name)
cleaned_3523 = 0
relinked_3523 = 0
for k, v in rawi.items():
    if v.get('harf_id') == 3523:
        # Try to find a real match in jarh_by_name by key
        nk = norm_ar(k) if any('\u0600'<=c<='\u06FF' for c in k) else norm_ar(v.get('nama_ar', ''))
        cands = [c for c in jarh_by_name.get(nk, []) if c[0] != '3523']
        if cands:
            best_hid, _ = max(cands, key=cand_score)
            if apply_hid(v, best_hid):
                relinked_3523 += 1
                continue
        # Otherwise strip the false 3523 attachment so it doesn't falsely label Qutaibah/Ibnu Mas'ud as Majhul/Munkar!
        v.pop('harf_id', None)
        v['generasi'] = 'Perawi Hadis (Belum Terpetakan)'
        v['penilaian'] = 'Belum tercatat penilaian al-jarḥ wa at-ta‘dīl spesifik dalam korpus Saung Hadis.'
        cleaned_3523 += 1

# 4. Ambiguous single-word names attached to Majhul (هارون, عباد, أبو يحيى)
AMBIG_EXTRA = {
    'هارون': ('Hārūn (Nama Ringkas)', 'Nama ringkas dalam sanad yang umumnya merujuk pada perawi tsiqah terkenal (seperti Hārūn ibn Ma‘rūf atau Hārūn ibn ‘Abdillāh al-Ḥammāl). Penentuan jati diri perawi bergantung pada qarinah guru dan murid pada sanad terkait.'),
    'عباد': ('‘Abbād (Nama Ringkas)', 'Nama ringkas dalam sanad yang dapat merujuk pada beberapa perawi (seperti ‘Abbād ibn al-‘Awwām atau ‘Abbād ibn Tamīm) sesuai qarinah guru dan murid pada sanad terkait.'),
    'أبو يحيى': ('Abū Yaḥyā (Kunyah)', 'Kunyah ringkas yang dapat merujuk pada beberapa perawi (seperti Abū Yaḥyā al-A‘raj atau Abū Yaḥyā Mūsā ibn ‘Umair) sesuai qarinah sanad terkait.'),
    'ابو يحيي': ('Abū Yaḥyā (Kunyah)', 'Kunyah ringkas yang dapat merujuk pada beberapa perawi (seperti Abū Yaḥyā al-A‘raj atau Abū Yaḥyā Mūsā ibn ‘Umair) sesuai qarinah sanad terkait.'),
}
fixed_ambig = 0
for k, v in rawi.items():
    info = AMBIG_EXTRA.get(k) or AMBIG_EXTRA.get(norm_ar(k))
    if info:
        v['generasi'] = info[0]
        v['penilaian'] = info[1]
        v.pop('harf_id', None)
        fixed_ambig += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25t selesai: fixed_exact={fixed_exact}, fixed_auto_homonym={fixed_auto_homonym}, relinked_3523={relinked_3523}, cleaned_3523={cleaned_3523}, fixed_ambig={fixed_ambig}")
