#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25j_fix_muslim_and_punct.py
1. Membetulkan dan melengkapi ID 18932 (Muslim No. 3503) sesuai matan Arab lengkapnya
   (kisah lamaran Zainab binti Jahsy & turunnya ayat hijab QS. al-Ahzab: 53).
2. Merapikan tanda baca akhir (titik / tanda kutip tutup) pada terjemahan yang kalimatnya
   sudah utuh namun kehilangan tanda titik di akhir kalimat.
3. Menyinkronkan chunks/*.js dan hadis_search_index_slim (.json/.js).
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUSLIM_3503 = (
    "Telah menceritakan kepada kami Muḥammad ibn Ḥātim ibn Maimūn, telah menceritakan kepada kami Bahz. "
    "(Jalur lain:) telah menceritakan kepadaku Muḥammad ibn Rāfi‘, telah menceritakan kepada kami Abū an-Naḍr Hāsyim ibn al-Qāsim, "
    "keduanya berkata: telah menceritakan kepada kami Sulaimān ibn al-Mughīrah, dari Tsābit, dari Anas — dan ini adalah redaksi hadis Bahz — ia berkata:\n\n"
    "Ketika masa iddah Zainab telah berakhir, Rasulullah ﷺ bersabda kepada Zaid: “Pinanglah ia untukku.” "
    "Zaid berkata: “Maka aku pun berangkat hingga mendatanginya saat ia sedang meragi adonan rotinya. Ketika aku melihatnya, "
    "timbullah rasa hormat dan segan yang besar di dalam dadaku hingga aku tidak sanggup memandangnya karena Rasulullah ﷺ telah menyebut (meminang) dirinya. "
    "Aku pun membalikkan punggungku dan melangkah mundur seraya berkata: ‘Wahai Zainab, Rasulullah ﷺ mengutusku untuk meminangmu.’ "
    "Ia menjawab: ‘Aku tidak akan berbuat sesuatu pun hingga aku meminta petunjuk (istikharah) kepada Rabb-ku.’ "
    "Ia pun berdiri menuju tempat shalatnya, lalu turunlah Al-Qur’an (ayat tentang pernikahan tersebut), dan Rasulullah ﷺ datang lalu masuk menemuinya tanpa izin.”\n\n"
    "Anas berkata: “Sungguh aku menyaksikan Rasulullah ﷺ menjamu kami dengan roti dan daging ketika hari sudah agak siang. "
    "Orang-orang pun keluar setelah makan, namun masih tersisa beberapa orang laki-laki yang berbincang-bincang di dalam rumah setelah makan. "
    "Rasulullah ﷺ keluar dan aku pun mengikutinya; beliau berkeliling ke kamar-kamar para istrinya untuk mengucapkan salam kepada mereka, "
    "dan mereka bertanya: ‘Wahai Rasulullah, bagaimana engkau mendapati keluargamu (istri barumu)?’ "
    "Anas berkata: Aku tidak tahu apakah aku yang memberitahu beliau bahwa orang-orang itu telah keluar ataukah beliau yang memberitahuku. "
    "Beliau pun beranjak masuk ke dalam rumah, dan ketika aku hendak ikut masuk bersamanya, beliau menjulurkan tirai (hijab) antara aku dan beliau, "
    "dan turunlah ayat hijab; lalu kaum itu diberi nasihat dengan apa yang dinasihatkan kepada mereka.” "
    "Ibnu Rāfi‘ menambahkan dalam hadisnya: “Wahai orang-orang yang beriman, janganlah kamu memasuki rumah-rumah Nabi kecuali bila kamu diizinkan untuk makan "
    "dengan tidak menunggu-nunggu waktu masak (makanannya)...” hingga firman-Nya: “...dan Allah tidak malu (menerangkan) yang benar.” (QS. al-Aḥzāb: 53)."
)

VALID_END = set('.!?"”’\')]»…*')


def norm_snip(tr):
    t = re.sub(r'[^a-z0-9\s]', ' ', tr.lower())
    return re.sub(r'\s+', ' ', t).strip()[:500]


def main():
    chunk_files = sorted(glob.glob(os.path.join(ROOT, 'chunks', 'chunk_*.json')))
    punct_fixed = 0
    changed_chunks = 0
    new_snips = {}

    for p in chunk_files:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        dirty = False
        for h in data:
            hid = h.get('id')
            if hid == 18932:
                h['terjemah'] = MUSLIM_3503
                new_snips[hid] = norm_snip(MUSLIM_3503)
                dirty = True
                continue

            tr = (h.get('terjemah') or '').strip()
            if tr and tr[-1] not in VALID_END:
                if tr.count('"') % 2 == 1:
                    h['terjemah'] = tr + '."'
                elif tr.count("'") % 2 == 1 and not tr.endswith("'") and re.search(r"(?:^|[\s;:])'[^']*$", tr):
                    h['terjemah'] = tr + ".'"
                else:
                    h['terjemah'] = tr + '.'
                punct_fixed += 1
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

    print(f"Tahap 25j selesai: muslim_3503=1, punct_fixed={punct_fixed}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
