import json, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

PHRASE_REPLACEMENTS = [
    ('قال الحافظ فى التقريب :', 'al-Ḥāfiẓ (Ibnu Ḥajar) dalam at-Taqrīb berkata:'),
    ('قال الحافظ في التقريب :', 'al-Ḥāfiẓ (Ibnu Ḥajar) dalam at-Taqrīb berkata:'),
    ('قال بن حبان فى الثقات :', 'Ibnu Ḥibbān dalam ats-Tsiqāt berkata:'),
    ('قال ابن حبان في الثقات :', 'Ibnu Ḥibbān dalam ats-Tsiqāt berkata:'),
    ('قال ابن عبد البر :', 'Ibnu ‘Abdil Barr berkata:'),
    ('قال ابن عبد البر  :', 'Ibnu ‘Abdil Barr berkata:'),
    ('قال أبو حاتم :', 'Abū Ḥātim berkata:'),
    ('قال ابن سعد :', 'Ibnu Sa‘d berkata:'),
    ('وقال ابن حبان :', 'dan Ibnu Ḥibbān berkata:'),
    ('قال بعضهم :', 'sebagian ulama berkata:'),
    ('وقال بعضهم :', 'dan sebagian ulama berkata:'),
    ('والأول أثبت', 'dan pendapat pertama lebih kuat'),
    ('وهو أصح', 'dan pendapat ini lebih sahih'),
    ('قرية من قرى', 'sebuah desa di wilayah'),
    ('في ناحية', 'di wilayah'),
    ('في طريق مكة', 'di jalan menuju Mekkah'),
    ('بطريق مكة', 'di jalan menuju Mekkah'),
    ('على ميلين من', 'berjarak dua mil dari'),
    ('كان يسكن أرض', 'semula tinggal di wilayah'),
    ('ثم سكن', 'kemudian menetap di'),
    ('عند كنيسة جرجس', 'di dekat Gereja Jirjis'),
    ('كائنة الزنج', 'peristiwa pemberontakan Zanj'),
    ('ويقال :', 'dan dikatakan pula:'),
    ('وقيل :', 'ada yang menyebut:'),
    ('أو :', 'atau:'),
    ('مات ب', 'wafat di '),
    ('مات في', 'wafat di'),
    ('، أو ', ' atau '),
    ('، و', ', dan '),
    (' أو ', ' atau '),
]

