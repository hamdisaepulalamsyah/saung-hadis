#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap16_clean_sanad_translit.py
Tahap 16:
Membersihkan 131 simpul `sanad[].name_translit` yang masih berhuruf Arab
menggunakan lookup ke `rawi_bios.json` (by normalized Arabic) atau
transliterasi `translit_ar_name()`.
"""

import json
import os
import re
import sys
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import CHUNKS_DIR, ROOT, safe_write_text
from tahap15_clean_rawi_awal_latin import AR_RE, HON_RE, TASH_RE, safe_read_json, translit_ar_name


def norm_ar_key(s):
    s = TASH_RE.sub("", HON_RE.sub("", str(s or ""))).strip()
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا").replace("ة", "ه").replace("ى", "ي")


def main():
    rb = safe_read_json(os.path.join(ROOT, "rawi_bios.json"))
    ar_to_lat = {}
    for k, v in rb.items():
        if not isinstance(v, dict):
            continue
        nar = str(v.get("arabic") or "").strip()
        lat = str(v.get("nama") or v.get("name") or "").strip()
        if nar and lat and not AR_RE.search(HON_RE.sub("", lat)):
            ar_to_lat.setdefault(norm_ar_key(nar), lat)

    stats = Counter()
    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        arr = safe_read_json(json_path)

        changed = False
        for h in arr:
            for sn in (h.get("sanad") or []):
                if not isinstance(sn, dict):
                    continue
                nt = str(sn.get("name_translit") or "").strip()
                nt_clean = HON_RE.sub("", nt).strip()
                if AR_RE.search(nt_clean):
                    nar_key = norm_ar_key(sn.get("name_ar") or nt_clean)
                    if nar_key in ar_to_lat:
                        sn["name_translit"] = ar_to_lat[nar_key]
                        stats["matched_from_rawi_bios"] += 1
                    else:
                        tr = translit_ar_name(nt_clean)
                        if tr:
                            sn["name_translit"] = tr
                            stats["translit_fallback"] += 1
                    changed = True

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 16 SANAD TRANSLIT CLEANUP SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
