#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25g_fix_nasai_part1.py
Melengkapi & membetulkan 17 hadis Sunan an-Nasa'i Batch 4A
(IDs: 95, 141, 258, 280, 318, 329, 379, 427, 523, 597, 770, 773, 788, 955, 970, 5181, 1005)
secara akurat langsung mengacu pada matan Arabnya di chunks/.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXES = {
    95: (
        "Telah mengabarkan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami ‘Īsā ibn Yūnus, "
        "ia berkata: telah memberitakan kepada kami al-A‘masy, dari Syaqīq, dari Ḥudzaifah, ia berkata:\n\n"
        "“Aku pernah berjalan bersama Rasulullah ﷺ hingga beliau sampai di tempat pembuangan sampah suatu kaum, "
        "lalu beliau buang air kecil sambil berdiri. Aku pun menjauh darinya, namun beliau memanggilku sehingga aku berdiri di dekat tumitnya sampai beliau selesai, "
        "kemudian beliau berwudhu dan mengusap kedua khuf-nya.”"
    ),
    141: (
        "Telah mengabarkan kepadaku Ibrāhīm ibn al-Ḥasan, ia berkata: telah menceritakan kepada kami Ḥajjāj, ia berkata: Ibnu Juraij berkata: "
        "telah mengabarkan kepadaku Ziyād ibn Sa‘d, bahwa Tsābit maula ‘Abdurraḥmān ibn Zaid mengabarkan kepadanya bahwa ia mendengar Abū Hurairah berkata: "
        "Rasulullah ﷺ bersabda: “Apabila seekor anjing menjilat di dalam bejana salah seorang di antara kalian, maka hendaklah ia mencucinya sebanyak tujuh kali.”\n\n"
        "Telah mengabarkan kepadaku Ibrāhīm ibn al-Ḥasan, ia berkata: telah menceritakan kepada kami Ḥajjāj, ia berkata: Ibnu Juraij berkata: "
        "telah mengabarkan kepadaku Ziyād ibn Sa‘d, bahwa Hilāl ibn Usāmah mengabarkan kepadanya bahwa ia mendengar Abū Salamah mengabarkan dari Abū Hurairah, dari Nabi ﷺ, hadis yang serupa."
    ),
    258: (
        "Telah mengabarkan kepada kami Muḥammad ibn al-Mutsannā, ia berkata: telah menceritakan kepada kami Yaḥyā, dari Ja‘far ibn Muḥammad, "
        "dari ayahnya, dari ‘Alī ibn al-Ḥusain, dari Zainab binti Ummu Salamah, dari Ummu Salamah:\n\n"
        "Bahwa Rasulullah ﷺ memakan daging bagian bahu kambing (katif), lalu Bilāl datang (mengabarkan waktu shalat), "
        "maka beliau keluar menuju shalat tanpa menyentuh air (tidak berwudhu lagi)."
    ),
    280: (
        "Telah mengabarkan kepada kami ar-Rabī‘ ibn Sulaimān ibn Dāwūd, ia berkata: telah menceritakan kepada kami ‘Abdullāh ibn Yūsuf, "
        "ia berkata: telah menceritakan kepada kami al-Haitsam ibn Ḥumaid, ia berkata: telah mengabarkan kepadaku an-Nu‘mān, al-Auzā‘ī, dan Abū Mu‘aid (Ḥafṣ ibn Ghailān), "
        "dari az-Zuhrī, ia berkata: telah mengabarkan kepadaku ‘Urwah ibn az-Zubair dan ‘Amrah binti ‘Abdirraḥmān, dari ‘Ā’isyah, ia berkata:\n\n"
        "Ummu Ḥabībah binti Jaḥsy — istri ‘Abdurraḥmān ibn ‘Auf dan saudari Zainab binti Jaḥsy — mengalami istiḥāḍah, lalu ia meminta fatwa kepada Rasulullah ﷺ. "
        "Rasulullah ﷺ bersabda kepadanya: “Sesungguhnya itu bukanlah darah haid, melainkan darah penyakit (urat yang pecah). "
        "Apabila masa haidmu telah berlalu, maka mandilah dan shalatlah; dan apabila masa haidmu datang, maka tinggalkanlah shalat pada waktunya.” "
        "‘Ā’isyah berkata: “Maka ia biasa mandi untuk setiap shalat lalu shalat. Terkadang ia mandi di dalam bejana besar (mirkan) di kamar saudarinya, Zainab, "
        "ketika Zainab berada bersama Rasulullah ﷺ, sampai-sampai warna merah darah naik ke permukaan air; lalu ia keluar dan shalat bersama Rasulullah ﷺ, "
        "dan hal itu tidak menghalanginya dari shalat.”"
    ),
    318: (
        "Telah mengabarkan kepada kami Yūnus ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Asyhab, dari Mālik, "
        "bahwa Ibnu Syihāb dan Hisyām ibn ‘Urwah menceritakan kepadanya dari ‘Urwah, dari ‘Ā’isyah raḍiyallāhu ‘anhā, ia berkata:\n\n"
        "“Kami keluar bersama Rasulullah ﷺ pada tahun Haji Wada‘, lalu aku berihram untuk umrah. Ketika tiba di Makkah, aku sedang haid sehingga aku tidak thawaf di Baitullah "
        "dan tidak pula sa‘i antara Shafa dan Marwah. Aku mengadukan hal itu kepada Rasulullah ﷺ, maka beliau bersabda: ‘Uraikanlah rambutmu, sisirlah, berihramlah untuk haji, dan tinggalkanlah umrah!’ "
        "Aku pun melakukannya. Ketika kami telah menyelesaikan ibadah haji, beliau mengutusku bersama ‘Abdurraḥmān ibn Abī Bakar ke Tan‘īm untuk berumrah, "
        "dan beliau bersabda: ‘Ini sebagai pengganti umrahmu.’”\n\n"
        "Abū ‘Abdirraḥmān (an-Nasā’ī) berkata: “Hadis ini gharib dari hadis Mālik dari Hisyām ibn ‘Urwah; tidak ada yang meriwayatkannya kecuali Asyhab.”"
    ),
    329: (
        "Telah mengabarkan kepada kami ‘Alī ibn Ḥujr, ia berkata: telah memberitakan kepada kami ‘Īsā, dari al-A‘masy, dari Sālim, dari Kuraib, dari Ibnu ‘Abbās, "
        "ia berkata: telah menceritakan kepadaku bibiku, Maimūnah, ia berkata:\n\n"
        "“Aku mendekatkan air mandi junub untuk Rasulullah ﷺ. Beliau membasuh kedua telapak tangannya dua atau tiga kali, "
        "kemudian memasukkan tangan kanannya ke dalam bejana lalu menuangkan air dengannya ke kemaluannya, kemudian membasuhnya dengan tangan kirinya. "
        "Setelah itu beliau menepukkan tangan kirinya ke tanah lalu menggosoknya dengan kuat. Kemudian beliau berwudhu sebagaimana wudhu untuk shalat, "
        "lalu menuangkan tiga cidukan air sepenuh telapak tangannya ke atas kepalanya, kemudian membasuh seluruh tubuhnya, lalu bergeser dari tempat berdirinya dan membasuh kedua kakinya.” "
        "Maimūnah berkata: “Kemudian aku membawakan handuk untuk beliau, namun beliau menolaknya.”"
    ),
    379: (
        "Telah mengabarkan kepada kami Muḥammad ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Yazīd ibn Zurai‘, ia berkata: telah menceritakan kepada kami Sa‘īd, "
        "ia berkata: telah menceritakan kepada kami Qatādah, bahwa Anas ibn Mālik menceritakan kepada mereka:\n\n"
        "Bahwa beberapa orang dari suku ‘Ukl datang menghadap Rasulullah ﷺ dan menyatakan keislaman mereka. Mereka berkata: "
        "“Wahai Rasulullah, kami adalah peternak (ahl ḍar‘) dan bukan petani (ahl rīf),” dan mereka merasa tidak cocok dengan iklim Madinah. "
        "Maka Rasulullah ﷺ memerintahkan agar mereka diberi sekelompok unta beserta penggembalanya, dan menyuruh mereka keluar bersamanya untuk meminum susu dan air kencingnya. "
        "Setelah mereka sehat dan berada di wilayah al-Ḥarrah, mereka kembali kafir (murtad) setelah masuk Islam, membunuh penggembala Nabi ﷺ, dan menggiring unta-unta itu pergi. "
        "Berita itu sampai kepada Nabi ﷺ, lalu beliau mengirim pasukan untuk mengejar mereka. Mereka pun tertangkap, lalu mata mereka dicelak dengan besi panas, "
        "tangan dan kaki mereka dipotong, kemudian dibiarkan di al-Ḥarrah dalam keadaan demikian hingga mati."
    ),
    427: (
        "Telah mengabarkan kepadaku ‘Amr ibn ‘Utsmān, ia berkata: telah menceritakan kepada kami ayahku, dari Syu‘aib, dari az-Zuhrī, dari ‘Urwah, ia berkata:\n\n"
        "Aku bertanya kepada ‘Ā’isyah tentang firman Allah ‘Azza wa Jalla: “Maka tidak ada dosa baginya untuk melakukan thawaf (sa‘i) antara keduanya” (QS. al-Baqarah: 158): "
        "“Demi Allah, berarti tidak ada dosa atas seseorang untuk tidak melakukan thawaf antara Shafa dan Marwah.” "
        "‘Ā’isyah berkata: “Alangkah buruk apa yang engkau katakan itu, wahai anak saudariku! Seandainya ayat ini bermakna seperti yang engkau tafsirkan, "
        "tentu redaksinya berbunyi ‘tidak ada dosa baginya untuk TIDAK thawaf antara keduanya’. Namun ayat ini turun berkenaan dengan orang-orang Anshar sebelum mereka masuk Islam: "
        "dahulu mereka berihram untuk berhala Manāt yang mereka sembah di dekat al-Musyallal, dan siapa yang berihram untuknya merasa berdosa jika thawaf antara Shafa dan Marwah. "
        "Ketika mereka bertanya kepada Rasulullah ﷺ tentang hal itu, Allah ‘Azza wa Jalla menurunkan: ‘Sesungguhnya Shafa dan Marwah adalah sebagian dari syiar Allah, "
        "maka barang siapa beribadah haji ke Baitullah atau berumrah, tidak ada dosa baginya mengerjakan sa‘i antara keduanya.’ (QS. al-Baqarah: 158). "
        "Kemudian Rasulullah ﷺ telah mensyariatkan thawaf (sa‘i) antara keduanya, maka tidak boleh bagi seorang pun untuk meninggalkannya.”"
    ),
    523: (
        "Telah mengabarkan kepada kami Aḥmad ibn Sulaimān, ia berkata: telah menceritakan kepada kami Yaḥyā ibn Ādam, "
        "ia berkata: telah menceritakan kepada kami Mālik ibn Mighwal, dari az-Zubair ibn ‘Adī, dari Ṭalḥah ibn Muṣarrif, "
        "dari Murrah, dari ‘Abdullāh (ibnu Mas‘ūd), ia berkata:\n\n"
        "“Ketika Rasulullah ﷺ diisra’kan, beliau dibawa hingga sampai ke Sidratul Muntahā yang berada di langit keenam. "
        "Di sanalah berakhir segala sesuatu yang naik dari bawahnya dan di sana pula berakhir segala sesuatu yang diturunkan dari atasnya hingga diterima darinya. "
        "Tentang firman Allah: ‘Ketika Sidratul Muntahā diliputi oleh sesuatu yang meliputinya’ (QS. an-Najm: 16), beliau bersabda: ‘(Diliputi oleh) kupu-kupu dari emas.’ "
        "Lalu beliau diberi tiga perkara: shalat lima waktu, ayat-ayat penutup Surah al-Baqarah, dan diampuninya dosa-dosa besar (al-muqḥimāt) bagi siapa saja dari umat beliau yang wafat dalam keadaan tidak menyekutukan Allah dengan sesuatu pun.”"
    ),
    597: (
        "Telah mengabarkan kepada kami Aḥmad ibn Sulaimān, ia berkata: telah menceritakan kepada kami Zaid ibn al-Ḥubāb, "
        "ia berkata: telah menceritakan kepada kami Khārijah ibn ‘Abdillāh ibn Sulaimān ibn Zaid ibn Tsābit, ia berkata: "
        "telah menceritakan kepadaku al-Ḥusain ibn Basyīr ibn Sallām, dari ayahnya, ia berkata:\n\n"
        "Aku dan Muḥammad ibn ‘Alī menemui Jābir ibn ‘Abdillāh al-Anṣārī lalu kami berkata kepadanya: "
        "“Kabarkanlah kepada kami tentang shalat Rasulullah ﷺ!” — dan peristiwa itu terjadi pada masa al-Ḥajjāj ibn Yūsuf. "
        "Jābir berkata: “Rasulullah ﷺ keluar lalu shalat Zuhur ketika matahari tergelincir, saat bayangan baru sepanjang tali sandal. "
        "Kemudian beliau shalat Ashar ketika bayangan suatu benda sepanjang tali sandal ditambah panjang benda tersebut. "
        "Kemudian beliau shalat Maghrib ketika matahari terbenam, shalat Isya ketika mega merah menghilang, dan shalat Subuh ketika fajar terbit. "
        "Pada keesokan harinya, beliau shalat Zuhur ketika bayangan sepanjang tinggi badan seseorang, shalat Ashar ketika bayangan dua kali tinggi badan seseorang "
        "— kira-kira sepanjang perjalanan penunggang kuda yang berjalan cepat menuju Dzulḥulaifah — shalat Maghrib ketika matahari terbenam, "
        "shalat Isya pada sepertiga malam atau pertengahan malam (Zaid ragu), dan shalat Subuh ketika langit sudah mulai terang.”"
    ),
    770: (
        "Telah mengabarkan kepada kami Hannād ibn as-Sarī, dari Mulāzim, ia berkata: telah menceritakan kepadaku ‘Abdullāh ibn Badr, "
        "dari Qais ibn Ṭalq, dari ayahnya Ṭalq ibn ‘Alī, ia berkata:\n\n"
        "Kami datang sebagai utusan kepada Nabi ﷺ lalu berbaiat dan shalat bersama beliau. Kami mengabarkan bahwa di negeri kami terdapat tempat ibadah (bī‘ah) milik kami, "
        "lalu kami meminta sisa air wudhu beliau. Beliau pun meminta air, berwudhu, dan berkumur-kumur, kemudian menuangkannya ke dalam wadah air (idāwah) seraya memerintahkan kami: "
        "“Pulanglah kalian! Apabila kalian telah sampai di negeri kalian, robohkanlah tempat ibadah itu, percikilah tempatnya dengan air ini, dan jadikanlah ia sebagai masjid.” "
        "Kami berkata: “Negeri kami jauh, udaranya sangat panas, dan air ini pasti akan mengering.” Beliau bersabda: “Tambahkanlah air kepadanya, karena ia tidak akan bertambah kecuali kebaikan.” "
        "Maka kami berangkat hingga tiba di negeri kami, lalu kami merobohkan tempat ibadah itu, memercikinya, dan menjadikannya masjid, kemudian kami mengumandangkan azan di sana. "
        "Rahib tempat itu adalah seorang laki-laki dari suku Ṭayyi’; ketika mendengar azan, ia berkata: ‘Seruan kebenaran!’ lalu ia pergi menuju salah satu bukit kami dan kami tidak pernah melihatnya lagi setelah itu.”"
    ),
    773: (
        "Telah mengabarkan kepada kami Ya‘qūb ibn Ibrāhīm, ia berkata: telah menceritakan kepada kami Yaḥyā, "
        "ia berkata: telah menceritakan kepada kami Hisyām ibn ‘Urwah, ia berkata: telah menceritakan kepadaku ayahku, dari ‘Ā’isyah:\n\n"
        "Bahwa Ummu Ḥabībah dan Ummu Salamah menceritakan tentang sebuah gereja yang keduanya lihat di negeri Habasyah yang di dalamnya terdapat gambar-gambar. "
        "Maka Rasulullah ﷺ bersabda: “Sesungguhnya mereka itu apabila ada orang saleh di antara mereka yang meninggal dunia, mereka membangun masjid di atas kuburannya "
        "lalu membuat gambar-gambar tersebut di dalamnya. Mereka itulah seburuk-buruk makhluk di sisi Allah pada hari Kiamat.”"
    ),
    788: (
        "Telah mengabarkan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami ‘Īsā ibn Yūnus, "
        "ia berkata: telah menceritakan kepada kami al-A‘masy, dari Ibrāhīm, dari al-Aswad, ia berkata:\n\n"
        "Aku dan ‘Alqamah masuk menemui ‘Abdullāh ibn Mas‘ūd, lalu ia bertanya kepada kami: “Apakah kalian berdua sudah shalat?” Kami menjawab: “Belum.” "
        "Ia berkata: “Berdirilah dan shalatlah!” Kami hendak berdiri di belakangnya, namun ia menempatkan salah seorang dari kami di sebelah kanannya dan yang lain di sebelah kirinya. "
        "Ia shalat tanpa azan dan tanpa iqamah. Ketika rukuk, ia menjalin jari-jari kedua tangannya dan meletakkannya di antara kedua lututnya seraya berkata: "
        "“Beginilah aku melihat Rasulullah ﷺ melakukannya.”\n\n"
        "Telah mengabarkan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami an-Naḍr, ia berkata: telah memberitakan kepada kami Syu‘bah, "
        "dari Sulaimān, ia berkata: aku mendengar Ibrāhīm, dari ‘Alqamah dan al-Aswad, dari ‘Abdullāh, lalu ia menyebutkan hadis yang serupa."
    ),
    955: (
        "Telah mengabarkan kepada kami Suwaid ibn Naṣr, ia berkata: telah memberitakan kepada kami ‘Abdullāh ibn al-Mubārak, dari Zā’idah, "
        "ia berkata: telah menceritakan kepada kami ‘Āṣim ibn Kulaib, ia berkata: telah menceritakan kepadaku ayahku bahwa Wā’il ibn Ḥujr mengabarkan kepadanya:\n\n"
        "Ia berkata: “Aku bertekad untuk memperhatikan bagaimana cara Rasulullah ﷺ shalat.” Maka aku pun memperhatikannya: "
        "beliau berdiri, bertakbir, dan mengangkat kedua tangannya hingga sejajar dengan kedua telinganya, kemudian meletakkan tangan kanannya di atas punggung telapak tangan kiri, "
        "pergelangan tangan, dan lengan bawahnya. Ketika hendak rukuk, beliau mengangkat kedua tangannya seperti itu, dan meletakkan kedua tangannya di atas kedua lututnya. "
        "Ketika mengangkat kepalanya (i‘tidal), beliau mengangkat kedua tangannya seperti itu pula. Kemudian beliau sujud dan meletakkan kedua telapak tangannya sejajar dengan kedua telinganya. "
        "Lalu beliau duduk dengan membentangkan kaki kirinya (iftirāsy), meletakkan telapak tangan kirinya di atas paha dan lutut kirinya, "
        "dan meletakkan ujung siku kanannya di atas paha kanannya; kemudian beliau menggenggam dua jari dan membuat lingkaran (dengan ibu jari dan jari tengah), "
        "lalu mengangkat jari telunjuknya — aku melihat beliau menggerakkannya sambil berdoa dengannya.”"
    ),
    970: (
        "Telah mengabarkan kepada kami ‘Alī ibn Ḥujr, ia berkata: telah menceritakan kepada kami ‘Alī ibn Mushir, "
        "dari al-Mukhtār ibn Fulful, dari Anas ibn Mālik, ia berkata:\n\n"
        "Suatu hari ketika Nabi ﷺ berada di tengah-tengah kami, beliau tertidur sejenak, lalu mengangkat kepalanya sambil tersenyum. "
        "Kami bertanya: “Apa yang membuatmu tersenyum, wahai Rasulullah?” Beliau bersabda: “Baru saja diturunkan kepadaku sebuah surah: "
        "‘Dengan nama Allah Yang Maha Pengasih lagi Maha Penyayang. Sesungguhnya Kami telah memberikan kepadamu nikmat yang banyak (al-Kautsar), "
        "maka dirikanlah shalat karena Tuhanmu dan berkurbanlah; sesungguhnya orang yang membencimu dialah yang terputus.’ (QS. al-Kautsar: 1–3).” "
        "Kemudian beliau bertanya: “Tahukah kalian apa itu al-Kautsar?” Kami menjawab: “Allah dan Rasul-Nya lebih mengetahui.” "
        "Beliau bersabda: “Ia adalah sebuah sungai yang dijanjikan Tuhanku kepadaku di surga; bejana-bejananya lebih banyak daripada jumlah bintang-bintang. "
        "Umatku akan mendatanginya, lalu ada seorang hamba yang ditarik menjauh darinya. Aku berkata: ‘Wahai Tuhanku, sesungguhnya ia termasuk umatku!’ "
        "Maka dikatakan kepadaku: ‘Sesungguhnya engkau tidak mengetahui apa yang mereka ada-adakan setelahmu.’”"
    ),
    5181: (
        "Telah mengabarkan kepada kami al-Qāsim ibn Zakariyyā ibn Dīnār, ia berkata: telah menceritakan kepada kami Mu‘āwiyah ibn ‘Amr, "
        "ia berkata: telah menceritakan kepada kami Abū Isḥāq, ia berkata: telah menceritakan kepada kami al-Auzā‘ī, ia berkata: telah menceritakan kepadaku Rabī‘ah ibn Yazīd. "
        "(Jalur lain:) dan telah mengabarkan kepadaku ‘Amr ibn ‘Utsmān ibn Sa‘īd, dari Baqiyyah, dari Abū ‘Amr — yaitu al-Auzā‘ī — dari Rabī‘ah ibn Yazīd, "
        "dari ‘Abdullāh ibn ad-Dailamī, ia berkata:\n\n"
        "Aku menemui ‘Abdullāh ibn ‘Amr ibn al-‘Āṣ ketika ia berada di kebunnya di Ṭā’if yang bernama al-Wahṭ, sambil menggandeng seorang pemuda Quraisy yang dituduh meminum khamar. "
        "Ia berkata: Aku mendengar Rasulullah ﷺ bersabda: “Barang siapa meminum khamar satu kali tegukan, maka taubatnya tidak diterima selama empat puluh pagi; "
        "jika ia bertaubat, Allah menerima taubatnya. Jika ia mengulanginya lagi, taubatnya tidak diterima selama empat puluh pagi; jika ia bertaubat, Allah menerima taubatnya. "
        "Jika ia mengulanginya lagi (kali ketiga/keempat), maka hak atas Allah untuk memberinya minum dari *ṭīnatul khabāl* (perasan nanah penghuni neraka) pada hari Kiamat.” "
        "Redaksi ini adalah riwayat ‘Amr."
    ),
    1005: (
        "Telah mengabarkan kepada kami Yūnus ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Ibnu Wahb, ia berkata: telah mengabarkan kepadaku Yūnus, "
        "dari Ibnu Syihāb, ia berkata: telah mengabarkan kepadaku ‘Urwah ibn az-Zubair bahwa al-Miswar ibn Makhramah dan ‘Abdurraḥmān ibn ‘Abd al-Qārī mengabarkan kepadanya "
        "bahwa keduanya mendengar ‘Umar ibn al-Khaṭṭāb berkata:\n\n"
        "“Aku mendengar Hisyām ibn Ḥakīm membaca Surah al-Furqān pada masa hidup Rasulullah ﷺ. Aku mendengarkan bacaannya, ternyata ia membacanya dengan banyak ragam huruf "
        "yang belum pernah dibacakan Rasulullah ﷺ kepadaku. Hampir saja aku menyergapnya di dalam shalat, namun aku bersabar hingga ia salam. "
        "Setelah ia salam, aku menarik kerah bajunya seraya bertanya: ‘Siapa yang membacakan kepadamu surah yang kudengar engkau membacanya tadi?’ "
        "Ia menjawab: ‘Rasulullah ﷺ yang membacakannya kepadaku.’ Aku berkata: ‘Engkau berdusta! Demi Allah, Rasulullah ﷺ telah membacakan surah itu kepadaku.’ "
        "Maka aku membawanya menghadap Rasulullah ﷺ dan berkata: ‘Wahai Rasulullah, aku mendengar orang ini membaca Surah al-Furqān dengan huruf-huruf yang tidak engkau ajarkan kepadaku.’ "
        "Rasulullah ﷺ bersabda: ‘Lepaskan ia, wahai ‘Umar! Bacalah, wahai Hisyām!’ Hisyām pun membaca bacaan yang tadi kudengar, lalu Rasulullah ﷺ bersabda: ‘Demikianlah ia diturunkan.’ "
        "Kemudian beliau bersabda: ‘Bacalah, wahai ‘Umar!’ Aku pun membaca bacaan yang diajarkan beliau kepadaku, lalu beliau bersabda: ‘Demikianlah ia diturunkan. "
        "Sesungguhnya Al-Qur’an ini diturunkan atas tujuh huruf (tujuh ragam bacaan), maka bacalah apa yang mudah darinya.’”"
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

    print(f"Tahap 25g selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
