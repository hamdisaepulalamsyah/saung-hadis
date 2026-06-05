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
    clean = re.sub(r'[\u064B-\u0652]', '', ar_text)
    
    char_map = {
        'أ': 'A', 'إ': 'I', 'آ': 'Aa', 'ا': 'a', 'ب': 'b', 'ت': 't', 'ث': 'ts',
        'ج': 'j', 'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z',
        'س': 's', 'ش': 'sy', 'ص': 'sh', 'ض': 'dh', 'ط': 'th', 'ظ': 'zh',
        'ع': "'a", 'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l',
        'م': 'm', 'ن': 'n', 'ه': 'h', 'و': 'w', 'ي': 'y', 'ى': 'a',
        'ة': 'h', 'ء': "'", 'ئ': "'", 'ؤ': "'"
    }
    
    word_map = {
        'كتاب': 'Kitab', 'باب': 'Bab', 'صحيح': 'Shahih', 'الحديث': 'al-Hadits',
        'الإيمان': 'al-Iman', 'الوضوء': 'al-Wudhu', 'الصلاة': 'al-Shalat',
        'الطهارة': 'al-Thaharah', 'بدء': 'Bad’', 'الوحي': 'al-Wahy',
        'رسول': 'Rasul', 'الله': 'Allah', 'النبي': 'al-Nabi', 'قول': 'Qaul',
        'فرض': 'Fardhu', 'غسل': 'Ghasl', 'الرجلين': 'al-Rijlayn',
        'اليدين': 'al-Yadayn', 'المسلم': 'al-Muslim', 'الإسلام': 'al-Islam',
        'مقدمة': 'Muqaddimah', 'شعب': 'Syu\'ab', 'أمر': 'Amr', 'أمور': 'Umur',
        'حب': 'Hubb', 'أخ': 'Akh', 'نفس': 'Nafs', 'عام': 'Aam',
        'الزكاة': 'al-Zakat', 'الصوم': 'al-Shaum', 'صيام': 'Siyam',
        'الحج': 'al-Hajj', 'النكاح': 'al-Nikah', 'الطلاق': 'al-Thalaq',
        'البيوع': 'al-Buyu\'', 'بيوع': 'Buyu\'', 'الجهاد': 'al-Jihad',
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
        'التهجد': 'al-Tahajjud', 'الاعتصار': 'al-I\'tishar'
    }
    
    words = clean.split()
    res = []
    for word in words:
        clean_word = re.sub(r'[^\u0600-\u06FF]', '', word)
        if clean_word in word_map:
            punc_before = word[:word.index(clean_word)] if clean_word in word else ''
            punc_after = word[word.index(clean_word)+len(clean_word):] if clean_word in word else ''
            res.append(punc_before + word_map[clean_word] + punc_after)
        else:
            tr_word = ""
            is_al = False
            if word.startswith('ال'):
                is_al = True
                word_part = word[2:]
            else:
                word_part = word
                
            for c in word_part:
                tr_word += char_map.get(c, c)
                
            tr_word = tr_word.replace('aa', 'a').replace('ii', 'i').replace('uu', 'u')
            tr_word = tr_word.capitalize()
            
            if is_al:
                res.append("al-" + tr_word)
            else:
                res.append(tr_word)
                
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
    
    if book_key in chapters and hno in chapters[book_key]:
        mapping = chapters[book_key][hno]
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
