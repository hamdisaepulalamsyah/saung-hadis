#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap5_reconcile_majority_verif.py
Tahap 5 (Kritis & Akurat):
Menyelaraskan 1.229 hadis non-Shahihayn pada `verification_*.js` (`sim >= 0.70`)
yang mayoritas mutlak (> 50% penilai muhaqqiq) berbeda dengan `status` di chunk,
beserta `ulama`, `etalase/g/eta_*.js`, `hukum_detail`, dan `fawaid` boilerplate.
"""

import json
import os
import re
import sys
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import (
    CHUNKS_DIR,
    ETA_DIR,
    build_verified_ulama_list,
    classify_grade_str,
    dec,
    load_verif_all,
    norm_book,
    safe_write_text,
    sync_eta,
    sync_hukum_detail_and_fawaid,
)


def main():
    vmap = load_verif_all()
    stats = Counter()

    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        eta_path = os.path.join(ETA_DIR, f"eta_{cidx}.js")

        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)
        with open(eta_path, "r", encoding="utf-8") as fe:
            eta_txt = fe.read()
        m_eta = re.search(r"HADIS_ETA\[" + str(cidx) + r"\]\s*=\s*", eta_txt)
        if not m_eta:
            raise ValueError(f"Header HADIS_ETA[{cidx}] tidak ditemukan di {eta_path}")
        eta_header = eta_txt[:m_eta.end()]
        eta_dict, end_pos = dec.raw_decode(eta_txt[m_eta.end():].lstrip())
        eta_tail = eta_txt[m_eta.end() + (len(eta_txt[m_eta.end():]) - len(eta_txt[m_eta.end():].lstrip())) + end_pos:]

        chunk_changed = False
        eta_changed = False

        for h in arr:
            hid_str = str(h["id"])
            srcs = h.get("sources") or []
            s0 = str(srcs[0]) if srcs else ""
            bk = norm_book(s0)
            if bk in ("bukhari", "muslim", None):
                continue

            m_no = re.search(r"(\d+)$", s0.strip())
            no = m_no.group(1) if m_no else ""
            cur_st = str(h.get("status") or "").lower()

            v = vmap.get(bk, {}).get(no)
            if not v or v.get("sim", 0) < 0.70 or not v.get("g"):
                continue

            vg = v["g"]
            raw_cats = [classify_grade_str(x.get("grade")) for x in vg]
            cats = [c for c in raw_cats if c]
            if not cats:
                continue

            norm_cats = ["sahih" if c == "hasan_sahih" else c for c in cats]
            norm_top, norm_cnt = Counter(norm_cats).most_common(1)[0]
            if norm_cnt <= len(norm_cats) / 2:
                continue

            # Pertahankan label spesifik 'hasan_sahih' bila mayoritas eksplisitnya hasan_sahih
            raw_top, raw_cnt = Counter(cats).most_common(1)[0]
            target_st = "hasan_sahih" if (norm_top == "sahih" and raw_top == "hasan_sahih" and raw_cnt > len(cats) / 2) else norm_top

            norm_cur = "sahih" if cur_st == "hasan_sahih" else ("dhaif" if cur_st == "munkar" else cur_st)
            if norm_top == norm_cur:
                continue

            h["status"] = target_st
            h["ulama"] = build_verified_ulama_list(vg)
            sync_eta(eta_dict, hid_str, bk, no, v["sim"], vg, target_st)
            sync_hukum_detail_and_fawaid(h, s0, stats)

            chunk_changed = True
            eta_changed = True
            stats[f"maj_{cur_st}_to_{target_st}"] += 1
            stats["total_reconciled"] += 1

        if chunk_changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1
        if eta_changed:
            safe_write_text(eta_path, f"{eta_header}{json.dumps(eta_dict, ensure_ascii=False)}{eta_tail}")
            stats["eta_updated"] += 1

    print("=== TAHAP 5 MAJORITY GRADE RECONCILIATION SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
