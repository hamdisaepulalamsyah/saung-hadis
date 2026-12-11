#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25h_fix_nasai_part2.py
Melengkapi & membetulkan 24 hadis Sunan an-Nasa'i Batch 4B:
IDs: 1540, 1842, 2099, 2239, 2514, 2728, 2840, 3010, 3218, 3343, 3508, 3654,
     3769, 3786, 3807, 3826, 3908, 3919, 4158, 4445, 4457, 4545, 4584, 4944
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
    1540: (
        "Telah mengabarkan kepada kami ‘Abdullāh ibn Muḥammad ibn ‘Abdirraḥmān ibn al-Miswar az-Zuhrī, ia berkata: "
        "telah menceritakan kepada kami Ghundar, dari Syu‘bah, dari ‘Aṭā’ ibn as-Sā’ib, dari ayahnya, dari ‘Abdullāh ibn ‘Amr, ia berkata:\n\n"
        "Terjadi gerhana matahari pada masa Rasulullah ﷺ, maka beliau shalat: beliau memanjangkan berdiri, kemudian rukuk dan memanjangkan rukuk, "
        "kemudian bangkit berdiri dan memanjangkannya. Syu‘bah berkata: “Dan aku kira ia berkata: dalam sujud pun seperti itu.” "
        "Beliau menangis dalam sujudnya dan menghembuskan napas seraya berdoa: “Wahai Tuhanku, bukankah Engkau tidak menjanjikan azab ini kepadaku sementara aku memohon ampun kepada-Mu? "
        "Bukankah Engkau tidak menjanjikan ini kepadaku sementara aku masih berada di tengah-tengah mereka?”\n\n"
        "Ketika selesai shalat, beliau bersabda: “Telah ditampakkan surga kepadaku hingga seandainya aku mengulurkan tanganku niscaya aku dapat memetik buahnya. "
        "Dan telah ditampakkan neraka kepadaku, lalu aku pun menghembus (berdoa agar dijauhkan) karena khawatir panasnya mengenai kalian. "
        "Aku melihat di dalamnya pencuri dua ekor unta milik Rasulullah ﷺ, dan aku melihat pula saudara Bani Du‘du‘ si pencuri barang jemaah haji; "
        "apabila ketahuan, ia beralasan: ‘Ini pekerjaan tongkat berkait (miḥjan).’ Dan aku melihat di dalamnya seorang wanita berkulit gelap berbadan tinggi "
        "yang disiksa karena seekor kucing yang ia ikat; ia tidak memberinya makan dan minum serta tidak melepaskannya agar makan serangga tanah hingga mati. "
        "Sesungguhnya matahari dan bulan tidak mengalami gerhana karena kematian atau kehidupan seseorang, melainkan keduanya adalah dua tanda di antara tanda-tanda kebesaran Allah. "
        "Apabila salah satunya mengalami gerhana, maka bersegeralah mengingat Allah ‘Azza wa Jalla.”"
    ),
    1842: (
        "Telah mengabarkan kepada kami ‘Ubaidullāh ibn Sa‘īd, ia berkata: telah menceritakan kepada kami Mu‘ādz ibn Hisyām, "
        "ia berkata: telah menceritakan kepadaku ayahku, dari Qatādah, dari Qasāmah ibn Zuhair, dari Abū Hurairah, bahwa Nabi ﷺ bersabda:\n\n"
        "“Apabila seorang mukmin menghadapi sakaratul maut, datanglah kepadanya para malaikat rahmat membawa kain sutra putih seraya berkata: "
        "‘Keluarlah dengan rida dan diridai menuju ketenangan Allah, rezeki yang harum, serta Rabb yang tidak murka.’ "
        "Maka ruhnya keluar seperti bau kesturi yang paling harum hingga para malaikat saling mengoperkannya satu sama lain sampai tiba di pintu langit. "
        "Mereka berkata: ‘Alangkah harumnya bau yang datang kepada kalian dari bumi ini!’ Lalu mereka membawanya kepada ruh-ruh orang mukmin, "
        "dan kegembiraan mereka menyambutnya melebihi kegembiraan salah seorang di antara kalian ketika kerabatnya yang lama pergi datang kembali. "
        "Mereka bertanya kepadanya: ‘Apa yang dilakukan fulan? Apa yang dilakukan fulan?’ Para malaikat menjawab: ‘Biarkanlah ia beristirahat, karena ia baru saja terlepas dari kesusahan dunia.’ "
        "Jika ruh itu bertanya: ‘Bukankah ia (fulan) sudah datang kepada kalian?’ Mereka menjawab: ‘Ia telah dibawa menuju tempat kembalinya di neraka Hāwiyah.’\n\n"
        "Sebaliknya, apabila orang kafir menghadapi sakaratul maut, datanglah para malaikat azab membawa kain kasar seraya berkata: "
        "‘Keluarlah dalam keadaan murka dan dimurkai menuju azab Allah ‘Azza wa Jalla!’ Maka ruhnya keluar seperti bau bangkai yang paling busuk "
        "hingga mereka membawanya ke pintu bumi, lalu dikatakan: ‘Alangkah busuknya bau ini!’ hingga akhirnya mereka membawanya kepada ruh-ruh orang kafir.”"
    ),
    2099: (
        "Telah mengabarkan kepada kami Abū Bakr ibn ‘Alī, ia berkata: telah menceritakan kepada kami Isḥāq, "
        "ia berkata: telah menceritakan kepada kami Abū ‘Umārah Ḥamzah ibn al-Ḥārits ibn ‘Umair, ia berkata: "
        "aku mendengar ayahku menyebutkan dari ‘Ubaidullāh ibn ‘Umar, dari Sa‘īd ibn Abī Sa‘īd al-Maqburī, dari Abū Hurairah, ia berkata:\n\n"
        "Ketika Nabi ﷺ sedang duduk bersama para sahabatnya, datanglah seorang laki-laki dari penduduk badui (pedalaman) seraya bertanya: "
        "“Siapakah di antara kalian yang bernama Ibnu ‘Abdil Muṭṭalib?” Mereka menjawab: “Laki-laki berkulit putih kemerahan yang sedang bersandar itu.” "
        "Ḥamzah menjelaskan: *al-amghar* berarti putih bercampur kemerahan. Orang badui itu berkata: “Aku akan bertanya kepadamu dan bersikap tegas dalam pertanyaanku.” "
        "Beliau bersabda: “Tanyakanlah apa yang tampak di hatimu.” Ia berkata: “Aku bertanya kepadamu demi Rabb-mu, Rabb orang-orang sebelummu, "
        "dan Rabb orang-orang setelahmu: apakah Allah yang mengutusmu?” Beliau menjawab: “Ya Allah, benar.” "
        "Ia berkata: “Aku bersumpah kepadamu dengan nama-Nya, apakah Allah memerintahkanmu agar kami shalat lima waktu setiap hari semalam?” Beliau menjawab: “Ya Allah, benar.” "
        "Ia berkata: “Aku bersumpah kepadamu dengan nama-Nya, apakah Allah memerintahkanmu untuk mengambil sebagian harta orang-orang kaya di antara kami lalu mengembalikannya kepada orang-orang fakir di antara kami?” "
        "Beliau menjawab: “Ya Allah, benar.” Ia berkata: “Aku bersumpah kepadamu dengan nama-Nya, apakah Allah memerintahkanmu untuk berpuasa pada bulan ini (Ramadhan) di antara dua belas bulan?” "
        "Beliau menjawab: “Ya Allah, benar.” Ia berkata: “Aku bersumpah kepadamu dengan nama-Nya, apakah Allah memerintahkanmu agar orang yang mampu menempuh perjalanan berhaji ke Baitullah ini?” "
        "Beliau menjawab: “Ya Allah, benar.” Maka orang itu berkata: “Aku beriman dan membenarkannya, dan aku adalah Ḍimām ibn Tsa‘labah.”"
    ),
    2239: (
        "Telah mengabarkan kepadaku Ibrāhīm ibn Ya‘qūb, ia berkata: telah menceritakan kepada kami Muḥammad ibn Katsīr, "
        "dari al-Auzā‘ī, dari az-Zuhrī, dari Sa‘īd ibn al-Musayyab, ia berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Bukan termasuk kebaikan berpuasa dalam perjalanan (safar).”\n\n"
        "Abū ‘Abdirraḥmān (an-Nasā’ī) berkata: “Riwayat ini keliru; yang benar adalah riwayat sebelumnya. "
        "Kami tidak mengetahui seorang pun yang mengikuti (mutāba‘ah) Ibnu Katsīr dalam riwayat ini.”"
    ),
    2514: (
        "Telah mengabarkan kepada kami Muḥammad ibn Rāfi‘, ia berkata: telah menceritakan kepada kami Ibnu Abī Fudaik, "
        "ia berkata: telah memberitakan kepada kami Ibnu Abī Dzi’b, dari Sa‘īd ibn Khālid al-Qāriẓī, "
        "dari Ismā‘īl ibn ‘Abdirraḥmān, dari ‘Aṭā’ ibn Yasār, dari Ibnu ‘Abbās:\n\n"
        "Bahwa Rasulullah ﷺ bersabda: “Maukah aku kabarkan kepada kalian tentang manusia yang paling baik kedudukannya?” "
        "Kami menjawab: “Tentu, wahai Rasulullah.” Beliau bersabda: “Seorang laki-laki yang memegang tali kekang kudanya di jalan Allah ‘Azza wa Jalla hingga ia wafat atau terbunuh.” "
        "“Dan maukah aku kabarkan kepada kalian tentang orang yang berada di bawahnya?” Kami menjawab: “Ya, wahai Rasulullah.” "
        "Beliau bersabda: “Seorang laki-laki yang menyendiri di sebuah lembah gunung, ia mendirikan shalat, menunaikan zakat, dan menjauhkan diri dari keburukan manusia.” "
        "“Dan maukah aku kabarkan kepada kalian tentang seburuk-buruk manusia?” Kami menjawab: “Ya, wahai Rasulullah.” "
        "Beliau bersabda: “Orang yang dimintai sesuatu dengan menyebut nama Allah ‘Azza wa Jalla, namun ia tidak memberi.”"
    ),
    2728: (
        "Telah mengabarkan kepada kami Muḥammad ibn Basysyār, ia berkata: telah menceritakan kepada kami ‘Abdurraḥmān, "
        "ia berkata: telah menceritakan kepada kami Sufyān, dari Manṣūr, dari Ibrāhīm, dari al-Aswad, dari ‘Ā’isyah, ia berkata:\n\n"
        "“Aku pernah memintal kalung penanda (qalā’id) untuk hewan hadyu (kambing) milik Rasulullah ﷺ, kemudian beliau tidak berihram (tetap halal).”"
    ),
    2840: (
        "Telah mengabarkan kepada kami ‘Abdurraḥmān ibn Muḥammad ibn Sallām, ia berkata: telah menceritakan kepada kami Yazīd ibn Hārūn, "
        "ia berkata: telah memberitakan kepada kami Jarīr ibn Ḥāzim, ia berkata: telah menceritakan kepada kami Yazīd ibn Rūmān, "
        "dari ‘Urwah, dari ‘Ā’isyah, bahwa Rasulullah ﷺ bersabda kepadanya:\n\n"
        "“Wahai ‘Ā’isyah, seandainya bukan karena kaummu baru saja meninggalkan masa jahiliah, niscaya aku perintahkan agar Baitullah (Ka‘bah) dirobohkan, "
        "lalu aku masukkan ke dalamnya bagian yang telah dikeluarkan darinya (Hijir Ismail), aku tempelkan pintunya ke permukaan tanah, "
        "dan aku buatkan dua pintu: satu pintu timur dan satu pintu barat — karena mereka dahulu tidak mampu membangunnya secara utuh — "
        "sehingga aku bangun kembali di atas fondasi Nabi Ibrāhīm ‘alaihissalām.”\n\n"
        "Perawi berkata: “Hal inilah yang mendorong Ibnu az-Zubair untuk merobohkan dan membangunnya kembali.” "
        "Yazīd berkata: “Aku menyaksikan langsung saat Ibnu az-Zubair merobohkannya, membangunnya kembali, dan memasukkan bagian dari Hijir ke dalamnya; "
        "dan aku melihat fondasi Nabi Ibrāhīm ‘alaihissalām berupa batu-batu besar yang saling bertaut bagaikan punuk-punuk unta.”"
    ),
    3010: (
        "Telah mengabarkan kepadaku Muḥammad ibn Ādam, dari ‘Abdurraḥīm, dari ‘Ubaidullāh ibn ‘Umar — dan ia menyebut perawi lain — "
        "dari Abū az-Zubair, dari Jābir:\n\n"
        "Bahwa Rasulullah ﷺ melempar jumrah dengan kerikil sebesar batu ketapel (ḥaṣā al-khadzf)."
    ),
    3218: (
        "Telah mengabarkan kepada kami Wahb ibn Bayān, ia berkata: telah menceritakan kepada kami Ibnu Wahb, "
        "ia berkata: telah mengabarkan kepadaku Yūnus, dari Ibnu Syihāb, bahwa ‘Urwah ibn az-Zubair menceritakan kepadanya "
        "dari Zainab binti Abī Salamah, bahwa Ummu Ḥabībah — istri Nabi ﷺ — berkata:\n\n"
        "“Wahai Rasulullah, nikahilah putri ayahku” — yakni saudari perempuannya. Rasulullah ﷺ bersabda: “Apakah engkau menyukai hal itu?” "
        "Ia menjawab: “Ya, karena aku tidak sendirian bersamamu, dan orang yang paling aku sukai untuk berbagi kebaikan bersamaku adalah saudariku.” "
        "Rasulullah ﷺ bersabda: “Sesungguhnya hal itu tidak halal (bagiku).” "
        "Ummu Ḥabībah berkata: “Wahai Rasulullah, demi Allah, kami mendengar kabar bahwa engkau hendak menikahi Durrah binti Abī Salamah.” "
        "Beliau bertanya: “Putri Ummu Salamah?” Ummu Ḥabībah menjawab: “Ya.” "
        "Rasulullah ﷺ bersabda: “Demi Allah, seandainya ia bukan anak tiriku yang berada dalam asuhanku sekalipun, ia tetap tidak halal bagiku; "
        "sesungguhnya ia adalah anak saudara sepersusuanku — Tsuwaibah telah menyusuiku dan Abū Salamah — maka janganlah kalian menawarkan putri-putri maupun saudari-saudari kalian kepadaku.”"
    ),
    3343: (
        "Telah menceritakan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami Sufyān, "
        "dari az-Zuhrī, dari ‘Urwah, dari ‘Ā’isyah, ia berkata:\n\n"
        "Istri Rifā‘ah datang kepada Rasulullah ﷺ lalu berkata: “Sesungguhnya suamiku (Rifā‘ah) telah menceraikanku dan menjatuhkan talak tiga (bā’in), "
        "lalu setelahnya aku menikah dengan ‘Abdurraḥmān ibn az-Zabīr, namun miliknya hanyalah seperti ujung kain (lemah/tidak mampu menggauli).” "
        "Maka Rasulullah ﷺ tersenyum lalu bersabda: “Barangkali engkau ingin kembali kepada Rifā‘ah? Tidak (boleh), sebelum ia merasakan madumu dan engkau merasakan madunya (telah berhubungan suami-istri).”"
    ),
    3508: (
        "Telah mengabarkan kepada kami Ibrāhīm ibn Ya‘qūb, ia berkata: telah menceritakan kepada kami Ibnu Abī Maryam, "
        "ia berkata: telah memberitakan kepada kami al-Laits, dari Ibnu Abī Ja‘far, dari Muḥammad ibn ‘Abdirraḥmān, "
        "dari Sulaimān ibn Yasār, dari Abū ‘Abdillāh maula al-Junda‘iyyīn, dari Abū Hurairah raḍiyallāhu ‘anhu, ia berkata:\n\n"
        "“Tidak halal taruhan/hadiah perlombaan (sabaq) kecuali pada perlombaan unta (khuff) atau kuda (ḥāfir).”"
    ),
    3654: (
        "Telah mengabarkan kepada kami Muḥammad ibn ‘Abdillāh ibn ‘Abdil Ḥakam, dari Ibnu Abī Fudaik, "
        "ia berkata: telah menceritakan kepada kami Ibnu Abī Dzi’b, dari Ibnu Syihāb, dari Abū Salamah, dari Jābir:\n\n"
        "Bahwa Rasulullah ﷺ menetapkan hukum mengenai orang yang diberi pemberian seumur hidup (‘umrā) untuk dirinya dan keturunannya: "
        "pemberian itu menjadi miliknya secara mutlak (batlah), tidak berlaku bagi pemberinya syarat apa pun maupun pengecualian.\n\n"
        "Abū Salamah berkata: “Karena ia telah memberikan suatu pemberian yang berlaku padanya hukum waris, sehingga hukum waris menggugurkan syaratnya tersebut.”"
    ),
    3769: (
        "Telah mengabarkan kepada kami Muḥammad ibn Basysyār, ia berkata: telah menceritakan kepada kami Yaḥyā ibn Sa‘īd, "
        "dari Sa‘īd, dari Qatādah, dari Zurārah, dari Sa‘d ibn Hisyām, bahwa ia menemui Ibnu ‘Abbās dan bertanya tentang shalat witir. "
        "Ibnu ‘Abbās berkata: “Maukah aku tunjukkan orang yang paling mengetahui di muka bumi tentang witir Rasulullah ﷺ?” Ia menjawab: “Ya.” "
        "Ibnu ‘Abbās berkata: “Temuilah ‘Ā’isyah dan tanyakan kepadanya, lalu kembalilah dan kabarkan jawabannya kepadaku.” "
        "Maka aku mendatangi Ḥakīm ibn Aflaḥ untuk menemaniku, lalu kami masuk menemui ‘Ā’isyah. "
        "Aku berkata: “Wahai Ummul Mukminin, kabarkanlah kepadaku tentang akhlak Rasulullah ﷺ.” Beliau menjawab: “Bukankah engkau membaca Al-Qur’an? Sesungguhnya akhlak Nabi Allah ﷺ adalah Al-Qur’an.” "
        "Lalu aku bertanya tentang shalat malam Nabi ﷺ, maka beliau menjelaskan bahwa Allah mewajibkan shalat malam di awal Surah al-Muzzammil selama satu tahun hingga kaki beliau dan para sahabat bengkak, "
        "lalu Allah menurunkan keringanan di akhir surah tersebut sehingga shalat malam menjadi sunnah. "
        "Kemudian aku bertanya tentang shalat witir Rasulullah ﷺ. ‘Ā’isyah berkata: “Kami menyiapkan siwak dan air wudhunya; beliau bangun malam, bersiwak, berwudhu, "
        "lalu shalat delapan rakaat tanpa duduk kecuali pada rakaat kedelapan (berdzikir dan berdoa), lalu salam yang terdengar oleh kami, kemudian shalat dua rakaat sambil duduk setelah salam, "
        "lalu shalat satu rakaat — maka itulah sebelas rakaat, wahai anakku. Ketika Rasulullah ﷺ telah berusia lanjut dan badannya bertambah gemuk, beliau shalat witir tujuh rakaat "
        "dan dua rakaat sambil duduk setelah salam — maka itulah sembilan rakaat, wahai anakku. Apabila beliau shalat suatu shalat, beliau suka merutinkannya; "
        "jika tertinggal shalat malam karena tidur atau sakit, beliau shalat dua belas rakaat di siang hari. Aku tidak pernah mengetahui Nabi Allah ﷺ membaca Al-Qur’an seluruhnya dalam satu malam, "
        "atau shalat semalam penuh hingga pagi, atau berpuasa sebulan penuh selain Ramadhan.” "
        "Ketika aku menceritakannya kepada Ibnu ‘Abbās, ia berkata: “Beliau benar; seandainya aku biasa masuk menemuinya, tentu aku akan mendatanginya langsung.”"
    ),
    3786: (
        "Telah mengabarkan kepada kami Muḥammad ibn Rāfi‘ an-Naisābūrī yang tsiqah dan tepercaya, ia berkata: telah menceritakan kepada kami ‘Abdurrazzāq, "
        "dari Ma‘mar, dari az-Zuhrī, dari ‘Urwah, dari ‘Ā’isyah, ia berkata:\n\n"
        "Para istri Nabi ﷺ berkumpul lalu mengutus Fāṭimah kepada Nabi ﷺ untuk memohon keadilan dalam perlakuan terhadap putri Abū Quḥāfah (‘Ā’isyah). "
        "Fāṭimah masuk menemui Nabi ﷺ yang saat itu sedang bersama ‘Ā’isyah dalam satu selimut, lalu menyampaikan pesan mereka. "
        "Nabi ﷺ bersabda kepada Fāṭimah: “Apakah engkau mencintaiku?” Ia menjawab: “Ya.” Beliau bersabda: “Maka cintailah ia (‘Ā’isyah).” "
        "Fāṭimah kembali dan memberitahu mereka, lalu mereka mengutus Zainab binti Jaḥsy — yang kedudukannya paling menyaingi ‘Ā’isyah di antara para istri Nabi ﷺ. "
        "Zainab menyampaikan hal serupa lalu mulai mencela ‘Ā’isyah. ‘Ā’isyah memperhatikan wajah Nabi ﷺ apakah beliau mengizinkannya membalas, hingga akhirnya ‘Ā’isyah membalas dan membungkam Zainab. "
        "Nabi ﷺ bersabda: “Sesungguhnya ia adalah putri Abū Bakar.” ‘Ā’isyah berkata: “Aku belum pernah melihat seorang wanita yang lebih baik, lebih banyak bersedekah, "
        "lebih menyambung silaturahim, dan lebih bersungguh-sungguh mendekatkan diri kepada Allah selain Zainab, hanya saja ia memiliki ketajaman emosi yang segera reda.”\n\n"
        "Abū ‘Abdirraḥmān (an-Nasā’ī) berkata: “Riwayat ini keliru; yang benar adalah riwayat sebelumnya.”"
    ),
    3807: (
        "Telah mengabarkan kepada kami Muḥammad ibn Basysyār, ia berkata: telah menceritakan kepada kami ‘Amr ibn ‘Āṣim, "
        "ia berkata: telah menceritakan kepada kami ‘Imrān Abū al-‘Awwām al-Qaṭṭān, ia berkata: telah menceritakan kepada kami Ma‘mar, "
        "dari az-Zuhrī, dari Anas ibn Mālik, ia berkata:\n\n"
        "Ketika Rasulullah ﷺ wafat, sebagian orang Arab murtad. ‘Umar berkata: “Wahai Abū Bakar, bagaimana engkau memerangi orang-orang Arab?” "
        "Abū Bakar raḍiyallāhu ‘anhu menjawab: “Sesungguhnya Rasulullah ﷺ bersabda: ‘Aku diperintahkan memerangi manusia hingga mereka bersaksi bahwa tidak ada ilah selain Allah "
        "dan aku adalah utusan Allah, serta mereka mendirikan shalat dan menunaikan zakat.’ Demi Allah, seandainya mereka menahan seekor anak kambing (‘anāq) "
        "yang dahulu mereka tunaikan kepada Rasulullah ﷺ, pasti aku akan memerangi mereka karenanya.” "
        "‘Umar raḍiyallāhu ‘anhu berkata: “Ketika aku melihat Allah melapangkan dada Abū Bakar untuk pendapat itu, aku pun yakin bahwa itulah kebenaran.”\n\n"
        "Abū ‘Abdirraḥmān (an-Nasā’ī) berkata: “‘Imrān al-Qaṭṭān tidak kuat dalam hadis, dan hadis ini keliru; yang benar adalah hadis sebelumnya dari az-Zuhrī dari ‘Ubaidullāh ibn ‘Abdillāh dari Abū Hurairah.”"
    ),
    3826: (
        "Telah mengabarkan kepada kami Muḥammad ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Khālid, "
        "ia berkata: telah menceritakan kepada kami Syu‘bah, dari ‘Ubaidullāh ibn Abī Bakar, dari Anas, dari Nabi ﷺ. "
        "(Jalur lain:) telah memberitakan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami an-Naḍr ibn Syumail, "
        "ia berkata: telah menceritakan kepada kami Syu‘bah, dari ‘Ubaidullāh ibn Abī Bakar, ia berkata: aku mendengar Anas berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Dosa-dosa besar adalah: menyekutukan Allah (syirik), durhaka kepada kedua orang tua, membunuh jiwa, dan kesaksian/perkataan dusta (qauluz zūr).”"
    ),
    3908: (
        "Telah mengabarkan kepada kami Muḥammad ibn al-Mutsannā, ia berkata: telah menceritakan kepada kami ‘Affān, "
        "ia berkata: telah menceritakan kepada kami Ḥammād ibn Salamah, ia berkata: telah menceritakan kepada kami Ayyūb, Ḥabīb, Yūnus, dan Qatādah, "
        "dari Muḥammad ibn Sīrīn, dari Salmān ibn ‘Āmir aḍ-Ḍabbī:\n\n"
        "Bahwa Rasulullah ﷺ bersabda: “Pada kelahiran seorang anak laki-laki ada kewajiban/sunnah aqiqah, maka alirkanlah darah (sembelihlah hewan) untuknya dan singkirkanlah kotoran (cukur rambutnya).”"
    ),
    3919: (
        "Telah mengabarkan kepada kami Suwaid ibn Naṣr, ia berkata: telah memberitakan kepada kami ‘Abdullāh — yakni Ibnu al-Mubārak — "
        "dari Yaḥyā — yaitu Ibnu Zurārah ibn Kuraim ibn al-Ḥārits ibn ‘Amr al-Bāhilī — ia berkata: aku mendengar ayahku menyebutkan bahwa ia mendengar kakeknya, "
        "al-Ḥārits ibn ‘Amr, menceritakan bahwa ia bertemu Rasulullah ﷺ pada Haji Wada‘ di atas untanya al-‘Aḍbā’:\n\n"
        "Aku mendatangi beliau dari satu sisi lalu berkata: “Wahai Rasulullah, demi ayah dan ibuku, mohonkanlah ampunan untukku!” Beliau bersabda: “Semoga Allah mengampuni kalian.” "
        "Lalu aku berpindah ke sisi yang lain berharap beliau mengkhususkan doa untukku, dan berkata: “Wahai Rasulullah, mohonkanlah ampunan untukku!” "
        "Beliau memberi isyarat dengan tangannya seraya bersabda: “Semoga Allah mengampuni kalian.” "
        "Lalu seseorang bertanya: “Wahai Rasulullah, bagaimana dengan ‘atīrah dan fara‘ (sembelihan tradisi jahiliah)?” "
        "Beliau bersabda: “Barang siapa mau menyembelih ‘atīrah silakan, dan yang tidak mau tidak mengapa; barang siapa mau menyembelih fara‘ silakan, "
        "dan yang tidak mau tidak mengapa; sedangkan pada kambing ada hewan kurbannya.” Beliau menggenggam jari-jarinya kecuali satu jari. "
        "(Hadis ini diriwayatkan pula melalui jalur Hārūn ibn ‘Abdillāh dari ‘Affān dan Hisyām ibn ‘Abdil Malik dari Yaḥyā ibn Zurārah as-Sahmī)."
    ),
    4158: (
        "Telah mengabarkan kepada kami ‘Amr ibn ‘Alī, ia berkata: telah menceritakan kepada kami ‘Abdul Wahhāb, "
        "ia berkata: aku mendengar Yaḥyā ibn Sa‘īd berkata: aku mendengar Nāfi‘ menceritakan dari Ibnu ‘Umar, dari Rasulullah ﷺ:\n\n"
        "“Sesungguhnya dua orang yang berjual beli memiliki hak pilih (khiyār) dalam jual beli mereka berdua selama keduanya belum berpisah, kecuali jual beli yang disertai syarat khiyār.”\n\n"
        "Nāfi‘ berkata: “Maka ‘Abdullāh (Ibnu ‘Umar) apabila membeli sesuatu yang disukainya, ia segera berpisah dari temannya (penjualnya).”"
    ),
    4445: (
        "Telah mengabarkan kepada kami ‘Imrān ibn Bakkār, ia berkata: telah memberitakan kepada kami Aḥmad ibn Khālid, "
        "ia berkata: telah menceritakan kepada kami Muḥammad, dari ‘Aṭā’ ibn Abī Rabāḥ, dari Ṣafwān ibn ‘Abdillāh, "
        "dari kedua pamannya Salamah dan Ya‘lā, kedua putra Umayyah, keduanya berkata:\n\n"
        "“Kami keluar bersama Rasulullah ﷺ dalam Perang Tabuk, dan bersama kami ada seorang kawan yang berkelahi dengan seorang laki-laki muslim. "
        "Laki-laki itu menggigit lengan kawan kami, lalu kawan kami menarik lengannya dari mulut orang itu hingga gigi serinya tanggal. "
        "Orang itu datang kepada Nabi ﷺ menuntut ganti rugi (diyat). Beliau bersabda: ‘Apakah salah seorang di antara kalian mendatangi saudaranya "
        "lalu menggigitnya seperti gigitan unta jantan, kemudian datang meminta diyat? Tidak ada diyat untuknya!’ Maka Rasulullah ﷺ menggugurkan tuntutannya.”"
    ),
    4457: (
        "Telah mengabarkan kepada kami Muḥammad ibn Rāfi‘, ia berkata: telah menceritakan kepada kami ‘Abdurrazzāq, "
        "dari Ma‘mar, dari az-Zuhrī, dari ‘Urwah, dari ‘Ā’isyah:\n\n"
        "Bahwa Nabi ﷺ mengutus Abū Jahm ibn Ḥudzaifah sebagai petugas zakat, lalu seorang laki-laki berselisih dengannya mengenai zakatnya hingga Abū Jahm memukulnya. "
        "Mereka mendatangi Nabi ﷺ dan menuntut: “Qishash, wahai Rasulullah!” Beliau menawarkan ganti rugi sekian dan sekian, namun mereka belum rela; "
        "lalu beliau menawarkan sekian dan sekian hingga mereka pun rela. Rasulullah ﷺ bersabda: “Aku akan berkhutbah di hadapan orang-orang dan memberitahukan kerelaan kalian.” "
        "Mereka menjawab: “Ya.” Ketika Nabi ﷺ berkhutbah dan menyampaikan bahwa mereka telah rela menerima tawaran tersebut, mereka justru berkata: “Tidak!” "
        "Maka kaum Muhajirin hendak bertindak terhadap mereka, namun Rasulullah ﷺ memerintahkan agar menahan diri. Kemudian beliau memanggil mereka kembali dan bertanya: "
        "“Apakah kalian sudah rela?” Mereka menjawab: “Ya.” Beliau bersabda: “Aku akan berkhutbah dan memberitahu kerelaan kalian.” Mereka menjawab: “Ya.” "
        "Lalu beliau berkhutbah dan bertanya: “Apakah kalian sudah rela?” Mereka menjawab: “Ya.”"
    ),
    4545: (
        "Telah mengabarkan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah memberitakan kepada kami an-Naḍr ibn Syumail, "
        "ia berkata: telah menceritakan kepada kami Syu‘bah, dari ‘Ubaidullāh ibn Abī Bakar, ia berkata: aku mendengar Anas berkata: Rasulullah ﷺ bersabda. "
        "(Jalur lain:) telah mengabarkan kepada kami Muḥammad ibn ‘Abdil A‘lā, ia berkata: telah menceritakan kepada kami Khālid, "
        "ia berkata: telah menceritakan kepada kami Syu‘bah, dari ‘Ubaidullāh ibn Abī Bakar, dari Anas, dari Nabi ﷺ, beliau bersabda:\n\n"
        "“Dosa-dosa besar adalah: menyekutukan Allah (syirik), durhaka kepada kedua orang tua, membunuh jiwa, dan perkataan dusta (qauluz zūr).”"
    ),
    4584: (
        "Telah mengabarkan kepada kami Suwaid ibn Naṣr, ia berkata: telah memberitakan kepada kami ‘Abdullāh, dari Syu‘bah, "
        "dari Qatādah, dari Anas ibn Mālik, bahwa Nabi ﷺ bersabda: “Tidak beriman salah seorang di antara kalian hingga ia mencintai untuk saudaranya apa yang ia cintai untuk dirinya sendiri.”\n\n"
        "Al-Qāḍī (Ibnu al-Kassār) berkata: Aku mendengar ‘Abduṣ Ṣamad al-Bukhārī berkata: “Ḥafṣ ibn ‘Umar yang meriwayatkan dari ‘Abdurraḥmān ibn Mahdī tidak kukenal, "
        "kecuali jika huruf wāw-nya gugur dari nama Ḥafṣ ibn ‘Amr ar-Rabālī yang terkenal meriwayatkan dari penduduk Bashrah, dan ia tsiqah. "
        "Ia menyebutnya dalam kabar ini pada hadis Manṣūr ibn Sa‘d di bab Sifat Seorang Muslim. Aku mendengarnya berkata: Aku tidak mengetahui seorang pun meriwayatkan hadis Anas ibn Mālik yang marfū‘ "
        "‘Aku diperintahkan memerangi manusia...’ dengan tambahan lafal ‘mereka menghadap kiblat kami, memakan sembelihan kami, dan shalat seperti shalat kami’ dari Ḥumaid aṭ-Ṭawīl "
        "selain ‘Abdullāh ibn al-Mubārak dan Yaḥyā ibn Ayyūb al-Baṣrī — dan hadis itu tercantum dalam juz ini pada bab Apa yang Diperangi dari Manusia.”"
    ),
    4944: (
        "Telah mengabarkan kepada kami Isḥāq ibn Ibrāhīm, ia berkata: telah menceritakan kepada kami Wakī‘, ia berkata: telah menceritakan kepada kami Ibnu Juraij. "
        "(Jalur lain:) telah memberitakan kepada kami Muḥammad ibn Manṣūr, ia berkata: telah menceritakan kepada kami Sufyān, ia berkata: telah menceritakan kepadaku Ibnu Juraij, "
        "dari Ibnu Abī Mulaikah, dari ‘Ā’isyah, ia berkata:\n\n"
        "Rasulullah ﷺ bersabda: “Sesungguhnya laki-laki yang paling dibenci oleh Allah adalah orang yang paling keras dalam permusuhan dan perdebatan (al-aladd al-khaṣim).”"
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

    print(f"Tahap 25h selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
