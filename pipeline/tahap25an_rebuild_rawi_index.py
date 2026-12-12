import json, glob, re, unicodedata
from collections import defaultdict, Counter

def norm_latin(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFD', str(s))
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')
    s = s.lower()
    # Strip honorifics/doa
    s = re.sub(r"\b(ra[ḍd]i?[iy]a?l?l?[aā]hu?\s*'?anh[um]*|radhiyalahu'?anhu|radhillallahu\s*'?anhu|ṣallá allāh.*|shallallahu.*|salla allah.*|al-im[aā]m|im[aā]m)\b", ' ', s)
    s = re.sub(r"[‘’'`ʻʿʾ]", '', s)
    s = re.sub(r"[\[\]\?\"]", ' ', s)
    s = re.sub(r'\b(ibn|ibnu)\b', 'bin', s)
    s = re.sub(r'\b(abu|abi|aba)\b', 'abu', s)
    s = s.replace('aa', 'a').replace('ii', 'i').replace('uu', 'u').replace('sh', 'sy')
    s = re.sub(r'[^a-z0-9\s-]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def norm_ar(s):
    if not s:
        return ''
    s = re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', str(s))
    s = re.sub(r'[أإآ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    s = s.replace('ﷺ', '')
    return re.sub(r'\s+', ' ', s).strip()

# Load rawi_bios for canonical display names & harf_id lookup
rawi_bios = json.load(open('rawi_bios.json', encoding='utf-8'))
bio_by_ar = {}
bio_by_lat = {}
bio_by_harf = {}
for k, v in rawi_bios.items():
    hid = v.get('harf_id')
    nar = norm_ar(v.get('nama_ar', ''))
    nlat = norm_latin(v.get('nama', k))
    if hid:
        # Prefer richer/cleaner display name
        if hid not in bio_by_harf or len(str(v.get('nama',''))) > len(str(bio_by_harf[hid].get('nama',''))):
            bio_by_harf[hid] = v
    if nar and hid:
        bio_by_ar[nar] = hid
    if nlat and hid:
        bio_by_lat[nlat] = hid

# Canonical folding for major Sahabat & Nabi so short/long variants never fragment
MAJOR_CANON = [
    ('canon_nabi', ['الرسول محمد', 'النبي محمد', 'رسول الله'], ['al rasul muhammad', 'rasulullah', 'nabi muhammad']),
    ('canon_nafi_mawla', ['نافع مولى ابن عمر', 'نافع'], ['nafi bin umar', 'nafi mawla ibn umar', 'nafi maula ibn umar', 'nafi un mawla abni umara', 'nafi']),
    ('canon_zuhri', ['ابن شهاب', 'الزهري', 'محمد بن مسلم بن شهاب الزهري'], ['bin syihab', 'ibnu syihab', 'az zuhri', 'al zuhri', 'ibnu syihab az zuhri', 'muhammad bin muslim bin syihab al zuhri']),
    ('canon_abu_hurairah', ['ابو هريره', 'ابو هريره الدوسي', 'ابو هريره عبد الرحمن بن صخر'], ['abu hurayrah', 'abu hurairah', 'abu hurairah ad dausi', 'abu hurayrah ad-dausi', 'abu hurayrah abd al-rahman bin sakhr al-dawsi', 'abu hurayrah abd al rahman bin sakhr al dawsi', 'abu hurairan', 'abu abu hurayrah']),
    ('canon_aisyah', ['عائشه', 'عائشه بنت ابي بكر', 'عائشه ام المؤمنين', 'عائشه زوج النبي'], ['aisyah', 'aishah', 'aisyah bint abi bakr', 'aishah bint abu bakr', 'aishah bint abi bakr', 'aisyah umm al muminin', 'aishah umm al-muminin', 'aishah zawj al-nabi', 'aisyah ummul mukminin', 'aishah bint abu bakr al-siddiq', 'aishah bint abi bakr al-siddiq']),
    ('canon_ibn_umar', ['عبد الله بن عمر', 'ابن عمر', 'عبد الله بن عمر بن الخطاب'], ['abdullah bin umar', 'abd allah bin umar', 'ibn umar', 'ibnu umar', 'abdullah bin umar bin al khattab']),
    ('canon_anas', ['انس بن مالك', 'انس'], ['anas bin malik', 'anas', 'anas bin malik al ansari']),
    ('canon_ibn_abbas', ['عبد الله بن عباس', 'ابن عباس'], ['abdullah bin abbas', 'abd allah bin abbas', 'ibn abbas', 'ibnu abbas']),
    ('canon_jabir', ['جابر بن عبد الله', 'جابر'], ['jabir bin abdullah', 'jabir bin abd allah', 'jabir']),
    ('canon_abu_said', ['ابو سعيد الخدري', 'ابو سعيد'], ['abu sa id al khudri', 'abu said al khudri', 'abu sa id al khudriy']),
    ('canon_ibn_masud', ['عبد الله بن مسعود', 'ابن مسعود'], ['abdullah bin mas ud', 'abd allah bin mas ud', 'ibn mas ud', 'ibnu mas ud']),
    ('canon_umar', ['عمر بن الخطاب', 'عمر'], ['umar bin al khattab', 'umar bin khattab', 'umar']),
    ('canon_ali', ['علي بن ابي طالب'], ['ali bin abi talib', 'ali bin abi thalib']),
    ('canon_abu_bakr', ['ابو بكر الصديق'], ['abu bakr al siddiq', 'abu bakr ash shiddiq']),
    ('canon_utsman', ['عثمان بن عفان'], ['utsman bin affan', 'uthman bin affan']),
    ('canon_abu_musa', ['ابو موسى الاشعري', 'ابو موسى'], ['abu musa al asy ari', 'abu musa al ash ari', 'abu musa']),
    ('canon_ummu_salamah', ['ام سلمه'], ['ummu salamah', 'umm salamah', 'umm salamah zawj al nabi']),
]

MAJOR_AR_MAP = {}
MAJOR_LAT_MAP = {}
for cid, ars, lats in MAJOR_CANON:
    for a in ars: MAJOR_AR_MAP[a] = cid
    for l in lats: MAJOR_LAT_MAP[l] = cid

MAJOR_DISPLAY = {
    'canon_nabi': ('Nabi Muḥammad ﷺ', 'Nabi'),
    'canon_nafi_mawla': ('Nāfi‘ Mawlā Ibn ‘Umar', "Tabi'in"),
    'canon_zuhri': ('Ibnu Syihāb az-Zuhrī', "Tabi'in"),
    'canon_abu_hurairah': ('Abū Hurayrah ad-Dausī', 'Sahabat'),
    'canon_aisyah': ("‘Ā’isyah bint Abī Bakr", 'Sahabat'),
    'canon_ibn_umar': ('‘Abdullāh ibn ‘Umar', 'Sahabat'),
    'canon_anas': ('Anas ibn Mālik', 'Sahabat'),
    'canon_ibn_abbas': ('‘Abdullāh ibn ‘Abbās', 'Sahabat'),
    'canon_jabir': ('Jābir ibn ‘Abdillāh', 'Sahabat'),
    'canon_abu_said': ('Abū Sa‘īd al-Khudrī', 'Sahabat'),
    'canon_ibn_masud': ('‘Abdullāh ibn Mas‘ūd', 'Sahabat'),
    'canon_umar': ('‘Umar ibn al-Khaṭṭāb', 'Sahabat'),
    'canon_ali': ('‘Alī ibn Abī Ṭālib', 'Sahabat'),
    'canon_abu_bakr': ('Abū Bakr aṣ-Ṣiddīq', 'Sahabat'),
    'canon_utsman': ('‘Utsmān ibn ‘Affān', 'Sahabat'),
    'canon_abu_musa': ('Abū Mūsā al-Asy‘arī', 'Sahabat'),
    'canon_ummu_salamah': ('Ummu Salamah', 'Sahabat'),
}

def canon_role(r, status='', bio_gen=''):
    rs = str(r or '').lower()
    st = str(status or '').lower()
    bg = str(bio_gen or '').lower()
    if rs == 'nabi' or st == "ma'sum": return 'Nabi'
    if 'sahabat' in rs or 'صحابي' in rs or st == 'sahabat' or 'sahabat' in bg or 'الصحابة' in bg or 'أحد العشرة' in bg: return 'Sahabat'
    if 'mukhrij' in rs or 'imam' in rs or 'mukharrij' in bg or 'thabaqat ke-11' in bg: return 'Mukhrij'
    if "tabi'ut" in bg or 'atba' in bg or 'thabaqat ke-5' in bg or 'thabaqat ke-6' in bg or 'thabaqat ke-7' in bg or 'thabaqat ke-8' in bg or 'thabaqat ke-9' in bg or 'أتباع التابعين' in bg: return "Tabi'ut Tabi'in"
    if "tabi'in" in bg or 'tabi’in' in bg or 'thabaqat ke-2' in bg or 'thabaqat ke-3' in bg or 'thabaqat ke-4' in bg or 'التابعين' in bg: return "Tabi'in"
    if "tabi'ut" in rs or 'tabiut' in rs: return "Tabi'ut Tabi'in"
    if "tabi'in" in rs or 'tabiin' in rs or "tab'i" in rs: return "Tabi'in"
    return 'Rawi'

groups = defaultdict(lambda: {
    'names': Counter(),
    'roles': Counter(),
    'hadith_ids': set(),
    'books': Counter(),
    'grades': [0, 0, 0, 0],
    'harf_id': None,
})

for p in sorted(glob.glob('chunks/chunk_*.json')):
    for h in json.load(open(p, encoding='utf-8')):
        hid = h['id']
        st = str(h.get('status', '')).lower()
        grade_idx = 0 if st in ('sahih', 'hasan_sahih') else (1 if st in ('hasan', 'sahih_atau_hasan') else (2 if st in ('dhaif', 'maudu', 'munkar') else 3))
        books_in_h = [s.split(' No. ')[0].strip() for s in h.get('sources', []) if ' No. ' in s]

        seen_in_hadith = set()
        for idx_n, n in enumerate(h.get('sanad', [])):
            na = str(n.get('name_ar', '')).strip()
            nt = str(n.get('name_translit', '')).strip()
            if not nt or 'tidak disebut' in nt.lower() or 'mubham' in nt.lower():
                continue
            nar = norm_ar(na)
            nlat = norm_latin(nt)
            if not nlat or len(nlat) < 2:
                continue

            # Resolve canonical key
            nhid = n.get('harf_id')
            if nar in MAJOR_AR_MAP:
                ck = MAJOR_AR_MAP[nar]
            elif nlat in MAJOR_LAT_MAP:
                ck = MAJOR_LAT_MAP[nlat]
            elif nhid is not None and nhid != 0:
                ck = f'h_{nhid}'
            elif nar in bio_by_ar:
                ck = f'h_{bio_by_ar[nar]}'
            elif nlat in bio_by_lat:
                ck = f'h_{bio_by_lat[nlat]}'
            elif nar and len(nar) >= 4:
                ck = f'ar_{nar}'
            else:
                ck = f'lat_{nlat}'

            g = groups[ck]
            if nhid and not g['harf_id']:
                g['harf_id'] = nhid
            elif not g['harf_id'] and nar in bio_by_ar:
                g['harf_id'] = bio_by_ar[nar]
            elif not g['harf_id'] and nlat in bio_by_lat:
                g['harf_id'] = bio_by_lat[nlat]
            # Clean display candidate
            disp_clean = re.sub(r"\s+ra[ḍd]i?[iy]all[aā]hu?\s*'?anh[um]*", '', nt, flags=re.I).strip()
            if disp_clean and not re.search(r'[\[\]\?]', disp_clean):
                g['names'][disp_clean] += 1
            bio_gen = ''
            resolved_hid = nhid or g['harf_id']
            if resolved_hid and resolved_hid in bio_by_harf:
                bio_gen = bio_by_harf[resolved_hid].get('generasi', '')
            inferred_role = n.get('role')
            if idx_n == 1 and ('radiyallahu' in nt.lower() or 'radliallahu' in nt.lower() or 'umm al-mu' in nt.lower()):
                inferred_role = 'Sahabat'
            g['roles'][canon_role(inferred_role, n.get('status'), bio_gen)] += 1

            if ck not in seen_in_hadith:
                seen_in_hadith.add(ck)
                g['hadith_ids'].add(hid)
                g['grades'][grade_idx] += 1
                for b in books_in_h:
                    g['books'][b] += 1

# Build final compact dict
compact = {}
used_keys = set()
ROLE_PRIO = {'Nabi': 5, 'Sahabat': 4, 'Mukhrij': 3, "Tabi'in": 2, "Tabi'ut Tabi'in": 1, 'Rawi': 0}

for ck, g in sorted(groups.items(), key=lambda x: -len(x[1]['hadith_ids'])):
    if not g['hadith_ids']:
        continue
    if ck in MAJOR_DISPLAY:
        disp, role = MAJOR_DISPLAY[ck]
    else:
        hid = g['harf_id']
        if hid and hid in bio_by_harf and bio_by_harf[hid].get('nama'):
            disp = str(bio_by_harf[hid]['nama']).strip()
        elif g['names']:
            disp = g['names'].most_common(1)[0][0]
        else:
            continue
        # Ensure MAJOR_DISPLAY role or bio_gen role wins cleanly
        role = max(g['roles'].items(), key=lambda r: (r[1], ROLE_PRIO.get(r[0], 0)))[0]
        if hid and hid in bio_by_harf and bio_by_harf[hid].get('generasi'):
            bg_role = canon_role('', '', bio_by_harf[hid]['generasi'])
            if bg_role != 'Rawi':
                role = bg_role

    key_str = norm_latin(disp)
    if not key_str:
        continue
    if key_str in used_keys:
        # Merge into existing entry with same normalized display key!
        ex = compact[key_str]
        ex[2] += len(g['hadith_ids'])
        for idx in range(4):
            ex[4][idx] += g['grades'][idx]
        merged_ids = sorted(set(ex[5]) | g['hadith_ids'])[:100]
        ex[5] = merged_ids
        for b, _ in g['books'].most_common(5):
            if b not in ex[3] and len(ex[3]) < 5:
                ex[3].append(b)
        continue

    used_keys.add(key_str)
    top_books = [b for b, _ in g['books'].most_common(5)]
    sample_ids = sorted(g['hadith_ids'])[:100]
    compact[key_str] = [disp, role, len(g['hadith_ids']), top_books, g['grades'], sample_ids]

with open('rawi_index_compact.json', 'w', encoding='utf-8') as f:
    json.dump(compact, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_index_compact.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_INDEX_COMPACT = ')
    json.dump(compact, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_INDEX_COMPACT = RAWI_INDEX_COMPACT;\n')

print(f"Rebuilt rawi_index_compact: {len(compact)} canonical entries!")
for test_k in ('abu hurayrah ad dausi', 'aisyah bint abi bakr', 'abdullah bin umar', 'anas bin malik'):
    if test_k in compact:
        print(f"  {test_k}: {compact[test_k][:5]}")
