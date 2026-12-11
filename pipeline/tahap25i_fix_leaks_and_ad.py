#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25i_fix_leaks_and_ad.py
1. Membersihkan 3 kebocoran prompt LLM terakhir di Sunan an-Nasa'i (IDs: 2681, 2911, 4625)
   dan menggantinya dengan terjemahan akurat langsung dari matan Arab.
2. Menutup tanda baca 3 hadis Abu Dawud (IDs: 39390, 39724, 39774).
3. Menyinkronkan chunks/*.js dan hadis_search_index_slim (.json/.js).
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXES = {
    2681: (
        "Telah mengabarkan kepada kami Muḥammad ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Khālid, "
        "ia berkata: telah menceritakan kepada kami Syu‘bah, ia berkata: telah mengabarkan kepadaku Qais ibn Muslim, "
        "ia berkata: aku mendengar Ṭāriq ibn Syihāb berkata: Abū Mūsā berkata:\n\n"
        "Aku datang dari Yaman sementara Nabi ﷺ sedang singgah di al-Baṭḥā’ saat beliau berhaji. Beliau bertanya: “Apakah engkau berhaji?” "
        "Aku menjawab: “Ya.” Beliau bertanya: “Bagaimana engkau mengucapkan talbiyah?” Aku menjawab: “Aku mengucapkan: *Labbaika bi ihlālin ka ihlālin Nabī ﷺ* "
        "(Aku memenuhi panggilan-Mu dengan niat ihram sebagaimana ihram Nabi ﷺ).” Beliau bersabda: “Thawaflah di Baitullah, bersa‘ilah antara Shafa dan Marwah, lalu bertahallullah.” "
        "Maka aku pun melakukannya, kemudian aku mendatangi seorang wanita lalu ia menyisir/membersihkan kepalaku. "
        "Aku pun biasa berfatwa kepada orang-orang dengan hal itu hingga tiba masa kekhalifahan ‘Umar. Seseorang berkata kepadanya: "
        "“Wahai Abū Mūsā, tahanlah sebagian fatwamu, karena engkau tidak mengetahui apa yang telah ditetapkan Amirul Mukminin dalam manasik sepeninggalmu.” "
        "Abū Mūsā berkata: “Wahai sekalian manusia, siapa saja yang pernah kami beri fatwa, hendaklah ia menunggu dengan tenang, karena Amirul Mukminin akan datang kepada kalian; "
        "maka ikutilah beliau.” ‘Umar berkata: “Jika kita mengambil Kitabullah, sesungguhnya Allah memerintahkan kita untuk menyempurnakan (haji dan umrah); "
        "dan jika kita mengambil sunnah Nabi ﷺ, sesungguhnya Nabi ﷺ tidak bertahallul hingga hewan hadyu sampai di tempat penyembelihannya.”"
    ),
    2911: (
        "Telah mengabarkan kepada kami Muḥammad ibn ‘Abdillāh ibn al-Ḥakam, dari Syu‘aib, ia berkata: telah memberitakan kepada kami al-Laits, "
        "dari Ibnu al-Hād, dari Ja‘far ibn Muḥammad, dari ayahnya, dari Jābir, ia berkata:\n\n"
        "Rasulullah ﷺ melakukan thawaf di Baitullah sebanyak tujuh putaran: beliau berlari-lari kecil (ramal) pada tiga putaran pertama dan berjalan biasa pada empat putaran sisanya. "
        "Kemudian beliau berdiri di dekat Maqam Ibrahim lalu shalat dua rakaat dan membaca ayat: *“Wattakhidzū min maqāmi Ibrāhīma muṣallā”* "
        "(Dan jadikanlah sebagian maqam Ibrahim sebagai tempat shalat — QS. al-Baqarah: 125) dengan mengeraskan suaranya agar didengar oleh orang-orang. "
        "Setelah itu beliau beranjak lalu menyentuh (istilām) Hajar Aswad, kemudian pergi menuju Shafa seraya bersabda: “Kita memulai dengan apa yang Allah mulai dengannya.” "
        "Beliau memulai dari Shafa, naik ke atasnya hingga tampak Baitullah, lalu mengucapkan sebanyak tiga kali: "
        "“Lā ilāha illallāhu waḥdahū lā syarīka lah, lahul mulku wa lahul ḥamdu yuḥyī wa yumītu wa huwa ‘alā kulli syai’in qadīr,” "
        "serta bertakbir dan memuji Allah, lalu berdoa sesuai yang ditakdirkan untuk beliau. Kemudian beliau turun dengan berjalan hingga kakinya sampai di dasar lembah, "
        "lalu berlari-lari kecil hingga kakinya kembali mendaki, kemudian berjalan hingga tiba di Marwah lalu naik ke atasnya. Ketika Baitullah tampak olehnya, "
        "beliau mengucapkan: “Lā ilāha illallāhu waḥdahū lā syarīka lah, lahul mulku wa lahul ḥamdu wa huwa ‘alā kulli syai’in qadīr” sebanyak tiga kali, "
        "lalu berdzikir, bertasbih, memuji Allah, dan berdoa di atasnya sesuai kehendak Allah. Beliau melakukan hal itu hingga selesai dari sa‘i (thawaf antara Shafa dan Marwah)."
    ),
    4625: (
        "Telah mengabarkan kepada kami Ḥumaid ibn Mas‘adah, ia berkata: telah menceritakan kepada kami ‘Abdul Wārits, "
        "ia berkata: telah menceritakan kepada kami al-Jurairī, dari ‘Abdullāh ibn Buraidah, ia berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Sesungguhnya sebaik-baik bahan yang kalian gunakan untuk mengubah warna uban adalah *al-ḥinnā’* (inai/pacar) dan *al-katam* (sejenis tumbuhan pewarna).”"
    ),
    39390: (
        "Telah menceritakan kepada kami al-Ḥasan ibn ‘Alī, telah menceritakan kepada kami Ḥajjāj ibn al-Minhāl, ia berkata: "
        "aku mendengar Ḥammād ibn Salamah menafsirkan hadis “Setiap anak dilahirkan di atas fitrah”, ia berkata: "
        "“Menurut kami, hal ini merujuk pada perjanjian yang Allah ambil dari mereka saat berada di tulang sulbi para ayah mereka, ketika Dia berfirman: "
        "‘Bukankah Aku ini Tuhanmu?’ Mereka menjawab: ‘Betul (Engkau Tuhan kami).’ (QS. al-A‘rāf: 172).”"
    ),
    39724: (
        "Telah menceritakan kepada kami Aḥmad ibn Yūnus, telah menceritakan kepada kami Zuhair, telah menceritakan kepada kami ‘Ubaidullāh ibn ‘Umar, "
        "dari Sa‘īd ibn Abī Sa‘īd al-Maqburī, dari ayahnya, dari Abū Hurairah, ia berkata: Rasulullah ﷺ bersabda: "
        "“Apabila salah seorang di antara kalian hendak berbaring di tempat tidurnya, hendaklah ia mengibaskan tempat tidurnya dengan bagian dalam kain sarungnya, "
        "karena ia tidak mengetahui apa yang terjadi di atasnya sepeninggalnya. Kemudian hendaklah ia berbaring di atas sisi kanannya, lalu mengucapkan: "
        "‘Bismika Rabbī waḍa‘tu janbī wa bika arfa‘uhū, in amsakta nafsī farḥamhā, wa in arsaltahā faḥfaẓhā bimā taḥfaẓu bihī ‘ibādakaṣ ṣāliḥīn’ "
        "(Dengan nama-Mu wahai Tuhanku aku meletakkan lambungku dan dengan nama-Mu aku mengangkatnya; jika Engkau menahan jiwaku maka rahmatilah ia, "
        "dan jika Engkau melepaskannya maka jagalah ia sebagaimana Engkau menjaga hamba-hamba-Mu yang saleh).”"
    ),
    39774: (
        "Telah menceritakan kepada kami Qutaibah ibn Sa‘īd dan Musaddad secara makna, keduanya berkata: telah menceritakan kepada kami Ja‘far ibn Sulaimān, "
        "dari Tsābit, dari Anas, ia berkata: “Kami pernah kehujanan bersama Rasulullah ﷺ, lalu Rasulullah ﷺ keluar dan menyingsingkan pakaiannya hingga terkena air hujan. "
        "Kami pun bertanya: ‘Wahai Rasulullah, mengapa engkau melakukan hal ini?’ Beliau menjawab: ‘Karena hujan ini baru saja datang dari Rabb-nya.’”"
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

    print(f"Tahap 25i selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
