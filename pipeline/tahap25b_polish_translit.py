#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25b_polish_translit.py
Membersihkan sisa typo transliterasi sanad (' Bn ' -> ' ibn ', 'Alqmah -> 'Alqamah)
dan memperbaiki 1 spasi terlewat pada matan Hadis #1 ('الْمِنْبَرِقَالَ' -> 'الْمِنْبَرِ قَالَ').
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def clean_node_translit(s):
    if not s:
        return s
    t = re.sub(r'\s+Bn\s+', ' ibn ', s)
    t = t.replace('Alqmah', 'Alqamah')
    return t


def main():
    chunk_files = sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')))
    sanad_fixed = 0
    matan_fixed = 0
    changed_chunks = 0

    for p in chunk_files:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        dirty = False
        for h in data:
            ar = h.get('arabic') or ''
            if 'الْمِنْبَرِقَالَ' in ar:
                h['arabic'] = ar.replace('الْمِنْبَرِقَالَ', 'الْمِنْبَرِ قَالَ')
                matan_fixed += 1
                dirty = True

            for node in (h.get('sanad') or []):
                nt = node.get('name_translit')
                if nt:
                    new_nt = clean_node_translit(nt)
                    if new_nt != nt:
                        node['name_translit'] = new_nt
                        sanad_fixed += 1
                        dirty = True

        if dirty:
            changed_chunks += 1
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            m = re.match(r'chunk_(\d+)\.json$', os.path.basename(p))
            if m:
                idx = m.group(1)
                js_path = os.path.join(ROOT, 'chunks', f'chunk_{idx}.js')
                js_content = (
                    "if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {}; "
                    f"LOADED_HADITH_CHUNKS[{idx}] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ";"
                )
                with open(js_path, 'w', encoding='utf-8') as f:
                    f.write(js_content)

    print(f"Tahap 25b selesai: matan_fixed={matan_fixed}, sanad_fixed={sanad_fixed}, changed_chunks={changed_chunks}")


if __name__ == '__main__':
    main()
