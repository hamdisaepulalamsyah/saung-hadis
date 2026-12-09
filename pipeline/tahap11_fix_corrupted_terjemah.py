#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap11_fix_corrupted_terjemah.py
Tahap 11 (Kritis — Bebas Error & Halusinasi Terjemah):
Memperbaiki 14 `terjemah` yang tercemar string error API
("The request was rejected because it was considered high risk"),
placeholder prompt ("[Indonesian translation fluent with diacritics]"),
teks Cyrillic/rusak (ID 3365), terjemahan salah/terpotong (ID 4171, 4573, 5152, 1911),
serta merapikan kutipan `>` pada ID 5053 & 13603.
"""

import json
import os
import sys
from collections import Counter

_PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
if _PIPELINE_DIR not in sys.path:
    sys.path.insert(0, _PIPELINE_DIR)

from tahap4_reconcile_critical_grades import CHUNKS_DIR, safe_write_text

FIXED_TERJEMAH = {
    240: (
        "Telah mengabarkan kepada kami Hārūn bin ‘Abdillāh, telah menceritakan kepada kami Ma‘n, "
        "telah memberitakan kepada kami Mālik (ḥ); dan al-Ḥārits bin Miskīn dengan membacakan kepadanya "
        "sedang aku mendengarkan, dari Ibnu al-Qāsim, ia berkata: telah memberitakan kepada kami Mālik "
        "dari ‘Abdullāh bin Abī Bakr bin Muḥammad bin ‘Amr bin Ḥazm, bahwa ia mendengar ‘Urwah bin az-Zubair "
        "berkata: Aku masuk menemui Marwān bin al-Ḥakam, lalu kami menyebutkan hal-hal yang mewajibkan wudhu. "
        "Marwān berkata: “Menyentuh kemaluan mewajibkan wudhu.” ‘Urwah berkata: “Aku belum mengetahui hal itu.” "
        "Maka Marwān berkata: “Busrah binti Ṣafwān telah mengabarkan kepadaku bahwa ia mendengar Rasūlullāh ﷺ "
        "bersabda: ‘Barang siapa di antara kalian menyentuh kemaluannya, maka hendaklah ia berwudhu.’”"
    ),
    271: (
        "Telah mengabarkan kepada kami Isḥāq bin Ibrāhīm, ia berkata: telah menceritakan kepada kami ‘Abdah, "
        "ia berkata: telah menceritakan kepada kami Sa‘īd dari Qatādah dari Anas, bahwa Ummu Sulaim bertanya "
        "kepada Rasūlullāh ﷺ tentang seorang perempuan yang bermimpi melihat (mengalami) seperti apa yang dialami "
        "laki-laki. Beliau bersabda: “Apabila ia mengeluarkan air (mani), maka hendaklah ia mandi.”"
    ),
    273: (
        "Telah mengabarkan kepada kami Syu‘aib bin Yūsuf, ia berkata: telah menceritakan kepada kami Yaḥyā dari "
        "Hisyām, ia berkata: ayahku mengabarkan kepadaku dari Zainab binti Ummu Salamah dari Ummu Salamah, bahwa "
        "seorang perempuan berkata: “Wahai Rasūlullāh, sesungguhnya Allah tidak malu dari kebenaran. Apakah wajib "
        "atas seorang perempuan mandi apabila ia bermimpi (basah)?” Beliau menjawab: “Ya, apabila ia melihat air "
        "(mani).” Ummu Salamah pun tertawa seraya berkata: “Apakah perempuan bermimpi (basah)?” Maka Rasūlullāh ﷺ "
        "bersabda: “Lalu dari mana anak itu bisa menyerupainya?”"
    ),
    334: (
        "Telah mengabarkan kepada kami Qutaibah bin Sa‘īd, ia berkata: telah menceritakan kepada kami al-Laits "
        "dari Ibnu Syihāb dari Abū Salamah bin ‘Abdirraḥmān dari ‘Āisyah radhiyallāhu ‘anhā, ia berkata: "
        "“Sesungguhnya Rasūlullāh ﷺ apabila hendak tidur dalam keadaan junub, beliau berwudhu sebagaimana "
        "wudhunya untuk shalat sebelum tidur.”"
    ),
    501: (
        "Telah mengabarkan kepada kami Isḥāq bin Ibrāhīm, ia berkata: telah memberitakan kepada kami Jarīr dari "
        "al-A‘masy dari Sālim bin Abī al-Ja‘d dari Kuraib dari Ibnu ‘Abbās dari Maimūnah istri Nabi ﷺ, ia berkata: "
        "“Nabi ﷺ mandi dari junub; beliau membasuh kemaluannya dan menggosokkan tangannya ke tanah atau dinding, "
        "kemudian beliau berwudhu seperti wudhunya untuk shalat, lalu beliau mengguyurkan air ke atas kepalanya "
        "dan seluruh tubuhnya.”"
    ),
    518: (
        "Telah mengabarkan kepada kami Qutaibah, ia berkata: telah menceritakan kepada kami al-Laits dari "
        "Ibnu Syihāb dari ‘Urwah bin az-Zubair dari Marwān bin al-Ḥakam, bahwa ia berkata: “Wudhu wajib karena "
        "menyentuh kemaluan.” Marwān berkata: “Busrah binti Ṣafwān mengabarkannya kepadaku.” Lalu ‘Urwah mengutus "
        "seseorang (menanyakan kepadanya), maka Busrah berkata: “Rasūlullāh ﷺ menyebutkan hal-hal yang mewajibkan "
        "wudhu, lalu beliau bersabda: ‘Karena menyentuh kemaluan.’”"
    ),
    649: (
        "Telah mengabarkan kepada kami ‘Alī bin Ḥujr, ia berkata: telah memberitakan kepada kami ‘Alī bin Mushir "
        "dari Abū Isḥāq dari ‘Abdurraḥmān bin al-Aswad dari ayahnya dari ‘Āisyah, ia berkata: “Ada dua shalat yang "
        "tidak pernah ditinggalkan oleh Rasūlullāh ﷺ di rumahku, baik secara sembunyi-sembunyi maupun terang-terangan: "
        "dua rakaat sebelum shalat Fajar (Subuh) dan dua rakaat sesudah shalat ‘Ashar.”"
    ),
    814: (
        "Telah mengabarkan kepada kami al-‘Abbās bin Muḥammad ad-Dūrī, ia berkata: telah menceritakan kepada kami "
        "‘Abdullāh bin Yazīd, ia berkata: telah menceritakan kepada kami Ḥaiwah bin Syuraiḥ dari Abū al-Aswad dari "
        "‘Urwah dari ‘Āisyah radhiyallāhu ‘anhā, ia berkata: “Rasūlullāh ﷺ ditanya pada waktu Perang Tabuk tentang "
        "sutrah (pembatas) orang yang shalat, maka beliau bersabda: ‘Seperti kayu sandaran pelana unta.’”"
    ),
    1111: (
        "Telah mengabarkan kepada kami Isḥāq bin Ibrāhīm, ia berkata: telah memberitakan kepada kami Abū Mu‘āwiyah "
        "dari al-A‘masy dari Sa‘d bin ‘Ubaidah dari al-Mustaurid bin al-Aḥnaf dari Ṣilah bin Zufar dari Ḥudzaifah, "
        "ia berkata: “Aku pernah shalat bersama Rasūlullāh ﷺ, lalu beliau rukuk dan membaca dalam rukuknya: "
        "‘Subḥāna rabbiyal-‘aẓīm’ (Mahasuci Rabbku Yang Mahaagung), dan dalam sujudnya beliau membaca: "
        "‘Subḥāna rabbiyal-a‘lā’ (Mahasuci Rabbku Yang Mahatinggi).”"
    ),
    1911: (
        "Telah mengabarkan kepada kami Maḥmūd bin Ghailān, ia berkata: telah menceritakan kepada kami Abū Dāwud dan "
        "Syabābah, keduanya berkata: telah menceritakan kepada kami Syu‘bah dari Khulaid bin Ja‘far, ia mendengar "
        "Abū Naḍrah dari Abū Sa‘īd, ia berkata: Rasūlullāh ﷺ bersabda: “Sebaik-baik wewangian adalah minyak kesturi "
        "(misk).”"
    ),
    3365: (
        "Telah mengabarkan kepada kami ‘Ubaidullāh bin Sa‘īd, ia berkata: telah menceritakan kepada kami Ibnu Idrīs "
        "dari Mis‘ar dari Qatādah dari Zurārah bin Aufā dari Abū Hurairah, ia berkata: Rasūlullāh ﷺ bersabda: "
        "“Sesungguhnya Allah ‘Azza wa Jalla memaafkan bagi umatku apa yang dibisikkan dan dibicarakan oleh "
        "jiwa-jiwa mereka, selama mereka belum mengamalkannya atau mengucapkannya.”"
    ),
    4171: (
        "Telah mengabarkan kepada kami Isḥāq bin Ibrāhīm, ia berkata: telah memberitakan kepada kami ‘Abdurrazzāq, "
        "telah menceritakan kepada kami Ma‘mar dari Yaḥyā bin Abī Katsīr, ia berkata: telah menceritakan kepadaku "
        "Abū Katsīr bahwa ia mendengar Abū Hurairah berkata: Rasūlullāh ﷺ bersabda: “Apabila salah seorang di antara "
        "kalian menjual kambing atau unta perahan, maka janganlah ia melakukan taṣriyah (menahan susunya agar tampak "
        "banyak).”"
    ),
    4573: (
        "Telah mengabarkan kepada kami ‘Imrān bin Bakkār, ia berkata: telah menceritakan kepada kami Bisyr bin Syu‘aib, "
        "ia berkata: ayahku mengabarkan kepadaku dari az-Zuhrī dari ‘Urwah dari ‘Āisyah, ia berkata: Seorang wanita "
        "meminjam perhiasan atas nama orang-orang yang dikenal padahal ia sendiri tidak dikenal, lalu ia menjual "
        "perhiasan itu dan mengambil harganya. Maka ia dibawa kepada Rasūlullāh ﷺ, lalu keluarganya meminta bantuan "
        "kepada Usāmah bin Zaid dan ia berbicara kepada Rasūlullāh ﷺ tentang wanita itu. Berubahlah raut wajah "
        "Rasūlullāh ﷺ ketika Usāmah berbicara kepada beliau, lalu beliau bersabda kepadanya: “Apakah engkau hendak "
        "memberikan syafaat (keringanan) dalam salah satu hukum had dari hukum-hukum Allah?” Usāmah berkata: "
        "“Mohonkanlah ampunan untukku, wahai Rasūlullāh.” Kemudian pada sore harinya Rasūlullāh ﷺ berdiri dan "
        "memuji Allah ‘Azza wa Jalla dengan pujian yang layak bagi-Nya, lalu bersabda: “Amma ba‘du, sesungguhnya "
        "yang membinasakan umat-umat sebelum kalian adalah apabila orang terpandang di antara mereka mencuri mereka "
        "membiarkannya, dan apabila orang lemah di antara mereka mencuri mereka menegakkan hukum had atasnya. Demi "
        "Dzat yang jiwa Muḥammad berada di tangan-Nya, seandainya Fāṭimah binti Muḥammad mencuri, niscaya aku potong "
        "tangannya.” Kemudian beliau memotong tangan wanita tersebut."
    ),
    5152: (
        "Telah mengabarkan kepada kami Muḥammad bin ‘Abdil-A‘lā, ia berkata: telah menceritakan kepada kami "
        "al-Mu‘tamir, ia berkata: aku mendengar Isḥāq — yaitu Ibnu Suwaid — berkata: telah menceritakan kepadaku "
        "Mu‘ādzah dari ‘Āisyah, bahwa Rasūlullāh ﷺ melarang nabīdz (rendaman) dalam wadah naqīr, muqayyar, dubbā’, "
        "dan ḥantam. Dalam hadis Ibnu ‘Ulayyah, Isḥāq berkata: dan Hunaidah menyebutkan dari ‘Āisyah seperti hadis "
        "Mu‘ādzah dan ia menyebut jirār (tempayan). Aku bertanya kepada Hunaidah: “Apakah engkau mendengarnya "
        "menyebutkan jirār?” Ia menjawab: “Ya.”"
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
            elif hid in (5053, 13603) and "\n> " in str(h.get("terjemah") or ""):
                h["terjemah"] = h["terjemah"].replace("\n> ", "\n")
                changed = True
                stats["cleaned_quote_prefix"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 11 CORRUPTED TERJEMAH FIX SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")


if __name__ == "__main__":
    main()
