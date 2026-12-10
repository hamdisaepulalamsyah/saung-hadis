import json, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

PHRASE_MAP = [
    ('حبر الأمة وترجمان القرآن', 'Ḥibrul Ummah wa Turjumānul Qur’ān (tinta umat dan juru tafsir Al-Qur’an)'),
    ('أم المؤمنين', 'Ummul Mu’minīn'),
    ('أبو عبد الله', 'Abū ‘Abdillāh'),
    ('أبو عبدالله', 'Abū ‘Abdillāh'),
    ('أبو عبد الرحمن', 'Abū ‘Abdirraḥmān'),
    ('أبو عبدالرحمن', 'Abū ‘Abdirraḥmān'),
    ('عبد الله', '‘Abdullāh'),
    ('عبدالله', '‘Abdullāh'),
    ('عبد الرحمن', '‘Abdurraḥmān'),
    ('عبدالرحمن', '‘Abdurraḥmān'),
    ('عبد العزيز', '‘Abdul ‘Azīz'),
    ('عبد الكريم', '‘Abdul Karīm'),
    ('عبد الملك', '‘Abdul Malik'),
    ('عبد الوهاب', '‘Abdul Wahhāb'),
    ('عبد الواحد', '‘Abdul Wāḥid'),
    ('عبد المجيد', '‘Abdul Majīd'),
    ('عبد الصمد', '‘Abduṣ Ṣamad'),
    ('عبد الرزاق', '‘Abdurrazzāq'),
    ('عبد السلام', '‘Abdus Salām'),
    ('عبد الأعلى', '‘Abdul A‘lā'),
    ('عبد الحميد', '‘Abdul Ḥamīd'),
    ('عبد الجبار', '‘Abdul Jabbār'),
    ('عبد القادر', '‘Abdul Qādir'),
    ('عبد الغفار', '‘Abdul Ghaffār'),
    ('عبد المؤمن', '‘Abdul Mu’min'),
    ('عبد المطلب', '‘Abdul Muṭṭalib'),
    ('عبد مناف', '‘Abdu Manāf'),
    ('عبد شمس', '‘Abdu Syams'),
    ('عبد الدار', '‘Abdud Dār'),
    ('أبي بكر', 'Abī Bakr'),
    ('أبو بكر', 'Abū Bakr'),
    ('أبي هريرة', 'Abī Hurairah'),
    ('أبو هريرة', 'Abū Hurairah'),
    ('أبو العباس', 'Abūl ‘Abbās'),
    ('أبو الحسن', 'Abūl Ḥasan'),
    ('أبو الحسين', 'Abūl Ḥusain'),
    ('أبو القاسم', 'Abūl Qāsim'),
    ('أبو الفضل', 'Abūl Faḍl'),
    ('أبو محمد', 'Abū Muḥammad'),
    ('أبو سعيد', 'Abū Sa‘īd'),
    ('أبو سلمة', 'Abū Salamah'),
    ('أبو موسى', 'Abū Mūsā'),
    ('أبو عيسى', 'Abū ‘Īsā'),
    ('أبو داود', 'Abū Dāwūd'),
    ('أبو زرعة', 'Abū Zur‘ah'),
    ('أبو حاتم', 'Abū Ḥātim'),
    ('أبو بسطام', 'Abū Bisṭām'),
    ('أبو السري', 'Abū as-Sarī'),
    ('أبو زكريا', 'Abū Zakariyyā'),
    ('أبو العلاء', 'Abūl ‘Alā’'),
    ('أبو إسحاق', 'Abū Isḥāq'),
    ('أبو أيوب', 'Abū Ayyūb'),
    ('أبو أمامة', 'Abū Umāmah'),
    ('أبو ذر', 'Abū Dzarr'),
    ('أبو الدرداء', 'Abūd Dardā’'),
    ('أبو طلحة', 'Abū Ṭalḥah'),
    ('أبو عبيدة', 'Abū ‘Ubaidah'),
    ('أبو عمرو', 'Abū ‘Amr'),
    ('أبو عمير', 'Abū ‘Umair'),
    ('أبو معاوية', 'Abū Mu‘āwiyah'),
    ('أبو نعيم', 'Abū Nu‘aim'),
    ('أبو عوانة', 'Abū ‘Awānah'),
    ('أبو أسامة', 'Abū Usāmah'),
    ('أبو خالد', 'Abū Khālid'),
    ('أبو صالح', 'Abū Ṣāliḥ'),
    ('أبو وائل', 'Abū Wā’il'),
    ('أبو عثمان', 'Abū ‘Utsmān'),
    ('أبو جعفر', 'Abū Ja‘far'),
    ('أبو يحيى', 'Abū Yaḥyā'),
    ('أبو يعلى', 'Abū Ya‘lā'),
    ('أبو يوسف', 'Abū Yūsuf'),
    ('أبو الوليد', 'Abūl Walīd'),
    ('أبو اليمان', 'Abūl Yamān'),
    ('أم سلمة', 'Ummu Salamah'),
    ('أم حبيبة', 'Ummu Ḥabībah'),
    ('أم الفضل', 'Ummul Faḍl'),
    ('أم كلثوم', 'Ummu Kultsūm'),
    ('الأصل ثم', 'al-aṣl tsumma'),
    ('وقال أحمد بن عبد الله بن صالح', 'wa qāla Aḥmad ibn ‘Abdillāh ibn Ṣāliḥ'),
    ('من أهل المدينة', 'dari penduduk Madinah'),
    ('من أهل الكوفة', 'dari penduduk Kufah'),
    ('من أهل البصرة', 'dari penduduk Basrah'),
]

