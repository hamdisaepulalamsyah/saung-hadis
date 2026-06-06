import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

db_path = r"D:\saung-hadis\hadis_db.json"
db_js_path = r"D:\saung-hadis\hadis_db.js"
books_dir = r"C:\Users\Administrator\Downloads\Bahan Code Takhrij"

# Load database
print("Loading database...")
with open(db_path, 'r', encoding='utf-8') as f:
    database = json.load(f)

# Load books
books = {}
book_files = {
    "bukhari": "sahih_bukhari.json",
    "muslim": "sahih_muslim.json",
    "tirmidhi": "jami_at_tirmidhi.json",
    "abi_dawud": "sunan_abi_dawud.json",
    "an_nasai": "sunan_an_nasai.json",
    "ibn_majah": "sunan_ibn_majah.json"
}

print("Loading book files...")
for name, f_name in book_files.items():
    path = os.path.join(books_dir, f_name)
    with open(path, 'r', encoding='utf-8') as f:
        books[name] = json.load(f)
print("Books loaded.")

# Transliteration mappings
char_map = {
    'أ': 'A', 'إ': 'I', 'آ': 'A', 'ا': 'a', 'ب': 'b', 'ت': 't', 'ث': 'th',
    'ج': 'j', 'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'dh', 'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'sh', 'ص': 's', 'ض': 'd', 'ط': 't', 'ظ': 'z',
    'ع': "'", 'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l',
    'م': 'm', 'ن': 'n', 'ه': 'h', 'و': 'w', 'ي': 'y', 'ى': 'a',
    'ة': 'h', 'ء': "'", 'ئ': "'", 'ؤ': "'"
}

sun_map = {
    'ت': 'at', 'ث': 'ath', 'د': 'ad', 'ذ': 'adh', 'ر': 'ar', 'ز': 'az',
    'س': 'as', 'ش': 'ash', 'ص': 'as', 'ض': 'ad', 'ط': 'at', 'ظ': 'az',
    'ل': 'al', 'ن': 'an'
}

