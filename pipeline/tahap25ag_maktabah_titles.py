import json

TITLES = {
    'pkh_hadis_7': 'Muqaddimah Ibnu ash-Shalāḥ (Tahqiq aṭ-Ṭabbākh)',
    'pkh_hadis_8': 'Muqaddimah Ibnu ash-Shalāḥ (Tahqiq al-Hamīm)',
    'pkh_hadis_9': 'Muqaddimah Ibnu ash-Shalāḥ (Tahqiq ‘Itr)',
    'pkh_hadis_10': 'Muqaddimah Ibnu ash-Shalāḥ (Muqaddimah, Tahqiq ‘Itr)',
    'pkh_hadis_11': 'Muqaddimah Ibnu ash-Shalāḥ wa Maḥāsin al-Iṣṭilāḥ (Tahqiq Bint asy-Syāṭi’)',
    'pkh_hadis_12': 'At-Tamyīz (Imam Muslim)',
    'pkh_hadis_13': 'Al-Madkhal ilā aṣ-Ṣaḥīḥ (al-Ḥākim, Cet. ar-Risālah)',
    'pkh_hadis_15': 'Bulghah al-Ḥatsīts ilā ‘Ilm al-Ḥadīts',
    'pkh_hadis_16': 'At-Tamyīz (Tahqiq al-Muḥammadī)',
    'pkh_hadis_18': 'Al-Madkhal ilā ‘Ilm as-Sunan (Tahqiq ‘Awwāmah)',
    'pkh_hadis_21': 'Irsyād Ṭullāb al-Ḥaqā’iq ilā Ma‘rifah Sunan Khair al-Khalā’iq',
    'pkh_hadis_22': 'Al-Mūqiẓah fī Muṣṭalaḥ al-Ḥadīts (Tahqiq Salīm)',
    'pkh_hadis_26': 'Qafw al-Atsar fī Ṣafw ‘Ulūm al-Atsar wa Yalīhi Bulghah al-Arīb',
    'pkh_hadis_27': 'Al-Khulāṣah fī Ma‘rifah al-Ḥadīts (aṭ-Ṭībī)',
    'pkh_hadis_31': 'An-Nukat ‘alā Kitāb Ibnu ash-Shalāḥ (Tahqiq Rabī‘ bin Hādī)',
    'pkh_hadis_32': 'An-Nukat ‘alā Muqaddimah Ibnu ash-Shalāḥ (az-Zarkasyī)',
    'pkh_hadis_33': 'An-Nukat ‘alā Muqaddimah Ibnu ash-Shalāḥ (Tahqiq Zain al-‘Ābidīn)',
    'pkh_hadis_34': 'An-Nukat ‘alā Nuzhah an-Naẓar (al-Ḥalabī)',
    'pkh_hadis_35': 'At-Taqyīd wa al-Īḍāḥ (al-Ḥāfiẓ al-‘Irāqī)',
    'pkh_hadis_39': 'Kifāyah al-Ḥafaẓah Syarḥ al-Muqaddimah al-Mūqiẓah',
    'pkh_hadis_40': 'Maḥāsin al-Iṣṭilāḥ (Bint asy-Syāṭi’)',
    'pkh_hadis_41': 'Tauḍīḥ al-Afkār li Ma‘ānī Tanqīḥ al-Anẓār (Muqaddimah)',
    'pkh_hadis_42': 'Tauḍīḥ al-Afkār li Ma‘ānī Tanqīḥ al-Anẓār (aṣ-Ṣan‘ānī)',
    'pkh_hadis_45': 'Al-Baḥr alladzī Zakhara fī Syarḥ Alfiyah al-Atsar (as-Suyūṭī)',
    'pkh_hadis_46': 'At-Tauḍīḥ al-Abhar li Tadzkirah Ibn al-Mulaqqin (Muqaddimah)',
    'pkh_hadis_47': 'At-Tauḍīḥ al-Abhar li Tadzkirah Ibn al-Mulaqqin (as-Sakhāwī)',
    'pkh_hadis_49': 'Al-Jam‘ bayn al-Mūqiẓah wa al-Iqtirāḥ (Muqaddimah)',
    'pkh_hadis_50': 'Al-Jam‘ bayn al-Mūqiẓah wa al-Iqtirāḥ fī Muṣṭalaḥ al-Ḥadīts',
    'pkh_hadis_51': 'Tadrīb ar-Rāwī fī Syarḥ Taqrīb an-Nawāwī (as-Suyūṭī)',
    'pkh_hadis_52': 'Syarḥ Mūqiẓah adz-Dzahabī (asy-Syarīf al-‘Aunī)',
    'pkh_hadis_53': 'Tauḍīḥ al-Afkār Syarḥ Tanqīḥ al-Anẓār (Tahqiq Abū Zaid)',
    'pkh_hadis_55': 'Syarḥ al-Mūqiẓah fī Muṣṭalaḥ al-Ḥadīts (‘Amr ‘Abd al-Mun‘im)',
    'pkh_hadis_56': 'An-Nukat ‘alā Kitāb Ibnu ash-Shalāḥ wa Nukat al-‘Irāqī (Tahqiq al-Faḥl)',
    'pkh_hadis_58': 'Naẓm Kitāb al-Iqtirāḥ li Ibn Daqīq al-‘Īd (al-‘Irāqī)',
    'pkh_hadis_60': 'Naẓm Nukhbah al-Fikar (asy-Syamunnī)',
    'pkh_hadis_61': 'Aqṣā al-Amal wa as-Sūl fī ‘Ilm Ḥadīts ar-Rasūl',
    'pkh_hadis_62': 'Alfiyah as-Suyūṭī fī ‘Ilm al-Ḥadīts',
    'pkh_hadis_64': 'Syarḥ Alfiyah al-‘Irāqī (at-Tabṣirah wa at-Tadzkirah)',
    'pkh_hadis_67': 'Fatḥ al-Bāqī bi Syarḥ Alfiyah al-‘Irāqī (Tahqiq al-Hamīm & al-Faḥl)',
    'pkh_hadis_68': 'Syarḥ al-Gharāmiyah fī Muṣṭalaḥ al-Ḥadīts',
    'pkh_hadis_69': 'Fatḥ al-Bāqī bi Syarḥ Alfiyah al-‘Irāqī (Tahqiq az-Zāhidī)',
    'pkh_hadis_70': 'Syarḥ at-Tabṣirah wa at-Tadzkirah (al-‘Irāqī)',
    'pkh_hadis_71': 'Is‘āf Dzawī al-Waṭar bi Syarḥ Naẓm ad-Durar fī ‘Ilm al-Atsar',
    'pkh_hadis_72': 'Syarḥ al-Baiqūniyah (Muṣṭafā as-Sulaimānī)',
    'pkh_hadis_76': 'Al-Basṭ al-Mustadīr fī Syarḥ al-Baiqūniyah (al-Khuḍair)',
    'pkh_hadis_77': 'Al-Musnad li al-Imām Aḥmad bin Ḥanbal (Tahqiq Aḥmad Syākir)',
    'pkh_hadis_78': 'Al-Musnad li al-Imām Aḥmad (Tahqiq Aḥmad Syākir & Ḥamzah az-Zain)',
    'pkh_hadis_79': 'Musnad al-Imām Aḥmad wa bi Hāmisyihi Muntakhab Kanz al-‘Ummāl',
    'pkh_hadis_87': 'Musnad Abī Ya‘lā al-Mauṣilī (al-Musnad aṣ-Ṣaghīr)',
    'pkh_hadis_89': 'Al-Musnad li al-Ḥumaidī',
    'pkh_hadis_90': 'Musnad ‘Abdullāh bin az-Zubair al-Ḥumaidī',
    'pkh_hadis_91': 'Aṣ-Ṣaḥīfah aṣ-Ṣaḥīḥah — Ṣaḥīfah Hammām bin Munabbih (Tahqiq al-Ḥalabī)',
    'pkh_hadis_92': 'Ṣaḥīfah Hammām bin Munabbih (Tahqiq ‘Abd al-Muṭṭalib)',
    'pkh_hadis_93': 'Juz’ fī Ittibā‘ as-Sunan wa Ijtināb al-Bida‘',
    'pkh_hadis_94': 'Juz’ fīhi Aḥādīts Syahr Ramaḍān (Ibn ‘Asākir)',
    'pkh_hadis_95': 'Juz’ fīhi Aḥādīts Syahr Ramaḍān fī Faḍl Ṣiyāmihi wa Qiyāmihi',
    'pkh_hadis_96': 'Juz’ fīhi Arba‘ūn Ḥadītsan ‘an Arba‘īn Syaikhan min ‘Awālī al-Mujīzīn',
    'pkh_hadis_97': 'Juz’ fīhi Ṭuruq Ḥadīts Ibn ‘Umar fī Tarā’ī al-Hilāl',
    'pkh_hadis_98': 'Juz’ fīhi Mā Intaqā Ibn Mardawaih ‘alā aṭ-Ṭabarānī',
    'pkh_hadis_99': 'Juz’ fīhi Majlis min Fawā’id al-Laits bin Sa‘d',
    'pkh_hadis_100': 'Juz’ fīhi min Aḥādīts al-Imām Ayyūb as-Sakhtiyānī',
    'pkh_hadis_101': 'Jamharah al-Ajzā’ al-Ḥadītsiyyah',
    'pkh_hadis_102': 'Ḥadīts ‘Alī bin Ḥujr as-Sa‘dī ‘an Ismā‘īl bin Ja‘far al-Madanī',
    'pkh_hadis_103': 'Majmū‘ah Ajzā’ Ḥadītsiyyah (Jilid 1)',
    'pkh_hadis_104': 'Al-Ajzā’ al-Ḥadītsiyyah (Bakr Abū Zaid)',
    'pkh_hadis_105': 'Juz’ fī Ṭuruq Ḥadīts Lā Tasubbū Aṣḥābī (Ibn Ḥajar)',
    'pkh_hadis_106': 'Juz’ fīhi al-Kalām ‘alā Ḥadīts Inna Aulā an-Nās Bī (Ibn Ḥajar)',
    'pkh_hadis_107': 'Juz’ fīhi Aḥādīts Nāfi‘ bin Abī Nu‘aim',
    'pkh_hadis_108': 'Juz’ fīhi Sittah Majālis min Amālī al-Qāḍī Abī Ya‘lā al-Farrā’',
    'pkh_hadis_109': 'Al-Juz’ fīhi Ḥadīts al-Ḥāfiẓ Ibn Dīzīl',
    'pkh_hadis_110': 'Al-Aḥādīts al-‘Awālī min Juz’ Ibn ‘Arafah al-‘Abdī (Ibn Taimiyah)',
    'pkh_hadis_112': 'Ṣaḥḥiḥ Nuskhataka min Tahdzīb al-Kamāl (‘Īd Fahmī)',
    'pkh_hadis_123': 'Al-Kāsyif (al-Ḥāfiẓ adz-Dzahabī)',
    'pkh_hadis_124': 'Dzail al-Kāsyif (al-Ḥāfiẓ al-‘Irāqī)',
    'pkh_hadis_130': 'At-Tarājim as-Sāqiṭah min al-Kāmil fī Ma‘rifah Ḍu‘afā’ al-Muḥadditsīn',
    'pkh_hadis_131': 'Mīzān al-I‘tidāl (Tahqiq al-Bijāwī)',
    'pkh_hadis_132': 'Mīzān al-I‘tidāl (Tahqiq Mu‘awwaḍ)',
    'pkh_hadis_133': 'Dzail ‘alā Mīzān al-I‘tidāl (al-‘Irāqī)',
}

data = json.load(open('perpustakaan_db.json', encoding='utf-8'))
updated = 0
for item in data:
    pid = item.get('id')
    if pid in TITLES:
        item['judul_id'] = TITLES[pid]
        updated += 1
    if pid == 'pkh_hadis_32' and 'مقدة' in item.get('judul_ar', ''):
        item['judul_ar'] = item['judul_ar'].replace('مقدة', 'مقدمة')
    if pid == 'pkh_hadis_34' and 'النكنت' in item.get('judul_ar', ''):
        item['judul_ar'] = item['judul_ar'].replace('النكنت', 'النكت')

with open('perpustakaan_db.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
with open('perpustakaan_db.js', 'w', encoding='utf-8') as f:
    f.write('var PERPUSTAKAAN_DB = ')
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.PERPUSTAKAAN_DB = PERPUSTAKAAN_DB;\n')

print(f"perpustakaan_db updated: {updated} titles + 2 Arabic typos fixed.")
