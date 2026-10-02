#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# pipeline/sync_db_to_web.py — Sinkronisasi Master DB ke Web Utama Saung Hadis
#
# Mengalirkan data bersih dari data/saung_master.db ke:
# 1. chunks/chunk_X.json & chunks/chunk_X.js (78 chunk)
# 2. hadis_search_index_slim.json (pencarian instan & offline IndexedDB)
# 3. hadis_search_fts.json & hadis_search_fts.js (full-text search)
# =============================================================================

import os
import sys
import json
import sqlite3
import unicodedata
import argparse
import re
import glob

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
CHUNKS_DIR = os.path.join(ROOT, 'chunks')
SLIM_INDEX_PATH = os.path.join(ROOT, 'hadis_search_index_slim.json')

def norm_id(s):
    if s is None:
        return ''
    t = str(s)
    for c in ['-', "'", '`', '\u2019', '\u2018']:
        t = t.replace(c, '')
    t = t.lower()
    t = unicodedata.normalize('NFD', t)
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    for a, b in [('ṣ','s'),('ḥ','h'),('ṭ','t'),('ḍ','d'),('ẓ','z'),('ā','a'),('ī','i'),('ū','u'),
                 ('ş','s'),('ţ','t'),('ṉ','n'),('ṃ','m'),('ś','s'),('ź','z')]:
        t = t.replace(a, b)
    return ' '.join(t.split())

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

def extract_smart_translation_snippet(tr, max_len=480):
    if not tr:
        return ''
    tr_norm = norm_id(tr)
    if len(tr_norm) <= max_len:
        return tr_norm
    patterns = [
        r'(?:bersabda|berkata|mengatakan)\s*:\s*',
        r'nabi\s+(?:saw|shallallahu.*?wasallam)?\s*:\s*',
        r'rasulullah\s+(?:saw|shallallahu.*?wasallam)?\s*:\s*'
    ]
    best_pos = -1
    for p in patterns:
        for m in re.finditer(p, tr_norm, re.IGNORECASE):
            if m.end() > best_pos:
                best_pos = m.end()
    if best_pos > 120:
        isnad_lead = tr_norm[:100]
        matan_content = tr_norm[best_pos:best_pos + 360]
        return isnad_lead + ' ... ' + matan_content
    return tr_norm[:max_len]

def extract_smart_arabic_snippet(ar, max_len=240):
    if not ar:
        return ''
    clean = ' '.join(norm_ar(ar).split())
    if len(clean) <= max_len:
        return clean
    patterns = [
        r'(?:قال|سمعت|يقول)\s*(?:رسول الله|النبي)?\s*(?:صلي الله عليه وسلم)?\s*(?:يقول|قال)?\s*:\s*',
        r'رسول الله\s*صلي الله عليه وسلم\s*:\s*'
    ]
    best_pos = -1
    for p in patterns:
        for m in re.finditer(p, clean):
            if m.end() > best_pos:
                best_pos = m.end()
    if best_pos > 50:
        lead = clean[:50]
        matan = clean[best_pos:best_pos + 180]
        return lead + ' ... ' + matan
    return clean[:max_len]

