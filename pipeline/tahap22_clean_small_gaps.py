import json, re

def safe_read_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))

def safe_write_json(path, data):
    with open(path, 'wb') as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

def write_chunk_js(cidx, data):
    js_p = f'chunks/chunk_{cidx}.js'
    hdr = f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = "
    with open(js_p, 'wb') as f:
        f.write((hdr + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

# 1. Fix 2 generasi_has_arabic in rawi_bios.json & .js
bios = safe_read_json('rawi_bios.json')
gen_fixed = 0
if '127' in bios and bios['127'].get('generasi') == 'Thabaqat: أحد العشرة':
    bios['127']['generasi'] = 'Thabaqat ke-1 (Salah satu dari 10 Sahabat yang dijamin surga)'
    gen_fixed += 1
if '384' in bios and bios['384'].get('generasi') == 'Thabaqat: من طبقة الأعمش':
    bios['384']['generasi'] = 'Thabaqat ke-5/6 (Seangkatan dengan al-A‘masy)'
    gen_fixed += 1

if gen_fixed:
    safe_write_json('rawi_bios.json', bios)
    with open('rawi_bios.js', 'wb') as f:
        f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

# 2. Fix ID 12725 & clean Arabic honorifics/typos in terjemah
ID_12725_TERJEMAH = (
    'Telah menceritakan kepada kami Qutaibah, telah menceritakan kepada kami Jarīr, dari ‘Aṭā’ ibn as-Sā’ib, '
    'dari Ṭāwūs, dari Ibnu ‘Abbās, bahwa Nabi ﷺ bersabda: "Ṭawāf mengelilingi Baitullah itu seperti salat, '
    'hanya saja kalian dibolehkan berbicara di dalamnya; maka barang siapa berbicara di dalamnya, hendaklah ia '
    'tidak berbicara kecuali dengan perkataan yang baik." Abū ‘Īsā (at-Tirmidzī) berkata: Hadis ini juga diriwayatkan '
    'dari Ibnu Ṭāwūs dan selainnya dari Ṭāwūs dari Ibnu ‘Abbās secara mauqūf, dan kami tidak mengetahuinya diriwayatkan '
    'secara marfū‘ kecuali dari jalur ‘Aṭā’ ibn as-Sā’ib. Amalan menurut kebanyakan ahli ilmu adalah menganjurkan agar '
    'seseorang tidak berbicara ketika tawaf kecuali karena suatu keperluan, atau berzikir kepada Allah Ta‘ālā, atau membicarakan ilmu.'
)

replacements = [
    ('رضي الله عنهما', 'raḍiyallāhu ‘anhumā'),
    ('رضي الله عنها', 'raḍiyallāhu ‘anhā'),
    ('رضي الله عنه', 'raḍiyallāhu ‘anhu'),
    ('رَضِيَ اللَّهُ عَنْهُ', 'raḍiyallāhu ‘anhu'),
    ('له صلى الله عليه وسلم', 'ﷺ'),
    ('صلى الله عليه وسلام', 'ﷺ'),
    ('صلى الله عليه وسلم', 'ﷺ'),
    ('عليه السلام', '‘alaihis-salām'),
    ('ِِِ', ''),
]

tj_fixed = 0
chunks_changed = 0
for cidx in range(80):
    p = f'chunks/chunk_{cidx}.json'
    arr = safe_read_json(p)
    changed = False
    for h in arr:
        if h['id'] == 12725:
            h['terjemah'] = ID_12725_TERJEMAH
            tj_fixed += 1
            changed = True
            continue
        tj = h.get('terjemah') or ''
        new_tj = tj
        for src, dst in replacements:
            if src in new_tj:
                new_tj = new_tj.replace(src, dst)
        new_tj = re.sub(r' {2,}', ' ', new_tj).strip()
        if new_tj != tj:
            h['terjemah'] = new_tj
            tj_fixed += 1
            changed = True
    if changed:
        safe_write_json(p, arr)
        write_chunk_js(cidx, arr)
        chunks_changed += 1

print(f"gen_fixed={gen_fixed}, tj_fixed={tj_fixed}, chunks_changed={chunks_changed}")
