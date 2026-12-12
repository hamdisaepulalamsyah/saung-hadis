import json, glob, os, re

REPL = [
    (' رضي الله عنهما', " raḍiyallāhu 'anhumā"),
    (' رضي الله عنها', " raḍiyallāhu 'anhā"),
    (' رضي الله عنه', " raḍiyallāhu 'anhu"),
    (' رضي الله عنهم', " raḍiyallāhu 'anhum"),
    ('رضي الله عنهما', "raḍiyallāhu 'anhumā"),
    ('رضي الله عنها', "raḍiyallāhu 'anhā"),
    ('رضي الله عنه', "raḍiyallāhu 'anhu"),
    ('رضي الله عنهم', "raḍiyallāhu 'anhum"),
]

fixed = 0
changed_files = 0

for path in sorted(glob.glob('chunks/chunk_*.json')):
    with open(path, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    file_changed = False
    for h in arr:
        ra = str(h.get('rawi_awal', ''))
        new_ra = ra
        for old_p, new_p in REPL:
            if old_p in new_ra:
                new_ra = new_ra.replace(old_p, new_p)
        new_ra = re.sub(r'\s{2,}', ' ', new_ra).strip()
        if new_ra != ra:
            h['rawi_awal'] = new_ra
            fixed += 1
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

print(f"Tahap 25q selesai: fixed_rawi_awal={fixed}, changed_files={changed_files}")
