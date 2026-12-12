import glob
import json
import os
import re

fixed_nodes = 0
modified_chunks = 0

for jpath in sorted(glob.glob('chunks/chunk_*.json')):
    arr = json.load(open(jpath, encoding='utf-8'))
    changed = False
    for h in arr:
        for node in (h.get('sanad') or []):
            nt = node.get('name_translit') or ''
            if re.match(r"^[‘'ʻʿ`][a-z]", nt):
                # Special clean fix for 'al-Qamah -> ‘Alqamah
                if re.match(r"^[‘'ʻʿ`]al-Qamah\b", nt, re.I):
                    nt_new = re.sub(r"^[‘'ʻʿ`]al-Qamah\b", "‘Alqamah", nt, flags=re.I)
                else:
                    nt_new = "‘" + nt[1].upper() + nt[2:]
                if nt_new != nt:
                    node['name_translit'] = nt_new
                    fixed_nodes += 1
                    changed = True
    if changed:
        modified_chunks += 1
        with open(jpath, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
        # Sync matching .js file
        base = os.path.basename(jpath).replace('.json', '')
        idx = base.split('_')[1]
        jspath = os.path.join('chunks', f'{base}.js')
        with open(jspath, 'w', encoding='utf-8') as f:
            f.write(f'window.HADIS_CHUNK_{idx} = ')
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
            f.write(';\n')

print(f"Fixed {fixed_nodes} sanad nodes across {modified_chunks} chunk files.")