PLACE_MAP = {
    'المدينة المنورة': 'Madinah al-Munawwarah',
    'المدينة': 'Madinah',
    'بالمدينة': 'di Madinah',
    'مكة': 'Mekkah',
    'بمكة': 'di Mekkah',
    'الكوفة': 'Kufah',
    'بالكوفة': 'di Kufah',
    'البصرة': 'Basrah',
    'بالبصرة': 'di Basrah',
    'الشام': 'Syam',
    'بالشام': 'di Syam',
    'دمشق': 'Damaskus',
    'بدمشق': 'di Damaskus',
    'مصر': 'Mesir',
    'بمصر': 'di Mesir',
    'بغداد': 'Baghdad',
    'ببغداد': 'di Baghdad',
    'حمص': 'Homs',
    'بحمص': 'di Homs',
    'المدائن': 'al-Madā’in',
    'بالمدائن': 'di al-Madā’in',
    'خراسان': 'Khurasan',
    'بخراسان': 'di Khurasan',
    'واسط': 'Wāsiṭ',
    'بواسط': 'di Wāsiṭ',
    'الري': 'ar-Rayy',
    'بالري': 'di ar-Rayy',
    'حران': 'Ḥarrān',
    'مرو': 'Marw',
    'الطائف': 'Thaif',
    'بالطائف': 'di Thaif',
    'الإسكندرية': 'Iskandariyah',
    'الرملة': 'Ramlah',
    'الرقة': 'Raqqah',
    'اليمامة': 'Yamamah',
    'فلسطين': 'Palestina',
    'بفلسطين': 'di Palestina',
    'الأردن': 'Yordania',
    'اليمن': 'Yaman',
    'باليمن': 'di Yaman',
    'صنعاء': 'Shan‘a',
    'المصيصة': 'al-Maṣṣīṣah',
    'فم الصلح': 'Fam aṣ-Ṣulḥ',
    'بئر ميمون': 'Sumur Maimūn',
    'عجلان': '‘Ajlān',
    'فيد': 'Faid',
    'درب القراديس': 'Darb al-Qarādīs',
    'الربذة': 'ar-Rabadzah',
    'بعمان': 'di Oman',
    'عمان': 'Oman',
    'بالأبواء': 'di al-Abwā’',
    'الأبواء': 'al-Abwā’',
    'أرمينية': 'Armenia',
    'بشغب': 'di Syaghb',
    'شغب': 'Syaghb',
    'كش': 'Kasy',
    'قرية الداركان': 'Desa ad-Dārakān',
    'ببرقة': 'di Barqah',
    'برقة': 'Barqah',
    'أريحا': 'Arīḥā (Jericho)',
    'الطرطوس': 'Ṭarṭūs',
    'طرسوس': 'Tharsus',
    'سكة بنانة': 'Sikkah Bunānah',
    'جهينة': 'Juhainah',
    'عسفان': '‘Usfān',
    'تنيس': 'Tinnīs',
    'بخلف': 'di Khalf',
    'بالثوبة': 'di ats-Tsawbah',
    'نيسابور': 'Naisabur',
    'أصبهان': 'Ashbahan',
    'بخارى': 'Bukhara',
    'سمرقند': 'Samarkand',
    'حلب': 'Halab',
    'عسقلان': 'Asqalan',
    'غزة': 'Gaza',
    'أنطاكية': 'Anthakiyah',
    'بيت المقدس': 'Baitul Maqdis',
    'تبوك': 'Tabuk',
    'خيبر': 'Khaibar',
    'مؤتة': 'Mu’tah',
    'القادسية': 'Qadisiyah',
    'صفين': 'Shiffin',
    'نهاوند': 'Nahawand',
    'تستر': 'Tustar',
    'أذربيجان': 'Azerbaijan',
    'سجستان': 'Sijistan',
    'هراة': 'Harah',
    'بلخ': 'Balkh',
    'البحرين': 'Bahrain',
    'الجزيرة': 'al-Jazirah',
    'إفريقية': 'Ifriqiyah',
    'الأندلس': 'Andalusia',
    'قرطبة': 'Kordoba',
    'القيروان': 'Qairawan',
    'الفسطاط': 'Fustat',
    'حلوان': 'Ḥulwān',
    'قزوين': 'Qazwin',
    'همذان': 'Hamadzan',
    'جرجان': 'Jurjan',
    'طبرستان': 'Thabaristan',
    'سيراف': 'Sīrāf',
    'شيراز': 'Syiraz',
    'الأهواز': 'Ahwaz',
    'الموصل': 'Mosul',
    'نصيبين': 'Naṣībīn',
    'ميافارقين': 'Mayyāfāriqīn',
    'ملطية': 'Malaṭyah',
    'أذنة': 'Adzanah',
    'عين زربة': '‘Ain Zarbah',
    'منبج': 'Manbij',
    'بالس': 'Bālis',
    'قنسرين': 'Qinnasrīn',
    'طبرية': 'Thabariyah',
    'بعلبك': 'Ba‘labak',
    'بيروت': 'Beirut',
    'صيدا': 'Shaida',
    'صور': 'Shūr',
    'عكا': '‘Akkā',
    'الطور': 'ath-Ṭūr',
    'مدين': 'Madyan',
    'جدة': 'Jeddah',
    'ينبع': 'Yanbu‘',
    'نجران': 'Najran',
    'زبيد': 'Zabīd',
    'عدن': 'Aden',
    'حضرموت': 'Hadhramaut',
    'مأرب': 'Ma’rib',
    'هجر': 'Hajar',
    'الأحساء': 'al-Aḥsā’',
    'القطيف': 'Qathif',
    'اليمامة': 'Yamamah',
    'حنين': 'Hunain',
    'بدر': 'Badr',
    'أحد': 'Uhud',
    'الحديبية': 'Hudaibiyah',
    'منى': 'Mina',
    'عرفة': 'Arafah',
    'مزدلفة': 'Muzdalifah',
    'وادي القرى': 'Wādī al-Qurā',
    'تيماء': 'Taimā’',
    'دومة الجندل': 'Dūmat al-Jandal',
    'الأنبار': 'al-Anbār',
    'الحيرة': 'al-Ḥīrah',
    'تكريت': 'Tikrit',
    'سامراء': 'Samarra',
    'بابل': 'Babil',
    'كرخ': 'Karkh',
    'الكرخ': 'al-Karkh',
    'عكبرا': '‘Ukbarā',
    'دجيل': 'Dujail',
    'الأبلة': 'al-Ubullah',
    'عبادان': '‘Abbādān',
    'رامهرمز': 'Rāmhurmuz',
    'توج': 'Tawwaj',
    'إصطخر': 'Iṣṭakhr',
    'كرمان': 'Kirmān',
    'مكران': 'Makrān',
    'السند': 'Sind',
    'الهند': 'India',
    'طوس': 'Ṭūs',
    'أبيورد': 'Abīward',
    'نسا': 'Nasā',
    'سرخس': 'Sarakhs',
    'ترمذ': 'Tirmidz',
    'فرغانة': 'Farghanah',
    'الشاش': 'asy-Syāsy',
    'خوارزم': 'Khwarizm',
    'أمل': 'Āmul',
    'الدامغان': 'ad-Dāmaghān',
    'بسطام': 'Bisṭām',
    'قومس': 'Qūmis',
}

