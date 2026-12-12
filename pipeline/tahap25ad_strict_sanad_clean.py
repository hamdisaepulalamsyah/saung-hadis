import json, glob, re, os
from difflib import SequenceMatcher

def strip_diacritics(s):
    return re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', s)

KINSHIP_MAP = {
    'ماولا': 'مولى',
    'كاككنيا': 'جده',
    'اناك ساوداراكو': 'ابن أخي',
    'باماننيا': 'عمه',
    'يبونيا': 'أمه',
    'ساودارا داري': 'أخو',
    'ساوداراكو': 'أخي',
    'ساودارانيا': 'أخو',
    'باباككو': 'أبي',
    'اياہكو': 'أبي',
    'اياهنيا': 'أبيه',
    'اناكنيا': 'ابن',
    'اناك': 'ابن',
    'بوترا': 'ابن',
    'الياس': 'هو',
    'ياكني': '',
}

TOKEN_AR_MAP = {
    'يازيد': 'يزيد', 'سينان': 'سنان', 'سومايا': 'سمي', 'ال مونبايث': 'المنبعث',
    'هافص': 'حفص', 'فارواه': 'فروة', 'سوهايل': 'سهيل', 'ماليك': 'مالك',
    'قاتاداه': 'قتادة', 'ال انصاري': 'الأنصاري', 'ال هاميد': 'الحميد',
    'نادلير': 'النضر', 'ومار': 'عمر', 'وبايدوللاه': 'عبيد الله', 'وممو': 'أم',
    'ابباس': 'عباس', 'ال واليد': 'الوليد', 'ان نارسي': 'النرسي',
    'ال اسواد': 'الأسود', 'ال باصري': 'البصري', 'غازياه': 'غزية',
    'داستاواي': 'الدستوائي', 'ساللام': 'سلام', 'هاشيم': 'هاشم', 'قاسيم': 'القاسم',
    'ال هاريث': 'الحارث', 'بيشر': 'بشر', 'موفادلدلال': 'المفضل', 'ال ماهري': 'المهري',
    'سابراه': 'سبرة', 'صعليه': 'صالح', 'بوجايد': 'بجيد', 'وماراه': 'عمارة',
    'شيهاب': 'شهاب', 'ابو بكر': 'أبي بكر', 'أبو بكر': 'أبي بكر',
    'أبو قاتاداه': 'أبي قتادة', 'أبو عامر': 'أبي عامر', 'أبو سوهايل': 'أبي سهيل',
    'أبو ان نادلير': 'أبو النضر', 'أبو نادلر': 'أبو النضر', 'أبو فارواه': 'أبو فروة',
    'ال': 'ال', 'ال ': 'ال',
}

def phonetic_skeleton(s):
    s = strip_diacritics(s)
    s = re.sub(r'[,\-\.\"\'\`\u200f\u200e،؛:]', ' ', s)
    s = re.sub(r'(?:^|\s)ا[لتثدذرزسشصضطظعغفقكلمنهوي]?', ' ', s)
    s = s.replace('ابو', 'اب').replace('أبو', 'اب').replace('أبي', 'اب').replace('ابي', 'اب').replace('ابن', 'بن')
    trans = str.maketrans({
        'أ': '', 'إ': '', 'آ': '', 'ا': '', 'ء': '', 'ئ': '', 'ؤ': '', 'ع': '', 'غ': 'غ',
        'ى': 'ي', 'ي': '', 'و': '',
        'ة': 'ه', 'ه': 'ه', 'ح': 'ه', 'خ': 'ه',
        'ت': 'ت', 'ط': 'ت',
        'د': 'د', 'ض': 'د', 'ذ': 'د', 'ظ': 'د',
        'س': 'س', 'ص': 'س', 'ث': 'س',
        'ق': 'ك', 'ك': 'ك',
        'ز': 'ز', 'ج': 'ج',
    })
    s = s.translate(trans)
    s = re.sub(r'(.)\1+', r'\1', s)
    return re.sub(r'\s+', '', s)