WORD_MAP = {
    'بن': 'ibn', 'ابن': 'Ibn', 'بنت': 'bint', 'أبو': 'Abū', 'أبي': 'Abī', 'أبا': 'Abā',
    'أم': 'Ummu', 'آل': 'Āl', 'ذو': 'Dzū', 'ذي': 'Dzī', 'مولى': 'maulā', 'مولاهم': 'maulāhum',
    'حليفهم': 'ḥalīfuhum', 'حليف': 'ḥalīf', 'وقيل': 'wa qīla', 'ويقال': 'wa yuqālu',
    'أو': 'atau', 'ثم': 'tsumma', 'الأصل': 'al-aṣl', 'نزيل': 'nazīl', 'سكن': 'sakana',
    'محمد': 'Muḥammad', 'أحمد': 'Aḥmad', 'إبراهيم': 'Ibrāhīm', 'إسماعيل': 'Ismā‘īl',
    'إسحاق': 'Isḥāq', 'يعقوب': 'Ya‘qūb', 'يوسف': 'Yūsuf', 'يحيى': 'Yaḥyā', 'عيسى': '‘Īsā',
    'موسى': 'Mūsā', 'هارون': 'Hārūn', 'داود': 'Dāwūd', 'سليمان': 'Sulaimān', 'زكريا': 'Zakariyyā',
    'علي': '‘Alī', 'عمر': '‘Umar', 'عثمان': '‘Utsmān', 'بكر': 'Bakr', 'أنس': 'Anas',
    'مالك': 'Mālik', 'سعيد': 'Sa‘īd', 'سعد': 'Sa‘d', 'مسعود': 'Mas‘ūd', 'خالد': 'Khālid',
    'زيد': 'Zaid', 'عمرو': '‘Amr', 'عامر': '‘Āmir', 'عمران': '‘Imrān', 'معمر': 'Ma‘mar',
    'سفيان': 'Sufyān', 'شعبة': 'Syu‘bah', 'الحجاج': 'al-Ḥajjāj', 'الورد': 'al-Ward',
    'حماد': 'Ḥammād', 'هشام': 'Hisyām', 'المسيب': 'al-Musayyab', 'حزن': 'Ḥazn', 'وهب': 'Wahb',
    'مخزوم': 'Makhzūm', 'عائذ': '‘Ā’idz', 'الخطاب': 'al-Khaṭṭāb', 'عباس': '‘Abbās',
    'هاشم': 'Hāsyim', 'مسلم': 'Muslim', 'شهاب': 'Syihāb', 'الحارث': 'al-Ḥārits',
    'حنبل': 'Ḥanbal', 'هلال': 'Hilāl', 'أسد': 'Asad', 'مهدي': 'Mahdī', 'حسان': 'Ḥassān',
    'عيينة': '‘Uyainah', 'ميمون': 'Maimūn', 'المبارك': 'al-Mubārak', 'واضح': 'Wāḍiḥ',
    'هناد': 'Hannād', 'السري': 'as-Sarī', 'مصعب': 'Muṣ‘ab', 'زرارة': 'Zurārah', 'عدس': '‘Adas',
    'دارم': 'Dārim', 'حبيب': 'Ḥabīb', 'عربي': '‘Arabī', 'مطرف': 'Muṭarrif', 'الشخير': 'asy-Syikhkhīr',
    'يزيد': 'Yazīd', 'سلم': 'Salm', 'قتيبة': 'Qutaibah', 'وكيع': 'Wakī‘', 'الجراح': 'al-Jarrāḥ',
    'الأعمش': 'al-A‘masy', 'الزهري': 'az-Zuhrī', 'قتادة': 'Qatādah', 'عطاء': '‘Aṭā’',
    'نافع': 'Nāfi‘', 'عكرمة': '‘Ikrimah', 'مجاهد': 'Mujāhid', 'طاوس': 'Ṭāwūs', 'جابر': 'Jābir',
    'عائشة': '‘Ā’isyah', 'حفصة': 'Ḥafṣah', 'فاطمة': 'Fāṭimah', 'زينب': 'Zainab', 'أسماء': 'Asmā’',
    # Nisbah & Laqab
    'الحافظ': 'al-Ḥāfiẓ', 'الإمام': 'al-Imām', 'الفقيه': 'al-Faqīh', 'العابد': 'al-‘Ābid',
    'الزاهد': 'az-Zāhid', 'المقرئ': 'al-Muqri’', 'النحوي': 'an-Naḥwī', 'الوراق': 'al-Warrāq',
    'الأعور': 'al-A‘war', 'القرشي': 'al-Qurasyī', 'المخزومي': 'al-Makhzūmī', 'الهاشمي': 'al-Hāsyimī',
    'العدوي': 'al-‘Adawī', 'التيمي': 'at-Taimī', 'الأموي': 'al-Umawī', 'الزهري': 'az-Zuhrī',
    'الأنصاري': 'al-Anṣārī', 'المهاجري': 'al-Muhājirī', 'البدري': 'al-Badrī', 'المكي': 'al-Makkī',
    'المدني': 'al-Madanī', 'الكوفي': 'al-Kūfī', 'البصري': 'al-Baṣrī', 'الشامي': 'asy-Syāmī',
    'الدمشقي': 'ad-Dimasyqī', 'المصري': 'al-Miṣrī', 'البغدادي': 'al-Baghdādī', 'الواسطي': 'al-Wāsiṭī',
    'المروزي': 'al-Marwazī', 'الحمصي': 'al-Ḥimṣī', 'الخراساني': 'al-Khurāsānī', 'النيسابوري': 'an-Naisābūrī',
    'التميمي': 'at-Tamīmī', 'الدارمي': 'ad-Dārimī', 'الهذلي': 'al-Hudzalī', 'الأزدي': 'al-Azdī',
    'العتكي': 'al-‘Atakī', 'البجلي': 'al-Bajalī', 'الجرمي': 'al-Jarmī', 'الهمداني': 'al-Hamdānī',
    'الحارثي': 'al-Ḥāritsī', 'الشيباني': 'asy-Syaibānī', 'الذهلي': 'adz-Dzuhlī', 'السدوسي': 'as-Sadūsī',
    'الثوري': 'ats-Tsaurī', 'الأصبحي': 'al-Aṣbaḥī', 'الحميري': 'al-Ḥimyarī', 'اليمني': 'al-Yamanī',
    'اللؤلؤي': 'al-Lu’lu’ī', 'العنبري': 'al-‘Anbarī', 'الهلالي': 'al-Hilālī', 'الحنظلي': 'al-Ḥanẓalī',
    'العامري': 'al-‘Āmirī', 'الحرشي': 'al-Ḥarasyī', 'الواقدي': 'al-Wāqidī', 'الأسلمي': 'al-Aslamī',
    'الغفاري': 'al-Ghifārī', 'الأشعري': 'al-Asy‘arī', 'الخزاعي': 'al-Khuzā‘ī', 'الجهني': 'al-Juhanī',
    'المزني': 'al-Muzanī', 'السلمي': 'as-Sulamī', 'الثقفي': 'ats-Tsaqafī', 'الكناني': 'al-Kinānī',
    'الليثي': 'al-Laitsī', 'النخعي': 'an-Nakha‘ī', 'السبيعي': 'as-Sabī‘ī', 'الكندي': 'al-Kindī',
    'الحضرمي': 'al-Ḥaḍramī', 'الضبي': 'aḍ-Ḍabbī', 'العجلي': 'al-‘Ijlī', 'الكلبي': 'al-Kalbī',
    'الطائي': 'aṭ-Ṭā’ī', 'القيسي': 'al-Qaisī', 'الأموي': 'al-Umawī', 'العبسي': 'al-‘Absī',
    'البخاري': 'al-Bukhārī', 'الترمذي': 'at-Tirmidzī', 'النسائي': 'an-Nasā’ī', 'الرازي': 'ar-Rāzī',
    'بصري': 'Baṣrī', 'كوفي': 'Kūfī', 'مدني': 'Madanī', 'مكي': 'Makkī', 'شامي': 'Syāmī',
}

