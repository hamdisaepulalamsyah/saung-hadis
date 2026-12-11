import json, glob, os, re

# 1. Canonical Indonesian Kitab names for the 18 mismatched kitab_ar prefixes
KITAB_AR_TO_ID = {
    'كتاب الجنائز': 'Kitab Jenazah',
    'كتاب أبواب الجنائز': 'Kitab Jenazah',
    'كتاب الفضائل': 'Kitab Keutamaan (Faḍā’il)',
    'كتاب الزكاة': 'Kitab Zakat',
    'كتاب أبواب الزكاة': 'Kitab Zakat',
    'كتاب الجهاد والسير': 'Kitab Jihad dan Ekspedisi',
    'كتاب أبواب الحج': 'Kitab Haji',
    'كتاب الحج': 'Kitab Haji',
    'كتاب الأشربة': 'Kitab Minuman',
    'كتاب أبواب الصوم': 'Kitab Puasa',
    'كتاب الصيام': 'Kitab Puasa',
    'كتاب اللباس والزينة': 'Kitab Pakaian dan Perhiasan',
    'كتاب أبواب الوتر': 'Kitab Shalat Witir',
    'كتاب التهجد': 'Kitab Shalat Tahajjud',
    'كتاب البيوع': 'Kitab Jual Beli',
    'كتاب الحدود': 'Kitab Hudud (Hukum Pidana Islam)',
    'كتاب الألفاظ من الأدب وغيرها': 'Kitab Adab dan Etika Berbahasa',
    'باب الاستنجاء بالحجارة': 'Bab Istinja dengan Batu',
    'كتاب أبواب العمرة': 'Kitab Umrah',
    'كتاب أبواب المحصر': 'Kitab Muḥṣar (Terhalang dalam Haji)',
    'كتاب جزاء الصيد': 'Kitab Denda Berburu (dalam Ihram)',
}

