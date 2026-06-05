import json
import os
import re

chapters_path = r"D:\saung-hadis\shamela_chapters.json"
db_json_path = r"D:\saung-hadis\hadis_db.json"
db_js_path = r"D:\saung-hadis\hadis_db.js"

if not os.path.exists(chapters_path):
    print(f"Error: {chapters_path} not found!")
    exit(1)

with open(chapters_path, 'r', encoding='utf-8-sig') as f:
    chapters = json.load(f)

with open(db_json_path, 'r', encoding='utf-8') as f:
    database = json.load(f)

def clean_arabic_title(title, default_prefix):
    if not title:
        return ""
    title = re.sub(r'^\d+\s*[-.]\s*', '', title).strip()
    title = title.strip('[](): -§"\'')
    if default_prefix == 'كتاب':
        if not title.startswith('كتاب'):
            title = 'كتاب ' + title
    elif default_prefix == 'باب':
        if not title.startswith('باب'):
            title = 'باب ' + title
    return title

def transliterate_ar_to_la(ar_text):
    # Remove diacritics
    clean = re.sub(r'[ً-ْ]', '', ar_text)
    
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
        # Classical titles & structures
        'كتاب': 'Kitab', 'باب': 'Bab', 'أبواب': 'Abwab', 'صحيح': 'Shahih', 'الحديث': 'al-Hadits',
        'الإيمان': 'al-Iman', 'الوضوء': 'al-Wudhu', 'الصلاة': 'al-Shalat',
        'الطهارة': 'al-Thaharah', 'بدء': 'Bad’', 'الوحي': 'al-Wahy',
        'رسول': 'Rasul', 'الله': 'Allah', 'النبي': 'al-Nabi', 'قول': 'Qaul',
        'فرض': 'Fardhu', 'غسل': 'Ghasl', 'الرجلين': 'al-Rijlayn',
        'اليدين': 'al-Yadayn', 'المسلم': 'al-Muslim', 'الإسلام': 'al-Islam',
        'مقدمة': 'Muqaddimah', 'شعب': 'Syu\'ab', 'أمر': 'Amr', 'أمور': 'Umur',
        'حب': 'Hubb', 'أخ': 'Akh', 'نفس': 'Nafs', 'عام': 'Aam',
        'الزكاة': 'al-Zakat', 'الصوم': 'al-Shaum', 'صيام': 'Siyam',
        'الحج': 'al-Hajj', 'النكاح': 'al-Nikah', 'الطلاق': 'al-Thalaq',
        'البيوع': 'al-Buyu\'', 'بيوع': 'Buyu\'', 'الجهad': 'al-Jihad',
        'جهاد': 'Jihad', 'الإمارة': 'al-Imarah', 'إمارة': 'Imarah',
        'الصيد': 'al-Shaid', 'الذبائح': 'al-Dhabaih', 'الأضاحي': 'al-Adhahi',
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
        
        # New common terms from Maktabah Shamela
        'القرآن': 'al-Qur’ān', 'ذكر': 'Dhikr', 'إذا': 'Idhā', 'تفسير': 'Tafsir',
        'فضل': 'Fadhl', 'فضائل': 'Fadhā’il', 'المناقب': 'al-Manāqib', 'النهي': 'an-Nahy',
        'مناسك': 'Manāsik', 'المغازي': 'al-Maghāzī', 'سورة': 'Surah', 'صفة': 'Sifah',
        'أبي': 'Abī', 'الاختلاف': 'al-Ikhtilāf', 'الأذان': 'al-Adhān', 'الأدب': 'al-Adab',
        'الليل': 'al-Layl', 'مناقب': 'Manāqib', 'الدعوات': 'ad-Da‘awāt', 'يوم': 'Yawm',
        'قوله': 'Qawluh', 'الرجل': 'ar-Rajul', 'اللباس': 'al-Libās', 'الإمام': 'al-Imām',
        'النساء': 'an-Nisā’', 'المساجد': 'al-Masājid', 'اختلاف': 'Ikhtilāf', 'بيع': 'Bay‘',
        'الnaqilin': 'an-Nāqilīn', 'قيام': 'Qiyām', 'أهل': 'Ahl', 'البر': 'al-Birr',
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
    
    words = clean.split()
    res = []
    for word in words:
        clean_word = re.sub(r'[^؀-ۿ]', '', word)
        if not clean_word:
            res.append(word)
            continue
            
        # Check prefixes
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
                
        # Check in word_map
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
            
        # Standard transliteration
        is_al = False
        al_prefix = "al-"
        word_part = base_word
        
        if base_word.startswith('ال') and len(base_word) > 2:
            is_al = True
            third_char = base_word[2]
            if third_char in sun_map:
                al_prefix = sun_map[third_char] + "-"
            word_part = base_word[2:]
            
        # vowel-filler logic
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

success_count = 0
not_found_count = 0

for h in database:
    sources = h.get("sources", [])
    if not sources:
        continue
    source = sources[0]
    parts = source.split(" No. ")
    if len(parts) != 2:
        continue
    book_title, hno = parts[0].strip(), parts[1].strip()
    book_key = book_title.lower()
    
    if book_key in chapters:
        hno_int = None
        try:
            hno_int = int(hno)
        except ValueError:
            pass
            
        mapping = None
        if hno in chapters[book_key]:
            mapping = chapters[book_key][hno]
        elif hno_int is not None:
            all_keys = []
            for k in chapters[book_key].keys():
                try:
                    all_keys.append(int(k))
                except ValueError:
                    pass
            all_keys.sort()
            preceding_keys = [k for k in all_keys if k < hno_int]
            if preceding_keys:
                closest_key = str(preceding_keys[-1])
                mapping = chapters[book_key][closest_key]
                
        if mapping is not None:
            kitab_ar = clean_arabic_title(mapping["kitab"], 'كتاب')
            bab_ar = clean_arabic_title(mapping["bab"], 'باب')
            b_ar = f"{kitab_ar} - {bab_ar}"
            
            kitab_la = transliterate_ar_to_la(kitab_ar)
            bab_la = transliterate_ar_to_la(bab_ar)
            b_translit = f"{kitab_la} - {bab_la}"
            
            mukhrij_list = h.get("mukhrij", [])
            if mukhrij_list:
                m = mukhrij_list[0]
                m["b_ar"] = b_ar
                m["b_translit"] = b_translit
                success_count += 1
        else:
            if book_key in ['bukhari', 'muslim', 'nasai', 'tirmidzi']:
                not_found_count += 1

print(f"Enriched: {success_count} | Mismatches: {not_found_count}")

with open(db_json_path, 'w', encoding='utf-8') as f:
    json.dump(database, f, ensure_ascii=False, indent=2)

js_content = f"const DYNAMIC_HADIS_DB = {json.dumps(database, ensure_ascii=False, indent=2)};"
with open(db_js_path, 'w', encoding='utf-8') as f:
    f.write(js_content)

print("Enrichment completed successfully!")
