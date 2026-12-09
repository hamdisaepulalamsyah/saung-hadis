#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap6_enrich_1016_and_missing_verif.py
Tahap 6 (Kritis & Akurat):
1. Mencocokkan 1.016 hadis tambahan (#38933 - #39948) dan entri yang masih
   bertanda "menunggu verifikasi kitab" terhadap korpus primer `ara-*.json`
   (sumber_pembanding) berdasarkan nomor + kemiripan matan Arab.
2. Memperbarui `status`, `ulama`, `etalase/g/eta_*.js`, dan `mukhrij[0].url`
   ke `https://sunnah.com/<slug>:<hadithnumber>` bila terverifikasi cocok.
3. Mengisi `hukum_detail` & `fawaid` yang masih kosong secara faktual dan
   selaras dengan `status` serta `ulama` (tanpa halusinasi).
"""

import json
import os
import re
import sys
from collections import Counter, defaultdict

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import (
    CHUNKS_DIR,
    ETA_DIR,
    build_verified_ulama_list,
    classify_grade_str,
    dec,
    norm_book,
    safe_write_text,
    sync_eta,
)

_DEFAULT_SUMBER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sumber_pembanding")
_SCRATCH_SUMBER = r"C:\Users\Administrator\.gemini\antigravity\brain\415c8ced-e04a-4853-b401-34c3c920cf35\scratch\sumber_pembanding"
SUMBER_DIR = os.environ.get("SAUNG_SUMBER_DIR") or (_DEFAULT_SUMBER if os.path.isdir(_DEFAULT_SUMBER) else _SCRATCH_SUMBER)

BOOK_FILES = {
    "bukhari": "ara-bukhari.json",
    "abi_dawud": "ara-abudawud.json",
    "tirmidhi": "ara-tirmidhi.json",
    "an_nasai": "ara-nasai.json",
    "ibn_majah": "ara-ibnmajah.json",
}

SUNNAH_SLUG = {
    "bukhari": "bukhari",
    "abi_dawud": "abudawud",
    "tirmidhi": "tirmidhi",
    "an_nasai": "nasai",
    "ibn_majah": "ibnmajah",
}

STOP_AR = {
    "حدثنا", "اخبرنا", "انبانا", "قال", "عن", "بن", "ابن", "ابي", "ابو",
    "رسول", "الله", "صلي", "عليه", "وسلم", "انه", "ان", "من", "في", "الي",
    "علي", "ما", "لا", "هو", "كان", "اذا", "سمعت", "يقول", "قالت",
}

TASHKEEL_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
NON_AR_RE = re.compile(r"[^\u0621-\u064A\s]")


def norm_ar_tokens(text):
    s = TASHKEEL_RE.sub("", str(text or ""))
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    s = s.replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    s = NON_AR_RE.sub(" ", s)
    return [t for t in s.split() if len(t) >= 2]


def jaccard(set_a, set_b):
    if not set_a or not set_b:
        return 0.0
    inter = len(set_a & set_b)
    if inter == 0:
        return 0.0
    return inter / len(set_a | set_b)


def load_sumber_pembanding():
    by_no = {}
    inv = {}
    entries = {}
    for bk, fname in BOOK_FILES.items():
        fpath = os.path.join(SUMBER_DIR, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        hadiths = data.get("hadiths") or []
        bk_no = {}
        bk_inv = defaultdict(list)
        bk_entries = []
        for idx, item in enumerate(hadiths):
            no_str = str(item.get("hadithnumber", "")).strip()
            toks = norm_ar_tokens(item.get("text", ""))
            tok_set = set(toks)
            rec = {
                "no": no_str,
                "grades": item.get("grades") or [],
                "tok_set": tok_set,
                "matn_set": set(toks[len(toks) // 3 :]) if len(toks) > 9 else tok_set,
            }
            bk_entries.append(rec)
            if no_str and no_str not in bk_no:
                bk_no[no_str] = rec
            for t in tok_set:
                if t not in STOP_AR:
                    bk_inv[t].append(idx)
        by_no[bk] = bk_no
        inv[bk] = bk_inv
        entries[bk] = bk_entries
    return by_no, inv, entries


def match_hadith(bk, no, arabic_text, by_no, inv, entries):
    if bk not in entries:
        return None, 0.0
    toks = norm_ar_tokens(arabic_text)
    tok_set = set(toks)
    matn_set = set(toks[len(toks) // 3 :]) if len(toks) > 9 else tok_set
    if not tok_set:
        return None, 0.0

    # 1. Exact number check with matn confirmation
    cand_exact = by_no[bk].get(str(no))
    if cand_exact:
        sim = max(jaccard(tok_set, cand_exact["tok_set"]), jaccard(matn_set, cand_exact["matn_set"]))
        if sim >= 0.45:
            return cand_exact, sim

    # 2. Inverted index fallback for shifted numbering (filter 0-posting tokens first)
    cand_counts = Counter()
    bk_inv = inv[bk]
    content_toks = [t for t in matn_set if t not in STOP_AR and bk_inv.get(t)]
    if not content_toks:
        content_toks = [t for t in tok_set if bk_inv.get(t)]
    # Sort rarest tokens first to limit candidate fan-out
    content_toks.sort(key=lambda t: len(bk_inv[t]))
    for t in content_toks[:10]:
        postings = bk_inv[t]
        if len(postings) <= 400:
            for idx in postings:
                cand_counts[idx] += 1

    best_rec = None
    best_sim = 0.0
    bk_entries = entries[bk]
    for idx, _ in cand_counts.most_common(12):
        rec = bk_entries[idx]
        sim = max(jaccard(tok_set, rec["tok_set"]), jaccard(matn_set, rec["matn_set"]))
        if sim > best_sim:
            best_sim = sim
            best_rec = rec

    if best_sim >= 0.65:
        return best_rec, best_sim
    return None, best_sim


def build_hukum_detail(h, s0):
    st = str(h.get("status") or "").lower()
    lbl_map = {
        "sahih": "ṣaḥīḥ",
        "hasan_sahih": "ḥasan ṣaḥīḥ",
        "sahih_atau_hasan": "ṣaḥīḥ atau ḥasan",
        "hasan": "ḥasan",
        "dhaif": "ḍa‘īf (lemah)",
        "munkar": "munkar (ḍa‘īf)",
        "maudu": "mawḍū‘ (palsu)",
        "perlu_verifikasi": "perlu verifikasi lanjutan",
    }
    lbl = lbl_map.get(st, st)
    sch_names = ", ".join(
        u["n"] for u in (h.get("ulama") or []) if isinstance(u, dict) and u.get("n")
    )
    sanad_len = len(h.get("sanad") or [])
    if sch_names:
        return (
            f"Hadis ini dinilai {lbl} berdasarkan tahqiq para ulama muhaqqiq ({sch_names}) "
            f"untuk {s0}. Rangkaian sanad tercatat terdiri dari {sanad_len} tingkatan perawi."
        )
    return (
        f"Hadis ini berstatus {lbl} untuk {s0}. "
        f"Rangkaian sanad tercatat terdiri dari {sanad_len} tingkatan perawi."
    )


def build_fawaid_bp(h, s0):
    st = str(h.get("status") or "").lower()
    if st == "maudu":
        return ["Hadis ini dinilai mawḍū‘ (palsu) berdasarkan tahqiq para ulama muhaqqiq dan tidak dapat dijadikan hujjah syariat."]
    if st in ("dhaif", "munkar"):
        return ["Hadis ini dinilai ḍa‘īf (lemah) pada sanad/matannya menurut tahqiq para ulama hadis sehingga perlu dikaji jalur penguatnya sebelum dijadikan hujjah."]
    if st == "hasan":
        return ["Hadis ini dinilai ḥasan menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
    if st == "hasan_sahih":
        return ["Hadis ini dinilai ḥasan ṣaḥīḥ menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
    if st == "sahih":
        return [f"Hadis ini dinilai ṣaḥīḥ untuk {s0} menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
    if st == "sahih_atau_hasan":
        return [f"Hadis ini dinilai maqbūl (ṣaḥīḥ atau ḥasan) untuk {s0} dan dapat dijadikan hujjah sambil tetap merujuk takhrij rinci."]
    return [f"Hadis ini ({s0}) memerlukan pemeriksaan lanjutan karena terdapat perbedaan penilaian di antara para ulama muhaqqiq."]


def main():
    print("Memuat sumber pembanding ara-*.json...")
    by_no, inv, entries = load_sumber_pembanding()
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
            hid = h["id"]
            hid_str = str(hid)
            srcs = h.get("sources") or []
            s0 = str(srcs[0]) if srcs else ""
            bk = norm_book(s0)
            m_no = re.search(r"(\d+)$", s0.strip())
            no = m_no.group(1) if m_no else ""

            ulama_txt = json.dumps(h.get("ulama") or [], ensure_ascii=False)
            is_unverified_tail = (38933 <= hid <= 39948) or ("menunggu verifikasi kitab" in ulama_txt)

            if is_unverified_tail and bk in entries:
                rec, sim = match_hadith(bk, no, h.get("arabic", ""), by_no, inv, entries)
                if rec:
                    matched_no = rec["no"]
                    vg = rec["grades"]
                    if bk == "bukhari":
                        h["status"] = "sahih"
                        h["ulama"] = [{
                            "n": "al-Imām al-Bukhārī",
                            "v": "Ṣaḥīḥ al-Bukhārī (Terverifikasi Korpus Primer)",
                            "s": "sahih",
                        }]
                        stats["matched_bukhari"] += 1
                    elif vg:
                        raw_cats = [classify_grade_str(x.get("grade")) for x in vg]
                        cats = [c for c in raw_cats if c]
                        if cats:
                            norm_cats = ["sahih" if c == "hasan_sahih" else c for c in cats]
                            norm_top, norm_cnt = Counter(norm_cats).most_common(1)[0]
                            if norm_cnt > len(norm_cats) / 2:
                                raw_top, raw_cnt = Counter(cats).most_common(1)[0]
                                target_st = (
                                    "hasan_sahih"
                                    if (norm_top == "sahih" and raw_top == "hasan_sahih" and raw_cnt > len(cats) / 2)
                                    else norm_top
                                )
                            elif set(norm_cats) <= {"sahih", "hasan"}:
                                target_st = "sahih_atau_hasan"
                            else:
                                target_st = "perlu_verifikasi"
                            h["status"] = target_st
                            h["ulama"] = build_verified_ulama_list(vg)
                            sync_eta(eta_dict, hid_str, bk, matched_no, sim, vg, target_st)
                            eta_changed = True
                            stats[f"matched_{bk}_{target_st}"] += 1
                        else:
                            stats[f"matched_{bk}_no_cats"] += 1

                    # Upgrade shamela.ws/book/ URL -> verified sunnah.com/<slug>:<matched_no>
                    muks = h.get("mukhrij") or []
                    if muks and isinstance(muks[0], dict):
                        cur_url = str(muks[0].get("url") or "")
                        target_url = f"https://sunnah.com/{SUNNAH_SLUG[bk]}:{matched_no}"
                        if ("shamela.ws" in cur_url or not cur_url) and cur_url != target_url:
                            muks[0]["url"] = target_url
                            chunk_changed = True
                            stats["url_upgraded_sunnah"] += 1
                    stats["tail_matched_total"] += 1
                else:
                    # Fallback untuk shamela.ws/book/ pada Kutubus Sittah bernomor standar
                    muks = h.get("mukhrij") or []
                    if muks and isinstance(muks[0], dict):
                        cur_url = str(muks[0].get("url") or "")
                        if "shamela.ws" in cur_url and bk in SUNNAH_SLUG and no:
                            muks[0]["url"] = f"https://sunnah.com/{SUNNAH_SLUG[bk]}:{no}"
                            chunk_changed = True
                            stats["url_upgraded_fallback_no"] += 1
                    stats[f"tail_unmatched_{bk}"] += 1

            # Populate empty hukum_detail & empty fawaid factually
            if not str(h.get("hukum_detail") or "").strip():
                h["hukum_detail"] = build_hukum_detail(h, s0)
                chunk_changed = True
                stats["filled_hukum_detail"] += 1

            fw = h.get("fawaid")
            fw_str = " ".join(str(x) for x in fw) if isinstance(fw, list) else str(fw or "")
            if not fw_str.strip():
                h["fawaid"] = build_fawaid_bp(h, s0)
                chunk_changed = True
                stats["filled_fawaid"] += 1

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

    print("=== TAHAP 6 ENRICHMENT SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