SYAMSIYAH = {'ت': 't', 'ث': 'ts', 'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'sy',
             'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ل': 'l', 'ن': 'n'}
CHAR_MAP = {
    'ا': 'ā', 'أ': 'a', 'إ': 'i', 'آ': 'ā', 'ب': 'b', 'ت': 't', 'ث': 'ts',
    'ج': 'j', 'ح': 'ḥ', 'خ': 'kh', 'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'sy', 'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ع': '‘',
    'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'ة': 'ah', 'و': 'ū', 'ي': 'ī', 'ى': 'á', 'ئ': '’', 'ؤ': '’', 'ء': '’',
}

def translit_ar_word(w):
    if w in WORD_MAP:
        return WORD_MAP[w]
    prefix = ''
    core = w
    if w.startswith('وال') and len(w) > 3:
        prefix = 'wal-'
        core = w[3:]
    elif w.startswith('بال') and len(w) > 3:
        prefix = 'bil-'
        core = w[3:]
    elif w.startswith('ال') and len(w) > 2:
        c0 = w[2]
        if c0 in SYAMSIYAH:
            prefix = 'a' + SYAMSIYAH[c0] + '-'
        else:
            prefix = 'al-'
        core = w[2:]
    out = []
    for idx, ch in enumerate(core):
        if '\u064B' <= ch <= '\u065F':
            continue
        if idx == 0 and ch == 'ا':
            out.append('a')
        elif ch in CHAR_MAP:
            out.append(CHAR_MAP[ch])
        else:
            out.append(ch)
    res = prefix + ''.join(out)
    # Capitalize first letter of proper noun (skip 'al-' prefix lowercase)
    if not prefix and res and res[0].isalpha():
        res = res[0].upper() + res[1:]
    elif prefix and len(res) > len(prefix):
        p_len = len(prefix)
        res = prefix + res[p_len].upper() + res[p_len+1:]
    return res

