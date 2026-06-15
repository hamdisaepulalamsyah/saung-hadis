// ==========================================================================
// SAFE LOCAL STORAGE UTILITY WRAPPERS
// ==========================================================================
function safeGetLocalStorage(key) {
  try {
    return localStorage.getItem(key);
  } catch (e) {
    console.warn("LocalStorage read blocked:", e);
    return null;
  }
}

function safeSetLocalStorage(key, value) {
  try {
    localStorage.setItem(key, value);
    return true;
  } catch (e) {
    console.warn("LocalStorage write blocked:", e);
    return false;
  }
}

// ==========================================================================
// ENRICHED HADIS DATABASE (with academic ALA-LC transliterations)
// ==========================================================================
const FALLBACK_HADIS_DB = [
  {
    id: 1,
    arabic: "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى، فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى اللَّهِ وَرَسُولِهِ فَهِجْرَتُهُ إِلَى اللَّهِ وَرَسُولِهِ",
    terjemah: "Sesungguhnya setiap amal tergantung pada niatnya, dan sesungguhnya setiap orang akan mendapatkan sesuai dengan apa yang ia niatkan. Barangsiapa yang hijrahnya karena Allah dan Rasul-Nya, maka hijrahnya adalah karena Allah dan Rasul-Nya.",
    status: "sahih",
    rawi_awal: "‘Umar bin al-Khaṭṭāb رضي الله عنه",
    sources: ["Ṣaḥīḥ al-Bukhārī No. 1", "Ṣaḥīḥ Muslim No. 1907", "Sunan Abī Dāwud No. 2201"],
    sanad: [
      { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
      { name_ar: "عمر بن الخطاب", name_translit: "‘Umar bin al-Khaṭṭāb", role: "Sahabat Nabi", status: "sahabat" },
      { name_ar: "علقمة بن وقاص الليثي", name_translit: "‘Alqamah bin Waqqāṣ al-Laythī", role: "Kibar Tabi'in", status: "tsiqah" },
      { name_ar: "محمد بن إبراهيم التيمي", name_translit: "Muḥammad bin Ibrāhīm al-Taymī", role: "Tabi'in Wustha", status: "tsiqah" },
      { name_ar: "يحيى بن سعيد الأنصاري", name_translit: "Yaḥyá bin Sa‘īd al-Anṣārī", role: "Tabi'ut Tabi'in", status: "tsiqah" },
      { name_ar: "سفيان بن عيينة", name_translit: "Sufyān bin ‘Uyaynah", role: "Atba'ut Tabi'in", status: "tsiqah" },
      { name_ar: "الحميدي", name_translit: "al-Ḥumaydī", role: "Syuyukh (Guru Bukhari)", status: "tsiqah" },
      { name_ar: "الإمام البخاري", name_translit: "al-Imām al-Bukhārī", role: "Mukhrij (Mushannif)", status: "imam" }
    ],
    hukum_detail: "Hadis ini disepakati kesahihannya (Muttafaq 'Alaih). Merupakan salah satu pondasi utama syariat Islam yang menyentuh seluruh aspek hukum dan niat ibadah. Imam Syafi'i mengemukakan bahwa hadis niat mencakup sepertiga bab fiqih.",
    ulama: [
      {n:"al-Imām al-Bukhārī", v:"Sahih — Menjadikannya hadis pembuka kitab Shahihnya", s:"sahih"},
      {n:"al-Imām Muslim", v:"Sahih — Meriwayatkan dalam Kitab al-Imarah", s:"sahih"},
      {n:"al-Imām an-Nawawi", v:"Sahih — Menetapkannya sebagai pokok Arba'in ke-1", s:"sahih"},
      {n:"Ibnu Hajar al-Asqalani", v:"Sahih mutawatir di kalangan perawi tingkat lanjut", s:"sahih"}
    ],
    mukhrij: [
      {n_ar: "صَحِيحُ البُخَارِيِّ", n_translit: "Ṣaḥīḥ al-Bukhārī", b_ar: "بَدْءُ الوَحْيِ", b_translit: "Kitāb Bad’ al-Waḥy", b: "Permulaan Wahyu", no:"1", url:"https://dorar.net/hadith/1"},
      {n_ar: "صَحِيحُ مُسْلِمٍ", n_translit: "Ṣaḥīḥ Muslim", b_ar: "كِتَابُ الإِمَارَةِ", b_translit: "Kitāb al-Imārah", b: "Kepemimpinan", no:"1907", url:"https://dorar.net/hadith/1907"},
      {n_ar: "سُنَنُ أَبِي دَاوُدَ", n_translit: "Sunan Abī Dāwud", b_ar: "كِتَابُ الطَّلَاقِ", b_translit: "Kitāb al-Ṭalāq", b: "Perceraian", no:"2201", url:"https://dorar.net/hadith/2201"},
      {n_ar: "سُنَنُ التِّرْمِذِيِّ", n_translit: "Sunan al-Tirmidhī", b_ar: "كِتَابُ فَضَائِلِ الجِهَادِ", b_translit: "Kitāb Faḍā’il al-Jihād", b: "Keutamaan Jihad", no:"1647", url:"https://dorar.net/hadith/1647"}
    ]
  },
  {
    id: 2,
    arabic: "الدِّينُ النَّصِيحَةُ، قُلْنَا: لِمَنْ؟ قَالَ: لِلَّهِ وَلِكِتَابِهِ وَلِرَسُولِهِ وَلأَئِمَّةِ الْمُسْلِمِينَ وَعَامَّتِهِمْ",
    terjemah: "Agama adalah nasihat. Kami bertanya: Untuk siapa? Beliau menjawab: Untuk Allah, untuk Kitab-Nya, untuk Rasul-Nya, untuk para pemimpin kaum Muslimin, dan untuk kaum Muslimin pada umumnya.",
    status: "sahih",
    rawi_awal: "Tamīm al-Dārī رضي الله عنه",
    sources: ["Ṣaḥīḥ Muslim No. 55", "Sunan Abī Dāwud No. 4944", "Sunan al-Nasā’ī No. 4197"],
    sanad: [
      { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
      { name_ar: "تميم الداري", name_translit: "Tamīm al-Dārī", role: "Sahabat Nabi", status: "sahabat" },
      { name_ar: "سهيل بن أبي صالح", name_translit: "Suhayl bin Abī Ṣāliḥ", role: "Tabi'in", status: "tsiqah" },
      { name_ar: "سليمان بن بلال", name_translit: "Sulaymān bin Bilāl", role: "Tabi'ut Tabi'in", status: "tsiqah" },
      { name_ar: "يحيى بن أيوب", name_translit: "Yaḥyá bin Ayyūb al-Maṣrī", role: "Atba'ut Tabi'in", status: "shaduq" },
      { name_ar: "الإمام مسلم", name_translit: "al-Imām Muslim", role: "Mukhrij (Mushannif)", status: "imam" }
    ],
    hukum_detail: "Hadis sahih muttashil (sanad bersambung tanpa celah). Diriwayatkan oleh Imam Muslim. Menjelaskan esensi ibadah sosial dan nasihat timbal balik dalam tatanan masyarakat Islam.",
    ulama: [
      {n:"al-Imām Muslim", v:"Sahih — Bagian dari kitab inti keimanan", s:"sahih"},
      {n:"al-Imām al-Khattabi", v:"Hadis ini meringkas seluruh urusan kepemimpinan dan fiqih", s:"sahih"},
      {n:"al-Imām an-Nawawi", v:"Hadis agung yang mendasari tiang kemaslahatan", s:"sahih"}
    ],
    mukhrij: [
      {n_ar: "صَحِيحُ مُسْلِمٍ", n_translit: "Ṣaḥīḥ Muslim", b_ar: "كِتَابُ الإِيمَانِ", b_translit: "Kitāb al-Īmān", b: "Iman", no:"55", url:"https://dorar.net/hadith/55"},
      {n_ar: "سُنَنُ أَبِي دَاوُدَ", n_translit: "Sunan Abī Dāwud", b_ar: "كِتَابُ الأَدَبِ", b_translit: "Kitāb al-Adab", b: "Adab", no:"4944", url:"https://dorar.net/hadith/4944"},
      {n_ar: "سُنَنُ النَّسَائِيِّ", n_translit: "Sunan al-Nasā’ī", b_ar: "كِتَابُ البَيْعَةِ", b_translit: "Kitāb al-Bay‘ah", b: "Bai'at", no:"4197", url:"https://dorar.net/hadith/4197"}
    ]
  },
  {
    id: 3,
    arabic: "طَلَبُ الْعِلْمِ فَرِيضَةٌ عَلَى كُلِّ مُسْلِمٍ",
    terjemah: "Menuntut ilmu adalah kewajiban bagi setiap Muslim.",
    status: "hasan",
    rawi_awal: "Anas bin Mālik رضي الله عنه",
    sources: ["Sunan Ibn Mājah No. 224", "Syu‘ab al-Īmān lil-Bayhaqī No. 1545"],
    sanad: [
      { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
      { name_ar: "أنس بن malik", name_translit: "Anas bin Mālik", role: "Sahabat Nabi", status: "sahabat" },
      { name_ar: "قتادة بن دعامة", name_translit: "Qatādah bin Di‘āmah", role: "Tabi'in", status: "tsiqah" },
      { name_ar: "حفص بن سليمان", name_translit: "Ḥafṣ bin Sulaymān al-Qārī", role: "Tabi'ut Tabi'in", status: "dhaif" },
      { name_ar: "الإمام ابن ماجه", name_translit: "al-Imām Ibn Mājah", role: "Mukhrij (Mushannif)", status: "imam" }
    ],
    hukum_detail: "Hadis ini memiliki beberapa jalur periwayatan yang lemah secara individu (seperti keberadaan perawi Hafsh bin Sulaiman yang dhaif dalam hafalan hadis namun terpercaya dalam qira'at Al-Qur'an). Namun, banyaknya jalur penyambung (syawahid) mengangkat kedudukannya menjadi Hasan Lighairih.",
    ulama: [
      {n:"al-Albani", v:"Sahih lighairih — karena banyaknya rute penyambung", s:"sahih"},
      {n:"al-Imām al-Mizzi", v:"Hasan — hadis ini populer dan didukung banyak sanad lain", s:"hasan"},
      {n:"Ibnu Abdil Barr", v:"Masyhur di kalangan awam dan ulama meski sanad aslinya ada kelemahan", s:"hasan"}
    ],
    mukhrij: [
      {n_ar: "سُنَنُ ابْنِ مَاجَهْ", n_translit: "Sunan Ibn Mājah", b_ar: "كِتَابُ مُقَدِّمَةٍ فِي فَضْلِ العُلَمَاءِ", b_translit: "Kitāb Muqaddimah fī Faḍl al-‘Ulamā’", b: "Keutamaan Ulama", no:"224", url:"https://dorar.net/hadith/224"},
      {n_ar: "شُعَبُ الإِيمَانِ لِلْبَيْهَقِيِّ", n_translit: "Shu‘ab al-Īmān lil-Bayhaqī", b_ar: "بَابٌ فِي فَضِيلَةِ العِلْمِ", b_translit: "Bāb fī Faḍīlat al-‘Ilm", b: "Keutamaan Ilmu", no:"1545", url:"https://dorar.net"}
    ]
  },
  {
    id: 4,
    arabic: "مِنْ حُسْنِ إِسْلَامِ الْمَرْءِ تَرْكُهُ مَا لَا يَعْنِيهِ",
    terjemah: "Di antara kebaikan Islam seseorang adalah meninggalkan hal-hal yang tidak bermanfaat baginya.",
    status: "hasan",
    rawi_awal: "Abū Hurayrah رضي الله عنه",
    sources: ["Sunan al-Tirmidhī No. 2317", "Sunan Ibn Mājah No. 3976"],
    sanad: [
      { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
      { name_ar: "أبو هريرة", name_translit: "Abū Hurayrah", role: "Sahabat Nabi", status: "sahabat" },
      { name_ar: "ابن شهاب الزهري", name_translit: "Ibn Shihāb al-Zuhrī", role: "Kibar Tabi'in", status: "tsiqah" },
      { name_ar: "علقمة بن أبي علقمة", name_translit: "‘Alqamah bin Abī ‘Alqamah", role: "Tabi'in", status: "tsiqah" },
      { name_ar: "مالك بن أنس", name_translit: "Mālik bin Anas", role: "Tabi'ut Tabi'in (Imam Madinah)", status: "tsiqah" },
      { name_ar: "الإمام الترمذي", name_translit: "al-Imām al-Tirmidhī", role: "Mukhrij (Mushannif)", status: "imam" }
    ],
    hukum_detail: "Hadis ini dinilai hasan oleh Imam at-Tirmidzi. Mengandung kaidah adab dan akhlak tingkat tinggi mengenai kebersihan jiwa dan prioritas amal bagi seorang Muslim.",
    ulama: [
      {n:"al-Imām al-Tirmidhī", v:"Hasan gharib dari jalur ini", s:"hasan"},
      {n:"al-Imām an-Nawawi", v:"Hasan — Menetapkannya sebagai Arba'in ke-12", s:"hasan"},
      {n:"al-Albani", v:"Sahih — dalam kompilasi Shahih at-Tirmidzi", s:"sahih"}
    ],
    mukhrij: [
      {n_ar: "سُنَنُ التِّرْمِذِيِّ", n_translit: "Sunan al-Tirmidhī", b_ar: "كِتَابُ الزُّهْدِ", b_translit: "Kitāb al-Zuhd", b: "Zuhud", no:"2317", url:"https://dorar.net/hadith/2317"},
      {n_ar: "سُنَنُ ابْنِ مَاجَهْ", n_translit: "Sunan Ibn Mājah", b_ar: "كِتَابُ الفِتَنِ", b_translit: "Kitāb al-Fitan", b: "Fitnah", no:"3976", url:"https://dorar.net/hadith/3976m"}
    ]
  },
  {
    id: 5,
    arabic: "لَا يُؤْمِنُ أَحَدُكُمْ حَتَّى يُحِبَّ لِأَخِيهِ مَا يُحِبُّ لِنَفْسِهِ",
    terjemah: "Tidak sempurna iman salah seorang dari kalian hingga ia mencintai untuk saudaranya apa yang ia cintai untuk dirinya sendiri.",
    status: "sahih",
    rawi_awal: "Anas bin Mālik رضي الله عنه",
    sources: ["Ṣaḥīḥ al-Bukhārī No. 13", "Ṣaḥīḥ Muslim No. 45", "Sunan al-Nasā’ī No. 5016"],
    sanad: [
      { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
      { name_ar: "أنس بن مالك", name_translit: "Anas bin Mālik", role: "Sahabat Nabi", status: "sahabat" },
      { name_ar: "قتادة بن دعامة", name_translit: "Qatādah bin Di‘āmah", role: "Tabi'in", status: "tsiqah" },
      { name_ar: "شعبة بن الحجاج", name_translit: "Shu‘bah bin al-Ḥajjāj", role: "Tabi'ut Tabi'in", status: "tsiqah" },
      { name_ar: "يحيى بن سعيد القطان", name_translit: "Yaḥyá bin Sa‘īd al-Qaṭṭān", role: "Atba'ut Tabi'in", status: "tsiqah" },
      { name_ar: "مسدد بن مسرهد", name_translit: "Musaddad bin Musarhad", role: "Guru Bukhari", status: "tsiqah" },
      { name_ar: "الإمام البخاري", name_translit: "al-Imām al-Bukhārī", role: "Mukhrij (Mushannif)", status: "imam" }
    ],
    hukum_detail: "Hadis sahih yang disepakati oleh Bukhari dan Muslim. Sanadnya tergolong sangat kuat karena berisikan tokoh-tokoh utama pengkritik hadis seperti Syu'bah dan Yahya al-Qaththan.",
    ulama: [
      {n:"al-Imām al-Bukhārī", v:"Sahih — Bab Cinta Sesama Muslim (Kitab Iman)", s:"sahih"},
      {n:"al-Imām Muslim", v:"Sahih — Diriwayatkan dalam bab keimanan", s:"sahih"},
      {n:"Ibnu Hajar al-Asqalani", v:"Sahih mutafaq 'alaih", s:"sahih"}
    ],
    mukhrij: [
      {n_ar: "صَحِيحُ البُخَارِيِّ", n_translit: "Ṣaḥīḥ al-Bukhārī", b_ar: "كِتَابُ الإِيمَانِ", b_translit: "Kitāb al-Īmān", b: "Keimanan", no:"13", url:"https://dorar.net/hadith/13"},
      {n_ar: "صَحِيحُ مُسْلِمٍ", n_translit: "Ṣaḥīḥ Muslim", b_ar: "كِتَابُ الإِيمَانِ", b_translit: "Kitāb al-Īmān", b: "Keimanan", no:"45", url:"https://dorar.net/hadith/45"},
      {n_ar: "سُنَنُ النَّسَائِيِّ", n_translit: "Sunan al-Nasā’ī", b_ar: "كِتَابُ الإِيمَانِ وَشَرَائِعِهِ", b_translit: "Kitāb al-Īmān wa-Sharā’i‘ihi", b: "Syariat Iman", no:"5016", url:"https://dorar.net/hadith/5016"}
    ]
  }
];

let isDatabaseLoaded = false;
let pendingSearchQuery = null;
let HADIS_DB = [...FALLBACK_HADIS_DB];
let GROUPED_BOOKS = {};
let currentTriviaIndex = -1;
let triviaTimer = null;
let activePage = 'beranda';
let activeFilter = 'all';
let currentSearchResults = [];
let currentSearchPage = 1;

if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
  processSearchIndex(DYNAMIC_HADIS_INDEX);
  groupHadithsByBook();
  isDatabaseLoaded = true;
  console.log("Database index berhasil dimuat secara luring via hadis_search_index.js. Jumlah:", HADIS_DB.length);
} else if (typeof DYNAMIC_HADIS_DB !== 'undefined' && Array.isArray(DYNAMIC_HADIS_DB) && DYNAMIC_HADIS_DB.length > 0) {
  processSearchIndex(DYNAMIC_HADIS_DB);
  groupHadithsByBook();
  isDatabaseLoaded = true;
  console.log("Database hadis berhasil dimuat secara luring via hadis_db.js. Jumlah:", HADIS_DB.length);
}

// ==========================================================================
// POJOK ILMU DATABASE (Verified Hadith trivia facts)
// ==========================================================================
const TRIVIA_DB = [
  {
    text: "Kodifikasi (pembukuan) hadis secara resmi dan massal pertama kali diprakarsai oleh Khalifah Umar bin Abdul Aziz (wafat 101 H). Beliau memerintahkan ulama besar Ibnu Syihab az-Zuhri dan Abu Bakar bin Hazm untuk menghimpun catatan-catatan hadis yang tersebar agar tidak hilang.",
    source: "Rujukan: Fathul Bari — Ibnu Hajar al-Asqalani"
  },
  {
    text: "Perbedaan mendasar antara Hadis Nabawi dan Hadis Qudsi terletak pada sumber redaksinya. Pada Hadis Qudsi, makna dan kandungannya berasal dari Allah SWT sedangkan redaksinya disusun oleh Nabi Muhammad ﷺ. Sementara Hadis Nabawi, baik makna maupun redaksinya berasal dari Nabi ﷺ sendiri.",
    source: "Rujukan: Muqaddimah Ilmu Hadits — Ibnu al-Shalah"
  },
  {
    text: "Tingkatan kesahihan hadis paling tinggi dinamakan 'Muttafaq 'Alaih' (Disepakati Bersama). Istilah ini disematkan khusus untuk hadis yang diriwayatkan oleh Imam al-Bukhari dalam Shahih-nya dan Imam Muslim dalam Shahih-nya dari sahabat yang sama serta lafaz atau maknanya sama.",
    source: "Rujukan: Tadrib ar-Rawi — Imam As-Suyuthi"
  },
  {
    text: "Sahabat Nabi yang paling banyak meriwayatkan hadis (disebut Muksirun) adalah Abu Hurairah رضي الله عنه, dengan riwayat sebanyak 5.374 hadis. Beliau sangat kuat ingatannya berkat doa khusus dari Nabi Muhammad ﷺ agar diberikan hafalan yang tidak pernah lupa.",
    source: "Rujukan: Jawami' As-Sirah — Ibnu Hazm"
  },
  {
    text: "Dalam kajian sanad, dikenal istilah Sanad 'Ali (Tinggi) dan Sanad Nazil (Rendah). Sanad 'Ali adalah rantai transmisi yang memiliki jumlah perawi paling sedikit hingga sampai ke Nabi ﷺ. Sanad ini sangat diutamakan para ulama karena tingkat kesalahan perawi menjadi sangat minim.",
    source: "Rujukan: Nuzhatun Nazhar — Ibnu Hajar al-Asqalani"
  },
  {
    text: "Hadis Mu'allaq adalah hadis yang gugur atau dibuang perawinya dari awal sanad (baik satu perawi atau lebih) secara berurutan. Sebaliknya, hadis Mursal adalah hadis yang gugur perawi di akhir sanadnya setelah Tabi'in (yaitu sahabat nabi tidak disebutkan).",
    source: "Rujukan: Taysir Musthalah al-Hadits — Dr. Mahmud Thahhan"
  }
];

// ==========================================================================
let currentSearchQuery = "";
let currentBookPage = 1;
const BOOK_PAGE_SIZE = 150;
const SEARCH_PAGE_SIZE = 20;
let currentBookFilteredList = [];
let currentDailyHadithId = null;
let selectedBookName = null;
let bookSearchQuery = "";

// ==========================================================================
// NAVIGATION HISTORY STACK & BACK BUTTON HELPERS
// ==========================================================================
let resultsNavigationStack = [];

function pushToNavigationStack(state) {
  if (resultsNavigationStack.length > 0) {
    const last = resultsNavigationStack[resultsNavigationStack.length - 1];
    if (last.type === state.type) {
      if (state.type === 'list' && last.query === state.query) return;
      if (state.type === 'detail' && last.id === state.id) return;
      if (state.type === 'dynamic' && last.bookKey === state.bookKey && last.number === state.number) return;
      if (state.type === 'dorar' && last.bookName === state.bookName && last.number === state.number) return;
    }
  }
  resultsNavigationStack.push(state);
}

function popNavigationStack() {
  if (resultsNavigationStack.length <= 1) {
    resultsNavigationStack = [];
    if (selectedBookName !== null) {
      showPage('jelajah', true);
    } else {
      showPage('beranda');
    }
    return;
  }
  resultsNavigationStack.pop(); // remove current state
  const prev = resultsNavigationStack[resultsNavigationStack.length - 1];
  restoreState(prev);
}

function restoreState(state) {
  if (state.type === 'list') {
    currentSearchResults = state.results;
    currentSearchQuery = state.query;
    currentSearchPage = state.page;
    showPage('cari', true);
    const container = document.getElementById('results-container');
    renderResults(container);
  } else if (state.type === 'detail') {
    openHadithFromJelajah(state.id, true);
  } else if (state.type === 'dynamic') {
    openHadithDynamic(state.bookKey, state.number, state.bookName, true);
  } else if (state.type === 'dorar') {
    openHadithFromDorar(state.bookName, state.number, true);
  }
}

function loadExtraHadithInfo(h) {
  if (!h || !h.arabic) return;
  
  const hadeethencEl = document.getElementById('syarah-hadeethenc-' + h.id);
  const dorarEl = document.getElementById('dorar-evals-' + h.id);
  
  // Check if already loaded
  const hasLoadedHadeethenc = hadeethencEl && !hadeethencEl.innerHTML.includes('syarah-loading') && !hadeethencEl.innerHTML.includes('Menghubungkan');
  const hasLoadedDorar = dorarEl && !dorarEl.innerHTML.includes('db-loading-spinner') && !dorarEl.innerHTML.includes('Menghubungkan');
  
  if (hasLoadedHadeethenc && hasLoadedDorar) {
    return; // Already loaded!
  }
  
  // Extract first 6-8 words of Arabic text for precise matching
  const cleanAr = normalizeArabic(h.arabic);
  const words = cleanAr.split(/\s+/).filter(w => w.length > 2);
  const query = words.slice(0, 8).join(' ');
  
  if (!query) {
    if (hadeethencEl) hadeethencEl.innerHTML = '<div class="syarah-empty">Tidak dapat mengidentifikasi teks hadis untuk mencari syarah.</div>';
    if (dorarEl) dorarEl.innerHTML = '<span style="color:var(--apple-grey)">Tidak dapat mengidentifikasi teks hadis untuk memuat kritik perawi.</span>';
    return;
  }
  
  // 1. Fetch HadeethEnc Syarah → renders into the Syarah tab
  if (hadeethencEl && !hasLoadedHadeethenc) {
    fetch('/api/hadeethenc?query=' + encodeURIComponent(query))
      .then(res => {
        if (!res.ok) throw new Error("Gagal mengambil data syarah");
        return res.json();
      })
      .then(data => {
        if (!data || !data.explanation) {
          hadeethencEl.innerHTML = '<div class="syarah-empty">Penjelasan syarah untuk riwayat ini belum tersedia di HadeethEnc.</div>';
          return;
        }
        
        const explanationText = escapeHtml(data.explanation);
        const isLong = explanationText.length > 500;
        
        hadeethencEl.innerHTML = `
          <div class="syarah-accordion ${isLong ? 'collapsed' : 'expanded'}">
            <div class="syarah-accordion-content">
              <div class="syarah-text"><p>${explanationText}</p></div>
            </div>
            ${isLong ? `<button class="syarah-accordion-trigger" onclick="toggleSyarahAccordion(this)">
              <span>Tampilkan selengkapnya</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
            </button>` : ''}
          </div>
          <div class="syarah-hadeethenc-meta">
            <span><strong>Derajat:</strong> ${data.grade || '-'}</span>
            <span><strong>Perawi:</strong> ${data.attribution || '-'}</span>
            <span><strong>Referensi:</strong> ${data.reference || '-'}</span>
          </div>
        `;
      })
      .catch(err => {
        console.warn("HadeethEnc fetch failed:", err);
        hadeethencEl.innerHTML = `<div class="syarah-error">
          <span class="syarah-error-text">⚠️ Gagal memuat syarah dari HadeethEnc.</span>
          <button class="syarah-error-retry" onclick="retryHadeethencSyarah('${h.id}')">Coba Lagi ↻</button>
        </div>`;
      });
  }
  
  // 2. Fetch Dorar.net evaluations (still in Status Hukum tab)
  if (dorarEl && !hasLoadedDorar) {
    fetch('/api/dorar?value=' + encodeURIComponent(query))
      .then(res => {
        if (!res.ok) throw new Error("Gagal mengambil kritik perawi");
        return res.json();
      })
      .then(json => {
        const list = json.data || [];
        if (list.length === 0) {
          dorarEl.innerHTML = '<span style="color:var(--apple-grey)">Tidak ditemukan kritik/evaluasi ulama tambahan untuk matan ini di Dorar.net.</span>';
          return;
        }
        
        // Render a clean, premium table of evaluations
        const rows = list.map(item => `
          <tr style="border-bottom: 1px solid var(--apple-border);">
            <td style="padding: 8px 4px; color: var(--apple-dark); font-weight: 500;">${item.mohdith}</td>
            <td style="padding: 8px 4px; color: var(--text-muted); font-size: 12px; font-style: italic;">${item.book} (${item.numberOrPage})</td>
            <td style="padding: 8px 4px; text-align: right;">
              <span class="badge ${item.grade.includes('صحيح') || item.grade.includes('حسن') || item.grade.includes('جيد') ? 'b-sahih' : 'b-dhaif'}" style="font-size:11px; padding: 2px 8px; margin: 0;">
                ${item.grade}
              </span>
            </td>
          </tr>
        `).join('');
        
        dorarEl.innerHTML = `
          <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; font-size: 12.5px; text-align: left;">
              <thead>
                <tr style="border-bottom: 2px solid var(--apple-border); font-weight: 700; color: var(--apple-dark);">
                  <th style="padding: 6px 4px;">Muhaddith</th>
                  <th style="padding: 6px 4px;">Sumber Rujukan</th>
                  <th style="padding: 6px 4px; text-align: right;">Hasil Penilaian</th>
                </tr>
              </thead>
              <tbody>
                ${rows}
              </tbody>
            </table>
          </div>
        `;
      })
      .catch(err => {
        console.warn("Dorar.net evaluations fetch failed:", err);
        dorarEl.innerHTML = '<span style="color:var(--apple-grey)">Gagal memuat data evaluasi kritis secara daring. Silakan periksa koneksi internet Anda.</span>';
      });
  }
  
  // Dorar.net Syarah fetch removed
}


const GADING_BOOK_MAP = {
  bukhari: 'bukhari',
  muslim: 'muslim',
  tirmidhi: 'tirmidzi',
  abi_dawud: 'abu-daud',
  an_nasai: 'nasai',
  ibn_majah: 'ibnu-majah',
  darimi: 'darimi',
  ahmad: 'ahmad'
};

// Caching layer for API Romanization
const TRANSLIT_CACHE_KEY = 'saung_hadis_translit_cache_v3';

function getIndoBookName(n_translit, n_ar) {
  const name = (n_translit || "").toLowerCase();
  const ar = n_ar || "";
  if (name.includes("bukhari") || ar.includes("بخاري")) return "Ṣaḥīḥ al-Bukhārī";
  if (name.includes("muslim") || ar.includes("مسلم")) return "Ṣaḥīḥ Muslim";
  if (name.includes("tirmidhi") || name.includes("tirmidzi") || ar.includes("ترمذي")) return "Sunan al-Tirmidhī";
  if (name.includes("dawud") || name.includes("daud") || ar.includes("داود")) return "Sunan Abū Dāwud";
  if (name.includes("nasai") || name.includes("nasa'i") || ar.includes("نسائي") || ar.includes("النسائي")) return "Sunan al-Kubrā li al-Nasā’ī";
  if (name.includes("majah") || ar.includes("majah")) return "Sunan Ibn Mājah";
  if (name.includes("darimi") || ar.includes("دارمي")) return "Sunan al-Dārimī";
  if (name.includes("ahmad") || ar.includes("أحمد")) return "Musnad Aḥmad";
  return n_translit || "Lainnya";
}

function classifyMukhrijBook(n_translit) {
  let name = (n_translit || "").toLowerCase();
  name = normalizeIndonesian(name);
  if (name.includes("bukhari")) return "bukhari";
  if (name.includes("muslim")) return "muslim";
  if (name.includes("tirmidhi") || name.includes("tirmidzi")) return "tirmidhi";
  if (name.includes("dawud") || name.includes("daud")) return "abi_dawud";
  if (name.includes("nasai")) return "an_nasai";
  if (name.includes("majah")) return "ibn_majah";
  if (name.includes("darimi")) return "darimi";
  if (name.includes("ahmad") || name.includes("musnad")) return "ahmad";
  return null;
}

const DYNAMIC_HADITH_CACHE = {};
const chunkCache = {};

function saveDynamicHadithToStorage(hadith) {
  try {
    const listJson = localStorage.getItem('saung_hadis_dynamic_list') || '[]';
    const list = JSON.parse(listJson);
    const filtered = list.filter(h => h.id !== hadith.id);
    filtered.push(hadith);
    localStorage.setItem('saung_hadis_dynamic_list', JSON.stringify(filtered));
  } catch (e) {
    console.warn("Gagal menyimpan hadis dinamis ke localStorage:", e);
  }
}

function loadDynamicHadithsFromStorage() {
  try {
    const listJson = localStorage.getItem('saung_hadis_dynamic_list');
    if (listJson) {
      const list = JSON.parse(listJson);
      if (Array.isArray(list)) {
        list.forEach(h => {
          DYNAMIC_HADITH_CACHE[h.id] = h;
        });
      }
    }
  } catch (e) {
    console.warn("Gagal memuat hadis dinamis dari localStorage:", e);
  }
}

function findHadith(id) {
  if (typeof id === 'string' && (id.startsWith('dyn_') || id.startsWith('online_'))) {
    return DYNAMIC_HADITH_CACHE[id] || null;
  }
  const numId = parseInt(id);
  return HADIS_ID_MAP[numId] || null;
}

function loadChunkScript(chunkIdx) {
  return new Promise((resolve, reject) => {
    if (typeof LOADED_HADITH_CHUNKS !== 'undefined' && LOADED_HADITH_CHUNKS[chunkIdx]) {
      resolve(LOADED_HADITH_CHUNKS[chunkIdx]);
      return;
    }
    const script = document.createElement('script');
    script.src = `chunks/chunk_${chunkIdx}.js`;
    
    const timeoutId = setTimeout(() => {
      script.onload = null;
      script.onerror = null;
      script.remove();
      reject(new Error(`Pemuatan script chunks/chunk_${chunkIdx}.js melampaui batas waktu (timeout)`));
    }, 4000);
    
    script.onload = () => {
      clearTimeout(timeoutId);
      if (typeof LOADED_HADITH_CHUNKS !== 'undefined' && LOADED_HADITH_CHUNKS[chunkIdx]) {
        resolve(LOADED_HADITH_CHUNKS[chunkIdx]);
      } else {
        reject(new Error(`Data chunk_${chunkIdx}.js tidak ditemukan setelah dimuat`));
      }
      script.remove();
    };
    script.onerror = () => {
      clearTimeout(timeoutId);
      reject(new Error(`Gagal memuat script chunks/chunk_${chunkIdx}.js`));
      script.remove();
    };
    document.head.appendChild(script);
  });
}

async function ensureHadithDetails(h) {
  if (!h) return null;
  if (typeof h.id === 'string' && h.id.startsWith('dyn_')) {
    return h;
  }
  if (h.sanad && h.ulama && h.mukhrij) {
    return h;
  }
  const chunkIdx = Math.floor((h.id - 1) / 100);
  let chunkData = null;
  if (chunkCache[chunkIdx]) {
    chunkData = chunkCache[chunkIdx];
  } else {
    try {
      const cached = await getChunkFromIndexedDB(chunkIdx);
      if (cached) {
        chunkCache[chunkIdx] = cached;
        chunkData = cached;
      }
    } catch (e) {
      console.warn("IndexedDB chunk read failed:", e);
    }
    if (!chunkData) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 1500); // 1.5s timeout
        const response = await fetch(`chunks/chunk_${chunkIdx}.json`, {
          signal: controller.signal
        });
        clearTimeout(timeoutId);
        if (response.ok) {
          chunkData = await response.json();
        }
      } catch (err) {
        console.warn(`Fetch chunk_${chunkIdx}.json gagal, beralih ke script JS...`, err);
      }
      
      if (!chunkData) {
        try {
          chunkData = await loadChunkScript(chunkIdx);
        } catch (scriptErr) {
          throw new Error(`Gagal memuat detail hadis (chunk ${chunkIdx}): ${scriptErr.message}`);
        }
      }
      
      if (chunkData) {
        chunkCache[chunkIdx] = chunkData;
        saveChunkToIndexedDB(chunkIdx, chunkData).catch(err => {
          console.warn("IndexedDB chunk save failed:", err);
        });
      }
    }
  }
  const fullHadith = chunkData.find(item => item.id === h.id);
  if (fullHadith) {
    h.sanad = fullHadith.sanad;
    h.ulama = fullHadith.ulama;
    h.mukhrij = fullHadith.mukhrij;
    h.hukum_detail = fullHadith.hukum_detail;
    h.arabic = fullHadith.arabic;
    h.terjemah = fullHadith.terjemah;
  }
  return h;
}

// Fast source → hadith ID lookup map, built during groupHadithsByBook
let SOURCE_LOOKUP = {};
// Fast id → hadith object map, built during groupHadithsByBook
let HADIS_ID_MAP = {};

function buildSourceKey(bookKeyword, number) {
  return bookKeyword + '_' + number.toString().trim();
}

function extractSourceBookKey(sourceStr) {
  const lower = sourceStr.toLowerCase();
  if (lower.includes('bukhari')) return 'bukhari';
  if (lower.includes('muslim')) return 'muslim';
  if (lower.includes('tirmid') || lower.includes('tirmidz')) return 'tirmidhi';
  if (lower.includes('dawud') || lower.includes('daud')) return 'abi_dawud';
  if (lower.includes('nasai')) return 'an_nasai';
  if (lower.includes('majah')) return 'ibn_majah';
  if (lower.includes('darimi')) return 'darimi';
  if (lower.includes('ahmad') || lower.includes('musnad')) return 'ahmad';
  return null;
}

function findHadithByMukhrij(m) {
  const bKey = classifyMukhrijBook(m.n_translit);
  if (!bKey) return null;
  const targetNo = m.no.toString().trim();
  const key = buildSourceKey(bKey, targetNo);
  const id = SOURCE_LOOKUP[key];
  if (id !== undefined) {
    return HADIS_ID_MAP[id] || null;
  }
  return null;
}

let TRANSLIT_CACHE = {};
try {
  const stored = safeGetLocalStorage(TRANSLIT_CACHE_KEY);
  if (stored) {
    TRANSLIT_CACHE = JSON.parse(stored);
  }
} catch (e) {
  console.warn("Gagal memuat cache transliterasi dari localStorage:", e);
}

// ==========================================================================
// LOCAL RULE-BASED TRANSLITERATOR (Fallback & Verification Helper)
// ==========================================================================
function transliterateArabic(text) {
  if (!text) return "";
  
  const charMap = {
    'ء': '’', 'أ': 'a', 'إ': 'i', 'آ': 'ā', 'ؤ': '’', 'ئ': '’', 'ا': 'a',
    'ب': 'b', 'ت': 't', 'ث': 'th', 'ج': 'j', 'ح': 'ḥ', 'خ': 'kh',
    'د': 'd', 'ذ': 'dh', 'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'sh',
    'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ع': '‘', 'غ': 'gh',
    'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
    'ه': 'h', 'و': 'w', 'ي': 'y', 'ة': 'h', 'ى': 'á',
    '\u064E': 'a', '\u064F': 'u', '\u0650': 'i',
    '\u064C': 'un', '\u064B': 'an', '\u064D': 'in',
    '\u0652': '', '\u0651': '',
  };
  
  let result = "";
  const chars = Array.from(text);
  
  for (let i = 0; i < chars.length; i++) {
    const char = chars[i];
    const nextChar = chars[i + 1] || "";
    const prevChar = chars[i - 1] || "";
    
    if (char === '\u0651') {
      const prevTrans = charMap[prevChar] || "";
      if (prevTrans) result += prevTrans;
      continue;
    }
    
    if (char === 'ا' && nextChar === 'ل') {
      if (i === 0 || prevChar === ' ' || prevChar === '،' || prevChar === '؛') {
        result += "al-";
        i++;
        continue;
      }
    }
    
    if (char === 'ا' && prevChar !== ' ' && prevChar !== '') {
      if (result.endsWith('a')) {
        result = result.slice(0, -1) + 'ā';
        continue;
      }
    }
    if (char === 'و') {
      if (result.endsWith('u')) {
        result = result.slice(0, -1) + 'ū';
        continue;
      }
    }
    if (char === 'ي') {
      if (result.endsWith('i')) {
        result = result.slice(0, -1) + 'ī';
        continue;
      }
    }
    
    const trans = charMap[char];
    if (trans !== undefined) {
      result += trans;
    } else {
      result += char;
    }
  }
  
  let cleanResult = result
    .replace(/aa/g, 'ā').replace(/ii/g, 'ī').replace(/uu/g, 'ū')
    .replace(/aā/g, 'ā').replace(/iī/g, 'ī').replace(/uū/g, 'ū')
    .replace(/،/g, ',').replace(/؛/g, ';').replace(/؟/g, '?')
    .replace(/\s+/g, ' ').trim();
    
  if (cleanResult.length > 0) {
    cleanResult = cleanResult.charAt(0).toUpperCase() + cleanResult.slice(1);
  }
  return cleanResult;
}

// ==========================================================================
// DYNAMIC CAMeL LAB ROMANIZER INTEGRATION (With Offline Fallback)
// ==========================================================================
async function getRomanization(arabicText, fallbackText) {
  if (!arabicText) return "";
  
  // Return from local cache if hit (Instant load, 0 network request)
  if (TRANSLIT_CACHE[arabicText]) {
    return TRANSLIT_CACHE[arabicText];
  }
  
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 2000);
    
    const response = await fetch('https://romanize-arabic.camel-lab.com/romanize?txt=' + encodeURIComponent(arabicText), {
      signal: controller.signal
    });
    
    clearTimeout(timeoutId);
    
    if (response.ok) {
      const data = await response.text();
      if (data && data.trim()) {
        const trimmed = data.trim();
        TRANSLIT_CACHE[arabicText] = trimmed;
        saveTranslitCacheToStorage();
        return trimmed;
      }
    }
  } catch (err) {
    console.warn("CAMeL Lab API fetch failed or blocked by CORS. Using local fallback.", err);
  }
  
  const fb = fallbackText || transliterateArabic(arabicText);
  TRANSLIT_CACHE[arabicText] = fb;
  saveTranslitCacheToStorage();
  return fb;
}

