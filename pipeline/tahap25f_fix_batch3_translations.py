#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap25f_fix_batch3_translations.py
Melengkapi 15 hadis terakhir Batch 3 (Tirmidzi 13, Ahmad 1, Bukhari 1) dari daftar 37 hadis terpotong
secara akurat mengacu langsung pada matan Arab dan komentar Imam at-Tirmidzi di chunks/.
"""

import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXES = {
    14092: (
        "Telah menceritakan kepada kami Aḥmad ibn Manī‘, telah menceritakan kepada kami al-Ḥasan ibn Sawwār, "
        "telah menceritakan kepada kami Laits ibn Sa‘d, dari Mu‘āwiyah ibn Ṣāliḥ, bahwa ‘Abdurraḥmān ibn Jubair ibn Nufair "
        "menceritakan kepadanya dari ayahnya, dari Ka‘b ibn ‘Iyāḍ, ia berkata:\n\n"
        "Aku mendengar Nabi ﷺ bersabda: “Sesungguhnya setiap umat memiliki fitnah (ujian), dan fitnah umatku adalah harta.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hadis hasan sahih gharib; kami hanya mengetahuinya dari hadis Mu‘āwiyah ibn Ṣāliḥ.”"
    ),
    14136: (
        "Telah menceritakan kepada kami Suwaid ibn Naṣr, telah mengabarkan kepada kami ‘Abdullāh ibn al-Mubārak, "
        "telah mengabarkan kepada kami Ismā‘īl ibn ‘Ayyāsy, telah menceritakan kepadaku Abū Salamah al-Ḥimṣī dan Ḥabīb ibn Ṣāliḥ, "
        "dari Yaḥyā ibn Jābir aṭ-Ṭā’ī, dari Miqdām ibn Ma‘dī Karib, ia berkata:\n\n"
        "Aku mendengar Rasulullah ﷺ bersabda: “Tidaklah seorang anak Adam memenuhi suatu wadah yang lebih buruk daripada perutnya. "
        "Cukuplah bagi anak Adam beberapa suap makanan yang dapat menegakkan tulang punggungnya. Jika memang tidak dapat dihindari (untuk makan lebih banyak), "
        "maka sepertiga untuk makanannya, sepertiga untuk minumannya, dan sepertiga untuk napasnya.”\n\n"
        "Telah menceritakan kepada kami al-Ḥasan ibn ‘Arafah, telah menceritakan kepada kami Ismā‘īl ibn ‘Ayyāsy dengan redaksi serupa, "
        "dan ia berkata: “Miqdām ibn Ma‘dī Karib dari Nabi ﷺ” tanpa menyebut “Aku mendengar Nabi ﷺ”.\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih.”"
    ),
    14138: (
        "Telah menceritakan kepada kami Suwaid ibn Naṣr, telah mengabarkan kepada kami ‘Abdullāh ibn al-Mubārak, "
        "telah mengabarkan kepada kami Ḥaiwah ibn Syuraiḥ, telah mengabarkan kepadaku al-Walīd ibn Abī al-Walīd Abū ‘Utsmān al-Madā’inī, "
        "bahwa ‘Uqbah ibn Muslim menceritakan kepadanya, bahwa Syufayy al-Aṣbaḥī menceritakan kepadanya:\n\n"
        "Bahwa ia memasuki Madinah, lalu melihat seorang laki-laki yang dikerumuni banyak orang. Ia bertanya: “Siapakah ini?” Mereka menjawab: “Abū Hurairah.” "
        "Maka aku mendekatinya hingga duduk di hadapannya saat ia sedang menyampaikan hadis kepada orang-orang. Ketika ia diam dan suasana sepi, "
        "aku berkata kepadanya: “Aku memohon kepadamu dengan hak dan kebenaran, sampaikanlah kepadaku satu hadis yang engkau dengar dari Rasulullah ﷺ, "
        "yang engkau pahami dan engkau ketahui.” Abū Hurairah berkata: “Baik, aku akan menceritakan kepadamu sebuah hadis yang diceritakan Rasulullah ﷺ kepadaku, "
        "yang aku pahami dan aku ketahui.” Kemudian Abū Hurairah terisak keras hingga hampir pingsan, lalu diam sejenak, kemudian sadar dan berkata: "
        "“Sungguh aku akan menceritakan kepadamu sebuah hadis yang diceritakan Rasulullah ﷺ kepadaku di rumah ini, tidak ada seorang pun bersama kami selain aku dan beliau.” "
        "Kemudian ia terisak lagi, lalu sadar dan mengusap wajahnya, dan mengulanginya hingga terisak sangat keras lalu jatuh tersungkur pada wajahnya; "
        "aku pun menopangnya cukup lama hingga ia sadar dan berkata:\n\n"
        "Rasulullah ﷺ menceritakan kepadaku bahwa Allah Tabāraka wa Ta‘ālā pada hari Kiamat turun kepada para hamba untuk memberi keputusan di antara mereka, "
        "sementara setiap umat berlutut. Orang pertama yang dipanggil adalah seorang yang mengumpulkan (menghafal) Al-Qur’an, seorang yang berperang di jalan Allah, "
        "dan seorang yang berlimpah harta. Allah berfirman kepada pembaca Al-Qur’an: ‘Bukankah Aku telah mengajarkan kepadamu apa yang Aku turunkan kepada Rasul-Ku?’ "
        "Ia menjawab: ‘Benar, wahai Tuhanku.’ Allah berfirman: ‘Lalu apa yang engkau amalkan dari apa yang telah engkau ketahui?’ Ia menjawab: ‘Aku membacanya di waktu malam dan siang.’ "
        "Allah berfirman kepadanya: ‘Engkau berdusta,’ dan para malaikat pun berkata: ‘Engkau berdusta.’ Allah berfirman: ‘Bahkan engkau hanya ingin dikatakan bahwa fulan adalah seorang qari (ahli baca), dan hal itu telah dikatakan.’ "
        "Kemudian didatangkanlah pemilik harta. Allah berfirman kepadanya: ‘Bukankah Aku telah melapangkan rezeki bagimu hingga Aku tidak membiarkanmu membutuhkan siapa pun?’ "
        "Ia menjawab: ‘Benar, wahai Tuhanku.’ Allah berfirman: ‘Lalu apa yang engkau amalkan dari apa yang Aku berikan kepadamu?’ Ia menjawab: ‘Aku menyambung silaturahim dan bersedekah.’ "
        "Allah berfirman kepadanya: ‘Engkau berdusta,’ dan para malaikat pun berkata: ‘Engkau berdusta.’ Allah Ta‘ālā berfirman: ‘Bahkan engkau hanya ingin dikatakan bahwa fulan itu dermawan, dan hal itu telah dikatakan.’ "
        "Kemudian didatangkanlah orang yang terbunuh di jalan Allah. Allah berfirman kepadanya: ‘Dalam rangka apa engkau terbunuh?’ Ia menjawab: ‘Aku diperintahkan berjihad di jalan-Mu, maka aku berperang hingga terbunuh.’ "
        "Allah Ta‘ālā berfirman kepadanya: ‘Engkau berdusta,’ dan para malaikat pun berkata: ‘Engkau berdusta.’ Allah berfirman: ‘Bahkan engkau hanya ingin dikatakan bahwa fulan itu pemberani, dan hal itu telah dikatakan.’\n\n"
        "Kemudian Rasulullah ﷺ menepuk lututku dan bersabda: “Wahai Abū Hurairah, mereka bertiga itulah makhluk Allah pertama yang api neraka dinyalakan dengan mereka pada hari Kiamat.”\n\n"
        "Al-Walīd Abū ‘Utsmān berkata: ‘Uqbah ibn Muslim mengabarkan kepadaku bahwa Syufayy inilah yang menemui Mu‘āwiyah lalu menceritakan hadis ini kepadanya. "
        "Abū ‘Utsmān berkata: al-‘Alā’ ibn Abī Ḥakīm menceritakan kepadaku bahwa ia adalah algojo Mu‘āwiyah; ada seorang laki-laki masuk menemui Mu‘āwiyah lalu menceritakan hadis ini dari Abū Hurairah. "
        "Mu‘āwiyah berkata: ‘Jika terhadap mereka saja diperlakukan seperti ini, lalu bagaimana dengan manusia lainnya?’ Kemudian Mu‘āwiyah menangis sangat keras hingga kami menyangka ia akan binasa, "
        "dan kami berkata: ‘Orang ini datang kepada kita membawa keburukan.’ Lalu Mu‘āwiyah sadar, mengusap wajahnya, dan berkata: ‘Maha Benar Allah dan Rasul-Nya: "
        "Barang siapa menghendaki kehidupan dunia dan perhiasannya, niscaya Kami berikan kepada mereka balasan pekerjaan mereka di dunia dengan sempurna dan mereka di dunia tidak akan dirugikan; "
        "itulah orang-orang yang tidak memperoleh di akhirat kecuali neraka, dan lenyaplah di akhirat itu apa yang telah mereka usahakan di dunia dan sia-sialah apa yang telah mereka kerjakan.’ (QS. Hūd: 15–16).\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan gharib.”"
    ),
    14179: (
        "Telah menceritakan kepada kami Suwaid ibn Naṣr, telah mengabarkan kepada kami Ibnu al-Mubārak, "
        "telah mengabarkan kepada kami ‘Abdurraḥmān ibn Yazīd ibn Jābir, telah menceritakan kepadaku Sulaim ibn ‘Āmir, "
        "telah menceritakan kepada kami al-Miqdād, sahabat Rasulullah ﷺ, ia berkata:\n\n"
        "Aku mendengar Rasulullah ﷺ bersabda: “Apabila tiba hari Kiamat, matahari didekatkan kepada para hamba hingga berjarak satu mil atau dua mil.” "
        "Sulaim berkata: “Aku tidak tahu ‘mil’ mana yang dimaksudkan, apakah jarak perjalanan di bumi ataukah batang celak (mīl) yang dipakai bercelak mata.” "
        "Beliau bersabda: “Matahari pun memanggang mereka sehingga mereka berada dalam keringat sesuai kadar amal-amal mereka. "
        "Di antara mereka ada yang keringatnya sampai kedua mata kakinya, ada yang sampai kedua lututnya, ada yang sampai pinggangnya, "
        "dan ada yang benar-benar dikekang oleh keringatnya.” Lalu aku melihat Rasulullah ﷺ menunjuk dengan tangannya ke mulutnya, yakni mengekangnya.\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih. Dalam bab ini terdapat riwayat dari Abū Sa‘īd dan Ibnu ‘Umar.”"
    ),
    14207: (
        "Telah menceritakan kepada kami Muḥammad ibn Ḥātim al-Mu’addib, telah menceritakan kepada kami ‘Ammār ibn Muḥammad — keponakan Sufyān ats-Tsaurī — "
        "telah menceritakan kepada kami Abū al-Jārūd al-A‘mā, namanya Ziyād ibn al-Mundzir al-Hamdānī, dari ‘Aṭiyyah al-‘Aufī, dari Abū Sa‘īd al-Khudrī, ia berkata: "
        "Rasulullah ﷺ bersabda:\n\n"
        "“Mukmin mana pun yang memberi makan seorang mukmin yang sedang kelaparan, maka Allah akan memberinya makan pada hari Kiamat dari buah-buahan surga. "
        "Mukmin mana pun yang memberi minum seorang mukmin yang sedang kehausan, maka Allah akan memberinya minum pada hari Kiamat dari ar-Raḥīq al-Makhtūm (minuman surga yang tersegel). "
        "Dan mukmin mana pun yang memberi pakaian seorang mukmin yang tidak berpakaian, maka Allah akan memberinya pakaian dari sutra hijau surga.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini gharib. Diriwayatkan pula hadis ini dari ‘Aṭiyyah dari Abū Sa‘īd secara mauqūf, dan riwayat mauqūf itu lebih sahih dan lebih tepat menurut kami.”"
    ),
    14308: (
        "Telah menceritakan kepada kami Sa‘īd ibn Ya‘qūb aṭ-Ṭālaqānī, telah menceritakan kepada kami Ibnu al-Mubārak, "
        "telah mengabarkan kepada kami Ḥumaid aṭ-Ṭawīl, dari Anas ibn Mālik, ia berkata: Rasulullah ﷺ bersabda:\n\n"
        "“Aku diperintahkan untuk memerangi manusia hingga mereka bersaksi bahwa tidak ada ilah (yang berhak disembah) selain Allah dan bahwa Muḥammad adalah hamba dan Rasul-Nya, "
        "serta mereka menghadap kiblat kami, memakan sembelihan kami, dan melaksanakan shalat sebagaimana shalat kami. "
        "Apabila mereka telah melakukan hal itu, maka haram atas kami darah dan harta mereka kecuali dengan haknya; bagi mereka hak seperti kaum muslimin dan atas mereka kewajiban seperti kaum muslimin.”\n\n"
        "Dalam bab ini terdapat riwayat dari Mu‘ādz ibn Jabal dan Abū Hurairah. Abū ‘Īsā (at-Tirmidzī) berkata: "
        "“Hadis ini hasan sahih gharib dari jalur ini; dan Yaḥyā ibn Ayyūb juga meriwayatkannya dari Ḥumaid dari Anas dengan redaksi serupa.”"
    ),
    14338: (
        "Telah menceritakan kepada kami Suwaid ibn Naṣr, telah mengabarkan kepada kami ‘Abdullāh, dari Laits ibn Sa‘d, "
        "telah menceritakan kepadaku ‘Āmir ibn Yaḥyā, dari Abū ‘Abdirraḥmān al-Ma‘āfirī kemudian al-Ḥubulī, ia berkata: "
        "Aku mendengar ‘Abdullāh ibn ‘Amr ibn al-‘Āṣ berkata: Rasulullah ﷺ bersabda:\n\n"
        "“Sesungguhnya Allah akan menyelamatkan seorang laki-laki dari umatku di hadapan seluruh makhluk pada hari Kiamat. "
        "Lalu dibentangkan di hadapannya sembilan puluh sembilan gulungan catatan (dosa), setiap gulungan sepanjang pandangan mata. "
        "Kemudian Allah berfirman: ‘Apakah engkau mengingkari sesuatu dari catatan ini? Apakah para malaikat pencatat-Ku telah berlaku zalim kepadamu?’ "
        "Ia menjawab: ‘Tidak, wahai Tuhanku.’ Allah berfirman: ‘Apakah engkau memiliki alasan (uzur)?’ Ia menjawab: ‘Tidak, wahai Tuhanku.’ "
        "Allah berfirman: ‘Tentu, sesungguhnya engkau memiliki satu kebaikan di sisi-Ku; pada hari ini tidak ada kezaliman atasmu.’ "
        "Maka dikeluarkanlah sebuah kartu (biṭāqah) yang bertuliskan: Asyhadu allā ilāha illallāh wa asyhadu anna Muḥammadan ‘abduhū wa rasūluh. "
        "Allah berfirman: ‘Hadirilah penimbangan amalmu.’ Ia berkata: ‘Wahai Tuhanku, apalah arti kartu kecil ini dibanding gulungan-gulungan catatan sebanyak ini?’ "
        "Allah berfirman: ‘Sesungguhnya engkau tidak akan dizalimi.’ Maka gulungan-gulungan itu diletakkan di satu daun timbangan dan kartu itu di daun timbangan lainnya; "
        "ternyata gulungan-gulungan itu terangkat ringan dan kartu itu lebih berat, maka tidak ada sesuatu pun yang lebih berat daripada nama Allah.”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan gharib.” Telah menceritakan kepada kami Qutaibah, telah menceritakan kepada kami Ibnu Lahī‘ah, "
        "dari ‘Āmir ibn Yaḥyā dengan sanad ini redaksi yang serupa."
    ),
    14485: (
        "Telah menceritakan kepada kami Muḥammad ibn Basysyār, telah menceritakan kepada kami Yaḥyā ibn Sa‘īd al-Qaṭṭān, "
        "dari Tsābit ibn ‘Umārah al-Ḥanafī, dari Ghunaim ibn Qais, dari Abū Mūsā, dari Nabi ﷺ, beliau bersabda:\n\n"
        "“Setiap mata itu (bisa) berzina, dan seorang wanita apabila ia memakai wewangian lalu melewati suatu majelis, maka ia adalah begini dan begitu — yakni (seperti) pezina.”\n\n"
        "Dalam bab ini terdapat riwayat dari Abū Hurairah. Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih.”"
    ),
    14758: (
        "Telah menceritakan kepada kami Ibnu Abī ‘Umar, telah menceritakan kepada kami Sufyān, dari ‘Amr ibn Dīnār, dari Sa‘īd ibn Jubair, ia berkata: "
        "Aku berkata kepada Ibnu ‘Abbās: “Sesungguhnya Nauf al-Bikālī mengklaim bahwa Mūsā sahabat Bani Israil bukanlah Mūsā yang bersama Khaḍir.” "
        "Ibnu ‘Abbās berkata: “Musuh Allah itu keliru/berdusta! Aku mendengar Ubay ibn Ka‘b berkata: Aku mendengar Rasulullah ﷺ bersabda:\n\n"
        "‘Mūsā berdiri berkhutbah di hadapan Bani Israil, lalu ia ditanya: Siapakah manusia yang paling berilmu? Mūsā menjawab: Aku. "
        "Maka Allah menegurnya karena ia tidak mengembalikan ilmu itu kepada Allah, lalu Allah mewahyukan kepadanya bahwa ada seorang hamba di antara hamba-hamba-Ku "
        "di pertemuan dua laut yang lebih berilmu darimu. Mūsā berkata: Wahai Tuhanku, bagaimana aku bisa menemuinya? "
        "Allah berfirman: Bawalah seekor ikan di dalam keranjang; di mana engkau kehilangan ikan itu, di sanalah ia berada. "
        "Maka berangkatlah Mūsā bersama pemuda pembantunya, Yūsya‘ ibn Nūn. Ketika keduanya sampai di sebuah batu besar, keduanya tertidur. "
        "Ikan itu melompat keluar dari keranjang lalu masuk ke laut, dan Allah menahan aliran air hingga membentuk seperti terowongan yang menakjubkan bagi keduanya. "
        "Keduanya berjalan sepanjang sisa hari dan malam itu, dan pembantu Mūsā lupa memberitahukannya. Keesokan paginya Mūsā berkata: "
        "Bawalah kemari makanan pagi kita, sungguh kita telah merasa letih karena perjalanan ini (QS. al-Kahfi: 62). "
        "Pembantunya berkata: Tahukah engkau tatkala kita mencari tempat berlindung di batu itu, sesungguhnya aku lupa menceritakan tentang ikan itu dan tidak ada yang melupakanku kecuali setan (QS. al-Kahfi: 63). "
        "Mūsā berkata: Itulah tempat yang kita cari! Lalu keduanya kembali mengikuti jejak langkah mereka (QS. al-Kahfi: 64).’\n\n"
        "Keduanya pun menelusuri jejak mereka hingga tiba di batu tersebut, dan di sana Mūsā melihat seorang laki-laki berselimut kain (Khaḍir). "
        "Mūsā mengucapkan salam, lalu Khaḍir berkata: ‘Bagaimana ada salam di negerimu ini?’ Mūsā menjawab: ‘Aku Mūsā.’ Khaḍir bertanya: ‘Mūsā Bani Israil?’ Ia menjawab: ‘Ya.’ "
        "Khaḍir berkata: ‘Wahai Mūsā, engkau memiliki sebagian ilmu Allah yang diajarkan-Nya kepadamu dan tidak aku ketahui, dan aku memiliki sebagian ilmu Allah yang diajarkan-Nya kepadaku dan tidak engkau ketahui.’ "
        "Mūsā meminta izin mengikutinya untuk belajar, dan Khaḍir mensyaratkan agar Mūsā tidak bertanya tentang apa pun sampai ia sendiri yang menerangkannya. "
        "Keduanya lalu menaiki perahu tanpa membayar ongkos, kemudian Khaḍir melubangi papan perahu tersebut sehingga Mūsā memprotesnya dan diingatkan oleh Khaḍir (peringatan pertama, karena lupa). "
        "Kemudian keduanya bertemu seorang anak kecil yang sedang bermain lalu Khaḍir membunuhnya; Mūsā kembali memprotes keras dan Khaḍir memperingatkannya untuk kedua kalinya. "
        "Mūsā berjanji jika ia bertanya sekali lagi maka tidak usah menemaninya lagi. Lalu keduanya mendatangi penduduk suatu negeri untuk meminta jamuan, tetapi mereka menolak menjamu. "
        "Di sana keduanya mendapati dinding yang hampir roboh lalu Khaḍir menegakkannya kembali. Mūsā berkata: ‘Seandainya engkau mau, niscaya engkau dapat mengambil upah atas itu.’ "
        "Khaḍir berkata: ‘Inilah perpisahan antara aku dan engkau; aku akan memberitahukan kepadamu maksud dari perbuatan yang engkau tidak mampu bersabar atasnya.’\n\n"
        "Rasulullah ﷺ bersabda: ‘Semoga Allah merahmati Mūsā; sungguh kami berharap seandainya ia bersabar sehingga kisah keduanya diceritakan lebih banyak lagi kepada kita.’ "
        "Beliau juga bersabda: ‘Pertanyaan pertama dari Mūsā adalah karena lupa.’ Kemudian seekor burung pipit hinggap di tepi perahu lalu mematuk setetes air laut, "
        "dan Khaḍir berkata kepada Mūsā: ‘Tidaklah ilmuku dan ilmumu mengurangi ilmu Allah melainkan seperti berkurangnya air laut ini oleh patukan burung tersebut.’\n\n"
        "Sa‘īd ibn Jubair berkata: Ibnu ‘Abbās membaca (qira’ah): ‘Di hadapan mereka ada seorang raja yang merampas setiap perahu yang baik,’ dan ‘Adapun anak itu, maka ia kafir.’ "
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan sahih.” Az-Zuhrī dan Abū Isḥāq al-Hamdānī juga meriwayatkannya dengan sanad serupa, "
        "dan ‘Alī ibn al-Madīnī bercerita pernah berhaji semata-mata demi mendengar tambahan kisah ini langsung dari Sufyān dari ‘Amr ibn Dīnār.”"
    ),
    14785: (
        "Telah menceritakan kepada kami ‘Abd ibn Ḥumaid, telah menceritakan kepada kami Rauḥ ibn ‘Ubādah, "
        "dari ‘Ubaidullāh ibn al-Akhnas, telah mengabarkan kepadaku ‘Amr ibn Syu‘aib, dari ayahnya, dari kakeknya, ia berkata:\n\n"
        "Ada seorang laki-laki bernama Martsad ibn Abī Martsad yang biasa mengangkut para tawanan dari Makkah untuk dibawa ke Madinah. "
        "Di Makkah ada seorang perempuan pezina bernama ‘Anāq yang dahulu adalah temannya. Suatu malam yang terang bulan, ketika Martsad berjanji membawa seorang tawanan Makkah, "
        "ia berteduh di bawah bayangan tembok. ‘Anāq melihat bayangannya, mengenalinya, dan mengajaknya bermalam. Martsad menolak: ‘Wahai ‘Anāq, Allah telah mengharamkan zina.’ "
        "‘Anāq lalu berteriak membangunkan penduduk kemah sehingga delapan orang mengejarnya. Martsad melarikan diri ke al-Khandamah dan bersembunyi di dalam gua; "
        "para pengejar itu berdiri di atas kepalanya hingga buang air kecil, namun Allah membutakan penglihatan mereka darinya. Setelah mereka pergi, Martsad kembali membawa kawannya "
        "hingga tiba di Idzkhir, melepaskan belenggunya, dan membawanya sampai ke Madinah. Ia pun datang kepada Rasulullah ﷺ dan bertanya: ‘Wahai Rasulullah, bolehkah aku menikahi ‘Anāq?’ "
        "Rasulullah ﷺ terdiam dan tidak menjawab sedikit pun hingga turun ayat: ‘Laki-laki yang berzina tidak mengawini melainkan perempuan yang berzina atau perempuan yang musyrik, "
        "dan perempuan yang berzina tidak dikawini melainkan oleh laki-laki yang berzina atau laki-laki yang musyrik, dan yang demikian itu diharamkan atas orang-orang yang mukmin.’ (QS. an-Nūr: 3). "
        "Maka Rasulullah ﷺ bersabda: ‘Wahai Martsad, laki-laki pezina tidak menikahi kecuali perempuan pezina atau musyrik, dan perempuan pezina tidak dinikahi kecuali oleh laki-laki pezina atau musyrik; maka janganlah engkau menikahinya.’”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini hasan gharib; kami tidak mengetahuinya kecuali dari jalur ini.”"
    ),
    14788: (
        "Telah menceritakan kepada kami Maḥmūd ibn Ghailān, telah menceritakan kepada kami Abū Usāmah, dari Hisyām ibn ‘Urwah, "
        "telah mengabarkan kepadaku ayahku, dari ‘Ā’isyah, ia berkata:\n\n"
        "Ketika beredar tuduhan dusta (al-ifk) tentang diriku dan aku belum mengetahuinya, Rasulullah ﷺ berdiri berkhutbah lalu bersyahadat dan memuji Allah, kemudian bersabda: "
        "“Amma ba‘du, berilah aku masukan mengenai orang-orang yang menuduh keluargaku. Demi Allah, aku tidak pernah mengetahui keburukan sedikit pun pada keluargaku, "
        "dan mereka menuduhnya bersama seseorang yang demi Allah aku tidak pernah mengetahui keburukan sedikit pun padanya; ia tidak pernah masuk ke rumahku kecuali aku sedang hadir, "
        "dan tidaklah aku pergi dalam suatu safar kecuali ia ikut bersamaku.” Sa‘d ibn Mu‘ādz raḍiyallāhu ‘anhu berdiri dan berkata: ‘Izinkanlah aku memenggal leher mereka, wahai Rasulullah.’ "
        "Lalu seorang laki-laki dari suku Khazraj berdiri dan menukas bahwa Sa‘d bersikap demikian karena mereka bukan dari suku Aus, hingga hampir terjadi perselisihan antara Aus dan Khazraj di masjid, "
        "sedangkan aku masih belum mengetahui apa pun. Pada sore harinya aku keluar bersama Ummu Misṭaḥ untuk suatu keperluan; ia tersandung lalu mengutuk anaknya: ‘Celakalah Misṭaḥ!’ "
        "Setelah tiga kali tersandung dan aku menegurnya mengapa mencaci anaknya sendiri, ia berkata: ‘Demi Allah, aku tidak mencacinya melainkan karena dirimu,’ lalu ia menceritakan seluruh berita fitnah itu kepadaku. "
        "Aku pun kembali ke rumah dalam keadaan tidak merasakan lagi keperluan yang tadi membuatku keluar, lalu aku jatuh sakit demam. Aku meminta izin kepada Rasulullah ﷺ untuk pulang ke rumah ayahku, "
        "dan beliau mengutus seorang pelayan bersamaku. Aku pun masuk ke rumah dan mendapati Ummu Rūmān berada di bawah dan Abū Bakar berada di lantai atas sedang membaca Al-Qur’an; "
        "ibuku bertanya mengapa aku datang, lalu aku pun menceritakan berita itu kepadanya."
    ),
    14802: (
        "Telah menceritakan kepada kami Muḥammad ibn Ismā‘īl, telah menceritakan kepada kami Ismā‘īl ibn Abī Uwais, "
        "telah menceritakan kepadaku Ibnu Abī az-Zinād, dari Abū az-Zinād, dari ‘Urwah ibn az-Zubair, dari Niyār ibn Mukram al-Aslamī, ia berkata:\n\n"
        "Ketika turun ayat: “Alif Lām Mīm. Bangsa Romawi telah dikalahkan di negeri yang terdekat, dan mereka setelah kekalahannya itu akan menang dalam beberapa tahun (biḍ‘ sinīn).” (QS. ar-Rūm: 1–4), "
        "bangsa Persia saat itu sedang mengalahkan Romawi. Kaum muslimin menyukai kemenangan Romawi karena mereka sama-sama Ahlul Kitab (QS. ar-Rūm: 4–5), "
        "sedangkan kaum Quraisy menyukai kemenangan Persia karena sama-sama tidak beriman kepada kitab suci maupun hari kebangkitan. "
        "Ketika ayat ini turun, Abū Bakar aṣ-Ṣiddīq raḍiyallāhu ‘anhu menyerukannya di penjuru Makkah. Orang-orang musyrik Quraisy mengajaknya bertaruh mengenai hal itu "
        "— dan peristiwa ini terjadi sebelum diharamkannya taruhan (judi). Mereka bertanya berapa lama rentang *biḍ‘* (3 hingga 9 tahun) dan meminta ditetapkan batas tengahnya; "
        "maka Abū Bakar menetapkan enam tahun. Enam tahun berlalu sebelum Romawi menang sehingga kaum musyrikin mengambil harta taruhan Abū Bakar. "
        "Namun ketika memasuki tahun ketujuh, Romawi berhasil mengalahkan Persia. Kaum muslimin sempat menegur Abū Bakar karena menetapkan enam tahun "
        "padahal Allah berfirman *biḍ‘ sinīn* (3 sampai 9 tahun). Pada saat itulah banyak orang yang masuk Islam.\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Hadis ini sahih hasan gharib dari hadis Niyār ibn Mukram; kami tidak mengetahuinya kecuali dari hadis ‘Abdurraḥmān ibn Abī az-Zinād.”"
    ),
    14867: (
        "Telah menceritakan kepada kami Ibnu Abī ‘Umar, telah menceritakan kepada kami Sufyān ibn ‘Uyainah, dari Sallām, "
        "dari ‘Āṣim ibn Abī an-Najūd, dari Abū Wā’il, dari seorang laki-laki dari Rabī‘ah, ia berkata:\n\n"
        "Aku datang ke Madinah dan menemui Rasulullah ﷺ, lalu aku menyebut tentang utusan kaum ‘Ād dan berkata: ‘Aku berlindung kepada Allah agar tidak menjadi seperti utusan kaum ‘Ād.’ "
        "Rasulullah ﷺ bertanya: ‘Apa itu utusan kaum ‘Ād?’ Aku menjawab: ‘Engkau telah bertanya kepada orang yang tepat. Ketika kaum ‘Ād dilanda kekeringan, mereka mengutus Qail. "
        "Ia singgah di rumah Bakr ibn Mu‘āwiyah yang menjamunya dengan khamar dan nyanyian dua biduanita (al-Jarādatān). Lalu ia pergi menuju pegunungan Mahrah dan berdoa memohon hujan "
        "untuk dirinya serta untuk Bakr ibn Mu‘āwiyah sebagai balasan atas khamar yang disuguhkannya. Maka diangkatlah awan-awan dan ia diminta memilih salah satunya; ia memilih awan yang hitam pekat. "
        "Dikatakan kepadanya: Ambillah ia sebagai abu kehancuran yang tidak menyisakan seorang pun dari kaum ‘Ād.’ Disebutkan bahwa angin yang dikirimkan kepada mereka hanya sebesar lubang cincin ini, "
        "kemudian beliau membaca ayat: ‘Ketika Kami kirimkan kepada mereka angin yang membinasakan; angin itu tidak membiarkan suatu apa pun yang dilandanya melainkan dijadikannya seperti serbuk yang hancur.’ (QS. adz-Dzāriyāt: 41–42).”\n\n"
        "Abū ‘Īsā (at-Tirmidzī) berkata: “Lebih dari satu perawi meriwayatkan hadis ini dari Sallām Abū al-Mundzir dari ‘Āṣim dari Abū Wā’il dari al-Ḥārits ibn Ḥassān (disebut juga al-Ḥārits ibn Yazīd al-Bakrī), "
        "yang datang ke Madinah dan melihat masjid penuh sesak dengan orang-orang serta panji-panji hitam berkibar ketika Nabi ﷺ hendak mengutus ‘Amr ibn al-‘Āṣ ke suatu pasukan, lalu ia menyebutkan kisah lengkap seperti riwayat Sufyān ibn ‘Uyainah secara makna.”"
    ),
    38941: (
        "Telah menceritakan kepada kami ‘Abdullāh ibn Maslamah, telah menceritakan kepada kami Ibrāhīm ibn Sa‘d, dari Ibnu Syihāb, dari ‘Amrah, dari ‘Ā’isyah, "
        "Nabi ﷺ bersabda: “Tangan pencuri dipotong jika mencuri senilai seperempat dinar ke atas.” "
        "Hadis ini diikuti (mutāba‘ah) oleh ‘Abdurraḥmān ibn Khālid, keponakan az-Zuhrī, dan Ma‘mar dari az-Zuhrī."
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
            elif hid == 30573:
                tr = (h.get('terjemah') or '').strip()
                marker = "Kata Marwan atau Miswar, sahabat-sahabat Rasulullah"
                if marker in tr:
                    tr = tr.split(marker)[0].rstrip()
                    h['terjemah'] = tr
                    new_snips[hid] = norm_snip(tr)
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

    print(f"Tahap 25f selesai: updated={updated}, changed_chunks={changed_chunks}, slim_upd={slim_upd}")


if __name__ == '__main__':
    main()
