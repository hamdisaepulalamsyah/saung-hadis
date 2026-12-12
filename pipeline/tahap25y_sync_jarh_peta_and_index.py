import json, re

with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

with open('chunks/jarh_peta.json', 'r', encoding='utf-8') as f:
    peta = json.load(f)

with open('rawi_index_compact.json', 'r', encoding='utf-8') as f:
    ridx = json.load(f)

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', str(s or ''))
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', s).strip()

def norm_tr(s):
    t = str(s or '').lower()
    t = re.sub(r"['’ʿʾ`‘]", '', t)
    t = re.sub(r'\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b', ' ', t)
    return re.sub(r'\s+', '', t).strip()

# 1. Sync chunks/jarh_peta.json from rawi_bios.json
updated_peta = 0
removed_peta = 0

# Keys that must NOT resolve to a wrong single harf_id in jarh_peta
ambig_or_stripped = set()
for k, v in rawi.items():
    if not v.get('harf_id'):
        ambig_or_stripped.add(k)
        ambig_or_stripped.add(norm_ar(k))
        ambig_or_stripped.add(k.lower().strip())

for k in list(peta.keys()):
    if k in ambig_or_stripped or norm_ar(k) in ambig_or_stripped:
        del peta[k]
        removed_peta += 1

for k, v in rawi.items():
    hid = v.get('harf_id')
    if not hid:
        continue
    try:
        hid_int = int(hid)
    except Exception:
        continue
    if hid_int <= 0:
        continue
    loc = [hid_int % 10, hid_int]
    for alias in (k, norm_ar(k), k.lower().strip(), v.get('nama', ''), str(v.get('nama', '')).lower().strip(), v.get('nama_ar', ''), norm_ar(v.get('nama_ar', ''))):
        if alias and len(alias) >= 2:
            if peta.get(alias) != loc:
                peta[alias] = loc
                updated_peta += 1

with open('chunks/jarh_peta.json', 'w', encoding='utf-8') as f:
    json.dump(peta, f, ensure_ascii=False, separators=(',', ':'))

# 2. Sync rawi_index_compact.json & .js roles from rawi_bios.json
rawi_by_lat = {}
for k, v in rawi.items():
    if not any('\u0600' <= c <= '\u06FF' for c in k):
        rawi_by_lat[k.lower().strip()] = v
    nm = str(v.get('nama', '')).lower().strip()
    if nm and nm not in rawi_by_lat:
        rawi_by_lat[nm] = v

def role_from_gen(gen):
    g = str(gen or '').lower()
    if 'thabaqat ke-1 ' in g or 'sahabat' in g or 'shahabat' in g:
        return 'Sahabat'
    if any(f'thabaqat ke-{n}' in g for n in (2, 3, 4, 5, 6)):
        return "Tabi'in"
    if any(f'thabaqat ke-{n}' in g for n in (7, 8, 9)):
        return "Tabi'ut Tabi'in"
    return None

updated_ridx = 0
for rk, rv in ridx.items():
    if not isinstance(rv, list) or len(rv) < 2:
        continue
    disp = str(rv[0] or '').lower().strip()
    bio = rawi_by_lat.get(rk.lower().strip()) or rawi_by_lat.get(disp)
    if bio:
        new_role = role_from_gen(bio.get('generasi', ''))
        if new_role and rv[1] != new_role and rv[1] != 'Nabi':
            rv[1] = new_role
            updated_ridx += 1

with open('rawi_index_compact.json', 'w', encoding='utf-8') as f:
    json.dump(ridx, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_index_compact.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_INDEX_COMPACT = ')
    json.dump(ridx, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25y selesai: updated_peta={updated_peta}, removed_peta={removed_peta}, updated_ridx={updated_ridx}")
