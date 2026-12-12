import json, glob, re, os
from difflib import SequenceMatcher

def strip_diacritics(s):
    return re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', s)

# Multi-word & prefix replacements first
PHRASE_MAP = [
    ('ال هاسان', 'الحسن'), ('ال حاسان', 'الحسن'), ('ال هوساين', 'الحسين'),
    ('ال قاسيم', 'القاسم'), ('ال واليد', 'الوليد'), ('ال اسواد', 'الأسود'),
    ('ال باصري', 'البصري'), ('ال انصاري', 'الأنصاري'), ('ال ماهري', 'المهري'),
    ('ال مونبايث', 'المنبعث'), ('ال هاريث', 'الحارث'), ('ال هاميد', 'الحميد'),
    ('ال موغييراه', 'المغيرة'), ('ال مونكادير', 'المنكدر'), ('ال اوازاي', 'الأوزاعي'),
    ('ال ااماش', 'الأعمش'), ('ال ازدي', 'الأزدي'), ('ال ماديني', 'المديني'),
    ('ال كوفي', 'الكوفي'), ('ال ماككي', 'المكي'), ('ال مواطي', 'الموطأ'),
    ('ابن أبو ومار', 'ابن أبي عمر'), ('ابن ومار', 'ابن عمر'), ('ابن ابباس', 'ابن عباس'),
    ('وممو سلمة', 'أم سلمة'), ('وممو حبيبة', 'أم حبيبة'), ('وممو الدرداء', 'أم الدرداء'),
    ('وممو عطية', 'أم عطية'), ('وممو كولثوم', 'أم كلثوم'), ('وممو', 'أم'),
    ('اناك ساوداراكو', 'ابن أخي'), ('ساودارا داري', 'أخو'), ('ابول', 'أبو ال'),
    ('أبو وبايداه', 'أبو عبيدة'), ('أبو وايل', 'أبو وائل'), ('أبو صعليه', 'أبو صالح'),
    ('أبو مووسى', 'أبو موسى'), ('أبو بورداه', 'أبو بردة'), ('أبو قيلاباه', 'أبو قلابة'),
    ('أبو قاتاداه', 'أبو قتادة'), ('أبو بيشر', 'أبو بشر'), ('أبو زوباير', 'أبو الزبير'),
    ('أبو سوهايل', 'أبو سهيل'), ('أبو هامزا', 'أبو حمزة'), ('أبو هامزاه', 'أبو حمزة'),
    ('أبو سالاماه', 'أبو سلمة'), ('أبو عوانة', 'أبو عوانة'), ('أبو يوسوف', 'أبو يوسف'),
]

WORD_MAP = {
    'قاتاداه': 'قتادة', 'هاسان': 'الحسن', 'ابباس': 'عباس', 'هاججاج': 'حجاج',
    'كاككنيا': 'جده', 'باماننيا': 'عمه', 'يبونيا': 'أمه', 'ساودارا': 'أخو',
    'اناك': 'ابن', 'ماولا': 'مولى', 'ومار': 'عمر', 'بيشر': 'بشر',
    'سوهايل': 'سهيل', 'قاسيم': 'القاسم', 'يازيد': 'يزيد', 'ماليك': 'مالك',
    'سولايمان': 'سليمان', 'هوساين': 'الحسين', 'اوتسمان': 'عثمان', 'جوبير': 'جبير',
    'مووسى': 'موسى', 'اسمايل': 'إسماعيل', 'هارب': 'حرب', 'فارواه': 'فروة',
    'سينان': 'سنان', 'هافص': 'حفص', 'داستاواي': 'الدستوائي', 'ساللام': 'سلام',
    'هاشيم': 'هاشم', 'موفادلدلال': 'المفضل', 'سابراه': 'سبرة', 'بوجايد': 'بجيد',
    'وماراه': 'عمارة', 'غازياه': 'غزية', 'نادلير': 'النضر', 'وبايدوللاه': 'عبيد الله',
    'شيهاب': 'شهاب', 'هانناد': 'هناد', 'سورايج': 'سريج', 'ساهال': 'سهل',
    'مونذير': 'المنذر', 'تايمي': 'التيمي', 'شايباني': 'الشيباني', 'ثاقافي': 'الثقفي',
    'باصري': 'البصري', 'انصاري': 'الأنصاري', 'داريمي': 'الدارمي', 'تارميذي': 'الترمذي',
    'ماخلاد': 'مخلد', 'الباررا': 'البراء', 'ابول': 'أبو ال', 'حاشيم': 'هشيم',
    'ميقسام': 'مقسم', 'حاوذاح': 'حوذة', 'كااب': 'كعب', 'ماباد': 'معبد',
    'نومان': 'نعمان', 'جارياه': 'جارية', 'زوباير': 'الزبير', 'شوبا': 'شعبة',
    'مانصور': 'منصور', 'سوفياان': 'سفيان', 'يمران': 'عمران', 'خاليد': 'خالد',
    'زاكاريا': 'زكريا', 'يونوس': 'يونس', 'فازاري': 'الفزاري', 'هامداني': 'الهمداني',
    'مايساراه': 'ميسرة', 'حارمالاح': 'حرملة', 'قوتايباح': 'قتيبة', 'خاتطاب': 'الخطاب',
}