function saveTranslitCacheToStorage() {
  safeSetLocalStorage(TRANSLIT_CACHE_KEY, JSON.stringify(TRANSLIT_CACHE));
}

// ==========================================================================
// RESOLVING PLACEHOLDERS ASYNC
// ==========================================================================
function resolveTransliterationPlaceholders() {
  const placeholders = document.querySelectorAll('.translit-placeholder');
  placeholders.forEach(async (el) => {
    const arabic = el.getAttribute('data-arabic');
    const fallback = el.getAttribute('data-fallback');
    if (arabic) {
      const romanized = await getRomanization(arabic, fallback);
      el.textContent = romanized;
      el.classList.remove('translit-placeholder');
    }
  });
}

// ==========================================================================
// ARABIC NORMALIZATION LOGIC (Strips diacritics / harakat for smart search)
// ==========================================================================
function normalizeArabic(text) {
  if (text === null || text === undefined) return "";
  if (typeof text !== 'string') text = String(text);
  return text
    .trim()
    .replace(/[\u064B-\u0652]/g, "") // Remove all Arabic tashkeel (fathah, dhummah, kasrah, sukun, shaddah, tanween)
    .replace(/[أإآ]/g, "ا")         // Normalize Alif variations to plain Alif
    .replace(/ى/g, "ي")             // Normalize Ya/Alif Maqsura
    .replace(/ة/g, "ه")             // Normalize Ta Marbuta to Haa
    .toLowerCase();
}

