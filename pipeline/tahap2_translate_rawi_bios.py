#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap2_translate_rawi_bios.py
Tahap 2B: Menerjemahkan metadata generasi (thabaqat) dan penilaian ulama rijal
di rawi_bios.json & rawi_bios.js secara deterministik berbasis kamus istilah Jarh wa Ta'dil
klasik (Taqrib at-Tahdzib & al-Kasyif), sambil mempertahankan kutipan Arab asli verbatim.
"""

import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWI_JSON = os.path.join(ROOT, "rawi_bios.json")
RAWI_JS = os.path.join(ROOT, "rawi_bios.js")

GENERASI_EXACT_MAP = {
    "Thabaqat: له ولأبيه صحبة": "Thabaqat ke-1 (Sahabat Nabi ﷺ; bersahabat bersama ayahnya)",
    "Thabaqat: له رؤية": "Thabaqat ke-1 (Sahabat Nabi ﷺ; sempat melihat Nabi ﷺ saat kecil)",
    "Thabaqat: من السابقين الأولين ، ومن كبار العلماء من الصحابة": "Thabaqat ke-1 (As-Sābiqūn al-Awwalūn & Ulama Senior Sahabat)",
    "Thabaqat: من فضلاء الصحابة": "Thabaqat ke-1 (Sahabat Nabi ﷺ yang utama)",
    "Thabaqat: أحد العشرة": "Thabaqat ke-1 (Salah satu dari 10 Sahabat yang dijamin surga)",
    "Thabaqat: لها صحبة": "Thabaqat ke-1 (Sahabiyyah Nabi ﷺ)",
    "Thabaqat: مشهور ، من أعيان الصحابة": "Thabaqat ke-1 (Tokoh terkenal di kalangan Sahabat Nabi ﷺ)",
    "Thabaqat: أحد السابقين ، المكثرين من الصحابة ، وأحد العبادلة الفقهاء": "Thabaqat ke-1 (As-Sābiqūn, Perawi terbanyak & Ahli Fikih al-‘Abādilah)",
    "Thabaqat: بدري": "Thabaqat ke-1 (Sahabat Nabi ﷺ, Ahli Perang Badr)",
    "Thabaqat: صحابى": "Thabaqat ke-1 (Sahabat Nabi ﷺ)",
    "Thabaqat: أحد السابقين الأولين والخلفاء الأربعة ، والعشرة المبشرة": "Thabaqat ke-1 (Khulafā’ur Rāsyidīn, As-Sābiqūn & 10 Sahabat yang dijamin surga)",
    "Thabaqat: يقال : له رؤية": "Thabaqat ke-1/2 (Disebut sempat melihat Nabi ﷺ)",
    "Thabaqat: من طبقة الأعمش": "Thabaqat ke-5/6 (Seangkatan al-A‘masy — Tabi‘īn muda)",
    "Thabaqat: قال : أدركت الجاهلية ، وعده البغوي وغيره في الصحابة ، وابن حبان في ثقات التابعين": "Thabaqat ke-1/2 (Mukhaḍram — mendapati masa Jahiliyah; dinilai Sahabat oleh al-Baghawī & Tābi‘ī tsiqah oleh Ibnu Ḥibbān)",
    "Thabaqat: أحد العشرة ، وأول من رمى بسهم في سبيل الله": "Thabaqat ke-1 (Salah satu dari 10 Sahabat dijamin surga; pemanah pertama di jalan Allah)",
    "Thabaqat: ولد على عهد النبي صلى الله عليه وسلم": "Thabaqat ke-1/2 (Lahir di masa Nabi ﷺ)",
    "Thabaqat: من كبار الصحابة": "Thabaqat ke-1 (Sahabat Senior Nabi ﷺ)",
    "Thabaqat: كبار التابعين ، ويقال : ولد في عهد النبي صلى الله عليه وسلم": "Thabaqat ke-2 (Tabi‘īn Senior; disebut lahir pada masa Nabi ﷺ)",
    "Thabaqat: لقهيد صحبة": "Thabaqat ke-1 (Sahabat Nabi ﷺ)",
    "Thabaqat: خليفة رسول الله صلى الله عليه وسلم": "Thabaqat ke-1 (Khalīfah Rasūlullāh ﷺ / Khulafā’ur Rāsyidīn)",
    "Thabaqat: أحد العشرة المشهود لهم بالجنة": "Thabaqat ke-1 (Salah satu dari 10 Sahabat yang dijamin surga)",
    "Thabaqat: من السابقين الأولين ، شهد بدرا والمشاهد": "Thabaqat ke-1 (As-Sābiqūn al-Awwalūn; ikut Perang Badr & berbagai peperangan)",
    "Thabaqat: أحد النقباء وسيد الخزرج ، وأحد الأجواد": "Thabaqat ke-1 (Salah satu Nuqabā’ & pemimpin kabilah Khazraj yang dermawan)",
    "Thabaqat: السادسه": "Thabaqat ke-6 (Seangkatan Tabi‘īn Muda / Atbā‘ at-Tābi‘īn awal)",
    "Thabaqat: تأخر إسلامه إلى قبيل الفتح ، وشهد اليمامة والفتوح": "Thabaqat ke-1 (Masuk Islam menjelang Fatḥu Makkah; ikut perang Yamāmah & penaklukan)",
    "Thabaqat: الحادية عشره": "Thabaqat ke-11 (Generasi Murid / Imam Mukharrij Hadis)",
    "Thabaqat: المهاجرين": "Thabaqat ke-1 (Kaum Muhājirīn)",
    "Thabaqat: كبار ثقات التابعين": "Thabaqat ke-2 (Tokoh Senior Tabi‘īn yang Tsiqah)",
    "Thabaqat: مخضرم": "Thabaqat ke-2 (Mukhaḍram — hidup di masa Nabi ﷺ namun memeluk Islam/berjumpa setelahnya)",
    "Thabaqat: قال ابن حبان : لها صحبة": "Thabaqat ke-1 (Menurut Ibnu Ḥibbān ia memiliki keutamaan Sahabat)",
    "Thabaqat: يقال : لها صحبة": "Thabaqat ke-1 (Disebut memiliki keutamaan Sahabiyyah)",
    "Thabaqat: أم المؤمنين": "Thabaqat ke-1 (Ummul Mu’minīn — Istri Nabi ﷺ)",
    "Thabaqat: كان أول مولود في الإسلام بالمدينة من المهاجرين": "Thabaqat ke-1 (Bayi pertama yang lahir dalam Islam di Madinah dari kalangan Muhājirīn)",
    "Thabaqat: أحد المكثرين من الصحابة والعبادلة": "Thabaqat ke-1 (Perawi terbanyak dari kalangan Sahabat & al-‘Abādilah)",
    "Thabaqat: من كبار التابعين ، ومنهم من ذكره في الصحابة": "Thabaqat ke-2 (Tabi‘īn Senior; sebagian ulama menggolongkannya Sahabat)",
    "Thabaqat: ذكره ابن حبان في ثقات التابعين": "Thabaqat ke-2 (Dimasukkan Ibnu Ḥibbān ke dalam Tabi‘īn yang tsiqah)",
}

SCHOLAR_NAMES = {
    "أبو حاتم": "Abū Ḥātim ar-Rāzī",
    "أبي حاتم": "Abū Ḥātim ar-Rāzī",
    "أبو زرعة": "Abū Zur‘ah ar-Rāzī",
    "أبو داود": "Abū Dāwūd",
    "أحمد": "Imam Aḥmad bin Ḥanbal",
    "البخاري": "Imam al-Bukhārī",
    "مسلم": "Imam Muslim",
    "النسائي": "Imam an-Nasā’ī",
    "الترمذي": "Imam at-Tirmidzī",
    "ابن معين": "Yaḥyā bin Ma‘īn",
    "يحيى بن معين": "Yaḥyā bin Ma‘īn",
    "ابن حبان": "Ibnu Ḥibbān",
    "ابن عدي": "Ibnu ‘Adī",
    "ابن سعد": "Ibnu Sa‘d",
    "ابن حجر": "Ibnu Ḥajar",
    "الدارقطني": "ad-Dāraquṭnī",
    "العجلي": "al-‘Ijlī",
    "العقيلي": "al-‘Uqailī",
    "الحاكم": "al-Ḥākim",
    "الذهبي": "adz-Dzahabī",
    "الأزدي": "al-Azdī",
    "الساجي": "as-Sājī",
    "ابن عبد البر": "Ibnu ‘Abd al-Barr",
    "ابن خزيمة": "Ibnu Khuzaimah",
    "ابن المديني": "‘Alī bin al-Madīnī",
    "يعقوب بن شيبة": "Ya‘qūb bin Syaibah",
    "أبو داود الطيالسي": "Abū Dāwūd aṭ-Ṭayālisī",
    "الفسوي": "al-Fasawī",
    "البزار": "al-Bazzār",
    "الشافعي": "Imam asy-Syāfi‘ī",
    "شعبة": "Syu‘bah",
    "سفيان": "Sufyān",
    "يحيى القطان": "Yaḥyā al-Qaṭṭān",
    "جماعة": "sejumlah ulama",
    "غير واحد": "lebih dari seorang ulama",
    "الجوزجاني": "al-Jūzajānī",
    "ابن خراش": "Ibnu Khirāsy",
    "أبو بكر البزار": "al-Bazzār",
    "سليمان بن حرب": "Sulaimān bin Ḥarb",
}

PHRASE_DICT = {
    "ثقة حافظ": "Tsiqah Ḥāfiẓ (sangat terpercaya dan penghafal hadis ulung)",
    "ثقة ثبت": "Tsiqah Tsabat (sangat terpercaya dan kokoh hafalannya)",
    "ثقة متقن": "Tsiqah Mutqin (sangat terpercaya, teliti, dan presisi)",
    "ثقة فقيه": "Tsiqah Faqīh (terpercaya dan pakar fikih)",
    "ثقة عابد": "Tsiqah ‘Ābid (terpercaya dan ahli ibadah)",
    "ثقة فاضل": "Tsiqah Fāḍil (terpercaya dan mulia akhlaknya)",
    "ثقة حجة": "Tsiqah Ḥujjah (sangat terpercaya dan riwayatnya menjadi hujah)",
    "ثقة إمام": "Tsiqah Imām (terpercaya dan imam besar hadis)",
    "ثقة مكثر": "Tsiqah Muktsir (terpercaya dan banyak meriwayatkan hadis)",
    "ثقة ثبت عابد": "Tsiqah Tsabat ‘Ābid (sangat terpercaya, kokoh, dan ahli ibadah)",
    "ثقة عابد فاضل": "Tsiqah ‘Ābid Fāḍil (terpercaya, ahli ibadah, dan utama)",
    "ثقة كبير القدر": "Tsiqah Kabīr al-Qadr (terpercaya dan berkedudukan mulia)",
    "ثقة له أفراد": "Tsiqah Lahu Afrād (terpercaya; memiliki riwayat menyendiri)",
    "ثقة يغرب": "Tsiqah Yughrib (terpercaya; terkadang meriwayatkan lafaz gharīb)",
    "ثقة عالم": "Tsiqah ‘Ālim (terpercaya dan berilmu luas)",
    "ثقة مقرئ": "Tsiqah Muqri’ (terpercaya dan ahli qira’at)",
    "ثقة معمر": "Tsiqah Mu‘ammar (terpercaya dan berumur panjang)",
    "ثقة جليل": "Tsiqah Jalīl (terpercaya dan agung kedudukannya)",
    "ثقة نبيل": "Tsiqah Nabīl (terpercaya dan mulia)",
    "ثقة مأمون": "Tsiqah Ma’mūn (sangat terpercaya dan amanah)",
    "ثقة": "Tsiqah (terpercaya dan kredibel)",
    "ثبت": "Tsabat (kokoh hafalannya)",
    "ثبت حجة": "Tsabat Ḥujjah (kokoh dan menjadi hujah)",
    "صدوق حسن الحديث": "Ṣadūq Ḥasan al-Ḥadīts (jujur dan hadisnya berderajat hasan)",
    "صدوق يخطئ": "Ṣadūq Yukhṭi’ (jujur, namun terkadang keliru)",
    "صدوق يخطئ كثيرا": "Ṣadūq Yukhṭi’ Katsīran (jujur, namun sering keliru)",
    "صدوق له أوهام": "Ṣadūq Lahu Awhām (jujur, namun memiliki beberapa kekeliruan hafalan)",
    "صدوق ربما وهم": "Ṣadūq Rubbamā Wahima (jujur, barangkali sesekali keliru)",
    "صدوق ربما أخطأ": "Ṣadūq Rubbamā Akhṭa’a (jujur, sesekali melakukan kekeliruan)",
    "صدوق يهم": "Ṣadūq Yahim (jujur, terkadang keliru dalam hafalan)",
    "صدوق يغرب": "Ṣadūq Yughrib (jujur, terkadang membawa riwayat gharīb)",
    "صدوق سيئ الحفظ": "Ṣadūq Sayyi’ al-Ḥifẓ (jujur, namun hafalannya lemah)",
    "صدوق فيه لين": "Ṣadūq Fīhi Līn (jujur, namun terdapat sedikit kelemahan)",
    "صدوق عابد": "Ṣadūq ‘Ābid (jujur dan ahli ibadah)",
    "صدوق": "Ṣadūq (jujur; periwayatannya diterima)",
    "صويلح": "Ṣuwailiḥ (saleh/cukup baik; di bawah derajat ṣadūq)",
    "مقبول": "Maqbūl (diterima bila ada penguat/mutāba‘ah; jika tidak maka layyin)",
    "مقبولة": "Maqbūlah (diterima bila ada penguat; jika tidak maka layyin)",
    "مقارب الحديث": "Muqārib al-Ḥadīts (riwayatnya berdekatan/selaras dengan perawi tsiqah)",
    "مستور": "Mastūr (tidak diketahui keadaannya secara mendalam/majhūl al-ḥāl)",
    "مجهول الحال": "Majhūl al-Ḥāl (tidak dikenal keadaannya secara rinci)",
    "مجهول العين": "Majhūl al-‘Ain (identitas keperawiannya tidak dikenal)",
    "مجهول": "Majhūl (tidak dikenal kredibilitasnya)",
    "لا يعرف": "Lā Yu‘raf (tidak dikenal)",
    "لا تعرف": "Lā Tu‘raf (tidak dikenal)",
    "لا يعرف حالها": "Lā Yu‘raf Ḥāluhā (keadaannya tidak diketahui)",
    "لا بأس به": "Lā Ba’sa Bihi (kredibel / tidak bermasalah)",
    "ليس به بأس": "Laisa Bihi Ba’s (kredibel / tidak bermasalah)",
    "صالح الحديث": "Ṣāliḥ al-Ḥadīts (hadisnya layak dijadikan penguat/i‘tibār)",
    "صالح": "Ṣāliḥ (layak / cukup baik)",
    "صحيح الكتاب": "Ṣaḥīḥ al-Kitāb (catatan kitabnya akurat)",
    "لين الحديث": "Layyin al-Ḥadīts (hafalannya agak lemah)",
    "لين": "Layyin (agak lemah)",
    "فيه لين": "Fīhi Līn (terdapat kelemahan ringan)",
    "فيه ضعف": "Fīhi Ḍa‘f (terdapat kelemahan)",
    "فيه نظر": "Fīhi Naẓar (perlu diteliti / dinilai bermasalah berat oleh al-Bukhārī)",
    "ليس بالقوي": "Laisa bil-Qawī (tidak kuat hafalannya)",
    "ضعيف الحديث": "Ḍa‘īf al-Ḥadīts (hadisnya lemah)",
    "ضعيف جدا": "Ḍa‘īf Jiddan (sangat lemah)",
    "ضعيف": "Ḍa‘īf (lemah)",
    "ضعفوه": "Ḍa‘‘afūhu (dilemahkan oleh para ulama)",
    "ضعف": "Dilemahkan",
    "واه": "Wāhin (sangat lemah/rapuh)",
    "منكر الحديث": "Munkar al-Ḥadīts (hadisnya munkar)",
    "متروك الحديث": "Matrūk al-Ḥadīts (riwayatnya ditinggalkan)",
    "متروك": "Matrūk (ditinggalkan riwayatnya)",
    "تركوه": "Tarakūhu (para ulama meninggalkan riwayatnya)",
    "متهم بالكذب": "Muttaham bil-Kadzib (tertuduh berdusta)",
    "كذاب": "Kadzdzāb (pendusta)",
    "يضع الحديث": "Memalsukan hadis",
    "وثقوه": "Watstsaqūhu (dinilai tsiqah oleh para ulama)",
    "وثق": "Dinilai tsiqah",
    "صحابي": "Ṣaḥābī (Sahabat Nabi ﷺ; seluruh sahabat dinilai ‘udūl)",
    "صحابى": "Ṣaḥābī (Sahabat Nabi ﷺ; seluruh sahabat dinilai ‘udūl)",
    "صحابية": "Ṣaḥābiyyah (Sahabat perempuan Nabi ﷺ; ‘udūl)",
    "صحابي جليل": "Ṣaḥābī Jalīl (Sahabat Nabi ﷺ yang mulia)",
    "صحابي مشهور": "Ṣaḥābī Masyhūr (Sahabat Nabi ﷺ yang termasyhur)",
    "صحابي صغير": "Ṣaḥābī Ṣaghīr (Sahabat Nabi ﷺ yang masih belia)",
    "الصحابي": "Ṣaḥābī (Sahabat Nabi ﷺ)",
    "له صحبة": "Memiliki keutamaan Sahabat Nabi ﷺ",
    "لها صحبة": "Memiliki keutamaan Sahabiyyah Nabi ﷺ",
    "له ولأبيه صحبة": "Ia dan ayahnya sama-sama Sahabat Nabi ﷺ",
    "قيل : له صحبة": "Disebutkan bahwa ia termasuk Sahabat Nabi ﷺ",
    "مختلف في صحبته": "Diperselisihkan status kesahabatannya",
    "له رؤية": "Sempat melihat Nabi ﷺ",
    "يقال : له رؤية": "Disebut sempat melihat Nabi ﷺ",
    "من السابقين الأولين": "Termasuk as-Sābiqūn al-Awwalūn (generasi awal Islam)",
    "أحد العشرة": "Salah satu dari 10 Sahabat yang dijamin masuk surga",
    "شهد الحديبية": "Ikut serta dalam peristiwa Ḥudaibiyyah",
    "شهد بدرا": "Ikut serta dalam Perang Badr",
    "بدري": "Ahli Perang Badr",
    "من أصحاب الشجرة": "Termasuk peserta Bai‘atur Riḍwān di bawah pohon",
    "من نجباء الصحابة": "Termasuk sahabat pilihan yang mulia",
    "ومن كبار العلماء من الصحابة": "Termasuk ulama besar di kalangan Sahabat",
    "مناقبه جمة": "Keutamaan dan manaqibnya sangat banyak",
    "أحد الأعلام": "Salah satu tokoh ulama terkemuka",
    "أحد العلماء الأثبات الفقهاء الكبار": "Salah satu ulama kokoh dan ahli fikih senior",
    "رأس في العلم والعمل": "Pemimpin dalam ilmu dan pengamalan",
    "وسيد التابعين": "Pemuka para Tabi‘īn",
    "رفيع الذكر": "Harum namanya dan tinggi kedudukannya",
    "الحافظ الزاهد": "Penghafal hadis yang zuhud",
    "الحافظ": "al-Ḥāfiẓ (penghafal hadis ulung)",
    "حافظ": "Ḥāfiẓ (penghafal hadis)",
    "حجة": "Ḥujjah (riwayatnya menjadi hujah)",
    "حجة نبيل": "Ḥujjah lagi mulia",
    "إمام حجة": "Imam besar yang menjadi hujah",
    "الإمام": "al-Imām (tokoh panutan utama)",
    "إمام": "Imām (panutan)",
    "الفقيه": "al-Faqīh (ahli fikih)",
    "فقيه": "Faqīh (ahli fikih)",
    "عابد": "‘Ābid (ahli ibadah)",
    "متقن": "Mutqin (teliti dan presisi)",
    "شيخ": "Syaikh (guru/perawi)",
    "صاحب حديث": "Pakar/ahli hadis",
    "يكتب حديثه": "Hadisnya dicatat sebagai penguat/i‘tibār",
    "ربما وهم": "Terkadang keliru hafalan",
    "له أوهام": "Memiliki beberapa kekeliruan hafalan",
    "يهم": "Terkadang keliru",
    "يخطئ": "Terkadang melakukan kekeliruan",
    "سيئ الحفظ": "Buruk/lemah hafalannya",
    "كان يدلس": "Melakukan tadlīs (menyamarkan perawi)",
    "يدلس": "Melakukan tadlīs",
    "وكان يرسل": "Sering meriwayatkan secara mursal",
    "يرسل": "Meriwayatkan secara mursal",
    "اختلط بآخره": "Hafalannya melemah/ikhtilāṭ di akhir hayat",
    "تغير بآخره": "Hafalannya berubah di akhir hayat",
    "رمي بالتشيع": "Dinisbatkan memiliki kecenderungan Tasyayyu‘ (politik awal)",
    "رمي بالقدر": "Dituduh berpaham Qadariyyah",
    "رمي بالإرجاء": "Dituduh berpaham Murji’ah",
    "فيه نصب": "Terdapat sikap Naṣb (kurang simpati kepada Ahlul Bait)",
    "وخبره منكر - قاله ابن عبد البر": "Riwayatnya munkar menurut Ibnu ‘Abd al-Barr",
    "ذكره ابن حبان في الثقات": "Disebutkan Ibnu Ḥibbān dalam ats-Tsiqāt",
    "أحد المكثرين من الصحابة والعبادلة": "Perawi terbanyak dari kalangan Sahabat dan al-‘Abādilah",
    "أحد المكثرين من الصحابة": "Salah satu perawi terbanyak dari kalangan Sahabat",
    "من فضلاء الصحابة": "Termasuk Sahabat Nabi ﷺ yang utama",
    "مشهور ، من أعيان الصحابة": "Tokoh terkenal di kalangan Sahabat Nabi ﷺ",
    "أحد السابقين ، المكثرين من الصحابة ، وأحد العبادلة الفقهاء": "Termasuk as-Sābiqūn, perawi terbanyak, dan ahli fikih al-‘Abādilah",
    "محله الصدق": "Maḥalluhu aṣ-Ṣidq (jujur dan terpercaya; setara ṣadūq)",
    "مقل": "Muqill (sedikit jumlah periwayatannya)",
    "هو وسط": "Pertengahan / cukup baik (wasaṭ)",
    "ترجمان القرآن": "Turjumān al-Qur’ān (juru tafsir Al-Qur’an — gelar Ibnu ‘Abbās)",
    "زكى في حياة النبي صلى الله عليه وسلم": "Dibekali kesucian & keutamaan semasa hidup Nabi ﷺ",
    "وكان من فقهاء المدينة": "Termasuk ahli fikih utama penduduk Madinah",
    "كان مفتي أهل مصر": "Mufti penduduk Mesir pada masanya",
    "عالم الكوفة ، وكان أصحابه يعظمونه كأنه أمير": "Ulama besar Kufah yang sangat dihormati murid-muridnya",
    "وكان يذكر مع مسدد والزهراني": "Sering disejajarkan kedudukannya dengan Musaddad dan az-Zahrānī",
    "كان أفقه من يحيى القطان": "Lebih mendalam fikihnya dibandingkan Yaḥyā al-Qaṭṭān",
    "هو كالزهري في الكثرة ، وكان صواما قواما": "Seangkatan az-Zuhrī dalam banyaknya riwayat, tekun berpuasa & salat malam",
    "ليس بثقة": "Laisa bi-Tsiqah (tidak dinilai tsiqah oleh ulama naqd)",
    "غير ثقة": "Ghairu Tsiqah (bukan perawi tsiqah)",
    "لا يدلس": "Lā Yudallis (tidak melakukan tadlīs)",
    "لا يتابع": "Lā Yutāba‘ (riwayatnya tidak diikuti/tidak memiliki penguat)",
    "لا يحتج به": "Lā Yuḥtajju Bihi (riwayatnya tidak dijadikan hujah)",
    "ليس بذاك": "Laisa bi-Dzāka (kredibilitasnya kurang kuat)",
    "لا يصح حديثه": "Lā Yaṣiḥḥu Ḥadītsuhu (hadisnya tidak sahih)",
    "قواه": "Qawwāhu (dikuatkan kredibilitasnya oleh ulama)",
    "غيره أوثق منه": "Ghairuhu Autsaq Minhu (perawi lain lebih tsiqah darinya)",
}

SORTED_PHRASE_KEYS = sorted(PHRASE_DICT.keys(), key=len, reverse=True)
PHRASE_BOUNDARY_RES = {
    k: re.compile(r"(?<![\u0600-\u06FF])" + re.escape(k) + r"(?![\u0600-\u06FF])")
    for k in SORTED_PHRASE_KEYS
}
NEGATION_GUARD_RE = re.compile(r"(?<![\u0600-\u06FF])(?:ليس|ليست|غير|لا|لم|ما)(?![\u0600-\u06FF])")


def norm_scholar_ar(name):
    n = re.sub(r"^[\s:]+|[\s:]+$", "", str(name or ""))
    return SCHOLAR_NAMES.get(n, n)


def translate_clause(clause):
    c = clause.strip()
    if not c or not re.search(r"[\u0600-\u06FF]", c):
        return ""
    if c in PHRASE_DICT:
        return PHRASE_DICT[c]

    # Pattern: وثقه X / ضعفه X / قال X : Y / قواه X
    m = re.match(r"^و?وثقه\s*:?\s*(.+)$", c)
    if m:
        sch = norm_scholar_ar(m.group(1))
        if sch != m.group(1).strip() or not re.search(r"[\u0600-\u06FF]", sch):
            return f"Dinilai tsiqah oleh {sch}"
        return f"Dinilai tsiqah oleh {m.group(1).strip()}"
    m = re.match(r"^و?ضعفه\s*:?\s*(.+)$", c)
    if m:
        sch = norm_scholar_ar(m.group(1))
        if sch != m.group(1).strip() or not re.search(r"[\u0600-\u06FF]", sch):
            return f"Dilemahkan oleh {sch}"
        return f"Dilemahkan oleh {m.group(1).strip()}"
    m = re.match(r"^و?قواه\s*:?\s*(.+)$", c)
    if m:
        return f"Dikuatkan kredibilitasnya oleh {norm_scholar_ar(m.group(1))}"
    m = re.match(r"^و?قال\s+([^:]+?)\s*:\s*(.+)$", c)
    if m:
        sch = norm_scholar_ar(m.group(1))
        rest = translate_clause(m.group(2))
        if rest:
            return f"{sch} berkata: {rest}"
        return ""
    m = re.match(r"^و?ذكره\s+(.+?)\s+في\s+الثقات$", c)
    if m:
        return f"Disebutkan oleh {norm_scholar_ar(m.group(1))} dalam ats-Tsiqāt"

    # Never apply partial greedy positive matching inside an unhandled negated phrase
    if NEGATION_GUARD_RE.search(c):
        return ""

    # Word-boundary guarded subphrase extraction
    hits = []
    rem = c
    for k in SORTED_PHRASE_KEYS:
        pat = PHRASE_BOUNDARY_RES[k]
        if pat.search(rem):
            hits.append(PHRASE_DICT[k])
            rem = pat.sub(" ", rem)
            if len(hits) >= 3:
                break
    if hits:
        return "; ".join(hits)
    return ""


def translate_penilaian_body(body_ar):
    raw_chunks = re.split(r"[،,]", body_ar)
    parts = []
    for ch in raw_chunks:
        # Also split secondary scholar statements starting with " وقال " / " ووثقه " / " وضعفه "
        subparts = re.split(r"(?=(?:^|\s)و?(?:قال|وثقه|ضعفه|ذكره)\s)", ch)
        for sp in subparts:
            s = sp.strip()
            if s:
                parts.append(s)
    translated = []
    for p in parts:
        tr = translate_clause(p)
        if tr and tr not in translated:
            translated.append(tr)
    if translated:
        return "; ".join(translated)
    return translate_clause(body_ar)


def main():
    with open(RAWI_JSON, "r", encoding="utf-8") as f:
        rb = json.load(f)

    stats = Counter()
    unresolved_samples = Counter()

    for key, v in rb.items():
        if not isinstance(v, dict):
            continue

        # 1. Translate Arabic generasi -> Indonesian
        gen = str(v.get("generasi") or "")
        if gen in GENERASI_EXACT_MAP:
            v["generasi"] = GENERASI_EXACT_MAP[gen]
            stats["generasi_translated"] += 1

        # 2. Enrich Arabic penilaian segments cleanly with Indonesian explanation
        pen = str(v.get("penilaian") or "")
        if pen and re.search(r"[\u0600-\u06FF]", pen):
            segs = [s.strip() for s in pen.split("|")]
            new_segs = []
            changed = False
            for seg in segs:
                if not seg:
                    continue
                if not re.search(r"[\u0600-\u06FF]", seg) or " — " in seg:
                    new_segs.append(seg)
                    continue
                m = re.match(r"^([^:]{2,60}):\s*(.+)$", seg)
                if m and not re.match(r"^(?:و?قال|و?وثقه|و?ضعفه)\b", m.group(1).strip()):
                    prefix, body = m.group(1).strip(), m.group(2).strip()
                    indo = translate_penilaian_body(body)
                    if indo:
                        new_segs.append(f"{prefix}: {body} — {indo}")
                        changed = True
                        stats["penilaian_seg_translated"] += 1
                    else:
                        new_segs.append(seg)
                        unresolved_samples[body[:60]] += 1
                        stats["penilaian_seg_unresolved"] += 1
                else:
                    indo = translate_penilaian_body(seg)
                    if indo:
                        new_segs.append(f"{seg} — {indo}")
                        changed = True
                        stats["penilaian_seg_translated"] += 1
                    else:
                        new_segs.append(seg)
                        unresolved_samples[seg[:60]] += 1
                        stats["penilaian_seg_unresolved"] += 1
            if changed:
                v["penilaian"] = " | ".join(new_segs)
                stats["rawi_entries_updated"] += 1

    json_str = json.dumps(rb, ensure_ascii=False)
    with open(RAWI_JSON, "w", encoding="utf-8") as fj:
        fj.write(json_str)
    with open(RAWI_JS, "w", encoding="utf-8") as fjs:
        fjs.write(
            f"const RAWI_BIOS = {json_str};\n"
            f"if (typeof window !== 'undefined') window.RAWI_BIOS = RAWI_BIOS;\n"
            f"if (typeof module !== 'undefined') module.exports = RAWI_BIOS;\n"
        )

    print("=== TAHAP 2B RAWI_BIOS TRANSLATION SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")
    print("Top unresolved segments (top 15):")
    for seg, cnt in unresolved_samples.most_common(15):
        print(f"  {cnt:4d} | {seg}")


if __name__ == "__main__":
    main()