def sync_to_web(apply=False):
    if not os.path.exists(DB_PATH):
        print(f"[Error] Database master tidak ditemukan di {DB_PATH}")
        return

    print("=" * 65)
    print("🚀 SINKRONISASI MASTER DATABASE KE WEB UTAMA SAUNG HADIS")
    print(f"   Sumber Master: {DB_PATH}")
    print(f"   Target Web   : chunks/, hadis_search_index_slim.json, FTS")
    print(f"   Mode         : {'APPLY (Tulis ke Web)' if apply else 'DRY-RUN (Simulasi saja)'}")
    print("=" * 65)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, terjemah, fawaid, data_status, matan_ar FROM hadis ORDER BY id ASC;")
    master_map = {r[0]: {'terjemah': r[1], 'fawaid': r[2], 'data_status': r[3], 'matan_ar': r[4]} for r in cur.fetchall()}

    # Ambil pemetaan sanad terbaru dari database master (termasuk simpul yang telah di-resolve)
    print("   Mengambil sanad mutakhir dari tabel sanad...")
    cur.execute("""
        SELECT s.hadis_id, s.urutan, s.rawi_id, r.nama_translit, r.nama_ar
        FROM sanad s
        LEFT JOIN rawi r ON s.rawi_id = r.id
        ORDER BY s.hadis_id ASC, s.urutan ASC;
    """)
    sanad_master = {}
    for hid, urut, rid, n_tr, n_ar in cur.fetchall():
        if hid not in sanad_master:
            sanad_master[hid] = []
        sanad_master[hid].append({
            'name_ar': n_ar or '',
            'name_translit': n_tr or '',
            'id': rid
        })
    con.close()

    json_files = sorted(glob.glob(os.path.join(CHUNKS_DIR, "chunk_*.json")), key=lambda p: int(re.search(r'\d+', os.path.basename(p)).group()))
    total_chunks = len(json_files)
    updated_arabic_total = 0
    updated_terjemah_total = 0
    updated_fawaid_total = 0
    updated_sanad_total = 0

    print(f"   Memproses {total_chunks} chunk files (chunk_0 s/d chunk_{total_chunks-1})...")

    for json_file in json_files:
        ci = int(re.search(r'\d+', os.path.basename(json_file)).group())
        js_file = os.path.join(CHUNKS_DIR, f"chunk_{ci}.js")

        with open(json_file, 'r', encoding='utf-8') as f:
            chunk_data = json.load(f)

        chunk_modified = False

        for h in chunk_data:
            hid = h.get('id')
            m = master_map.get(hid)
            if not m:
                continue

            new_tr = m['terjemah']
            dstatus = m.get('data_status')

            # KEBIJAKAN OPSI A (Murni Turats Non-AI):
            # Jika hadis/fawaid masih berstatus draft AI belum ditinjau, sembunyikan dari etalase publik!
            if dstatus == 'draft_ai_belum_ditinjau':
                new_fw = None
            else:
                new_fw_raw = m['fawaid']
                new_fw = new_fw_raw
                if isinstance(new_fw_raw, str) and new_fw_raw.strip().startswith('[') and new_fw_raw.strip().endswith(']'):
                    try:
                        parsed = json.loads(new_fw_raw)
                        if isinstance(parsed, list):
                            new_fw = parsed
                    except Exception:
                        pass

            new_ar = m.get('matan_ar')
            if new_ar and new_ar != h.get('arabic'):
                h['arabic'] = new_ar
                updated_arabic_total += 1
                chunk_modified = True

            if new_tr and new_tr != h.get('terjemah'):
                h['terjemah'] = new_tr
                updated_terjemah_total += 1
                chunk_modified = True

            if new_fw != h.get('fawaid'):
                h['fawaid'] = new_fw
                updated_fawaid_total += 1
                chunk_modified = True

            # Sinkronkan sanad mutakhir (termasuk jika nama_ar / nama_translit diperbarui)
            if hid in sanad_master and sanad_master[hid]:
                curr_sanad = h.get('sanad') or []
                if curr_sanad != sanad_master[hid]:
                    h['sanad'] = sanad_master[hid]
                    updated_sanad_total += 1
                    chunk_modified = True

        if apply and chunk_modified:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(chunk_data, f, ensure_ascii=False, indent=2)

            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{ci}] = ")
                json.dump(chunk_data, f, ensure_ascii=False)
                f.write(";\n")

    print(f"\n📦 Hasil Perbandingan Chunks:")
    print(f"   - Hadis dengan matan Arab diperbarui : {updated_arabic_total} hadis")
    print(f"   - Hadis dengan terjemahan diperbarui : {updated_terjemah_total} hadis")
    print(f"   - Hadis dengan fawaid disesuaikan    : {updated_fawaid_total} hadis")
    print(f"   - Hadis dengan sanad diperbarui      : {updated_sanad_total} hadis")

    # Update hadis_search_index_slim.json
    slim_modified = 0
    if os.path.exists(SLIM_INDEX_PATH):
        with open(SLIM_INDEX_PATH, 'r', encoding='utf-8') as f:
            slim_data = json.load(f)

        for item in slim_data:
            hid = item.get('i')
            m = master_map.get(hid)
            if not m:
                continue
            if m.get('terjemah'):
                smart_tr = extract_smart_translation_snippet(m['terjemah'])
                if item.get('t') != smart_tr:
                    item['t'] = smart_tr
                    slim_modified += 1
            if m.get('matan_ar'):
                smart_ar = extract_smart_arabic_snippet(m['matan_ar'])
                if item.get('a') != smart_ar:
                    item['a'] = smart_ar
                    slim_modified += 1

        print(f"\n🔍 Indeks Pencarian Instan (hadis_search_index_slim.json):")
        print(f"   - Entri pencarian yang disegarkan : {slim_modified} hadis")

        if apply and slim_modified > 0:
            with open(SLIM_INDEX_PATH, 'w', encoding='utf-8') as f:
                json.dump(slim_data, f, ensure_ascii=False, separators=(',', ':'))
            print("   ✅ hadis_search_index_slim.json berhasil diperbarui.")
            # Sinkronkan juga hadis_search_index_slim.js
            slim_js_path = os.path.join(ROOT, 'hadis_search_index_slim.js')
            with open(slim_js_path, 'w', encoding='utf-8') as f:
                f.write("var DYNAMIC_HADIS_INDEX = ")
                json.dump(slim_data, f, ensure_ascii=False, separators=(',', ':'))
                f.write(";\nif (typeof window !== 'undefined') window.DYNAMIC_HADIS_INDEX = DYNAMIC_HADIS_INDEX;\n")
            print("   ✅ hadis_search_index_slim.js berhasil diperbarui.")

    if apply:
        # Re-run build_fts_index.py
        fts_script = os.path.join(ROOT, 'build_fts_index.py')
        if os.path.exists(fts_script):
            print("\n⚙️  Membangun ulang indeks Full-Text Search (FTS)...")
            import subprocess
            res = subprocess.run([sys.executable, fts_script], capture_output=True, text=True)
            if res.returncode == 0:
                print("   ✅ Indeks FTS (hadis_search_fts.json & hadis_search_fts.js) berhasil diperbarui.")
            else:
                print(f"   ⚠️ Gagal FTS: {res.stderr}")

        print("\n🎉 SELURUH DATA WEB UTAMA TELAH BERHASIL DISINKRONKAN 100%!")
    else:
        print("\nℹ️  Mode DRY-RUN selesai. Jalankan dengan flag '--apply' untuk menulis perubahan ke file web.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Sinkronisasi Master DB ke Web')
    parser.add_argument('--apply', action='store_true', help='Terapkan perubahan ke file web')
    args = parser.parse_args()
    sync_to_web(apply=args.apply)
