import json

# Deskripsi ringkas ilmiah per karya/keluarga kitab turats hadis (bebas teks template generik)
RULES = [
    ('al-muḥaddith al-fāṣil', 'Karya perintis ilmu mushthalah hadis tertua karya al-Rāmahurmuzī (w. 360 H) yang menghimpun adab periwayatan, sanad, dan kaidah dasar ahli hadis.'),
    ('al-jāmi‘ li-akhlāq', 'Kitab klasik al-Khaṭīb al-Baghdādī (w. 463 H) tentang etika penuntut ilmu hadis, adab muhaddits, serta tata cara mendengar dan menulis riwayat.'),
    ('al-kifāyah', 'Rujukan pokok al-Khaṭīb al-Baghdādī tentang kaidah periwayatan, metode penerimaan hadis (taḥammul wal-adā’), dan syarat ketsiqahan perawi.'),
    ('ma‘rifat ‘ulūm al-ḥadīth', 'Kitab induk ilmu hadis karya al-Ḥākim an-Naisābūrī (w. 405 H) yang memetakan 52 cabang ilmu sanad, matan, dan cacat tersembunyi hadis.'),
    ('muqaddimah ibnu ash-shalāḥ', 'Kitab induk mushthalah hadis paling berpengaruh karya Ibnu ash-Shalāḥ (w. 643 H) yang merumuskan 65 jenis ilmu hadis dan menjadi acuan utama ulama sesudahnya.'),
    ('at-tamyīz', 'Risalah berharga karya Imam Muslim bin al-Ḥajjāj (w. 261 H) yang menguraikan metode kritik perawi dan cara membedakan riwayat sahih dari kekeliruan lafaz.'),
    ('al-madkhal ilā aṣ-ṣaḥīḥ', 'Pengantar metodologis al-Ḥākim an-Naisābūrī tentang syarat kesahihan Bukhari-Muslim serta klasifikasi derajat periwayatan hadis.'),
    ('al-madkhal ilā ‘ilm as-sunan', 'Karya Imam al-Baihaqī (w. 458 H) tentang kaidah istinbath hadis, tingkatan riwayat, dan adab berpegang pada sunnah Nabi ﷺ.'),
    ('bulghah al-ḥatsīts', 'Ringkasan padat kaidah dasar ilmu mushthalah hadis karya Ibn al-Mibrad untuk memudahkan pelajar memahami istilah-istilah pokok riwayat.'),
    ('at-taqrīb', 'Ringkasan praktis karya Imam an-Nawawī (w. 676 H) atas Muqaddimah Ibnu ash-Shalāḥ yang kemudian menjadi matan bagi syarah masyhur Tadrīb ar-Rāwī.'),
    ('muqaddimah an-nawawī', 'Ikhtisar kaidah ilmu hadis karya Imam an-Nawawī yang merangkum pembagian hadis sahih, hasan, dhaif, dan adab periwayatan.'),
    ('irsyād ṭullāb', 'Ringkasan tahap awal karya Imam an-Nawawī dari Muqaddimah Ibnu ash-Shalāḥ untuk mempermudah pelajar menguasai cabang ilmu hadis.'),
    ('irsyād ṭullāb', 'Ringkasan tahap awal karya Imam an-Nawawī dari Muqaddimah Ibnu ash-Shalāḥ untuk mempermudah pelajar menguasai cabang ilmu hadis.'),
    ('al-mūqiẓah', 'Risalah tajam dan ringkas karya al-Ḥāfiẓ adz-Dzahabī (w. 748 H) tentang istilah kritik hadis, marātib ta‘dīl, dan ketelitian menilai sanad.'),
    ('al-muqni‘', 'Syarah dan uraian terstruktur karya Ibn al-Mulaqqin (w. 804 H) dalam menjelaskan cabang-cabang mushthalah hadis secara sistematis.'),
    ('al-manhal ar-rawī', 'Ringkasan padat atas Muqaddimah Ibnu ash-Shalāḥ karya Badruddīn Ibn Jamā‘ah (w. 733 H) dengan susunan bab yang mudah dihafal.'),
    ('qafw al-atsar', 'Karya Ibn al-Ḥanbalī yang meringkas istilah-istilah ilmu atsar beserta penjelasannya bagi penuntut ilmu hadis.'),
    ('al-khulāṣah fī ma‘rifah', 'Ikhtisar kaidah mushthalah hadis karya Syarafuddīn aṭ-Ṭībī (w. 743 H) yang memadukan ringkasan Ibnu ash-Shalāḥ dan Imam an-Nawawī.'),
    ('at-tadzkirah', 'Matan ringkas ilmu hadis karya Ibn al-Mulaqqin yang memuat definisi inti jenis-jenis hadis dalam susunan singkat.'),
    ('al-kāfī fī ‘ulūm', 'Uraian kaidah ilmu hadis karya al-Ardabīlī yang merangkum istilah sanad, matan, dan jarḥ wa ta‘dīl secara ringkas.'),
    ('ikhtiṣār ‘ulūm al-ḥadīth', 'Ringkasan kritis al-Ḥāfiẓ Ibnu Katsīr (w. 774 H) terhadap Muqaddimah Ibnu ash-Shalāḥ dengan tambahan catatan fiqih hadis dan kritik rijal.'),
    ('nuzhat an-naẓar', 'Syarah legendaris karya al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī (w. 852 H) atas matan Nukhbat al-Fikar yang mengklasifikasikan hadis berdasarkan jalur sampainya.'),
    ('nukhbat', 'Matan ringkas karya Ibnu Ḥajar al-‘Asqalānī tentang definisi mutawatir, ahad, shahih, hasan, dan sebab-sebab tertolaknya hadis.'),
    ('an-nukat ‘alā kitāb ibnu ash-shalāḥ', 'Catatan kritis dan pelengkap ilmiah karya Ibnu Ḥajar al-‘Asqalānī atas berbagai masalah mushthalah dalam Muqaddimah Ibnu ash-Shalāḥ.'),
    ('an-nukat ‘alā muqaddimah', 'Kumpulan catatan dan telaah kritis Imam az-Zarkasyī (w. 794 H) terhadap pembahasan ilmu hadis dalam Muqaddimah Ibnu ash-Shalāḥ.'),
    ('an-nukat ‘alā nuzhah', 'Catatan penjelas dan komentar atas Nuzhat an-Naẓar karya Ibnu Ḥajar untuk memperjelas definisi dan contoh riwayat.'),
    ('at-taqyīd wa al-īḍāḥ', 'Syarah dan catatan kritis al-Ḥāfiẓ al-‘Irāqī (w. 806 H) yang meluruskan serta melengkapi pembahasan dalam Muqaddimah Ibnu ash-Shalāḥ.'),
    ('kifāyah al-ḥafaẓah', 'Penjelasan atas kitab al-Mūqiẓah karya adz-Dzahabī mengenai kaidah kritik sanad, syādz, dan ‘illah hadis.'),
    ('maḥāsin al-iṣṭilāḥ', 'Catatan dan telaah al-Bulqīnī atas Muqaddimah Ibnu ash-Shalāḥ yang ditahqiq oleh Dr. ‘Ā’isyah ‘Abdurraḥmān (Bint asy-Syāṭi’).'),
    ('tauḍīḥ al-afkār', 'Syarah mendalam karya al-Amīr aṣ-Ṣan‘ānī (w. 1182 H) atas Tanqīḥ al-Anẓār yang membahas perdebatan kaidah hadis antar madzhab muhadditsin.'),
    ('al-baḥr alladzī zakhara', 'Syarah ensiklopedis karya Imam as-Suyūṭī atas Alfiyah al-‘Irāqī yang menghimpun pendapat ulama hadis secara luas.'),
    ('at-tauḍīḥ al-abhar', 'Penjelasan Imam as-Sakhāwī (w. 902 H) terhadap matan at-Tadzkirah karya Ibn al-Mulaqqin mengenai definisi dasar ilmu hadis.'),
    ('al-jam‘ bayn al-mūqiẓah', 'Himpunan dua risalah penting dalam kaidah kritik hadis dan ilmu riwayat, yakni al-Mūqiẓah (adz-Dzahabī) dan al-Iqtirāḥ (Ibn Daqīq al-‘Īd).'),
    ('tadrīb ar-rāwī', 'Syarah monumental Imam as-Suyūṭī (w. 911 H) atas Taqrīb an-Nawawī; menjadi rujukan utama mushthalah hadis muta’akhkhirīn.'),
    ('mūqiẓah', 'Syarah dan pembahasan metodologis terhadap risalah al-Mūqiẓah karya adz-Dzahabī mengenai kritik periwayatan hadis.'),
    ('al-iqtirāḥ', 'Bait-bait nazham atau uraian terhadap kitab al-Iqtirāḥ karya Ibn Daqīq al-‘Īd tentang ushul kritik hadis dan istidlal.'),
    ('naẓm nukhbah', 'Gubahan syair (nazham) atas matan Nukhbat al-Fikar karya Ibnu Ḥajar untuk memudahkan hafalan kaidah ilmu hadis.'),
    ('aqṣā al-amal', 'Pembahasan sistematis ilmu mushthalah hadis karya Syihābuddīn al-Khuwayyī yang mengulas definisi dan cabang riwayat.'),
    ('alfiyah as-suyūṭī', 'Bait-bait syair (alfiyah) karya Imam as-Suyūṭī yang merangkum kaidah ilmu hadis dalam ribuan bait yang ringkas dan padat.'),
    ('is‘āf dzawī al-waṭar', 'Syarah komprehensif karya Syaikh Muḥammad al-Wallawī terhadap Alfiyah as-Suyūṭī dengan rincian kaidah dan contoh.'),
    ('fatḥ al-bāqī', 'Syarah ringkas dan jernih karya Qāḍī Zakariyyā al-Anṣārī (w. 926 H) atas Alfiyah al-‘Irāqī dalam ilmu mushthalah hadis.'),
    ('at-tabṣirah wa at-tadzkirah', 'Syarah langsung al-Ḥāfiẓ al-‘Irāqī atas bait-bait Alfiyah-nya sendiri yang mengurai seluruh cabang ilmu hadis.'),
    ('al-gharāmiyah', 'Penjelasan atas qasidah Gharāmiyyah Ṣaḥīḥ karya Ibn Faraḥ al-Isybīlī yang merangkum istilah mushthalah hadis secara puitis.'),
    ('al-baiqūniyah', 'Penjelasan atas matan ringkas al-Manẓūmah al-Baiqūniyyah (34 bait) yang menjadi gerbang pertama belajar istilah-istilah hadis.'),
    ('al-musnad', 'Himpunan hadis berdasar urutan nama Sahabat (musnad) karya Imam Aḥmad bin Ḥanbal (w. 241 H) dengan puluhan ribu riwayat lintas topik.'),
    ('musnad al-imām aḥmad', 'Kitab Musnad terbesar karya Imam Aḥmad bin Ḥanbal yang menghimpun riwayat para Sahabat sebagai sumber rujukan utama mutāba‘āt dan syawāhid.'),
    ('musnad abī ya‘lā', 'Kitab Musnad karya al-Ḥāfiẓ Abū Ya‘lā al-Mauṣilī (w. 307 H) yang memuat banyak jalur sanad bernilai tinggi di luar Kutubus Sittah.'),
    ('al-ḥumaidī', 'Salah satu kitab Musnad tertua karya guru Imam al-Bukhārī, Abū Bakr al-Ḥumaidī (w. 219 H), yang memuat riwayat pilihan bersanad ‘ālī.'),
    ('hammām bin munabbih', 'Naskah hadis tertulis tertua (Abad ke-1 H) yang diriwayatkan Hammām bin Munabbih langsung dari Sahabat Abū Hurairah raḍiyallāhu ‘anhu.'),
    ('tahdhīb al-kamāl', 'Karya monumental al-Ḥāfiẓ al-Mizzī (w. 742 H) yang menghimpun biografi ribuan perawi Kutubus Sittah beserta guru, murid, dan jarḥ wa ta‘dīl-nya.'),
    ('tahdzīb at-tahdzīb', 'Ringkasan dan penyempurnaan karya Ibnu Ḥajar al-‘Asqalānī atas Tahdhīb al-Kamāl dengan tambahan kritik dan penilaian perawi.'),
    ('at-tadzyīl', 'Kitab suplemen dan pelengkap atas Tahdzīb at-Tahdzīb yang menghimpun catatan tambahan biografi perawi hadis.'),
    ('taqrīb at-tahdzīb', 'Ikhtisar paling populer karya Ibnu Ḥajar yang merangkum keputusan akhir derajat (martabah) dan ṭabaqah ribuan perawi hadis dalam satu kalimat padat.'),
    ('al-kāsyif', 'Ringkasan praktis karya al-Ḥāfiẓ adz-Dzahabī yang memuat biografi singkat dan kesimpulan kredibilitas para perawi Kutubus Sittah.'),
    ('al-kāshif', 'Ringkasan praktis karya al-Ḥāfiẓ adz-Dzahabī yang memuat biografi singkat dan kesimpulan kredibilitas para perawi Kutubus Sittah.'),
    ('aḍ-ḍu\'afā\'', 'Kitab ringkas karya Imam al-Bukhārī yang mendata para perawi lemah (ḍa‘īf) dan sebab-sebab tertolaknya riwayat mereka.'),
    ('al-majrūḥīn', 'Ensiklopedia perawi bermasalah karya Imam Ibnu Ḥibbān (w. 354 H) disertai contoh riwayat yang menjadi sebab kecacatannya.'),
    ('al-kāmil fī ḍu‘afā’', 'Karya besar Imam Ibnu ‘Adī (w. 365 H) yang menghimpun biografi seluruh perawi yang pernah dikritik beserta contoh hadisnya.'),
    ('at-tarājim as-sāqiṭah', 'Kumpulan biografi perawi yang tercecer atau melengkapi naskah cetak kitab al-Kāmil fī Ḍu‘afā’ ar-Rijāl karya Ibnu ‘Adī.'),
    ('mīzān al-i‘tidāl', 'Karya utama al-Ḥāfiẓ adz-Dzahabī tentang kritik perawi (naqd ar-rijāl) yang menimbang secara adil antara pujian dan celaan ulama.'),
    ('lisān al-mīzān', 'Karya besar Ibnu Ḥajar al-‘Asqalānī yang melengkapi dan mengkritisi Mīzān al-I‘tidāl khusus bagi perawi di luar Kutubus Sittah.'),
    ('juz’', 'Risalah tematik (juz’ ḥadītsī) yang menghimpun jalur sanad dan riwayat pilihan pada satu topik atau satu perawi tertentu.'),
    ('al-ajzā’', 'Kumpulan risalah hadis tematik (ajzā’ ḥadītsiyyah) bersanad yang melengkapi kajian jalur periwayatan khusus.'),
    ('jamharah', 'Himpunan berbagai juz’ hadis klasik karya para ulama mutaqaddimīn dalam kajian riwayat dan sanad.'),
    ('majmū‘ah ajzā’', 'Kompilasi risalah hadis tematik bersanad yang memuat berbagai faedah sanad dan matan riwayat.'),
    ('ḥadīts ‘alī bin ḥujr', 'Naskah periwayatan bersanad yang menghimpun hadis-hadis ‘Alī bin Ḥujr as-Sa‘dī dari gurunya Ismā‘īl bin Ja‘far al-Madanī.'),
    ('al-aḥādīts al-‘awālī', 'Himpunan hadis bersanad tinggi (‘ālī) pilihan dari Juz’ Ibn ‘Arafah al-‘Abdī yang diriwayatkan melalui jalur Syaikhul Islam Ibn Taimiyah.'),
]

