import json, glob, re
from collections import Counter, defaultdict

with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', str(s or ''))
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', s).strip()

def norm_lat(s):
    s = str(s or '').lower()
    s = re.sub(r"[ʻ‘’'`\-]", '', s)
    return re.sub(r'\s+', ' ', s).strip()

# Build lookup from normalized Arabic & Latin names to rawi_bios keys
ar_to_keys = defaultdict(list)
lat_to_keys = defaultdict(list)
for k, v in rawi.items():
    na = norm_ar(v.get('nama_ar', ''))
    if na:
        ar_to_keys[na].append(k)
    ka = norm_ar(k)
    if ka and any('\u0600' <= c <= '\u06FF' for c in k):
        ar_to_keys[ka].append(k)
    nl = norm_lat(v.get('nama', ''))
    if nl:
        lat_to_keys[nl].append(k)
    kl = norm_lat(k)
    if kl and not any('\u0600' <= c <= '\u06FF' for c in k):
        lat_to_keys[kl].append(k)

guru_counts = defaultdict(Counter)   # rawi_key -> Counter(guru_display_name)
murid_counts = defaultdict(Counter)  # rawi_key -> Counter(murid_display_name)

def match_keys(node):
    keys = set()
    na = norm_ar(node.get('name_ar', ''))
    if na in ar_to_keys:
        keys.update(ar_to_keys[na])
    nl = norm_lat(node.get('name_translit', ''))
    if nl in lat_to_keys:
        keys.update(lat_to_keys[nl])
    return keys

def clean_display_name(node):
    nt = str(node.get('name_translit', '')).strip()
    if not nt:
        nt = str(node.get('name_ar', '')).strip()
    if 'al-rasūl' in nt.lower() or 'الرسول' in str(node.get('name_ar', '')) or 'صلى الله عليه وسلم' in str(node.get('name_ar', '')):
        return 'Rasulullah ﷺ'
    return nt

for path in sorted(glob.glob('chunks/chunk_*.json')):
    with open(path, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    for h in arr:
        sanad = h.get('sanad', [])
        if len(sanad) < 2:
            continue
        for i in range(len(sanad) - 1):
            g_node = sanad[i]
            m_node = sanad[i + 1]
            g_name = clean_display_name(g_node)
            m_name = clean_display_name(m_node)
            if not g_name or not m_name or g_name == m_name:
                continue
            # Skip Allah ta'ala as a narrator node in Qudsi chains for guru/murid biographical table
            if 'allāh' in g_name.lower() and ('taʻālá' in g_name.lower() or 'ʻizz' in g_name.lower() or 'اللَّه' in str(g_node.get('name_ar', ''))):
                if 'abd' not in g_name.lower() and 'rasūl' not in g_name.lower():
                    continue
            for mk in match_keys(m_node):
                guru_counts[mk][g_name] += 1
            for gk in match_keys(g_node):
                murid_counts[gk][m_name] += 1

# Also propagate by harf_id so all alias keys sharing the same harf_id get consistent guru/murid
harf_guru = defaultdict(Counter)
harf_murid = defaultdict(Counter)
for k, v in rawi.items():
    hid = v.get('harf_id')
    if hid:
        if k in guru_counts:
            harf_guru[hid].update(guru_counts[k])
        if k in murid_counts:
            harf_murid[hid].update(murid_counts[k])

filled_guru = 0
filled_murid = 0
for k, v in rawi.items():
    hid = v.get('harf_id')
    if not str(v.get('guru', '')).strip():
        gc = harf_guru[hid] if (hid and harf_guru[hid]) else guru_counts.get(k)
        if gc:
            v['guru'] = ', '.join(name for name, _ in gc.most_common(8))
            filled_guru += 1
    if not str(v.get('murid', '')).strip():
        mc = harf_murid[hid] if (hid and harf_murid[hid]) else murid_counts.get(k)
        if mc:
            v['murid'] = ', '.join(name for name, _ in mc.most_common(8))
            filled_murid += 1

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25p selesai: filled_guru={filled_guru}, filled_murid={filled_murid}, total_rawi={len(rawi)}")
