#!/usr/bin/env python3
# Generator index pencarian teks-penuh (FTS) untuk Saung Hadis.
# Sumber data: chunks/chunk_*.json (satu-satunya sumber kebenaran detail hadis).
# Tidak ada teks yang dibuat/diubah — hanya dinormalisasi dengan ATURAN YANG SAMA
# persis dengan normalizeArabic()/normalizeIndonesian() di app.js, lalu dipotong.
import json, glob, unicodedata, sys
sys.stdout.reconfigure(encoding='utf-8')

CAP_SA = 500   # batas karakter teks Arab ternormalisasi per hadis
CAP_ST = 700   # batas karakter terjemah ternormalisasi per hadis

def norm_ar(s):
    # port 1:1 dari normalizeArabic() di app.js
    if s is None: return ''
    s = str(s).strip()
    out = []
    for ch in s:
        o = ord(ch)
        if 0x64B <= o <= 0x652: continue          # buang tashkeel
        if ch in 'أإآ': ch = 'ا'                  # alif varian
        elif ch == 'ى': ch = 'ي'                  # alif maqsura
        elif ch == 'ة': ch = 'ه'                  # ta marbuta
        out.append(ch.lower())
    return ''.join(out)

def norm_id(s):
    # port dari normalizeIndonesian() di app.js (jalur lambat, aman utk semua input)
    if s is None: return ''
    t = str(s)
    for c in ['-', "'", '`', '\u2019', '\u2018']:
        t = t.replace(c, '')
    t = t.lower()
    t = unicodedata.normalize('NFD', t)
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    for a, b in [('ṣ','s'),('ṣ','s'),('ḥ','h'),('ṭ','t'),('ḍ','d'),('ẓ','z'),('ā','a'),('ī','i'),('ū','u'),
                 ('ş','s'),('ţ','t'),('ṉ','n'),('ṃ','m'),('ś','s'),('ź','z')]:
        t = t.replace(a, b)
    return ' '.join(t.split())

chunks = {}
for f in glob.glob('chunks/chunk_*.json'):
    for h in json.load(open(f, encoding='utf-8')):
        chunks[h['id']] = h

slim = json.load(open('hadis_search_index_slim.json', encoding='utf-8'))
fts = {}
miss = 0
for x in slim:
    h = chunks.get(x['i'])
    if not h:
        miss += 1
        continue
    sa = norm_ar(h.get('arabic', ''))[:CAP_SA]
    st = norm_id(h.get('terjemah', ''))[:CAP_ST]
    fts[str(x['i'])] = [sa, st]

with open('hadis_search_fts.json', 'w', encoding='utf-8') as f:
    json.dump(fts, f, ensure_ascii=False, separators=(',', ':'))
with open('hadis_search_fts.js', 'w', encoding='utf-8') as f:
    f.write('HADIS_FTS = ')
    json.dump(fts, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") { window.HADIS_FTS = HADIS_FTS; }\n')

import os
print('entries:', len(fts), '| tanpa chunk:', miss)
print('ukuran json :', round(os.path.getsize('hadis_search_fts.json')/1e6, 1), 'MB')
print('ukuran js   :', round(os.path.getsize('hadis_search_fts.js')/1e6, 1), 'MB')
# sanity check contoh
s1 = fts['1']
print('contoh id 1 sa:', s1[0][:60], '...')
print('contoh id 1 st:', s1[1][:60], '...')