function normalizeIndonesian(text) {
  if (text === null || text === undefined) return "";
  if (typeof text !== 'string') text = String(text);
  
  // Fast path for ASCII-only strings:
  if (!/[^\x20-\x7E]/.test(text)) {
    return text.toLowerCase().replace(/[-'`’‘]/g, "");
  }
  
  // Slow path for strings with diacritics / non-ASCII characters:
  return text
    .toLowerCase()
    .replace(/[-'`’‘]/g, "")
    .replace(/ṣ/g, "s").replace(/ḥ/g, "h").replace(/ṭ/g, "t").replace(/ḍ/g, "d").replace(/ẓ/g, "z")
    .replace(/ā/g, "a").replace(/ī/g, "i").replace(/ū/g, "u")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .trim();
}

// ==========================================================================
// INTERACTIVE PAGE NAVIGATION (With hardware-accelerated animations)
// ==========================================================================
function showPage(id, keepState = false) {
  const pages = document.querySelectorAll('.page');
  
  pages.forEach(p => {
    p.classList.remove('active');
    p.style.display = 'none';
    p.style.opacity = '0';
    p.style.transform = 'translateY(12px)';
  });
  
  const targetPage = document.getElementById('pg-' + id);
  if (targetPage) {
    targetPage.style.display = 'block';
    
    // Force CSS Reflow to trigger transition properly
    targetPage.offsetHeight;
    
    targetPage.classList.add('active');
    targetPage.style.opacity = '1';
    targetPage.style.transform = 'translateY(0)';
  }
  
  // Highlight Active Link in Navbar (Dynamic matching by data-page attribute)
  const navLinks = document.querySelectorAll('.nav a');
  navLinks.forEach(link => {
    link.classList.remove('active');
    if (link.getAttribute('data-page') === id) {
      link.classList.add('active');
    }
  });
  
  const mobileNavLinks = document.querySelectorAll('.mobile-bottom-nav a');
  mobileNavLinks.forEach(link => {
    link.classList.remove('active');
    if (link.getAttribute('data-page') === id) {
      link.classList.add('active');
    }
  });

  if (id === 'composer') {
    initComposerPage();
  }
  
  if (id === 'favorit') {
    renderBookmarks();
  }
  if (id === 'cari') {
    const qSearch = document.getElementById('q-search');
    if (qSearch && !qSearch.value.trim()) {
      renderSearchHistory();
    }
  }
  if (id === 'jelajah') {
    if (!keepState) {
      selectedBookName = null;
      bookSearchQuery = "";
    }
    renderJelajah();
  }
  
  activePage = id;
  try {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  } catch (err) {
    try {
      window.scrollTo(0, 0);
    } catch (ignore) {}
  }
}

// ==========================================================================
// SEARCH FILTERS MANAGEMENT
// ==========================================================================
function setFilter(el, val) {
  activeFilter = val;
  document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  
  // Refilter active search if on the search page
  const searchVal = document.getElementById('q-search').value.trim();
  if (searchVal) {
    runSearch(searchVal);
  }
}

// ==========================================================================
// SEARCH LOGIC & SHIMMER LOADING EFFECT
// ==========================================================================
function quickSearch(q, id = null) {
  const qHome = document.getElementById('q-home');
  const qSearch = document.getElementById('q-search');
  if (qHome) qHome.value = q;
  if (qSearch) qSearch.value = q;
  currentSearchQuery = q;
  
  if (id) {
    openHadithFromJelajah(id);
  } else {
    doSearch();
  }
}

// Status Normalizer for robust mapping of variants (e.g. hasan sahih, dhaif jiddan)
function normalizeStatus(status) {
  if (!status) return 'maudu';
  const norm = status.toLowerCase().trim();
  if (norm.includes('hasan') && (norm.includes('sahih') || norm.includes('shahih') || norm.includes('sahiih') || norm.includes('shohih'))) {
    return 'hasan_sahih';
  }
  if (norm.includes('sahih') || norm.includes('shahih') || norm.includes('sahiih') || norm.includes('shohih') || norm.includes('diterima') || norm.includes('maqbul')) {
    return 'sahih';
  }
  if (norm.includes('hasan')) {
    return 'hasan';
  }
  if (norm.includes('dhaif') || norm.includes('daif') || norm.includes('lemah') || norm.includes('jiddan')) {
    return 'dhaif';
  }
  return 'maudu';
}

// Map the readable status keys to their exact ALA-LC transliterations
function getBadgeTranslitLabel(status) {
  const norm = normalizeStatus(status);
  if (norm === 'hasan_sahih') return 'Ḥasan Ṣaḥīḥ';
  if (norm === 'sahih') return 'Ṣaḥīḥ';
  if (norm === 'hasan') return 'Ḥasan';
  if (norm === 'dhaif') return 'Ḍa‘īf';
  return 'Mawḍū‘';
}

function getCredLabel(status) {
  if (!status || typeof status !== 'string') return '';
  const norm = status.toLowerCase().trim();
  if (norm === 'ma\'shum' || norm === 'mashum') return 'Ma‘ṣūm';
  if (norm === 'sahabat') return 'Ṣaḥābah';
  if (norm === 'tsiqah') return 'Thiqah';
  if (norm === 'shaduq') return 'Ṣadūq';
  if (norm === 'dhaif') return 'Ḍa‘īf';
  if (norm === 'imam') return 'Imām';
  return status.charAt(0).toUpperCase() + status.slice(1);
}

function doSearch() {
  const q = document.getElementById('q-home').value.trim();
  document.getElementById('q-search').value = q;
  showPage('cari');
  runSearch(q);
}

function doSearchPage() {
  const q = document.getElementById('q-search').value.trim();
  runSearch(q);
}

function runSearch(q) {
  const container = document.getElementById('results-container');
  const loadingView = document.getElementById('loading-view');
  
  if (!q) {
    pendingSearchQuery = null;
    if (loadingView) loadingView.style.display = 'none';
    container.style.display = 'block';
    renderSearchHistory();
    return;
  }

  saveSearchQuery(q);

  if (!isDatabaseLoaded) {
    pendingSearchQuery = q;
    // Hide regular shimmer and show custom loading inside container
    loadingView.style.display = 'none';
    container.style.display = 'block';
    container.innerHTML = `
      <div class="empty" style="padding: 40px 20px;">
        <div style="width: 50px; height: 50px; border: 3px solid rgba(0,0,0,0.1); border-top-color: var(--accent-gold, #b8860b); border-radius: 50%; animation: db-spin 1s linear infinite; margin: 0 auto 20px;"></div>
        <h3>Memuat Database Hadis...</h3>
        <p style="max-width: 380px; margin: 8px auto 0; color: var(--apple-grey);">
          Mohon tunggu sejenak. Database sedang diunduh/dimuat untuk pencarian luring yang super cepat. Pencarian Anda akan otomatis berjalan setelah siap.
        </p>
      </div>`;
    return;
  }

  // Display Premium Shimmer Screen & Hide Results
  container.style.display = 'none';
  loadingView.style.display = 'block';

  // Simulate High Performance API Response Delay
  setTimeout(() => {
    try {
      const normQ = normalizeArabic(q);
      const normIdQ = normalizeIndonesian(q);
      
      const hasArabic = /[\u0600-\u06FF]/.test(q);
      const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(q);
      
      currentSearchResults = HADIS_DB.filter(h => {
        let matchQ = !q;
        if (q) {
          if (hasArabic && h._normArabic && h._normArabic.includes(normQ)) {
            matchQ = true;
          }
          if (!matchQ && hasIndonesian) {
            if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) {
              matchQ = true;
            } else if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) {
              matchQ = true;
            } else if (h._normSources && h._normSources.some(s => s.includes(normIdQ))) {
              matchQ = true;
            }
          }
        }
          
        let matchF = activeFilter === 'all';
        if (!matchF) {
          const normStatus = normalizeStatus(h.status);
          if (activeFilter === 'sahih') {
            matchF = (normStatus === 'sahih' || normStatus === 'hasan_sahih');
          } else if (activeFilter === 'hasan') {
            matchF = (normStatus === 'hasan' || normStatus === 'hasan_sahih');
          } else if (activeFilter === 'dhaif') {
            matchF = (normStatus === 'dhaif');
          } else if (activeFilter === 'maudu') {
            matchF = (normStatus === 'maudu');
          }
        }
        return matchQ && matchF;
      });
      
      currentSearchPage = 1;
      currentSearchQuery = q;
      resultsNavigationStack = [];
      pushToNavigationStack({
        type: 'list',
        query: q,
        results: currentSearchResults,
        page: 1
      });
      renderResults(container);
    } catch (err) {
      console.error("Kesalahan pencarian:", err);
      container.innerHTML = `
        <div class="empty">
          <div class="empty-icon">⚠️</div>
          <h3>Terjadi Kesalahan</h3>
          <p>Gagal memproses pencarian: ${err.message}</p>
        </div>`;
    } finally {
      // Hide Shimmer & Reveal Beautiful Rendered Cards
      loadingView.style.display = 'none';
      container.style.display = 'block';
    }
  }, 250);
}

function openHadithFromDorar(bookName, number, skipPush = false) {
  if (!skipPush) {
    pushToNavigationStack({ type: 'dorar', bookName: bookName, number: number });
  }
  showPage('cari');
  const container = document.getElementById('results-container');
  
  let backBtnHtml = "";
  if (resultsNavigationStack.length > 1) {
    backBtnHtml = `
      <div style="margin-bottom: 1.5rem; display: flex;">
        <button class="back-btn" onclick="popNavigationStack()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali
        </button>
      </div>
    `;
  }

  container.innerHTML = backBtnHtml + `
    <div class="api-notice">✦ Saung Hadis — Mengambil data dari Dorar.net (Online)...</div>
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding: 6rem 2rem; gap: 1.5rem;">
      <div class="spinner" style="width: 36px; height: 36px; border: 3px solid rgba(184, 134, 11, 0.15); border-top-color: var(--accent-gold); border-radius: 50%; animation: db-loading-spin 1s infinite linear;"></div>
      <div style="font-size: 14px; color: var(--apple-grey); font-weight: 500;">Mencari di Dorar.net: ${bookName} No. ${number}...</div>
    </div>
  `;
  
  if (!document.getElementById('spinner-style-elem')) {
    const style = document.createElement('style');
    style.id = 'spinner-style-elem';
    style.innerHTML = '@keyframes db-loading-spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }';
    document.head.appendChild(style);
  }

  const searchQuery = `${bookName} ${number}`;
  
  fetch('/api/dorar?value=' + encodeURIComponent(searchQuery))
    .then(res => {
      if (!res.ok) throw new Error("Gagal terhubung ke server Dorar.net.");
      return res.json();
    })
    .then(json => {
      if (json.error) throw new Error(json.error);
      const list = json.data || [];
      if (list.length === 0) {
        throw new Error("Hadis tidak ditemukan di Dorar.net.");
      }
      
      const bestMatch = list.find(item => item.numberOrPage.includes(number)) || list[0];
      
      let status = 'sahih';
      const grade = bestMatch.grade || '';
      if (grade.includes('ضعيف') || grade.includes('منكر') || grade.includes('متروك') || grade.includes('موضوع') || grade.includes('باطل') || grade.includes('لا يصح') || grade.includes('كذب')) {
        status = 'dhaif';
      } else if (grade.includes('حسن') || grade.includes('جيد')) {
        status = 'hasan';
      }
      
      const dynamicHadith = {
        id: 'dyn_dorar_' + encodeURIComponent(bookName) + '_' + number,
        arabic: bestMatch.hadith,
        terjemah: `Diunduh dari Dorar.net. Kitab: ${bestMatch.book} (No/Hlm: ${bestMatch.numberOrPage}) | Perawi Awal: ${bestMatch.rawi} | Penilai: ${bestMatch.mohdith} | Kesimpulan Hukum: ${bestMatch.grade}`,
        status: status,
        rawi_awal: bestMatch.rawi,
        sources: [`${bestMatch.book} No. ${bestMatch.numberOrPage}`],
        sanad: [
          { name_ar: "الرسول محمد ﷺ", name_translit: "al-Rasūl Muḥammad ﷺ", role: "Muballigh Al-Wahyu", status: "ma'shum" },
          { name_ar: bestMatch.rawi, name_translit: bestMatch.rawi, role: "Sahabat (Rawi Awal)", status: "sahabat" },
          { name_ar: bestMatch.mohdith, name_translit: bestMatch.mohdith, role: "Muhaddith (Penilai)", status: "tsiqah" },
          { name_ar: bestMatch.book, name_translit: bestMatch.book, role: "Mukhrij (Sumber Kitab)", status: "imam" }
        ],
        hukum_detail: `Hadis ini diunduh secara dinamis dari Dorar.net. Takhrij detail menurut Kitab ${bestMatch.book} (Halaman/Nomor: ${bestMatch.numberOrPage}). Diperiksa oleh ${bestMatch.mohdith} dengan kesimpulan: ${bestMatch.grade}.`,
        ulama: [
          { n: bestMatch.mohdith, v: bestMatch.grade, s: status }
        ],
        mukhrij: [
          {
            n_ar: bestMatch.book,
            n_translit: bestMatch.book,
            b_ar: bestMatch.book,
            b_translit: bestMatch.book,
            b: bestMatch.book,
            no: bestMatch.numberOrPage
          }
        ]
      };
      
      DYNAMIC_HADITH_CACHE[dynamicHadith.id] = dynamicHadith;
      saveDynamicHadithToStorage(dynamicHadith);
      
      if (resultsNavigationStack.length > 0 && resultsNavigationStack[resultsNavigationStack.length - 1].type === 'dorar') {
        resultsNavigationStack[resultsNavigationStack.length - 1] = { type: 'detail', id: dynamicHadith.id };
      }
      openHadithFromJelajah(dynamicHadith.id, true);
    })
    .catch(err => {
      console.error(err);
      container.innerHTML = `
        <div class="api-notice">✦ Saung Hadis — Terjadi Kesalahan</div>
        <div class="empty">
          <div class="empty-icon">⚠️</div>
          <h3>Gagal Memuat Hadis Online</h3>
          <p>${err.message}<br>Pastikan koneksi internet aktif.</p>
          <button class="back-btn" style="margin-top:1.5rem;" onclick="popNavigationStack()">Kembali</button>
        </div>
      `;
    });
}

// ==========================================================================
// RESULT CARDS RENDERING (Dynamic HTML constructor)
// ==========================================================================
function renderResults(container) {
  if (!currentSearchResults.length) {
    container.innerHTML = `
      <div class="empty">
        <div class="empty-icon">📭</div>
        <h3>Tidak Ditemukan Hasil</h3>
        <p>Tidak ada hadis yang cocok dengan kata kunci "<span style="font-weight:600; color:var(--apple-dark);">${currentSearchQuery}</span>".<br>Coba hapus harakat, periksa ejaan Arab, atau ubah filter derajat hadis.</p>
      </div>`;
    return;
  }

  const notice = `<div class="api-notice">✦ Saung Hadis — Menampilkan visualisasi silsilah transmisi sanad dan derajat keotentikan hadis terkelola.</div>`;
  const header = `<div class="section-label">${currentSearchResults.length} Hadis Ditemukan untuk: "${currentSearchQuery}"</div>`;
  
  const endIdx = currentSearchPage * SEARCH_PAGE_SIZE;
  const paginatedData = currentSearchResults.slice(0, endIdx);
  const cards = paginatedData.map(h => buildCard(h, currentSearchQuery)).join('');
  
  let loadMoreBtn = "";
  if (endIdx < currentSearchResults.length) {
    loadMoreBtn = `
      <div style="display: flex; justify-content: center; margin-top: 2rem; margin-bottom: 2rem;">
        <button class="pg-btn" style="padding: 10px 24px; font-size: 14px;" onclick="loadMoreResults()">
          Muat Lebih Banyak (${currentSearchResults.length - endIdx} hadis lagi) ↓
        </button>
      </div>`;
  }
  
  container.innerHTML = notice + header + cards + loadMoreBtn;
  
  // Resolve CAMeL Lab Romanizations dynamically for page tags
  resolveTransliterationPlaceholders();
}

function loadMoreResults() {
  currentSearchPage++;
  const container = document.getElementById('results-container');
  if (resultsNavigationStack.length > 0 && resultsNavigationStack[resultsNavigationStack.length - 1].type === 'list') {
    resultsNavigationStack[resultsNavigationStack.length - 1].page = currentSearchPage;
  }
  renderResults(container);
}

function getBadgeClass(status) {
  const norm = normalizeStatus(status);
  if (norm === 'hasan_sahih') return 'b-hasan-sahih';
  if (norm === 'sahih') return 'b-sahih';
  if (norm === 'hasan') return 'b-hasan';
  if (norm === 'dhaif') return 'b-dhaif';
  return 'b-maudu';
}

function getBadgeLabel(status) {
  const norm = normalizeStatus(status);
  if (norm === 'hasan_sahih') return 'حسن صحيح Ḥasan Ṣaḥīḥ';
  if (norm === 'sahih') return 'صحيح Ṣaḥīḥ';
  if (norm === 'hasan') return 'حسن Ḥasan';
  if (norm === 'dhaif') return 'ضعيف Ḍa‘īf';
  return 'موضوع Mawḍū‘';
}

function getCredNodeClass(cred) {
  if (!cred || typeof cred !== 'string') return 'rc-imam';
  const norm = cred.toLowerCase();
  if (norm.includes('ma\'shum')) return 'rc-mashum';
  if (norm.includes('sahabat')) return 'rc-sahabat';
  if (norm.includes('tsiqah')) return 'rc-tsiqah';
  if (norm.includes('shaduq')) return 'rc-shaduq';
  if (norm.includes('dhaif')) return 'rc-dhaif';
  return 'rc-imam';
}

// ==========================================================================
// CARD BUILDER & VISUAL TREE GENERATOR
// ==========================================================================
function buildCard(h, q = "") {
  const srcBadges = h.sources.slice(0, 2).map(s => `<span class="badge b-src">${s}</span>`).join('');
  const bookmarked = isBookmarked(h.id);
  const bookmarkActive = bookmarked ? 'active' : '';
  const bookmarkLabel = bookmarked ? 'Hapus dari Daftar Kajian' : 'Simpan ke Daftar Kajian';

  // Penyorot Stabilo
  const highlightedArabic = q ? highlightArabic(h.arabic, q) : escapeHtml(h.arabic);
  
  const shortTransText = h.terjemah.substring(0, 130) + (h.terjemah.length > 130 ? '...' : '');
  const highlightedShortTerjemah = q ? highlightIndonesian(shortTransText, q) : escapeHtml(shortTransText);

  const hasDetails = !!(h.sanad && h.ulama && h.mukhrij);
  const detailHtml = hasDetails ? buildCardDetailContent(h, q) : `
    <div class="api-notice" style="margin: 1.5rem auto; text-align: center; color: var(--apple-grey);">
      <div class="db-loading-spinner" style="margin: 0 auto 12px; border: 3px solid rgba(184,134,11,0.1); border-top: 3px solid var(--accent-gold); width: 24px; height: 24px; border-radius: 50%; animation: db-spin 0.8s linear infinite;"></div>
      Memuat silsilah sanad & takhrij detail...
    </div>
  `;

  return `
    <div class="result-card" data-id="${h.id}">
      <div class="card-header" onclick="toggleCard(this)">
        <div class="card-body">
          <div class="card-meta">
            <span class="badge ${getBadgeClass(h.status)}">${getBadgeTranslitLabel(h.status)}</span>
            ${srcBadges}
          </div>
          <div class="hadis-text arabic">${highlightedArabic}</div>
          <div class="hadis-trans">"${highlightedShortTerjemah}"</div>
        </div>
        <div class="card-actions" style="display: flex; flex-direction: column; align-items: center; gap: 12px; align-self: stretch; justify-content: space-between; padding-top: 4px;">
          <button class="bookmark-btn ${bookmarkActive}" data-id="${h.id}" onclick="toggleBookmark('${h.id}', event)" title="${bookmarkLabel}" aria-label="${bookmarkLabel}">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
            </svg>
          </button>
          <button class="bookmark-btn" onclick="copyHadithText('${h.id}', event)" title="Salin Matan & Terjemah" aria-label="Salin Matan & Terjemah">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
            </svg>
          </button>
          <svg class="card-toggle" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg>
        </div>
      </div>
      
      <div class="card-detail" style="display: none;" data-loaded="${hasDetails}">
        ${detailHtml}
      </div>
    </div>
  `;
}

function buildCardDetailContent(h, q = "") {
  const bookmarked = isBookmarked(h.id);
  
  // Penyorot Stabilo
  const highlightedArabic = q ? highlightArabic(h.arabic, q) : escapeHtml(h.arabic);
  const highlightedTerjemah = q ? highlightIndonesian(h.terjemah, q) : escapeHtml(h.terjemah);

  // Notes HTML (Only if bookmarked)
  let notesHtml = "";
  if (bookmarked) {
    const currentNote = getNote(h.id);
    notesHtml = `
      <div class="notes-section" style="margin-top: 2rem; padding-top: 1.5rem; border-top: 1px dashed var(--apple-border);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div class="trans-label" style="margin-bottom: 0; color: var(--accent-gold); font-weight: 700;">✍️ Catatan Kajian Pribadi</div>
          <span id="save-status-${h.id}" style="font-size: 11px; color: var(--apple-grey); opacity: 0; transition: opacity 0.3s ease; font-weight: 600;"></span>
        </div>
        <textarea class="notes-textarea" placeholder="Tulis refleksi, catatan pelajaran, atau target hafalan untuk hadis ini..." oninput="saveNote('${h.id}', this.value)">${escapeHtml(currentNote)}</textarea>
      </div>
    `;
  }

  // ULAMA VERDICTS
  const classicalUlama = h.ulama.filter(u => !u.n.toLowerCase().includes('minasa'));
  const ulamaHtml = classicalUlama.map(u => `
    <div class="ulama-item">
      <span class="ulama-name">${u.n}</span>
      <span class="badge ${getBadgeClass(u.s)}">${getBadgeTranslitLabel(u.s)}</span>
    </div>
  `).join('');
  
  // Extract Al-Minasa verdict
  const minasaVerdictObj = h.ulama.find(u => u.n.toLowerCase().includes('minasa'));
  const minasaVerdict = minasaVerdictObj ? minasaVerdictObj.v : getBadgeTranslitLabel(h.status);
  const minasaStatus = minasaVerdictObj ? minasaVerdictObj.s : h.status;
  
  // BOOK COMPILERS / MUKHRIJ (utilizing perfect direct transliterations)
  const mukHtml = h.mukhrij.map((m) => {
    let kitabAr = "";
    let babAr = "";
    if (m.b_ar) {
      const partsAr = m.b_ar.split(" - ");
      if (partsAr.length >= 2) {
        kitabAr = partsAr[0].trim();
        babAr = partsAr[1].trim();
      } else {
        kitabAr = m.b_ar.trim();
      }
    }
    
    let kitabFallback = "";
    let babFallback = "";
    if (m.b_translit) {
      const partsTr = m.b_translit.split(" - ");
      if (partsTr.length >= 2) {
        kitabFallback = partsTr[0].trim();
        babFallback = partsTr[1].trim();
      } else {
        kitabFallback = m.b_translit.trim();
      }
    }
    
    if (kitabFallback) {
      kitabFallback = kitabFallback.replace(/\s*\([^)]*\)/g, "").trim();
    }
    if (babFallback) {
      babFallback = babFallback.replace(/\s*\([^)]*\)/g, "").trim();
    }
    
    if (kitabFallback.toLowerCase() === "kitab aam" || kitabAr === "كتاب عام") {
      kitabAr = "كتاب عام";
      kitabFallback = "Kitab Aam";
    }
    
    const bookName = getIndoBookName(m.n_translit, m.n_ar);
    const matchedHadith = findHadithByMukhrij(m);
    
    const bKey = classifyMukhrijBook(m.n_translit);
    const apiBookId = bKey ? GADING_BOOK_MAP[bKey] : null;
    
    if (matchedHadith) {
      return `
        <div class="mukhrij-item clickable-takhrij" onclick="event.stopPropagation(); openHadithFromJelajah('${matchedHadith.id}')" style="padding: 10px 14px; margin-bottom: 6px; border-radius: 8px; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(184, 134, 11, 0.15); font-size: 13.5px; line-height: 1.5; color: var(--text-muted); cursor: pointer; transition: all 0.2s ease;">
          <span style="color: var(--accent-gold); margin-right: 8px;">•</span>
          <span>
            <strong>${bookName}</strong>, bab <span class="translit-placeholder" data-arabic="${babAr || kitabAr}" data-fallback="${babFallback || kitabFallback}">${babFallback || kitabFallback}</span>, no. ${m.no} <span style="font-size: 11px; color: var(--accent-gold); margin-left: 6px; font-weight: 600;">(Lihat Hadis ➔)</span>
          </span>
        </div>
      `;
    } else if (apiBookId) {
      return `
        <div class="mukhrij-item clickable-takhrij" onclick="event.stopPropagation(); openHadithDynamic('${apiBookId}', '${m.no}', '${bookName}')" style="padding: 10px 14px; margin-bottom: 6px; border-radius: 8px; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(184, 134, 11, 0.15); font-size: 13.5px; line-height: 1.5; color: var(--text-muted); cursor: pointer; transition: all 0.2s ease;">
          <span style="color: var(--accent-gold); margin-right: 8px;">•</span>
          <span>
            <strong>${bookName}</strong>, bab <span class="translit-placeholder" data-arabic="${babAr || kitabAr}" data-fallback="${babFallback || kitabFallback}">${babFallback || kitabFallback}</span>, no. ${m.no} <span style="font-size: 11px; color: var(--accent-gold); margin-left: 6px; font-weight: 600;">(Lihat Online ➔)</span>
          </span>
        </div>
      `;
    } else {
      return `
        <div class="mukhrij-item clickable-takhrij" onclick="event.stopPropagation(); openHadithFromDorar('${m.n_ar || bookName}', '${m.no}')" style="padding: 10px 14px; margin-bottom: 6px; border-radius: 8px; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(184, 134, 11, 0.15); font-size: 13.5px; line-height: 1.5; color: var(--text-muted); cursor: pointer; transition: all 0.2s ease;">
          <span style="color: var(--accent-gold); margin-right: 8px;">•</span>
          <span>
            <strong>${bookName}</strong>, bab <span class="translit-placeholder" data-arabic="${babAr || kitabAr}" data-fallback="${babFallback || kitabFallback}">${babFallback || kitabFallback}</span>, no. ${m.no} <span style="font-size: 11px; color: var(--accent-gold); margin-left: 6px; font-weight: 600;">(Lihat Online ➔)</span>
          </span>
        </div>
      `;
    }
  }).join('');

  // GENERATE INTERACTIVE SANAD TREE DIAGRAM (Node & Connector Loop)
  let sanadTreeHtml = '<div class="sanad-container"><div class="direction-label">Alur Transmisi Hadis (Muballigh ke Mushannif) <span style="font-size:9px; text-transform:none; color:var(--accent-gold); display:block; margin-top:2px;">(Klik perawi untuk detail & pencarian)</span></div>';
  
  for (let i = 0; i < h.sanad.length; i++) {
    const r = h.sanad[i];
    const cleanNameTr = (r.name_translit || "").replace(/'/g, "\\'");
    const cleanNameAr = (r.name_ar || "").replace(/'/g, "\\'");
    const cleanRole = (r.role || "").replace(/'/g, "\\'");
    const cleanStatus = (r.status || "").replace(/'/g, "\\'");

    // Add rawi node with dynamic CAMeL Lab placeholders and click handler
    sanadTreeHtml += `
      <div class="rawi-node ${getCredNodeClass(r.status)}-border" onclick="event.stopPropagation(); showRawiDetail('${cleanNameTr}', '${cleanNameAr}', '${cleanRole}', '${cleanStatus}')" style="cursor: pointer;">
        <div class="rawi-details">
          <div class="rawi-title-id" style="display: flex; align-items: center; gap: 6px;">
            <span class="translit-placeholder" data-arabic="${r.name_ar}" data-fallback="${r.name_translit}">${r.name_translit}</span>
            <svg class="rawi-info-icon" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="opacity: 0.5; transition: opacity 0.2s;"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>
          </div>
          <div class="rawi-role">${r.role}</div>
        </div>
        <div class="rawi-meta-ar">
          <div class="rawi-title-ar arabic">${r.name_ar}</div>
          <div class="rawi-cred ${getCredNodeClass(r.status)}">${getCredLabel(r.status)}</div>
        </div>
      </div>
    `;
    
    // Add animated connector line if not the last narrator
    if (i < h.sanad.length - 1) {
      sanadTreeHtml += `
        <div class="tree-connector">
          <svg width="24" height="32" viewBox="0 0 24 32">
            <line x1="12" y1="0" x2="12" y2="32" class="flow-line" />
            <polygon points="12,32 8,24 16,24" class="flow-arrow" />
          </svg>
        </div>
      `;
    }
  }
  
  sanadTreeHtml += `</div>
    <div class="sanad-info-grid">
      <div class="sanad-info-cell">
        <div class="sanad-info-label">Rantai Kedalaman</div>
        <div class="sanad-info-val">${h.sanad.length} Tingkat Periwayatan</div>
      </div>
      <div class="sanad-info-cell">
        <div class="sanad-info-label">Sumber Pertama (Sahabat)</div>
        <div class="sanad-info-val">${h.rawi_awal}</div>
      </div>
      <div class="sanad-info-cell">
        <div class="sanad-info-label">Mushannif Akhir</div>
        <div class="sanad-info-val">${h.sanad[h.sanad.length - 1].name_translit}</div>
      </div>
    </div>
  `;

  return `
    <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 2rem; flex-wrap: wrap;">
      <div class="tab-row" style="margin-bottom: 0;">
        <button class="tab-btn active" onclick="switchTab('matan', this)">Matan <span class="hide-mobile">& Terjemah</span></button>
        <button class="tab-btn" onclick="switchTab('sanad', this)"><span class="hide-mobile">Silsilah </span>Sanad</button>
        <button class="tab-btn" onclick="switchTab('hukum', this)"><span class="hide-mobile">Status </span>Hukum</button>
        <button class="tab-btn" onclick="switchTab('syarah', this)">Syarah <span class="hide-mobile">Hadis</span></button>
        <button class="tab-btn" onclick="switchTab('mukhrij', this)"><span class="hide-mobile">Katalog </span>Mukhrij</button>
      </div>
      <button class="export-btn" onclick="copyTakhrijReport('${h.id}')" title="Salin Laporan Takhrij Lengkap">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 6px;">
          <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
        </svg>
        Salin Laporan Takhrij
      </button>
    </div>

    <div class="tab-panel active tab-panel-matan" style="position: relative;">
      <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;">
        <div class="matan-block arabic" style="flex: 1; margin-top: 0; padding-right: 8px;">${highlightedArabic}</div>
        <button class="tts-btn" onclick="toggleSpeech('${h.id}')" title="Dengarkan Lafaz Arab (Text-to-Speech)">
          <span class="tts-icon">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
              <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
            </svg>
          </span>
        </button>
      </div>
      <div class="trans-block">
        <div class="trans-label">Terjemahan Resmi Indonesia</div>
        ${highlightedTerjemah}
      </div>
    </div>

    <div class="tab-panel tab-panel-sanad">
      ${sanadTreeHtml}
    </div>

    <div class="tab-panel tab-panel-hukum">
      <div class="hukum-top" style="display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 1.25rem;">
        <div style="display: flex; flex-direction: column; gap: 4px;">
          <span class="section-label" style="margin-bottom: 0;">Status Hukum (alminasa.ai)</span>
          <div style="font-size: 12px; color: var(--apple-grey); font-weight: 500;">Diverifikasi oleh Platform Al-Minasa Al-Hadithiyyah</div>
        </div>
        <span class="badge ${getBadgeClass(minasaStatus)}" style="font-size: 13px; padding: 6px 16px;">${minasaVerdict}</span>
      </div>
      <div class="hukum-desc" style="margin-top: 1rem;">${h.hukum_detail}</div>
      
      <!-- Penilaian Lintas Kritikus Hadis dari Dorar.net -->
      <div class="section-label" style="margin-top: 2rem;">Penilaian Lintas Kritikus Hadis (Dorar.net)</div>
      <div id="dorar-evals-${h.id}" style="padding: 1rem 1.25rem; border-radius: 8px; background: rgba(0, 0, 0, 0.02); border: 1px solid var(--apple-border); font-size: 13px; line-height: 1.5; color: var(--apple-dark);">
        <div style="display: flex; align-items: center; gap: 8px; justify-content: center; color: var(--apple-grey); font-size: 12px;">
          <div class="db-loading-spinner" style="border: 2px solid rgba(184,134,11,0.1); border-top: 2px solid var(--accent-gold); width: 14px; height: 14px; border-radius: 50%; animation: db-spin 0.8s linear infinite;"></div>
          <span>Menghubungkan ke Dorar.net...</span>
        </div>
      </div>
      
      ${ulamaHtml ? `
        <div class="section-label" style="margin-top: 2rem;">Penilaian Kritikus Ulama Klasik</div>
        <div class="ulama-list">${ulamaHtml}</div>
      ` : ''}
    </div>

    <div class="tab-panel tab-panel-syarah">
      <div class="section-label" style="margin-bottom: 1.25rem;">Penjelasan Detail & Syarah Hadis</div>
      <div class="syarah-container">
        <!-- HadeethEnc Syarah Card -->
        <div class="syarah-source-card syarah-card-hadeethenc">
          <div class="syarah-source-header">
            <div class="syarah-source-header-left">
              <div class="syarah-source-icon">📖</div>
              <span class="syarah-source-label">HadeethEnc</span>
            </div>
            <span class="syarah-source-badge">Bahasa Indonesia</span>
          </div>
          <div class="syarah-source-body" id="syarah-hadeethenc-${h.id}">
            <div class="syarah-loading">
              <div class="syarah-loading-spinner"></div>
              <span>Menghubungkan ke HadeethEnc.com...</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="tab-panel tab-panel-mukhrij">
      <div class="section-label" style="margin-bottom: 1rem;">
        <span>Takhrij Lintas Kitab</span>
      </div>
      <div class="mukhrij-list">${mukHtml}</div>
    </div>
    
    ${notesHtml}
  `;
}

// ==========================================================================
// CARD DETAIL ACCORDION
// ==========================================================================
async function toggleCard(headerEl) {
  const card = headerEl.closest('.result-card');
  const det = card.querySelector('.card-detail');
  const tog = headerEl.querySelector('.card-toggle');
  const isOpen = det.classList.contains('open');
  
  if (isOpen) {
    det.classList.remove('open');
    tog.classList.remove('open');
    det.style.display = 'none';
  } else {
    det.classList.add('open');
    tog.classList.add('open');
    det.style.display = 'block';
    
    // Load details dynamically if not already loaded
    if (det.getAttribute('data-loaded') === 'false') {
      const id = card.getAttribute('data-id');
      const h = findHadith(id);
      if (h) {
        try {
          await ensureHadithDetails(h);
          
          // Update the card header preview texts with the full texts
          const q = typeof currentSearchQuery !== 'undefined' ? currentSearchQuery : "";
          const headerArEl = card.querySelector('.hadis-text.arabic');
          const headerTrEl = card.querySelector('.hadis-trans');
          if (headerArEl && h.arabic) {
            headerArEl.innerHTML = q ? highlightArabic(h.arabic, q) : escapeHtml(h.arabic);
          }
          if (headerTrEl && h.terjemah) {
            const shortText = h.terjemah.substring(0, 130) + (h.terjemah.length > 130 ? '...' : '');
            headerTrEl.innerHTML = `"${q ? highlightIndonesian(shortText, q) : escapeHtml(shortText)}"`;
          }
          
          const content = buildCardDetailContent(h, q);
          det.innerHTML = content;
          det.setAttribute('data-loaded', 'true');
          // Resolve transliterations inside the newly rendered tabs
          resolveTransliterationPlaceholders();
          loadExtraHadithInfo(h);
        } catch (err) {
          det.innerHTML = `
            <div class="api-notice" style="margin: 1.5rem auto; text-align: center; color: #dc3545;">
              ⚠️ Gagal memuat detail: ${err.message}. Ketuk untuk coba lagi.
            </div>
          `;
          det.setAttribute('data-loaded', 'false');
        }
      }
    } else {
      const id = card.getAttribute('data-id');
      const h = findHadith(id);
      if (h) {
        loadExtraHadithInfo(h);
      }
    }
  }
}

// ==========================================================================
// TABS SWITCHING
// ==========================================================================
function switchTab(tab, btn) {
  const detail = btn.closest('.card-detail');
  detail.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  
  const target = detail.querySelector('.tab-panel-' + tab);
  if (target) target.classList.add('active');
  
  btn.closest('.tab-row').querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
}

// ==========================================================================
// POJOK ILMU ROTATION SYSTEM (Fade-out, swap content, fade-in)
// ==========================================================================
function displayTrivia(index) {
  const wrap = document.getElementById('trivia-content-wrap');
  if (!wrap) return;
  
  // Transition Fade-out
  wrap.style.opacity = '0';
  wrap.style.transform = 'translateY(4px)';
  
  setTimeout(() => {
    document.getElementById('trivia-text').textContent = TRIVIA_DB[index].text;
    document.getElementById('trivia-source').textContent = TRIVIA_DB[index].source;
    
    // Transition Fade-in
    wrap.style.opacity = '1';
    wrap.style.transform = 'translateY(0)';
  }, 250);
}

function shuffleTrivia() {
  resetTriviaTimer();
  
  let newIndex;
  do {
    newIndex = Math.floor(Math.random() * TRIVIA_DB.length);
  } while (newIndex === currentTriviaIndex && TRIVIA_DB.length > 1);
  
  currentTriviaIndex = newIndex;
  displayTrivia(currentTriviaIndex);
}

function startTriviaRotation() {
  resetTriviaTimer();
  triviaTimer = setInterval(() => {
    currentTriviaIndex = (currentTriviaIndex + 1) % TRIVIA_DB.length;
    displayTrivia(currentTriviaIndex);
  }, 12000); // Swap facts automatically every 12 seconds
}

function resetTriviaTimer() {
  if (triviaTimer) {
    clearInterval(triviaTimer);
  }
}

// ==========================================================================
// SEARCH DYNAMIC HIGHLIGHTER (Stabilo) & VIRTUAL ARABIC KEYBOARD HANDLERS
// ==========================================================================
function escapeHtml(str) {
  if (!str) return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function getArabicMapping(text) {
  const mapping = []; // normalized index -> original index
  const normalizedChars = [];
  const diacritics = /[\u064B-\u0652]/;
  
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (diacritics.test(char)) {
      continue;
    }
    
    let normChar = char;
    if (/[أإآ]/.test(char)) normChar = 'ا';
    else if (char === 'ى') normChar = 'ي';
    else if (char === 'ة') normChar = 'ه';
    
    mapping.push(i);
    normalizedChars.push(normChar.toLowerCase());
  }
  
  return {
    normalizedText: normalizedChars.join(''),
    mapping: mapping
  };
}

function highlightArabic(text, query) {
  if (!query) return escapeHtml(text);
  
  const normQuery = normalizeArabic(query);
  if (!normQuery) return escapeHtml(text);
  
  const { normalizedText, mapping } = getArabicMapping(text);
  
  let resultHtml = "";
  let lastIndex = 0;
  let searchStart = 0;
  const diacritics = /[\u064B-\u0652]/;
  
  while (true) {
    const index = normalizedText.indexOf(normQuery, searchStart);
    if (index === -1) break;
    
    const startOrig = mapping[index];
    let endOrig = mapping[index + normQuery.length - 1];
    
    while (endOrig + 1 < text.length && diacritics.test(text[endOrig + 1])) {
      endOrig++;
    }
    
    resultHtml += escapeHtml(text.substring(lastIndex, startOrig));
    resultHtml += `<mark class="highlight">${escapeHtml(text.substring(startOrig, endOrig + 1))}</mark>`;
    
    lastIndex = endOrig + 1;
    searchStart = index + normQuery.length;
  }
  
  resultHtml += escapeHtml(text.substring(lastIndex));
  return resultHtml;
}

function getIndonesianMapping(text) {
  const mapping = []; // normalized index -> original index
  const normalizedChars = [];
  
  const charMap = {
    'ṣ': 's', 'ḥ': 'h', 'ṭ': 't', 'ẓ': 'z', 'ḍ': 'd',
    'ā': 'a', 'ī': 'i', 'ū': 'u'
  };
  
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    const lowerChar = char.toLowerCase();
    
    if (lowerChar === '-' || lowerChar === "'" || lowerChar === '`' || lowerChar === '’' || lowerChar === '‘') {
      continue;
    }
    
    const mapped = charMap[lowerChar] || lowerChar;
    mapping.push(i);
    normalizedChars.push(mapped);
  }
  
  return {
    normalizedText: normalizedChars.join(''),
    mapping: mapping
  };
}

function highlightIndonesian(text, query) {
  if (!query) return escapeHtml(text);
  
  const normQuery = normalizeIndonesian(query);
  if (!normQuery) return escapeHtml(text);
  
  const { normalizedText, mapping } = getIndonesianMapping(text);
  
  let resultHtml = "";
  let lastIndex = 0;
  let searchStart = 0;
  
  while (true) {
    const index = normalizedText.indexOf(normQuery, searchStart);
    if (index === -1) break;
    
    const startOrig = mapping[index];
    const endOrig = mapping[index + normQuery.length - 1];
    
    resultHtml += escapeHtml(text.substring(lastIndex, startOrig));
    resultHtml += `<mark class="highlight">${escapeHtml(text.substring(startOrig, endOrig + 1))}</mark>`;
    
    lastIndex = endOrig + 1;
    searchStart = index + normQuery.length;
  }
  
  resultHtml += escapeHtml(text.substring(lastIndex));
  return resultHtml;
}

function toggleArabicKeyboard(inputId, event) {
  if (event) {
    event.preventDefault();
    event.stopPropagation();
  }
  
  const input = document.getElementById(inputId);
  if (!input) return;
  
  const searchBox = input.closest('.search-box');
  const trigger = searchBox.querySelector('.kb-trigger-btn');
  const existingKeyboard = searchBox.parentNode.querySelector('.arabic-keyboard-panel');
  
  if (existingKeyboard) {
    existingKeyboard.remove();
    trigger.classList.remove('active');
    return;
  }
  
  // Close all other virtual keyboards on screen
  document.querySelectorAll('.arabic-keyboard-panel').forEach(kb => kb.remove());
  document.querySelectorAll('.kb-trigger-btn').forEach(btn => btn.classList.remove('active'));
  
  const kbPanel = document.createElement('div');
  kbPanel.className = 'arabic-keyboard-panel';
  
  const rows = [
    ['ض', 'ص', 'ث', 'ق', 'ف', 'غ', 'ع', 'ه', 'خ', 'ح', 'ج', 'د'],
    ['ش', 'س', 'ي', 'ب', 'ل', 'ا', 'ت', 'ن', 'م', 'ك', 'ط', 'ذ'],
    ['ئ', 'ء', 'ؤ', 'ر', 'لا', 'ى', 'ة', 'و', 'ز', 'ظ'],
    ['َ', 'ُ', 'ِ', 'ْ', 'ّ', 'ً', 'ٌ', 'ٍ', 'أ', 'إ', 'آ'],
    ['Space', 'Backspace', 'Clear', 'Close']
  ];
  
  let html = '';
  rows.forEach(row => {
    html += `<div class="kb-row">`;
    row.forEach(key => {
      let keyClass = 'kb-key';
      let keyText = key;
      
      const isMobile = window.innerWidth <= 576;
      if (key === 'Space') { keyClass += ' kb-key-space'; keyText = isMobile ? 'Spasi' : 'Space ⎵'; }
      else if (key === 'Backspace') { keyClass += ' kb-key-backspace'; keyText = '⌫'; }
      else if (key === 'Clear') { keyClass += ' kb-key-clear'; keyText = isMobile ? 'Batal' : 'Clear'; }
      else if (key === 'Close') { keyClass += ' kb-key-close'; keyText = isMobile ? '✕' : 'Tutup ✕'; }
      else if (['َ', 'ُ', 'ِ', 'ْ', 'ّ', 'ً', 'ٌ', 'ٍ'].includes(key)) { keyClass += ' kb-key-harakat arabic'; }
      else { keyClass += ' arabic'; }
      
      html += `<button class="${keyClass}" data-key="${key}">${keyText}</button>`;
    });
    html += `</div>`;
  });
  
  kbPanel.innerHTML = html;
  
  // Insert below searchBox
  searchBox.parentNode.insertBefore(kbPanel, searchBox.nextSibling);
  trigger.classList.add('active');
  
  // Prevent focus loss when clicking keyboard keys
  kbPanel.querySelectorAll('.kb-key').forEach(btn => {
    btn.addEventListener('mousedown', (e) => {
      e.preventDefault(); // prevents input focus loss
    });
    
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      
      const key = btn.getAttribute('data-key');
      const start = input.selectionStart;
      const end = input.selectionEnd;
      const val = input.value;
      
      if (key === 'Close') {
        kbPanel.remove();
        trigger.classList.remove('active');
        input.focus();
      } else if (key === 'Clear') {
        input.value = '';
        input.focus();
        triggerInputEvent(input);
      } else if (key === 'Backspace') {
        if (start > 0 || end > start) {
          if (start === end) {
            input.value = val.substring(0, start - 1) + val.substring(end);
            input.selectionStart = input.selectionEnd = start - 1;
          } else {
            input.value = val.substring(0, start) + val.substring(end);
            input.selectionStart = input.selectionEnd = start;
          }
        }
        input.focus();
        triggerInputEvent(input);
      } else if (key === 'Space') {
        input.value = val.substring(0, start) + ' ' + val.substring(end);
        input.selectionStart = input.selectionEnd = start + 1;
        input.focus();
        triggerInputEvent(input);
      } else {
        input.value = val.substring(0, start) + key + val.substring(end);
        input.selectionStart = input.selectionEnd = start + key.length;
        input.focus();
        triggerInputEvent(input);
      }
    });
  });
}

function triggerInputEvent(input) {
  const event = new Event('input', { bubbles: true });
  input.dispatchEvent(event);
}

// ==========================================================================
// RESEARCH & BOOKMARKS UTILITY HANDLERS (Local Storage, Toasts & Copy Export)
// ==========================================================================
function getBookmarks() {
  const stored = safeGetLocalStorage('saung_hadis_bookmarks');
  return stored ? JSON.parse(stored) : [];
}

function saveBookmarks(arr) {
  safeSetLocalStorage('saung_hadis_bookmarks', JSON.stringify(arr));
}

function isBookmarked(id) {
  return getBookmarks().includes(id);
}

// ==========================================================================
// STUDY NOTES HANDLERS (Local Storage for Bookmarked Hadiths)
// ==========================================================================
function getNotesObj() {
  const stored = safeGetLocalStorage('saung_hadis_notes');
  return stored ? JSON.parse(stored) : {};
}

function saveNotesObj(obj) {
  safeSetLocalStorage('saung_hadis_notes', JSON.stringify(obj));
}

function getNote(id) {
  return getNotesObj()[id] || "";
}

function saveNote(id, text) {
  const notes = getNotesObj();
  if (!text || !text.trim()) {
    delete notes[id];
  } else {
    notes[id] = text;
  }
  saveNotesObj(notes);
  
  // Show a small save confirmation status in card UI
  const statusLabel = document.getElementById(`save-status-${id}`);
  if (statusLabel) {
    statusLabel.textContent = "Catatan disimpan ✓";
    statusLabel.style.opacity = "1";
    
    // Clear previous timeout if any
    if (statusLabel.saveTimeout) clearTimeout(statusLabel.saveTimeout);
    
    statusLabel.saveTimeout = setTimeout(() => {
      statusLabel.style.opacity = "0";
    }, 2000);
  }
}

function toggleBookmark(id, event) {
  if (event) {
    event.stopPropagation(); // Prevent card accordion from toggling
  }
  
  const strId = id.toString();
  let bookmarks = getBookmarks();
  let added = false;
  
  const stringBookmarks = bookmarks.map(b => b.toString());
  const idx = stringBookmarks.indexOf(strId);
  
  if (idx !== -1) {
    bookmarks.splice(idx, 1);
    added = false;
    // Remove note associated with it to keep localStorage clean
    saveNote(strId, "");
  } else {
    const originalId = isNaN(id) || typeof id === 'string' && id.startsWith('dyn_') ? id : parseInt(id);
    bookmarks.push(originalId);
    added = true;
  }
  
  saveBookmarks(bookmarks);
  
  // Update all instances of bookmark button for this hadith ID in DOM
  const btnSelector = `.bookmark-btn[data-id="${strId}"]`;
  document.querySelectorAll(btnSelector).forEach(btn => {
    if (added) {
      btn.classList.add('active');
      btn.setAttribute('title', 'Hapus dari Daftar Kajian');
      btn.setAttribute('aria-label', 'Hapus dari Daftar Kajian');
    } else {
      btn.classList.remove('active');
      btn.setAttribute('title', 'Simpan ke Daftar Kajian');
      btn.setAttribute('aria-label', 'Simpan ke Daftar Kajian');
    }
  });

  // Dynamically insert or remove personal study notes textarea in card detail panel
  const cards = document.querySelectorAll(`.result-card[data-id="${strId}"]`);
  cards.forEach(card => {
    const detail = card.querySelector('.card-detail');
    if (detail) {
      let notesArea = detail.querySelector('.notes-section');
      if (added) {
        if (!notesArea) {
          const div = document.createElement('div');
          div.className = 'notes-section';
          div.style.cssText = 'margin-top: 2rem; padding-top: 1.5rem; border-top: 1px dashed var(--apple-border);';
          div.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <div class="trans-label" style="margin-bottom: 0; color: var(--accent-gold); font-weight: 700;">✍️ Catatan Kajian Pribadi</div>
              <span id="save-status-${strId}" style="font-size: 11px; color: var(--apple-grey); opacity: 0; transition: opacity 0.3s ease; font-weight: 600;"></span>
            </div>
            <textarea class="notes-textarea" placeholder="Tulis refleksi, catatan pelajaran, atau target hafalan untuk hadis ini..." oninput="saveNote('${strId}', this.value)">${escapeHtml(getNote(strId))}</textarea>
          `;
          detail.appendChild(div);
        }
      } else {
        if (notesArea) notesArea.remove();
      }
    }
  });
  
  // Show toast notification with small snippet
  const hadis = findHadith(id);
  if (hadis) {
    const statusLabel = getBadgeTranslitLabel(hadis.status);
    const snippet = hadis.arabic.substring(0, 25) + '...';
    if (added) {
      showToast(`Hadis [${statusLabel}] "${snippet}" disimpan ke Daftar Kajian.`);
    } else {
      showToast(`Hadis dihapus dari Daftar Kajian.`);
    }
  }
  
  // If we are currently on the bookmarks tab, refresh the view immediately
  if (activePage === 'favorit') {
    renderBookmarks();
  }
}

function renderBookmarks() {
  const container = document.getElementById('favorit-container');
  if (!container) return;
  
  const bookmarks = getBookmarks();
  if (bookmarks.length === 0) {
    container.innerHTML = `
      <div class="empty">
        <div class="empty-icon">🔖</div>
        <h3>Daftar Kajian Kosong</h3>
        <p>Anda belum menyimpan hadis ke dalam daftar kajian. Cari hadis dan klik ikon bookmark di pojok kartu hasil pencarian.</p>
        <button class="trivia-btn" style="margin-top: 1.5rem;" onclick="showPage('cari')">Cari Hadis Sekarang</button>
      </div>`;
    return;
  }
  
  const bookmarkedHadis = [];
  bookmarks.forEach(bId => {
    const bh = findHadith(bId);
    if (bh) bookmarkedHadis.push(bh);
  });
  
  const cardsHtml = bookmarkedHadis.map(h => buildCard(h)).join('');
  container.innerHTML = cardsHtml;
  
  // Resolve CAMeL Lab Romanizations dynamically for page tags
  resolveTransliterationPlaceholders();
}

function standardizeBookName(name) {
  if (!name) return "Lainnya";
  const lower = name.toLowerCase().replace(/[-'`’‘]/g, "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  if (lower.includes("bukhari")) return "Ṣaḥīḥ al-Bukhārī";
  if (lower.includes("muslim")) return "Ṣaḥīḥ Muslim";
  if (lower.includes("tirmidzi") || lower.includes("tirmidhi")) return "Jāmi‘ at-Tirmidhī";
  if (lower.includes("abu dawud") || lower.includes("abu daud")) return "Sunan Abī Dāwud";
  if (lower.includes("nasai")) return "Sunan an-Nasā’ī";
  if (lower.includes("ibn majah") || lower.includes("ibnu majah")) return "Sunan Ibn Mājah";
  if (lower.includes("malik") || lower.includes("muwatta")) return "Muwaṭṭa’ Mālik";
  if (lower.includes("ahmad") || lower.includes("musnad")) return "Musnad Aḥmad";
  if (lower.includes("darimi")) return "Sunan ad-Dārimī";
  return name;
}

function renderJelajah() {
  const container = document.getElementById('jelajah-container');
  if (!container) return;
  
  if (HADIS_DB.length === 0) {
    container.innerHTML = `
      <div class="empty">
        <div class="empty-icon">📚</div>
        <h3>Database Hadis Kosong</h3>
        <p>Belum ada data hadis terindeks. Gunakan script python importer untuk memasukkan hadis secara otomatis.</p>
      </div>`;
    return;
  }

  if (selectedBookName === null) {
    // Render Book Grid (Daftar Kitab)
    let html = '<div class="book-grid">';
    Object.keys(GROUPED_BOOKS).forEach(bookName => {
      const list = GROUPED_BOOKS[bookName];
      const escapedBookName = escapeJsString(bookName);
      
      html += `
        <div class="book-card clickable" onclick="selectBook('${escapedBookName}')">
          <div class="book-header-row">
            <div class="book-icon">📚</div>
            <div class="book-meta">
              <div class="book-title">${bookName}</div>
              <div class="book-count">${list.length} Hadis Terindeks</div>
            </div>
          </div>
          <div class="book-card-action">
            Buka Kitab 
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" style="margin-left: 2px;"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </div>
        </div>
      `;
    });
    html += '</div>';
    container.innerHTML = html;
  } else {
    // Render Book Detail View
    const list = GROUPED_BOOKS[selectedBookName] || [];
    
    container.innerHTML = `
      <div class="back-btn-container">
        <button class="back-btn" onclick="backToBookGrid()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali
        </button>
      </div>
      <div class="book-detail-header">
        <div class="book-detail-meta">
          <span class="book-detail-title">${selectedBookName}</span>
          <span class="book-detail-count" id="book-filtered-count">${list.length} Hadis Terindeks</span>
        </div>
      </div>
      <div class="book-search-container">
        <span class="book-search-icon">🔍</span>
        <input type="text" id="book-search-input" class="book-search-input" placeholder="Cari nomor hadis atau kata kunci..." value="${bookSearchQuery}" oninput="filterBookHadiths(this.value)">
      </div>
      <div class="hadith-num-grid" id="book-hadith-num-grid" style="border-top: none; padding-top: 0; margin-top: 0;">
        <!-- Filled dynamically by filterBookHadiths -->
      </div>
    `;
    
    // Initial filter execution to populate the grid
    filterBookHadiths(bookSearchQuery, true);
  }
}

function escapeJsString(str) {
  return str.replace(/'/g, "\\'").replace(/"/g, '\\"');
}

function selectBook(bookName) {
  selectedBookName = bookName;
  bookSearchQuery = "";
  renderJelajah();
}

function backToBookGrid() {
  selectedBookName = null;
  bookSearchQuery = "";
  renderJelajah();
}

function filterBookHadiths(value, forceUpdate = false) {
  bookSearchQuery = value;
  const grid = document.getElementById('book-hadith-num-grid');
  const countLabel = document.getElementById('book-filtered-count');
  if (!grid) return;
  
  const list = GROUPED_BOOKS[selectedBookName] || [];
  const query = value.toLowerCase().trim();
  const normQuery = normalizeIndonesian(query);
  const normArQuery = normalizeArabic(query);
  
  currentBookFilteredList = list.filter(item => {
    if (!query) return true;
    if (item.no.toString().includes(query)) return true;
    if (item.hadis && item.hadis._normTerjemah && item.hadis._normTerjemah.includes(normQuery)) return true;
    if (item.hadis && item.hadis._normArabic && item.hadis._normArabic.includes(normArQuery)) return true;
    return false;
  });
  
  currentBookPage = 1;
  renderBookHadithsGrid(grid, list.length);
  
  if (countLabel) {
    if (query) {
      countLabel.textContent = `${currentBookFilteredList.length} dari ${list.length} Hadis Cocok`;
    } else {
      countLabel.textContent = `${list.length} Hadis Terindeks`;
    }
  }
}

function renderBookHadithsGrid(grid, totalCount) {
  if (currentBookFilteredList.length === 0) {
    grid.innerHTML = `
      <div class="empty-search-state" style="grid-column: 1 / -1; width: 100%;">
        <div class="empty-search-icon">🔍</div>
        <h4>Tidak ada hadis yang cocok</h4>
        <p>Coba gunakan kata kunci lain atau periksa kembali nomor hadis yang dicari.</p>
      </div>
    `;
    return;
  }
  
  const endIdx = currentBookPage * BOOK_PAGE_SIZE;
  const paginatedList = currentBookFilteredList.slice(0, endIdx);
  
  let html = paginatedList.map(item => `
    <button class="hadith-num-btn" onclick="openHadithFromJelajah('${item.id}')">No. ${item.no}</button>
  `).join('');
  
  if (endIdx < currentBookFilteredList.length) {
    html += `
      <div style="grid-column: 1 / -1; display: flex; justify-content: center; margin-top: 1.5rem; width: 100%;">
        <button class="pg-btn" style="padding: 8px 20px; font-size: 13px;" onclick="loadMoreBookHadiths()">
          Muat Lebih Banyak (${currentBookFilteredList.length - endIdx} nomor lagi) ↓
        </button>
      </div>`;
  }
  
  grid.innerHTML = html;
}

function loadMoreBookHadiths() {
  currentBookPage++;
  const grid = document.getElementById('book-hadith-num-grid');
  const list = GROUPED_BOOKS[selectedBookName] || [];
  renderBookHadithsGrid(grid, list.length);
}

async function copyHadithText(id, event) {
  if (event) {
    event.stopPropagation();
  }
  const h = findHadith(id);
  if (!h) return;
  
  try {
    await ensureHadithDetails(h);
  } catch (err) {
    console.warn("Failed to load details for copy:", err);
  }
  
  const textToCopy = `[ARAB]
${h.arabic}

[TERJEMAH]
"${h.terjemah}"

Reference: ${h.sources.join(', ')} (Grade: ${getBadgeTranslitLabel(h.status)})`;

  navigator.clipboard.writeText(textToCopy).then(() => {
    showToast("Matan dan Terjemah Hadis disalin!");
  }).catch(err => {
    console.error("Gagal menyalin:", err);
    showToast("Gagal menyalin hadis.");
  });
}

function shuffleDailyHadith() {
  if (HADIS_DB.length === 0) return;
  const filtered = HADIS_DB.filter(h => h.status === 'sahih' || h.status === 'hasan');
  const pool = filtered.length > 0 ? filtered : HADIS_DB;
  const idx = Math.floor(Math.random() * pool.length);
  const h = pool[idx];
  currentDailyHadithId = h.id;
  
  const arEl = document.getElementById('daily-hadith-ar');
  const trEl = document.getElementById('daily-hadith-tr');
  const refEl = document.getElementById('daily-hadith-ref');
  
  const arElM = document.getElementById('daily-hadith-ar-m');
  const trElM = document.getElementById('daily-hadith-tr-m');
  const refElM = document.getElementById('daily-hadith-ref-m');
  
  if (arEl) arEl.textContent = h.arabic;
  if (trEl) trEl.textContent = h.terjemah;
  if (refEl) refEl.textContent = `${h.sources[0]} (${getBadgeTranslitLabel(h.status)})`;
  
  if (arElM) arElM.textContent = h.arabic;
  if (trElM) trElM.textContent = h.terjemah;
  if (refElM) refElM.textContent = `${h.sources[0]} (${getBadgeTranslitLabel(h.status)})`;
}

function openDailyHadith() {
  if (currentDailyHadithId !== null) {
    openHadithFromJelajah(currentDailyHadithId);
  }
}

function intOrZero(val) {
  const parsed = parseInt(val);
  return isNaN(parsed) ? 0 : parsed;
}

async function openHadithFromJelajah(id, skipPush = false) {
  if (!skipPush) {
    pushToNavigationStack({ type: 'detail', id: id });
  }
  showPage('cari');
  const container = document.getElementById('results-container');
  const loadingView = document.getElementById('loading-view');
  if (loadingView) loadingView.style.display = 'none';
  container.style.display = 'block';
  const hadis = findHadith(id);
  if (hadis) {
    const notice = `<div class="api-notice">✦ Saung Hadis — Menampilkan visualisasi silsilah transmisi sanad dan derajat keotentikan hadis terkelola.</div>`;
    
    // Add back button. Priority: history stack, then active book in Jelajah.
    let backBtnHtml = "";
    if (resultsNavigationStack.length > 1) {
      backBtnHtml = `
        <div style="margin-bottom: 1.5rem; display: flex;">
          <button class="back-btn" onclick="popNavigationStack()">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            Kembali
          </button>
        </div>
      `;
    } else if (selectedBookName !== null) {
      backBtnHtml = `
        <div style="margin-bottom: 1.5rem; display: flex;">
          <button class="back-btn" onclick="showPage('jelajah', true)">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            Kembali ke Daftar Hadis (${selectedBookName})
          </button>
        </div>
      `;
    }
    
    const header = `<div class="section-label">Menampilkan Detail Hadis Pilihan</div>`;
    
    // Render card template immediately (no blocking await!)
    const cardHtml = buildCard(hadis);
    container.innerHTML = notice + backBtnHtml + header + cardHtml;
    
    resolveTransliterationPlaceholders();
    
    const card = container.querySelector('.result-card');
    if (card) {
      const det = card.querySelector('.card-detail');
      const tog = card.querySelector('.card-toggle');
      if (det && tog) {
        det.style.display = 'block';
        det.classList.add('open');
        tog.classList.add('open');
      }
      
      // Load details asynchronously if not already loaded
      const hasDetails = !!(hadis.sanad && hadis.ulama && hadis.mukhrij);
      if (!hasDetails) {
        try {
          await ensureHadithDetails(hadis);
          
          // Update the card header preview texts with the full texts
          const q = typeof currentSearchQuery !== 'undefined' ? currentSearchQuery : "";
          const headerArEl = card.querySelector('.hadis-text.arabic');
          const headerTrEl = card.querySelector('.hadis-trans');
          if (headerArEl && hadis.arabic) {
            headerArEl.innerHTML = q ? highlightArabic(hadis.arabic, q) : escapeHtml(hadis.arabic);
          }
          if (headerTrEl && hadis.terjemah) {
            const shortText = hadis.terjemah.substring(0, 130) + (hadis.terjemah.length > 130 ? '...' : '');
            headerTrEl.innerHTML = `"${q ? highlightIndonesian(shortText, q) : escapeHtml(shortText)}"`;
          }
          
          const content = buildCardDetailContent(hadis, q);
          det.innerHTML = content;
          det.setAttribute('data-loaded', 'true');
          resolveTransliterationPlaceholders();
          loadExtraHadithInfo(hadis);
        } catch (err) {
          det.innerHTML = `
            <div class="api-notice" style="margin: 1.5rem auto; text-align: center; color: #dc3545;">
              ⚠️ Gagal memuat detail: ${err.message}. Ketuk untuk coba lagi.
            </div>
          `;
          det.setAttribute('data-loaded', 'false');
        }
      } else {
        loadExtraHadithInfo(hadis);
      }
    }
  }
}

function showToast(message) {
  const container = document.getElementById('toast-container');
  if (!container) return;
  
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerHTML = `
    <span class="toast-icon">✦</span>
    <span class="toast-text">${message}</span>
  `;
  
  container.appendChild(toast);
  
  // Force browser reflow to run CSS transition
  toast.offsetHeight;
  
  toast.classList.add('show');
  
  // Auto remove after 3.5 seconds
  setTimeout(() => {
    toast.classList.remove('show');
    toast.style.transform = 'translateY(10px)';
    toast.style.opacity = '0';
    setTimeout(() => {
      toast.remove();
    }, 450);
  }, 3500);
}

async function copyTakhrijReport(id) {
  const h = findHadith(id);
  if (!h) return;
  
  try {
    await ensureHadithDetails(h);
  } catch (err) {
    showToast("Gagal memuat detail hadis untuk laporan.");
    return;
  }
  
  const sanadChain = h.sanad.map(r => r.name_translit).reverse().join(' ➔ ');
  const mukhrijList = h.mukhrij.map((m) => {
    const bookName = getIndoBookName(m.n_translit, m.n_ar);
    
    let babFallback = "";
    if (m.b_translit) {
      const partsTr = m.b_translit.split(" - ");
      if (partsTr.length >= 2) {
        babFallback = partsTr[1].trim();
      } else {
        babFallback = m.b_translit.trim();
      }
    }
    if (babFallback) {
      babFallback = babFallback.replace(/\s*\([^)]*\)/g, "").trim();
    }
    
    return `- ${bookName}, bab ${babFallback || "Kitab Aam"}, no. ${m.no}`;
  }).join('\n');
  const ulamaVerdicts = h.ulama.map(u => `- ${u.n}: ${u.v}`).join('\n');
  
  // Fetch personal note to append to report
  const personalNote = getNote(id);
  let noteSnippet = "";
  if (personalNote && personalNote.trim()) {
    noteSnippet = `\n\n[CATATAN KAJIAN PRIBADI]\n"${personalNote.trim()}"`;
  }
  
  const reportText = `===========================================
LAPORAN TAKHRIJ HADIS — SAUNG HADIS
===========================================

[REDAKSI MATAN ARAB]
${h.arabic}

[TERJEMAHAN INDONESIA]
"${h.terjemah}"

[STATUS OTENTISITAS]
Derajat Hadis: ${getBadgeTranslitLabel(h.status)}

[JALUR TRANSMISI SANAD]
Rantai Silsilah Perawi:
${sanadChain}

[PENILAIAN KRITIKUS ULAMA]
${ulamaVerdicts}

[RUJUKAN KITAB INDUK (MUKHRIJ)]
${mukhrijList}${noteSnippet}

-------------------------------------------
Diunduh dari Saung Hadis. Created by ILHA24.
===========================================`;

  navigator.clipboard.writeText(reportText).then(() => {
    showToast("Laporan Takhrij disalin ke clipboard!");
  }).catch(err => {
    console.error("Gagal menyalin laporan:", err);
    showToast("Gagal menyalin laporan ke clipboard.");
  });
}

// ==========================================================================
// DYNAMIC HADITH API RETRIEVER & SANAD RAWI MODAL HANDLERS
// ==========================================================================
const CRED_EXPLANATION = {
  "ma'shum": {
    label: "Ma‘ṣūm (Terjaga dari Dosa & Salah)",
    desc: "Derajat tertinggi dan mutlak, khusus disematkan kepada baginda Rasulullah Muhammad ﷺ. Semua ucapan, perbuatan, dan ketetapan beliau merupakan wahyu yang terhindar dari kekeliruan."
  },
  "sahabat": {
    label: "Ṣaḥābah (Sahabat Nabi)",
    desc: "Generasi umat Islam yang hidup, bertemu, dan beriman kepada Rasulullah ﷺ. Dalam ilmu hadis, seluruh sahabat dinilai 'Adil secara konsensus (Ijma' - Kulluhum 'Udul), sehingga riwayat mereka dinilai valid tanpa perlu diperiksa kepribadiannya."
  },
  "tsiqah": {
    label: "Thiqah (Sangat Terpercaya)",
    desc: "Gelar kredibilitas tertinggi untuk perawi biasa. Perawi thiqah menggabungkan dua sifat utama: 'Adalah (adil, taat beragama, menjauhi dosa besar) dan Dhabith (memiliki hafalan yang sangat kuat, presisi, dan tidak mudah lupa)."
  },
  "shaduq": {
    label: "Ṣadūq (Jujur)",
    desc: "Perawi yang jujur dan adil dalam kepribadiannya, namun tingkat kekuatan hafalannya (dhabth) sedikit di bawah kategori thiqah. Hadis yang diriwayatkan perawi shaduq umumnya bernilai Hasan, kecuali jika didukung jalur lain yang menaikkannya menjadi Shahih."
  },
  "dhaif": {
    label: "Ḍa‘īf (Lemah)",
    desc: "Perawi yang dinilai lemah karena memiliki cacat pada kekuatan hafalannya (sering keliru/lupa) atau cacat pada sifat keadilannya. Hadis dari perawi tunggal berpangkat dhaif tidak dapat dijadikan hujjah kecuali ada penguat dari jalur lain."
  },
  "imam": {
    label: "Imām (Imam Penyusun Hadis)",
    desc: "Para ulama besar penyusun kitab induk hadis (Mushannif/Mukharrij) seperti Imam al-Bukhari, Muslim, at-Tirmidzi, dll. Mereka adalah penghimpun sanad terakhir yang memiliki kredibilitas, ketelitian, dan keilmuan hadis yang luar biasa tinggi."
  }
};

function showRawiDetail(nameTr, nameAr, role, status) {
  const modal = document.getElementById('rawi-modal');
  const body = document.getElementById('rawi-modal-body');
  if (!modal || !body) return;
  
  const normStatus = status.toLowerCase();
  const expl = CRED_EXPLANATION[normStatus] || {
    label: getCredLabel(status),
    desc: "Tingkat kredibilitas perawi dalam transmisi periwayatan hadis."
  };
  
  let badgeClass = "rc-imam";
  if (normStatus === 'ma\'shum' || normStatus === 'mashum') badgeClass = "rc-mashum";
  else if (normStatus === 'sahabat') badgeClass = "rc-sahabat";
  else if (normStatus === 'tsiqah') badgeClass = "rc-tsiqah";
  else if (normStatus === 'shaduq') badgeClass = "rc-shaduq";
  else if (normStatus === 'dhaif') badgeClass = "rc-dhaif";
  
  body.innerHTML = `
    <div style="text-align: center; padding-top: 12px; margin-bottom: 20px;">
      <div style="font-size: 11px; font-weight: 700; color: var(--apple-grey); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 12px;">Profil Perawi Jalur Sanad</div>
      <div class="arabic" style="font-size: 32px; color: var(--accent-gold); margin-bottom: 8px; font-weight: normal; line-height: 1.25;">${nameAr || "---"}</div>
      <h3 style="font-size: 18px; font-weight: 700; color: var(--apple-dark); margin: 0 0 4px 0; letter-spacing: -0.02em;">${nameTr}</h3>
      <div style="font-size: 12px; color: var(--apple-grey); font-weight: 500; text-transform: uppercase; letter-spacing: 0.04em;">${role}</div>
    </div>
    
    <div style="background: rgba(255, 255, 255, 0.02); border: 1px solid var(--apple-border); border-radius: 12px; padding: 16px; margin-bottom: 24px;">
      <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
        <span class="rawi-cred ${badgeClass}" style="margin: 0; font-size: 11px; padding: 3px 10px; font-weight: 700;">${getCredLabel(status)}</span>
        <span style="font-size: 13px; font-weight: 700; color: var(--apple-dark);">${expl.label}</span>
      </div>
      <p style="font-size: 13px; line-height: 1.55; color: var(--text-muted); margin: 0;">${expl.desc}</p>
    </div>
    
    <div style="display: flex; gap: 12px;">
      <button class="pg-btn" style="flex: 1; padding: 12px; font-size: 13.5px; font-weight: 600; display: flex; align-items: center; justify-content: center; gap: 6px;" onclick="searchHadithByRawi('${nameTr.replace(/'/g, "\\'")}')">
        🔍 Cari Riwayat Perawi Ini
      </button>
      <button class="export-btn" style="padding: 12px 18px; font-size: 13.5px; font-weight: 600; border: 1px solid var(--apple-border); background: var(--apple-white); color: var(--apple-dark);" onclick="closeRawiModal()">
        Tutup
      </button>
    </div>
  `;
  
  modal.classList.add('active');
}

function closeRawiModal(e) {
  const modal = document.getElementById('rawi-modal');
  if (modal) {
    modal.classList.remove('active');
  }
}

function searchHadithByRawi(rawiName) {
  closeRawiModal();
  showPage('cari');
  
  let searchName = rawiName;
  if (searchName.includes(' ibn ')) {
    searchName = searchName.replace(' ibn ', ' bin ');
  }
  
  document.getElementById('q-search').value = searchName;
  document.getElementById('q-home').value = searchName;
  runSearch(searchName);
}

function openHadithDynamic(bookKey, number, bookName, skipPush = false) {
  if (!skipPush) {
    pushToNavigationStack({ type: 'dynamic', bookKey: bookKey, number: number, bookName: bookName });
  }
  showPage('cari');
  const container = document.getElementById('results-container');
  
  let backBtnHtml = "";
  if (resultsNavigationStack.length > 1) {
    backBtnHtml = `
      <div style="margin-bottom: 1.5rem; display: flex;">
        <button class="back-btn" onclick="popNavigationStack()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-right:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali
        </button>
      </div>
    `;
  }
  
  container.innerHTML = backBtnHtml + `
    <div class="api-notice">✦ Saung Hadis — Mengambil data dari Server Referensi Hadis Online...</div>
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding: 6rem 2rem; gap: 1.5rem;">
      <div class="spinner" style="width: 36px; height: 36px; border: 3px solid rgba(184, 134, 11, 0.15); border-top-color: var(--accent-gold); border-radius: 50%; animation: db-loading-spin 1s infinite linear;"></div>
      <div style="font-size: 14px; color: var(--apple-grey); font-weight: 500;">Menghubungkan ke API ${bookName} No. ${number}...</div>
    </div>
  `;
  
  if (!document.getElementById('spinner-style-elem')) {
    const style = document.createElement('style');
    style.id = 'spinner-style-elem';
    style.innerHTML = '@keyframes db-loading-spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }';
    document.head.appendChild(style);
  }
  
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 6000); // 6s timeout
  
  fetch('https://api.hadith.gading.dev/books/' + bookKey + '/' + number, {
    signal: controller.signal
  })
    .then(res => {
      clearTimeout(timeoutId);
      if (!res.ok) throw new Error("Hadis tidak ditemukan di server referensi.");
      return res.json();
    })
    .then(json => {
      if (json.error || !json.data || !json.data.contents) {
        throw new Error(json.message || "Data hadis kosong.");
      }
      
      const content = json.data.contents;
      const rawis = [];
      const regex = /\[([^\]]+)\]/g;
      let match;
      while ((match = regex.exec(content.id)) !== null) {
        rawis.push(match[1].trim());
      }
      
      const sanadElements = [];
      const orderedRawis = rawis.reverse();
      
      sanadElements.push({
        name_ar: "الرسول محمد ﷺ",
        name_translit: "al-Rasūl Muḥammad ﷺ",
        role: "Muballigh Al-Wahyu",
        status: "ma'shum"
      });
      
      orderedRawis.forEach((rName, idx) => {
        let role = "Perawi";
        let status = "tsiqah";
        if (idx === 0) {
          role = "Sahabat";
          status = "sahabat";
        } else if (idx === orderedRawis.length - 1) {
          role = "Guru Mushannif";
          status = "tsiqah";
        } else {
          const roles = ["Tabi'in", "Tabi'ut Tabi'in", "Perawi"];
          role = roles[Math.min(idx - 1, roles.length - 1)];
        }
        sanadElements.push({
          name_ar: rName,
          name_translit: rName,
          role: role,
          status: status
        });
      });
      
      sanadElements.push({
        name_ar: bookName,
        name_translit: bookName,
        role: "Mukharrij",
        status: "imam"
      });
      
      const dynamicHadith = {
        id: 'dyn_' + bookKey + '_' + number,
        arabic: content.arab,
        terjemah: content.id,
        status: "sahih",
        rawi_awal: orderedRawis[0] || "Tidak diketahui",
        sources: [bookName + ' No. ' + number],
        sanad: sanadElements,
        hukum_detail: 'Hadis ini diunduh secara dinamis dari database online ' + bookName + '. Rantai sanad diekstrak berdasarkan penyebutan nama perawi dalam kurung siku di terjemahan resmi.',
        ulama: [
          {
            n: "Koleksi Hadis Online",
            v: 'Diriwayatkan dalam kitab ' + bookName + ' nomor hadis ' + number,
            s: "sahih"
          }
        ],
        mukhrij: [
          {
            n_ar: bookName,
            n_translit: bookName,
            b_ar: "Referensi Online",
            b_translit: "Referensi Online",
            b: "Referensi Online",
            no: number.toString()
          }
        ]
      };
      
      DYNAMIC_HADITH_CACHE[dynamicHadith.id] = dynamicHadith;
      saveDynamicHadithToStorage(dynamicHadith);
      
      if (resultsNavigationStack.length > 0 && resultsNavigationStack[resultsNavigationStack.length - 1].type === 'dynamic') {
        resultsNavigationStack[resultsNavigationStack.length - 1] = { type: 'detail', id: dynamicHadith.id };
      }
      openHadithFromJelajah(dynamicHadith.id, true);
    })
    .catch(err => {
      console.warn("Gading API gagal, mengalihkan pencarian luring ke Dorar.net...", err);
      if (resultsNavigationStack.length > 0 && resultsNavigationStack[resultsNavigationStack.length - 1].type === 'dynamic') {
        resultsNavigationStack[resultsNavigationStack.length - 1] = { type: 'dorar', bookName: bookName, number: number };
      }
      openHadithFromDorar(bookName, number, true);
    });
}

// ==========================================================================
// THEME SWITCHER (Dark Mode Toggle & System Preference Sync)
// ==========================================================================
function toggleTheme() {
  const isDark = document.body.classList.toggle('dark-theme');
  safeSetLocalStorage('saung_hadis_theme', isDark ? 'dark' : 'light');
}

function initTheme() {
  const savedTheme = safeGetLocalStorage('saung_hadis_theme');
  if (savedTheme === 'dark' || (!savedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.body.classList.add('dark-theme');
  }
}

// ==========================================================================
// DYNAMIC DATABASE LOADING HANDLERS
// ==========================================================================


function groupHadithsByBook() {
  GROUPED_BOOKS = {};
  SOURCE_LOOKUP = {};
  HADIS_ID_MAP = {};
  HADIS_DB.forEach(h => {
    HADIS_ID_MAP[h.id] = h;
    // Pre-normalize text for high-speed search
    if (h.arabic && !h._normArabic) h._normArabic = normalizeArabic(h.arabic);
    if (h.terjemah && !h._normTerjemah) h._normTerjemah = normalizeIndonesian(h.terjemah);
    if (h.rawi_awal && !h._normRawiAwal) h._normRawiAwal = normalizeIndonesian(h.rawi_awal);
    if (h.sources && !h._normSources) h._normSources = h.sources.map(s => normalizeIndonesian(s));

    // Build GROUPED_BOOKS and SOURCE_LOOKUP from h.sources strings
    if (h.sources && Array.isArray(h.sources)) {
      h.sources.forEach(srcStr => {
        const bookName = standardizeBookName(srcStr);
        const numMatch = srcStr.match(/No\.\s*(\d+)/i) || srcStr.match(/(\d+)/);
        const no = numMatch ? numMatch[1] : '0';

        if (!GROUPED_BOOKS[bookName]) {
          GROUPED_BOOKS[bookName] = [];
        }
        GROUPED_BOOKS[bookName].push({
          id: h.id,
          no: no,
          hadis: h
        });

        // Build fast lookup: "bukhari_123" → hadith id
        const bKey = extractSourceBookKey(srcStr);
        if (bKey) {
          SOURCE_LOOKUP[buildSourceKey(bKey, no)] = h.id;
        }
      });
    }
  });
  
  // Sort numbers in ascending order for each book
  Object.keys(GROUPED_BOOKS).forEach(bookName => {
    GROUPED_BOOKS[bookName].sort((a, b) => parseInt(a.no) - intOrZero(b.no));
  });
}

// ==========================================================================
// INDEXEDDB DATABASE CACHING & PROGRESSIVE LOADING LOGIC
// ==========================================================================
const DB_NAME = 'saung_hadis_offline_db';
const DB_VERSION = 2;
const STORE_NAME = 'hadis_store';

function openIndexedDB() {
  return new Promise((resolve, reject) => {
    if (typeof window === 'undefined' || !window.indexedDB) {
      reject(new Error("IndexedDB not supported or blocked in this browser"));
      return;
    }
    try {
      const request = indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        } else {
          // Clear old stale data on version upgrade
          try {
            const tx = e.target.transaction;
            const store = tx.objectStore(STORE_NAME);
            store.delete('hadis_data_string');
            console.log('Old hadis_data_string cleared on DB upgrade.');
          } catch(ignore) {}
        }
      };
      request.onsuccess = (e) => resolve(e.target.result);
      request.onerror = (e) => reject(e.target.error);
    } catch (err) {
      reject(err);
    }
  });
}

function getDatabaseFromIndexedDB() {
  return openIndexedDB().then(db => {
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      // Try new key first, then fall back to old key
      const request = store.get('hadis_index_string');
      request.onsuccess = (e) => {
        const val = e.target.result;
        if (val && typeof val === 'string') {
          try {
            resolve(JSON.parse(val));
          } catch (err) {
            reject(err);
          }
        } else {
          // Try old key as fallback
          const req2 = store.get('hadis_data_string');
          req2.onsuccess = (e2) => {
            const val2 = e2.target.result;
            if (val2 && typeof val2 === 'string') {
              try { resolve(JSON.parse(val2)); } catch(err) { reject(err); }
            } else {
              resolve(null);
            }
          };
          req2.onerror = () => resolve(null);
        }
      };
      request.onerror = (e) => reject(e.target.error);
    });
  }).catch(err => {
    console.warn("IndexedDB read failed:", err);
    return null;
  });
}

