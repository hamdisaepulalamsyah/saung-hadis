import json, glob, re, sys

print("=== GERBANG 11: STRICT ZERO-DEFECT DATA AUDIT ===")
errors = []

FAKE_AR_WORDS = {
    'قاتاداه', 'هاسان', 'ابباس', 'هاججاج', 'كاككنيا', 'باماننيا', 'يبونيا', 'ساودارا',
    'اناك', 'ماولا', 'ومار', 'بيشر', 'سوهايل', 'قاسيم', 'يازيد', 'ماليك', 'سولايمان',
    'هوساين', 'اوتسمان', 'جوبير', 'مووسى', 'اسمايل', 'هارب', 'فارواه', 'سينان', 'هافص',
    'داستاواي', 'ساللام', 'هاشيم', 'موفادلدلال', 'سابراه', 'بوجايد', 'وماراه', 'غازياه',
    'نادلير', 'وبايدوللاه', 'شيهاب', 'هانناد', 'سورايج', 'ساهال', 'مونذير', 'تايمي',
    'شايباني', 'ثاقافي', 'باصري', 'انصاري', 'داريمي', 'تارميذي', 'ماخلاد', 'الباررا',
    'ابول', 'حاشيم', 'ميقسام', 'حاوذاح', 'كااب', 'ماباد', 'نومان', 'جارياه', 'زوباير',
    'شوبا', 'مانصور', 'سوفياان', 'يمران', 'خاليد', 'زاكاريا', 'يونوس', 'فازاري',
    'هامداني', 'مايساراه', 'حارمالاح', 'قوتايباح', 'خاتطاب', 'وممو',
    'القاماه', 'القوماه', 'القماء', 'واقاص'
}

# 1. CHUNKS AUDIT
chunk_files = sorted(glob.glob('chunks/chunk_*.json'))
for p in chunk_files:
    data = json.load(open(p, encoding='utf-8'))
    for h in data:
        hid = h['id']
        ra = str(h.get('rawi_awal', ''))
        if (not ra.strip()
                or re.search(r'[\[\]\?\;<>{}"\\_\*\~\|»«]', ra)
                or re.search(r'[\u0600-\u06FF]', ra)
                or '  ' in ra or len(ra) > 85 or ra.strip() != ra or ra.endswith((',', '.', ':', '-'))):
            errors.append(f"[rawi_awal] ID={hid}: {repr(ra)}")

        tr = str(h.get('terjemah', ''))
        if (len(tr.strip()) < 15 or '\ufffd' in tr
                or re.search(r'&(amp|quot|lt|gt|apos|nbsp);|&#\d+;', tr)
                or re.search(r'<[a-zA-Z/][^>]*>', tr)
                or tr.count('[') != tr.count(']')
                or re.search(r'\?\?|;;', tr)):
            errors.append(f"[terjemah] ID={hid}")

        ar = str(h.get('arabic', ''))
        if (len(ar.strip()) < 15 or '\ufffd' in ar
                or re.search(r'[a-zA-Z]', ar)
                or re.search(r'<[a-zA-Z/][^>]*>', ar)):
            errors.append(f"[arabic] ID={hid}")

        for m in h.get('mukhrij', []):
            if not str(m.get('url', '')).startswith('http') or not str(m.get('n_ar', '')).strip() or not str(m.get('no', '')).strip():
                errors.append(f"[mukhrij] ID={hid}: {m}")

        for i, n in enumerate(h.get('sanad', [])):
            na = str(n.get('name_ar', ''))
            nt = str(n.get('name_translit', ''))
            if (not na.strip()
                    or re.search(r'[^\u0600-\u06FF\sﷺ\(\)/]', na)
                    or re.search(r'[پچژگیکۀ]', na)
                    or (set(na.split()) & FAKE_AR_WORDS)
                    or '  ' in na or len(na) > 105):
                errors.append(f"[sanad.name_ar] ID={hid} idx={i}: {repr(na)} ({nt})")
            if (not nt.strip()
                    or re.search(r'[\u0600-\u06FF\[\]\?\;\{\}<>\"\\_\*\~\|»«]', nt)
                    or '  ' in nt or len(nt) > 85 or nt.strip() != nt):
                errors.append(f"[sanad.name_translit] ID={hid} idx={i}: {repr(nt)}")

# 2. RAWI_BIOS AUDIT
rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
for k, v in rawi.items():
    nm = str(v.get('nama', ''))
    nar = str(v.get('nama_ar', ''))
    if (not nm.strip() or re.search(r'[\[\]\?\;<>{}"\\_\*\~\|»«\u0600-\u06FF]', nm) or '  ' in nm):
        errors.append(f"[rawi_bios.nama] {repr(k)}: {repr(nm)}")
    if nar and (re.search(r'[^\u0600-\u06FF\sﷺ\(\)/]', nar) or re.search(r'[پچژگیکۀ]', nar) or (set(nar.split()) & FAKE_AR_WORDS) or '  ' in nar):
        errors.append(f"[rawi_bios.nama_ar] {repr(k)}: {repr(nar)}")
    for f in ('generasi', 'wafat', 'sebutan', 'penilaian'):
        val = str(v.get(f, ''))
        if not val.strip() or '\ufffd' in val or re.search(r'&(amp|quot|lt|gt);', val) or val.count('[') != val.count(']'):
            errors.append(f"[rawi_bios.{f}] {repr(k)}")

# 3. BAB.JSON & JARH_PETA.JSON & PERPUSTAKAAN_DB.JSON
bab = json.load(open('etalase/bab.json', encoding='utf-8'))
for slug, d in bab.items():
    for no, info in d.items():
        kb, b = str(info.get('kitab_bab', '')), str(info.get('bab', ''))
        if not kb.strip() or not b.strip() or '\ufffd' in kb+b or re.search(r'&(amp|quot|lt|gt);', kb+b) or kb.count('[') != kb.count(']') or b.count('[') != b.count(']'):
            errors.append(f"[bab.json] {slug}:{no}")

for fname in ('chunks/jarh_peta.json', 'perpustakaan_db.json'):
    txt = open(fname, encoding='utf-8').read()
    if '\ufffd' in txt or re.search(r'&(amp|quot|lt|gt);', txt):
        errors.append(f"[{fname}] entity/ufffd found")

# 4. RAWI_INDEX_COMPACT.JSON AUDIT (anti-fragmentasi & kebersihan)
ri = json.load(open('rawi_index_compact.json', encoding='utf-8'))
hur_main = ri.get('abu hurayrah ad-dausi')
ais_main = ri.get('aisyah bint abu bakr')
if not hur_main or hur_main[2] < 4500:
    errors.append(f"[rawi_index] Abu Hurairah utama terpecah/kurang: {hur_main[2] if hur_main else 0}")
if not ais_main or ais_main[2] < 3000:
    errors.append(f"[rawi_index] Aisyah utama terpecah/kurang: {ais_main[2] if ais_main else 0}")
for rk, rv in ri.items():
    if re.search(r'[\[\]\?\ufffd]', str(rk) + str(rv[0])):
        errors.append(f"[rawi_index] artefak pada key/nama: {rk}")

print(f"Total temuan strict zero-defect: {len(errors)}")
for e in errors[:20]:
    print(" ", e)
if errors:
    sys.exit(1)
print("STATUS: LULUS 100% (0 temuan di seluruh korpus)")
