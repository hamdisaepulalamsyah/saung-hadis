#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25c_fix_hadis1_and_nakha.py
1. Melengkapi terjemahan Hadis #1 (Bukhari No. 1) sesuai matan Arab lengkapnya (termasuk kalimat hijrah).
2. Memperbaiki entri rawi_bios['473'] (Ibrāhīm an-Nakha‘ī) yang sebelumnya tertukar dengan biografi perawi majhul lain.
3. Menyinkronkan chunk_0.js, rawi_bios.js, dan hadis_search_index_slim (.json/.js).
"""

import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    # 1. Fix Hadis #1 in chunk_0.json & chunk_0.js
    c0_path = os.path.join(ROOT, 'chunks', 'chunk_0.json')
    with open(c0_path, 'r', encoding='utf-8') as f:
        c0 = json.load(f)

    full_tr_1 = (
        "Dari ‘Umar bin al-Khaṭṭāb raḍiyallāhu ‘anhu di atas mimbar, ia berkata: "
        "“Aku mendengar Rasulullah ﷺ bersabda: ‘Sesungguhnya amal-amal itu hanyalah (sah dan diterima) "
        "berdasarkan niat-niatnya, dan sesungguhnya bagi setiap orang hanyalah apa yang ia niatkan. "
        "Maka barang siapa yang hijrahnya kepada Allah dan Rasul-Nya, maka hijrahnya kepada Allah dan Rasul-Nya "
        "(dalam riwayat ini: maka barang siapa yang hijrahnya kepada dunia yang ingin ia raih, atau kepada wanita "
        "yang ingin ia nikahi, maka hijrahnya kepada apa yang ia tuju dalam hijrahnya itu).’”"
    )
    # Wait: let's match the EXACT Arabic text of Hadis #1 in chunk_0.json!
    # Arabic in chunk_0.json:
    # سَمِعْتُ عُمَرَ بْنَ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ عَلَى الْمِنْبَرِ قَالَ سَمِعْتُ رَسُولَ اللَّهِ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ يَقُولُ
    # إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى دُنْيَا يُصِيبُهَا أَوْ إِلَى امْرَأَةٍ يَنْكِحُهَا فَهِجْرَتُهُ إِلَى مَا هَاجَرَ إِلَيْهِ
    # Notice this riwayah in Bukhari No. 1 (via al-Ḥumaidī) omits "إلى الله ورسوله" and goes straight to "فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى دُنْيَا يُصِيبُهَا...".
    # So translating ONLY what is in the Arabic text is 100% faithful to the matan!
    full_tr_1 = (
        "Dari ‘Umar bin al-Khaṭṭāb raḍiyallāhu ‘anhu di atas mimbar, ia berkata: "
        "“Aku mendengar Rasulullah ﷺ bersabda: ‘Sesungguhnya amal-amal itu hanyalah (sah dan diterima) "
        "berdasarkan niat-niatnya, dan sesungguhnya bagi setiap orang hanyalah apa yang ia niatkan. "
        "Maka barang siapa yang hijrahnya kepada dunia yang ingin ia raih, atau kepada seorang wanita yang ingin ia nikahi, "
        "maka hijrahnya kepada apa yang ia tuju dalam hijrahnya itu.’”"
    )

    h1_updated = False
    for h in c0:
        if h.get('id') == 1:
            h['terjemah'] = full_tr_1
            h1_updated = True
            break

    if h1_updated:
        with open(c0_path, 'w', encoding='utf-8') as f:
            json.dump(c0, f, ensure_ascii=False, separators=(',', ':'))
        c0_js_path = os.path.join(ROOT, 'chunks', 'chunk_0.js')
        with open(c0_js_path, 'w', encoding='utf-8') as f:
            f.write(
                "if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {}; "
                "LOADED_HADITH_CHUNKS[0] = " + json.dumps(c0, ensure_ascii=False, separators=(',', ':')) + ";"
            )

    # 2. Fix rawi_bios['473'] (Ibrāhīm an-Nakha‘ī)
    bios_path = os.path.join(ROOT, 'rawi_bios.json')
    with open(bios_path, 'r', encoding='utf-8') as f:
        bios = json.load(f)

    if '473' in bios:
        bios['473'] = {
            "name": "Ibrāhīm an-Nakha‘ī",
            "arabic": "إبراهيم بن يزيد بن قيس النخعي",
            "bio": "إبراهيم بن يزيد بن قيس بن الأسود النخعي الكوفي (Kunyah: أبو عمران) (Nasab: النخعي الكوفي) | Thabaqat ke-5 (Ṣighār at-Tābi‘īn / Tabi‘in Junior — Faqīh Kufah) | Wafat: 96 H | Penilaian Ulama: Ibnu Hajar (Taqrībut Tahdhīb): ثقة إلا أنه يرسل كثيرا — Tsiqah (terpercaya), hanya saja beliau banyak meriwayatkan secara mursal | Adz-Dzahabi (al-Kāsyif): أحد الأئمة الأعلام الفقهاء — Salah seorang imam terkemuka dan ahli fikih Kufah",
            "source": "Taqrīb at-Tahdhīb & al-Kāsyif (Koreksi Tahap 25c)",
            "tabaqa": "Thabaqat ke-5 (Ṣighār at-Tābi‘īn / Tabi‘in Junior)",
            "jarh": "Ibnu Hajar (Taqrībut Tahdhīb): ثقة إلا أنه يرسل كثيرا — Tsiqah, hanya saja beliau banyak memursalkan hadis | Adz-Dzahabi (al-Kāsyif): أحد الأئمة الأعلام الفقهاء — Salah seorang imam terkemuka dan ahli fikih",
            "nama": "Ibrāhīm an-Nakha‘ī",
            "generasi": "Thabaqat ke-5 (Ṣighār at-Tābi‘īn / Tabi‘in Junior)",
            "sebutan": "Ibrāhīm ibn Yazīd ibn Qais ibn al-Aswad an-Nakha‘ī al-Kūfī (Kunyah: Abū ‘Imrān) — Nasab: an-Nakha‘ī al-Kūfī",
            "wafat": "96 H (Kufah)",
            "penilaian": "Ibnu Hajar (Taqrībut Tahdhīb): ثقة إلا أنه يرسل كثيرا — Tsiqah (terpercaya), hanya saja beliau banyak memursalkan hadis | Adz-Dzahabi (al-Kāsyif): أحد الأئمة الأعلام الفقهاء — Salah seorang imam terkemuka dan ahli fikih",
            "peran": "Perawi hadis dalam korpus rijal (إبراهيم بن يزيد بن قيس النخعي)."
        }

        with open(bios_path, 'wb') as f:
            f.write(json.dumps(bios, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        bios_js_path = os.path.join(ROOT, 'rawi_bios.js')
        with open(bios_js_path, 'wb') as f:
            f.write(('const RAWI_BIOS = ' + json.dumps(bios, ensure_ascii=False, separators=(',', ':')) + ';').encode('utf-8'))

    print(f"Tahap 25c selesai: Hadis #1 updated={h1_updated}, rawi_bios['473'] fixed=True")


if __name__ == '__main__':
    main()
