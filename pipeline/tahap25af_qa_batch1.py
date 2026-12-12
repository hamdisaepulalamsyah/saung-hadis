import json, glob, os, re

# 1. Fix etalase/bab.json Bukhari No. 436 & add No. 24
bab_path = 'etalase/bab.json'
bab = json.load(open(bab_path, encoding='utf-8'))
buk = bab['bukhari']
buk['436'] = {
    'kitab_bab': '8 - كتاب الصلاة',
    'bab': 'باب الصلاة في البيعة'
}
buk['24'] = {
    'kitab_bab': '2 - كتاب الإيمان',
    'bab': 'باب: {فإن تابوا وأقاموا الصلاة وآتوا الزكاة فخلوا سبيلهم} [التوبة: 5]'
}
with open(bab_path, 'w', encoding='utf-8') as f:
    json.dump(bab, f, ensure_ascii=False, separators=(',', ':'))
print(f"bab.json bukhari updated: total={len(buk)}")

# 2. Fix Alqamah & Waqash fake back-translit in chunks/
REPLACEMENTS = [
    ('القاماه بن واقاص', 'علقمة بن وقاص'),
    ('القوماه بن واقاص', 'علقمة بن وقاص'),
    ('القاماه', 'علقمة'),
    ('القوماه', 'علقمة'),
    ('القماء', 'علقمة'),
    ('واقاص', 'وقاص'),
]

fixed_chunks = 0
fixed_nodes = 0
for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        for n in h.get('sanad', []):
            na = str(n.get('name_ar', ''))
            orig = na
            for old, new in REPLACEMENTS:
                if old in na:
                    na = na.replace(old, new)
            if na != orig:
                n['name_ar'] = na
                fixed_nodes += 1
                changed = True
    if changed:
        fixed_chunks += 1
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        base = os.path.basename(p).replace('.json', '')
        js_path = os.path.join('chunks', base + '.js')
        num = base.split('_')[1]
        with open(js_path, 'w', encoding='utf-8') as f:
            f.write(f"window.HADIS_CHUNK_{num} = ")
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            f.write(";")

print(f"Chunks updated: {fixed_chunks} files, {fixed_nodes} nodes fixed.")

# 3. Fix rawi_bios.json & .js ('موصاب بن ساد بن أبو واقاص', 'سااد بن أبو واقاص')
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
rb_map = {
    'موصاب بن ساد بن أبو واقاص': 'مصعب بن سعد بن أبي وقاص',
    'سااد بن أبو واقاص': 'سعد بن أبي وقاص',
}
rb_fixed = 0
for k in list(rawi.keys()):
    v = rawi[k]
    nar = str(v.get('nama_ar', ''))
    if nar in rb_map:
        v['nama_ar'] = rb_map[nar]
        rb_fixed += 1
    if k in rb_map:
        new_k = rb_map[k]
        rawi.pop(k)
        if new_k not in rawi:
            rawi[new_k] = v

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')
print(f"rawi_bios updated: {rb_fixed} entries fixed.")
