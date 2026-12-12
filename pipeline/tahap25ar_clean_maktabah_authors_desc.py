import json
import re
from collections import Counter

s = open('perpustakaan_db.js', encoding='utf-8').read()
prefix = s[:s.index('[')]
arr = json.loads(s[s.index('['):s.rindex(']')+1])
suffix = s[s.rindex(']')+1:]

AUTHOR_MAP = {
    "الحسن بن عبد الرحمن الرامهرمزي": "Al-Ḥasan ibn ‘Abdirraḥmān ar-Rāmahurmuzī",
    "الإمام الخطيب البغدادي": "Al-Imām al-Khaṭīb al-Baghdādī",
    "الإمام الحاكم النيسابوري": "Al-Imām al-Ḥākim an-Naisābūrī",
    "الحاكم النيسابوري": "Al-Ḥākim an-Naisābūrī",
    "محمد بن عبد الله الحاكم أبو عبد الله": "Al-Ḥākim an-Naisābūrī (Abū ‘Abdillāh)",
    "الإمام ابن الصلاح": "Al-Imām Ibnu ash-Shalāḥ",
    "الإمام مسلم بن الحجاج": "Al-Imām Muslim ibn al-Ḥajjāj",
    "مسلم بن الحجاج": "Al-Imām Muslim ibn al-Ḥajjāj",
    "الإمام النووي": "Al-Imām an-Nawawī",
    "محيي الدين أبو زكريا يحيى بن شرف النووي الدمشقي": "Muḥyiddīn Yaḥyā ibn Syaraf an-Nawawī",
    "الحافظ الذهبي": "Al-Ḥāfiẓ Syamsuddīn adz-Dzahabī",
    "شمس الدين الذهبي": "Al-Ḥāfiẓ Syamsuddīn adz-Dzahabī",
    "الذهبي": "Al-Ḥāfiẓ Syamsuddīn adz-Dzahabī",
    "الحافظ ابن حجر العسقلاني": "Al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī",
    "ابن حجر العسقلاني": "Al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī",
    "أحمد بن علي بن حجر العسقلاني أبو الفضل شهاب الدين": "Al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī",
    "الحافظ العراقي": "Al-Ḥāfiẓ Zainuddīn al-‘Irāqī",
    "الحافظ ابن الملقن": "Al-Ḥāfiẓ Ibnu al-Mulaqqin",
    "ابن الملقن": "Al-Ḥāfiẓ Ibnu al-Mulaqqin",
    "الإمام بدر الدين ابن جماعة": "Al-Imām Badruddīn Ibnu Jamā‘ah",
    "إسماعيل بن عمر بن كثير القرشي الدمشقي أبو الفداء عماد الدين": "Al-Ḥāfiẓ Ibnu Katsīr ad-Dimasyqī",
    "ابن كثير": "Al-Ḥāfiẓ Ibnu Katsīr ad-Dimasyqī",
    "الإمام الزركشي الشافعي": "Al-Imām Badruddīn az-Zarkasyī",
    "جلال الدين السيوطي": "Al-Imām Jalāluddīn as-Suyūṭī",
    "السيوطي": "Al-Imām Jalāluddīn as-Suyūṭī",
    "السخاوي": "Al-Ḥāfiẓ Syamsuddīn as-Sakhāwī",
    "الأمير الصنعاني": "Al-Amīr Muḥammad ibn Ismā‘īl aṣ-Ṣan‘ānī",
    "محمد بن إسماعيل الصنعاني": "Al-Amīr Muḥammad ibn Ismā‘īl aṣ-Ṣan‘ānī",
    "أحمد شاكر": "Syaikh Aḥmad Muḥammad Syākir",
    "أحمد محمد شاكر": "Syaikh Aḥmad Muḥammad Syākir",
    "أبو بكر أحمد بن الحسين البيهقي": "Al-Imām Abū Bakr al-Baihaqī",
    "الإمام البخاري": "Al-Imām Muḥammad ibn Ismā‘īl al-Bukhārī",
    "أبو عيسى الترمذي": "Al-Imām Abū ‘Īsā at-Tirmidzī",
    "أبو داود السجستاني": "Al-Imām Abū Dāwud as-Sijistānī",
    "الإمام النسائي": "Al-Imām Aḥmad ibn Syu‘aib an-Nasā’ī",
    "ابن ماجه القزويني": "Al-Imām Ibnu Mājah al-Qazwīnī",
    "الإمام مالك بن أنس": "Al-Imām Mālik ibn Anas",
    "الإمام أحمد بن حنبل": "Al-Imām Aḥmad ibn Ḥanbal",
    "الإمام الدارمي": "Al-Imām ‘Abdullāh ad-Dārimī",
    "الحافظ المزي": "Al-Ḥāfiẓ Jamāluddīn al-Mizzī",
    "جمال الدين المزي": "Al-Ḥāfiẓ Jamāluddīn al-Mizzī",
    "ابن أبي حاتم الرازي": "Al-Imām Ibnu Abī Ḥātim ar-Rāzī",
    "يحيى بن معين": "Al-Imām Yaḥyā ibn Ma‘īn",
    "ابن حبان البستي": "Al-Imām Ibnu Ḥibbān al-Bustī",
    "علي بن حسن الحلبي الأثري": "Syaikh ‘Alī ibn Ḥasan al-Ḥalabī",
    "علي حسن عبد الحميد الحلبي الأثري": "Syaikh ‘Alī ibn Ḥasan al-Ḥalabī",
    "عائشة بنت الشاطئ": "Dr. ‘Ā’isyah ‘Abdurraḥmān (Bint asy-Syāṭi’)",
    "ابن دقيق العيد- الإمام الذهبي": "Ibnu Daqīq al-‘Īd & al-Ḥāfiẓ adz-Dzahabī",
    "الشريف العوني": "Dr. Syarīf Ḥātim al-‘Aunī",
    "عبدالقادر أحمد سليماني أبو الزهراء": "‘Abdul Qādir Aḥmad Sulaimānī",
    "عيد فهمي": "Syaikh ‘Īd Fahmī",
}

