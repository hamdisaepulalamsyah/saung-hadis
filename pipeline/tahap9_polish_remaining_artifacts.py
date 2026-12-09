#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap9_polish_remaining_artifacts.py
Tahap 9 (Pembersihan Artefak Tersisa):
1. Mengganti 5 `fawaid` yang diawali kebocoran thinking AI ("Hmm, ...") dengan `build_fawaid_bp`.
2. Mengganti 7 `fawaid` yang berisi string literal "None" dengan `build_fawaid_bp`.
3. Merapikan `fawaid` yang terpotong di akhir (`:` / `,` / `-`).
4. Membersihkan akhiran `\n\n---` pada 4 `terjemah` (ID 281, 368, 956, 3522).
5. Menormalkan `ulama[].s` `'tsiqah'` -> `'sahih'` pada ID 26.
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

HMM_LEAK_RE = re.compile(
    r"(^\s*hmm[,\s]|permintaan ekstraksi|format yang sudah ditentukan|format spesifik)",
    re.I,
)
BAD_NONE_RE = re.compile(r"^\s*(None|null|undefined|NaN)\s*$")


def clean_truncated_fawaid(txt):
    s = txt.rstrip()
    if s.endswith(":"):
        lines = s.splitlines()
        if len(lines) > 1:
            trimmed = "\n".join(lines[:-1]).rstrip()
            if len(trimmed) >= 40:
                return trimmed
    if s.endswith(","):
        return s[:-1].rstrip() + "."
    if s.endswith("-"):
        lines = s.splitlines()
        if len(lines) > 1 and lines[-1].strip() == "-":
            return "\n".join(lines[:-1]).rstrip()
        return s[:-1].rstrip() + "."
    return txt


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

            # 1 & 2. Fix fawaid Hmm leaks & literal 'None'
            fw = h.get("fawaid")
            is_list = isinstance(fw, list)
            fw_s = "\n".join(str(x) for x in fw) if is_list else str(fw or "")

            if HMM_LEAK_RE.search(fw_s):
                h["fawaid"] = build_fawaid_bp(h, s0)
                changed = True
                stats["fixed_hmm_leak"] += 1
            elif BAD_NONE_RE.match(fw_s):
                h["fawaid"] = build_fawaid_bp(h, s0)
                changed = True
                stats["fixed_literal_none"] += 1
            elif fw_s.strip().endswith((":", ",", "-")) and len(fw_s.strip()) > 20:
                cleaned = clean_truncated_fawaid(fw_s)
                if cleaned != fw_s:
                    h["fawaid"] = [cleaned] if is_list else cleaned
                    changed = True
                    stats["cleaned_truncated_fawaid"] += 1

            # 3. Strip trailing --- on terjemah
            tj = str(h.get("terjemah") or "")
            if tj.rstrip().endswith("---"):
                h["terjemah"] = re.sub(r"\s*---+\s*$", "", tj).rstrip()
                changed = True
                stats["stripped_tj_dashes"] += 1

            # 4. Normalize ulama[].s == 'tsiqah' -> 'sahih'
            for u in (h.get("ulama") or []):
                if isinstance(u, dict) and str(u.get("s") or "").lower() == "tsiqah":
                    u["s"] = "sahih"
                    changed = True
                    stats["normalized_ulama_tsiqah"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 9 POLISH SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
