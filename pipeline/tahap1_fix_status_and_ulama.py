#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap1_fix_status_and_ulama.py
Tahap 1A & 1C (Data):
1. Memperbaiki anomali status fatal pada Shahihain (Bukhari No. 5, 13, 17, 25; format No. 7088).
2. Memperbaiki 3 hadis Muwatta' Malik (262, 437, 916) dari salah vonis Munkar -> Mauquf/Maqtu Sahih.
3. Memverifikasi & memperbaiki ~998 hadis yang statusnya kontradiktif total dengan verification_*.js
   (sim >= 0.70 & seluruh muhaqqiq di verification_*.js sepakat), sekaligus membersihkan kutipan palsu
   'dataset lama' dan menyinkronkan etalase/g/eta_*.js.
4. Memperbaiki 19 hadis konflik internal (status vs ulama) termasuk ID 3827 ('v': 'Shahih', 's': 'maudu').
5. Menormalisasi seluruh label status di chunks menjadi himpunan kanonis yang seragam.
6. Merekonstruksi 1.016 array ulama yang terpecah per huruf (14.388 char items) menjadi objek utuh.
"""

import os
import re
import json
import glob
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, "chunks")
ETA_DIR = os.path.join(ROOT, "etalase", "g")
dec = json.JSONDecoder()

def load_verif_all():
    vmap = {}
    for vf in sorted(glob.glob(os.path.join(ROOT, "verification_*.js"))):
        bk = os.path.basename(vf).replace("verification_", "").replace(".js", "")
        txt = open(vf, "r", encoding="utf-8").read()
        m = re.search(r"VERIFICATION_DATA\[[^\]]+\]\s*=\s*", txt)
        arr = dec.raw_decode(txt[m.end():].lstrip())[0]
        vmap[bk] = {str(x["no"]): x for x in arr}
    return vmap

def norm_book(s0):
    low = s0.lower()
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
    if "mawdu" in gl or "maudu" in gl or "fabricated" in gl or "palsu" in gl:
        return "maudu"
    if "daif" in gl or "dhaif" in gl or "dha'if" in gl or "munkar" in gl or "shadh" in gl or "matruk" in gl:
        return "dhaif"
    if "hasan" in gl and "sahih" in gl:
        return "hasan_sahih"
    if "hasan" in gl:
        return "hasan"
    if "sahih" in gl or "agreed upon" in gl or "mutawatir" in gl:
        return "sahih"
    return None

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

def norm_scholar(name):
    n = str(name or "").strip()
    return SCHOLAR_NORM.get(n.lower(), n)

def norm_status_canonical(raw_st):
    s = str(raw_st or "").strip().lower()
    if s in ("sahih", "sahih (mutawatir)"):
        return "sahih"
    if s == "sahih / hasan":
        return "sahih_atau_hasan"
    if s in ("hasan sahih", "hasan shahih", "hasan_sahih"):
        return "hasan_sahih"
    if s in ("hasan", "hasan (varied)"):
        return "hasan"
    if s in ("dhaif", "dha'if (weak)", "dhaif jiddan"):
        return "dhaif"
    if s in ("munkar (denounced)", "munkar"):
        return "munkar"
    if s in ("maudu", "maudu (fabricated)", "mawdu"):
        return "maudu"
    return s or "dhaif"

def build_verified_ulama_list(verif_g):
    out = []
    seen = set()
    for g in verif_g:
        sname = norm_scholar(g.get("name", ""))
        raw_gr = str(g.get("grade", "")).strip()
        cat = classify_grade_str(raw_gr) or "hasan"
        if sname not in seen:
            seen.add(sname)
            out.append({"n": sname, "v": raw_gr, "s": cat})
    return out

def main():
    vmap = load_verif_all()
    stats = Counter()

    for cidx in range(80):
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        eta_path = os.path.join(ETA_DIR, f"eta_{cidx}.js")

        txt = open(js_path, "r", encoding="utf-8").read()
        m = re.search(r"LOADED_HADITH_CHUNKS\[" + str(cidx) + r"\]\s*=\s*", txt)
        arr = dec.raw_decode(txt[m.end():].lstrip())[0]

        eta_dict = {}
        eta_header = ""
        eta_tail = ""
        if os.path.exists(eta_path):
            et = open(eta_path, "r", encoding="utf-8").read()
            em = re.search(r"HADIS_ETA\[" + str(cidx) + r"\]\s*=\s*", et)
            if em:
                eta_header = et[:em.end()]
                body_part = et[em.end():]
                lead_ws = len(body_part) - len(body_part.lstrip())
                eta_dict, end_idx = dec.raw_decode(body_part.lstrip())
                eta_tail = body_part[lead_ws + end_idx:]

        eta_changed = False
        # Clean truncated 'tsiqah oleh pa' inside eta_*.js fawaid if present
        for _hid_k, _eobj in eta_dict.items():
            if isinstance(_eobj, dict) and isinstance(_eobj.get("f"), list):
                for _fitem in _eobj["f"]:
                    if isinstance(_fitem, dict) and isinstance(_fitem.get("teks"), str) and "tsiqah oleh pa" in _fitem["teks"]:
                        fixed_ft = re.sub(r"tsiqah oleh pa(?:r|ra)?(?:\.?)$", "tsiqah oleh para ulama hadits.", _fitem["teks"].rstrip())
                        if fixed_ft != _fitem["teks"]:
                            _fitem["teks"] = fixed_ft
                            eta_changed = True
                            stats["fix_eta_fawaid_oleh_pa"] += 1

        for h in arr:
            hid = h["id"]
            srcs = h.get("sources") or []
            s0 = str(srcs[0]) if srcs else ""

            # Fix weird source label ID 18
            if s0 == "Bukhari (7088)":
                h["sources"][0] = "Bukhari No. 7088"
                s0 = "Bukhari No. 7088"
                stats["fix_source_format"] += 1

            bk = norm_book(s0)
            m_no = re.search(r"(\d+)", s0)
            no = m_no.group(1) if m_no else None
            st_low = str(h.get("status", "")).strip().lower()

            # 1. Reconstruct char-split ulama arrays (1016 hadiths)
            ul = h.get("ulama") or []
            if ul and any(isinstance(x, str) for x in ul):
                joined = "".join(str(x) for x in ul).strip()
                cat_ul = classify_grade_str(st_low) or "sahih"
                h["ulama"] = [{
                    "n": joined or "al-Muḥaddithūn",
                    "v": f"{norm_status_canonical(st_low).replace('_', ' ').title()} (Catatan awal korpus — menunggu verifikasi kitab)",
                    "s": cat_ul
                }]
                stats["fix_ulama_char_arrays"] += 1

            # 2. Shahihayn protection: Bukhari & Muslim MUST be 'sahih'
            if bk in ("bukhari", "muslim") and st_low != "sahih":
                old_st = h.get("status")
                h["status"] = "sahih"
                book_disp = "Ṣaḥīḥ al-Bukhārī" if bk == "bukhari" else "Ṣaḥīḥ Muslim"
                imam_disp = "al-Imām al-Bukhārī" if bk == "bukhari" else "al-Imām Muslim"
                if hid == 25:
                    h["ulama"] = [
                        {"n": "al-Imām al-Bukhārī", "v": f"Ṣaḥīḥ — Diriwayatkan dalam Ṣaḥīḥ al-Bukhārī No. {no}", "s": "sahih"},
                        {"n": "al-Imām Muslim", "v": "Ṣaḥīḥ — Muttafaq ‘Alayh (Ṣaḥīḥ Muslim No. 83)", "s": "sahih"}
                    ]
                    h["hukum_detail"] = (
                        f"Hadis ini berstatus ṣaḥīḥ muttafaq ‘alayh, diriwayatkan dalam Ṣaḥīḥ al-Bukhārī No. {no} "
                        f"dan Ṣaḥīḥ Muslim No. 83 dengan sanad bersambung (muttashil) oleh para perawi tsiqah hingga Rasulullah ﷺ."
                    )
                else:
                    h["ulama"] = [
                        {"n": imam_disp, "v": f"Ṣaḥīḥ — Termasuk riwayat dalam {book_disp} No. {no}", "s": "sahih"}
                    ]
                # Also scrub false 'dataset lama' dhaif from eta_dict
                if str(hid) in eta_dict and isinstance(eta_dict[str(hid)], dict):
                    g_list = eta_dict[str(hid)].get("g") or []
                    cleaned_g = [g for g in g_list if not ("dataset lama" in str(g.get("sumber", "")) and g.get("grade") != "sahih")]
                    if len(cleaned_g) != len(g_list):
                        cleaned_g.insert(0, {
                            "penilai": imam_disp,
                            "grade": "sahih",
                            "grade_teks": f"Ṣaḥīḥ ({book_disp})",
                            "kutipan": f"Termasuk hadis yang diriwayatkan secara musnad dalam {book_disp} No. {no}.",
                            "kitab": book_disp,
                            "sumber": f"{book_disp} No. {no}",
                            "status": "terverifikasi"
                        })
                        eta_dict[str(hid)]["g"] = cleaned_g
                        eta_changed = True
                stats[f"fix_shahihayn_{bk}"] += 1

            # 3. Verification-backed fixes for non-Shahihayn (Nasai, Tirmidhi, Abu Dawud, Ibn Majah, Malik)
            elif bk in vmap and no and no in vmap[bk]:
                v = vmap[bk][no]
                sim = v.get("sim", 0)
                vg = v.get("g") or []
                cats = [classify_grade_str(x.get("grade", "")) for x in vg]
                cats = [c for c in cats if c]

                # Special Malik Balaghat/Atsar 262, 437, 916 wrongly stamped 'munkar'
                is_malik_atsar_fix = (bk == "malik" and no in ("262", "437", "916") and "munkar" in st_low)

                # Check strong conflict: sim >= 0.70 and unanimous scholars disagree
                is_false_sahih = (sim >= 0.70 and cats and all(c in ("dhaif", "maudu") for c in cats) and "sahih" in st_low)
                is_false_weak = (sim >= 0.70 and cats and all(c == "sahih" for c in cats) and any(w in st_low for w in ("dhaif", "dha'if", "munkar", "maudu")))

                if is_malik_atsar_fix or is_false_sahih or is_false_weak:
                    if is_malik_atsar_fix:
                        new_st = "sahih"
                    elif is_false_weak:
                        new_st = "sahih"
                    else:
                        # Decide maudu vs dhaif
                        maudu_cnt = sum(1 for c in cats if c == "maudu")
                        new_st = "maudu" if maudu_cnt >= (len(cats) / 2.0) else "dhaif"

                    h["status"] = new_st
                    h["ulama"] = build_verified_ulama_list(vg)

                    # Fix contradictory boilerplate hukum_detail
                    hd = str(h.get("hukum_detail") or "")
                    if new_st in ("dhaif", "maudu") and ("shahih" in hd.lower() or "ṣaḥīḥ" in hd.lower() or "tsiqah oleh para ulama" in hd.lower()):
                        sch_names = ", ".join(x["n"] for x in h["ulama"])
                        lbl = "mawḍū‘ (palsu)" if new_st == "maudu" else "ḍa‘īf (lemah)"
                        h["hukum_detail"] = (
                            f"Hadis ini dinilai {lbl} berdasarkan tahqiq para ulama muhaqqiq ({sch_names}) "
                            f"untuk {s0}. Penilaian rinci tiap penilai tercantum pada kolom verifikasi ulama."
                        )
                    elif new_st == "sahih" and any(w in hd.lower() for w in ("ḍa‘īf", "dhaif", "munkar", "mawḍū", "maudu", "lemah")):
                        sch_names = ", ".join(x["n"] for x in h["ulama"])
                        h["hukum_detail"] = (
                            f"Hadis ini dinilai ṣaḥīḥ berdasarkan tahqiq para ulama muhaqqiq ({sch_names}) "
                            f"untuk {s0}."
                        )

                    # Sync etalase eta_dict
                    eta_entry = eta_dict.setdefault(str(hid), {"g": [], "t": [], "d": [], "s": [], "f": []})
                    old_g = eta_entry.get("g") or []
                    # Drop unverified dataset lama conflicting entries
                    kept_g = [g for g in old_g if "dataset lama" not in str(g.get("sumber", ""))]
                    # Prepend verified entries from verification_*.js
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
                            "status": ver_status
                        })
                    # Avoid exact duplicates with kept_g
                    existing_sigs = {(x.get("penilai"), x.get("kitab"), x.get("grade_teks")) for x in new_ver_g}
                    for kg in kept_g:
                        sig = (kg.get("penilai"), kg.get("kitab"), kg.get("grade_teks"))
                        if sig not in existing_sigs:
                            new_ver_g.append(kg)
                    eta_entry["g"] = new_ver_g
                    eta_changed = True
                    stats[f"verif_fix_{new_st}"] += 1

            # 4. Also check 19 internal conflicts (chunk status='sahih' while chunk.ulama says dhaif/maudu)
            # Some of the 19 were already fixed in step 3 above; handle remaining split-opinion / ID 3827 cases
            cur_st = str(h.get("status", "")).lower()
            for u in (h.get("ulama") or []):
                if isinstance(u, dict):
                    # Fix ID 3827 bug: {'v': 'Shahih', 's': 'maudu'}
                    if str(u.get("v", "")).lower().startswith("shahih") and u.get("s") in ("maudu", "dhaif"):
                        u["s"] = "sahih"
                        stats["fix_ulama_s_mismatch"] += 1
                    # Normalize scholar name in chunk.ulama
                    if u.get("n"):
                        norm_n = norm_scholar(u["n"])
                        if norm_n != u["n"]:
                            u["n"] = norm_n
                            stats["norm_scholar_name"] += 1

            # Sync remaining internal conflict if verification_*.js had split opinion (e.g. Tirmidhi 225, 2190, 3509, 3778, Nasai 1788, 2579, 2998, 5354, 5394)
            if bk in vmap and no and no in vmap[bk]:
                v = vmap[bk][no]
                vg = v.get("g") or []
                if vg and v.get("sim", 0) >= 0.55:
                    # Check if chunk.ulama says all Dhaif/Maudu OR all Hasan while status is sahih
                    ul_s_vals = [str(u.get("s", "")).lower() for u in (h.get("ulama") or []) if isinstance(u, dict)]
                    if cur_st == "sahih" and ul_s_vals and (all(s in ("dhaif", "maudu") for s in ul_s_vals) or all(s == "hasan" for s in ul_s_vals)):
                        cats = [classify_grade_str(x.get("grade", "")) for x in vg]
                        cats = [c for c in cats if c]
                        if cats:
                            if all(c == "hasan" for c in cats) or cats.count("hasan") > len(cats) / 2:
                                h["status"] = "hasan"
                            elif cats.count("sahih") >= len(cats) / 2:
                                h["status"] = "sahih"
                            elif v.get("sim", 0) >= 0.65:
                                h["status"] = "dhaif"
                            else:
                                h["status"] = "hasan" if all(s == "hasan" for s in ul_s_vals) else cur_st
                            h["ulama"] = build_verified_ulama_list(vg)
                            stats["fix_split_conflict"] += 1

            # Final consistency fallback: if status is still 'sahih' while ALL ulama entries say 'hasan', align status to 'hasan'
            if str(h.get("status", "")).lower() == "sahih":
                ul_s_vals2 = [str(u.get("s", "")).lower() for u in (h.get("ulama") or []) if isinstance(u, dict)]
                if ul_s_vals2 and all(s == "hasan" for s in ul_s_vals2):
                    h["status"] = "hasan"
                    stats["fix_split_conflict"] += 1

            # 5. Canonicalize status string cleanly
            canon_st = norm_status_canonical(h.get("status"))
            if canon_st != h.get("status"):
                h["status"] = canon_st
                stats["canon_status"] += 1

        # Write BOTH chunk_X.json and chunk_X.js identically!
        json_str = json.dumps(arr, ensure_ascii=False)
        with open(json_path, "w", encoding="utf-8") as fj:
            fj.write(json_str)
        with open(js_path, "w", encoding="utf-8") as fjs:
            fjs.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};")

        if eta_changed and eta_header:
            with open(eta_path, "w", encoding="utf-8") as fe:
                fe.write(f"{eta_header}{json.dumps(eta_dict, ensure_ascii=False)}{eta_tail}")

    print("=== TAHAP 1A/1C DATA FIX SUMMARY ===")
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
