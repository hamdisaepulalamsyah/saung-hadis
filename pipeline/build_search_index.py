#!/usr/bin/env python3
"""
pipeline/build_search_index.py
Membangun indeks pencarian instan super cepat, akurat, dan hemat untuk Saung Hadis:
- Keys per-item:
  'i': ID hadis (integer)
  's': Sumber (misal 'Bukhari No. 1')
  'a': Teks Arab matan (tanpa tashkeel, 150 char)
  't': Cuplikan terjemahan asli (240 char)
  'c': Kode derajat ('s', 'hs', 'h', 'd', 'm')
"""

import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLIM_INDEX_PATH = os.path.join(ROOT, 'hadis_search_index_slim.json')

def norm_ar(s):
    if not s:
        return ''
    out = []
    for ch in str(s).strip():
        o = ord(ch)
        if 0x64B <= o <= 0x652:
            continue
        if ch in 'أإآ':
            ch = 'ا'
        elif ch == 'ى':
            ch = 'ي'
        elif ch == 'ة':
            ch = 'ه'
        out.append(ch.lower())
    return ''.join(out)

def main():
    print("Membaca seluruh berkas chunks/ ...")
    chunk_files = sorted(
        glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')),
        key=lambda x: int(os.path.basename(x).split('_')[1].split('.')[0])
    )

    items = []
    total = 0

    for cf in chunk_files:
        with open(cf, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for h in data:
            hid = h['id']
            raw_ar = (h.get('arabic') or '').strip()
            raw_tr = (h.get('terjemah') or '').strip()
            sources = h.get('sources') or []
            src_str = sources[0] if len(sources) > 0 else ''
            status = (h.get('status') or 'sahih').lower()

            st_code = 's'
            if 'hasan' in status and 'shahih' in status:
                st_code = 'hs'
            elif 'shahih' in status or 'sahih' in status:
                st_code = 's'
            elif 'hasan' in status:
                st_code = 'h'
            elif 'dhaif' in status or 'daif' in status:
                st_code = 'd'
            elif 'maudu' in status or 'palsu' in status:
                st_code = 'm'

            search_ar = norm_ar(raw_ar)[:150]
            clean_tr = ' '.join(raw_tr[:240].split())

            items.append({
                'i': hid,
                's': src_str,
                'a': search_ar,
                't': clean_tr,
                'c': st_code
            })
            total += 1

    print(f"Total hadis terkumpul: {total}")
    print(f"Menulis {SLIM_INDEX_PATH} ...")

    with open(SLIM_INDEX_PATH, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, separators=(',', ':'))

    size_mb = os.path.getsize(SLIM_INDEX_PATH) / (1024 * 1024)
    print(f"Selesai! Ukuran berkas hadis_search_index_slim.json: {size_mb:.2f} MB")

if __name__ == '__main__':
    main()