function saveDatabaseToIndexedDB(data) {
  return openIndexedDB().then(db => {
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const strVal = typeof data === 'string' ? data : JSON.stringify(data);
      const request = store.put(strVal, 'hadis_index_string');
      request.onsuccess = () => resolve(true);
      request.onerror = (e) => reject(e.target.error);
    });
  }).catch(err => {
    console.warn("IndexedDB write failed:", err);
  });
}

function getChunkFromIndexedDB(chunkIdx) {
  return openIndexedDB().then(db => {
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.get(`chunk_${chunkIdx}`);
      request.onsuccess = (e) => {
        const val = e.target.result;
        if (val && typeof val === 'string') {
          try {
            resolve(JSON.parse(val));
          } catch (err) {
            reject(err);
          }
        } else {
          resolve(null);
        }
      };
      request.onerror = (e) => reject(e.target.error);
    });
  }).catch(err => {
    console.warn("IndexedDB chunk read failed:", err);
    return null;
  });
}

function saveChunkToIndexedDB(chunkIdx, data) {
  return openIndexedDB().then(db => {
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const strVal = typeof data === 'string' ? data : JSON.stringify(data);
      const request = store.put(strVal, `chunk_${chunkIdx}`);
      request.onsuccess = () => resolve(true);
      request.onerror = (e) => reject(e.target.error);
    });
  }).catch(err => {
    console.warn("IndexedDB chunk write failed:", err);
  });
}