word_map = {
    'كتاب': 'Kitab', 'باب': 'Bab', 'أبواب': 'Abwab', 'صحيح': 'Shahih', 'الحديث': 'al-Hadits',
    'الإيمان': 'al-Iman', 'الوضوء': 'al-Wudhu', 'الصلاة': 'al-Shalat',
    'الطهارة': 'al-Thaharah', 'بدء': 'Bad’', 'الوحي': 'al-Wahy',
    'رسول': 'Rasul', 'الله': 'Allah', 'النبي': 'al-Nabi', 'قول': 'Qaul',
    'فرض': 'Fardhu', 'غسل': 'Ghasl', 'الرجلين': 'al-Rijlayn',
    'اليدين': 'al-Yadayn', 'المسلم': 'al-Muslim', 'الإسلام': 'al-Islam',
    'مقدمة': 'Muqaddimah', 'شعب': 'Syu\'ab', 'أmer': 'Amr', 'أمور': 'Umur',
    'حب': 'Hubb', 'أخ': 'Akh', 'نفس': 'Nafs', 'عام': 'Aam',
    'الزكاة': 'al-Zakat', 'الصوم': 'al-Shaum', 'صيام': 'Siyam',
    'الحج': 'al-Hajj', 'النكاح': 'al-Nikah', 'الطلاق': 'al-Thalaq',
    'البيوع': 'al-Buyu\'', 'بيوع': 'Buyu\'', 'الجهاد': 'al-Jihad',
    'جهad': 'Jihad', 'الإمارة': 'al-Imarah', 'إمارة': 'Imarah',
    'الصid': 'al-Shaid', 'الذبائح': 'al-Dhabaih', 'الأضاحي': 'al-Adhahi',
    'الأشربة': 'al-Asyribah', 'المرضى': 'al-Mardha', 'الطب': 'al-Thibb',
    'اللباس': 'al-Libas', 'الزينة': 'al-Zinah', 'الفتن': 'al-Fitan',
    'القدر': 'al-Qadar', 'التوحيد': 'al-Tauhid', 'علم': 'Ilm',
    'العلماء': 'al-Ulama\'', 'الجنة': 'al-Jannah', 'النار': 'al-Nar',
    'تحريم': 'Tahrim', 'تعظيم': 'Ta\'zhim', 'الدم': 'al-Dam', 'دم': 'Dam',
    'الدماء': 'al-Dima\'', 'دماء': 'Dima\'', 'الحدود': 'al-Hudud',
    'حدود': 'Hudud', 'الجنائز': 'al-Jana’iz', 'جنائز': 'Jana’iz',
    'السجود': 'al-Sujud', 'سجود': 'Sujud', 'السهو': 'al-Sahw',
    'سهو': 'Sahw', 'الكسوف': 'al-Kusuf', 'الاستسقاء': 'al-Istisqa’',
    'الجمعة': 'al-Jumu\'ah', 'العيدين': 'al-’Iidayn', 'الوتر': 'al-Witr',
    'التهجد': 'al-Tahajjud', 'الاعتصار': 'al-I\'tishar',
    'القرآن': 'al-Qur’ān', 'ذكر': 'Dhikr', 'إذا': 'Idhā', 'تفسير': 'Tafsir',
    'فضل': 'Fadhl', 'فضائل': 'Fadhā’il', 'المناقب': 'al-Manāqib', 'النهي': 'an-Nahy',
    'مناسك': 'Manāsik', 'المغازi': 'al-Maghāzī', 'سورة': 'Surah', 'صفة': 'Sifah',
    'أبي': 'Abī', 'الاختلاف': 'al-Ikhtilāf', 'الأذان': 'al-Adhān', 'الأدب': 'al-Adab',
    'الليل': 'al-Layl', 'مناقب': 'Manāqib', 'الدعوات': 'ad-Da‘awāt', 'يوم': 'Yawm',
    'قوله': 'Qawluh', 'الرجل': 'ar-Rajul', 'اللباس': 'al-Libās', 'الإمام': 'al-Imām',
    'النساء': 'an-Nisā’', 'المساجد': 'al-Masājid', 'اختلاف': 'Ikhtilāf', 'بيع': 'Bay‘',
    'قيام': 'Qiyām', 'أهل': 'Ahl', 'البر': 'al-Birr',
    'كراهية': 'Karāhiyah', 'النهار': 'an-Nahār', 'الأيمان': 'al-Aymān', 'القيامة': 'al-Qiyāmah',
    'المرأة': 'al-Mar’ah', 'الأنصار': 'al-Anṣār', 'الاستعاذة': 'al-Isti‘ādhah', 'غزوة': 'Ghazwah',
    'الحيض': 'al-Ḥayḍ', 'السلام': 'as-Salām', 'الناس': 'an-Nās', 'القسامة': 'al-Qasāmah',
    'استحباب': 'Istiḥbāb', 'البقرة': 'al-Baqarah', 'الرخصة': 'ar-Rukhṣah', 'الأنبياء': 'al-Anbiyā’',
    'الرقاق': 'ar-Riqāq', 'السفر': 'as-Safar', 'الصحابة': 'as-Ṣaḥābah', 'الأطعمة': 'al-Aṭ‘imah',
    'الزهد': 'az-Zuhd', 'أصحاب': 'Aṣḥāb', 'الأحكام': 'al-Aḥkām', 'المسافرين': 'al-Musāfirīn',
    'وقصرها': 'wa-Qasrihā', 'ألفاظ': 'Alfāz', 'آخر': 'Ākhir', 'قتل': 'Qatl',
    'أحاديث': 'Aḥādīth', 'التطبيق': 'at-Taṭbīq', 'المسجد': 'al-Masjid', 'الافتتاح': 'al-Iftitāḥ',
    'الميت': 'al-Mayyit', 'الخلق': 'al-Khalq', 'قطع': 'Qaṭ‘', 'الدعاء': 'ad-Du‘ā’',
    'ترك': 'Tark', 'بيان': 'Bayān', 'الأرض': 'al-Arḍ', 'الساعة': 'as-Sā‘ah',
    'السارق': 'as-Sāriq', 'سبيل': 'Sabīl', 'الصدقة': 'as-Ṣadaqah', 'الماء': 'al-Mā’',
    'المزارعة': 'al-Muzāra‘ah', 'المدينة': 'al-Madīnah', 'المواقيت': 'al-Mawāqīt',
    'القراءة': 'al-Qirā’ah', 'الاستئذان': 'al-Isti’dhān', 'والذبائح': 'wa-al-Dhabā’iḥ'
}

