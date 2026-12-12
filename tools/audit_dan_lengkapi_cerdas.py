#!/usr/bin/env python3
"""
SAUNG HADIS — Smart Rijal & Jarh wa Ta'dil Audit & Enrichment Tool
Membaca korpus lokal (rawi_bios.json + chunks/jarh_*.json) dan Maktabah Syamilah
Open API (api.turath.io) dengan validasi ketat tag judul (<span data-type="title">).

Penggunaan:
  python tools/audit_dan_lengkapi_cerdas.py [--no-network] [--limit N]
"""
import argparse
import glob
import json
import re
import threading
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

PROXY_URL = 'http://10.236.220.126:8880'

def build_opener():
    try:
        proxy = urllib.request.ProxyHandler({'https': PROXY_URL, 'http': PROXY_URL})
        return urllib.request.build_opener(proxy)
    except Exception:
        return urllib.request.build_opener()

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', str(s or ''))
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', s).strip()

def restore_hamza_query(s):
    s = re.sub(r'\bابو\b', 'أبو', s)
    s = re.sub(r'\bابي\b', 'أبي', s)
    s = re.sub(r'\bاحمد\b', 'أحمد', s)
    s = re.sub(r'\bابراهيم\b', 'إبراهيم', s)
    s = re.sub(r'\bاسحاق\b', 'إسحاق', s)
    s = re.sub(r'\bاسماعيل\b', 'إسماعيل', s)
    return s