function processSearchIndex(indexData) {
  if (!Array.isArray(indexData) || indexData.length === 0) return;
  
  // Auto-detect format: compact index (keys: i,s,r,c,a,t) vs full database (keys: id,status,sources,...)
  const sample = indexData[0];
  const isCompact = ('i' in sample && 'a' in sample && !('id' in sample));
  
  if (isCompact) {
    HADIS_DB = indexData.map(x => ({
      id: x.i,
      status: x.s === 's' ? 'sahih' : (x.s === 'h' ? 'hasan' : (x.s === 'd' ? 'dhaif' : (x.s === 'm' ? 'maudu' : 'hasan_sahih'))),
      rawi_awal: x.r,
      sources: x.c,
      arabic: x.a,
      terjemah: x.t,
      _normArabic: x.a,
      _normTerjemah: null,
      _normRawiAwal: null,
      _normSources: null
    }));
    console.log("processSearchIndex: format compact terdeteksi, total:", HADIS_DB.length);
  } else {
    // Full database format — use directly
    HADIS_DB = indexData;
    console.log("processSearchIndex: format lengkap terdeteksi, total:", HADIS_DB.length);
  }
}

async function loadHadisDatabase() {
  const overlay = document.getElementById('db-loading-overlay');
  
  if (isDatabaseLoaded) {
    console.log("Database sudah dimuat secara luring. Lewati proses memuat.");
    updateHomeStats();
    renderPopularHadiths();
    shuffleDailyHadith();
    if (activePage === 'jelajah') {
      renderJelajah();
    }
    if (pendingSearchQuery) {
      const qToRun = pendingSearchQuery;
      pendingSearchQuery = null;
      runSearch(qToRun);
    }
    setLoadProgress(100, "Siap!");
    hideLoadingOverlay(overlay);
    return;
  }
  
  // Check if DYNAMIC_HADIS_INDEX or DYNAMIC_HADIS_DB is loaded (via deferred script tag)
  if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
    console.log("Memuat database dari DYNAMIC_HADIS_INDEX (defer script)...");
    processSearchIndex(DYNAMIC_HADIS_INDEX);
    groupHadithsByBook();
    isDatabaseLoaded = true;
    updateHomeStats();
    renderPopularHadiths();
    shuffleDailyHadith();
    if (activePage === 'jelajah') renderJelajah();
    if (pendingSearchQuery) { const q = pendingSearchQuery; pendingSearchQuery = null; runSearch(q); }
    setLoadProgress(100, "Siap!");
    hideLoadingOverlay(overlay);
    return;
  }
  
  if (typeof DYNAMIC_HADIS_DB !== 'undefined' && Array.isArray(DYNAMIC_HADIS_DB) && DYNAMIC_HADIS_DB.length > 0) {
    console.log("Memuat database dari DYNAMIC_HADIS_DB (defer script)...");
    processSearchIndex(DYNAMIC_HADIS_DB);
    groupHadithsByBook();
    isDatabaseLoaded = true;
    updateHomeStats();
    renderPopularHadiths();
    shuffleDailyHadith();
    if (activePage === 'jelajah') renderJelajah();
    if (pendingSearchQuery) { const q = pendingSearchQuery; pendingSearchQuery = null; runSearch(q); }
    setLoadProgress(100, "Siap!");
    hideLoadingOverlay(overlay);
    return;
  }
  
  // 1. Try to load from IndexedDB first (near-instantaneous, ~200ms)
  try {
    setLoadProgress(10, "Memeriksa penyimpanan lokal...");
    const cachedData = await getDatabaseFromIndexedDB();
    if (cachedData && Array.isArray(cachedData) && cachedData.length > 0) {
      setLoadProgress(80, "Memproses data dari penyimpanan...");
      processSearchIndex(cachedData);
      groupHadithsByBook();
      isDatabaseLoaded = true;
      console.log("Database index berhasil dimuat dari IndexedDB (Akses Offline Instan). Jumlah:", HADIS_DB.length);
      
      updateHomeStats();
      renderPopularHadiths();
      shuffleDailyHadith();
      if (activePage === 'jelajah') {
        renderJelajah();
      }
      
      // Trigger any pending search query
      if (pendingSearchQuery) {
        const qToRun = pendingSearchQuery;
        pendingSearchQuery = null;
        runSearch(qToRun);
      }
      
      setLoadProgress(100, "Siap!");
      hideLoadingOverlay(overlay);
      return;
    }
  } catch (err) {
    console.warn("Gagal memuat dari IndexedDB, beralih ke fetch network...", err);
  }
  
  // 2. If not found in IndexedDB, fetch from hadis_search_index.json with progress tracking
  try {
    setLoadProgress(15, "Menghubungkan ke server database...");
    const response = await fetch('hadis_search_index.json');
    if (response.ok) {
      // Use ReadableStream to monitor progress
      const reader = response.body.getReader();
      const contentLength = +response.headers.get('Content-Length');
      let receivedLength = 0;
      let chunks = [];
      
      while(true) {
        const {done, value} = await reader.read();
        if (done) break;
        chunks.push(value);
        receivedLength += value.length;
        
        const percent = contentLength ? Math.round((receivedLength / contentLength) * 100) : null;
        if (percent !== null) {
          setLoadProgress(Math.round(15 + percent * 0.7), `Mengunduh indeks hadis: ${percent}% (${(receivedLength/1024/1024).toFixed(1)} MB)...`);
        } else {
          setLoadProgress(50, `Mengunduh indeks hadis: ${(receivedLength/1024/1024).toFixed(1)} MB...`);
        }
      }
      
      setLoadProgress(88, "Membaca data terunduh...");
      let chunksAll = new Uint8Array(receivedLength);
      let position = 0;
      for(let chunk of chunks) {
        chunksAll.set(chunk, position);
        position += chunk.length;
      }
      
      setLoadProgress(92, "Mengurai data JSON...");
      let resultText = new TextDecoder("utf-8").decode(chunksAll);
      const data = JSON.parse(resultText);
      
      if (Array.isArray(data) && data.length > 0) {
        processSearchIndex(data);
        groupHadithsByBook();
        isDatabaseLoaded = true;
        console.log("Database index berhasil diunduh dan diparse. Jumlah:", HADIS_DB.length);
        
        // Save to IndexedDB asynchronously for next visits
        setLoadProgress(96, "Menyimpan ke penyimpanan luring...");
        saveDatabaseToIndexedDB(resultText).then(() => {
          console.log("Database index berhasil dicache ke IndexedDB.");
        });
        
        updateHomeStats();
        renderPopularHadiths();
        shuffleDailyHadith();
        if (activePage === 'jelajah') {
          renderJelajah();
        }
        
        // Trigger any pending search query
        if (pendingSearchQuery) {
          const qToRun = pendingSearchQuery;
          pendingSearchQuery = null;
          runSearch(qToRun);
        }
        
        setLoadProgress(100, "Siap!");
        hideLoadingOverlay(overlay);
        return;
      }
    }
  } catch (error) {
    console.warn("Gagal fetch hadis_search_index.json. Mencoba memuat via hadis_search_index.js cadangan...", error);
  }
  
  // 3. Try hadis_db.json (full database) as second network fallback
  try {
    setLoadProgress(50, "Mencoba memuat database lengkap...");
    const response2 = await fetch('hadis_db.json');
    if (response2.ok) {
      const reader2 = response2.body.getReader();
      const contentLength2 = +response2.headers.get('Content-Length');
      let receivedLength2 = 0;
      let chunks2 = [];
      while(true) {
        const {done, value} = await reader2.read();
        if (done) break;
        chunks2.push(value);
        receivedLength2 += value.length;
        const percent2 = contentLength2 ? Math.round((receivedLength2 / contentLength2) * 100) : null;
        if (percent2 !== null) {
          setLoadProgress(Math.round(50 + percent2 * 0.4), `Mengunduh database hadis: ${percent2}% (${(receivedLength2/1024/1024).toFixed(1)} MB)...`);
        }
      }
      setLoadProgress(92, "Mengurai data JSON...");
      let fullAll = new Uint8Array(receivedLength2);
      let pos2 = 0;
      for(let chunk of chunks2) { fullAll.set(chunk, pos2); pos2 += chunk.length; }
      let fullText = new TextDecoder("utf-8").decode(fullAll);
      const fullData = JSON.parse(fullText);
      if (Array.isArray(fullData) && fullData.length > 0) {
        processSearchIndex(fullData);
        groupHadithsByBook();
        isDatabaseLoaded = true;
        console.log("Database lengkap (hadis_db.json) berhasil dimuat. Jumlah:", HADIS_DB.length);
        updateHomeStats();
        renderPopularHadiths();
        shuffleDailyHadith();
        if (activePage === 'jelajah') renderJelajah();
        if (pendingSearchQuery) { const q = pendingSearchQuery; pendingSearchQuery = null; runSearch(q); }
        setLoadProgress(100, "Siap!");
        hideLoadingOverlay(overlay);
        return;
      }
    }
  } catch(err2) {
    console.warn("Gagal fetch hadis_db.json juga. Mencoba JS cadangan...", err2);
  }
  
  // 4. Fallback to loading hadis_search_index.js dynamically
  if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
    processSearchIndex(DYNAMIC_HADIS_INDEX);
    groupHadithsByBook();
    isDatabaseLoaded = true;
    updateHomeStats();
    renderPopularHadiths();
    shuffleDailyHadith();
    if (activePage === 'jelajah') {
      renderJelajah();
    }
    
    // Trigger any pending search query
    if (pendingSearchQuery) {
      const qToRun = pendingSearchQuery;
      pendingSearchQuery = null;
      runSearch(qToRun);
    }
    
    // Save to IndexedDB for next visits
    saveDatabaseToIndexedDB(DYNAMIC_HADIS_INDEX);
    hideLoadingOverlay(overlay);
    return;
  }
  
  setLoadProgress(90, "Memuat berkas cadangan lokal (hadis_search_index.js)...");
  const script = document.createElement('script');
  script.src = "hadis_search_index.js";
  script.onload = () => {
    if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
      processSearchIndex(DYNAMIC_HADIS_INDEX);
      groupHadithsByBook();
      isDatabaseLoaded = true;
      console.log("Database index dimuat sukses dari JS dinamis. Jumlah:", HADIS_DB.length);
      
      saveDatabaseToIndexedDB(DYNAMIC_HADIS_INDEX);
      updateHomeStats();
      renderPopularHadiths();
      shuffleDailyHadith();
      if (activePage === 'jelajah') {
        renderJelajah();
      }
      
      // Trigger any pending search query
      if (pendingSearchQuery) {
        const qToRun = pendingSearchQuery;
        pendingSearchQuery = null;
        runSearch(qToRun);
      }
      
      setLoadProgress(100, "Siap!");
      hideLoadingOverlay(overlay);
    } else {
      setLoadProgress(0, "Gagal memuat data dari hadis_search_index.js.");
    }
  };
  script.onerror = () => {
    console.warn("hadis_search_index.js gagal. Mencoba hadis_db.js...");
    // 5. Last resort: try the old hadis_db.js (43MB full database)
    const scriptOld = document.createElement('script');
    scriptOld.src = "hadis_db.js";
    scriptOld.onload = () => {
      if (typeof DYNAMIC_HADIS_DB !== 'undefined' && Array.isArray(DYNAMIC_HADIS_DB) && DYNAMIC_HADIS_DB.length > 0) {
        processSearchIndex(DYNAMIC_HADIS_DB);
        groupHadithsByBook();
        isDatabaseLoaded = true;
        console.log("Database dimuat dari hadis_db.js (fallback lama). Jumlah:", HADIS_DB.length);
        updateHomeStats();
        renderPopularHadiths();
        shuffleDailyHadith();
        if (activePage === 'jelajah') renderJelajah();
        if (pendingSearchQuery) { const q = pendingSearchQuery; pendingSearchQuery = null; runSearch(q); }
        setLoadProgress(100, "Siap!");
        hideLoadingOverlay(overlay);
      } else {
        setLoadProgress(0, "Gagal memuat semua sumber data.");
      }
    };
    scriptOld.onerror = () => {
      setLoadProgress(0, "Gagal memuat file database. Pastikan file hadis_search_index.js atau hadis_db.js ada.");
    };
    document.head.appendChild(scriptOld);
  };
  document.head.appendChild(script);
}

