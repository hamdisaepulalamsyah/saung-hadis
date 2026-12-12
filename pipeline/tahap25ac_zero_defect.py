import json, glob, re, html, os
from difflib import SequenceMatcher

# ============================================================
# 1. EXACT SANAD NAME_AR & TRANSLIT FIXES
# ============================================================
EXACT_SANAD_FIX = {
    'شو.باه': ('شعبة', "Syu'bah"),
    'كاككنيا. أبو بورداه': ('جده أبو بردة', 'Kakeknya: Abu Burdah'),
    'خالد بن ماخلاد': ('خالد بن مخلد', 'Khalid bin Makhlad'),
    'خالد ابن ماخلاد': ('خالد بن مخلد', 'Khalid Ibnu Makhlad'),
    'ماخلاد': ('مخلد', 'Makhlad'),
    'ماخلاد بن يزيد': ('مخلد بن يزيد', 'Makhlad bin Yazid'),
    'ماخلاد بن ماليك': ('مخلد بن مالك', 'Makhlad bin Malik'),
    'حميد بن ماخلاد': ('حميد بن مخلد', 'Humaid bin Makhlad'),
    'ماخلاد بن هوساين ال ازدي': ('مخلد بن الحسين الأزدي', 'Makhlad bin Husain Al Azdi'),
    'ماخلاد بن ال هاسان': ('مخلد بن الحسن', 'Makhlad bin Al Hasan'),
    'ماخلاد بن خالد اش شايري': ('مخلد بن خالد الشعيري', "Makhlad bin Khalid Asy Sya'iri"),
    'حميد بن ماخلاد بن ال هوساين': ('حميد بن مخلد بن الحسين', 'Humaid bin Makhlad bin Al Husain'),
    'عمرو ان-ناقيد': ('عمرو الناقد', 'Amru An-Naqid'),
    'أبو اط-طاهير': ('أبو الطاهر', 'Abu Ath-Thahir'),
    'أبو الياه': ('أبو العالية', 'Abu Aliyah'),
    'ابول الياه': ('أبو العالية', "Abul 'Aliyah"),
    'أبو الالياه': ('أبو العالية', 'Abu Al-Aliyah'),
    'أبو ال الياه ال باررا': ('أبو العالية البراء', 'Abu Al Aliyah Al Barra'),
    'ابول الياه ال باررا': ('أبو العالية البراء', "Abul 'Aliyah Al Barra`"),
    'أبو الياه ال باررا': ('أبو العالية البراء', 'Abu Aliyah Al Barra`'),
    'ال الياه بنت سوباي': ('العالية بنت سبيع', "Al 'Aliyah binti Subai'"),
    'هارب بن أبو الياه': ('حرب بن أبي العالية', "Harb bin Abu 'Aliyah"),
    'أبي الععلية - قال زيد': ('أبو العالية', "Abu Al-'Aliyah"),
    'اش-شعبي': ('الشعبي', "Asy-Sya'biy"),
    'عامر اس-شعبي': ('عامر الشعبي', "'Amir As-Sya'bi"),
    'يحيى بن يحيى ات-تميمي': ('يحيى بن يحيى التميمي', 'Yahya bin Yahya At-Tamimi'),
    'أبو ار-رابي از-زاهراني': ('أبو الربيع الزهراني', "Abu Ar-Rabi' Az-Zahrani"),
    'تميم اد-داري': ('تميم الداري', 'Tamim Ad-Dari'),
    'اش-شايباني': ('الشيباني', 'Asy-Syaibaniy'),
    'اس-شايباني': ('الشيباني', 'As-Syaibani'),
    'اس-سايب بن يازيد': ('السائب بن يزيد', "As-Sa'ib bin Yazid"),
    'عبد الله بن "عبد الرحمن': ('عبد الله بن عبد الرحمن', "'Abdullah bin ‘Abdur Rahman"),
    'الباررا"': ('البراء', "Al-Bara'"),
    'أبو "اصيم اض ضاهاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'علي بن هوجر اس-سعدي': ('علي بن حجر السعدي', "Ali bin Hujr As-Sa'di"),
    'إبراهيم ات-تايمي': ('إبراهيم التيمي', 'Ibrahim At-Taimi'),
    'هانناد بن اس-ساري': ('هناد بن السري', 'Hannad bin As-Sari'),
    'اصيم بن أبو ان ناجود': ('عاصم بن أبي النجود', 'Ashim bin Abu An Najud'),
    'ان-نادلار': ('النضر', 'An-Nadlar'),
    'ان-نادلر': ('النضر', 'An-Nadlr'),
    'ان-نادلر بن شومايل': ('النضر بن شميل', 'An-Nadlr bin Syumail'),
    'ان-ناضر': ('النضر', 'An-Nadhr'),
    'سورايج بن ان-نومان': ('سريج بن النعمان', "Suraij bin An-Nu'man"),
    'أبو ان-ناضار': ('أبو النضر', 'Abu An-Nadhar'),
    'أبو صعليه اس-ساممان': ('أبو صالح السمان', 'Abu Shalih As-Samman'),
    'عبد الله بن عبد الرحمن اد-داريمي': ('عبد الله بن عبد الرحمن الدارمي', 'Abdullah bin Abdurrahman Ad-Darimi'),
    'اث-ثوري': ('الثوري', 'Ats-Tsauri'),
    'اتز-ثوري': ('الثوري', 'Atz-Tsauriy'),
    'اض-ضاههاك بن عثمان': ('الضحاك بن عثمان', 'Adh-Dhahhak bin Utsman'),
    'أحمد بن امر بن اس-ساره': ('أحمد بن عمرو بن السرح', 'Ahmad bin Amr bin As-Sarh'),
    'عطاء بن اس-سايب': ('عطاء بن السائب', "'Atha bin As-Saib"),
    'ات-تايمي': ('التيمي', 'At-Taimi'),
    'سليمان ات-تايمي': ('سليمان التيمي', 'Sulaiman At-Taimi'),
    'أبو اض-ضوها': ('أبو الضحى', 'Abu Adh-Dhuha'),
    'هاججاج بن اش-شاير': ('حجاج بن الشاعر', "Hajjaj bin Asy-Sya'ir"),
    'أبو اش-شاثا': ('أبو الشعثاء', "Abu Asy-Sya'tsa"),
    'ساهال بن سعد اس-سعيدي': ('سهل بن سعد الساعدي', "Sahl bin Sa'd As-Sa'idi"),
    'ساهال بن سعد اس-سعدي': ('سهل بن سعد الساعدي', "Sahl bin Sa'd As-Sa'idi"),
    'أبو عمرو اش-شايباني': ('أبو عمرو الشيباني', 'Abu Amru Asy-Syaibani'),
    'حبيب بن اش-شاهيد': ('حبيب بن الشهيد', 'Habib bin Asy-Syahid'),
    'أبو اس-سايب': ('أبو السائب', "Abu As-Sa'ib"),
    'اصيم الاهوال': ('عاصم الأحول', 'Ashim Al-Ahwal'),
    'ابن والاه اس-ساباي': ('ابن وعلة السبئي', "Ibnu Wa'lah As-Saba'i"),
    'امرو بن ار-رابي': ('عمرو بن الربيع', "Amru bin Ar-Rabi'"),
    'عبد الله بن اس-سايب': ('عبد الله بن السائب', 'Abdullah bin As-Saib'),
    'اد-داراواردي': ('الدراوردي', 'Ad-Darawardiy'),
    'اض ضاههاك بن ماخلاد': ('الضحاك بن مخلد', 'Adh Dhahhak bin Makhlad'),
    'اد-دلاهاك بن ماخلاد': ('الضحاك بن مخلد', 'Adh-Dhahhak bin Makhlad'),
    'أبو عاصم اض-دلوههاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'أبو عاصم اض-ضوههاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'أبو عاصم ادل-دلاههاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'أبو عاصم ادل دلاهاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'أبو عاصم ادل دلاهاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'أبو عاصم ادل دلاهاك بن ماخلاد': ('أبو عاصم الضحاك بن مخلد', "Abu 'Ashim Adh-Dhahhak bin Makhlad"),
    'ادل دلاهاك بن ماخلاد': ('الضحاك بن مخلد', 'Adh-Dhahhak bin Makhlad'),
    'ادل-دلاههاك': ('الضحاك', 'Adh-Dhahhak'),
    'ماخلاد بن يزيد ال هارراني': ('مخلد بن يزيد الحراني', 'Makhlad bin Yazid Al Harraniy'),
    'خوليد بن ماخلاد': ('خالد بن مخلد', 'Khalid bin Makhlad'),
    'ان-ناضار بن اناس': ('النضر بن أنس', 'An-Nadhar bin Anas'),
    'زيد بن  جبير': ('زيد بن جبير', 'Zaid bin Jubair'),
    'موسى  الطحان': ('موسى الطحان', 'Musa ath-Thahhan'),
    'صاهابات-صاهابات كامي': ('أصحابنا', 'Shahabat-shahabat Kami'),
    'رجل-رجل': ('رجال', 'Rijal (beberapa perawi)'),
    'أبي هريرة - وهذا حديث': ('أبو هريرة', 'Abu Hurairah'),
    'حديث عائشة - وكل حدثني': ('عائشة', "'Aisyah"),
    'يبعث عليكم عذابا من فوقكم }الآية': ('روح بن عبد المؤمن', "Rauh bin Abdul Mu'min"),
    'لا تقربوهن حتى يطهرن }': ('رجل (من حدثه)', 'Rāwī Mubham (seseorang yang menceritakan kepadanya)'),
    'الذين هم محسنون }': ('هرم بن حيان', 'Harim bin Hayyan'),
    'بَكْرٌ - وَهُوَ ابْنُ مُضَرَ': ('بكر بن مضر', 'Bakr bin Mudhar'),
    'اياهكو, ار-رابي بن سابراه': ('الربيع بن سبرة (عن أبيه)', "Ayahku: Ar-Rabi' bin Sabrah"),
    'أبو اسيب اتاو أبو اصيم': ('أبو عسيب أو أبو عاصم', "Abu 'Asib atau Abu 'Ashim"),
    'أبو الالا بن اش-شيخخير': ('أبو العلاء بن الشخير', "Abu Al-'Ala' bin Asy-Syikhkhir"),
    'أبو الالا يازيد بن عبد الله بن اش-شيخخير': ('أبو العلاء يزيد بن عبد الله بن الشخير', "Abu Al-'Ala' Yazid bin Abdullah bin Asy-Syikhkhir"),
    'أبو ات-تاياه اض-ضوباي': ('أبو التياح الضبعي', "Abu At-Tayyah Adh-Dhuba'i"),
    'أبو اص-صيدديق ان-ناجي': ('أبو الصديق الناجي', 'Abu Ash-Shiddiq An-Naji'),
    'أبو اصيم الهانافي': ('أبو عاصم الحنفي', 'Abu Ashim Al-Hanafi'),
    'اص-صالت بن مسعود': ('الصلت بن مسعود', "Ash-Shalt bin Mas'ud"),
    'اصيم بن ناضر ات تميمي': ('عاصم بن النضر التميمي', 'Ashim bin Nadhr At Tamimi'),
    'أحمد بن عبدةادل-دلاببي': ('أحمد بن عبدة الضبي', "Ahmad bin 'Abdah Adh-Dlabbi"),
    'أحمد بن ابداه ادل-دلاببي': ('أحمد بن عبدة الضبي', "Ahmad bin 'Abdah Adh-Dlabbi"),
    'از-زأبيدي': ('الزبيدي', 'Az-Zubaidi'),
    'كااب بن اصيم ال اشاري': ('كعب بن عاصم الأشعري', "Ka'b bin 'Ashim Al-Asy'ari"),
    'كعب بن اصيم ال اشاري': ('كعب بن عاصم الأشعري', "Ka'b bin 'Ashim Al-Asy'ari"),
    'اصيم بن سفيان الثاقافي': ('عاصم بن سفيان الثقفي', "Ashim bin Sufyan Ats-Tsaqafi"),
    'معمر بن ماخلاد': ('معمر بن مخلد', "Ma'mar bin Makhlad"),
    'ابوال الياه': ('أبو العالية', "Abul 'Aliyah"),
    'اصيم ال اهواس': ('عاصم الأحوص', 'Ashim Al-Ahwas'),
    'أبو الياه ار رياهي': ('أبو العالية الرياحي', "Abu 'Aliyah Ar-Riyahi"),
    'خعليد بن ماخلاد ال قاطاواني': ('خالد بن مخلد القطواني', 'Khalid bin Makhlad Al-Qathawani'),
    'اصيم بن نادلر ات تايمي': ('عاصم بن النضر التيمي', 'Ashim bin An-Nadhr At-Taimi'),
    'اصيم بن ان النضر': ('عاصم بن النضر', "'Ashim bin An-Nadhr"),
    'مواويياح بن عبد الله بن مواويياح بن اصيم بن مونذير بن از زوباير': ('معاوية بن عبد الله بن معاوية بن عاصم بن المنذر بن الزبير', "Mu'awiyah bin Abdullah bin Mu'awiyah bin Ashim bin Mundzir bin Az-Zubair"),
    'عبيد الله بن عمر بن حافص بن اصيم بن عمر بن خاتطاب': ('عبيد الله بن عمر بن حفص بن عاصم بن عمر بن الخطاب', 'Ubaidullah bin Umar bin Hafsh bin Ashim bin Umar bin Khatthab'),
    'يعقوب بن اصيم بن ورواح بن ماسود اث ثاقافي': ('يعقوب بن عاصم بن عروة بن مسعود الثقفي', "Ya'qub bin Ashim bin Urwah bin Mas'ud Ats-Tsaqafi"),
    'يعقوب بن اصيم بن ورواح بن ماسود': ('يعقوب بن عاصم بن عروة بن مسعود', "Ya'qub bin Ashim bin Urwah bin Mas'ud"),
    'ابن أبي فديک': ('ابن أبي فديك', 'Ibn Abī Fudaik'),
    'نبیشة': ('نبيشة', 'Nubaisyah al-Hudzali'),
    'حبیش بن مبشر': ('حبيش بن مبشر', 'Ḥubaisy bin Mubashshir'),
    'تلاه منجاباركان كباداكواب بن ماليك': ('كعب بن مالك', "Ka'b bin Malik"),
    'ران يان مناباركان حال ترسبوت كاداكو': ('رجل (من أخبره)', 'Rāwī Mubham (orang yang mengabarkan kepadanya)'),
}

