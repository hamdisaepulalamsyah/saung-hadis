#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap10_normalize_rawi_stubs_and_polish.py
Tahap 10:
1. Menormalkan 90 entri `rawi_bios.json` (dari `harf_nouns_batch_c10`) yang belum
   memiliki field standar `nama`, `generasi`, `penilaian`, `peran`, dan `wafat`,
   serta menyinkronkan `rawi_bios.js`.
2. Merapikan 2 sisa `fawaid` terpotong di ujung (ID 2588 & ID 4732).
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


def main():
    stats = Counter()

    # 1. Normalize 90 rawi_bios entries missing 'nama'
    rb_json_path = os.path.join(ROOT, "rawi_bios.json")
    rb_js_path = os.path.join(ROOT, "rawi_bios.js")
    with open(rb_json_path, "r", encoding="utf-8") as f:
        rb = json.load(f)

    rb_changed = False
    for k, v in rb.items():
        if not isinstance(v, dict):
            continue
        if not str(v.get("nama") or "").strip() and str(v.get("name") or "").strip():
            v["nama"] = str(v["name"]).strip()
            if not str(v.get("generasi") or "").strip():
                v["generasi"] = str(v.get("tabaqa") or "Perawi Kutubus Sittah").strip()
            if not str(v.get("penilaian") or "").strip():
                v["penilaian"] = str(v.get("jarh") or "").strip()
            if not str(v.get("wafat") or "").strip():
                m_w = re.search(r"Wafat:\s*([^|]+)", str(v.get("bio") or ""))
                if m_w:
                    v["wafat"] = m_w.group(1).strip()
            if not str(v.get("peran") or "").strip():
                ar_nm = str(v.get("arabic") or "").strip()
                v["peran"] = f"Perawi hadis dalam korpus rijal ({ar_nm})." if ar_nm else "Perawi hadis dalam korpus rijal."
            rb_changed = True
            stats["rawi_bios_normalized"] += 1

    if rb_changed:
        rb_str = json.dumps(rb, ensure_ascii=False)
        safe_write_text(rb_json_path, rb_str)
        safe_write_text(
            rb_js_path,
            f"const RAWI_BIOS = {rb_str};\nif (typeof window !== 'undefined') window.RAWI_BIOS = RAWI_BIOS;\nif (typeof module !== 'undefined') module.exports = RAWI_BIOS;\n",
        )

    # 2. Polish trailing incomplete sentence/heading on ID 2588 & ID 4732
    for cidx in (5, 9):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)

        chunk_changed = False
        for h in arr:
            if h["id"] == 2588 and isinstance(h.get("fawaid"), str) and h["fawaid"].rstrip().endswith("Dalilnya adalah hadis:"):
                h["fawaid"] = h["fawaid"].rstrip()[:-len("Dalilnya adalah hadis:")].rstrip()
                chunk_changed = True
                stats["fawaid_2588_cleaned"] += 1
            elif h["id"] == 4732 and isinstance(h.get("fawaid"), str) and "### 3. Tempat Sunnah Memakai Cincin" in h["fawaid"]:
                idx = h["fawaid"].rfind("### 3. Tempat Sunnah Memakai Cincin")
                h["fawaid"] = h["fawaid"][:idx].rstrip()
                chunk_changed = True
                stats["fawaid_4732_cleaned"] += 1

        if chunk_changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 10 POLISH SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
