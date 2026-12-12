import json, glob, os, re

# 1. Clean rawi_bios.json & rawi_bios.js
with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

AR_ASCII_TAIL = [
    ('الحرani', 'الحراني'),
    ('البغدadi', 'البغدادي'),
    ('الهوزani', 'الهوزاني'),
    ('ani', 'اني'),
    ('adi', 'ادي'),
]

TOKEN_SUBS = [
    ('أبو باكار', 'أبو بكر'),
    ('ابو باكار', 'أبو بكر'),
    ('بن أبو باكار', 'بن أبي بكر'),
    ('ابن أبو باكار', 'بن أبي بكر'),
    ('باكار', 'بكر'),
    ('ابدوللاه', 'عبد الله'),
    ('ابدورراهمان', 'عبد الرحمن'),
    ('عبد ال ماليك', 'عبد الملك'),
    ('ال ماليك', 'الملك'),
    ("يسما'يل", 'إسماعيل'),
    ('يسمايل', 'إسماعيل'),
    ('يبراهيم', 'إبراهيم'),
    ('يصاق', 'إسحاق'),
    ('وثمان', 'عثمان'),
    ('موطارريف', 'مطرف'),
    ('حارمالاح', 'حرملة'),
    ('قوتايباح', 'قتيبة'),
    ('هاتيم', 'حاتم'),
    ('مانصور', 'منصور'),
    ('اففان', 'عفان'),
    ('خاليد', 'خالد'),
    ('ال هاذذا', 'الحذاء'),
    ('أبو شايباه', 'أبي شيبة'),
    ('أبو ماريام', 'أبي مريم'),
    ('وماير', 'عمير'),
    ('زاكاريا', 'زكريا'),
    ('يونوس', 'يونس'),
    ('ال هانظالي', 'الحنظلي'),
    ('ال فازاري', 'الفزاري'),
    ('ال هامداني', 'الهمداني'),
    ('ان ناهدي', 'النهدي'),
    ('اد داستواي', 'الدستوائي'),
    ('اس سايب', 'السائب'),
    ('مايساراه', 'ميسرة'),
    ('وبايداه', 'عبيدة'),
    ('ال هاريث', 'الحارث'),
    ('ماريام', 'مريم'),
    ('شايباه', 'شيبة'),
    ('حانظالاح', 'حنظلة'),
    ('خاليفاح', 'خليفة'),
    ('خاباب', 'خباب'),
    ('ال اداني', 'العدني'),
    ('كاكككو', 'جدي'),
    ('رايطاح يستري عبد الله', 'رائطة امرأة عبد الله'),
    ('اياحنيا ابباد', 'أبو عباد'),
    ('ياكني', ''),
    ('بركاتا', ''),
    ('مندنجار', ''),
    ('ورانج', 'رجل'),
]

fixed_rawi_nar = 0
fixed_rawi_nm = 0

for k, v in rawi.items():
    nar = str(v.get('nama_ar', ''))
    new_nar = nar
    for old_s, new_s in AR_ASCII_TAIL:
        if old_s in new_nar:
            new_nar = new_nar.replace(old_s, new_s)
    for old_t, new_t in TOKEN_SUBS:
        if old_t in new_nar:
            new_nar = new_nar.replace(old_t, new_t)
    new_nar = re.sub(r"[a-zA-Z'`\?\"\[\]]+", '', new_nar)
    new_nar = re.sub(r'\s{2,}', ' ', new_nar).strip()
    if new_nar and new_nar != nar:
        v['nama_ar'] = new_nar
        fixed_rawi_nar += 1

    nm = str(v.get('nama', ''))
    if k == 'زيد بن أسلم' or (nm == 'orang yang telah menceritakannya' and 'زيد' in new_nar):
        v['nama'] = 'Zayd bin Aslam'
        fixed_rawi_nm += 1
    elif k == 'عبد الله بن علي بن السائب' or nm == "Nafi' bin 'Ujair bin Abdu Yazid? bin Rukanah":
        if 'عبد الله' in new_nar:
            v['nama'] = '‘Abdullāh bin ‘Alī bin as-Sā’ib'
        else:
            v['nama'] = nm.replace('?', '')
        fixed_rawi_nm += 1
    elif any(ch in nm for ch in ['?', ';', '[', ']']) or 'berkata' in nm.lower():
        new_nm = nm.replace('?', '').replace(';', '').replace('[', '').replace(']', '').replace('berkata', '').replace('Berkata', '').strip()
        new_nm = re.sub(r'\s{2,}', ' ', new_nm)
        if new_nm and new_nm != nm:
            v['nama'] = new_nm
            fixed_rawi_nm += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

# 2. Clean chunks/ (rawi_awal & sanad[].name_translit)
fixed_ra = 0
fixed_snt = 0
changed_files = 0

for p in sorted(glob.glob('chunks/chunk_*.json')):
    with open(p, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    file_changed = False
    for h in arr:
        ra = str(h.get('rawi_awal', ''))
        if ra:
            new_ra = ra.replace('?', '')
            # Remove duplicate Radliallahu before raḍiyallāhu
            new_ra = re.sub(r"\s*Radliallahu\s+'anhu(?:ma|m)?\s+(?=raḍiyallāhu)", ' ', new_ra, flags=re.I)
            new_ra = re.sub(r'\s{2,}', ' ', new_ra).strip()
            if new_ra != ra:
                h['rawi_awal'] = new_ra
                fixed_ra += 1
                file_changed = True

        for n in h.get('sanad', []):
            nt = str(n.get('name_translit', ''))
            if not nt:
                continue
            new_nt = nt
            if new_nt == 'Ahmad bin Shal? H':
                new_nt = 'Aḥmad bin Ṣāliḥ'
            elif new_nt == 'Al Bara\' bin "Azib RAa':
                new_nt = 'al-Barā’ bin ‘Āzib'
            elif new_nt == "Jabir bin 'Abdullah Radliallahu? Nhuma":
                new_nt = "Jābir bin ‘Abdillāh raḍiyallāhu ‘anhumā"
            elif new_nt == 'Syuraih bin An Nu\'man Ash Sha`idi Orang? Hamdan':
                new_nt = 'Syuraiḥ bin an-Nu‘mān aṣ-Ṣā’idī al-Hamdānī'
            else:
                new_nt = new_nt.replace('?', '').replace('"', '‘').replace(';', '').replace('[', '').replace(']', '')
                new_nt = re.sub(r'\s{2,}', ' ', new_nt).strip()
            if new_nt and new_nt != nt:
                n['name_translit'] = new_nt
                fixed_snt += 1
                file_changed = True

    if file_changed:
        changed_files += 1
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
        idx_str = os.path.basename(p).replace('chunk_', '').replace('.json', '')
        js_path = os.path.join('chunks', f'chunk_{idx_str}.js')
        if os.path.exists(js_path):
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{idx_str}] = ")
                json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
                f.write(";")

print(f"Tahap 25ab selesai: fixed_rawi_nar={fixed_rawi_nar}, fixed_rawi_nm={fixed_rawi_nm}, fixed_rawi_awal={fixed_ra}, fixed_sanad_translit={fixed_snt}, changed_chunk_files={changed_files}")
