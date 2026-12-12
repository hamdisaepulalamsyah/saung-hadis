import json
import re

with open('rawi_index_compact.json', encoding='utf-8') as f:
    ri = json.load(f)

# 1. Remove pure non-name narrative/anonymous fragments (do NOT belong in narrator directory)
NON_NAME_PATTERNS = [
    r'^(aku diberi cerita|sebagian pamannya|orang yang|min samiʻa|samiʻa)\b',
    r'^(rjl dari|laki-laki dari|seorang laki-laki|seorang wanita|budak mereka yang)',
    r'^\(yang oleh\)',
]

removed = 0
fixed_cap = 0
fixed_typo = 0

new_ri = {}
for k, v in ri.items():
    disp = str(v[0] or k).strip()
    low = disp.lower()
    if any(re.search(pat, low) for pat in NON_NAME_PATTERNS):
        removed += 1
        continue
    # Fix "Sa'dari" -> "Sa'd" artifact from naive "سعد" + "ري" or similar
    if "Sa'dari" in disp:
        disp = disp.replace("Sa'dari", "Sa'd")
        fixed_typo += 1
    # Capitalize leading lowercase letter (preserving 'al-' -> 'Al-' or 'ibn' -> 'Ibn')
    if re.match(r"^[a-z]", disp):
        disp = disp[0].upper() + disp[1:]
        fixed_cap += 1
    elif re.match(r"^[‘'ʻʿ`][a-z]", disp):
        disp = disp[0] + disp[1].upper() + disp[2:]
        fixed_cap += 1
    v[0] = disp
    new_ri[k] = v

with open('rawi_index_compact.json', 'w', encoding='utf-8') as f:
    json.dump(new_ri, f, ensure_ascii=False, separators=(',', ':'))

with open('rawi_index_compact.js', 'w', encoding='utf-8') as f:
    f.write('var RAWI_INDEX_COMPACT = ')
    json.dump(new_ri, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.RAWI_INDEX_COMPACT = RAWI_INDEX_COMPACT;\n')

print(f"rawi_index_compact: {len(ri)} -> {len(new_ri)} (removed {removed} non-names, fixed {fixed_cap} lowercase, {fixed_typo} typos)")