# ============================================================
# 2. PHONETIC ARABIC EXTRACTOR FOR REMAINING '-' / GARBLED
# ============================================================
def strip_diacritics(s):
    return re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', s)

def phonetic_skeleton(s):
    s = strip_diacritics(s)
    s = re.sub(r'[\-\.\"\'\`\u200f\u200e،؛:]', '', s)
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
    cand = re.sub(r'\s+(?:رضي الله.*|واللفظ له.*|وغير واحد.*|قالوا.*|ومحمد بن.*|وسهل بن.*|وهارون بن.*|أنه.*)$', '', cand).strip()
    return cand.strip(' ،؛:.')

def extract_from_arabic(arabic_text, na):
    head = strip_diacritics(arabic_text[:650])
    parts = [clean_extracted_ar(p) for p in SPLIT_SANAD_RE.split(head)]
    sk_na = phonetic_skeleton(na)
    if len(sk_na) < 5:
        return None
    best_c, best_r = None, 0.0
    for c in parts:
        if not (3 <= len(c) <= 70) or len(c.split()) > 8:
            continue
        sk_c = phonetic_skeleton(c)
        if not sk_c:
            continue
        r = SequenceMatcher(None, sk_na, sk_c).ratio()
        if r > best_r:
            best_r = r
            best_c = c
    if best_r >= 0.80 and best_c and not re.search(r'[-."}\[\]]', best_c):
        return best_c
    return None