SPLIT_SANAD_RE = re.compile(r'(?:\s+|^)(?:حدثنا|حدثني|أخبرنا|أخبرني|أنبأنا|أنبأني|نا|ثنا|عن|سمعت|سمع|سألت|قال|وحدثنا|وحدثني|وأخبرنا|وأخبرني)(?:\s+|$)')

def clean_extracted_ar(cand):
    cand = re.sub(r'^(?:حدثنا|حدثني|أخبرنا|أخبرني|أنبأنا|أنبأني|سمعت|سمع|وحدثنا|وحدثني|وأخبرنا|وأخبرني)\s+', '', cand).strip()
    cand = re.sub(r'\s+(?:رضي الله.*|واللفظ له.*|وغير واحد.*|قالوا.*|وكان قد.*|أنه.*)$', '', cand).strip()
    return cand.strip(' ،؛:.')

def pre_normalize_kinship(na):
    s = na.replace(',', ' ')
    for k, v in sorted(KINSHIP_MAP.items(), key=lambda x: -len(x[0])):
        s = s.replace(k, v)
    for k, v in sorted(TOKEN_AR_MAP.items(), key=lambda x: -len(x[0])):
        s = s.replace(k, v)
    return re.sub(r'\s+', ' ', s).strip()

def extract_from_arabic(arabic_text, na):
    norm_na = pre_normalize_kinship(na)
    head = strip_diacritics(arabic_text[:700])
    parts = [clean_extracted_ar(p) for p in SPLIT_SANAD_RE.split(head)]
    sk_na = phonetic_skeleton(norm_na)
    if len(sk_na) < 4:
        return None
    best_c, best_r = None, 0.0
    for c in parts:
        if not (3 <= len(c) <= 75) or len(c.split()) > 9:
            continue
        sk_c = phonetic_skeleton(c)
        if not sk_c:
            continue
        r = SequenceMatcher(None, sk_na, sk_c).ratio()
        if r > best_r:
            best_r = r
            best_c = c
    if best_r >= 0.78 and best_c and not re.search(r'[^\u0600-\u06FF\sﷺ\(\)/]', best_c):
        return best_c
    return None

fixed_comma = 0
removed_matan = 0

for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        hid = h['id']
        if hid == 39916 and 'Kl Mfṣl' in str(h.get('rawi_awal', '')):
            h['rawi_awal'] = "Buraidah raḍiyallāhu 'anhu"
            changed = True
        new_sanad = []
        for n in h.get('sanad', []):
            na = str(n.get('name_ar', ''))
            # Remove matan fragment glued into sanad in ID 39916
            if hid == 39916 and 'كل مفصل' in na:
                removed_matan += 1
                changed = True
                continue
            if re.search(r'[^\u0600-\u06FF\sﷺ\(\)/]', na):
                cand = extract_from_arabic(h.get('arabic', ''), na)
                if cand:
                    n['name_ar'] = cand
                else:
                    cleaned = pre_normalize_kinship(na)
                    # Strip any remaining non-Arabic punctuation
                    cleaned = re.sub(r'[^\u0600-\u06FF\sﷺ\(\)/]', ' ', cleaned)
                    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
                    n['name_ar'] = cleaned if cleaned else na
                fixed_comma += 1
                changed = True
            new_sanad.append(n)
        if changed:
            h['sanad'] = new_sanad

    if changed:
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        base = os.path.basename(p).replace('.json', '')
        js_path = os.path.join('chunks', base + '.js')
        num = base.split('_')[1]
        with open(js_path, 'w', encoding='utf-8') as f:
            f.write(f"window.HADIS_CHUNK_{num} = ")
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            f.write(";")

print(f"Tahap 25ad selesai: fixed_comma={fixed_comma}, removed_matan={removed_matan}")
