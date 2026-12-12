import json, glob, os, re

# 1. Fix Muslim bab jumps in etalase/bab.json
bab_path = 'etalase/bab.json'
bab = json.load(open(bab_path, encoding='utf-8'))
mus = bab['muslim']
mus_fixed = 0
if '6' in mus and 'المقدمة' not in mus['6'].get('kitab_bab', ''):
    mus['6']['kitab_bab'] = 'كتاب مقدمة الإمام مسلم رحمه الله'
    mus_fixed += 1
for k in ('16', '30'):
    if k in mus and 'بدء الوحي' in mus[k].get('kitab_bab', ''):
        mus[k]['kitab_bab'] = 'كتاب الإيمان'
        mus_fixed += 1

with open(bab_path, 'w', encoding='utf-8') as f:
    json.dump(bab, f, ensure_ascii=False, separators=(',', ':'))
print(f"bab.json muslim fixed: {mus_fixed}")

# 2. Clean glued Arabic words, markdown, lowercase start, and AI editorial notes in chunks/
RE_GLUED_SALLAM = re.compile(r'(وَسَلَّمَ)(?=[\u0621-\u064A])')
RE_GLUED_ANHU = re.compile(r'(عَنْهُمْ|عَنْهُمَا|عَنْهَا|عَنْهُ)(?=[\u0621-\u064A])')
RE_GLUED_QALAT = re.compile(r'(قَالَتْ)(?=[\u0621-\u064A])')
RE_GLUED_QALA = re.compile(r'(قَالَ)(?=(?:حَدَّثَن|أَخْبَرَن|سَمِعْت|لَمَّا|إِنَّ|أَنَّ|كَانَ|جَاءَ|دَخَلَ|خَرَجَ|يَا|مَا|لَا|مَنْ|قَدْ|الْ))')

RE_AI_NOTE = re.compile(r'\s*\(Berdasarkan lafaz yang tertera pada matan ini[^)]*\)')
RE_MARKDOWN_WORD = re.compile(r'\*\*([^*]+)\*\*|\*([a-zA-Z‘\'`-]{2,})\*?')

stats = {'chunks': 0, 'ar_glued': 0, 'tr_ai': 0, 'tr_md': 0, 'tr_cap': 0}

for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        ar = str(h.get('arabic', ''))
        orig_ar = ar
        ar = RE_GLUED_SALLAM.sub(r'\1 ', ar)
        ar = RE_GLUED_ANHU.sub(r'\1 ', ar)
        ar = RE_GLUED_QALAT.sub(r'\1 ', ar)
        ar = RE_GLUED_QALA.sub(r'\1 ', ar)
        if ar != orig_ar:
            h['arabic'] = ar
            stats['ar_glued'] += 1
            changed = True

        tr = str(h.get('terjemah', ''))
        orig_tr = tr
        tr_no_ai = RE_AI_NOTE.sub('', tr).strip()
        if tr_no_ai != tr:
            tr = tr_no_ai
            stats['tr_ai'] += 1

        tr_no_md = RE_MARKDOWN_WORD.sub(lambda m: m.group(1) or m.group(2), tr)
        if tr_no_md != tr:
            tr = tr_no_md
            stats['tr_md'] += 1

        if tr and tr[0].islower():
            tr = tr[0].upper() + tr[1:]
            stats['tr_cap'] += 1

        if tr != orig_tr:
            h['terjemah'] = tr
            changed = True

    if changed:
        stats['chunks'] += 1
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        base = os.path.basename(p).replace('.json', '')
        js_path = os.path.join('chunks', base + '.js')
        num = base.split('_')[1]
        with open(js_path, 'w', encoding='utf-8') as f:
            f.write(f"window.HADIS_CHUNK_{num} = ")
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            f.write(";")

print("Tahap 25ah selesai:", stats)
