import json, re

with open('etalase/bab.json', 'r', encoding='utf-8') as f:
    bab = json.load(f)

def norm_ar(s):
    s = re.sub(r'[\u064B-\u065F\u0670]', '', s)
    s = re.sub(r'^\d+\s*-\s*', '', s)
    s = re.sub(r'^(باب:\s*|كتاب\s+|أبواب\s+|من\s+)+', '', s.strip())
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه')
    s = re.sub(r'[^\w\s]', '', s)
    return re.sub(r'\s+', ' ', s).strip()

for slug in ['bukhari', 'tirmidhi', 'an_nasai', 'abi_dawud', 'ibn_majah', 'malik', 'darimi']:
    d = bab[slug]
    # Build numbered kitab_bab map and numeric ranges
    numbered_by_norm = {}
    ranges = {}  # kb -> [min_no, max_no]
    for no_str, info in d.items():
        kb = info.get('kitab_bab', '')
        if re.match(r'^\d+\s*-', kb):
            nk = norm_ar(kb)
            if nk and nk not in numbered_by_norm:
                numbered_by_norm[nk] = kb
            try:
                n = int(re.match(r'\d+', no_str).group())
                if kb not in ranges:
                    ranges[kb] = [n, n]
                else:
                    ranges[kb][0] = min(ranges[kb][0], n)
                    ranges[kb][1] = max(ranges[kb][1], n)
            except Exception:
                pass

    if not numbered_by_norm:
        continue

    sorted_ranges = sorted(ranges.items(), key=lambda x: x[1][0])
    merged_title = 0
    merged_range = 0

    for no_str, info in d.items():
        kb = info.get('kitab_bab', '')
        if re.match(r'^\d+\s*-', kb):
            continue
        nk = norm_ar(kb)
        target = None
        # 1. Exact or substring normalized match
        if nk in numbered_by_norm:
            target = numbered_by_norm[nk]
        else:
            for norm_k, full_kb in numbered_by_norm.items():
                if nk and len(nk) >= 4 and (nk in norm_k or norm_k in nk):
                    target = full_kb
                    break
        if target:
            info['kitab_bab'] = target
            merged_title += 1
            continue

        # 2. Numeric range fallback (e.g. الجزء 8, أبواب متفرقة)
        try:
            n = int(re.match(r'\d+', no_str).group())
            for full_kb, (lo, hi) in sorted_ranges:
                if lo <= n <= hi:
                    target = full_kb
                    break
            if not target and sorted_ranges:
                # Nearest preceding kitab range
                prev = [full_kb for full_kb, (lo, _) in sorted_ranges if lo <= n]
                target = prev[-1] if prev else sorted_ranges[0][0]
            if target:
                info['kitab_bab'] = target
                merged_range += 1
        except Exception:
            pass

    uniq_after = len(set(v['kitab_bab'] for v in d.values()))
    print(f"  {slug:10s}: unique kitab_bab={uniq_after:3d} (merged_by_title={merged_title}, merged_by_range={merged_range})")

with open('etalase/bab.json', 'w', encoding='utf-8') as f:
    json.dump(bab, f, ensure_ascii=False, separators=(',', ':'))
