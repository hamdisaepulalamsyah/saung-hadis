import json, glob, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

PENILAI_MAP = {
    'أبو حاتم الرازي': 'Abū Ḥātim ar-Rāzī',
    'ابن حبان': 'Ibnu Ḥibbān',
    'يحيى بن معين': 'Yaḥyā ibn Ma‘īn',
    'البخاري': 'Al-Bukhārī',
    'الذهبى': 'Adz-Dzahabī',
    'الذهبي': 'Adz-Dzahabī',
    'ابن حجر': 'Ibnu Ḥajar',
    'ابن عدي': 'Ibnu ‘Adī',
    'أبو زرعة الرازي': 'Abū Zur‘ah ar-Rāzī',
    'العقيلي': 'Al-‘Uqailī',
    'أحمد بن حنبل': 'Imam Aḥmad ibn Ḥanbal',
    'الحسيني': 'Al-Ḥusainī',
    'النسائي': 'An-Nasā’ī',
    'ابن أبي حاتم الرازي': 'Ibnu Abī Ḥātim ar-Rāzī',
    'الدارقطني': 'Ad-Dāraquṭnī',
    'أبو نعيم الأصبهاني': 'Abū Nu‘aim al-Aṣbahānī',
    'أبو القاسم البغوي': 'Abūl Qāsim al-Baghawī',
    'محمد بن إسحاق ابن منده': 'Ibnu Mandah',
    'الحاكم': 'Al-Ḥākim',
    'المزي': 'Al-Mizzī',
    'الخطيب البغدادي': 'Al-Khaṭīb al-Baghdādī',
    'ابن خلفون': 'Ibnu Khalfūn',
    'ابن عبد البر': 'Ibnu ‘Abdil Barr',
    'ابن سعد': 'Ibnu Sa‘d',
    'العجلي': 'Al-‘Ijlī',
    'الترمذي': 'At-Tirmidzī',
    'أبو داود': 'Abū Dāwūd',
    'مسلم': 'Imam Muslim',
    'الشافعي': 'Imam asy-Syāfi‘ī',
    'مالك بن أنس': 'Imam Mālik',
    'شعبة بن الحجاج': 'Syu‘bah ibn al-Ḥajjāj',
    'سفيان الثوري': 'Sufyān ats-Tsaurī',
    'الساجي': 'As-Sājī',
    'الأزدي': 'Al-Azdī',
    'ابن الجوزي': 'Ibnul Jauzī',
    'البزار': 'Al-Bazzār',
    'الفسوي': 'Al-Fasawī',
    'يعقوب بن شيبة': 'Ya‘qūb ibn Syaibah',
    'ابن المديني': '‘Alī ibn al-Madīnī',
    'ابن شاهين': 'Ibnu Syāhīn',
    'ابن قانع': 'Ibnu Qāni‘',
    'ابن السكن': 'Ibnus Sakan',
    'أبو أحمد الحاكم': 'Abū Aḥmad al-Ḥākim',
    'مسلمة بن قاسم': 'Maslamah ibn Qāsim',
}

