import json, glob, os, re

SUNNAH_SLUG = {
    'Ṣaḥīḥ al-Bukhārī': 'bukhari',
    'Ṣaḥīḥ Muslim': 'muslim',
    'Sunan Abī Dāwūd': 'abudawud',
    'Jāmi‘ at-Tirmidhī': 'tirmidhi',
    'Sunan an-Nasā’ī': 'nasai',
    'Sunan Ibn Mājah': 'ibnumajah',
    'Musnad Aḥmad': 'ahmad',
    'Muwaṭṭa’ Mālik': 'malik',
    'Sunan al-Dārimī': 'darimi',
}

updated_urls = 0
changed_files = 0

for path in sorted(glob.glob('chunks/chunk_*.json')):
    with open(path, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    file_changed = False
    for h in arr:
        for m in h.get('mukhrij', []):
            u = str(m.get('url', '')).strip().rstrip('/')
            if u in ('https://dorar.net', 'https://al-maktaba.org'):
                slug = SUNNAH_SLUG.get(m.get('n_translit', ''))
                no_m = re.match(r'^(\d+)', str(m.get('no', '')).strip())
                if slug and no_m:
                    m['url'] = f"https://sunnah.com/{slug}:{no_m.group(1)}"
                    updated_urls += 1
                    file_changed = True
    if file_changed:
        changed_files += 1
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
        idx_str = os.path.basename(path).replace('chunk_', '').replace('.json', '')
        js_path = os.path.join('chunks', f'chunk_{idx_str}.js')
        if os.path.exists(js_path):
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{idx_str}] = ")
                json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
                f.write(";")

print(f"Tahap 25o selesai: updated_urls={updated_urls}, changed_files={changed_files}")
