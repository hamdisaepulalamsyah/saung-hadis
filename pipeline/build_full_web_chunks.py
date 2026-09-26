import sqlite3
import json
import os
import sys
import unicodedata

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

def build_web_chunks():
    print("=" * 65)
    print("🚀 MEMBANGUN & MENYINKRONKAN SELURUH CHUNKS WEB SAUNG HADIS")
    print("=" * 65)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT id, raw_json, terjemah, fawaid FROM hadis ORDER BY id ASC")
    rows = cur.fetchall()
    conn.close()

    total_hadis = len(rows)
    print(f"Total hadis di database master: {total_hadis}")

    # Kelompokkan per 500 hadis
    # chunkIdx = (id - 1) // 500
    chunks_map = {}
    master_slim_entries = []

    for r in rows:
        hid = r[0]
        raw_json_str = r[1]
        terjemah = r[2]
        fawaid = r[3]

        if raw_json_str:
            try:
                h_obj = json.loads(raw_json_str)
            except Exception:
                h_obj = {'id': hid}
        else:
            h_obj = {'id': hid}

        h_obj['id'] = hid
        if terjemah:
            h_obj['terjemah'] = terjemah

        # Parsing fawaid jika ada
        if fawaid:
            if isinstance(fawaid, str) and fawaid.strip().startswith('[') and fawaid.strip().endswith(']'):
                try:
                    h_obj['fawaid'] = json.loads(fawaid)
                except Exception:
                    h_obj['fawaid'] = fawaid
            else:
                h_obj['fawaid'] = fawaid

        c_idx = (hid - 1) // 500
        if c_idx not in chunks_map:
            chunks_map[c_idx] = []
        chunks_map[c_idx].append(h_obj)

        # Untuk slim index
        # Format slim: {"i": id, "t": snippet, "s": source, "k": kitab}
        mukh = h_obj.get('mukhrij', [])
        b_name = mukh[0].get('n_translit', '') if mukh else ''
        h_no = mukh[0].get('no', '') if mukh else ''
        sources = h_obj.get('sources', [])
        src = sources[0] if sources else f"{b_name} {h_no}"

        snippet = norm_id(terjemah)[:100] if terjemah else ''
        master_slim_entries.append({
            'i': hid,
            't': snippet,
            's': src,
            'k': b_name,
            'n': str(h_no)
        })

    # Tulis chunk files yang berubah / baru
    # Kita hanya perlu rewrite chunk_77, dan buat chunk_78, chunk_79
    # Chunk 0-76 cukup dicek jika ada perubahan
    print(f"\nMenulis chunks ke direktori: {CHUNKS_DIR}")
    for c_idx, hadiths in chunks_map.items():
        json_file = os.path.join(CHUNKS_DIR, f"chunk_{c_idx}.json")
        js_file = os.path.join(CHUNKS_DIR, f"chunk_{c_idx}.js")

        # Untuk c_idx >= 77 (chunk yang baru atau ditambal), selalu tulis ulang
        # Untuk c_idx < 77, jika sudah ada, tidak perlu overwrite penuh kecuali perlu
        if c_idx >= 77 or not os.path.exists(json_file):
            print(f"  📝 Menulis chunk_{c_idx} ({len(hadiths)} hadis, ID {hadiths[0]['id']}..{hadiths[-1]['id']})...")
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(hadiths, f, ensure_ascii=False, indent=2)

            with open(js_file, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{c_idx}] = ")
                json.dump(hadiths, f, ensure_ascii=False)
                f.write(";\n")

    # Tulis hadis_search_index_slim.json
    print(f"\nMenyegarkan {SLIM_INDEX_PATH} ({len(master_slim_entries)} entri)...")
    with open(SLIM_INDEX_PATH, 'w', encoding='utf-8') as f:
        json.dump(master_slim_entries, f, ensure_ascii=False, separators=(',', ':'))

    print("\n✅ PEMBANGUNAN CHUNKS WEB & SEARCH INDEX BERHASIL 100%!")

if __name__ == '__main__':
    build_web_chunks()