function setLoadProgress(percent, statusText) {
  const bar = document.getElementById('db-loading-bar');
  const statusEl = document.getElementById('db-loading-status');
  const percentEl = document.getElementById('db-loading-percent');
  if (bar) {
    bar.style.animation = 'none';
    bar.style.width = percent + '%';
  }
  if (percentEl) {
    percentEl.textContent = percent + '%';
  }
  if (statusEl && statusText) {
    statusEl.textContent = statusText;
  }
}

function hideLoadingOverlay(overlay) {
  if (overlay) {
    overlay.style.opacity = '0';
    overlay.style.transform = 'translateY(20px)';
    setTimeout(() => {
      overlay.remove();
    }, 500);
  }
}

function updateHomeStats() {
  const hadisCountEl = document.getElementById('stat-hadis-count');
  const kitabCountEl = document.getElementById('stat-kitab-count');
  const ulamaCountEl = document.getElementById('stat-ulama-count');
  
  if (hadisCountEl) {
    hadisCountEl.textContent = HADIS_DB.length > 0 ? HADIS_DB.length.toLocaleString('id-ID') : "0";
  }
  
  let totalUlamaVerdicts = 0;
  HADIS_DB.forEach(h => {
    if (h.ulama && Array.isArray(h.ulama)) {
      totalUlamaVerdicts += h.ulama.length;
    }
  });
  
  if (kitabCountEl) {
    const bookNamesCount = Object.keys(GROUPED_BOOKS).length;
    kitabCountEl.textContent = bookNamesCount > 0 ? bookNamesCount.toLocaleString('id-ID') : "0";
  }
  if (ulamaCountEl) {
    ulamaCountEl.textContent = totalUlamaVerdicts > 0 ? totalUlamaVerdicts.toLocaleString('id-ID') : "0";
  }
}

function renderPopularHadiths() {
  const grid = document.getElementById('popular-hadiths-grid');
  if (!grid) return;
  
  if (HADIS_DB.length === 0) {
    grid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; color: var(--apple-grey);">Belum ada data hadis terindeks.</div>';
    return;
  }
  
  // Take up to 4 hadiths from the active database to populate popular search cards
  const populars = HADIS_DB.slice(0, 4);
  
  grid.innerHTML = populars.map((h, index) => {
    let title = "Hadis Pilihan";
    if (h.mukhrij && h.mukhrij.length > 0) {
      const m = h.mukhrij[0];
      const b_clean = m.b_translit ? m.b_translit.replace(/\s*\([^)]*\)/g, "").trim() : "";
      title = "Tema: " + (b_clean || "Hadis");
    } else if (h.sources && h.sources.length > 0) {
      title = h.sources[0];
    }
    
    // Get brief translation snippet
    let transSnippet = h.terjemah || "";
    if (transSnippet.length > 65) {
      transSnippet = transSnippet.substring(0, 62) + '...';
    }
    
    // Get brief Arabic snippet (first 5 words)
    let arWords = h.arabic.trim().split(/\s+/);
    let arSnippet = arWords.slice(0, 5).join(' ');
    if (arWords.length > 5) arSnippet += '...';
    
    const icons = ['📖', '✨', '✦', '📜'];
    const icon = icons[index % icons.length];
    
    const searchVal = h.sources && h.sources.length > 0 ? h.sources[0] : h.arabic.split(' ').slice(0, 3).join(' ');
    const escapedSearchVal = escapeJsString(searchVal);
    
    return `
      <div class="quick-card" onclick="quickSearch('${escapedSearchVal}', '${h.id}')">
        <div class="qc-icon">${icon}</div>
        <div class="qc-title">${title}</div>
        <div class="qc-desc" style="font-size: 11px; color: var(--apple-grey); margin-top: 4px; line-height: 1.45; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">${transSnippet}</div>
        <div class="qc-arabic" style="margin-top: auto; padding-top: 8px; font-size: 12.5px; font-weight: 500; opacity: 0.8; letter-spacing: -0.01em;">${arSnippet}</div>
      </div>
    `;
  }).join('');
}

// ==========================================================================
// INTERACTIVE MUSTHALAH SIMULATOR LOGIC
// ==========================================================================
const MUSTHALAH_DATA = {
  muttasil: {
    title: "Muttasil (مُتَّصِل) — Bersambung",
    statusClass: "b-sahih",
    statusText: "Sahih / Hasan",
    desc: "Rantai transmisi yang bersambung tanpa terputus sama sekali dari awal hingga akhir. Setiap perawi mendengar/menerima langsung dari guru sebelum dirinya. Ini adalah salah satu syarat utama hadis dinilai shahih/hasan.",
    nodes: {
      rasul: { active: true },
      conn1: { active: true },
      sahabat: { active: true, label: "Sahabat Nabi (الصحابي)", sub: "Mendengar langsung" },
      conn2: { active: true },
      tabiin: { active: true, label: "Tabi'in (التابعي)", sub: "Mendengar dari Sahabat" },
      conn3: { active: true },
      tabiut: { active: true, label: "Tabi'ut Tabi'in", sub: "Mendengar dari Tabi'in" },
      conn4: { active: true },
      imam: { active: true }
    }
  },
  mursal: {
    title: "Mursal (مُرْسَل) — Putus Sahabat",
    statusClass: "b-dhaif",
    statusText: "Dha'if (Lemah)",
    desc: "Hadis yang gugur sanadnya di tingkat Sahabat. Tabi'in langsung meriwayatkan dari Rasulullah ﷺ tanpa menyebutkan Sahabat perantaranya. Karena identitas perantara tidak diketahui, statusnya dihukumi Dha'if.",
    nodes: {
      rasul: { active: true },
      conn1: { active: false },
      sahabat: { active: false, label: "? Gugur (Mursal)", sub: "Mata rantai hilang" },
      conn2: { active: false },
      tabiin: { active: true, label: "Tabi'in (التابعي)", sub: "Mengaku dengar dari Nabi" },
      conn3: { active: true },
      tabiut: { active: true, label: "Tabi'ut Tabi'in", sub: "Mendengar dari Tabi'in" },
      conn4: { active: true },
      imam: { active: true }
    }
  },
  muallaq: {
    title: "Mu'allaq (مُعَلَّق) — Putus Awal",
    statusClass: "b-dhaif",
    statusText: "Dha'if (Lemah)",
    desc: "Hadis yang digugurkan satu atau lebih perawi dari awal sanad secara berurutan (dari sisi Imam penyusun kitab). Misalnya, Imam langsung menulis 'Sabda Rasulullah ﷺ...', membuang gurunya sendiri dari catatan sanad.",
    nodes: {
      rasul: { active: true },
      conn1: { active: true },
      sahabat: { active: true, label: "Sahabat Nabi (الصحابي)", sub: "Mendengar langsung" },
      conn2: { active: false },
      tabiin: { active: false, label: "? Gugur (Mu'allaq)", sub: "Perawi hilang" },
      conn3: { active: false },
      tabiut: { active: false, label: "? Gugur (Mu'allaq)", sub: "Perawi hilang" },
      conn4: { active: false },
      imam: { active: true }
    }
  },
  munqati: {
    title: "Munqati' (مُنْقَطِع) — Putus Tengah",
    statusClass: "b-dhaif",
    statusText: "Dha'if (Lemah)",
    desc: "Hadis yang gugur satu perawi di tengah-tengah sanad pada posisi mana pun, atau gugur beberapa perawi namun tidak berturut-turut. Gugurnya perawi di tengah sanad menyebabkan ketiadaan jaminan kesinambungan transmisi.",
    nodes: {
      rasul: { active: true },
      conn1: { active: true },
      sahabat: { active: true, label: "Sahabat Nabi (الصحابي)", sub: "Mendengar langsung" },
      conn2: { active: true },
      tabiin: { active: false, label: "? Gugur (Munqati')", sub: "Mata rantai terputus" },
      conn3: { active: false },
      tabiut: { active: true, label: "Tabi'ut Tabi'in", sub: "Meriwayatkan dari (?)" },
      conn4: { active: true },
      imam: { active: true }
    }
  },
  mudhal: {
    title: "Mu'dhal (مُعْضَل) — Putus Beruntun",
    statusClass: "b-dhaif",
    statusText: "Dha'if (Sangat Lemah)",
    desc: "Hadis yang gugur dua atau lebih perawinya dalam rantai sanad secara berturut-turut di bagian mana pun. Kehilangan lebih dari satu perawi secara beruntun membuatnya sangat lemah karena beratnya keraguan atas integritas transmisi.",
    nodes: {
      rasul: { active: true },
      conn1: { active: true },
      sahabat: { active: true, label: "Sahabat Nabi (الصحابي)", sub: "Mendengar langsung" },
      conn2: { active: false },
      tabiin: { active: false, label: "? Gugur (Mu'dhal)", sub: "Gugur Berurutan 1" },
      conn3: { active: false },
      tabiut: { active: false, label: "? Gugur (Mu'dhal)", sub: "Gugur Berurutan 2" },
      conn4: { active: false },
      imam: { active: true }
    }
  }
};