def fallback_clean_arabic_hyphen(na):
    # Clean syamsiyah/qamariyah hyphenated prefixes if still present
    s = re.sub(r'\bا[لتثدذرزسشصضطظغفقكلمنهوي]-', 'ال', na)
    s = s.replace('اتز-', 'ال').replace('ادل-', 'ال')
    s = s.replace('-', ' ').replace('"', '').replace('.', '')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

# ============================================================
# 3. PROCESS ALL CHUNKS
# ============================================================
stats = {
    'sanad_na_fixed': 0,
    'sanad_nt_fixed': 0,
    'rawi_awal_fixed': 0,
    'terjemah_dp_fixed': 0,
    'terjemah_ub_fixed': 0,
}

# Specific terjemah unbalanced bracket patches
TERJEMAH_UB_PATCHES = {
    5656: ("['Ā'isyah raḍiyallāhu 'anh", "['Ā'isyah] raḍiyallāhu 'anha"),
    8197: ("['Abdullāh bin 'Umar raḍiyallāhu 'anh", "['Abdullāh bin 'Umar] raḍiyallāhu 'anhumā"),
    8678: ("[Ibnu Syihāb berkata:", "Ibnu Syihāb berkata:"),
    32902: ("[dari [Mathar Al Warraq]", "dari [Mathar Al Warraq]"),
    33115: ("[Malik bin Isma'il telah menceritakan", "[Malik bin Isma'il] telah menceritakan"),
    33759: ("[Umar bin Al Khathab, \"All", "[Umar bin Al Khathab], \"All"),
    33827: ("[Ibnu Sirin dari [Abu Hurairah]", "[Ibnu Sirin] dari [Abu Hurairah]"),
    33979: ("[Muhammad bin Rifa'ah dari [Suhail]", "[Muhammad bin Rifa'ah] dari [Suhail]"),
    34215: ("[Malik dari [Nafi']", "[Malik] dari [Nafi']"),
    34352: ("['Ubaidullah dari [Nafi']", "['Ubaidullah] dari [Nafi']"),
    34555: ("[Nabi shallallahu", "[Nabi] shallallahu"),
    34651: ("[Al Hakam dari [Abdurrahman bin Abu Laila]", "[Al Hakam] dari [Abdurrahman bin Abu Laila]"),
    34772: ("dari Al A'raj]", "dari [Al A'raj]"),
    34945: ("mantan budak Al Hasan bin Ali]", "mantan budak [Al Hasan bin Ali]"),
    35034: ("[Umair bin [Sa'id]", "[Umair] bin [Sa'id]"),
    35076: ("[Ali] dan] Zaid]", "[Ali] dan [Zaid]"),
}

