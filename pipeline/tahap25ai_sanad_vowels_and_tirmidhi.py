import json, glob, os, re

# 1. Fix Tirmidhi bab jumps in etalase/bab.json (1474..1492 -> 16 - أبواب الصيد)
bab_path = 'etalase/bab.json'
bab = json.load(open(bab_path, encoding='utf-8'))
tir = bab['tirmidhi']
tir_fixed = 0
for no in range(1474, 1493):
    k = str(no)
    if k in tir and tir[k].get('kitab_bab') in ('23 - أبواب الأطعمة', '13 - أبواب الأحكام'):
        tir[k]['kitab_bab'] = '16 - أبواب الصيد'
        tir_fixed += 1

with open(bab_path, 'w', encoding='utf-8') as f:
    json.dump(bab, f, ensure_ascii=False, separators=(',', ':'))
print(f"bab.json tirmidhi fixed: {tir_fixed}")

# 2. Build vowel-less transliteration fixer for chunks/
VOWEL_LESS_RE = re.compile(r'\b(?:[bcdfghjklmnpqrstvwxyz‘\'`]{4,}|bn|al-?ḥmydy|al-?jmḥy|‘lqmah|taaymīii)\b', re.I)

rawi = json.load(open('rawi_bios.json', encoding='utf-8'))
ar_to_latin = {}
for k, v in rawi.items():
    nar = str(v.get('nama_ar', '')).strip()
    nm = str(v.get('nama', '')).strip()
    if nar and nm and not VOWEL_LESS_RE.search(nm) and not re.search(r'[?\[\];"]', nm):
        ar_to_latin[nar] = nm