CHAR_MAP = {
    'ا': 'a', 'أ': 'a', 'إ': 'i', 'آ': 'ā', 'ب': 'b', 'ت': 't', 'ث': 'ts',
    'ج': 'j', 'ح': 'ḥ', 'خ': 'kh', 'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z',
    'س': 's', 'ش': 'sy', 'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ع': '‘',
    'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'ة': 'h', 'و': 'w', 'ي': 'y', 'ى': 'ā', 'ئ': '’', 'ؤ': '’',
    'ء': '’', 'َ': 'a', 'ِ': 'i', 'ُ': 'u', 'ً': 'an', 'ٍ': 'in', 'ٌ': 'un',
    'ْ': '', 'ّ': '', 'ـ': ''
}

def ar_to_latin(text):
    t = str(text or '').strip()
    if t in AUTHOR_MAP:
        return AUTHOR_MAP[t]
    # Replace common prefixes/words
    words = t.split()
    out = []
    WORD_MAP = {
        'بن': 'ibn', 'ابن': 'Ibnu', 'أبو': 'Abū', 'أبي': 'Abī', 'عبد': '‘Abd',
        'الله': 'Allāh', 'الرحمن': 'ar-Raḥmān', 'الإمام': 'Al-Imām', 'الحافظ': 'Al-Ḥāfiẓ',
        'الشيخ': 'Asy-Syaikh', 'الدين': 'ad-Dīn', 'محمد': 'Muḥammad', 'أحمد': 'Aḥmad',
        'علي': '‘Alī', 'عمر': '‘Umar', 'عثمان': '‘Utsmān', 'يحيى': 'Yaḥyā',
        'إبراهيم': 'Ibrāhīm', 'إسماعيل': 'Ismā‘īl', 'سليمان': 'Sulaimān', 'داود': 'Dāwud',
        'موسى': 'Mūsā', 'عيسى': '‘Īsā', 'صالح': 'Ṣāliḥ', 'حسن': 'Ḥasan', 'حسين': 'Ḥusain',
        'الشافعي': 'asy-Syāfi‘ī', 'الحنبلي': 'al-Ḥanbalī', 'المالكي': 'al-Mālikī',
        'الحنفي': 'al-Ḥanafī', 'الدمشقي': 'ad-Dimasyqī', 'المصري': 'al-Miṣrī',
        'البغدادي': 'al-Baghdādī', 'العسقلاني': 'al-‘Asqalānī', 'النيسابوري': 'an-Naisābūrī',
        'الألباني': 'al-Albānī', 'المقدسي': 'al-Maqdisī', 'القرشي': 'al-Qurasyī',
        'الذهبي': 'adz-Dzahabī', 'السيوطي': 'as-Suyūṭī', 'النووي': 'an-Nawawī',
        'البيهقي': 'al-Baihaqī', 'الخطيب': 'al-Khaṭīb', 'الدارقطني': 'ad-Dāraquṭnī',
        'المزي': 'al-Mizzī', 'السخاوي': 'as-Sakhāwī', 'البخاري': 'al-Bukhārī',
        'مسلم': 'Muslim', 'الترمذي': 'at-Tirmidzī', 'النسائي': 'an-Nasā’ī',
        'الأثري': 'al-Atsarī', 'رحمه': 'raḥimahullāh',
    }
    for w in words:
        clean_w = re.sub(r'[،,()\-]', '', w)
        if clean_w in WORD_MAP:
            out.append(WORD_MAP[clean_w])
        else:
            conv = ''.join(CHAR_MAP.get(ch, ch) for ch in w)
            if conv.startswith('al') and len(conv) > 3 and not conv.startswith('al-'):
                conv = 'al-' + conv[2:]
            conv = conv.capitalize() if out == [] else conv
            out.append(conv)
    res = ' '.join(out)
    res = re.sub(r'\s+', ' ', res).strip()
    return res

