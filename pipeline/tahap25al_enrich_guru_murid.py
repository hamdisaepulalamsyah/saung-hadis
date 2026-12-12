import json, glob, re
from collections import defaultdict, Counter

def strip_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', str(s or ''))
    s = re.sub(r'[أإآ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', s).strip()

# 1. Build guru & murid frequency maps from 39,948 sanad chains
guru_of_ar = defaultdict(Counter)
murid_of_ar = defaultdict(Counter)
guru_of_tr = defaultdict(Counter)
murid_of_tr = defaultdict(Counter)

for p in sorted(glob.glob('chunks/chunk_*.json')):
    for h in json.load(open(p, encoding='utf-8')):
        san = h.get('sanad', [])
        for i in range(len(san)):
            cur_ar = strip_ar(san[i].get('name_ar', ''))
            cur_tr = str(san[i].get('name_translit', '')).strip().lower()
            if i > 0:
                prev_tr = str(san[i-1].get('name_translit', '')).strip()
                if prev_tr and 'mubham' not in prev_tr.lower() and 'tidak disebut' not in prev_tr.lower():
                    if cur_ar: guru_of_ar[cur_ar][prev_tr] += 1
                    if cur_tr: guru_of_tr[cur_tr][prev_tr] += 1
            if i + 1 < len(san):
                next_tr = str(san[i+1].get('name_translit', '')).strip()
                if next_tr and 'mubham' not in next_tr.lower() and 'tidak disebut' not in next_tr.lower():
                    if cur_ar: murid_of_ar[cur_ar][next_tr] += 1
                    if cur_tr: murid_of_tr[cur_tr][next_tr] += 1

# 2. Enrich empty guru/murid in rawi_bios.json & .js
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
guru_filled = 0
murid_filled = 0

for k, v in rawi.items():
    nar = strip_ar(v.get('nama_ar', ''))
    nm = str(v.get('nama', k)).strip().lower()
    if not str(v.get('guru', '')).strip():
        cands = guru_of_ar.get(nar) or guru_of_tr.get(nm) or guru_of_tr.get(k.lower())
        if cands:
            v['guru'] = ', '.join(name for name, _ in cands.most_common(8))
            guru_filled += 1
    if not str(v.get('murid', '')).strip():
        cands = murid_of_ar.get(nar) or murid_of_tr.get(nm) or murid_of_tr.get(k.lower())
        if cands:
            v['murid'] = ', '.join(name for name, _ in cands.most_common(8))
            murid_filled += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')

print(f"Tahap 25al selesai: guru_filled={guru_filled}, murid_filled={murid_filled}")
