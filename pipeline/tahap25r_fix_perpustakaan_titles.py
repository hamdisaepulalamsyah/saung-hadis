import json

FIXES = {
    'pkh_hadis_2': "Al-Jāmi‘ li-Akhlāq ar-Rāwī wa Ādāb as-Sāmi‘ (Cet. ar-Risālah)",
    'pkh_hadis_3': "Al-Jāmi‘ li-Akhlāq ar-Rāwī wa Ādāb as-Sāmi‘ (Cet. al-Ma‘ārif)",
    'pkh_hadis_4': "Al-Kifāyah fī ‘Ilm ar-Riwāyah (Cet. India)",
    'pkh_hadis_5': "Al-Kifāyah fī ‘Ilm ar-Riwāyah (Cet. Dār al-Kutub)",
    'pkh_hadis_6': "Ma‘rifat ‘Ulūm al-Ḥadīth",
    'pkh_hadis_17': "Ma‘rifat ‘Ulūm al-Ḥadīth wa Kammiyat Ajnāsihi (Taḥqīq as-Sājī & Ibn aṣ-Ṣalāḥ)",
    'pkh_hadis_14': "Muqaddimah an-Nawawī fī ‘Ulūm al-Ḥadīth (At-Taqrīb)",
    'pkh_hadis_24': "Al-Muqni‘ fī ‘Ulūm al-Ḥadīth",
    'pkh_hadis_25': "Al-Manhal ar-Rawī fī Mukhtaṣar ‘Ulūm al-Ḥadīth an-Nabawī",
    'pkh_hadis_28': "At-Tadzkirah fī ‘Ulūm al-Ḥadīth",
    'pkh_hadis_29': "Al-Kāfī fī ‘Ulūm al-Ḥadīth",
    'pkh_hadis_30': "Ikhtiṣār ‘Ulūm al-Ḥadīth (Taḥqīq al-Faḥl)",
    'pkh_hadis_36': "‘Ulūm al-Ḥadīth wa Syarḥuhu at-Taqyīd wal-Īḍāḥ",
    'pkh_hadis_43': "Al-Bā‘its al-Ḥatsīts Syarḥ Ikhtiṣār ‘Ulūm al-Ḥadīth",
    'pkh_hadis_44': "Al-Bā‘its al-Ḥatsīts Syarḥ Ikhtiṣār ‘Ulūm al-Ḥadīth (Ta‘līqāt al-Albānī)",
    'pkh_hadis_54': "Asy-Syarḥ al-Ḥatsīts li-Tadzkirah Ibn al-Mulaqqin",
    'pkh_hadis_19': "Al-Mūqiẓah fī ‘Ilm Muṣṭalaḥ al-Ḥadīth (Taḥqīq Abū Ghuddah)",
    'pkh_hadis_20': "Al-Mūqiẓah fī ‘Ilm Muṣṭalaḥ al-Ḥadīth (Taḥqīq ar-Rāziḥī)",
    'pkh_hadis_37': "Nuzhat an-Naẓar fī Tawḍīḥ Nukhbat al-Fikar (Taḥqīq ar-Ruḥaylī)",
    'pkh_hadis_38': "Nuzhat an-Naẓar fī Tawḍīḥ Nukhbat al-Fikar",
    'pkh_hadis_59': "Nukhbat al-Fikar fī Muṣṭalaḥ Ahl al-Atsar",
    'pkh_hadis_63': "Al-Manẓūmah al-Bayqūniyyah wa Yalīhā Matn Nukhbat al-Fikar",
    'pkh_hadis_73': "Al-Manẓūmah al-Bayqūniyyah bi-Syarḥ az-Zarqānī",
    'pkh_hadis_74': "Syarḥ al-Manẓūmah al-Bayqūniyyah fī ‘Ilm Muṣṭalaḥ al-Ḥadīth",
    'pkh_hadis_75': "At-Taqrīrāt as-Saniyyah fī Syarḥ al-Manẓūmah al-Bayqūniyyah",
    'pkh_hadis_80': "Musnad al-Imām Aḥmad bin Ḥanbal (Cet. Bayt al-Afkār)",
    'pkh_hadis_81': "Fahāris (Indeks) Musnad al-Imām Aḥmad (Cet. Bayt al-Afkār)",
    'pkh_hadis_82': "Musnad Abī Dāwūd aṭ-Ṭayālisī (4 Jilid)",
    'pkh_hadis_83': "Musnad Abī Dāwūd aṭ-Ṭayālisī (Cet. an-Niẓāmiyyah)",
    'pkh_hadis_84': "Musnad Abī Ya‘lā al-Mawṣilī (Taḥqīq Ḥusayn Salīm, 15 Jilid)",
    'pkh_hadis_85': "Musnad Abī Ya‘lā al-Mawṣilī (Cet. al-Ma‘rifah)",
    'pkh_hadis_86': "Musnad Abī Ya‘lā al-Mawṣilī (Taḥqīq Irsyād al-Ḥaqq, 6 Jilid)",
    'pkh_hadis_113': "Tahdzīb at-Tahdzīb (Taḥqīq az-Zībaq & Mursyid)",
    'pkh_hadis_114': "Tahdzīb at-Tahdzīb (Cet. al-Awqāf as-Su‘ūdiyyah)",
    'pkh_hadis_115': "Tahdzīb at-Tahdzīb (Cet. India, 11 Jilid)",
    'pkh_hadis_116': "At-Tadzyīl ‘alā Kitāb Tahdzīb at-Tahdzīb",
    'pkh_hadis_117': "Tahdzīb at-Tahdzīb (Cet. al-Ma‘ārif, 12 Jilid)",
    'pkh_hadis_118': "Tahdzīb at-Tahdzīb (Cet. al-Ma‘ārif, Jilid 13–15)",
    'pkh_hadis_119': "Tahdzīb at-Tahdzīb (Cet. ar-Risālah)",
    'pkh_hadis_120': "At-Tadzyīl ‘alā Kitāb Tahdzīb at-Tahdzīb li-Ibn Ḥajar",
    'pkh_hadis_121': "Taqrīb at-Tahdzīb Majmū‘an ilā al-Kāsyif wa Marātib al-Mudallisīn",
    'pkh_hadis_122': "Taqrīb at-Tahdzīb (Taḥqīq Syāghaf)",
    'pkh_hadis_128': "Al-Kāmil fī Ḍu‘afā’ ar-Rijāl (10 Jilid)",
    'pkh_hadis_129': "Al-Kāmil fī Ḍu‘afā’ ar-Rijāl (Cet. Dār al-Fikr)",
    'pkh_hadis_134': "Lisān al-Mīzān (Taḥqīq Abū Ghuddah, 11 Jilid)",
    'pkh_hadis_135': "Dzayl Lisān al-Mīzān (Ruwāt Ḍu‘afā’)",
}

with open('perpustakaan_db.json', 'r', encoding='utf-8') as f:
    db = json.load(f)

updated = 0
for x in db:
    if x['id'] in FIXES:
        x['judul_id'] = FIXES[x['id']]
        updated += 1

with open('perpustakaan_db.json', 'w', encoding='utf-8') as f:
    json.dump(db, f, ensure_ascii=False, indent=2)

with open('perpustakaan_db.js', 'w', encoding='utf-8') as f:
    f.write('window.PERPUSTAKAAN_STATIC_DATA = ')
    json.dump(db, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';')

from collections import Counter
dups = [k for k, v in Counter(x['judul_id'] for x in db).items() if v > 1]
print(f"Tahap 25r selesai: updated={updated}, remaining_dup_judul_id={len(dups)}")