def clean_arabic(text):
    if not text:
        return ""
    text = re.sub(r'[\u064B-\u0652]', '', text)
    text = re.sub(r'[أإآ]', 'ا', text)
    text = re.sub(r'ى', 'ي', text)
    text = re.sub(r'ة', 'ه', text)
    text = re.sub(r'[^\u0621-\u064A\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def transliterate_ar_to_la(ar_text):
    clean = re.sub(r'[ً-ْ]', '', ar_text)
    words = clean.split()
    res = []
    for word in words:
        clean_word = re.sub(r'[^؀-ۿ]', '', word)
        if not clean_word:
            res.append(word)
            continue
            
        prefix = ""
        base_word = clean_word
        
        if clean_word.startswith('وال') and len(clean_word) > 3:
            prefix = "wa-al-"
            base_word = clean_word[3:]
        elif clean_word.startswith('وب') and len(clean_word) > 2:
            prefix = "bi-"
            base_word = clean_word[2:]
        elif clean_word.startswith('ول') and len(clean_word) > 2:
            prefix = "li-"
            base_word = clean_word[2:]
        elif clean_word.startswith('و') and len(clean_word) > 1:
            if clean_word[1:] in word_map:
                prefix = "wa-"
                base_word = clean_word[1:]
                
        if base_word in word_map:
            mapped = word_map[base_word]
            if prefix.endswith('al-') and mapped.startswith('al-'):
                mapped = mapped[3:]
            elif prefix == "wa-" and mapped.startswith('al-'):
                prefix = "wa-al-"
                mapped = mapped[3:]
            punc_before = word[:word.index(clean_word)] if clean_word in word else ''
            punc_after = word[word.index(clean_word)+len(clean_word):] if clean_word in word else ''
            res.append(punc_before + prefix + mapped + punc_after)
            continue
            
        is_al = False
        al_prefix = "al-"
        word_part = base_word
        
        if base_word.startswith('ال') and len(base_word) > 2:
            is_al = True
            third_char = base_word[2]
            if third_char in sun_map:
                al_prefix = sun_map[third_char] + "-"
            word_part = base_word[2:]
            
        tr_parts = []
        consonants = set(char_map.keys()) - {'ا', 'و', 'ي', 'ى', 'أ', 'إ', 'آ', 'ء'}
        vowels = {'ا', 'و', 'ي', 'ى', 'أ', 'إ', 'آ', 'ء'}
        
        for i, c in enumerate(word_part):
            if c == 'ي':
                is_y = (i == 0) or (i + 1 < len(word_part) and word_part[i + 1] in vowels)
                lat = 'y' if is_y else 'i'
            elif c == 'و':
                is_w = (i == 0) or (i + 1 < len(word_part) and word_part[i + 1] in vowels)
                lat = 'w' if is_w else 'u'
            else:
                lat = char_map.get(c, c)
                
            tr_parts.append(lat)
            
            current_is_consonant = (c in consonants) or (c == 'ي' and lat == 'y') or (c == 'و' and lat == 'w')
            if current_is_consonant and i + 1 < len(word_part):
                next_c = word_part[i + 1]
                if next_c in consonants:
                    tr_parts.append('a')
                        
        tr_word = "".join(tr_parts)
        tr_word = tr_word.replace('aa', 'a').replace('ii', 'i').replace('uu', 'u')
        tr_word = tr_word.capitalize()
        
        final_trans = al_prefix + tr_word if is_al else tr_word
        punc_before = word[:word.index(clean_word)] if clean_word in word else ''
        punc_after = word[word.index(clean_word)+len(clean_word):] if clean_word in word else ''
        res.append(punc_before + prefix + final_trans + punc_after)
    return " ".join(res)

def clean_arabic_title(title, default_prefix):
    if not title: return ""
    title = re.sub(r'^\d+\s*[-.]\s*', '', title).strip()
    title = title.strip('[](): -§"\'')
    if default_prefix == 'كتاب':
        if not title.startswith('كتاب'):
            title = 'كتاب ' + title
    elif default_prefix == 'باب':
        if not title.startswith('باب'):
            title = 'باب ' + title
    return title

# Book metadata
book_meta = {
    "bukhari": {
        "n_ar": "صحيح البخاري",
        "n_translit": "Ṣaḥīḥ al-Bukhārī",
        "keywords": ["Bukhari", "Bukhārī"]
    },
    "muslim": {
        "n_ar": "صحيح مسلم",
        "n_translit": "Ṣaḥīḥ Muslim",
        "keywords": ["Muslim"]
    },
    "tirmidhi": {
        "n_ar": "سنن الترمذي",
        "n_translit": "Sunan at-Tirmidhī",
        "keywords": ["Tirmidhi", "Tirmidhī", "Tirmidzi"]
    },
    "abi_dawud": {
        "n_ar": "سنن أبي داود",
        "n_translit": "Sunan Abī Dāwud",
        "keywords": ["Abu Dawud", "Abī Dāwud", "Abu Daud"]
    },
    "an_nasai": {
        "n_ar": "سنen النسائي",
        "n_translit": "Sunan an-Nasā’ī",
        "keywords": ["Nasa'i", "Nasā’ī", "Nasai"]
    },
    "ibn_majah": {
        "n_ar": "سنن ابن ماجه",
        "n_translit": "Sunan Ibn Mājah",
        "keywords": ["Ibn Majah", "Ibn Mājah", "Ibnu Majah"]
    }
}

# Build sliding window hash index
chunk_index = {}
chunk_size = 50

print("Building sliding window index of book hadiths...")
t0 = time.time()
indexed_count = 0
for name, data in books.items():
    book_name = data.get('name', name)
    for book in data.get('all_books', []):
        book_num = book.get('num', '')
        book_en = book.get('english_title', '')
        book_ar = book.get('arabic_title', '')
        for h in book.get('hadith_list', []):
            h_num = h.get('local_num', '')
            clean_txt = clean_arabic(h.get('arabic_text', ''))
            clean_len = len(clean_txt)
            indexed_count += 1
            
            rec = {
                'book_key': name,
                'book_name': book_name,
                'book_num': book_num,
                'book_english_title': book_en,
                'book_arabic_title': book_ar,
                'hadith_num': h_num,
                'clean_text': clean_txt
            }
            
            if clean_len < chunk_size:
                if clean_txt not in chunk_index:
                    chunk_index[clean_txt] = []
                chunk_index[clean_txt].append(rec)
            else:
                start_idx = int(clean_len * 0.1)
                if clean_len - chunk_size >= start_idx:
                    for i in range(start_idx, clean_len - chunk_size + 1):
                        window = clean_txt[i:i+chunk_size]
                        if window not in chunk_index:
                            chunk_index[window] = []
                        if not chunk_index[window] or chunk_index[window][-1]['hadith_num'] != h_num or chunk_index[window][-1]['book_key'] != name:
                            chunk_index[window].append(rec)
                else:
                    window = clean_txt[-chunk_size:]
                    if window not in chunk_index:
                        chunk_index[window] = []
                    if not chunk_index[window] or chunk_index[window][-1]['hadith_num'] != h_num or chunk_index[window][-1]['book_key'] != name:
                        chunk_index[window].append(rec)

t1 = time.time()
print(f"Index built in {t1-t0:.2f}s. Indexed {indexed_count} hadiths. Unique keys: {len(chunk_index)}.")

# Enrich database
print("\nEnriching database with takhrij...")
t0 = time.time()
matched_count = 0
added_count = 0

for idx, h in enumerate(database):
    clean_h = clean_arabic(h.get('arabic', ''))
    clean_len = len(clean_h)
    
    # We will try up to 3 chunks to match
    chunks_to_try = []
    if clean_len > chunk_size:
        chunks_to_try.append(clean_h[-chunk_size-15:-15])
        chunks_to_try.append(clean_h[max(0, clean_len // 2 - chunk_size // 2) : max(0, clean_len // 2 - chunk_size // 2) + chunk_size])
        if clean_len > chunk_size + 30:
            chunks_to_try.append(clean_h[30:30+chunk_size])
    else:
        chunks_to_try.append(clean_h)
        
    matches = []
    seen = set()
    for chunk in chunks_to_try:
        if not chunk or len(chunk) < chunk_size and clean_len >= chunk_size:
            continue
        candidates = chunk_index.get(chunk, [])
        for c in candidates:
            if chunk in c['clean_text']:
                key = (c['book_key'], c['hadith_num'])
                if key not in seen:
                    seen.add(key)
                    matches.append(c)
        if matches:
            break
            
    # Keep the original mukhrij list
    original_mukhrij = h.get('mukhrij', [])
    new_mukhrij = list(original_mukhrij)
    
    # Determine which books are already present in original_mukhrij
    existing_books = set()
    for m in original_mukhrij:
        n_translit = m.get('n_translit', '').lower()
        n_ar = m.get('n_ar', '')
        for book_key, meta in book_meta.items():
            for kw in meta['keywords']:
                if kw.lower() in n_translit or kw in n_ar:
                    existing_books.add(book_key)
                    break
                    
    # Append matches from other books
    has_new_match = False
    for m in matches:
        b_key = m['book_key']
        # Only add matches for books NOT already in original_mukhrij
        if b_key not in existing_books:
            meta = book_meta[b_key]
            
            b_ar = clean_arabic_title(m['book_arabic_title'], 'كتاب')
            b_translit = transliterate_ar_to_la(b_ar)
            
            new_entry = {
                "n_ar": meta["n_ar"],
                "n_translit": meta["n_translit"],
                "b_ar": b_ar,
                "b_translit": b_translit,
                "b": m["book_english_title"],
                "no": m["hadith_num"],
                "url": ""
            }
            
            # Avoid adding exact duplicate entries within this run
            is_dup = False
            for existing_m in new_mukhrij:
                if existing_m.get('n_translit') == meta['n_translit'] and str(existing_m.get('no')) == str(m['hadith_num']):
                    is_dup = True
                    break
            if not is_dup:
                new_mukhrij.append(new_entry)
                added_count += 1
                has_new_match = True
                
    if has_new_match:
        matched_count += 1
        
    h['mukhrij'] = new_mukhrij
    
    if (idx + 1) % 2000 == 0:
        print(f"Processed {idx+1}/{len(database)} hadiths...")

t1 = time.time()
print(f"Enrichment completed in {t1-t0:.2f}s.")
print(f"Enriched {matched_count} hadiths with at least one new book reference.")
print(f"Added total of {added_count} cross-reference entries.")

# Save enriched database
print("Saving enriched hadis_db.json...")
with open(db_path, 'w', encoding='utf-8') as f:
    json.dump(database, f, ensure_ascii=False, indent=2)

print("Saving enriched hadis_db.js...")
js_content = f"const DYNAMIC_HADIS_DB = {json.dumps(database, ensure_ascii=False, indent=2)};"
with open(db_js_path, 'w', encoding='utf-8') as f:
    f.write(js_content)

print("Enrichment process successfully finished.")