data = json.load(open('perpustakaan_db.json', encoding='utf-8'))
updated = 0
for item in data:
    jid = str(item.get('judul_id', '')).lower()
    desc = None
    for pat, text in RULES:
        if pat in jid:
            desc = text
            break
    if not desc:
        cat = item.get('kategori', '')
        if cat == 'musthalah':
            desc = f"Kitab ilmu mushthalah hadis karya {item.get('muallif_id') or 'ulama hadis'} yang membahas kaidah sanad, matan, dan terminologi periwayatan."
        elif cat == 'syarah':
            desc = f"Kitab syarah dan penjelasan ilmiah karya {item.get('muallif_id') or 'ulama hadis'} untuk mengurai kaidah dan kandungan naskah hadis."
        elif cat == 'rijal':
            desc = f"Rujukan ilmu rijāl dan al-jarḥ wa at-ta‘dīl karya {item.get('muallif_id') or 'imam naqd'} untuk menelaah biografi serta kredibilitas perawi."
        else:
            desc = f"Himpunan matan hadis bersanad karya {item.get('muallif_id') or 'ulama hadis'} sebagai sumber rujukan dan penguat jalur riwayat."
    if item.get('deskripsi') != desc:
        item['deskripsi'] = desc
        updated += 1

with open('perpustakaan_db.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
with open('perpustakaan_db.js', 'w', encoding='utf-8') as f:
    f.write('var PERPUSTAKAAN_DB = ')
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\nif (typeof window !== "undefined") window.PERPUSTAKAAN_DB = PERPUSTAKAAN_DB;\n')

print(f"perpustakaan_db descriptions updated: {updated} / {len(data)}")