JARH_KWS = [
    ('صحابي', 'Ṣaḥābī (Sahabat Nabi ﷺ — Kulluhum ‘Udūl)'),
    ('ثقة ثبت', 'Tsiqah Tsabat (Sangat Terpercaya & Kokoh)'),
    ('ثقة حافظ', 'Tsiqah Ḥāfiẓ (Terpercaya & Kuat Hafalannya)'),
    ('ثقة مأمون', 'Tsiqah Ma’mūn (Terpercaya & Amanah)'),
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

RIJAL_BOOK_HINTS = [
    'تقريب', 'الكاشف', 'تهذيب', 'التاريخ الكبير', 'الجرح والتعديل',
    'الثقات', 'ميزان', 'لسان', 'الإصابة', 'الاستيعاب', 'أقوال',
    'الدارقطني', 'إرواء', 'تراجم', 'الطبقات', 'سير أعلام'
]

def smart_variants(nn):
    words = nn.split()
    variants = []
    if len(words) >= 3 and words[1] in ('بن', 'ابن'):
        # e.g. "عثمان بن عمر الضبي" -> "عثمان بن عمر", "عبد الله بن عمرو"
        if words[0] == 'عبد' and len(words) >= 4 and words[2] in ('بن', 'ابن'):
            variants.append(' '.join(words[:4]))
        else:
            variants.append(' '.join(words[:3]))
    if len(words) >= 4 and words[0] in ('ابو', 'ام') and words[2] in ('بن', 'ابن'):
        variants.append(' '.join(words[:4]))
    if nn not in variants:
        variants.append(nn)
    # Add hamza-restored variant if different
    expanded = []
    for v in variants:
        expanded.append(v)
        rv = restore_hamza_query(v)
        if rv != v and rv not in expanded:
            expanded.append(rv)
    return expanded[:3]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-network', action='store_true', help='Lewati query ke Maktabah Syamilah API')
    parser.add_argument('--limit', type=int, default=300, help='Maksimum perawi unik yang di-query')
    args = parser.parse_args()

    with open('rawi_bios.json', 'r', encoding='utf-8') as f:
        rawi = json.load(f)

    # 1. Propagasi lokal antar alias (harf_id & norm(nama_ar))
    best_by_hid = {}
    best_by_ar = {}
    for k, v in rawi.items():
        pen = str(v.get('penilaian', ''))
        if 'Belum tercatat penilaian' not in pen and len(pen) > 25:
            hid = v.get('harf_id')
            if hid and (hid not in best_by_hid or len(pen) > len(best_by_hid[hid])):
                best_by_hid[hid] = pen
            nar = norm_ar(v.get('nama_ar', ''))
            if nar and len(nar.split()) >= 2 and (nar not in best_by_ar or len(pen) > len(best_by_ar[nar])):
                best_by_ar[nar] = pen

    local_prop = 0
    wafat_extracted = 0
    for k, v in rawi.items():
        pen = str(v.get('penilaian', ''))
        if 'Belum tercatat penilaian' in pen:
            hid = v.get('harf_id')
            nar = norm_ar(v.get('nama_ar', ''))
            if hid and hid in best_by_hid:
                v['penilaian'] = best_by_hid[hid]
                local_prop += 1
            elif nar and nar in best_by_ar:
                v['penilaian'] = best_by_ar[nar]
                local_prop += 1

        # Extract wafat year from Shamela excerpt if wafat is unknown
        w = str(v.get('wafat', '')).lower().strip()
        if w in ('', '-', '?', 'tidak diketahui') or 'tidak diketahui' in w:
            m_w = re.search(r'(?:توفي|مات)\s+سنة\s+([٠-٩\d]{2,3})', str(v.get('penilaian', '')))
            if m_w:
                ar_digits = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
                yr = m_w.group(1).translate(ar_digits)
                if yr.isdigit() and 10 <= int(yr) <= 450:
                    v['wafat'] = f"{yr} H"
                    wafat_extracted += 1

    # 2. Smart Shamela API enrichment
    net_narrators = 0
    net_entries = 0
    if not args.no_network:
        opener = build_opener()
        book_cache = {}
        book_lock = threading.Lock()

        def get_book_name(bid):
            with book_lock:
                if bid in book_cache:
                    return book_cache[bid]
            try:
                with opener.open(urllib.request.Request(f'https://api.turath.io/book?id={bid}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=8) as r:
                    name = json.loads(r.read().decode('utf-8')).get('meta', {}).get('name', f'Kitab #{bid}')
                    with book_lock:
                        book_cache[bid] = name
                    return name
            except Exception:
                return f'Kitab #{bid}'

        belum_by_ar = defaultdict(list)
        for k, v in rawi.items():
            if 'Belum tercatat penilaian' in str(v.get('penilaian', '')):
                nar = str(v.get('nama_ar', '') or '').strip()
                nn = norm_ar(nar)
                words = nn.split()
                if len(words) >= 2 and len(nn) <= 60 and not any(x in nn for x in ['حدثنا', 'اخبرنا', 'سمعت', 'رجل من', 'شيخ من', 'بعض']):
                    belum_by_ar[nn].append(k)

        targets = list(belum_by_ar.keys())[:args.limit]

        def query_smart(nn):
            words = nn.split()
            key_tokens = [w for w in words[:3] if w not in ('بن', 'ابن', 'ابو', 'ابي')][:2]
            if len(key_tokens) < 2:
                key_tokens = words[:2]

            for q_text in smart_variants(nn):
                q = urllib.parse.quote(f'"{q_text}"')
                try:
                    with opener.open(urllib.request.Request(f'https://api.turath.io/search?q={q}&ver=3', headers={'User-Agent': 'Mozilla/5.0'}), timeout=10) as r:
                        data = json.loads(r.read().decode('utf-8'))
                except Exception:
                    continue

                chosen = None
                for item in (data.get('data') or [])[:12]:
                    raw_html = item.get('text', '')
                    titles = list(re.finditer(r'<span[^>]*data-type="title"[^>]*>(.*?)</span>', raw_html, re.S))
                    if not titles:
                        continue
                    matched_span = None
                    for idx_t, m_t in enumerate(titles):
                        t_clean = norm_ar(re.sub(r'<[^>]+>', '', m_t.group(1)))
                        if all(tok in t_clean for tok in key_tokens):
                            end_pos = titles[idx_t + 1].start() if idx_t + 1 < len(titles) else len(raw_html)
                            matched_span = raw_html[m_t.start():end_pos]
                            break
                    if not matched_span:
                        continue
                    txt_clean = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', matched_span)).strip()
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
                    return nn, chosen
            return nn, None

        with ThreadPoolExecutor(max_workers=4) as ex:
            for fut in as_completed([ex.submit(query_smart, nn) for nn in targets]):
                nn, chosen = fut.result()
                if chosen:
                    bname, excerpt, verdict_id = chosen
                    formatted = f"Maktabah Syāmilah ({bname}): {excerpt} — {verdict_id}"
                    net_narrators += 1
                    for k in belum_by_ar[nn]:
                        rawi[k]['penilaian'] = formatted
                        net_entries += 1

    # 3. Simpan jika ada perubahan
    if local_prop or wafat_extracted or net_entries:
        with open('rawi_bios.json', 'w', encoding='utf-8') as f:
            json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
        with open('rawi_bios.js', 'w', encoding='utf-8') as f:
            f.write('const RAWI_BIOS = ')
            json.dump(rawi, f, ensure_ascii=False, separators=(',', ':'))
            f.write(';')

    rem_belum = sum(1 for v in rawi.values() if 'Belum tercatat penilaian' in str(v.get('penilaian', '')))
    print(f"=== LAPORAN TOOL CERDAS SAUNG HADIS ===")
    print(f"  Propagasi lokal alias : {local_prop}")
    print(f"  Ekstraksi wafat baru  : {wafat_extracted}")
    print(f"  Pengayaan Syamilah    : {net_narrators} perawi ({net_entries} entri)")
    print(f"  Sisa belum tercatat   : {rem_belum} dari {len(rawi)} entri")

if __name__ == '__main__':
    main()
