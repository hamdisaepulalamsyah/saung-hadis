#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25d_fix_batch1_translations.py
Melengkapi dan membetulkan terjemahan 10 hadis Batch 1 (ID: 29, 36, 37, 40, 9185, 12129, 12172, 12256, 12276, 13113)
secara akurat langsung mengacu pada matan Arab dan komentar Imam at-Tirmidzi di chunks/.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXES = {
    29: (
        "Telah menceritakan kepada kami Abū Bakr Muḥammad ibn Zanjawaih al-Baghdādī dan lebih dari satu orang perawi, "
        "ia berkata: telah menceritakan kepada kami al-Ḥusain ibn Muḥammad, telah menceritakan kepada kami Sulaimān ibn Qarm, "
        "dari Abū Yaḥyā al-Qattāt, dari Mujāhid, dari Jābir bin ‘Abdillāh raḍiyallāhu ‘anhumā, ia berkata: "
        "Rasulullah ﷺ bersabda: “Kunci surga adalah shalat, dan kunci shalat adalah bersuci (wudhu).”"
    ),
    36: (
        "Telah menceritakan kepada kami Hannād, telah menceritakan kepada kami ‘Abdah ibn Sulaimān, "
        "dari ‘Ubaidullāh ibn ‘Umar, dari Muḥammad ibn Yaḥyā ibn Ḥabbān, dari pamannya Wāsi‘ ibn Ḥabbān, dari Ibnu ‘Umar, ia berkata: "
        "“Suatu hari aku naik ke atas rumah Ḥafṣah, lalu aku melihat Nabi ﷺ sedang menunaikan hajatnya dengan menghadap ke arah Syam dan membelakangi Ka‘bah.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih.”"
    ),
    37: (
        "Telah menceritakan kepada kami ‘Alī ibn Ḥujr, telah mengabarkan kepada kami Syarīk, dari al-Miqdām ibn Syuraiḥ, "
        "dari ayahnya, dari ‘Ā’isyah, ia berkata: “Barang siapa menceritakan kepada kalian bahwa Nabi ﷺ biasa buang air kecil sambil berdiri, "
        "maka janganlah kalian membenarkannya. Beliau tidaklah buang air kecil kecuali sambil duduk.”\n\n"
        "Ia berkata: “Dalam bab ini terdapat riwayat dari ‘Umar, Buraidah, dan ‘Abdurraḥmān ibn Ḥasanah.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ‘Ā’isyah adalah riwayat terbaik dan paling sahih dalam bab ini. "
        "Adapun hadis ‘Umar hanya diriwayatkan melalui jalur ‘Abdul Karīm ibn Abil Mukhāriq, dari Nāfi‘, dari Ibnu ‘Umar, dari ‘Umar, ia berkata: "
        "‘Nabi ﷺ melihatku saat aku buang air kecil sambil berdiri, lalu beliau bersabda: Wahai ‘Umar, janganlah engkau buang air kecil sambil berdiri; "
        "maka aku tidak pernah buang air kecil sambil berdiri lagi setelah itu.’ "
        "Abū ‘Īsā berkata: Hadis ini dimarfū‘kan oleh ‘Abdul Karīm ibn Abil Mukhāriq, sedangkan ia adalah perawi yang ḍa‘īf di sisi ahli hadis; "
        "Ayyūb as-Sakhtiyānī menḍa‘īfkannya dan memperbincangkannya. Sementara ‘Ubaidullāh meriwayatkan dari Nāfi‘, dari Ibnu ‘Umar, ia berkata: "
        "‘Umar raḍiyallāhu ‘anhu berkata: ‘Aku tidak pernah buang air kecil sambil berdiri sejak aku masuk Islam’ — dan riwayat ini lebih sahih daripada hadis ‘Abdul Karīm. "
        "Adapun hadis Buraidah dalam masalah ini tidak mahfūẓ (tidak terjaga). Makna larangan buang air kecil sambil berdiri adalah sebagai adab (ta’dīb), bukan pengharaman. "
        "Dan telah diriwayatkan dari ‘Abdullāh ibn Mas‘ūd, ia berkata: ‘Sesungguhnya termasuk sikap kasar (jafā’) adalah engkau buang air kecil sambil berdiri.’”"
    ),
    40: (
        "Telah menceritakan kepada kami Muḥammad ibn Abī ‘Umar al-Makkī, telah menceritakan kepada kami Sufyān ibn ‘Uyainah, "
        "dari Ma‘mar, dari Yaḥyā ibn Abī Katsīr, dari ‘Abdullāh ibn Abī Qatādah, dari ayahnya, "
        "bahwa Nabi ﷺ melarang seorang laki-laki menyentuh kemaluannya dengan tangan kanannya.\n\n"
        "Dalam bab ini terdapat riwayat dari ‘Ā’isyah, Salmān, Abū Hurairah, dan Sahl ibn Ḥunaif. "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih. Nama Abū Qatādah al-Anṣārī adalah al-Ḥārits ibn Rib‘ī. "
        "Hal ini diamalkan oleh mayoritas ulama; mereka memakruhkan beristinja’ dengan tangan kanan.”"
    ),
    9185: (
        "Telah menceritakan kepada kami Sulaimān ibn Ḥarb, telah menceritakan kepada kami Syu‘bah, dari ‘Amr ibn Murrah, "
        "dari Abū Wā’il, dari ‘Abdullāh raḍiyallāhu ‘anhu, ia berkata: Aku bertanya, “Apakah engkau benar-benar mendengar ini dari ‘Abdullāh?” "
        "Ia menjawab, “Ya.” Dan ia memarfū‘kannya (kepada Nabi ﷺ), beliau bersabda: "
        "“Tidak ada seorang pun yang lebih pencemburu (ghairah) daripada Allah; oleh karena itu Dia mengharamkan segala perbuatan keji, baik yang tampak maupun yang tersembunyi. "
        "Dan tidak ada seorang pun yang lebih menyukai pujian daripada Allah; oleh karena itu Dia memuji diri-Nya sendiri.”"
    ),
    12129: (
        "Telah menceritakan kepada kami al-Anṣārī, telah menceritakan kepada kami Ma‘n, telah menceritakan kepada kami Mālik ibn Anas, "
        "dari Ibnu Syihāb, dari Ibnu Ukaimah al-Laitsī, dari Abū Hurairah, bahwa Rasulullah ﷺ selesai dari shalat yang beliau mengeraskan bacaan di dalamnya, "
        "lalu beliau bertanya: “Apakah ada salah seorang di antara kalian yang tadi membaca bersamaku?” Seorang laki-laki menjawab: “Ya, wahai Rasulullah.” "
        "Beliau bersabda: “Aku berkata dalam hati, mengapa aku diganggu dalam membaca Al-Qur’an?” "
        "Perawi berkata: “Maka orang-orang pun berhenti membaca bersama Rasulullah ﷺ pada shalat-shalat yang beliau mengeraskan bacaannya sejak mereka mendengar hal itu dari Rasulullah ﷺ.”\n\n"
        "Dalam bab ini terdapat riwayat dari Ibnu Mas‘ūd, ‘Imrān ibn Ḥuṣain, dan Jābir ibn ‘Abdillāh. "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan. Nama Ibnu Ukaimah al-Laitsī adalah ‘Umārah, dan ada yang mengatakan ‘Amr ibn Ukaimah. "
        "Sebagian murid az-Zuhrī meriwayatkan hadis ini dan menyebutkan kalimat: az-Zuhrī berkata, ‘Orang-orang berhenti membaca ketika mereka mendengar hal itu dari Rasulullah ﷺ.’ "
        "Dalam hadis ini tidak ada alasan yang mematahkan pendapat orang yang memandang wajibnya membaca di belakang imam, karena Abū Hurairah sendiri yang meriwayatkan hadis ini dari Nabi ﷺ, "
        "dan Abū Hurairah pula yang meriwayatkan dari Nabi ﷺ bahwa beliau bersabda: ‘Barang siapa shalat tanpa membaca Ummul Qur’ān (al-Fātiḥah), maka shalatnya kurang (khidāj), tidak sempurna.’ "
        "Ketika pembawa hadis bertanya kepadanya: ‘Sesungguhnya terkadang aku berada di belakang imam,’ ia menjawab: ‘Bacalah al-Fātiḥah di dalam dirimu (secara lirih).’ "
        "Mayoritas ahli hadis memilih agar makmum tidak membaca ketika imam mengeraskan bacaan dan hendaknya memanfaatkan jeda diam (saktah) imam. "
        "Para ulama berbeda pendapat tentang membaca di belakang imam: mayoritas ulama dari kalangan sahabat Nabi ﷺ, tabi‘in, dan generasi setelah mereka berpendapat membaca di belakang imam — "
        "ini adalah pendapat Mālik ibn Anas, ‘Abdullāh ibn al-Mubārak, asy-Syāfi‘ī, Aḥmad, dan Isḥāq — sementara sebagian ulama Kufah tidak mewajibkannya dan sebagian lainnya sangat menekankan kewajiban membaca al-Fātiḥah baik shalat sendiri maupun di belakang imam.”"
    ),
    12172: (
        "Telah menceritakan kepada kami Maḥmūd ibn Ghailān, telah menceritakan kepada kami Syabābah ibn Sawwār, "
        "dari Syu‘bah, dari Nu‘aim ibn Abī Hind, dari Abū Wā’il, dari Masrūq, dari ‘Ā’isyah, ia berkata: "
        "“Rasulullah ﷺ shalat di belakang Abū Bakar dalam sakit yang menyebabkan wafatnya, dalam keadaan duduk.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ‘Ā’isyah ini adalah hadis hasan sahih gharib. "
        "Diriwayatkan pula dari ‘Ā’isyah dari Nabi ﷺ bahwa beliau bersabda: ‘Apabila imam shalat sambil duduk, maka shalatlah kalian sambil duduk.’ "
        "Diriwayatkan pula darinya bahwa Nabi ﷺ keluar saat sakitnya ketika Abū Bakar sedang mengimami manusia, lalu beliau shalat di samping Abū Bakar sehingga orang-orang bermakmum kepada Abū Bakar dan Abū Bakar bermakmum kepada Nabi ﷺ. "
        "Dan diriwayatkan pula dari ‘Ā’isyah serta Anas ibn Mālik bahwa Nabi ﷺ shalat di belakang Abū Bakar dalam keadaan duduk.”"
    ),
    12256: (
        "Telah menceritakan kepada kami Qutaibah, telah menceritakan kepada kami al-Laits ibn Sa‘d, dari Yazīd ibn Abī Ḥabīb, "
        "dari ‘Abdullāh ibn Rāsyid az-Zaufī, dari ‘Abdullāh ibn Abī Murrah az-Zaufī, dari Khārijah ibn Ḥudzāfah, ia berkata: "
        "Rasulullah ﷺ keluar menemui kami lalu bersabda: “Sesungguhnya Allah telah menganugerahkan kepada kalian satu shalat yang lebih baik bagi kalian daripada unta merah, "
        "yaitu shalat witir; Allah menjadikannya untuk kalian di antara shalat Isya hingga terbitnya fajar.”\n\n"
        "Dalam bab ini terdapat riwayat dari Abū Hurairah, ‘Abdullāh ibn ‘Amr, Buraidah, dan Abū Baṣrah al-Ghifārī sahabat Rasulullah ﷺ. "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis Khārijah ibn Ḥudzāfah ini gharib; kami tidak mengetahuinya kecuali dari hadis Yazīd ibn Abī Ḥabīb. "
        "Sebagian ahli hadis keliru dalam hadis ini dengan menyebut ‘Abdullāh ibn Rāsyid az-Zuraqī, dan itu keliru. "
        "Nama Abū Baṣrah al-Ghifārī adalah Ḥumail ibn Baṣrah (ada yang menyebut Jumail ibn Baṣrah, namun tidak sahih), "
        "sedangkan Abū Baṣrah al-Ghifārī yang lain yang meriwayatkan dari Abū Dzarr adalah keponakan Abū Dzarr.”"
    ),
    12276: (
        "Telah menceritakan kepada kami Qutaibah, telah menceritakan kepada kami Mālik ibn Anas, "
        "dari Abū Bakr ibn ‘Umar ibn ‘Abdirraḥmān, dari Sa‘īd ibn Yasār, ia berkata: "
        "“Aku pernah berjalan bersama Ibnu ‘Umar dalam suatu perjalanan, lalu aku tertinggal di belakangnya. Ia bertanya: ‘Di mana engkau tadi?’ "
        "Aku menjawab: ‘Aku sedang shalat witir.’ Ia berkata: ‘Bukankah pada diri Rasulullah ﷺ terdapat suri teladan bagimu? "
        "Aku pernah melihat Rasulullah ﷺ mengerjakan shalat witir di atas kendaraannya.’”\n\n"
        "Ia berkata: “Dalam bab ini terdapat riwayat dari Ibnu ‘Abbās.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis Ibnu ‘Umar ini hadis hasan sahih. Sebagian ulama dari kalangan sahabat Nabi ﷺ dan lainnya berpegang pada hadis ini "
        "dan berpendapat bolehnya seseorang shalat witir di atas kendaraan — ini adalah pendapat asy-Syāfi‘ī, Aḥmad, dan Isḥāq. "
        "Sementara sebagian ulama lain (di antaranya sebagian ulama Kufah) berpendapat seseorang tidak shalat witir di atas kendaraan; jika hendak witir, ia turun lalu shalat di atas tanah.”"
    ),
    13113: (
        "Telah menceritakan kepada kami Aḥmad ibn Manī‘, telah menceritakan kepada kami Husyaim, dari Dāwūd ibn Abī Hind, "
        "dari Abū az-Zubair, dari Jābir, ia berkata: Rasulullah ﷺ bersabda: "
        "“Pemberian seumur hidup (al-‘umrā) itu sah dan berlaku bagi penerimanya, dan pemberian bersyarat kematian (ar-ruqbā) juga sah dan berlaku bagi penerimanya.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan. Sebagian perawi meriwayatkan dari Abū az-Zubair dengan sanad ini dari Jābir secara mauqūf (tidak dimarfū‘kan). "
        "Hadis ini diamalkan oleh sebagian ulama dari kalangan sahabat Nabi ﷺ dan lainnya bahwa ar-ruqbā itu sah sebagaimana al-‘umrā — dan ini pendapat Aḥmad dan Isḥāq. "
        "Sementara sebagian ulama Kufah dan lainnya membedakan antara al-‘umrā dan ar-ruqbā; mereka membolehkan al-‘umrā namun tidak membolehkan ar-ruqbā. "
        "Abū ‘Īsā berkata: Penafsiran ar-ruqbā adalah seseorang berkata: ‘Benda ini untukmu selama engkau hidup; jika engkau wafat sebelumku, maka ia kembali kepadaku.’ "
        "Adapun Aḥmad dan Isḥāq berpendapat bahwa ar-ruqbā sama seperti al-‘umrā: menjadi milik orang yang diberi dan tidak kembali kepada pemberi pertama.”"
    ),
}


