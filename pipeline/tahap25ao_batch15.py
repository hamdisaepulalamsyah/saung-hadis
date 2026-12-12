import json, glob, re, unicodedata

# 1. Propagate guru/murid/penilaian across rawi_bios entries sharing identical harf_id
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
best_by_harf = {}
for k, v in rawi.items():
    hid = v.get('harf_id')
    if not hid:
        continue
    b = best_by_harf.setdefault(hid, {'guru': '', 'murid': '', 'penilaian': ''})
    if len(str(v.get('guru', ''))) > len(b['guru']):
        b['guru'] = str(v['guru'])
    if len(str(v.get('murid', ''))) > len(b['murid']):
        b['murid'] = str(v['murid'])
    pen = str(v.get('penilaian', ''))
    if pen and 'Belum tercatat penilaian' not in pen and len(pen) > len(b['penilaian']):
        b['penilaian'] = pen

prop_g, prop_m, prop_p = 0, 0, 0
for k, v in rawi.items():
    hid = v.get('harf_id')
    if not hid or hid not in best_by_harf:
        continue
    b = best_by_harf[hid]
    if not str(v.get('guru', '')).strip() and b['guru']:
        v['guru'] = b['guru']
        prop_g += 1
    if not str(v.get('murid', '')).strip() and b['murid']:
        v['murid'] = b['murid']
        prop_m += 1
    if 'Belum tercatat penilaian' in str(v.get('penilaian', '')) and b['penilaian']:
        v['penilaian'] = b['penilaian']
        prop_p += 1

if prop_g or prop_m or prop_p:
    with open('rawi_bios.json', 'w', encoding='utf-8') as f:
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    with open('rawi_bios.js', 'w', encoding='utf-8') as f:
        f.write('var RAWI_BIOS = ')
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')

print(f"rawi_bios harf_id sync: guru={prop_g}, murid={prop_m}, penilaian={prop_p}")

# 2. Regenerate hadis_search_fts.js from latest chunks/
def norm_ar_fts(s):
    if not s:
        return ''
    s = re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED\u200f\u200e]', '', str(s))
    s = re.sub(r'[أإآ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    s = re.sub(r'[^\u0600-\u06FF\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def norm_id_fts(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFD', str(s))
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn').lower()
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

fts = {}
for p in sorted(glob.glob('chunks/chunk_*.json')):
    for h in json.load(open(p, encoding='utf-8')):
        fts[str(h['id'])] = [
            norm_ar_fts(h.get('arabic', '')),
            norm_id_fts(h.get('terjemah', ''))
        ]

with open('hadis_search_fts.js', 'w', encoding='utf-8') as f:
    f.write('HADIS_FTS = ')
    json.dump(fts, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== \'undefined\') { window.HADIS_FTS = HADIS_FTS; }\n')

print(f"hadis_search_fts.js regenerated: {len(fts)} hadis.")
