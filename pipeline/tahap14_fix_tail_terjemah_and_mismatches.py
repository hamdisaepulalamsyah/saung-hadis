#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap14_fix_tail_terjemah_and_mismatches.py
Tahap 14:
1. Mengganti seluruh 1.011 terjemahan stub ("Teks hadis ... diriwayatkan dari jalur sanad ...")
   pada ID 38933..39948:
   - 833 hadis menggunakan terjemahan resmi korpus `ind-*.json` yang terkonfirmasi kecocokan matan Arabnya (`sim >= 0.45`).
   - 178 hadis menggunakan terjemahan langsung dari matan Arab (`out_tail_a.json` & `out_tail_b.json`).
2. Memperbaiki 4 mismatch Arab-Terjemah tambahan (ID 38, 68, 73, 520) dan 1 typo mesin di Nasai No. 1 (ID 78).
3. Menyelaraskan `rawi_awal` pada entri Shahih Muslim yang `rawi_awal`-nya tidak ada di matan Arab dan matan Arabnya secara tunggal menyebut Sahabat lain.
"""

import json
import os
import re
import sys
import unicodedata
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import CHUNKS_DIR, safe_write_text

SDIR = r"C:\Users\Administrator\.gemini\antigravity\brain\415c8ced-e04a-4853-b401-34c3c920cf35\scratch\sumber_pembanding"
BDIR = r"C:\Users\Administrator\.gemini\antigravity\brain\415c8ced-e04a-4853-b401-34c3c920cf35\scratch\muslim_batches"

BOOKS = {
    "Bukhari": ("ara-bukhari.json", "ind-bukhari.json"),
    "Abu Dawud": ("ara-abudawud.json", "ind-abudawud.json"),
    "Tirmidzi": ("ara-tirmidhi.json", "ind-tirmidhi.json"),
    "Nasai": ("ara-nasai.json", "ind-nasai.json"),
    "Ibnu Majah": ("ara-ibnmajah.json", "ind-ibnmajah.json"),
}

TASH_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
NON_AR_RE = re.compile(r"[^\u0621-\u064A\s]")
AR_CHAR_RE = re.compile(r"[\u0600-\u06FF]")

SAHABI = [
    ("Abu Hurairah رضي الله عنه", "abu hurairah", r"ابو هريره|ابي هريره"),
    ("Aisyah رضي الله عنها", "aisyah", r"عائشه"),
    ("Ibnu Umar رضي الله عنهما", "ibnu umar", r"ابن عمر(?!و)|عبد الله بن عمر(?!و)"),
    ("Ibnu Abbas رضي الله عنهما", "ibnu abbas", r"ابن عباس|عبد الله بن عباس"),
    ("Anas bin Malik رضي الله عنه", "anas", r"انس بن مالك|عن انس|اخبرني انس"),
    ("Jabir bin Abdullah رضي الله عنه", "jabir", r"جابر بن عبد|عن جابر"),
    ("Abu Sa'id al-Khudri رضي الله عنه", "abu sa'id", r"ابو سعيد الخدري|ابي سعيد الخدري|عن ابي سعيد"),
    ("Ali bin Abi Thalib رضي الله عنه", "ali bin abi thalib", r"عن علي|علي بن ابي طالب"),
]

EXTRA_FIXED_TJ = {
    38: (
        "Telah menceritakan kepada kami Zaid bin Akhzam ath-Ṭā’ī al-Baṣrī, telah menceritakan kepada kami "
        "Abū Qutaibah Salm bin Qutaibah, telah menceritakan kepadaku Abū Maudūd al-Madanī, telah menceritakan "
        "kepada kami ‘Utsmān bin aḍ-Ḍaḥḥāk dari Muḥammad bin Yūsuf bin ‘Abdillāh bin Salām dari ayahnya dari "
        "kakeknya, ia berkata: “Tertulis dalam Taurat sifat Muḥammad dan bahwa ‘Īsā putra Maryam akan dikuburkan "
        "bersamanya.” Abū Maudūd berkata: “Dan masih tersisa di rumah itu tempat sebuah kubur.” Abū ‘Īsā "
        "(at-Tirmidzī) berkata: “Hadis ini ḥasan gharīb. Demikian ia menyebut ‘Utsmān bin aḍ-Ḍaḥḥāk, padahal "
        "yang masyhur adalah aḍ-Ḍaḥḥāk bin ‘Utsmān al-Madanī.”"
    ),
    68: (
        "Telah menceritakan kepada kami Muḥammad bin Basysyār, telah menceritakan kepada kami Muḥammad bin Ja‘far; "
        "(dalam jalur sanad lain) dan telah menceritakan kepadaku Abū Bakr bin Nāfi‘ —dan redaksi ini miliknya— "
        "telah menceritakan kepada kami Ghundar, telah menceritakan kepada kami Syu‘bah dari Salamah bin Kuhail "
        "dari Muslim al-Baṭīn dari Sa‘īd bin Jubair dari Ibnu ‘Abbās, ia berkata: “Dahulu seorang wanita melakukan "
        "thawaf di Baitullah dalam keadaan telanjang, lalu ia berkata: ‘Siapa yang mau meminjamiku kain thawaf untuk "
        "ia letakkan di atas kemaluannya?’ dan ia berkata: ‘Hari ini tampak sebagiannya atau seluruhnya, maka apa "
        "yang tampak darinya tidak aku halalkan.’ Maka turunlah ayat ini: ‘Ambillah pakaian kalian yang indah di "
        "setiap (memasuki) masjid.’”"
    ),
    73: (
        "Telah menceritakan kepada kami ‘Amr bin Zurārah, telah menceritakan kepada kami Husyaim dari Abū Hāsyim "
        "dari Abū Mijlaz dari Qais bin ‘Ubād, ia berkata: Aku mendengar Abū Dzarr bersumpah dengan sungguh-sungguh "
        "bahwa ayat “Inilah dua golongan (golongan mukmin dan kafir) yang bertengkar mengenai Rabb mereka” turun "
        "berkenaan dengan orang-orang yang maju berduel pada Perang Badar, yaitu Ḥamzah, ‘Alī, dan ‘Ubaidah bin "
        "al-Ḥārits melawan ‘Utbah dan Syaibah keduanya putra Rabī‘ah serta al-Walīd bin ‘Utbah."
    ),
    78: (
        "Telah mengabarkan kepada kami Qutaibah bin Sa‘īd, ia berkata: telah menceritakan kepada kami Sufyān dari "
        "az-Zuhrī dari Abū Salamah dari Abū Hurairah, bahwa Rasūlullāh ﷺ bersabda: “Apabila salah seorang di antara "
        "kalian bangun dari tidurnya, maka janganlah ia mencelupkan tangannya ke dalam bejana sampai ia membasuhnya "
        "tiga kali, karena sesungguhnya ia tidak mengetahui di mana tangannya bermalam.”"
    ),
    520: (
        "Telah mengabarkan kepada kami Isḥāq bin Ibrāhīm, ia berkata: telah memberitakan kepada kami Wakī‘, ia "
        "berkata: telah menceritakan kepada kami Aiman bin Nābil dari Qudāmah bin ‘Abdillāh, ia berkata: “Aku melihat "
        "Rasūlullāh ﷺ melempar Jamrah al-‘Aqabah pada Hari Naḥr (Idul Adha) di atas unta beliau yang berwarna "
        "kemerahan, tanpa ada pemukulan, tanpa pengusiran, dan tanpa teriakan ‘minggir, minggir!’.”"
    ),
}


def norm_ar(s):
    s = TASH_RE.sub("", str(s or ""))
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا").replace("ة", "ه").replace("ى", "ي")


def norm_toks(s):
    return set(t for t in NON_AR_RE.sub(" ", norm_ar(s)).split() if len(t) >= 2)


def norm_lat(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower().replace("‘", "'").replace("’", "'").replace("`", "'")


def load_tail_translations():
    tl = {}
    for fname in ("out_tail_a.json", "out_tail_b.json"):
        with open(os.path.join(BDIR, fname), "r", encoding="utf-8") as f:
            d = json.load(f)
        for k, v in d.items():
            txt = str(v or "").strip()
            if not txt or AR_CHAR_RE.search(txt):
                raise ValueError(f"Invalid tail translation for ID {k}")
            tl[int(k)] = txt
    return tl


def safe_read_json(path):
    last_err = None
    for _ in range(3):
        try:
            with open(path, "rb") as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception as e:
            last_err = e
    raise last_err


def main():
    ind_maps, ara_maps = {}, {}
    for bk, (af, inf) in BOOKS.items():
        ara_d = safe_read_json(os.path.join(SDIR, af))["hadiths"]
        ind_d = safe_read_json(os.path.join(SDIR, inf))["hadiths"]
        ara_maps[bk] = {str(x["hadithnumber"]): norm_toks(x.get("text", "")) for x in ara_d}
        ind_maps[bk] = {str(x["hadithnumber"]): str(x.get("text") or "").strip() for x in ind_d}

    tail_tl = load_tail_translations()
    print(f"Loaded {len(tail_tl)} translated tail entries.")
    stats = Counter()

    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        arr = safe_read_json(json_path)

        changed = False
        for h in arr:
            hid = h["id"]
            s0 = (h.get("sources") or [""])[0]
            bk = s0.split(" No.")[0]
            tj = str(h.get("terjemah") or "")

            # 1. Replace 1,011 stub tail translations
            if "(naskah terjemahan" in tj.lower() or "diriwayatkan dari jalur sanad" in tj.lower():
                no = s0.split(" No.")[-1].strip()
                m_url = re.search(r":(\d+)$", str((h.get("mukhrij") or [{}])[0].get("url") or ""))
                cand_nos = [no] + ([m_url.group(1)] if m_url and m_url.group(1) != no else [])
                h_toks = norm_toks(h["arabic"])

                found_ind = None
                for cno in cand_nos:
                    ind_txt = ind_maps.get(bk, {}).get(cno, "")
                    ara_toks = ara_maps.get(bk, {}).get(cno, set())
                    if ind_txt and ara_toks:
                        inter = len(h_toks & ara_toks)
                        union = len(h_toks | ara_toks)
                        if union and (inter / union) >= 0.45:
                            found_ind = ind_txt
                            break

                if found_ind:
                    h["terjemah"] = found_ind
                    changed = True
                    stats["tail_from_ind_official"] += 1
                elif hid in tail_tl:
                    h["terjemah"] = tail_tl[hid]
                    changed = True
                    stats["tail_from_translated"] += 1
                else:
                    stats["tail_missing"] += 1

            # 2. Extra manual fixes (ID 38, 68, 73, 78, 520)
            if hid in EXTRA_FIXED_TJ and h.get("terjemah") != EXTRA_FIXED_TJ[hid]:
                h["terjemah"] = EXTRA_FIXED_TJ[hid]
                changed = True
                stats["extra_fixed_tj"] += 1

            # 3. Fix unambiguous Muslim rawi_awal mismatches
            if s0.startswith("Muslim No."):
                ar_n = norm_ar(h.get("arabic") or "")
                ra_n = norm_lat(h.get("rawi_awal") or "")
                mismatch = any(key in ra_n and not re.search(arx, ar_n) for _, key, arx in SAHABI)
                if mismatch or "malik bin anas" in ra_n:
                    detected = [disp for disp, _, arx in SAHABI if re.search(arx, ar_n)]
                    if len(detected) == 1 and h.get("rawi_awal") != detected[0]:
                        h["rawi_awal"] = detected[0]
                        changed = True
                        stats["fixed_muslim_rawi_awal"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 14 SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