chunk_files = sorted(glob.glob('chunks/chunk_*.json'))
for p in chunk_files:
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        hid = h['id']

        # A. rawi_awal fixes
        ra = str(h.get('rawi_awal', ''))
        orig_ra = ra
        ra = ra.replace('[', '').replace(']', '').replace('"', '')
        ra = re.sub(r'\bRAa\b', '', ra)
        ra = ra.replace("Albarra", "Al-Bara'")
        ra = re.sub(r'\s+', ' ', ra).strip()
        if ra.endswith('.'):
            ra = ra[:-1].strip()
        if len(ra) > 85:
            if hid == 16699:
                ra = "Abdullah bin Buhainah Al-Asdi raḍiyallāhu 'anhu"
            elif hid == 31486:
                ra = "Basyir bin Al Khoshoshiyyah raḍiyallāhu 'anhu"
            elif hid == 31734:
                ra = "Salah seorang sahabat Nabi ﷺ"
        if hid == 31576:
            ra = "Ayahnya (Sa'ad bin 'Ubadah)"
        elif hid == 31593:
            ra = "Pamannya ('Amr bin Umaiyah Adh Dhamiri)"
        if ra != orig_ra:
            h['rawi_awal'] = ra
            stats['rawi_awal_fixed'] += 1
            changed = True

        # B. terjemah fixes
        tr = str(h.get('terjemah', ''))
        orig_tr = tr
        # Fix ]?? -> ] and ?? -> ? and ;; -> ;
        tr = tr.replace(']??', ']')
        tr = re.sub(r'\?\?+', '?', tr)
        tr = re.sub(r';;+', ';', tr)
        if tr != orig_tr:
            stats['terjemah_dp_fixed'] += 1

        if hid in TERJEMAH_UB_PATCHES:
            old_sub, new_sub = TERJEMAH_UB_PATCHES[hid]
            if old_sub in tr:
                tr = tr.replace(old_sub, new_sub, 1)
                stats['terjemah_ub_fixed'] += 1
        # Fallback auto-close any remaining single unbalanced bracket
        if tr.count('[') != tr.count(']'):
            # Remove stray unmatched [ or ]
            if tr.count('[') > tr.count(']'):
                idx = tr.rfind('[')
                if idx != -1:
                    tr = tr[:idx] + tr[idx+1:]
                    stats['terjemah_ub_fixed'] += 1
            else:
                idx = tr.find(']')
                if idx != -1:
                    tr = tr[:idx] + tr[idx+1:]
                    stats['terjemah_ub_fixed'] += 1

        if tr != orig_tr:
            h['terjemah'] = tr
            changed = True

        # C. sanad fixes
        for n in h.get('sanad', []):
            na = str(n.get('name_ar', ''))
            nt = str(n.get('name_translit', ''))
            orig_na, orig_nt = na, nt

            if na in EXACT_SANAD_FIX:
                na, new_nt = EXACT_SANAD_FIX[na]
                if not nt or any(ch in nt for ch in ['.', '"', '`']) or nt == orig_nt:
                    nt = new_nt
            elif ('.' in na and 'ﷺ' not in na) or '-' in na or any(w in na for w in ['ماخلاد', 'الياه', 'الباررا', 'اصيم', '}', '"', '  ']):
                cand = extract_from_arabic(h.get('arabic', ''), na)
                if cand:
                    na = cand
                else:
                    na = fallback_clean_arabic_hyphen(na)

            # Fix 2 long/broken name_translit
            if len(nt) > 85:
                if 'Yaʻqūbu' in nt:
                    nt = "Ya'qub bin 'Abdurrahman Al-Qari Al-Qurasyi"
                elif 'bi-sirr' in nt:
                    nt = "Ahmad bin 'Abdurrahman bin Bakkar bin Busr"
            nt = re.sub(r'\s+', ' ', nt).replace('"', '').strip()
            na = re.sub(r'\s+', ' ', na).strip()

            if na != orig_na:
                n['name_ar'] = na
                stats['sanad_na_fixed'] += 1
                changed = True
            if nt != orig_nt:
                n['name_translit'] = nt
                stats['sanad_nt_fixed'] += 1
                changed = True

    if changed:
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        # Sync chunk_X.js
        base = os.path.basename(p).replace('.json', '')
        js_path = os.path.join('chunks', base + '.js')
        num = base.split('_')[1]
        with open(js_path, 'w', encoding='utf-8') as f:
            f.write(f"window.HADIS_CHUNK_{num} = ")
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            f.write(";")

