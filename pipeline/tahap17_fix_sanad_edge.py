import json, glob, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

def safe_write_json(path, data):
    with open(path, 'wb') as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

bios = safe_read_json('rawi_bios.json')
# Build lookup from latin/translit lowercase -> name_ar
norm_to_ar = {}
for k, v in bios.items():
    ar = (v.get('nama_arab') or '').strip()
    if not ar:
        continue
    for cand in (k, v.get('nama_indonesia', ''), v.get('nama_latin', '')):
        c = re.sub(r"[^a-z0-9\s]", "", (cand or '').lower()).strip()
        c = re.sub(r"\s+", " ", c)
        if c and len(c) > 2 and c not in norm_to_ar:
            norm_to_ar[c] = ar

# Manual high-confidence Arabic names for frequent empty name_ar entries
manual_ar = {
    "sa'id bin al mughirah": "سعيد بن المغيرة",
    "anas bin malik radliallahu 'anhu": "أنس بن مالك رضي الله عنه",
    "zir": "زر بن حبيش",
    "salim bin abdullah bin umar": "سالم بن عبد الله بن عمر",
    "yusuf bin abdullah bin salam": "يوسف بن عبد الله بن سلام",
    "habib bin maslamah": "حبيب بن مسلمة",
    "ibnu as sarh": "ابن السرح",
    "hilal bin yisaf": "هلال بن يساف",
    "iyadl bin himar": "عياض بن حمار",
    "salamah bin al muhabbiq": "سلمة بن المحبق",
    "al 'irbadl bin sariyah": "العرباض بن سارية",
    "yahya bin sa'id al anshari": "يحيى بن سعيد الأنصاري",
    "laits bin sa'ad": "الليث بن سعد",
    "rouh": "روح بن عبادة",
    "abu khaitsamah, zuhair bin harb": "أبو خيثمة زهير بن حرب",
}
for k, v in manual_ar.items():
    ck = re.sub(r"[^a-z0-9\s]", "", k.lower()).strip()
    ck = re.sub(r"\s+", " ", ck)
    norm_to_ar.setdefault(ck, v)

fixed_fudaik = 0
filled_ar = 0
updated_chunks = 0

for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = safe_read_json(p)
    changed = False
    for h in data:
        for s in (h.get('sanad') or []):
            nt = s.get('name_translit', '') or ''
            na = s.get('name_ar', '') or ''
            if 'Fdyک' in nt or 'ک' in nt:
                s['name_translit'] = nt.replace('Fdyک', 'Fudaik').replace('ک', 'k')
                fixed_fudaik += 1
                changed = True
            if not na.strip() and nt.strip():
                key = re.sub(r"[^a-z0-9\s]", "", nt.lower()).strip()
                key = re.sub(r"\s+", " ", key)
                if key in norm_to_ar:
                    s['name_ar'] = norm_to_ar[key]
                    filled_ar += 1
                    changed = True
    if changed:
        safe_write_json(p, data)
        # Also update .js mirror if exists
        js_p = p.replace('.json', '.js')
        m_idx = re.search(r'chunk_(\d+)\.json$', p)
        if m_idx:
            cidx = m_idx.group(1)
            hdr = f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = "
            with open(js_p, 'wb') as f:
                f.write((hdr + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))
        updated_chunks += 1

print(f"fixed_fudaik={fixed_fudaik}, filled_ar={filled_ar}, updated_chunks={updated_chunks}")