def norm_snip(tr):
    t = re.sub(r'[^a-z0-9\s]', ' ', tr.lower())
    return re.sub(r'\s+', ' ', t).strip()[:500]


def main():
    chunk_files = sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')))
    updated = 0
    changed_chunks = 0
    new_snips = {}

    for p in chunk_files:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        dirty = False
        for h in data:
            hid = h.get('id')
            if hid in FIXES:
                h['terjemah'] = FIXES[hid]
                new_snips[hid] = norm_snip(FIXES[hid])
                updated += 1
                dirty = True
        if dirty:
            changed_chunks += 1
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            m = re.match(r'chunk_(\d+)\.json$', os.path.basename(p))
            if m:
                idx = m.group(1)
                js_path = os.path.join(ROOT, 'chunks', f'chunk_{idx}.js')
                js_content = (
                    "if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {}; "
                    f"LOADED_HADITH_CHUNKS[{idx}] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ";"
                )
                with open(js_path, 'w', encoding='utf-8') as f:
                    f.write(js_content)

    # Sync slim search index snippets
    slim_path = os.path.join(ROOT, 'hadis_search_index_slim.json')
    with open(slim_path, 'r', encoding='utf-8') as f:
        slim = json.load(f)
    slim_upd = 0
    for x in slim:
        if x.get('i') in new_snips:
            x['t'] = new_snips[x['i']]
            slim_upd += 1
    raw = json.dumps(slim, ensure_ascii=False, separators=(',', ':'))
    with open(slim_path, 'wb') as f:
        f.write(raw.encode('utf-8'))
    with open(os.path.join(ROOT, 'hadis_search_index_slim.js'), 'wb') as f:
        f.write(('var DYNAMIC_HADIS_INDEX = ' + raw + ';\r\nif (typeof window !== \'undefined\') window.DYNAMIC_HADIS_INDEX = DYNAMIC_HADIS_INDEX;\r\n').encode('utf-8'))

    print(f"Tahap 25d selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
