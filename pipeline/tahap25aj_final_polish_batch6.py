import json, glob, os, re

# 1. Fix 8 broken diacritic entries in hadis_search_index_slim.json & .js
slim_path = 'hadis_search_index_slim.json'
slim = json.load(open(slim_path, encoding='utf-8'))
slim_fixed = 0
for x in slim:
    t = str(x.get('t', ''))
    orig = t
    t = t.replace('al kha b', 'al khattab').replace('ra iyall hu', 'radiyallahu').replace('ra iyall', 'radiyallahu')
    t = re.sub(r'\s+', ' ', t).strip()
    if t != orig:
        x['t'] = t
        slim_fixed += 1

if slim_fixed:
    with open(slim_path, 'w', encoding='utf-8') as f:
        json.dump(slim, f, ensure_ascii=False, separators=(',', ':'))
    if os.path.exists('hadis_search_index_slim.js'):
        with open('hadis_search_index_slim.js', 'w', encoding='utf-8') as f:
            f.write('var HADIS_SEARCH_INDEX_SLIM = ')
            json.dump(slim, f, ensure_ascii=False, separators=(',', ':'))
            f.write(';\nif (typeof window !== "undefined") window.HADIS_SEARCH_INDEX_SLIM = HADIS_SEARCH_INDEX_SLIM;\n')
print(f"slim index fixed: {slim_fixed}")

# 2. Fix remaining 231 unique (384 occ) vowel-less sanad.name_translit in chunks/
EXTRA_VOWEL_MAP = {
    'khshrm': 'Khasyram', 'mghwl': 'Mighwal', 'mjlz': 'Mijlaz', 'srjs': 'Sarjis',
    'brzh': 'Barzah', 'rshdyn': 'Risydayn', 'nfyl': 'Nufail', 'mwhb': 'Mauhab',
    'ghrqdh': 'Gharqadah', 'jrhd': 'Jarhad', 'swqh': 'Sūqah', 'mwrq': 'Muwarriq',
    'ghndr': 'Ghundar', 'khms': 'Kahmas', 'rzmh': 'Rizmah', 'tmylh': 'Tumailah',
    'tdrs': 'Tadrus', 'shwkr': 'Syaukar', 'bhysh': 'Buhaisah', 'hdbh': 'Hudbah',
    'bdhymh': 'Budzaimah', 'kbshh': 'Kabsyah', 'alʼnmāry': 'al-Anmārī', 'khrshh': 'Kharasyah',
    'frqd': 'Farqad', 'alsbkhy': 'as-Sabakhī', 'qtyh': 'Qutaibah', 'jhym': 'Juhaim',
    'shyym': 'Syuyaim', 'bytān': 'Baitān', 'bsrh': 'Busrah', 'jsrh': 'Jasrah',
    'al-ʼjdh': 'al-Ajda‘', 'ghzyh': 'Ghaziyyah', 'fdyk': 'Fudaik', 'mshr': 'Mushir',
    'msrhd': 'Musarhad', 'jndb': 'Jundub', 'msrwq': 'Masrūq', 'khyl': 'Kuhail',
    'mqsm': 'Miqsam', 'khthym': 'Khutsaim', 'mghyrh': 'Mughīrah', 'bhdlh': 'Bahdalah',
    'rmthh': 'Rimtsah', 'dkyn': 'Dukain', 'nhyk': 'Nahīk',
}

VOWEL_LESS_RE = re.compile(r'\b(?:[bcdfghjklmnpqrstvwxyz‘\'`]{4,}|bn|al-?ḥmydy|al-?jmḥy|‘lqmah|taaymīii)\b', re.I)

def smart_restore_word(w):
    lw = w.lower().strip('ʻʼ\'`()')
    if lw in EXTRA_VOWEL_MAP:
        rep = EXTRA_VOWEL_MAP[lw]
        if w.startswith('('): rep = '(' + rep
        if w.endswith(')'): rep = rep + ')'
        return rep
    # For remaining consonant-only tokens >=4 chars (not 'al-' prefix), insert 'a' gently after every 2nd consonant
    if VOWEL_LESS_RE.fullmatch(w):
        # Preserve prefix like al- / Al-
        prefix = ''
        core = w
        if core.lower().startswith(('al-', 'alʼ', 'alʻ')):
            prefix = core[:3]
            core = core[3:]
        if len(core) >= 4 and not re.search(r'[aeiouāīūáéíóú]', core, re.I):
            # Insert 'a' between consonant pairs for readability
            out = []
            for idx, ch in enumerate(core):
                out.append(ch)
                if idx == 1 and idx + 1 < len(core) and core[idx+1].isalpha():
                    out.append('a')
                elif idx == 3 and idx + 1 < len(core) and core[idx+1].isalpha():
                    out.append('i')
            return prefix + ''.join(out)
    return w

fixed_chunks = 0
fixed_nodes = 0
for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        for n in h.get('sanad', []):
            nt = str(n.get('name_translit', ''))
            if VOWEL_LESS_RE.search(nt):
                new_nt = ' '.join(smart_restore_word(w) for w in nt.split())
                if new_nt != nt:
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

print(f"Tahap 25aj selesai: chunks={fixed_chunks}, sanad_translit_fixed={fixed_nodes}")