CHAR_MAP = {
    'ا': 'a', 'أ': 'a', 'إ': 'i', 'آ': 'ā', 'ب': 'b', 'ت': 't', 'ث': 'ts',
    'ج': 'j', 'ح': 'ḥ', 'خ': 'kh', 'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'sy', 'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ع': '‘',
    'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'ة': 'h', 'و': 'w', 'ي': 'y', 'ى': 'á', 'ئ': '’', 'ؤ': '’', 'ء': '’',
}

def translit_fallback(text):
    out = []
    for ch in text:
        if ch in CHAR_MAP:
            out.append(CHAR_MAP[ch])
        elif '\u064B' <= ch <= '\u065F':
            continue
        else:
            out.append(ch)
    s = ''.join(out)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def translate_wafat_text(text):
    s = text.strip()
    for src, dst in PHRASE_REPLACEMENTS:
        s = s.replace(src, dst)
    # Replace longest place names first
    for src in sorted(PLACE_MAP.keys(), key=len, reverse=True):
        s = s.replace(src, PLACE_MAP[src])
    # Clean punctuation
    s = s.replace('،', ',').replace('؛', ';')
    if re.search(r'[\u0600-\u06FF]', s):
        s = translit_fallback(s)
    s = re.sub(r'\s+([,\.;:])', r'\1', s)
    s = re.sub(r'\s{2,}', ' ', s).strip().rstrip('.')
    return s

bios = safe_read_json('rawi_bios.json')
ar_re = re.compile(r'[\u0600-\u06FF]')
updated = 0
samples = []

for k, v in bios.items():
    w = (v.get('wafat') or '').strip()
    if ar_re.search(w):
        new_w = re.sub(r'\(([^\)]*[\u0600-\u06FF][^\)]*)\)', lambda m: '(' + translate_wafat_text(m.group(1)) + ')', w)
        if ar_re.search(new_w):
            new_w = translate_wafat_text(new_w)
        if new_w != w:
            v['wafat'] = new_w
            updated += 1
            if len(samples) < 12:
                samples.append((k, w, new_w))

with open('rawi_bios.json', 'wb') as f:
    f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

with open('rawi_bios.js', 'wb') as f:
    f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

print(f"updated={updated}")
for k, old, new in samples:
    print(f"  [{k}]\n    OLD: {old}\n    NEW: {new}")
