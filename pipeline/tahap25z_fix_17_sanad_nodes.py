import json, glob, os, re

FIXED_NODE_MAP = {
    'فرقوا بينهم في المضاجعحدثنا زهير بن حرب': 'زهير بن حرب',
    'من أتى السلطان افتتنحدثنا محمد بن عيسى': 'محمد بن عيسى',
    'لا ينقص فورث المسلمحدثنا مسدد': 'مسدد',
    'حدثناه يزيد': 'يزيد',
    'قضى تفثهحدثنا أبو النضر': 'أبو النضر',
    'ملء ما شئت من شيء بعدحدثنا': 'عبيد بن حسان',
    'الشق لغيرناحدثنا عفان': 'عفان',
    'يقضي المتوضئ حاجته في مهلحدثنا عبد الله': 'عبد الله',
    'لم يرني سبع مرارحدثنا هدبة بن خالد': 'هدبة بن خالد',
    'أحد بعدكحدثنا عبد الصمد': 'عبد الصمد',
    'أرق أربعةحدثنا سريج بن النعمان': 'سريج بن النعمان',
    'حدثناه الطالقاني في هذا الإسناد': 'الطالقاني',
    'هم في أصلاب آبائهمحدثنا محمد بن الصباح': 'محمد بن الصباح',
    'أضلواحدثنا أبو الربيع العتكي': 'أبو الربيع العتكي',
    'جد فيها ملجأ فليعذ بهحدثنا عمرو الناقد': 'عمرو الناقد',
}

fixed_nodes = 0
changed_files = 0

for p in sorted(glob.glob('chunks/chunk_*.json')):
    with open(p, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    file_changed = False
    for h in arr:
        for n in h.get('sanad', []):
            na = str(n.get('name_ar', ''))
            if na in FIXED_NODE_MAP:
                n['name_ar'] = FIXED_NODE_MAP[na]
                fixed_nodes += 1
                file_changed = True
    if file_changed:
        changed_files += 1
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
        idx_str = os.path.basename(p).replace('chunk_', '').replace('.json', '')
        js_path = os.path.join('chunks', f'chunk_{idx_str}.js')
        if os.path.exists(js_path):
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{idx_str}] = ")
                json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
                f.write(";")

# Also mark the 46 mubham / fragment entries in rawi_bios cleanly
with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

mubham_fixed = 0
for k, v in rawi.items():
    if 'Belum tercatat penilaian' in str(v.get('penilaian', '')):
        nar = str(v.get('nama_ar', '') or '').strip()
        if any(x in nar for x in ['رجل', 'شيخ', 'بعض', 'امرأة', 'أبيه', 'جده']):
            v['generasi'] = 'Perawi Mubham (Tidak Disebutkan Namanya)'
            v['penilaian'] = 'Perawi Mubham (tidak disebutkan namanya secara eksplisit dalam redaksi sanad ini; menurut kaidah ilmu hadis, kemubhaman seorang sahabat tidak memudaratkan kesahihan, sedangkan mubham di bawah sahabat perlu diteliti jalurnya).'
            mubham_fixed += 1

if mubham_fixed:
    with open('rawi_bios.json', 'w', encoding='utf-8') as f:
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    with open('rawi_bios.js', 'w', encoding='utf-8') as f:
        f.write('const RAWI_BIOS = ')
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';')

print(f"Tahap 25z selesai: fixed_sanad_nodes={fixed_nodes}, changed_chunk_files={changed_files}, mubham_fixed={mubham_fixed}")
