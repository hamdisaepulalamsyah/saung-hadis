#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap7_fix_terjemah_and_tail_notes.py
Tahap 7:
1. Membersihkan dan memperbaiki 5 terjemah bermasalah (ID 653, 669, 2897, 4931, 4978)
   yang sebelumnya tercemar meta-komentar AI atau terjemahan terpotong.
2. Membersihkan 4 catatan sisa "menunggu verifikasi kitab" pada ID 38994, 39036,
   39037, dan 39234 serta menyelaraskan hukum_detail-nya.
"""

import json
import os
import sys
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import CHUNKS_DIR, safe_write_text
from tahap6_enrich_1016_and_missing_verif import build_hukum_detail

FIXED_TERJEMAH = {
    653: (
        "Telah mengabarkan kepada kami ‘Utsmān bin ‘Abdullāh, ia berkata: telah menceritakan kepada kami "
        "‘Ubaidullāh bin Mu‘ādz, ia berkata: telah memberitakan kepada kami ayahku, ia berkata: telah "
        "menceritakan kepada kami ‘Imrān bin Ḥudair, ia berkata: Aku bertanya kepada Lāḥiq tentang dua rakaat "
        "sebelum terbenamnya matahari. Ia menjawab: ‘Abdullāh bin az-Zubair biasa mengerjakannya, lalu "
        "Mu‘āwiyah mengirim utusan kepadanya (menanyakan), “Dua rakaat apakah ini menjelang terbenamnya "
        "matahari?” Maka riwayat tersebut sampai kepada Ummu Salamah, lalu Ummu Salamah berkata: "
        "“Sesungguhnya Rasūlullāh ﷺ dahulu pernah mengerjakan dua rakaat sebelum ‘Ashar, lalu beliau "
        "tersibukkan darinya sehingga beliau mengerjakannya ketika matahari telah terbenam, dan aku tidak "
        "pernah melihat beliau mengerjakannya sebelum maupun sesudahnya.”"
    ),
    669: (
        "Telah mengabarkan kepada kami ‘Abdah bin ‘Abdirraḥīm, ia berkata: telah menceritakan kepada kami "
        "Ibnu Syumail, ia berkata: telah menceritakan kepada kami Katsīr bin Qārawandā, ia berkata: Kami "
        "bertanya kepada Sālim bin ‘Abdillāh tentang shalat dalam safar, lalu kami bertanya: “Apakah "
        "‘Abdullāh (Ibnu ‘Umar) pernah menjama‘ shalat dalam safar?” Ia menjawab: “Tidak, kecuali di Jam‘ "
        "(Muzdalifah).” Kemudian aku mendatanginya lagi, lalu ia berkata: Saat itu istrinya, Shafiyyah, "
        "berada di sisinya dan mengirim utusan kepadanya (mengabarkan), “Sesungguhnya aku berada di hari "
        "terakhir dari dunia dan hari pertama dari akhirat.” Maka ia pun berkendara bersamaku dengan "
        "mempercepat perjalanan hingga tiba waktu shalat. Muadzin berkata kepadanya, “Shalat, wahai Abū "
        "‘Abdirraḥmān!” Namun ia terus berjalan hingga berada di antara dua waktu shalat, lalu turun dan "
        "berkata kepada muadzin, “Kumandangkan iqamah; apabila aku telah salam dari shalat Zhuhur, kumandangkan "
        "iqamah lagi di tempatmu.” Maka muadzin pun beriqamah, lalu ia shalat Zhuhur dua rakaat kemudian salam, "
        "lalu muadzin beriqamah di tempatnya dan ia shalat ‘Ashar dua rakaat. Kemudian ia berkendara lagi dengan "
        "mempercepat perjalanan hingga matahari terbenam. Muadzin berkata kepadanya, “Shalat, wahai Abū "
        "‘Abdirraḥmān!” Ia berkata, “Lakukan seperti yang pertama tadi.” Ia terus berjalan hingga bintang-bintang "
        "tampak bertautan, lalu turun dan berkata, “Kumandangkan iqamah; apabila aku telah salam, kumandangkan "
        "iqamah lagi.” Maka ia shalat Maghrib tiga rakaat, kemudian muadzin beriqamah di tempatnya dan ia shalat "
        "‘Isya yang akhir, kemudian salam satu kali ke arah hadapannya, lalu berkata: Rasūlullāh ﷺ bersabda: "
        "“Apabila salah seorang di antara kalian menghadapi suatu urusan yang dikhawatirkan akan terlewat, "
        "hendaklah ia shalat seperti shalat ini.”"
    ),
    2897: (
        "Telah mengabarkan kepada kami Qutaibah, ia berkata: telah menceritakan kepada kami Sufyān dari ‘Amr — "
        "ia berkata: yakni Ibnu ‘Umar — bahwa Rasūlullāh ﷺ tiba (di Makkah) lalu thawaf mengelilingi Baitullah "
        "tujuh kali, shalat dua rakaat di belakang Maqām Ibrāhīm, dan sa‘i antara Shafā dan Marwah, serta beliau "
        "membaca (firman Allah): “Laqad kāna lakum fī rasūlillāhi uswatun ḥasanah” (Sungguh, telah ada pada diri "
        "Rasūlullāh itu suri teladan yang baik bagimu)."
    ),
    4931: (
        "Telah mengabarkan kepada kami Muḥammad bin Salamah, ia berkata: telah memberitakan kepada kami "
        "‘Abdurraḥmān bin al-Qāsim dari Mālik dari Ibnu Syihāb dari ‘Ubaidullāh bin ‘Abdillāh bin ‘Utbah dari "
        "Abū Hurairah dan Zaid bin Khālid al-Juhanī, bahwa keduanya mengabarkan kepadanya: Ada dua orang laki-laki "
        "mengadukan perselisihan kepada Rasūlullāh ﷺ. Salah seorang dari keduanya berkata: “Putuskanlah perkara di "
        "antara kami dengan Kitābullāh.” Yang lain — yang lebih paham di antara keduanya — berkata: “Benar, wahai "
        "Rasūlullāh, dan izinkan aku berbicara.” Ia berkata: “Sesungguhnya anakku bekerja sebagai buruh (‘asīf) "
        "pada orang ini, lalu ia berzina dengan istrinya. Orang-orang memberitahuku bahwa anakku wajib dirajam, "
        "maka aku menebusnya dengan seratus ekor kambing dan seorang budak perempuanku. Kemudian aku bertanya kepada "
        "ahli ilmu, lalu mereka memberitahuku bahwa atas anakku hanyalah hukuman cambuk seratus kali dan "
        "pengasingan satu tahun, sedangkan hukuman rajam adalah atas istri orang ini.” Maka Rasūlullāh ﷺ bersabda: "
        "“Demi Dzat yang jiwaku berada di tangan-Nya, sungguh aku akan memutuskan perkara di antara kalian berdua "
        "dengan Kitābullāh. Adapun kambingmu dan budak perempuanmu dikembalikan kepadamu.” Beliau pun mencambuk "
        "anaknya seratus kali dan mengasingkannya selama satu tahun, serta memerintahkan Unais untuk mendatangi "
        "istri orang yang satunya lagi; jika ia mengakui, hendaklah ia merajamnya. Perempuan itu pun mengakui, "
        "lalu Unais merajamnya."
    ),
    4978: (
        "Maḥmūd bin Khālid mengabarkan kepadaku, ia berkata: al-Walīd menceritakan kepada kami dari Abū ‘Amr — "
        "yaitu al-Auzā‘ī — ia berkata: Isḥāq bin ‘Abdillāh bin Abī Ṭalḥah menceritakan kepadaku, ia berkata: "
        "Ja‘far bin ‘Iyāḍ menceritakan kepadaku, ia berkata: Abū Hurairah menceritakan kepadaku, ia berkata: "
        "Rasūlullāh ﷺ bersabda: “Berlindunglah kalian kepada Allah dari kefakiran, kekurangan, kehinaan, dan "
        "dari engkau menzalimi atau dizalimi.”"
    ),
}


def main():
    stats = Counter()
    for cidx in range(80):
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        with open(json_path, "r", encoding="utf-8") as fj:
            arr = json.load(fj)

        changed = False
        for h in arr:
            hid = h["id"]
            if hid in FIXED_TERJEMAH and h.get("terjemah") != FIXED_TERJEMAH[hid]:
                h["terjemah"] = FIXED_TERJEMAH[hid]
                changed = True
                stats["fixed_terjemah"] += 1

            ul = h.get("ulama") or []
            ul_changed = False
            for u in ul:
                if isinstance(u, dict) and "menunggu verifikasi" in str(u.get("v") or "").lower():
                    if hid == 39036:
                        u["v"] = "Ṣaḥīḥ al-Bukhārī (Korpus Primer)"
                    else:
                        u["v"] = str(u.get("v")).replace("menunggu verifikasi kitab", "edisi pembanding berbeda")
                    ul_changed = True
            if ul_changed:
                s0 = str((h.get("sources") or [""])[0])
                h["hukum_detail"] = build_hukum_detail(h, s0)
                changed = True
                stats["cleaned_ulama_note"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 7 SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
