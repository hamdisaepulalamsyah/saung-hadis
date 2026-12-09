#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/regenerate_search_indices.py
Membangun ulang hadis_search_index_slim.json, hadis_search_index_slim.js,
dan hadis_search_fts.js dengan Smart Matan Extraction.

Menjamin:
1. Matan sabda Nabi ﷺ TIDAK TERPOTONG oleh isnad panjang.
2. Kata kunci penting (niat, shalat, puasa, zakat, dsb) langsung match di pencarian instan.
3. Teks Arab dan Indonesia bersih, UTF-8 otentik, dan siap untuk IndexedDB & background worker.
"""

import os
import sys
import json
import glob
import re
import unicodedata

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, 'chunks')
SLIM_JSON_PATH = os.path.join(ROOT, 'hadis_search_index_slim.json')
SLIM_JS_PATH = os.path.join(ROOT, 'hadis_search_index_slim.js')
FTS_JSON_PATH = os.path.join(ROOT, 'hadis_search_fts.json')
FTS_JS_PATH = os.path.join(ROOT, 'hadis_search_fts.js')

def norm_ar(s):
    if not s:
        return ''
    out = []
    for ch in str(s).strip():
        o = ord(ch)
        # Hapus tatweel (U+0640), harakat, mad, shaddah, hamza atas/bawah, dan dagger alif
        if ch == '\u0640' or (0x64B <= o <= 0x65F) or o == 0x670:
            continue
        if ch in 'أإآٱء':
            ch = 'ا'
        elif ch in 'ىئ':
            ch = 'ي'
        elif ch == 'ؤ':
            ch = 'و'
        elif ch == 'ة':
            ch = 'ه'
        out.append(ch.lower())
    return ' '.join(''.join(out).split())

def norm_id(s):
    if not s:
        return ''
    t = str(s).lower()
    t = unicodedata.normalize('NFD', t)
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    for a, b in [('ṣ','s'),('ḥ','h'),('ṭ','t'),('ḍ','d'),('ẓ','z'),('ā','a'),('ī','i'),('ū','u'),
                 ('ş','s'),('ţ','t'),('ṉ','n'),('ṃ','m'),('ś','s'),('ź','z')]:
        t = t.replace(a, b)
    t = re.sub(r"[-'`’‘\"()\[\];:!?.,]", ' ', t)
    t = re.sub(r'\b(sholat|solat|salat)\b', 'shalat', t)
    t = re.sub(r'\bramadhan\b', 'ramadan', t)
    return ' '.join(t.split())

def slice_words_clean(s, start, max_chars):
    sub = s[start:start + max_chars]
    if start + max_chars < len(s) and s[start + max_chars] != ' ' and ' ' in sub:
        sub = sub.rsplit(' ', 1)[0]
    return sub.strip()

def extract_smart_translation_snippet(tr, max_len=480):
    if not tr:
        return ''
    tr_norm = norm_id(tr)
    if len(tr_norm) <= max_len:
        return tr_norm

    # Cari pemisah sabda/perkataan nabi dari isnad
    patterns = [
        r'(?:bersabda|berkata|mengatakan)\s+',
        r'nabi\s+(?:saw|shallallahu.*?wasallam)?\s+',
        r'rasulullah\s+(?:saw|shallallahu.*?wasallam)?\s+'
    ]

    best_pos = -1
    for p in patterns:
        for m in re.finditer(p, tr_norm, re.IGNORECASE):
            if m.end() > best_pos:
                best_pos = m.end()

    if best_pos > 120:
        isnad_lead = slice_words_clean(tr_norm, 0, 100)
        matan_content = slice_words_clean(tr_norm, best_pos, 360)
        return isnad_lead + ' ... ' + matan_content

    return slice_words_clean(tr_norm, 0, max_len)

def extract_smart_arabic_snippet(ar, max_len=240):
    if not ar:
        return ''
    clean = ' '.join(norm_ar(ar).split())
    if len(clean) <= max_len:
        return clean

    patterns = [
        r'(?:قال|سمعت|يقول)\s*(?:رسول الله|النبي)?\s*(?:صلي الله عليه وسلم)?\s*(?:يقول|قال)?\s*',
        r'رسول الله\s*صلي الله عليه وسلم\s*'
    ]
    best_pos = -1
    for p in patterns:
        for m in re.finditer(p, clean):
            if m.end() > best_pos:
                best_pos = m.end()

    if best_pos > 50:
        lead = slice_words_clean(clean, 0, 50)
        matan = slice_words_clean(clean, best_pos, 180)
        return lead + ' ... ' + matan

    return slice_words_clean(clean, 0, max_len)

def main():
    print("=" * 65)
    print("🚀 REGENERASI INDEKS PENCARIAN CERDAS (SLIM & FTS)")
    print("=" * 65)

    chunk_files = sorted(
        glob.glob(os.path.join(CHUNKS_DIR, 'chunk_*.json')),
        key=lambda x: int(os.path.basename(x).split('_')[1].split('.')[0])
    )
    print(f"Membaca {len(chunk_files)} file chunk...")

    slim_entries = []
    fts_map = {}
    total = 0

    for cf in chunk_files:
        with open(cf, 'r', encoding='utf-8') as f:
            hadiths = json.load(f)

        for h in hadiths:
            hid = h['id']
            raw_ar = (h.get('arabic') or '').strip()
            raw_tr = (h.get('terjemah') or '').strip()
            sources = h.get('sources') or []
            src_str = sources[0] if sources else ''
            status = (h.get('status') or 'perlu_verifikasi').lower().strip()

            st_code = 'pv'
            if status in ('sahih_atau_hasan', 'sahih / hasan', 'shahih / hasan') or 'sahih atau hasan' in status:
                st_code = 'sh'
            elif 'hasan' in status and ('shahih' in status or 'sahih' in status):
                st_code = 'hs'
            elif 'shahih' in status or 'sahih' in status:
                st_code = 's'
            elif 'hasan' in status:
                st_code = 'h'
            elif 'munkar' in status:
                st_code = 'mk'
            elif 'dhaif' in status or 'daif' in status or "dha'if" in status or 'lemah' in status or 'matruk' in status or 'syadz' in status:
                st_code = 'd'
            elif 'maudu' in status or 'maudhu' in status or 'mawdu' in status or 'palsu' in status:
                st_code = 'm'

            snip_ar = extract_smart_arabic_snippet(raw_ar)
            snip_tr = extract_smart_translation_snippet(raw_tr)

            slim_entries.append({
                'i': hid,
                's': src_str,
                'a': snip_ar,
                't': snip_tr,
                'c': st_code
            })

            # FTS penuh (500 char Arab, 700 char Indonesia)
            sa_full = norm_ar(raw_ar)[:500]
            st_full = norm_id(raw_tr)[:700]
            fts_map[str(hid)] = [sa_full, st_full]

            total += 1

    print(f"\nTotal hadis diproses: {total}")

    # 1. Tulis hadis_search_index_slim.json
    print(f"Menulis {SLIM_JSON_PATH}...")
    with open(SLIM_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(slim_entries, f, ensure_ascii=False, separators=(',', ':'))
    slim_json_mb = os.path.getsize(SLIM_JSON_PATH) / (1024 * 1024)
    print(f"  ✅ hadis_search_index_slim.json: {slim_json_mb:.2f} MB")

    # 2. Tulis hadis_search_index_slim.js (sebagai fallback luring)
    print(f"Menulis {SLIM_JS_PATH}...")
    with open(SLIM_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("var DYNAMIC_HADIS_INDEX = ")
        json.dump(slim_entries, f, ensure_ascii=False, separators=(',', ':'))
        f.write(";\nif (typeof window !== 'undefined') window.DYNAMIC_HADIS_INDEX = DYNAMIC_HADIS_INDEX;\n")
    slim_js_mb = os.path.getsize(SLIM_JS_PATH) / (1024 * 1024)
    print(f"  ✅ hadis_search_index_slim.js: {slim_js_mb:.2f} MB")

    # 3. Tulis hadis_search_fts.json & hadis_search_fts.js
    print(f"Menulis {FTS_JSON_PATH}...")
    with open(FTS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(fts_map, f, ensure_ascii=False, separators=(',', ':'))
    fts_json_mb = os.path.getsize(FTS_JSON_PATH) / (1024 * 1024)
    print(f"  ✅ hadis_search_fts.json: {fts_json_mb:.2f} MB")

    print(f"Menulis {FTS_JS_PATH}...")
    with open(FTS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("HADIS_FTS = ")
        json.dump(fts_map, f, ensure_ascii=False, separators=(',', ':'))
        f.write(";\nif (typeof window !== 'undefined') { window.HADIS_FTS = HADIS_FTS; }\n")
    fts_js_mb = os.path.getsize(FTS_JS_PATH) / (1024 * 1024)
    print(f"  ✅ hadis_search_fts.js: {fts_js_mb:.2f} MB")

    print("\n🎉 SELURUH INDEKS PENCARIAN TELAH SELESAI DIREGENERASI 100%!")

if __name__ == '__main__':
    main()
