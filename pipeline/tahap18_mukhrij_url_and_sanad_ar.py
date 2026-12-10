import json, glob, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

def safe_write_json(path, data):
    with open(path, 'wb') as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

def write_chunk_js(cidx, data):
    js_p = f'chunks/chunk_{cidx}.js'
    hdr = f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = "
    with open(js_p, 'wb') as f:
        f.write((hdr + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

slug_map = {
    'Ṣaḥīḥ al-Bukhārī': 'bukhari',
    'Ṣaḥīḥ Muslim': 'muslim',
    'Sunan an-Nasā’ī': 'nasai',
    'Jāmi‘ at-Tirmidhī': 'tirmidhi',
}

ar_map = {
    "Dlirar bin Al Azwar": "ضرار بن الأزور",
    "Hasyim bin Qasim": "هاشم بن القاسم",
    "Ziyad bin Jariyah": "زياد بن جارية",
    "Sya'bi": "الشعبي",
    "Ahmad bin Ibrahim": "أحمد بن إبراهيم",
    "Abu Badr": "أبو بدر",
    "Ya'qub bin Bahir": "يعقوب بن بحير",
    "Syiyaim bin Baitan": "شييم بن بيتان",
    "Abu Al Jarrah": "أبو الجراح",
    "Yahya bin Bistham": "يحيى بن بسطام",
    "Syuraih bin Ubaid": "شريح بن عبيد",
    "Abdul Wahhab bin Najdah": "عبد الوهاب بن نجدة",
    "'Attab": "عتاب",
    "Ibnu Bakar": "ابن بكر",
    "Ahmad bin Abdul Malik": "أحمد بن عبد الملك",
    "'Isham bin Khalid": "عصام بن خالد",
    "Utbah bin Abdu As Sulami": "عتبة بن عبد السلمي",
    "Abdullah bin Qais": "عبد الله بن قيس",
    "Al Hakam Al Ghifari": "الحكم الغفاري",
    "Shafwan bin Abdullah bin Shafwan": "صفوان بن عبد الله بن صفوان",
    "Ziyad bin Abu Ziyad": "زياد بن أبي زياد",
    "Ja'far bin 'Amr bin Umaiyah": "جعفر بن عمرو بن أمية",
    "Ummu Fadll": "أم الفضل",
    "Ummu Kultsum binti 'Uqbah": "أم كلثوم بنت عقبة",
    "Ahmad bin Sa'id Al Hamdani": "أحمد بن سعيد الهمداني",
    "'Amru bin Abdullah": "عمرو بن عبد الله",
    "'Abdurrahman bin Ibrahim Ad Dimasyqi": "عبد الرحمن بن إبراهيم الدمشقي",
    "Sahal bin Amru": "سهل بن عمرو",
    "Dawud bin Amru": "داود بن عمرو",
    "A'isyah": "عائشة رضي الله عنها",
    "Utay": "أتي السعدي",
    "Abu Ma'mar Isma'il bin Ibrahim": "أبو معمر إسماعيل بن إبراهيم",
    "Yazid bin Abdurrahman": "يزيد بن عبد الرحمن",
    "Abu Amir Al Hauzani": "أبو عامر الهوزني",
    "telah sampai kepadaku": "بلاغاً",
    "Haitsam": "الهيثم",
    "Abu Hazm bin Dinar": "أبو حازم بن دينار",
    "Telah diberitakan kepadaku": "بلاغاً",
    "seorang tua": "شيخ",
    "Sulaiman At Taimi": "سليمان التيمي",
    "Humaid Ibnu Hilal": "حميد بن هلال",
    "telah sampai kabar kepadaku": "بلاغاً",
    "Seorang sahabat saya": "صاحب لي",
    "telah sampai": "بلاغاً",
    "sahabat": "صحابي",
    "Arab Badui": "أعرابي",
    "Malik bin Huwairits Abu Sulaiman": "مالك بن الحويرث أبو سليمان",
    "Syahr": "شهر بن حوشب",
    "Syu'aib Ibnu Ishaq": "شعيب بن إسحاق",
    "Telah sampai berita": "بلاغاً",
    "Malik Ibnu Mighwal": "مالك بن مغول",
    "Zaid Ibnu Abu Unaisah": "زيد بن أبي أنيسة",
    "Telah sampai berita kepadaku": "بلاغاً",
    "Abu Qurrah Musa bin Thariq": "أبو قرة موسى بن طارق",
    "'Amru Ibnu Dinar": "عمرو بن دينار",
    "Ibrahim Ibnu Sa'd": "إبراهيم بن سعد",
    "Qathan bin Wahb bin 'Umair bin Al Ajda'": "قطن بن وهب بن عمير بن الأجدع",
    "Mu'adz Ibnu Hisyam": "معاذ بن هشام",
}

clean_translit_map = {
    "Malik bin Isma'il telah menceritakan kepada kami [Isra`il": ("Mālik ibn Ismā‘īl", "مالك بن إسماعيل"),
    "telah sampai kepadaku": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "Telah diberitakan kepadaku": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "telah sampai kabar kepadaku": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "Telah sampai berita": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "Telah sampai berita kepadaku": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "telah sampai": ("Balāghan (Riwayat Terputus)", "بلاغاً"),
    "seorang tua": ("Seorang Syaikh (Mubham)", "شيخ"),
    "Seorang sahabat saya": ("Seorang Sahabat (Mubham)", "صاحب لي"),
    "sahabat": ("Ṣaḥābī (Mubham)", "صحابي"),
    "Arab Badui": ("A‘rābī (Arab Badui)", "أعرابي"),
}

url_filled = 0
ar_filled = 0
translit_cleaned = 0
chunks_changed = 0

for cidx in range(80):
    p = f'chunks/chunk_{cidx}.json'
    data = safe_read_json(p)
    changed = False
    for h in data:
        for m in (h.get('mukhrij') or []):
            u = (m.get('url') or '').strip()
            if not u:
                nt = (m.get('n_translit') or '').strip()
                no = str(m.get('no') or '').strip()
                if nt in slug_map and re.match(r'^\d+$', no):
                    m['url'] = f"https://sunnah.com/{slug_map[nt]}:{no}"
                    url_filled += 1
                    changed = True
        for s in (h.get('sanad') or []):
            nt = (s.get('name_translit') or '').strip()
            na = (s.get('name_ar') or '').strip()
            if nt in clean_translit_map:
                new_nt, new_na = clean_translit_map[nt]
                s['name_translit'] = new_nt
                if not na:
                    s['name_ar'] = new_na
                    ar_filled += 1
                translit_cleaned += 1
                changed = True
            elif not na and nt in ar_map:
                s['name_ar'] = ar_map[nt]
                ar_filled += 1
                changed = True
    if changed:
        safe_write_json(p, data)
        write_chunk_js(cidx, data)
        chunks_changed += 1

print(f"url_filled={url_filled}, ar_filled={ar_filled}, translit_cleaned={translit_cleaned}, chunks_changed={chunks_changed}")