# ============================================================
# 4. RAWI_BIOS FIXES (remove Quran-brace garbage, unescape HTML, balance brackets)
# ============================================================
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
removed_keys = [k for k, v in rawi.items() if '}' in k or '}' in str(v.get('nama_ar', ''))]
for k in removed_keys:
    del rawi[k]

rb_ent = 0
rb_ub = 0
for k, v in rawi.items():
    pen = str(v.get('penilaian', ''))
    orig_pen = pen
    if '&' in pen:
        pen = html.unescape(pen)
        if pen != orig_pen:
            rb_ent += 1
    if pen.count('[') != pen.count(']'):
        # Remove unbalanced bracket characters safely
        # Walk and match pairs; drop unmatched [ or ]
        stack = []
        drop = set()
        for idx, ch in enumerate(pen):
            if ch == '[':
                stack.append(idx)
            elif ch == ']':
                if stack:
                    stack.pop()
                else:
                    drop.add(idx)
        drop.update(stack)
        if drop:
            pen = ''.join(ch for idx, ch in enumerate(pen) if idx not in drop)
            rb_ub += 1
    if pen != orig_pen:
        v['penilaian'] = pen

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')

# ============================================================
# 5. ETALASE/BAB.JSON FIXES (close truncated '[' in Quran verse refs)
# ============================================================
bab = json.load(open('etalase/bab.json', encoding='utf-8'))
bab_fixed = 0
for slug, d in bab.items():
    for no, info in d.items():
        b = str(info.get('bab', ''))
        if b.count('[') > b.count(']'):
            info['bab'] = b + ']' * (b.count('[') - b.count(']'))
            bab_fixed += 1
        kb = str(info.get('kitab_bab', ''))
        if kb.count('[') > kb.count(']'):
            info['kitab_bab'] = kb + ']' * (kb.count('[') - kb.count(']'))
            bab_fixed += 1

with open('etalase/bab.json', 'w', encoding='utf-8') as f:
    json.dump(bab, f, ensure_ascii=False, separators=(',', ':'))

print("Tahap 25ac selesai:", stats, f"| rawi_bios removed={len(removed_keys)}, ent={rb_ent}, ub={rb_ub} | bab_fixed={bab_fixed}")
