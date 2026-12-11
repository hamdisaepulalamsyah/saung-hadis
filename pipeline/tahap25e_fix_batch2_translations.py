#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25e_fix_batch2_translations.py
Melengkapi & membetulkan terjemahan 12 hadis Tirmidzi Batch 2:
IDs: 13161, 13195, 13261, 13347, 13524, 13530, 13549, 13644, 13725, 13748, 13950, 13988
secara akurat mengacu langsung pada matan Arab & komentar Imam at-Tirmidzi di chunks/.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXES = {
    13161: (
        "Telah menceritakan kepada kami ‘Alī ibn Ḥujr, telah menceritakan kepada kami Ismā‘īl ibn ‘Ayyāsy, "
        "telah menceritakan kepada kami al-Mutsannā ibn aṣ-Ṣabbāḥ, dari ‘Amr ibn Syu‘aib, dari ayahnya, dari kakeknya, "
        "dari Surāqah ibn Mālik ibn Ju‘syam, ia berkata:\n\n"
        "“Aku pernah hadir ketika Rasulullah ﷺ memberlakukan qishash terhadap seorang ayah karena (membunuh) anaknya, "
        "dan beliau tidak memberlakukan qishash terhadap seorang anak karena ayahnya.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini tidak kami ketahui dari hadis Surāqah kecuali melalui jalur ini, "
        "dan sanadnya tidak sahih. Ismā‘īl ibn ‘Ayyāsy meriwayatkannya dari al-Mutsannā ibn aṣ-Ṣabbāḥ, sedangkan al-Mutsannā ibn aṣ-Ṣabbāḥ dilemahkan dalam hadis. "
        "Hadis ini juga diriwayatkan oleh Abū Khālid al-Aḥmar dari al-Ḥajjāj ibn Arṭāh, dari ‘Amr ibn Syu‘aib, dari ayahnya, dari kakeknya, dari ‘Umar, dari Nabi ﷺ; "
        "dan diriwayatkan pula dari ‘Amr ibn Syu‘aib secara mursal. Dalam hadis ini terdapat keguncangan (iḍṭirāb). "
        "Namun demikian, pengamalan di kalangan para ulama tetap berpegang pada hal ini: seorang ayah apabila membunuh anaknya tidak dibunuh (diqishash) karenanya, "
        "dan apabila menuduh zina (qadzaf) anaknya tidak dikenai had.”"
    ),
    13195: (
        "Telah menceritakan kepada kami Qutaibah, telah menceritakan kepada kami al-Laits, dari Ibnu Syihāb, dengan sanadnya, seperti hadis Mālik secara makna. "
        "Ia berkata: “Dalam bab ini terdapat riwayat dari Abū Bakrah, ‘Ubādah ibn aṣ-Ṣāmit, Abū Hurairah, Abū Sa‘īd, Ibnu ‘Abbās, Jābir ibn Samurah, Hazzāl, "
        "Buraidah, Salamah ibn al-Muḥabbiq, Abū Barzah, dan ‘Imrān ibn Ḥuṣain.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis Abū Hurairah dan Zaid ibn Khālid adalah hadis hasan sahih. Demikian pula Mālik ibn Anas, Ma‘mar, dan lebih dari satu orang "
        "meriwayatkan dari az-Zuhrī, dari ‘Ubaidullāh ibn ‘Abdillāh ibn ‘Utbah, dari Abū Hurairah dan Zaid ibn Khālid, dari Nabi ﷺ. "
        "Dan mereka meriwayatkan dengan sanad ini dari Nabi ﷺ bahwa beliau bersabda: ‘Apabila seorang hamba sahaya perempuan berzina, maka deralah dia; "
        "jika ia berzina pada kali keempat, maka juallah dia walaupun dengan harga seutas tali (ḍafīr).’ "
        "Sufyān ibn ‘Uyainah meriwayatkan dari az-Zuhrī, dari ‘Ubaidullāh, dari Abū Hurairah, Zaid ibn Khālid, dan Syibl, mereka berkata: ‘Kami pernah berada di sisi Nabi ﷺ.’ "
        "Demikianlah Ibnu ‘Uyainah menggabungkan kedua hadis tersebut dari Abū Hurairah, Zaid ibn Khālid, dan Syibl, padahal hadis Ibnu ‘Uyainah itu keliru (wahm); "
        "Sufyān ibn ‘Uyainah keliru dengan memasukkan satu hadis ke dalam hadis lain. Yang sahih adalah riwayat Muḥammad ibn al-Walīd az-Zubaidī, Yūnus ibn Yazīd, dan keponakan az-Zuhrī, "
        "dari az-Zuhrī, dari ‘Ubaidullāh, dari Abū Hurairah dan Zaid ibn Khālid, dari Nabi ﷺ tentang sabda beliau: ‘Apabila seorang hamba sahaya perempuan berzina, maka deralah dia.’ "
        "Sedangkan jalur az-Zuhrī dari ‘Ubaidullāh dari Syibl ibn Khālid dari ‘Abdullāh ibn Mālik al-Ausī dari Nabi ﷺ juga meriwayatkan: ‘Apabila seorang hamba sahaya perempuan berzina...’ "
        "Inilah yang sahih menurut ahli hadis. Syibl ibn Khālid tidak menjumpai Nabi ﷺ; ia hanya meriwayatkan dari ‘Abdullāh ibn Mālik al-Ausī dari Nabi ﷺ. "
        "Adapun riwayat Ibnu ‘Uyainah tidak mahfūẓ (tidak terjaga), dan diriwayatkan darinya bahwa ia menyebut ‘Syibl ibn Ḥāmid’ — itu keliru, yang benar adalah Syibl ibn Khālid (dan ada yang menyebut Syibl ibn Khulaid).”"
    ),
    13261: (
        "Telah menceritakan kepada kami Yūsuf ibn ‘Īsā, telah menceritakan kepada kami Wakī‘, telah menceritakan kepada kami ‘Utsmān ibn Wāqid, "
        "dari Kidām ibn ‘Abdirraḥmān, dari Abū Kibāsy, ia berkata:\n\n"
        "“Aku pernah membawa kambing-kambing muda (jadza‘ah) ke Madinah, lalu kambing-kambing itu tidak laku. Kemudian aku berjumpa dengan Abū Hurairah dan bertanya kepadanya, "
        "maka ia berkata: ‘Aku mendengar Rasulullah ﷺ bersabda: Sebaik-baik hewan kurban adalah domba muda (al-jadza‘ min aḍ-ḍa’n).’ "
        "Maka orang-orang pun langsung berebut membelinya.”\n\n"
        "Dalam bab ini terdapat riwayat dari Ibnu ‘Abbās, Ummu Bilāl binti Hilāl dari ayahnya, Jābir, ‘Uqbah ibn ‘Āmir, dan seorang sahabat Nabi ﷺ. "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis Abū Hurairah ini adalah hadis hasan gharib. Hadis ini juga diriwayatkan dari Abū Hurairah secara mauqūf. "
        "‘Utsmān ibn Wāqid adalah Ibnu Muḥammad ibn Ziyād ibn ‘Abdillāh ibn ‘Umar ibn al-Khaṭṭāb. "
        "Dan hal ini diamalkan oleh para ulama dari kalangan sahabat Nabi ﷺ dan lainnya bahwa domba muda (jadza‘ min aḍ-ḍa’n) sah untuk kurban.”"
    ),
    13347: (
        "Telah menceritakan kepada kami Abū al-Walīd ad-Dimasyqī, telah menceritakan kepada kami al-Walīd ibn Muslim, "
        "telah mengabarkan kepadaku Ibnu Abī Dzi’b, dari Sa‘īd al-Maqburī, dari Abū Murrah maula ‘Aqīl ibn Abī Ṭālib, "
        "dari Ummu Hāni’, bahwa ia berkata: “Aku memberikan jaminan keamanan kepada dua orang iparku.” "
        "Maka Rasulullah ﷺ bersabda: “Kami telah melindungi orang yang engkau beri jaminan keamanan.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih. Hal ini diamalkan oleh para ulama; mereka membolehkan jaminan keamanan yang diberikan oleh seorang perempuan. "
        "Ini adalah pendapat Aḥmad, sedangkan Isḥāq membolehkan jaminan keamanan dari perempuan dan budak. Hadis ini diriwayatkan dari lebih dari satu jalur. "
        "Abū Murrah maula ‘Aqīl ibn Abī Ṭālib — disebut juga maula Ummu Hāni’ — namanya adalah Yazīd. "
        "Diriwayatkan pula dari ‘Umar ibn al-Khaṭṭāb bahwa beliau membolehkan jaminan keamanan dari budak, dan diriwayatkan dari ‘Alī ibn Abī Ṭālib serta ‘Abdullāh ibn ‘Amr "
        "dari Nabi ﷺ bahwa beliau bersabda: ‘Jaminan keamanan kaum muslimin itu satu, berlaku meski diberikan oleh orang yang paling rendah kedudukannya di antara mereka.’ "
        "Abū ‘Īsā berkata: Makna hal ini di sisi para ulama adalah siapa saja di antara kaum muslimin yang memberikan jaminan keamanan, maka itu berlaku mengikat atas seluruh kaum muslimin.”"
    ),
    13524: (
        "Telah menceritakan kepada kami ‘Alī ibn Ḥujr, telah mengabarkan kepada kami ‘Alī ibn Mushir, "
        "telah menceritakan kepada kami Abū Isḥāq asy-Syaibānī, dari Asy‘ats ibn Abī asy-Sya‘tsā’, "
        "dari Mu‘āwiyah ibn Suwaid ibn Muqarrin, dari al-Barā’ ibn ‘Āzib, ia berkata:\n\n"
        "“Rasulullah ﷺ melarang kami menaiki alas pelana dari sutra merah (al-mayātsir).”\n\n"
        "Perawi berkata: “Dalam hadis ini terdapat kisah (panjang).” "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Dalam bab ini terdapat riwayat dari ‘Alī dan Mu‘āwiyah. Hadis al-Barā’ ini hadis hasan sahih, "
        "dan Syu‘bah juga meriwayatkannya dari Asy‘ats ibn Abī asy-Sya‘tsā’ dengan redaksi serupa beserta kisahnya.”"
    ),
    13530: (
        "Telah menceritakan kepada kami Naṣr ibn ‘Alī al-Jahḍamī, telah menceritakan kepada kami ‘Abduṣ Ṣamad ibn ‘Abdil Wārits, "
        "telah menceritakan kepada kami Syu‘bah, dari al-A‘masy, dari Abū Ṣāliḥ, dari Abū Hurairah, ia berkata:\n\n"
        "“Rasulullah ﷺ apabila memakai baju (qamīṣ), beliau memulai dari bagian kanannya.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Lebih dari satu perawi meriwayatkan hadis ini dari Syu‘bah dengan sanad ini dari Abū Hurairah secara mauqūf, "
        "dan kami tidak mengetahui seorang pun yang memarfū‘kannya selain ‘Abduṣ Ṣamad ibn ‘Abdil Wārits dari Syu‘bah.”"
    ),
    13549: (
        "Telah menceritakan kepada kami Muḥammad ibn Ḥumaid, telah menceritakan kepada kami Zaid ibn Ḥubāb dan Abū Tumailah Yaḥyā ibn Wāḍiḥ, "
        "dari ‘Abdullāh ibn Muslim, dari ‘Abdullāh ibn Buraidah, dari ayahnya, ia berkata:\n\n"
        "Seorang laki-laki datang kepada Nabi ﷺ dengan memakai cincin dari besi, maka beliau bersabda: “Mengapa aku melihat padamu perhiasan penghuni neraka?” "
        "Kemudian ia datang lagi kepada beliau dengan memakai cincin dari kuningan (ṣufr), maka beliau bersabda: “Mengapa aku mencium bau berhala darimu?” "
        "Kemudian ia datang lagi kepada beliau dengan memakai cincin dari emas, maka beliau bersabda: “Mengapa aku melihat padamu perhiasan penghuni surga?” "
        "Ia bertanya: “Dari bahan apa aku harus membuatnya?” Beliau menjawab: “Dari perak, dan jangan engkau sempurnakan sampai satu mitsqāl.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini gharib. Dalam bab ini terdapat riwayat dari ‘Abdullāh ibn ‘Amr. "
        "Kunyah ‘Abdullāh ibn Muslim adalah Abū Ṭaibah, dan ia berasal dari Marw (al-Marwazī).”"
    ),
    13644: (
        "Telah menceritakan kepada kami Abū as-Sā’ib Salm ibn Junādah al-Kūfī, telah menceritakan kepada kami Ḥafṣ ibn Ghiyāts, "
        "dari ‘Ubaidullāh ibn ‘Umar, dari Nāfi‘, dari Ibnu ‘Umar, ia berkata:\n\n"
        "“Kami biasa makan pada masa Rasulullah ﷺ sambil berjalan, dan kami minum sambil berdiri.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini sahih gharib dari hadis ‘Ubaidullāh ibn ‘Umar dari Nāfi‘ dari Ibnu ‘Umar. "
        "‘Imrān ibn Ḥudair juga meriwayatkan hadis ini dari Abū al-Bazarī dari Ibnu ‘Umar; dan nama Abū al-Bazarī adalah Yazīd ibn ‘Uṭārid.”"
    ),
    13725: (
        "Telah menceritakan kepada kami Abū al-Khaṭṭāb Ziyād ibn Yaḥyā al-Baṣrī, telah menceritakan kepada kami Ḥātim ibn Wardān, "
        "telah menceritakan kepada kami Ayyūb, dari Ibnu Abī Mulaikah, dari Asmā’ binti Abī Bakr, ia berkata:\n\n"
        "Aku bertanya: “Wahai Rasulullah, aku tidak memiliki sesuatu apa pun selain apa yang dimasukkan (diberikan) az-Zubair kepadaku; bolehkah aku menyedekahkannya?” "
        "Beliau bersabda: “Ya, dan janganlah engkau menahan-nahannya (dengan menghitung-hitung), nanti Allah pun akan menahan pemberian-Nya kepadamu.” "
        "Maksudnya: janganlah engkau menghitung-hitungnya (secara kikir), nanti akan dihitung pula atasmu.\n\n"
        "Dalam bab ini terdapat riwayat dari ‘Ā’isyah dan Abū Hurairah. Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih. "
        "Sebagian perawi meriwayatkan hadis ini dengan sanad ini dari Ibnu Abī Mulaikah, dari ‘Abbād ibn ‘Abdillāh ibn az-Zubair, dari Asmā’ binti Abī Bakr raḍiyallāhu ‘anhumā, "
        "sedangkan lebih dari satu perawi meriwayatkannya dari Ayyūb tanpa menyebut ‘dari ‘Abbād ibn ‘Abdillāh ibn az-Zubair’.”"
    ),
    13748: (
        "Telah menceritakan kepada kami Maḥmūd ibn Ghailān, telah menceritakan kepada kami Wakī‘, telah menceritakan kepada kami Sufyān, "
        "dari Zubaid ibn al-Ḥārits, dari Abū Wā’il, dari ‘Abdullāh ibn Mas‘ūd, ia berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Mencela seorang Muslim adalah kefasikan (fusūq), dan memeranginya adalah kekufuran (kufr).” "
        "Zubaid berkata: Aku bertanya kepada Abū Wā’il, “Apakah engkau mendengarnya langsung dari ‘Abdullāh?” Ia menjawab, “Ya.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih.”"
    ),
    13950: (
        "Telah menceritakan kepada kami Maḥmūd ibn Ghailān, telah menceritakan kepada kami Abū Dāwūd, dari Syu‘bah, "
        "dari al-A‘masy, dari Mujāhid, dari Ibnu ‘Umar, ia berkata:\n\n"
        "“Bulan terbelah pada masa Rasulullah ﷺ, lalu Rasulullah ﷺ bersabda: ‘Saksikanlah oleh kalian.’”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Dalam bab ini terdapat riwayat dari Ibnu Mas‘ūd, Anas, dan Jubair ibn Muṭ‘im; dan hadis ini hasan sahih.”"
    ),
    13988: (
        "Telah menceritakan kepada kami ‘Alī ibn Ḥujr, telah menceritakan kepada kami al-Faḍl ibn Mūsā, "
        "dari Syarīk ibn ‘Abdillāh, dari ‘Abdullāh ibn ‘Uṣm, dari Ibnu ‘Umar, ia berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Di (kabilah) Tsaqīf akan ada seorang pendusta (kadzdzāb) dan seorang penghancur/pembantai (mubīr).”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Dikatakan bahwa al-kadzdzāb (pendusta) itu adalah al-Mukhtār ibn Abī ‘Ubaid, sedangkan al-mubīr (pembantai) itu adalah al-Ḥajjāj ibn Yūsuf. "
        "Telah menceritakan kepada kami Abū Dāwūd Sulaimān ibn Salm al-Balkhī, telah mengabarkan kepada kami an-Naḍr ibn Syumail, dari Hisyām ibn Ḥassān, ia berkata: "
        "‘Mereka menghitung orang-orang yang dibunuh secara keji (ṣabran) oleh al-Ḥajjāj, maka jumlahnya mencapai seratus dua puluh ribu korban jiwa.’ "
        "Dalam bab ini terdapat riwayat dari Asmā’ binti Abī Bakr. Telah menceritakan kepada kami ‘Abdurraḥmān ibn Wāqid, telah menceritakan kepada kami Syarīk seperti itu dengan sanad ini. "
        "Hadis ini hasan gharib dari hadis Ibnu ‘Umar; kami tidak mengetahuinya kecuali dari hadis Syarīk. Syarīk menyebutnya ‘Abdullāh ibn ‘Uṣm, sedangkan Isrā’īl menyebutnya ‘Abdullāh ibn ‘Iṣmah.”"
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

    print(f"Tahap 25e selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
