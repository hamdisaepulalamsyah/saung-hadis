#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap12_apply_muslim_translations.py
Tahap 12:
Memvalidasi dan menerapkan 1.144 terjemahan Sahih Muslim (chunk_32..39)
yang diterjemahkan sesuai kaidah nahwu, shorof, i'rab, dan shighat tahammul.
"""

import glob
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


def load_all_translations():
    merged = {}
    for fpath in sorted(glob.glob(os.path.join(BATCH_DIR, "out_*.json"))):
        with open(fpath, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k, v in d.items():
            hid = int(k)
            txt = str(v or "").strip()
            if not txt:
                raise ValueError(f"Terjemahan kosong untuk ID {hid} di {fpath}")
            if AR_RE.search(txt):
                raise ValueError(f"Masih ada huruf Arab di terjemahan ID {hid}: {txt[:80]}")
            if BAD_META_RE.search(txt):
                raise ValueError(f"Terdeteksi meta-teks tidak valid pada ID {hid}: {txt[:80]}")
            merged[hid] = txt
    return merged


def main():
    tl_map = load_all_translations()
    print(f"Total terjemahan Muslim tervalidasi: {len(tl_map)}")
    stats = Counter()

    for cidx in range(32, 40):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)

        changed = False
        for h in arr:
            hid = h["id"]
            if hid in tl_map:
                h["terjemah"] = tl_map[hid]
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

    print("=== TAHAP 12 MUSLIM TRANSLATION APPLY SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
