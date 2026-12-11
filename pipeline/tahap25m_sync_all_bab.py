import json, glob, os

with open('etalase/bab.json', 'r', encoding='utf-8') as f:
    old_bab = json.load(f)

slug_map = {
    'Ṣaḥīḥ al-Bukhārī': 'bukhari',
    'Ṣaḥīḥ Muslim': 'muslim',
    'Jāmi‘ at-Tirmidhī': 'tirmidhi',
    'Sunan an-Nasā’ī': 'an_nasai',
    'Sunan Abī Dāwūd': 'abi_dawud',
    'Sunan Ibn Mājah': 'ibn_majah',
    'Muwaṭṭa’ Mālik': 'malik',
    'Musnad Aḥmad': 'ahmad',
    'Sunan al-Dārimī': 'darimi',
}

default_kitab_ar = {
    'bukhari': 'أبواب متفرقة من صحيح البخاري',
    'muslim': 'أبواب متفرقة من صحيح مسلم',
    'tirmidhi': 'أبواب متفرقة من جامع الترمذي',
    'an_nasai': 'أبواب متفرقة من سنن النسائي',
    'abi_dawud': 'أبواب متفرقة من سنن أبي داود',
    'ibn_majah': 'أبواب متفرقة من سنن ابن ماجه',
    'malik': 'أبواب متفرقة من موطأ مالك',
    'ahmad': 'أحاديث متفرقة من مسند أحمد',
    'darimi': 'أبواب متفرقة من سنن الدارمي',
}

new_bab = {slug: {} for slug in slug_map.values()}
added_from_chunks = {slug: 0 for slug in slug_map.values()}
kept_from_old = {slug: 0 for slug in slug_map.values()}

for path in sorted(glob.glob('chunks/chunk_*.json')):
    with open(path, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    for h in arr:
        m0 = h.get('mukhrij', [{}])[0] if h.get('mukhrij') else {}
        nt = m0.get('n_translit', '')
        slug = slug_map.get(nt)
        if not slug:
            continue
        no = str(m0.get('no', '')).strip()
        if not no:
            continue
        if no in new_bab[slug]:
            continue
        old_entry = old_bab.get(slug, {}).get(no)
        b_ar = str(m0.get('b_ar', '')).strip()
        if old_entry and old_entry.get('kitab_bab'):
            new_bab[slug][no] = old_entry
            kept_from_old[slug] += 1
        elif b_ar:
            if ' - ' in b_ar:
                kb, bb = b_ar.split(' - ', 1)
                new_bab[slug][no] = {'kitab_bab': kb.strip(), 'bab': bb.strip()}
            else:
                new_bab[slug][no] = {'kitab_bab': b_ar, 'bab': b_ar}
            added_from_chunks[slug] += 1
        else:
            b_id = str(m0.get('b', '')).strip()
            new_bab[slug][no] = {
                'kitab_bab': default_kitab_ar[slug],
                'bab': b_id if b_id else 'باب'
            }
            added_from_chunks[slug] += 1

old_size = os.path.getsize('etalase/bab.json')
with open('etalase/bab.json', 'w', encoding='utf-8') as f:
    json.dump(new_bab, f, ensure_ascii=False, separators=(',', ':'))
new_size = os.path.getsize('etalase/bab.json')

print(f"etalase/bab.json size: {old_size/1024/1024:.2f} MB -> {new_size/1024/1024:.2f} MB")
for slug in ['bukhari','muslim','abi_dawud','tirmidhi','an_nasai','ibn_majah','malik','ahmad','darimi']:
    print(f"  {slug:10s}: total={len(new_bab[slug]):5d} (kept={kept_from_old[slug]:5d}, added={added_from_chunks[slug]:3d})")