TOKEN_VOWEL_MAP = {
    'msrhd': 'Musarhad', 'jndb': 'Jundub', 'mshr': 'Mushir', 'fdyk': 'Fudaik',
    'msrwq': 'Masrūq', 'khyl': 'Kuhail', 'nfyr': 'Nufair', 'mqsm': 'Miqsam',
    "alʼjdʻ": "al-Ajda‘", 'khthym': 'Khutsaim', 'ghzyh': 'Ghaziyyah', 'mghyrh': 'Mughīrah',
    'ghndr': 'Ghundar', 'bhdlh': 'Bahdalah', 'rmthh': 'Rimtsah', 'dkyn': 'Dukain',
    'nhyk': 'Nahīk', 'shryḥ': 'Syuraiḥ', 'shryh': 'Syuraiḥ', 'ḥnyf': 'Ḥunaif',
    'hnyf': 'Hunaif', 'qsym': 'Qusaim', 'zryr': 'Zurair', 'khyr': 'Khair',
    'slmh': 'Salamah', 'shʻbh': 'Syu‘bah', 'nʻym': 'Nu‘aim', 'ḥmzh': 'Ḥamzah',
    'hmzh': 'Hamzah', 'ḥkm': 'Ḥakam', 'hkm': 'Hakam', 'mʻmr': 'Ma‘mar',
    'rbyʻ': 'Rabī‘', 'yʻlā': 'Ya‘lā', 'jryr': 'Jarīr', 'ḥsn': 'Ḥasan',
    'ḥsyn': 'Ḥusain', 'mnswr': 'Manṣūr', 'ʻbyd': '‘Ubaid', 'ʻmrn': '‘Imrān',
    'bn': 'bin', 'bnt': 'binti', 'al-ḥmydy': 'al-Ḥumaidī', 'al-jmḥy': 'al-Jumaḥī',
    '‘lqmah': '‘Alqamah', 'mḥmd': 'Muḥammad', 'ibrhm': 'Ibrāhīm', 'ismʻyl': 'Ismā‘īl',
    'yḥy': 'Yaḥyā', 'slymn': 'Sulaimān', 'yqʻb': 'Ya‘qūb', 'ywsf': 'Yūsuf',
    'yʻqwb': 'Ya‘qūb', 'khlf': 'Khalaf', 'ʻṭāʼ': '‘Aṭā’', 'wāʼl': 'Wā’il',
    'ṭlh': 'Ṭalḥah', 'ṭlḥh': 'Ṭalḥah', 'qys': 'Qais', 'zyd': 'Zaid',
    'ʻmr': '‘Amr', 'bkr': 'Bakr', 'sʻd': 'Sa‘d', 'sʻyd': 'Sa‘īd',
    'ʻly': '‘Alī', 'mʻāw': 'Mu‘āwiyah', 'ḥfṣ': 'Ḥafṣ', 'ʻāṣm': '‘Āṣim',
    'shʻb': 'Syu‘bah', 'sʻbh': 'Syu‘bah', 'nbh': 'Nabīh', 'nbyh': 'Nabīh',
    'rbyʻh': 'Rabī‘ah', 'ṣfwn': 'Ṣafwān', 'ʻqyl': '‘Aqīl', 'mkhld': 'Makhlad',
    'ḥmād': 'Ḥammād', 'ḥmyd': 'Ḥumaid', 'ḥbān': 'Ḥibbān', 'ḥbb': 'Ḥabīb',
    'ʻkrmh': '‘Ikrimah', 'mjāhd': 'Mujāhid', 'qtādh': 'Qatādah', 'ʻṭyh': '‘Aṭiyyah',
    'drst': 'Durust', 'fhym': 'Fuhaim', 'shryf': 'Syarīf', 'wkyʻ': 'Wakī‘',
    'sfyn': 'Sufyān', 'shrḥbyl': 'Syuraḥbīl', 'ʻbādh': '‘Ubādah', 'ʻbd': '‘Abd',
    'mʻādh': 'Mu‘ādz', 'ʻmrw': '‘Amr', 'ʻthmān': '‘Utsmān', 'ʻthmn': '‘Utsmān',
    'mṣʻb': 'Muṣ‘ab', 'msʻwd': 'Mas‘ūd', 'mṭrf': 'Muṭarrif', 'mnṣwr': 'Manṣūr',
    'mhrn': 'Mihrān', 'mnhāl': 'Minhāl', 'ḥjāj': 'Ḥajjāj', 'ḥjāz': 'Ḥijāz',
    'ḥrth': 'Ḥārits', 'ḥsn': 'Ḥasan', 'ḥṣyn': 'Ḥuṣain', 'ḥzm': 'Ḥazm',
    'khld': 'Khālid', 'khlād': 'Khallād', 'khsf': 'Khaṣīf', 'khṭāb': 'Khaṭṭāb',
    'zbdy': 'Zubaidī', 'zbyr': 'Zubair', 'zhrh': 'Zuhrah', 'zhry': 'Zuhrī',
    'zyād': 'Ziyād', 'sālm': 'Sālim', 'sbʻh': 'Subai‘ah', 'sbrh': 'Sabrah',
    'sḥāq': 'Isḥāq', 'srḥ': 'Sarḥ', 'sryj': 'Suraij', 'sfd': 'Sufyān',
    'shyb': 'Syu‘aib', 'shybān': 'Syaibān', 'ṣālḥ': 'Ṣāliḥ', 'ṣdqh': 'Ṣadaqah',
    'ḍḥāk': 'Ḍaḥḥāk', 'ṭāws': 'Ṭāwūs', 'ṭryf': 'Ṭarīf', 'ẓbyān': 'Ẓabyān',
    'ʻāmr': '‘Āmir', 'ʻbdh': '‘Abdah', 'ʻbydh': '‘Ubaidah', 'ʻdy': '‘Adī',
    'ʻrwah': '‘Urwah', 'ʻrwh': '‘Urwah', 'ʻṭā': '‘Aṭā’', 'ʻfyf': '‘Afīf',
    'ʻqbh': '‘Uqbah', 'ʻlāʼ': '‘Alā’', 'ʻlqmh': '‘Alqamah', 'ʻmārh': '‘Umārah',
    'ʻmrān': '‘Imrān', 'ʻwn': '‘Aun', 'ʻyāḍ': '‘Iyāḍ', 'ʻyysh': '‘Ayyāsy',
    'ghālb': 'Ghālib', 'fḍl': 'Faḍl', 'fṭmh': 'Fāṭimah', 'qāsm': 'Qāsim',
    'qbyṣh': 'Qabīṣah', 'qzm': 'Quzam', 'kʻb': 'Ka‘b', 'klthwm': 'Kultsum',
    'lyth': 'Laits', 'mālk': 'Mālik', 'mṭr': 'Maṭar', 'mʻqil': 'Ma‘qil',
    'mʻn': 'Ma‘n', 'mkḥwl': 'Makḥūl', 'mndhr': 'Mundzir', 'nāfʻ': 'Nāfi‘',
    'nḍr': 'Naḍr', 'nʻmān': 'Nu‘mān', 'hārn': 'Hārūn', 'hāshm': 'Hāsyim',
    'hshym': 'Husyaim', 'hshām': 'Hisyām', 'hlāl': 'Hilāl', 'hmmām': 'Hammām',
    'hnd': 'Hind', 'whb': 'Wahb', 'yhwdh': 'Yahūdzā', 'yzd': 'Yazīd',
    'ysr': 'Yasar', 'yʻl': 'Ya‘lā', 'yʻmr': 'Ya‘mar', 'ywns': 'Yūnus',
}

def fix_translit_tokens(nt):
    words = nt.split()
    out = []
    changed = False
    for w in words:
        key = w.lower().replace('ʻ', 'ʻ').replace('’', 'ʼ')
        if key in TOKEN_VOWEL_MAP:
            out.append(TOKEN_VOWEL_MAP[key])
            changed = True
        elif w.lower().strip('ʻʼ\'`') in TOKEN_VOWEL_MAP:
            out.append(TOKEN_VOWEL_MAP[w.lower().strip('ʻʼ\'`')])
            changed = True
        else:
            out.append(w)
    return (' '.join(out), changed)

fixed_chunks = 0
fixed_nodes = 0
for p in sorted(glob.glob('chunks/chunk_*.json')):
    data = json.load(open(p, encoding='utf-8'))
    changed = False
    for h in data:
        for n in h.get('sanad', []):
            nt = str(n.get('name_translit', ''))
            na = str(n.get('name_ar', ''))
            if VOWEL_LESS_RE.search(nt):
                if na in ar_to_latin and len(ar_to_latin[na]) <= 85:
                    new_nt = ar_to_latin[na]
                else:
                    new_nt, _ = fix_translit_tokens(nt)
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

print(f"Tahap 25ai selesai: tirmidhi_bab={tir_fixed}, chunks={fixed_chunks}, sanad_translit_fixed={fixed_nodes}")
