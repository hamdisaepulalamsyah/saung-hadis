#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap4_reconcile_critical_grades.py
Tahap 4 (Kritis):
1. Menyelaraskan ~2.284 hadis non-Shahihain yang statusnya bertentangan secara mutlak
   dengan konsensus ulama pada `verification_*.js` (`sim >= 0.70`), termasuk:
   - 321 hadis berstatus `hasan` padahal seluruh muhaqqiq menilai `dhaif` (mis. Tirmidzi No. 10)
   - 1.687 hadis berstatus `hasan` padahal seluruh muhaqqiq menilai `sahih` (mis. Nasai No. 1, Tirmidzi No. 7)
   - 266 hadis berstatus `sahih` padahal seluruh muhaqqiq menilai `hasan`
   - 10 kasus `maudu`/`munkar`/`dhaif` lainnya
2. Menuntaskan 76 konflik internal `status` vs `ulama` (mis. ID 800, ID 11977).
3. Membersihkan seluruh kontradiksi `hukum_detail` & `fawaid` boilerplate vs `status`.
4. Menyinkronkan `etalase/g/eta_*.js` dan `chunks/chunk_*.js` <-> `chunk_*.json` secara atomik.
"""

import glob
import json
import os
import re
import time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, "chunks")
ETA_DIR = os.path.join(ROOT, "etalase", "g")
dec = json.JSONDecoder()

BOOK_LABELS = {
    "bukhari": "Ṣaḥīḥ al-Bukhārī",
    "muslim": "Ṣaḥīḥ Muslim",
    "tirmidhi": "Jāmi‘ at-Tirmidhī",
    "abi_dawud": "Sunan Abī Dāwud",
    "an_nasai": "Sunan an-Nasā’ī",
    "ibn_majah": "Sunan Ibn Mājah",
    "malik": "Muwaṭṭa’ Mālik",
}

SCHOLAR_NORM = {
    "al-albani": "Al-Imām al-Albānī",
    "al-imām al-albānī": "Al-Imām al-Albānī",
    "imam al-albani": "Al-Imām al-Albānī",
    "albani": "Al-Imām al-Albānī",
    "zubair ali zai": "Syaikh Zubair ‘Alī Zai",
    "shuaib al arnaut": "Syaikh Syu‘aib al-Arna’ūṭ",
    "abu ghuddah": "Syaikh ‘Abd al-Fattāḥ Abū Ghuddah",
    "ahmad muhammad shakir": "Syaikh Aḥmad Muḥammad Syākir",
    "bashar awad maarouf": "Dr. Basysyār ‘Awwād Ma‘rūf",
    "muhammad fouad abd al-baqi": "Muḥammad Fu’ād ‘Abd al-Bāqī",
    "muhammad muhyi al-din abdul hamid": "Muḥammad Muḥyī ad-Dīn ‘Abd al-Ḥamīd",
    "salim al-hilali": "Syaikh Salīm al-Hilālī",
}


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


def norm_scholar(name):
    n = str(name or "").strip()
    return SCHOLAR_NORM.get(n.lower(), n)


def norm_book(s0):
    low = str(s0 or "").lower()
    if "bukhari" in low: return "bukhari"
    if "muslim" in low: return "muslim"
    if "tirmid" in low: return "tirmidhi"
    if "dawud" in low: return "abi_dawud"
    if "nasai" in low: return "an_nasai"
    if "majah" in low: return "ibn_majah"
    if "malik" in low: return "malik"
    return None


def classify_grade_str(gstr):
    gl = str(gstr or "").lower()
    if any(w in gl for w in ("mawdu", "maudu", "fabricated", "palsu", "batil")):
        return "maudu"
    if any(w in gl for w in ("daif", "da'if", "dhaif", "dha'if", "munkar", "shadh", "matruk", "mursal", "malool")):
        return "dhaif"
    if "hasan" in gl and "sahih" in gl:
        return "hasan_sahih"
    if "hasan" in gl:
        return "hasan"
    if any(w in gl for w in ("sahih", "agreed upon", "mutawatir")):
        return "sahih"
    return None


def build_verified_ulama_list(vg):
    out = []
    for item in vg:
        s_cat = classify_grade_str(item.get("grade", "")) or "perlu_verifikasi"
        if s_cat == "hasan_sahih":
            s_cat = "sahih"
        out.append({
            "n": norm_scholar(item.get("name", "")),
            "v": str(item.get("grade", "")).strip(),
            "s": s_cat,
        })
    return out


def load_verif_all():
    vmap = {}
    for vf in sorted(glob.glob(os.path.join(ROOT, "verification_*.js"))):
        bk = os.path.basename(vf).replace("verification_", "").replace(".js", "")
        txt = open(vf, "r", encoding="utf-8").read()
        m = re.search(r"VERIFICATION_DATA\[[^\]]+\]\s*=\s*", txt)
        arr = dec.raw_decode(txt[m.end():].lstrip())[0]
        vmap[bk] = {str(x["no"]): x for x in arr}
    return vmap


def sync_eta(eta_dict, hid_str, bk, no, sim, vg, new_st):
    eta_entry = eta_dict.setdefault(hid_str, {"g": [], "t": [], "d": [], "s": [], "f": []})
    old_g = eta_entry.get("g") or []
    kept_g = [g for g in old_g if "dataset lama" not in str(g.get("sumber", "")) and g.get("grade") == new_st]
    ver_status = "terverifikasi" if sim >= 0.85 else "perlu_verifikasi"
    new_ver_g = []
    for g_item in vg:
        new_ver_g.append({
            "penilai": norm_scholar(g_item.get("name", "")),
            "grade": classify_grade_str(g_item.get("grade", "")) or new_st,
            "grade_teks": str(g_item.get("grade", "")),
            "kutipan": "",
            "kitab": f"{BOOK_LABELS.get(bk, bk)} (via sunnah.com)",
            "sumber": f"sunnah.com — {bk} No. {no} (kecocokan teks {int(round(sim*100))}%)",
            "status": ver_status,
        })
    existing_sigs = {(x.get("penilai"), x.get("kitab"), x.get("grade_teks")) for x in new_ver_g}
    for kg in kept_g:
        sig = (kg.get("penilai"), kg.get("kitab"), kg.get("grade_teks"))
        if sig not in existing_sigs:
            new_ver_g.append(kg)
    eta_entry["g"] = new_ver_g


def sync_hukum_detail_and_fawaid(h, s0, stats):
    st = str(h.get("status") or "").lower()
    hd = str(h.get("hukum_detail") or "")
    hd_low = hd.lower()
    sch_names = ", ".join(u["n"] for u in (h.get("ulama") or []) if isinstance(u, dict) and u.get("n")) or "para ulama muhaqqiq"

    is_bad_hd = False
    if st in ("dhaif", "munkar", "maudu") and any(w in hd_low for w in (
        "hadits ini shahih", "hadis ini shahih", "dinilai shahih", "dinilai ṣaḥīḥ",
        "berstatus ṣaḥīḥ", "berstatus shahih", "tsiqah oleh para ulama",
        "berstatus ḥasan", "berstatus hasan", "dinilai ḥasan", "dinilai hasan",
        "ḥasan ṣaḥīḥ", "hasan shahih"
    )):
        is_bad_hd = True
    elif st in ("sahih", "hasan_sahih") and any(w in hd_low for w in (
        "dinilai ḍa‘īf", "dinilai dhaif", "berstatus ḍa‘īf", "berstatus dhaif",
        "(lemah)", "munkar", "mawḍū", "maudu", "palsu",
        "berstatus ḥasan", "berstatus hasan", "dinilai ḥasan", "dinilai hasan"
    )):
        is_bad_hd = True
    elif st == "hasan" and any(w in hd_low for w in (
        "hadits ini shahih", "hadis ini shahih", "dinilai shahih", "dinilai ṣaḥīḥ",
        "berstatus ṣaḥīḥ", "berstatus shahih",
        "dinilai ḍa‘īf", "dinilai dhaif", "berstatus ḍa‘īf", "berstatus dhaif",
        "(lemah)", "munkar", "mawḍū", "maudu", "palsu"
    )):
        is_bad_hd = True

    if is_bad_hd:
        lbl_map = {
            "sahih": "ṣaḥīḥ",
            "hasan_sahih": "ḥasan ṣaḥīḥ",
            "hasan": "ḥasan",
            "dhaif": "ḍa‘īf (lemah)",
            "munkar": "munkar (ḍa‘īf)",
            "maudu": "mawḍū‘ (palsu)",
        }
        lbl = lbl_map.get(st, st)
        h["hukum_detail"] = (
            f"Hadis ini dinilai {lbl} berdasarkan tahqiq para ulama muhaqqiq ({sch_names}) "
            f"untuk {s0}. Penilaian rinci tiap penilai tercantum pada kolom verifikasi ulama."
        )
        stats["fix_hukum_detail"] += 1

    fw_cur = h.get("fawaid")
    fw_cur_str = " ".join(str(x) for x in fw_cur) if isinstance(fw_cur, list) else str(fw_cur or "")
    if isinstance(fw_cur, list) and len(fw_cur) <= 2 and ("hadits ini dinilai " in fw_cur_str.lower() or "hadis ini dinilai " in fw_cur_str.lower()) and "##" not in fw_cur_str:
        low_fw = fw_cur_str.lower()
        if st == "maudu" and any(w in low_fw for w in ("sahih", "ṣaḥīḥ", "hasan", "ḥasan", "dhaif", "ḍa‘īf")):
            h["fawaid"] = ["Hadis ini dinilai mawḍū‘ (palsu) berdasarkan tahqiq para ulama muhaqqiq dan tidak dapat dijadikan hujjah syariat."]
            stats["sync_fawaid_bp"] += 1
        elif st in ("dhaif", "munkar") and any(w in low_fw for w in ("sahih", "ṣaḥīḥ", "hasan", "ḥasan")):
            h["fawaid"] = ["Hadis ini dinilai ḍa‘īf (lemah) pada sanad/matannya menurut tahqiq para ulama hadis sehingga perlu dikaji jalur penguatnya sebelum dijadikan hujjah."]
            stats["sync_fawaid_bp"] += 1
        elif st == "hasan" and any(w in low_fw for w in ("sahih", "ṣaḥīḥ", "dhaif", "ḍa‘īf", "maudu", "mawḍū")):
            h["fawaid"] = ["Hadis ini dinilai ḥasan menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
            stats["sync_fawaid_bp"] += 1
        elif st == "hasan_sahih" and any(w in low_fw for w in ("dinilai hasan", "dinilai ḥasan", "dhaif", "ḍa‘īf", "maudu", "mawḍū")):
            h["fawaid"] = ["Hadis ini dinilai ḥasan ṣaḥīḥ menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
            stats["sync_fawaid_bp"] += 1
        elif st == "sahih" and any(w in low_fw for w in ("dinilai hasan", "dinilai ḥasan", "dhaif", "ḍa‘īf", "maudu", "mawḍū")):
            h["fawaid"] = ["Hadis ini dinilai ṣaḥīḥ menurut tahqiq para ulama hadis dan dapat diterima sebagai hujjah."]
            stats["sync_fawaid_bp"] += 1


def main():
    vmap = load_verif_all()
    stats = Counter()

    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        eta_path = os.path.join(ETA_DIR, f"eta_{cidx}.js")

        arr = json.load(open(json_path, "r", encoding="utf-8"))
        eta_txt = open(eta_path, "r", encoding="utf-8").read()
        m_eta = re.search(r"HADIS_ETA\[" + str(cidx) + r"\]\s*=\s*", eta_txt)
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
            m_no = re.search(r"(\d+)$", s0.strip())
            no = m_no.group(1) if m_no else ""
            cur_st = str(h.get("status") or "").lower()

            if bk in ("bukhari", "muslim"):
                continue

            # 1. Reconcile ALL remaining unanimous verification_*.js (sim >= 0.70) discrepancies
            reconciled_by_verif = False
            if bk and no and bk in vmap and no in vmap[bk]:
                v = vmap[bk][no]
                sim = v.get("sim", 0)
                vg = v.get("g") or []
                if sim >= 0.70 and vg:
                    cats = [classify_grade_str(x.get("grade")) for x in vg if classify_grade_str(x.get("grade"))]
                    norm_cats = ["sahih" if c == "hasan_sahih" else c for c in cats]
                    if cats and (len(set(cats)) == 1 or len(set(norm_cats)) == 1):
                        vc = cats[0] if len(set(cats)) == 1 else "sahih"
                        if vc != cur_st and not (vc == "sahih" and cur_st in ("sahih", "hasan_sahih")) and not (vc == "dhaif" and cur_st == "munkar"):
                            h["status"] = vc
                            h["ulama"] = build_verified_ulama_list(vg)
                            sync_eta(eta_dict, hid_str, bk, no, sim, vg, vc)
                            chunk_changed = True
                            eta_changed = True
                            reconciled_by_verif = True
                            stats[f"verif_{cur_st}_to_{vc}"] += 1

            # 2. Reconcile internal ulama vs status conflicts (including munkar vs hasan)
            if not reconciled_by_verif:
                st_now = str(h.get("status") or "").lower()
                ul = [u for u in (h.get("ulama") or []) if isinstance(u, dict)]
                sv = [str(u.get("s") or "").lower() for u in ul if u.get("s")]
                if sv and len(set(sv)) == 1:
                    us = sv[0]
                    is_conflict = (
                        (st_now in ("dhaif", "maudu", "munkar") and us in ("sahih", "hasan", "hasan_sahih"))
                        or (st_now in ("sahih", "hasan", "hasan_sahih") and us in ("dhaif", "maudu", "munkar"))
                    )
                    if is_conflict:
                        if bk and no and bk in vmap and no in vmap[bk] and vmap[bk][no].get("sim", 0) >= 0.55 and vmap[bk][no].get("g"):
                            v = vmap[bk][no]
                            vg = v["g"]
                            cats = [classify_grade_str(x.get("grade")) for x in vg if classify_grade_str(x.get("grade"))]
                            if cats:
                                if cats.count("maudu") >= len(cats) / 2: new_st = "maudu"
                                elif cats.count("dhaif") > len(cats) / 2: new_st = "dhaif"
                                elif (cats.count("sahih") + cats.count("hasan_sahih")) >= len(cats) / 2: new_st = "sahih"
                                elif cats.count("hasan") > len(cats) / 2: new_st = "hasan"
                                else: new_st = cats[0]
                                h["status"] = new_st
                                h["ulama"] = build_verified_ulama_list(vg)
                                sync_eta(eta_dict, hid_str, bk, no, v["sim"], vg, new_st)
                                chunk_changed = True
                                eta_changed = True
                                stats["internal_conflict_via_verif"] += 1
                        else:
                            h["status"] = us
                            chunk_changed = True
                            stats["internal_conflict_aligned_to_ulama"] += 1

            # 2b. Ensure eta_dict[hid_str]["g"] does not unanimously contradict final h["status"]
            st_final = str(h.get("status") or "").lower()
            eta_entry = eta_dict.get(hid_str)
            if eta_entry and isinstance(eta_entry.get("g"), list) and eta_entry["g"]:
                eg_grades = {str(g.get("grade") or "").lower() for g in eta_entry["g"] if g.get("grade")}
                if len(eg_grades) == 1:
                    es = next(iter(eg_grades))
                    eta_contradicts = (
                        (st_final in ("dhaif", "maudu", "munkar") and es in ("sahih", "hasan", "hasan_sahih"))
                        or (st_final in ("sahih", "hasan", "hasan_sahih") and es in ("dhaif", "maudu", "munkar"))
                    )
                    if eta_contradicts:
                        ul_list = [u for u in (h.get("ulama") or []) if isinstance(u, dict) and u.get("n")]
                        if ul_list:
                            eta_entry["g"] = [
                                {
                                    "penilai": u.get("n", ""),
                                    "grade": st_final if str(u.get("s") or "").lower() == st_final else str(u.get("s") or st_final),
                                    "grade_teks": u.get("v", st_final),
                                    "kutipan": "",
                                    "kitab": s0,
                                    "sumber": "Rekonsiliasi Tahap 4 (selaras verifikasi ulama)",
                                    "status": "terverifikasi",
                                }
                                for u in ul_list
                            ]
                        else:
                            eta_entry["g"] = []
                        eta_changed = True
                        stats["eta_conflict_synced"] += 1

            # 3. Always ensure hukum_detail & boilerplate fawaid match final h['status']
            prev_hd = h.get("hukum_detail")
            prev_fw = h.get("fawaid")
            sync_hukum_detail_and_fawaid(h, s0, stats)
            if h.get("hukum_detail") != prev_hd or h.get("fawaid") != prev_fw:
                chunk_changed = True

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

    print("=== TAHAP 4 CRITICAL GRADE RECONCILIATION SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