function selectMusthalahTerm(term, btn) {
  const data = MUSTHALAH_DATA[term];
  if (!data) return;
  
  // Highlight active button
  document.querySelectorAll('.musthalah-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  
  // Update info panel
  document.getElementById('musthalah-title').textContent = data.title;
  const badge = document.getElementById('musthalah-status-badge');
  badge.textContent = data.statusText;
  badge.className = 'badge ' + (data.statusClass);
  document.getElementById('musthalah-desc').textContent = data.desc;
  
  // Update nodes visually
  const updateNode = (id, state) => {
    const el = document.getElementById('sim-node-' + id);
    if (!el) return;
    if (state.active) {
      el.className = 'sim-node sim-node-connected';
    } else {
      el.className = 'sim-node sim-node-disconnected';
    }
    
    // Update labels if applicable
    const lbl = document.getElementById('sim-lbl-' + id);
    const sub = document.getElementById('sim-sub-' + id);
    if (lbl && state.label) lbl.textContent = state.label;
    if (sub && state.sub) sub.textContent = state.sub;
  };
  
  const updateConn = (id, state) => {
    const el = document.getElementById('sim-conn-' + id);
    if (!el) return;
    if (state.active) {
      el.className = 'sim-conn sim-conn-connected';
    } else {
      el.className = 'sim-conn sim-conn-disconnected';
    }
  };
  
  updateNode('rasul', data.nodes.rasul);
  updateConn('1', data.nodes.conn1);
  updateNode('sahabat', data.nodes.sahabat);
  updateConn('2', data.nodes.conn2);
  updateNode('tabiin', data.nodes.tabiin);
  updateConn('3', data.nodes.conn3);
  updateNode('tabiut', data.nodes.tabiut);
  updateConn('4', data.nodes.conn4);
  updateNode('imam', data.nodes.imam);
}

// ==========================================================================
// INPUT CONTROLLERS & KEYBOARD EVENTS
// ==========================================================================
function initializeApp() {
  initTheme();
  loadDynamicHadithsFromStorage();
  ['q-home', 'q-search'].forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.addEventListener('keydown', e => { 
        if (e.key === 'Enter') { 
          id === 'q-home' ? doSearch() : doSearchPage(); 
        } 
      });
      
      const clearBtn = document.getElementById(id + '-clear');
      
      // Auto Adjust alignment and direction based on character type
      el.addEventListener('input', e => {
        const val = e.target.value.trim();
        const isArabic = /[\u0600-\u06FF]/.test(val);
        if (isArabic) {
          e.target.style.direction = 'rtl';
          e.target.style.textAlign = 'right';
        } else {
          e.target.style.direction = 'ltr';
          e.target.style.textAlign = val ? 'left' : 'center';
        }
        
        // Show/hide clear button
        if (clearBtn) {
          clearBtn.style.display = val ? 'flex' : 'none';
        }
        
        // If empty on search page, clear results and render search history
        if (!val && id === 'q-search') {
          const resContainer = document.getElementById('results-container');
          if (resContainer) {
            resContainer.innerHTML = '';
          }
          const countBar = document.getElementById('search-count-bar');
          if (countBar) countBar.style.display = 'none';
          renderSearchHistory();
        }
      });
    }
  });
  
  // Initialize Trivia System
  shuffleTrivia();
  startTriviaRotation();
  
  // Load local hadis database
  loadHadisDatabase();
  
  // Register PWA Service Worker
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('sw.js')
        .then(reg => console.log('ServiceWorker registered:', reg.scope))
        .catch(err => console.error('ServiceWorker registration failed:', err));
    });
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeApp);
} else {
  initializeApp();
}

// ==========================================================================
// PWA INSTALL BANNER LOGIC & UTILITIES
// ==========================================================================
let deferredPrompt;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e;
  const container = document.getElementById('pwa-install-container');
  if (container) {
    container.style.display = 'flex';
  }
});

window.addEventListener('appinstalled', (evt) => {
  console.log('Saung Hadis was installed.');
  const container = document.getElementById('pwa-install-container');
  if (container) {
    container.style.display = 'none';
  }
  showToast('Saung Hadis berhasil dipasang di perangkat Anda!');
});

function installPWA() {
  if (!deferredPrompt) {
    showToast('Instalasi tidak tersedia atau aplikasi sudah terpasang.');
    return;
  }
  deferredPrompt.prompt();
  deferredPrompt.userChoice.then((choiceResult) => {
    if (choiceResult.outcome === 'accepted') {
      console.log('User accepted the install prompt');
    } else {
      console.log('User dismissed the install prompt');
    }
    deferredPrompt = null;
  });
}

// ==========================================================================
// TEXT-TO-SPEECH (TTS) ARABIC AUDIO PLAYER
// ==========================================================================
let isSpeaking = false;
let speakingHadithId = null;

