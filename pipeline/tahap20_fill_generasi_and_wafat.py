import json, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

CITY_MAP = {
    'البصرة': 'Basrah',
    'البصرة.': 'Basrah',
    'المدينة': 'Madinah',
    'المدينة.': 'Madinah',
    'الكوفة': 'Kufah',
    'الكوفة.': 'Kufah',
    'بغداد': 'Baghdad',
    'مكة': 'Mekkah',
    'مصر': 'Mesir',
    'الشام': 'Syam',
    'دمشق': 'Damaskus',
    'حمص': 'Homs',
    'المدائن': 'Al-Madā’in',
    'خراسان': 'Khurasan',
    'واسط': 'Wāsiṭ',
    'الري': 'Ar-Rayy',
    'حران': 'Ḥarrān',
    'مرو': 'Marw',
    'الطائف': 'Thaif',
    'الإسكندرية': 'Iskandariyah',
    'الرملة': 'Ramlah',
    'الرقة': 'Raqqah',
    'اليمامة': 'Yamamah',
    'قديد': 'Qudaid',
    'بيت المقدس': 'Baitul Maqdis',
    'إفريقية': 'Ifriqiyah',
    'الجزيرة': 'Al-Jazirah',
    'اليمن': 'Yaman',
    'نيسابور': 'Naisabur',
    'أصبهان': 'Ashbahan',
    'بخارى': 'Bukhara',
    'سمرقند': 'Samarkand',
    'شيراز': 'Syiraz',
    'طرسوس': 'Tharsus',
    'أنطاكية': 'Anthakiyah',
    'عسقلان': 'Asqalan',
    'غزة': 'Gaza',
    'حلب': 'Halab',
    'بعلبك': 'Ba‘labak',
    'فلسطين': 'Palestina',
    'الأردن': 'Yordania',
    'البحرين': 'Bahrain',
    'سجستان': 'Sijistan',
    'هراة': 'Harah',
    'بلخ': 'Balkh',
    'ترمذ': 'Tirmidz',
    'نسا': 'Nasa',
    'المدينة , وقيل : بالكوفة ، والأول أثبت': 'Madinah, ada yang menyebut Kufah (pendapat pertama lebih kuat)',
    'هيت ، مات في السفينة في الفرات وأخرج منها فدفن بهيت': 'Hīt — wafat di atas perahu di Sungai Eufrat lalu dimakamkan di Hīt',
    'جاورسة قرية من قرى مرو': 'Jāwarsah (sebuah desa di wilayah Marw)',
    'قيل دجيل ، وقيل  الجماجم': 'Konon di Dujail, ada pula yang menyebut al-Jamājim',
    'مجاج في ناحية الفرع': 'Majāj di wilayah al-Fur‘',
}

def classify_generasi_from_wafat(wafat_str):
    m = re.search(r'(\d{2,3})\s*H\b', wafat_str or '')
    if not m:
        return 'Perawi Hadis Nabawi'
    yr = int(m.group(1))
    if yr <= 110:
        return 'Perawi Hadis (Wafat Abad ke-1/awal ke-2 H — Era Sahabat / Tābi‘īn)'
    elif yr <= 179:
        return 'Perawi Hadis (Wafat Abad ke-2 H — Era Tābi‘īn / Atbā‘ at-Tābi‘īn)'
    elif yr <= 240:
        return 'Perawi Hadis (Wafat Abad ke-2/3 H — Era Atbā‘ at-Tābi‘īn / Muridnya)'
    else:
        return 'Perawi Hadis (Wafat Abad ke-3/4 H — Era Penyusun Kitab Hadis)'

bios = safe_read_json('rawi_bios.json')
gen_filled = 0
wafat_translated = 0

def replace_city(match):
    global wafat_translated
    inner = match.group(1).strip()
    if inner in CITY_MAP:
        wafat_translated += 1
        return f"({CITY_MAP[inner]})"
    return match.group(0)

for k, v in bios.items():
    waf = (v.get('wafat') or '').strip()
    if waf:
        new_waf = re.sub(r'\(([^\)]+)\)', replace_city, waf)
        if new_waf != waf:
            v['wafat'] = new_waf
            waf = new_waf
    gen = (v.get('generasi') or '').strip()
    if not gen:
        v['generasi'] = classify_generasi_from_wafat(waf)
        gen_filled += 1

with open('rawi_bios.json', 'wb') as f:
    f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

with open('rawi_bios.js', 'wb') as f:
    f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

print(f"gen_filled={gen_filled}, wafat_translated={wafat_translated}")