translit_cnt = 0
mixed_fixed = 0
for item in arr:
    m_ar = item.get('muallif_ar') or item.get('muallif_id') or ''
    m_lat = ar_to_latin(m_ar)
    if re.search(r'[\u0600-\u06FF]', item.get('muallif_id') or ''):
        item['muallif_id'] = m_lat
        translit_cnt += 1
    desc = item.get('deskripsi') or ''
    if re.search(r'karya [\u0600-\u06FF]', desc):
        item['deskripsi'] = re.sub(r'karya [\u0600-\u06FF\s،\-]+(?= untuk| yang|\.)', f'karya {m_lat}', desc)
        # Fallback if regex didn't match end
        if re.search(r'[\u0600-\u06FF]', item['deskripsi']):
            item['deskripsi'] = re.sub(r'karya [\u0600-\u06FF\s،\-]+', f'karya {m_lat} ', item['deskripsi']).strip()
        mixed_fixed += 1

# Differentiate duplicate descriptions using edition/parenthetical/jilid info
desc_counts = Counter(x.get('deskripsi') for x in arr)
seen_desc = Counter()
dup_fixed = 0
for item in arr:
    d = item.get('deskripsi') or ''
    if desc_counts[d] > 1:
        seen_desc[d] += 1
        jid = item.get('judul_id') or ''
        m_paren = re.search(r'\(([^)]+)\)\s*$', jid)
        jilid_tot = item.get('jilid_total') or 1
        tag_parts = []
        if m_paren:
            tag_parts.append(m_paren.group(1).strip())
        elif jilid_tot > 1:
            tag_parts.append(f'edisi {jilid_tot} jilid')
        else:
            tag_parts.append(f'edisi koleksi #{seen_desc[d]}')
        suffix_note = f" ({', '.join(tag_parts)})."
        base = d.rstrip('.')
        if base.endswith(')'):
            item['deskripsi'] = f"{base}, {', '.join(tag_parts)}."
        else:
            item['deskripsi'] = base + suffix_note
        dup_fixed += 1

with open('perpustakaan_db.js', 'w', encoding='utf-8') as f:
    f.write(prefix + json.dumps(arr, ensure_ascii=False, separators=(',', ':')) + suffix)

print(f"Maktabah cleaned: {translit_cnt} muallif_id transliterated, {mixed_fixed} mixed-Arabic desc fixed, {dup_fixed} duplicate desc differentiated.")