function toggleSpeech(hadithId) {
  const h = findHadith(hadithId);
  if (!h) return;

  const speakerBtn = document.querySelector(`.tts-btn`);

  if (isSpeaking && speakingHadithId === hadithId) {
    window.speechSynthesis.cancel();
    isSpeaking = false;
    speakingHadithId = null;
    if (speakerBtn) {
      speakerBtn.classList.remove('active');
      speakerBtn.querySelector('.tts-icon').innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
          <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
        </svg>
      `;
    }
    showToast('Pembacaan matan dihentikan.');
    return;
  }

  if (isSpeaking) {
    window.speechSynthesis.cancel();
    document.querySelectorAll('.tts-btn').forEach(btn => {
      btn.classList.remove('active');
      const icon = btn.querySelector('.tts-icon');
      if (icon) {
        icon.innerHTML = `
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
            <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
          </svg>
        `;
      }
    });
  }

  const textToSpeak = h.arabic;
  const utterance = new SpeechSynthesisUtterance(textToSpeak);
  
  const voices = window.speechSynthesis.getVoices();
  const arVoice = voices.find(voice => voice.lang.startsWith('ar'));
  if (arVoice) {
    utterance.voice = arVoice;
  }
  utterance.lang = 'ar-SA';
  utterance.rate = 0.85;

  utterance.onend = () => {
    isSpeaking = false;
    speakingHadithId = null;
    if (speakerBtn) {
      speakerBtn.classList.remove('active');
      speakerBtn.querySelector('.tts-icon').innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
          <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
        </svg>
      `;
    }
  };

  utterance.onerror = (e) => {
    console.error('TTS error:', e);
    isSpeaking = false;
    speakingHadithId = null;
    if (speakerBtn) {
      speakerBtn.classList.remove('active');
      speakerBtn.querySelector('.tts-icon').innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
          <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
        </svg>
      `;
    }
    showToast('Gagal memutar audio di peramban ini.');
  };

  isSpeaking = true;
  speakingHadithId = hadithId;
  window.speechSynthesis.speak(utterance);

  if (speakerBtn) {
    speakerBtn.classList.add('active');
    speakerBtn.querySelector('.tts-icon').innerHTML = `
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <rect x="4" y="4" width="16" height="16" rx="2" ry="2"></rect>
        <line x1="9" y1="9" x2="15" y2="15"></line>
        <line x1="15" y1="9" x2="9" y2="15"></line>
      </svg>
    `;
  }
  showToast('Membacakan matan Arab hadis...');
}

if (typeof window !== 'undefined' && window.speechSynthesis) {
  window.speechSynthesis.getVoices();
}

// ==========================================================================
// SEARCH HISTORY (RIWAYAT PENCARIAN) LOGIC
// ==========================================================================
function saveSearchQuery(q) {
  if (!q || !q.trim()) return;
  let history = safeGetLocalStorage('saung_hadis_search_history') || [];
  if (typeof history === 'string') {
    try { history = JSON.parse(history); } catch (e) { history = []; }
  }
  if (!Array.isArray(history)) history = [];
  
  const queryTrimmed = q.trim();
  history = history.filter(item => item.toLowerCase() !== queryTrimmed.toLowerCase());
  history.unshift(queryTrimmed);
  
  if (history.length > 5) {
    history = history.slice(0, 5);
  }
  
  safeSetLocalStorage('saung_hadis_search_history', JSON.stringify(history));
}

function renderSearchHistory() {
  const container = document.getElementById('results-container');
  if (!container) return;

  let history = safeGetLocalStorage('saung_hadis_search_history') || [];
  if (typeof history === 'string') {
    try { history = JSON.parse(history); } catch (e) { history = []; }
  }
  if (!Array.isArray(history)) history = [];

  if (history.length === 0) {
    container.innerHTML = `
      <div class="empty">
        <div class="empty-icon">🔍</div>
        <h3>Mulai Pencarian Takhrij</h3>
        <p>Ketik kata kunci potongan hadis atau nama sahabat dalam bahasa Arab maupun terjemahan Indonesia di kolom atas.</p>
      </div>
    `;
    return;
  }

  const chipsHtml = history.map(q => {
    return `<button class="history-chip" onclick="quickHistorySearch('${escapeJsString(q)}')">${escapeHtml(q)}</button>`;
  }).join('');

  container.innerHTML = `
    <div class="empty" style="padding-top: 2.5rem;">
      <div class="empty-icon">🔍</div>
      <h3>Saung Hadis</h3>
      <p style="margin-bottom: 2rem;">Ketik kata kunci potongan hadis dalam bahasa Arab maupun Indonesia di kolom atas.</p>
      
      <div class="history-wrap" style="max-width: 500px; margin: 0 auto; text-align: center;">
        <div style="font-size: 11px; font-weight: 700; color: var(--apple-grey); margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.08em; opacity: 0.8;">Pencarian Terkini</div>
        <div style="display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-bottom: 20px;">
          ${chipsHtml}
        </div>
        <button class="clear-history-btn" onclick="clearSearchHistory()" style="background: none; border: none; font-size: 11px; font-weight: 600; color: #e74c3c; cursor: pointer; text-decoration: underline; transition: opacity 0.2s ease;">✕ Hapus Riwayat</button>
      </div>
    </div>
  `;
}

function quickHistorySearch(q) {
  const searchInput = document.getElementById('q-search');
  if (searchInput) {
    searchInput.value = q;
    const clearBtn = document.getElementById('q-search-clear');
    if (clearBtn) clearBtn.style.display = 'flex';
    
    const isArabic = /[\u0600-\u06FF]/.test(q);
    if (isArabic) {
      searchInput.style.direction = 'rtl';
      searchInput.style.textAlign = 'right';
    } else {
      searchInput.style.direction = 'ltr';
      searchInput.style.textAlign = 'left';
    }
  }
  runSearch(q);
}

function clearSearchHistory() {
  safeSetLocalStorage('saung_hadis_search_history', JSON.stringify([]));
  renderSearchHistory();
  showToast('Riwayat pencarian dihapus.');
}

// ==========================================================================
// CLEAR INPUT BUTTONS SUPPORT
// ==========================================================================
function clearSearchInput(inputId) {
  const el = document.getElementById(inputId);
  if (!el) return;
  el.value = '';
  el.style.direction = 'ltr';
  el.style.textAlign = 'center';
  
  const clearBtn = document.getElementById(inputId + '-clear');
  if (clearBtn) clearBtn.style.display = 'none';

  if (inputId === 'q-search') {
    const resContainer = document.getElementById('results-container');
    if (resContainer) {
      resContainer.innerHTML = '';
    }
    const countBar = document.getElementById('search-count-bar');
    if (countBar) countBar.style.display = 'none';
    renderSearchHistory();
  }
  
  el.focus();
}

// ==========================================================================
// CUSTOM SANAD COMPOSER & VISUALIZER FEATURES
// ==========================================================================
let composerChains = [
  {
    name: "Jalur 1",
    rawis: [
      { name_translit: "Yaḥyā bin Bukayr", name_ar: "يحيى بن بكير", role: "Imam / Mushannif", status: "tsiqah" },
      { name_translit: "Al-Layth bin Sa'd", name_ar: "الليث بن سعد", role: "Tabi'ut Tabi'in", status: "tsiqah" },
      { name_translit: "Uqayl bin Khalid", name_ar: "عقيل بن خالد", role: "Tabi'in", status: "tsiqah" },
      { name_translit: "Ibn Shihab al-Zuhri", name_ar: "ابن شهاب الزهري", role: "Tabi'in", status: "tsiqah" },
      { name_translit: "Urwah bin al-Zubayr", name_ar: "عروة بن الزبير", role: "Tabi'in", status: "tsiqah" },
      { name_translit: "Aishah bint Abi Bakr", name_ar: "عائشة بنت أبي بكر", role: "Sahabat Nabi (الصحabi)", status: "ma'shum" }
    ]
  }
];
let activeChainIndex = 0;

// Lapisan kompatibilitas ke belakang
Object.defineProperty(window, 'composerRawis', {
  get() {
    return composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];
  },
  set(val) {
    if (composerChains[activeChainIndex]) {
      composerChains[activeChainIndex].rawis = val;
    } else {
      composerChains[0] = { name: "Jalur 1", rawis: val };
    }
  },
  configurable: true
});

function initComposerPage() {
  renderChainTabs();
  renderComposerNodes();
  renderComposerPreview();
}

function switchComposerTab(tabName) {
  // Tab links active state
  const tabs = document.querySelectorAll('.composer-tab-btn');
  tabs.forEach(btn => {
    btn.classList.remove('active');
    const clickAttr = btn.getAttribute('onclick') || '';
    if (clickAttr.includes(`'${tabName}'`)) {
      btn.classList.add('active');
    }
  });

  // Tab content active state
  const contents = document.querySelectorAll('.composer-tab-content');
  contents.forEach(c => c.classList.remove('active'));
  
  const target = document.getElementById('comp-tab-' + tabName);
  if (target) {
    target.classList.add('active');
  }

  if (tabName === 'json') {
    document.getElementById('comp-json-input').value = JSON.stringify(composerChains, null, 2);
  }
}

function renderChainTabs() {
  const container = document.getElementById('composer-chain-tabs');
  if (!container) return;

  let html = '';
  composerChains.forEach((chain, idx) => {
    const isActive = idx === activeChainIndex;
    html += `
      <button class="chain-tab-btn ${isActive ? 'active' : ''}" onclick="selectComposerChain(${idx})" style="display: inline-flex; align-items: center; gap: 6px;">
        <span onclick="renameComposerChain(${idx}, event)" title="Ubah Nama" style="cursor: pointer; opacity: 0.8; font-size: 11px;">✏️</span>
        <span style="cursor: pointer;">${escapeHtml(chain.name)}</span>
        ${composerChains.length > 1 ? `<span onclick="deleteComposerChain(${idx}, event)" title="Hapus Jalur" style="color: #e74c3c; font-weight: bold; margin-left: 4px; cursor: pointer; font-size: 11px;">✕</span>` : ''}
      </button>
    `;
  });

  html += `
    <button class="chain-tab-add-btn" onclick="addComposerChain()">
      <span>➕ Tambah Jalur</span>
    </button>
  `;

  container.innerHTML = html;
}

function selectComposerChain(index) {
  activeChainIndex = index;
  renderChainTabs();
  renderComposerNodes();
  renderComposerPreview();
}

function addComposerChain() {
  const activeChain = composerChains[activeChainIndex];
  const newRawis = JSON.parse(JSON.stringify(activeChain ? activeChain.rawis : []));
  const newName = `Jalur ${composerChains.length + 1}`;
  composerChains.push({
    name: newName,
    rawis: newRawis
  });
  activeChainIndex = composerChains.length - 1;
  renderChainTabs();
  renderComposerNodes();
  renderComposerPreview();
  showToast(`Jalur baru "${newName}" berhasil ditambahkan (duplikasi dari ${activeChain ? activeChain.name : 'aktif'}).`);
}

function deleteComposerChain(index, event) {
  if (event) event.stopPropagation();
  if (composerChains.length <= 1) {
    showToast('Harus menyisakan minimal satu jalur sanad.');
    return;
  }
  const deletedName = composerChains[index].name;
  composerChains.splice(index, 1);
  if (activeChainIndex >= composerChains.length) {
    activeChainIndex = composerChains.length - 1;
  }
  renderChainTabs();
  renderComposerNodes();
  renderComposerPreview();
  showToast(`Jalur "${deletedName}" berhasil dihapus.`);
}

function renameComposerChain(index, event) {
  if (event) event.stopPropagation();
  const currentName = composerChains[index].name;
  const newName = prompt("Masukkan nama baru untuk jalur ini:", currentName);
  if (newName && newName.trim() && newName.trim() !== currentName) {
    composerChains[index].name = newName.trim();
    renderChainTabs();
    renderComposerPreview();
  }
}

function renderComposerNodes() {
  const container = document.getElementById('comp-node-list');
  if (!container) return;

  const rawis = composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];

  if (rawis.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 2rem; color: var(--apple-grey);">
        Belum ada perawi. Tambahkan perawi secara manual atau melalui parser teks.
      </div>
    `;
    return;
  }

  container.innerHTML = rawis.map((r, idx) => {
    return `
      <div class="composer-node-row">
        <div class="composer-row-header">
          <span>Perawi #${idx + 1}</span>
          <button class="composer-node-delete-btn" onclick="deleteComposerNode(${idx})">✕ Hapus</button>
        </div>
        <div class="composer-row-inputs">
          <div>
            <label style="font-size: 11px; color: var(--apple-grey); display: block; margin-bottom: 4px;">Nama Latin / Translit</label>
            <input class="composer-input" type="text" value="${escapeHtml(r.name_translit || '')}" oninput="updateComposerNodeValue(${idx}, 'name_translit', this.value)" placeholder="Ejaan Latin...">
          </div>
          <div>
            <label style="font-size: 11px; color: var(--apple-grey); display: block; margin-bottom: 4px;">Nama Arab (Opsional)</label>
            <input class="composer-input arabic" type="text" value="${escapeHtml(r.name_ar || '')}" oninput="updateComposerNodeValue(${idx}, 'name_ar', this.value)" placeholder="اسم الراوي..." style="direction: rtl; text-align: right;">
          </div>
        </div>
        <div class="composer-row-inputs" style="margin-top: 6px;">
          <div>
            <label style="font-size: 11px; color: var(--apple-grey); display: block; margin-bottom: 4px;">Generasi / Peran</label>
            <select class="composer-select" onchange="updateComposerNodeValue(${idx}, 'role', this.value)">
              <option value="Imam / Mushannif" ${r.role === 'Imam / Mushannif' ? 'selected' : ''}>Imam / Mushannif</option>
              <option value="Perawi Antara" ${r.role === 'Perawi Antara' ? 'selected' : ''}>Perawi Antara</option>
              <option value="Tabi'ut Tabi'in" ${r.role === "Tabi'ut Tabi'in" ? 'selected' : ''}>Tabi'ut Tabi'in</option>
              <option value="Tabi'in (التابعي)" ${r.role === "Tabi'in (التابعي)" || r.role === "Tabi'in" ? 'selected' : ''}>Tabi'in (التابعي)</option>
              <option value="Sahabat Nabi (الصحabi)" ${r.role === "Sahabat Nabi (الصحabi)" || r.role === "Sahabat Nabi (الصحabi)" || r.role === "Sahabat Nabi (الصحابي)" || r.role === "Sahabat" ? 'selected' : ''}>Sahabat Nabi (الصحabi)</option>
              <option value="Sumber Wahyu" ${r.role === 'Sumber Wahyu' ? 'selected' : ''}>Sumber Wahyu</option>
            </select>
          </div>
          <div>
            <label style="font-size: 11px; color: var(--apple-grey); display: block; margin-bottom: 4px;">Kredibilitas / Status</label>
            <select class="composer-select" onchange="updateComposerNodeValue(${idx}, 'status', this.value)">
              <option value="tsiqah" ${r.status === 'tsiqah' ? 'selected' : ''}>Tsiqah (Sangat Kredibel)</option>
              <option value="shaduq" ${r.status === 'shaduq' ? 'selected' : ''}>Shaduq (Jujur)</option>
              <option value="sahabat" ${r.status === 'sahabat' ? 'selected' : ''}>Sahabat Nabi</option>
              <option value="ma'shum" ${r.status === "ma'shum" || r.status === 'mashum' ? 'selected' : ''}>Ma'shum (Rasulullah ﷺ)</option>
              <option value="dhaif" ${r.status === 'dhaif' ? 'selected' : ''}>Dha'if (Lemah)</option>
              <option value="maudu" ${r.status === 'maudu' ? 'selected' : ''}>Mawdu' (Palsu / Ditolak)</option>
            </select>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function addComposerNode(index = null) {
  const rawis = composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];
  const newNode = { name_translit: "Perawi Baru", name_ar: "", role: "Perawi Antara", status: "tsiqah" };
  if (index === null) {
    rawis.push(newNode);
  } else {
    rawis.splice(index, 0, newNode);
  }
  renderComposerNodes();
  renderComposerPreview();
}

function deleteComposerNode(index) {
  const rawis = composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];
  rawis.splice(index, 1);
  renderComposerNodes();
  renderComposerPreview();
}

function updateComposerNodeValue(index, field, value) {
  const rawis = composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];
  if (rawis[index]) {
    rawis[index][field] = value;
    renderComposerPreview();
  }
}

function renderComposerPreview() {
  const container = document.getElementById('comp-tree-preview');
  if (!container) return;

  // 1. Gather unique nodes and their layout levels
  let uniqueNodes = {};
  let maxChainLength = 0;

  composerChains.forEach(chain => {
    if (chain.rawis.length > maxChainLength) {
      maxChainLength = chain.rawis.length;
    }
  });

  if (maxChainLength === 0) {
    container.innerHTML = `
      <div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--apple-grey);">
        Masukkan perawi untuk melihat visualisasi
      </div>
    `;
    return;
  }

  composerChains.forEach(chain => {
    const len = chain.rawis.length;
    chain.rawis.forEach((r, idx) => {
      const name = (r.name_translit || "").trim();
      if (!name) return; // Skip empty perawi
      const key = normalizeIndonesian(name);
      const distanceFromEnd = len - 1 - idx;

      if (!uniqueNodes[key]) {
        uniqueNodes[key] = {
          name_translit: r.name_translit,
          name_ar: r.name_ar,
          role: r.role,
          status: r.status,
          maxDistance: distanceFromEnd
        };
      } else {
        if (distanceFromEnd > uniqueNodes[key].maxDistance) {
          uniqueNodes[key].maxDistance = distanceFromEnd;
        }
        if (!uniqueNodes[key].name_ar && r.name_ar) {
          uniqueNodes[key].name_ar = r.name_ar;
        }
      }
    });
  });

  const nodeList = Object.keys(uniqueNodes).map(key => {
    const node = uniqueNodes[key];
    node.level = maxChainLength - 1 - node.maxDistance;
    node.key = key;
    return node;
  });

  // Group nodes by level
  let levels = [];
  for (let i = 0; i < maxChainLength; i++) {
    levels.push([]);
  }
  nodeList.forEach(node => {
    if (node.level >= 0 && node.level < maxChainLength) {
      levels[node.level].push(node);
    }
  });

  // Filter out empty levels to keep the layout tight
  levels = levels.filter(lvl => lvl.length > 0);
  const totalLevels = levels.length;

  // 2. Compute coordinates (x, y) for each node
  const nodeWidth = 220;
  const nodeHeight = 72;
  const horizontalSpacing = 30;
  const verticalSpacing = 60;
  const paddingX = 20;
  const paddingY = 20;

  // Find max row width to define container dimensions
  let maxRowWidth = 0;
  levels.forEach(lvl => {
    const rowWidth = lvl.length * nodeWidth + (lvl.length - 1) * horizontalSpacing;
    if (rowWidth > maxRowWidth) maxRowWidth = rowWidth;
  });

  const containerWidth = maxRowWidth + paddingX * 2;
  const containerHeight = totalLevels * nodeHeight + (totalLevels - 1) * verticalSpacing + paddingY * 2;

  // Calculate positions
  levels.forEach((lvl, lvlIdx) => {
    const rowWidth = lvl.length * nodeWidth + (lvl.length - 1) * horizontalSpacing;
    const startX = (containerWidth - rowWidth) / 2;
    lvl.forEach((node, nodeIdx) => {
      node.x = startX + nodeIdx * (nodeWidth + horizontalSpacing);
      node.y = paddingY + lvlIdx * (nodeHeight + verticalSpacing);
    });
  });

  // Map keys back to nodes for fast lookup of positions
  let nodePosMap = {};
  nodeList.forEach(node => {
    nodePosMap[node.key] = node;
  });

  // 3. Find unique connections (edges)
  let edges = {};
  composerChains.forEach(chain => {
    for (let i = 0; i < chain.rawis.length - 1; i++) {
      const parent = chain.rawis[i];
      const child = chain.rawis[i+1];
      const parentKey = normalizeIndonesian(parent.name_translit || "").trim();
      const childKey = normalizeIndonesian(child.name_translit || "").trim();
      if (parentKey && childKey && parentKey !== childKey) {
        const edgeKey = `${parentKey}->${childKey}`;
        edges[edgeKey] = { from: parentKey, to: childKey };
      }
    }
  });

  // 4. Build HTML & SVG
  let html = `
    <div id="composer-tree-dag" style="position: relative; width: ${containerWidth}px; height: ${containerHeight}px; margin: 0 auto;">
      <!-- SVG Overlay for connections -->
      <svg style="position: absolute; left: 0; top: 0; width: 100%; height: 100%; pointer-events: none; overflow: visible;">
        <defs>
          <marker id="comp-arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#2ecc71" />
          </marker>
        </defs>
  `;

  // Draw paths
  Object.values(edges).forEach(edge => {
    const parentNode = nodePosMap[edge.from];
    const childNode = nodePosMap[edge.to];
    if (parentNode && childNode) {
      const x1 = parentNode.x + nodeWidth / 2;
      const y1 = parentNode.y + nodeHeight;
      const x2 = childNode.x + nodeWidth / 2;
      const y2 = childNode.y;
      
      // Beautiful Bezier Curve
      html += `
        <path d="M ${x1} ${y1} C ${x1} ${(y1 + y2) / 2}, ${x2} ${(y1 + y2) / 2}, ${x2} ${y2}" 
              stroke="#2ecc71" 
              stroke-width="2.5" 
              fill="none" 
              opacity="0.85"
              marker-end="url(#comp-arrow)" />
      `;
    }
  });

  html += `</svg>`;

  // Draw Nodes
  nodeList.forEach(node => {
    const cleanNameTr = (node.name_translit || "").replace(/'/g, "\\'");
    const cleanNameAr = (node.name_ar || "").replace(/'/g, "\\'");
    const cleanRole = (node.role || "").replace(/'/g, "\\'");
    const cleanStatus = (node.status || "").replace(/'/g, "\\'");

    // Determine the border color class
    const borderClass = getCredNodeClass(node.status);

    html += `
      <div class="rawi-node ${borderClass}-border" 
           onclick="event.stopPropagation(); showRawiDetail('${cleanNameTr}', '${cleanNameAr}', '${cleanRole}', '${cleanStatus}')"
           style="position: absolute; left: ${node.x}px; top: ${node.y}px; width: ${nodeWidth}px; height: ${nodeHeight}px; padding: 8px 12px; font-size: 12px; box-sizing: border-box; display: flex; flex-direction: column; justify-content: space-between; margin: 0; gap: 4px; z-index: 10;">
        <div style="display: flex; justify-content: space-between; align-items: center; width: 100%; gap: 6px;">
          <span style="font-weight: bold; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 105px;" title="${escapeHtml(node.name_translit || '---')}">&nbsp;${escapeHtml(node.name_translit || '---')}</span>
          <span class="arabic" style="font-size: 13px; font-weight: bold; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 85px; direction: rtl; text-align: right;" title="${escapeHtml(node.name_ar || '')}">${escapeHtml(node.name_ar || '')}</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; width: 100%; font-size: 10px; color: var(--apple-grey);">
          <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 110px;">${escapeHtml(node.role)}</span>
          <span class="${getCredNodeClass(node.status)}" style="font-weight: bold; font-size: 9px; text-transform: uppercase;">${getCredLabel(node.status)}</span>
        </div>
      </div>
    `;
  });

  html += `</div>`;
  container.innerHTML = html;
}

async function romanizeAllComposerNodes() {
  const rawis = composerChains[activeChainIndex] ? composerChains[activeChainIndex].rawis : [];
  if (rawis.length === 0) {
    showToast('Tidak ada data perawi untuk diromanisasi.');
    return;
  }
  let count = 0;
  showToast('🤖 Mengirim nama-nama Arab ke API Romanisasi...');
  
  for (let i = 0; i < rawis.length; i++) {
    const r = rawis[i];
    if (r.name_ar && !r.name_translit) {
      const transliterated = await getRomanization(r.name_ar);
      if (transliterated) {
        rawis[i].name_translit = transliterated;
        count++;
      }
    }
  }
  
  renderComposerNodes();
  renderComposerPreview();
  showToast(`🤖 Selesai! Berhasil menerjemahkan ${count} nama perawi.`);
}

function parseSanadFromTextInput() {
  const text = document.getElementById('comp-text-input').value;
  if (!text.trim()) {
    showToast('Teks input kosong.');
    return;
  }
  
  const parsed = parseSanadText(text);
  if (parsed.length === 0) {
    showToast('Gagal mendeteksi perawi dari teks.');
    return;
  }
  
  const asNew = document.getElementById('comp-text-as-new') && document.getElementById('comp-text-as-new').checked;
  if (asNew) {
    const newName = `Jalur ${composerChains.length + 1}`;
    composerChains.push({
      name: newName,
      rawis: parsed
    });
    activeChainIndex = composerChains.length - 1;
    showToast(`✨ Berhasil mengekstrak ${parsed.length} perawi sebagai jalur baru "${newName}".`);
  } else {
    composerChains[activeChainIndex].rawis = parsed;
    showToast(`✨ Berhasil mengekstrak ${parsed.length} perawi ke "${composerChains[activeChainIndex].name}".`);
  }
  
  renderChainTabs();
  renderComposerNodes();
  renderComposerPreview();
  switchComposerTab('manual');
}

function clearComposerInput() {
  document.getElementById('comp-text-input').value = '';
}

function loadSanadFromJSONInput() {
  const jsonText = document.getElementById('comp-json-input').value;
  try {
    const parsed = JSON.parse(jsonText);
    if (Array.isArray(parsed)) {
      if (parsed.length > 0 && parsed[0].rawis && Array.isArray(parsed[0].rawis)) {
        composerChains = parsed;
      } else {
        composerChains = [{ name: "Jalur 1", rawis: parsed }];
      }
      activeChainIndex = 0;
      renderChainTabs();
      renderComposerNodes();
      renderComposerPreview();
      showToast('JSON Sanad berhasil dimuat.');
    } else {
      showToast('Format JSON harus berupa array.');
    }
  } catch (e) {
    showToast('Gagal memproses kode JSON: ' + e.message);
  }
}

function copyComposerJSON() {
  const textarea = document.getElementById('comp-json-input');
  textarea.value = JSON.stringify(composerChains, null, 2);
  textarea.select();
  document.execCommand('copy');
  showToast('Kode JSON berhasil disalin ke papan klip.');
}function parseSanadText(text) {
  const cleanText = text.trim();
  if (!cleanText) return [];
  
  const isArabic = /[\u0600-\u06FF]/.test(cleanText);
  let rawis = [];
  
  if (isArabic) {
    let normalized = cleanText
      .replace(/حدثني/g, '|')
      .replace(/حدثنا/g, '|')
      .replace(/أخبرني/g, '|')
      .replace(/أخبرna/g, '|')
      .replace(/أخبرنا/g, '|')
      .replace(/أنبأنا/g, '|')
      .replace(/عن/g, '|')
      .replace(/سمع/g, '|')
      .replace(/يقول/g, '|')
      .replace(/قال/g, '|');
      
    const parts = normalized.split('|').map(s => s.trim()).filter(s => s.length > 2);
    parts.forEach((p, idx) => {
      let cleanName = p
        .replace(/أن\s+/, '')
        .replace(/أنه\s+/, '')
        .replace(/عبد\s+الله\s+بن/, 'عبد الله بن')
        .replace(/\s+/g, ' ')
        .trim();
        
      if (cleanName.includes("رسول الله") || cleanName.includes("النبي")) {
        rawis.push({
          name_translit: "Rasulullah ﷺ",
          name_ar: "رسول الله محمد ﷺ",
          role: "Sumber Wahyu",
          status: "ma'shum"
        });
      } else {
        rawis.push({
          name_translit: "", 
          name_ar: cleanName,
          role: "Perawi Antara",
          status: "tsiqah"
        });
      }
    });
  } else {
    let normalized = cleanText
      .replace(/menceritakan kepada kami/gi, '|')
      .replace(/mengabarkan kepada kami/gi, '|')
      .replace(/memberitakan kepada kami/gi, '|')
      .replace(/ia berkata:/gi, '|')
      .replace(/ia mendengar/gi, '|')
      .replace(/bahwa/gi, '|')
      .replace(/dari/gi, '|')
      .replace(/,/g, '|');
      
    const parts = normalized.split('|').map(s => s.trim()).filter(s => s.length > 3);
    parts.forEach((p, idx) => {
      let cleanName = p
        .replace(/bahwa\s+/i, '')
        .replace(/ia\s+/i, '')
        .replace(/\s+/g, ' ')
        .trim();
        
      if (cleanName.toLowerCase().includes("rasulullah") || cleanName.toLowerCase().includes("nabi")) {
        rawis.push({
          name_translit: "Nabi Muhammad ﷺ",
          name_ar: "رسول الله محمد ﷺ",
          role: "Sumber Wahyu",
          status: "ma'shum"
        });
      } else {
        rawis.push({
          name_translit: cleanName,
          name_ar: "", 
          role: "Perawi Antara",
          status: "tsiqah"
        });
      }
    });
  }
  
  if (rawis.length > 0) {
    for (let i = 0; i < rawis.length; i++) {
      if (rawis[i].name_translit.includes("Rasulullah") || rawis[i].name_translit.includes("Nabi") || rawis[i].name_ar.includes("رسول")) {
        rawis[i].role = "Sumber Wahyu";
        rawis[i].status = "ma'shum";
      } else if (i === 0) {
        rawis[i].role = "Imam / Mushannif";
      } else if (i === rawis.length - 1 || (rawis[i+1] && (rawis[i+1].role === "Sumber Wahyu"))) {
        rawis[i].role = "Sahabat Nabi (الصحابي)";
        rawis[i].status = "sahabat";
      } else if (i === 1) {
        rawis[i].role = "Tabi'ut Tabi'in";
      } else if (i === rawis.length - 2) {
        rawis[i].role = "Tabi'in (التابعي)";
      } else {
        rawis[i].role = "Perawi Antara";
      }
    }
  }
  
  return rawis;
}

function exportSanadToPNG() {
  // 1. Gather layout (same as renderComposerPreview)
  let uniqueNodes = {};
  let maxChainLength = 0;

  composerChains.forEach(chain => {
    if (chain.rawis.length > maxChainLength) {
      maxChainLength = chain.rawis.length;
    }
  });

  if (maxChainLength === 0) {
    showToast('Tidak ada data perawi untuk diunduh.');
    return;
  }

  composerChains.forEach(chain => {
    const len = chain.rawis.length;
    chain.rawis.forEach((r, idx) => {
      const name = (r.name_translit || "").trim();
      if (!name) return;
      const key = normalizeIndonesian(name);
      const distanceFromEnd = len - 1 - idx;

      if (!uniqueNodes[key]) {
        uniqueNodes[key] = {
          name_translit: r.name_translit,
          name_ar: r.name_ar,
          role: r.role,
          status: r.status,
          maxDistance: distanceFromEnd
        };
      } else {
        if (distanceFromEnd > uniqueNodes[key].maxDistance) {
          uniqueNodes[key].maxDistance = distanceFromEnd;
        }
        if (!uniqueNodes[key].name_ar && r.name_ar) {
          uniqueNodes[key].name_ar = r.name_ar;
        }
      }
    });
  });

  const nodeList = Object.keys(uniqueNodes).map(key => {
    const node = uniqueNodes[key];
    node.level = maxChainLength - 1 - node.maxDistance;
    node.key = key;
    return node;
  });

  let levels = [];
  for (let i = 0; i < maxChainLength; i++) {
    levels.push([]);
  }
  nodeList.forEach(node => {
    if (node.level >= 0 && node.level < maxChainLength) {
      levels[node.level].push(node);
    }
  });
  levels = levels.filter(lvl => lvl.length > 0);
  const totalLevels = levels.length;

  const nodeWidth = 240;
  const nodeHeight = 76;
  const horizontalSpacing = 36;
  const verticalSpacing = 60;
  const paddingX = 40;
  const paddingY = 40;

  let maxRowWidth = 0;
  levels.forEach(lvl => {
    const rowWidth = lvl.length * nodeWidth + (lvl.length - 1) * horizontalSpacing;
    if (rowWidth > maxRowWidth) maxRowWidth = rowWidth;
  });

  const canvasWidth = maxRowWidth + paddingX * 2;
  const canvasHeight = totalLevels * nodeHeight + (totalLevels - 1) * verticalSpacing + paddingY * 2;

  const canvas = document.createElement('canvas');
  canvas.width = canvasWidth;
  canvas.height = canvasHeight;
  const ctx = canvas.getContext('2d');

  // Background is transparent: We do NOT fill the background with solid color!

  // Calculate positions
  levels.forEach((lvl, lvlIdx) => {
    const rowWidth = lvl.length * nodeWidth + (lvl.length - 1) * horizontalSpacing;
    const startX = (canvasWidth - rowWidth) / 2;
    lvl.forEach((node, nodeIdx) => {
      node.x = startX + nodeIdx * (nodeWidth + horizontalSpacing);
      node.y = paddingY + lvlIdx * (nodeHeight + verticalSpacing);
    });
  });

  let nodePosMap = {};
  nodeList.forEach(node => {
    nodePosMap[node.key] = node;
  });

  // Gather edges
  let edges = {};
  composerChains.forEach(chain => {
    for (let i = 0; i < chain.rawis.length - 1; i++) {
      const parent = chain.rawis[i];
      const child = chain.rawis[i+1];
      const parentKey = normalizeIndonesian(parent.name_translit || "").trim();
      const childKey = normalizeIndonesian(child.name_translit || "").trim();
      if (parentKey && childKey && parentKey !== childKey) {
        const edgeKey = `${parentKey}->${childKey}`;
        edges[edgeKey] = { from: parentKey, to: childKey };
      }
    }
  });

  const isDark = document.body.classList.contains('dark-theme');

  // 1. Draw connection lines first (underneath nodes)
  Object.values(edges).forEach(edge => {
    const parentNode = nodePosMap[edge.from];
    const childNode = nodePosMap[edge.to];
    if (parentNode && childNode) {
      const x1 = parentNode.x + nodeWidth / 2;
      const y1 = parentNode.y + nodeHeight;
      const x2 = childNode.x + nodeWidth / 2;
      const y2 = childNode.y;

      ctx.strokeStyle = '#2ecc71';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.bezierCurveTo(x1, (y1 + y2) / 2, x2, (y1 + y2) / 2, x2, y2);
      ctx.stroke();

      // Draw arrowhead at (x2, y2)
      ctx.fillStyle = '#2ecc71';
      ctx.beginPath();
      ctx.moveTo(x2, y2);
      ctx.lineTo(x2 - 5, y2 - 8);
      ctx.lineTo(x2 + 5, y2 - 8);
      ctx.closePath();
      ctx.fill();
    }
  });

  // 2. Draw nodes
  nodeList.forEach(node => {
    const x = node.x;
    const y = node.y;

    // Card background: solid white or dark grey so text is readable on transparent background
    ctx.fillStyle = isDark ? '#1d1d1f' : '#ffffff';
    ctx.strokeStyle = isDark ? '#2c2c2e' : '#e5e5ea';

    const credClass = getCredNodeClass(node.status);
    if (credClass === 'c-sahih' || credClass === 'c-mashum') {
      ctx.strokeStyle = '#2ecc71';
    } else if (credClass === 'c-dhaif') {
      ctx.strokeStyle = '#e74c3c';
    } else if (credClass === 'c-shaduq') {
      ctx.strokeStyle = '#f1c40f';
    } else if (credClass === 'c-sahabat') {
      ctx.strokeStyle = '#b8860b';
    }

    ctx.lineWidth = 2.5;
    drawRoundedRect(ctx, x, y, nodeWidth, nodeHeight, 10);

    // Text drawing (Latin Name)
    ctx.textAlign = 'left';
    ctx.fillStyle = isDark ? '#ffffff' : '#000000';
    ctx.font = 'bold 12px sans-serif';
    // Trim string if it exceeds bounds
    let nameTr = node.name_translit || '---';
    if (ctx.measureText(nameTr).width > 120) {
      while (ctx.measureText(nameTr + '...').width > 120 && nameTr.length > 0) {
        nameTr = nameTr.slice(0, -1);
      }
      nameTr += '...';
    }
    ctx.fillText(nameTr, x + 12, y + 28);

    // Role text
    ctx.font = '10px sans-serif';
    ctx.fillStyle = isDark ? '#8e8e93' : '#86868b';
    let roleText = node.role || 'Perawi';
    if (ctx.measureText(roleText).width > 125) {
      while (ctx.measureText(roleText + '...').width > 125 && roleText.length > 0) {
        roleText = roleText.slice(0, -1);
      }
      roleText += '...';
    }
    ctx.fillText(roleText, x + 12, y + 48);

    // Arabic Name (Right aligned)
    ctx.textAlign = 'right';
    ctx.fillStyle = '#b8860b';
    ctx.font = 'bold 14px sans-serif';
    let nameAr = node.name_ar || '';
    if (nameAr) {
      if (ctx.measureText(nameAr).width > 90) {
        while (ctx.measureText(nameAr + '...').width > 90 && nameAr.length > 0) {
          nameAr = nameAr.slice(0, -1);
        }
        nameAr += '...';
      }
      ctx.fillText(nameAr, x + nodeWidth - 12, y + 28);
    }

    // Status Label
    ctx.font = 'bold 9px sans-serif';
    if (credClass === 'rc-tsiqah' || credClass === 'rc-mashum') {
      ctx.fillStyle = '#2ecc71';
    } else if (credClass === 'rc-dhaif') {
      ctx.fillStyle = '#dc3545';
    } else if (credClass === 'rc-shaduq') {
      ctx.fillStyle = isDark ? '#4da3ff' : '#0066cc';
    } else if (credClass === 'rc-sahabat') {
      ctx.fillStyle = isDark ? '#e5b842' : '#b8860b';
    } else {
      ctx.fillStyle = '#8e8e93';
    }
    ctx.fillText((getCredLabel(node.status) || 'Perawi').toUpperCase(), x + nodeWidth - 12, y + 48);
  });

  // Export
  const link = document.createElement('a');
  link.download = 'pohon_sanad_saung_hadis.png';
  link.href = canvas.toDataURL('image/png');
  link.click();
}
function drawRoundedRect(ctx, x, y, width, height, radius) {
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + width - radius, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
  ctx.lineTo(x + width, y + height - radius);
  ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  ctx.lineTo(x + radius, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
  ctx.stroke();
  ctx.fill();
}

// ==========================================================================
// DORAR.NET SYARAH & AI TRANSLATION INTEGRATION HELPERS
// ==========================================================================

window.switchSyarahTab = function(btn, tab) {
  const container = btn.closest('.syarah-source-body');
  if (!container) return;
  
  // Switch tab button styles using CSS classes
  container.querySelectorAll('.syarah-lang-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  
  // Switch panels visibility using CSS classes
  container.querySelectorAll('.syarah-panel').forEach(p => p.classList.remove('active'));
  const panel = container.querySelector('.syarah-panel-' + tab);
  if (panel) panel.classList.add('active');
};

window.toggleSyarahAccordion = function(btn) {
  const accordion = btn.closest('.syarah-accordion');
  if (!accordion) return;
  
  const isCollapsed = accordion.classList.contains('collapsed');
  accordion.classList.toggle('collapsed', !isCollapsed);
  accordion.classList.toggle('expanded', isCollapsed);
  
  const label = btn.querySelector('span');
  if (label) {
    label.textContent = isCollapsed ? 'Sembunyikan' : 'Tampilkan selengkapnya';
  }
};

window.retrySyarahTranslation = function(hadithId) {
  const dorarSyarahEl = document.getElementById('syarah-dorar-' + hadithId);
  if (!dorarSyarahEl) return;
  
  dorarSyarahEl.innerHTML = `
    <div class="syarah-loading">
      <div class="syarah-loading-spinner"></div>
      <span>Menerjemahkan ulang Syarah dari Dorar.net...</span>
    </div>
  `;
  
  const h = findHadith(hadithId);
  if (h) {
    window.fetchDorarSyarah(h, dorarSyarahEl, true);
  }
};

window.retryHadeethencSyarah = function(hadithId) {
  const el = document.getElementById('syarah-hadeethenc-' + hadithId);
  if (!el) return;
  
  el.innerHTML = `
    <div class="syarah-loading">
      <div class="syarah-loading-spinner"></div>
      <span>Menghubungkan ulang ke HadeethEnc.com...</span>
    </div>
  `;
  
  const h = findHadith(hadithId);
  if (h) {
    // Re-trigger loadExtraHadithInfo which will refetch HadeethEnc
    loadExtraHadithInfo(h);
  }
};

window.fetchDorarSyarah = function(h, el, forceRetry = false) {
  if (!h || !h.arabic) return;
  
  const cleanAr = normalizeArabic(h.arabic);
  const words = cleanAr.split(/\s+/).filter(w => w.length > 2);
  const query = words.slice(0, 8).join(' ');
  
  if (!query) {
    el.innerHTML = '<div class="syarah-empty">Tidak dapat mengidentifikasi teks hadis untuk mencari syarah.</div>';
    return;
  }
  
  const url = `/api/dorar?sharhQuery=${encodeURIComponent(query)}` + (forceRetry ? '&retry=true' : '');
  
  fetch(url)
    .then(res => {
      if (!res.ok) throw new Error("Gagal mengambil data syarah dari Dorar.net.");
      return res.json();
    })
    .then(data => {
      if (data.error && !data.sharh_ar && !data.sharh_id) {
        throw new Error(data.error);
      }
      
      if (!data.sharh_ar && !data.sharh_id) {
        el.innerHTML = '<div class="syarah-empty">Penjelasan syarah untuk riwayat ini belum tersedia.</div>';
        return;
      }
      
      const isGeminiSource = data.source === 'gemini-ai';
      
      // Case: Gemini AI generated syarah (no Arabic text, only Indonesian)
      if (isGeminiSource && data.sharh_id) {
        const escapedId = escapeHtml(data.sharh_id);
        const isLong = escapedId.length > 500;
        
        el.innerHTML = `
          <div class="syarah-accordion ${isLong ? 'collapsed' : 'expanded'}">
            <div class="syarah-accordion-content">
              <div class="syarah-text"><p>${escapedId}</p></div>
            </div>
            ${isLong ? `<button class="syarah-accordion-trigger" onclick="toggleSyarahAccordion(this)">
              <span>Tampilkan selengkapnya</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
            </button>` : ''}
          </div>
          <div class="syarah-meta">
            <span class="syarah-meta-item">🤖 Sumber: Gemini AI (Syarah Otomatis)</span>
            <span class="syarah-meta-item" style="font-style: italic;">Dorar.net tidak tersedia — syarah di-generate oleh AI</span>
          </div>
        `;
        return;
      }
      
      const escapedAr = data.sharh_ar ? escapeHtml(data.sharh_ar) : '';
      
      if (data.error || !data.sharh_id) {
        // Translation failed but we have Arabic text — show fallback with retry
        el.innerHTML = `
          <div class="syarah-retry-banner">
            <span>⚠️ Gagal menerjemahkan Syarah secara otomatis. Menampilkan teks Arab asli.</span>
            <button class="syarah-retry-btn" onclick="retrySyarahTranslation('${h.id}')">Coba Lagi</button>
          </div>
          <div class="syarah-arabic-text"><p>${escapedAr}</p></div>
        `;
        return;
      }
      
      const escapedId = escapeHtml(data.sharh_id);
      const isLong = escapedId.length > 500;
      
      // Render premium tabbed layout with CSS classes (Dorar source)
      el.innerHTML = `
        <div class="syarah-lang-tabs">
          <button class="syarah-lang-tab active" onclick="switchSyarahTab(this, 'indo')">Terjemahan Indonesia (AI)</button>
          <button class="syarah-lang-tab" onclick="switchSyarahTab(this, 'arab')">Teks Arab Asli</button>
        </div>
        <div class="syarah-panel syarah-panel-indo active">
          <div class="syarah-accordion ${isLong ? 'collapsed' : 'expanded'}">
            <div class="syarah-accordion-content">
              <div class="syarah-text"><p>${escapedId}</p></div>
            </div>
            ${isLong ? `<button class="syarah-accordion-trigger" onclick="toggleSyarahAccordion(this)">
              <span>Tampilkan selengkapnya</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
            </button>` : ''}
          </div>
        </div>
        <div class="syarah-panel syarah-panel-arab">
          <div class="syarah-arabic-text"><p>${escapedAr}</p></div>
        </div>
        <div class="syarah-meta">
          <span class="syarah-meta-item">📚 Sumber: Dorar.net (Mawsūʿa al-Ḥadīthiyya)</span>
          <span class="syarah-meta-item">🤖 Penerjemah: Gemini AI (High-Accuracy)</span>
        </div>
      `;
    })
    .catch(err => {
      console.warn("Dorar.net Syarah fetch failed:", err);
      el.innerHTML = `
        <div class="syarah-error">
          <span class="syarah-error-text">⚠️ Gagal memuat Syarah.</span>
          <button class="syarah-error-retry" onclick="retrySyarahTranslation('${h.id}')">Coba Lagi ↻</button>
        </div>
      `;
    });
};