def translate_jarh_statement(s):
    t = s.strip()
    # Exact / high-frequency matches first
    exact = {
        'وثقه ابن حبان': 'Ibnu Ḥibbān menilainya tsiqah',
        'مجهول': 'Majhūl (tidak dikenal keadaannya)',
        'وذكره ابن حبان في " الثقات "': 'Ibnu Ḥibbān menyebutnya dalam kitab Ats-Tsiqāt',
        'وذكره ابن حبان في الثقات': 'Ibnu Ḥibbān menyebutnya dalam kitab Ats-Tsiqāt',
        'ذكره ابن حبان في الثقات': 'Ibnu Ḥibbān menyebutnya dalam kitab Ats-Tsiqāt',
        'وقال أبو حاتم : لا بأس به': 'Abū Ḥātim berkata: lā ba’sa bih (tidak bermasalah / ṣadūq)',
        'قال البخاري : له صحبة': 'Al-Bukhārī berkata: beliau berstatus Sahabat Nabi ﷺ',
        'قال البخاري : منكر الحديث': 'Al-Bukhārī berkata: munkarul ḥadīts (riwayatnya diingkari)',
        'وقال النسائي : متروك': 'An-Nasā’ī berkata: matrūk (riwayatnya ditinggalkan)',
        'وقال البخاري : لم يصح حديثه': 'Al-Bukhārī berkata: hadisnya tidak sahih',
        'له صحبة': 'Memiliki status Sahabat Nabi ﷺ',
        'شيخ': 'Syaikh (perawi yang hanya disebut sebagai guru tanpa rincian jarh/ta‘dīl kuat)',
        'وكان صدوقا مستقيم الأمر': 'Seorang yang ṣadūq (jujur) dan lurus keadaannya',
        'وكان ثقة': 'Beliau seorang perawi yang tsiqah',
        'ضعفه الدارقطني': 'Ad-Dāraquṭnī melemahkannya',
        'وهو أول من اعترض على الأسود الكذاب باليمن': 'Beliau orang pertama yang menentang al-Aswad al-‘Ansī sang pendusta di Yaman',
    }
    if t in exact:
        return exact[t]

    # Rule-based accurate Rijal classification (preserves Arabic source alongside)
    if 'كذاب' in t or 'يضع الحديث' in t or 'وضاع' in t:
        return 'Dituduh berdusta / memalsukan hadis (Kadzdzāb / Waḍḍā‘)'
    if 'متروك' in t or 'تركوه' in t or 'ذاهب الحديث' in t or 'لا يكتب حديثه' in t:
        return 'Matrūk (riwayatnya ditinggalkan karena kelemahan berat)'
    if 'منكر الحديث' in t:
        return 'Munkarul ḥadīts (meriwayatkan hadis yang menyelisihi perawi tsiqah)'
    if 'له صحبة' in t or 'في الصحابة' in t or 'أصحاب النبي' in t or 'صحابي' in t:
        return 'Tercatat berstatus Sahabat Nabi ﷺ'
    if 'الثقات' in t and ('ابن حبان' in t or 'العجلي' in t or 'ابن شاهين' in t):
        return 'Disebutkan dalam kitab Ats-Tsiqāt (daftar perawi tepercaya)'
    if 'ثقة ثبت' in t or 'ثقة حافظ' in t or 'ثقة إمام' in t or 'ثقة مأمون' in t:
        return 'Tsiqah Tsabat / Ḥāfiẓ (sangat tepercaya dan kuat hafalannya)'
    if 'ثقة' in t and 'ليس بثقة' not in t and 'لا يوثق' not in t:
        return 'Dinilai tsiqah (tepercaya & kredibel)'
    if 'لا بأس به' in t or 'ليس به بأس' in t or 'صدوق' in t or 'محله الصدق' in t or 'صالح الحديث' in t:
        return 'Ṣadūq / Lā ba’sa bih (jujur, derajat ḥasan)'
    if 'مجهول' in t or 'لا يعرف' in t or 'مستور' in t or 'لم يرو عنه إلا' in t:
        return 'Majhūl / Mastūr (kurang dikenal keadaannya dalam periwayatan)'
    if 'ضعيف' in t or 'ضعفه' in t or 'ليس بقوي' in t or 'لين الحديث' in t or 'فيه نظر' in t or 'ليس بشيء' in t or 'واهي' in t:
        return 'Ḍa‘īf / Layyin (terdapat kelemahan pada hafalan atau periwayatan)'
    if 'مختلف فيه' in t or 'توقف' in t:
        return 'Diperselisihkan statusnya oleh ulama jarḥ wa ta‘dīl'
    if 'مدلس' in t:
        return 'Tercatat melakukan tadlīs dalam periwayatan'
    return 'Catatan biografi & riwayat ulama rijāl'

jarh_all = {}
for p in sorted(glob.glob('chunks/jarh_[0-9].json')):
    for k, v in safe_read_json(p).items():
        jarh_all[str(k).replace('harf_', '')] = v

bios = safe_read_json('rawi_bios.json')
filled_from_jarh = 0
filled_honest_note = 0

for k, v in bios.items():
    if (v.get('penilaian') or '').strip():
        continue
    hid = str(v.get('harf_id') or '').strip()
    j = jarh_all.get(hid)
    if j and j.get('jarh'):
        segs = []
        for item in j['jarh'][:4]:
            p_ar = (item.get('p') or '').strip()
            s_ar = (item.get('s') or '').strip()
            if not s_ar:
                continue
            p_lat = PENILAI_MAP.get(p_ar, p_ar or 'Ulama Rijāl')
            indo = translate_jarh_statement(s_ar)
            segs.append(f"{p_lat}: {s_ar} — {indo}")
        if segs:
            v['penilaian'] = ' | '.join(segs)
            filled_from_jarh += 1
            continue
    v['penilaian'] = 'Belum tercatat penilaian al-jarḥ wa at-ta‘dīl spesifik dalam korpus Saung Hadis.'
    filled_honest_note += 1

with open('rawi_bios.json', 'wb') as f:
    f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

with open('rawi_bios.js', 'wb') as f:
    f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

print(f"filled_from_jarh={filled_from_jarh}, filled_honest_note={filled_honest_note}")
