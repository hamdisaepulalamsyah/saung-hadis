#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25k_sync_muslim_bab.py
Menyinkronkan etalase/bab.json['muslim'] langsung dari mukhrij[].b_ar milik 4.930 hadis
Sahih Muslim di chunks/ agar nomor hadis dan susunan bab 100% cocok saat diklik.
"""

import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    muslim_by_no = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json'))):
        with open(p, 'r', encoding='utf-8') as f:
            for h in json.load(f):
                srcs = h.get('sources') or []
                if not srcs or not srcs[0].startswith('Muslim No.'):
                    continue
                no_str = srcs[0].replace('Muslim No.', '').strip()
                b_ar = ''
                for mk in (h.get('mukhrij') or []):
                    if (mk.get('b_ar') or '').strip():
                        b_ar = mk['b_ar'].strip()
                        break
                muslim_by_no[no_str] = b_ar

    sorted_nos = sorted(muslim_by_no.keys(), key=lambda x: int(x) if x.isdigit() else 999999)
    parsed = {}
    for no in sorted_nos:
        b_ar = muslim_by_no[no]
        if not b_ar:
            parsed[no] = None
            continue
        if ' - ' in b_ar:
            k_bab, bab = b_ar.split(' - ', 1)
            parsed[no] = {'kitab_bab': k_bab.strip(), 'bab': bab.strip()}
        else:
            parsed[no] = {'kitab_bab': b_ar.strip(), 'bab': 'Umum'}

    # Isi nomor yang b_ar-nya kosong jika diapit atau berurutan dengan kitab_bab yang sama
    last_kitab = 'أبواب متفرقة'
    for i, no in enumerate(sorted_nos):
        if parsed[no] is not None:
            last_kitab = parsed[no]['kitab_bab']
        else:
            # Cek apakah nomor berikutnya masih kitab_bab yang sama atau pakai last_kitab
            next_kitab = None
            for j in range(i + 1, min(i + 5, len(sorted_nos))):
                if parsed[sorted_nos[j]] is not None:
                    next_kitab = parsed[sorted_nos[j]]['kitab_bab']
                    break
            kb = last_kitab if (next_kitab == last_kitab or next_kitab is None) else last_kitab
            parsed[no] = {'kitab_bab': kb, 'bab': 'أبواب متفرقة'}

    bab_path = os.path.join(ROOT, 'etalase', 'bab.json')
    with open(bab_path, 'r', encoding='utf-8') as f:
        bab_db = json.load(f)

    bab_db['muslim'] = parsed
    with open(bab_path, 'wb') as f:
        f.write(json.dumps(bab_db, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

    unique_kitabs = len(set(v['kitab_bab'] for v in parsed.values()))
    print(f"Tahap 25k selesai: muslim entries={len(parsed)}, unique kitab_bab={unique_kitabs}")


if __name__ == '__main__':
    main()