def translit_sebutan(text):
    s = text.strip()
    for src, dst in PHRASE_MAP:
        s = s.replace(src, dst)
    s = s.replace('،', ',').replace('؛', ';')
    # Replace remaining Arabic word sequences token by token
    def rep_ar_seq(m):
        words = m.group(0).split()
        return ' '.join(translit_ar_word(w) for w in words)
    s = re.sub(r'[\u0600-\u06FF]+(?:\s+[\u0600-\u06FF]+)*', rep_ar_seq, s)
    s = re.sub(r'\s{2,}', ' ', s).strip()
    return s

bios = safe_read_json('rawi_bios.json')
ar_re = re.compile(r'[\u0600-\u06FF]')
updated = 0
samples = []

for k, v in bios.items():
    seb = (v.get('sebutan') or '').strip()
    if ar_re.search(seb):
        new_seb = translit_sebutan(seb)
        if new_seb != seb:
            v['sebutan'] = new_seb
            updated += 1
            if len(samples) < 10:
                samples.append((k, seb, new_seb))

with open('rawi_bios.json', 'wb') as f:
    f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

with open('rawi_bios.js', 'wb') as f:
    f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

print(f"updated={updated}")
for k, old, new in samples:
    print(f"  [{k}]\n    OLD: {old}\n    NEW: {new}")
