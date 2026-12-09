#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap8_clean_fawaid_ai_leaks.py
Tahap 8:
Membersihkan seluruh kebocoran reasoning/prompt AI pada `fawaid` (mis.
"Kita perlu menjawab dalam Bahasa Indonesia, maksimal 180 kata...",
"Saya diminta mengekstrak...", dll.):
- Bila di dalamnya terdapat heading terstruktur (`## ` / `### `), buang
  seluruh paragraf reasoning sebelum heading pertama.
- Bila tidak terdapat heading terstruktur, ganti dengan ringkasan faktual
  `build_fawaid_bp(h, s0)` yang selaras dengan `status`.
"""

import json
import os
import re
import sys
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import CHUNKS_DIR, safe_write_text
from tahap6_enrich_1016_and_missing_verif import build_fawaid_bp

LEAK_RE = re.compile(
    r"(kita perlu|user minta|maksimal \d+ kata|sebagai ai|mohon maaf|maaf,?\s+saya|"
    r"saya tidak dapat|saya diminta|saya perlu|saya harus|format tertentu|format wajib|"
    r"tanpa pengantar|mengekstrak asbabul|mari kita ekstrak|perlu menjawab|"
    r"catatan ai|tentu,\s+berikut)",
    re.I,
)
HEADING_RE = re.compile(r"(^|\n)(#{2,3}\s+)")


def clean_fawaid_value(val, h, s0, stats):
    is_list = isinstance(val, list)
    txt = "\n".join(str(x) for x in val) if is_list else str(val or "")
    if not LEAK_RE.search(txt):
        return val, False

    m = HEADING_RE.search(txt)
    if m:
        cleaned = txt[m.start(2):].strip()
        if not LEAK_RE.search(cleaned) and len(cleaned) >= 40:
            stats["stripped_prefix_kept_sections"] += 1
            return ([cleaned] if is_list else cleaned), True

    stats["replaced_with_boilerplate"] += 1
    return build_fawaid_bp(h, s0), True


def main():
    stats = Counter()
    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)

        changed = False
        for h in arr:
            s0 = str((h.get("sources") or [""])[0])
            new_fw, did_change = clean_fawaid_value(h.get("fawaid"), h, s0, stats)
            if did_change:
                h["fawaid"] = new_fw
                changed = True

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 8 FAWAID AI-LEAK CLEANUP SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