FAKE_AR_WORDS = set(WORD_MAP.keys()) | {'وممو'}

def apply_phrase_word_map(s):
    for k, v in PHRASE_MAP:
        if k in s:
            s = s.replace(k, v)
    toks = s.split()
    new_toks = [WORD_MAP.get(t, t) for t in toks]
    # Clean 'أبو ال <X>' -> 'أبو ال<X>'
    res = ' '.join(new_toks)
    res = re.sub(r'\bأبو ال ([^\s]+)', r'أبو ال\1', res)
    res = re.sub(r'\bال ([^\s]+)', r'ال\1', res)
    return re.sub(r'\s+', ' ', res).strip()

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

def extract_from_arabic(arabic_text, na):
    norm = apply_phrase_word_map(na)
    head = strip_diacritics(arabic_text[:700])
    parts = [clean_extracted_ar(p) for p in SPLIT_SANAD_RE.split(head)]
    sk_na = phonetic_skeleton(norm)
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
    if best_r >= 0.82 and best_c and not re.search(r'[^\u0600-\u06FF\sﷺ\(\)/]', best_c):
        if not (set(best_c.split()) & FAKE_AR_WORDS):
            return best_c
    return None

# 1. Process all chunks
sanad_fixed = 0
for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        for n in h.get('sanad', []):
            na = str(n.get('name_ar', ''))
            if set(na.split()) & FAKE_AR_WORDS:
                mapped = apply_phrase_word_map(na)
                # Prefer exact matan extraction if still uncertain or multi-word
                if set(mapped.split()) & FAKE_AR_WORDS or len(na.split()) >= 2:
                    cand = extract_from_arabic(h.get('arabic', ''), mapped)
                    if cand:
                        mapped = cand
                if mapped != na:
                    n['name_ar'] = mapped
                    sanad_fixed += 1
                    changed = True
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

# 2. Process rawi_bios.json & .js
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
rb_fixed = 0
rb_nama_fixed = 0
# Clean '?' in key 'Abdullah bin Yazid? bin Miqsam Ats Tsaqafi'
if 'Abdullah bin Yazid? bin Miqsam Ats Tsaqafi' in rawi:
    v = rawi.pop('Abdullah bin Yazid? bin Miqsam Ats Tsaqafi')
    v['nama'] = 'Abdullah bin Yazid bin Miqsam Ats-Tsaqafi'
    rawi['Abdullah bin Yazid bin Miqsam Ats-Tsaqafi'] = v
    rb_nama_fixed += 1

for k, v in rawi.items():
    nar = str(v.get('nama_ar', ''))
    if set(nar.split()) & FAKE_AR_WORDS:
        v['nama_ar'] = apply_phrase_word_map(nar)
        rb_fixed += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')

print(f"Tahap 25ae selesai: sanad_fixed={sanad_fixed}, rawi_bios_ar_fixed={rb_fixed}, rawi_bios_nama_fixed={rb_nama_fixed}")