KITAB_MISMATCH_RULES = [
    ('الوتر', ['witir', 'witr'], ['jumat', 'gerhana', 'zakat', 'puasa', 'nikah', 'jenazah', 'haji']),
    ('التهجد', ['tahajjud', 'tahajud', 'shalat malam', 'witir', 'dhuha', 'duha'], ['jenazah', 'zakat', 'puasa', 'haji']),
    ('العمرة', ['umrah', 'haji', 'ihram'], ['puasa', 'zakat', 'jenazah', 'nikah']),
    ('المحصر', ['muhshar', 'terhalang', 'haji', 'ihram', 'umrah'], ['puasa', 'zakat', 'jenazah', 'nikah']),
    ('جزاء الصيد', ['berburu', 'ihram', 'haji', 'umrah', 'fidyah'], ['puasa', 'zakat', 'jenazah', 'nikah']),
    ('الجنائز', ['jenazah', 'janaiz', 'kematian', 'kubur', 'takziah'], ['zakat', 'puasa', 'nikah', 'haji', 'wudhu', 'shalat jumat']),
    ('الزكاة', ['zakat', 'sedekah', 'infak', 'fitrah'], ['jenazah', 'puasa', 'nikah', 'haji']),
    ('الصوم', ['puasa', 'shaum', 'ramadhan', 'itikaf'], ['zakat', 'jenazah', 'nikah', 'haji']),
    ('الصيام', ['puasa', 'shaum', 'ramadhan', 'itikaf'], ['zakat', 'jenazah', 'nikah', 'haji']),
    ('الحج', ['haji', 'umrah', 'manasik', 'ihram', 'thawaf'], ['zakat', 'puasa', 'nikah', 'jenazah']),
    ('النكاح', ['nikah', 'pernikahan', 'kawin', 'mahar', 'walimah'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الطلاق', ['talak', 'cerai', 'iddah', 'khulu', 'rujuk'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('البيوع', ['jual beli', 'perdagangan', 'riba', 'transaksi'], ['zakat', 'puasa', 'haji', 'jenazah', 'nikah']),
    ('الأيمان والنذور', ['sumpah', 'nazar', 'nadzar'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الحدود', ['hudud', 'hukuman', 'pidana', 'pencurian', 'zina'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('اللباس', ['pakaian', 'busana', 'perhiasan', 'cincin'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الأطعمة', ['makanan', 'makan'], ['zakat', 'puasa', 'haji', 'jenazah', 'nikah']),
    ('الأشربة', ['minuman', 'khamr', 'minum'], ['zakat', 'puasa', 'haji', 'jenazah', 'nikah']),
    ('الطب', ['pengobatan', 'obat', 'sakit', 'ruqyah'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الأدب', ['adab', 'akhlak', 'etika', 'sopan'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الدعوات', ['doa', 'dzikir', 'istighfar'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الفتن', ['fitnah', 'hari kiamat', 'tanda kiamat'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('التفسير', ['tafsir', 'surah', 'al-quran'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الفضائل', ['keutamaan', 'fadhilah', 'manaqib'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الجهاد', ['jihad', 'perang', 'ekspedisi'], ['zakat', 'puasa', 'haji', 'jenazah']),
    ('الاستنجاء بالحجارة', ['istinja', 'bersuci'], ['jumat', 'zakat', 'puasa', 'haji', 'jenazah']),
]

# 2. Exact & pattern-based English -> Indonesian book/chapter translations
EXACT_ENG_MAP = {
    'The Book of Pilgrimage': 'Kitab Haji',
    'Prayer (Kitab Al-Salat)': 'Kitab Shalat',
    'The Book of Mosques and Places of Prayer': 'Kitab Masjid dan Tempat Shalat',
    'The Book of Prayers': 'Kitab Shalat',
    'The Book of Prayer - Travellers': 'Kitab Shalat Musafir',
    'The Book of Faith': 'Kitab Iman',
    'The Book on Salat (Prayer)': 'Kitab Shalat',
    'Purification (Kitab Al-Taharah)': 'Kitab Thaharah (Bersuci)',
    'Establishing the Prayer and the Sunnah Regarding Them': 'Kitab Mendirikan Shalat dan Sunnah-sunnahnya',
    'The Book of Zakat': 'Kitab Zakat',
    'The Book of Purification': 'Kitab Thaharah (Bersuci)',
    'The Book of Fasting': 'Kitab Puasa',
    "The Rites of Hajj (Kitab Al-Manasik Wa'l-Hajj)": 'Kitab Manasik Haji',
    'The Book of Marriage': 'Kitab Nikah',
    'Chapters on Tafsir': 'Kitab Tafsir Al-Qur’an',
    'The Book on Government': 'Kitab Pemerintahan (Al-Imārah)',
    'The Book of Hajj': 'Kitab Haji',
    'Chapters on Supplication': 'Kitab Doa-doa',
    'The Book of the Merits of the Companions': 'Kitab Keutamaan Para Sahabat',
    'The Book of Musaqah': 'Kitab Musāqāh (Pengairan & Bagi Hasil Kebun)',
    'Jihad (Kitab Al-Jihad)': 'Kitab Jihad',
    'The Book Pertaining to the Remembrance of Allah, Supplication, Repentance and Seeking Forgiveness': 'Kitab Dzikir, Doa, Tobat, dan Istighfar',
    'The Book of Jihad and Expeditions': 'Kitab Jihad dan Ekspedisi',
    'The Book of Divorce': 'Kitab Talak',
    'The Book of Menstruation': 'Kitab Haid',
    'The Book of Clothes and Adornment': 'Kitab Pakaian dan Perhiasan',
    'The Book of Virtues': 'Kitab Keutamaan (Faḍā’il)',
    'The Book of Funerals': 'Kitab Jenazah',
    'General Behavior (Kitab Al-Adab)': 'Kitab Adab dan Akhlak',
    'The Book of Drinks': 'Kitab Minuman',
    'Chapters on Virtues': 'Kitab Keutamaan (Manāqib)',
    'Prayer (Kitab Al-Salat): Detailed Injunctions about Witr': 'Kitab Shalat: Hukum-hukum Witir',
    'The Book on Purification': 'Kitab Thaharah (Bersuci)',
    'The Book of Purification and its Sunnah': 'Kitab Thaharah dan Sunnah-sunnahnya',
    'The Book of Zakah': 'Kitab Zakat',
    'Hajj (Pilgrimage)': 'Kitab Haji',
    'The Book of Oaths': 'Kitab Sumpah',
    'The Book of Greetings': 'Kitab Salam dan Etika',
    'Wages (Kitab Al-Ijarah)': 'Kitab Upah dan Sewa-Menyewa (Ijārah)',
    "Funerals (Kitab Al-Jana'iz)": 'Kitab Jenazah',
    'The Book on Hajj': 'Kitab Haji',
    'Divorce (Kitab Al-Talaq)': 'Kitab Talak',
    'The Book on Business': 'Kitab Jual Beli dan Muamalah',
    'The Book of Transactions': 'Kitab Jual Beli dan Transaksi',
    "The Book on Jana''iz (Funerals)": 'Kitab Jenazah',
    'Chapters on Hajj Rituals': 'Kitab Manasik Haji',
    'The Book of Oaths, Muharibin, Qasas (Retaliation), and Diyat (Blood Money)': 'Kitab Sumpah, Muḥāribīn, Qishash, dan Diyat',
    'Prayer (Kitab Al-Salat): Voluntary Prayers': 'Kitab Shalat: Shalat Sunnah',
    'The Book of Financial Transactions': 'Kitab Jual Beli dan Muamalah',
    'The Book of Prayer - Funerals': 'Kitab Shalat Jenazah',
    'The Book of Tribulations and Portents of the Last Hour': 'Kitab Fitnah dan Tanda-tanda Kiamat',
    'The Book of Virtue, Enjoining Good Manners, and Joining of the Ties of Kinship': 'Kitab Kebajikan, Silaturahmi, dan Adab',
    'Wedlock, Marriage (Nikaah)': 'Kitab Nikah',
    'Tribulations': 'Kitab Fitnah Akhir Zaman',
    "The Book of The At-Tatbiq (Clasping One's Hands Together)": 'Kitab Taṭbīq (Tata Cara Rukuk dan Shalat)',
    'Zakat (Kitab Al-Zakat)': 'Kitab Zakat',
    "Foods (Kitab Al-At'imah)": 'Kitab Makanan',
    'Chapters on Manners': 'Kitab Adab dan Akhlak',
    'The Book of Forgetfulness (In Prayer)': 'Kitab Lupa dalam Shalat (Sujud Sahwi)',
    'The Book of Suckling': 'Kitab Persusuan (Raḍā‘ah)',
    'Kitab Iman (Book of Faith)': 'Kitab Iman',
    'Military Expeditions led by the Prophet (pbuh) (Al-Maghaazi)': 'Kitab Peperangan Nabi ﷺ (Al-Maghāzī)',
    'The Book of Sunnah': 'Kitab Sunnah',
    'The Book of Knowledge': 'Kitab Ilmu',
    'The Book of Adhan': 'Kitab Adzan',
    'The Book of the Adhan (The Call to Prayer)': 'Kitab Adzan',
    'The Book of Friday Prayer': 'Kitab Shalat Jumat',
    'The Book of Prayer - Friday': 'Kitab Shalat Jumat',
    'The Book of Prayer - Two Eids': 'Kitab Shalat Dua Hari Raya',
    'The Book of Eclipses': 'Kitab Shalat Gerhana',
    'The Book of Rain': 'Kitab Shalat Istisqā’ (Meminta Hujan)',
    'The Book of Prayer - Fear': 'Kitab Shalat Khauf',
    'The Book of Sahw': 'Kitab Sujud Sahwi',
    'The Book of Witr': 'Kitab Shalat Witir',
    'The Book of Qiyam Al-Lail (The Night Prayer) and Voluntary Prayers During the Day': 'Kitab Qiyamul Lail dan Shalat Sunnah Siang',
    'The Book of the Two Eids': 'Kitab Shalat Dua Hari Raya',
    'The Book of Wills': 'Kitab Wasiat',
    'The Book of Gifts': 'Kitab Hibah (Pemberian)',
    'The Book of Vows and Oaths': 'Kitab Nazar dan Sumpah',
    'The Book of Vows': 'Kitab Nazar',
    'The Book of Emancipation': 'Kitab Memerdekakan Budak',
    'The Book of Manumission of Slaves': 'Kitab Memerdekakan Budak',
    'The Book of Hunting and Slaughtering': 'Kitab Berburu dan Sembelihan',
    'The Book of Sacrifice': 'Kitab Kurban (Uḍḥiyyah)',
    'The Book of Adahi (Sacrifices)': 'Kitab Kurban (Aḍāḥī)',
    "The Book of 'Aqeeqah": 'Kitab Aqiqah',
    'The Book of Medicine': 'Kitab Pengobatan (Ṭibb)',
    'The Book of Dreams': 'Kitab Takbir Mimpi',
    'The Book of Interpretation of Dreams': 'Kitab Takbir Mimpi',
    'The Book of Judgments': 'Kitab Peradilan (Al-Aqḍiyah)',
    'The Book of Judicial Decisions': 'Kitab Peradilan (Al-Aqḍiyah)',
    'The Book of Witnesses': 'Kitab Persaksian',
    'The Book of Hudud': 'Kitab Hudud (Hukum Pidana Islam)',
    'The Book of Prescribed Punishments (Al-Hudud)': 'Kitab Hudud',
    'The Book of Blood Money': 'Kitab Diyat',
    'The Book of Al-Diyat': 'Kitab Diyat',
    'The Book of Qasamah': 'Kitab Qasāmah',
    'The Book of Pertaining to the Heart-Melting Traditions': 'Kitab Ar-Riqāq (Pelembut Hati)',
    'The Book of Heart-Melting Traditions (Ar-Riqaq)': 'Kitab Ar-Riqāq (Pelembut Hati)',
    'The Book of Zuhd': 'Kitab Zuhud',
    'The Book of Asceticism': 'Kitab Zuhud',
    'The Book of Paradise, its Description, its Bounties and its Inhabitants': 'Kitab Surga dan Kenikmatannya',
    'The Book of Destiny': 'Kitab Takdir (Al-Qadar)',
    'The Book of Divine Will (Al-Qadar)': 'Kitab Takdir (Al-Qadar)',
    'The Book of Repentance': 'Kitab Tobat',
    'The Book of Supplications': 'Kitab Doa-doa',
    'The Book of the Virtues of the Quran': 'Kitab Keutamaan Al-Qur’an',
    'The Book of the Virtues of the Qur’an': 'Kitab Keutamaan Al-Qur’an',
    'The Book of Tafsir': 'Kitab Tafsir Al-Qur’an',
    'The Book of Tawhid': 'Kitab Tauhid',
    'The Book of Oneness, Uniqueness of Allah (Tawhid)': 'Kitab Tauhid',
    'The Book of Holding Fast to the Book and Sunnah': 'Kitab Berpegang Teguh pada Al-Qur’an dan Sunnah',
    'The Book of Poetry': 'Kitab Syair',
    'The Book of Vision': 'Kitab Mimpi',
    'The Book of Etiquette': 'Kitab Adab dan Etika',
    'The Book of Manners': 'Kitab Adab dan Akhlak',
    'The Book of Food': 'Kitab Makanan',
    'The Book of Foods': 'Kitab Makanan',
    'The Book of Clothing': 'Kitab Pakaian',
    'The Book of Adornment': 'Kitab Perhiasan',
    'The Book of Distribution of Water': 'Kitab Pengairan dan Pertanian',
    'The Book of Agriculture': 'Kitab Pertanian (Muzāra‘ah)',
    'The Book of Sharecropping': 'Kitab Penggarapan Lahan (Muzāra‘ah)',
    'The Book of Partnership': 'Kitab Syirkah (Kemitraan)',
    'The Book of Pledging': 'Kitab Gadai (Rahn)',
    'The Book of Representation': 'Kitab Perwakilan (Wakālah)',
    'The Book of Pre-emption': 'Kitab Syuf‘ah',
    'The Book of Lost Property': 'Kitab Barang Temuan (Luqaṭah)',
    'The Book of Oppression': 'Kitab Kezaliman',
    'The Book of Reconciliation': 'Kitab Perdamaian (Ṣulḥ)',
    'The Book of Conditions': 'Kitab Syarat-syarat',
    'The Book of Inheritance': 'Kitab Faraid (Warisan)',
    'The Book of Al-Faraid (The Laws of Inheritance)': 'Kitab Faraid (Warisan)',
    'The Book of Jihad': 'Kitab Jihad',
    'The Book of Expeditions': 'Kitab Peperangan (Al-Maghāzī)',
    'The Book of Tribute, Spoils, and Rulership': 'Kitab Fai’, Ghanimah, dan Kepemimpinan',
    'The Book of Kharaj, Fai, and Leadership': 'Kitab Kharaj, Fai’, dan Kepemimpinan',
    'The Book of Leadership': 'Kitab Kepemimpinan (Al-Imārah)',
    'The Book of Trials and Fierce Battles': 'Kitab Fitnah dan Peperangan Besar',
    'The Book of Battles': 'Kitab Peperangan (Al-Malāḥim)',
    'The Book of Model Behavior of the Prophet': 'Kitab Sunnah dan Akhlak Nabi ﷺ',
    'The Book of Seeking Refuge with Allah': 'Kitab Memohon Perlindungan kepada Allah',
    "The Book of Isti'adhah (Seeking Refuge)": 'Kitab Memohon Perlindungan (Isti‘ādzah)',
    'The Book of Initiating the Prayer': 'Kitab Pembukaan Shalat (Iftitāḥ)',
    'The Book of the Times (of Prayer)': 'Kitab Waktu-waktu Shalat',
    'The Book of Times of Prayer': 'Kitab Waktu-waktu Shalat',
    'The Book of Bathing (Ghusl)': 'Kitab Mandi Wajib (Ghusl)',
    'The Book of Washing (Ghusl)': 'Kitab Mandi Wajib (Ghusl)',
    'The Book of Tayammum': 'Kitab Tayamum',
    'The Book of Ghusl and Tayammum': 'Kitab Mandi dan Tayamum',
    'The Book of Endowments (Waqf)': 'Kitab Wakaf',
    'The Book of Charity': 'Kitab Sedekah',
    'The Book of Sales': 'Kitab Jual Beli',
    'The Book of Sales and Trade': 'Kitab Jual Beli dan Perdagangan',
    'The Book of Contracts': 'Kitab Akad dan Muamalah',
    'The Book of Pledge of Allegiance': 'Kitab Baiat',
    "The Book of al-Bai'ah": 'Kitab Baiat',
    'The Book of Cosmetics': 'Kitab Perhiasan dan Berhias',
    'The Book of General Behavior': 'Kitab Adab Umum',
    'Obligatory Charity Tax (Zakat)': 'Kitab Zakat',
    "Prophetic Commentary tentang Qur'an (Tafseer Nabi ﷺ (pbuh))": 'Kitab Tafsir Al-Qur’an',
    'Kitab Berburu, Slaughter, dan what may be Eaten': 'Kitab Berburu, Sembelihan, dan Makanan Halal',
    'Battles (Kitab Al-Malahim)': 'Kitab Peperangan Akhir Zaman (Al-Malāḥim)',
    'Beginning of Creation': 'Kitab Permulaan Penciptaan',
    'Chapters Regarding Funerals': 'Kitab Jenazah',
    'Chapters Regarding Zakat': 'Kitab Zakat',
    'Characteristics of The Hypocrites And Rulings Concerning Them': 'Kitab Sifat Orang Munafik dan Hukumnya',
    'Combing Hair (Kitab Al-Tarajjul)': 'Kitab Merapikan Rambut (At-Tarajjul)',
    'Commercial Transaksi (Kitab Al-Buyu)': 'Kitab Jual Beli (Al-Buyū‘)',
    'Divination dan Omens (Kitab Al-Kahanah Wa Al-Tatayyur)': 'Kitab Ramalan dan Firasat Buruk (Ṭiyarah)',
    'Expiation for Unfulfilled Sumpah': 'Kitab Kafarat Sumpah',
    'Fighting for the Cause of Allah (Jihaad)': 'Kitab Jihad fi Sabilillah',
    "Holding Fast to the Qur'an and Sunnah": 'Kitab Berpegang Teguh pada Al-Qur’an dan Sunnah',
    'Invoking Allah for Rain (Istisqaa)': 'Kitab Shalat Istisqā’ (Meminta Hujan)',
    'Keutamaan dan Keutamaan Nabi ﷺ (pbuh) dan his Para Sahabat': 'Kitab Keutamaan Nabi ﷺ dan Para Sahabat',
    'Kitab Al-Fitan': 'Kitab Fitnah Akhir Zaman',
    'Kitab Al-Witr': 'Kitab Shalat Witir',
    'Kitab Charity': 'Kitab Sedekah',
    "Kitab Commentary tentang Qur'an": 'Kitab Tafsir Al-Qur’an',
    "Kitab Praying for Rain (Al-Istisqa')": 'Kitab Shalat Istisqā’ (Meminta Hujan)',
    "Kitab Shalat For Rain (Kitab al-Istisqa')": 'Kitab Shalat Istisqā’ (Meminta Hujan)',
    "Kitab al-Bay'ah": 'Kitab Baiat',
    "Kitab al-Fara' dan al-'Atirah": 'Kitab Fara‘ dan ‘Atīrah',
    'Kitab al-Iman': 'Kitab Iman',
    'Kurban (Kitab Al-Dahaya)': 'Kitab Kurban (Al-Ḍaḥāyā)',
    'Limits and Punishments set by Allah (Hudood)': 'Kitab Hudud (Hukum Pidana Islam)',
    'Minuman (Kitab Al-Ashribah)': 'Kitab Minuman',
    'Model Behavior Nabi ﷺ (Kitab Al-Sunnah)': 'Kitab Sunnah Nabi ﷺ',
    'Nikah (Kitab Al-Nikah)': 'Kitab Nikah',
    'Puasa (Kitab Al-Siyam)': 'Kitab Puasa',
}

ENG_WORD_MAP = [
    (r'\bThe Book Pertaining to\b', 'Kitab'),
    (r'\bThe Book of\b', 'Kitab'),
    (r'\bThe Book on\b', 'Kitab'),
    (r'\bChapters on\b', 'Kitab'),
    (r'\bChapter:\b', 'Bab:'),
    (r'\bChapter on\b', 'Bab'),
    (r'\bBook of\b', 'Kitab'),
    (r'\b\(Kitab Al-[^)]+\)', ''),
    (r'\b\(pbuh\)', 'ﷺ'),
    (r'\bthe Prophet\b', 'Nabi ﷺ'),
    (r'\bPurification\b', 'Thaharah'),
    (r'\bAblution\b', 'Wudhu'),
    (r'\bMenstruation\b', 'Haid'),
    (r'\bPrayers\b', 'Shalat'),
    (r'\bPrayer\b', 'Shalat'),
    (r'\bSalat\b', 'Shalat'),
    (r'\bFasting\b', 'Puasa'),
    (r'\bPilgrimage\b', 'Haji'),
    (r'\bMarriage\b', 'Nikah'),
    (r'\bWedlock\b', 'Nikah'),
    (r'\bDivorce\b', 'Talak'),
    (r'\bDrinks\b', 'Minuman'),
    (r'\bFoods?\b', 'Makanan'),
    (r'\bFaith\b', 'Iman'),
    (r'\bFunerals?\b', 'Jenazah'),
    (r'\bVirtues?\b', 'Keutamaan'),
    (r'\bMerits\b', 'Keutamaan'),
    (r'\bCompanions\b', 'Para Sahabat'),
    (r'\bManners\b', 'Adab'),
    (r'\bGeneral Behavior\b', 'Adab Umum'),
    (r'\bGreetings\b', 'Salam'),
    (r'\bClothes\b', 'Pakaian'),
    (r'\bClothing\b', 'Pakaian'),
    (r'\bAdornment\b', 'Perhiasan'),
    (r'\bOaths\b', 'Sumpah'),
    (r'\bVows\b', 'Nazar'),
    (r'\bJudgments?\b', 'Peradilan'),
    (r'\bTribulations\b', 'Fitnah'),
    (r'\bSupplications?\b', 'Doa'),
    (r'\bRemembrance of Allah\b', 'Dzikir kepada Allah'),
    (r'\bRepentance\b', 'Tobat'),
    (r'\bSeeking Forgiveness\b', 'Istighfar'),
    (r'\bTransactions\b', 'Transaksi'),
    (r'\bFinancial\b', 'Keuangan'),
    (r'\bBusiness\b', 'Jual Beli'),
    (r'\bSales\b', 'Jual Beli'),
    (r'\bWages\b', 'Upah'),
    (r'\bWills\b', 'Wasiat'),
    (r'\bGifts\b', 'Hibah'),
    (r'\bMedicine\b', 'Pengobatan'),
    (r'\bDreams\b', 'Mimpi'),
    (r'\bHunting\b', 'Berburu'),
    (r'\bSlaughtering\b', 'Sembelihan'),
    (r'\bSacrifices?\b', 'Kurban'),
    (r'\bKnowledge\b', 'Ilmu'),
    (r'\bExpeditions\b', 'Ekspedisi'),
    (r'\bMilitary\b', 'Militer'),
    (r'\bSuckling\b', 'Persusuan'),
    (r'\bForgetfulness\b', 'Lupa dalam Shalat'),
    (r'\bVoluntary\b', 'Sunnah'),
    (r'\bTravellers\b', 'Musafir'),
    (r'\bMosques\b', 'Masjid'),
    (r'\bPlaces of Prayer\b', 'Tempat Shalat'),
    (r'\bGovernment\b', 'Pemerintahan'),
    (r'\bLeadership\b', 'Kepemimpinan'),
    (r'\bDestiny\b', 'Takdir'),
    (r'\bParadise\b', 'Surga'),
    (r'\bHell\b', 'Neraka'),
    (r'\bResurrection\b', 'Hari Kebangkitan'),
    (r'\bInheritance\b', 'Warisan'),
    (r'\bBlood Money\b', 'Diyat'),
    (r'\bRetaliation\b', 'Qishash'),
    (r'\bTestimony\b', 'Persaksian'),
    (r'\bWitnesses\b', 'Persaksian'),
    (r'\bPledge\b', 'Baiat'),
    (r'\bEmancipation\b', 'Memerdekakan Budak'),
    (r'\bManumission\b', 'Memerdekakan Budak'),
    (r'\bSlaves\b', 'Budak'),
    (r'\band\b', 'dan'),
    (r'\bof\b', ''),
    (r'\bthe\b', ''),
    (r'\bin\b', 'dalam'),
    (r'\bon\b', 'tentang'),
]

ENG_DETECT = re.compile(
    r'\b(the prophet|pbuh|book of|chapter|expeditions|ablution|prayer|fasting|pilgrimage|marriage|divorce|drinks|faith|purification|menstruation|funeral|alms|zakat|jihad|knowledge|virtues|companions|manners|dreams|tribulations|judgments|oaths|vows|hunting|slaughter|food|clothing|medicine|greetings|supplications|repentance|paradise|hell|resurrection|interpretation|tafsir|chapters on|kitab al-|the book|book on|wages|suckling|forgetfulness|voluntary|travellers|mosques|government|leadership|destiny|inheritance|blood money|retaliation|witnesses|pledge|emancipation|manumission|slaves)\b',
    re.I
)

def translate_eng_b(b):
    b_clean = b.strip()
    if b_clean in EXACT_ENG_MAP:
        return EXACT_ENG_MAP[b_clean]
    # Try stripping trailing parenthetical or colon prefix
    out = b_clean
    for pat, rep in ENG_WORD_MAP:
        out = re.sub(pat, rep, out, flags=re.I)
    out = re.sub(r'\s{2,}', ' ', out).strip()
    out = re.sub(r'\s+:', ':', out)
    out = re.sub(r'\(\s*\)', '', out).strip()
    return out

def is_mismatched_kitab(b_ar, b):
    kitab_ar = b_ar.split(' - ')[0].strip()
    bl = b.lower()
    for ar_kw, good_kws, bad_kws in KITAB_MISMATCH_RULES:
        if ar_kw in kitab_ar:
            if any(bl.startswith(bad) for bad in bad_kws) and not any(g in bl for g in good_kws):
                return kitab_ar
            return None
    return None

fixed_mismatch = 0
fixed_eng = 0
changed_files = 0

for path in sorted(glob.glob('chunks/chunk_*.json')):
    with open(path, 'r', encoding='utf-8') as f:
        arr = json.load(f)
    file_changed = False
    for h in arr:
        for m in h.get('mukhrij', []):
            b = str(m.get('b', '')).strip()
            b_ar = str(m.get('b_ar', '')).strip()
            if not b:
                continue
            # 1. Check kitab mismatch against b_ar
            if b_ar:
                mismatched_kitab = is_mismatched_kitab(b_ar, b)
                if mismatched_kitab and mismatched_kitab in KITAB_AR_TO_ID:
                    m['b'] = KITAB_AR_TO_ID[mismatched_kitab]
                    fixed_mismatch += 1
                    file_changed = True
                    continue
            # 2. Check English title
            if ENG_DETECT.search(b):
                new_b = translate_eng_b(b)
                if new_b != b:
                    m['b'] = new_b
                    fixed_eng += 1
                    file_changed = True
    if file_changed:
        changed_files += 1
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
        # Sync corresponding .js chunk
        idx_str = os.path.basename(path).replace('chunk_', '').replace('.json', '')
        js_path = os.path.join('chunks', f'chunk_{idx_str}.js')
        if os.path.exists(js_path):
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{idx_str}] = ")
                json.dump(arr, f, ensure_ascii=False, separators=(',', ':'))
                f.write(";")

print(f"Tahap 25l selesai: fixed_mismatch={fixed_mismatch}, fixed_eng={fixed_eng}, changed_files={changed_files}")
