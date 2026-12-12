import json
import re
import unicodedata

def norm_match(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')
    s = re.sub(r"[‘’'`ʻʿʾ\-]", " ", s).lower()
    s = re.sub(r"\b(ibn|ibnu|bin|binti|al|el)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()

with open('rawi_bios.json', encoding='utf-8') as f:
    bios = json.load(f)

bio_by_norm = {}
for k, v in bios.items():
    if isinstance(v, dict):
        nm = v.get('nama') or k
        if nm and not re.search(r'(aa|uu|ii)', nm):
            nk = norm_match(nm)
            if nk and nk not in bio_by_norm:
                bio_by_norm[nk] = nm

with open('rawi_index_compact.json', encoding='utf-8') as f:
    ri = json.load(f)

# Explicit high-frequency classical narrator fixes
EXACT_FIXES = {
    "Shuʻbatu bin Alḥajaaāji": "Syu‘bah ibn al-Ḥajjāj",
    "Sufyānu Althaawrīuu": "Sufyān ats-Tsaurī",
    "Ḥamaaādu bin Salamata": "Ḥammād ibn Salamah",
    "Ḥamaaādu bin Zaydin": "Ḥammād ibn Zaid",
    "Hanaaādu bin Alsaarīii": "Hannād ibn as-Sarī",
    "Abū Salamata bin ʻAbdi Alraaḥmani": "Abū Salamah ibn ‘Abdirraḥmān",
    "Hishāmu bin ʻAmaaārin": "Hisyām ibn ‘Ammār",
    "Abū Mūsá Alʼashʻarīii": "Abū Mūsā al-Asy‘arī",
    "Isḥāq bin Manṣūrin Alsaalūlīuu": "Isḥāq ibn Manṣūr as-Salūlī",
    "ʻAbdu Allaahi bin Almubāraki": "‘Abdullāh ibn al-Mubārak",
    "ʻUbaydu Allaahi bin Mūsá": "‘Ubaidullāh ibn Mūsā",
    "Khālidun Alḥadhaaāʼu": "Khālid al-Ḥadzdzā’",
    "Ismāʻīlu Abnu ʻUlayaata": "Ismā‘īl ibn ‘Ulayyah",
    "Ḥumaydu bin ʻAbdi Alraaḥmani Alḥimyarīuu": "Ḥumaid ibn ‘Abdirraḥmān al-Ḥimyarī",
    "Bishru bin Almufaḍaali": "Bisyr ibn al-Mufaḍḍal",
}

def clean_translit(name):
    if name in EXACT_FIXES:
        return EXACT_FIXES[name]
    s = name
    # Fix doubled vowel artifacts from naive shaddah/i'rab conversion
    s = re.sub(r'aaā', 'ā', s)
    s = re.sub(r'iiī', 'ī', s)
    s = re.sub(r'uuū', 'ū', s)
    s = re.sub(r'aa', 'ā', s)
    s = re.sub(r'ii\b', 'ī', s)
    s = re.sub(r'uu\b', '', s)
    s = re.sub(r'īuu\b', 'ī', s)
    s = re.sub(r'īii\b', 'ī', s)
    s = re.sub(r'\bAl([a-zāīūḥṣḍṭẓʻ‘’])', lambda m: 'al-' + m.group(1), s)
    s = re.sub(r'\bAbnu\b', 'ibn', s)
    s = re.sub(r'\bbin\b', 'ibn', s)
    # Clean i'rab trailing u/a/i on well-known endings when doubled-vowel was present
    s = re.sub(r'\s+', ' ', s).strip()
    return s

fixed = 0
for k, v in ri.items():
    disp = v[0]
    if disp in EXACT_FIXES:
        v[0] = EXACT_FIXES[disp]
        fixed += 1
    elif re.search(r'(aaā|aa|ii|uu)', disp):
        # Try matching clean name from rawi_bios first
        nk = norm_match(disp)
        if nk in bio_by_norm and not re.search(r'(aa|ii|uu)', bio_by_norm[nk]):
            v[0] = bio_by_norm[nk]
        else:
            v[0] = clean_translit(disp)
        if v[0] != disp:
            fixed += 1

with open('rawi_index_compact.json', 'w', encoding='utf-8') as f:
    json.dump(ri, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_index_compact.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_INDEX_COMPACT = ')
    json.dump(ri, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_INDEX_COMPACT = RAWI_INDEX_COMPACT;\n')

print(f"Cleaned {fixed} garbled transliterations in rawi_index_compact!")
rem = [v[0] for v in ri.values() if re.search(r'(aaā|īuu|īii)', v[0])]
print("Remaining severe artifacts:", len(rem), rem[:10])
