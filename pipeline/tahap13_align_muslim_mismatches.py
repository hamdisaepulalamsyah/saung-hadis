#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap13_align_muslim_mismatches.py
Tahap 13:
Menerapkan 120 terjemahan ulang Sahih Muslim (yang sebelumnya tertukar antara
kolom `arabic` dan `terjemah` akibat perbedaan penomoran Lidwa vs Darussalam)
langsung dari teks Arabnya sesuai kaidah nahwu, shorof, i'rab, dan shighat tahammul.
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

BATCH_DIR = r"C:\Users\Administrator\.gemini\antigravity\brain\415c8ced-e04a-4853-b401-34c3c920cf35\scratch\muslim_batches"
AR_RE = re.compile(r"[\u0600-\u06FF]")
BAD_META_RE = re.compile(r"(belum tersedia|the request was rejected|kita perlu|sebagai ai|mohon maaf)", re.I)


def load_mm():
    merged = {}
    for fname in ("out_mm_a.json", "out_mm_b.json"):
        fpath = os.path.join(BATCH_DIR, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k, v in d.items():
            hid = int(k)
            txt = str(v or "").strip()
            if not txt:
                raise ValueError(f"Empty translation for ID {hid}")
            if AR_RE.search(txt):
                raise ValueError(f"Arabic chars in ID {hid}: {txt[:80]}")
            if BAD_META_RE.search(txt):
                raise ValueError(f"Bad meta text in ID {hid}: {txt[:80]}")
            merged[hid] = txt
    return merged


def main():
    mm_map = load_mm()
    print(f"Total terjemahan mismatch tervalidasi: {len(mm_map)}")
    stats = Counter()

    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)

        changed = False
        for h in arr:
            hid = h["id"]
            if hid in mm_map:
                h["terjemah"] = mm_map[hid]
                if hid == 42 and "أنس بن" in str(h.get("arabic") or "").replace("َ", "").replace("ِ", "").replace("ُ", "").replace("ْ", "").replace("ّ", ""):
                    h["rawi_awal"] = "Anas bin Malik رضي الله عنه"
                changed = True
                stats["applied"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 13 MUSLIM MISMATCH ALIGNMENT SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
