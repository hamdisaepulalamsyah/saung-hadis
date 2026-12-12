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

# 1. Fix 6 newly discovered mismatched narrators
EXTRA_FIXES = {
    'الهيثم بن جميل': '7385',
    'زمعة بن صالح': '2094',
    'شباك الضبي': '2731',
    'حميد بن قيس الأعرج': '1658',
    'علي بن يحيى بن خلاد': '4604',
    'غندر محمد بن جعفر': '5530',
}
norm_extra = {norm_ar(k): v for k, v in EXTRA_FIXES.items()}
fixed_6 = 0
for k, v in rawi.items():
    target = EXTRA_FIXES.get(k) or norm_extra.get(norm_ar(k))
    if target and apply_hid(v, target):
        fixed_6 += 1

# 2. Clean harf_id == 3207 (not in jarh_*.json, infected 50 unrelated aliases)
relinked_3207 = 0
cleaned_3207 = 0
for k, v in rawi.items():
    if v.get('harf_id') == 3207:
        nk = norm_ar(k) if any('\u0600'<=c<='\u06FF' for c in k) else norm_ar(v.get('nama_ar', ''))
        cands = jarh_by_name.get(nk, [])
        if cands:
            best_hid, _ = max(cands, key=cand_score)
            if apply_hid(v, best_hid):
                relinked_3207 += 1
                continue
        v.pop('harf_id', None)
        cleaned_3207 += 1

# 3. Fix corrupted display 'nama' strings on real narrators
NAMA_FIXES = {
    'مالك بن أنس': 'Mālik bin Anas',
    'نافع': "Nāfi‘ Mawlā Ibn ‘Umar",
    'معاوية بن قرة': 'Mu‘āwiyah bin Qurrah',
    'يزيد بن عمرو المعافري': 'Yazīd bin ‘Amr al-Ma‘āfirī',
    'الأسود بن هلال': 'al-Aswad bin Hilāl',
    'سالم بن أبي الجعد': 'Sālim bin Abī al-Ja‘d',
}
fixed_nama = 0
for k, v in rawi.items():
    if k in NAMA_FIXES:
        v['nama'] = NAMA_FIXES[k]
        fixed_nama += 1
    else:
        nm = str(v.get('nama', ''))
        seb = str(v.get('sebutan', ''))
        if any(x in nm.lower() for x in ['seorang ', 'seseorang ', '[', 'dari ']) and seb:
            # Extract clean Latin name from sebutan before '(Kunyah:' or '—'
            clean_s = re.split(r'\s*\(Kunyah:|\s*—', seb)[0].strip()
            if clean_s and len(clean_s) >= 4 and not any(x in clean_s.lower() for x in ['seorang ', 'seseorang ']):
                v['nama'] = clean_s
                fixed_nama += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25u selesai: fixed_6={fixed_6}, relinked_3207={relinked_3207}, cleaned_3207={cleaned_3207}, fixed_nama={fixed_nama}")
