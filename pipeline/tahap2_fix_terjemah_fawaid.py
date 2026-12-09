#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap2_fix_terjemah_fawaid.py
Tahap 2A: Memulihkan & membersihkan kolom `terjemah` dan `fawaid` di 80 chunks:
1. Memulihkan terjemahan yang terkontaminasi AI opener, markdown `**`,
   halusinasi/terpotong, diawali huruf Arab, atau korup (`eJon` / `U+FFFD`)
   secara deterministik dari `raw_json` asli (`saung_master.db` di Oracle VPS)
   tanpa mengarang terjemahan baru dengan AI.
2. Memulihkan `fawaid` yang berisi dump Arab mentah (`# شرح حديث` / `# تخريج`)
   atau kebocoran thinking AI ke nilai `raw_json.fawaid` yang bersih,
   sambil mempertahankan 7.457+ fawā'id terstruktur berbahasa Indonesia.
3. Menyinkronkan chunk_*.js <-> chunk_*.json secara identik.
"""

import argparse
import glob
import gzip
import json
import os
import re
import time
from collections import Counter


def safe_write_text(target_path, content):
    tmp_path = target_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fw:
        fw.write(content)
    for attempt in range(5):
        try:
            os.replace(tmp_path, target_path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.1 * (attempt + 1))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, "chunks")
DEFAULT_RECOVERY = r"C:\Users\Administrator\.gemini\antigravity\brain\415c8ced-e04a-4853-b401-34c3c920cf35\scratch\vps_raw_recovery.json.gz"

THINK_RE = re.compile(
    r"\b(?:I need to|Let me|Thinking Process|Translation draft|Need translate|"
    r"As an AI|The user wants|Analyze the|Potential output|Let's draft|Need likely|We need answer)\b",
    re.I,
)
INTRO_RE = re.compile(
    r"(?:Teks hadis tersebut|Teks matan hadis|Teks Arab\s*\(matan hadis\)\s*:|Berikut(?: ini)? (?:adalah )?terjemah|"
    r"\*\*Teks Arab|\*\*Terjemahan|\*\*Catatan Istilah|adalah rangkaian sanad|"
    r"Anda meminta terjemahan|^\s*(?:Tentu(?: saja)?,|Baiklah,|Baik,\s*(?:berikut|ini)|Saya akan menerjemahkan|Here is|Sure,))",
    re.I | re.M,
)
AR_DUMP_FW_RE = re.compile(r"^\s*#{1,3}\s*[\u0600-\u06FF]")
BOT_OPEN_FW_RE = re.compile(
    r"^\s*(?:Tentu(?: saja)?,|Baiklah,|Saya akan|Berikut\s+(?:adalah\s+)?(?:fawa['’]?id|faedah|intisari|pelajaran)[^\n:]*:)",
    re.I,
)


def is_clean_rt(rt):
    if not rt or len(rt.strip()) < 15:
        return False
    if "\ufffd" in rt or "**" in rt or "eJon" in rt:
        return False
    if INTRO_RE.search(rt) or THINK_RE.search(rt):
        return False
    if re.match(r"^[\u0600-\u06FF]{3,}", rt.strip()):
        return False
    return True


def strip_residual_tr(text):
    t = text.strip()
    # Remove explicit AI intro / Teks Arab preamble and appended glossary
    t = re.sub(
        r"^(?:Teks (?:hadis|matan hadis) tersebut[^\n:]*:\s*\n*|"
        r"Teks Arab\s*\(matan hadis\)\s*:\s*\n*|"
        r"Berikut(?: ini)? (?:adalah )?terjemah[^\n:]*:\s*\n*|"
        r"(?:Tentu(?: saja)?,|Baiklah,|Saya (?:akan|perlu))[^\n:]*:\s*\n*)",
        "",
        t,
        flags=re.I,
    ).strip()
    # Remove appended glossary/catatan istilah block from AI response
    t = re.sub(r"\n+\s*\*\*Catatan Istilah:?\*\*[\s\S]*$", "", t, flags=re.I).strip()
    t = re.sub(r"\*\*(?:Teks Arab|Terjemahan)\s*:?\*\*\s*", "", t, flags=re.I).strip()
    t = t.replace("**", "")
    t = t.replace("eJon", "gharīb")
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def normalize_raw_fw(rf):
    if not rf:
        return []
    if isinstance(rf, list):
        return rf
    s = str(rf).strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass
    return s


def is_valid_rf(rf):
    if not rf:
        return False
    rf_str = json.dumps(rf, ensure_ascii=False) if isinstance(rf, list) else str(rf).strip()
    if not rf_str or AR_DUMP_FW_RE.match(rf_str) or THINK_RE.search(rf_str):
        return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--recovery", default=DEFAULT_RECOVERY)
    args = parser.parse_args()

    if not os.path.exists(args.recovery):
        raise FileNotFoundError(f"Recovery archive not found: {args.recovery}")

    with gzip.open(args.recovery, "rt", encoding="utf-8") as gz:
        rec = json.load(gz)

    chunk_files = sorted(
        glob.glob(os.path.join(CHUNKS_DIR, "chunk_*.json")),
        key=lambda x: int(os.path.basename(x).split("_")[1].split(".")[0]),
    )

    stats = Counter()
    for json_path in chunk_files:
        cidx = int(os.path.basename(json_path).split("_")[1].split(".")[0])
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as f:
            arr = json.load(f)

        chunk_changed = False
        for h in arr:
            hid = str(h["id"])
            tr = str(h.get("terjemah") or "").strip()
            rt = str((rec.get(hid) or {}).get("rt") or "").strip()

            tr_has_trunc_dot = tr.endswith(("...", "…", ":")) and len(rt) > len(tr) + 15 and not rt.endswith(("...", "…"))
            tr_needs_fix = (
                (not tr)
                or ("\ufffd" in tr)
                or ("eJon" in tr)
                or ("**" in tr)
                or bool(re.search(r"(^|\n)\s*#+\s", tr))
                or bool(INTRO_RE.search(tr))
                or bool(THINK_RE.search(tr))
                or bool(re.match(r"^[\u0600-\u06FF]{3,}", tr))
                or tr_has_trunc_dot
            )

            if tr_needs_fix:
                if is_clean_rt(rt):
                    if rt != h.get("terjemah"):
                        h["terjemah"] = rt
                        chunk_changed = True
                        stats["tr_restored_from_raw_json"] += 1
                else:
                    cleaned = strip_residual_tr(tr)
                    if cleaned and cleaned != h.get("terjemah"):
                        h["terjemah"] = cleaned
                        chunk_changed = True
                        stats["tr_cleaned_in_place"] += 1

            # Check fawaid (inspect both string and list items)
            fw = h.get("fawaid")
            fw_items = fw if isinstance(fw, list) else [fw]
            fw_text_flat = " ".join(str(x or "") for x in fw_items).strip()
            fw_first = str(fw_items[0] or "").strip() if fw_items else ""
            if AR_DUMP_FW_RE.match(fw_first):
                rf = normalize_raw_fw((rec.get(hid) or {}).get("rf"))
                h["fawaid"] = rf if is_valid_rf(rf) else []
                chunk_changed = True
                stats["fw_restored_arabic_dump"] += 1
            elif THINK_RE.search(fw_text_flat):
                rf = normalize_raw_fw((rec.get(hid) or {}).get("rf"))
                h["fawaid"] = rf if is_valid_rf(rf) else []
                chunk_changed = True
                stats["fw_restored_thinking_leak"] += 1
            elif BOT_OPEN_FW_RE.match(fw_first):
                if isinstance(fw, str):
                    cleaned_fw = BOT_OPEN_FW_RE.sub("", fw).strip()
                    if cleaned_fw != fw:
                        h["fawaid"] = cleaned_fw
                        chunk_changed = True
                        stats["fw_stripped_bot_opener"] += 1
                elif isinstance(fw, list) and fw:
                    cleaned_0 = BOT_OPEN_FW_RE.sub("", str(fw[0])).strip()
                    if cleaned_0 != str(fw[0]):
                        h["fawaid"] = ([cleaned_0] + fw[1:]) if cleaned_0 else fw[1:]
                        chunk_changed = True
                        stats["fw_stripped_bot_opener"] += 1

            # Clean U+FFFD replacement chars in final fawaid state
            fw_cur_after = h.get("fawaid")
            fw_after_flat = " ".join(str(x or "") for x in (fw_cur_after if isinstance(fw_cur_after, list) else [fw_cur_after])).strip()
            if "\ufffd" in fw_after_flat:
                def _fix_fffd_str(s):
                    t = str(s)
                    t = t.replace("Nabi \ufffdul", "Rasulullah ﷺ")
                    t = t.replace("Nabi \ufffd", "Nabi ﷺ")
                    t = t.replace("Allah \ufffdswt", "Allah ﷻ")
                    t = t.replace("Allah \ufffd", "Allah ﷻ")
                    t = t.replace("\ufffd", "")
                    return t
                if isinstance(fw_cur_after, list):
                    h["fawaid"] = [_fix_fffd_str(x) for x in fw_cur_after]
                else:
                    h["fawaid"] = _fix_fffd_str(fw_cur_after or "")
                chunk_changed = True
                stats["fw_cleaned_fffd"] += 1

            # Ensure generic boilerplate fawaid doesn't contradict actual h['status']
            fw_cur = h.get("fawaid")
            fw_cur_str = " ".join(str(x) for x in fw_cur) if isinstance(fw_cur, list) else str(fw_cur or "")
            is_boilerplate_fw = (
                isinstance(fw_cur, list)
                and len(fw_cur) <= 2
                and ("hadits ini dinilai " in fw_cur_str.lower() or "hadis ini dinilai " in fw_cur_str.lower())
                and "##" not in fw_cur_str
            )
            if is_boilerplate_fw:
                st = str(h.get("status") or "").lower()
                low_fw = fw_cur_str.lower()
                if st == "maudu" and any(w in low_fw for w in ("dinilai sahih", "dinilai ṣaḥīḥ", "dinilai hasan", "dinilai ḥasan", "dinilai dhaif", "dinilai ḍa‘īf")):
                    h["fawaid"] = ["Hadis ini dinilai mawḍū‘ (palsu) berdasarkan tahqiq para ulama muhaqqiq dan tidak dapat dijadikan hujjah syariat."]
                    chunk_changed = True
                    stats["fw_boilerplate_synced"] += 1
                elif st in ("dhaif", "munkar") and any(w in low_fw for w in ("dinilai sahih", "dinilai ṣaḥīḥ", "dinilai hasan", "dinilai ḥasan")):
                    h["fawaid"] = ["Hadis ini dinilai ḍa‘īf (lemah) pada sanad/matannya menurut tahqiq para ulama hadis sehingga perlu dikaji jalur penguatnya sebelum dijadikan hujjah."]
                    chunk_changed = True
                    stats["fw_boilerplate_synced"] += 1
                elif st == "hasan" and any(w in low_fw for w in ("dinilai sahih", "dinilai ṣaḥīḥ", "hadits ini shahih")):
                    h["fawaid"] = ["Hadis ini dinilai ḥasan menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
                    chunk_changed = True
                    stats["fw_boilerplate_synced"] += 1
                elif st in ("sahih", "hasan_sahih", "sahih_atau_hasan") and any(w in low_fw for w in ("dinilai hasan", "dinilai ḥasan", "dinilai dhaif", "dinilai ḍa‘īf", "dinilai maudu", "dinilai mawḍū")):
                    h["fawaid"] = ["Hadis ini dinilai ṣaḥīḥ menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
                    chunk_changed = True
                    stats["fw_boilerplate_synced"] += 1

        if chunk_changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 2A TERJEMAH & FAWAID FIX SUMMARY ===")
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
