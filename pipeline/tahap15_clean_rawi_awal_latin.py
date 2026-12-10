#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap15_clean_rawi_awal_latin.py
Tahap 15:
1. Menyelaraskan `rawi_awal` ID 38 (`Tirmidzi No. 13`) menjadi `'‘Abdullāh ibn Salām رضي الله عنه'`.
2. Memperbaiki `rawi_awal` ID 17 (`Bukhari No. 17`), ID 27179 & ID 31145 (`Nbیshh` -> `Nubaisyah al-Hudzali رضي الله عنه`).
3. Mengubah seluruh 926 `rawi_awal` yang masih bertuliskan huruf Arab (di chunk_77..79)
   ke bentuk Latin yang bersih menggunakan `sanad[1].name_translit` (bila valid Latin)
   atau transliterasi langsung dari nama Arabnya.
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

HON_RE = re.compile(r"(رضي الله عنه(ما|م|ا)?|عليه السلام|صلى الله عليه وسلم|ﷺ)")
AR_RE = re.compile(r"[\u0600-\u06FF]")
TASH_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")

AR_LAT_MAP = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "ā", "ٱ": "a",
    "ب": "b", "ت": "t", "ث": "ts", "ج": "j", "ح": "ḥ",
    "خ": "kh", "د": "d", "ذ": "dz", "ر": "r", "ز": "z",
    "س": "s", "ش": "sy", "ص": "ṣ", "ض": "ḍ", "ط": "ṭ",
    "ظ": "ẓ", "ع": "‘", "غ": "gh", "ف": "f", "ق": "q",
    "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h",
    "ة": "h", "و": "w", "ي": "y", "ى": "ā", "ء": "’",
    "ؤ": "’", "ئ": "’", "ی": "y",
}

COMMON_WORDS = {
    "بن": "ibn", "ابو": "Abū", "أبو": "Abū", "ابي": "Abī", "أبي": "Abī",
    "ابن": "Ibn", "عبد": "‘Abd", "الله": "Allāh", "الرحمن": "ar-Raḥmān",
    "محمد": "Muḥammad", "احمد": "Aḥmad", "علي": "‘Alī", "عمر": "‘Umar",
    "عمرو": "‘Amr", "عثمان": "‘Utsmān", "عائشة": "‘Āisyah", "سعيد": "Sa‘īd",
    "ابراهيم": "Ibrāhīm", "إبراهيم": "Ibrāhīm", "اسماعيل": "Ismā‘īl", "إسماعيل": "Ismā‘īl",
    "عروة": "‘Urwah", "نافع": "Nāfi‘", "هشام": "Hisyām", "سفيان": "Sufyān",
    "مالك": "Mālik", "شعبة": "Syu‘bah", "انس": "Anas", "أنس": "Anas",
    "جابر": "Jābir", "هريرة": "Hurairah", "زید": "Zaid", "زيد": "Zaid",
}


def translit_ar_name(ar_txt):
    s = TASH_RE.sub("", HON_RE.sub("", str(ar_txt or ""))).strip()
    words = s.split()
    out = []
    for w in words:
        if w in COMMON_WORDS:
            out.append(COMMON_WORDS[w])
            continue
        pref = ""
        core = w
        if core.startswith("ال") and len(core) > 3:
            pref = "al-"
            core = core[2:]
        tr = "".join(AR_LAT_MAP.get(ch, ch) for ch in core)
        if tr:
            tr = tr[0].upper() + tr[1:] if not pref else pref + tr[0].upper() + tr[1:]
            out.append(tr)
    return " ".join(out).strip()


def safe_read_json(path):
    for _ in range(3):
        try:
            with open(path, "rb") as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception:
            pass
    with open(path, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def main():
    stats = Counter()
    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        arr = safe_read_json(json_path)

        changed = False
        for h in arr:
            hid = h["id"]
            ra = str(h.get("rawi_awal") or "").strip()

            if hid == 38:
                h["rawi_awal"] = "‘Abdullāh ibn Salām رضي الله عنه"
                changed = True
                stats["fixed_id_38"] += 1
                continue
            if hid == 17:
                h["rawi_awal"] = "‘Ubādah ibn aṣ-Ṣāmit رضي الله عنه"
                changed = True
                stats["fixed_id_17"] += 1
                continue
            if hid in (27179, 31145):
                h["rawi_awal"] = "Nubaisyah al-Hudzali رضي الله عنه"
                for sn in (h.get("sanad") or []):
                    if "Nb" in str(sn.get("name_translit") or "") and AR_RE.search(str(sn.get("name_translit") or "")):
                        sn["name_translit"] = "Nubaisyah al-Hudzali"
                changed = True
                stats["fixed_nubaisyah"] += 1
                continue

            ra_clean = HON_RE.sub("", ra).strip()
            if AR_RE.search(ra_clean):
                sanad = h.get("sanad") or []
                cand = ""
                if len(sanad) >= 2:
                    nt = str(sanad[1].get("name_translit") or "").strip()
                    if nt and not AR_RE.search(nt) and "rasul" not in nt.lower() and "nabi" not in nt.lower():
                        # Avoid broken consonant-only transliterations like 'Almnkdr'
                        if not re.search(r"[A-Za-z]{6,}", nt) or re.search(r"[aeiouāīū]", nt, re.I):
                            cand = nt
                if not cand:
                    cand = translit_ar_name(ra_clean)
                if cand:
                    h["rawi_awal"] = cand
                    changed = True
                    stats["translit_rawi_awal"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 15 RAWI_AWAL CLEANUP SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
