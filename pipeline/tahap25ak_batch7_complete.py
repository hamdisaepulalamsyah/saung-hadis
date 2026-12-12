import json, glob, os

# 1. Fix final 11 vowel-less sanad.name_translit (+ 2 name_ar) in chunks/
EXACT_11_FIX = {
    (34971, "Ash Sh'q bin Hazn"): ('الصعق بن حزن', 'Ash-Sha‘q ibn Ḥazn'),
    (39014, '‘Abd al-Mlk ibn al-Ṭfyl al-Jzry'): (None, '‘Abd al-Malik ibn aṭ-Ṭufail al-Jazarī'),
    (39020, 'Abī al-Jwyryh'): (None, 'Abī al-Juwairiyah'),
    (39198, 'Abī Ḥyan al-Tymy'): (None, 'Abī Ḥayyān at-Taimī'),
    (39271, 'Abī ‘amr al-Hwzny'): (None, 'Abī ‘Āmir al-Hauzanī'),
    (39624, 'Abī Wahb al-Jsymy'): (None, 'Abī Wahb al-Jusyamī'),
    (39647, 'Abī Ḥyan al-Tymy'): (None, 'Abī Ḥayyān at-Taimī'),
    (39650, 'Abī Hurairah Fy Hdza al-Khbr'): ('أبو هريرة', 'Abū Hurairah'),
    (39753, 'Abyh Msalm ibn al-Ḥarts al-Tmymy'): (None, 'Abīhi Muslim ibn al-Ḥārits at-Tamīmī'),
    (39764, '‘Abd al-Jlyl ibn ‘ṭyh'): (None, '‘Abd al-Jalīl ibn ‘Aṭiyyah'),
    (39829, 'Abī ‘mran al-Jwny'): (None, 'Abī ‘Imrān al-Jaunī'),
}

fixed_chunks = 0
fixed_nodes = 0
for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        hid = h['id']
        for n in h.get('sanad', []):
            key = (hid, str(n.get('name_translit', '')))
            if key in EXACT_11_FIX:
                new_ar, new_nt = EXACT_11_FIX[key]
                if new_ar:
                    n['name_ar'] = new_ar
                n['name_translit'] = new_nt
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

# 2. Fill 8 Sahabat entries in rawi_bios.json that still had 'Belum tercatat...'
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
sahabat_fixed = 0
for k, v in rawi.items():
    pen = str(v.get('penilaian', ''))
    gen = str(v.get('generasi', ''))
    if 'Belum tercatat penilaian' in pen and ('sahabat' in gen.lower() or 'الصحابة' in gen):
        v['penilaian'] = "Ijma‘ Ulama Ahlus Sunnah: الصحابة كلهم عدول — Ṣaḥābī Jalīl (Seluruh Sahabat Nabi ﷺ dinilai ‘udūl / adil dan kredibel mutlak dalam periwayatan hadis)."
        sahabat_fixed += 1

if sahabat_fixed:
    with open('rawi_bios.json', 'w', encoding='utf-8') as f:
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    with open('rawi_bios.js', 'w', encoding='utf-8') as f:
        f.write('var RAWI_BIOS = ')
        json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\nif (typeof window !== "undefined") window.RAWI_BIOS = RAWI_BIOS;\n')

print(f"Tahap 25ak selesai: chunks={fixed_chunks}, sanad_nodes={fixed_nodes}, sahabat_penilaian={sahabat_fixed}")
