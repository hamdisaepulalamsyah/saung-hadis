import json, glob, re, time, urllib.request, urllib.parse
from collections import defaultdict, Counter

proxy = urllib.request.ProxyHandler({'https': 'http://10.236.220.126:8880', 'http': 'http://10.236.220.126:8880'})
opener = urllib.request.build_opener(proxy)

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', str(s or ''))
    s = s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
    return re.sub(r'\s+', ' ', s).strip()

with open('rawi_bios.json', 'r', encoding='utf-8') as f:
    rawi = json.load(f)

# Count frequency of narrators in chunks/ so we prioritize actual Kutubut Tis'ah narrators
freq = Counter()
for p in sorted(glob.glob('chunks/chunk_*.json')):
    for h in json.load(open(p, encoding='utf-8')):
        for n in h.get('sanad', []):
            na = norm_ar(n.get('name_ar', ''))
            if na:
                freq[na] += 1

# Collect unique real multi-word nama_ar with "Belum tercatat penilaian"
belum_by_ar = defaultdict(list)
for k, v in rawi.items():
    if 'Belum tercatat penilaian' in str(v.get('penilaian', '')):
        nar = str(v.get('nama_ar', '') or '').strip()
        nn = norm_ar(nar)
        words = nn.split()
        if len(words) >= 2 and len(nn) <= 60 and not any(x in nn for x in ['حدثنا', 'اخبرنا', 'سمعت', 'رجل من', 'شيخ من', 'بعض']):
            belum_by_ar[nn].append((k, nar))

targets = sorted(belum_by_ar.keys(), key=lambda x: freq.get(x, 0), reverse=True)[:100]
print(f"Total unique real multi-word nama_ar belum tercatat: {len(belum_by_ar)}, querying top {len(targets)}...")

book_cache = {}
def get_book_name(bid):
    if bid in book_cache:
        return book_cache[bid]
    try:
        with opener.open(urllib.request.Request(f'https://api.turath.io/book?id={bid}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=8) as r:
            d = json.loads(r.read().decode('utf-8'))
            name = d.get('meta', {}).get('name', f'Kitab #{bid}')
            book_cache[bid] = name
            return name
    except Exception:
        return f'Kitab #{bid}'

JARH_KWS = [
    ('صحابي', 'Ṣaḥābī (Sahabat Nabi ﷺ — Kulluhum ‘Udūl)'),
    ('ثقة ثبت', 'Tsiqah Tsabat (Sangat Terpercaya & Kokoh)'),
    ('ثقة حافظ', 'Tsiqah Ḥāfiẓ (Terpercaya & Kuat Hafalannya)'),
    ('ثقة', 'Tsiqah (Terpercaya & Kredibel)'),
    ('صدوق', 'Ṣadūq (Jujur, derajat hadis umumnya Ḥasan)'),
    ('لا بأس به', 'Lā ba’sa bihi (Tidak mengapa / Ṣadūq)'),
    ('مقبول', 'Maqbūl (Diterima bila ada penguat)'),
    ('لين الحديث', 'Layyin al-Ḥadīts (Lemah ringan)'),
    ('ضعيف', 'Ḍa‘īf (Lemah)'),
    ('متروك', 'Matrūk (Ditinggalkan riwayatnya)'),
    ('كذاب', 'Kadzdzāb (Dituduh berdusta)'),
    ('مستور', 'Mastūr (Majhūl al-Ḥāl)'),
    ('مجهول', 'Majhūl (Tidak dikenal jati dirinya)'),
    ('ذكره ابن حبان في الثقات', 'Disebutkan oleh Ibnu Ḥibbān dalam ats-Tsiqāt'),
]

RIJAL_BOOK_HINTS = ['تقريب', 'الكاشف', 'تهذيب', 'التاريخ الكبير', 'الجرح والتعديل', 'الثقات', 'ميزان', 'لسان', 'الإصابة', 'الاستيعاب', 'أقوال', 'الدارقطني', 'إرواء', 'تراجم', 'الطبقات', 'سير أعلام']

enriched_narrators = 0
enriched_entries = 0

for nn in targets:
    words = nn.split()
    q_phrase = ' '.join(words[:3]) if len(words) > 3 else nn
    q = urllib.parse.quote(f'"{q_phrase}"')
    try:
        with opener.open(urllib.request.Request(f'https://api.turath.io/search?q={q}&ver=3', headers={'User-Agent': 'Mozilla/5.0'}), timeout=8) as r:
            data = json.loads(r.read().decode('utf-8'))
    except Exception:
        continue

    chosen = None
    for item in (data.get('data') or [])[:15]:
        raw_html = item.get('text', '')
        titles = list(re.finditer(r'<span[^>]*data-type="title"[^>]*>(.*?)</span>', raw_html, re.S))
        if not titles:
            continue
        matched_span = None
        for idx_t, m_t in enumerate(titles):
            t_clean = norm_ar(re.sub(r'<[^>]+>', '', m_t.group(1)))
            if words[0] in t_clean and words[1] in t_clean:
                end_pos = titles[idx_t + 1].start() if idx_t + 1 < len(titles) else len(raw_html)
                matched_span = raw_html[m_t.start():end_pos]
                break
        if not matched_span:
            continue
        txt_clean = re.sub(r'<[^>]+>', '', matched_span).replace('\n', ' ').strip()
        txt_clean = re.sub(r'\s+', ' ', txt_clean)
        # Check for explicit jarh/ta'dil verdict
        verdict_id = None
        for kw_ar, kw_id in JARH_KWS:
            if kw_ar in txt_clean:
                verdict_id = kw_id
                break
        if not verdict_id:
            continue
        bname = get_book_name(item.get('book_id'))
        if any(h in bname for h in RIJAL_BOOK_HINTS):
            chosen = (bname, txt_clean[:220], verdict_id)
            break
        elif not chosen:
            chosen = (bname, txt_clean[:220], verdict_id)

    if chosen:
        bname, excerpt, verdict_id = chosen
        formatted = f"Maktabah Syāmilah ({bname}): {excerpt} — {verdict_id}"
        enriched_narrators += 1
        for k, _ in belum_by_ar[nn]:
            rawi[k]['penilaian'] = formatted
            enriched_entries += 1
    time.sleep(0.1)

with open('rawi_bios.json', 'w', encoding='utf-8') as f:
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_bios.js', 'w', encoding='utf-8') as f:
    f.write('const RAWI_BIOS = ')
    json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

print(f"Tahap 25w selesai: enriched_narrators={enriched_narrators}, enriched_entries={enriched_entries}")
