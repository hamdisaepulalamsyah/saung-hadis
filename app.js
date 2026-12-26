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

function getAppRoot() {
  if (typeof location !== 'undefined' && location.protocol === 'file:') return '';
  return '/';
}

// ==========================================================================
// ACADEMIC TRANSLITERATION & HADITH TERMINOLOGY REGISTRY (ALA-LC & SKB 2 MENTERI)
// ==========================================================================
const TRANSLIT_REGISTRY = {
  books: {
    bukhari: { ar: "صَحِيحُ البُخَارِيِّ", translit: "Ṣaḥīḥ al-Bukhārī", short: "al-Bukhārī", imam: "Al-Imām al-Bukhārī (w. 256 H)", author_ar: "الإمام البخاري" },
    muslim: { ar: "صَحِيحُ مُسْلِمٍ", translit: "Ṣaḥīḥ Muslim", short: "Muslim", imam: "Al-Imām Muslim (w. 261 H)", author_ar: "الإمام مسلم" },
    tirmidhi: { ar: "جَامِعُ التِّرْمِذِيِّ", translit: "Jāmi‘ at-Tirmidhī", short: "at-Tirmidhī", imam: "Al-Imām at-Tirmidhī (w. 279 H)", author_ar: "الإمام الترمذي" },
    abi_dawud: { ar: "سُنَنُ أَبِي دَاوُدَ", translit: "Sunan Abī Dāwud", short: "Abū Dāwud", imam: "Al-Imām Abū Dāwud (w. 275 H)", author_ar: "الإمام أبو داود" },
    an_nasai: { ar: "سُنَنُ النَّسَائِيِّ", translit: "Sunan an-Nasā’ī", short: "an-Nasā’ī", imam: "Al-Imām an-Nasā’ī (w. 303 H)", author_ar: "الإمام النسائي" },
    ibn_majah: { ar: "سُنَنُ ابْنِ مَاجَهْ", translit: "Sunan Ibn Mājah", short: "Ibn Mājah", imam: "Al-Imām Ibn Mājah (w. 273 H)", author_ar: "الإمام ابن ماجه" },
    ahmad: { ar: "مُسْنَدُ أَحْمَدَ", translit: "Musnad Aḥmad", short: "Aḥmad", imam: "Al-Imām Aḥmad bin Ḥanbal (w. 241 H)", author_ar: "الإمام أحمد بن حنبل" },
    malik: { ar: "مُوَطَّأُ مَالِكٍ", translit: "Muwaṭṭa’ Mālik", short: "Mālik", imam: "Al-Imām Mālik bin Anas (w. 179 H)", author_ar: "الإمام مالك" },
    darimi: { ar: "سُنَنُ الدَّارِمِيِّ", translit: "Sunan ad-Dārimī", short: "ad-Dārimī", imam: "Al-Imām ad-Dārimī (w. 255 H)", author_ar: "الإمام الدارمي" }
  },
  grades: {
    sahih: {
      ar: "صَحِيحٌ",
      translit: "Ṣaḥīḥ",
      definition: "Sanad bersambung oleh perawi yang ‘adil dan dhabith sempurna, terbebas dari syadz dan ‘illah."
    },
    hasan_sahih: {
      ar: "حَسَنٌ صَحِيحٌ",
      translit: "Ḥasan Ṣaḥīḥ",
      definition: "Istilah Imam At-Tirmidzi: hadis yang memiliki jalur hasan dan shahih, atau dinilai hasan oleh sebagian ulama dan shahih oleh ulama lain."
    },
    sahih_atau_hasan: {
      ar: "صَحِيحٌ أَوْ حَسَنٌ",
      translit: "Ṣaḥīḥ / Ḥasan",
      definition: "Klasifikasi awal korpus yang berkisar pada derajat Ṣaḥīḥ atau Ḥasan; menunggu verifikasi kitab tahqiq rinci."
    },
    hasan: {
      ar: "حَسَنٌ",
      translit: "Ḥasan",
      definition: "Sanad bersambung oleh perawi ‘adil yang kedhabithannya sedikit di bawah perawi shahih, terbebas dari syadz dan ‘illah."
    },
    dhaif: {
      ar: "ضَعِيفٌ",
      translit: "Ḍa‘īf",
      definition: "Hadis yang tidak memenuhi salah satu syarat hadis maqbul (shahih/hasan), misalnya karena sanad terputus atau perawinya dhaif."
    },
    munkar: {
      ar: "مُنْكَرٌ",
      translit: "Munkar (Ḍa‘īf)",
      definition: "Hadis lemah yang diriwayatkan perawi ḍa‘īf dan menyelisihi riwayat perawi tsiqah; termasuk kategori hadis lemah tertolak, bukan otomatis mawḍū‘ (palsu)."
    },
    maudhu: {
      ar: "مَوْضُوعٌ",
      translit: "Mawḍū‘",
      definition: "Hadis palsu yang dinisbatkan secara dusta kepada Rasulullah ﷺ."
    },
    perlu_verifikasi: {
      ar: "مُخْتَلَفٌ فِيهِ",
      translit: "Mukhtalaf Fīhi",
      definition: "Para ulama ahli hadis dan muhaqqiq berbeda pendapat secara berimbang antara menilainya Maqbūl (Ṣaḥīḥ/Ḥasan) dan Mardūd (Ḍa‘īf)."
    },
    muttafaq: {
      ar: "مُتَّفَقٌ عَلَيْهِ",
      translit: "Muttafaqun ‘Alayh",
      definition: "Disepakati keshahihannya oleh Al-Bukhari & Muslim dalam kedua Shahih mereka dari sahabat yang sama."
    }
  },
  scholars: {
    "al-bukhari": { ar: "الإمام البخاري", translit: "Al-Imām al-Bukhārī (w. 256 H)" },
    "bukhari": { ar: "الإمام البخاري", translit: "Al-Imām al-Bukhārī (w. 256 H)" },
    "muslim": { ar: "الإمام مسلم", translit: "Al-Imām Muslim (w. 261 H)" },
    "al-tirmidhi": { ar: "الإمام الترمذي", translit: "Al-Imām at-Tirmidhī (w. 279 H)" },
    "tirmidzi": { ar: "الإمام الترمذي", translit: "Al-Imām at-Tirmidhī (w. 279 H)" },
    "tirmidhi": { ar: "الإمام الترمذي", translit: "Al-Imām at-Tirmidhī (w. 279 H)" },
    "abu dawud": { ar: "الإمام أبو داود", translit: "Al-Imām Abū Dāwud (w. 275 H)" },
    "abi dawud": { ar: "الإمام أبو داود", translit: "Al-Imām Abū Dāwud (w. 275 H)" },
    "an-nasai": { ar: "الإمام النسائي", translit: "Al-Imām an-Nasā’ī (w. 303 H)" },
    "nasai": { ar: "الإمام النسائي", translit: "Al-Imām an-Nasā’ī (w. 303 H)" },
    "ibn majah": { ar: "الإمام ابن ماجه", translit: "Al-Imām Ibn Mājah (w. 273 H)" },
    "ibnu majah": { ar: "الإمام ابن ماجه", translit: "Al-Imām Ibn Mājah (w. 273 H)" },
    "ahmad": { ar: "الإمام أحمد بن حنبل", translit: "Al-Imām Aḥmad bin Ḥanbal (w. 241 H)" },
    "malik": { ar: "الإمام مالك بن أنس", translit: "Al-Imām Mālik bin Anas (w. 179 H)" },
    "darimi": { ar: "الإمام الدارمي", translit: "Al-Imām ad-Dārimī (w. 255 H)" },
    "ibnu hajar": { ar: "الحافظ ابن حجر العسقلاني", translit: "Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī (w. 852 H)" },
    "ibn hajar": { ar: "الحافظ ابن حجر العسقلاني", translit: "Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī (w. 852 H)" },
    "al-albani": { ar: "الشيخ الألباني", translit: "Asy-Syaikh Muḥammad Nāṣiruddīn al-Albānī (w. 1420 H)" },
    "albani": { ar: "الشيخ الألباني", translit: "Asy-Syaikh Muḥammad Nāṣiruddīn al-Albānī (w. 1420 H)" },
    "syu'aib al-arnauth": { ar: "الشيخ شعيب الأرنؤوط", translit: "Asy-Syaikh Syu‘ayb al-Arnā’ūṭ (w. 1438 H)" },
    "arnauth": { ar: "الشيخ شعيب الأرنؤوط", translit: "Asy-Syaikh Syu‘ayb al-Arnā’ūṭ (w. 1438 H)" },
    "ahmad syakir": { ar: "الشيخ أحمد شاكر", translit: "Asy-Syaikh Aḥmad Muḥammad Syākir (w. 1377 H)" },
    "an-nawawi": { ar: "الإمام النووي", translit: "Al-Imām an-Nawawī (w. 676 H)" },
    "nawawi": { ar: "الإمام النووي", translit: "Al-Imām an-Nawawī (w. 676 H)" },
    "al-mizzi": { ar: "الحافظ المزي", translit: "Al-Ḥāfiẓ Jamāluddīn al-Mizzī (w. 742 H)" },
    "mizzi": { ar: "الحافظ المزي", translit: "Al-Ḥāfiẓ Jamāluddīn al-Mizzī (w. 742 H)" },
    "adh-dhahabi": { ar: "الإمام الذهبي", translit: "Al-Imām Syamsuddīn adh-Dhahabī (w. 748 H)" },
    "dhahabi": { ar: "الإمام الذهبي", translit: "Al-Imām Syamsuddīn adh-Dhahabī (w. 748 H)" },
    "ibn abi hatim": { ar: "ابن أبي حاتم الرازي", translit: "Al-Imām Ibn Abī Ḥātim ar-Rāzī (w. 327 H)" },
    "ibnu abi hatim": { ar: "ابن أبي حاتم الرازي", translit: "Al-Imām Ibn Abī Ḥātim ar-Rāzī (w. 327 H)" },
    "al-hakim": { ar: "الحاكم النيسابوري", translit: "Al-Ḥākim an-Naisābūrī (w. 405 H)" },
    "hakim": { ar: "الحاكم النيسابوري", translit: "Al-Ḥākim an-Naisābūrī (w. 405 H)" },
    "ibn hibban": { ar: "الإمام ابن حبان", translit: "Al-Imām Ibn Ḥibbān (w. 354 H)" },
    "ibnu hibban": { ar: "الإمام ابن حبان", translit: "Al-Imām Ibn Ḥibbān (w. 354 H)" },
    "ibn khuzaymah": { ar: "الإمام ابن خزيمة", translit: "Al-Imām Ibn Khuzaymah (w. 311 H)" },
    "ibnu khuzaymah": { ar: "الإمام ابن خزيمة", translit: "Al-Imām Ibn Khuzaymah (w. 311 H)" },
    "asy-syawkani": { ar: "الإمام الشوكاني", translit: "Al-Imām Muḥammad asy-Syawkānī (w. 1250 H)" },
    "syawkani": { ar: "الإمام الشوكاني", translit: "Al-Imām Muḥammad asy-Syawkānī (w. 1250 H)" },
    "ash-shan'ani": { ar: "الإمام الصنعاني", translit: "Al-Imām Muḥammad bin Ismā‘īl aṣ-Ṣan‘ānī (w. 1182 H)" },
    "shan'ani": { ar: "الإمام الصنعاني", translit: "Al-Imām Muḥammad bin Ismā‘īl aṣ-Ṣan‘ānī (w. 1182 H)" },
    "al-baghawi": { ar: "الإمام البغوي", translit: "Al-Imām al-Baghawī (w. 516 H)" },
    "baghawi": { ar: "الإمام البغوي", translit: "Al-Imām al-Baghawī (w. 516 H)" },
    "al-mubarakfuri": { ar: "العلامة المباركفوري", translit: "Al-‘Allāmah al-Mubārakfūrī (w. 1353 H)" },
    "mubarakfuri": { ar: "العلامة المباركفوري", translit: "Al-‘Allāmah al-Mubārakfūrī (w. 1353 H)" },
    "al-azim abadi": { ar: "العلامة العظيم آبادي", translit: "Syamsul-Ḥaqq al-‘Aẓīm-Ābādī (w. 1329 H)" }
  },
  relations: {
    // ========================================================================
    // PERUBAHAN PENTING (v174) — istilah Mutāba'ah/Syāhid DIHENTIKAN SEMENTARA
    // ------------------------------------------------------------------------
    // Mutāba'ah dan Syāhid adalah ISTILAH ILMU HADIS yang menyatakan adanya
    // JALUR SANAD penguat. Menyebut sebuah riwayat "Mutāba'ah" berarti
    // menyatakan sesuatu tentang isnad-nya — bukan tentang kemiripan teksnya.
    //
    // Masalahnya: data kita TIDAK bisa mendukung klaim itu. Klasifikasi lama
    // ditentukan dari KEMIRIPAN MATAN (fuzzy teks >= 70%) ditambah
    // perbandingan rawi awal. Diukur ke parallel_index:
    //
    //   total pasangan          : 84.848
    //   median kemiripan        : 0.419   <- separuh lebih di bawah 42%
    //   terendah                : 0.250
    //
    // Jadi banyak pasangan yang kemiripan teksnya rendah, tetapi tetap
    // dilabeli "Mutāba'ah"/"Syāhid" — itu KLAIM SANAD YANG TIDAK BERDASAR.
    //
    // Karena itu istilahnya diganti NETRAL: menyebut apa yang benar-benar
    // diketahui (ada riwayat lain yang matannya mirip), tanpa mengklaim
    // kedudukannya dalam ilmu hadis. Kalau nanti jalur sanad benar-benar
    // terpetakan per sumber, istilah aslinya boleh dipakai kembali.
    //
    // DILARANG memakai istilah mutabaah/syahid sampai itu terjadi.
    // ========================================================================
    mirip_teks: {
      ar: "رِوَايَةٌ مُقَارِبَةٌ",
      translit: "Riwayat Mirip",
      badge: "Riwayat Mirip",
      color: "rgba(46,125,50,0.12)",
      textColor: "var(--grade-accent-muttafaq)",
      desc: "Riwayat lain yang matannya mirip menurut perhitungan teks. " +
        "Kedudukan sanadnya belum dapat dipastikan dari data yang tersedia."
    },
    sesumber: {
      ar: "طَرِيقٌ مُمَاثِلٌ",
      translit: "Ṭarīq Mumātsil",
      badge: "Sesumber Kitab",
      color: "var(--studio-accent-subtle)",
      textColor: "var(--studio-accent)",
      desc: "Riwayat dengan nomor atau bab sama dalam kitab rujukan primer."
    },
    // Kunci lama tetap disediakan sebagai alias supaya kode lama tidak
    // menghasilkan badge kosong. Semuanya menunjuk label netral yang sama.
    mutabaah_tammah: null,
    mutabaah_qashirah: null,
    mutabaah: null,
    syahid: null,
  }
};

// Alias: apa pun nama lama yang masih terkirim dari kode lain, arahkan ke
// label netral. Dipasang setelah objeknya jadi supaya tidak mengubah bentuk
// literal di atas.
TRANSLIT_REGISTRY.relations.mutabaah_tammah = TRANSLIT_REGISTRY.relations.mirip_teks;
TRANSLIT_REGISTRY.relations.mutabaah_qashirah = TRANSLIT_REGISTRY.relations.mirip_teks;
TRANSLIT_REGISTRY.relations.mutabaah = TRANSLIT_REGISTRY.relations.mirip_teks;
TRANSLIT_REGISTRY.relations.syahid = TRANSLIT_REGISTRY.relations.mirip_teks;

// Penanda "bukan nama orang" pada kolom penilai.
// Temuan nyata: 31.516 baris memakai nama_penilai = "al-Muḥaddithūn (Para Ulama
// Hadis)". Itu BUKAN seorang ulama, melainkan label kumpulan pada dataset.
// Kalau ditampilkan apa adanya, pembaca akan mengira ada ulama bernama itu —
// itu klaim yang tidak berdasar. Instruksi V2 bagian 22.
const POLA_PENILAI_BUKAN_NAMA = /al-?mu[\u1e25h]addith|\bpara ulama\b|\bmuhadditsin\b|\bjumhur\b|\bkesepakatan\b|\bconsensus\b/i;

function penilaiBukanNama(name) {
  return !name || POLA_PENILAI_BUKAN_NAMA.test(String(name));
}

function labelPenilaiJujur(name) {
  if (!name) return { teks: 'Nama penilai tidak tercatat pada dataset ini.', asli: '' };
  if (penilaiBukanNama(name)) {
    return { teks: 'Nama penilai tidak tercatat pada dataset ini.', asli: String(name) };
  }
  return { teks: null, asli: String(name) };
}

function formatAcademicScholarName(name) {
  if (!name) return '-';
  // Jangan pernah menampilkan label kumpulan sebagai nama ulama.
  const l = labelPenilaiJujur(name);
  if (l.teks) {
    return `<span class="penilai-tak-tercatat" title="${escapeHtml('Tercatat pada dataset sebagai: ' + l.asli)}">` +
      escapeHtml(l.teks) + `</span>`;
  }
  const clean = String(name).toLowerCase()
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/['’‘ʿʾ`]/g, '').trim();
  if (clean.includes('albani')) return `${escapeHtml(TRANSLIT_REGISTRY.scholars['al-albani'].translit)} <span class="arabic" style="font-size:12px; opacity:0.8;">(${escapeHtml(TRANSLIT_REGISTRY.scholars['al-albani'].ar)})</span>`;
  if (clean.includes('arnaut')) return `${escapeHtml(TRANSLIT_REGISTRY.scholars['arnauth'].translit)} <span class="arabic" style="font-size:12px; opacity:0.8;">(${escapeHtml(TRANSLIT_REGISTRY.scholars['arnauth'].ar)})</span>`;
  if (clean.includes('syakir') || clean.includes('shakir')) return `${escapeHtml(TRANSLIT_REGISTRY.scholars['ahmad syakir'].translit)} <span class="arabic" style="font-size:12px; opacity:0.8;">(${escapeHtml(TRANSLIT_REGISTRY.scholars['ahmad syakir'].ar)})</span>`;
  for (const [k, v] of Object.entries(TRANSLIT_REGISTRY.scholars)) {
    if (clean.includes(k)) return `${escapeHtml(v.translit)} <span class="arabic" style="font-size:12px; opacity:0.8;">(${escapeHtml(v.ar)})</span>`;
  }
  return escapeHtml(name);
}

// ==========================================================================
// MODUL TRANSLITERASI & PEMBERSIHAN NAMA PERAWI (KUTUBUT TIS'AH)
// Standar Ilmiah Filologi Hadis:
// 1. Memperbaiki keanehan mekanis Harf ('Abdi Allaahi -> ‘Abdullāh, 'Amriw -> ‘Amr, dll.)
// 2. Transliterasi fonetis + kamus otomatis untuk simpul Arab tanpa Latin
// 3. Dukungan dua bahasa (Latin / Arab) pada pohon silsilah sanad (Tasyjir)
// ==========================================================================
const ARABIC_BASE_WORDS = {
  // Ism & Nama Dasar
  'محمد': 'Muḥammad', 'أحمد': 'Aḥmad', 'محمود': 'Maḥmūd', 'حامد': 'Ḥāmid',
  'علي': '‘Alī', 'عمر': '‘Umar', 'عمرو': '‘Amr', 'عثمان': '‘Utsmān',
  'حسن': 'Ḥasan', 'حسين': 'Ḥusain', 'الحسن': 'al-Ḥasan', 'الحسين': 'al-Ḥusain',
  'أنس': 'Anas', 'سعيد': 'Sa‘īd', 'سعد': 'Sa‘d', 'سالم': 'Sālim', 'سليمان': 'Sulaimān',
  'إبراهيم': 'Ibrāhīm', 'إسماعيل': 'Ismā‘īl', 'إسحاق': 'Isḥāq', 'يعقوب': 'Ya‘qūb',
  'يوسف': 'Yūsuf', 'يحيى': 'Yaḥyā', 'عيسى': '‘Īsā', 'موسى': 'Mūsā', 'داود': 'Dāwud',
  'هارون': 'Hārūn', 'هشام': 'Hisyām', 'عروة': '‘Urwah', 'طلحة': 'Ṭalḥah',
  'معاوية': 'Mu‘āwiyah', 'يزيد': 'Yazīd', 'حبيب': 'Ḥabīb', 'قتيبة': 'Qutaibah',
  'شعبة': 'Syu‘bah', 'وكيع': 'Wakī‘', 'حماد': 'Ḥammād', 'أسامة': 'Usāmah',
  'أيوب': 'Ayyūb', 'يونس': 'Yūnus', 'خالد': 'Khālid', 'وليد': 'Walīd',
  'عبيدة': '‘Ubaidah', 'عبيد': '‘Ubaid', 'عبيد الله': '‘Ubaidullāh',
  'طاوس': 'Ṭāwūs', 'طاووس': 'Ṭāwūs', 'مجاهد': 'Mujāhid', 'جابر': 'Jābir',
  'معمر': 'Ma‘mar', 'راشد': 'Rāsyid', 'عطاء': '‘Aṭā’', 'مكحول': 'Mak-ḥūl',
  'قتادة': 'Qatādah', 'ثابت': 'Tsābit', 'عكرمة': '‘Ikrimah', 'نافع': 'Nāfi‘',
  'مالك': 'Mālik', 'حفص': 'Ḥafṣ', 'عاصم': '‘Āṣim', 'منصور': 'Manṣūr',
  'مسروق': 'Masrūq', 'شريح': 'Syuraiḥ', 'قاسم': 'Qāsim', 'ذكوان': 'Dzakwān',
  'همام': 'Hammām', 'حرب': 'Ḥarb', 'سماك': 'Simāk', 'جبير': 'Jubair',
  'حجر': 'Ḥajar', 'إياس': 'Iyās', 'جعفر': 'Ja‘far', 'كثير': 'Katsīr',
  'حكم': 'Ḥakam', 'زهير': 'Zuhair', 'حديج': 'Ḥadīj', 'غندر': 'Ghundar',
  'زمن': 'Zaman', 'راهويه': 'Rāhawayh', 'خطاب': 'Khaṭṭāb', 'حرام': 'Ḥarām',
  'وضاح': 'Waḍḍāḥ', 'عازب': '‘Āzib', 'أسود': 'Aswad', 'قلابة': 'Qilābah',
  'هند': 'Hind', 'أمية': 'Umayyah', 'سرح': 'Sarḥ', 'مرثد': 'Martsad',
  'يزني': 'Yazanī', 'شعيب': 'Syu‘aib', 'حمزة': 'Ḥamzah', 'سلمة': 'Salamah',
  'حسان': 'Ḥassān', 'مروان': 'Marwān', 'روح': 'Rauḥ', 'زريع': 'Zurai‘',
  'علاء': '‘Alā’', 'بندار': 'Bundār', 'بشار': 'Basysyār',
  'مغيرة': 'Mughīrah', 'بريدة': 'Buraidah', 'حصيب': 'Ḥuṣaib', 'خشرم': 'Khasyram',
  'معتمر': 'Mu‘tamir', 'جرير': 'Jarīr', 'قطان': 'Qaṭṭān', 'نعمان': 'Nu‘mān',
  'غيلان': 'Ghailān', 'مسلمة': 'Maslamah', 'قعنبي': 'Qa‘nabī', 'مبارك': 'Mubārak',
  'يسار': 'Yasār', 'أسلم': 'Aslam', 'حبان': 'Ḥabbān', 'فضيل': 'Fuḍail',
  'عياض': '‘Iyāḍ', 'وهب': 'Wahb', 'معاذ': 'Mu‘ādz', 'حذيفة': 'Ḥudzaifah',
  'بلال': 'Bilāl', 'عمار': '‘Ammār', 'ياسر': 'Yāsir', 'مقداد': 'Miqdād',
  'سلمان': 'Salmān', 'ربيع': 'Rabī‘', 'ضحاك': 'Ḍaḥḥāk', 'أوزاعي': 'Auzā‘ī',
  'ثوري': 'Tsaurī', 'عيينة': '‘Uyainah', 'معين': 'Ma‘īn', 'مديني': 'Madīnī',
  'حنبل': 'Ḥanbal', 'شافعي': 'Syāfi‘ī', 'طاهر': 'Ṭāhir', 'بحر': 'Baḥr',
  'نصر': 'Naṣr', 'عوف': '‘Auf', 'براء': 'Barā’', 'دينار': 'Dīnār',
  'بشير': 'Basyīr', 'سفيان': 'Sufyān', 'شريك': 'Syarīk', 'مطرف': 'Muṭarrif',
  'ميمون': 'Maimūn', 'واصل': 'Wāṣil', 'ثور': 'Tsaur', 'وهيب': 'Wuhaib',
  'حميد': 'Ḥumaid', 'عباد': '‘Abbād', 'قسامة': 'Qasāmah', 'زرارة': 'Zurārah',
  'كعب': 'Ka‘b', 'آدم': 'Ādam', 'عائشة': '‘Ā’isyah', 'صهيب': 'Ṣuhaib',
  'علية': '‘Ulayyah', 'دعامة': 'Di‘āmah', 'لهيعة': 'Lahī‘ah', 'يعمر': 'Ya‘mar',
  'طرخان': 'Ṭarkhān', 'تبوذكي': 'Tabūdzakī', 'مسندي': 'Musnadī', 'جريج': 'Juraij',
  'عفان': '‘Affān', 'حمران': 'Ḥumrān', 'أبان': 'Abān', 'حذاء': 'Ḥaddzā’',
  'بشر': 'Bisyr', 'مفضل': 'Mufaḍḍal', 'مقدمي': 'Muqaddamī', 'هاشم': 'Hāsyim',
  'شقيق': 'Syaqīq', 'يمان': 'Yamān', 'واقد': 'Wāqid', 'عدوي': '‘Adawī',
  'حرمي': 'Ḥaramiyy', 'عمارة': '‘Umārah', 'عتكي': '‘Atakī', 'قتادة': 'Qatādah',
  'منذر': 'Mundzir', 'عوقي': '‘Awaqī', 'سويد': 'Suwaid', 'حجير': 'Ḥujair',
  'باهلي': 'Bāhilī', 'نبيل': 'Nabīl', 'بكار': 'Bakkār', 'عيشي': '‘Aisyī',
  'نمري': 'Namarī', 'يمامي': 'Yamāmī', 'رافع': 'Rāfi‘', 'قشيري': 'Qusyairī',
  'بغدادي': 'Baghdādī', 'حجاج': 'Ḥajjāj', 'ثقفي': 'Tsaqafī',
  'زيد': 'Zaid', 'فارس': 'Fāris', 'بناني': 'Bunānī',

  // Tokoh / Nisbah Khusus
  'بخاري': 'Bukhārī', 'مسلم': 'Muslim', 'ترمذي': 'Tirmidhī',
  'نسائي': 'Nasā’ī', 'دارمي': 'Dārimī', 'شعبي': 'Sya‘bī',
  'أعمش': 'A‘masy', 'زهري': 'Zuhrī', 'نخعي': 'Nakha‘ī',
  'أنصاري': 'Anṣārī', 'قرشي': 'Qurasyī', 'بصري': 'Baṣrī',
  'كوفي': 'Kūfī', 'مدني': 'Madanī', 'مكي': 'Makkī',
  'شامي': 'Syāmī', 'مصري': 'Miṣrī', 'صنعاني': 'Ṣan‘ānī',
  'دوسي': 'Dausī', 'أسدي': 'Asadī', 'سمان': 'Sammān',
  'أثرم': 'Atsram', 'مخزومي': 'Makhzūmī', 'يشكري': 'Yasykurī',
  'بكري': 'Bakrī', 'حمصي': 'Ḥimṣī', 'أوسي': 'Ausī',
  'زرقي': 'Zuraqī', 'عدني': '‘Adanī', 'حنظلي': 'Ḥanẓalī',
  'جرمي': 'Jarmiyy', 'أزدي': 'Azdī', 'خزاعي': 'Khuzā‘ī',
  'تميمي': 'Tamīmī', 'سلمي': 'Sulamī', 'هذلي': 'Hudzaliyy',
  'جهني': 'Juhanī', 'خزرجي': 'Khazrajī', 'عنبري': '‘Anbarī',
  'سختياني': 'Sakhtiyānī', 'ضبي': 'Ḍabbī', 'طائفي': 'Ṭā’ifī',
  'أسلمي': 'Aslamī', 'هلالي': 'Hilālī', 'خدري': 'Khudrī',
  'جدلي': 'Jadalī', 'تنيسي': 'Tinnīsī', 'فلاس': 'Fallās',
  'عاص': '‘Āṣ', 'ليث': 'Laits', 'زبير': 'Zubair',
  'ماجه': 'Mājah', 'هريرة': 'Hurairah', 'شيبة': 'Syaibah',
  'عباس': '‘Abbās'
};

const ARABIC_CHAR_FALLBACK = {
  'ا': 'a', 'أ': 'a', 'إ': 'i', 'آ': 'ā', 'ء': '’', 'ؤ': '’', 'ئ': '’',
  'ب': 'b', 'ت': 't', 'ث': 'ts', 'ج': 'j', 'ح': 'ḥ', 'خ': 'kh',
  'د': 'd', 'ذ': 'dz', 'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'sy',
  'ص': 'ṣ', 'ض': 'ḍ', 'ط': 'ṭ', 'ظ': 'ẓ', 'ع': '‘', 'غ': 'gh',
  'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
  'ه': 'h', 'و': 'w', 'ي': 'y', 'ى': 'ā', 'ة': 'ah'
};

function transliterateArabicWord(w) {
  if (!w) return '';
  let pref = '';
  let rest = w;
  if (rest.startsWith('ال') && rest.length > 2) {
    const root = rest.slice(2);
    const firstChar = root[0];
    const syams = {
      'ت': 'at-', 'ث': 'ats-', 'د': 'ad-', 'ذ': 'adz-', 'ر': 'ar-',
      'ز': 'az-', 'س': 'as-', 'ش': 'asy-', 'ص': 'aṣ-', 'ض': 'aḍ-',
      'ط': 'aṭ-', 'ظ': 'aẓ-', 'ل': 'al-', 'ن': 'an-'
    };
    pref = syams[firstChar] || 'al-';
    if (ARABIC_BASE_WORDS[root]) {
      return pref + ARABIC_BASE_WORDS[root];
    }
    rest = root;
  }
  if (ARABIC_BASE_WORDS[rest]) {
    return pref + ARABIC_BASE_WORDS[rest];
  }
  let s = '';
  for (let i = 0; i < rest.length; i++) {
    const c = rest[i];
    s += ARABIC_CHAR_FALLBACK[c] || c;
  }
  if (!s) return w;
  return pref + s.charAt(0).toUpperCase() + s.slice(1);
}

function transliterateArabicName(ar) {
  if (!ar) return '';
  let str = String(ar).trim();
  str = str.replace(/عبد\s+الله/g, '__ABDULLAH__');
  str = str.replace(/عبد\s+الرحمن/g, '__ABDURRAHMAN__');
  str = str.replace(/عبد\s+العزيز/g, '__ABDULAZIZ__');
  str = str.replace(/عبد\s+الرزاق/g, '__ABDURRAZZAQ__');
  str = str.replace(/عبد\s+الملك/g, '__ABDULMALIK__');
  str = str.replace(/عبد\s+الوهاب/g, '__ABDULWAHHAB__');
  str = str.replace(/عبد\s+الحميد/g, '__ABDULHAMID__');
  str = str.replace(/عبد\s+([^\s]+)/g, (m, g1) => '__ABDUL__' + g1);
  str = str.replace(/أبو\s+بكر/g, '__ABUBAKR__');
  str = str.replace(/أبي\s+بكر/g, '__ABIBAKR__');
  str = str.replace(/أبو\s+هريرة/g, '__ABUHURAIRAH__');
  str = str.replace(/أبي\s+هريرة/g, '__ABIHURAIRAH__');
  str = str.replace(/ابن\s+أبي\s+شيبة/g, '__IBNABISYAIBAH__');
  str = str.replace(/زوج\s+رسول\s+الله/g, '__ZAUJRASUL__');
  str = str.replace(/رسول\s+الله/g, '__RASULULLAH__');

  const tokens = str.split(/\s+/);
  const out = [];
  for (const tok of tokens) {
    if (!tok) continue;
    if (tok === '__ABDULLAH__') out.push('‘Abdullāh');
    else if (tok === '__ABDURRAHMAN__') out.push('‘Abdurrahmān');
    else if (tok === '__ABDULAZIZ__') out.push('‘Abdul ‘Azīz');
    else if (tok === '__ABDURRAZZAQ__') out.push('‘Abdurrazzāq');
    else if (tok === '__ABDULMALIK__') out.push('‘Abdul Malik');
    else if (tok === '__ABDULWAHHAB__') out.push('‘Abdul Wahhāb');
    else if (tok === '__ABDULHAMID__') out.push('‘Abdul Ḥamīd');
    else if (tok.startsWith('__ABDUL__')) out.push('‘Abdul ' + transliterateArabicWord(tok.slice(9)));
    else if (tok === '__ABUBAKR__') out.push('Abū Bakr');
    else if (tok === '__ABIBAKR__') out.push('Abī Bakr');
    else if (tok === '__ABUHURAIRAH__') out.push('Abū Hurairah');
    else if (tok === '__ABIHURAIRAH__') out.push('Abī Hurairah');
    else if (tok === '__IBNABISYAIBAH__') out.push('Ibn Abī Syaibah');
    else if (tok === '__ZAUJRASUL__') out.push('Zauj Rasūlillāh ﷺ');
    else if (tok === '__RASULULLAH__') out.push('Rasūlullāh ﷺ');
    else if (tok === 'بن') out.push('bin');
    else if (tok === 'ابن') out.push('Ibn');
    else if (tok === 'بنت') out.push('binti');
    else if (tok === 'أبو') out.push('Abū');
    else if (tok === 'أبي') out.push('Abī');
    else if (tok === 'أبا') out.push('Abā');
    else if (tok === 'أم') out.push('Umm');
    else if (tok === 'مولى') out.push('Maulā');
    else if (tok === 'ربيب') out.push('Rabīb');
    else out.push(transliterateArabicWord(tok));
  }
  return out.join(' ');
}

function cleanRawiName(nameTr, nameAr) {
  const hasArabicChars = /[\u0600-\u06FF]/.test(nameTr || '');
  if (!nameTr || !nameTr.trim() || hasArabicChars) {
    if (nameAr && nameAr.trim()) {
      return transliterateArabicName(nameAr);
    }
    return (nameTr || '').trim();
  }

  let s = String(nameTr).trim();
  s = s.replace(/[ʻ‘`]+/g, '‘').replace(/[ʼ’]+/g, '’');

  // Waw farqah pada 'Amr (عمرو)
  s = s.replace(/\b‘*Amri?w\b/gi, '‘Amr');

  // Compound 'Abd + Asmaul Husna
  s = s.replace(/‘?Abd[ui]?\s+Alla(?:ah|h)[iu]?/gi, '‘Abdullāh');
  s = s.replace(/‘?Abd\s+All[aā]h/gi, '‘Abdullāh');
  s = s.replace(/‘?Abd[ui]?\s+(?:Al|Ar|Ad|An|As|Az|At|Ash|Ath)-?ra[hḥ]m[aā]ni?/gi, '‘Abdurrahmān');
  s = s.replace(/‘?Abd[ui]?\s+Al-?ra[hḥ]m[aā]ni?/gi, '‘Abdurrahmān');
  s = s.replace(/‘?Abd[ui]?\s+Al-?([a-zA-Zāīūḍṣṭẓḥśḱ]+)/gi, (m, g1) => '‘Abdul ' + g1);
  s = s.replace(/‘?Abd[ui]?\s+([A-Z][a-zA-Zāīūḍṣṭẓḥśḱ]+)/g, (m, g1) => {
    if (g1 === 'Allāh' || g1 === 'Allah') return '‘Abdullāh';
    return '‘Abdul ' + g1;
  });

  // Pembenahan transliterasi cacat mekanis Harf
  const fixes = [
    [/\bAlla(?:ay|i)thu?\b/gi, 'al-Laits'],
    [/\bQtaybh\b/gi, 'Qutaibah'],
    [/\bAl[ʻ'‘]?[aā][sṣ]i?\b/gi, 'al-‘Āṣ'],
    [/\bShu‘batu\b/gi, 'Syu‘bah'],
    [/\bSa‘din\b/gi, 'Sa‘d'],
    [/\bAlḥajaaāj\b/gi, 'al-Ḥajjāj'],
    [/\bAlqaṭaaānu\b/gi, 'al-Qaṭṭān'],
    [/\bAlkhaṭaaābi\b/gi, 'al-Khaṭṭāb'],
    [/\b‘Abaaāsin\b/gi, '‘Abbās'],
    [/\bḤamaaādu\b/gi, 'Ḥammād'],
    [/\b‘Amaaārin\b/gi, '‘Ammār'],
    [/\bḤabaaāna\b/gi, 'Ḥabbān'],
    [/\bAlsaakhtiyaānīuu\b/gi, 'as-Sakhtiyānī'],
    [/\bAlthaawrīuu\b/gi, 'ats-Tsaurī'],
    [/\bAlnaakha‘īuu\b/gi, 'an-Nakha‘ī'],
    [/\bAlzuubayri\b/gi, 'az-Zubair'],
    [/\bAlnuu‘mānu\b/gi, 'an-Nu‘mān'],
    [/\bAlḍaabiiyuu\b/gi, 'aḍ-Ḍabbī'],
    [/\bAlʼaslamīuu\b/gi, 'al-Aslamī'],
    [/\bAlqa‘nabīuu\b/gi, 'al-Qa‘nabī'],
    [/\bAlsaabī‘īuu\b/gi, 'as-Sabī‘ī'],
    [/\bAl-?yzny\b/gi, 'al-Yazanī'],
    [/\bAl-?msndy\b/gi, 'al-Musnadī'],
    [/\bAl-?tbwdhky\b/gi, 'at-Tabūdzakī'],
    [/\bAl-?‘?yshy\b/gi, 'al-‘Aisyī']
  ];
  for (const [re, rep] of fixes) s = s.replace(re, rep);

  // Vokal rusak mekanis Harf
  s = s.replace(/aaā/g, 'ā').replace(/aā/g, 'ā');
  s = s.replace(/uuw/g, 'ū');
  s = s.replace(/īuu/g, 'ī').replace(/iiyuu/g, 'ī').replace(/īyuu/g, 'ī');

  // Awalan Al-
  s = s.replace(/\bAl([A-Zāīūḍṣṭẓḥśḱ])/g, 'al-$1');
  s = s.replace(/\bAl([a-z])/g, (m, g1) => 'al-' + g1.toUpperCase());

  // Tanwin -in di akhir kata
  s = s.replace(/\b([a-zA-Zāīūḍṣṭẓḥśḱ]+)in\b/gi, (m, g1) => {
    if (/^(bin|ibn|binti|din|ma‘in|ya‘in|amin)$/i.test(m)) return m;
    return g1;
  });

  // Rapikan apostrof ganda
  s = s.replace(/‘+/g, '‘').replace(/’+/g, '’');

  return s.trim();
}

function namaDalamAr(nama) {
  const s = String(nama || '').trim();
  if (/رسول|نبي|صلى الله عليه وسلم/i.test(s)) return 'الرسول محمد ﷺ';
  if (s.length <= 32) return s;
  const parts = s.split(/\s+(?=بن\b|ابن\b|بنت\b)/i);
  const pakai = parts.slice(0, 3).join(' ').trim() || s;
  return pakai.length > 34 ? pakai.slice(0, 33) + '…' : pakai;
}

// Registry pohon untuk re-render instan saat toggle bahasa diklik
const TASYJIR_DATA_REGISTRY = new Map();

function toggleTasyjirLang(btn) {
  const cur = (typeof localStorage !== 'undefined' ? localStorage.getItem('saung_tasyjir_lang') : null) || 'latin';
  const next = cur === 'ar' ? 'latin' : 'ar';
  if (typeof localStorage !== 'undefined') localStorage.setItem('saung_tasyjir_lang', next);
  const wrap = btn && btn.closest ? btn.closest('.tasyjir-wrap') : null;
  if (wrap) {
    const tId = wrap.getAttribute('data-tasyjir-id');
    const pohon = TASYJIR_DATA_REGISTRY.get(tId);
    if (pohon) {
      const newHtml = gambarPohonTasyjir(pohon, next);
      const temp = document.createElement('div');
      temp.innerHTML = newHtml;
      const newWrap = temp.firstElementChild;
      if (newWrap) {
        wrap.parentNode.replaceChild(newWrap, wrap);
      }
    }
  }
}

function normalizeSahabatForMuttafaq(name) {
  if (!name) return '';
  return String(name).toLowerCase()
    .replace(/رضي الله عن[ههاهم]+/g, '')
    .replace(/\brad[hl]iy?all[aā]hu\s+['‘`]?anh[au]?(?:m[aā])?/g, '')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/['’‘ʿʾ`\-]/g, ' ')
    .replace(/\b(bin|ibn|ibnu|binti)\b/g, 'ibn')
    .replace(/\s+/g, ' ').trim();
}

function hasBukhariAndMuslimMention(h) {
  if (!h) return false;
  const sourcesStr = (h.sources || []).map(s => String(s).toLowerCase()).join(' ');
  const mukhrijStr = (h.mukhrij || []).map(m => String(m.n_translit || m.n_ar || '').toLowerCase()).join(' ');
  const allStr = sourcesStr + ' ' + mukhrijStr;
  const hasBukhari = allStr.includes('bukhari') || allStr.includes('بخاري');
  const hasMuslim = allStr.includes('muslim') || allStr.includes('مسلم');
  return hasBukhari && hasMuslim;
}

function isMuttafaqAlayh(h) {
  if (!h) return false;
  const primary = getPrimaryBookKey(h);
  if (primary !== 'bukhari' && primary !== 'muslim') return false;
  if (!hasBukhariAndMuslimMention(h)) return false;

  // Pastikan rawi awal (sahabat) tersedia & bukan istilah mubham/kosong
  const r1 = normalizeSahabatForMuttafaq(h.rawi_awal || (Array.isArray(h.sanad) && h.sanad.length > 1 ? h.sanad[1].name_translit : ''));
  if (!r1 || r1.includes('mubham') || r1.includes('seorang') || r1.includes('tidak diketahui')) return false;

  // Jika pasangan hadis di kitab pembanding (Bukhari <-> Muslim) tersedia di HADIS_ID_MAP, cocokkan rawi awalnya
  const otherBook = primary === 'bukhari' ? 'muslim' : 'bukhari';
  const otherMukh = (h.mukhrij || []).find(m => {
    const nm = String(m.n_translit || m.n_ar || '').toLowerCase();
    return otherBook === 'muslim' ? (nm.includes('muslim') || nm.includes('مسلم')) : (nm.includes('bukhari') || nm.includes('بخاري'));
  });
  if (otherMukh && otherMukh.no && typeof SOURCE_LOOKUP !== 'undefined' && typeof HADIS_ID_MAP !== 'undefined') {
    const key = typeof buildSourceKey === 'function' ? buildSourceKey(otherBook, otherMukh.no) : (otherBook + '_' + otherMukh.no);
    const otherId = SOURCE_LOOKUP[key];
    const otherHadith = otherId ? HADIS_ID_MAP[otherId] : null;
    if (otherHadith && otherHadith.rawi_awal) {
      const r2 = normalizeSahabatForMuttafaq(otherHadith.rawi_awal);
      if (r2 && r1 !== r2 && !r1.includes(r2.split(' ')[0]) && !r2.includes(r1.split(' ')[0])) {
        return false;
      }
    }
  }
  return true;
}

function getPrimaryBookKey(h) {
  if (!h) return null;
  const keys = typeof getHadithBookKeys === 'function' ? getHadithBookKeys(h) : [];
  if (keys && keys.length) return keys[0];
  const src = (h.sources && h.sources[0]) ? String(h.sources[0]).toLowerCase() : '';
  if (src.includes('bukhari') || src.includes('بخاري')) return 'bukhari';
  if (src.includes('muslim') || src.includes('مسلم')) return 'muslim';
  if (src.includes('tirmid') || src.includes('ترمذ')) return 'tirmidhi';
  if (src.includes('dawud') || src.includes('daud') || src.includes('داود')) return 'abi_dawud';
  if (src.includes('nasai') || src.includes('نسائ')) return 'an_nasai';
  if (src.includes('majah') || src.includes('ماجه')) return 'ibn_majah';
  if (src.includes('ahmad') || src.includes('أحمد')) return 'ahmad';
  if (src.includes('malik') || src.includes('مالك')) return 'malik';
  if (src.includes('darimi') || src.includes('دارم')) return 'darimi';
  return null;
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
      {n:"al-Imām al-Bukhārī", v:"Sahih · Menjadikannya hadis pembuka kitab Shahihnya", s:"sahih"},
      {n:"al-Imām Muslim", v:"Sahih · Meriwayatkan dalam Kitab al-Imarah", s:"sahih"},
      {n:"al-Imām an-Nawawi", v:"Sahih · Menetapkannya sebagai pokok Arba'in ke-1", s:"sahih"},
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
      {n:"al-Imām Muslim", v:"Sahih · Bagian dari kitab inti keimanan", s:"sahih"},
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
      {n:"al-Albani", v:"Sahih lighairih (karena banyaknya rute penyambung)", s:"sahih"},
      {n:"al-Imām al-Mizzi", v:"Hasan (hadis populer dan didukung banyak sanad lain)", s:"hasan"},
      {n:"Ibnu Abdil Barr", v:"Masyhur di kalangan awam dan ulama meski sanad aslinya ada kelemahan", s:"hasan"}
    ],
    mukhrij: [
      {n_ar: "سُنَنُ ابْنِ مَاجَهْ", n_translit: "Sunan Ibn Mājah", b_ar: "كِتَابُ مُقَدِّمَةٍ فِي فَضْلِ العُلَمَاءِ", b_translit: "Kitāb Muqaddimah fī Faḍl al-‘Ulamā’", b: "Keutamaan Ulama", no:"224", url:"https://dorar.net/hadith/224"},
      {n_ar: "شُعَبُ الإِيمَانِ لِلْبَيْهَقِيِّ", n_translit: "Shu‘ab al-Īmān lil-Bayhaqī", b_ar: "بَابٌ فِي فَضِيلَةِ العِلْمِ", b_translit: "Bāb fī Faḍīlat al-‘Ilm", b: "Keutamaan Ilmu", no:"1545", url:"https://dorar.net"}
    ]
  },
  {
    id: 4,
    arabic: "مِنْ حُسْنِ إِسْلَامِ الْم��رْءِ تَرْكُهُ مَا لَا يَعْنِيهِ",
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
      {n:"al-Imām an-Nawawi", v:"Hasan · Menetapkannya sebagai Arba'in ke-12", s:"hasan"},
      {n:"al-Albani", v:"Sahih · dalam kompilasi Shahih at-Tirmidzi", s:"sahih"}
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
      {n:"al-Imām al-Bukhārī", v:"Sahih · Bab Cinta Sesama Muslim (Kitab Iman)", s:"sahih"},
      {n:"al-Imām Muslim", v:"Sahih · Diriwayatkan dalam bab keimanan", s:"sahih"},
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
if (typeof window !== 'undefined') {
  Object.defineProperty(window, 'isDatabaseLoaded', {
    get: () => isDatabaseLoaded,
    set: (v) => { isDatabaseLoaded = v; },
    configurable: true
  });
}
let pendingSearchQuery = null;
let HADIS_DB = [...FALLBACK_HADIS_DB];
let GROUPED_BOOKS = {};
let SOURCE_LOOKUP = {};
let HADIS_ID_MAP = {};
let currentBookViewMode = 'bab';
const IMAM_PRESET_BIOS = {
  "Ṣaḥīḥ al-Bukhārī": {
    sebutan: "Amīrul Mu’minīn fil-Ḥadīts, Abū ‘Abdillāh Muḥammad ibn Ismā‘īl ibn Ibrāhīm al-Ju‘fī al-Bukhārī",
    lahir: "13 Syawwal 194 H / 810 M di Bukhārā (Khurāsān)",
    wafat: "Malam Idul Fitri, 1 Syawwal 256 H / 870 M di Khartank (dekat Samarqand)",
    guru: "‘Alī ibn al-Madīnī, Aḥmad ibn Ḥanbal, Isḥāq ibn Rāhawaih, Yaḥyā ibn Ma‘īn, al-Ḥumaidī (riḥlah ke Makkah, Madinah, Bagdad, Basrah, Kufah, Syam, Mesir)",
    murid: "Imam Muslim ibn al-Ḥajjāj, Abū ‘Īsā at-Tirmidzī, an-Nasā’ī, Muḥammad ibn Yūsuf al-Firabrī, Ibnu Khuzaimah",
    penilaian: "Puncak tertinggi ketelitian sanad dan ‘ilal hadis. Ibnu Khuzaimah berkata: 'Di kolong langit ini tidak ada orang yang lebih mengetahui hadis Rasulullah ﷺ daripada Muḥammad ibn Ismā‘īl.'",
    peran: "Menyusun al-Jāmi‘ al-Musnad aṣ-Ṣaḥīḥ (Ṣaḥīḥ al-Bukhārī) selama 16 tahun dengan syarat liqā’ (pertemuan langsung antar-perawi) dan seleksi dari ratusan ribu riwayat; disepakati ulama sebagai kitab tersahih setelah Al-Qur’an.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (12/391); Ibnu Ḥajar, Hadyu as-Sārī Muqaddimah Fatḥul Bārī"
  },
  "Ṣaḥīḥ Muslim": {
    sebutan: "Al-Imām al-Ḥāfiẓ Ḥujjatul Islām, Abul Ḥusain Muslim ibn al-Ḥajjāj al-Qusyairī an-Naisābūrī",
    lahir: "204 H / 819 M (atau 206 H) di Naisābūr",
    wafat: "25 Rajab 261 H / 875 M di Naṣrābādz, pinggiran Naisābūr",
    guru: "Yaḥyā ibn Yaḥyā at-Tamīmī, Isḥāq ibn Rāhawaih, Aḥmad ibn Ḥanbal, Imām al-Bukhārī, Qutaibah ibn Sa‘īd",
    murid: "Abū ‘Īsā at-Tirmidzī, Abū Ḥātim ar-Rāzī, Ibnu Khuzaimah, Abū ‘Awānah al-Isfarāyīnī, Ibrāhīm ibn Muḥammad ibn Sufyān",
    penilaian: "Imam besar yang tsiqah, mutqin, dan sangat teliti dalam menghimpun jalur sanad. Al-Khaṭīb al-Baghdādī memuji ketelitiannya menyusun seluruh jalur periwayatan suatu hadis dalam satu tempat.",
    peran: "Menyusun al-Musnad aṣ-Ṣaḥīḥ (Ṣaḥīḥ Muslim) beserta Muqaddimah kaidah kritik hadisnya yang terkenal; kitab hadis tersahih kedua setelah Ṣaḥīḥ al-Bukhārī.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (12/557); al-Mizzī, Tahdzīb al-Kamāl (27/499)"
  },
  "Jāmi‘ at-Tirmidhī": {
    sebutan: "Al-Imām al-Ḥāfiẓ an-Nāqid, Abū ‘Īsā Muḥammad ibn ‘Īsā ibn Saurah at-Tirmidzī as-Sulamī",
    lahir: "209 H / 824 M di Būgh (wilayah Tirmidz, Uzbekistan)",
    wafat: "13 Rajab 279 H / 892 M di Tirmidz",
    guru: "Imām al-Bukhārī, Imām Muslim, Abū Dāwud as-Sijistānī, Qutaibah ibn Sa‘īd, Maḥmūd ibn Ghailān",
    murid: "Al-Haiṯam ibn Kulaib asy-Syāsyī, Maḥbūb ibn al-Qāsim al-Maḥbūbī, Abū al-‘Abbās al-Maḥbūbī",
    penilaian: "Ulama besar dalam ilmu hadis, ‘ilal, dan fiqih perbandingan. Al-Ḥāfiẓ al-Mizzī menyebutnya salah seorang imam terkemuka yang Allah beri manfaat luas melalui karyanya.",
    peran: "Menyusun al-Jāmi‘ al-Kabīr (Sunan at-Tirmidzī) yang memelopori penyebutan derajat hadis secara eksplisit (ṣaḥīḥ, ḥasan, gharīb) dan komparasi pendapat mazhab fiqih, serta kitab asy-Syamā’il al-Muḥammadiyyah.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (13/270); al-Mizzī, Tahdzīb al-Kamāl (26/250)"
  },
  "Sunan Abī Dāwud": {
    sebutan: "Al-Imām al-Ḥāfiẓ Syaikhus Sunnah, Abū Dāwud Sulaimān ibn al-Asy‘ats al-Azdī as-Sijistānī",
    lahir: "202 H / 817 M di Sijistān",
    wafat: "16 Syawwal 275 H / 889 M di Basrah",
    guru: "Aḥmad ibn Ḥanbal, Yaḥyā ibn Ma‘īn, Isḥāq ibn Rāhawaih, Musaddad ibn Musarhad, ‘Utsmān ibn Abī Syaibah",
    murid: "Abū ‘Īsā at-Tirmidzī, Aḥmad ibn Syu‘aib an-Nasā’ī, putranya Abū Bakr ibn Abī Dāwud, Abū ‘Awānah",
    penilaian: "Al-Khaṭṭābī dalam Ma‘ālim as-Sunan menegaskan belum pernah ada kitab ilmu agama yang disusun seperti as-Sunan karya Abū Dāwud dalam menghimpun hadis-hadis hukum.",
    peran: "Menyusun Sunan Abī Dāwud (sekitar 4.800–5.274 hadis pilihan dari 500.000 riwayat) yang berfokus pada hadis-hadis ahkam (hukum syariat) beserta catatan penting atas perawi dan ‘ilal-nya.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (13/203); al-Khaṭīb al-Baghdādī, Tārīkh Baghdād (10/75)"
  },
  "Sunan an-Nasā’ī": {
    sebutan: "Al-Imām al-Ḥāfiẓ Syaikhul Islām, Abū ‘Abdirraḥmān Aḥmad ibn Syu‘aib ibn ‘Alī an-Nasā’ī",
    lahir: "215 H / 830 M di Nasā (Khurāsān)",
    wafat: "13 Shafar 303 H / 915 M (wafat di Ramlah/Makkah setelah musibah di Damaskus)",
    guru: "Qutaibah ibn Sa‘īd, Isḥāq ibn Rāhawaih, Abū Dāwud as-Sijistānī, Hārūn ibn Sa‘īd al-Aylī, al-Ḥārits ibn Miskīn",
    murid: "Abū al-Qāsim aṭ-Ṭabarānī, Abū Ja‘far aṭ-Ṭaḥāwī, Ibnu as-Sunnī, Abū ‘Awānah",
    penilaian: "Al-Ḥākim dan ad-Dāraquṭnī menegaskan an-Nasā’ī adalah imam hadis paling faqih dan paling ketat dalam syarat seleksi perawi di zamannya.",
    peran: "Menyusun as-Sunan al-Kubrā lalu meringkas hadis-hadis terbaiknya dalam al-Mujtabā (Sunan aṣ-Ṣughrā / Sunan an-Nasā’ī) yang menjadi bagian inti Kutubus Sittah.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (14/125); al-Mizzī, Tahdzīb al-Kamāl (1/328)"
  },
  "Sunan Ibn Mājah": {
    sebutan: "Al-Imām al-Ḥāfiẓ al-Mufassir, Abū ‘Abdillāh Muḥammad ibn Yazīd ibn Mājah al-Qazwīnī",
    lahir: "209 H / 824 M di Qazwīn (Iran)",
    wafat: "22 Ramadhan 273 H / 887 M di Qazwīn",
    guru: "Abū Bakr ibn Abī Syaibah, Muḥammad ibn Basysyār (Bundār), Hisyām ibn ‘Ammār, Muḥammad ibn ‘Abdillāh ibn Numair",
    murid: "‘Alī ibn Ibrāhīm al-Qaṭṭān, Sulaimān ibn Yazīd al-Fāmī, Muḥammad ibn ‘Īsā al-Abharī",
    penilaian: "Ibnu Katsīr menyebutnya imam hadis terpercaya dan penulis kitab as-Sunan yang sangat tertib susunan babnya serta banyak manfaatnya.",
    peran: "Menyusun Sunan Ibn Mājah dengan sistematika bab fiqih yang ringkas dan runtut; memuat tambahan riwayat (zawā’id) yang melengkapi lima kitab pokok Kutubus Sittah.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (13/277); Ibnu Katsīr, al-Bidāyah wan-Nihāyah (11/52)"
  },
  "Muwaṭṭa’ Mālik": {
    sebutan: "Imām Dār al-Hijrah, Abū ‘Abdillāh Mālik ibn Anas ibn Mālik al-Aṣbaḥī al-Madanī",
    lahir: "93 H / 711 M di Madinah al-Munawwarah",
    wafat: "14 Rabiul Awal 179 H / 795 M di Madinah (dimakamkan di Baqī‘)",
    guru: "Nāfi‘ Mawlā Ibn ‘Umar, Ibnu Syihāb az-Zuhrī, Yaḥyā ibn Sa‘īd al-Anṣārī, Rabī‘ah ar-Ra’yi, Abū az-Zinād",
    murid: "Al-Imām asy-Syāfi‘ī, ‘Abdullāh ibn Wahb, ‘Abdurraḥmān ibn al-Qāsim, Yaḥyā ibn Yaḥyā al-Laitsī, ‘Abdullāh ibn al-Mubārak",
    penilaian: "Imam asy-Syāfi‘ī berkata: 'Bila disebut nama para ulama, maka Mālik adalah bintangnya.' Al-Bukhārī menyebut sanad Mālik dari Nāfi‘ dari Ibnu ‘Umar sebagai silsilah emas (Silsilah adz-Dzahab).",
    peran: "Menyusun al-Muwaṭṭa’ (karya hadis dan atsar paling awal yang masih utuh hingga kini), menghimpun hadis marfū‘, fatwa sahabat, dan amalan penduduk Madinah.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (8/48); al-Qāḍī ‘Iyāḍ, Tartīb al-Madārik"
  },
  "Musnad Aḥmad": {
    sebutan: "Imām Ahlis Sunnah wal-Jamā‘ah, Abū ‘Abdillāh Aḥmad ibn Muḥammad ibn Ḥanbal asy-Syaibānī",
    lahir: "Rabiul Awal 164 H / 780 M di Bagdad",
    wafat: "12 Rabiul Awal 241 H / 855 M di Bagdad",
    guru: "Sufyān ibn ‘Uyainah, Imām asy-Syāfi‘ī, Wakī‘ ibn al-Jarrāḥ, ‘Abdurrazzāq aṣ-Ṣan‘ānī, Yaḥyā ibn Sa‘īd al-Qaṭṭān",
    murid: "Imām al-Bukhārī, Imām Muslim, Abū Dāwud, putranya ‘Abdullāh ibn Aḥmad, Abū Zur‘ah ar-Rāzī, Abū Ḥātim ar-Rāzī",
    penilaian: "Abū Zur‘ah ar-Rāzī menyaksikan Imam Aḥmad menghafal sejuta hadis. Dikenal karena keteguhan akidahnya saat peristiwa Miḥnah dan kedalaman ilmunya dalam ‘ilal hadis.",
    peran: "Menghimpun al-Musnad (kemudian disusun dan diriwayatkan putranya ‘Abdullāh), ensiklopedia besar hadis yang dikelompokkan menurut nama sahabat perawi pertamanya.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (11/177); Ibnu al-Jauzī, Manāqib al-Imām Aḥmad"
  },
  "Sunan ad-Dārimī": {
    sebutan: "Al-Imām al-Ḥāfiẓ Syaikhul Islām, Abū Muḥammad ‘Abdullāh ibn ‘Abdirraḥmān ad-Dārimī at-Tamīmī",
    lahir: "181 H / 797 M di Samarqand",
    wafat: "8 Dzulhijjah 255 H / 869 M di Marwa / Samarqand",
    guru: "Yazīd ibn Hārūn, Abū ‘Āṣim an-Nabīl, Ja‘far ibn ‘Aun, Yaḥyā ibn Ḥassān, Marwān ibn Muḥammad",
    murid: "Imām Muslim, Abū Dāwud, at-Tirmidzī, Abū Zur‘ah ar-Rāzī, ‘Īsā ibn ‘Umar as-Samarqandī",
    penilaian: "Al-Khaṭīb al-Baghdādī dan adz-Dzahabī memujinya sebagai imam penghafal hadis yang tsiqah, wara‘, faqih, dan memiliki banyak jalur sanad tinggi (‘ālī).",
    peran: "Menyusun al-Musnad al-Jāmi‘ (masyhur disebut Sunan ad-Dārimī) yang memiliki Muqaddimah terkenal tentang sunnah Nabi ﷺ, adab menuntut ilmu, dan fatwa.",
    sumber: "Adz-Dzahabī, Siyar A‘lām an-Nubalā’ (12/224); al-Mizzī, Tahdzīb al-Kamāl (15/210)"
  }
};

function getBabDbFromIndexedDB() {
  if (typeof openIndexedDB !== 'function') return Promise.resolve(null);
  return openIndexedDB().then(db => {
    return new Promise((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const store = tx.objectStore(STORE_NAME);
        const req = store.get('bab_data_v4');
        req.onsuccess = (e) => {
          const val = e.target.result;
          if (val) {
            try {
              const parsed = (typeof val === 'string') ? JSON.parse(val) : val;
              if (parsed && typeof parsed === 'object') return resolve(parsed);
            } catch(e) {}
          }
          resolve(null);
        };
        req.onerror = () => resolve(null);
      } catch(err) {
        resolve(null);
      }
    });
  }).catch(() => null);
}

function saveBabDbToIndexedDB(data) {
  if (typeof openIndexedDB !== 'function') return Promise.resolve(false);
  return openIndexedDB().then(db => {
    return new Promise((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, 'readwrite');
        const store = tx.objectStore(STORE_NAME);
        store.put(data, 'bab_data_v4');
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => resolve(false);
      } catch(err) {
        resolve(false);
      }
    });
  }).catch(() => false);
}

let BAB_DB = null;
let BAB_DB_LOADING = null;
async function ensureBabDbLoaded() {
  if (BAB_DB) return BAB_DB;
  if (BAB_DB_LOADING) return BAB_DB_LOADING;
  BAB_DB_LOADING = (async () => {
    try {
      const cached = await getBabDbFromIndexedDB();
      if (cached && typeof cached === 'object' && Object.keys(cached).length > 0) {
        BAB_DB = cached;
        return BAB_DB;
      }
    } catch (cErr) {
      console.warn('[ensureBabDbLoaded] IndexedDB read err:', cErr);
    }
    try {
      const res = await fetch(getAppRoot() + 'etalase/bab.json?v=355');
      if (res.ok) {
        BAB_DB = await res.json();
        try { saveBabDbToIndexedDB(BAB_DB); } catch (sErr) {}
      }
    } catch (e) {
      console.warn('[ensureBabDbLoaded] Gagal memuat etalase/bab.json:', e);
    }
    return BAB_DB;
  })();
  return BAB_DB_LOADING;
}
let activePage = 'beranda';
let PERPUSTAKAAN_DATA = (typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA) ? window.PERPUSTAKAAN_STATIC_DATA : null;
let perpustakaanFilter = 'all';
let perpustakaanSearchQuery = '';
let currentReaderBook = null;
let currentReaderJilid = 1;
let currentReaderMode = 'flipbook';
let activeFilter = 'all';
let currentSearchResults = [];
let currentSearchPage = 1;
let currentRootInfo = null;
let isRootSearchMode = false;

// ==========================================================================
// BACKGROUND SEARCH WORKER ORCHESTRATION (Epik 1.4)
// ==========================================================================
let searchWorker = null;
let activeSearchId = 0;
// Bug fix v121: safety net agar pencarian tidak pernah "diam" tanpa hasil.
let searchFallbackTimer = 0;
let pendingWorkerQuery = null;
// Optimasi v127: status kesiapan worker (agar pencarian tahu harus tunggu/fallback).
let workerDbReady = false;

function syncSearchWorkerDb() {
  if (!searchWorker || !HADIS_DB || HADIS_DB.length === 0) return;

  // Optimasi (v127): kirim HANYA field yang dibutuhkan worker, bukan seluruh
  // objek. Mengurangi structured-clone ~60-70% sehingga sinkronisasi lebih
  // cepat & tidak membekukan UI. Dijalankan di idle agar tidak menghambat.
  const run = () => {
    try {
      const slim = new Array(HADIS_DB.length);
      for (let i = 0; i < HADIS_DB.length; i++) {
        const h = HADIS_DB[i];
        slim[i] = {
          id: h.id,
          status: h.status,
          arabic: h.arabic,
          terjemah: h.terjemah,
          rawi_awal: h.rawi_awal,
          sources: h.sources,
          _normArabic: h._normArabic,
          _normTerjemah: h._normTerjemah,
          _normRawiAwal: h._normRawiAwal,
          _normSources: h._normSources
        };
      }
      searchWorker.postMessage({
        type: 'INIT_DB',
        db: slim,
        // FTS dikirim terpisah (bisa besar) — null di awal, kirim saat tersedia.
        fts: null
      });
    } catch (e) {
      console.warn('[syncSearchWorkerDb] Error syncing worker db:', e);
    }
  };

  if ('requestIdleCallback' in window) requestIdleCallback(run, { timeout: 2000 });
  else setTimeout(run, 50);
}

// Kirim index FTS ke worker setelah tersedia (dipanggil dari ensureFtsIndexLoaded).
function syncSearchWorkerFts() {
  if (!searchWorker || !HADIS_FTS) return;
  try {
    searchWorker.postMessage({ type: 'INIT_FTS', fts: HADIS_FTS });
  } catch (e) {
    console.warn('[syncSearchWorkerFts] Error:', e);
  }
}

function initSearchWorker() {
  if (typeof Worker === 'undefined') return;
  try {
    if (searchWorker) return;
    searchWorker = new Worker(getAppRoot() + 'searchWorker.js?v=355');
    searchWorker.onmessage = function(event) {
      const data = event.data;
      if (!data) return;

      if (data.type === 'INIT_DONE') {
        workerDbReady = true;
        console.log(`[SearchWorker] Database siap dengan ${data.count} hadis.`);
        // Jalankan pencarian yang tertunda (bila ada) begitu worker siap.
        if (pendingWorkerQuery) {
          const q = pendingWorkerQuery;
          pendingWorkerQuery = null;
          runSearch(q);
        }
        return;
      }

      if (data.type === 'FTS_DONE') {
        console.log(`[SearchWorker] Index FTS siap dengan ${data.count} entri.`);
        return;
      }

      if (data.type === 'SEARCH_RESULTS') {
        if (data.searchId !== activeSearchId) return;
        // Batalkan timeout fallback karena worker sudah merespons
        if (searchFallbackTimer) { clearTimeout(searchFallbackTimer); searchFallbackTimer = 0; }
        const container = document.getElementById('results-container');
        const loadingView = document.getElementById('loading-view');

        currentRootInfo = data.rootInfo || null;

        const results = [];
        for (let i = 0; i < data.resultIds.length; i++) {
          const item = HADIS_ID_MAP[data.resultIds[i]];
          if (item) results.push(item);
        }

        currentSearchResults = results;
        currentSearchPage = 1;
        resultsNavigationStack = [];
        pushToNavigationStack({
          type: 'list',
          query: currentSearchQuery,
          results: currentSearchResults,
          page: 1
        });

        if (container) {
          renderResults(container);
          container.style.display = 'block';
        }
        if (loadingView) loadingView.style.display = 'none';
      }
    };

    searchWorker.onerror = function(err) {
      console.warn('[SearchWorker] Worker error, fallback ke main thread:', err);
      // Bug fix (v121): sebelumnya hanya warning -> pencarian mati total.
      // Sekarang worker dimatikan dan pencarian dialihkan ke main thread.
      try { searchWorker.terminate(); } catch (_) {}
      searchWorker = null;
      if (pendingWorkerQuery) {
        const q = pendingWorkerQuery;
        pendingWorkerQuery = null;
        runSearchMainThread(q);
      }
    };

    if (isDatabaseLoaded && HADIS_DB && HADIS_DB.length > 0) {
      syncSearchWorkerDb();
    }
  } catch (err) {
    console.warn('[SearchWorker] Cannot instantiate worker, using fallback:', err);
    searchWorker = null;
  }
}

// Initialize initial index structures for instant zero-latency home display
groupHadithsByBook();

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
let currentSearchQuery = "";
let currentBookPage = 1;
const BOOK_PAGE_SIZE = 150;
const SEARCH_PAGE_SIZE = 20;
let currentBookFilteredList = [];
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
    }
  }
  resultsNavigationStack.push(state);
}

function popNavigationStack() {
  if (resultsNavigationStack.length <= 1) {
    resultsNavigationStack = [];
    if (selectedBookName !== null) {
      showPage('jelajah', true);
      const kd = typeof kitabKodeDari === 'function' ? kitabKodeDari(selectedBookName) : null;
      if (kd) try { history.replaceState({ route: '/kitab/' + kd }, '', '/kitab/' + kd); } catch (e) {}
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
    const cariPath = state.query ? '/cari?q=' + encodeURIComponent(state.query) : '/cari';
    try { history.replaceState({ route: cariPath }, '', cariPath); } catch (e) {}
    const container = document.getElementById('results-container');
    renderResults(container);
  } else if (state.type === 'detail') {
    openHadithFromJelajah(state.id, true);
  } else if (state.type === 'dynamic') {
    openHadithDynamic(state.bookKey, state.number, state.bookName, true);
  }
}



const GADING_BOOK_MAP = {
  bukhari: 'bukhari',
  muslim: 'muslim',
  tirmidhi: 'tirmidzi',
  abi_dawud: 'abu-daud',
  an_nasai: 'nasai',
  ibn_majah: 'ibnu-majah',
  darimi: 'darimi',
  ahmad: 'ahmad',
  malik: 'malik'
};

// Caching layer for API Romanization
const TRANSLIT_CACHE_KEY = 'saung_hadis_translit_cache_v3';

function getIndoBookName(n_translit, n_ar) {
  const name = (n_translit || "").toLowerCase();
  const ar = n_ar || "";
  if (name.includes("bukhari") || ar.includes("بخاري")) return "Ṣaḥīḥ al-Bukhārī";
  if (name.includes("muslim") || ar.includes("مسلم")) return "Ṣaḥīḥ Muslim";
  if (name.includes("tirmidhi") || name.includes("tirmidzi") || ar.includes("ترمذي")) return "Jāmi‘ at-Tirmidhī";
  if (name.includes("dawud") || name.includes("daud") || ar.includes("داود")) return "Sunan Abī Dāwud";
  if (name.includes("nasai") || name.includes("nasa'i") || ar.includes("نسائي") || ar.includes("النسائي")) return "Sunan an-Nasā’ī";
  if (name.includes("majah") || ar.includes("majah")) return "Sunan Ibn Mājah";
  if (name.includes("darimi") || ar.includes("دارمي")) return "Sunan ad-Dārimī";
  if (name.includes("ahmad") || ar.includes("أحمد")) return "Musnad Aḥmad";
  if (name.includes("malik") || ar.includes("مالك") || name.includes("muwat")) return "Muwaṭṭa’ Mālik";
  return n_translit || "Lainnya";
}

function classifyMukhrijBook(n_translit) {
  let name = (n_translit || "").toLowerCase();
  name = normalizeIndonesian(name);
  if (name.includes("bukhari")) return "bukhari";
  if (name.includes("muslim")) return "muslim";
  if (name.includes("tirmidhi") || name.includes("tirmidzi")) return "tirmidhi";
  if (name.includes("dawud") || name.includes("daud")) return "abi_dawud";
  if (name.includes("nasai") || name.includes("nasa'i") || name.includes("nasa\u2019i")) return "an_nasai";
  if (name.includes("majah")) return "ibn_majah";
  if (name.includes("darimi")) return "darimi";
  if (name.includes("ahmad") || name.includes("musnad")) return "ahmad";
  if (name.includes("malik") || name.includes("muwat") || name.includes("mua") || name.includes("muvat")) return "malik";
  return null;
}

// ============================================================================
// VERIFIKASI RESMI SUNNAH.COM — data teks asli + derajat ulama ditanam di web
// (verification_<book>.js di-lazy-load per kitab; hasil = TLS + grade asli)
// ============================================================================
const VERIFICATION_LOADED = {};  // bookKey -> Promise
const VERIFICATION_INDEX = {};   // bookKey -> { dbNo: match }

const AVAILABLE_VERIFICATION_BOOKS = new Set([
  'abi_dawud', 'an_nasai', 'bukhari', 'ibn_majah', 'malik', 'muslim', 'tirmidhi'
]);
function ensureVerificationLoaded(bookKey) {
  if (!bookKey || !AVAILABLE_VERIFICATION_BOOKS.has(bookKey)) return Promise.resolve(false);
  if (VERIFICATION_INDEX[bookKey]) return Promise.resolve(true);
  if (VERIFICATION_LOADED[bookKey]) return VERIFICATION_LOADED[bookKey];

  VERIFICATION_LOADED[bookKey] = new Promise((resolve) => {
    const indexData = () => {
      try {
        VERIFICATION_INDEX[bookKey] = {};
        const list = (typeof VERIFICATION_DATA !== 'undefined' && VERIFICATION_DATA[bookKey]) ? VERIFICATION_DATA[bookKey] : [];
        for (const m of list) {
          const no = String(m.no).trim();
          if (!VERIFICATION_INDEX[bookKey][no]) VERIFICATION_INDEX[bookKey][no] = m;
        }
        resolve(VERIFICATION_INDEX[bookKey] ? Object.keys(VERIFICATION_INDEX[bookKey]).length > 0 : false);
      } catch (e) {
        console.warn('Gagal index verifikasi', bookKey, e);
        resolve(false);
      }
    };
    if (typeof VERIFICATION_DATA !== 'undefined' && VERIFICATION_DATA[bookKey]) {
      indexData();
      return;
    }
    const s = document.createElement('script');
    s.src = 'verification_' + bookKey + '.js';
    s.onload = indexData;
    s.onerror = () => { console.warn('Gagal load verifikasi', bookKey); resolve(false); };
    document.head.appendChild(s);
  });
  return VERIFICATION_LOADED[bookKey];
}

function getVerificationSync(m) {
  const bk = classifyMukhrijBook(m.n_translit);
  if (!bk || !VERIFICATION_INDEX[bk]) return null;
  return VERIFICATION_INDEX[bk][String(m.no).trim()] || null;
}

function getHadithBookKeys(h) {
  const keys = [];
  for (const rawSource of (h.mukhrij || [])) {
    const m = normalizeMukhrijSource(rawSource);
    const bk = classifyMukhrijBook(m.n_translit);
    if (bk && !keys.includes(bk)) keys.push(bk);
  }
  return keys;
}

function verifBadgeHtml(v, bookKey) {
  if (!v) return '';
  const simPct = Math.round((v.sim || 0) * 100);
  const gradeHtml = (v.g && v.g.length)
    ? `<div class="verif-grades">${v.g.map(g => `<span class="verif-grade chip-${normalizeStatus(g.grade || '')}">${escapeHtml(g.name || '')}: <b>${escapeHtml(g.grade || '')}</b></span>`).join('')}</div>`
    : '';
  // Verifikasi berbasis TEKS (jujur: tidak klaim nomor edisi — nomor antar-edisi bisa berbeda)
  return `
    <div class="verif-block">
      <div class="verif-badge">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
        Terverifikasi: Teks Cocok ${bookKey ? ('Sunnah.com · Kecocokan ' + simPct + '%') : ('· Kecocokan ' + simPct + '%')}
      </div>
      ${gradeHtml}
    </div>`;
}

// ==========================================================================
// KELAYAKAN TAUTAN SUMBER LUAR — kenapa tombol "Buka Sumber" dimatikan
// --------------------------------------------------------------------------
// TANGGAL: v170. Latar belakang temuan (lihat docs/ASAL_USUL_DATA.md §2.3):
//
// Kolom `url` di tabel mukhrij berisi 22.755 tautan, dan 19.105 di antaranya
// mengarah ke `shamela.ws/search?q=...` — itu BUKAN tautan ke hadisnya,
// melainkan KOTAK PENCARIAN yang isinya potongan sanad permulaan hadis:
//
//     Hadis 78 -> Sunan an-Nasa'i no. 1
//     url      : https://shamela.ws/search?q=أخبرنا قتيبة سعيد قال
//                                      ( "telah mengabarkan kepada kami
//                                        Qutaibah, Sa'id berkata..." )
//
// Jadi pengguna yang menekan "Buka Sumber" TIDAK dibawa ke hadis nomor 1 —
// ia dibawa ke hasil pencarian yang bisa berisi apa saja. Menampilkan tombol
// seperti itu berarti menuntun pengguna ke tempat yang salah sambil terlihat
// meyakinkan.
//
// KEPUTUSAN PEMILIK PROYEK: sembunyikan semua tombol sumber dulu, sampai ada
// tautan yang benar-benar menunjuk ke hadisnya.
//
// Rincian kitab dan nomor hadis TETAP DITAMPILKAN sebagai teks — itu tetap
// benar dan berguna. Yang dihilangkan hanya tombol yang menyesatkan.
// ==========================================================================

// Pola tautan yang benar-benar menunjuk ke SATU hadis tertentu.
// Daftar ini sengaja KETAT: kalau ragu, anggap tidak layak.
const POLA_URL_HADIS = [
  /^https?:\/\/(www\.)?sunnah\.com\/[a-z]+:\d+/i,          // sunnah.com/bukhari:1
  /^https?:\/\/(www\.)?sunnah\.com\/[a-z]+\/\d+\/\d+/i,    // sunnah.com/bukhari/97/1
  /^https?:\/\/(www\.)?dorar\.net\/h\/[0-9a-f]{16,}/i,      // dorar.net/h/<hash hadis>
];

// Pola tautan yang DIKETAHUI menyesatkan (kotak pencarian, bukan hadis).
// Kalau ketemu pola ini -> tolak, sekalipun nanti ada pola lain yang cocok.
const POLA_URL_MENYESATKAN = [
  /shamela\.ws\/search/i,     // kotak pencarian berisi potongan sanad
  /[?&]q=/i,                  // URL berkueri teks bebas -> hasil bisa apa saja
  /\/search\b/i,
];

/**
 * Menilai apakah `url` layak ditampilkan sebagai tombol "Buka Sumber".
 * Mengembalikan { layak: boolean, alasan: string }.
 *
 * Prinsip: KALAU RAGU -> TIDAK LAYAK. Lebih baik pengguna tidak punya tombol
 * daripada punya tombol yang membawanya ke tempat salah.
 */
function nilaiKelayakanUrlSumber(url) {
  const u = String(url || '').trim();
  if (!u) return { layak: false, alasan: 'tidak ada url' };
  if (!/^https?:\/\//i.test(u)) return { layak: false, alasan: 'bukan tautan http' };

  for (const pola of POLA_URL_MENYESATKAN) {
    if (pola.test(u)) return { layak: false, alasan: 'menunjuk ke kotak pencarian, bukan ke hadis' };
  }
  for (const pola of POLA_URL_HADIS) {
    if (pola.test(u)) return { layak: true, alasan: 'menunjuk ke satu hadis tertentu' };
  }
  return { layak: false, alasan: 'bentuk tautan belum dikenal' };
}

// ============================================================================
// PHASE 1 — PROVENANCE & STATUS KUALITAS DATA
// ----------------------------------------------------------------------------
// Tujuan: setiap bagian data yang ditampilkan membawa keterangan JUJUR tentang
// asal-usulnya dan seberapa jauh ia boleh dipercaya. Ini menggantikan kebiasaan
// lama yang menampilkan semua data seolah-olah sama tingkat kepastiannya.
//
// Semua nilai di bawah berasal dari pengukuran NYATA terhadap
// data/saung_master.db — lihat docs/ASAL_USUL_DATA.md. Tidak ada yang dikarang.
//
// Prinsip yang dipegang:
//   - data yang belum diketahui asalnya  -> ditulis apa adanya, BUKAN "verified"
//   - data yang kosong                    -> "belum tersedia", BUKAN diisi tebakan
//   - tidak memakai "confidence score" AI sebagai pengganti verifikasi sumber
// ============================================================================

// Tingkat kepastian yang mungkin. Dipakai sebagai badge, bukan angka skor.
const STATUS_KUALITAS = {
  verified:            { label: 'Terverifikasi',        tingkat: 'baik' },
  partially_verified:  { label: 'Sebagian terverifikasi', tingkat: 'sedang' },
  unverified:          { label: 'Belum terverifikasi',  tingkat: 'sedang' },
  needs_review:        { label: 'Perlu ditinjau',       tingkat: 'kurang' },
  damaged:             { label: 'Teks rusak',           tingkat: 'kurang' },
  unavailable:         { label: 'Belum tersedia',       tingkat: 'kosong' },
  not_recorded:        { label: 'Tidak tercatat',       tingkat: 'kosong' },
};

// Asal-usul tingkat korpus. Angka-angka ini HASIL PENGUKURAN, bukan taksiran.
// Kalau salah satu berubah, ubah di sini + di docs/ASAL_USUL_DATA.md.
const PROVENANCE_KORPUS = {
  teks_arab: {
    sumber: 'Dataset awal Saung Hadis (asal mula belum tercatat)',
    status: 'partially_verified',
    catatan: 'Dibandingkan dengan naskah asli tersimpan (raw_json): 38.900 dari ' +
             '38.901 identik. Tetapi belum pernah dibandingkan dengan naskah cetak.',
  },
  terjemah: {
    sumber: 'Sebagian hasil AI (ai_hadis_terjemah_update: 9.725 baris)',
    status: 'needs_review',
    catatan: 'Terjemahan sebagian besar berasal dari proses AI. Belum ditashih manusia.',
  },
  sanad: {
    sumber: 'Dataset awal Saung Hadis',
    status: 'partially_verified',
    catatan: 'Urutan rantai benar menurut ilmu hadis, tetapi hanya tersedia SATU ' +
             'rantai per hadis — belum terpisah per kitab.',
  },
  kitab_bab: {
    sumber: 'shamela_chapters.json (Maktabah Syamilah) untuk 4 koleksi',
    status: 'partially_verified',
    catatan: '4 koleksi punya bab (Bukhari, Tirmidhi, an-Nasai, Muslim). ' +
             'Abi Dawud, Ibn Majah, Malik, Ahmad, Darimi tidak punya.',
  },
  nomor: {
    sumber: 'Katalog sumber pada dataset awal',
    status: 'needs_review',
    catatan: 'Nomor adalah nomor DI DALAM kitab itu, bukan nomor global. ' +
             '1.118 nomor dipakai lebih dari sekali sehingga tidak unik.',
  },
  tautan: {
    sumber: 'Katalog sumber pada dataset awal',
    status: 'needs_review',
    catatan: 'Dari 41.878 tautan, 41.855 tidak menunjuk ke hadis tertentu. ' +
             'Seluruh tautan dimatikan sampai dapat dipastikan.',
  },
  penilaian: {
    sumber: 'Dataset lama (90.094 baris, sumber kitab belum dicatat) + sunnah.com (63.379 baris)',
    status: 'partially_verified',
    catatan: 'Nama penilai 100% terisi, tetapi 31.516 baris memakai label ' +
             'kumpulan "al-Muḥaddithūn" yang bukan nama seorang ulama.',
  },
};

/**
 * Keterangan provenance untuk satu bagian data + badge statusnya.
 * Dipakai di UI supaya pembaca tahu seberapa jauh data itu boleh dipercaya.
 */
function provenanceBadgeHtml(kunci) {
  const p = PROVENANCE_KORPUS[kunci];
  if (!p) return '';
  const s = STATUS_KUALITAS[p.status] || STATUS_KUALITAS.unverified;
  const judul = escapeHtml(`Sumber: ${p.sumber}\n\n${p.catatan}`);
  return `<button type="button" class="prov-badge prov-${escapeHtml(p.status)}"
            data-prov="${escapeHtml(kunci)}"
            title="${judul}"
            aria-label="Keterangan asal-usul data: ${escapeHtml(s.label)}"
            onclick="event.stopPropagation(); tampilkanProvenance(this);">` +
    `<span aria-hidden="true">&#9432;</span> ${escapeHtml(s.label)}</button>`;
}

// Tampilkan keterangan provenance lengkap pada lapisan bawah (bottom sheet).
function tampilkanProvenance(el) {
  const kunci = el && el.getAttribute ? el.getAttribute('data-prov') : '';
  const p = PROVENANCE_KORPUS[kunci];
  if (!p) return;
  const s = STATUS_KUALITAS[p.status] || STATUS_KUALITAS.unverified;
  const judulMap = {
    teks_arab: 'Teks Arab (matan)', terjemah: 'Terjemahan', sanad: 'Sanad',
    kitab_bab: 'Kitab & Bab', nomor: 'Nomor Hadis', tautan: 'Tautan Sumber',
    penilaian: 'Penilaian Ulama',
  };
  const isi =
    `<div class="prov-sheet-head">${escapeHtml(judulMap[kunci] || kunci)}</div>` +
    `<div class="prov-sheet-status prov-${escapeHtml(p.status)}">${escapeHtml(s.label)}</div>` +
    `<div class="prov-sheet-row"><span class="prov-sheet-k">Sumber</span><span>${escapeHtml(p.sumber)}</span></div>` +
    `<div class="prov-sheet-row"><span class="prov-sheet-k">Catatan</span><span>${escapeHtml(p.catatan)}</span></div>`;
  if (typeof openBottomSheet === 'function') {
    openBottomSheet('Keterangan Asal-Usul Data', isi);
  } else if (typeof showToast === 'function') {
    showToast(`${judulMap[kunci] || kunci} (${s.label}): ${p.sumber}`, 'info', 4500);
  }
}

// ---------------------------------------------------------------------------
// Status kualitas untuk satu baris sumber (kitab) tertentu.
// Berbeda dari provenance tingkat korpus: ini per-baris.
// ---------------------------------------------------------------------------
function statusKualitasSumber(m, babTeks) {
  const punyaBab = !!(babTeks && String(babTeks).trim());
  const punyaNomor = !!(m && m.no != null && String(m.no).trim());
  const nilaiUrl = nilaiKelayakanUrlSumber(m && m.url);
  return {
    bab: punyaBab ? 'verified' : 'unavailable',
    nomor: punyaNomor ? 'verified' : 'unavailable',
    tautan: nilaiUrl.layak ? 'verified' : 'unavailable',
  };
}

// Badge kualitas tiga bagian untuk satu sumber — dipakai di kartu sumber.
function badgeKualitasHtml(st) {
  const baris = [
    ['Bab', st.bab],
    ['Nomor', st.nomor],
    ['Tautan', st.tautan],
  ];
  return `<span class="prov-inline">` + baris.map(([nama, k]) => {
    const s = STATUS_KUALITAS[k] || STATUS_KUALITAS.unverified;
    const tanda = (k === 'verified') ? '\u2713' : '\u26A0';
    return `<span class="prov-chip prov-${escapeHtml(k)}" title="${escapeHtml(nama + ': ' + s.label)}">` +
      `<span aria-hidden="true">${tanda}</span> ${escapeHtml(nama)}: ${escapeHtml(s.label)}</span>`;
  }).join('') + `</span>`;
}

// ============================================================================
// PHASE 2 — SOURCE MAPPING
// ----------------------------------------------------------------------------
// ATURAN KERAS (dari instruksi V2 bagian 4, 5, 7):
//
//   1. `mukhrij.nomor` BUKAN pengenal global. Nomor 1 di Bukhari berbeda arti
//      dari nomor 1 di Muslim. JANGAN pernah menyambung hadis berdasarkan nomor.
//   2. `mukhrij.bab` adalah DATA SUMBER — pakai apa adanya. JANGAN mengisi bab
//      dengan `JOIN bab ON mukhrij.nomor = bab.nomor`, karena sudah DIBUKTIKAN
//      salah: `muslim no.1` dipakai 22 kali dengan 16 bab berbeda; bila
//      disambung lewat nomor, semuanya akan mendapat satu bab yang sama.
//   3. Kalau bab tidak ada -> "Bab belum tersedia". JANGAN dikira-kira.
//   4. Satu hadis = banyak sumber. Setiap sumber punya kitab/bab/nomor SENDIRI.
// ============================================================================

/**
 * Susun daftar sumber untuk satu hadis, dalam bentuk yang sudah rapi.
 * Mengembalikan array objek — SIAP dirender, tanpa menyentuh DOM.
 *
 * Tiap objek berisi:
 *   kitabNama, kitabKode, babTeks, babArab, nomor, urlLayak, statusKualitas,
 *   hadisTerkait (id hadis lain di web kita yang sumbernya sama), dan
 *   provenance.
 */
function susunDaftarSumber(h) {
  const mentah = Array.isArray(h && h.mukhrij) && h.mukhrij.length
    ? h.mukhrij
    : (Array.isArray(h && h.sources) ? h.sources : []);

    const mapped = mentah.map((raw) => {
    // Data lama memakai beberapa nama properti; satukan lebih dulu.
    const m = Object.assign({}, raw, normalizeMukhrijSource(raw));

    // ----- Kitab + bab: PISAH dengan benar -----
    // Diukur ke seluruh 41.878 baris (lihat docs/LAPORAN_PHASE1-3.md). Ada EMPAT
    // bentuk nyata di kolom yang sama:
    //
    //   46,8%  "كتاب الإيمان - باب: ..."  -> KITAB + BAB (pemisah " - ")
    //    7,1%  "كِتَابُ الإِمَارَةِ"        -> HANYA NAMA KITAB (tanpa kata باب)
    //    0,05% "بَدْءُ الوَحْيِ"            -> BAB saja
    //   46,1%  kosong                     -> belum tersedia
    //
    // PENTING: teks Arab di dataset MEMUAT HARAKAT, jadi pencocokan harus
    // dilakukan setelah harakat dibuang. Kesalahan pertama saya: regex
    // `^\s*كتاب` tidak cocok dengan `كِتَابُ` yang berharakat, sehingga nama
    // kitab ikut diperlakukan sebagai bab.
    // ---------------------------------------------------------------------
    // KOREKSI PENTING (v174). Tiga field ini adalah PARALEL — isinya hal yang
    // SAMA dalam tiga bentuk tulisan, bukan tiga informasi berbeda:
    //
    //     m.b           = "Kitab Kepemimpinan"    (Indonesia)
    //     m.b_translit  = "Kitābu Alʼimārati"     (transliterasi Latin)
    //     m.b_ar        = "كِتَابُ الإِمَارَةِ"     (Arab)
    //
    // Versi sebelumnya memperlakukannya BERURUTAN: `b_ar` diproses dulu, lalu
    // `b_translit`, lalu `b`. Akibatnya satu hal yang sama bisa masuk ke kitab
    // DAN ke bab sekaligus — contoh nyata pada Ṣaḥīḥ Muslim:
    //     kitab = "Kitab Kepemimpinan"  (dari `b`)
    //     bab   = "Kitābu Alʼimārati"   (dari `b_translit`)
    // Padahal keduanya menunjuk hal yang sama. Hasilnya label "BAB" tercetak
    // tetapi isinya cuma mengulang nama kitab.
    //
    // CARA YANG BENAR: tentukan dulu bagiannya (tingkat) dari field Arab, lalu
    // ambil ketiga bentuk tulisan untuk tingkat yang SAMA.
    // ---------------------------------------------------------------------
    const buangHarakat = (s) => String(s || '').replace(/[\u064B-\u0652\u0653-\u065F\u0670\u0640\u06D6-\u06ED]/g, '');

    // Pisahkan "kitab - bab" pada tiap field. Kalau tidak ada pemisah, tingkatnya
    // ditentukan dari penanda kata.
    //
    // PENTING: pencocokan HARUS tahan diakritik. Percobaan sebelumnya memakai
    // `/^kitab\b/i` yang TIDAK cocok dengan "Kitābu Alʼimārati" (ada ā), sehingga
    // transliterasi NAMA KITAB malah dianggap bab. Karena itu huruf berdiakritik
    // dinormalkan lebih dulu: ā->a, ḥ->h, ṣ->s, dan seterusnya.
    const normalLatin = (s) => String(s || '')
      .toLowerCase()
      .replace(/[\u0101\u00e1\u00e0\u00e4\u00e2]/g, 'a')   // ā á à ä â
      .replace(/[\u0113\u00e9\u00e8\u00eb\u00ea]/g, 'e')   // ē é è ë ê
      .replace(/[\u012b\u00ed\u00ec\u00ef\u00ee]/g, 'i')   // ī í ì ï î
      .replace(/[\u014d\u00f3\u00f2\u00f6\u00f4]/g, 'o')   // ō ó ò ö ô
      .replace(/[\u016b\u00fa\u00f9\u00fc\u00fb]/g, 'u')   // ū ú ù ü û
      .replace(/[\u1e25\u1e96]/g, 'h')                     // ḥ
      .replace(/[\u1e63\u015f]/g, 's')                     // ṣ ş
      .replace(/[\u1e0d]/g, 'd')                           // ḍ
      .replace(/[\u1e6d]/g, 't')                           // ṭ
      .replace(/[\u1e93\u1e95]/g, 'z')                     // ẓ
      .replace(/[\u2018\u2019\u02bb\u02bc\u201b`']/g, "'");

    function pisahTingkat(nilai) {
      const mentah = String(nilai || '').trim();
      if (!mentah) return { kitab: '', bab: '' };
      const bagian = mentah.split(' - ');
      if (bagian.length >= 2) {
        return { kitab: bagian[0].trim(), bab: bagian.slice(1).join(' - ').trim() };
      }
      const polosAr = buangHarakat(mentah);
      const polosLa = normalLatin(mentah);
      const diawaliKitab = /^\s*\u0643\u062a\u0627\u0628/.test(polosAr) || /^kitab/.test(polosLa);
      const adaBab = polosAr.includes('\u0628\u0627\u0628') || /\bbab\b/.test(polosLa);
      if (diawaliKitab && !adaBab) return { kitab: mentah, bab: '' };
      // Diawali "باب"/"Bab" ATAU bentuk lain -> itu BAB.
      return { kitab: '', bab: mentah };
    }

    const tAr = pisahTingkat(m.b_ar);
    const tTr = pisahTingkat(m.b_translit);
    const tId = pisahTingkat(m.b);
    const bersihKurung = (s) => String(s || '').replace(/\s*\([^)]*\)/g, '').trim();

    // "Apakah ada bab?" diputuskan dari GABUNGAN ketiga field — kalau salah satu
    // menyatakan ada bab, berarti memang ada bab.
    const adaBab = !!(tAr.bab || tTr.bab || tId.bab);
    const adaKitab = !!(tAr.kitab || tTr.kitab || tId.kitab);

    let kitabArab = '', babArab = '', kitabIndo = '', babIndo = '';
    if (adaBab) {
      babArab = tAr.bab;
      babIndo = bersihKurung(tId.bab) || bersihKurung(tTr.bab);
    }
    if (adaKitab) {
      kitabArab = tAr.kitab;
      kitabIndo = bersihKurung(tId.kitab) || bersihKurung(tTr.kitab);
    }
    // Kalau HANYA salah satu tingkat yang ada, field lainnya dipakai sebagai
    // sumber bentuk tulisan kedua (Arab <-> Latin) untuk tingkat yang sama.
    if (adaBab && !babArab && tTr.bab) babArab = tTr.bab;
    if (adaBab && !babIndo && tTr.bab) babIndo = bersihKurung(tTr.bab);

    const babTeks = babIndo || babArab || '';
    const kitabTeks = kitabIndo || kitabArab || '';
    const nilaiUrl = nilaiKelayakanUrlSumber(m.url);

    // Kaitan ke hadis lain di web kita yang sumbernya SAMA.
    // Ini aman: memakai nomor + kitab, bukan nomor saja.
    let hadisTerkait = null;
    try { hadisTerkait = findHadithByMukhrij(m); } catch (e) { hadisTerkait = null; }

    return {
      kitabNama: getIndoBookName(m.n_translit, m.n_ar),
      kitabKode: classifyMukhrijBook(m.n_translit),
      kitabArab,
      kitabIndo,
      kitabTeks,
      babTeks,
      babArab,
      // Nomor sumber: nomor DI DALAM kitab itu, bukan nomor global.
      nomor: (m.no != null && String(m.no).trim()) ? String(m.no).trim() : '',
      url: m.url || '',
      urlLayak: nilaiUrl.layak,
      statusKualitas: statusKualitasSumber(m, babTeks),
      hadisTerkait,
      provenance: PROVENANCE_KORPUS.kitab_bab,
    };
  });

  // Deduplikasi sumber identik (misal kitab & nomor sama dengan salah satunya kosong)
  const seenSrc = new Map();
  for (const item of mapped) {
    const key = `${item.kitabKode || item.kitabNama}::${item.nomor}`;
    const prev = seenSrc.get(key);
    if (!prev) {
      seenSrc.set(key, item);
    } else {
      const prevScore = (prev.kitabTeks ? 2 : 0) + (prev.babTeks ? 2 : 0) + (prev.urlLayak ? 1 : 0);
      const curScore = (item.kitabTeks ? 2 : 0) + (item.babTeks ? 2 : 0) + (item.urlLayak ? 1 : 0);
      if (curScore > prevScore) seenSrc.set(key, item);
    }
  }
  return Array.from(seenSrc.values());
}

/**
 * Teks nomor yang JUJUR — tidak boleh terkesan nomor global.
 * Instruksi bagian 6 & 14.
 */
function labelNomorSumber(s) {
  if (!s.nomor) return 'Nomor belum tersedia';
  return `No. ${s.nomor} <span class="nomor-ket">(nomor pada sumber ${escapeHtml(s.kitabNama)})</span>`;
}

// ============================================================================
// PHASE 3 — TAMPILAN TAKHRIJ
// ----------------------------------------------------------------------------
// Kartu sumber asli (أصول الحديث) + ringkasan takhrij (التخريج).
// Semua dari data nyata. Yang tidak ada ditulis "belum tersedia".
// ============================================================================

/**
 * Kartu "SUMBER ASLI" — satu kartu per kitab tempat hadis tercatat.
 *
 * CATATAN PENTING (hasil pemeriksaan GAMBAR di peramban Chromium):
 * Dataset kita TIDAK selalu menyebut kitab DAN bab sekaligus. Kolom
 * `b_ar`/`b` bisa memuat salah satu saja:
 *
 *   "بَدْءُ الوَحْيِ"       -> hanya BAB
 *   "كِتَابُ الإِمَارَةِ"   -> hanya KITAB
 *   "كتاب الإيمان - باب .." -> kitab + bab
 *
 * Versi pertama kartu ini menampilkan "Kitab: Belum tersedia" di sebelah bab
 * yang ADA — dan setelah dilihat gambarnya, itu MEMBINGUNGKAN: seolah ada dua
 * informasi hilang, padahal dataset hanya menyebut tingkat yang satu. Karena
 * itu baris "Kitab" hanya ditampilkan bila datanya memang menyebut kitab.
 */
function buildKartuSumberHtml(h) {
  const daftar = susunDaftarSumber(h);
  if (!daftar.length) {
    return `<div class="sumber-kosong">Sumber belum tersedia dalam korpus ini.</div>`;
  }

  const kartu = daftar.map((s, i) => {
    const badge = badgeKualitasHtml(s.statusKualitas);

    const barisKitab = s.kitabTeks
      ? `<div><dt>Kitab</dt><dd>${escapeHtml(s.kitabTeks)}</dd></div>`
      : '';
    // Bab: tampilkan ARAB sebagai utama (ini korpus turats), Latin sebagai
    // pendamping.
    //
    // CATATAN (dari pemeriksaan gambar): dataset tidak selalu konsisten
    // menyebut tingkatnya. Contoh nyata "مُسْنَدُ عَبْدِ اللهِ بْن عُمَرَ" pada
    // Musnad Ahmad itu sebenarnya JUDUL KITAB di dalamnya, tetapi tersimpan di
    // kolom yang sama dengan bab. Karena itu labelnya netral "Kitab / Bab".
    //
    // Label HANYA dipasang bila barisnya benar-benar berisi teks. Versi
    // sebelumnya mencetak label walau isinya kosong (terjadi pada Ṣaḥīḥ Muslim:
    // ada Kitab, bab kosong) sehingga muncul label menggantung tanpa isi.
    const adaKitab = !!s.kitabTeks;
    const adaBab = !!s.babTeks;
    const labelTingkat = adaKitab ? 'Bab' : 'Kitab / Bab';
    // PENGAMAN (ditemukan dari potret gambar di HP 320px): kalau isi bab
    // SAMA dengan isi kitab, berarti dataset tidak memisahkan keduanya —
    // jangan cetak barisnya, karena hanya akan mengulang teks yang sama.
    // Versi sebelumnya mencetak label "BAB" kosong pada Ṣaḥīḥ Bukhari & Muslim.
    const babSamaDenganKitab = adaBab && adaKitab &&
      s.babTeks.replace(/\s+/g, ' ').trim() === s.kitabTeks.replace(/\s+/g, ' ').trim();
    const barisBab = (adaBab && !babSamaDenganKitab)
      ? `<div><dt>${labelTingkat}</dt><dd><span class="bab-arab" dir="rtl" lang="ar">${escapeHtml(s.babArab || '')}</span>` +
        (s.babArab && s.babTeks !== s.babArab ? `<span class="bab-latin">${escapeHtml(s.babTeks)}</span>` : '') +
        `</dd></div>`
      : '';
    // Bila tidak ada kitab DAN tidak ada bab (atau babnya cuma mengulang kitab),
    // katakan sekali saja kalau memang tidak ada isinya.
    const barisKosong = (!adaKitab && !adaBab)
      ? `<div><dt>Kitab / Bab</dt><dd><span class="sumber-kosong-teks">Belum tersedia</span></dd></div>`
      : '';

    const extSunnah = (s.hadisTerkait && s.urlLayak)
      ? ` <a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()" class="sumber-aksi" style="text-decoration:none;margin-inline-start:6px;" title="Buka sumber asli di Sunnah.com">Sunnah.com &#8599;</a>`
      : '';
    const tombol = s.hadisTerkait
      ? `<button type="button" class="sumber-aksi" onclick="event.stopPropagation(); openHadithFromJelajah('${s.hadisTerkait.id}')">Lihat hadis ini &rarr;</button>${extSunnah}`
      : (s.urlLayak
        ? `<button type="button" class="sumber-aksi" onclick="event.stopPropagation(); window.open('${escapeJsString(s.url)}','_blank')">Buka sumber &rarr;</button>`
        : `<span class="sumber-aksi-mati">Referensi tersedia, tautan langsung belum tersedia.</span>`);

    return `
      <div class="sumber-kartu">
        <div class="sumber-kartu-head">
          <span class="sumber-nomor">${i + 1}</span>
          <strong class="sumber-kitab">${escapeHtml(s.kitabNama)}</strong>
        </div>
        <dl class="sumber-fakta">
          ${barisKitab}
          ${barisBab}
          ${barisKosong}
          <div><dt>Nomor</dt><dd>${labelNomorSumber(s)}</dd></div>
        </dl>
        <div class="sumber-kartu-kaki">${badge}${tombol}</div>
      </div>`;
  }).join('');

  return `<div class="sumber-daftar">${kartu}</div>` +
    `<div class="sumber-catatan">Setiap kitab memiliki penomoran dan bab sendiri. ` +
    `Nomor di atas adalah nomor pada kitab tersebut, bukan nomor global. ` +
    `Sebagian sumber hanya mencantumkan kitab atau babnya saja — yang tidak ` +
    `disebutkan dataset tidak dikira-kira.</div>`;
}

// CATATAN (v173): fungsi buildRingkasTakhrijHtml() DIHAPUS.
// Alasannya: isinya sama dengan buildKartuSumberHtml() — sama-sama daftar kitab
// tempat hadis tercatat. Menampilkan hal yang sama dua kali dengan judul berbeda
// itulah yang membuat tab Takhrij membingungkan. Sekarang cukup satu daftar.

function buildMukhrijListHtml(h) {

  const rawSources = Array.isArray(h.mukhrij) && h.mukhrij.length
    ? h.mukhrij
    : (Array.isArray(h.sources) ? h.sources : []);
  const base = rawSources.map((rawSource) => {
    // Data lama memakai beberapa nama properti berbeda; satukan sebelum dirender.
    const m = { ...rawSource, ...normalizeMukhrijSource(rawSource) };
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

    if (kitabFallback) kitabFallback = kitabFallback.replace(/\s*\([^)]*\)/g, "").trim();
    if (babFallback) babFallback = babFallback.replace(/\s*\([^)]*\)/g, "").trim();

    if (kitabFallback.toLowerCase() === "kitab aam" || kitabAr === "كتاب عام") {
      kitabAr = "كتاب عام";
      kitabFallback = "Kitab Aam";
    }

    const bookName = getIndoBookName(m.n_translit, m.n_ar);
    const matchedHadith = findHadithByMukhrij(m);
    const bKey = classifyMukhrijBook(m.n_translit);
    const vMatch = getVerificationSync(m);
    const vHtml = verifBadgeHtml(vMatch, bKey);

    // Tautan luar hanya dipasang bila TERSEDIA hadis di web kita sendiri,
    // atau bila tautannya benar-benar menunjuk ke satu hadis tertentu.
    // Selain itu barisnya tetap tampil — hanya tanpa tombol yang menyesatkan.
    const nilaiUrl = nilaiKelayakanUrlSumber(m.url);
    const bisaDiklik = !!matchedHadith || nilaiUrl.layak;
    const clickAttr = !bisaDiklik
      ? ''
      : (matchedHadith
        ? `onclick="event.stopPropagation(); openHadithFromJelajah('${matchedHadith.id}')"`
        : `onclick="event.stopPropagation(); window.open('${escapeJsString(m.url)}', '_blank')"`);
    const kelasKlik = bisaDiklik ? ' clickable-mukhrij' : '';

    // Keterangan pengganti tombol. Sengaja menjelaskan APA ADANYA, tanpa
    // menyalahkan sumber dan tanpa berpura-pura tautannya ada.
    const extLink = (matchedHadith && nilaiUrl.layak)
      ? ` <a href="${escapeHtml(m.url)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()" style="font-size:11px;color:var(--studio-secondary);text-decoration:underline;margin-inline-start:6px;" title="Buka rujukan asli di Sunnah.com">Sunnah.com &#8599;</a>`
      : '';
    const petunjuk = matchedHadith
      ? `<span style="font-size: 11px; color: var(--studio-accent); margin-inline-start: 6px; font-weight: 600;">(Lihat Hadis &rarr;)</span>${extLink}`
      : (nilaiUrl.layak
        ? '<span style="font-size: 11px; color: var(--studio-accent); margin-inline-start: 6px; font-weight: 600;">(Sumber &rarr;)</span>'
        : '<span style="font-size: 11px; color: var(--studio-muted); margin-inline-start: 6px;">tautan sumber belum dapat dipastikan</span>');

    return `
      <div class="mukhrij-item${kelasKlik} mukhrij-row" ${clickAttr}>
        <span style="color: var(--studio-accent); margin-inline-end: 8px;">&bull;</span>
        <span>
          <strong>${escapeHtml(bookName)}</strong>, bab <span class="translit-placeholder" data-arabic="${escapeHtml(babAr || kitabAr)}" data-fallback="${escapeHtml(babFallback || kitabFallback)}">${escapeHtml(babFallback || kitabFallback)}</span>, no. ${escapeHtml(String(m.no ?? ''))}${petunjuk}
        </span>
        ${vHtml}
      </div>
    `;
  });

  // ===== Perkaya: tambahkan takhrij paralel (riwayat lain dari index kemiripan) =====
  // Supaya Katalog Mukhrij tidak cuma 1-2 item saat hadis diriwayatkan di banyak kitab.
  let extraHtml = "";
  try {
    const parallel = findParallelRiwayat(h);
    if (parallel.length) {
      const seen = new Set();
      (h.mukhrij || []).forEach(m => {
        const bKey = classifyMukhrijBook(m.n_translit);
        if (bKey) seen.add(bKey + '_' + String(m.no || '').trim());
      });
      const extras = parallel.filter(p => {
        if (!p.source || !p.hadith) return false;
        const bKey = classifyMukhrijBook(p.source.n_translit);
        if (!bKey) return false;
        const key = bKey + '_' + String(p.source.no || (p.source.n_translit || '')).trim();
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      }).slice(0, 10);
      extraHtml = extras.map(p => {
        const otherBook = getIndoBookName(p.source.n_translit, p.source.n_ar);
        const noLabel = p.source.no ? ` No. ${p.source.no}` : '';
        const simPct = Math.round((p.sim || 1) * 100);
        // ISTILAH NETRAL (v174): dulu "Mutāba'ah"/"Syāhid" — itu klaim sanad,
        // padahal yang dihitung kemiripan teks. Sekarang netral.
        const chainLabel = p.chain === 'sesumber' ? 'sesumber kitab' : 'matan mirip';
        return `
          <div class="mukhrij-item clickable-mukhrij mukhrij-row parallel-extra" onclick="event.stopPropagation(); openHadithFromJelajah('${p.hadith.id}')">
            <span style="color:var(--grade-shahih-text); margin-inline-end: 8px;">⇄</span>
            <span>
              <strong>${otherBook}</strong>${noLabel} <span style="font-size:11px; color:var(--grade-shahih-text); font-weight:600;">(riwayat lain &middot; ${chainLabel} &middot; kemiripan teks ${simPct}%)</span> <span style="font-size:11px; color:var(--studio-accent); font-weight:600;">Lihat →</span>
            </span>
          </div>`;
      }).join('');
    }
  } catch (e) {
    console.warn("Gagal perkaya katalog mukhrij:", e);
  }
  return base.join('') + extraHtml;
}

function renderMukhrijVerification(h, container) {
  const keys = getHadithBookKeys(h);
  keys.forEach(k => {
    ensureVerificationLoaded(k).then(() => {
      try {
        const listEl = container.querySelector('.mukhrij-list');
        if (listEl) listEl.innerHTML = buildMukhrijListHtml(h);
      } catch (e) { console.warn('Refresh verifikasi gagal', e); }
    });
  });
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
  if (!id && id !== 0) return null;
  if (typeof id === 'string' && (id.startsWith('dyn_') || id.startsWith('online_'))) {
    return DYNAMIC_HADITH_CACHE[id] || null;
  }
  const numId = parseInt(id, 10);
  if (isNaN(numId)) return null;
  if (HADIS_ID_MAP[numId]) return HADIS_ID_MAP[numId];
  if (Array.isArray(HADIS_DB) && HADIS_DB.length > 0) {
    const found = HADIS_DB.find(x => x.id === numId || x.i === numId);
    if (found) {
      HADIS_ID_MAP[numId] = found;
      return found;
    }
  }
  const chunkIdx = Math.floor((numId - 1) / 500);
  if (chunkCache[chunkIdx]) {
    const items = Array.isArray(chunkCache[chunkIdx]) ? chunkCache[chunkIdx] : (chunkCache[chunkIdx].hadiths || []);
    const foundInChunk = items.find(item => String(item.id) === String(numId));
    if (foundInChunk) {
      HADIS_ID_MAP[numId] = foundInChunk;
      return foundInChunk;
    }
  }
  // Fallback stub hadis agar relasi paralel dan komparasi tidak pernah drop
  if (numId > 0) {
    const stub = { id: numId, sources: [], sanad: [], mukhrij: [], ulama: [], status: 'sahih' };
    HADIS_ID_MAP[numId] = stub;
    return stub;
  }
  return null;
}

function loadChunkScript(chunkIdx) {
  return new Promise((resolve, reject) => {
    if (typeof LOADED_HADITH_CHUNKS !== 'undefined' && LOADED_HADITH_CHUNKS[chunkIdx]) {
      resolve(LOADED_HADITH_CHUNKS[chunkIdx]);
      return;
    }
    const script = document.createElement('script');
    script.src = `${getAppRoot()}chunks/chunk_${chunkIdx}.js?v=355`;
    
    const timeoutId = setTimeout(() => {
      script.onload = null;
      script.onerror = null;
      script.remove();
      reject(new Error(`Pemuatan script chunks/chunk_${chunkIdx}.js melampaui batas waktu (timeout)`));
    }, 15000);
    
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

// Data etalase (grading beratribusi + takhrij layak tampil + takhrij Dorar) per chunk.
// Dimuat lazily via fetch + batas waktu keras: TIDAK BOLEH menggantung render detail —
// bila gagal/lewat waktu, tab tetap jalan dengan data lama yang berlabel jujur.
const ETA_CACHE = {};
function loadEtaScript(chunkIdx) {
  if (ETA_CACHE[chunkIdx]) return Promise.resolve(ETA_CACHE[chunkIdx]);
  ETA_CACHE[chunkIdx] = (async () => {
    try {
      const ctrl = new AbortController();
      const tid = setTimeout(() => ctrl.abort(), 8000);
      // PENTING: tanpa query string — Vercel bisa meng-cache 404 utk URL ber-query
      // terlalu lama; URL polos pulih sendiri setelah propagasi selesai.
      const resp = await fetch(getAppRoot() + 'etalase/g/eta_' + chunkIdx + '.js', { signal: ctrl.signal });
      clearTimeout(tid);
      if (!resp.ok) return {};
      const txt = await resp.text();
      const s = document.createElement('script');
      s.textContent = txt;
      document.head.appendChild(s); s.remove();
    } catch (e) { /* diam: etalase bersifat pelengkap */ }
    return (typeof HADIS_ETA !== 'undefined' && HADIS_ETA[chunkIdx]) ? HADIS_ETA[chunkIdx] : {};
  })();
  return ETA_CACHE[chunkIdx];
}

async function ensureHadithDetails(h) {
  if (!h) return null;
  if (typeof h.id === 'string' && h.id.startsWith('dyn_')) {
    return h;
  }
  if (h._fullChunkLoaded && h.fawaid) {
    return h;
  }
  const chunkIdx = Math.floor((h.id - 1) / 500);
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
        // Timeout longgar (10s): file chunk ±1,5MB — koneksi lambat tapi sah
        // tidak boleh langsung digugurkan (dulu 1,5s → sering "Gagal memuat detail")
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000);
        const response = await fetch(`${getAppRoot()}chunks/chunk_${chunkIdx}.json?v=355`, {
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
  const items = Array.isArray(chunkData) ? chunkData : (Array.isArray(chunkData?.hadiths) ? chunkData.hadiths : []);
  const fullHadith = items.find(item => String(item.id) === String(h.id));
  if (fullHadith) {
    Object.assign(h, fullHadith);
    h._fullChunkLoaded = true;
    h.sanad = fullHadith.sanad || [];
    h.ulama = fullHadith.ulama || [];
    h.mukhrij = fullHadith.mukhrij || [];
    h.hukum_detail = fullHadith.hukum_detail || '';
    h.arabic = fullHadith.arabic || h.arabic || '';
    h.terjemah = fullHadith.terjemah || h.terjemah || '';
    h.fawaid = fullHadith.fawaid || '';
    h.rawi_awal = fullHadith.rawi_awal || h.rawi_awal || '';
    h.sources = fullHadith.sources || h.sources || [];
    h.status = fullHadith.status || h.status || 'sahih';
    // Integritas Naskah Turats (Epik 1.1 & 1.5): Hindari injeksi terjemahan AI sintetis.
    if (!h.terjemah || h.terjemah.toLowerCase().includes('belum tersedia')) {
      h._isUntranslated = true;
    }
    // Perkaya peta sumber (kitab+nomor → id hadis) dari katalog mukhrij lengkap.
    (Array.isArray(h.mukhrij) ? h.mukhrij : []).forEach(rawSource => {
      const m = normalizeMukhrijSource(rawSource);
      const bKey = classifyMukhrijBook(m.n_translit);
      const key = buildSourceKey(bKey, m.no);
      if (bKey && key && SOURCE_LOOKUP[key] === undefined) {
        SOURCE_LOOKUP[key] = h.id;
      }
    });
    // Data etalase (grading beratribusi, takhrij layak tampil, takhrij Dorar).
    // Non-fatal & non-blocking: muat di background agar render kartu hadis langsung instan.
    loadEtaScript(chunkIdx).then(eta => {
      h._eta = (eta && eta[String(h.id)]) ? eta[String(h.id)] : {};
    }).catch(() => { h._eta = {}; });
  }
  return h;
}

// Fast source → hadith ID lookup map, built during groupHadithsByBook
// Fast id → hadith object map, built during groupHadithsByBook

function buildSourceKey(bookKeyword, number) {
  const normalizedBook = String(bookKeyword || '').trim();
  const normalizedNumber = String(number ?? '').trim();
  if (!normalizedBook || !normalizedNumber) return null;
  return normalizedBook + '_' + normalizedNumber;
}

function normalizeMukhrijSource(source) {
  if (!source) return null;
  if (typeof source === 'object') {
    return {
      n_translit: String(source.n_translit || source.book || source.name || ''),
      n_ar: String(source.n_ar || ''),
      no: String(source.no ?? source.number ?? '').trim(),
      url: source.url || ''
    };
  }
  const text = String(source);
  const match = text.match(/^(.*?)\s+No\.?\s*(.+)$/i);
  return { n_translit: (match ? match[1] : text).trim(), n_ar: '', no: (match ? match[2] : '').trim(), url: '' };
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
  if (lower.includes('malik') || lower.includes('muwat') || lower.includes('muaa')) return 'malik';
  return null;
}

function findHadithByMukhrij(m) {
  if (!m) return null;
  const bKey = classifyMukhrijBook(String(m.n_translit || ''));
  if (!bKey) return null;
  const key = buildSourceKey(bKey, m.no);
  if (!key) return null;
  const id = SOURCE_LOOKUP[key];
  if (id !== undefined) {
    return HADIS_ID_MAP[id] || null;
  }
  return null;
}

var PARALLEL_INDEX = (typeof window !== 'undefined' && window.PARALLEL_INDEX) ? window.PARALLEL_INDEX : null;
let PARALLEL_INDEX_LOADING = null;
function ensureParallelIndexLoaded() {
  if (typeof PARALLEL_INDEX !== 'undefined' && PARALLEL_INDEX) return Promise.resolve(PARALLEL_INDEX);
  if (typeof window !== 'undefined' && window.PARALLEL_INDEX) {
    PARALLEL_INDEX = window.PARALLEL_INDEX;
    return Promise.resolve(PARALLEL_INDEX);
  }
  if (PARALLEL_INDEX_LOADING) return PARALLEL_INDEX_LOADING;
  PARALLEL_INDEX_LOADING = new Promise((resolve) => {
    const script = document.createElement('script');
    script.src = getAppRoot() + 'parallel_index.js';
    script.onload = () => {
      if (typeof window !== 'undefined' && window.PARALLEL_INDEX) {
        PARALLEL_INDEX = window.PARALLEL_INDEX;
      }
      console.log("Parallel index dimuat:", Object.keys(PARALLEL_INDEX || {}).length, "hadits");
      resolve(PARALLEL_INDEX);
    };
    script.onerror = (e) => {
      console.warn("Gagal memuat parallel_index.js:", e);
      PARALLEL_INDEX = null;
      resolve(null);
    };
    document.head.appendChild(script);
  });
  return PARALLEL_INDEX_LOADING;
}

// ==========================================================================
// INDEX PENCARIAN TEKS-PENUH (FTS) — pelengkap opsional
// Index ringkas hanya menyimpan ±100 karakter pertama tiap hadis, sehingga
// kata kunci yang muncul di tengah/akhir hadis tidak ditemukan. File
// hadis_search_fts.js berisi teks Arab & terjemah yang lebih panjang
// (disarikan dari chunks, sudah dinormalisasi). Dimuat di belakang layar
// setelah aplikasi siap; pencarian tetap berjalan normal tanpa file ini.
// ==========================================================================
let HADIS_FTS = (typeof window !== 'undefined' && window.HADIS_FTS) ? window.HADIS_FTS : null;
let HADIS_FTS_LOADING = null;
function ensureFtsIndexLoaded() {
  if (HADIS_FTS) return Promise.resolve();
  if (HADIS_FTS_LOADING) return HADIS_FTS_LOADING;
  HADIS_FTS_LOADING = new Promise((resolve) => {
    const script = document.createElement('script');
    script.src = getAppRoot() + 'hadis_search_fts.js?v=355';
    script.onload = () => {
      HADIS_FTS = (typeof window !== 'undefined' && window.HADIS_FTS) ? window.HADIS_FTS : null;
      console.log('Index teks-penuh dimuat:', HADIS_FTS ? Object.keys(HADIS_FTS).length : 0, 'hadits');
      // Optimasi v127: teruskan FTS ke worker (terpisah agar sync awal ringan).
      syncSearchWorkerFts();
      resolve();
    };
    script.onerror = () => {
      console.warn('Gagal memuat hadis_search_fts.js · pencarian memakai index ringkas saja');
      resolve();
    };
    document.head.appendChild(script);
  });
  return HADIS_FTS_LOADING;
}
// Panggil saat browser benar-benar senggang. File FTS besar (±40MB) — JANGAN
// diunduh di awal kunjungan: unduhannya menyedot bandwidth dan membuat muat
// chunk detail (yang ber-timeout pendek) gagal di koneksi lambat.
function scheduleFtsLoad() {
  const start = () => {
    setTimeout(() => { ensureFtsIndexLoaded(); }, 60000);
  };
  if ('requestIdleCallback' in window) requestIdleCallback(start, { timeout: 20000 });
  else setTimeout(start, 20000);
}

// Temukan riwayat paralel / syawahid & mutaba'at: hadits lain yang tertera
// dalam mukhrij hadits ini (kitab+nomor sama) tapi id berbeda.
function findParallelRiwayat(h) {
  if (!h) return [];
  const results = [];
  const currentId = String(h.id);
  const seenIds = new Set([currentId]);
  const markSeen = (id) => seenIds.add(String(id));
  const isSeen = (id) => seenIds.has(String(id));
  // 1) Jalur lama: riwayat sesumber-kitab & nomor sama (dari SOURCE_LOOKUP)
  if (Array.isArray(h.mukhrij) && h.mukhrij.length) {
    h.mukhrij.forEach(rawSource => {
      const m = normalizeMukhrijSource(rawSource);
      if (!m) return;
      const bKey = classifyMukhrijBook(m.n_translit);
      if (!bKey) return;
      const key = buildSourceKey(bKey, m.no);
      if (!key) return;
      const id = SOURCE_LOOKUP[key];
      if (id !== undefined && !isSeen(id)) {
        const other = HADIS_ID_MAP[id] || findHadith(id);
        if (other) {
          markSeen(id);
          results.push({ hadith: other, source: normalizeMukhrijSource(m), sim: 1, mode: 'source-sama' });
        }
      }
    });
  }
  // 2) Jalur baru: index kemiripan matan Arab (Syāhid & Mutāba'ah lintas kitab)
  const pIndex = (typeof PARALLEL_INDEX !== 'undefined' && PARALLEL_INDEX) ? PARALLEL_INDEX : (typeof window !== 'undefined' ? window.PARALLEL_INDEX : null);
  if (pIndex) {
    const entries = pIndex[h.id] || pIndex[String(h.id)];
    if (Array.isArray(entries)) {
      const utamaRawi = normalizeRawiAwal(h.rawi_awal || (h.sanad && h.sanad[1] ? h.sanad[1].name_translit : ''));
      for (const [pid, sim] of entries) {
        if (isSeen(pid)) continue;
        if (typeof sim === 'number' && sim < 0.40) continue;
        const other = HADIS_ID_MAP[pid] || findHadith(pid);
        if (!other) continue;
        markSeen(pid);
        let src = (other.mukhrij && other.mukhrij[0]) ? normalizeMukhrijSource(other.mukhrij[0]) : null;
        if (!src && other.sources && other.sources.length) {
          src = normalizeMukhrijSource(other.sources[0]);
        }
        if (!src) {
          src = { n_translit: 'Hadis #' + pid, n_ar: '', no: String(pid), url: '' };
        }
        // Klasifikasi ilmiah: Mutāba'ah bila rawi awal (sahabat) SAMA — penguat jalur;
        // Syāhid bila rawi awal BEDA — penguat dari sahabat lain. (Fuzzy: varian nama & honorifik dibuang)
        const otherRawi = normalizeRawiAwal(other.rawi_awal || (other.sanad && other.sanad[1] ? other.sanad[1].name_translit : ''));
        const chainType = (utamaRawi && otherRawi && rawiSamePerson(utamaRawi, otherRawi)) ? 'mutabaah' : 'syahid';
        results.push({ hadith: other, source: src, sim: sim, mode: 'kemiripan-teks', chain: chainType });
      }
    }
  }
  return results;
}

// Muat detail (termasuk sanad) untuk hadis-hadis pembanding.
// Hadis paralel diambil dari indeks ringkas yang HANYA memuat teks & sumber —
// `.sanad` belum ada. Tanpa memuat detail lebih dulu, jalur percabangan dan
// titik temu tidak bisa dihitung sama sekali (inilah sebab blok tersebut dulu
// tidak pernah muncul).
//
// Dibatasi jumlahnya agar tetap ringan: cukup untuk menghitung titik temu,
// tidak perlu seluruh 40+ jalur. Kegagalan satu hadis tidak menggagalkan
// yang lain.
async function muatDetailJalurParalel(h, batas) {
  const max = batas || 12;
  if (!h) return [];
  let daftar = [];
  try {
    daftar = findParallelRiwayat(h).slice(0, max);
  } catch (e) {
    console.warn('Gagal mengambil jalur paralel:', e);
    return [];
  }
  await Promise.all(daftar.map(p => {
    if (!p || !p.hadith || typeof p.hadith.id === 'undefined') return null;
    return ensureHadithDetails(p.hadith).catch(() => null);
  }));
  h._parallelHydrated = true;
  return daftar;
}

// ==========================================================================
// TITIK TEMU SANAD (Common Link) — Isnād Bundle
// --------------------------------------------------------------------------
// Ketika beberapa jalur (turuq) sebuah hadis dihamparkan bersamaan, sebagian
// perawi muncul di LEBIH DARI SATU jalur. Perawi itulah "titik temu" — dan
// itulah yang membuat hubungan antar-jalur terlihat, bukan sekadar daftar.
// --------------------------------------------------------------------------
// Ketika beberapa jalur (turuq) sebuah hadis dihamparkan bersamaan, sebagian
// perawi muncul di LEBIH DARI SATU jalur. Perawi itulah "titik temu" — dan
// itulah yang membuat hubungan antar-jalur terlihat, bukan sekadar daftar.
//
// Istilah mengikuti literatur studi hadis (Juynboll; distandarkan Little 2022):
//   Common Link        -> titik temu        : perawi tempat >=3 jalur bertemu
//   Partial Common Link-> titik temu cabang : perawi tempat 2 jalur bertemu
//
// PRINSIP YANG DIJAGA: fungsi ini hanya MENGHITUNG PERULANGAN.
// Ia tidak menilai apakah titik temu itu asli, tidak menentukan derajat, dan
// tidak menyimpulkan apa pun tentang keabsahan hadis. Penilaian tetap milik
// ulama yang tercatat (lihat daftar penilai pada panel derajat).
// ==========================================================================
function hitungTitikTemu(chainUtama, cabangList) {
  // Kumpulkan seluruh jalur: jalur utama di indeks 0, lalu setiap cabang.
  const jalur = [];
  if (Array.isArray(chainUtama) && chainUtama.length) jalur.push({ idx: 0, chain: chainUtama });
  (cabangList || []).forEach((b, i) => {
    const ch = b && b.chain;
    if (Array.isArray(ch) && ch.length) jalur.push({ idx: i + 1, chain: ch });
  });
  if (jalur.length < 2) return [];   // satu jalur tidak membentuk titik temu

  // Peta: nama perawi (dinormalkan) -> daftar jalur tempat ia muncul.
  const peta = new Map();
  jalur.forEach(j => {
    const sudahDihitung = new Set();   // satu rawi dihitung sekali per jalur
    j.chain.forEach(r => {
      if (!r) return;
      const nama = (r.name_translit || '').trim();
      if (!nama) return;
      const kunci = normalizeRawiAwal(nama) || nama.toLowerCase();
      if (!kunci || sudahDihitung.has(kunci)) return;
      sudahDihitung.add(kunci);
      if (!peta.has(kunci)) peta.set(kunci, { nama: nama, jalur: new Set(), node: r });
      peta.get(kunci).jalur.add(j.idx);
    });
  });

  const hasil = [];
  for (const [, v] of peta) {
    if (v.jalur.size < 2) continue;
    // Rasulullah ﷺ selalu ada di setiap jalur. Menandai beliau sebagai
    // "titik temu" tidak memberi informasi apa pun, dan bisa disalahpahami
    // seolah beliau dianggap perantara buatan. Jadi dikecualikan.
    if (v.node && (v.node.status === 'ma\'sum' || /ras[uū]l|nabi/i.test(v.nama))) continue;
    hasil.push({
      nama: v.nama,
      jumlahJalur: v.jalur.size,
      jalur: Array.from(v.jalur).sort((a, b) => a - b),
      jenis: v.jalur.size >= 3 ? 'utama' : 'cabang',
      status: v.node ? (v.node.status || '') : '',
      peran: v.node ? (v.node.role || '') : ''
    });
  }
  // Titik temu terkuat lebih dulu; bila sama, nama lebih pendek (biasanya
  // perawi yang lebih dikenal) ditampilkan dulu agar stabil & mudah dibaca.
  hasil.sort((a, b) => b.jumlahJalur - a.jumlahJalur || a.nama.length - b.nama.length);
  return hasil;
}

// ==========================================================================
// TASYJĪR AL-ṬURUQ — Pohon Jalur Riwayat
// --------------------------------------------------------------------------
// Istilah dari khazanah ilmu hadis: تَشْجِير (dari شجرة = pohon), yaitu
// MENGGAMBAR percabangan jalur-jalur sebuah hadis sehingga titik temunya
// terlihat, bukan sekadar dibaca sebagai daftar.
//
// Ide dasarnya sederhana: setiap sanad adalah daftar BERURUTAN
// (indeks 0 = Rasulullah ﷺ, indeks terakhir = mushannif). Jadi indeks itu
// sendiri sudah menjadi TINGKAT generasi. Bila beberapa jalur dihamparkan
// bersamaan, perawi yang sama akan jatuh pada tingkat yang sama — itulah
// yang membuat percabangan & titik temu terlihat tanpa perlu tata letak acak.
//
// PRINSIP YANG DIJAGA: fungsi ini hanya menyusun data untuk digambar.
// Ia tidak menilai keabsahan titik temu, tidak menentukan derajat, dan tidak
// menyimpulkan apa pun tentang hadis. Penilaian tetap milik ulama tercatat.
// ==========================================================================
// Kamus dan deteksi 9 Imam penyusun kitab (Mushannif / Mukharrij)
const TASYJIR_IMAM_DEF = {
  bukhari: { hid: 5495, nama: 'Al-Imām al-Bukhārī', nama_ar: 'الإمام البخاري', kitab: 'Ṣaḥīḥ al-Bukhārī', key: 'imam_bukhari' },
  muslim: { hid: 6116, nama: 'Al-Imām Muslim', nama_ar: 'الإمام مسلم', kitab: 'Ṣaḥīḥ Muslim', key: 'imam_muslim' },
  tirmidhi: { hid: 10859, nama: 'Al-Imām at-Tirmidhī', nama_ar: 'الإمام الترمذي', kitab: 'Jāmi‘ at-Tirmidhī', key: 'imam_tirmidhi' },
  abi_dawud: { hid: 2577, nama: 'Al-Imām Abū Dāwud', nama_ar: 'الإمام أبو داود', kitab: 'Sunan Abī Dāwud', key: 'imam_abi_dawud' },
  an_nasai: { hid: 9712, nama: 'Al-Imām an-Nasā’ī', nama_ar: 'الإمام النسائي', kitab: 'Sunan an-Nasā’ī', key: 'imam_an_nasai' },
  ibn_majah: { hid: 10935, nama: 'Al-Imām Ibn Mājah', nama_ar: 'الإمام ابن ماجه', kitab: 'Sunan Ibn Mājah', key: 'imam_ibn_majah' },
  ahmad: { hid: 484, nama: 'Al-Imām Aḥmad bin Ḥanbal', nama_ar: 'الإمام أحمد بن حنبل', kitab: 'Musnad Aḥmad', key: 'imam_ahmad' },
  malik: { hid: 5361, nama: 'Al-Imām Mālik bin Anas', nama_ar: 'الإمام مالك بن أنس', kitab: 'Muwaṭṭa’ Mālik', key: 'imam_malik' },
  darimi: { hid: 3741, nama: 'Al-Imām ad-Dārimī', nama_ar: 'الإمام الدارمي', kitab: 'Sunan ad-Dārimī', key: 'imam_darimi' }
};

const TASYJIR_HARF_TO_IMAM = {
  5495: TASYJIR_IMAM_DEF.bukhari,
  6116: TASYJIR_IMAM_DEF.muslim,
  10859: TASYJIR_IMAM_DEF.tirmidhi,
  2577: TASYJIR_IMAM_DEF.abi_dawud,
  9712: TASYJIR_IMAM_DEF.an_nasai,
  10935: TASYJIR_IMAM_DEF.ibn_majah,
  484: TASYJIR_IMAM_DEF.ahmad,
  3562: TASYJIR_IMAM_DEF.ahmad,
  5361: TASYJIR_IMAM_DEF.malik,
  3741: TASYJIR_IMAM_DEF.darimi
};

function normalizeTasyjirText(s) {
  if (!s) return '';
  return String(s)
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[\u064B-\u065F\u0670]/g, '')
    .replace(/^(الإمام|الامام|al-imam|imam)\s+/i, '')
    .trim();
}

function deteksiImamTasyjir(r) {
  if (!r) return null;
  const hid = Number(r.harf_id || r.harfId);
  if (hid && TASYJIR_HARF_TO_IMAM[hid]) return TASYJIR_HARF_TO_IMAM[hid];
  
  const arNorm = normalizeTasyjirText(r.name_ar || '');
  const trNorm = normalizeTasyjirText(r.name_translit || '');
  const combined = `${trNorm} ${arNorm}`;
  
  if (combined.includes('bukhari') || combined.includes('البخاري')) return TASYJIR_IMAM_DEF.bukhari;
  if ((combined.includes('muslim') || combined.includes('مسلم')) && !combined.includes('zuhri') && !combined.includes('الزهري')) return TASYJIR_IMAM_DEF.muslim;
  if (combined.includes('tirmidhi') || combined.includes('tirmidzi') || combined.includes('الترمذي')) return TASYJIR_IMAM_DEF.tirmidhi;
  if (combined.includes('dawud') || combined.includes('daud') || combined.includes('داود') || combined.includes('السجستاني')) return TASYJIR_IMAM_DEF.abi_dawud;
  if (combined.includes('nasai') || combined.includes('النسائي')) return TASYJIR_IMAM_DEF.an_nasai;
  if (combined.includes('majah') || combined.includes('ماجه')) return TASYJIR_IMAM_DEF.ibn_majah;
  if (combined.includes('ahmad bin hanbal') || combined.includes('أحمد بن حنبل') || (combined.includes('ahmad') && combined.includes('hanbal'))) return TASYJIR_IMAM_DEF.ahmad;
  if (combined.includes('malik bin anas') || combined.includes('مالك بن أنس') || (combined.includes('malik') && combined.includes('anas'))) return TASYJIR_IMAM_DEF.malik;
  if (combined.includes('darimi') || combined.includes('الدارمي')) return TASYJIR_IMAM_DEF.darimi;
  
  return null;
}

function bangunPohonTasyjir(chainUtama, cabangList, mukhrijList) {
  // Selalu kloning simpul secara defensif agar tidak memutasi array asli sanad
  const jalur = [];
  if (Array.isArray(chainUtama) && chainUtama.length) {
    jalur.push({
      idx: 0,
      chain: chainUtama.map(r => ({ ...r })),
      label: 'Jalur utama',
      mode: 'utama',
      sim: 1
    });
  }
  (cabangList || []).forEach((b, i) => {
    const ch = b && b.chain;
    if (Array.isArray(ch) && ch.length) {
      jalur.push({
        idx: i + 1,
        chain: ch.map(r => ({ ...r })),
        label: b.label || ('Jalur ' + (i + 1)),
        mode: b.mode || 'syahid',
        sim: b.sim || 0
      });
    }
  });
  if (jalur.length < 1) return null;

  // Kunci penggabung simpul puncak: Rasulullah ﷺ
  const KUNCI_NABI = 'nabi';
  const adalahNabi = (r, t) => {
    if (!r) return false;
    if (r.role === 'Nabi' || r.status === "ma'sum" || r.harf_id === 0) return true;
    if (typeof t === 'number' && t > 0) return false;
    const s = (String(r.name_translit || '') + ' ' + String(r.name_ar || '')).trim();
    if (!s) return false;
    if (/zawj|istri|a[sṣ][hḥ][aā]b|sahabat|qa[‘']?nab|nab[iī][lh]|al-nab[iī]l/i.test(s)) return false;
    if (/زوج|أصحاب|صحابة|قعنبي|نبيه|نبيل/i.test(s)) return false;
    return /ras[uū]l(ullah|\s+all[aā]h)?|nab[iī]\s+mu[hḥ]ammad|al-ras[uū]l(\s+mu[hḥ]ammad)?|الرسول|النبي|صلى\s+الله\s+عليه\s+وسلم/i.test(s);
  };

  const kunciOf = (r, t) => {
    if (!r) return '';
    if (t === 0 && adalahNabi(r, 0)) return KUNCI_NABI;
    if (r.__imam__ || r.__imam_key__) return r.__imam_key__ || 'imam_' + normalizeTasyjirText(r.name_translit || '');
    // Kanonisasi agar varian ejaan ('Umar / Umar / عمر) dan ('Alqamah / al-Qomah / علقمة) menyatu
    const arRaw = normalizeTasyjirText(r.name_ar || '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه');
    const trRaw = normalizeTasyjirText(r.name_translit || '')
      .replace(/[‘’'`ʻʿʾ]/g, '')
      .replace(/\bibn\b/g, 'bin')
      .replace(/\bal-qomah\b|\balqomah\b|\bal-qamah\b|\biqmah\b/g, 'alqamah')
      .replace(/\s+/g, ' ').trim();
    if (/^عمر\s+بن\s+الخطاب/.test(arRaw) || arRaw === 'عمر' || /^umar(\s+bin\s+(al-)?khat[t]?ab)?$/.test(trRaw)) return 'canon_umar_khattab';
    if (/^علقمة(\s+|$)/.test(arRaw) || /^(al-?q[ao]mah|lqmah|iqmah)(\s+|$)/.test(trRaw)) return 'canon_alqamah_waqqas';
    if (/^عائشة(\s+|$)/.test(arRaw) || /^aishah(\s+bint|\s*$)/.test(trRaw)) return 'canon_aishah';
    if (/^ابو\s+هريرة(\s+|$)/.test(arRaw) || /^abu\s+huray?rah(\s|$)/.test(trRaw)) return 'canon_abu_hurairah';
    if (/^انس\s+بن\s+مالك/.test(arRaw) || /^anas\s+(bin|ibn)\s+malik/.test(trRaw)) return 'canon_anas_malik';
    if (/^ابو\s+بكر\s+الصديق/.test(arRaw) || /^abu\s+bakr\s+as-?siddiq/.test(trRaw)) return 'canon_abu_bakr';
    if (/^(عبد\s+الله\s+بن\s+عمر|ابن\s+عمر)(\s|$)/.test(arRaw) || /^(abd\s?ullah\s+bin\s+umar|ibnu?\s+umar)(\s|$)/.test(trRaw)) return 'canon_ibn_umar';
    if (/^(عبد\s+الله\s+بن\s+عباس|ابن\s+عباس)(\s|$)/.test(arRaw) || /^(abd\s?ullah\s+bin\s+abbas|ibnu?\s+abbas)(\s|$)/.test(trRaw)) return 'canon_ibn_abbas';
    if (/^(عبد\s+الله\s+بن\s+مسعود|ابن\s+مسعود)(\s|$)/.test(arRaw) || /^(abd\s?ullah\s+bin\s+masud|ibnu?\s+masud)(\s|$)/.test(trRaw)) return 'canon_ibn_masud';
    if (/^جابر\s+بن\s+عبد\s*الله/.test(arRaw) || /^jabir\s+bin\s+abd/.test(trRaw)) return 'canon_jabir_abdillah';
    if (/^ابو\s+سعيد\s+الخدري/.test(arRaw) || /^abu\s+said\s+al-?khudri/.test(trRaw)) return 'canon_abu_said_khudri';
    if (/^ام\s+سلمة(\s|$)/.test(arRaw) || /^ummu?\s+salamah(\s|$)/.test(trRaw)) return 'canon_ummu_salamah';
    if (/^علي\s+بن\s+ابي\s+طالب/.test(arRaw) || /^ali\s+bin\s+abi\s+talib/.test(trRaw)) return 'canon_ali_abi_talib';
    if (/^(الزهري|ابن\s+شهاب\s+الزهري|محمد\s+بن\s+مسلم\s+الزهري)$/.test(arRaw) || /^(az-?zuhri|ibnu?\s+syihab(\s+az-?zuhri)?)$/.test(trRaw)) return 'canon_az_zuhri';
    if (/^الاعمش(\s|$)/.test(arRaw) || /^al-?a.?masy(\s|$)/.test(trRaw)) return 'canon_al_amasy';
    if (r.harf_id || r.harfId) return 'h_' + (r.harf_id || r.harfId);
    if (typeof findBio === 'function') {
      const bioMatch = findBio(r.name_translit, r.name_ar, null);
      if (bioMatch && bioMatch.harf_id) return 'h_' + bioMatch.harf_id;
    }
    // Kanonisasi umum nama Arab & Latin agar perawi tanpa harf_id tetap menyatu
    if (arRaw && arRaw.length >= 3) {
      const arFold = arRaw
        .replace(/\bبن\b/g, 'ابن')
        .replace(/\b(ابو|ابي|ابا)\b/g, 'ابو')
        .replace(/\s+/g, ' ').trim();
      return 'ar_' + arFold;
    }
    const trCanon = trRaw
      .replace(/\b(abu|abi|aba)\b/g, 'abu')
      .replace(/\b(bin|ibnu)\b/g, 'ibn')
      .replace(/([a-z])\1+/g, '$1')
      .trim();
    return normalizeRawiAwal(r.name_translit) || trCanon ||
      String(r.name_translit || '').toLowerCase();
  };

  // ---- 1. Normalisasi Pangkal Sanad (Tingkat 0: Rasulullah ﷺ) -------------
  jalur.forEach(j => {
    if (!Array.isArray(j.chain)) j.chain = [];
    // Pastikan orientasi rantai selalu dari Nabi/Sahabat (atas) menuju Mukhrij (bawah)
    if (j.chain.length >= 2) {
      const sahIdx = j.chain.findIndex(r => r && (r.status === 'sahabat' || r.role === 'صحابي' || /sahabat/i.test(String(r.role || ''))));
      const imamAtStart = !adalahNabi(j.chain[0], 0) && Boolean(deteksiImamTasyjir(j.chain[0]));
      const nabiAtEnd = j.chain.length > 1 && adalahNabi(j.chain[j.chain.length - 1], 0);
      if (nabiAtEnd || imamAtStart || (sahIdx > 0 && sahIdx >= Math.floor(j.chain.length / 2) && !adalahNabi(j.chain[0], 0))) {
        j.chain.reverse();
      }
    }
    if (!j.chain.length || !adalahNabi(j.chain[0], 0)) {
      j.chain.unshift({
        name_translit: 'Nabi Muḥammad ﷺ',
        name_ar: 'الرسول محمد ﷺ',
        role: 'Nabi',
        status: "ma'sum",
        harf_id: 0
      });
    }
    for (let idx = 1; idx < j.chain.length; idx++) {
      if (adalahNabi(j.chain[idx], idx)) {
        j.chain.splice(idx, 1);
        idx--;
      }
    }
  });

  // ---- 2. Deteksi & Harmonisasi Ujung Akhir (Mushannif / Mukharrij) --------
  // Tidak boleh menduplikasi simpul jika data sanad sudah memuat Imam penyusun.
  const mukhrijPertama = (Array.isArray(mukhrijList) && mukhrijList.length)
    ? mukhrijList[0] : null;
  const defaultImam = mukhrijPertama ? (deteksiImamTasyjir({
    name_ar: mukhrijPertama.nama_ar || mukhrijPertama.n_ar || '',
    name_translit: mukhrijPertama.nama || mukhrijPertama.n_translit || ''
  }) || {
    nama: mukhrijPertama.nama || mukhrijPertama.n_translit || 'Mushannif',
    nama_ar: mukhrijPertama.nama_ar || mukhrijPertama.n_ar || '',
    key: 'imam_mushannif'
  }) : null;

  jalur.forEach(j => {
    const lastIdx = j.chain.length - 1;
    const lastRawi = j.chain[lastIdx];
    const imamFromLast = deteksiImamTasyjir(lastRawi);
    const imamFromLabel = (j.idx > 0 && j.label)
      ? deteksiImamTasyjir({ name_translit: j.label, name_ar: '' })
      : null;
    // Untuk jalur utama atau cabang internal (turats/sesumber), prioritaskan defaultImam.
    // Untuk jalur takhrij lintas kitab, pertahankan Imam/Mukhrij milik cabang itu sendiri!
    const isInternal = (j.idx === 0 || j.mode === 'turats' || j.mode === 'sesumber');
    const targetImam = isInternal
      ? (defaultImam || imamFromLast)
      : (imamFromLabel || imamFromLast || defaultImam);

    if (imamFromLast) {
      const chosen = targetImam || imamFromLast;
      lastRawi.__imam__ = true;
      lastRawi.__imam_key__ = chosen.key;
      lastRawi.role = 'Penyusun kitab';
      lastRawi.name_translit = chosen.kitab ? `${chosen.nama} (${chosen.kitab})` : chosen.nama;
      lastRawi.name_ar = chosen.nama_ar;
      if (chosen.hid && !lastRawi.harf_id) lastRawi.harf_id = chosen.hid;
    } else if (targetImam) {
      // Jalur ini berhenti di Guru Mushannif, sematkan simpul Imam penyusun
      j.chain.push({
        name_translit: targetImam.kitab ? `${targetImam.nama} (${targetImam.kitab})` : targetImam.nama,
        name_ar: targetImam.nama_ar,
        role: 'Penyusun kitab',
        status: '',
        harf_id: targetImam.hid || undefined,
        __imam__: true,
        __imam_key__: targetImam.key
      });
    }
  });

  // ---- 3. Penyelarasan Tingkat Terminal (Level Alignment) -------------------
  // Seluruh jalur yang bermuara ke Imam penyusun HARUS bertemu di tingkat akhir
  // yang seragam. Jalur yang lebih pendek disisipkan slot kosong (__kosong__)
  // tepat sebelum simpul Imam agar tidak ada Imam yang menggantung di tengah silsilah.
  const panjangMaks = jalur.reduce((m, j) => Math.max(m, (j.chain || []).length), 0);
  jalur.forEach(j => {
    const lastNode = j.chain[j.chain.length - 1];
    if (lastNode && lastNode.__imam__ && j.chain.length < panjangMaks) {
      const selisih = panjangMaks - j.chain.length;
      const imamNode = j.chain.pop();
      for (let s = 0; s < selisih; s++) {
        j.chain.push({ name_translit: '', name_ar: '', role: '', status: '', __kosong__: true });
      }
      j.chain.push(imamNode);
    }
  });

  // ---- 4. Pemetaan Simpul per Tingkat Generasi ------------------------------
  const tingkatMap = new Map();
  let tingkatMaks = 0;

  jalur.forEach(j => {
    const posisiDiJalur = new Map();
    j.chain.forEach((r, t) => {
      if (!r || r.__kosong__) return;
      const k = kunciOf(r, t);
      if (!k) return;
      if (posisiDiJalur.has(k)) return;
      posisiDiJalur.set(k, t);
      if (t > tingkatMaks) tingkatMaks = t;
      if (!tingkatMap.has(t)) tingkatMap.set(t, new Map());
      const diTingkat = tingkatMap.get(t);
      if (!diTingkat.has(k)) {
        const namaLatinBersih = (k === KUNCI_NABI)
          ? 'Nabi Muḥammad ﷺ'
          : (r.__imam__ ? r.name_translit : cleanRawiName(r.name_translit, r.name_ar));
        diTingkat.set(k, {
          kunci: k,
          nama: namaLatinBersih,
          namaAr: (k === KUNCI_NABI) ? 'الرسول محمد ﷺ' : (r.name_ar || ''),
          status: r.status || '',
          peran: r.role || '',
          imam: !!r.__imam__,
          tingkat: t,
          jalur: new Set(),
          harfId: r.harf_id || r.harfId || r.id || r.rawi_id || null
        });
      }
      diTingkat.get(k).jalur.add(j.idx);
    });
  });

  // ---- 5. Susun Baris Pohon ------------------------------------------------
  const tingkat = [];
  for (let t = 0; t <= tingkatMaks; t++) {
    const m = tingkatMap.get(t);
    if (!m) { tingkat.push([]); continue; }
    const simpul = Array.from(m.values());
    simpul.sort((a, b) => b.jalur.size - a.jalur.size || a.nama.length - b.nama.length);
    tingkat.push(simpul);
  }

  // ---- 6. Busur Antar-Tingkat (Konektivitas Jalur) --------------------------
  const busur = [];
  jalur.forEach(j => {
    let sebelumnya = null;
    j.chain.forEach((r, t) => {
      if (!r || r.__kosong__) return;
      const k = kunciOf(r, t);
      if (!k) return;
      if (sebelumnya) {
        busur.push({ dari: sebelumnya, ke: { tingkat: t, kunci: k }, jalur: j.idx, mode: j.mode });
      }
      sebelumnya = { tingkat: t, kunci: k };
    });
  });

  // ---- 6b. Urutkan simpul per tingkat berdasar posisi induk (barycenter) ----
  // Meminimalkan garis saling menyilang (edge crossings) antar cabang.
  for (let t = 1; t <= tingkatMaks; t++) {
    const prevRow = tingkat[t - 1] || [];
    const prevIdxMap = new Map();
    prevRow.forEach((pNode, idx) => prevIdxMap.set(pNode.kunci, idx));
    const curRow = tingkat[t] || [];
    const parentIndices = new Map();
    curRow.forEach(s => parentIndices.set(s.kunci, []));
    busur.forEach(b => {
      if (b.ke.tingkat === t && b.dari.tingkat === t - 1 && prevIdxMap.has(b.dari.kunci)) {
        const arr = parentIndices.get(b.ke.kunci);
        if (arr) arr.push(prevIdxMap.get(b.dari.kunci));
      }
    });
    curRow.sort((a, b) => {
      const pa = parentIndices.get(a.kunci) || [];
      const pb = parentIndices.get(b.kunci) || [];
      const avgA = pa.length ? pa.reduce((x, y) => x + y, 0) / pa.length : 999;
      const avgB = pb.length ? pb.reduce((x, y) => x + y, 0) / pb.length : 999;
      if (Math.abs(avgA - avgB) > 0.05) return avgA - avgB;
      return b.jalur.size - a.jalur.size;
    });
  }

  // ---- 7. Ringkas Titik Temu (Madār as-Sanad) -------------------------------
  const titikTemu = [];
  tingkat.forEach(baris => baris.forEach(s => {
    if (s.jalur.size >= 2 && !s.imam && !/ras[uū]l|nabi/i.test(s.nama) && s.status !== "ma'sum") {
      titikTemu.push({
        nama: s.nama,
        tingkat: s.tingkat,
        jumlahJalur: s.jalur.size,
        jenis: s.jalur.size >= 3 ? 'utama' : 'cabang'
      });
    }
  }));
  titikTemu.sort((a, b) => b.jumlahJalur - a.jumlahJalur || a.tingkat - b.tingkat);

  return {
    jalur: jalur.map(j => ({ idx: j.idx, label: j.label, mode: j.mode, sim: j.sim, panjang: j.chain.length })),
    tingkat: tingkat,
    busur: busur,
    titikTemu: titikTemu,
    jumlahJalur: jalur.length,
    jumlahTingkat: tingkatMaks + 1
  };
}

// Gambar pohon tasyjīr menjadi SVG bertingkat.
// Aturan tata letak dijaga SEDERHANA dan dapat diprediksi (bukan acak):
//   - sumbu tegak  = tingkat generasi (Rasulullah ﷺ di atas, mushannif di bawah)
//   - sumbu datar  = urutan dalam satu tingkat, dibagi rata
//   - simpul yang dipakai banyak jalur diberi penekanan (itulah titik temu)
// Hanya memakai warna dari token (lewat variabel CSS) supaya ikut tema gelap/terang.
function gambarPohonTasyjir(pohon, langMode = null) {
  if (!pohon || !pohon.tingkat || pohon.tingkat.length < 2) return '';

  const langAktif = langMode || (typeof localStorage !== 'undefined' ? localStorage.getItem('saung_tasyjir_lang') : null) || 'latin';
  const isAr = langAktif === 'ar';

  const wrapId = 'tasyjir-' + Math.random().toString(36).slice(2, 9);
  if (TASYJIR_DATA_REGISTRY.size > 40) TASYJIR_DATA_REGISTRY.clear();
  TASYJIR_DATA_REGISTRY.set(wrapId, pohon);

  // Nama kini ditulis DI DALAM simpul (kotak membulat berisi nama), bukan lagi
  // sebagai label di bawahnya.
  const GAP_X = 30;                  // sela antar tepi simpul (kiri-kanan)
  const GAP_Y = 82;                  // jarak antar tingkat (pusat ke pusat) lebih lega
  const TINGGI_SIMPUL = 40;          // tinggi simpul seragam
  const PAD = 46;
  const PAD_LEFT = 76;               // ruang kiri untuk label Tabaqah (Nabi / Sahabat / T2.. / Mukharrij)
  const MAX_SIMPUL_TINGKAT = 6;      // batasi agar tidak melebar & tetap terbaca
  const FS_NAMA = isAr ? 13.5 : 12.5; // ukuran font nama di dalam simpul
  const PAD_NAMA = isAr ? 20 : 22;   // ruang kiri-kanan nama di dalam simpul
  const LEBAR_MIN = isAr ? 64 : 60;  // lebar minimum simpul

  // Lebar perkiraan sebuah teks pada ukuran font tertentu.
  // Faktor rata-rata: Arab 0,65, Latin 0,58
  const lebarTeks = (t, fs) => isAr ? String(t || '').length * fs * 0.65 : String(t || '').length * fs * 0.58;

  // Nama lengkap namun tetap proporsional di dalam simpul (hindari pemotongan 1 kata)
  const namaDalam = (nama) => {
    const s = String(nama || '').trim();
    if (s.length <= 36) return s;
    const parts = s.split(/\s+(?=ibn\b|bin\b|binti\b)/i);
    const pakai = parts.slice(0, 3).join(' ').trim() || s;
    return pakai.length > 38 ? pakai.slice(0, 37) + '…' : pakai;
  };

  const simpulNamaTeks = (s) => {
    const isImam = !!s.imam;
    const isNabi = s.kunci === 'nabi' || s.tingkat === 0;
    if (isAr) {
      if (isNabi) return 'الرسول محمد ﷺ';
      if (isImam) return s.namaAr || s.nama;
      return namaDalamAr(s.namaAr || s.nama);
    }
    if (isNabi) return 'Nabi Muḥammad ﷺ';
    if (isImam) return s.nama;
    return namaDalam(s.nama);
  };

  // Lebar kotak simpul — dihitung per simpul sesuai teks aktif
  const lebarSimpul = (s) =>
    Math.max(LEBAR_MIN, Math.round(lebarTeks(simpulNamaTeks(s), FS_NAMA) + PAD_NAMA * 2));

  // Tentukan lebar berdasarkan tingkat terpadat.
  let kolomMaks = 1;
  pohon.tingkat.forEach(b => { if (b.length > kolomMaks) kolomMaks = b.length; });
  const kolomTampil = Math.min(kolomMaks, MAX_SIMPUL_TINGKAT);

  // Total lebar yang dibutuhkan tiap tingkat = jumlah lebar simpulnya + sela.
  let tingkatTerlebar = 0;
  pohon.tingkat.forEach(b => {
    const tampil = b.slice(0, MAX_SIMPUL_TINGKAT);
    const lebar = tampil.reduce((a, s) => a + lebarSimpul(s), 0) + Math.max(0, tampil.length - 1) * GAP_X;
    if (lebar > tingkatTerlebar) tingkatTerlebar = lebar;
  });

  const W = Math.max(560, PAD_LEFT + PAD + tingkatTerlebar);
  const H = PAD * 2 + (pohon.tingkat.length - 1) * GAP_Y + TINGGI_SIMPUL;

  // Posisi tiap simpul: {x, y} per (tingkat, kunci).
  const posisi = new Map();
  const rowBounds = [];
  pohon.tingkat.forEach((baris, t) => {
    const tampil = baris.slice(0, MAX_SIMPUL_TINGKAT);
    const n = tampil.length || 1;
    const lebarTotal = tampil.reduce((a, s) => a + lebarSimpul(s), 0) + Math.max(0, n - 1) * GAP_X;
    const availW = W - PAD_LEFT - PAD;
    let x = PAD_LEFT + Math.max(0, (availW - lebarTotal) / 2);
    const minX = x;
    tampil.forEach((s) => {
      const lebar = lebarSimpul(s);
      posisi.set(t + '|' + s.kunci, { x: x + lebar / 2, y: PAD + t * GAP_Y + TINGGI_SIMPUL / 2, lebar });
      x += lebar + GAP_X;
    });
    rowBounds[t] = { minX, maxX: x - GAP_X };
  });

  // ---- warna per CABANG ----
  const PALET_JALUR = [
    'var(--studio-accent)',
    'var(--grade-accent-muttafaq)',
    'var(--grade-accent-mutabaah)',
    'var(--grade-accent-dhaif)',
    'var(--grade-accent-neutral)',
    'var(--studio-secondary)'
  ];
  const warnaJalur = (idx) => PALET_JALUR[idx % PALET_JALUR.length];

  // ---- garis (kurva Bézier halus anti-tumpang-tindih & anti-tembus simpul) ----
  let garis = '';
  const drawnEdges = new Set();
  pohon.busur.forEach(b => {
    const edgeKey = `${b.dari.tingkat}|${b.dari.kunci}->${b.ke.tingkat}|${b.ke.kunci}`;
    if (drawnEdges.has(edgeKey) && b.mode !== 'utama') return;
    drawnEdges.add(edgeKey);
    const p1 = posisi.get(b.dari.tingkat + '|' + b.dari.kunci);
    const p2 = posisi.get(b.ke.tingkat + '|' + b.ke.kunci);
    if (!p1 || !p2) return;
    const y1 = p1.y + TINGGI_SIMPUL / 2;   // bawah simpul atas
    const y2 = p2.y - TINGGI_SIMPUL / 2;   // atas simpul bawah
    const w = b.mode === 'utama' ? 2.4 : 1.7;
    const op = b.mode === 'utama' ? 0.92 : 0.7;
    const wrn = warnaJalur(b.jalur);
    const laneOffset = ((b.jalur % 5) - 2) * 3.5;
    const levelDiff = b.ke.tingkat - b.dari.tingkat;

    let d = '';
    if (levelDiff > 1) {
      // Lewati tingkat perantara melalui kanal luar agar garis tidak menembus kotak perawi lain
      const goRight = (p1.x + p2.x) / 2 >= (PAD_LEFT + (W - PAD_LEFT - PAD) / 2);
      let channelX = goRight ? p1.x : p1.x;
      for (let tt = b.dari.tingkat + 1; tt < b.ke.tingkat; tt++) {
        const rb = rowBounds[tt];
        if (rb) {
          channelX = goRight
            ? Math.max(channelX, rb.maxX + 18 + (b.jalur % 3) * 6)
            : Math.min(channelX, rb.minX - 18 - (b.jalur % 3) * 6);
        }
      }
      channelX = Math.max(PAD_LEFT - 10, Math.min(W - 14, channelX));
      const cy1 = y1 + 26;
      const cy2 = y2 - 26;
      d = `M${p1.x.toFixed(1)},${y1.toFixed(1)} C${p1.x.toFixed(1)},${cy1.toFixed(1)} ${channelX.toFixed(1)},${cy1.toFixed(1)} ${channelX.toFixed(1)},${((y1 + y2) / 2).toFixed(1)} S${p2.x.toFixed(1)},${cy2.toFixed(1)} ${p2.x.toFixed(1)},${y2.toFixed(1)}`;
    } else if (Math.abs(p1.x - p2.x) < 1) {
      d = `M${p1.x.toFixed(1)},${y1.toFixed(1)} L${p2.x.toFixed(1)},${y2.toFixed(1)}`;
    } else {
      const cy1 = y1 + (y2 - y1) * 0.48 + laneOffset;
      const cy2 = y1 + (y2 - y1) * 0.52 + laneOffset;
      d = `M${p1.x.toFixed(1)},${y1.toFixed(1)} C${p1.x.toFixed(1)},${cy1.toFixed(1)} ${p2.x.toFixed(1)},${cy2.toFixed(1)} ${p2.x.toFixed(1)},${y2.toFixed(1)}`;
    }
    garis += `<path d="${d}" fill="none" stroke="${wrn}" stroke-width="${w}" stroke-opacity="${op}" stroke-linecap="round" stroke-linejoin="round"/>`;
  });

  // ---- simpul ----
  let simpul = '';
  pohon.tingkat.forEach((baris, t) => {
    const tampil = baris.slice(0, MAX_SIMPUL_TINGKAT);
    tampil.forEach((s) => {
      const p = posisi.get(t + '|' + s.kunci);
      if (!p) return;
      const jml = s.jalur.size;
      const isImam = !!s.imam;
      const isTemu = !isImam && jml >= 2;
      const isNabi = t === 0 && !isImam;
      const idxJalur = s.jalur.values().next().value || 0;
      const tepi = warnaJalur(idxJalur);

      let isi, warnaTeks, warnaTepi, lebarTepi, kelasGlow = '';
      if (isImam) {
        isi = 'var(--studio-gold)';
        warnaTeks = 'var(--studio-bg)';        // gelap di atas emas → kontras tinggi
        warnaTepi = 'var(--studio-gold)';
        lebarTepi = 2.2;
      } else if (isTemu) {
        isi = 'var(--studio-deck)';            // lebih pekat, menahan perhatian
        warnaTeks = 'var(--studio-primary)';
        warnaTepi = tepi;
        lebarTepi = 2;
      } else if (isNabi) {
        isi = 'var(--studio-surface)';
        warnaTeks = 'var(--studio-primary)';
        warnaTepi = 'var(--studio-gold)';
        lebarTepi = 2;
        kelasGlow = ' tasyjir-glow';           // hanya Rasulullah yang bercahaya
      } else {
        isi = 'var(--studio-surface)';
        warnaTeks = 'var(--studio-secondary)';
        warnaTepi = tepi;
        lebarTepi = 1.6;
      }

      const teksSimpul = simpulNamaTeks(s);
      const fontFam = isAr ? "var(--font-arabic, 'Amiri', 'Scheherazade New', serif)" : "var(--font-sans, 'Plus Jakarta Sans', 'Inter', sans-serif)";
      const yOffset = isAr ? 4.8 : 4.4;

      const ket = isImam ? 'Penyusun kitab (mushannif)'
        : (isTemu ? jml + ' jalur bertemu di sini' : jml + ' jalur');
      const judul = escapeHtml((s.nama || s.namaAr) + ' · ' + ket + (s.peran ? ' · ' + s.peran : ''));
      const x = p.x, y = p.y;
      const lebar = p.lebar;
      const x0 = (x - lebar / 2).toFixed(1), y0 = (y - TINGGI_SIMPUL / 2).toFixed(1);
      const sudut = Math.min(11, TINGGI_SIMPUL * 0.3).toFixed(1);

      const safeNama = escapeJsString(s.nama);
      const safeNamaAr = escapeJsString(s.namaAr || '');
      const safePeran = escapeJsString(s.peran || (isImam ? 'Penyusun Kitab' : (isNabi ? 'Nabi' : 'Perawi')));
      const safeStatus = escapeJsString(s.status || '');
      const safeHarfId = s.harfId ? String(s.harfId) : '';
      const clickAttr = `onclick="event.stopPropagation(); showRawiDetail('${safeNama}', '${safeNamaAr}', '${safePeran}', '${safeStatus}', '${safeHarfId}')" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault(); event.stopPropagation(); showRawiDetail('${safeNama}', '${safeNamaAr}', '${safePeran}', '${safeStatus}', '${safeHarfId}');}" style="cursor: pointer;" role="button" tabindex="0" aria-label="${escapeHtml(judul)}"`;

      simpul += `<g class="tasyjir-node" data-temu="${isTemu ? '1' : '0'}"${isImam ? ' data-imam="1"' : ''}${isNabi ? ' data-nabi="1"' : ''} ${clickAttr}>` +
        `<title>${judul} (Ketuk untuk melihat biografi & Jarh wa Ta'dil)</title>` +
        `<rect class="tasyjir-shape${kelasGlow}" x="${x0}" y="${y0}" width="${lebar}" height="${TINGGI_SIMPUL}" rx="${sudut}" fill="${isi}" stroke="${warnaTepi}" stroke-width="${lebarTepi}"/>` +
        `<text x="${x.toFixed(1)}" y="${(y + yOffset).toFixed(1)}" text-anchor="middle" font-size="${FS_NAMA}" font-family="${fontFam}" font-weight="${isImam || isTemu || isNabi ? 700 : 500}" fill="${warnaTeks}" dir="${isAr ? 'rtl' : 'ltr'}">${escapeHtml(teksSimpul)}</text>` +
        `</g>`;
    });
    // penanda tingkat generasi di sisi kiri sesuai ilmu hadis
    const tabLabel = t === 0 ? 'Nabi ﷺ'
      : (t === 1 ? 'Ṣaḥābat'
        : (t === pohon.tingkat.length - 1 && baris.some(x => x.imam) ? 'Mukharrij' : `T${t}`));
    simpul += `<text x="10" y="${(PAD + t * GAP_Y + TINGGI_SIMPUL / 2 + 4).toFixed(1)}" font-family="var(--font-sans, 'Plus Jakarta Sans', 'Inter', sans-serif)" font-size="11" font-weight="600" fill="var(--studio-muted)" opacity="0.82">${tabLabel}</text>`;
  });

  const lebih = kolomMaks > MAX_SIMPUL_TINGKAT
    ? `<div class="tasyjir-catatan">Ditampilkan maksimum ${MAX_SIMPUL_TINGKAT} perawi per tingkat agar tetap terbaca.</div>`
    : '';

  return `
    <div class="tasyjir-wrap" data-tasyjir-id="${wrapId}">
      <div class="tasyjir-zoom">
        <div class="tasyjir-zoom-controls">
          <button type="button" class="tasyjir-zoom-btn" onclick="zoomTasyjir(-1,this)" title="Perkecil" aria-label="Perkecil pohon">&#8722;</button>
          <span class="tasyjir-zoom-val" id="tasyjir-zoom-val">100%</span>
          <button type="button" class="tasyjir-zoom-btn" onclick="zoomTasyjir(1,this)" title="Perbesar" aria-label="Perbesar pohon">+</button>
          <button type="button" class="tasyjir-zoom-btn tasyjir-zoom-reset" onclick="zoomTasyjir(0,this)" title="Kembalikan ukuran" aria-label="Kembalikan ukuran pohon">&#8635;</button>
        </div>
        <div class="tasyjir-action-controls">
          <button type="button" class="tasyjir-zoom-btn tasyjir-lang-toggle" onclick="toggleTasyjirLang(this)" title="Ganti bahasa tampilan: Latin / Arab (Klik untuk bertukar)" aria-label="Ganti bahasa nama sanad">
            <svg class="tasyjir-lang-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="m5 8 6 6"></path>
              <path d="m4 14 6-6 2-3"></path>
              <path d="M2 5h12"></path>
              <path d="M7 2h1"></path>
              <path d="m22 22-5-10-5 10"></path>
              <path d="M14 18h6"></path>
            </svg>
            <span class="tasyjir-lang-indicator">${isAr ? 'عربي (Arab)' : 'Latin (A-Z)'}</span>
          </button>
          <button type="button" class="tasyjir-zoom-btn tasyjir-fullscreen-btn" onclick="toggleTasyjirFullscreen(this)" title="Mode Layar Penuh" aria-label="Mode Layar Penuh">
            <svg class="tasyjir-fs-icon-open" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>
            <svg class="tasyjir-fs-icon-close" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="display:none;"><path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/></svg>
          </button>
        </div>
      </div>
      <div class="tasyjir-scroll">
        <div class="tasyjir-scale" id="tasyjir-scale" data-w="${W}" data-h="${H}" style="width:${W}px; height:${H}px;">
          <svg class="tasyjir-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"
               preserveAspectRatio="xMidYMin meet" role="img"
               aria-label="Pohon jalur riwayat (tasyjir turuq) berisi ${pohon.jumlahJalur} jalur dalam ${pohon.jumlahTingkat} tingkat">
            ${garis}
            ${simpul}
          </svg>
        </div>
      </div>
      ${lebih}
    </div>`;
}

// Ubah skala pohon. arah: -1 kecil, +1 besar, 0 kembali ke ukuran asal.
// Batas 40%..200% supaya tulisan tidak menjadi tak terbaca dan pohon tidak
// melebar tak terbatas.
const TASYJIR_ZOOM_MIN = 0.4;
const TASYJIR_ZOOM_MAX = 2.0;
const TASYJIR_ZOOM_STEP = 0.15;
function zoomTasyjir(arah, btn) {
  const wrap = btn && btn.closest ? btn.closest('.tasyjir-wrap') : null;
  const skala = (wrap && wrap.querySelector('.tasyjir-scale')) || document.getElementById('tasyjir-scale');
  if (!skala) return;
  const w = parseFloat(skala.getAttribute('data-w')) || 0;
  const h = parseFloat(skala.getAttribute('data-h')) || 0;
  let now = parseFloat(skala.getAttribute('data-z')) || 1;
  if (arah === 0) now = 1;
  else now = Math.max(TASYJIR_ZOOM_MIN, Math.min(TASYJIR_ZOOM_MAX, now + arah * TASYJIR_ZOOM_STEP));
  skala.setAttribute('data-z', String(now));
  const svg = skala.querySelector('svg');
  if (svg) {
    // transform-origin di kiri-atas agar gulir mendatar terasa wajar.
    svg.style.transformOrigin = 'top left';
    svg.style.transform = now === 1 ? '' : `scale(${now})`;
  }
  // Ruang yang ditempati ikut diskalakan; tanpa ini isi pohon bisa terpotong
  // atau menyisakan ruang kosong besar saat diperkecil.
  skala.style.width = (w * now) + 'px';
  skala.style.height = (h * now) + 'px';
  const label = (wrap && wrap.querySelector('.tasyjir-zoom-val')) || document.getElementById('tasyjir-zoom-val');
  if (label) label.textContent = Math.round(now * 100) + '%';
}

function toggleTasyjirFullscreen(btn) {
  const wrap = btn && btn.closest ? btn.closest('.tasyjir-wrap') : document.querySelector('.tasyjir-wrap');
  if (!wrap) return;
  const isFs = wrap.classList.toggle('is-fullscreen');
  const openIcon = wrap.querySelector('.tasyjir-fs-icon-open');
  const closeIcon = wrap.querySelector('.tasyjir-fs-icon-close');
  if (openIcon && closeIcon) {
    openIcon.style.display = isFs ? 'none' : '';
    closeIcon.style.display = isFs ? 'inline-block' : 'none';
  }
  if (btn) {
    btn.setAttribute('title', isFs ? 'Tutup Layar Penuh (Esc)' : 'Mode Layar Penuh');
    btn.setAttribute('aria-label', isFs ? 'Tutup Layar Penuh' : 'Mode Layar Penuh');
  }
  if (isFs) {
    document.body.style.overflow = 'hidden';
    const onEsc = function(e) {
      if (e.key === 'Escape' && wrap.classList.contains('is-fullscreen')) {
        toggleTasyjirFullscreen(btn);
        window.removeEventListener('keydown', onEsc);
      }
    };
    window.addEventListener('keydown', onEsc);
  } else {
    document.body.style.overflow = '';
  }
}

// ==========================================================================
// DATA ENGINE: JARH WA TA'DIL & PROFIL PERAWI TURATS
// ==========================================================================
let JARH_PETA = null;
let JARH_PETA_LOADING = null;
const JARH_CHUNKS = {};
let currentRawiModalReq = 0;

function ensureJarhPetaLoaded() {
  if (JARH_PETA) return Promise.resolve(JARH_PETA);
  if (JARH_PETA_LOADING) return JARH_PETA_LOADING;
  JARH_PETA_LOADING = fetch(`${getAppRoot()}chunks/jarh_peta.json?v=355`)
    .then(r => {
      if (!r.ok) throw new Error("Gagal mengunduh peta Jarh");
      return r.json();
    })
    .then(data => {
      JARH_PETA = data;
      JARH_PETA_LOADING = null;
      return JARH_PETA;
    })
    .catch(err => {
      console.warn("jarh_peta.json tidak tersedia:", err);
      JARH_PETA_LOADING = null;
      return null;
    });
  return JARH_PETA_LOADING;
}

function extractCleanGrade(hajar, zahabi) {
  const h = (hajar || '').trim();
  const z = (zahabi || '').trim();
  const comb = (h + ' ' + z).toLowerCase();
  
  if (comb.includes('ثقة ثبت') || comb.includes('أوثق الناس') || comb.includes('ثقة إمام') || comb.includes('إمام حافظ')) {
    return 'Thiqah Thabat (ث)';
  }
  if (comb.includes('ثقة حافظ') || comb.includes('حافظ حجة') || comb.includes('ثقة متقن')) {
    return 'Thiqah Ḥāfiẓ (ث)';
  }
  if (comb.includes('ثقة')) {
    return 'Thiqah (ث)';
  }
  if (comb.includes('صدوق')) {
    return 'Ṣadūq (ص)';
  }
  if (comb.includes('متروك') || comb.includes('كذاب') || comb.includes('وضاع')) {
    return 'Matrūk / Majrūḥ (م)';
  }
  if (comb.includes('ضعيف') || comb.includes('لين') || comb.includes('مناكير') || comb.includes('تكلم فيه')) {
    return 'Ḍa‘īf / Layyin (ض)';
  }
  if (comb.includes('مقبول') || comb.includes('صالح')) {
    return 'Maqbūl (ق)';
  }
  if (comb.includes('لا بأس به') || comb.includes('ليس به بأس')) {
    return 'Lā Ba’sa Bih (ص)';
  }
  if (comb.includes('له صحبة') || comb.includes('صحابي') || comb.includes('شهد بدر') || comb.includes('شهد أحد') || comb.includes('أمير المؤمنين') || comb.includes('أحد العشرة') || comb.includes('أم المؤمنين')) {
    return 'Ṣaḥābī (صحابي)';
  }
  if (comb.includes('مجهول') || comb.includes('مستور')) {
    return 'Majhūl / Mastūr';
  }
  if (comb.includes('في حديثه') || comb.includes('مختلف فيه') || comb.includes('فيه نظر')) {
    return 'Mukhtalaf fīh';
  }
  if (h && !/[\u0600-\u06FF]/.test(h)) return potongDiBatasKata(h, 24);
  if (z && !/[\u0600-\u06FF]/.test(z)) return potongDiBatasKata(z, 24);
  return 'Rāwī Turāts';
}

// Cache & loader silsilah sanad Harf (Tasyjir Turuq)
const SILSILAH_CHUNKS_CACHE = new Map();
async function muatSilsilahHarf(h) {
  if (!h || !h.id) return null;
  const numId = parseInt(h.id, 10);
  if (isNaN(numId)) return null;
  const cIdx = numId % 10;
  if (!SILSILAH_CHUNKS_CACHE.has(cIdx)) {
    try {
      const res = await fetch(`${getAppRoot()}chunks/silsilah_${cIdx}.json`);
      if (res.ok) {
        const data = await res.json();
        SILSILAH_CHUNKS_CACHE.set(cIdx, data);
      } else {
        SILSILAH_CHUNKS_CACHE.set(cIdx, {});
      }
    } catch (e) {
      console.warn(`Gagal memuat chunks/silsilah_${cIdx}.json:`, e);
      SILSILAH_CHUNKS_CACHE.set(cIdx, {});
    }
  }
  const chunk = SILSILAH_CHUNKS_CACHE.get(cIdx);
  if (chunk && chunk[String(numId)]) {
    h.silsilahHarf = chunk[String(numId)];
    return h.silsilahHarf;
  }
  return null;
}

/**
 * Preload data penilaian perawi (Jarh wa Ta'dil) dari ulama mu'tamad
 * dan sematkan ke simpul-simpul sanad hadis secara otomatis.
 */
async function muatJarhSanadHadis(h) {
  if (!h) return;
  const sList = (h.silsilahHarf && h.silsilahHarf[0]) ? h.silsilahHarf[0] : null;
  const rawiList = Array.isArray(h.sanad) ? h.sanad : [];
  const neededBuckets = new Set();

  if (sList && sList.length) {
    let sIdx = 0;
    for (let i = 0; i < rawiList.length; i++) {
      const r = rawiList[i];
      const isNabi = (i === 0 && (/ras[uū]l|nab[iī]/i.test(r.name_translit || '') || /النبي|الرسول/.test(r.name_ar || '')));
      if (isNabi) continue;

      if (sIdx < sList.length) {
        const sNode = sList[sIdx];
        const hid = sNode[0];
        if (rObj.status === 'sahabat') {
          rObj.penilai = "Ijmā‘ Ahlus Sunnah (‘Udūl)";
          rObj.status_turats = "Ṣaḥābī · ‘Udūl (ص)";
        } else if (hid) {
          r.harf_id = hid;
          neededBuckets.add(hid % 10);
        }
        sIdx++;
      }
    }
  } else {
    for (let i = 0; i < rawiList.length; i++) {
      const r = rawiList[i];
      if (r.harf_id) {
        neededBuckets.add(r.harf_id % 10);
      }
    }
  }

  if (neededBuckets.size > 0) {
    await Promise.all(Array.from(neededBuckets).map(async b => {
      if (JARH_CHUNKS[b]) return JARH_CHUNKS[b];
      try {
        const res = await fetch(`${getAppRoot()}chunks/jarh_${b}.json`);
        if (res.ok) {
          JARH_CHUNKS[b] = await res.json();
        } else {
          JARH_CHUNKS[b] = {};
        }
      } catch (_) {
        JARH_CHUNKS[b] = {};
      }
      return JARH_CHUNKS[b];
    }));
  }

  for (let i = 0; i < rawiList.length; i++) {
    const r = rawiList[i];
    const isNabi = (i === 0 || /ras[uū]l|nab[iī]/i.test(r.name_translit || '') || /النبي|الرسول/.test(r.name_ar || ''));
    if (isNabi) {
      r.penilai = "Kalamullāh & Wahyu";
      r.status_turats = "Ma‘ṣūm (م)";
      continue;
    }

    const isSahabat = (i === 1 || r.role === 'Sahabat' || (r.status || '').toLowerCase() === 'sahabat');
    if (isSahabat) {
      r.penilai = "Ijmā‘ Ahlus Sunnah (‘Udūl)";
      r.status_turats = "Ṣaḥābī · ‘Udūl (ص)";
      continue;
    }

    const isMukharrij = (i === rawiList.length - 1);
    if (isMukharrij) {
      r.penilai = "Kutub at-Turāts";
      r.status_turats = "Imām Mukhrij (إمام)";
      continue;
    }

    if (r.harf_id) {
      const b = r.harf_id % 10;
      const chunk = JARH_CHUNKS[b] || {};
      const item = chunk[String(r.harf_id)] || chunk[`harf_${r.harf_id}`];
      if (item) {
        r.jarh_item = item;
        const hjr = (item.hajar || '').trim();
        const zhb = (item.zahabi || '').trim();
        const jList = Array.isArray(item.jarh) ? item.jarh : [];

        if (hjr && zhb) {
          r.penilai = "Ibn Ḥajar & adz-Dzahabī";
          r.status_turats = extractCleanGrade(hjr, zhb);
        } else if (hjr) {
          r.penilai = "Ibn Ḥajar (Taqrīb)";
          r.status_turats = extractCleanGrade(hjr, '');
        } else if (zhb) {
          r.penilai = "adz-Dzahabī (al-Kāsyif)";
          r.status_turats = extractCleanGrade('', zhb);
        } else if (jList.length > 0) {
          const firstImam = jList[0].p || 'Ulama Naqd';
          r.penilai = formatAcademicScholarName(firstImam);
          r.status_turats = "Muwats-tsaq (ث)";
        } else {
          r.penilai = "Kitab Rijāl Turāts";
          r.status_turats = getCredLabel(r.status) || "Thiqah (ث)";
        }
      } else {
        r.penilai = "Kitab Rijāl Turāts";
        r.status_turats = getCredLabel(r.status) || "Thiqah (ث)";
      }
    } else {
      r.penilai = "Ulama Rijāl Mu‘tamad";
      r.status_turats = getCredLabel(r.status) || "Thiqah (ث)";
    }
  }
}


// ==========================================================================
// CATATAN: IKON SIMPUL DIHAPUS (v169)
// --------------------------------------------------------------------------
// Sempat dipasang ikon manusia SVG di dalam simpul pohon. Setelah hasilnya
// diperiksa secara visual (render ke PNG lalu dilihat), terbukti ikon siluet
// TIDAK TERBACA pada diameter 26-34 px: yang tampak hanya bintik gelap. Bahkan
// setelah ikon diperbesar dan warnanya diperbaiki, pada ukuran itu bentuk
// manusia butuh lebih banyak goresan daripada yang bisa ditampilkan.
// Karena itu simpul sekarang berisi NAMA perawi — jelas, jujur, dan langsung
// berguna. Jangan pasang ulang ikon kecil di simpul tanpa mengujinya lebih dulu
// pada ukuran sebenarnya.
// ==========================================================================

function normalizeRawiAwal(s) {
  if (!s) return '';
  let t = s;
  // Buang doa penghormatan (Arab + translit) yang beda-beda antar riwayat
  const HONORIFICS = [
    'رضي الله عنه', 'رضي الله عنها', 'رضي الله عنهم', 'رضي الله عنهما', 'رضي الله عنهن',
    'رضى الله عنه', 'رضى الله عنها', 'رضى الله عنهم', 'رضى الله عنهما',
    'عليه السلام', 'عليه الصلاة والسلام', 'صلى الله عليه وسلم', 'صلى الله عليه و سلم',
    'صلعم', 'عليه افضل الصلاة و السلام', 'عليه الصلاة و السلام',
    'radhiallahu anhu', 'radhiallahu anha', 'radhiallahu anhuma', 'radhiallahu anhum',
    'radiallahu anhu', 'radiallahu anha', 'radiallahu anhuma', 'radiallahu anhum',
    'ra', 'r.a', 'r.a.', 'rah', 'rh', 'raa', 'radhiyallahu anhu', 'radhiyallahu anha',
    'semoga allah meridhainya', 'semoga allah merahmatinya', 'semoga allah memberkahinya',
    'radhiyallahu anhuma', 'radhiyallahu anhum',
  ];
  for (const hf of HONORIFICS) {
    t = t.split(hf).join(' ');
  }
  // Buang fragmen berbahasa Arab tersisa (kalau ada kata-kata honorifik yang belum ke-catch)
  t = t.replace(/\b(رضي|الله|عنه|عنها|عنهم|عليه|السلام|صلى|وسلم)\b/g, ' ');
  // Normalisasi huruf + spasi
  return t.toLowerCase()
    .replace(/[\u064B-\u0652\u0640]/g, '')
    .replace(/[إأآٱ]/g, 'ا')
    .replace(/[ىي]/g, 'ي')
    .replace(/ة/g, 'ه')
    .replace(/[^a-z\u0600-\u06FF ]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function jaroWinkler(s1, s2) {
  if (s1 === s2) return 1;
  if (!s1 || !s2) return 0;
  const A = s1, B = s2;
  const mWindow = Math.max(A.length, B.length) / 2 - 1;
  // match chars
  let matchesA = new Array(A.length).fill(false);
  let matchesB = new Array(B.length).fill(false);
  let matches = 0;
  for (let i = 0; i < A.length; i++) {
    const lo = Math.max(0, i - mWindow), hi = Math.min(i + mWindow + 1, B.length);
    for (let j = lo; j < hi; j++) {
      if (!matchesB[j] && A[i] === B[j]) {
        matchesA[i] = true; matchesB[j] = true; matches++; break;
      }
    }
  }
  if (matches === 0) return 0;
  // transpositions
  let trans = 0, k = 0;
  for (let i = 0; i < A.length; i++) {
    if (matchesA[i]) {
      while (!matchesB[k]) k++;
      if (A[i] !== B[k]) trans++;
      k++;
    }
  }
  trans /= 2;
  const jaro = (matches / A.length + matches / B.length + (matches - trans) / matches) / 3;
  // prefix scale
  let prefix = 0;
  const maxPrefix = Math.min(4, A.length, B.length);
  for (let i = 0; i < maxPrefix; i++) {
    if (A[i] === B[i]) prefix++; else break;
  }
  return jaro + prefix * 0.1 * (1 - jaro);
}

// Apakah dua nama perawi (setelah normalize) merujuk orang yang sama?
function rawiSamePerson(a, b) {
  if (!a || !b) return false;
  const cleanA = a.toLowerCase().trim();
  const cleanB = b.toLowerCase().trim();
  if (cleanA === cleanB) return true;

  // Cek relasi ayah-anak yang sering salah cocok (mis. Umar vs Abdullah bin Umar)
  const isIbnUmarA = /\b(abdullah|abdulllah|ibn|ibnu)\b.*?\bumar\b/.test(cleanA);
  const isIbnUmarB = /\b(abdullah|abdulllah|ibn|ibnu)\b.*?\bumar\b/.test(cleanB);
  const isUmarA = /\bumar\b.*?\b(khat|khath|khattab|khaththab)\b/.test(cleanA) && !isIbnUmarA;
  const isUmarB = /\bumar\b.*?\b(khat|khath|khattab|khaththab)\b/.test(cleanB) && !isIbnUmarB;
  if ((isIbnUmarA && isUmarB) || (isUmarA && isIbnUmarB)) return false;

  const isIbnAbbasA = /\b(abdullah|ibn|ibnu)\b.*?\babbas\b/.test(cleanA);
  const isIbnAbbasB = /\b(abdullah|ibn|ibnu)\b.*?\babbas\b/.test(cleanB);
  const isAbbasA = /\babbas\b/.test(cleanA) && !isIbnAbbasA;
  const isAbbasB = /\babbas\b/.test(cleanB) && !isIbnAbbasB;
  if ((isIbnAbbasA && isAbbasB) || (isAbbasA && isIbnAbbasB)) return false;

  // Jaro-Winkler tinggi (>=0.88) untuk string keseluruhan
  if (jaroWinkler(cleanA, cleanB) >= 0.88) return true;

  // Token matching dengan bobot nama pertama (ism)
  const STOP = new Set(['bin', 'ibn', 'ibni', 'binti', 'bint', 'abu', 'abi', 'abī', 'umm', 'al', 'ibnu']);
  const wordsA = cleanA.split(/[\s\-]+/).filter(w => !STOP.has(w) && w.length >= 3);
  const wordsB = cleanB.split(/[\s\-]+/).filter(w => !STOP.has(w) && w.length >= 3);
  if (!wordsA.length || !wordsB.length) return false;

  // Jika nama pertama berbeda sama sekali (misal: 'umar' vs 'abdullah'), jangan anggap sama
  if (wordsA[0] !== wordsB[0] && jaroWinkler(wordsA[0], wordsB[0]) < 0.82) {
    return false;
  }

  const ta = new Set(wordsA);
  const tb = new Set(wordsB);
  let hit = 0;
  for (const t of ta) {
    if (tb.has(t)) {
      hit++;
    } else {
      for (const t2 of tb) {
        if (jaroWinkler(t, t2) >= 0.80) { hit++; break; }
      }
    }
  }
  const minLen = Math.min(ta.size, tb.size);
  return minLen > 0 && (hit / minLen >= 0.6);
}

// ==========================================================================
// PERBANDINGAN MATAN SIDE-BY-SIDE (ala Dorar) — dua riwayat paralel
// ==========================================================================
// Sorot kata yang berbeda antara dua redaksi matan (level kata, Arab ternormalisasi).
// Pendekatan himpunan kata — cukup akurat untuk "ikhtilaf al-riwayah" dan ringan.
function diffArabicHtml(baseText, compareText) {
  const normW = (s) => String(s || '').split(/\s+/).map(w =>
    w.replace(/[\u064B-\u0652]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
     .replace(/[^\u0600-\u06FF]/g, '')).filter(Boolean);
  const base = new Set(normW(baseText));
  return String(compareText || '').split(/(\s+)/).map(tok => {
    if (/^\s+$/.test(tok) || !tok) return tok;
    const keys = normW(tok);
    if (keys.length && !keys.every(k => base.has(k))) {
      return `<span style="background:rgba(25,118,210,0.14); border-radius: var(--radius-xs); padding:1px 4px;">${escapeHtml(tok)}</span>`;
    }
    return escapeHtml(tok);
  }).join('');
}

function openParallelCompare(idA, idB) {
  Promise.all([findHadith(idA), findHadith(idB)]).then(async ([a, b]) => {
    if (!a || !b) return;
    // Muat data lengkap kedua hadis dari chunk dulu — tanpa ini, teks Arab & terjemah
    // yang tampil hanyalah potongan ±100 karakter dari index ringkas.
    try { await Promise.all([ensureHadithDetails(a), ensureHadithDetails(b)]); }
    catch (e) { console.warn('[openParallelCompare] detail load gagal:', e.message); }
    // Fallback terjemah AI bila terjemahan utama kosong/placeholder
    // Integritas Naskah Turats (Epik 1.1 & 1.5): Hindari injeksi terjemahan AI sintetis
    [a, b].forEach((h) => {
      if (!h.terjemah || h.terjemah.toLowerCase().includes('belum tersedia')) {
        h._isUntranslated = true;
      }
    });
    const overlay = document.getElementById('rawi-profile-overlay');
    const bookA = (a.mukhrij && a.mukhrij[0]) ? `${getIndoBookName(a.mukhrij[0].n_translit, a.mukhrij[0].n_ar)}${a.mukhrij[0].no ? ' No. ' + a.mukhrij[0].no : ''}` : 'Riwayat A';
    const bookB = (b.mukhrij && b.mukhrij[0]) ? `${getIndoBookName(b.mukhrij[0].n_translit, b.mukhrij[0].n_ar)}${b.mukhrij[0].no ? ' No. ' + b.mukhrij[0].no : ''}` : 'Riwayat B';
    const statusA = a.status ? `<span class="badge ${getBadgeClass(a.status)} fs-10">${escapeHtml(getBadgeTranslitLabel(a.status, true))}</span>` : '';
    const statusB = b.status ? `<span class="badge ${getBadgeClass(b.status)} fs-10">${escapeHtml(getBadgeTranslitLabel(b.status, true))}</span>` : '';
    const rawiA = a.rawi_awal || (a.sanad && a.sanad[1] ? a.sanad[1].name_translit : '-');
    const rawiB = b.rawi_awal || (b.sanad && b.sanad[1] ? b.sanad[1].name_translit : '-');
    const isSameRawi = rawiSamePerson(normalizeRawiAwal(rawiA), normalizeRawiAwal(rawiB));
    const relKey = isSameRawi ? 'mutabaah' : 'syahid';
    const rel = TRANSLIT_REGISTRY.relations[relKey] || TRANSLIT_REGISTRY.relations.syahid;

    overlay.innerHTML = `
      <div class="modal-backdrop" onclick="closeRawiProfile()" style="position:fixed; inset:0; background:rgba(0,0,0,0.55); z-index:9998;"></div>
      <div style="position:fixed; top:50%; left:50%; transform:translate(-50%,-50%); z-index:9999; width:min(860px,94vw); max-height:86vh; overflow-y:auto; background:var(--studio-surface); border-radius: var(--radius-xl); padding:20px; box-shadow:0 12px 40px rgba(0,0,0,.35); border:1px solid var(--studio-border); opacity:1;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:12px;">
          <div style="font-size:16px; font-weight:700; color:var(--studio-primary);" class="scholarly-translit">⇄ Perbandingan Redaksi Matan &amp; Takhrij Silang</div>
          <button onclick="closeRawiProfile()" style="background:none; border:none; font-size:18px; cursor:pointer; color:var(--studio-muted);" title="Tutup">✕</button>
        </div>
        <div style="margin-bottom:12px; padding:8px 12px; border-radius: var(--radius-md); background:${rel.color}; border:1px solid ${rel.textColor}33; display:flex; align-items:center; justify-content:space-between; gap:8px; font-size:12px; flex-wrap:wrap;">
          <div>
            <strong style="color:${rel.textColor};">${rel.translit} (${rel.ar})</strong>: ${rel.desc}
          </div>
          <div style="font-size:11px; color:var(--studio-muted);">
            Sahabat: <b style="color:var(--studio-primary);">${escapeHtml(rawiA)}</b> ${isSameRawi ? '≡ (Sama)' : '≠ (Lain)'} <b style="color:var(--studio-primary);">${escapeHtml(rawiB)}</b>
          </div>
        </div>
        <div class="matan-diff-grid">
          <div style="border:1px solid var(--studio-accent-border); border-radius: var(--radius-lg); padding:14px; background:var(--studio-surface);">
            <div style="font-size:12px; font-weight:700; color:var(--studio-accent); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:4px;">
              <span>${escapeHtml(bookA)}</span>
              ${statusA}
            </div>
            <div class="arabic" style="font-size:15px; line-height:2.2; direction:rtl; text-align:right; color:var(--studio-primary);">${diffArabicHtml(b.arabic, a.arabic)}</div>
            <div style="margin-top:10px; padding-top:8px; border-top:1px dashed var(--studio-border); font-size:12px; color:var(--studio-muted); line-height:1.6; font-style:italic;">${escapeHtml(a.terjemah || '')}</div>
          </div>
          <div style="border:1px solid var(--studio-border); border-radius: var(--radius-lg); padding:14px; background:var(--studio-surface);">
            <div style="font-size:12px; font-weight:700; color:var(--grade-accent-mutabaah); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:4px;">
              <span>${escapeHtml(bookB)}</span>
              ${statusB}
            </div>
            <div class="arabic" style="font-size:15px; line-height:2.2; direction:rtl; text-align:right; color:var(--studio-primary);">${diffArabicHtml(a.arabic, b.arabic)}</div>
            <div style="margin-top:10px; padding-top:8px; border-top:1px dashed var(--studio-border); font-size:12px; color:var(--studio-muted); line-height:1.6; font-style:italic;">${escapeHtml(b.terjemah || '')}</div>
          </div>
        </div>
        <div style="margin-top:14px; font-size:11px; color:var(--studio-muted); text-align:center;">Perbedaan lafadz disorot untuk analisis ikhtilāf al-riwāyah (variasi periwayatan).</div>
      </div>`;
    overlay.style.display = 'block';
  });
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

  // Mode luring: transliterasi hanya menggunakan aturan lokal (tanpa API eksternal)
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
    .replace(/[\u064B-\u065F\u0670\u0640]/g, "") // Remove all Arabic tashkeel
    .replace(/[أإآٱ]/g, "ا")         // Normalize Alif variations to plain Alif
    .replace(/[ى]/g, "ي")             // Normalize Ya/Alif Maqsura
    .replace(/[ة]/g, "ه")             // Normalize Ta Marbuta to Haa
    .replace(/ء/g, "ا")
    .replace(/ئ/g, "ي")
    .replace(/ؤ/g, "و")
    .toLowerCase();
}

function extractArabicRoot(word) {
  let w = normalizeArabic(word).replace(/\s+/g, '');
  if (!w || w.length < 3) return w;
  if (w.length === 3) return w;

  if (w.startsWith('يست') || w.startsWith('تست') || w.startsWith('نست') || w.startsWith('است')) {
    w = w.slice(3);
  } else if (w.startsWith('وال') || w.startsWith('فال') || w.startsWith('كال') || w.startsWith('بال') || w.startsWith('ولل')) {
    w = w.slice(3);
  } else if (w.startsWith('ال') || w.startsWith('لل')) {
    w = w.slice(2);
  }

  w = w.replace(/(هما|كما|تمو|تين|تان|يين)$/, '');
  w = w.replace(/(هم|هن|كم|كن|ها|نا|ات|ون|ين|ان|وا)$/, '');
  w = w.replace(/(ت|ه|ي|ك)$/, (m) => (w.length > 3 ? '' : m));

  if (w.length === 3) return w;

  if (w.length >= 4 && /^[يتنامس]/.test(w)) {
    if (w.startsWith('م') && w.length === 5 && w[3] === 'و') {
      return w[1] + w[2] + w[4];
    }
    if (w.startsWith('م') && w[1] === 'ت' && w.length === 5) {
      return w[2] + w[3] + w[4];
    }
    if (w.startsWith('م') && w.length === 4) {
      return w.slice(1);
    }
    w = w.slice(1);
  }

  if (w.length === 3) return w;

  if (w[1] === 'ا' && w.length === 4) return w[0] + w.slice(2);
  if (w[2] === 'ا' && w.length === 4) return w.slice(0, 2) + w[3];
  if (w[2] === 'ي' && w.length === 4) return w.slice(0, 2) + w[3];
  if (w[2] === 'و' && w.length === 4) return w.slice(0, 2) + w[3];

  if (w.length > 3 && w.includes('ا')) w = w.replace('ا', '');
  if (w.length > 3 && w.includes('ي')) w = w.replace('ي', '');

  return w.length >= 3 ? w.slice(0, 3) : w;
}

function buildArabicRootMatcher(query) {
  if (!query) return null;
  let cleanQ = query.trim();
  const explicitMatch = cleanQ.match(/^(?:akar|root|jadzr|جذر)\s*[:=]?\s*(.+)$/i);
  if (explicitMatch) cleanQ = explicitMatch[1].trim();

  const norm = normalizeArabic(cleanQ);
  if (!norm || norm.length < 2) return null;

  const words = norm.split(/\s+/);
  if (words.length > 1 && !explicitMatch) return null;
  const targetWord = words[0];

  const root = extractArabicRoot(targetWord);
  if (!root || root.length < 2 || root.length > 4) return null;

  let r1 = root[0], r2 = root[1], r3 = root[2] || root[1];
  const stems = [];

  if (root.length === 2 || r2 === r3) {
    const d = r1;
    const r = r2;
    stems.push(d + r);
    stems.push(d + r + r);
    stems.push('[يتنا]' + d + r);
    stems.push('[يتنا]' + d + r + r);
    stems.push(d + 'ا' + r);
    stems.push('م' + d + r + 'و' + r);
    stems.push('م' + d + r);
    stems.push('ا?' + d + 'ت' + r);
  } else if (r2 === 'و' || r2 === 'ي' || r2 === 'ا') {
    stems.push(r1 + 'ا' + r3);
    stems.push(r1 + r3 + '(?:ت|نا|تم)');
    stems.push('[يتنا]' + r1 + '[وي]' + r3);
    stems.push('[يتنا]' + r1 + 'ا' + r3);
    stems.push(r1 + '[وي]' + r3);
    stems.push(r1 + '[وي]ا' + r3);
    stems.push(r1 + 'ا[ءي]' + r3);
    stems.push('م' + r1 + '[وي]' + r3);
    stems.push('(?:است|[يتنا]ست)' + r1 + 'ا?' + r3);
  } else if (r3 === 'و' || r3 === 'ي' || r3 === 'ا' || r3 === 'ى') {
    stems.push(r1 + r2 + '[اوي]');
    stems.push('[يتنا]' + r1 + r2 + '[اوي]?');
    stems.push(r1 + 'ا' + r2 + '[ي]?');
    stems.push(r1 + r2 + 'و[هة]');
    stems.push(r1 + r2 + 'ا[هة]');
  } else {
    stems.push(r1 + r2 + r3);
    stems.push(r1 + r2 + r3 + '(?:ت|وا|نا|تم)');
    stems.push('[يتنا]' + r1 + r2 + r3);
    stems.push('ا' + r1 + r2 + r3);
    stems.push(r1 + 'ا' + r2 + r3);
    stems.push('م' + r1 + r2 + 'و' + r3);
    stems.push(r1 + r2 + 'ا' + r3);
    stems.push(r1 + r2 + 'ي' + r3);
    stems.push(r1 + r2 + 'و' + r3);
    stems.push('ت' + r1 + r2 + 'ي' + r3);
    stems.push('(?:است|[يتنا]ست)' + r1 + r2 + r3);
    stems.push('(?:ت|[يتنا]ت)' + r1 + 'ا?' + r2 + r3);
    stems.push('(?:ا|[يتنا])' + r1 + 'ت' + r2 + r3);
  }

  const prefix = '(?:[وفبلك]|ال|لل|كال|فال|وال|بال)?';
  const suffix = '(?:ان|ين|ون|ات|تم|وا|نا|ها|هم|هن|كم|كن|ه|ي|ك|ة)?';
  const pattern = new RegExp('(?:^|[\\s،.؟!:;])' + prefix + '(?:' + stems.join('|') + ')' + suffix + '(?=[\\s،.؟!:;]|$)', 'i');

  return {
    root: root,
    displayRoot: [r1, r2, r3].join(' - '),
    regex: pattern,
    isExplicit: !!explicitMatch
  };
}

function normalizeIndonesian(text) {
  if (text === null || text === undefined) return "";
  if (typeof text !== 'string') text = String(text);
  let t = text.toLowerCase().replace(/[-'`’‘"()[\];:!?]/g, " ");
  t = t
    .replace(/ṣ/g, "s").replace(/ḥ/g, "h").replace(/ṭ/g, "t").replace(/ḍ/g, "d").replace(/ẓ/g, "z")
    .replace(/ā/g, "a").replace(/ī/g, "i").replace(/ū/g, "u")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  t = t.replace(/\bsholat\b/g, 'shalat')
       .replace(/\bsolat\b/g, 'shalat')
       .replace(/\bsalat\b/g, 'shalat')
       .replace(/\bramadhan\b/g, 'ramadan')
       .replace(/\bwudu\b/g, 'wudhu')
       .replace(/\bzikir\b/g, 'dzikir')
       .replace(/\bhadits\b/g, 'hadis')
       .replace(/\bsunah\b/g, 'sunnah')
       .replace(/\bjumat\b|\bjum'at\b|\bjumaat\b/g, 'jumat');
  return t.replace(/\s+/g, " ").trim();
}

function cleanAscii(str) {
  if (!str) return "";
  return String(str)
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '');
}

function parseBookNumberQuery(q) {
  if (!q) return null;
  const trimmed = q.trim();
  if (/^\d+$/.test(trimmed)) {
    return { book: null, no: trimmed };
  }
  const m = trimmed.match(/^([a-z\s]+?)\s*(?:no\.?|nomor|#)?\s*(\d+)$/i);
  if (m) {
    const b = cleanAscii(m[1]);
    const no = m[2];
    if (b.length >= 3 && no) {
      return { book: b, no: no };
    }
  }
  return null;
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
  });
  
  const targetPage = document.getElementById('pg-' + id);
  if (targetPage) {
    targetPage.style.display = 'block';
    
    // Force CSS Reflow to trigger transition properly
    targetPage.offsetHeight;
    
    targetPage.classList.add('active');
    targetPage.style.opacity = '1';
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

  if (id === 'jelajah') {
    if (!isDatabaseLoaded) {
      loadHadisDatabase();
    }
  }

  if (id === 'favorit') {
    renderBookmarks();
  }
  if (id === 'cari') {
    if (typeof isOpeningHadithDetail === 'undefined' || !isOpeningHadithDetail) {
      const qSearch = document.getElementById('q-search');
      if (qSearch && !qSearch.value.trim()) {
        renderSearchHistory();
      }
    }
  }
  if (id === 'jelajah') {
    if (!keepState) {
      selectedBookName = null;
      bookSearchQuery = "";
    }
    renderJelajah();
  }
  if (id === 'perawi') {
    renderRawiExplorer();
  }
  if (id === 'perpustakaan') {
    initPerpustakaanPage();
  }
  
  activePage = id;
  if (typeof document !== 'undefined') {
    const pageTitles = {
      beranda: 'Saung Hadis - Ensiklopedia & Verifikasi Sanad Hadis',
      cari: 'Pencarian Hadis - Saung Hadis',
      jelajah: 'Jelajah Kutubut Tis‘ah - Saung Hadis',
      perpustakaan: 'Perpustakaan Kitab Turats - Saung Hadis',
      perawi: 'Ensiklopedia Perawi & Rijāl - Saung Hadis',
      tentang: 'Metodologi & Glosarium - Saung Hadis'
    };
    if (pageTitles[id]) document.title = pageTitles[id];
  }
  if (!keepState) {
    if (id === 'beranda') pushRoute('/');
    else if (id === 'jelajah') pushRoute('/jelajah');
    else if (id === 'perpustakaan') pushRoute('/perpustakaan');
    else if (id === 'cari' && (typeof isOpeningHadithDetail === 'undefined' || !isOpeningHadithDetail)) pushRoute('/cari');
    else if (id === 'perawi') pushRoute('/perawi');
    else if (id === 'favorit') pushRoute('/kajian');
    else if (id === 'tentang') pushRoute('/metodologi');
  }
  try {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  } catch (err) {
    try {
      window.scrollTo(0, 0);
    } catch (ignore) {}
  }
}

// ==========================================================================
// GLOSARIUM MUSTHALAH HADIS INTERAKTIF (MULTI-LEVEL & PROGRESSIVE LEARNING)
// ==========================================================================
let currentGlosCat = 'all';
let currentGlosLevel = 'all';

function setGlosariumCat(cat, btn) {
  currentGlosCat = cat || 'all';
  document.querySelectorAll('.glos-chip').forEach(c => c.classList.remove('active'));
  if (btn) btn.classList.add('active');
  filterGlosarium();
}

function setGlosariumLevel(lvl, btn) {
  currentGlosLevel = lvl || 'all';
  document.querySelectorAll('.glos-chip-level').forEach(c => c.classList.remove('active'));
  if (btn) btn.classList.add('active');
  filterGlosarium();
}

function filterGlosarium() {
  const input = document.getElementById('glosarium-search-input');
  const q = input ? input.value.trim().toLowerCase() : '';
  const boxes = document.querySelectorAll('#glosarium-grid .istilah-box');
  
  boxes.forEach(box => {
    const cat = box.getAttribute('data-cat') || '';
    const lvl = box.getAttribute('data-level') || '';
    const kw = (box.getAttribute('data-keywords') || '') + ' ' + (box.textContent || '').toLowerCase();
    
    const catMatch = (currentGlosCat === 'all' || cat === currentGlosCat);
    const lvlMatch = (currentGlosLevel === 'all' || lvl === currentGlosLevel);
    const textMatch = (!q || kw.includes(q));
    
    if (catMatch && lvlMatch && textMatch) {
      box.style.display = 'block';
    } else {
      box.style.display = 'none';
    }
  });
}

function openGlosarium() {
  showPage('tentang');
  setTimeout(() => {
    const sec = document.getElementById('glosarium-hadis');
    if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, 120);
}

function bukaIstilahGlosarium(namaIstilah) {
  openGlosarium();
  setTimeout(() => {
    const input = document.getElementById('glosarium-search-input');
    if (input) {
      input.value = namaIstilah || '';
      currentGlosCat = 'all';
      currentGlosLevel = 'all';
      document.querySelectorAll('.glos-chip').forEach(c => c.classList.remove('active'));
      document.querySelectorAll('.glos-chip-level').forEach(c => c.classList.remove('active'));
      const allCat = document.querySelector('.glos-chip[data-cat="all"]');
      const allLvl = document.querySelector('.glos-chip-level[data-level="all"]');
      if (allCat) allCat.classList.add('active');
      if (allLvl) allLvl.classList.add('active');
      filterGlosarium();
    }
  }, 220);
}

// ==========================================================================
// SEARCH FILTERS MANAGEMENT
// ==========================================================================
function setFilter(el, val) {
  activeFilter = val;
  document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  if (el) el.classList.add('active');
  
  // Refilter active search if on the search page
  const searchEl = document.getElementById('q-search');
  const searchVal = searchEl ? searchEl.value.trim() : '';
  if (searchVal) {
    runSearch(searchVal);
  }
}

function toggleRootSearch(event) {
  if (event) {
    event.preventDefault();
    event.stopPropagation();
  }
  isRootSearchMode = !isRootSearchMode;
  document.querySelectorAll('.root-trigger-btn').forEach(btn => {
    if (isRootSearchMode) btn.classList.add('active');
    else btn.classList.remove('active');
  });

  const searchEl = (document.getElementById('q-search') && document.getElementById('q-search').value.trim())
    ? document.getElementById('q-search')
    : document.getElementById('q-home');
  const qVal = searchEl ? searchEl.value.trim() : '';

  if (qVal) {
    runSearch(qVal);
  } else {
    showToast(isRootSearchMode ? 'Mode Akar Kata Arab (Tasyrīf): Aktif' : 'Mode Akar Kata Arab: Nonaktif');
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

// Status Normalizer for robust mapping of variants (e.g. hasan sahih, dha'if, munkar, maudu)
function normalizeStatus(status) {
  if (!status) return 'perlu_verifikasi';
  const norm = String(status).toLowerCase()
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/['’‘ʿʾ`]/g, '')
    .trim();
  if (norm === 'sahih_atau_hasan' || norm === 'sahih / hasan' || norm.includes('sahih atau hasan')) {
    return 'sahih_atau_hasan';
  }
  if (norm.includes('hasan') && (norm.includes('sahih') || norm.includes('shahih') || norm.includes('sahiih') || norm.includes('shohih'))) {
    return 'hasan_sahih';
  }
  if (norm.includes('maudu') || norm.includes('mawdu') || norm.includes('maudhu') || norm.includes('palsu') || norm.includes('fabricated')) {
    return 'maudu';
  }
  if (norm.includes('munkar')) {
    return 'munkar';
  }
  if (norm.includes('dhaif') || norm.includes('daif') || norm.includes('lemah') || norm.includes('jiddan') || norm.includes('syadz') || norm.includes('shadh') || norm.includes('matruk') || norm.includes('weak')) {
    return 'dhaif';
  }
  if (norm.includes('sahih') || norm.includes('shahih') || norm.includes('sahiih') || norm.includes('shohih') || norm.includes('diterima') || norm.includes('maqbul')) {
    return 'sahih';
  }
  if (norm.includes('hasan')) {
    return 'hasan';
  }
  return 'perlu_verifikasi';
}

// Map the readable status keys to their exact ALA-LC transliterations
function getBadgeTranslitLabel(status, withArabic = false) {
  const norm = normalizeStatus(status);
  const info = TRANSLIT_REGISTRY.grades[norm === 'maudu' ? 'maudhu' : norm];
  if (withArabic && info && info.ar) {
    return `${info.translit} (${info.ar})`;
  }
  if (info) return info.translit;
  if (norm === 'sahih_atau_hasan') return 'Ṣaḥīḥ / Ḥasan';
  if (norm === 'hasan_sahih') return 'Ḥasan Ṣaḥīḥ';
  if (norm === 'sahih') return 'Ṣaḥīḥ';
  if (norm === 'hasan') return 'Ḥasan';
  if (norm === 'munkar') return 'Munkar (Ḍa‘īf)';
  if (norm === 'dhaif') return 'Ḍa‘īf';
  if (norm === 'maudu') return 'Mawḍū‘';
  return 'Mukhtalaf Fīhi';
}

// Badge derajat + tooltip penjelasan singkat untuk pembaca awam.
// Istilah teknis TIDAK dihilangkan (tetap presisi), hanya diberi penjelasan
// di tooltip agar pembaca yang belum mengenal istilah bisa memahaminya.
function getBadgeWithTooltip(status, withArabic = false) {
  const norm = normalizeStatus(status);
  const info = TRANSLIT_REGISTRY.grades[norm === 'maudu' ? 'maudhu' : norm] || TRANSLIT_REGISTRY.grades[norm] || {};
  const label = getBadgeTranslitLabel(status, withArabic);
  const def = info.definition || 'Derajat hadis menurut penilaian para ulama hadis.';
  const searchTerm = norm === 'muttafaq' ? 'muttafaqun' : (norm === 'dhaif' ? 'daif' : (norm || 'shahih'));
  return `<span class="badge ${getBadgeClass(status)}" onclick="event.stopPropagation(); bukaIstilahGlosarium('${escapeJsString(searchTerm)}')" style="cursor: pointer;" title="Ketuk untuk pelajari di Glosarium" data-tooltip="${escapeHtml(def)}">${escapeHtml(label)}</span>`;
}

function getCredLabel(status) {
  if (!status || typeof status !== 'string') return '';
  const norm = status.toLowerCase().trim();
  if (norm === 'ma\'shum' || norm === 'mashum') return 'Ma‘ṣūm (معصوم)';
  if (norm === 'sahabat') return 'Ṣaḥābī (صحابي)';
  if (norm === 'tsiqah') return 'Thiqah (ثقة)';
  if (norm === 'shaduq') return 'Ṣadūq (صدوق)';
  if (norm === 'dhaif') return 'Ḍa‘īf (ضعيف)';
  if (norm === 'imam') return 'Imām Mukhrij (إمام مخرج)';
  return status.charAt(0).toUpperCase() + status.slice(1);
}

// q-home adalah SHORTCUT, bukan instance pencarian independen.
// Tugasnya: teruskan query ke halaman /cari (route dengan ?q=) lalu jalankan.
// Dengan begitu tidak ada dua mesin pencarian yang bisa berbeda hasil.
function doSearch() {
  const q = document.getElementById('q-home').value.trim();
  const qSearch = document.getElementById('q-search');
  if (qSearch) qSearch.value = q;
  // Forward ke /cari?q=... supaya URL bisa dibagikan & state konsisten.
  showPage('cari', true);
  pushRoute('/cari' + (q ? ('?q=' + encodeURIComponent(q)) : ''));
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
  currentSearchQuery = q;

  if (!isDatabaseLoaded) {
    pendingSearchQuery = q;
    loadHadisDatabase();
    if (loadingView) loadingView.style.display = 'none';
    container.style.display = 'block';
    container.innerHTML = `
      <div class="empty" style="padding: 40px 20px;">
        <div style="width: 50px; height: 50px; border: 3px solid rgba(0,0,0,0.1); border-top-color: var(--studio-accent); border-radius: 50%; animation: db-spin 1s linear infinite; margin: 0 auto 20px;"></div>
        <h3>Memuat Database Hadis...</h3>
        <p style="max-width: 380px; margin: 8px auto 0; color: var(--studio-muted);">
          Mohon tunggu sejenak. Database sedang diunduh/dimuat untuk pencarian luring yang super cepat. Pencarian Anda akan otomatis berjalan setelah siap.
        </p>
      </div>`;
    return;
  }

  // 1. Delegasi ke Background Web Worker (Ultra Smooth, Non-blocking UI)
  // Optimasi v127: hanya pakai worker bila DB-nya SUDAH siap. Bila belum,
  // langsung ke main thread -> hasil muncul seketika (tidak menunggu 4 detik).
  if (searchWorker && workerDbReady) {
    activeSearchId++;
    const currentId = activeSearchId;
    pendingWorkerQuery = q;

    container.style.display = 'none';
    if (loadingView) loadingView.style.display = 'block';

    searchWorker.postMessage({
      type: 'SEARCH',
      query: q,
      filter: activeFilter,
      searchId: currentId
    });

    // Safety net: jika worker tidak merespons (mis. crash), alihkan ke main thread.
    if (searchFallbackTimer) clearTimeout(searchFallbackTimer);
    searchFallbackTimer = setTimeout(function() {
      if (currentId === activeSearchId) {
        console.warn('[Search] Worker timeout, fallback ke main thread.');
        searchFallbackTimer = 0;
        pendingWorkerQuery = null;
        runSearchMainThread(q);
      }
    }, 4000);
    return;
  }

  // 2. Fallback sinkronus jika browser tidak mendukung Web Worker
  runSearchMainThread(q);
}

// Fallback pencarian di main thread (dipakai bila Worker tak tersedia/gagal).
function runSearchMainThread(q) {
  const container = document.getElementById('results-container');
  const loadingView = document.getElementById('loading-view');
  if (!container) return;

  container.style.display = 'none';
  if (loadingView) loadingView.style.display = 'block';

  setTimeout(() => {
    try {
      const normQ = normalizeArabic(q);
      const normIdQ = normalizeIndonesian(q);
      
      const hasArabic = /[\u0600-\u06FF]/.test(q);
      const hasIndonesian = !hasArabic || /[a-zA-Z0-9]/.test(q);
      const bookNumQuery = parseBookNumberQuery(q);
      const rootMatcher = buildArabicRootMatcher(q);
      currentRootInfo = rootMatcher ? {
        root: rootMatcher.root,
        displayRoot: rootMatcher.displayRoot,
        isExplicit: rootMatcher.isExplicit
      } : null;
      
      const matchedScores = [];
      const filtered = [];

      for (let i = 0; i < HADIS_DB.length; i++) {
        const h = HADIS_DB[i];
        let matchQ = !q;
        let isExactBookNum = false;
        let isRootMatch = false;

        if (q) {
          // 1. Pencocokan eksak pola nomor / kitab+nomor
          if (bookNumQuery && h.sources && h.sources.length > 0) {
            for (let j = 0; j < h.sources.length; j++) {
              const sRaw = String(h.sources[j]);
              const numMatch = sRaw.match(/No\.\s*(\d+)/i) || sRaw.match(/(\d+)/);
              const srcNo = numMatch ? numMatch[1] : '';
              if (srcNo === bookNumQuery.no) {
                if (!bookNumQuery.book) {
                  matchQ = true;
                  isExactBookNum = true;
                  break;
                } else {
                  const sClean = cleanAscii(sRaw);
                  if (sClean.includes(bookNumQuery.book)) {
                    matchQ = true;
                    isExactBookNum = true;
                    break;
                  }
                }
              }
            }
          }

          // 2. Pencocokan teks Arab
          if (!matchQ && hasArabic && normQ) {
            if (h._normArabic && h._normArabic.includes(normQ)) {
              matchQ = true;
            } else if (h.arabic && normalizeArabic(h.arabic).includes(normQ)) {
              matchQ = true;
            } else if (typeof HADIS_FTS !== 'undefined' && HADIS_FTS && HADIS_FTS[h.id] && HADIS_FTS[h.id][0] && HADIS_FTS[h.id][0].includes(normQ)) {
              matchQ = true;
            }
          }

          // 2b. Pencocokan Akar Kata Arab (Tasyrif / Root Words)
          if (!matchQ && rootMatcher) {
            const arText = h._normArabic || (h.arabic ? normalizeArabic(h.arabic) : '') || '';
            if (arText && rootMatcher.regex.test(arText)) {
              matchQ = true;
              isRootMatch = true;
            }
          }

          // 3. Pencocokan teks Indonesia
          if (!matchQ && hasIndonesian && normIdQ) {
            if (h._normTerjemah && h._normTerjemah.includes(normIdQ)) {
              matchQ = true;
            } else if (h.terjemah && normalizeIndonesian(h.terjemah).includes(normIdQ)) {
              matchQ = true;
            } else if (h._normRawiAwal && h._normRawiAwal.includes(normIdQ)) {
              matchQ = true;
            } else if (h._normSources && h._normSources.some(s => s.includes(normIdQ))) {
              matchQ = true;
            } else if (typeof HADIS_FTS !== 'undefined' && HADIS_FTS && HADIS_FTS[h.id] && HADIS_FTS[h.id][1] && HADIS_FTS[h.id][1].includes(normIdQ)) {
              matchQ = true;
            }
          }
        }
          
        let matchF = activeFilter === 'all';
        if (matchQ && !matchF) {
          const normStatus = normalizeStatus(h.status);
          if (activeFilter === 'sahih') {
            matchF = (normStatus === 'sahih' || normStatus === 'hasan_sahih' || normStatus === 'sahih_atau_hasan');
          } else if (activeFilter === 'hasan') {
            matchF = (normStatus === 'hasan' || normStatus === 'hasan_sahih' || normStatus === 'sahih_atau_hasan');
          } else if (activeFilter === 'dhaif') {
            matchF = (normStatus === 'dhaif' || normStatus === 'munkar');
          } else if (activeFilter === 'maudu') {
            matchF = (normStatus === 'maudu');
          }
        }

        if (matchQ && matchF) {
          filtered.push(h);
          var sc = isExactBookNum ? 10000 : 0;
          if (isRootMatch) sc += 800;
          var no = null;
          var src = h.sources || [];
          for (var k = 0; k < src.length; k++) {
            var m = String(src[k]).match(/No\.\s*(\d+)/i);
            if (m) { var n = parseInt(m[1], 10); if (!isNaN(n)) { no = n; break; } }
          }
          sc += (no !== null) ? Math.max(0, 1000 - no) : 0;
          matchedScores.push(sc);
        }
      }

      if (matchedScores.length === filtered.length) {
        const idx = filtered.map((_, idxI) => idxI);
        idx.sort((a, b) => matchedScores[b] - matchedScores[a]);
        currentSearchResults = idx.map(idxI => filtered[idxI]);
      } else {
        currentSearchResults = filtered;
      }
      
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
          <div class="empty-icon"><svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>
          <h3>Terjadi Kesalahan</h3>
          <p>Gagal memproses pencarian: ${escapeHtml(String(err && err.message ? err.message : err))}</p>
        </div>`;
    } finally {
      if (loadingView) loadingView.style.display = 'none';
      container.style.display = 'block';
    }
  }, 10);
}

// ==========================================================================
// RESULT CARDS RENDERING (Dynamic HTML constructor)
// ==========================================================================

/**
 * Skeleton kartu hasil (v130) — dipakai seragam saat menunggu data.
 * Menggantikan spinner generik agar tampilan loading konsisten.
 */
function buildCardSkeletons(count) {
  const n = count || 3;
  let out = '';
  for (let i = 0; i < n; i++) {
    out += `
      <div class="skeleton-card" style="animation-delay:${i * 60}ms">
        <div class="shimmer sk-badge"></div>
        <div class="shimmer sk-text-1"></div>
        <div class="shimmer sk-text-2"></div>
        <div class="shimmer sk-trans-1"></div>
        <div class="shimmer sk-trans-2"></div>
      </div>`;
  }
  return out;
}

/**
 * Empty state seragam dengan tombol aksi (v130) — pengunjung tahu langkah
 * berikutnya, bukan sekadar pesan kosong.
 */
function buildEmptyState(opts) {
  const o = opts || {};
  const icon = o.icon || `<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>`;
  const title = escapeHtml(o.title || 'Tidak ada hasil');
  const desc = o.desc || '';
  const actions = (o.actions || []).map(a =>
    `<button type="button" class="empty-action" onclick="${a.onclick}">${escapeHtml(a.label)}</button>`
  ).join('');

  // Saran perbaikan ejaan nama kitab (modul saranEjaan.js).
  // HANYA informatif — tidak mengubah hasil pencarian. Aman bila modul absen.
  let saranHtml = '';
  try {
    const q = String(o.suggestFor || '').trim();
    if (q && window.SaungSaranEjaan && typeof window.SaungSaranEjaan.saranKitab === 'function') {
      const saran = window.SaungSaranEjaan.saranKitab(q);
      if (saran) {
        saranHtml = `<p class="empty-suggest">Mungkin maksud Anda: <button type="button" class="empty-suggest-btn" onclick="doSearchFromSuggestion('${escapeJsString(saran)}')">${escapeHtml(saran)}</button>?</p>`;
      }
    }
  } catch (_) {}

  return `
    <div class="empty">
      <div class="empty-icon"><svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icon}</svg></div>
      <h3>${title}</h3>
      ${desc ? `<p>${desc}</p>` : ''}
      ${saranHtml}
      ${actions ? `<div class="empty-actions">${actions}</div>` : ''}
    </div>`;
}

// Jalankan pencarian ulang dari tombol "Mungkin maksud Anda: ...".
// Aman: hanya mengisi kolom pencarian & memicu pencarian biasa (tidak ada
// logika khusus yang bisa mencampur hasil).
function doSearchFromSuggestion(teks) {
  try {
    const input = document.getElementById('q-search') || document.getElementById('q-home');
    if (input) input.value = teks;
    if (typeof showPage === 'function') showPage('cari');
    if (typeof doSearchPage === 'function') doSearchPage();
  } catch (e) { /* diamkan */ }
}

function renderResults(container) {
  if (!currentSearchResults.length) {
    container.innerHTML = buildEmptyState({
      icon: `<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/>`,
      title: 'Tidak Ditemukan Hasil',
      desc: `Tidak ada hadis yang cocok dengan kata kunci "<span style="font-weight:600; color:var(--studio-primary);">${escapeHtml(currentSearchQuery)}</span>".<br>Coba hapus harakat, periksa ejaan Arab, atau ubah filter derajat hadis.`,
      suggestFor: currentSearchQuery,
      actions: [
        { label: 'Hapus Filter Derajat', onclick: "setFilter(document.querySelector('.chip[data-filter=\\'all\\']')||document.querySelector('.chip'), 'all')" },
        { label: 'Jelajah Bab', onclick: "showPage('jelajah')" }
      ]
    });
    return;
  }

  let rootBadgeHtml = '';
  if (currentRootInfo && currentRootInfo.displayRoot && /[\u0600-\u06FF]/.test(currentSearchQuery || '')) {
    rootBadgeHtml = ` <span class="root-badge" title="Pencarian Berdasarkan Akar Kata (Tasyrīf / Jadzr)"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="5" r="3"/><path d="M12 2v13"/><path d="M12 15c-3 0-7 3-7 7"/><path d="M12 15c3 0 7 3 7 7"/></svg> Akar: ${escapeHtml(currentRootInfo.displayRoot)}</span>`;
  }
  const header = `<div class="section-label">${currentSearchResults.length} Hadis Ditemukan untuk: "${escapeHtml(currentSearchQuery)}"${rootBadgeHtml}</div>`;
  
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
  
  container.innerHTML = header + cards + loadMoreBtn;
  
  // Resolve CAMeL Lab Romanizations dynamically for page tags
  resolveTransliterationPlaceholders();

  // Perbaiki HARAKAT pada matan kartu hasil.
  // Sebab: indeks pencarian (hadis_search_index_slim) sengaja menyimpan teks
  // Arab TANPA harakat agar pencocokan kata tetap bekerja, dan teks itulah yang
  // dipakai di kartu — sehingga hasil pencarian tampak tanpa syakal, baru muncul
  // setelah kartu dibuka (karena saat itu dibaca dari chunks/).
  // Solusinya hemat: hanya kartu yang BENAR-BENAR TERLIHAT yang diperbaiki,
  // supaya tidak mengunduh chunk besar untuk hasil yang tak pernah dibaca.
  perbaikiHarakatKartuTerlihat(container);

  // Fase 21 (v133): kartu hasil muncul berurutan (no-op bila animasi mati).
  try {
    if (window.SaungAnim && window.SaungAnim.enabled) {
      window.SaungAnim.staggerCards(container);
    }
  } catch (_) {}
}

// Ganti teks Arab di kartu hasil dengan versi berharakat dari data lengkap.
// Dijalankan hanya untuk kartu yang masuk layar (lazy), memakai IntersectionObserver
// bila tersedia; bila tidak, perbaiki seadanya tanpa menggagalkan render.
function perbaikiHarakatKartuTerlihat(container) {
  if (!container) return;
  const kartu = Array.from(container.querySelectorAll('.result-card[data-id]'));
  if (!kartu.length) return;

  const perbaikiSatu = async (card) => {
    if (card.getAttribute('data-harakat-ok') === '1') return;
    const el = card.querySelector('.hadis-text.arabic');
    if (!el) return;
    const id = card.getAttribute('data-id');
    const h = findHadith(id);
    if (!h) return;
    card.setAttribute('data-harakat-ok', '1');   // tandai agar tidak diulang
    try {
      await ensureHadithDetails(h);              // memakai cache bila sudah ada
      if (!h.arabic) return;
      if (!card.isConnected) return;
      // Simpan teks asli pada atribut agar sakelar harakat bisa bekerja
      // tanpa memuat ulang data.
      el.setAttribute('data-arabik-asli', h.arabic);
      el.textContent = terapkanHarakat(h.arabic);
      const transEl = card.querySelector('.hadis-trans');
      if (transEl && h.terjemah) {
        const shortClean = h.terjemah.length > 220 ? h.terjemah.slice(0, 220).trim() + '…' : h.terjemah;
        transEl.textContent = '"' + shortClean + '"';
      }
    } catch (_) {
      card.removeAttribute('data-harakat-ok');   // biarkan dicoba lagi nanti
    }
  };

  if (!('IntersectionObserver' in window)) {
    kartu.slice(0, 6).forEach(perbaikiSatu);     // tanpa observer: batasi saja
    return;
  }
  const io = new IntersectionObserver((entries, obs) => {
    entries.forEach(en => {
      if (en.isIntersecting) {
        obs.unobserve(en.target);
        perbaikiSatu(en.target);
      }
    });
  }, { rootMargin: '200px 0px' });               // sedikit di luar layar agar mulus
  kartu.forEach(c => io.observe(c));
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
  if (norm === 'hasan_sahih' || norm === 'sahih_atau_hasan') return 'b-hasan-sahih';
  if (norm === 'sahih') return 'b-sahih';
  if (norm === 'hasan') return 'b-hasan';
  if (norm === 'dhaif' || norm === 'munkar') return 'b-dhaif';
  if (norm === 'maudu') return 'b-maudu';
  return 'b-hasan';
}

function getCredNodeClass(cred) {
  if (!cred || typeof cred !== 'string') return 'rc-imam';
  const norm = cred.toLowerCase();
  if (norm.includes('ma\'shum') || norm.includes('mashum')) return 'rc-mashum';
  if (norm.includes('sahabat')) return 'rc-sahabat';
  if (norm.includes('tsiqah') || norm.includes('hafizh') || norm.includes('tsabit')) return 'rc-tsiqah';
  if (norm.includes('shaduq') || norm.includes('hasan') || norm.includes('maqbul')) return 'rc-shaduq';
  if (norm.includes('dhaif') || norm.includes('daif') || norm.includes('majhul') || norm.includes('layyin') || norm.includes('mastur')) return 'rc-dhaif';
  return 'rc-imam';
}

// ==========================================================================
// EPIK 2.1: SANAD KNOWLEDGE ENGINE & WEAKEST LINK ANALYZER (§4.4 C-2 & FR-C4)
// ==========================================================================
function getRawiCredScore(status, role, index, totalNodes) {
  const s = (status || '').toLowerCase().trim();
  const r = (role || '').toLowerCase().trim();
  
  // Node 0: Nabi ﷺ (Muballigh Al-Wahyu)
  if (index === 0 || s === "ma'shum" || s === "mashum" || r.includes('nabi') || r.includes('rasul')) {
    return 100;
  }
  // Sahabat Nabi: 'Udūl bil-ijmā'
  if (index === 1 || s === 'sahabat' || r.includes('sahabat') || r.includes('shahabat')) {
    return 100;
  }
  // Mushannif: Penyusun kitab induk mu'tamad
  if (index === totalNodes - 1 || s === 'mushannif' || s === 'imam' || r.includes('mushannif') || r.includes('imam')) {
    return 95;
  }
  
  // Rawi perantara:
  if (s.includes('tsiqah') || s.includes('hafizh') || s.includes('tsabit') || s.includes('hujjah')) return 90;
  if (s.includes('shaduq') || s.includes('hasan') || s.includes('maqbul') || s.includes("la ba'sa")) return 75;
  if (s.includes('layyin') || s.includes('mukhtalath') || s.includes('yahim')) return 55;
  if (s.includes('dhaif') || s.includes('daif') || s.includes('majhul') || s.includes('mastur') || s.includes('mudallis') || s.includes('sayyi')) return 35;
  if (s.includes('matruk') || s.includes('kadzdzab') || s.includes('wadh') || s.includes('maudhu')) return 10;
  
  return 70;
}

function analyzeSanadWeakestLink(sanadArray, hadithStatus) {
  if (!Array.isArray(sanadArray) || sanadArray.length === 0) {
    return { weakestIndex: -1, isAllTsiqah: true, weakestNode: null, lowestScore: 100 };
  }
  
  let lowestScore = 100;
  let weakestIndex = -1;
  
  // Analisis rawi perantara (lewati index 0: Nabi ﷺ dan index 1: Sahabat, serta lewati mushannif terakhir)
  for (let i = 2; i < sanadArray.length - 1; i++) {
    const node = sanadArray[i];
    const score = getRawiCredScore(node.status, node.role, i, sanadArray.length);
    if (score < lowestScore) {
      lowestScore = score;
      weakestIndex = i;
    }
  }

  // Jika sanad hanya <= 3 tingkat (Nabi -> Sahabat -> Mushannif), tidak ada rawi perantara yang rentan
  if (weakestIndex === -1 || sanadArray.length <= 3) {
    return { weakestIndex: -1, isAllTsiqah: true, weakestNode: null, lowestScore: 90 };
  }
  
  const normStatus = (hadithStatus || '').toLowerCase();
  const isHadithDhaif = normStatus.includes('dhaif') || normStatus.includes('daif') || normStatus.includes('maudhu');
  
  // Titik kritis dinyatakan bila ada perawi dengan score < 70 (artinya perawi layyin/dhaif/majhul)
  // atau bila hadits dinilai dhaif dan ada rawi perantara dengan skor terendah
  const hasWeakLink = (lowestScore < 70) || (isHadithDhaif && lowestScore < 85);
  
  return {
    weakestIndex: hasWeakLink ? weakestIndex : -1,
    isAllTsiqah: !hasWeakLink,
    weakestNode: hasWeakLink && weakestIndex !== -1 ? sanadArray[weakestIndex] : null,
    lowestScore: lowestScore
  };
}

// ==========================================================================
// CARD BUILDER & VISUAL TREE GENERATOR
// ==========================================================================

/**
 * Ikon MANUSIA (SVG) untuk simpul rantai sanad — menggantikan glyph geometris
 * (●◆■▲) sesuai permintaan Bos. Varian peran dibedakan bentuk/aksennya,
 * bukan untuk menghakimi derajat.
 */
function personGlyph(kind) {
  const base = 'width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"';
  switch (kind) {
    case 'nabi':
      // Nabi ﷺ: kepala + serban (lengkung atas)
      return `<svg ${base} class="pg pg-nabi" aria-hidden="true">
        <path d="M4 8c0-3 3.6-5 8-5s8 2 8 5"/><circle cx="12" cy="13" r="3.2"/><path d="M5.5 21c0-3.6 2.9-6.5 6.5-6.5s6.5 2.9 6.5 6.5"/></svg>`;
    case 'sahabat':
      // Sahabat: kepala + tubuh + tanda bintang kecil (kemuliaan sahabat)
      return `<svg ${base} class="pg pg-sahabat" aria-hidden="true">
        <circle cx="12" cy="8" r="3.4"/><path d="M4.5 21c0-4.1 3.4-7.5 7.5-7.5s7.5 3.4 7.5 7.5"/><path d="M18.5 4.5l.9 1.8 2 .3-1.4 1.4.3 2-1.8-.9"/></svg>`;
    case 'mushannif':
      // Mushannif (imam penyusun): kepala + tubuh + kitab di sisi
      return `<svg ${base} class="pg pg-mushannif" aria-hidden="true">
        <circle cx="10" cy="8" r="3.4"/><path d="M2.5 21c0-4.1 3.4-7.5 7.5-7.5 1.2 0 2.3.3 3.3.8"/><path d="M16 13h5v8h-5z"/><path d="M18.5 13v8"/></svg>`;
    case 'weakest':
      // Titik kritis: ikon orang + tanda seru
      return `<svg ${base} class="pg pg-weakest" aria-hidden="true">
        <circle cx="10" cy="8" r="3.4"/><path d="M2.5 21c0-4.1 3.4-7.5 7.5-7.5"/><path d="M19 6v6"/><path d="M19 16h.01"/></svg>`;
    case 'shaduq':
      // Shaduq: kepala + tubuh (varian tanpa aksen)
      return `<svg ${base} class="pg pg-shaduq" aria-hidden="true">
        <circle cx="12" cy="8" r="3.4"/><path d="M4.5 21c0-4.1 3.4-7.5 7.5-7.5s7.5 3.4 7.5 7.5"/></svg>`;
    default:
      // Rawi tsiqah / umum
      return `<svg ${base} class="pg pg-tsiqah" aria-hidden="true">
        <circle cx="12" cy="8" r="3.4"/><path d="M4.5 21c0-4.1 3.4-7.5 7.5-7.5s7.5 3.4 7.5 7.5"/></svg>`;
  }
}

/**
 * Menentukan metadata visual satu simpul sanad — AKURAT secara ilmu hadis.
 * Mengembalikan { name, nameAr, role, status, kind, credClass, level, isWeakest }.
 * `kind` dipakai untuk memilih ikon/gaya, bukan untuk menghakimi derajat.
 */
function resolveSanadNode(chain, i, weakestIndex) {
  let r = { ...chain[i] };
  const rNameL = (r.name_translit || '').toLowerCase();

  // Posisi 0: Baginda Rasulullah ﷺ (Muballigh al-Wahy) — proteksi mutlak
  if (i === 0 || rNameL.includes('rasul') || rNameL.includes('nabi')) {
    r.name_translit = "al-Rasūl Muḥammad ﷺ";
    r.name_ar = "الرسول محمد ﷺ";
    r.role = "Muballigh Al-Wahyu";
    r.status = "ma'shum";
    r.status_turats = "Ma‘ṣūm (م)";
    r.penilai = "Kalamullāh & Wahyu";
    r.harf_id = 0;
  } else if (i === 1) {
    if ((r.name_translit || '').toLowerCase() === 'malik bin anas' || rNameL === 'malik') {
      r.name_translit = "Mālik ibn al-Ḥuwayrīts";
      r.name_ar = "مالك بن الحويرث";
      r.role = "Sahabat";
      r.status = "sahabat";
    } else if (rNameL.includes('mughirah bin syu') || rNameL.includes('abu qatadah')) {
      r.role = "Sahabat";
      r.status = "sahabat";
    } else if (r.role !== 'Sahabat') {
      r.role = "Sahabat";
      r.status = "sahabat";
    }
  }

  const isWeakest = (i === weakestIndex);
  let kind = 'rawi';
  let glyph = 'person';
  let credClass = getCredNodeClass(r.status);

  if (i === 0 || r.status === "ma'shum") {
    kind = 'nabi'; glyph = 'nabi'; credClass = 'rc-mashum';
  } else if (r.role === 'Sahabat' || r.status === 'sahabat' || i === 1) {
    kind = 'sahabat'; glyph = 'sahabat'; credClass = 'rc-sahabat';
  } else if (i === chain.length - 1) {
    kind = 'mushannif'; glyph = 'mushannif'; credClass = 'rc-imam';
  } else if (isWeakest) {
    kind = 'weakest'; glyph = 'weakest'; credClass = 'rc-dhaif';
  } else if ((r.status || '').toLowerCase().includes('shaduq') || (r.status || '').toLowerCase().includes('hasan') || (r.status_turats || '').toLowerCase().includes('ṣadūq') || (r.status_turats || '').toLowerCase().includes('hasan')) {
    kind = 'shaduq'; glyph = 'shaduq'; credClass = 'rc-shaduq';
  } else if ((r.status_turats || '').toLowerCase().includes('matrūk') || (r.status_turats || '').toLowerCase().includes('ḍa‘īf') || (r.status_turats || '').toLowerCase().includes('layyin')) {
    kind = 'weakest'; glyph = 'weakest'; credClass = 'rc-dhaif';
  } else {
    kind = 'tsiqah'; glyph = 'tsiqah'; credClass = 'rc-tsiqah';
  }

  // Istilah tabaqah yang jujur & sesuai kaidah
  let tabaqah = 'Rāwī';
  if (kind === 'nabi') tabaqah = 'Muballigh al-Wahy';
  else if (kind === 'sahabat') tabaqah = 'Ṣaḥābah';
  else if (kind === 'mushannif') tabaqah = 'Imām Mukhrij';
  else if (kind === 'shaduq') tabaqah = 'Tābi‘ūn (Ṣadūq)';
  else tabaqah = 'Tābi‘ūn / Atbā‘';

  return {
    name: cleanRawiName(r.name_translit, r.name_ar) || 'Perawi',
    nameAr: r.name_ar || '',
    role: r.role || 'Perawi Hadis',
    status: r.status || '',
    penilai: r.penilai || (i === 0 ? "Kalamullāh & Wahyu" : (i === 1 ? "Ijmā‘ Ahlus Sunnah (‘Udūl)" : (i === chain.length - 1 ? "Kutub at-Turāts" : "Ulama Rijāl Turāts"))),
    statusTurats: r.status_turats || '',
    harfId: r.harf_id || r.id || r.rawi_id || null,
    kind, glyph, credClass, tabaqah, isWeakest,
    level: i + 1,
    isLast: i === chain.length - 1
  };
}

/**
 * Merender rantai sanad sebagai "Orb Chain" (visual mata rantai).
 * Semua orb ukuran seragam; bentuk glyph & warna menunjukkan kedudukan (tabaqah).
 * Setiap simpul menyertakan nama penilai mu'tamad (Ibn Hajar, adz-Dzahabi, dll.).
 */
function buildSanadOrbChain(chain, weakestIndex, mode) {
  const isMain = mode === 'main';
  const nodes = chain.map((_, i) => resolveSanadNode(chain, i, weakestIndex));

  let html = `<div class="orb-chain ${isMain ? 'orb-chain-main' : 'orb-chain-branch'}" role="list" aria-label="Rantai sanad ${nodes.length} tingkat">`;

  nodes.forEach((n, i) => {
    const weakCls = n.isWeakest ? ' orb-weakest' : '';
    const safeName = escapeHtml(n.name);
    const safeNameAr = escapeHtml(n.nameAr);
    const safeTabaqah = escapeHtml(n.tabaqah);
    const displayCred = n.statusTurats || getCredLabel(n.status);
    const safeCred = escapeHtml(displayCred);
    const safePenilai = escapeHtml(n.penilai || '');
    const penilaiHtml = safePenilai ? `<span class="orb-penilai" title="Penilaian sanad ditakhrij dari ${safePenilai}"><span style="opacity:0.65;">penilai:</span> <strong>${safePenilai}</strong></span>` : '';
    const onClickArgs = [
      escapeJsString(n.name || ''),
      escapeJsString(n.nameAr || ''),
      escapeJsString(n.role || ''),
      escapeJsString(n.status || ''),
      n.harfId ? String(n.harfId) : ''
    ];
    // Label aksesibilitas — di-escape untuk atribut (aman dari kutip ganda)
    const aria = escapeHtml(
      `${n.name}${n.nameAr ? ' (' + n.nameAr + ')' : ''}, ${n.role}, ${n.tabaqah}${safePenilai ? ' (' + safePenilai + ')' : ''}`
    );

    html += `
      <div class="orb-row" role="listitem">
        <div class="orb-node orb-enter-css" style="--orb-order:${i};">
          <span class="orb-level" aria-hidden="true">${n.level}</span>
          <button type="button" class="orb${weakCls} orb-${n.kind}"
                  style="--orb-order:${i};"
                  onclick="event.stopPropagation(); showRawiDetail('${onClickArgs[0]}', '${onClickArgs[1]}', '${onClickArgs[2]}', '${onClickArgs[3]}', '${onClickArgs[4]}')"
                  aria-label="${aria}"
                  title="${aria}">
            <span class="orb-glyph" aria-hidden="true">${personGlyph(n.glyph)}</span>
          </button>
          <div class="orb-info">
            <span class="orb-name" data-arabic="${safeNameAr}" data-fallback="${safeName}">${safeName}</span>
            <span class="orb-meta">
              <span class="orb-role">${safeTabaqah}</span>
              <span class="orb-cred ${n.credClass}">${safeCred}</span>
              ${penilaiHtml}
            </span>
          </div>
        </div>
        ${!n.isLast ? '<div class="orb-edge" aria-hidden="true"><span class="orb-edge-flow"></span></div>' : ''}
      </div>`;
  });

  html += '</div>';
  return html;
}

/**
 * Legenda orb (keterangan warna/bentuk) — membantu pembacaan graph sanad.
 */
// Potong teks pada batas KATA, bukan batas huruf.
// Sebelumnya beberapa tempat memakai substring(0, N) sehingga kalimat bisa
// terputus di tengah kata ("...Barangsi..."). Elipsis hanya ditambahkan bila
// teks memang benar-benar dipotong.
function potongDiBatasKata(teks, maks) {
  const s = String(teks == null ? '' : teks).trim();
  if (s.length <= maks) return s;
  const potong = s.slice(0, maks);
  const spasi = potong.lastIndexOf(' ');
  // Kalau tidak ada spasi sama sekali (satu kata sangat panjang), pakai
  // potongan apa adanya supaya teks tidak hilang seluruhnya.
  return (spasi > maks * 0.5 ? potong.slice(0, spasi) : potong).replace(/[,;:.\s]+$/, '') + '…';
}

function buildCard(h, q = "", isDetailView = false) {
  h.terjemah = h.terjemah || '';
  h.arabic = h.arabic || '';
  
  const isUntranslated = !h.terjemah || h.terjemah.toLowerCase().includes('belum tersedia');
  const isArabicEmpty = !h.arabic || !h.arabic.trim();

  const srcBadges = (h.sources || []).slice(0, 2).map(s => `<span class="badge b-src">${escapeHtml(s)}</span>`).join('');
  const bookmarked = isBookmarked(h.id);
  const bookmarkActive = bookmarked ? 'active' : '';
  const bookmarkLabel = bookmarked ? 'Hapus dari Daftar Kajian' : 'Simpan ke Daftar Kajian';

  // Penyorot Stabilo & Guard Matan
  const highlightedArabic = isArabicEmpty
    ? `<div class="quarantine-matan-notice" style="display: flex; align-items: flex-start; gap: 8px; font-size: 13px; font-family: var(--font-sans); color: var(--studio-muted); font-style: italic; direction: ltr; text-align: left; padding: 8px 12px; background: var(--studio-deck); border: 1px dashed var(--studio-border); border-radius: var(--radius-sm);"><svg class="quarantine-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg><span>Naskah teks Arab hadis ini sedang dalam antrian verifikasi &amp; tahqīq manuskrip.</span></div>`
    : (q ? highlightArabic(h.arabic, q) : escapeHtml(terapkanHarakat(h.arabic)));
  
  let highlightedShortTerjemah = "";
  if (isUntranslated) {
    highlightedShortTerjemah = `<span style="color: var(--studio-muted); font-style: italic;">Terjemahan resmi belum tersedia dalam korpus mu‘tamad.</span>`;
  } else {
    const shortTransText = potongDiBatasKata(h.terjemah, 140);
    const formatted = q ? highlightIndonesian(shortTransText, q) : escapeHtml(shortTransText);
    highlightedShortTerjemah = parseInlineMarkdown(formatted);
  }

  // Detail dianggap lengkap HANYA bila data takhrij inti (sanad/ulama/mukhrij/hukum)
  // benar-benar ada. Data ringkas hasil pencarian hanya berisi teks terpotong (±100
  // karakter) dan 1 sumber, jadi TIDAK boleh ditandai "loaded" — kalau tidak, kartu
  // hasil pencarian tidak pernah memuat data chunk dan tab Hukum/Mukhrij/Sanad kosong.
  const hasDetails = !!(h && ((Array.isArray(h.sanad) && h.sanad.length > 0)
    || (Array.isArray(h.ulama) && h.ulama.length > 0)
    || (Array.isArray(h.mukhrij) && h.mukhrij.length > 0)
    || (h.hukum_detail && String(h.hukum_detail).trim().length > 0)));
  const detailHtml = hasDetails ? (() => { try { return buildCardDetailContent(h, q); } catch(e) { console.error('[buildCard] render error:', e); return `<div class="api-notice" style="color:#dc3545;text-align:center;padding:2rem;">Gagal render detail: ${e.message}</div>`; } })() : `
    <div class="api-notice" style="margin: 1.5rem auto; text-align: center; color: var(--studio-muted);">
      <div class="db-loading-spinner" style="margin: 0 auto 12px; border: 3px solid var(--studio-accent-subtle); border-top: 3px solid var(--studio-accent); width: 24px; height: 24px; border-radius: 50%; animation: db-spin 0.8s linear infinite;"></div>
      Memuat silsilah sanad & detail hadis...
    </div>
  `;

  // Pada tampilan detail tunggal, render kartu penuh terpadu (tanpa kartu ringkasan duplikat di atasnya)
  if (isDetailView) {
    return `
      <div class="result-card result-card-detail-view" data-id="${h.id}">
        <div class="card-detail open" style="display: block; border-top: none;" data-loaded="${hasDetails}">
          ${detailHtml}
        </div>
      </div>
    `;
  }

function getRiwayatTypeBadge(h) {
  const sanad = h && Array.isArray(h.sanad) ? h.sanad : null;
  if (!sanad || sanad.length === 0) return '';
  const n0 = sanad[0] || {};
  const ar0 = String(n0.name_ar || '');
  const tr0 = String(n0.name_translit || '').toLowerCase();
  const isAllahRoot = (ar0.includes('اللَّه') || ar0.includes('الله') || tr0.includes('allāh')) && !tr0.includes('abd') && !tr0.includes('rasūl') && !ar0.includes('عبد') && !ar0.includes('رسول');
  if (isAllahRoot) {
    return '<span class="src-badge" style="background:rgba(245,158,11,0.12);color:var(--accent-gold);border-color:rgba(245,158,11,0.3);" title="Hadis Qudsi (firman Allah yang diriwayatkan Nabi ﷺ)">Qudsī</span>';
  }
  const hasNabi = sanad.some(n => n && (n.id === 1 || String(n.name_ar || '').includes('الرسول') || String(n.name_ar || '').includes('النبي') || String(n.name_ar || '').includes('محمد صلى الله') || String(n.name_translit || '').toLowerCase().includes('rasūl')));
  if (!hasNabi) {
    return '<span class="src-badge" title="Riwayat Mawquf / Atsar (sandaran sanad berhenti pada Sahabat atau Tabi‘in)">Mawqūf / Atsar</span>';
  }
  return '';
}

  return `
    <div class="result-card" data-id="${h.id}">
      <div class="card-header" onclick="openHadithFromJelajah('${h.id}')" role="button" tabindex="0">
        <div class="card-body">
          <div class="card-meta">
            ${getBadgeWithTooltip(h.status, false)}
            ${getRiwayatTypeBadge(h)}
            ${srcBadges}
          </div>
          <div class="hadis-text arabic">${highlightedArabic}</div>
          <div class="hadis-trans">"${highlightedShortTerjemah}"</div>
        </div>
        <div class="card-actions">
          <button class="bookmark-btn ${bookmarkActive}" data-id="${h.id}" onclick="event.stopPropagation(); toggleBookmark('${h.id}', event)" title="${bookmarkLabel}" aria-label="${bookmarkLabel}">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
            </svg>
          </button>
          <button class="bookmark-btn hide-on-mobile-card" onclick="event.stopPropagation(); openHadithCardModal('${h.id}', event)" title="Bagikan Kartu Kutipan Gambar" aria-label="Bagikan Kartu Kutipan Gambar">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
              <circle cx="8.5" cy="8.5" r="1.5"></circle>
              <polyline points="21 15 16 10 5 21"></polyline>
            </svg>
          </button>
          <button class="bookmark-btn hide-on-mobile-card" onclick="event.stopPropagation(); copyHadithText('${h.id}', event)" title="Salin Matan &amp; Terjemah" aria-label="Salin Matan &amp; Terjemah">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
            </svg>
          </button>
          <span class="card-open-btn-pill" title="Buka Hadis Lengkap &amp; Silsilah Sanad">
            <span>Telaah</span>
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="9 18 15 12 9 6"/></svg>
          </span>
        </div>
      </div>
    </div>
  `;
}

function parseInlineMarkdown(s) {
  if (!s) return "";
  return s
    .replace(/\*\*(.*?)\*\*/g, '<strong class="fawaid-bold">$1</strong>')
    .replace(/(^|[^*])\*(?!\*)([^*]+?)\*/g, '$1<em>$2</em>');
}

// Sanitasi Residu Chatbot AI, Bot Headers, Model Names & Meta Leakage
function cleanFawaidText(s) {
  if (!s) return "";
  let text = String(s).trim();
  
  // 1. Bersihkan header agent AI (Al-Mutarjim, Al-Mu'addil, Al-Musnid, Al-Mukharrij, Asy-Syarih, Al-Muhaqqiq)
  text = text.replace(/^[^\w\n]*?(?:Al-Mutarjim|Al-Mu'addil|Al-Musnid|Al-Mukharrij|Asy-Syarih|Al-Muhaqqiq)[^\n]*\n*/gim, '');
  
  // 2. Bersihkan metadata teknis model bot (misal: "Model: Th/mimo-v2.5:free · 14.89s" atau "Model: ...")
  text = text.replace(/^Model:\s*[^\n]+(?:\n|$)/gim, '');
  text = text.replace(/\[(?:Model|Pekerja|Worker):?[^\]]*\]/gi, '');
  
  // 3. Bersihkan kata pembuka percakapan bot AI
  text = text.replace(/^(?:Berikut\s+(?:adalah|ini\s+adalah)|Saya\s+akan|Tentu\s*(?:saja|,\s*berikut)|Here\s+is|Sure,?\s*here)[\s\S]*?(?=(?:##|\d+[\.\)]|[\*\-•]|\n\n))/i, '').trim();
  text = text.replace(/^(?:Berikut\s+(?:adalah|ini\s+adalah)|Saya\s+akan|Tentu\s*(?:saja|,\s*berikut))[^\n:]*[:\n]/i, '').trim();

  // 4. Bersihkan emoji residual yang mungkin tersisa dari bot AI (misal 🌐, ⚖️, 🧬, 📚, 📖, 🕵️)
  text = text.replace(/\p{Extended_Pictographic}/gu, '').trim();

  // 5. Perbaiki teks terpotong historis 'tsiqah oleh pa' -> 'tsiqah oleh para ulama hadits.'
  text = text.replace(/tsiqah oleh pa(?:r|ra)?(?:\.?)$/i, 'tsiqah oleh para ulama hadits.');

  return text;
}

function countFawaidPoints(rawFawaid) {
  if (!rawFawaid) return 0;
  if (Array.isArray(rawFawaid)) {
    if (rawFawaid.length > 1) return rawFawaid.length;
    if (rawFawaid.length === 1 && typeof rawFawaid[0] === 'string') {
      const clean = cleanFawaidText(rawFawaid[0]);
      if (!clean.includes('##')) return 1;
      return countFawaidPoints(clean);
    }
    return rawFawaid.length;
  }
  const text = cleanFawaidText(rawFawaid);
  const matches = text.match(/^(?:(?:\d+[\.\)]|[\*\-•])\s+)/gm);
  if (matches && matches.length > 0) return matches.length;
  const sections = text.split(/^##\s+/m).filter(s => s.trim());
  if (sections.length > 0) return sections.length;
  return 1;
}

function formatFawaidHTML(rawFawaid, options = {}) {
  if (!rawFawaid) return '';
  let text = '';
  
  if (Array.isArray(rawFawaid)) {
    if (rawFawaid.length === 0) return '';
    const isSimplePoints = rawFawaid.every(x => {
      const s = (typeof x === 'string' ? x : (x.teks || x.text || '')).trim();
      return !s.startsWith('#');
    });
    if (isSimplePoints) {
      const list = options.preview ? rawFawaid.slice(0, 3) : rawFawaid;
      const items = list.map((pt, idx) => {
        let rawStr = typeof pt === 'string' ? pt.trim() : (pt.teks || pt.text || '');
        rawStr = rawStr.replace(/^(?:\d+[\.\)]|[\*\-•])\s+/, '');
        const no = (typeof pt === 'object' && pt && pt.no) ? pt.no : (idx + 1);
        const ptClean = parseInlineMarkdown(escapeHtml(cleanFawaidText(rawStr)));
        const refInfo = (typeof pt === 'object' && pt && pt.kitab) ? `<div style="font-size:11px; color:var(--studio-muted); margin-top:4px;">Rujukan: <em>${escapeHtml(pt.kitab)}</em>${pt.penulis ? ' &middot; ' + escapeHtml(pt.penulis) : ''}</div>` : '';
        return `<div class="fawaid-point-row"><span class="fawaid-badge">${no}</span><div class="fawaid-point-content">${ptClean}${refInfo}</div></div>`;
      }).join('');
      return `<div class="fawaid-structured-wrap"><div class="fawaid-card-section"><div class="fawaid-points-list">${items}</div></div></div>`;
    }
    text = rawFawaid.map(x => cleanFawaidText(typeof x === 'string' ? x : (x.teks || x.text || ''))).join('\n\n');
  } else {
    text = cleanFawaidText(rawFawaid);
  }

  if (text.startsWith('[') && text.endsWith(']')) {
    try {
      const parsed = JSON.parse(text);
      if (Array.isArray(parsed)) return formatFawaidHTML(parsed, options);
    } catch(e) {}
  }

  // Cek apakah teks memiliki header subbagian '#'
  const hasSections = /^#{1,4}\s+/m.test(text);

  if (!hasSections) {
    const lines = text.split(/\n+/).filter(l => l.trim());
    const hasListMarkers = lines.some(l => /^(?:\d+[\.\)]|[\*\-•])\s+/.test(l));

    if (hasListMarkers || lines.length > 1) {
      let points = [];
      let count = 0;
      for (const line of lines) {
        const cleanLine = line.replace(/^(?:\d+[\.\)]|[\*\-•])\s+/, '').replace(/^#{1,4}\s+/, '').trim();
        if (!cleanLine) continue;
        count++;
        if (options.preview && count > 3) break;
        const parsed = parseInlineMarkdown(escapeHtml(cleanLine));
        points.push(`<div class="fawaid-point-row"><span class="fawaid-badge">${count}</span><div class="fawaid-point-content">${parsed}</div></div>`);
      }
      return `<div class="fawaid-structured-wrap"><div class="fawaid-card-section"><div class="fawaid-points-list">${points.join('')}</div></div></div>`;
    }

    const paras = text.split(/\n\n+/).filter(p => p.trim());
    const parasHtml = (options.preview ? paras.slice(0, 2) : paras).map(p => `<p class="fawaid-para">${parseInlineMarkdown(escapeHtml(p.trim()))}</p>`).join('');
    return `<div class="fawaid-structured-wrap"><div class="fawaid-card-section"><div class="fawaid-body-plain">${parasHtml}</div></div></div>`;
  }

  // Pisahkan berdasarkan header Markdown '#' (## atau ###)
  const rawSections = text.split(/^#{1,4}\s+/m).filter(s => s.trim());
  const targetSections = options.preview ? rawSections.slice(0, 3) : rawSections;
  let htmlParts = [];

  for (const sec of targetSections) {
    const lines = sec.split('\n');
    let titleLine = lines[0].replace(/^#{1,4}\s+/, '').trim();
    const content = lines.slice(1).join('\n').trim();

    let iconSvg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0; color:var(--studio-accent);"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>';
    const titleLower = titleLine.toLowerCase();
    
    let isRujukanSection = titleLower.includes('rujukan') || titleLower.includes('syarah mu');
    let isAsbabSection = titleLower.includes('asbab') || titleLower.includes('sebab') || titleLower.includes('latar') || titleLower.includes('wurud');
    let isFiqhSection = titleLower.includes('fiqh') || titleLower.includes('hukum') || titleLower.includes('madzhab') || titleLower.includes('istinb');
    let isTarbiyahSection = titleLower.includes('tarbaw') || titleLower.includes('adab') || titleLower.includes('akhlak') || titleLower.includes('jiwa');

    if (isAsbabSection) {
      iconSvg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0; color:var(--studio-accent);"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>';
    } else if (isFiqhSection) {
      iconSvg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0; color:var(--studio-accent);"><path d="M12 3v18"></path><rect x="4" y="7" width="4" height="12" rx="1"></rect><rect x="16" y="7" width="4" height="12" rx="1"></rect><path d="M4 10h16"></path></svg>';
    } else if (isTarbiyahSection) {
      iconSvg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0; color:var(--studio-accent);"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>';
    }

    let headerHtml = `<div class="fawaid-sec-header" style="display:flex; align-items:center; gap:8px;">${iconSvg}<span class="fawaid-sec-title">${escapeHtml(titleLine)}</span></div>`;
    let bodyHtml = '';

    // Khusus Rujukan Syarah Mu'tamad: tampilkan sebagai kartu info rapi (bukan numbered list)
    if (isRujukanSection) {
      const rLines = content.split('\n').filter(l => l.trim());
      const rItems = rLines.map(rl => {
        const cl = rl.replace(/^[\*\-•]\s+/, '').trim();
        return `<div style="font-size:12.5px; line-height:1.6; color:var(--studio-secondary); padding:3px 0;">${parseInlineMarkdown(escapeHtml(cl))}</div>`;
      }).join('');
      bodyHtml = `<div style="background:var(--studio-surface); border:1px solid var(--studio-border); border-radius:var(--radius-md); padding:10px 14px; margin-top:6px;">${rItems}</div>`;
    } else if (isAsbabSection) {
      // Khusus Asbab al-Wurud: tampilkan paragraf naratif yang nyaman dibaca
      const paras = content.split(/\n\n+/).filter(p => p.trim());
      const parasHtml = paras.map(p => `<p class="fawaid-para" style="font-size:13px; line-height:1.65; color:var(--studio-secondary); margin:0 0 8px 0;">${parseInlineMarkdown(escapeHtml(p.trim()))}</p>`).join('');
      bodyHtml = `<div style="background:var(--studio-surface); border:1px solid var(--studio-border); border-radius:var(--radius-md); padding:12px 14px; margin-top:6px;">${parasHtml}</div>`;
    } else {
      // Fiqh & Tarbiyah: parse bullet points (- **) dengan nomor urut rapi
      let bulletItems = [];
      const rawBullets = content.split(/\n(?=[\*\-•]\s+)/).filter(b => b.trim());
      
      if (rawBullets.length > 0 && rawBullets.some(b => /^[\*\-•]\s+/.test(b.trim()))) {
        let count = 0;
        for (const b of rawBullets) {
          const cleanB = b.replace(/^[\*\-•]\s+/, '').trim();
          if (!cleanB) continue;
          count++;
          if (options.preview && count > 2) break;
          const parsed = parseInlineMarkdown(escapeHtml(cleanB));
          bulletItems.push(`<div class="fawaid-point-row"><span class="fawaid-badge">${count}</span><div class="fawaid-point-content" style="line-height:1.6; font-size:13px;">${parsed}</div></div>`);
        }
        bodyHtml = `<div class="fawaid-points-list" style="margin-top:8px;">${bulletItems.join('')}</div>`;
      } else if (content) {
        const paras = content.split(/\n\n+/).filter(p => p.trim());
        const parasHtml = (options.preview ? paras.slice(0, 1) : paras).map(p => `<p class="fawaid-para">${parseInlineMarkdown(escapeHtml(p.trim()))}</p>`).join('');
        bodyHtml = `<div class="fawaid-body-plain">${parasHtml}</div>`;
      }
    }

    htmlParts.push(`<div class="fawaid-card-section" style="margin-bottom:16px;">${headerHtml}${bodyHtml}</div>`);
  }

  return `<div class="fawaid-structured-wrap">${htmlParts.join('')}</div>`;
}

// ==========================================================================
// RINGKASAN ALUR SANAD 1-BARIS (HUMAN-READABLE TRANSMISSION BREADCRUMB)
// ==========================================================================
function buildSanadBreadcrumb() {
  return '';
}

function buildCardDetailContent(h, q = "") {
  h.terjemah = h.terjemah || '';
  h.arabic = h.arabic || '';
  h.sources = Array.isArray(h.sources) ? h.sources.filter(Boolean) : [];
  h.ulama = Array.isArray(h.ulama) ? h.ulama.filter(Boolean) : [];
  h.sanad = Array.isArray(h.sanad) ? h.sanad.filter(Boolean) : [];
  // Dataset ringkas hanya memiliki `sources`; ubah setiap sumber menjadi
  // entri katalog agar tab Mukhrij selalu terisi.
  const sourceEntries = h.sources.map((source) => {
    if (source && typeof source === 'object') return source;
    const text = String(source || '').trim();
    const match = text.match(/^(.*?)\s+No\.?\s*(\d+)$/i);
    const name = (match ? match[1] : text).trim();
    return { n_translit: name, n_ar: '', b_translit: '', b_ar: '', no: match ? match[2] : '-', url: 'https://dorar.net' };
  });
  // Gabungkan katalog mukhrij lengkap dengan sumber ringkas, lalu buang duplikat
  // berdasarkan pasangan kitab+nomor (bukan JSON utuh) supaya sumber yang sama
  // tidak tampil dua kali (satu dengan nama bab, satu lagi bab-nya kosong).
  const mukhrijKey = (m) => {
    const book = classifyMukhrijBook(m.n_translit) || normalizeIndonesian(m.n_translit || m.n_ar || '');
    const no = String(m.no ?? '').trim();
    return no ? (book + '_' + no) : '';
  };
  const seenMukhrij = new Set();
  h.mukhrij = (Array.isArray(h.mukhrij) ? h.mukhrij.filter(Boolean) : []).concat(sourceEntries)
    .filter((entry) => {
      const key = mukhrijKey(entry);
      // Entri tanpa nomor yang jelas tidak dianggap duplikat (biar tetap tampil)
      if (!key) return true;
      if (seenMukhrij.has(key)) return false;
      seenMukhrij.add(key);
      return true;
    });
  // Integritas Naskah Turats (Epik 1.1 & 1.5): Hindari injeksi terjemahan AI sintetis
  const isUntranslated = !h.terjemah || h.terjemah.toLowerCase().includes('belum tersedia');
  const isMatanEmpty = !h.arabic || !h.arabic.trim();

  const bookmarked = isBookmarked(h.id);
  
  // Penyorot Stabilo & Parsing Markdown
  const highlightedArabic = q ? highlightArabic(h.arabic, q) : escapeHtml(terapkanHarakat(h.arabic));
  const rawTerjemah = q ? highlightIndonesian(h.terjemah, q) : escapeHtml(h.terjemah);
  const highlightedTerjemah = parseInlineMarkdown(rawTerjemah);

  // Notes HTML (Only if bookmarked)
  let notesHtml = "";
  if (bookmarked) {
    const currentNote = getNote(h.id);
    notesHtml = `
      <div class="notes-section" style="margin-top: 2rem; padding-top: 1.5rem; border-top: 1px dashed var(--studio-border);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div class="trans-label" style="margin-bottom: 0; color: var(--studio-accent); font-weight: 700;">Catatan Kajian Pribadi</div>
          <span id="save-status-${h.id}" style="font-size: 11px; color: var(--studio-muted); opacity: 0; transition: opacity 0.3s ease; font-weight: 600;"></span>
        </div>
        <textarea class="notes-textarea" placeholder="Tulis refleksi, catatan pelajaran, atau target hafalan untuk hadis ini..." oninput="saveNote('${h.id}', this.value)">${escapeHtml(currentNote)}</textarea>
      </div>
    `;
  }

  // PENILAIAN (GRADING) — setiap baris membawa penilai, grade, dan SUMBER-nya.
  const etaG = (h._eta && Array.isArray(h._eta.g) && h._eta.g.length) ? h._eta.g : (h.ulama || []).map(u => ({
    penilai: u.n, grade: u.s || '', grade_teks: u.v || '', kutipan: '',
    kitab: '', sumber: 'Kutub at-Turāts wa al-Muḥadditsīn', status: 'terverifikasi'
  }));
  const gradeChip = (g) => `<span class="badge ${getBadgeClass(g)}" style="font-size:11px; padding:2px 8px; white-space:nowrap;">${escapeHtml(getBadgeTranslitLabel(g, true))}</span>`;
  const GRADE_ORDER = { sahih: 0, hasan_sahih: 1, hasan: 2, dhaif: 3, maudhu: 4, lainnya: 5 };
  const graded = etaG.slice().sort((a, b) =>
    (a.status === b.status ? ((GRADE_ORDER[a.grade] ?? 9) - (GRADE_ORDER[b.grade] ?? 9)) : (a.status === 'terverifikasi' ? -1 : 1)));
  const renderScholarRow = (e) => {
    const verif = e.status === 'terverifikasi';
    const mark = verif
      ? '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" style="color:var(--grade-shahih-text); flex:none;"><polyline points="20 6 9 17 4 12"/></svg>'
      : '<span style="width:8px; height:8px; border:1px solid var(--studio-muted); border-radius:var(--radius-full); flex:none; display:inline-block;"></span>';
    const scholarNameFormatted = formatAcademicScholarName(e.penilai);
    return `
      <div class="grading-row">
        ${mark}
        <div style="flex:1; min-width:0;">
          <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap; justify-content:space-between;">
            <span style="font-weight:700; font-size:13px; color:var(--studio-primary);">${scholarNameFormatted}</span>
            ${gradeChip(e.grade)}
          </div>
          ${e.grade_teks ? `<div style="font-size:12px; color:var(--studio-muted); margin-top:4px; line-height:1.6;">"${escapeHtml(e.grade_teks)}"</div>` : ''}
          ${e.kutipan ? `<div style="font-size:12px; color:var(--studio-muted); margin-top:4px; line-height:1.6;">${escapeHtml(e.kutipan)}</div>` : ''}
          <div style="font-size:11px; color:var(--studio-muted); margin-top:4px; line-height:1.5;">
            Sumber: ${escapeHtml((e.sumber && !e.sumber.includes('dataset lama')) ? String(e.sumber).replace(/—/g, '·') : 'Rujukan Turāts & Tahqīq Mu‘tamad')}${e.kitab ? ' · ' + escapeHtml(e.kitab) : ''}
          </div>
        </div>
      </div>`;
  };

  let gradingRowsHtml = "";
  if (graded.length <= 4) {
    gradingRowsHtml = graded.map(renderScholarRow).join('');
  } else {
    const topRows = graded.slice(0, 4).map(renderScholarRow).join('');
    const moreRows = graded.slice(4).map(renderScholarRow).join('');
    const extraCount = graded.length - 4;
    gradingRowsHtml = `
      ${topRows}
      <div class="nuqqad-more-rows" id="nuqqad-more-${h.id}" style="display: none;">
        ${moreRows}
      </div>
      <div style="padding: 8px 12px; text-align: center; background: var(--studio-surface); border-top: 1px solid var(--studio-border);">
        <button class="nuqqad-expand-btn" data-expand-text="Tampilkan ${extraCount} Penilai Lainnya ↓" onclick="toggleNuqqadRows('${h.id}', this)" style="background: transparent; border: 1px solid var(--studio-border); border-radius: var(--radius-sm); padding: 6px 14px; font-size: 12px; font-weight: 600; color: var(--studio-accent); cursor: pointer;">
          Tampilkan ${extraCount} Penilai Lainnya ↓
        </button>
      </div>
    `;
  }
  
  // BOOK COMPILERS / MUKHRIJ — dirender via buildMukhrijListHtml(h) (dgn verifikasi sunnah.com)

  // ============ JALUR PERCABANGAN + TITIK TEMU (Isnād Bundle) ============
  // Prioritas 1: Silsilah multi-jalur asli naskah turats Harf (jika tersedia)
  // Prioritas 2: Pasangan riwayat paralel teks dari korpus Saung Hadis
  let branchChains = [];
  let isHarfTasyjir = false;
  let mainChainForTree = h.sanad;

  try {
    if (h.silsilahHarf && h.silsilahHarf.length >= 1) {
      isHarfTasyjir = true;
      const nodeToRawi = node => {
        const hid = node[0];
        const rObj = {
          name_translit: cleanRawiName(node[2], node[1]),
          name_ar: node[1],
          role: node[3] || 'Perawi',
          status: node[3] === 'صحابي' ? 'sahabat' : '',
          harf_id: hid
        };
        if (rObj.status === 'sahabat') {
          rObj.penilai = "Ijmā‘ Ahlus Sunnah (‘Udūl)";
          rObj.status_turats = "Ṣaḥābī · ‘Udūl (ص)";
        } else if (hid) {
          const b = hid % 10;
          const chunk = JARH_CHUNKS[b] || {};
          const item = chunk[String(hid)] || chunk[`harf_${hid}`];
          if (item) {
            const hjr = (item.hajar || '').trim();
            const zhb = (item.zahabi || '').trim();
            const jList = Array.isArray(item.jarh) ? item.jarh : [];
            if (hjr && zhb) {
              rObj.penilai = "Ibn Ḥajar & adz-Dzahabī";
              rObj.status_turats = extractCleanGrade(hjr, zhb);
            } else if (hjr) {
              rObj.penilai = "Ibn Ḥajar (Taqrīb)";
              rObj.status_turats = extractCleanGrade(hjr, '');
            } else if (zhb) {
              rObj.penilai = "adz-Dzahabī (al-Kāsyif)";
              rObj.status_turats = extractCleanGrade('', zhb);
            } else if (jList.length > 0) {
              rObj.penilai = formatAcademicScholarName(jList[0].p || 'Ulama Naqd');
              rObj.status_turats = "Muwats-tsaq (ث)";
            }
          }
        }
        return rObj;
      };

      const orientHarfChain = (arr) => {
        if (!Array.isArray(arr) || arr.length < 2) return arr;
        const sahIdx = arr.findIndex(r => r && (r.status === 'sahabat' || r.role === 'صحابي'));
        const imamAtStart = Boolean(deteksiImamTasyjir(arr[0]));
        if (imamAtStart || (sahIdx > 0 && sahIdx >= Math.floor(arr.length / 2))) {
          arr.reverse();
        }
        return arr;
      };

      const mChain = orientHarfChain(h.silsilahHarf[0].map(nodeToRawi));
      if (!mChain.some(r => /ras[uū]l|nab[iī]|النبي|الرسول/i.test((r.name_translit || '') + ' ' + (r.name_ar || '')))) {
        mChain.unshift({
          name_translit: 'al-Rasūl Muḥammad ﷺ',
          name_ar: 'الرسول محمد ﷺ',
          role: 'Nabi',
          status: "ma'sum",
          penilai: "Kalamullāh & Wahyu",
          status_turats: "Ma‘ṣūm (م)",
          harf_id: 0
        });
      }
      mainChainForTree = mChain;

      for (let i = 1; i < Math.min(6, h.silsilahHarf.length); i++) {
        const bChain = orientHarfChain(h.silsilahHarf[i].map(nodeToRawi));
        if (!bChain.some(r => /ras[uū]l|nab[iī]|النبي|الرسول/i.test((r.name_translit || '') + ' ' + (r.name_ar || '')))) {
          bChain.unshift({
            name_translit: 'al-Rasūl Muḥammad ﷺ',
            name_ar: 'الرسول محمد ﷺ',
            role: 'Nabi',
            status: "ma'sum",
            penilai: "Kalamullāh & Wahyu",
            status_turats: "Ma‘ṣūm (م)",
            harf_id: 0
          });
        }
        branchChains.push({
          chain: bChain,
          label: `Jalur Turats ${i + 1}`,
          mode: 'turats',
          sim: 1.0
        });
      }

      if (branchChains.length === 0) {
        const parallels = findParallelRiwayat(h);
        const myBookKey = getPrimaryBookKey(h);
        for (const p of parallels) {
          if (p && p.hadith && Array.isArray(p.hadith.sanad) && p.hadith.sanad.length >= 2) {
            const otherBookKey = getPrimaryBookKey(p.hadith);
            const isSameBook = Boolean(myBookKey && otherBookKey && myBookKey === otherBookKey);
            const src = p.source;
            const label = src ? `${getIndoBookName(src.n_translit, src.n_ar)} No. ${src.no}` : `Hadis #${p.hadith.id}`;
            branchChains.push({
              chain: p.hadith.sanad,
              label,
              mode: p.chain || (isSameBook ? 'sesumber' : 'syahid'),
              sim: p.sim
            });
            if (branchChains.length >= 10) break;
          }
        }
      }
    } else {
      const parallels = findParallelRiwayat(h);
      const myBookKey = getPrimaryBookKey(h);
      for (const p of parallels) {
        if (p && p.hadith && Array.isArray(p.hadith.sanad) && p.hadith.sanad.length >= 2) {
          const otherBookKey = getPrimaryBookKey(p.hadith);
          const isSameBook = Boolean(myBookKey && otherBookKey && myBookKey === otherBookKey);
          const src = p.source;
          const label = src ? `${getIndoBookName(src.n_translit, src.n_ar)} No. ${src.no}` : `Hadis #${p.hadith.id}`;
          branchChains.push({
            chain: p.hadith.sanad,
            label,
            mode: p.chain || (isSameBook ? 'sesumber' : 'syahid'),
            sim: p.sim
          });
          if (branchChains.length >= 10) break;
        }
      }
    }
  } catch(_) {}

  // ============ TASYJĪR AL-ṬURUQ — pohon jalur ============
  let blokTasyjir = "";
  try {
    if ((mainChainForTree && mainChainForTree.length > 0) || branchChains.length) {
      const daftarMukhrij = (Array.isArray(h.mukhrij) ? h.mukhrij : []).map(m => {
        const bk = classifyMukhrijBook(m.n_translit);
        const reg = bk && TRANSLIT_REGISTRY.books[bk];
        return {
          nama: reg ? reg.imam : (m.n_translit || ''),
          nama_ar: reg ? (reg.author_ar || reg.ar || '') : (m.n_ar || ''),
          kitab: reg ? reg.translit : (m.n_translit || ''),
          no: m.no || ''
        };
      });
      const pohon = bangunPohonTasyjir(mainChainForTree, branchChains, daftarMukhrij);
      if (pohon && pohon.jumlahJalur <= 1) {
        const hasPendingParallels = !h._parallelHydrated && (typeof findParallelRiwayat === 'function' && findParallelRiwayat(h).length > 0);
        blokTasyjir = `
          <div class="tasyjir-blok tasyjir-blok-single">
            <div class="tasyjir-single-notice">
              <div class="tasyjir-single-text">
                <strong>${hasPendingParallels ? 'Memeriksa Jalur Paralel Lintas Kitab…' : 'Belum Ada Percabangan Jalur di Korpus'}</strong>
                <span>${hasPendingParallels ? 'Sedang memuat silsilah perawi dari jalur paralel terkait di Kutubut Tis‘ah.' : 'Hadis ini hanya memiliki 1 jalur sanad yang terindeks saat ini, sehingga diagram percabangan (Tasyjīr) tidak digambar ulang.'}</span>
              </div>
              <button type="button" class="tasyjir-single-btn" onclick="bukaTabSanad(this)">Lihat Silsilah Sanad →</button>
            </div>
          </div>`;
      } else {
        const svgPohon = pohon ? gambarPohonTasyjir(pohon) : '';
        if (svgPohon) {
          const subJudul = isHarfTasyjir
            ? `Pohon Percabangan Sanad · ${pohon.jumlahJalur} jalur periwayatan · Titik temu poros sanad (kandidat madār)`
            : `Tasyjīr al-Ṭuruq · ${pohon.jumlahJalur} jalur lintas kitab & paralel (Mutāba‘ah / Syāhid)`;
        blokTasyjir = `
          <div class="tasyjir-blok">
            <div class="tasyjir-judul">
              Pohon Silsilah Jalur Riwayat (Tasyjīr al-Ṭuruq)
              <span class="tasyjir-sub">${subJudul}</span>
            </div>
            ${svgPohon}
            <div class="tasyjir-legenda">
              <span class="tasyjir-legenda-item"><span class="tasyjir-dot tasyjir-dot-utama"></span>Titik Temu (Madār al-Isnād)</span>
              <span class="tasyjir-legenda-item"><span class="tasyjir-dot tasyjir-dot-cabang"></span>Jalur Cabang (Ṭuruq)</span>
              <span class="tasyjir-legenda-item"><span class="tasyjir-dot tasyjir-dot-biasa"></span>Jalur Tunggal (Ittiṣāl)</span>
            </div>
          </div>`;
        }
      }
    }
  } catch (e) {
    console.warn('Gagal menggambar pohon tasyjir:', e);
  }

  // ============ RIWAYAT PARALEL / TAKHRIJ SILANG ============
  // Sumber utama: data etalase (buku besar) — hanya pasangan layak tampil
  // (sesumber kitab+nomor, atau kemiripan matan >= 40%) + takhrij resmi Dorar.
  let parallelRiwayatHtml = "";
  try {
    const etaT = (h._eta && Array.isArray(h._eta.t)) ? h._eta.t : [];
    const etaD = (h._eta && Array.isArray(h._eta.d)) ? h._eta.d : [];
    const utamaRawiNorm = normalizeRawiAwal(h.rawi_awal || (h.sanad && h.sanad[1] ? h.sanad[1].name_translit : ''));
    const parallel = etaT.length ? etaT.map(t => {
      const ph = findHadith(t.id);
      if (!ph) return null;
      const otherRawi = normalizeRawiAwal(ph.rawi_awal || (ph.sanad && ph.sanad[1] ? ph.sanad[1].name_translit : ''));
      const isMutabaah = !!(utamaRawiNorm && otherRawi && rawiSamePerson(utamaRawiNorm, otherRawi));
      let chType = t.tipe === 'sesumber' ? 'sesumber' : (isMutabaah ? 'mutabaah' : 'syahid');
      let mutabaahKind = '';
      if (chType === 'mutabaah' && Array.isArray(h.sanad) && Array.isArray(ph.sanad) && h.sanad.length > 2 && ph.sanad.length > 2) {
        const gA = normalizeRawiAwal(h.sanad[h.sanad.length - 1]?.name_translit || '');
        const gB = normalizeRawiAwal(ph.sanad[ph.sanad.length - 1]?.name_translit || '');
        const tA = normalizeRawiAwal(h.sanad[2]?.name_translit || '');
        const tB = normalizeRawiAwal(ph.sanad[2]?.name_translit || '');
        mutabaahKind = ((gA && gB && rawiSamePerson(gA, gB)) || (tA && tB && rawiSamePerson(tA, tB))) ? 'tammah' : 'qashirah';
      }
      return { ph, tipe: t.tipe, chain: chType, mutabaahKind, skor: t.skor, status: t.status, kitab: t.kitab || '', no: t.no || '' };
    }).filter(Boolean) : findParallelRiwayat(h).map(p => {
      const ph = p.hadith;
      const ch = p.chain || (p.mode === 'source-sama' ? 'sesumber' : 'mutabaah');
      let mutabaahKind = '';
      if (ch === 'mutabaah' && Array.isArray(h.sanad) && Array.isArray(ph.sanad) && h.sanad.length > 2 && ph.sanad.length > 2) {
        const gA = normalizeRawiAwal(h.sanad[h.sanad.length - 1]?.name_translit || '');
        const gB = normalizeRawiAwal(ph.sanad[ph.sanad.length - 1]?.name_translit || '');
        const tA = normalizeRawiAwal(h.sanad[2]?.name_translit || '');
        const tB = normalizeRawiAwal(ph.sanad[2]?.name_translit || '');
        mutabaahKind = ((gA && gB && rawiSamePerson(gA, gB)) || (tA && tB && rawiSamePerson(tA, tB))) ? 'tammah' : 'qashirah';
      }
      return {
        ph, tipe: p.mode === 'source-sama' ? 'sesumber' : 'mirip_teks',
        chain: ch, mutabaahKind,
        skor: p.sim || 1, status: p.mode === 'source-sama' ? 'terverifikasi' : 'perlu_verifikasi'
      };
    });

    // 1. TAKHRIJ ILMIAH & MU'TAMAD (Rujukan Ulama & Kitab Turats)
    let takhrijIlmiahCardsHtml = "";
    if (etaD.length > 0) {
      takhrijIlmiahCardsHtml = etaD.map(d => {
        const gradeTxt = d.grade ? String(d.grade).replace(/^\[|\]$/g, '') : '';
        const nilaiUrl = nilaiKelayakanUrlSumber(d.url);
        const rujukanHtml = nilaiUrl.layak
          ? ` · <a href="${escapeHtml(d.url)}" target="_blank" rel="noopener" style="color:var(--studio-accent); text-decoration:underline;">lihat rujukan</a>`
          : '';
        return `
          <div class="takhrij-row takhrij-dorar takhrij-ilmiah-card">
            <div class="takhrij-card-head">
              <div class="takhrij-book-title-wrap">
                <span class="badge badge-takhrij-tag">Takhrīj Ilmiah</span>
                <strong class="takhrij-book-title">${escapeHtml(d.kitab || 'Kitab')}${d.nomor ? ' · No. ' + escapeHtml(d.nomor) : ''}</strong>
              </div>
              ${gradeTxt ? `<span class="badge ${getBadgeClass(gradeTxt)} takhrij-grade-badge">${escapeHtml(gradeTxt)}</span>` : ''}
            </div>
            ${d.muhaddith ? `<div class="takhrij-muhaddith">Penilai Mu‘tamad: <strong>${formatAcademicScholarName(d.muhaddith)}</strong></div>` : ''}
            ${d.kutipan ? `<div class="takhrij-kutipan">&ldquo;${escapeHtml(d.kutipan)}&rdquo;</div>` : ''}
            <div class="takhrij-footer">
              <span>Rujukan: <strong>dorar.net (Mausū‘at al-Aḥādīts)</strong>${rujukanHtml}</span>
              <span class="takhrij-verif-tag">Turāts Verifikasi</span>
            </div>
          </div>`;
      }).join('');
    } else {
      takhrijIlmiahCardsHtml = `
        <div class="takhrij-row takhrij-ilmiah-empty" style="border: 1px dashed var(--studio-border); border-radius: var(--radius-md); padding: 14px 16px; background: var(--studio-deck); font-size: 12.5px; color: var(--studio-muted); line-height: 1.6;">
          Rujukan takhrij eksternal khusus untuk nomor hadis ini belum tercatat pada korpus etalase. Rujuk kitab-kitab induk mukhrij pada <strong>Blok A (Sumber Asli Kitab)</strong> di atas atau kitab-kitab takhrij mu‘tamad (mis. <em>at-Talkhīṣ al-Ḥabīr</em>, <em>Naṣb ar-Rāyah</em>).
        </div>`;
    }

    // 2. TAKHRIJ SILANG / RIWAYAT PARALEL
    let takhrijHitungCardsHtml = "";
    if (parallel.length > 0) {
      takhrijHitungCardsHtml = parallel.map(p => {
        const ph = p.ph;
        const firstM = (ph.mukhrij && ph.mukhrij[0]) ? normalizeMukhrijSource(ph.mukhrij[0]) : null;
        const otherBook = firstM ? getIndoBookName(firstM.n_translit, firstM.n_ar)
          : (p.kitab ? getIndoBookName(p.kitab, '')
            : (ph.sources && ph.sources[0] ? String(ph.sources[0]).replace(/\s*No\..*$/, '') : 'Hadis'));
        const noLabel = firstM && firstM.no ? ` No. ${firstM.no}` : (p.no ? ` No. ${p.no}` : '');
        const snippet = potongDiBatasKata(ph.terjemah || "", 90);
        const simPct = Math.round((p.skor || 1) * 100);
        
        const chainKey = p.chain || (p.tipe === 'sesumber' ? 'sesumber' : 'syahid');
        const phRawi = ph.rawi_awal || (ph.sanad && ph.sanad[1] ? cleanRawiName(ph.sanad[1].name_translit, ph.sanad[1].name_ar) : '');
        const mutLabel = p.mutabaahKind === 'tammah'
          ? 'Mutāba‘ah Tāmmah'
          : (p.mutabaahKind === 'qashirah' ? 'Mutāba‘ah Qāṣirah' : 'Mutāba‘ah');
        const chainBadge = chainKey === 'sesumber'
          ? 'Sesumber Kitab'
          : (chainKey === 'mutabaah' ? mutLabel : 'Syāhid');
        const modeLabel = chainKey === 'sesumber'
          ? 'Sesumber Kitab'
          : `${chainBadge} · ${simPct}%`;

        const relSubtext = chainKey === 'sesumber'
          ? `Tercatat pada kitab induk yang sama`
          : (chainKey === 'mutabaah'
              ? (p.mutabaahKind === 'tammah'
                  ? `Penguat jalur langsung (Tāmmah) dari Sahabat yang sama${phRawi ? ' (' + escapeHtml(phRawi) + ')' : ''}`
                  : (p.mutabaahKind === 'qashirah'
                      ? `Penguat jalur tingkat atas (Qāṣirah) dari Sahabat yang sama${phRawi ? ' (' + escapeHtml(phRawi) + ')' : ''}`
                      : `Penguat jalur dari Sahabat yang sama${phRawi ? ' (' + escapeHtml(phRawi) + ')' : ''}`))
              : `Penguat makna dari Sahabat lain${phRawi ? ' (' + escapeHtml(phRawi) + ')' : ''}`);
        const arWords = (ph.arabic || "").trim().split(/\s+/).filter(Boolean);
        const arPreview = arWords.length > 12 ? arWords.slice(0, 12).join(" ") + " …" : (ph.arabic || "");

        return `
          <div class="mukhrij-item clickable-mukhrij takhrij-row takhrij-hitung-card" data-chain="${chainKey}" onclick="event.stopPropagation(); openHadithFromJelajah('${ph.id}', false)">
            <div class="takhrij-hitung-head">
              <strong class="takhrij-book-title">${otherBook}${noLabel}</strong>
              <div class="takhrij-action-controls-wrap">
                <span class="badge badge-kemiripan" style="font-size:10.5px; font-weight:600;">
                  ${modeLabel}
                </span>
                <button type="button" class="btn-takhrij-banding" onclick="event.stopPropagation(); openParallelCompare('${h.id}', '${ph.id}')" title="Bandingkan redaksi matan berdampingan">Bandingkan</button>
                <span class="takhrij-link-detail">Lihat &rarr;</span>
              </div>
            </div>
            <div class="takhrij-subtext">${relSubtext}</div>
            ${arPreview ? `<div class="arabic takhrij-matan-ar">${escapeHtml(arPreview)}</div>` : ''}
            <div class="takhrij-snippet">${snippet}</div>
          </div>`;
      }).join('');
    } else {
      takhrijHitungCardsHtml = `
        <div class="takhrij-row" style="border: 1px dashed var(--studio-border); border-radius: var(--radius-md); padding: 14px 16px; background: var(--studio-deck); font-size: 12.5px; color: var(--studio-muted);">
          Tidak ditemukan riwayat pembanding lain dengan kemiripan matan &ge; 40% di korpus Saung Hadis.
        </div>`;
    }

    const seksiIlmiahHtml = etaD.length > 0 ? `
        <!-- SEKSI 1: TAKHRIJ ILMIAH & MU'TAMAD -->
        <div class="takhrij-seksi-ilmiah" style="margin-top: 14px;">
          <div class="takhrij-sub-header" style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; flex-wrap:wrap; gap:8px;">
            <span style="font-size:13px; font-weight:700; color:var(--studio-primary); display:flex; align-items:center; gap:6px;">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--studio-accent);"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
              Takhrīj Rujukan Ulama Mu‘tamad
            </span>
            <span class="badge" style="background:var(--studio-accent-subtle); color:var(--studio-accent); font-size:10px; font-weight:700; padding:2px 8px;">
              ${etaD.length} Rujukan Ulama
            </span>
          </div>
          <div style="font-size:11.5px; color:var(--studio-muted); margin-bottom:10px; line-height:1.5;">
            Rujukan takhrij para ulama hadis dan kitab-kitab turats mu‘tamad dengan penilai asli.
          </div>
          <div style="display:flex; flex-direction:column; gap:10px;">
            ${takhrijIlmiahCardsHtml}
          </div>
        </div>` : '';

    const cntMutabaah = parallel.filter(p => (p.chain || (p.tipe === 'sesumber' ? 'sesumber' : 'syahid')) === 'mutabaah').length;
    const cntSyahid = parallel.filter(p => (p.chain || (p.tipe === 'sesumber' ? 'sesumber' : 'syahid')) === 'syahid').length;
    const cntSesumber = parallel.filter(p => (p.chain || (p.tipe === 'sesumber' ? 'sesumber' : 'syahid')) === 'sesumber').length;
    const activeTypesCount = (cntMutabaah > 0 ? 1 : 0) + (cntSyahid > 0 ? 1 : 0) + (cntSesumber > 0 ? 1 : 0);
    const takhrijFilterBar = activeTypesCount > 1 ? `
      <div class="takhrij-filter-row" role="group" aria-label="Filter jenis riwayat paralel">
        <button type="button" class="takhrij-filter-chip active" onclick="filterTakhrijCards(this, 'all')">Semua (${parallel.length})</button>
        ${cntMutabaah > 0 ? `<button type="button" class="takhrij-filter-chip" onclick="filterTakhrijCards(this, 'mutabaah')">Mutāba‘ah (${cntMutabaah})</button>` : ''}
        ${cntSyahid > 0 ? `<button type="button" class="takhrij-filter-chip" onclick="filterTakhrijCards(this, 'syahid')">Syāhid (${cntSyahid})</button>` : ''}
        ${cntSesumber > 0 ? `<button type="button" class="takhrij-filter-chip" onclick="filterTakhrijCards(this, 'sesumber')">Sesumber (${cntSesumber})</button>` : ''}
      </div>` : '';

    parallelRiwayatHtml = `
      <div class="takhrij-blok">
        ${blokTasyjir}
        ${seksiIlmiahHtml}

        <!-- SEKSI 2: RIWAYAT PARALEL & TAKHRIJ SILANG -->
        <div class="takhrij-seksi-hitung" style="margin-top: ${etaD.length > 0 ? '24px' : '14px'}; ${etaD.length > 0 ? 'padding-top: 16px; border-top: 1px solid var(--studio-border);' : ''}">
          <div class="takhrij-sub-header" style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; flex-wrap:wrap; gap:8px;">
            <span style="font-size:13px; font-weight:700; color:var(--studio-primary); display:flex; align-items:center; gap:6px;">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--studio-accent);"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
              Riwayat Paralel &amp; Takhrīj Silang
            </span>
            <span class="badge" style="background:var(--studio-accent-subtle); color:var(--studio-accent); font-size:10px; font-weight:700; padding:2px 8px;">
              ${parallel.length} Riwayat Terhubung
            </span>
          </div>
          <div style="font-size:11.5px; color:var(--studio-muted); margin-bottom:10px; line-height:1.5;">
            Riwayat pembanding dengan redaksi matan semakna (Mutāba‘ah / Syāhid) atau pada kitab induk terkait.
          </div>
          ${takhrijFilterBar}
          <div class="takhrij-cards-stack" style="display:flex; flex-direction:column; gap:10px;">
            ${takhrijHitungCardsHtml}
          </div>
        </div>
      </div>
    `;
  } catch (e) {
    console.warn("Gagal menyusun takhrij:", e);
    parallelRiwayatHtml = "";
  }

  const sanadAnalysis = analyzeSanadWeakestLink(mainChainForTree, h.status);
  const rawiAwalText = h.rawi_awal || (mainChainForTree.length > 1 ? mainChainForTree[1].name_translit : 'Sahabat Nabi ﷺ');
  const mushannifText = mainChainForTree.length > 0 ? mainChainForTree[mainChainForTree.length - 1].name_translit : (h.rawi || '-');

  let statusSanadBadge = "";
  if (sanadAnalysis.isAllTsiqah) {
    statusSanadBadge = `<span class="spec-val status-ittisal" title="Analisis sistem: indikasi keterhubungan rantai &amp; kredibilitas perawi berdasarkan data korpus. Penilaian derajat resmi tetap merujuk pada tahqīq ulama yang tercatat sumbernya."><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="display:inline-block; vertical-align:middle; margin-inline-end:3px;"><polyline points="20 6 9 17 4 12"></polyline></svg>Analisis Sistem: Indikasi Ittiṣāl</span>`;
  } else if (sanadAnalysis.weakestNode) {
    const wName = sanadAnalysis.weakestNode.name_translit || 'Perawi';
    statusSanadBadge = `<span class="spec-val status-weakest" title="Titik kritis: terdapat perawi yang diperbincangkan dalam rantai periwayatan"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="display:inline-block; vertical-align:middle; margin-inline-end:3px;"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>Titik Kritis: ${escapeHtml(wName)}</span>`;
  } else {
    statusSanadBadge = `<span class="spec-val status-ittisal" title="Analisis sistem: rantai sanad tercatat tersambung pada data korpus.">Analisis Sistem: Terindikasi Bersambung</span>`;
  }

  // State jujur untuk hadis yang memang tidak punya data sanad
  const hasSanadData = Array.isArray(mainChainForTree) && mainChainForTree.length > 0;
  let sanadTreeHtml;
  if (!hasSanadData) {
    sanadTreeHtml = `
      <div class="sanad-container">
        <div class="sanad-kosong" role="status" style="border: 1px dashed var(--studio-border); border-radius: var(--radius-lg); padding: 24px 20px; text-align: center; background: var(--studio-deck);">
          <div style="display: flex; justify-content: center; margin-bottom: 10px; color: var(--studio-accent);">
            <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="6" y1="3" x2="6" y2="15"></line><circle cx="18" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M18 9a9 9 0 0 1-9 9"></path></svg>
          </div>
          <div style="font-size: 14px; font-weight: 700; color: var(--studio-primary); margin-bottom: 6px;">Sanad Belum Tersedia di Korpus</div>
          <p style="font-size: 12.5px; color: var(--studio-muted); line-height: 1.65; margin: 0 auto; max-width: 520px;">
            Hadis ini belum memiliki data rantai periwayatan (sanad) pada korpus Saung Hadis.
            Hal ini <strong>bukan berarti sanadnya tidak ada</strong> &mdash; hanya belum terpetakan
            pada dataset kami. Silakan rujuk kitab induk yang tercantum pada tab
            <strong>Takhrij &amp; Tasyjir</strong> untuk menelusuri jalur aslinya.
          </p>
        </div>
    `;
  } else {
    sanadTreeHtml = `
      <div class="sanad-container">
        ${buildSanadOrbChain(mainChainForTree, sanadAnalysis.weakestIndex, "main")}
        <div class="sanad-catatan-jujur">
          Ini adalah <strong>jalur sanad yang tersedia di korpus Saung Hadis</strong>.
          Setiap perawi dilengkapi penisbatan penilaian mu‘tamad (Ibn Ḥajar, adz-Dzahabī, dll.) dari kitab-kitab Rijāl Turāts.
        </div>
    `;
  }

  if (branchChains.length > 0) {
    // Jalur percabangan digambar di tab Takhrij & Tasyjir.
    // Banner ini menghubungkan tab Sanad ke pohon tasyjir lengkap dengan visual terpadu.
    sanadTreeHtml += `
      <div class="sanad-jalur-penunjuk sanad-jalur-penunjuk-v2" onclick="event.stopPropagation(); bukaTabTakhrij(this);" role="button" tabindex="0" title="Buka pohon silsilah lengkap (Tasyjir at-Turuq) di tab Takhrij">
        <div class="sanad-jalur-penunjuk-info">
          <div class="sanad-jalur-penunjuk-icon-box">
            <svg class="sanad-jalur-penunjuk-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="6" y1="3" x2="6" y2="15"></line>
              <circle cx="18" cy="6" r="3"></circle>
              <circle cx="6" cy="18" r="3"></circle>
              <path d="M18 9a9 9 0 0 1-9 9"></path>
            </svg>
          </div>
          <div>
            <div class="sanad-jalur-penunjuk-title">Tersedia Silsilah Pohon Sanad (Tasyjīr al-Ṭuruq)</div>
            <div class="sanad-jalur-penunjuk-sub">Ditemukan <strong>${branchChains.length} riwayat paralel</strong> dengan titik temu perawi (madār).</div>
          </div>
        </div>
        <button type="button" class="sanad-jalur-penunjuk-btn" onclick="event.stopPropagation(); bukaTabTakhrij(this);" aria-label="Buka pohon silsilah lengkap di tab Takhrij">
          Buka Pohon &rarr;
        </button>
      </div>
    `;
  }

  sanadTreeHtml += '</div>';

  const isMuttafaq = isMuttafaqAlayh(h);
  const bothBukhariMuslim = !isMuttafaq && hasBukhariAndMuslimMention(h);
  const primaryBook = getPrimaryBookKey(h);
  let authTitle = "";
  let authArabic = "";
  let authKaidah = "";
  let authRujukan = "";
  let authBadgeClass = getBadgeClass(h.status);

  if (isMuttafaq) {
    authTitle = "Muttafaqun ‘Alayh";
    authArabic = "مُتَّفَقٌ عَلَيْهِ (الصَّحِيحَيْنِ)";
    authBadgeClass = "badge-sahih b-muttafaq";
    authKaidah = "Derajat otentisitas tertinggi dalam transmisi hadis nabawi berdasarkan konsensus (ijmā‘) para ulama hadis lintas generasi. Diriwayatkan secara bersamaan oleh Al-Imām al-Bukhārī dan Al-Imām Muslim dalam kedua kitab Ṣaḥīḥ mereka dari sahabat yang sama.";
    authRujukan = "Ṣaḥīḥ al-Bukhārī &amp; Ṣaḥīḥ Muslim";
  } else if (bothBukhariMuslim && (primaryBook === 'bukhari' || primaryBook === 'muslim')) {
    authTitle = "Diriwayatkan al-Bukhārī & Muslim";
    authArabic = "رَوَاهُ الْبُخَارِيُّ وَمُسْلِمٌ";
    authBadgeClass = "badge-sahih";
    authKaidah = "Tercatat dalam rujukan Ṣaḥīḥ al-Bukhārī dan Ṣaḥīḥ Muslim; kesamaan rāwī al-a‘lā (sahabat) dan matan untuk penyematan istilah Muttafaqun ‘Alayh memerlukan pemeriksaan silang jalur.";
    authRujukan = "Ṣaḥīḥ al-Bukhārī &amp; Ṣaḥīḥ Muslim";
  } else if (primaryBook === 'bukhari') {
    authTitle = "Ṣaḥīḥ al-Bukhārī";
    authArabic = "صَحِيحُ البُخَارِيِّ";
    authBadgeClass = "badge-sahih";
    authKaidah = "Diriwayatkan oleh Al-Imām al-Bukhārī dalam Al-Jāmi‘ aṣ-Ṣaḥīḥ. Memenuhi kriteria kesahihan tertinggi: sanad bersambung sempurna (ittiṣāl as-sanad), seluruh perawi ‘ādil dan ḍābiṭ tām, serta terbebas dari syudzūdz dan ‘illah qādiḥah.";
    authRujukan = "Al-Jāmi‘ aṣ-Ṣaḥīḥ al-Musnad min Umūri Rasūlillāh ﷺ";
  } else if (primaryBook === 'muslim') {
    authTitle = "Ṣaḥīḥ Muslim";
    authArabic = "صَحِيحُ مُسْلِمٍ";
    authBadgeClass = "badge-sahih";
    authKaidah = "Diriwayatkan oleh Al-Imām Muslim dalam Al-Musnad aṣ-Ṣaḥīḥ. Memenuhi standar keshahihan ketat para ulama hadis dan disepakati kedudukannya setingkat di bawah Ṣaḥīḥ al-Bukhārī.";
    authRujukan = "Al-Musnad aṣ-Ṣaḥīḥ al-Mukhtaṣar min as-Sunan";
  } else {
    const normSt = normalizeStatus(h.status);
    const gradeObj = TRANSLIT_REGISTRY.grades[normSt] || TRANSLIT_REGISTRY.grades.sahih;
    authTitle = gradeObj.translit || "Mu‘tamad";
    authArabic = gradeObj.ar || "";
    authKaidah = gradeObj.definition || "Derajat hadis dinilai berdasarkan takhrij sanad dan penelitian para muḥaddits mu‘tamad dalam kitab-kitab turats.";
    const bookObj = primaryBook && TRANSLIT_REGISTRY.books[primaryBook];
    authRujukan = bookObj ? bookObj.translit : (h.rawi || "Kutub as-Sunan wa al-Masānīd");
  }

  const etaS = (h._eta && Array.isArray(h._eta.s)) ? h._eta.s : [];
  let syarahHtml = "";
  if (etaS.length > 0) {
    syarahHtml = etaS.map((s) => `
      <div class="syarah-item" style="border: 1px solid var(--studio-border); border-radius: var(--radius-lg); padding: 18px 20px; margin-bottom: 16px; background: var(--studio-surface);">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 12px; border-bottom: 1px solid var(--studio-border); padding-bottom: 10px;">
          <div>
            <div style="font-weight: 700; font-size: 15px; color: var(--studio-accent);">${escapeHtml(s.kitab)}</div>
            <div style="font-size: 13px; color: var(--studio-primary); font-weight: 600; margin-top: 2px;">Karya: ${escapeHtml(s.penulis)}</div>
          </div>
          <div style="text-align: right; font-size: 11px; color: var(--studio-muted); white-space: nowrap;">
            ${s.jilid ? `<span style="font-weight:600;">${escapeHtml(s.jilid)}</span><br>` : ''}
            <span class="badge" style="background: var(--studio-accent-subtle); color: var(--studio-accent); border: 1px solid var(--studio-accent-border); font-size: 10px;">Syarah Mu‘tamad</span>
          </div>
        </div>
        ${s.bab ? `<div style="font-size: 12px; font-weight: 600; color: var(--studio-muted); margin-bottom: 12px; display:flex; align-items:center; gap:6px;">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
          ${escapeHtml(s.bab)}
        </div>` : ''}

        ${s.teks_ar ? `
        <div class="syarah-ar-card" style="background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-md); padding: 14px 16px; margin: 12px 0;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; border-bottom: 1px solid var(--studio-border); padding-bottom: 6px;">
            <span style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--studio-accent); letter-spacing: 0.05em;">Naskah Syarah Turāts (Arab)</span>
            <span style="font-size: 11px; color: var(--studio-muted);">Teks Asli Mu‘tamad</span>
          </div>
          <div class="matan-block arabic" dir="rtl" style="font-size: 18px; line-height: 2.2; color: var(--studio-primary); text-align: right; font-family: var(--font-arabic, 'Amiri', serif); font-feature-settings: 'cv01' on, 'cv02' on;">${escapeHtml(s.teks_ar)}</div>
        </div>` : ''}

        ${s.teks_id ? `
        <div class="syarah-id-card" style="background: var(--studio-surface); border: 1px solid var(--studio-accent-border); border-radius: var(--radius-md); padding: 14px 16px; margin: 12px 0;">
          <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: var(--studio-accent); margin-bottom: 8px; letter-spacing: 0.05em; display:flex; align-items:center; gap:6px;">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>
            Terjemahan & Penjelasan Syarah (Bahasa Indonesia)
          </div>
          <div style="font-size: 13.5px; line-height: 1.8; color: var(--studio-primary); font-weight: 500;">${escapeHtml(s.teks_id)}</div>
        </div>` : ''}
        <div style="font-size: 11px; color: var(--studio-muted); margin-top: 12px; padding-top: 6px;">
          Sumber naskah: <strong>${escapeHtml(s.sumber || 'Al-Maktabah asy-Syāmilah')}</strong>
        </div>
      </div>
    `).join('');
  } else {
    syarahHtml = `
      <div style="border: 1px dashed var(--studio-border); border-radius: var(--radius-lg); padding: 24px; text-align: center; background: var(--studio-surface);">
        <div style="font-weight: 700; font-size: 14px; color: var(--studio-primary); margin-bottom: 6px;">Naskah Syarah Klasik Sedang Dihimpun</div>
        <p style="font-size: 13px; color: var(--studio-muted); margin: 0 auto; max-width: 520px; line-height: 1.6;">
          Uraian syarah mu‘tamad untuk nomor hadis ini sedang dalam proses verifikasi dari kitab-kitab syarah induk (seperti <em>Fatḥ al-Bārī</em>, <em>Syarḥ Ṣaḥīḥ Muslim</em>, <em>Tuḥfat al-Aḥwadhī</em>, dan <em>‘Awn al-Ma‘būd</em>). Silakan telaah tab <strong>Fawā'id</strong> untuk intisari faedah hukum hadis ini.
        </p>
      </div>
    `;
  }

  const isGenericFawaidList = (list) => {
    if (!list || list.length === 0) return true;
    const items = Array.isArray(list) ? list : [list];
    if (items.length === 1) {
      const txt = (typeof items[0] === 'string' ? items[0] : (items[0].teks || items[0].text || '')).trim().toLowerCase();
      if (
        txt.includes('terdapat dalam shahih') ||
        txt.includes('terdapat dalam sunan') ||
        txt.includes('terdapat dalam musnad') ||
        txt.includes('dinilai sahih oleh muhadditsin') ||
        txt.includes('dinilai hasan oleh muhadditsin') ||
        txt.includes('dinilai dhaif oleh muhadditsin') ||
        txt.includes('seluruh perawinya dinilai tsiqah') ||
        txt.startsWith('hadits ini dinilai') ||
        txt.startsWith('hadis ini dinilai') ||
        txt.length < 35
      ) {
        return true;
      }
    }

    const allGeneric = items.every(it => {
      const txt = (typeof it === 'string' ? it : (it.teks || it.text || '')).trim().toLowerCase();
      return (
        txt.includes('dinilai sahih oleh muhadditsin') ||
        txt.includes('dinilai hasan oleh muhadditsin') ||
        txt.includes('seluruh perawinya dinilai tsiqah') ||
        txt.startsWith('hadits ini dinilai') ||
        txt.startsWith('hadis ini dinilai') ||
        txt.length < 35
      );
    });
    if (allGeneric) return true;

    return false;
  };

  const rawFawaidData = (h._eta && Array.isArray(h._eta.f) && h._eta.f.length) ? h._eta.f : (h.fawaid || []);
  const fawaidPointCount = countFawaidPoints(rawFawaidData);
  const hasGenuineBase = fawaidPointCount > 0 && !isGenericFawaidList(rawFawaidData);
  const formattedFawaid = hasGenuineBase ? formatFawaidHTML(rawFawaidData) : '';
  const hasGenuineFawaid = Boolean(hasGenuineBase && formattedFawaid && formattedFawaid.trim());

  let faidahHtml = "";
  if (hasGenuineFawaid) {
    faidahHtml = `
      <div class="fawaid-card-container" style="border: 1px solid var(--studio-border); border-radius: var(--radius-lg); overflow: hidden; background: var(--studio-surface); box-shadow: var(--shadow-xs);">
        <div class="fawaid-card-header" style="padding: 12px 18px; background: var(--studio-deck); border-bottom: 1px solid var(--studio-border); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
          <span style="font-weight: 700; font-size: 13px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--studio-accent);">Fawā'id &amp; Pelajaran Hadis (${fawaidPointCount} Poin)</span>
          <span style="font-size: 12px; color: var(--studio-muted); font-weight: 500;">Istinbāṭ Ulama Turāts</span>
        </div>
        <div class="fawaid-card-body" style="padding: 14px 16px;">
          ${formattedFawaid}
        </div>
        <div class="fawaid-card-footer" style="padding: 10px 18px; background: var(--studio-deck); border-top: 1px solid var(--studio-border); font-size: 12px; color: var(--studio-muted);">
          Sumber: Rujukan Kitab Syarah &amp; Istinbāṭ Mu‘tamad Para Ulama Hadis
        </div>
      </div>
    `;
  } else {
    faidahHtml = `
      <div style="border: 1px dashed var(--studio-border); border-radius: var(--radius-lg); padding: 26px 20px; text-align: center; background: var(--studio-deck);">
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--studio-accent)" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" style="margin: 0 auto 10px; display: block;"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
        <div style="font-weight: 700; font-size: 14px; color: var(--studio-primary); margin-bottom: 6px;">Fawā'id Sedang Dalam Tahap Riset Turāts</div>
        <p style="color: var(--studio-muted); margin: 0 auto 16px; font-size: 13px; max-width: 500px; line-height: 1.6;">
          Poin-poin istinbāṭ hukum dan fawā'id fiqhiyyah untuk riwayat ini sedang dihimpun secara bertahap dari kitab-kitab syarah mu‘tamad para ulama hadis.
        </p>
        
      </div>
    `;
  }

  const primaryBookObj = primaryBook && TRANSLIT_REGISTRY.books[primaryBook];
  const bookDisplayName = primaryBookObj ? primaryBookObj.translit : (h.rawi || 'Kutub at-Turāts');
  const hadithNoDisplay = h.no || (h.sources && h.sources[0] && (h.sources[0].match(/No\.?\s*(\d+)/i) || [])[1]) || '';

  // Klasifikasi nisbah ilmiah (Marfū‘ / Mauqūf / Maqṭū‘ + Hadis Qudsī)
  const arPlain = String(h.arabic || '').replace(/[\u064B-\u065F\u0670]/g, '');
  const isQudsi = /(?:قال الله|يقول الله|فيما يرويه عن ربه|قال ربكم)/.test(arPlain);
  const topNode = Array.isArray(mainChainForTree) && mainChainForTree.length ? mainChainForTree[0] : null;
  const topRole = topNode ? String(topNode.role || '').toLowerCase() : '';
  let nisbahLabel = 'Marfū‘';
  if (topNode && (topNode.status === "ma'sum" || topRole === 'nabi' || /ras[uū]l|nabi|الرسول|النبي/i.test(topNode.name_translit || topNode.name_ar || ''))) {
    nisbahLabel = isQudsi ? 'Marfū‘ · Ḥadīts Qudsī' : 'Marfū‘';
  } else if (topRole.includes('sahabat')) {
    nisbahLabel = 'Mauqūf';
  } else if (topRole.includes('tabi')) {
    nisbahLabel = 'Maqṭū‘';
  }
  if (typeof document !== 'undefined') {
    document.title = `${bookDisplayName}${hadithNoDisplay ? ' No. ' + hadithNoDisplay : ''} - Saung Hadis`;
  }

  const detailMode = getHadithDetailMode();

  const rawBabText = String(h.kitab_bab || (h.mukhrij && h.mukhrij[0] && (h.mukhrij[0].b_ar || h.mukhrij[0].k_ar || h.mukhrij[0].b)) || '').replace(/^\d+\s*[-–]\s*/, '').trim();
  const babPlainAr = rawBabText.replace(/[\u064B-\u065F\u0670\u0640]/g, '');
  const isKitabOnlyLabel = /^كتاب\s/.test(babPlainAr) && !babPlainAr.includes('باب');
  const babHint = (rawBabText && typeof getBabIndoHint === 'function') ? getBabIndoHint(rawBabText) : '';
  const babDisplayHtml = rawBabText
    ? `<div class="tahqiq-hero-bab-line">
         <span class="tahqiq-bab-kicker">${isKitabOnlyLabel ? 'Kitab' : 'Bab'}</span>
         <bdi class="tahqiq-bab-ar arabic" dir="rtl">${escapeHtml(rawBabText)}</bdi>
         ${babHint ? `<span class="tahqiq-bab-id">(${escapeHtml(babHint)})</span>` : ''}
       </div>`
    : '';

  const adjPrev = (Number(h.id) > 1 && typeof findHadith === 'function') ? findHadith(Number(h.id) - 1) : null;
  const adjNext = (Number(h.id) > 0 && typeof findHadith === 'function') ? findHadith(Number(h.id) + 1) : null;
  const sameBookPrev = (adjPrev && (!primaryBook || getPrimaryBookKey(adjPrev) === primaryBook)) ? adjPrev : null;
  const sameBookNext = (adjNext && (!primaryBook || getPrimaryBookKey(adjNext) === primaryBook)) ? adjNext : null;
  const getBookNo = (item) => item && (item.no || (item.sources && item.sources[0] && (item.sources[0].match(/No\.?\s*(\d+)/i) || [])[1]) || item.id);
  const adjNavHtml = (sameBookPrev || sameBookNext)
    ? `<div class="tahqiq-adj-nav">
         ${sameBookPrev ? `<button type="button" class="tahqiq-adj-btn" onclick="openHadithFromJelajah('${sameBookPrev.id}')">← Hadis No. ${escapeHtml(String(getBookNo(sameBookPrev)))}</button>` : '<span></span>'}
         ${sameBookNext ? `<button type="button" class="tahqiq-adj-btn" onclick="openHadithFromJelajah('${sameBookNext.id}')">Hadis No. ${escapeHtml(String(getBookNo(sameBookNext)))} →</button>` : ''}
       </div>`
    : '';

  return `
    <!-- 1. HERO READING WELL (MATAN NABAWI & TERJEMAHAN) -->
    <div class="tahqiq-hero-well">
      <div class="tahqiq-hero-header">
        <div class="tahqiq-hero-meta-stack">
          <div class="tahqiq-hero-badge-group">
            ${getBadgeWithTooltip(h.status, false)}
            <span class="tahqiq-hero-source-pill">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
              ${escapeHtml(bookDisplayName)}${hadithNoDisplay ? ' · No. ' + escapeHtml(hadithNoDisplay) : ''}
            </span>
            <span class="tahqiq-hero-rasm" title="Klasifikasi nisbah jalur sanad">${escapeHtml(nisbahLabel)}</span>
          </div>
          ${babDisplayHtml}
        </div>
        <div class="tahqiq-hero-actions">
          ${buildArabFontPresetControl()}
          <button class="tahqiq-btn-action quick-copy-btn" onclick="copyHadithText('${h.id}', event)" title="Salin Matan &amp; Terjemah">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
            <span>Salin</span>
          </button>
          <button class="tahqiq-btn-action action-menu-trigger" onclick="openHadithActionSheet('${h.id}')" title="Menu Fitur: Kartu, Sitasi, Mode Fokus, &amp; Salin" aria-label="Menu Fitur Hadis">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1.5"></circle><circle cx="12" cy="5" r="1.5"></circle><circle cx="12" cy="19" r="1.5"></circle></svg>
            <span>Menu</span>
          </button>
        </div>
      </div>
      ${isMatanEmpty ? `
        <div style="display: flex; align-items: flex-start; gap: 8px; font-size: 13px; font-family: var(--font-sans); color: var(--studio-muted); font-style: italic; direction: ltr; text-align: left; padding: 14px 16px; background: var(--studio-deck); border: 1px dashed var(--studio-border); border-radius: var(--radius-md); margin-bottom: 14px;">
          <svg class="quarantine-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
          <span>Naskah teks Arab hadis ini sedang dalam antrian verifikasi &amp; tahqīq manuskrip digital. Silakan rujuk nomor hadis ini pada kitab fisik rujukan atau laporkan bila antum memiliki naskah berharakat mu‘tamad.</span>
        </div>
      ` : `
        <div class="tahqiq-matan-arabic arabic" id="matan-block-${h.id}">${highlightedArabic}</div>
      `}
      <div class="tahqiq-trans-block">
        <div class="tahqiq-trans-label">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
          ${isUntranslated ? 'Status Terjemahan Naskah' : 'Terjemahan Resmi Bahasa Indonesia'}
        </div>
        ${isUntranslated ? `
          <div style="background: var(--studio-deck); border: 1px dashed var(--studio-border); border-radius: var(--radius-md); padding: 14px 16px; margin-top: 8px;">
            <div style="font-size: 13px; color: var(--studio-muted); font-style: italic; line-height: 1.6; margin-bottom: 10px;">
              Terjemahan resmi berbahasa Indonesia untuk hadis ini belum tersedia dalam korpus rujukan mu‘tamad. Saung Hadis menolak menggunakan terjemahan sintetis AI demi menjaga amanah ilmiah sabda Nabi ﷺ.
            </div>
            <button class="tahqiq-btn-action" style="font-size: 12px; padding: 6px 14px;" onclick="reportHadithCorrection('${h.id}')">
              Usulkan Terjemahan / Laporkan Naskah
            </button>
          </div>
        ` : `
          <p class="tahqiq-trans-text">${highlightedTerjemah}</p>
        `}
      </div>
      ${adjNavHtml}
    </div>

    <!-- 2. SEGMENTED TABS CONTROLLER (shadcn/ui Style) -->
    <div class="detail-toolbar">
      <div class="tab-row" role="tablist">
        <button class="tab-btn active" role="tab" onclick="switchTab('sanad', this)">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="6" y1="3" x2="6" y2="15"></line><circle cx="18" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M18 9a9 9 0 0 1-9 9"></path></svg>
          Silsilah Sanad
        </button>
        <button class="tab-btn" role="tab" onclick="switchTab('faidah', this)">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
          Fawā'id Hadis ${hasGenuineFawaid ? `<span class="tab-count-badge">${fawaidPointCount}</span>` : ''}
        </button>
        <button class="tab-btn" role="tab" onclick="switchTab('takhrij', this)">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>
          Takhrīj &amp; Tasyjīr
        </button>
        ${(etaS && etaS.length > 0) ? `
          <button class="tab-btn" role="tab" onclick="switchTab('syarah', this)">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
            Syarah Turāts <span class="tab-count-badge">${etaS.length}</span>
          </button>` : ''}
      </div>
    </div>

    <!-- TAB PANEL 0: ALIAS MATAN (UNTUK KOMPATIBILITAS SKRIP LAMA) -->
    <div class="tab-panel tab-panel-matan" style="display: none;" aria-hidden="true"></div>

    <!-- TAB PANEL 1: SILSILAH SANAD (ACTIVE DEFAULT) -->
    <div class="tab-panel active tab-panel-sanad" style="display: block;">
      ${sanadTreeHtml}
    </div>

    <!-- TAB PANEL 2: STATUS HUKUM & NUQQĀD (HIDDEN BY REQUEST) -->
    <div class="tab-panel tab-panel-hukum" style="display: none !important;">
      <div class="hukum-auth-card">
        <div class="hukum-auth-title">
          <div>
            <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--studio-accent); font-weight: 700; margin-bottom: 3px;">Otentisitas &amp; Martabat Hadis</div>
            <div style="font-size: 16px; font-weight: 700; color: var(--studio-primary);" class="scholarly-translit">
              ${authTitle} <span class="arabic" style="font-size: 15px; font-weight: normal; opacity: 0.9; margin-inline-start: 4px;">(${authArabic})</span>
            </div>
          </div>
          <span class="badge ${authBadgeClass}" style="font-size: 12px; padding: 5px 14px; font-weight: 700;">${getBadgeTranslitLabel(h.status, true)}</span>
        </div>
        <div class="hukum-auth-rujukan">
          <span>Kitab Rujukan: <strong>${authRujukan}</strong></span>
          <span style="margin-inline-start: 12px; font-size: 12px; opacity: 0.85;">· ${h.status === 'dhaif' || h.status === 'maudhu' ? 'Hadīts Mardūd (مَرْدُود)' : 'Hadīts Maqbūl (مَقْبُول)'}</span>
        </div>
        <div class="hukum-auth-kaidah">
          ${authKaidah}
        </div>
      </div>

      <!-- 5 Kaidah Keshahihan Hadis (Al-Qawa'id al-Khamsah) -->
      <div class="kaidah-khamsah-card" style="margin-top: 1.5rem; background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-lg); padding: 18px 22px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
          <div style="font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--studio-accent); display: flex; align-items: center; gap: 7px;">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="9 12 11 14 15 9"></polyline></svg>
            <span>5 Rukun Keshahihan Hadis (القواعد الخمسة)</span>
          </div>
          <span style="font-size: 11px; color: var(--studio-muted); font-weight: 500;">Standar Mu‘tamad Nuqqād</span>
        </div>
        <div class="kaidah-khamsah-grid">
          <div class="kaidah-khamsah-item">
            <svg class="kaidah-khamsah-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
            <div>
              <strong style="color: var(--studio-primary); font-size: 13px;">1. Ittiṣāl as-Sanad</strong><br>
              <span style="color: var(--studio-muted); font-size: 12px; line-height: 1.55; display: inline-block; margin-top: 2px;">Sanad bersambung sempurna tanpa celah perawi gugur.</span>
            </div>
          </div>
          <div class="kaidah-khamsah-item">
            <svg class="kaidah-khamsah-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
            <div>
              <strong style="color: var(--studio-primary); font-size: 13px;">2. ‘Adālah ar-Ruwāh</strong><br>
              <span style="color: var(--studio-muted); font-size: 12px; line-height: 1.55; display: inline-block; margin-top: 2px;">Seluruh perawi bertaqwa, lurus, dan menjaga muru'ah.</span>
            </div>
          </div>
          <div class="kaidah-khamsah-item">
            <svg class="kaidah-khamsah-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
            <div>
              <strong style="color: var(--studio-primary); font-size: 13px;">3. Ḍabṭ ar-Ruwāh</strong><br>
              <span style="color: var(--studio-muted); font-size: 12px; line-height: 1.55; display: inline-block; margin-top: 2px;">Kekokohan ingatan hafalan dan presisi catatan naskah.</span>
            </div>
          </div>
          <div class="kaidah-khamsah-item">
            <svg class="kaidah-khamsah-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
            <div>
              <strong style="color: var(--studio-primary); font-size: 13px;">4. Salāmah minasy-Syudhūdz</strong><br>
              <span style="color: var(--studio-muted); font-size: 12px; line-height: 1.55; display: inline-block; margin-top: 2px;">Tidak menyelisihi periwayatan rawi yang lebih tsiqah.</span>
            </div>
          </div>
          <div class="kaidah-khamsah-item">
            <svg class="kaidah-khamsah-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
            <div>
              <strong style="color: var(--studio-primary); font-size: 13px;">5. Salāmah minal-‘Illah</strong><br>
              <span style="color: var(--studio-muted); font-size: 12px; line-height: 1.55; display: inline-block; margin-top: 2px;">Terbebas dari cacat tersembunyi yang merusak keshahihan.</span>
            </div>
          </div>
        </div>
      </div>

      <div class="section-label" style="margin-top: 1.5rem; margin-bottom: 0.5rem;">Penilaian Para Muḥaddits &amp; Nuqqād</div>
      <div style="font-size: 12px; color: var(--studio-muted); margin-bottom: 0.75rem;">Verifikasi derajat riwayat dari para pakar tahqiq dan kritik hadis:</div>

      ${(h.hukum_detail && String(h.hukum_detail).trim().startsWith('Taḥqīq ')) ? `
        <div class="grading-row" style="border: 1px solid var(--studio-border); border-radius: var(--radius-md); margin-bottom: 10px; background: var(--studio-surface);">
          <div style="flex: 1;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
              <span style="font-weight: 700; font-size: 13px; color: var(--studio-primary);">Taḥqīq Kitab Induk (Maktabah Syamilah)</span>
              <span class="badge ${getBadgeClass(h.status)}" style="font-size: 11px; padding: 2px 8px;">${getBadgeTranslitLabel(h.status, true)}</span>
            </div>
            <div style="font-size: 12px; color: var(--studio-primary); margin-top: 6px; line-height: 1.6;">${escapeHtml(h.hukum_detail)}</div>
          </div>
        </div>
      ` : ''}
      ${gradingRowsHtml ? `
        <div style="border: 1px solid var(--studio-border); border-radius: var(--radius-md); overflow: hidden;">${gradingRowsHtml}</div>
      ` : `
        <div class="grading-row" style="border: 1px solid var(--studio-border); border-radius: var(--radius-md);">
          <div style="flex: 1;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
              <span style="font-weight: 700; font-size: 13px; color: var(--studio-primary);">${escapeHtml(h.rawi || 'Kutub at-Turāts')}</span>
              <span class="badge ${getBadgeClass(h.status)}" style="font-size: 11px; padding: 2px 8px;">${getBadgeTranslitLabel(h.status, true)}</span>
            </div>
            <div style="font-size: 12px; color: var(--studio-muted); margin-top: 4px; line-height: 1.5;">${escapeHtml(h.hukum_detail || 'Penilaian termaktub dalam naskah tahqiq kitab induk hadis.')}</div>
            <div style="font-size: 11px; color: var(--studio-muted); margin-top: 4px;">Sumber: Manuskrip &amp; Kitab Cetak Mu‘tamad</div>
          </div>
        </div>
      `}
    </div>

    <!-- TAB PANEL 3: SYARAH TURĀTS -->
    <div class="tab-panel tab-panel-syarah">
      <div class="section-label" style="margin-bottom: 1rem;">
        <span>Syarah Hadis Klasik (Karya Para Imam Turats)</span>
      </div>
      ${syarahHtml}
    </div>

    <!-- TAB PANEL 4: FAWĀ'ID HADIS -->
    <div class="tab-panel tab-panel-faidah">
      <div class="section-label" style="margin-bottom: 1rem;">
        <span>Fawā'id &amp; Kandungan Hukum</span>
      </div>
      ${faidahHtml}
    </div>

    <!-- TAB PANEL 5: TAKHRĪJ & TURUQ -->
    <!-- DIRAPIKAN (v173). Sebelumnya isi tab ini membingungkan karena daftar
         kitab tempat hadis tercatat DITAMPILKAN TIGA KALI dengan tiga judul:
           1. "أصول الحديث — Sumber Asli"      (kartu)
           2. "التخريج — Ringkasan Takhrij"    (daftar yang sama)
           3. "Daftar lengkap sumber ..."      (daftar yang sama lagi, dilipat)
         Sekarang hanya DUA blok, dan masing-masing punya tugas yang berbeda:
           A. Sumber  -> kitab tempat hadis ini tercatat (kitab/bab/nomor)
           B. Jalur    -> isnad/jalur riwayat (tangkaian, pohon, riwayat paralel)
         Itu dua pertanyaan berbeda, jadi tidak tumpang tindih. -->
    <div class="tab-panel tab-panel-takhrij">

      <!-- BLOK A: SUMBER -->
      <div class="takhrij-katalog">
        <div class="takhrij-col-title">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>
          Sumber — kitab tempat hadis ini tercatat
          ${provenanceBadgeHtml('kitab_bab')}
        </div>
        ${buildKartuSumberHtml(h)}
      </div>

      <!-- BLOK B: JALUR -->
      <div class="takhrij-katalog" style="margin-top: 20px;">
        <div class="takhrij-col-title">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline></svg>
          Jalur riwayat — sanad &amp; riwayat lain
        </div>
        ${parallelRiwayatHtml || `
          <div class="empty" style="padding: 16px; border: 1px dashed var(--studio-border); border-radius: var(--radius-md);">
            <p style="color: var(--studio-primary); margin: 0 0 6px 0; font-size: 13px; font-weight: 600;">Belum ada jalur lain yang terdata.</p>
            <p style="color: var(--studio-muted); margin: 0; font-size: 11.5px; line-height: 1.6;">
              Yang ditampilkan hanya yang <strong>sudah</strong> ada di data kami &mdash;
              bukan berarti jalur lain tidak ada.
            </p>
          </div>
        `}
      </div>
    </div>
    
    ${notesHtml}
  `;
}

// Buka tab "Takhrij & Tasyjir" dari tombol penunjuk di tab Sanad.
// Dipisah menjadi fungsi sendiri (bukan inline) agar bisa diberi pengaman:
// dulu tombolnya mencari atribut data-tab yang tidak pernah ada di HTML,
// sehingga tidak berfungsi sama sekali.
function bukaTabSanad(btn) {
  const detail = btn.closest('.card-detail');
  if (!detail) return;
  const tabBtns = detail.querySelectorAll('.detail-tab-btn');
  for (const b of tabBtns) {
    if (/sanad/i.test(b.textContent || '')) {
      b.click();
      detail.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      break;
    }
  }
}

function bukaTabTakhrij(btn) {
  try {
    const detail = btn && btn.closest ? btn.closest('.card-detail') : null;
    if (!detail) return;
    // Tab dicari lewat teksnya karena tombol tab tidak menyimpan penanda khusus.
    const semua = Array.from(detail.querySelectorAll('.tab-btn'));
    const target = semua.find(b => /tasyj[iī]r|takhr[iī]j/i.test(b.textContent || ''));
    if (target) {
      target.click();
    } else if (typeof showToast === 'function') {
      showToast('Tab Takhrij belum tersedia untuk hadis ini.');
    }
  } catch (e) {
    console.warn('Gagal membuka tab Takhrij:', e);
  }
}

function filterTakhrijCards(btn, type) {
  const sec = btn && btn.closest ? btn.closest('.takhrij-seksi-hitung') : null;
  if (!sec) return;
  sec.querySelectorAll('.takhrij-filter-chip').forEach(c => c.classList.remove('active'));
  btn.classList.add('active');
  sec.querySelectorAll('.takhrij-hitung-card').forEach(card => {
    const ch = card.getAttribute('data-chain') || '';
    card.style.display = (type === 'all' || ch === type) ? 'block' : 'none';
  });
}

function toggleNuqqadRows(id, btn) {  const moreBox = document.getElementById('nuqqad-more-' + id);
  if (!moreBox) return;
  const isHidden = moreBox.style.display === 'none';
  moreBox.style.display = isHidden ? 'block' : 'none';
  if (btn) {
    btn.innerText = isHidden ? 'Tutup Penilai Tambahan ↑' : (btn.getAttribute('data-expand-text') || 'Tampilkan Penilai Lainnya ↓');
  }
}

// ==========================================================================
// CARD DETAIL HANDLER (Navigasi ke Tampilan Hadis Tunggal Terpadu)
// ==========================================================================
async function toggleCard(headerEl) {
  if (!headerEl) return;
  const card = headerEl.closest ? headerEl.closest('.result-card') : null;
  const id = card ? card.getAttribute('data-id') : null;
  if (id) {
    return openHadithFromJelajah(id);
  }
}


// ==========================================================================
// TABS SWITCHING
// ==========================================================================
function switchTab(tab, btn) {
  if (tab === 'mukhrij') tab = 'takhrij';
  // Defensive: walk up DOM to find card-detail (might be multiple levels up)
  let detail = btn.closest('.card-detail');
  if (!detail) {
    // Fallback: walk up manually
    let el = btn;
    while (el && el.parentElement) {
      el = el.parentElement;
      if (el.classList && el.classList.contains('card-detail')) { detail = el; break; }
    }
  }
  if (!detail) {
    console.warn('[switchTab] card-detail not found for tab:', tab);
    return;
  }
  
  // Toggle visibility explicitly. The detail markup is injected dynamically and
  // some cached CSS versions apply !important to .tab-panel, so relying only on
  // the active class can leave the selected panel visually empty.
  const panels = detail.querySelectorAll('.tab-panel');
  panels.forEach((panel) => {
    const isTarget = panel.classList.contains('tab-panel-' + tab);
    panel.classList.toggle('active', isTarget);
    panel.hidden = !isTarget;
    panel.style.setProperty('display', isTarget ? 'block' : 'none', 'important');
    panel.setAttribute('aria-hidden', String(!isTarget));
  });

  const tabRow = detail.querySelector('.tab-row') || btn.closest('.tab-row');
  if (tabRow) {
    tabRow.querySelectorAll('.tab-btn').forEach((button) => {
      const isSelected = button === btn;
      button.classList.toggle('active', isSelected);
      button.style.fontWeight = isSelected ? '700' : '';
      button.setAttribute('aria-selected', String(isSelected));
    });
  }

  const target = detail.querySelector('.tab-panel-' + tab);
  if (!target) {
    console.warn('[switchTab] panel not found:', '.tab-panel-' + tab);
    return;
  }

  // Keep the selected panel usable for keyboard and screen-reader navigation.
  target.removeAttribute('hidden');
  target.scrollIntoView({ block: 'nearest', behavior: 'smooth' });

  // On-demand parallel index & secondary data enrichment when user views takhrij tab
  if (tab === 'takhrij') {
    (async () => {
      try {
        const card = detail.closest('.result-card');
        const id = card ? card.getAttribute('data-id') : null;
        const h = id ? findHadith(id) : null;
        if (h) {
          await ensureParallelIndexLoaded().catch(() => null);
          await Promise.all([
            muatDetailJalurParalel(h, 12).catch(() => null),
            muatSilsilahHarf(h).catch(() => null),
            muatJarhSanadHadis(h).catch(() => null)
          ]);
          const takhrijTab = detail.querySelector('.tab-panel-takhrij');
          if (takhrijTab) {
            const q = typeof currentSearchQuery !== 'undefined' ? currentSearchQuery : "";
            const newContent = buildCardDetailContent(h, q);
            const tmp = document.createElement('div');
            tmp.innerHTML = newContent;
            const newTakhrij = tmp.querySelector('.tab-panel-takhrij');
            if (newTakhrij) {
              takhrijTab.innerHTML = newTakhrij.innerHTML;
              takhrijTab.setAttribute('data-parallel-rendered', 'true');
            }
          }
        }
      } catch (_) {}
    })();
  }
}


// ==========================================================================
// SEARCH DYNAMIC HIGHLIGHTER (Stabilo) & VIRTUAL ARABIC KEYBOARD HANDLERS
// ==========================================================================
function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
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
  rows.forEach((row, rIdx) => {
    const isActionRow = rIdx === rows.length - 1;
    html += `<div class="kb-row${isActionRow ? ' kb-row-actions' : ''}">`;
    row.forEach(key => {
      let keyClass = 'kb-key';
      let keyText = key;
      
      const isMobile = window.innerWidth <= 576;
      if (key === 'Space') { keyClass += ' kb-key-space'; keyText = isMobile ? 'Spasi' : 'Space ⎵'; }
      else if (key === 'Backspace') { keyClass += ' kb-key-backspace'; keyText = '⌫'; }
      else if (key === 'Clear') { keyClass += ' kb-key-clear'; keyText = isMobile ? 'Hapus' : 'Clear'; }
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
      const txt = btn.querySelector('.desktop-only-text');
      if (txt) txt.textContent = 'Tersimpan';
      if (typeof window.animateBookmarkPop === 'function') window.animateBookmarkPop(btn);
    } else {
      btn.classList.remove('active');
      btn.setAttribute('title', 'Simpan ke Daftar Kajian');
      btn.setAttribute('aria-label', 'Simpan ke Daftar Kajian');
      const txt = btn.querySelector('.desktop-only-text');
      if (txt) txt.textContent = 'Simpan';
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
          div.style.cssText = 'margin-top: 2rem; padding-top: 1.5rem; border-top: 1px dashed var(--studio-border);';
          div.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div class="trans-label" style="margin-bottom: 0; color: var(--studio-accent); font-weight: 700;">Catatan Kajian Pribadi</div>
              <span id="save-status-${strId}" style="font-size: 11px; color: var(--studio-muted); opacity: 0; transition: opacity 0.3s ease; font-weight: 600;"></span>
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
        <h3>Belum Ada Hadis yang Disimpan</h3>
        <p>Yuk telaah hadis yang kamu sukai, lalu tekan tombol "Simpan" pada hadis untuk menaruhnya di sini agar mudah dibaca kembali kapan saja.</p>
        <button class="ui-btn-quiet" style="margin-top: 1.5rem;" onclick="showPage('cari')">Mulai Cari Hadis Sekarang &rarr;</button>
      </div>`;
    return;
  }
  
  let bookmarkedHadis = [];
  bookmarks.forEach(bId => {
    const bh = findHadith(bId);
    if (bh) bookmarkedHadis.push(bh);
  });

  const qKajian = ((document.getElementById('kajian-search-input') || {}).value || '').trim().toLowerCase();
  if (qKajian) {
    const notesObj = getNotesObj();
    bookmarkedHadis = bookmarkedHadis.filter(h => {
      const hay = [
        h.terjemah || '',
        h.t || '',
        h.rawi_awal || '',
        (h.sources || []).join(' '),
        notesObj[String(h.id)] || ''
      ].join(' ').toLowerCase();
      return hay.includes(qKajian);
    });
  }

  if (bookmarkedHadis.length === 0) {
    container.innerHTML = `<div class="empty"><h3>Tidak Ada Hasil di Ruang Kajian</h3><p>Tidak ada hadis tersimpan yang cocok dengan "${escapeHtml(qKajian)}".</p></div>`;
    return;
  }

  const cardsHtml = bookmarkedHadis.map(h => buildCard(h, qKajian)).join('');
  container.innerHTML = cardsHtml;
  perbaikiHarakatKartuTerlihat(container);
  
  // Resolve CAMeL Lab Romanizations dynamically for page tags
  resolveTransliterationPlaceholders();
}

function exportKajianBackup() {
  const bookmarks = getBookmarks();
  const notes = getNotesObj();
  if (bookmarks.length === 0 && Object.keys(notes).length === 0) {
    showToast("Belum ada hadis tersimpan atau catatan kajian untuk diekspor.");
    return;
  }
  const payload = {
    app: "saung-hadis",
    version: 1,
    exportedAt: new Date().toISOString(),
    bookmarks,
    notes
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `saung-hadis-kajian-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  showToast(`Backup berhasil diunduh (${bookmarks.length} hadis, ${Object.keys(notes).length} catatan).`);
}

function importKajianBackup(event) {
  const file = event && event.target && event.target.files && event.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = function(e) {
    try {
      const data = JSON.parse(String(e.target.result || "{}"));
      if (!data || (!Array.isArray(data.bookmarks) && typeof data.notes !== "object")) {
        showToast("Format file backup tidak valid.");
        return;
      }
      const existingBm = getBookmarks();
      const mergedBm = Array.from(new Set([...existingBm, ...(Array.isArray(data.bookmarks) ? data.bookmarks : [])]));
      saveBookmarks(mergedBm);

      const existingNotes = getNotesObj();
      const incomingNotes = (data.notes && typeof data.notes === "object" && !Array.isArray(data.notes)) ? data.notes : {};
      const mergedNotes = { ...existingNotes, ...incomingNotes };
      saveNotesObj(mergedNotes);

      if (typeof updateFavCount === "function") updateFavCount();
      renderBookmarks();
      showToast(`Backup dipulihkan: ${mergedBm.length} hadis & ${Object.keys(mergedNotes).length} catatan.`);
    } catch (err) {
      showToast("Gagal membaca file backup JSON.");
    } finally {
      if (event && event.target) event.target.value = "";
    }
  };
  reader.readAsText(file);
}

const BOOK_INFO = {
  "Ṣaḥīḥ al-Bukhārī": { imam: "al-Imām Muḥammad ibn Ismā‘īl al-Bukhārī", wafat: "256 H / 870 M", desc: "Kitab hadis tersahih setelah Al-Qur’an (Aṣaḥḥ al-Kutub), disusun selama 16 tahun dengan syarat pertemuan langsung (liqā’) antar-perawi." },
  "Ṣaḥīḥ Muslim": { imam: "al-Imām Muslim ibn al-Ḥajjāj an-Naisābūrī", wafat: "261 H / 875 M", desc: "Kitab hadis sahih utama kedua setelah Ṣaḥīḥ al-Bukhārī, terkenal dengan pengelompokan seluruh jalur sanad dalam satu bab secara sistematis." },
  "Jāmi‘ at-Tirmidhī": { imam: "al-Imām Abū ‘Īsā Muḥammad ibn ‘Īsā at-Tirmidzī", wafat: "279 H / 892 M", desc: "Kitab al-Jāmi‘ yang memelopori penyebutan derajat hadis secara eksplisit (ṣaḥīḥ, ḥasan, gharīb) beserta perbandingan pendapat mazhab fiqih." },
  "Sunan Abī Dāwud": { imam: "al-Imām Abū Dāwud Sulaimān ibn al-Asy‘ats as-Sijistānī", wafat: "275 H / 889 M", desc: "Kitab Sunan yang berfokus menghimpun hadis-hadis hukum syariat (aḥkām) beserta catatan penting atas ‘ilal dan jalur periwayatannya." },
  "Sunan an-Nasā’ī": { imam: "al-Imām Aḥmad ibn Syu‘aib an-Nasā’ī", wafat: "303 H / 915 M", desc: "Dikenal sebagai al-Mujtabā (as-Sunan aṣ-Ṣughrā), ringkasan pilihan dari as-Sunan al-Kubrā dengan seleksi perawi yang sangat ketat." },
  "Sunan Ibn Mājah": { imam: "al-Imām Muḥammad ibn Yazīd ibn Mājah al-Qazwīnī", wafat: "273 H / 887 M", desc: "Melengkapi Kutubut Sittah dengan susunan bab fiqih yang ringkas dan runtut serta memuat tambahan riwayat hukum (zawā’id)." },
  "Musnad Aḥmad": { imam: "al-Imām Aḥmad ibn Muḥammad ibn Ḥanbal", wafat: "241 H / 855 M", desc: "Ensiklopedia hadis besar dalam Kutubut Tis‘ah yang disusun berdasarkan nama Sahabat perawi pertamanya (metode musnad)." },
  "Sunan ad-Dārimī": { imam: "al-Imām ‘Abdullāh ibn ‘Abdirraḥmān ad-Dārimī", wafat: "255 H / 869 M", desc: "Kitab al-Musnad al-Jāmi‘ dengan banyak jalur sanad tinggi (‘ālī) serta Muqaddimah terkenal tentang sunnah dan adab menuntut ilmu." },
  "Muwaṭṭa’ Mālik": { imam: "al-Imām Mālik ibn Anas al-Madanī", wafat: "179 H / 795 M", desc: "Karya hadis, atsar sahabat, dan amalan penduduk Madinah yang disusun ±40 tahun; dipuji Imām asy-Syāfi‘ī sebagai kitab tersahih di masanya." }
};

function _normBookKey(s) {
  return (s || '').toLowerCase().replace(/[-'`’‘'\u2018\u2019]/g, "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s+/g, " ").trim();
}

function getBookInfo(bookName) {
  if (!bookName) return null;
  // exact match dulu
  if (BOOK_INFO[bookName]) return BOOK_INFO[bookName];
  // fuzzy match (normalisasi apostrophe/diacritic)
  const target = _normBookKey(bookName);
  for (const k of Object.keys(BOOK_INFO)) {
    if (_normBookKey(k) === target) return BOOK_INFO[k];
  }
  return null;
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

// ==========================================================================
// RAWI EXPLORER (Jelajah Perawi)
// ==========================================================================
let RAWI_INDEX = (typeof RAWI_INDEX_COMPACT !== 'undefined') ? RAWI_INDEX_COMPACT : (typeof window !== 'undefined' && window.RAWI_INDEX_COMPACT ? window.RAWI_INDEX_COMPACT : null);
var RAWI_BIOS = (typeof window !== 'undefined' && (window.RAWI_BIOS || window.RAWI_BIOS_DATA)) ? (window.RAWI_BIOS || window.RAWI_BIOS_DATA) : null;
let RAWI_BIOS_INDEXED = false;
let BIOS_BY_HARF = new Map();
let BIOS_BY_AR = new Map();
let BIOS_BY_LAT = new Map();
let rawiExplorerLimit = 60;

function buildRawiBiosIndex() {
  if (RAWI_BIOS_INDEXED || !RAWI_BIOS) return;
  const normAr = s => {
    if (!s) return "";
    return s.replace(/[\u064B-\u065F\u0670]/g, '')
            .replace(/[إأآ]/g, 'ا')
            .replace(/ى/g, 'ي')
            .replace(/ة/g, 'ه')
            .replace(/\s+/g, ' ').trim();
  };
  const normLat = s => {
    if (!s) return "";
    let t = s.toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ');
    t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    t = t.replace(/\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b/g, ' ');
    return t.replace(/\s+/g, '').trim();
  };

  const isRichEntry = (x) => x && x.wafat && x.wafat !== 'Masa Periwayatan Hadits';
  const setPreferred = (map, key, val) => {
    if (!key) return;
    const prev = map.get(key);
    if (!prev || (!isRichEntry(prev) && isRichEntry(val))) {
      map.set(key, val);
    }
  };

  for (const [k, v] of Object.entries(RAWI_BIOS)) {
    if (!v) continue;
    if (/^\d+$/.test(k)) {
      BIOS_BY_HARF.set(String(k), v);
    }
    if (v.harf_id) {
      BIOS_BY_HARF.set(String(v.harf_id), v);
    }
    const arName = v.arabic || v.nama_ar;
    if (arName) {
      setPreferred(BIOS_BY_AR, normAr(arName), v);
    }
    const latName = v.name || v.nama;
    if (latName) {
      setPreferred(BIOS_BY_LAT, normLat(latName), v);
    }
    const isArKey = /[\u0600-\u06FF]/.test(k);
    if (isArKey) {
      setPreferred(BIOS_BY_AR, normAr(k), v);
    } else {
      setPreferred(BIOS_BY_LAT, normLat(k), v);
    }
  }
  RAWI_BIOS_INDEXED = true;
}

let AI_TRANSLATIONS_BY_ID = (typeof window !== 'undefined' && window.AI_TRANSLATIONS_BY_ID) ? window.AI_TRANSLATIONS_BY_ID : null;
let rawiFilter = 'all';
let rawiSearchQ = '';

// Biografi Perawi lazy-load (rawi_bios.js - non-blocking)
let RAWI_BIOS_LOADING = null;
function ensureRawiBiosLoaded() {
  if (RAWI_BIOS && RAWI_BIOS_INDEXED) return Promise.resolve(RAWI_BIOS);
  if (RAWI_BIOS && !RAWI_BIOS_INDEXED) {
    try { buildRawiBiosIndex(); } catch (e) {}
    return Promise.resolve(RAWI_BIOS);
  }
  if (RAWI_BIOS_LOADING) return RAWI_BIOS_LOADING;
  RAWI_BIOS_LOADING = new Promise((resolve) => {
    const s = document.createElement('script');
    s.src = getAppRoot() + 'rawi_bios.js?v=355';
    s.onload = () => {
      RAWI_BIOS = (typeof window !== 'undefined' && (window.RAWI_BIOS || window.RAWI_BIOS_DATA))
        ? (window.RAWI_BIOS || window.RAWI_BIOS_DATA) : null;
      if (!RAWI_BIOS) {
        try { const x = eval('RAWI_BIOS'); RAWI_BIOS = x; } catch(e) {}
        try { if (!RAWI_BIOS) { const y = eval('RAWI_BIOS_DATA'); RAWI_BIOS = y; } } catch(e) {}
      }
      if (RAWI_BIOS && !RAWI_BIOS_INDEXED) buildRawiBiosIndex();
      resolve(RAWI_BIOS);
    };
    s.onerror = (err) => {
      console.warn('Gagal memuat rawi_bios.js:', err);
      RAWI_BIOS = {};
      resolve(RAWI_BIOS);
    };
    document.head.appendChild(s);
  });
  return RAWI_BIOS_LOADING;
}

// Terjemah AI lazy-load (ai_translations_by_id.js - non-blocking)
let AI_TRANS_LOADING = null;
function ensureAiTranslationsLoaded() {
  if (AI_TRANSLATIONS_BY_ID) return Promise.resolve(AI_TRANSLATIONS_BY_ID);
  if (AI_TRANS_LOADING) return AI_TRANS_LOADING;
  AI_TRANS_LOADING = new Promise((resolve) => {
    const s = document.createElement('script');
    s.src = getAppRoot() + 'ai_translations_by_id.js';
    s.onload = () => {
      AI_TRANSLATIONS_BY_ID = (typeof window !== 'undefined' && window.AI_TRANSLATIONS_BY_ID) ? window.AI_TRANSLATIONS_BY_ID : null;
      resolve(AI_TRANSLATIONS_BY_ID);
    };
    s.onerror = (err) => {
      console.warn('Gagal memuat ai_translations_by_id.js:', err);
      resolve(null);
    };
    document.head.appendChild(s);
  });
  return AI_TRANS_LOADING;
}

function ensureRawiIndexLoaded() {
  if (RAWI_INDEX) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = getAppRoot() + 'rawi_index_compact.js?v=355';
    s.onload = () => {
      RAWI_INDEX = (typeof RAWI_INDEX_COMPACT !== 'undefined')
        ? RAWI_INDEX_COMPACT
        : ((typeof window !== 'undefined' && window.RAWI_INDEX_COMPACT) ? window.RAWI_INDEX_COMPACT : {});
      resolve();
    };
    s.onerror = reject;
    document.head.appendChild(s);
  });
}

function renderRawiExplorer() {
  const container = document.getElementById('rawi-explorer-container');
  if (!container) return;
  const q = (document.getElementById('rawi-search-input') || {}).value || '';
  rawiSearchQ = q.trim().toLowerCase();
  if (!RAWI_INDEX) {
    container.innerHTML = '<div style="text-align:center; padding:3rem 1rem; color:var(--studio-muted); font-size:14px;">⏳ Memuat ensiklopedia perawi…</div>';
    ensureRawiIndexLoaded().then(() => renderRawiExplorer()).catch(() => {
      container.innerHTML = '<div style="text-align:center; padding:3rem 1rem; color:var(--grade-maudu-text); font-size:14px;">Gagal memuat indeks perawi. Muat ulang halaman.</div>';
    });
    return;
  }

  // Kanonikasi role tampilan (role aneh dari data mentah → kategori ilmiah)
  const canonRole = (r, bioInfo) => {
    const m = {
      "Muballigh Al-Wahyu": "Nabi", "Ummul Mukminin": "Sahabat",
      "Sahabi (paman Harb)": "Sahabat", "sumber dari Nabi": "Sahabat",
      "Tab'i": "Tabi'in", "Tsiqah": "Rawi", "Muḥaddith": "Rawi",
      "Muhaddits": "Rawi", "Mubham": "Rawi", "Maula Mughirah": "Rawi",
      "Mawla Ibnu Abbas": "Rawi", "Mukatib Ummu Salamah": "Rawi",
      "Murid (Rawī)": "Rawi", "Syuyukh Imam Bukhari": "Rawi",
      "Syuyukh al-Bukhari": "Rawi", "Syuyukh Muslim": "Rawi",
      "Syuyukh al-Bukhari wa Muslim": "Rawi", "Syuyukh al-Tirmidzi & Abu Dawud": "Rawi",
      "Mukhrij's Shaykh": "Rawi", "Sheikh al-Imam Muslim": "Rawi",
      "Tab'ut Tabi'in": "Tabi'ut Tabi'in",
    };
    let out = m[r] || r || 'Rawi';
    if (out === 'Rawi' && bioInfo && /shahabat|sahabat|ummul mukminin/i.test(String(bioInfo.generasi || ''))) {
      out = 'Sahabat';
    }
    return out;
  };

  const allEntries = Object.entries(RAWI_INDEX);
  const KINSHIP_ONLY = /^(ayahnya|ayahku|bapaknya|bapakku|ibunya|kakeknya|neneknya|pamannya|saudaranya|anak saudaraku)$/i;
  const namedEntries = allEntries.filter(([k, v]) => !KINSHIP_ONLY.test(String(v[0] || k).trim()));
  let list = rawiSearchQ ? allEntries : namedEntries;
  if (rawiFilter !== 'all') {
    list = list.filter(([, v]) => {
      const b = (typeof findBio === 'function') ? findBio(v[0] || '') : null;
      return canonRole(v[1], b) === rawiFilter;
    });
  }
  const bookFilter = (document.getElementById('rawi-book-select') || {}).value || 'all';
  if (bookFilter !== 'all') {
    list = list.filter(([, v]) => Array.isArray(v[3]) && v[3].includes(bookFilter));
  }
  const credFilter = (document.getElementById('rawi-cred-select') || {}).value || 'all';
  if (credFilter !== 'all') {
    list = list.filter(([k, v]) => {
      const b = typeof findBio === 'function' ? findBio(v[0] || k, null, null) : null;
      const pen = String((b && (b.penilaian || b.jarh)) || '').toLowerCase();
      if (credFilter === 'tsiqah') return /tsiqah|thiqah|tsabat|hujjah|imam|amirul mu|shahabat|udul|ثقة|حجة|ثبت/.test(pen);
      if (credFilter === 'shaduq') return /shaduq|saduq|ṣadūq|hasan|la ba.?sa|jujur|صدوق|لا بأس/.test(pen);
      if (credFilter === 'dhaif') return /dha.?if|da.?if|ḍa.?īf|layyin|matruk|majhul|munkar|lemah|ضعيف|لين|متروك|مجهول|منكر/.test(pen);
      return true;
    });
  }
  if (rawiSearchQ) {
    const normRawiStr = (s) => String(s || '')
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[‘’'`ʻʿʾ-]/g, ' ')
      .replace(/\b(ibn|ibnu)\b/g, 'bin')
      .replace(/ay/g, 'ai').replace(/aw/g, 'au').replace(/ou/g, 'u')
      .replace(/sy/g, 'sh').replace(/th/g, 'ts').replace(/dh/g, 'dz')
      .replace(/kh/g, 'k').replace(/gh/g, 'g')
      .replace(/([a-z])\1+/g, '$1')
      .replace(/\s+/g, ' ').trim();
    const normQ = normRawiStr(rawiSearchQ);
    const qTokens = normQ.split(' ').filter(w => w.length >= 3 && !['bin', 'abu', 'abi', 'al', 'an', 'as', 'ar', 'ash', 'adh', 'ath'].includes(w));
    list = list.filter(([k, v]) => {
      const nm = (v[0] || k).toLowerCase();
      if (nm.includes(rawiSearchQ) || k.toLowerCase().includes(rawiSearchQ)) return true;
      const nNm = normRawiStr(v[0] || k);
      const nKey = normRawiStr(k);
      if (nNm.includes(normQ) || nKey.includes(normQ)) return true;
      if (qTokens.length >= 2) {
        return qTokens.slice(0, 2).every(t => nNm.includes(t) || nKey.includes(t));
      }
      if (qTokens.length === 1 && (nNm.includes(qTokens[0]) || nKey.includes(qTokens[0]))) return true;
      return false;
    });
  }
  // Sort by frequency desc or A-Z (demote generic kinship-only labels below named narrators)
  const sortMode = (document.getElementById('rawi-sort-select') || {}).value || 'freq';
  const FRAG_RE = /^(bekas budak|mantan budak|kakekku |nenekku |saudaranya |pamannya |ibu dari |ayah dari |orang dari )/i;
  if (sortMode === 'az') {
    list.sort((a, b) => String(a[1][0] || a[0]).localeCompare(String(b[1][0] || b[0]), 'id'));
  } else {
    list.sort((a, b) => {
      const aName = String(a[1][0] || a[0]).trim();
      const bName = String(b[1][0] || b[0]).trim();
      const aKin = (KINSHIP_ONLY.test(aName) || FRAG_RE.test(aName)) ? 1 : 0;
      const bKin = (KINSHIP_ONLY.test(bName) || FRAG_RE.test(bName)) ? 1 : 0;
      if (aKin !== bKin) return aKin - bKin;
      return (b[1][2] || 0) - (a[1][2] || 0);
    });
  }
  const top = list.slice(0, rawiExplorerLimit);

  // Update label chip "Semua (N)" & subjudul header dinamis agar konsisten
  const totalNamedStr = namedEntries.length.toLocaleString('id-ID');
  const allChip = document.querySelector('.rawi-filter-chip[data-filter="all"]');
  if (allChip) allChip.textContent = `Semua (${totalNamedStr})`;
  const rawiSubCountEl = document.getElementById('rawi-total-count');
  if (rawiSubCountEl) rawiSubCountEl.textContent = totalNamedStr;

  let html = `<div style="margin-bottom:0.75rem; font-size:12px; color:var(--studio-muted);">Menampilkan ${Math.min(top.length, list.length).toLocaleString('id-ID')} dari ${list.length.toLocaleString('id-ID')} perawi${rawiFilter !== 'all' ? ' (filter: ' + rawiFilter + ')' : ''}</div>`;
  if (!top.length) {
    html += '<div style="text-align:center; padding:2.5rem 1rem; color:var(--studio-muted);">Tidak ada perawi cocok.</div>';
  } else {
    html += '<div class="rawi-grid">';
    for (const [k, v] of top) {
      let name = v[0] || k;
      if (name === 'Bapakku' || k === 'Bapakku') name = 'Abī (Ayah Rawī)';
      const bioInfo = (typeof findBio === 'function') ? findBio(name) : null;
      const role = canonRole(v[1] || '', bioInfo);
      const cnt = v[2] || 0;
      const books = v[3] || [];
      const grades = v[4] || [0,0,0,0];
      const roleCls = role.toLowerCase().replace(/[^a-z]/g, '');
      const fmtG = n => (n >= 1000 ? (n / 1000).toFixed(1).replace('.0', '') + 'rb' : String(n || 0));
      const arNameRaw = bioInfo && bioInfo.nama_ar ? String(bioInfo.nama_ar).trim() : '';
      const arNameCut = arNameRaw.split(/\s+وقيل|\s*[،;؛]/)[0].trim();
      const arName = arNameCut.length > 36 ? arNameCut.slice(0, 36).trim() + '…' : arNameCut;
      const wafatShort = bioInfo && bioInfo.wafat && !/tidak diketahui/i.test(bioInfo.wafat)
        ? String(bioInfo.wafat).split('(')[0].trim()
        : '';
      html += `
        <div class="rawi-card" onclick="openRawiProfile('${encodeURIComponent(k)}')">
          <div class="rawi-card-top">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
              <div class="rawi-card-name">${escapeHtml(name)}</div>
              ${arName ? `<div class="arabic" dir="rtl" style="font-size:13.5px;color:var(--studio-accent);line-height:1.4;text-align:right;flex-shrink:0;max-width:44%;">${escapeHtml(arName)}</div>` : ''}
            </div>
            <div class="rawi-card-meta">
              <span class="rawi-tabaqah-badge tabaqah-${roleCls}">${escapeHtml(role || 'Perawi')}</span>
              <span class="rawi-dot">·</span>
              <span class="rawi-count">${cnt.toLocaleString('id-ID')} riwayat</span>
              ${wafatShort ? `<span class="rawi-dot">·</span><span class="rawi-count">w. ${escapeHtml(wafatShort)}</span>` : ''}
            </div>
          </div>
          <div class="rawi-books-wrap">
            ${(books || []).map(b => `<span class="rawi-book-tag">${escapeHtml(b)}</span>`).join('')}
          </div>
        </div>`;
    }
    html += '</div>';

    if (list.length > rawiExplorerLimit) {
      const remaining = list.length - rawiExplorerLimit;
      html += `
        <div style="text-align: center; margin: 2rem 0;">
          <button type="button" class="export-btn" style="min-height: 44px; padding: 10px 24px; font-weight: 700; border: 1px solid var(--studio-border); background: var(--studio-surface); color: var(--studio-primary); cursor: pointer; border-radius: var(--radius-md);" onclick="loadMoreRawiExplorer()">
            Muat 60 Perawi Berikutnya (${remaining.toLocaleString('id-ID')} perawi tersisa)
          </button>
        </div>
      `;
    }
  }
  container.innerHTML = html;
}

function loadMoreRawiExplorer() {
  rawiExplorerLimit += 60;
  renderRawiExplorer();
}

function filterRawiExplorer(f, el) {
  rawiFilter = f;
  rawiExplorerLimit = 60;
  document.querySelectorAll('.rawi-filter-chip').forEach(c => c.classList.remove('active'));
  if (el) el.classList.add('active');
  renderRawiExplorer();
}

function openRawiProfile(keyEnc) {
  const key = decodeURIComponent(keyEnc);
  if (!RAWI_INDEX || !RAWI_INDEX[key]) return;
  const v = RAWI_INDEX[key];
  const name = v[0] || key;
  const canonRole = (r) => {
    const m = {
      "Muballigh Al-Wahyu": "Nabi", "Ummul Mukminin": "Sahabat",
      "Sahabi (paman Harb)": "Sahabat", "sumber dari Nabi": "Sahabat",
      "Tab'i": "Tabi'in", "Tsiqah": "Rawi", "Muḥaddith": "Rawi",
      "Muhaddits": "Rawi", "Mubham": "Rawi", "Maula Mughirah": "Rawi",
      "Mawla Ibnu Abbas": "Rawi", "Mukatib Ummu Salamah": "Rawi",
      "Murid (Rawī)": "Rawi", "Syuyukh Imam Bukhari": "Rawi",
      "Syuyukh al-Bukhari": "Rawi", "Syuyukh Muslim": "Rawi",
      "Syuyukh al-Bukhari wa Muslim": "Rawi", "Syuyukh al-Tirmidzi & Abu Dawud": "Rawi",
      "Mukhrij's Shaykh": "Rawi", "Sheikh al-Imam Muslim": "Rawi",
      "Tab'ut Tabi'in": "Tabi'ut Tabi'in",
    };
    return m[r] || r || 'Perawi';
  };
  const role = canonRole(v[1]);
  const cnt = v[2] || 0;
  const books = v[3] || [];
  const grades = v[4] || [0,0,0,0];
  const ids = v[5] || [];

  const credSummaryText = role === 'Nabi'
    ? 'Ma‘ṣūm · Sumber risālah'
    : role === 'Sahabat'
      ? '‘Udūl · Generasi Sahabat'
      : 'Rijāl al-Ḥadīts';

  let html = `
    <div class="rawi-profile" style="padding: 0;">
      <div style="display:flex; align-items:flex-start; gap:14px; margin-bottom:1rem;">
        <div class="rawi-tabaqah-avatar" style="width:40px; height:40px; border-radius: var(--radius-md); background:var(--studio-accent-subtle); border:1px solid var(--studio-accent-border); display:flex; align-items:center; justify-content:center; font-family:'Amiri', serif; font-size:16px; color:var(--studio-accent); font-weight:700; flex-shrink:0;">
          ${role === 'Nabi' ? 'رسول' : role === 'Sahabat' ? 'صح' : 'رو'}
        </div>
        <div style="flex:1; min-width:0;">
          <div style="font-size:16px; font-weight:700; color:var(--studio-primary); line-height:1.35;">${escapeHtml(name)}</div>
          <div style="font-size:12.5px; color:var(--studio-muted); margin-top:4px; display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
            <span class="rawi-tabaqah-badge tabaqah-${role.toLowerCase().replace(/[^a-z]/g, '')}">${role}</span>
            <span>·</span>
            <span>${credSummaryText}</span>
          </div>
        </div>
        <button onclick="closeRawiProfile()" style="background:none; border:none; font-size:18px; cursor:pointer; color:var(--studio-muted); padding:4px;" aria-label="Tutup Profil Perawi">✕</button>
      </div>
      <div id="rawi-bio-section" style="margin-bottom:1rem;"></div>
      <div id="rawi-jarh-action-section"></div>
      ${ids.length ? `
        <details class="rawi-hadith-collapse" style="border-top:1px solid var(--studio-border); padding-top:10px; margin-top:6px;" ontoggle="if(this.open && !this.dataset.loaded){this.dataset.loaded='1'; loadRawiProfileHadiths(window._pendingRawiIds||[], window._pendingRawiName||'');}">
          <summary style="cursor:pointer; font-size:12.5px; font-weight:600; color:var(--studio-secondary); list-style:none; display:flex; align-items:center; justify-content:space-between;">
            <span>Lihat sampel hadis di korpus (${ids.length})</span>
            <span style="font-size:11px; color:var(--studio-accent);">Buka ▾</span>
          </summary>
          <div id="rawi-profile-hadith-list" style="display:flex; flex-direction:column; gap:6px; margin-top:10px;"></div>
          <div id="rawi-profile-loading" style="text-align:center; color:var(--studio-muted); font-size:13px; padding:0.75rem;">Memuat sampel riwayat…</div>
        </details>
      ` : ''}
    </div>`;
  window._pendingRawiIds = ids;
  window._pendingRawiName = name;
  const overlay = document.getElementById('rawi-profile-overlay');
  overlay.innerHTML = `<div class="modal-backdrop" onclick="closeRawiProfile()" style="position:fixed; inset:0; background:rgba(0,0,0,0.45); z-index:9998;"></div><div class="rawi-profile-modal" role="dialog" aria-modal="true" aria-label="Profil Perawi" style="position:fixed; top:50%; left:50%; transform:translate(-50%,-50%); z-index:9999; width:min(640px,92vw); max-height:82vh; overflow-y:auto; background:var(--studio-surface); border-radius: var(--radius-xl); padding:20px; box-shadow:0 12px 40px rgba(0,0,0,.3); border:1px solid var(--studio-border);">${html}</div>`;
  overlay.style.display = 'block';
  renderRawiBio(name);
  const bioMatch = (typeof findBio === 'function') ? findBio(name) : null;
  fetchRawiJarhData(name, (bioMatch && bioMatch.nama_ar) || '', (bioMatch && bioMatch.harf_id) || null).then(turats => {
    const actSec = document.getElementById('rawi-jarh-action-section');
    if (actSec && turats) {
      const jCount = (turats.jarh || []).length;
      const gCount = (turats.guru || []).length;
      const hid = turats.harf_id ? String(turats.harf_id) : '';
      actSec.innerHTML = `
        <button type="button" class="export-btn" style="width: 100%; margin-bottom: 1.25rem; min-height: 42px; display: flex; align-items: center; justify-content: center; gap: 8px; background: var(--studio-accent-subtle); border-color: var(--studio-accent-border); color: var(--studio-accent); font-weight: 700; cursor: pointer;" onclick="closeRawiProfile(); showRawiDetail('${escapeJsString(name)}', '${escapeJsString(turats.nama_ar || '')}', '${escapeJsString(role)}', '${escapeJsString(v[1] || '')}', '${escapeJsString(hid)}');">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          Buka Jarh wa Ta'dil Turats (${jCount} Riwayat Naqd) & Guru (${gCount})
        </button>
      `;
    }
  });

}

function findBio(nameTr, nameAr = null, harfId = null) {
  if (!nameTr && !nameAr && !harfId) return null;
  const bios = RAWI_BIOS || (typeof window !== 'undefined' && (window.RAWI_BIOS || window.RAWI_BIOS_DATA)) || {};
  if (!RAWI_BIOS_INDEXED && Object.keys(bios).length > 0) {
    buildRawiBiosIndex();
  }

  const normKey = s => (s || '').toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ').normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
  const normAr = s => {
    if (!s) return "";
    return s.replace(/[\u064B-\u065F\u0670]/g, '')
            .replace(/[إأآ]/g, 'ا')
            .replace(/ى/g, 'ي')
            .replace(/ة/g, 'ه')
            .replace(/\s+/g, ' ').trim();
  };
  const normLat = s => {
    if (!s) return "";
    let t = s.toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ');
    t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    t = t.replace(/\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b/g, ' ');
    return t.replace(/\s+/g, '').trim();
  };

  const nAlias = normKey(nameTr || '');
  const arAlias = (nameAr || '').trim();

  // 0.0) Rasulullah ﷺ Immune Profile (Kekebalan Mutlak dari salah mapping)
  if (nAlias.includes('nabi') || nAlias.includes('rasul') || nAlias.includes('sayyidul') || nAlias === 'muhammad saw' ||
      arAlias.includes('الرسول') || arAlias.includes('النبي') || arAlias.includes('محمد ﷺ') ||
      (nAlias === 'muhammad' && (nameTr.includes('ﷺ') || (nameAr && nameAr.includes('ﷺ'))))) {
    return {
      nama: "Muḥammad Rasūlullāh ﷺ",
      nama_ar: "الرسول محمد ﷺ",
      sebutan: "Sayyidul Anbiyā' wal Mursalīn, Khātamun Nabiyyīn, Muballigh Al-Waḥyu min Rabbil 'Ālamīn",
      generasi: "Rasūlullāh ﷺ (Pemberi Risālah / Ma'ṣūm)",
      guru: "Wahyu dari Allāh Subḥānahu wa Ta'ālā melalui Malaikat Jibrīl 'alaihissalām",
      murid: "Seluruh Shahabat Raḍiyallāhu 'Anhum Ajma'īn",
      wafat: "11 H / 632 M (Madinah al-Munawwarah)",
      penilaian: "Ma'ṣūm (terjaga mutlak dari dosa, kedustaan, dan kekeliruan dalam menyampaikan risalah syariat)",
      peran: "Sumber as-Sunnah an-Nabawiyyah; teladan utama seluruh umat manusia",
      biografi: "Nabi Muhammad ﷺ adalah utusan Allah terakhir yang membawa risalah Islam sebagai rahmat bagi semesta alam. Seluruh ucapan, perbuatan, dan ketetapan beliau merupakan sumber hukum kedua setelah Al-Qur'an."
    };
  }

  // 0.1) Mālik ibn al-Ḥuwayrīts (Sahabat pembeda dari Mālik ibn Anas Tabi'ut Tabi'in)
  if (nAlias.includes('huwayrits') || nAlias.includes('huwayrith')) {
    return {
      nama: "Mālik ibn al-Ḥuwayrīts al-Laythī",
      nama_ar: "مالك بن الحويرث",
      sebutan: "Mālik ibn al-Ḥuwayrīts al-Laythī al-Kinānī (Abū Sulaymān)",
      generasi: "Shahabat Nabi ﷺ",
      guru: "Nabi Muḥammad ﷺ",
      murid: "Abū Qilābah al-Jarmī, Khālid al-Ḥadhdhā', 'Amr ibn Salamah",
      wafat: "74 H / 693 M (Bashrah)",
      penilaian: "Shahabat Nabi ﷺ (Kulluhum 'Udūl - seluruh sahabat adil menurut kesepakatan Ahlus Sunnah)",
      peran: "Perawi hadits kaifiyat shalat: 'Ṣallū kamā ra'aytumūnī uṣallī' (Ṣaḥīḥ al-Bukhārī #5812 / 6008)"
    };
  }

  // 0.2) 9 Imam Penyusun Kitab (Mushannif / Mukharrij) — pastikan profil lengkap selalu ditemukan
  const IMAM_BIOS_FALLBACK = [
    {
      re: /\bbukh[aā]r[iī]\b|البخاري/,
      key: "Muḥammad ibn Ismā'īl al-Bukhārī",
      def: {
        harf_id: 5495, nama: "Muḥammad ibn Ismā‘īl al-Bukhārī", nama_ar: "محمد بن إسماعيل البخاري",
        sebutan: "Abū ‘Abdillāh Muḥammad ibn Ismā‘īl ibn Ibrāhīm ibn al-Mughīrah al-Ju‘fī al-Bukhārī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "256 H / 870 M", kota: "Bukhara / Khartank (Samarqand)",
        penilaian: "Amīrul Mu’minīn fil-Ḥadīts; Tsiqah Ḥāfiẓ; disepakati keagungan dan kehati-hatiannya dalam hadis",
        peran: "Penyusun al-Jāmi‘ al-Ṣaḥīḥ (Ṣaḥīḥ al-Bukhārī), kitab hadis paling sahih setelah Al-Qur'an"
      }
    },
    {
      re: /\bmuslim\b|مسلم/,
      exclude: /zuhri|الزهري|makhzum|قشيري.*غير/,
      key: "Muslim ibn al-Ḥajjāj",
      def: {
        harf_id: 6116, nama: "Muslim ibn al-Ḥajjāj al-Qushayrī", nama_ar: "مسلم بن الحجاج القشيري النيسابوري",
        sebutan: "Abū al-Ḥusayn Muslim ibn al-Ḥajjāj ibn Muslim al-Qushayrī an-Naysābūrī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "261 H / 875 M", kota: "Naisabur (Khurasan)",
        penilaian: "Imām Ḥāfiẓ Tsiqah; disepakati keunggulan dan ketelitiannya dalam ilmu rijāl serta penyusunan sanad",
        peran: "Penyusun al-Musnad aṣ-Ṣaḥīḥ (Ṣaḥīḥ Muslim), salah satu dari dua kitab tersahih (Ṣaḥīḥayn)"
      }
    },
    {
      re: /\btirmidh[iī]\b|\btirmidz[iī]\b|الترمذي/,
      key: "Muḥammad ibn ʿĪsā al-Tirmidhī",
      def: {
        harf_id: 10859, nama: "Muḥammad ibn ‘Īsā at-Tirmidhī", nama_ar: "محمد بن عيسى الترمذي",
        sebutan: "Abū ‘Īsā Muḥammad ibn ‘Īsā ibn Sawrah as-Sulamī at-Tirmidhī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "279 H / 892 M", kota: "Tirmidz",
        penilaian: "Tsiqah Ḥāfiẓ; disebut al-Amīn aṣ-Ṣādiq oleh Ibn Ḥibbān; imam dalam ilmu ‘ilal dan fikih hadis",
        peran: "Penyusun al-Jāmi‘ al-Mukhtaṣar (Jāmi‘ at-Tirmidhī / Sunan at-Tirmidhī)"
      }
    },
    {
      re: /\bab[uū]\s*d[aā]w[uū]d\b|\babi\s*dawud\b|\bsijist[aā]n[iī]\b|أبو داود|السجستاني/,
      exclude: /tayalis|طيالسي|hafari|حفري|mazini|مازني|sulaiman/,
      key: "Abū Dāwūd al-Sijistānī",
      def: {
        harf_id: 2577, nama: "Abū Dāwūd as-Sijistānī", nama_ar: "أبو داود سليمان بن الأشعث السجستاني",
        sebutan: "Abū Dāwūd Sulaymān ibn al-Asy‘ats al-Azdī as-Sijistānī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "275 H / 889 M", kota: "Basrah",
        penilaian: "Tsiqah Ḥāfiẓ Tsabat Ḥujjah Imām (Taqrībut Tahdhīb & al-Kāsyif)",
        peran: "Penyusun Kitab as-Sunan (Sunan Abī Dāwūd), rujukan utama hadis-hadis hukum"
      }
    },
    {
      re: /\bnas[aā][’'ʾ]?[iī]\b|النسائي/,
      key: "Aḥmad ibn Shuʿayb al-Nasāʾī",
      def: {
        harf_id: 9712, nama: "Aḥmad ibn Syu‘ayb an-Nasā’ī", nama_ar: "أحمد بن شعيب النسائي",
        sebutan: "Abū ‘Abdirraḥmān Aḥmad ibn Syu‘ayb ibn ‘Alī al-Khurāsānī an-Nasā’ī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "303 H / 915 M", kota: "Ramlah / Makkah",
        penilaian: "Imām Ḥāfiẓ Tsiqah Tsabat; kritikus perawi yang sangat ketat syaratnya",
        peran: "Penyusun as-Sunan aṣ-Ṣughrā (al-Mujtabā / Sunan an-Nasā’ī) dan as-Sunan al-Kubrā"
      }
    },
    {
      re: /\bibn\s*m[aā]jah\b|\bibnu\s*majah\b|ابن ماجه/,
      key: "Ibn Mājah",
      def: {
        harf_id: 10935, nama: "Muḥammad ibn Yazīd Ibn Mājah", nama_ar: "محمد بن يزيد ابن ماجه القزويني",
        sebutan: "Abū ‘Abdillāh Muḥammad ibn Yazīd ar-Raba‘ī al-Qazwīnī (Ibn Mājah)",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "273 H / 887 M", kota: "Qazwin",
        penilaian: "Ḥāfiẓ Kabīr Nāqid Ṣādiq; salah satu imam besar penyusun Kutubus Sittah",
        peran: "Penyusun Kitab as-Sunan (Sunan Ibn Mājah)"
      }
    },
    {
      re: /\bd[aā]rim[iī]\b|الدارمي/,
      key: "'Abdullah bin 'Abdur Rahman Ad Darimi",
      def: {
        harf_id: 3741, nama: "‘Abdullāh ibn ‘Abdirraḥmān ad-Dārimī", nama_ar: "عبد الله بن عبد الرحمن الدارمي السمرقندي",
        sebutan: "Abū Muḥammad ‘Abdullāh ibn ‘Abdirraḥmān ibn al-Faḍl ad-Dārimī at-Tamīmī as-Samarqandī",
        generasi: "Ulama Pentakhrij (Mushannif Kutubut Tis‘ah)", wafat: "255 H / 869 M", kota: "Samarqand",
        penilaian: "Imām Ḥāfiẓ Tsiqah Rabbānī; guru bagi Imam Muslim, Abū Dāwūd, dan at-Tirmidhī",
        peran: "Penyusun al-Musnad al-Jāmi‘ (Sunan ad-Dārimī)"
      }
    }
  ];
  const combinedImamQ = `${nAlias} ${arAlias}`.toLowerCase();
  const isMushannifQuery = Number(harfId) > 0 && [5495, 6116, 10859, 2577, 9712, 10935, 3741].includes(Number(harfId));
  if (isMushannifQuery || /\bim[aā]m\b|\bṣaḥīḥ\b|\bsahih\b|\bsunan\b|\bjāmi\b|\bjami\b|الإمام/.test(combinedImamQ) || ['bukhari', 'muslim', 'at-tirmidzi', 'at-tirmidhi', 'abu dawud', 'an-nasai', 'ibn majah', 'ad-darimi'].includes(nAlias)) {
    for (const im of IMAM_BIOS_FALLBACK) {
      if ((harfId && Number(harfId) === im.def.harf_id) || (im.re.test(combinedImamQ) && !(im.exclude && im.exclude.test(combinedImamQ)))) {
        const baseBio = bios[im.key] || {};
        const merged = { ...im.def, ...baseBio };
        if (!merged.nama_ar) merged.nama_ar = im.def.nama_ar;
        if (!merged.harf_id) merged.harf_id = im.def.harf_id;
        if (!merged.kota) merged.kota = im.def.kota;
        if (!merged.wafat || /Masa Periwayatan/i.test(merged.wafat)) merged.wafat = im.def.wafat;
        if (!merged.penilaian || /Tercatat dalam silsilah/i.test(merged.penilaian)) merged.penilaian = im.def.penilaian;
        if (!merged.peran || merged.peran === 'Perawi Hadis') merged.peran = im.def.peran;
        if (!merged.sebutan) merged.sebutan = im.def.sebutan;
        return merged;
      }
    }
  }

  // 1) Lookup by harfId if provided
  if (harfId && BIOS_BY_HARF.has(String(harfId))) {
    return BIOS_BY_HARF.get(String(harfId));
  }

  // 2) Exact key match
  if (nameTr && bios[nameTr]) return bios[nameTr];
  if (nameAr && bios[nameAr]) return bios[nameAr];

  // 3) Normalized Arabic lookup
  if (nameAr) {
    const nar = normAr(nameAr);
    if (BIOS_BY_AR.has(nar)) return BIOS_BY_AR.get(nar);
  }

  // 4) Normalized Latin lookup
  if (nameTr) {
    const nlat = normLat(nameTr);
    if (BIOS_BY_LAT.has(nlat)) return BIOS_BY_LAT.get(nlat);
  }

  // 5) Canonical Aliases
  const ALIAS = {
    'abu bakr': "Abū Bakr aṣ-Ṣiddīq",
    'abu bakar': "Abū Bakr aṣ-Ṣiddīq",
    'abu bakar ash-shiddiq': "Abū Bakr aṣ-Ṣiddīq",
    'umar bin khattab': "‘Umar ibn al-Khaṭṭāb",
    'umar bin al-khattab': "‘Umar ibn al-Khaṭṭāb",
    'umar ibn al-khattab': "‘Umar ibn al-Khaṭṭāb",
    'utsman bin affan': "‘Uthmān ibn ‘Affān",
    'ali bin abi thalib': "‘Alī ibn Abī Ṭālib",
    'ali ibn abi talib': "‘Alī ibn Abī Ṭālib",
    'ibnu abbas': "‘Abdullāh ibn ‘Abbās",
    'abdullah bin abbas': "‘Abdullāh ibn ‘Abbās",
    'ibnu umar': "'Abd Allāh ibn 'Umar",
    'abdullah bin umar': "'Abd Allāh ibn 'Umar",
    'abu hurairah': "Abū Hurayrah",
    'abu hurayrah': "Abū Hurayrah",
    'aisyah': "'Ā'ishah bint Abī Bakr",
    'aishah': "'Ā'ishah bint Abī Bakr",
    'aisha': "'Ā'ishah bint Abī Bakr",
    'anas bin malik': "Anas ibn Mālik",
    'anas ibn malik': "Anas ibn Mālik",
    'bukhari': "Muḥammad ibn Ismā'īl al-Bukhārī",
    'al-bukhari': "Muḥammad ibn Ismā'īl al-Bukhārī",
    'imam bukhari': "Muḥammad ibn Ismā'īl al-Bukhārī",
    'muslim': "Muslim ibn al-Ḥajjāj",
    'imam muslim': "Muslim ibn al-Ḥajjāj",
    'abudawud': "Abū Dāwud al-Sijistānī",
    'abu dawud': "Abū Dāwud al-Sijistānī",
    'tirmidzi': "Muḥammad ibn ʿĪsā al-Tirmidhī",
    'tirmidhi': "Muḥammad ibn ʿĪsā al-Tirmidhī",
    'nasai': "Aḥmad ibn Shuʿayb al-Nasāʾī",
    'ibnu majah': "Ibn Mājah",
    'ibn majah': "Ibn Mājah",
    'ibnu main': "Yaḥyá ibn Ma'īn",
    'yahya bin main': "Yaḥyá ibn Ma'īn",
    'imam malik': "Mālik ibn Anas",
    'malik bin anas': "Mālik ibn Anas",
    'ahmad bin hanbal': "Aḥmad ibn Ḥanbal",
    'imam ahmad': "Aḥmad ibn Ḥanbal",
    'imam syafii': "al-Shāfiʻī",
    'imam syafi\'i': "al-Shāfiʻī",
    'asy-syafii': "al-Shāfiʻī"
  };

  for (const [aKey, fullKey] of Object.entries(ALIAS)) {
    if (aKey.includes('malik') && (nAlias.includes('huwayrits') || nAlias.includes('huwayrith'))) continue;
    if (normKey(aKey) === nAlias || (nAlias.includes(normKey(aKey)) && normKey(aKey).length >= 6)) {
      if (bios[fullKey]) return bios[fullKey];
    }
  }

  // 6) Distinctive words fuzzy match
  const STOPWORDS = new Set(['muhammad', 'ahmad', 'bin', 'ibn', 'ibnu', 'binti', 'bnt', 'abu', 'abi', 'al', 'an', 'dan', 'imam', 'al-imam']);
  const words = (nameTr || '').toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ').split(/\s+/).filter(w => w.length >= 4 && !STOPWORDS.has(w));
  if (words.length > 0) {
    let best = null, bestScore = 0;
    for (const key of Object.keys(bios)) {
      const kWords = key.toLowerCase().replace(/['’ʿʾ`‘\-]/g, ' ').split(/\s+/);
      const hit = words.filter(w => kWords.includes(w)).length;
      if (hit > bestScore) {
        bestScore = hit;
        best = bios[key];
      }
    }
    if (bestScore >= 2 || (bestScore === 1 && words.length === 1 && bestScore >= words.length)) {
      return best;
    }
  }

  return null;
}

function renderRawiBio(nama) {
  const sec = document.getElementById('rawi-bio-section');
  if (!sec) return;
  try {
    ensureRawiBiosLoaded().then(() => {
      const b = findBio(nama);
      if (!b) {
        sec.innerHTML = '<div style="font-size:11px; color:var(--studio-muted); ">(Belum ada biografi otomatis untuk perawi ini)</div>';
        return;
      }
      if (b.raw) {
        sec.innerHTML = `<div style="font-size:13px; color:var(--studio-primary); line-height:1.6; background:var(--studio-accent-subtle); border:1px solid var(--studio-accent-subtle); border-radius: var(--radius-lg); padding:10px 12px;">${escapeHtml(String(b.raw))}</div>`;
        return;
      }
      if (b.error) {
        sec.innerHTML = '<div style="font-size:11px; color:var(--studio-muted); ">(Biografi gagal dimuat)</div>';
        return;
      }
      let bioHtml = `<div style="background:var(--studio-accent-subtle); border:1px solid var(--studio-accent-subtle); border-radius: var(--radius-lg); padding:12px 14px;">
        <div style="font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.5px; color:var(--studio-accent); margin-bottom:8px;">Tarājim ar-Rijāl (Biografi Perawi)</div>`;
      if (b.sebutan) bioHtml += `<div style="font-size:13px; color:var(--studio-primary); line-height:1.6; margin-bottom:8px;">${escapeHtml(String(b.sebutan))}</div>`;
      const rows = [
        ['Wafat', b.wafat],
        ['Generasi', b.generasi],
        ['Guru', b.guru],
        ['Murid', b.murid],
        ['Penilaian', b.penilaian],
        ['Peran', b.peran],
      ];
      const makeChainLinks = (val) => {
        const items = String(val || '').split(/[،,;·]+/).map(x => x.trim()).filter(Boolean);
        if (items.length <= 1 && String(val || '').length > 65) return escapeHtml(String(val));
        return items.map(nm => `<button type="button" class="rawi-chain-jump-btn" onclick="openRawiByName('${escapeJsString(nm)}')" title="Buka profil perawi ini">${escapeHtml(nm)}</button>`).join(' ');
      };
      bioHtml += rows.filter(r => r[1]).map(([lbl, val]) => {
        const valHtml = (lbl === 'Guru' || lbl === 'Murid') ? makeChainLinks(val) : escapeHtml(String(val));
        return `<div style="display:flex; gap:8px; margin-top:6px; font-size:12px; align-items:flex-start;"><span style="color:var(--studio-accent); font-weight:700; min-width:64px; flex-shrink:0;">${lbl}:</span><span style="color:var(--studio-secondary); line-height:1.55; flex:1; min-width:0;">${valHtml}</span></div>`;
      }).join('');
      bioHtml += `<div style="font-size:10px; color:var(--studio-muted); margin-top:8px;">Kompilasi ringkas bersumber dari Kutub ar-Rijāl (Tahdhīb al-Kamāl & Siyar A‘lām an-Nubalā’).</div></div>`;
      sec.innerHTML = bioHtml;
    }).catch(err => {
      console.warn('renderRawiBio async error:', err);
    });
  } catch (err) {
    console.warn('renderRawiBio sync error:', err);
  }
}

function closeRawiProfile() {
  const overlay = document.getElementById('rawi-profile-overlay');
  overlay.style.display = 'none';
  overlay.innerHTML = '';
}

function loadRawiProfileHadiths(ids, rawiName) {
  const listEl = document.getElementById('rawi-profile-hadith-list');
  const loadingEl = document.getElementById('rawi-profile-loading');
  if (!listEl) return;
  loadingEl.style.display = 'block';
  const chunkPromises = ids.slice(0, 40).map(id => {
    const ci = Math.floor((id - 1) / 500);
    const url = `${getAppRoot()}chunks/chunk_${ci}.json?v=355`;
    return fetch(url).then(r => r.json()).then(arr => {
      const found = arr.find(x => x.id === id);
      if (!found) return null;
      // field 'no' TIDAK ada di chunk — ambil dari mukhrij[0].no (fallback: id)
      const firstMk = (found.mukhrij && found.mukhrij[0]) ? found.mukhrij[0] : null;
      const noLabel = firstMk && firstMk.no ? firstMk.no : id;
      const bookLabel = firstMk ? (firstMk.n_translit || '') : '';
      return { id: found.id, no: noLabel, book: bookLabel, arabic: (found.arabic || '').slice(0, 90), status: found.status || '' };
    }).catch(() => null);
  });
  Promise.all(chunkPromises).then(items => {
    const valid = items.filter(Boolean);
    if (loadingEl) loadingEl.style.display = 'none';
    if (!listEl) return;
    if (!valid.length) {
      listEl.innerHTML = '<div style="color:var(--studio-muted); font-size:13px;">Tidak ada hadis ditemukan.</div>';
      return;
    }
    listEl.innerHTML = valid.map(it => `
      <div style="display:flex; align-items:center; gap:10px; padding:8px 10px; border-radius: var(--radius-md); border:1px solid var(--studio-border); cursor:pointer;" onclick="closeRawiProfile(); openHadithFromJelajah(${it.id}, true);">
        <div style="font-size:11px; color:var(--studio-muted); font-weight:700; min-width:32px;">No. ${escapeHtml(String(it.no ?? ''))}</div>
        <div style="flex:1; min-width:0;">
          <div style="font-size:11px; color:var(--studio-accent); font-weight:600; margin-bottom:2px;">${escapeHtml(it.book || '')}</div>
          <div style="font-size:12px; color:var(--studio-primary); direction:rtl; text-align:right; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(it.arabic || '')}</div>
        </div>
        <div style="font-size:10px; color:var(--studio-muted);">${escapeHtml(it.status || '')}</div>
      </div>`).join('');
  });
}

function getBookCoverUrl(bookName) {
  const map = {
    "Ṣaḥīḥ al-Bukhārī": "assets/covers/bukhari.jpg?v=355",
    "Ṣaḥīḥ Muslim": "assets/covers/muslim.jpg?v=355",
    "Sunan Abī Dāwud": "assets/covers/abidawud.jpg?v=355",
    "Jāmi‘ at-Tirmidhī": "assets/covers/tirmidzi.jpg?v=355",
    "Sunan an-Nasā’ī": "assets/covers/nasai.jpg?v=355",
    "Sunan Ibn Mājah": "assets/covers/ibnumajah.jpg?v=355",
    "Muwaṭṭa’ Mālik": "assets/covers/muwatta.jpg?v=355",
    "Musnad Aḥmad": "assets/covers/ahmad.jpg?v=355",
    "Sunan ad-Dārimī": "assets/covers/darimi.jpg?v=355"
  };
  return map[bookName] || "";
}

function renderJelajah() {
  const container = document.getElementById('jelajah-container');
  const globalHdr = document.getElementById('jelajah-global-header');
  if (!container) return;
  
  if (selectedBookName === null) {
    // Show global header when in books directory
    if (globalHdr) globalHdr.style.display = 'block';

    // Render Book Grid (Daftar Kitab) + distribusi derajat per kitab
    let html = '<div class="book-grid">';
    const arabicBookMap = {
      "Ṣaḥīḥ al-Bukhārī": "صحيح البخاري",
      "Ṣaḥīḥ Muslim": "صحيح مسلم",
      "Jāmi‘ at-Tirmidhī": "جامع الترمذي",
      "Sunan Abī Dāwud": "سنن أبي داود",
      "Sunan an-Nasā’ī": "سنن النسائي",
      "Sunan Ibn Mājah": "سنن ابن ماجه",
      "Musnad Aḥmad": "مسند أحمد",
      "Muwaṭṭa’ Mālik": "موطأ مالك",
      "Sunan ad-Dārimī": "سنن الدارمي"
    };

    const staticBooksFallback = [
      { name: "Ṣaḥīḥ al-Bukhārī", count: 7009 },
      { name: "Ṣaḥīḥ Muslim", count: 4930 },
      { name: "Sunan Abī Dāwud", count: 5274 },
      { name: "Jāmi‘ at-Tirmidhī", count: 3891 },
      { name: "Sunan an-Nasā’ī", count: 5662 },
      { name: "Sunan Ibn Mājah", count: 4341 },
      { name: "Muwaṭṭa’ Mālik", count: 1587 },
      { name: "Musnad Aḥmad", count: 4305 },
      { name: "Sunan ad-Dārimī", count: 2949 }
    ];

    const canonicalOrder = staticBooksFallback.map(b => b.name);
    const bookKeys = Object.keys(GROUPED_BOOKS).length > 0
      ? Object.keys(GROUPED_BOOKS).sort((a, b) => {
          const ia = canonicalOrder.indexOf(a);
          const ib = canonicalOrder.indexOf(b);
          return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
        })
      : canonicalOrder;

    bookKeys.forEach(bookName => {
      const list = GROUPED_BOOKS[bookName] || [];
      const escapedBookName = escapeJsString(bookName);
      const bookInfo = getBookInfo(bookName);
      const arTitle = arabicBookMap[bookName] || "";
      const fallbackEntry = staticBooksFallback.find(b => b.name === bookName);
      const countDisplay = (list.length > 0 ? list.length : (fallbackEntry ? fallbackEntry.count : 0)).toLocaleString('id-ID');
      
      // Hitung distribusi derajat bila data sudah termuat
      let gradeChips = '';
      if (list.length > 0) {
        let cS=0, cH=0, cD=0;
        list.forEach(item => {
          const ns = normalizeStatus(item.hadis && item.hadis.status);
          if (ns === 'sahih' || ns === 'hasan_sahih') cS++;
          else if (ns === 'hasan') cH++;
          else if (ns === 'dhaif' || ns === 'dhaif_jiddan' || ns === 'munkar') cD++;
        });
        gradeChips = `
          <div class="book-grade-chips">
            <span class="book-grade-chip sahih">Ṣaḥīḥ ${cS}</span>
            <span class="book-grade-chip hasan">Ḥasan ${cH}</span>
            <span class="book-grade-chip dhaif">Ḍa‘īf ${cD}</span>
          </div>
        `;
      } else {
        gradeChips = `
          <div class="book-grade-chips">
            <span class="book-grade-chip sahih">Kutubut Tis‘ah</span>
          </div>
        `;
      }
      
      const coverUrl = getBookCoverUrl(bookName);
      const coverEl = coverUrl
        ? `<div class="book-cover-thumb"><img src="${coverUrl}" alt="Sampul ${escapeHtml(bookName)}" loading="lazy" width="56" height="75"></div>`
        : `<div class="book-icon"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg></div>`;
      html += `
        <div class="book-card clickable" onclick="selectBook('${escapedBookName}')">
          <div>
            <div class="book-header-row">
              ${coverEl}
              <div class="book-meta">
                <div class="book-titles-row">
                  <div class="book-title">${bookName}</div>
                  ${arTitle ? `<div class="book-arabic-title">${arTitle}</div>` : ''}
                </div>
                <div class="book-count">${countDisplay} Hadis Terindeks</div>
              </div>
            </div>
            ${gradeChips}
            ${bookInfo ? `
              <div class="book-author">${escapeHtml(bookInfo.imam)} <span class="book-wafat">· ${escapeHtml(bookInfo.wafat)}</span></div>
              <div class="book-desc">${escapeHtml(bookInfo.desc)}</div>
            ` : ''}
          </div>
          <div class="book-card-action">
            Buka Koleksi Hadis
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" style="margin-inline-start: 4px;"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </div>
        </div>
      `;
    });
    html += '</div>';
    container.innerHTML = html;
  } else {
    // Hide generic page header when inside specific book to prevent clutter & cutting off
    if (globalHdr) globalHdr.style.display = 'none';

    // Render Book Detail View
    const list = GROUPED_BOOKS[selectedBookName] || [];
    const dBookInfo = getBookInfo(selectedBookName);
    const escapedBookName = escapeHtml(selectedBookName);

    container.innerHTML = `
      <div class="jelajah-book-nav">
        <button class="back-btn" onclick="backToBookGrid()">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          <span>Daftar Kitab</span>
        </button>
        <div class="book-nav-breadcrumb">
          <span class="breadcrumb-root" onclick="backToBookGrid()">Koleksi Kitab</span>
          <span class="breadcrumb-sep">/</span>
          <span class="breadcrumb-current">${escapedBookName}</span>
        </div>
      </div>

      <div class="book-detail-hero">
        <div class="book-detail-hero-flex">
          ${getBookCoverUrl(selectedBookName) ? `<div class="book-detail-cover"><img src="${getBookCoverUrl(selectedBookName)}" alt="Sampul ${escapedBookName}" width="72" height="96"></div>` : ''}
          <div class="book-detail-hero-content">
          <div class="book-detail-hero-badges">
            <span class="hero-badge-gold" style="white-space:nowrap;">Kutubut Tis‘ah</span>
            ${(() => {
        const staticBooksFallback = [
          { name: "Ṣaḥīḥ al-Bukhārī", count: 7009 },
          { name: "Ṣaḥīḥ Muslim", count: 4930 },
          { name: "Sunan Abī Dāwud", count: 5274 },
          { name: "Jāmi‘ at-Tirmidhī", count: 3891 },
          { name: "Sunan an-Nasā’ī", count: 5662 },
          { name: "Sunan Ibn Mājah", count: 4341 },
          { name: "Muwaṭṭa’ Mālik", count: 1587 },
          { name: "Musnad Aḥmad", count: 4305 },
          { name: "Sunan ad-Dārimī", count: 2949 }
        ];
        const fb = staticBooksFallback.find(b => b.name === selectedBookName);
        const finalCount = (list.length > 2 ? list.length : (fb ? fb.count : list.length));
        return `<span class="hero-badge-meta" id="book-filtered-count">${finalCount.toLocaleString('id-ID')} Hadis Terindeks</span>`;
      })()}
          </div>
          <h1 class="book-hero-title">${escapedBookName}</h1>
          ${dBookInfo ? `<p class="book-hero-author">Dihimpun oleh <strong>${escapeHtml(dBookInfo.imam)}</strong> · <span class="hero-wafat-pill">Wafat ${escapeHtml(dBookInfo.wafat)}</span></p>` : ''}
          </div>
        </div>
      </div>

      ${dBookInfo ? `
        <div class="mushannif-card">
          <div class="mushannif-card-header" onclick="toggleMushannifBio()">
            <div class="mushannif-header-left">
              <div class="mushannif-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
              </div>
              <div class="mushannif-card-title">Tarājim al-A’immah · Biografi Mushannif</div>
            </div>
            <button type="button" class="mushannif-toggle-btn" id="mushannif-toggle-btn">
              <span id="mushannif-toggle-txt">Detail Biografi</span>
              <svg id="mushannif-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>
            </button>
          </div>
          <div class="mushannif-card-sub" onclick="toggleMushannifBio()">${escapeHtml(dBookInfo.desc)}</div>
          <div id="mushannif-collapsible" style="display:none;" class="mushannif-collapsible">
            <div id="book-imam-bio"></div>
          </div>
        </div>
      ` : ''}

      <div class="jelajah-controls-card">
        <div class="book-view-toggle">
          <button id="btn-view-bab" class="book-toggle-btn ${currentBookViewMode === 'bab' ? 'active' : ''}" onclick="switchBookView('bab')">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"></line><line x1="8" y1="12" x2="21" y2="12"></line><line x1="8" y1="18" x2="21" y2="18"></line><line x1="3" y1="6" x2="3.01" y2="6"></line><line x1="3" y1="12" x2="3.01" y2="12"></line><line x1="3" y1="18" x2="3.01" y2="18"></line></svg>
            <span>Daftar Bab &amp; Kitab (Abwāb)</span>
          </button>
          <button id="btn-view-nomor" class="book-toggle-btn ${currentBookViewMode === 'nomor' ? 'active' : ''}" onclick="switchBookView('nomor')">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
            <span>Semua Nomor Hadis</span>
          </button>
        </div>
        <div class="book-search-container">
          <svg class="book-search-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" id="book-search-input" class="book-search-input" placeholder="Cari bab atau no. hadis..." value="${escapeHtml(bookSearchQuery)}" oninput="onBookSearchInput(this.value)">
          <button class="book-search-clear" id="book-search-clear-btn" onclick="clearBookSearch()" style="display: ${bookSearchQuery ? 'inline-flex' : 'none'};">✕</button>
        </div>
        <div class="book-grade-filter-row" id="book-grade-filter-row" style="display: ${currentBookViewMode === 'nomor' ? 'flex' : 'none'};">
          <button type="button" class="book-grade-chip ${currentBookGradeFilter === 'all' ? 'active' : ''}" onclick="setBookGradeFilter('all', this)">Semua</button>
          <button type="button" class="book-grade-chip ${currentBookGradeFilter === 'sahih' ? 'active' : ''}" onclick="setBookGradeFilter('sahih', this)">Ṣaḥīḥ</button>
          <button type="button" class="book-grade-chip ${currentBookGradeFilter === 'hasan' ? 'active' : ''}" onclick="setBookGradeFilter('hasan', this)">Ḥasan</button>
          <button type="button" class="book-grade-chip ${currentBookGradeFilter === 'dhaif' ? 'active' : ''}" onclick="setBookGradeFilter('dhaif', this)">Ḍa‘īf</button>
        </div>
      </div>

      <div id="book-bab-container" class="bab-list-container" style="display: ${currentBookViewMode === 'bab' ? 'block' : 'none'};">
        <!-- Rendered dynamically by renderBookBabView -->
      </div>
      <div class="hadith-num-grid" id="book-hadith-num-grid" style="display: ${currentBookViewMode === 'nomor' ? 'grid' : 'none'};">
        <!-- Rendered dynamically by filterBookHadiths -->
      </div>
    `;
    
    // Initial view rendering
    if (currentBookViewMode === 'bab') {
      renderBookBabView(bookSearchQuery);
    } else {
      filterBookHadiths(bookSearchQuery, true);
    }
    // Muat biografi imam penyusun (tarjim)
    renderBookImamBio(dBookInfo, selectedBookName);
  }
}

function toggleMushannifBio() {
  const coll = document.getElementById('mushannif-collapsible');
  const chevron = document.getElementById('mushannif-chevron');
  const txt = document.getElementById('mushannif-toggle-txt');
  if (!coll) return;
  const isHidden = (coll.style.display === 'none' || !coll.style.display);
  coll.style.display = isHidden ? 'block' : 'none';
  if (chevron) chevron.style.transform = isHidden ? 'rotate(180deg)' : 'rotate(0deg)';
  if (txt) txt.textContent = isHidden ? 'Tutup Biografi' : 'Detail Biografi';
}

function clearBookSearch() {
  const inp = document.getElementById('book-search-input');
  if (inp) {
    inp.value = '';
    onBookSearchInput('');
    inp.focus();
  }
}

function renderBookImamBio(dBookInfo, bookName) {
  if (!dBookInfo) return;
  const sec = document.getElementById('book-imam-bio');
  if (!sec) return;

  // 1. Prioritaskan render instan dari IMAM_PRESET_BIOS (0ms, tanpa unduh 10MB)
  let b = IMAM_PRESET_BIOS[bookName] || null;
  if (!b) {
    const normBName = (bookName || '').replace(/[-'’‘`]/g, '').trim();
    for (const [k, v] of Object.entries(IMAM_PRESET_BIOS)) {
      if (k.replace(/[-'’‘`]/g, '').trim() === normBName) {
        b = v;
        break;
      }
    }
  }

  const renderBioObj = (bioData) => {
    let html = `<div class="mushannif-bio-grid">`;
    if (bioData.sebutan) {
      html += `<div class="mushannif-bio-row full"><span class="mushannif-lbl">Gelar / Julukan</span><span class="mushannif-val">${escapeHtml(String(bioData.sebutan))}</span></div>`;
    }
    const rows = [
      ['Lahir', bioData.lahir],
      ['Wafat', bioData.wafat],
      ['Guru Utama', bioData.guru],
      ['Murid Terkemuka', bioData.murid],
      ['Penilaian Ulama', bioData.penilaian],
      ['Manhaj & Peran', bioData.peran]
    ];
    rows.filter(r => r[1]).forEach(([lbl, val]) => {
      html += `<div class="mushannif-bio-row"><span class="mushannif-lbl">${lbl}</span><span class="mushannif-val">${escapeHtml(String(val))}</span></div>`;
    });
    html += `</div>`;
    if (bioData.sumber) {
      html += `<div class="mushannif-source-note">Sumber rujukan: ${escapeHtml(String(bioData.sumber))}</div>`;
    } else {
      html += `<div class="mushannif-bio-footer">Kompilasi ringkas bersumber dari Kutub at-Tarājim wa ar-Rijāl.</div>`;
    }
    sec.innerHTML = html;
  };

  if (b) {
    renderBioObj(b);
    return;
  }

  // Fallback lazy load jika bukan Kutubut Tis'ah
  const imamName = dBookInfo.imam || '';
  const namesToTry = [imamName, bookName];
  try {
    ensureRawiBiosLoaded().then(() => {
      let bLazy = null;
      for (const n of namesToTry) {
        bLazy = findBio(n);
        if (bLazy) break;
      }
      if (!bLazy) { 
        sec.innerHTML = `<p style="font-size:13px; color:var(--studio-secondary); margin:0;">Biografi mendalam untuk mushannif ini sedang dilengkapi.</p>`; 
        return; 
      }
      renderBioObj(bLazy);
    }).catch(err => {
      console.warn('renderBookImamBio catch:', err);
    });
  } catch (err) {
    console.warn('renderBookImamBio sync error:', err);
  }
}

function escapeJsString(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/\\/g, "\\\\")
    .replace(/'/g, "\\'")
    .replace(/"/g, '\\"')
    .replace(/\r/g, "\\r")
    .replace(/\n/g, "\\n")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029")
    .replace(/</g, "\\x3c")
    .replace(/>/g, "\\x3e");
}

function selectBook(bookName) {
  selectedBookName = bookName;
  bookSearchQuery = "";
  // Inisialisasi daftar nomor hadis terfilter agar langsung siap di tab nomor
  try {
    filterBookHadiths('', true);
  } catch(e) {
    console.warn('filterBookHadiths err:', e);
  }
  try {
    renderJelajah();
  } catch(e) {
    console.warn('renderJelajah err:', e);
  }
  try {
    showPage('jelajah', true);
  } catch(e) {
    console.warn('showPage err:', e);
  }
  const kode = kitabKodeDari(bookName);
  if (kode) pushRoute('/kitab/' + kode);
}

// Aksesibilitas keyboard (WCAG 2.1.1): kartu kitab memakai role="button" sehingga
// wajib bisa diaktifkan dengan Enter maupun Space. Space di-`preventDefault()`
// agar halaman tidak ikut ter-scroll. Dipanggil dari atribut onkeydown kartu.
function kutubCardKeydown(event, bookName) {
  if (!event) return;
  if (event.key !== 'Enter' && event.key !== ' ' && event.key !== 'Spacebar') return;
  event.preventDefault();
  selectBook(bookName);
  showPage('jelajah', true);
}

function backToBookGrid() {
  selectedBookName = null;
  bookSearchQuery = "";
  renderJelajah();
  pushRoute('/jelajah');
}

function switchBookView(mode) {
  currentBookViewMode = mode;
  const btnBab = document.getElementById('btn-view-bab');
  const btnNomor = document.getElementById('btn-view-nomor');
  const babContainer = document.getElementById('book-bab-container');
  const numGrid = document.getElementById('book-hadith-num-grid');
  const gradeRow = document.getElementById('book-grade-filter-row');
  
  if (btnBab && btnNomor) {
    if (mode === 'bab') {
      btnBab.classList.add('active');
      btnNomor.classList.remove('active');
      if (babContainer) babContainer.style.display = 'block';
      if (numGrid) numGrid.style.display = 'none';
      if (gradeRow) gradeRow.style.display = 'none';
      renderBookBabView(bookSearchQuery);
    } else {
      btnNomor.classList.add('active');
      btnBab.classList.remove('active');
      if (babContainer) babContainer.style.display = 'none';
      if (numGrid) numGrid.style.display = 'grid';
      if (gradeRow) gradeRow.style.display = 'flex';
      filterBookHadiths(bookSearchQuery, true);
    }
  }
}

// Optimasi v129: debounce agar filter tidak jalan tiap ketikan (hemat CPU,
// terutama untuk daftar besar). 160ms cukup responsif namun ringan.
let _bookSearchTimer = 0;
function onBookSearchInput(value) {
  bookSearchQuery = value;
  const clearBtn = document.getElementById('book-search-clear-btn');
  if (clearBtn) clearBtn.style.display = value ? 'inline-flex' : 'none';

  if (_bookSearchTimer) clearTimeout(_bookSearchTimer);
  _bookSearchTimer = setTimeout(() => {
    _bookSearchTimer = 0;
    if (currentBookViewMode === 'bab') {
      renderBookBabView(bookSearchQuery);
    } else {
      filterBookHadiths(bookSearchQuery);
    }
  }, 160);
}

const BAB_BODY_CACHE = new Map();
function hydrateBabCardBody(body) {
  if (!body) return;
  const key = body.getAttribute('data-bab-key');
  if (key && BAB_BODY_CACHE.has(key)) {
    body.innerHTML = BAB_BODY_CACHE.get(key);
    body.removeAttribute('data-bab-key');
  }
}

function toggleBabCard(headerEl) {
  const card = headerEl.closest('.bab-kitab-card');
  if (!card) return;
  const body = card.querySelector('.bab-kitab-body');
  const chevron = card.querySelector('.bab-chevron');
  if (!body) return;
  const isHidden = (body.style.display === 'none' || !body.style.display);
  if (isHidden) hydrateBabCardBody(body);
  body.style.display = isHidden ? 'block' : 'none';
  if (chevron) chevron.style.transform = isHidden ? 'rotate(180deg)' : 'rotate(0deg)';
  card.classList.toggle('expanded', isHidden);
}

function toggleAllBabCards() {
  const cards = Array.from(document.querySelectorAll('#book-bab-container .bab-kitab-card'));
  if (!cards.length) return;
  const expandAll = cards.some(c => !c.classList.contains('expanded'));
  cards.forEach(card => {
    const body = card.querySelector('.bab-kitab-body');
    const chevron = card.querySelector('.bab-chevron');
    if (body) {
      if (expandAll) hydrateBabCardBody(body);
      body.style.display = expandAll ? 'block' : 'none';
    }
    if (chevron) chevron.style.transform = expandAll ? 'rotate(180deg)' : 'rotate(0deg)';
    card.classList.toggle('expanded', expandAll);
  });
}

function expandAllBabCards() {
  document.querySelectorAll('.bab-kitab-card').forEach(card => {
    const body = card.querySelector('.bab-kitab-body');
    const chevron = card.querySelector('.bab-chevron');
    if (body) {
      hydrateBabCardBody(body);
      body.style.display = 'block';
    }
    if (chevron) chevron.style.transform = 'rotate(180deg)';
    card.classList.add('expanded');
  });
}

function collapseAllBabCards() {
  document.querySelectorAll('.bab-kitab-card').forEach(card => {
    const body = card.querySelector('.bab-kitab-body');
    const chevron = card.querySelector('.bab-chevron');
    if (body) body.style.display = 'none';
    if (chevron) chevron.style.transform = 'rotate(0deg)';
    card.classList.remove('expanded');
  });
}

async function renderBookBabView(query = "") {
  const container = document.getElementById('book-bab-container');
  const countLabel = document.getElementById('book-filtered-count');
  if (!container || !selectedBookName) return;

  const kode = kitabKodeDari(selectedBookName);
  if (!BAB_DB) {
    container.innerHTML = `
      <div style="padding: 3rem 1.5rem; text-align:center; color:var(--studio-secondary);">
        <div style="width:36px; height:36px; border:3px solid var(--studio-accent-border); border-top-color:var(--studio-accent); border-radius:50%; animation:db-spin 0.8s linear infinite; margin:0 auto 14px;"></div>
        <div style="font-weight:600; font-size:14px;">Memuat susunan bab kitab (abwāb)...</div>
      </div>
    `;
    await ensureBabDbLoaded();
  }

  if (!BAB_DB || !BAB_DB[kode]) {
    container.innerHTML = `
      <div class="empty-search-state" style="padding:3rem 1.5rem; text-align:center;">
        <div class="empty-search-icon"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg></div>
        <h4>Susunan Bab Belum Tersedia</h4>
        <p style="color:var(--studio-secondary); font-size:13px; margin:8px 0 20px;">Daftar bab tematik (abwāb) untuk kitab ini sedang disinkronkan. Anda tetap dapat meninjau seluruh hadis melalui tampilan nomor.</p>
        <button class="book-toggle-btn active" style="margin:0 auto;" onclick="switchBookView('nomor')">Lihat Semua Nomor Hadis</button>
      </div>
    `;
    return;
  }

  const list = GROUPED_BOOKS[selectedBookName] || [];
  const noToHadithMap = {};
  list.forEach(item => {
    noToHadithMap[String(item.no)] = item;
    noToHadithMap[String(parseInt(item.no, 10))] = item;
  });

  const babEntries = BAB_DB[kode];
  const qClean = (query || '').toLowerCase().trim();
  const qNormAr = normalizeArabic(qClean);
  const normIdQ = normalizeIndonesian(qClean);

  const JELAJAH_KW_MAP = {
    'sholat': 'صلاة', 'shalat': 'صلاة', 'solat': 'صلاة',
    'wudhu': 'وضوء', 'wudu': 'وضوء', 'bersuci': 'طهارة', 'thaharah': 'طهارة',
    'puasa': 'صوم', 'shaum': 'صوم', 'ramadhan': 'رمضان', 'ramadan': 'رمضان',
    'zakat': 'زكاة', 'sedekah': 'صدقة',
    'haji': 'حج', 'umrah': 'عمرة', 'umroh': 'عمرة',
    'iman': 'إيمان', 'tauhid': 'توحيد',
    'ilmu': 'علم',
    'nikah': 'نكاح', 'talak': 'طلاق',
    'jihad': 'جهاد',
    'jenazah': 'جنائز',
    'adab': 'أدب', 'akhlak': 'أدب',
    'doa': 'دعاء', 'dzikir': 'ذكر',
    'tafsir': 'تفسير',
    'jual beli': 'بيوع', 'dagang': 'بيوع', 'riba': 'ربا',
    'makanan': 'أطعمة', 'minuman': 'أشربة',
    'pakaian': 'لباس',
    'mimpi': 'تعبير',
    'fitnah': 'فتن'
  };

  const tree = new Map();
  let matchCount = 0;

  // Urutkan nomor hadis secara numerik agar bab tersusun kanonis
  const sortedNos = Object.keys(babEntries).sort((a, b) => {
    const na = parseInt(a, 10);
    const nb = parseInt(b, 10);
    if (!isNaN(na) && !isNaN(nb)) return na - nb;
    return a.localeCompare(b);
  });

  for (const no of sortedNos) {
    const info = babEntries[no];
    const kBab = info.kitab_bab || 'Lainnya';
    const bName = info.bab || 'Umum';

    const hItem = noToHadithMap[no] || noToHadithMap[String(parseInt(no, 10))];
    const hadithId = hItem ? hItem.id : (SOURCE_LOOKUP[buildSourceKey(kode, no)] || null);

    if (qClean) {
      let match = no.includes(qClean)
        || kBab.toLowerCase().includes(qClean) || normalizeArabic(kBab).includes(qNormAr)
        || bName.toLowerCase().includes(qClean) || normalizeArabic(bName).includes(qNormAr);

      if (!match) {
        for (const [kw, arKw] of Object.entries(JELAJAH_KW_MAP)) {
          if (qClean.includes(kw)) {
            const normArKw = normalizeArabic(arKw);
            if (normalizeArabic(kBab).includes(normArKw) || normalizeArabic(bName).includes(normArKw)) {
              match = true;
              break;
            }
          }
        }
      }

      if (!match && hItem && hItem.hadis) {
        const hObj = hItem.hadis;
        if ((hObj._normTerjemah && hObj._normTerjemah.includes(normIdQ)) ||
            (hObj.terjemah && normalizeIndonesian(hObj.terjemah).includes(normIdQ)) ||
            (hObj._normArabic && hObj._normArabic.includes(qNormAr))) {
          match = true;
        }
      }

      if (!match) continue;
    }

    matchCount++;
    if (!tree.has(kBab)) tree.set(kBab, new Map());
    const bMap = tree.get(kBab);
    if (!bMap.has(bName)) bMap.set(bName, []);

    bMap.get(bName).push({ no, id: hadithId });
  }

  if (countLabel) {
    if (qClean) {
      countLabel.textContent = `${matchCount} Hadis Cocok (${tree.size} Kitab Bab)`;
    } else {
      countLabel.textContent = `${matchCount.toLocaleString('id-ID')} Hadis dalam ${tree.size} Kitab Bab`;
    }
  }

  if (tree.size === 0) {
    container.innerHTML = `
      <div class="empty-search-state" style="padding:3rem 1.5rem; text-align:center;">
        <div class="empty-search-icon"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg></div>
        <h4>Tidak ada bab atau nomor hadis yang cocok</h4>
        <p style="color:var(--studio-secondary); font-size:13px; margin-top:8px;">Coba gunakan kata kunci lain (mis. shalat, iman, zakat) atau masukkan nomor hadis langsung.</p>
        <button class="book-toggle-btn" style="margin:16px auto 0;" onclick="clearBookSearch()">Reset Pencarian</button>
      </div>
    `;
    return;
  }

  const isSearching = Boolean(qClean);
  let html = `
    <div class="bab-toolbar">
      <div class="bab-toolbar-count">
        <strong>${tree.size}</strong> Kitab Bab (Abwāb) ${isSearching ? 'Ditemukan' : 'Tersedia'}
      </div>
      <div class="bab-toolbar-actions">
        <button type="button" class="bab-action-btn" onclick="expandAllBabCards()">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"/></svg>
          Buka Semua
        </button>
        <button type="button" class="bab-action-btn" onclick="collapseAllBabCards()">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="18 15 12 9 6 15"/></svg>
          Tutup Semua
        </button>
      </div>
    </div>
    <div class="bab-cards-stack">
  `;

  let cardIdx = 0;
  for (const [kBab, bMap] of tree.entries()) {
    cardIdx++;
    let kCount = 0;
    const allHadithNos = [];
    bMap.forEach(arr => { 
      kCount += arr.length;
      arr.forEach(h => {
        const num = parseInt(h.no, 10);
        if (!isNaN(num)) allHadithNos.push(num);
      });
    });

    let rangeStr = '';
    if (allHadithNos.length > 0) {
      const minNo = Math.min(...allHadithNos);
      const maxNo = Math.max(...allHadithNos);
      rangeStr = (minNo === maxNo) ? `Hadis No. ${minNo}` : `Hadis No. ${minNo} – ${maxNo}`;
    }

function getBabIndoHint(arTitle) {
  if (!arTitle) return '';
  const t = normalizeArabic(arTitle);
  const rules = [
    ['بدء الوحي', 'Permulaan Wahyu'],
    ['الايمان', 'Iman'],
    ['العلم', 'Ilmu'],
    ['الطهاره', 'Thaharah (Bersuci)'],
    ['الوضوء', 'Wudhu'],
    ['الغسل', 'Mandi Wajib'],
    ['الحيض', 'Haid'],
    ['التيمم', 'Tayamum'],
    ['مواقيت الصلاه', 'Waktu-waktu Shalat'],
    ['الاذان', 'Adzan'],
    ['الجمعه', 'Shalat Jumat'],
    ['صلاه الخوف', 'Shalat Khauf'],
    ['العيدين', 'Shalat Dua Hari Raya'],
    ['الوتر', 'Shalat Witir'],
    ['الاستسقاء', 'Shalat Istisqa (Meminta Hujan)'],
    ['الكسوف', 'Shalat Gerhana'],
    ['سجود القران', 'Sujud Tilawah'],
    ['تقصير الصلاه', 'Qashar Shalat'],
    ['التهجد', 'Shalat Tahajjud'],
    ['المساجد', 'Masjid & Tempat Shalat'],
    ['العمل في الصلاه', 'Adab dalam Shalat'],
    ['السهو', 'Sujud Sahwi'],
    ['الصلاه', 'Shalat'],
    ['الجنائز', 'Jenazah'],
    ['الزكاه', 'Zakat'],
    ['العمره', 'Umrah'],
    ['المحصر', 'Terhalang dalam Haji'],
    ['جزاء الصيد', 'Denda Berburu (Ihram)'],
    ['ليله القدر', 'Keutamaan Lailatul Qadr'],
    ['فضائل المدينه', 'Keutamaan Madinah'],
    ['الاستقراض', 'Utang Piutang'],
    ['الحج', 'Haji', /(?:^|\s)(?:كتاب\s+)?الحج(?:\s|$)/],
    ['التراويح', 'Shalat Tarawih'],
    ['الاعتكاف', 'I‘tikaf'],
    ['الصوم', 'Puasa'],
    ['الصيام', 'Puasa'],
    ['البيوع', 'Jual Beli'],
    ['السلم', 'Akad Salam'],
    ['الشفعه', 'Syuf‘ah'],
    ['الاجاره', 'Upah & Sewa (Ijarah)'],
    ['الحوالات', 'Pengalihan Utang (Hawalah)'],
    ['الكفاله', 'Penjaminan (Kafalah)'],
    ['الوكاله', 'Perwakilan (Wakalah)'],
    ['المزارعه', 'Pertanian'],
    ['المساقاه', 'Pengairan Kebun'],
    ['الاستقراض', 'Utang Piutang'],
    ['الخصومات', 'Perselisihan'],
    ['اللقطه', 'Barang Temuan'],
    ['المظالم', 'Kezaliman'],
    ['الشركه', 'Kemitraan (Syirkah)'],
    ['الرهن', 'Gadai (Rahn)'],
    ['العتق', 'Memerdekakan Budak'],
    ['الهبه', 'Hibah & Pemberian'],
    ['الشهادات', 'Persaksian'],
    ['الصلح', 'Perdamaian'],
    ['الشروط', 'Syarat-syarat'],
    ['الوصايا', 'Wasiat'],
    ['الجهاد', 'Jihad & Ekspedisi'],
    ['الخمس', 'Seperlima Harta Rampasan'],
    ['الجزيه', 'Jizyah & Perjanjian'],
    ['بدء الخلق', 'Permulaan Penciptaan'],
    ['احاديث الانبياء', 'Kisah Para Nabi'],
    ['المناقب', 'Keutamaan & Manaqib'],
    ['فضائل اصحاب', 'Keutamaan Para Sahabat'],
    ['المغازي', 'Peperangan Nabi ﷺ'],
    ['التفسير', 'Tafsir Al-Qur’an'],
    ['فضائل القران', 'Keutamaan Al-Qur’an'],
    ['النكاح', 'Nikah'],
    ['الطلاق', 'Talak'],
    ['النفقات', 'Nafkah'],
    ['الاطعمه', 'Makanan'],
    ['العقيقه', 'Aqiqah'],
    ['الذبائح والصيد', 'Sembelihan & Berburu'],
    ['الاضاحي', 'Kurban'],
    ['الاشربه', 'Minuman'],
    ['المرضي', 'Orang Sakit'],
    ['الطب', 'Pengobatan'],
    ['اللباس', 'Pakaian & Perhiasan'],
    ['الادب', 'Adab & Akhlak'],
    ['الاستئذان', 'Meminta Izin'],
    ['الدعوات', 'Doa-doa'],
    ['الرقاق', 'Pelembut Hati (Ar-Riqaq)'],
    ['القدر', 'Takdir'],
    ['الايمان والنذور', 'Sumpah & Nazar'],
    ['الفرائض', 'Warisan (Faraid)'],
    ['الحدود', 'Hudud'],
    ['الديات', 'Diyat'],
    ['استتابه المرتدين', 'Hukum Murtad & Tobat'],
    ['الاكراه', 'Paksaan'],
    ['الحيل', 'Tipu Daya'],
    ['التعبير', 'Ta‘bīr Mimpi'],
    ['الفتن', 'Fitnah Akhir Zaman'],
    ['الاحكام', 'Peradilan & Hukum'],
    ['التمني', 'Berharap & Cita-cita'],
    ['اخبار الاحاد', 'Khabar Ahad'],
    ['الاعتصام', 'Berpegang pada Al-Qur’an & Sunnah'],
    ['التوحيد', 'Tauhid'],
    ['الاماره', 'Kepemimpinan'],
    ['البر والصله', 'Kebajikan & Silaturahmi'],
    ['الزهد', 'Zuhud'],
    ['التوبه', 'Tobat'],
    ['المقدمه', 'Muqaddimah'],
    ['السنه', 'Sunnah'],
    ['الامثال', 'Perumpamaan'],
    ['قصر الصلاه', 'Qashar Shalat'],
    ['الاستعاذه', 'Memohon Perlindungan'],
    ['الرويا', 'Mimpi (Ta‘bīr ar-Ru’yā)'],
    ['الرضاع', 'Persusuan (Raḍā‘)'],
    ['السير', 'Ekspedisi & Hukum Perang (Siyar)'],
    ['الصيد والذبائح', 'Berburu & Sembelihan'],
    ['الصيد', 'Berburu & Hewan Buruan'],
    ['الذبائح', 'Sembelihan'],
    ['القراءات', 'Qira’at Al-Qur’an'],
    ['تفسير القران', 'Tafsir Al-Qur’an'],
    ['تفسير', 'Tafsir Al-Qur’an'],
    ['صفه الجنه', 'Sifat Surga & Kenikmatannya'],
    ['صفه القيامه', 'Sifat Hari Kiamat & Kelembutan Hati'],
    ['صفه جهنم', 'Sifat Neraka Jahannam'],
    ['مسند ابي اسحاق', 'Musnad Sa‘d bin Abī Waqqāṣ'],
    ['مسند ابي بكر', 'Musnad Abū Bakr aṣ-Ṣiddīq'],
    ['مسند ابي محمد طلحه', 'Musnad Ṭalḥah bin ‘Ubaidillāh'],
    ['مسند اهل البيت', 'Musnad Ahlul Bait Nabi ﷺ'],
    ['مسند الزبير', 'Musnad az-Zubair bin al-‘Awwām'],
    ['مسند الفضل بن عباس', 'Musnad al-Faḍl bin ‘Abbās'],
    ['مسند المكثرين', 'Musnad Sahabat Terbanyak Riwayat'],
    ['مسند سعيد بن زيد', 'Musnad Sa‘īd bin Zaid'],
    ['مسند عبد الرحمن بن عوف', 'Musnad ‘Abdurraḥmān bin ‘Auf'],
    ['مسند عبد الله بن العباس', 'Musnad ‘Abdullāh bin ‘Abbās'],
    ['مسند عثمان', 'Musnad ‘Utsmān bin ‘Affān'],
    ['مسند علي', 'Musnad ‘Alī bin Abī Ṭālib'],
    ['مسند بني هاشم', 'Musnad Bani Hāsyim'],
    ['احاديث متفرقه', 'Hadis-Hadis Pilihan Musnad Ahmad'],
    ['السجود', 'Sujud Tilawah dalam Al-Qur’an'],
    ['شهر رمضان', 'Puasa & Keutamaan Ramadhan'],
    ['صلاه السفر', 'Shalat Musafir'],
    ['اداب القضاه', 'Etika Peradilan & Hakim'],
    ['اصحاب النبي', 'Keutamaan Para Sahabat Nabi ﷺ'],
    ['الاداب', 'Adab & Akhlak'],
    ['الاحباس', 'Wakaf (al-Aḥbās)'],
    ['الاقضيه', 'Putusan Hukum & Peradilan'],
    ['الامامه', 'Imamah Shalat'],
    ['الافتتاح', 'Doa Iftitah & Pembukaan Shalat'],
    ['البيعه', 'Baiat & Kesetiaan'],
    ['التجارات', 'Perdagangan & Jual Beli'],
    ['الترجل', 'Merapikan Rambut & Penampilan'],
    ['التطبيق', 'Tata Cara Ruku (Taṭbīq)'],
    ['الجامع', 'Himpunan Adab & Doa (al-Jāmi‘)'],
    ['الجنه', 'Surga & Kenikmatannya'],
    ['الحروف', 'Huruf & Qira’at Al-Qur’an'],
    ['الحمام', 'Adab Pemandian'],
    ['بدء الوحي', 'Permulaan Wahyu'],
    ['الوضوء', 'Wudhu & Bersuci'],
    ['الاستسقاء', 'Shalat Istisqa (Meminta Hujan)'],
    ['الجنائز', 'Pengurusan Jenazah'],
    ['فضائل المدينه', 'Keutamaan Kota Madinah'],
    ['المغازي', 'Peperangan & Ekspedisi Nabi ﷺ'],
    ['التفسير', 'Tafsir Al-Qur’an'],
    ['الرقاق', 'Kelembutan Hati & Zuhud'],
    ['الفتن', 'Fitnah & Tanda Kiamat'],
    ['الاحكام', 'Hukum & Peradilan'],
    ['التمني', 'Harapan & Angan-Angan'],
    ['الاعتصام', 'Berpegang Teguh pada Kitab & Sunnah'],
    ['التوحيد', 'Tauhid & Keesaan Allah'],
    ['الخاتم', 'Cincin & Stempel Nabi ﷺ'],
    ['الخيل', 'Kuda & Perlengkapan Jihad'],
    ['الدعاء', 'Doa & Dzikir'],
    ['الرقبى', 'Pemberian Bersyarat (Ruqbā)'],
    ['الرهون', 'Gadai (Rahn)'],
    ['الزينه', 'Berhias & Penampilan'],
    ['السلام', 'Adab Salam'],
    ['الشعر', 'Syair & Sastra'],
    ['الصدقات', 'Sedekah & Zakat'],
    ['الضحايا', 'Kurban (Uḍḥiyah)'],
    ['العقول', 'Diyat & Denda Jiwa (‘Uqūl)'],
    ['العمرى', 'Pemberian Seumur Hidup (‘Umrā)'],
    ['الفرع والعتيره', 'Sembelihan Fara‘ & ‘Atīrah'],
    ['الفضائل', 'Keutamaan & Manaqib'],
    ['القبله', 'Kiblat Shalat'],
    ['القران', 'Al-Qur’an & Keutamaannya'],
    ['القراض', 'Bagi Hasil (Qirāḍ / Muḍārabah)'],
    ['القسامه', 'Sumpah Pembunuhan (Qasāmah)'],
    ['الكفارات', 'Kafarat (Denda Pelanggaran)'],
    ['المدبر', 'Budak Mudabbar'],
    ['المكاتب', 'Budak Mukātab'],
    ['الملاحم', 'Peristiwa Besar & Fitnah Akhir Zaman'],
    ['المناسك', 'Manasik Haji & Umrah'],
    ['المهدي', 'Kisah al-Mahdī'],
    ['المواقيت', 'Waktu-Waktu Shalat & Miqat'],
    ['المياه', 'Air & Hukum Bersuci'],
    ['النحل', 'Pemberian (Niḥlah)'],
    ['النذر', 'Nazar'],
    ['الهبات', 'Hibah & Pemberian'],
    ['الوصيه', 'Wasiat'],
    ['تحريم الدم', 'Kehormatan Jiwa & Larangan Membunuh'],
    ['تعبير الرؤيا', 'Ta‘bīr Mimpi'],
    ['صفات المنافقين', 'Sifat Kaum Munafik'],
    ['صلاه الجماعه', 'Shalat Berjamaah'],
    ['صلاه الليل', 'Shalat Malam (Tahajjud)'],
    ['قيام الليل', 'Qiyamul Lail & Shalat Sunnah'],
    ['صلاه المسافرين', 'Shalat Musafir & Qashar'],
    ['عشره النساء', 'Pergaulan Baik terhadap Istri'],
    ['فضائل الصحابه', 'Keutamaan Para Sahabat'],
    ['قسم الفيء', 'Pembagian Harta Fai’'],
    ['قطع السارق', 'Hukuman Pencurian'],
    ['كراء الارض', 'Sewa Lahan Pertanian'],
    ['مقدمه الامام مسلم', 'Muqaddimah Ṣaḥīḥ Muslim'],
    ['مناقب الانصار', 'Keutamaan Kaum Anshar']
  ];
  for (let i = 0; i < rules.length; i++) {
    if (rules[i][2]) {
      if (rules[i][2].test(t)) return rules[i][1];
    } else if (t.includes(rules[i][0])) {
      return rules[i][1];
    }
  }
  return '';
}

    // Ekstrak label nomor dan judul bersih
    let cleanArTitle = kBab;
    let babNumberLabel = String(cardIdx);
    const mBab = kBab.match(/^(\d+)\s*[-–]\s*(.+)$/);
    if (mBab) {
      babNumberLabel = mBab[1];
      cleanArTitle = mBab[2].trim();
    }
    const babIndoHint = getBabIndoHint(cleanArTitle);

    // Bila sedang mencari, otomatis buka card yang cocok; bila pertama kali buka, buka bab pertama
    const shouldOpen = isSearching || (cardIdx === 1);

    html += `
      <div class="bab-kitab-card ${shouldOpen ? 'expanded' : ''}">
        <div class="bab-kitab-header" onclick="toggleBabCard(this)">
          <div class="bab-header-main">
            <div class="bab-number-badge" title="Kitab Bab ${babNumberLabel}">
              ${babNumberLabel}
            </div>
            <div class="bab-title-block">
              <div class="bab-kitab-title-ar" dir="rtl">${escapeHtml(cleanArTitle)}</div>
              ${babIndoHint ? `<div class="bab-kitab-title-id" style="font-size:12px;color:var(--studio-secondary);margin-top:2px;">${escapeHtml(babIndoHint)}</div>` : ''}
            </div>
          </div>
          <div class="bab-header-side">
            ${rangeStr ? `
              <div class="bab-hadith-range-badge">
                <span>${rangeStr}</span>
                <span class="range-dot">·</span>
                <span class="range-count">${kCount} Hadis</span>
              </div>
            ` : `<div class="bab-hadith-range-badge"><span class="range-count">${kCount} Hadis</span></div>`}
            <div class="bab-chevron-wrap">
              <svg class="bab-chevron" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="transform: ${shouldOpen ? 'rotate(180deg)' : 'rotate(0deg)'};"><polyline points="6 9 12 15 18 9"/></svg>
            </div>
          </div>
        </div>
        <div class="bab-kitab-body" style="display: ${shouldOpen ? 'block' : 'none'};"${shouldOpen ? '' : ` data-bab-key="bab_${cardIdx}"`}>
    `;

    let bodyHtml = '';
    for (const [bName, hadiths] of bMap.entries()) {
      const isGeneric = (bName.trim() === 'باب' || bName.trim() === 'Umum' || !bName.trim());

      bodyHtml += `
        <div class="bab-sub-item">
          ${!isGeneric ? `
            <div class="bab-sub-title" dir="rtl">
              <span class="bab-sub-bullet">❖</span>
              ${escapeHtml(bName)}
            </div>
          ` : `
            <div class="bab-sub-title generic">
              Daftar Hadis:
            </div>
          `}
          <div class="bab-hadith-chips">
      `;
      for (const h of hadiths) {
        if (h.id) {
          bodyHtml += `<button type="button" class="bab-hadith-chip" onclick="openHadithFromJelajah('${h.id}')"><span class="chip-prefix">Hadis</span> <strong>#${h.no}</strong></button>`;
        } else {
          bodyHtml += `<button type="button" class="bab-hadith-chip" onclick="openHadithDynamic('${kode}', '${h.no}', '${escapeJsString(selectedBookName)}')"><span class="chip-prefix">Hadis</span> <strong>#${h.no}</strong></button>`;
        }
      }
      bodyHtml += `
          </div>
        </div>
      `;
    }
    BAB_BODY_CACHE.set(`bab_${cardIdx}`, bodyHtml);
    if (shouldOpen) html += bodyHtml;

    html += `
        </div>
      </div>
    `;
  }

  html += '</div>';
  container.innerHTML = html;
}
let currentBookGradeFilter = 'all';
function setBookGradeFilter(grade, btn) {
  currentBookGradeFilter = grade || 'all';
  document.querySelectorAll('.book-grade-chip').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  filterBookHadiths(bookSearchQuery, true);
}

function filterBookHadiths(value, forceUpdate = false) {
  bookSearchQuery = value;
  const grid = document.getElementById('book-hadith-num-grid');
  const countLabel = document.getElementById('book-filtered-count');
  if (!grid) return;
  
  let list = GROUPED_BOOKS[selectedBookName];
  if (!list || list.length <= 2) {
    const kode = kitabKodeDari(selectedBookName);
    if (BAB_DB && BAB_DB[kode]) {
      const babEntries = BAB_DB[kode];
      list = Object.keys(babEntries).sort((a,b) => parseInt(a,10) - parseInt(b,10)).map(no => ({
        id: SOURCE_LOOKUP[buildSourceKey(kode, no)] || null,
        no: no,
        hadis: null,
        kitab_bab: babEntries[no].kitab_bab,
        bab: babEntries[no].bab
      }));
    } else {
      const staticBooksFallback = [
        { name: "Ṣaḥīḥ al-Bukhārī", count: 7009 },
        { name: "Ṣaḥīḥ Muslim", count: 4930 },
        { name: "Sunan Abī Dāwud", count: 5274 },
        { name: "Jāmi‘ at-Tirmidhī", count: 3891 },
        { name: "Sunan an-Nasā’ī", count: 5662 },
        { name: "Sunan Ibn Mājah", count: 4341 },
        { name: "Muwaṭṭa’ Mālik", count: 1587 },
        { name: "Musnad Aḥmad", count: 4305 },
        { name: "Sunan ad-Dārimī", count: 2949 }
      ];
      const fb = staticBooksFallback.find(b => b.name === selectedBookName);
      if (fb) {
        list = [];
        for (let i = 1; i <= Math.min(fb.count, 500); i++) {
          list.push({ id: null, no: String(i), hadis: null });
        }
      }
    }
  }
  if (!list) list = [];
  if (currentBookGradeFilter && currentBookGradeFilter !== 'all') {
    list = list.filter(item => {
      const hd = item.hadis || (item.id && typeof findHadith === 'function' ? findHadith(item.id) : null);
      const st = hd ? String(hd.status || '').toLowerCase() : '';
      if (currentBookGradeFilter === 'sahih') return st === 'sahih';
      if (currentBookGradeFilter === 'hasan') return st === 'hasan' || st === 'hasan_sahih' || st === 'sahih_atau_hasan';
      if (currentBookGradeFilter === 'dhaif') return st === 'dhaif' || st === 'maudu' || st === 'munkar';
      return true;
    });
  }
  const query = value.toLowerCase().trim();
  const normQuery = normalizeIndonesian(query);
  const normArQuery = normalizeArabic(query);
  
  currentBookFilteredList = list.filter(item => {
    if (!query) return true;
    if (item.no.toString().includes(query)) return true;
    if (item.hadis) {
      if (item.hadis._normTerjemah && item.hadis._normTerjemah.includes(normQuery)) return true;
      if (item.hadis.terjemah && normalizeIndonesian(item.hadis.terjemah).includes(normQuery)) return true;
      if (item.hadis._normArabic && item.hadis._normArabic.includes(normArQuery)) return true;
      if (item.hadis.arabic && normalizeArabic(item.hadis.arabic).includes(normArQuery)) return true;
    }
    if (typeof HADIS_FTS !== 'undefined' && HADIS_FTS && HADIS_FTS[item.id]) {
      const fts = HADIS_FTS[item.id];
      if (fts[0] && fts[0].includes(normArQuery)) return true;
      if (fts[1] && fts[1].includes(normQuery)) return true;
    }
    return false;
  });
  
  currentBookPage = 1;
  renderBookHadithsGrid(grid, list.length);
  
  if (countLabel) {
    if (query) {
      countLabel.textContent = `${currentBookFilteredList.length.toLocaleString('id-ID')} dari ${list.length.toLocaleString('id-ID')} Hadis Cocok`;
    } else {
      countLabel.textContent = `${list.length.toLocaleString('id-ID')} Hadis Terindeks`;
    }
  }
}

function renderBookHadithsGrid(grid, totalCount) {
  if (currentBookFilteredList.length === 0) {
    grid.innerHTML = `
      <div class="empty-search-state" style="grid-column: 1 / -1; width: 100%;">
        <div class="empty-search-icon"><svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg></div>
        <h4>Tidak ada hadis yang cocok</h4>
        <p>Coba gunakan kata kunci lain atau periksa kembali nomor hadis yang dicari.</p>
      </div>
    `;
    return;
  }
  
  const endIdx = currentBookPage * BOOK_PAGE_SIZE;
  const paginatedList = currentBookFilteredList.slice(0, endIdx);
  
  let html = paginatedList.map(item => {
    if (item.id) {
      return `<button class="hadith-num-btn" onclick="openHadithFromJelajah('${item.id}')">No. ${item.no}</button>`;
    } else {
      const kode = kitabKodeDari(selectedBookName);
      return `<button class="hadith-num-btn" onclick="openHadithDynamic('${kode}', '${item.no}', '${escapeJsString(selectedBookName)}')">No. ${item.no}</button>`;
    }
  }).join('');
  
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

// ==========================================================================
// TAMPILAN HARAKAT (SYAKAL) — bisa dinyalakan/dimatikan pembaca
// --------------------------------------------------------------------------
// Sebagian penuntut ilmu lebih nyaman membaca matan TANPA harakat (seperti
// naskah cetak biasa), sebagian justru butuh harakat. Pilihan ini disimpan
// agar tetap sama antar kunjungan.
//
// CATATAN PENTING: yang dilepas HANYA tampilannya. Teks asli berharakat tetap
// utuh di data, tidak pernah diubah atau dihapus. Fungsi ini sekadar menyaring
// saat menampilkan.
// ==========================================================================
const HARAKAT_KEY = 'saung_harakat_on';
function harakatAktif() {
  try {
    // Default: harakat DITAMPILKAN (sesuai harapan umum pembaca hadis).
    const v = localStorage.getItem(HARAKAT_KEY);
    return v === null ? true : v === '1';
  } catch (_) { return true; }
}
function terapkanHarakat(teks) {
  const s = String(teks == null ? '' : teks);
  if (harakatAktif()) return s;
  // Buang tanda baca Arab (harakat, sukun, tasydid, tatweel) untuk tampilan.
  // Rentang yang dipakai sama dengan yang sudah dipakai di tempat lain
  // (stripHarakatForDiff) supaya perilakunya seragam.
  return s.replace(/[\u064B-\u065F\u0670\u0640]/g, '');
}
function setHarakat(on) {
  try { localStorage.setItem(HARAKAT_KEY, on ? '1' : '0'); } catch (_) {}
  // Terapkan ulang ke SEMUA teks Arab yang sedang tampil.
  // Cara 1: elemen yang sudah menyimpan teks aslinya (kartu hasil pencarian
  //         sudah menyimpannya lewat perbaikiHarakatKartuTerlihat).
  // Cara 2: elemen matan lain (panel detail, focus mode) yang belum punya
  //         cadangan. Teks aslinya diambil dari data lewat id-nya, supaya
  //         sakelar tetap bekerja walau kartu itu belum pernah diperbaiki.
  // Sebelumnya HANYA cara 1 yang ada, sehingga ketika pembaca sedang membuka
  // matan di panel detail, tombol harakat tampak tidak berefek sama sekali.
  document.querySelectorAll('[data-arabik-asli]').forEach(el => {
    const asli = el.getAttribute('data-arabik-asli');
    if (asli != null) el.textContent = on ? asli : terapkanHarakat(asli);
  });
  document.querySelectorAll('.hadis-text.arabic, .matan-block, .tahqiq-matan-arabic, .focus-matan-arabic')
    .forEach(el => {
      if (el.hasAttribute('data-arabik-asli')) return;   // sudah ditangani di atas
      const kartu = el.closest ? el.closest('.result-card[data-id]') : null;
      let id = kartu ? kartu.getAttribute('data-id') : null;
      if (id == null && el.id && el.id.startsWith('matan-block-')) {
        id = el.id.replace('matan-block-', '');
      }
      const h = id != null ? findHadith(id) : null;
      if (h && h.arabic) {
        el.setAttribute('data-arabik-asli', h.arabic);
        el.textContent = on ? h.arabic : terapkanHarakat(h.arabic);
      }
    });
  if (typeof showToast === 'function') {
    showToast(on ? 'Harakat ditampilkan' : 'Harakat disembunyikan');
  }
}

// Mode baca v132: ukuran font Arab disimpan agar tetap sama antar kunjungan.
// Preset 4 tingkat (Kecil/Sedang/Besar/Besar sekali) + penyetelan halus A−/A+.
const ARAB_FONT_KEY = 'saung_arab_font_px';
const ARAB_FONT_MIN = 18;
const ARAB_FONT_MAX = 38;
const ARAB_FONT_PRESETS = [
  { id: 'kecil', label: 'Kecil', short: 'K', px: 18 },
  { id: 'sedang', label: 'Sedang', short: 'S', px: 24 },
  { id: 'besar', label: 'Besar', short: 'B', px: 30 },
  { id: 'xl', label: 'Besar sekali', short: 'XL', px: 36 }
];
function clampArabFontSize(px) {
  const n = parseInt(px, 10);
  if (!Number.isFinite(n)) return 24;
  return Math.max(ARAB_FONT_MIN, Math.min(ARAB_FONT_MAX, n));
}
function getSavedArabFontSize() {
  return clampArabFontSize(localStorage.getItem(ARAB_FONT_KEY) || 24);
}
function getArabFontPresetId() {
  const size = getSavedArabFontSize();
  // Preset terdekat — jadi A−/A+ tetap menyorot tingkat yang paling dekat.
  let best = ARAB_FONT_PRESETS[1];
  let bestDist = Infinity;
  for (const p of ARAB_FONT_PRESETS) {
    const d = Math.abs(p.px - size);
    if (d < bestDist) { bestDist = d; best = p; }
  }
  return best.id;
}
function applySavedArabFontSize() {
  const size = getSavedArabFontSize();
  document.querySelectorAll('.hadis-text.arabic, .matan-block, .tahqiq-matan-arabic').forEach(el => {
    el.style.fontSize = size + 'px';
  });
  // Sinkronkan sorotan preset di semua toolbar yang sedang tampil.
  const activeId = getArabFontPresetId();
  document.querySelectorAll('[data-arab-preset]').forEach(btn => {
    const on = btn.getAttribute('data-arab-preset') === activeId;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function setArabFontPreset(presetId) {
  const preset = ARAB_FONT_PRESETS.find(p => p.id === presetId);
  if (!preset) return;
  try { localStorage.setItem(ARAB_FONT_KEY, String(preset.px)); } catch (_) {}
  applySavedArabFontSize();
  showToast(`Ukuran teks Arab: ${preset.label} (${preset.px}px)`);
}
function adjustArabicFontSize(id, delta) {
  const el = id ? document.getElementById(`matan-block-${id}`) : null;
  const currentSize = el
    ? (parseFloat(window.getComputedStyle(el).fontSize) || getSavedArabFontSize())
    : getSavedArabFontSize();
  const newSize = clampArabFontSize(currentSize + delta);
  // Simpan & terapkan ke SEMUA matan (bukan hanya yang ini) agar konsisten.
  try { localStorage.setItem(ARAB_FONT_KEY, String(newSize)); } catch (_) {}
  applySavedArabFontSize();
  showToast(`Ukuran teks Arab: ${newSize}px`);
}

// Kontrol preset font Arab (§ Mode Baca v132).
// Segmented control 4 tingkat + tombol A−/A+ untuk penyetelan halus,
// ditambah tombol harakat (nyala/mati) — permintaan pemilik.
function buildArabFontPresetControl() {
  const activeId = getArabFontPresetId();
  const segs = ARAB_FONT_PRESETS.map(p => {
    const on = p.id === activeId;
    return `<button type="button" class="arab-preset-seg${on ? ' active' : ''}" data-arab-preset="${p.id}" aria-pressed="${on ? 'true' : 'false'}" onclick="setArabFontPreset('${p.id}')" title="${p.label} (${p.px}px)"><span aria-hidden="true">${p.short}</span><span class="sr-only">${p.label}</span></button>`;
  }).join('');
  const onH = harakatAktif();
  const btnHarakat = `<button type="button" class="arab-preset-harakat${onH ? ' active' : ''}" id="btn-harakat-toggle" aria-pressed="${onH ? 'true' : 'false'}" onclick="toggleHarakat()" title="${onH ? 'Sembunyikan harakat' : 'Tampilkan harakat'}"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-1px;margin-inline-end:3px;"><path d="M7 8h10M9 4l2 4M15 4l-2 4M6 18c2-2 4-2 6 0s4 2 6 0"/></svg><span>Harakat</span></button>`;
  return `<span class="arab-font-ctl" role="group" aria-label="Ukuran dan harakat teks Arab">${segs}${btnHarakat}</span>`;
}
// Nyalakan/matikan tampilan harakat, lalu perbarui keadaan tombolnya.
function toggleHarakat() {
  const baru = !harakatAktif();
  setHarakat(baru);
  const btn = document.getElementById('btn-harakat-toggle');
  if (btn) {
    btn.classList.toggle('active', baru);
    btn.setAttribute('aria-pressed', baru ? 'true' : 'false');
    btn.setAttribute('title', baru ? 'Sembunyikan harakat' : 'Tampilkan harakat');
  }
}

async function copyMatanOnly(id, event) {
  if (event) event.stopPropagation();
  const btn = event && event.currentTarget ? event.currentTarget : null;
  const h = findHadith(id);
  if (!h || !h.arabic) return;
  try {
    await navigator.clipboard.writeText(h.arabic);
    if (btn) {
      btn.classList.add('copy-btn-anim', 'copied');
      setTimeout(() => btn.classList.remove('copied'), 1500);
    }
    showToast("Teks matan Arab berhasil disalin!");
  } catch(e) {
    showToast("Gagal menyalin matan.");
  }
}

async function copyHadithText(id, event) {
  if (event) {
    event.stopPropagation();
  }
  const btn = event && event.currentTarget ? event.currentTarget : null;
  const h = findHadith(id);
  if (!h) return;
  
  try {
    await ensureHadithDetails(h);
  } catch (err) {
    console.warn("Failed to load details for copy:", err);
  }

  // Tentukan nama kitab & nomor hadis
  const primaryBook = getPrimaryBookKey(h);
  const primaryBookObj = primaryBook && TRANSLIT_REGISTRY.books[primaryBook];
  const bookName = primaryBookObj ? primaryBookObj.translit : (h.rawi || 'Kutub at-Turāts');
  const no = h.no || (h.sources && h.sources[0] && (h.sources[0].match(/No\.?\s*(\d+)/i) || [])[1]) || h.id;

  // Tentukan alur sanad ringkas
  let sanadStr = '';
  if (h.silsilahHarf && h.silsilahHarf[0]) {
    const rawiNames = h.silsilahHarf[0].map(node => cleanRawiName(node[2], node[1])).filter(Boolean);
    if (!rawiNames.some(n => /ras[uū]l|nab[iī]/i.test(n))) {
      rawiNames.unshift('Rasulullah ﷺ');
    }
    sanadStr = rawiNames.join(' ➔ ');
  } else if (Array.isArray(h.sanad) && h.sanad.length > 0) {
    sanadStr = h.sanad.map(r => cleanRawiName(r.name_translit, r.name_ar)).join(' ➔ ');
  }

  const derajat = getBadgeTranslitLabel(h.status, true);
  const shareOrigin = (typeof window !== 'undefined' && window.location.origin) ? window.location.origin : 'https://www.saunghadis.com';
  const shareUrl = `${shareOrigin}/#hadis-${h.id}`;

  const textToCopy = `📖 *${bookName}${no ? ' No. ' + no : ''}*
────────────────────────
*Matan Hadis:*
${(h.arabic || '').trim()}

*Terjemahan:*
"${(h.terjemah || '').trim()}"

*Derajat Sanad:* ${derajat}
${sanadStr ? `*Alur Sanad:* ${sanadStr}\n` : ''}*Sumber:* ${Array.isArray(h.sources) && h.sources.length ? h.sources.join(' · ') : bookName}
────────────────────────
Dibaca via *Saung Hadis* (Laboratorium Takhrij & Sanad Digital):
${shareUrl}`;

  navigator.clipboard.writeText(textToCopy).then(() => {
    if (btn) {
      btn.classList.add('copy-btn-anim', 'copied');
      setTimeout(() => btn.classList.remove('copied'), 1500);
    }
    showToast("✅ Teks Hadis & Sitasi Baku Disalin (WhatsApp-Ready)!");
  }).catch(err => {
    console.error("Gagal menyalin:", err);
    showToast("Gagal menyalin hadis.");
  });
}

function intOrZero(val) {
  const parsed = parseInt(val);
  return isNaN(parsed) ? 0 : parsed;
}

let isOpeningHadithDetail = false;

async function openHadithFromJelajah(id, skipPush = false) {
  const originPage = document.querySelector('.page.active')?.id?.replace('pg-', '') || '';
  isOpeningHadithDetail = true;
  if (!skipPush) {
    pushToNavigationStack({ type: 'detail', id: id });
    pushRoute('/hadis/' + id);
  }
  showPage('cari');
  if (originPage === 'jelajah' || originPage === 'favorit') {
    document.querySelectorAll('.nav-links a, .mobile-bottom-nav a').forEach(a => {
      a.classList.toggle('active', a.getAttribute('data-page') === originPage);
    });
  }
  const container = document.getElementById('results-container');
  const loadingView = document.getElementById('loading-view');
  if (loadingView) loadingView.style.display = 'none';
  container.style.display = 'block';
  let hadis = findHadith(id);
  const numId = parseInt(id, 10);
  
  // Selalu tampilkan skeleton seketika agar tidak ada jeda / teks lama
  container.innerHTML = `
    <div class="result-card-skeleton" style="max-width:800px; margin:1.5rem auto; padding:2.5rem 1.5rem; border-radius: var(--radius-xl); border:1px solid var(--studio-border); background:var(--studio-surface); text-align:center;">
      <div style="width: 36px; height: 36px; border: 3px solid var(--studio-accent-border); border-top-color: var(--studio-accent); border-radius: 50%; animation: db-spin 0.8s linear infinite; margin: 0 auto 14px;"></div>
      <div style="font-size: 14px; font-weight: 600; color: var(--studio-muted);">Memuat Hadis #${id}...</div>
    </div>`;

  // Pastikan data detail chunk lengkap termuat (sanad, mukhrij, ulama, hukum_detail, fawaid)
  if (!hadis || !hadis._fullChunkLoaded || !hadis.fawaid) {
    const dummy = hadis || { id: numId };
    try {
      const full = await ensureHadithDetails(dummy);
      if (full && (full.arabic || full.terjemah)) {
        hadis = full;
        if (!isNaN(numId)) HADIS_ID_MAP[numId] = full;
      }
    } catch (e) {
      console.warn("Direct chunk load for hadith failed:", e);
    }
  }

  if (!hadis) {
    // Jalur langsung: jika hadis belum tercatat di HADIS_ID_MAP, coba muat langsung dari chunk
    if (!isNaN(numId)) {
      try {
        const full = await ensureHadithDetails({ id: numId });
        if (full && (full.arabic || full.terjemah)) {
          hadis = full;
          HADIS_ID_MAP[numId] = full;
        }
      } catch (e) {
        console.warn("Direct chunk load fallback failed:", e);
      }
    }
  }

  if (!hadis && !isDatabaseLoaded) {
    // Jalur cadangan non-blocking: muat database di latar belakang tanpa menahan layar
    loadHadisDatabase();
  }

  if (!hadis) {
    isOpeningHadithDetail = false;
    container.innerHTML = `
      <div style="max-width:560px; margin:2.5rem auto; text-align:center; padding:2rem 1.5rem; border-radius: var(--radius-xl); border:1px solid var(--studio-border); background:var(--studio-surface);">
        <div style="margin-bottom:.75rem; display:inline-flex; align-items:center; justify-content:center; width:44px; height:44px; border-radius:50%; background:rgba(0,0,0,0.04); color:var(--studio-muted);">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        </div>
        <div style="font-size:15px; font-weight:700; color:var(--studio-primary); margin-bottom:.5rem;">Hadis tidak ditemukan</div>
        <div style="font-size:13px; color:var(--studio-muted); line-height:1.5;">Id <b>${id}</b> tidak ada di database atau datanya belum dimuat. Coba muat ulang halaman.</div>
        <button onclick="location.reload()" style="margin-top:1rem; padding:8px 18px; border-radius: var(--radius-lg); background:var(--studio-accent); color:var(--on-accent); border:none; font-weight:700; cursor:pointer;">Muat Ulang</button>
      </div>`;
    return;
  }

  // Add back button. Priority: history stack, then active book in Jelajah.
  let backBtnHtml = "";
  if (resultsNavigationStack.length > 1) {
    backBtnHtml = `
      <div style="margin-bottom: 1.5rem; display: flex;">
        <button class="back-btn" onclick="popNavigationStack()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-inline-end:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali
        </button>
      </div>
    `;
  } else if (selectedBookName !== null) {
    backBtnHtml = `
      <div style="margin-bottom: 1.5rem; display: flex;">
        <button class="back-btn" onclick="showPage('jelajah', true)">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-inline-end:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali ke Daftar Hadis (${selectedBookName})
        </button>
      </div>
    `;
  }

  const header = `<div class="section-label">Menampilkan Detail Hadis Pilihan</div>`;

  // Render card template dengan data LENGKAP secara instan (tampilan detail tunggal terpadu)
  try {
    const cardHtml = buildCard(hadis, "", true);
    container.innerHTML = backBtnHtml + header + cardHtml;
    resolveTransliterationPlaceholders();
  } catch (cardErr) {
    console.error('[openHadithFromJelajah] Render card error:', cardErr);
    container.innerHTML = backBtnHtml + header + `
      <div style="max-width:560px; margin:2.5rem auto; text-align:center; padding:2rem 1.5rem; border-radius: var(--radius-xl); border:1px solid var(--studio-border); background:var(--studio-surface);">
        <h4 style="color:var(--studio-accent); margin-bottom:0.5rem;">Gagal Merender Kartu Hadis</h4>
        <p style="color:var(--studio-muted); font-size:13px; line-height:1.5;">${escapeHtml(cardErr.message)}</p>
      </div>`;
    isOpeningHadithDetail = false;
    return;
  }

  const card = container.querySelector('.result-card');
  if (card) {
    const det = card.querySelector('.card-detail');
    const tog = card.querySelector('.card-toggle');
    if (det) {
      det.style.display = 'block';
      det.classList.add('open');
      if (tog) tog.classList.add('open');
      const firstPanel = det.querySelector('.tab-panel.active') || det.querySelector('.tab-panel-sanad') || det.querySelector('.tab-panel');
      if (firstPanel) firstPanel.style.display = 'block';
      const firstBtn = det.querySelector('.tab-btn.active') || det.querySelector('.tab-btn');
      if (firstBtn) { firstBtn.classList.add('active'); firstBtn.style.fontWeight = '700'; }
    }
    renderMukhrijVerification(hadis, det);

    // Muat data pengayaan sekunder (Jalur Paralel, Silsilah Harf, Jarh wa Ta'dil) di background (dijeda agar kartu utama tampil mulus)
    setTimeout(async () => {
      try {
        await ensureParallelIndexLoaded().catch(() => null);
        await muatDetailJalurParalel(hadis, 12).catch(() => null);
        await muatSilsilahHarf(hadis).catch(() => null);
        await muatJarhSanadHadis(hadis).catch(() => null);

        const curDet = card.querySelector('.card-detail');
        if (curDet && curDet === det && curDet.classList.contains('open') && document.body.contains(det)) {
          const takhrijTab = det.querySelector('.tab-panel-takhrij');
          const sanadTab = det.querySelector('.tab-panel-sanad');
          const newContent = buildCardDetailContent(hadis, "");
          const tmpDiv = document.createElement('div');
          tmpDiv.innerHTML = newContent;
          if (takhrijTab) {
            const newTakhrij = tmpDiv.querySelector('.tab-panel-takhrij');
            if (newTakhrij) takhrijTab.innerHTML = newTakhrij.innerHTML;
          }
          if (sanadTab) {
            const newSanad = tmpDiv.querySelector('.tab-panel-sanad');
            if (newSanad) sanadTab.innerHTML = newSanad.innerHTML;
          }
          resolveTransliterationPlaceholders();
        }
      } catch (bgErr) {
        console.warn('[openHadithFromJelajah] background enrichment error:', bgErr);
      }
    }, 50);
  }
  isOpeningHadithDetail = false;
}

function shareWhatsApp(id) {
  const h = findHadith(id);
  if (!h) return;
  const src = (h.sources && h.sources.length) ? h.sources.join(', ') : 'Saung Hadis';
  const text = `${h.arabic}\n\n${h.terjemah}\n\n(${src})\n\nvia Saung Hadis`;
  window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
}



function shareHadith(id) {
  const h = findHadith(id);
  if (!h) return;
  const src = (h.sources && h.sources.length) ? h.sources.join(', ') : 'Saung Hadis';
  const text = `${h.arabic}\n\n${h.terjemah}\n\n(${src})\n\nvia Saung Hadis`;

  if (navigator.share) {
    navigator.share({ title: 'Hadis dari Saung Hadis', text: text }).catch(() => {});
    return;
  }
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text)
      .then(() => showToast('Teks hadis disalin ke clipboard'))
      .catch(() => showToast('Gagal menyalin teks'));
  } else {
    showToast('Berbagi tidak didukung di peramban ini');
  }
}

function showToast(message) {
  const container = document.getElementById('toast-container');
  if (!container) return;
  
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerHTML = `
    <span class="toast-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg></span>
    <span class="toast-text">${escapeHtml(String(message == null ? '' : message))}</span>
  `;
  
  container.appendChild(toast);
  
  // Force browser reflow to run CSS transition
  toast.offsetHeight;
  
  toast.classList.add('show');
  
  // Auto remove after 3.5 seconds
  setTimeout(() => {
    toast.classList.remove('show');
    toast.style.opacity = '0';
    setTimeout(() => {
      toast.remove();
    }, 450);
  }, 3500);
}

async function copyHadithReport(id) {
  const h = findHadith(id);
  if (!h) return;
  
  try {
    await ensureHadithDetails(h);
  } catch (err) {
    showToast("Gagal memuat detail hadis untuk laporan.");
    return;
  }
  
  const sanadChain = (h.sanad && h.sanad.length > 0) ? h.sanad.map(r => (r && r.name_translit) || '').reverse().join(' → ') : 'Sanad belum tersedia';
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
LAPORAN HADIS · SAUNG HADIS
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
Diunduh dari Saung Hadis. Project by hamdipyxis.
===========================================`;

  navigator.clipboard.writeText(reportText).then(() => {
    showToast("Laporan Hadis disalin ke clipboard!");
  }).catch(err => {
    console.error("Gagal menyalin laporan:", err);
    showToast("Gagal menyalin laporan ke clipboard.");
  });
}

// ==========================================================================
// DYNAMIC HADITH API RETRIEVER & SANAD RAWI HANDLERS (CONSTITUTION v2 & v2.1)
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
  "layyin": {
    label: "Layyin al-Ḥadīts (Agak Lemah)",
    desc: "Perawi yang keilmuan dan hafalannya memiliki sedikit kelemahan ringan. Riwayatnya ditulis oleh para ulama untuk komparasi (i'tibar) namun tidak menjadi hujjah mandiri."
  },
  "dhaif": {
    label: "Ḍa‘īf (Lemah)",
    desc: "Perawi yang dinilai lemah karena memiliki cacat pada kekuatan hafalannya (sering keliru/lupa) atau cacat pada sifat keadilannya. Hadis dari perawi tunggal berpangkat dhaif tidak dapat dijadikan hujjah kecuali ada penguat dari jalur lain."
  },
  "majhul": {
    label: "Majhūl (Tidak Dikenal)",
    desc: "Perawi yang tidak dikenal jati dirinya (majhul 'ain) atau tidak diketahui kredibilitas keadilannya (majhul hal / mastur) oleh para kritikus ulama hadis."
  },
  "mudallis": {
    label: "Mudallis (Menyamarkan Sanad)",
    desc: "Perawi yang terkadang meriwayatkan hadis dari gurunya menggunakan redaksi 'an tanpa mendengar langsung, sehingga riwayatnya memerlukan penegasan sima' (tashrih bis-sima')."
  },
  "matruk": {
    label: "Matrūk (Ditinggalkan Riwayatnya)",
    desc: "Perawi yang dituduh berdusta atau sering melakukan kekeliruan fatal yang keterlaluan, sehingga hadisnya ditinggalkan dan tidak dapat dijadikan sebagai penguat."
  },
  "imam": {
    label: "Imām (Imam Penyusun Hadis)",
    desc: "Para ulama besar penyusun kitab induk hadis (Mushannif/Mukharrij) seperti Imam al-Bukhari, Muslim, at-Tirmidzi, Abu Dawud, dll. Mereka adalah penghimpun sanad terakhir yang memiliki kredibilitas dan keilmuan hadis mu'tamad."
  }
};

// ==========================================================================
// MODAL DETAIL PERAWI TURATS
// ==========================================================================

function fetchRawiJarhData(nameTr, nameAr, harfId) {
  return ensureJarhPetaLoaded().then(peta => {
    if (!peta) return null;

    const normAr = s => {
      if (!s) return "";
      return s.replace(/[\u064B-\u065F\u0670]/g, '')
              .replace(/[إأآ]/g, 'ا')
              .replace(/ى/g, 'ي')
              .replace(/ة/g, 'ه')
              .split(/\s+/).join(' ').trim();
    };
    const normTr = s => {
      if (!s) return "";
      let t = s.toLowerCase().replace(/['’ʿʾ`‘]/g, '');
      t = t.replace(/\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b/g, ' ');
      return t.replace(/\s+/g, '').trim();
    };

    let loc = null;
    // 1. Cek langsung via ID sanad / harfId
    if (harfId && peta[String(harfId)]) {
      loc = peta[String(harfId)];
    }
    // 2. Cek nama transliterasi
    if (!loc && nameTr) {
      const trClean = nameTr.toLowerCase().trim();
      const trNorm = normTr(nameTr);
      if (peta[trClean]) loc = peta[trClean];
      else if (peta[trNorm]) loc = peta[trNorm];
    }
    // 3. Cek nama Arab
    if (!loc && nameAr) {
      const arClean = nameAr.trim();
      const arNorm = normAr(nameAr);
      if (peta[arClean]) loc = peta[arClean];
      else if (peta[arNorm]) loc = peta[arNorm];
    }
    // 4. Cek awalan 3-kata Arab
    if (!loc && nameAr) {
      const words = nameAr.trim().split(/\s+/);
      if (words.length >= 3) {
        const w3 = words.slice(0, 3).join(' ');
        if (peta[w3]) loc = peta[w3];
      }
    }
    // 5. Fallback harfId riil
    if (!loc && harfId && !isNaN(parseInt(harfId, 10)) && parseInt(harfId, 10) > 0) {
      const hid = parseInt(harfId, 10);
      loc = [hid % 10, hid];
    }

    if (!loc) return null;
    const [bucket, rawiId] = loc;

    if (JARH_CHUNKS[bucket]) {
      return JARH_CHUNKS[bucket][`harf_${rawiId}`] || JARH_CHUNKS[bucket][String(rawiId)] || JARH_CHUNKS[bucket][`rawi_${rawiId}`] || null;
    }

    return fetch(`${getAppRoot()}chunks/jarh_${bucket}.json`)
      .then(r => {
        if (!r.ok) throw new Error(`Gagal unduh chunk jarh_${bucket}`);
        return r.json();
      })
      .then(chunkData => {
        JARH_CHUNKS[bucket] = chunkData;
        return chunkData[`harf_${rawiId}`] || chunkData[String(rawiId)] || chunkData[`rawi_${rawiId}`] || null;
      })
      .catch(err => {
        console.warn("Gagal memuat chunk jarh:", err);
        return null;
      });
  });
}

function switchRawiTab(tabId) {
  const tabs = ['bio', 'jarh', 'guru'];
  tabs.forEach(t => {
    const btn = document.getElementById(`rawi-tab-${t}`);
    const pane = document.getElementById(`rawi-pane-${t}`);
    if (btn) {
      if (t === tabId) btn.classList.add('active');
      else btn.classList.remove('active');
    }
    if (pane) {
      if (t === tabId) pane.style.display = 'block';
      else pane.style.display = 'none';
    }
  });
}

function formatTabaqahLabel(tab) {
  if (!tab) return '-';
  const raw = String(tab).trim();
  const dict = [
    { ar: 'أحد العشرة', id: "Sahabat Nabi ﷺ (10 Sahabat yang Dijamin Masuk Surga)" },
    { ar: 'من العشرة', id: "Sahabat Nabi ﷺ (10 Sahabat yang Dijamin Masuk Surga)" },
    { ar: 'عشرة', id: "Sahabat Nabi ﷺ (10 Sahabat yang Dijamin Masuk Surga)" },
    { ar: 'صحابي', id: "Generasi ke-1 (Sahabat Nabi ﷺ)" },
    { ar: 'الصحابة', id: "Generasi ke-1 (Sahabat Nabi ﷺ)" },
    { ar: 'الأولى', id: "Generasi ke-1 (Sahabat Nabi ﷺ)" },
    { ar: 'كبار التابعين', id: "Generasi ke-2 (Tabi'in Senior)" },
    { ar: 'صغار التابعين', id: "Generasi ke-4 (Tabi'in Muda)" },
    { ar: 'كبار أتباع التابعين', id: "Generasi ke-5 (Kibar Atba' at-Tabi'in)" },
    { ar: 'أتباع التابعين', id: "Generasi ke-6 (Atba' at-Tabi'in)" },
    { ar: 'الوسطى', id: "Generasi Pertengahan (al-Wusthā)" },
    { ar: 'الثانية عشرة', id: "Generasi ke-12 (Murid Imam Mukharrij)" },
    { ar: 'الحادية عشرة', id: "Generasi ke-11 (Imam Mukharrij Kitab Hadis)" },
    { ar: 'العاشرة', id: "Generasi ke-10 (Kibar Murid Hadis)" },
    { ar: 'التاسعة', id: "Generasi ke-9 (Shighar Atba' al-Atba')" },
    { ar: 'الثامنة', id: "Generasi ke-8 (Atba' al-Atba' Menengah)" },
    { ar: 'السابعة', id: "Generasi ke-7 (Kibar Atba' al-Atba')" },
    { ar: 'السادسة', id: "Generasi ke-6 (Atba' at-Tabi'in Menengah)" },
    { ar: 'الخامسة', id: "Generasi ke-5 (Kibar Atba' at-Tabi'in)" },
    { ar: 'الرابعة', id: "Generasi ke-4 (Tabi'in Muda)" },
    { ar: 'الثالثة', id: "Generasi ke-3 (Tabi'in Menengah)" },
    { ar: 'الثانية', id: "Generasi ke-2 (Tabi'in Senior)" }
  ];
  for (const item of dict) {
    if (raw.includes(item.ar)) {
      return item.id;
    }
  }
  return raw;
}

function translateKota(arKota) {
  if (!arKota) return '-';
  const raw = String(arKota).trim();
  if (!raw || raw === '-') return '-';

  const kotaMap = [
    { ar: 'العقيق', id: 'Madinah al-Munawwarah (Wafat di al-‘Aqīq)' },
    { ar: 'العراق ، المذين بالكوفة', id: 'Irak (Bermukim di Kufah)' },
    { ar: 'المذين بالكوفة', id: 'Bermukim di Kufah (Irak)' },
    { ar: 'الكوفة', id: 'Kufah (Irak)' },
    { ar: 'البصرة', id: 'Bashrah (Irak)' },
    { ar: 'بغداد', id: 'Baghdad (Irak)' },
    { ar: 'المدينة المنورة', id: 'Madinah al-Munawwarah' },
    { ar: 'المدينة', id: 'Madinah al-Munawwarah' },
    { ar: 'مكة المكرمة', id: 'Mekkah al-Mukarramah' },
    { ar: 'مكة', id: 'Mekkah al-Mukarramah' },
    { ar: 'الشام', id: 'Syam (Suriah / Syam Kuno)' },
    { ar: 'دمشق', id: 'Damaskus (Suriah)' },
    { ar: 'حمص', id: 'Hims / Homs (Suriah)' },
    { ar: 'فلسطين', id: 'Palestina' },
    { ar: 'بيت المقدس', id: 'Baitul Maqdis (Yerusalem)' },
    { ar: 'مصر', id: 'Mesir (Al-Fusthath / Kairo)' },
    { ar: 'الفسطاط', id: 'Al-Fusthath (Mesir Kuno)' },
    { ar: 'الإسكندرية', id: 'Iskandariyah (Aleksandria, Mesir)' },
    { ar: 'اليمن', id: 'Yaman' },
    { ar: 'صنعاء', id: "Shan'a (Yaman)" },
    { ar: 'نيسابور', id: 'Naisabur (Nishapur, Khurasan)' },
    { ar: 'الري', id: 'Rayy (Teheran Kuno, Persia)' },
    { ar: 'واسط', id: 'Wasith (Irak)' },
    { ar: 'خراسان', id: 'Khurasan' },
    { ar: 'مرو', id: 'Marwa (Merv, Khurasan)' },
    { ar: 'مرو الروذ', id: 'Marw ar-Rudz' },
    { ar: 'جرجان', id: 'Jurjan (Gorgan)' },
    { ar: 'بخارى', id: 'Bukhara (Uzbekistan)' },
    { ar: 'سمرقند', id: 'Samarkand (Uzbekistan)' },
    { ar: 'الأندلس', id: 'Andalusia (Spanyol Islam)' },
    { ar: 'قرطبة', id: 'Kordoba (Andalusia)' },
    { ar: 'القيروان', id: 'Qairawan (Tunisia)' },
    { ar: 'تونس', id: 'Tunisia' },
    { ar: 'طبرستان', id: 'Thabaristan' },
    { ar: 'همدان', id: 'Hamadzan (Persia)' },
    { ar: 'أصفهان', id: 'Isfahan (Persia)' },
    { ar: 'العراق', id: 'Irak' },
    { ar: 'الجزيرة', id: 'Al-Jazirah (Mesopotamia Hulu)' },
    { ar: 'حران', id: 'Harran' },
    { ar: 'أنطاكية', id: 'Antiokhia' },
    { ar: 'عسقلان', id: "Asqalan (Ashkelon)" },
    { ar: 'طليطلة', id: 'Toledo (Andalusia)' }
  ];

  for (const item of kotaMap) {
    if (raw.includes(item.ar)) {
      return item.id;
    }
  }
  return raw;
}

function translateNasab(raw) {
  if (!raw) return '';
  let s = String(raw).trim();
  const nasabMap = [
    { ar: 'العدوي القرشي', id: 'Al-‘Adawī al-Qurasyī (Kabilah Banī ‘Adī, Suku Quraisy — Makkah)' },
    { ar: 'القرشي', id: 'Al-Qurasyī (Suku Quraisy — Makkah)' },
    { ar: 'الأنصاري الخزرجي', id: 'Al-Anṣārī al-Khazrajī (Kaum Anshar, Suku Khazraj — Madinah)' },
    { ar: 'الأنصاري الأوسي', id: 'Al-Anṣārī al-Awsī (Kaum Anshar, Suku Aus — Madinah)' },
    { ar: 'الأنصاري', id: 'Al-Anṣārī (Kaum Anshar — Madinah al-Munawwarah)' },
    { ar: 'الزهري', id: 'Az-Zuhrī (Kabilah Banī Zuhrah, Quraisy)' },
    { ar: 'التيمي', id: 'At-Taymī (Kabilah Banī Taym, Quraisy)' },
    { ar: 'المخزومي', id: 'Al-Makhzūmī (Kabilah Banī Makhzūm, Quraisy)' },
    { ar: 'الأموي', id: 'Al-Umawī (Bani Umayyah, Quraisy)' },
    { ar: 'الهاشمي', id: 'Al-Hāsyimī (Bani Hasyim, Ahlul Bait / Quraisy)' },
    { ar: 'الثقفي', id: 'Ats-Thaqafī (Bani Tsaqif — Thaif)' },
    { ar: 'الدوسي', id: 'Ad-Dawsī (Bani Daws — Yaman)' },
    { ar: 'الهذلي', id: 'Al-Hudzali (Kabilah Hudzail)' },
    { ar: 'التميمي', id: 'At-Tamīmī (Kabilah Bani Tamim)' },
    { ar: 'الكوفي', id: 'Al-Kūfī (Bermukim / Keturunan Kufah, Irak)' },
    { ar: 'البصري', id: 'Al-Baṣrī (Bermukim / Keturunan Bashrah, Irak)' },
    { ar: 'المدني', id: 'Al-Madanī (Penduduk Madinah al-Munawwarah)' },
    { ar: 'المكي', id: 'Al-Makkī (Penduduk Makkah al-Mukarramah)' },
    { ar: 'الشامي', id: 'Asy-Syāmī (Wilayah Syam / Suriah)' },
    { ar: 'المصري', id: 'Al-Miṣrī (Wilayah Mesir)' }
  ];
  for (const item of nasabMap) {
    if (s.includes(item.ar)) {
      return item.id;
    }
  }
  return s;
}

function translateGradeIndo(arGrade) {
  if (!arGrade) return '';
  const rawStr = String(arGrade).trim();
  if (!rawStr) return '';

  // Jika sudah berisi pemisah pre-translated "<Arab> — <Indonesia>", pisahkan agar tidak terulang di kotak Arab
  let raw = rawStr;
  let preIndo = '';
  if (rawStr.includes(' — ')) {
    const parts = rawStr.split(' — ');
    if (/[\u0600-\u06FF]/.test(parts[0])) {
      raw = parts[0].trim();
      preIndo = parts.slice(1).join(' — ').trim();
    }
  }

  const gradeMap = [
    { ar: 'ثقة حافظ', id: 'Thiqah Ḥāfiẓ — Perawi sangat terpercaya dan penghafal hadis ulung tingkat tinggi' },
    { ar: 'ثقة ثبت', id: 'Thiqah Tsabat — Sangat terpercaya dan kokoh hafalannya' },
    { ar: 'ثقة متقن', id: 'Thiqah Mutqin — Sangat terpercaya, presisi, dan teliti dalam periwayatan' },
    { ar: 'ثقة فقيه', id: 'Thiqah Faqīh — Terpercaya dan pakar ilmu fikih' },
    { ar: 'ثقة عابد', id: "Thiqah 'Ābid — Terpercaya, saleh, dan ahli ibadah" },
    { ar: 'ثقة إمام', id: 'Thiqah Imām — Terpercaya dan menjadi panutan/imam hadis besar' },
    { ar: 'ثقة فاضل', id: 'Thiqah Fāḍil — Terpercaya dan mulia kedudukan serta akhlaknya' },
    { ar: 'ثقة حجة', id: 'Thiqah Ḥujjah — Sangat terpercaya dan riwayatnya menjadi hujah' },
    { ar: 'إمام حافظ', id: 'Imām Ḥāfiẓ — Tokoh panutan dan penghafal hadis besar' },
    { ar: 'الحافظ ، مشهور', id: 'Al-Ḥāfiẓ Masyhūr — Penghafal hadis ulung yang termasyhur kepakarannya' },
    { ar: 'مجمع على ثقته', id: "Mujma' 'alā thiqatih — Disepakati kredibilitas dan ketsiqahannya oleh seluruh ulama hadis" },
    { ar: 'صدوق حسن الحديث', id: 'Ṣadūq Ḥasan al-Ḥadīts — Jujur dan baik, kualitas periwayatannya mencapai tingkatan hasan' },
    { ar: 'صدوق له أوهام', id: 'Ṣadūq Lahu Awhām — Jujur, namun memiliki beberapa kekeliruan hafalan' },
    { ar: 'صدوق ربما وهم', id: 'Ṣadūq Rubbamā Wahima — Jujur, barangkali sesekali keliru hafalan' },
    { ar: 'صدوق يهم', id: 'Ṣadūq Yahim — Jujur, namun terkadang memiliki kekeliruan hafalan (membutuhkan mutaba\'ah/penguat)' },
    { ar: 'صدوق يخطئ', id: 'Ṣadūq Yukhṭi’ — Pribadi jujur, namun terkadang melakukan kekhilafan riwayat' },
    { ar: 'محله الصدق', id: 'Maḥalluhu aṣ-Ṣidq — Jujur dan terpercaya (setara ṣadūq)' },
    { ar: 'لا بأس به', id: "Lā Ba'sa Bihi — Kredibel dan riwayatnya tidak bermasalah (layak diterima)" },
    { ar: 'صالح الحديث', id: 'Ṣāliḥ al-Ḥadīts — Hadisnya baik dan dapat dijadikan penguat/i\'tibar' },
    { ar: 'منكر الحديث', id: 'Munkar al-Ḥadīts — Hadisnya dinilai munkar oleh kritikus hadis' },
    { ar: 'لين الحديث', id: 'Layyin al-Ḥadīts — Hafalannya agak lemah' },
    { ar: 'ليس بالقوي', id: 'Laisa bil-Qawī — Hafalannya tidak kuat' },
    { ar: 'مجهول الحال', id: 'Majhūl al-Ḥāl — Tidak dikenal keadaannya secara rinci' },
    { ar: 'مجهول العين', id: 'Majhūl al-‘Ain — Identitas keperawiannya tidak dikenal' },
    { ar: 'مقبولة', id: 'Maqbūlah — Perawi perempuan yang diterima bila ada penguat (mutāba‘ah); bila menyendiri dinilai layyin' },
    { ar: 'مقبول', id: 'Maqbūl — Diterima bila ada penguat (mutāba‘ah); bila menyendiri dinilai layyin' },
    { ar: 'مستور', id: 'Mastūr — Keadaannya belum tersingkap mendalam (majhūl al-ḥāl)' },
    { ar: 'صويلح', id: 'Ṣuwailiḥ — Saleh/cukup baik (di bawah derajat ṣadūq)' },
    { ar: 'وثقه النسائي', id: 'Watsaqahu an-Nasā’ī — Dinilai tsiqah (terpercaya) oleh Imam an-Nasā’ī' },
    { ar: 'وثقه ابن معين', id: 'Watsaqahu Ibn Ma‘īn — Dinilai tsiqah (terpercaya) oleh Imam Yaḥyā ibn Ma‘īn' },
    { ar: 'قال أبو حاتم : صدوق', id: 'Qāla Abū Ḥātim: Ṣadūq — Imam Abū Ḥātim ar-Rāzī menilainya jujur (ṣadūq)' },
    { ar: 'قال أبو حاتم : صالح الحديث', id: 'Qāla Abū Ḥātim: Ṣāliḥ al-Ḥadīts — Imam Abū Ḥātim menilai hadisnya layak diterima/i‘tibār' },
    { ar: 'قال أبو حاتم : يكتب حديثه', id: 'Qāla Abū Ḥātim: Yuktabu Ḥadītsuh — Imam Abū Ḥātim menilai hadisnya ditulis untuk penguat/i‘tibār' },
    { ar: 'قال البخاري : منكر الحديث', id: 'Qāla al-Bukhārī: Munkar al-Ḥadīts — Imam al-Bukhārī menilai hadisnya munkar (ditolak)' },
    { ar: 'قال البخاري : لم يصح حديثه', id: 'Qāla al-Bukhārī: Lam Yaṣiḥḥ Ḥadītsuh — Imam al-Bukhārī menilai hadisnya tidak sahih' },
    { ar: 'قال البخاري : فيه نظر', id: 'Qāla al-Bukhārī: Fīhi Naẓar — Imam al-Bukhārī menilainya perlu ditinjau / tergolong kritik keras' },
    { ar: 'قال النسائي : ليس بالقوي', id: 'Qāla an-Nasā’ī: Laisa bil-Qawī — Imam an-Nasā’ī menilai hafalannya tidak kuat' },
    { ar: 'قال النسائي : ليس به بأس', id: 'Qāla an-Nasā’ī: Laisa Bihi Ba’s — Imam an-Nasā’ī menilainya kredibel/tidak bermasalah' },
    { ar: 'قال النسائي : لا بأس به', id: 'Qāla an-Nasā’ī: Lā Ba’sa Bihi — Imam an-Nasā’ī menilainya kredibel/layak diterima' },
    { ar: 'قال ابن معين : صالح', id: 'Qāla Ibn Ma‘īn: Ṣāliḥ — Imam Yaḥyā ibn Ma‘īn menilai hadisnya cukup baik/layak diterima' },
    { ar: 'وثقه النسائي', id: 'Watsaqahu an-Nasā’ī — Dinilai tsiqah (terpercaya) oleh Imam an-Nasā’ī' },
    { ar: 'وثقه ابن معين', id: 'Watsaqahu Ibn Ma‘īn — Dinilai tsiqah (terpercaya) oleh Imam Yaḥyā ibn Ma‘īn' },
    { ar: 'وثقه ابن حبان', id: 'Watsaqahu Ibn Ḥibbān — Dinilai tsiqah (terpercaya) oleh Imam Ibnu Ḥibbān' },
    { ar: 'وثقه أبو حاتم', id: 'Watsaqahu Abū Ḥātim — Dinilai tsiqah (terpercaya) oleh Imam Abū Ḥātim ar-Rāzī' },
    { ar: 'وثقه أبو زرعة', id: 'Watsaqahu Abū Zur‘ah — Dinilai tsiqah (terpercaya) oleh Imam Abū Zur‘ah ar-Rāzī' },
    { ar: 'وثقه أبو داود', id: 'Watsaqahu Abū Dāwūd — Dinilai tsiqah (terpercaya) oleh Imam Abū Dāwūd' },
    { ar: 'وثقه العجلي', id: 'Watsaqahu al-‘Ijlī — Dinilai tsiqah (terpercaya) oleh Imam al-‘Ijlī' },
    { ar: 'وثقه أحمد', id: 'Watsaqahu Aḥmad — Dinilai tsiqah (terpercaya) oleh Imam Aḥmad ibn Ḥanbal' },
    { ar: 'ضعفه أبو حاتم', id: 'Ḍa‘‘afahu Abū Ḥātim — Dinilai lemah (ḍa‘īf) oleh Imam Abū Ḥātim ar-Rāzī' },
    { ar: 'ضعفه أحمد', id: 'Ḍa‘‘afahu Aḥmad — Dinilai lemah (ḍa‘īf) oleh Imam Aḥmad ibn Ḥanbal' },
    { ar: 'مختلف في صحبته', id: 'Mukhtalaf fī Ṣuḥbatih — Diperselisihkan apakah ia termasuk Sahabat Nabi ﷺ atau bukan' },
    { ar: 'يقال : له صحبة', id: 'Yuqālu: Lahu Ṣuḥbah — Disebutkan memiliki kedudukan sebagai Sahabat Nabi ﷺ' },
    { ar: 'قيل : له صحبة', id: 'Qīla: Lahu Ṣuḥbah — Menurut sebagian ulama memiliki kedudukan sebagai Sahabat Nabi ﷺ' },
    { ar: 'له ولأبيه صحبة', id: 'Lahu wa li-Abīhi Ṣuḥbah — Ia dan ayahnya keduanya adalah Sahabat Nabi ﷺ' },
    { ar: 'لها صحبة', id: 'Lahā Ṣuḥbah — Perawi perempuan yang memiliki kedudukan sebagai Sahabat Nabi ﷺ' },
    { ar: 'أم المؤمنين', id: 'Ummul Mu’minīn — Istri Nabi ﷺ (ibunda kaum mukminin, Sahabat mulia)' },
    { ar: 'من المهاجرات', id: 'Minal Muhājirāt — Termasuk golongan wanita yang berhijrah (Sahabat mulia)' },
    { ar: 'من الطلقاء', id: 'Minaṭ-Ṭulaqā’ — Masuk Islam saat Fatḥu Makkah (Sahabat Nabi ﷺ)' },
    { ar: 'أحد الأعلام', id: 'Aḥadul A‘lām — Salah satu tokoh ulama besar yang termasyhur' },
    { ar: 'لا يعرف حالها', id: 'Lā Yu‘rafu Ḥāluhā — Perawi perempuan yang belum dikenal keadaannya secara rinci' },
    { ar: 'لا يعرف', id: 'Lā Yu‘raf — Identitas atau keadaannya tidak dikenal (majhūl)' },
    { ar: 'لا تعرف', id: 'Lā Tu‘raf — Perawi perempuan yang tidak dikenal (majhūlah)' },
    { ar: 'ليس به بأس', id: 'Laisa Bihi Ba’s — Kredibel dan riwayatnya tidak bermasalah (layak diterima)' },
    { ar: 'ليس بحجة', id: 'Laisa bi-Ḥujjah — Tidak cukup kuat untuk dijadikan hujah bila menyendiri' },
    { ar: 'مختلف فيه', id: 'Mukhtalaf fīh — Diperselisihkan derajat keperawiannya di kalangan ulama' },
    { ar: 'فيه ضعف', id: 'Fīhi Ḍa‘f — Terdapat kelemahan pada hafalan atau periwayatannya' },
    { ar: 'فيه لين', id: 'Fīhi Līn — Terdapat sedikit kelemahan ringan (layyin)' },
    { ar: 'له رؤية', id: 'Lahu Ru’yah — Pernah melihat Nabi ﷺ (sebagian ulama memasukkannya dalam jajaran Sahabat)' },
    { ar: 'وثقوه', id: 'Watstsaqūhu — Para ulama kritikus hadis menilainya tsiqah (terpercaya)' },
    { ar: 'وثقت', id: 'Wutstsiqat — Perawi perempuan yang dinilai tsiqah (terpercaya)' },
    { ar: 'وثق', id: 'Wutstsiqa — Dinilai tsiqah (terpercaya) oleh ulama rijāl' },
    { ar: 'ضعفوه', id: 'Ḍa‘‘afūhu — Para ulama kritikus hadis menilainya ḍa‘īf (lemah)' },
    { ar: 'ضعف', id: 'Ḍu‘‘ifa — Dinilai lemah (ḍa‘īf) oleh ulama rijāl' },
    { ar: 'تركوه', id: 'Tarakūhu — Para ulama meninggalkan periwayatannya (matrūk)' },
    { ar: 'كذبوه', id: 'Kadzdzabūhu — Para ulama menuduhnya berdusta dalam hadis' },
    { ar: 'يجهل', id: 'Yujhal — Tidak dikenal identitas atau keadaannya (majhūl)' },
    { ar: 'نكرة', id: 'Nakirah — Tidak dikenal (majhūl)' },
    { ar: 'حجة', id: 'Ḥujjah — Sangat kuat dan riwayatnya menjadi hujah yang dipegang' },
    { ar: 'صالح', id: 'Ṣāliḥ — Cukup baik / layak dijadikan penguat (i‘tibār)' },
    { ar: 'لين', id: 'Layyin — Hafalannya agak lemah ringan' },
    { ar: 'بدري', id: 'Badrī — Sahabat Nabi ﷺ yang ikut serta dalam Perang Badar' },
    { ar: 'واه', id: 'Wāh — Sangat lemah riwayatnya' },
    { ar: 'له صحبة', id: 'Lahu Ṣuḥbah — Memiliki kedudukan sebagai Sahabat Nabi ﷺ (dinilai ‘udūl)' },
    { ar: 'الحافظ', id: 'Al-Ḥāfiẓ — Penghafal hadis ulung' },
    { ar: 'الصحابي', id: 'Aṣ-Ṣaḥābī — Sahabat Nabi ﷺ (dinilai ‘udūl menurut ijma‘ ulama)' },
    { ar: 'صحابى', id: 'Ṣaḥābī — Sahabat Nabi ﷺ (dinilai ‘udūl menurut ijma‘ ulama)' },
    { ar: 'شيخ', id: 'Syaikh — Guru/perawi senior yang dikenal (tingkatan tengah dalam al-Kāsyif)' },
    { ar: 'ثقة', id: 'Thiqah — Perawi terpercaya dan dapat diandalkan riwayatnya' },
    { ar: 'ثبت', id: 'Tsabat — Sangat kuat dan kokoh periwayatannya' },
    { ar: 'صدوق', id: 'Ṣadūq — Pribadi jujur dan periwayatannya diterima' },
    { ar: 'ضعيف', id: 'Ḍa‘īf — Lemah hafalannya / riwayatnya perlu diteliti lebih lanjut' },
    { ar: 'متروك', id: 'Matrūk — Ditinggalkan periwayatannya oleh para kritikus hadis' },
    { ar: 'مجهول', id: 'Majhūl — Tidak dikenal kredibilitasnya secara mendalam' },
    { ar: 'أحد العشرة', id: "Ṣaḥābī Jalīl — Sahabat Nabi ﷺ (Salah satu dari sepuluh sahabat mulia yang dijamin masuk surga)" },
    { ar: 'من العشرة', id: "Ṣaḥābī Jalīl — Sahabat Nabi ﷺ (Salah satu dari sepuluh sahabat mulia yang dijamin masuk surga)" },
    { ar: 'عشرة', id: "Ṣaḥābī Jalīl — Sahabat Nabi ﷺ (Salah satu dari sepuluh sahabat mulia yang dijamin masuk surga)" },
    { ar: 'صحابي', id: "Ṣaḥābī — Sahabat Nabi ﷺ (Seluruh sahabat dinilai 'udūl / adil menurut ijma' ulama)" },
    { ar: 'صحابية', id: "Ṣaḥābiyyah — Sahabat perempuan Nabi ﷺ (Seluruh sahabat dinilai 'udūl)" },
    { ar: 'الصحابة', id: "Ṣaḥābī — Sahabat Nabi ﷺ (Seluruh sahabat dinilai 'udūl / adil menurut ijma' ulama)" }
  ];

  let indText = preIndo;
  const hasMultiClause = /[،,.]/.test(raw);
  if (!indText && !hasMultiClause) {
    for (const item of gradeMap) {
      if (raw === item.ar) {
        indText = item.id;
        break;
      }
    }
  }
  if (!indText && /[\u0600-\u06FF]/.test(raw)) {
    const multiIndo = translateJarhQuoteIndo(raw);
    if (multiIndo) indText = multiIndo;
  }
  if (!indText) {
    for (const item of gradeMap) {
      if (raw.includes(item.ar)) {
        indText = item.id;
        break;
      }
    }
  }

  let extraNote = '';
  if (raw.includes('تشيع') || raw.includes('التشيع')) {
    extraNote = ' <span style="display:block; font-size:11.5px; color:var(--studio-secondary); margin-top:4px;">(Catatan: Ada kecenderungan dukungan politis masa awal, namun integritas hadisnya tetap lurus & terpercaya).</span>';
  }

  if (indText) {
    return `<div style="font-weight:600; color:var(--studio-primary); line-height:1.5;">${escapeHtml(indText)}${extraNote}</div>${/[\u0600-\u06FF]/.test(raw) ? `<div class="arabic" style="font-size:13px; color:var(--studio-muted); margin-top:4px; opacity:0.85; direction:rtl; text-align:right;">نص الأصل: ${escapeHtml(raw)}</div>` : ''}`;
  }
  return escapeHtml(rawStr);
}

function hasArBoundaryMatch(text, term) {
  const esc = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const rx = new RegExp(`(?:^|[^\\u0600-\\u06FF])(${esc})(?=$|[^\\u0600-\\u06FF])`);
  return rx.exec(text);
}

function translateJarhQuoteIndo(arText) {
  if (!arText) return '';
  const raw = String(arText).split(' — ')[0].replace(/[\u064B-\u065F\u0670\u0640]/g, '').trim();
  if (!raw || !/[\u0600-\u06FF]/.test(raw)) return '';

  const schMap = {
    'أحمد': 'Imam Aḥmad', 'أحمد بن حنبل': 'Imam Aḥmad',
    'ابن معين': 'Yaḥyā bin Ma‘īn', 'يحيى بن معين': 'Yaḥyā bin Ma‘īn', 'يحيى': 'Yaḥyā bin Ma‘īn',
    'أبو حاتم': 'Abū Ḥātim ar-Rāzī', 'أبو زرعة': 'Abū Zur‘ah ar-Rāzī',
    'البخاري': 'Imam al-Bukhārī', 'مسلم': 'Imam Muslim',
    'النسائي': 'Imam an-Nasā’ī', 'أبو داود': 'Imam Abū Dāwūd',
    'الترمذي': 'Imam at-Tirmidzī', 'ابن حبان': 'Ibnu Ḥibbān',
    'ابن عدي': 'Ibnu ‘Adī', 'الدارقطني': 'ad-Dāraquṭnī',
    'العجلي': 'al-‘Ijlī', 'ابن سعد': 'Ibnu Sa‘d',
    'العقيلي': 'al-‘Uqailī', 'الحاكم': 'al-Ḥākim',
    'علي': '‘Alī bin al-Madīnī', 'ابن المديني': '‘Alī bin al-Madīnī',
    'شعبة': 'Syu‘bah', 'سفيان': 'Sufyān', 'الشافعي': 'Imam asy-Syāfi‘ī'
  };

  const negExplicitTerms = [
    ['ليس بثقة', 'Laisa bi-Tsiqah (tidak dinilai tsiqah)'],
    ['وليس بثقة', 'Laisa bi-Tsiqah (tidak dinilai tsiqah)'],
    ['ليس ثقة', 'Laisa Tsiqah (tidak dinilai tsiqah)'],
    ['وليس ثقة', 'Laisa Tsiqah (tidak dinilai tsiqah)'],
    ['غير ثقة', 'Ghairu Tsiqah (bukan perawi tsiqah)'],
    ['ليس بحجة', 'Laisa bi-Ḥujjah (tidak dijadikan hujah)'],
    ['وليس بحجة', 'Laisa bi-Ḥujjah (tidak dijadikan hujah)'],
    ['لا بأس به', 'Lā ba’sa bihi (kredibel / tidak bermasalah)'],
    ['ليس به بأس', 'Laisa bihi ba’s (kredibel / tidak bermasalah)'],
    ['ما أعلم به بأسا', 'Mā a‘lamu bihi ba’san (tidak diketahui ada cacat padanya)'],
    ['ليس بالقوي', 'Laisa bil-Qawī (tidak kuat hafalannya)'],
    ['لا يحتج به', 'Lā yuḥtajju bihi (riwayatnya tidak dijadikan hujah)'],
    ['لا يتابع', 'Lā yutāba‘ (tidak ada penguat yang menyertainya)'],
    ['لا يدلس', 'Lā yudallis (tidak melakukan tadlīs)'],
  ];

  const posTerms = [
    ['أمير المؤمنين في الحديث', 'Amīrul Mu’minīn fil-Ḥadīts (derajat keilmuan tertinggi)'],
    ['أمير المؤمنين', 'Amīrul Mu’minīn'],
    ['جم المناقب', 'sangat banyak keutamaan & manaqibnya'],
    ['له صحبة وهجرة', 'Sahabat Nabi ﷺ dan ikut berhijrah'],
    ['له صحبة', 'memiliki keutamaan Sahabat Nabi ﷺ'],
    ['لها صحبة', 'memiliki keutamaan Sahabiyyah Nabi ﷺ'],
    ['أحد العشرة', 'salah satu dari 10 Sahabat yang dijamin masuk surga'],
    ['من السابقين الأولين', 'termasuk as-Sābiqūn al-Awwalūn'],
    ['أحد الأعلام', 'salah satu tokoh ulama terkemuka'],
    ['ثقة حافظ فقيه', 'Tsiqah Ḥāfiẓ Faqīh (sangat terpercaya, penghafal ulung & ahli fikih)'],
    ['ثقة حافظ', 'Tsiqah Ḥāfiẓ (sangat terpercaya & penghafal hadis ulung)'],
    ['ثقة ثبت', 'Tsiqah Tsabat (sangat terpercaya & kokoh hafalannya)'],
    ['ثقة متقن', 'Tsiqah Mutqin (sangat terpercaya, teliti & presisi)'],
    ['ثقة حجة', 'Tsiqah Ḥujjah (sangat terpercaya & menjadi hujah)'],
    ['ثقة فقيه', 'Tsiqah Faqīh (terpercaya & ahli fikih)'],
    ['ثقة عابد', 'Tsiqah ‘Ābid (terpercaya & ahli ibadah)'],
    ['ثقة مأمون', 'Tsiqah Ma’mūn (sangat terpercaya & amanah)'],
    ['إمام حجة', 'Imam besar yang menjadi hujah'],
    ['تغير حفظه بأخرة', 'hafalannya melemah di akhir hayat'],
    ['تغير بآخره', 'hafalannya berubah di akhir hayat'],
    ['اختلط بأخرة', 'mengalami ikhtilāṭ di akhir hayat'],
    ['اختلط بآخره', 'mengalami ikhtilāṭ di akhir hayat'],
    ['ربما دلس', 'terkadang melakukan tadlīs'],
    ['عن الثقات', 'periwayatannya dari para perawi tsiqah'],
    ['صدوق حسن الحديث', 'Ṣadūq Ḥasan al-Ḥadīts (jujur & hadisnya hasan)'],
    ['صدوق له أوهام', 'Ṣadūq Lahu Awhām (jujur namun punya kekeliruan)'],
    ['صدوق يخطئ', 'Ṣadūq Yukhṭi’ (jujur namun terkadang keliru)'],
    ['صدوق يهم', 'Ṣadūq Yahim (jujur namun sesekali keliru)'],
    ['صدوق', 'Ṣadūq (jujur & periwayatannya diterima)'],
    ['صالح الحديث', 'Ṣāliḥ al-Ḥadīts (layak dijadikan penguat)'],
    ['منكر الحديث', 'Munkar al-Ḥadīts (riwayatnya munkar)'],
    ['لين الحديث', 'Layyin al-Ḥadīts (hafalannya agak lemah)'],
    ['مجهول الحال', 'Majhūl al-Ḥāl (tidak diketahui detail kredibilitasnya)'],
    ['مجهول العين', 'Majhūl al-‘Ain (identitas keperawiannya tidak dikenal)'],
    ['مجهول', 'Majhūl (tidak dikenal kredibilitasnya)'],
    ['مستور', 'Mastūr (keadaannya belum tersingkap mendalam)'],
    ['مقبول', 'Maqbūl (diterima bila ada penguat)'],
    ['متروك', 'Matrūk (ditinggalkan riwayatnya)'],
    ['ضعيف جدا', 'Ḍa‘īf Jiddan (sangat lemah)'],
    ['ضعيف', 'Ḍa‘īf (lemah)'],
    ['ثقة', 'Tsiqah (terpercaya & kredibel)'],
    ['ثبت', 'Tsabat (kokoh hafalannya)'],
    ['حافظ', 'Ḥāfiẓ (penghafal hadis ulung)'],
    ['إمام', 'Imām (tokoh panutan)'],
    ['فقيه', 'Faqīh (ahli fikih)'],
    ['مشهور', 'termasyhur keutamaannya'],
    ['صحابي', 'Ṣaḥābī (Sahabat Nabi ﷺ; ‘udūl)'],
    ['صحابية', 'Ṣaḥābiyyah (Sahabat perempuan Nabi ﷺ)'],
    ['بدري', 'Ahli Perang Badr'],
    ['قواه', 'dikuatkan kredibilitasnya'],
    ['وثقوه', 'dinilai tsiqah oleh para ulama'],
    ['ضعفوه', 'dilemahkan oleh para ulama'],
    ['تركوه', 'ditinggalkan oleh para ulama']
  ];

  const immediateNegSuffix = /(?:^|[^\u0600-\u06FF])[وفب]?(?:ليس|ليست|غير|لا|لم|ما)\s*(?:ب)?$/;
  const clauses = raw.split(/[،,۔.]+/).map(s => s.trim()).filter(Boolean);
  const out = [];

  for (const cl of clauses) {
    let prefixNote = '';
    let body = cl;

    const mW = body.match(/^و?وثقه\s*:?\s*(.+)$/);
    if (mW) {
      const sch = schMap[mW[1].trim()] || mW[1].trim();
      out.push(!/[\u0600-\u06FF]/.test(sch) ? `Dinilai tsiqah oleh ${sch}` : `Dinilai tsiqah (${sch})`);
      continue;
    }
    const mD = body.match(/^و?ضعفه\s*:?\s*(.+)$/);
    if (mD) {
      const sch = schMap[mD[1].trim()] || mD[1].trim();
      out.push(`Dilemahkan oleh ${sch}`);
      continue;
    }
    const mQ = body.match(/^و?قال\s+([^:]+?)\s*:\s*(.+)$/);
    if (mQ) {
      const sch = schMap[mQ[1].trim()] || '';
      if (sch) prefixNote = `${sch} berkata: `;
      body = mQ[2].trim();
    }

    const matched = [];
    let rem = body;

    // 1. Cocokkan frasa negasi eksplisit terlebih dahulu dan hapus agar tidak tertimpa istilah positif
    for (const [ar, id] of negExplicitTerms) {
      const m = hasArBoundaryMatch(rem, ar);
      if (m) {
        if (!matched.includes(id)) matched.push(id);
        rem = (rem.slice(0, m.index + m[0].length - m[1].length) + ' ' + rem.slice(m.index + m[0].length)).trim();
      }
    }

    // 2. Cocokkan frasa positif hanya jika tidak didahului kata negasi tepat sebelumnya
    for (const [ar, id] of posTerms) {
      const m = hasArBoundaryMatch(rem, ar);
      if (m) {
        const termStart = m.index + m[0].length - m[1].length;
        const beforeCtx = rem.slice(Math.max(0, termStart - 10), termStart).trim();
        if (immediateNegSuffix.test(beforeCtx)) continue;
        if (!matched.includes(id)) matched.push(id);
        rem = (rem.slice(0, termStart) + ' ' + rem.slice(termStart + m[1].length)).trim();
        if (matched.length >= 4) break;
      }
    }

    if (matched.length > 0) {
      out.push(prefixNote + matched.join('; '));
    }
  }

  return out.join(' · ');
}

function translateCriticName(arCritic) {
  if (!arCritic) return { nama: 'Ulama Kritikus Hadis', wafat: 'Ulama Naqd', rawAr: '' };
  const raw = String(arCritic).trim();
  const criticMap = [
    { ar: 'أحمد بن حنبل', id: 'Imam Aḥmad bin Ḥanbal', w: '241 H' },
    { ar: 'يحيى بن معين', id: 'Imam Yaḥyā bin Ma‘īn', w: '233 H' },
    { ar: 'علي بن المديني', id: 'Imam ‘Alī bin al-Madīnī', w: '234 H' },
    { ar: 'البخاري', id: 'Imam Al-Bukhārī', w: '256 H' },
    { ar: 'مسلم', id: 'Imam Muslim bin al-Ḥajjāj', w: '261 H' },
    { ar: 'أبو حاتم الرازي', id: 'Imam Abū Ḥātim ar-Rāzī', w: '277 H' },
    { ar: 'أبو حاتم', id: 'Imam Abū Ḥātim ar-Rāzī', w: '277 H' },
    { ar: 'أبو زرعة الرازي', id: 'Imam Abū Zur‘ah ar-Rāzī', w: '264 H' },
    { ar: 'أبو زرعة', id: 'Imam Abū Zur‘ah ar-Rāzī', w: '264 H' },
    { ar: 'النسائي', id: 'Imam An-Nasā’ī', w: '303 H' },
    { ar: 'الترمذي', id: 'Imam At-Tirmīdzī', w: '279 H' },
    { ar: 'ابن حبان', id: 'Imam Ibnu Ḥibbān', w: '354 H' },
    { ar: 'الدارقطني', id: 'Imam Ad-Dāraquṭhnī', w: '385 H' },
    { ar: 'ابن عدي', id: 'Imam Ibnu ‘Adī', w: '365 H' },
    { ar: 'ابن سعد', id: 'Imam Ibnu Sa‘ad (Thabaqat)', w: '230 H' },
    { ar: 'مالك بن أنس', id: 'Imam Mālik bin Anas', w: '179 H' },
    { ar: 'الشافعي', id: 'Imam Asy-Syāfi‘ī', w: '204 H' },
    { ar: 'سفيان الثوري', id: 'Imam Sufyān ats-Tsaurī', w: '161 H' },
    { ar: 'شعبة بن الحجاج', id: 'Imam Syu‘bah bin al-Ḥajjāj', w: '160 H' },
    { ar: 'وكيع بن الجراح', id: 'Imam Wakī‘ bin al-Jarrāḥ', w: '197 H' },
    { ar: 'ابن حجر', id: 'Al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī', w: '852 H' },
    { ar: 'الذهبي', id: 'Al-Imām adz-Dzahabī', w: '748 H' },
    { ar: 'العجلي', id: 'Imam Al-‘Ijlī', w: '261 H' },
    { ar: 'يعقوب بن شيبة', id: 'Imam Ya‘qūb bin Syaibah', w: '262 H' },
    { ar: 'الحاكم', id: 'Imam Al-Ḥākim an-Naisābūrī', w: '405 H' },
    { ar: 'أبو داود', id: 'Imam Abū Dāwūd', w: '275 H' },
    { ar: 'العقيلي', id: 'Imam Al-‘Uqailī', w: '322 H' },
    { ar: 'ابن خراش', id: 'Ibnu Khirāsy', w: '283 H' },
    { ar: 'الساجي', id: 'Imam As-Sājī', w: '307 H' },
    { ar: 'محمد بن يحيى الذهلي', id: 'Imam Muḥammad bin Yaḥyā adz-Dzuhlī', w: '258 H' },
    { ar: 'مسلمة بن القاسم', id: 'Maslamah bin al-Qāsim al-Andalusī', w: '353 H' },
    { ar: 'محمد بن عبد الله بن نمير', id: 'Imam Ibnu Numair', w: '234 H' },
    { ar: 'أبو العباس ابن عقدة', id: 'Al-Ḥāfiẓ Ibnu ‘Uqdah', w: '332 H' },
    { ar: 'موسى بن إسحاق الخطمي', id: 'Mūsā bin Is-ḥāq al-Anṣārī', w: '297 H' }
  ];

  for (const c of criticMap) {
    if (raw.includes(c.ar)) {
      return {
        nama: c.id,
        wafat: c.w ? `Wafat ${c.w}` : 'Ulama Naqd',
        rawAr: raw
      };
    }
  }
  return { nama: raw, wafat: 'Ulama Naqd', rawAr: raw };
}

function detectJarhBadge(quote) {
  if (!quote) return '';
  const q = String(quote);
  const arPart = q.split(' — ')[0];
  const low = q.toLowerCase();
  if (arPart.includes('متروك') || arPart.includes('كذاب') || arPart.includes('وضاع') || low.includes('matrūk') || low.includes('kadzdzāb')) {
    return '<span class="rawi-cred rc-dhaif" style="font-size:10px; padding:2px 8px; margin-left:auto; background:rgba(239,68,68,0.15); color:#dc2626;">[Matruk] Ditinggalkan</span>';
  }
  if (arPart.includes('ليس بثقة') || arPart.includes('وليس بثقة') || arPart.includes('ليس ثقة') || arPart.includes('غير ثقة') || arPart.includes('ليس بحجة') || arPart.includes('ضعيف') || /(?:^|[^\u0600-\u06FF])لين(?=$|[^\u0600-\u06FF])/.test(arPart) || arPart.includes('سيء الحفظ') || arPart.includes('سيئ الحفظ') || low.includes('ḍa‘īf') || low.includes('laisa bi-tsiqah')) {
    return '<span class="rawi-cred rc-dhaif" style="font-size:10px; padding:2px 8px; margin-left:auto;">[Dhaif] Perlu Diteliti</span>';
  }
  if (arPart.includes('ثقة') || arPart.includes('أوثق') || arPart.includes('ثبت') || arPart.includes('حجة') || low.includes('tsiqah')) {
    return '<span class="rawi-cred rc-tsiqah" style="font-size:10px; padding:2px 8px; margin-left:auto;">[Tsiqah] Terpercaya</span>';
  }
  if (arPart.includes('صدوق') || arPart.includes('صالح') || arPart.includes('لا بأس به') || arPart.includes('حسن الحديث') || low.includes('ṣadūq')) {
    return '<span class="rawi-cred rc-shaduq" style="font-size:10px; padding:2px 8px; margin-left:auto;">[Shaduq] Kredibel</span>';
  }
  return '';
}

function synthesizeIndonesianBio(nameTr, nameAr, tabaqaText, kotaText, wafatText, hajarText, zahabiText, role) {
  let parts = [];
  const cleanKota = kotaText && kotaText !== '-' ? kotaText.replace(/<[^>]*>/g, '').trim() : '';
  const cleanTabaqa = tabaqaText && tabaqaText !== '-' ? tabaqaText.replace(/<[^>]*>/g, '').trim() : '';
  const cleanWafat = wafatText && wafatText !== '-' ? wafatText.replace(/<[^>]*>/g, '').trim() : '';

  let p1 = `<strong>${escapeHtml(nameTr)}</strong>`;
  if (nameAr && nameAr !== '---') p1 += ` (<span class="arabic">${escapeHtml(nameAr)}</span>)`;
  p1 += ` adalah seorang perawi hadis`;
  if (cleanTabaqa) p1 += ` dari kalangan ${escapeHtml(cleanTabaqa)}`;
  if (cleanKota) p1 += ` yang terhubung dan bermukim di wilayah ${escapeHtml(cleanKota)}`;
  p1 += `.`;
  parts.push(p1);

  if (cleanWafat) {
    parts.push(`Beliau wafat pada sekitar tahun ${escapeHtml(cleanWafat)}.`);
  }

  let pGrading = [];
  if (hajarText) {
    pGrading.push(`al-Ḥāfiẓ Ibnu Ḥajar al-‘Asqalānī dalam <em>Taqrīb at-Tahdhīb</em> mengategorikannya dalam martabat penilaian tinggi.`);
  }
  if (zahabiText) {
    pGrading.push(`Al-Imām adz-Dzahabī turut mencatat kredibilitasnya dalam kitab rijal <em>Al-Kāsyif</em>.`);
  }
  if (pGrading.length > 0) {
    parts.push(`Dalam kajian kritik sanad (Jarh wa Ta'dil), ${pGrading.join(' ')}`);
  }

  parts.push(`Riwayat hadis yang dibawanya tercantum dalam literatur Kutubus Sittah dan menjadi bagian dari rantai transmisi sanad yang terjaga integritasnya.`);

  return parts.join(' ');
}

// 1. DETAIL PERAWI (MODAL ON DESKTOP, BOTTOM SHEET ON MOBILE §79 & §93)
function showRawiDetail(nameTr, nameAr, role, status, harfId = null) {
  nameTr = cleanRawiName(nameTr, nameAr);
  const normStatus = (status || '').toLowerCase();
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

  const cleanNameEscaped = escapeJsString(nameTr);
  const thisReq = ++currentRawiModalReq;

  const shortNameAr = (() => {
    const raw = String(nameAr || "---").trim();
    const cut = raw.split(/\s+وقيل|\s*[،;؛]/)[0].trim();
    return cut.length > 48 ? cut.slice(0, 48).trim() + "…" : cut;
  })();

  const rawiHtml = `
    <div style="text-align: center; padding-top: 6px; margin-bottom: 16px;">
      <div style="font-size: 11px; font-weight: 700; color: var(--studio-muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">Profil Perawi Jalur Sanad</div>
      <div class="arabic" style="font-size: 26px; color: var(--studio-accent); margin-bottom: 6px; font-weight: normal; line-height: 1.4;">${escapeHtml(shortNameAr)}</div>
      <h3 style="font-size: 18px; font-weight: 700; color: var(--studio-primary); margin: 0 0 6px 0; letter-spacing: -0.02em;">${escapeHtml(nameTr)}</h3>
      <div style="display: flex; align-items: center; justify-content: center; gap: 8px; flex-wrap: wrap;">
        <span class="rawi-cred ${badgeClass}" style="margin: 0; font-size: 11px; padding: 3px 10px; font-weight: 700;">${getCredLabel(status)}</span>
        <span style="font-size: 12px; color: var(--studio-muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em;">${escapeHtml(formatTabaqahLabel(role))}</span>
      </div>
    </div>

    <!-- Tabs Navigasi -->
    <div class="rawi-tabs" role="tablist">
      <button type="button" class="rawi-tab-btn active" id="rawi-tab-bio" onclick="switchRawiTab('bio')">
        Profil & Nasab
      </button>
      <button type="button" class="rawi-tab-btn" id="rawi-tab-jarh" onclick="switchRawiTab('jarh')">
        Jarh wa Ta'dil <span class="rawi-tab-count" id="rawi-tab-jarh-count">...</span>
      </button>
      <button type="button" class="rawi-tab-btn" id="rawi-tab-guru" onclick="switchRawiTab('guru')">
        Guru & Murid <span class="rawi-tab-count" id="rawi-tab-guru-count">...</span>
      </button>
    </div>

    <!-- Tab 1: Bio & Nasab -->
    <div id="rawi-pane-bio" class="rawi-tab-pane">
      <div style="background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-lg); padding: 14px 16px; margin-bottom: 14px;">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
          <span style="font-size: 13px; font-weight: 700; color: var(--studio-primary);">${expl.label}</span>
        </div>
        <p style="font-size: 13px; line-height: 1.55; color: var(--studio-secondary); margin: 0;">${expl.desc}</p>
      </div>
      <div id="rawi-turats-bio">
        <div style="text-align: center; padding: 16px; color: var(--studio-muted); font-size: 12px;">Memeriksa biografi turats...</div>
      </div>
    </div>

    <!-- Tab 2: Jarh wa Ta'dil -->
    <div id="rawi-pane-jarh" class="rawi-tab-pane" style="display: none;">
      <div id="rawi-turats-jarh">
        <div style="text-align: center; padding: 20px; color: var(--studio-muted); font-size: 13px;">Memuat penilaian Jarh wa Ta'dil...</div>
      </div>
    </div>

    <!-- Tab 3: Guru Talaqqi -->
    <div id="rawi-pane-guru" class="rawi-tab-pane" style="display: none;">
      <div id="rawi-turats-guru">
        <div style="text-align: center; padding: 20px; color: var(--studio-muted); font-size: 13px;">Memuat daftar guru periwayatan...</div>
      </div>
    </div>
    
    <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-top: 20px; padding-top: 14px; border-top: 1px solid var(--studio-border);">
      <button class="pg-btn" style="flex: 1; min-height: 44px; padding: 10px 14px; font-size: 13px; font-weight: 600; display: flex; align-items: center; justify-content: center; gap: 6px;" onclick="searchHadithByRawi('${cleanNameEscaped}')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> Cari Riwayat Perawi Ini
      </button>
      <button class="export-btn" style="min-height: 44px; padding: 10px 14px; font-size: 13px; font-weight: 600; border: 1px solid var(--studio-border); background: var(--studio-surface); color: var(--studio-primary); display: flex; align-items: center; justify-content: center; gap: 6px;" onclick="openRawiInExplorer('${cleanNameEscaped}')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle></svg> Jelajah Perawi
      </button>
      <button class="export-btn" style="min-height: 44px; padding: 10px 18px; font-size: 13px; font-weight: 600; border: 1px solid var(--studio-border); background: var(--studio-surface); color: var(--studio-primary);" onclick="closeRawiModal(); closeBottomSheet();">
        Tutup
      </button>
    </div>
  `;
  
  // Mobile (<768px): tampilkan via Universal Bottom Sheet (§79 & §93)
  if (window.innerWidth <= 768) {
    openBottomSheet("Profil Perawi", rawiHtml);
  } else {
    // Desktop: tampilkan via Modal Dinamis (dibuat hanya saat diklik)
    let modal = document.getElementById('rawi-modal');
    if (!modal) {
      modal = document.createElement('div');
      modal.id = 'rawi-modal';
      modal.className = 'modal-overlay';
      modal.onclick = closeRawiModal;
      modal.innerHTML = `
        <div class="modal-content" onclick="event.stopPropagation()">
          <button class="modal-close-btn" onclick="closeRawiModal()">&times;</button>
          <div id="rawi-modal-body"></div>
        </div>
      `;
      document.body.appendChild(modal);
    }
    const body = document.getElementById('rawi-modal-body');
    if (body) {
      body.innerHTML = rawiHtml;
    }
    modal.style.display = 'flex';
    modal.classList.add('active');
  }

  // Muat data turats & database biografi secara paralel (selalu prioritaskan harf_id hasil findBio yang terverifikasi)
  const bioResolvedFirst = (typeof findBio === 'function') ? findBio(nameTr, nameAr, harfId) : null;
  const resolvedHarfId = harfId || (bioResolvedFirst && bioResolvedFirst.harf_id) || null;
  fetchRawiJarhData(nameTr, nameAr, resolvedHarfId).then(turats => {
    let biosData = (typeof window !== 'undefined' && window.RAWI_BIOS) ? window.RAWI_BIOS : null;
    if (thisReq !== currentRawiModalReq) return;
    
    const countJarhEl = document.getElementById('rawi-tab-jarh-count');
    const countGuruEl = document.getElementById('rawi-tab-guru-count');
    const bioEl = document.getElementById('rawi-turats-bio');
    const jarhEl = document.getElementById('rawi-turats-jarh');
    const guruEl = document.getElementById('rawi-turats-guru');

    // Multi-index bio lookup:
    let b = findBio(nameTr, nameAr, harfId);
    if (!b && turats) {
      b = findBio(turats.nama_singkat || turats.nama_ar, turats.nama_ar, turats.harf_id);
    }
    if (b && b.nama_ar && (!nameAr || nameAr === '---')) {
      const modalWrap = document.querySelector('#rawi-modal-body .arabic, #bottom-sheet-body .arabic');
      if (modalWrap && modalWrap.textContent.trim() === '---') {
        modalWrap.textContent = b.nama_ar;
      }
    }

    // 1. Data Ekstraksi Terpadu (Harmonisasi Turats Harf + Kutubul Rijal Bios)
    const tabaqaLabel = formatTabaqahLabel(turats?.tabaqa || b?.tabaqa || b?.generasi || role);
    let displayKunyah = turats?.kunyah || turats?.laqab 
      || (b?.sebutan && b.sebutan.includes('Kunyah:') ? b.sebutan.split('Kunyah:')[1].split(/[)—]/)[0].trim() : '')
      || (b?.bio && b.bio.includes('(Kunyah:') ? b.bio.split('(Kunyah:')[1].split(')')[0].trim() : '')
      || '-';
    if (displayKunyah !== '-') {
      displayKunyah = displayKunyah
        .replace(/وفي كتاب ابن الأثير وقيل/g, '· Catatan Ibnul Atsir:')
        .replace(/وقيل/g, '· Pendapat lain:');
    }
    const displayWafat = turats?.wafat ? (turats.wafat + ' H') 
      : (b?.wafat || (b?.bio && b.bio.includes('Wafat:') ? b.bio.split('Wafat:')[1].split('|')[0].trim() : '-'));
    const displayKotaRaw = turats?.kota_wafat || turats?.kota_tinggal
      || b?.kota
      || (b?.bio && b.bio.includes('Negeri Tinggal:') ? b.bio.split('Negeri Tinggal:')[1].split('|')[0].trim() : '-');
    const displayKota = translateKota(displayKotaRaw);
    const displayNasabRaw = turats?.nasab 
      || (b?.sebutan && b.sebutan.includes('Nasab:') ? b.sebutan.split('Nasab:')[1].trim() : '')
      || (b?.bio && b.bio.includes('(Nasab:') ? b.bio.split('(Nasab:')[1].split(')')[0].trim() : '')
      || b?.sebutan || '';
    const displayNasab = translateNasab(displayNasabRaw);

    // 1. Render Tab 1: Bio & Nasab
    if (bioEl) {
      let bioContent = `
        <div class="rawi-bio-meta-row">
          <div class="rawi-bio-meta-item">
            <div class="rawi-bio-meta-label">Tabaqah (Generasi)</div>
            <div class="rawi-bio-meta-val">${escapeHtml(tabaqaLabel)}</div>
          </div>
          <div class="rawi-bio-meta-item">
            <div class="rawi-bio-meta-label">Kunyah / Laqab</div>
            <div class="rawi-bio-meta-val">${escapeHtml(displayKunyah)}</div>
          </div>
          <div class="rawi-bio-meta-item">
            <div class="rawi-bio-meta-label">Wafat</div>
            <div class="rawi-bio-meta-val">${escapeHtml(displayWafat)}</div>
          </div>
          <div class="rawi-bio-meta-item">
            <div class="rawi-bio-meta-label">Kota Asal / Wafat</div>
            <div class="rawi-bio-meta-val">${escapeHtml(displayKota)}</div>
          </div>
        </div>
      `;

      if (displayNasab) {
        const isAr = /[\u0600-\u06FF]/.test(displayNasab);
        bioContent += `
          <div style="background: var(--studio-surface); border: 1px solid var(--studio-border); border-radius: var(--radius-md); padding: 10px 12px; margin-bottom: 12px;">
            <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--studio-muted); margin-bottom: 4px;">Nasab Lengkap</div>
            <div class="${isAr ? 'arabic' : ''}" style="font-size: 14px; line-height: 1.6; color: var(--studio-primary); ${isAr ? 'direction: rtl; text-align: right;' : ''}">${escapeHtml(displayNasab)}</div>
          </div>
        `;
      }

      // Ibn Hajar Taqrīb
      const hajarRaw = turats?.hajar 
        || (b?.penilaian && b.penilaian.includes('Taqrībut Tahdhīb') ? b.penilaian.split('Taqrībut Tahdhīb):')[1]?.split('|')[0]?.trim() : '')
        || (b?.jarh && b.jarh.includes('Taqrībut Tahdhīb') ? b.jarh.split('Taqrībut Tahdhīb):')[1]?.split('|')[0]?.trim() : '')
        || (b?.bio && b.bio.includes('Taqrībut Tahdhīb') ? b.bio.split('Taqrībut Tahdhīb):')[1]?.split('|')[0]?.trim() : '');
      if (hajarRaw) {
        bioContent += `
          <div class="martabah-box">
            <div class="martabah-box-title">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
              Taqrīb at-Tahdhīb (Al-Ḥāfiẓ Ibnu Ḥajar)
            </div>
            <div class="martabah-box-content">${translateGradeIndo(hajarRaw)}</div>
          </div>
        `;
      }

      // Adz-Dzahabi al-Kasyif
      const zahabiRaw = turats?.zahabi || (b?.penilaian && b.penilaian.includes('al-Kāsyif') ? b.penilaian.split('al-Kāsyif):')[1]?.split('|')[0]?.trim() : '');
      if (zahabiRaw) {
        bioContent += `
          <div class="martabah-box">
            <div class="martabah-box-title">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
              Al-Kāsyif / Mīzān al-I'tidāl (Al-Imām adz-Dzahabī)
            </div>
            <div class="martabah-box-content">${translateGradeIndo(zahabiRaw)}</div>
          </div>
        `;
      }

      // Full descriptive biography in Indonesian
      let bioDesc = b?.biografi ? escapeHtml(b.biografi) : '';
      if (!bioDesc) {
        bioDesc = synthesizeIndonesianBio(nameTr, nameAr, tabaqaLabel, displayKota, displayWafat, hajarRaw, zahabiRaw, role);
      }
      if (bioDesc) {
        bioContent += `
          <div style="background: var(--studio-surface); border: 1px solid var(--studio-border); border-radius: var(--radius-md); padding: 12px 14px; margin-top: 10px;">
            <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--studio-accent); margin-bottom: 6px;">Biografi Ringkas & Keistimewaan</div>
            <div style="font-size: 13px; color: var(--studio-primary); line-height: 1.6;">${bioDesc}</div>
          </div>
        `;
      } else if (b && b.peran) {
        bioContent += `
          <div style="background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-md); padding: 10px 12px; margin-top: 10px;">
            <span style="font-weight: 700; color: var(--studio-accent);">Peran Periwayatan:</span> ${escapeHtml(b.peran)}
          </div>
        `;
      }

      bioEl.innerHTML = bioContent;
    }

    // 2. Render Tab 2: Jarh wa Ta'dil (dengan deduplikasi penuh)
    let jarhList = [];
    const seenJarhKeys = new Set();
    const pushUniqueJarh = (critic, quote) => {
      const normCrit = translateCriticName(critic).nama;
      const quoteCore = String(quote || '').split(' — ')[0].replace(/[\u064B-\u065F\u0670\s:."']/g, '').trim();
      const dedupKey = `${normCrit}|${quoteCore.slice(0, 60)}`;
      if (!quoteCore || seenJarhKeys.has(dedupKey)) return;
      seenJarhKeys.add(dedupKey);
      jarhList.push({ p: critic, s: quote });
    };
    if (turats && Array.isArray(turats.jarh)) {
      for (const j of turats.jarh) {
        pushUniqueJarh(j.p, j.s);
      }
    }
    const isDuplicateJarh = (critic, quote) => {
      const normCrit = translateCriticName(critic).nama;
      const quoteCore = String(quote || '').split(' — ')[0].trim();
      return jarhList.some(j => {
        const jCore = String(j.s || '').split(' — ')[0].trim();
        const jCrit = translateCriticName(j.p).nama;
        return (quoteCore && jCore && (jCore.includes(quoteCore) || quoteCore.includes(jCore))) || (normCrit && jCrit === normCrit);
      });
    };
    if (b && b.jarh) {
      const parts = b.jarh.split('|').map(s => s.trim()).filter(Boolean);
      for (const part of parts) {
        const colonIdx = part.indexOf(':');
        const critic = colonIdx !== -1 ? part.slice(0, colonIdx).trim() : "Kutub Rijāl Turats";
        const quote = colonIdx !== -1 ? part.slice(colonIdx + 1).trim() : part;
        if (!isDuplicateJarh(critic, quote)) {
          pushUniqueJarh(critic, quote);
        }
      }
    }
    if (b && b.penilaian) {
      const parts = b.penilaian.split('|').map(s => s.trim()).filter(Boolean);
      for (const part of parts) {
        const colonIdx = part.indexOf(':');
        const critic = colonIdx !== -1 ? part.slice(0, colonIdx).trim() : "Kutub Rijāl Turats";
        const quote = colonIdx !== -1 ? part.slice(colonIdx + 1).trim() : part;
        if (!isDuplicateJarh(critic, quote)) {
          pushUniqueJarh(critic, quote);
        }
      }
    }

    if (countJarhEl) countJarhEl.textContent = jarhList.length;

    if (jarhEl) {
      if (jarhList.length === 0) {
        jarhEl.innerHTML = `
          <div style="padding: 24px 18px; text-align: center; background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-lg);">
            <div style="font-size: 13px; font-weight: 700; color: var(--studio-primary); margin-bottom: 6px;">Kredibilitas Periwayatan Terjaga</div>
            <p style="font-size: 12px; color: var(--studio-secondary); line-height: 1.6; margin: 0; max-width: 480px; margin-inline: auto;">
              Tidak ada catatan tajrīh (cacat) khusus dari para imam naqd untuk perawi ini. Riwayatnya diterima dengan status kredibilitas <strong>${escapeHtml(getCredLabel(status))}</strong>.
            </p>
          </div>
        `;
      } else {
        let jHtml = `
          <div style="font-size: 11px; color: var(--studio-muted); margin-bottom: 12px; display: flex; align-items: center; gap: 6px;">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
            Kutipan naqd verbatim dari kitab-kitab Rijāl Turats (${jarhList.length} penilaian):
          </div>
          <div style="max-height: 380px; overflow-y: auto; padding-right: 4px;">
        `;
        jHtml += jarhList.map(j => {
          const criticObj = translateCriticName(j.p);
          const badgeHtml = detectJarhBadge(j.s);
          const rawQuoteStr = String(j.s || '').trim();
          const hasSplit = rawQuoteStr.includes(' — ');
          const arQuote = hasSplit ? rawQuoteStr.split(' — ')[0].trim() : rawQuoteStr;
          const preGloss = hasSplit ? rawQuoteStr.split(' — ').slice(1).join(' — ').trim() : '';
          const isArQuote = /[\u0600-\u06FF]/.test(arQuote);
          const indoGloss = preGloss || (isArQuote ? translateJarhQuoteIndo(arQuote) : '');
          return `
          <div class="jarh-card">
            <div class="jarh-critic" style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:6px;">
              <div>
                <span style="font-weight:700; color:var(--studio-primary);">${escapeHtml(criticObj.nama)}</span>
                ${criticObj.rawAr && criticObj.rawAr !== criticObj.nama ? `<span class="arabic" style="font-size:11.5px; color:var(--studio-muted); margin-left:6px; opacity:0.85;">(${escapeHtml(criticObj.rawAr)})</span>` : ''}
              </div>
              <div style="display:flex; align-items:center; gap:6px;">
                ${badgeHtml}
                <span style="font-size: 11px; font-weight: 600; color: var(--studio-muted); background: var(--studio-deck); padding: 2px 6px; border-radius: 4px; border: 1px solid var(--studio-border);">${escapeHtml(criticObj.wafat)}</span>
              </div>
            </div>
            ${isArQuote
              ? `<div class="jarh-quote arabic" style="direction:rtl; text-align:right; font-size:14px; line-height:1.6; color:var(--studio-primary); margin-top:8px;">${escapeHtml(arQuote)}</div>${indoGloss ? `<div style="font-size:12.5px; color:var(--studio-secondary); line-height:1.5; margin-top:6px;"><strong style="color:var(--studio-accent); font-weight:600;">Ringkasan:</strong> ${escapeHtml(indoGloss)}</div>` : ''}`
              : `<div class="jarh-quote" style="font-size:13px; line-height:1.55; color:var(--studio-primary); margin-top:8px;">${escapeHtml(rawQuoteStr)}</div>`
            }
          </div>
          `;
        }).join('');
        jHtml += `</div>`;
        jarhEl.innerHTML = jHtml;
      }
    }

    // 3. Render Tab 3: Guru Talaqqi & Murid Periwayatan
    let guruList = (turats && Array.isArray(turats.guru)) ? [...turats.guru] : [];
    if (guruList.length === 0 && b && b.guru) {
      const gRaw = Array.isArray(b.guru) ? b.guru : String(b.guru).split(/[,;،]/).map(s => s.trim()).filter(Boolean);
      guruList = gRaw.map(gName => ({ nama: gName, cnt: '-' }));
    }

    let muridList = [];
    if (b && b.murid) {
      const mRaw = Array.isArray(b.murid) ? b.murid : String(b.murid).split(/[,;،]/).map(s => s.trim()).filter(Boolean);
      muridList = mRaw.map(mName => ({ nama: mName, cnt: '-' }));
    }

    if (countGuruEl) countGuruEl.textContent = guruList.length + muridList.length;

    if (guruEl) {
      if (guruList.length === 0 && muridList.length === 0) {
        guruEl.innerHTML = `
          <div style="text-align: center; padding: 24px 16px; color: var(--studio-muted); font-size: 13px;">
            Belum ada relasi guru/murid tercatat untuk perawi ini.
          </div>
        `;
      } else {
        let gHtml = '';
        if (guruList.length > 0) {
          gHtml += `
            <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--studio-muted); margin-bottom: 8px;">
              Guru Talaqqi Utama (Asy-Syuyūkh): ${guruList.length} Guru
            </div>
            <div class="guru-grid" style="max-height: 240px; overflow-y: auto; padding-right: 4px; margin-bottom: 16px;">
          `;
          gHtml += guruList.map(g => {
            const isAr = /[\u0600-\u06FF]/.test(g.nama);
            const gEsc = escapeJsString(g.nama);
            return `
            <div class="guru-card" style="cursor:pointer;" title="Klik untuk melihat profil ${escapeHtml(g.nama)}" onclick="showRawiDetail('${isAr ? '' : gEsc}', '${isAr ? gEsc : ''}', 'Guru Perawi', '')">
              <span class="guru-name ${isAr ? 'arabic' : ''}" style="${isAr ? 'font-size:14px;' : ''}">${escapeHtml(g.nama)}</span>
              ${g.cnt !== '-' ? `<span class="guru-count">${g.cnt} riwayat sanad</span>` : '<span class="guru-count">Profil &rarr;</span>'}
            </div>
          `;
          }).join('');
          gHtml += `</div>`;
        }

        if (muridList.length > 0) {
          gHtml += `
            <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--studio-muted); margin-bottom: 8px; border-top: 1px solid var(--studio-border); padding-top: 12px;">
              Murid Periwayatan (At-Talāmīdz): ${muridList.length} Murid Terkenal
            </div>
            <div class="guru-grid" style="max-height: 240px; overflow-y: auto; padding-right: 4px;">
          `;
          gHtml += muridList.map(m => {
            const isAr = /[\u0600-\u06FF]/.test(m.nama);
            const mEsc = escapeJsString(m.nama);
            return `
            <div class="guru-card" style="cursor:pointer;" title="Klik untuk melihat profil ${escapeHtml(m.nama)}" onclick="showRawiDetail('${isAr ? '' : mEsc}', '${isAr ? mEsc : ''}', 'Murid Perawi', '')">
              <span class="guru-name ${isAr ? 'arabic' : ''}">${escapeHtml(m.nama)}</span>
              <span class="guru-count">Profil &rarr;</span>
            </div>
          `;
          }).join('');
          gHtml += `</div>`;
        }

        guruEl.innerHTML = gHtml;
      }
    }

  }).catch(err => {
    console.error("Gagal sinkronisasi data turats perawi:", err);
  });
}


function openRawiByName(nm) {
  if (!nm) return;
  if (typeof closeRawiProfile === 'function') closeRawiProfile();
  const b = (typeof findBio === 'function') ? findBio(nm, null, null) : null;
  if (b && typeof showRawiDetail === 'function') {
    showRawiDetail(b.nama || nm, b.nama_ar || '', b.generasi || 'Perawi', '', b.harf_id || '');
    return;
  }
  openRawiInExplorer(nm);
}

function openRawiInExplorer(rawiName) {
  closeRawiModal();
  closeBottomSheet();
  showPage('perawi');
  const input = document.getElementById('rawi-search-input');
  if (input) {
    let clean = rawiName.replace(/\\'/g, "'").replace(/[ﷺ]/g, "").trim();
    if (clean.toLowerCase().startsWith('al-rasul') || clean.toLowerCase().startsWith('rasulullah')) clean = "Rasulullah";
    input.value = clean;
    renderRawiExplorer();
  }
}

function closeRawiModal(e) {
  const modal = document.getElementById('rawi-modal');
  if (modal) {
    modal.classList.remove('active');
    modal.style.display = 'none';
    modal.remove();
  }
}

// 2. UNIVERSAL MOBILE BOTTOM SHEET CONTROLLER (§93)
function openBottomSheet(title, htmlContent) {
  const sheet = document.getElementById('universal-bottom-sheet');
  const backdrop = document.getElementById('bottom-sheet-backdrop');
  const titleEl = document.getElementById('bottom-sheet-title');
  const contentEl = document.getElementById('bottom-sheet-content');
  if (!sheet || !backdrop || !contentEl) return;
  
  if (titleEl) titleEl.textContent = title || "Detail";
  contentEl.innerHTML = htmlContent;
  
  // Bug fix v141: CSS memakai selector `.open` (lihat index.css:2347) tetapi JS
  // sebelumnya menambah `.active` -> tidak ada aturan yang cocok, sehingga sheet
  // TIDAK PERNAH muncul di mobile (tetap visibility:hidden). Kini memakai `.open`,
  // dan `.active` tetap ditambahkan sebagai jaring pengaman bila ada CSS lain.
  backdrop.classList.add('open');
  backdrop.classList.add('active');
  sheet.classList.add('open');
  sheet.classList.add('active');
  document.body.style.overflow = 'hidden';

  // Fase 21 (v133): transisi lembut saat sheet terbuka (no-op bila animasi mati).
  try {
    if (window.SaungAnim && window.SaungAnim.enabled) window.SaungAnim.openTransition(contentEl);
  } catch (_) {}
}

function closeBottomSheet() {
  const sheet = document.getElementById('universal-bottom-sheet');
  const backdrop = document.getElementById('bottom-sheet-backdrop');
  if (sheet) { sheet.classList.remove('open'); sheet.classList.remove('active'); }
  if (backdrop) { backdrop.classList.remove('open'); backdrop.classList.remove('active'); }
  document.body.style.overflow = '';
}

// 3. QUICK COPY ACTIONS (§32 & §33)
async function copyTranslationOnly(id, event) {
  if (event) event.stopPropagation();
  const h = findHadith(id);
  if (!h || !h.terjemah) return;
  try {
    await navigator.clipboard.writeText(h.terjemah);
    showToast("Terjemahan resmi berhasil disalin!");
  } catch(e) {
    showToast("Gagal menyalin terjemahan.");
  }
}

// ==========================================================================
// EPIK 2.3 (MODUL F) — EKSPOR SITASI ILMIAH MULTI-FORMAT
// Standar: Footnote PTKIN/Kemenag, APA 7th Edition, Turabian (Notes-Biblio).
// Transliterasi memakai TRANSLIT_REGISTRY (ALA-LC) + getRomanization (Camel Lab).
// Catatan C-7: seluruh aksen UI memakai token warm amber / gold (--studio-accent).
// ==========================================================================

// Peta kunci registry kitab dari nama kitab (translit / Indonesia) → kunci TRANSLIT_REGISTRY.books
const CITATION_BOOKKEY_MAP = [
  { keys: ['bukhari', 'bukhārī'], reg: 'bukhari' },
  { keys: ['muslim'], reg: 'muslim' },
  { keys: ['tirmidzi', 'tirmidhi', 'tirmidhī'], reg: 'tirmidhi' },
  { keys: ['abu dawud', 'abi dawud', 'dāwud', 'dawud'], reg: 'abi_dawud' },
  { keys: ['nasai', 'nasā'], reg: 'an_nasai' },
  { keys: ['ibnu majah', 'ibn majah', 'mājah'], reg: 'ibn_majah' },
  { keys: ['ahmad'], reg: 'ahmad' },
  { keys: ['malik', 'mālik'], reg: 'malik' },
  { keys: ['darimi', 'dārimī'], reg: 'darimi' }
];

// Ambil entri registry kitab dari sebuah teks nama kitab (return objek registry atau null)
function resolveBookRegistry(bookText) {
  if (!bookText) return null;
  const low = String(bookText).toLowerCase();
  for (const item of CITATION_BOOKKEY_MAP) {
    if (item.keys.some(k => low.includes(k))) {
      return { key: item.reg, data: TRANSLIT_REGISTRY.books[item.reg] };
    }
  }
  return null;
}

// Ekstrak nomor hadis dari berbagai bentuk sumber ("Ṣaḥīḥ al-Bukhārī No. 1", "HR. Muslim, no. 55", dst.)
function extractHadithNumber(text) {
  if (!text) return '';
  const m = String(text).match(/No\.?\s*([\d,\-\s]+)/i) || String(text).match(/(\d+)/);
  return m ? (m[1] || m[0]).trim() : '';
}

// Bangun metadata sitasi lengkap & ternormalisasi dari objek hadis
async function resolveCitationMeta(h) {
  try { await ensureHadithDetails(h); } catch (_) {}

  // Sumber utama: utamakan mukhrij[0] (paling akurat), fallback ke sources[0]
  let bookNameRaw = '';
  let hadithNo = h.no || '';
  let babTranslit = '';

  if (h.mukhrij && h.mukhrij.length > 0) {
    const m0 = h.mukhrij[0];
    bookNameRaw = m0.n_translit || m0.n_ar || '';
    if (!hadithNo && m0.no) hadithNo = String(m0.no);
    if (m0.b_translit) babTranslit = String(m0.b_translit).split(' - ')[0].trim();
  }
  if (!bookNameRaw && h.sources && h.sources.length > 0) {
    const s = h.sources[0];
    const m = s.match(/(.*?)(?:No\.?\s*[\d,]+|$)/i);
    bookNameRaw = (m && m[1] ? m[1] : s).trim();
    if (!hadithNo) hadithNo = extractHadithNumber(s);
  }

  const reg = resolveBookRegistry(bookNameRaw) || resolveBookRegistry(h.rawi);
  const kitabTranslit = reg ? reg.data.translit : (bookNameRaw || h.rawi || 'Kutub at-Turāts');
  const kitabIndo = getIndoBookName(bookNameRaw, (h.mukhrij && h.mukhrij[0] && h.mukhrij[0].n_ar) || '') || kitabTranslit;
  const imamTranslit = reg ? reg.data.imam : (kitabTranslit);

  const rawiAwal = h.rawi_awal
    || (h.sanad && h.sanad.length > 1 ? h.sanad[1].name_translit : '')
    || 'Sahabat Nabi ﷺ';

  // Mukhrij (imam penyusun) untuk takhrij: gabungkan semua mukhrij bila ada
  let mukhrijList = '';
  if (h.mukhrij && h.mukhrij.length > 0) {
    mukhrijList = h.mukhrij
      .map(m => (m.n_translit || '') + (m.no ? ' no. ' + m.no : ''))
      .filter(Boolean)
      .join('; ');
  }

  const status = h.status || '';
  const derajat = getBadgeTranslitLabel(status) || 'Tidak disebutkan';
  const derajatAr = (TRANSLIT_REGISTRY.grades[status] && TRANSLIT_REGISTRY.grades[status].ar) || '';

  // Ekstrak tahun wafat imam dari string imam (mis. "... (w. 256 H)") untuk APA 7th.
  let wafatTahun = '';
  const wm = imamTranslit.match(/\(w\.\s*(\d+)\s*H\)/);
  if (wm) wafatTahun = wm[1] + ' H';

  return {
    id: h.id,
    kitabTranslit,
    kitabIndo,
    imamTranslit,
    babTranslit,
    hadithNo: hadithNo || '',
    rawiAwal,
    mukhrijList,
    derajat,
    derajatAr,
    wafatTahun,
    tahun: new Date().getFullYear()
  };
}

// Generator 3 format sitasi ilmiah
function buildCitation(meta, format) {
  const no = meta.hadithNo ? `no. ${meta.hadithNo}` : 'tanpa nomor';
  const bab = meta.babTranslit ? `, ${meta.babTranslit}` : '';
  const url = 'https://www.saunghadis.com';

  switch (format) {
    // 1. FOOTNOTE SKRIPSI INDONESIA (standar Kemenag/PTKIN)
    case 'ptkin': {
      return `${meta.imamTranslit}, ${meta.kitabTranslit}${bab}, ${no}, diriwayatkan dari ${meta.rawiAwal}, status: ${meta.derajat}. Diakses melalui Saung Hadis, ${url}.`;
    }
    // 2. APA 7th EDITION
    case 'apa7': {
      // Penulis = nama imam (short). Format: NamaAkhir, Inisial. (Tahun). *Judul kitab* (No. x). Penerbit. URL
      const author = meta.kitabTranslit.includes('al-Bukhārī') ? 'al-Bukhārī, A. ʿA. M.'
        : meta.kitabTranslit.includes('Muslim') ? 'Muslim, A. al-Ḥ.'
        : meta.kitabTranslit;
      // Bila nama penulis sudah berakhiran titik (inisial), jangan tambah titik kedua sebelum tanda kurung.
      const authorClean = author.endsWith('.') ? author : author + '.';
      const tahun = meta.wafatTahun || meta.tahun;
      return `${authorClean} (${tahun}). *${meta.kitabTranslit}* (No. ${meta.hadithNo || 'n/a'}). Saung Hadis: Digital Takhrij Encyclopedia. ${url}`;
    }
    // 3. TURABIAN (Notes-Bibliography)
    case 'turabian':
    default: {
      const tgl = new Date().toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' });
      return `${meta.imamTranslit}, ${meta.kitabTranslit}${bab}, ${no}, dalam "Saung Hadis: Digital Takhrij Encyclopedia", diakses ${tgl}, ${url}.`;
    }
  }
}

// Salin salah satu format dari dalam sheet
async function copyCitationFormat(id, format) {
  const h = findHadith(id);
  if (!h) return;
  const meta = await resolveCitationMeta(h);
  const text = buildCitation(meta, format);
  try {
    await navigator.clipboard.writeText(text);
    const labels = { ptkin: 'Footnote PTKIN', apa7: 'APA 7th Edition', turabian: 'Turabian' };
    showToast(`${labels[format] || 'Sitasi'} disalin ke clipboard!`);
  } catch (e) {
    showToast("Gagal menyalin sitasi.");
  }
}

// Ganti preview saat segmented control diklik
function switchCitationPreview(id, format) {
  const bodyEl = document.getElementById('citation-preview-body');
  if (!bodyEl) return;
  const h = findHadith(id);
  if (!h) return;
  resolveCitationMeta(h).then(meta => {
    bodyEl.textContent = buildCitation(meta, format);
    bodyEl.setAttribute('data-format', format);
  });
  // Update status aktif tombol segmented
  document.querySelectorAll('.citation-seg-btn').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-format') === format);
  });
  const copyBtn = document.getElementById('citation-copy-btn');
  if (copyBtn) copyBtn.setAttribute('onclick', `copyCitationFormat('${h.id}', '${format}')`);
}

// Buka bottom sheet ekspor sitasi 3 format
async function openCitationSheet(id) {
  const h = findHadith(id);
  if (!h) return;
  const meta = await resolveCitationMeta(h);

  const segBtn = (fmt, label) =>
    `<button type="button" class="citation-seg-btn${fmt === 'ptkin' ? ' active' : ''}" data-format="${fmt}" onclick="switchCitationPreview('${h.id}', '${fmt}')">${label}</button>`;

  const contentHtml = `
    <div class="citation-sheet">
      <div class="citation-seg" role="tablist">
        ${segBtn('ptkin', 'Footnote PTKIN')}
        ${segBtn('apa7', 'APA 7th')}
        ${segBtn('turabian', 'Turabian')}
      </div>

      <div class="citation-preview-card">
        <div class="citation-preview-label">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21c3 0 7-1 7-8V5c0-1.25-.756-2.017-2-2H4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2 1 0 1 0 1 1v1c0 1-1 2-2 2s-1 .008-1 1.031V20c0 1 0 1 1 1z"></path><path d="M15 21c3 0 7-1 7-8V5c0-1.25-.757-2.017-2-2h-4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2h.75c0 2.25.25 4-2.75 4v3c0 1 0 1 1 1z"></path></svg>
          Pratinjau Sitasi — <span class="citation-book-hint">${escapeHtml(meta.kitabTranslit)}${meta.hadithNo ? ' · No. ' + escapeHtml(meta.hadithNo) : ''}</span>
        </div>
        <p class="citation-preview-body" id="citation-preview-body" data-format="ptkin">${escapeHtml(buildCitation(meta, 'ptkin'))}</p>
      </div>

      <div class="citation-meta-row">
        <span class="citation-meta-chip">Derajat: <strong>${escapeHtml(meta.derajat)}${meta.derajatAr ? ' (' + escapeHtml(meta.derajatAr) + ')' : ''}</strong></span>
        <span class="citation-meta-chip">Rawi: <strong>${escapeHtml(meta.rawiAwal)}</strong></span>
      </div>

      <div class="citation-actions">
        <button type="button" class="tahqiq-btn-action citation-copy-primary" id="citation-copy-btn" onclick="copyCitationFormat('${h.id}', 'ptkin')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
          Salin ke Clipboard
        </button>
      </div>

      <p class="citation-tip">
        Transliterasi Arab memakai standar <strong>ALA-LC</strong> (konsisten Camel Lab) &amp; SKB 2 Menteri. Sumber: <strong>Saung Hadis</strong> · www.saunghadis.com
      </p>
    </div>
  `;

  openBottomSheet('Ekspor Sitasi Ilmiah', contentHtml);
}


// 4. MOBILE ACTION OVERFLOW MENU (§77 & §93)
function openHadithActionSheet(hadithId) {
  const h = findHadith(hadithId);
  if (!h) return;
  
  const contentHtml = `
    <div class="action-sheet-list">
      <button class="action-sheet-item" onclick="copyMatanOnly('${h.id}'); closeBottomSheet();">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
        <div>
          <div>Salin Matan Arab</div>
          <div class="action-sheet-item-desc">Salin teks Arab nabawi berharakat</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="copyTranslationOnly('${h.id}'); closeBottomSheet();">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
        <div>
          <div>Salin Terjemahan Resmi</div>
          <div class="action-sheet-item-desc">Salin teks terjemahan bahasa Indonesia</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="copyHadithReport('${h.id}'); closeBottomSheet();">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
        <div>
          <div>Salin Laporan Lengkap</div>
          <div class="action-sheet-item-desc">Paket lengkap: Matan, Terjemah, Sanad, & Mukhrij</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="closeBottomSheet(); openHadithCardModal('${h.id}');">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
          <circle cx="8.5" cy="8.5" r="1.5"></circle>
          <polyline points="21 15 16 10 5 21"></polyline>
        </svg>
        <div>
          <div>Bagikan Kartu Kutipan Gambar</div>
          <div class="action-sheet-item-desc">Buat kartu visual estetik untuk WhatsApp / IG Story</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="closeBottomSheet(); openCitationSheet('${h.id}');">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>
        <div>
          <div>Ekspor Sitasi Ilmiah</div>
          <div class="action-sheet-item-desc">Footnote PTKIN, APA 7th, &amp; Turabian</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="closeBottomSheet(); openFocusMode('${h.id}');">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
        <div>
          <div>Mode Baca Khusyuk (Focus Mode)</div>
          <div class="action-sheet-item-desc">Membaca hening tanpa distraksi navigasi luar</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="shareWhatsApp('${h.id}'); closeBottomSheet();">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M.057 24l1.687-6.163a11.867 11.867 0 0 1-1.587-5.946C.16 5.335 5.495 0 12.05 0a11.82 11.82 0 0 1 8.413 3.488 11.82 11.82 0 0 1 3.48 8.414c-.003 6.557-5.338 11.892-11.893 11.892a11.9 11.9 0 0 1-5.688-1.448L.057 24zM12.05 21.84c1.79 0 3.462-.476 4.96-1.31l.35-.21 3.556 1.868-.953-3.39.232-.383a9.84 9.84 0 0 0 1.62-5.43c-.003-5.45-4.44-9.888-9.89-9.888-2.645 0-5.13 1.03-7.008 2.908a9.83 9.83 0 0 0-2.88 7.01c.003 5.45 4.44 9.888 9.89 9.888z"/></svg>
        <div>
          <div>Bagikan ke WhatsApp</div>
          <div class="action-sheet-item-desc">Bagikan hadis langsung ke chat atau grup</div>
        </div>
      </button>

      <button class="action-sheet-item" onclick="closeBottomSheet(); reportHadithCorrection('${h.id}');">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--studio-accent);"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>
        <div>
          <div class="t-accent">Laporkan Koreksi / Typo</div>
          <div class="action-sheet-item-desc">Kirim masukan koreksi teks atau cacat riwayat ini</div>
        </div>
      </button>
    </div>
  `;
  
  openBottomSheet(`Opsi Hadis #${h.id}`, contentHtml);
}

function reportHadithCorrection(hadithId) {
  const h = findHadith(hadithId);
  if (!h) return;
  const bookName = (h.sources && h.sources[0]) || ('Hadis #' + h.id);
  const title = `Laporan Koreksi Hadis: ${bookName}`;
  const reportBody = `Assalamualaikum Tim Saung Hadis,\n\nSaya ingin melaporkan koreksi naskah/riwayat:\n- ID Hadis: #${h.id}\n- Rujukan: ${bookName}\n- Cuplikan Matan: ${(h.arabic || '').substring(0, 60)}...\n\nCatatan Koreksi / Typo:\n[Tuliskan koreksi atau catatan antum di sini...]`;
  
  const mailtoLink = `mailto:koreksi@saunghadis.com?subject=${encodeURIComponent(title)}&body=${encodeURIComponent(reportBody)}`;
  const waLink = `https://wa.me/?text=${encodeURIComponent(title + '\n\n' + reportBody)}`;

  const modalHtml = `
    <div style="padding: 4px 0;">
      <div style="font-size: 11px; color: var(--studio-accent); font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px;">Amanah Ilmiah &amp; Tahqiq</div>
      <h3 style="font-size: 16px; font-weight: 700; color: var(--studio-primary); margin-bottom: 8px;">Laporkan Koreksi / Typo Naskah</h3>
      <p style="font-size: 13px; color: var(--studio-muted); line-height: 1.6; margin-bottom: 14px;">
        Demi menjaga kemurnian sabda Rasulullah ﷺ dan akurasi naskah turats, kami sangat berterima kasih atas setiap koreksi dari para penuntut ilmu.
      </p>
      
      <div style="background: var(--studio-deck); border: 1px solid var(--studio-border); border-radius: var(--radius-md); padding: 10px 14px; margin-bottom: 14px; font-size: 13px;">
        <strong style="color: var(--studio-primary);">${escapeHtml(bookName)}</strong> <span style="color: var(--studio-muted);">(ID: #${h.id})</span>
      </div>

      <div style="display: flex; flex-direction: column; gap: 8px;">
        <button class="tahqiq-btn-action" style="padding: 10px 14px; justify-content: center; font-size: 13px;" onclick="navigator.clipboard.writeText(\`${reportBody.replace(/`/g, '\\`')}\`); showToast('Template koreksi disalin ke clipboard!'); closeBottomSheet();">
          Salin Format Laporan ke Clipboard
        </button>
        <a href="${mailtoLink}" class="tahqiq-btn-action" style="padding: 10px 14px; justify-content: center; font-size: 13px; text-decoration: none; text-align: center;" onclick="closeBottomSheet();">
          Kirim via Email
        </a>
        <a href="${waLink}" target="_blank" rel="noopener" class="tahqiq-btn-action" style="padding: 10px 14px; justify-content: center; font-size: 13px; text-decoration: none; text-align: center; color: var(--zanjar-green); border-color: var(--zanjar-green-border);" onclick="closeBottomSheet();">
          Kirim via WhatsApp
        </a>
      </div>
    </div>
  `;
  openBottomSheet(`Koreksi Hadis #${h.id}`, modalHtml);
}

// 5. READING & FOCUS MODE CONTROLLER (§14 & §15)
let currentFocusFontSize = 30;

function openFocusMode(hadithId) {
  const h = findHadith(hadithId);
  if (!h) return;
  
  const overlay = document.getElementById('reading-focus-overlay');
  const metaEl = document.getElementById('focus-mode-meta');
  const contentEl = document.getElementById('focus-mode-content');
  if (!overlay || !contentEl) return;
  
  let primaryBook = "";
  let hadithNo = h.no || "";
  if (h.sources && h.sources.length > 0) {
    const s = h.sources[0];
    const m = s.match(/(.*?)(?:No\.?\s*(\d+)|$)/i);
    if (m) {
      primaryBook = m[1].trim();
      if (!hadithNo && m[2]) hadithNo = m[2];
    }
  }
  const bookName = primaryBook || (h.rawi || "Kutub at-Turats");
  
  if (metaEl) {
    metaEl.innerHTML = `
      <span>${escapeHtml(bookName)}${hadithNo ? ' · No. ' + escapeHtml(hadithNo) : ''}</span>
      <span class="badge ${getBadgeClass(h.status)}" style="margin-inline-start: 8px; font-size: 11px;">${getBadgeTranslitLabel(h.status)}</span>
    `;
  }
  
  contentEl.innerHTML = `
    <div class="focus-matan-arabic" style="font-size: ${currentFocusFontSize}px;">
      ${escapeHtml(h.arabic || '')}
    </div>
    <div class="focus-trans-text">
      ${escapeHtml(h.terjemah || '')}
    </div>
    <div style="font-size: 12px; color: var(--studio-muted); border-top: 1px solid var(--studio-border); padding-top: 16px;">
      Sumber Rujukan: <strong>${escapeHtml(bookName)}</strong> ${hadithNo ? 'No. ' + escapeHtml(hadithNo) : ''} · Jalur Rawi Awal: <strong>${escapeHtml(h.rawi_awal || 'Sahabat Nabi ﷺ')}</strong>
    </div>
  `;
  
  overlay.style.display = 'flex';
  document.body.style.overflow = 'hidden';

  // Fase 21 (v133): transisi lembut saat mode baca terbuka (no-op bila animasi mati).
  try {
    if (window.SaungAnim && window.SaungAnim.enabled) window.SaungAnim.openTransition(contentEl);
  } catch (_) {}
}

function closeFocusMode() {
  const overlay = document.getElementById('reading-focus-overlay');
  if (overlay) overlay.style.display = 'none';
  document.body.style.overflow = '';
}

function adjustFocusModeFontSize(delta) {
  currentFocusFontSize = Math.max(20, Math.min(48, currentFocusFontSize + delta));
  const matanEl = document.querySelector('#focus-mode-content .focus-matan-arabic');
  if (matanEl) matanEl.style.fontSize = currentFocusFontSize + 'px';
}

// 6. COMMAND PALETTE CONTROLLER (§10 & §87)
let paletteSelectedIndex = 0;
let paletteCurrentItems = [];

function openCommandPalette() {
  const overlay = document.getElementById('command-palette-overlay');
  const input = document.getElementById('palette-search-input');
  if (!overlay || !input) return;
  
  overlay.style.display = 'flex';
  input.value = '';
  document.body.style.overflow = 'hidden';
  input.focus();
  handlePaletteSearch('');
}

function closeCommandPalette() {
  const overlay = document.getElementById('command-palette-overlay');
  if (overlay) overlay.style.display = 'none';
  document.body.style.overflow = '';
}

function handlePaletteSearch(q) {
  const resultsBox = document.getElementById('palette-results');
  if (!resultsBox) return;
  
  const query = (q || '').trim().toLowerCase();
  paletteCurrentItems = [];
  
  const actions = [
    { type: 'action', id: 'page_beranda', title: 'Beranda Saung Hadis', meta: 'Halaman Utama', icon: '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline>', run: () => showPage('beranda') },
    { type: 'action', id: 'page_cari', title: 'Pencarian Komprehensif', meta: 'Cari Hadis & Sanad', icon: '<circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line>', run: () => showPage('cari') },
    { type: 'action', id: 'page_jelajah', title: 'Jelajah Kutubut Tis\'ah', meta: '9 Kitab Induk', icon: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path>', run: () => showPage('jelajah') },
    { type: 'action', id: 'page_perpustakaan', title: 'Perpustakaan Kitab Turats (Maktabah)', meta: 'Baca Langsung & Unduh PDF Kitab Hadis', icon: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path>', run: () => showPage('perpustakaan') },
    { type: 'action', id: 'page_perawi', title: 'Ensiklopedia Perawi Hadis', meta: 'Biografi & Jarh Wa Ta\'dil', icon: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle>', run: () => showPage('perawi') },
    { type: 'action', id: 'toggle_theme', title: 'Ganti Tema (Dark / Light)', meta: 'Tampilan Visual', icon: '<circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line>', run: () => toggleTheme() }
  ];

  let filteredActions = actions.filter(a => !query || a.title.toLowerCase().includes(query) || a.meta.toLowerCase().includes(query));
  
  let hadithItems = [];
  if (query.length >= 2 && Array.isArray(ALL_HADIS)) {
    for (const h of ALL_HADIS) {
      if (hadithItems.length >= 5) break;
      const t = (h.terjemah || '').toLowerCase();
      const r = (h.rawi_awal || '').toLowerCase();
      const s = (h.sources || []).join(' ').toLowerCase();
      if (t.includes(query) || r.includes(query) || s.includes(query) || (h.id && h.id.toString() === query)) {
        hadithItems.push({
          type: 'hadith',
          id: h.id,
          title: `Hadis #${h.id}: ${(h.terjemah || '').substring(0, 55)}...`,
          meta: `${getBadgeTranslitLabel(h.status)} · ${h.rawi_awal || ''}`,
          icon: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>',
          run: () => {
            showPage('cari');
            openHadithFromJelajah(h.id);
          }
        });
      }
    }
  }

  let html = '';
  if (filteredActions.length > 0) {
    html += `<div class="palette-group-title">Aksi & Navigasi Cepat</div>`;
    filteredActions.forEach(a => {
      const idx = paletteCurrentItems.length;
      paletteCurrentItems.push(a);
      html += `
        <div class="palette-item ${idx === paletteSelectedIndex ? 'selected' : ''}" onclick="executePaletteItem(${idx})">
          <div class="palette-item-left">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--studio-accent); flex-shrink:0;">${a.icon}</svg>
            <span class="palette-item-title">${escapeHtml(a.title)}</span>
          </div>
          <span class="palette-item-meta">${escapeHtml(a.meta)}</span>
        </div>
      `;
    });
  }

  if (hadithItems.length > 0) {
    html += `<div class="palette-group-title" style="margin-top:8px;">Hasil Hadis Relevan</div>`;
    hadithItems.forEach(h => {
      const idx = paletteCurrentItems.length;
      paletteCurrentItems.push(h);
      html += `
        <div class="palette-item ${idx === paletteSelectedIndex ? 'selected' : ''}" onclick="executePaletteItem(${idx})">
          <div class="palette-item-left">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--studio-accent); flex-shrink:0;">${h.icon}</svg>
            <span class="palette-item-title">${escapeHtml(h.title)}</span>
          </div>
          <span class="palette-item-meta">${escapeHtml(h.meta)}</span>
        </div>
      `;
    });
  }

  if (paletteCurrentItems.length === 0) {
    html = `<div style="padding: 24px; text-align: center; color: var(--studio-muted); font-size: 13px;">Tidak ada perintah atau hadis yang cocok dengan "${escapeHtml(query)}".</div>`;
  }

  resultsBox.innerHTML = html;
}

function handlePaletteKeydown(e) {
  if (e.key === 'Escape') {
    closeCommandPalette();
  } else if (e.key === 'ArrowDown') {
    e.preventDefault();
    if (paletteCurrentItems.length > 0) {
      paletteSelectedIndex = (paletteSelectedIndex + 1) % paletteCurrentItems.length;
      updatePaletteSelection();
    }
  } else if (e.key === 'ArrowUp') {
    e.preventDefault();
    if (paletteCurrentItems.length > 0) {
      paletteSelectedIndex = (paletteSelectedIndex - 1 + paletteCurrentItems.length) % paletteCurrentItems.length;
      updatePaletteSelection();
    }
  } else if (e.key === 'Enter') {
    e.preventDefault();
    if (paletteCurrentItems[paletteSelectedIndex]) {
      executePaletteItem(paletteSelectedIndex);
    }
  }
}

function updatePaletteSelection() {
  const items = document.querySelectorAll('#palette-results .palette-item');
  items.forEach((el, idx) => {
    if (idx === paletteSelectedIndex) {
      el.classList.add('selected');
      el.scrollIntoView({ block: 'nearest' });
    } else {
      el.classList.remove('selected');
    }
  });
}

function executePaletteItem(index) {
  const item = paletteCurrentItems[index];
  if (item && typeof item.run === 'function') {
    closeCommandPalette();
    item.run();
  }
}

// // ==========================================================================
// EPIK 2.2: WORD-LEVEL DIFF ENGINE FOR HADITH MATAN (§4.4 C-7 & FR-D3)
// ==========================================================================
function stripHarakatForDiff(str) {
  if (!str) return '';
  return str
    .replace(/[\u064B-\u065F\u0670\u0640]/g, '') // strip harakat, sukun, shaddah, tatweel
    .replace(/[إأآٱ]/g, 'ا')
    .replace(/[ة]/g, 'ه')
    .replace(/[ى]/g, 'ي')
    .replace(/[^\u0621-\u064A\w]/g, '')
    .trim();
}

function computeWordLevelDiff(textA, textB) {
  const wordsA = (textA || '').trim().split(/\s+/).filter(Boolean);
  const wordsB = (textB || '').trim().split(/\s+/).filter(Boolean);
  
  const normA = wordsA.map(stripHarakatForDiff);
  const normB = wordsB.map(stripHarakatForDiff);
  
  const m = normA.length;
  const n = normB.length;
  
  // LCS Dynamic Programming Table
  const dp = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
  
  for (let i = 0; i < m; i++) {
    for (let j = 0; j < n; j++) {
      if (normA[i] === normB[j] && normA[i] !== '') {
        dp[i + 1][j + 1] = dp[i][j] + 1;
      } else {
        dp[i + 1][j + 1] = Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
  }
  
  let i = m;
  let j = n;
  const diffA = [];
  const diffB = [];
  let sameCount = 0;
  
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && normA[i - 1] === normB[j - 1] && normA[i - 1] !== '') {
      diffA.unshift({ type: 'same', text: wordsA[i - 1] });
      diffB.unshift({ type: 'same', text: wordsB[j - 1] });
      sameCount++;
      i--;
      j--;
    } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
      diffB.unshift({ type: 'added', text: wordsB[j - 1] });
      j--;
    } else if (i > 0 && (j === 0 || dp[i][j - 1] < dp[i - 1][j])) {
      diffA.unshift({ type: 'omitted', text: wordsA[i - 1] });
      i--;
    }
  }
  
  const maxLen = Math.max(wordsA.length, wordsB.length, 1);
  const similarityScore = Math.round((sameCount / maxLen) * 100);
  
  return {
    diffA,
    diffB,
    similarityScore,
    totalA: wordsA.length,
    totalB: wordsB.length,
    sameCount
  };
}

function renderDiffTokenHtml(tokens) {
  return tokens.map(t => {
    if (t.type === 'same') {
      return `<span>${escapeHtml(t.text)}</span>`;
    }
    if (t.type === 'added') {
      return `<span class="matan-diff-added" title="Lafaz Tambahan / Varian Redaksi">${escapeHtml(t.text)}</span>`;
    }
    if (t.type === 'omitted') {
      return `<span class="matan-diff-omitted" title="Tidak Tercantum di Riwayat Pembanding">${escapeHtml(t.text)}</span>`;
    }
    return escapeHtml(t.text);
  }).join(' ');
}

function switchDiffView(mode, btn) {
  const grid = document.getElementById('diff-split-grid');
  if (!grid) return;
  grid.classList.remove('view-a', 'view-b');
  if (mode === 'a') grid.classList.add('view-a');
  else if (mode === 'b') grid.classList.add('view-b');
  
  document.querySelectorAll('.matan-diff-mobile-nav .diff-nav-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
}

// 7. RIWAYAT COMPARISON CONTROLLER (§16, §25, §95 & C-7)
async function openParallelCompare(mainId, otherId) {
  const mainHadith = findHadith(mainId);
  const otherHadith = findHadith(otherId);
  if (!mainHadith || !otherHadith) {
    showToast("Data hadis tidak ditemukan untuk komparasi.");
    return;
  }
  
  try {
    await Promise.all([ensureHadithDetails(mainHadith), ensureHadithDetails(otherHadith)]);
  } catch (_) {}

  const overlay = document.getElementById('riwayat-compare-overlay');
  const titleEl = document.getElementById('riwayat-compare-title');
  const bodyEl = document.getElementById('riwayat-compare-body');
  if (!overlay || !bodyEl) return;
  
  if (titleEl) {
    titleEl.textContent = `Komparasi Redaksi: Hadis #${mainHadith.id} vs #${otherHadith.id}`;
  }
  
  const diff = computeWordLevelDiff(mainHadith.arabic || '', otherHadith.arabic || '');
  const renderedA = renderDiffTokenHtml(diff.diffA);
  const renderedB = renderDiffTokenHtml(diff.diffB);
  
  const sourceA = (mainHadith.sources && mainHadith.sources[0]) ? mainHadith.sources[0]
    : (mainHadith.mukhrij && mainHadith.mukhrij[0] ? `${getIndoBookName(mainHadith.mukhrij[0].n_translit, mainHadith.mukhrij[0].n_ar)}${mainHadith.mukhrij[0].no ? ' No. ' + mainHadith.mukhrij[0].no : ''}` : `Hadis #${mainHadith.id}`);
  const sourceB = (otherHadith.sources && otherHadith.sources[0]) ? otherHadith.sources[0]
    : (otherHadith.mukhrij && otherHadith.mukhrij[0] ? `${getIndoBookName(otherHadith.mukhrij[0].n_translit, otherHadith.mukhrij[0].n_ar)}${otherHadith.mukhrij[0].no ? ' No. ' + otherHadith.mukhrij[0].no : ''}` : `Hadis #${otherHadith.id}`);
  
  const rawiAwalA = mainHadith.rawi_awal || (mainHadith.sanad && mainHadith.sanad.length > 1 ? mainHadith.sanad[1].name_translit : '-');
  const rawiAwalB = otherHadith.rawi_awal || (otherHadith.sanad && otherHadith.sanad.length > 1 ? otherHadith.sanad[1].name_translit : '-');
  
  const isSameSahabat = (rawiAwalA !== '-' && rawiAwalB !== '-' && rawiSamePerson(normalizeRawiAwal(rawiAwalA), normalizeRawiAwal(rawiAwalB)));
  const relLabel = isSameSahabat ? 'Mutāba‘ah (Sahabat Sama)' : 'Syāhid (Sahabat Berbeda)';

  bodyEl.innerHTML = `
    <div class="matan-diff-card">
      <div class="matan-diff-stats-bar">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span class="badge badge-kemiripan" style="font-size:10.5px; font-weight:700;">${relLabel}</span>
          <span style="font-weight:700; color:var(--studio-primary);">Kemiripan Redaksi:</span>
          <span style="font-weight:700; color:var(--studio-accent);">${diff.similarityScore}%</span>
          <span style="color:var(--studio-muted);">(${diff.sameCount} lafaz bersesuaian)</span>
        </div>
        <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:11px; color:var(--studio-muted);">
          <span><span class="matan-diff-added fs-10">Lafaz Tambahan</span></span>
          <span><span class="matan-diff-omitted fs-10">Lafaz Diringkas (Ikhtiṣār)</span></span>
        </div>
      </div>

      <div class="matan-diff-mobile-nav">
        <button class="diff-nav-btn active" onclick="switchDiffView('split', this)">Berdampingan</button>
        <button class="diff-nav-btn" onclick="switchDiffView('a', this)">Riwayat A</button>
        <button class="diff-nav-btn" onclick="switchDiffView('b', this)">Riwayat B</button>
      </div>

      <div class="matan-diff-grid" id="diff-split-grid">
        <!-- Kolom A: Riwayat Utama -->
        <div class="matan-diff-pane pane-a">
          <div class="matan-diff-pane-header">
            <div>
              <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:var(--studio-accent);">Riwayat Utama (A)</div>
              <div style="font-size:13px; font-weight:700; color:var(--studio-primary);">${escapeHtml(sourceA)}</div>
            </div>
            <span class="badge ${getBadgeClass(mainHadith.status)} fs-10">${getBadgeTranslitLabel(mainHadith.status)}</span>
          </div>
          <div class="matan-diff-pane-body" id="diff-pane-a-body">
            <div class="matan-diff-arabic-text arabic">${renderedA}</div>
          </div>
          <div class="matan-diff-meta-box">
            <div style="font-weight:600; margin-bottom:3px; color:var(--studio-primary);">Terjemahan:</div>
            <div>${escapeHtml(mainHadith.terjemah || 'Terjemahan resmi belum tersedia.')}</div>
            <div style="margin-top:6px; font-size:11px; color:var(--studio-muted);">
              <strong>Jalur Sahabat:</strong> ${escapeHtml(rawiAwalA)}
            </div>
          </div>
        </div>

        <!-- Kolom B: Riwayat Pembanding -->
        <div class="matan-diff-pane pane-b">
          <div class="matan-diff-pane-header">
            <div>
              <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:var(--studio-accent);">Riwayat Pembanding (B)</div>
              <div style="font-size:13px; font-weight:700; color:var(--studio-primary);">${escapeHtml(sourceB)}</div>
            </div>
            <span class="badge ${getBadgeClass(otherHadith.status)} fs-10">${getBadgeTranslitLabel(otherHadith.status)}</span>
          </div>
          <div class="matan-diff-pane-body" id="diff-pane-b-body">
            <div class="matan-diff-arabic-text arabic">${renderedB}</div>
          </div>
          <div class="matan-diff-meta-box">
            <div style="font-weight:600; margin-bottom:3px; color:var(--studio-primary);">Terjemahan:</div>
            <div>${escapeHtml(otherHadith.terjemah || 'Terjemahan resmi belum tersedia.')}</div>
            <div style="margin-top:6px; font-size:11px; color:var(--studio-muted);">
              <strong>Jalur Sahabat:</strong> ${escapeHtml(rawiAwalB)}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
  
  overlay.style.display = 'flex';
  overlay.classList.add('active');
  document.body.style.overflow = 'hidden';

  // Desktop sync scrolling
  const paneA = document.getElementById('diff-pane-a-body');
  const paneB = document.getElementById('diff-pane-b-body');
  if (paneA && paneB) {
    let isSyncing = false;
    paneA.onscroll = () => {
      if (!isSyncing && window.innerWidth > 768) {
        isSyncing = true;
        paneB.scrollTop = paneA.scrollTop;
        setTimeout(() => isSyncing = false, 50);
      }
    };
    paneB.onscroll = () => {
      if (!isSyncing && window.innerWidth > 768) {
        isSyncing = true;
        paneA.scrollTop = paneB.scrollTop;
        setTimeout(() => isSyncing = false, 50);
      }
    };
  }
}

function openRiwayatComparison(mainId) {
  const h = findHadith(mainId);
  if (!h) return;
  const parallels = findParallelRiwayat(h);
  if (parallels && parallels.length > 0 && parallels[0].ph) {
    openParallelCompare(mainId, parallels[0].ph.id);
  } else {
    showToast("Belum ditemukan jalur paralel (turuq) yang cocok untuk hadis ini.");
  }
}

function closeRiwayatComparison() {
  const overlay = document.getElementById('riwayat-compare-overlay');
  if (overlay) {
    overlay.style.display = 'none';
    overlay.classList.remove('active');
  }
  document.body.style.overflow = '';
}

// 8. PROGRESSIVE DISCLOSURE TOGGLE (§53)
function getHadithDetailMode() {
  try {
    return localStorage.getItem('saung_detail_mode') || 'penelitian';
  } catch(e) {
    return 'penelitian';
  }
}

function setHadithDetailMode(mode, hadithId) {
  try {
    localStorage.setItem('saung_detail_mode', mode);
  } catch(e) {}
  
  document.querySelectorAll('.mode-toggle-btn').forEach(btn => {
    if (btn.textContent.trim().toLowerCase() === mode) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  const folios = document.querySelectorAll('.tahqiq-hero-well');
  folios.forEach(folio => {
    const parent = folio.closest('.detail-container') || folio.parentElement;
    if (parent) {
      const toolbar = parent.querySelector('.detail-toolbar');
      const sanadPanel = parent.querySelector('.tab-panel-sanad');
      const hukumPanel = parent.querySelector('.tab-panel-hukum');
      const faidahPanel = parent.querySelector('.tab-panel-faidah');
      
      if (mode === 'ringkas') {
        if (toolbar) toolbar.style.display = 'none';
        if (sanadPanel) sanadPanel.style.display = 'none';
        if (hukumPanel) hukumPanel.style.display = 'block';
        if (faidahPanel) faidahPanel.style.display = 'block';
      } else {
        if (toolbar) toolbar.style.display = '';
        if (sanadPanel) sanadPanel.style.display = '';
        if (hukumPanel) hukumPanel.style.display = '';
        if (faidahPanel) faidahPanel.style.display = '';
      }
    }
  });
  
  showToast(`Mode tampilan: ${mode === 'ringkas' ? 'Ringkas (Umum)' : 'Penelitian Ilmiah'}`);
}

// 9. GLOBAL KEYBOARD SHORTCUTS LISTENER (§10 & §15)
window.addEventListener('keydown', function(e) {
  // Command Palette (Ctrl+K or Cmd+K)
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    const overlay = document.getElementById('command-palette-overlay');
    if (overlay && overlay.style.display === 'flex') {
      closeCommandPalette();
    } else {
      openCommandPalette();
    }
  }
  // Focus Mode (Ctrl+Shift+F or Cmd+Shift+F)
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'f') {
    e.preventDefault();
    const focusOverlay = document.getElementById('reading-focus-overlay');
    if (focusOverlay && focusOverlay.style.display === 'flex') {
      closeFocusMode();
    } else {
      const activeCard = document.querySelector('.result-card.open');
      if (activeCard && activeCard.dataset && activeCard.dataset.id) {
        openFocusMode(activeCard.dataset.id);
      } else if (typeof ALL_HADIS !== 'undefined' && ALL_HADIS && ALL_HADIS.length > 0) {
        openFocusMode(ALL_HADIS[0].id);
      }
    }
  }
  // Escape closes any active dialog
  if (e.key === 'Escape') {
    closeCommandPalette();
    closeFocusMode();
    closeRiwayatComparison();
    closeBottomSheet();
    closeRawiModal();
    tutupReaderKitab();
    tutupDownloadKitab();
  }
});

function searchHadithByRawi(rawiName) {
  closeRawiModal();
  closeBottomSheet();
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
  
  // === FIX: cari dulu di data lokal (chunks/index) sebelum API eksternal ===
  const localId = SOURCE_LOOKUP[buildSourceKey(bookKey, number.toString().trim())];
  if (localId !== undefined) {
    const localHadith = HADIS_ID_MAP[localId];
    if (localHadith) {
      // tampilkan detail langsung dari data lokal (lengkap: sanad, mukhrij, ulama, fawaid)
      container.innerHTML = `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:1rem; flex-wrap:wrap;">
          ${resultsNavigationStack.length > 1 ? `<button class="back-btn" onclick="popNavigationStack()"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-inline-end:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg> Kembali</button>` : ''}
        </div>
        <div class="api-notice" style="margin-bottom:1rem;">${bookName} No. ${number}</div>
        <div class="result-card"></div>
      `;
      const card = container.querySelector('.result-card');
      openHadithFromJelajah(localHadith.id, true, card);
      return;
    }
  }
  
  let backBtnHtml = "";
  if (resultsNavigationStack.length > 1) {
    backBtnHtml = `
      <div style="margin-bottom: 1.5rem; display: flex;">
        <button class="back-btn" onclick="popNavigationStack()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="margin-inline-end:2px"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Kembali
        </button>
      </div>
    `;
  }
  
  container.innerHTML = backBtnHtml + `
    <div class="api-notice">Saung Hadis: Mengambil data dari Server Referensi Hadis Online...</div>
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding: 6rem 2rem; gap: 1.5rem;">
      <div class="spinner" style="width: 36px; height: 36px; border: 3px solid var(--studio-accent-subtle); border-top-color: var(--studio-accent); border-radius: 50%; animation: db-loading-spin 1s infinite linear;"></div>
      <div style="font-size: 14px; color: var(--studio-muted); font-weight: 500;">Menghubungkan ke API ${bookName} No. ${number}...</div>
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
      console.warn("Gading API gagal (mode luring).", err);
      const container = document.getElementById('results-container');
      if (container) {
        container.innerHTML = `
          <div class="empty">
          <div class="empty-icon"><svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>
            <h3>Hadis Belum Tersedia di Korpus Lokal</h3>
            <p>Hadis nomor ${escapeHtml(String(number))} dari ${escapeHtml(String(bookName))} belum terindeks secara lokal dan server rujukan eksternal sedang tidak dapat diakses.</p>
            <div style="display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin-top:1.5rem;">
              <button class="back-btn" onclick="popNavigationStack()">Kembali</button>
              <button class="search-btn" onclick="showPage('cari')">Cari di Korpus Lokal</button>
            </div>
          </div>`;
      }
      showToast('Hadis ini belum tersedia secara luring.');
    });
  }

// ==========================================================================
// THEME SWITCHER (Dark Mode Toggle & System Preference Sync)
// ==========================================================================
function setTheme(theme) {
  const isLight = theme === 'light';
  if (isLight) {
    document.documentElement.classList.add('light-theme');
    document.documentElement.setAttribute('data-theme', 'light');
    if (document.body) document.body.classList.add('light-theme');
  } else {
    document.documentElement.classList.remove('light-theme');
    document.documentElement.setAttribute('data-theme', 'dark');
    if (document.body) document.body.classList.remove('light-theme');
  }
  safeSetLocalStorage('saung_hadis_theme', theme);
  updateThemeIcon(theme);
}

function toggleTheme(event) {
  const current = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  const next = current === 'light' ? 'dark' : 'light';

  // Fallback jika browser belum mendukung View Transitions atau preferensi reduced motion aktif
  const isReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || isReducedMotion) {
    setTheme(next);
    return;
  }

  // Ambil koordinat titik sentuh / klik tombol tema
  let x = window.innerWidth - 32;
  let y = 32;

  const ev = event || window.event;
  if (ev && typeof ev.clientX === 'number' && ev.clientX > 0) {
    x = ev.clientX;
    y = ev.clientY;
  } else {
    const btn = document.querySelector('.theme-toggle-btn');
    if (btn) {
      const rect = btn.getBoundingClientRect();
      x = rect.left + rect.width / 2;
      y = rect.top + rect.height / 2;
    }
  }

  // Hitung radius lingkaran hingga ke sudut layar terjauh
  const endRadius = Math.hypot(
    Math.max(x, window.innerWidth - x),
    Math.max(y, window.innerHeight - y)
  );

  try {
    const transition = document.startViewTransition(() => {
      setTheme(next);
    });

    transition.ready.then(() => {
      const clipPath = [
        `circle(0px at ${x}px ${y}px)`,
        `circle(${endRadius}px at ${x}px ${y}px)`
      ];

      document.documentElement.animate(
        {
          clipPath: clipPath
        },
        {
          duration: 480,
          easing: 'cubic-bezier(0.2, 0, 0, 1)',
          pseudoElement: '::view-transition-new(root)'
        }
      );
    }).catch(() => {});
  } catch (err) {
    setTheme(next);
  }
}

function updateThemeIcon(theme) {
  const btns = document.querySelectorAll('.theme-toggle-btn');
  btns.forEach(btn => {
    if (theme === 'light') {
      btn.setAttribute('title', 'Ganti ke Mode Gelap');
      btn.setAttribute('aria-label', 'Ganti ke Mode Gelap');
    } else {
      btn.setAttribute('title', 'Ganti ke Mode Terang');
      btn.setAttribute('aria-label', 'Ganti ke Mode Terang');
    }
  });
}

function initTheme() {
  let theme = safeGetLocalStorage('saung_hadis_theme');
  if (!theme) {
    theme = (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
  }
  setTheme(theme);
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
  syncSearchWorkerDb();
}

// ==========================================================================
// INDEXEDDB DATABASE CACHING & PROGRESSIVE LOADING LOGIC
// ==========================================================================
const DB_NAME = 'saung_hadis_offline_db';
const DB_VERSION = 125;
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
          // Clear old stale chunks & index on version upgrade so Tahap 1 fixes appear immediately
          try {
            const tx = e.target.transaction;
            const store = tx.objectStore(STORE_NAME);
            store.clear();
            console.log('Old hadis cache cleared on DB upgrade to v19.');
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
            const parsed = JSON.parse(val);
            // Validasi: jika sampel hadis pertama masih versi terpotong (< 150 char atau tanpa kata niat)
            // abaikan cache dan paksa muat dari file hadis_search_index_slim.json baru
            if (Array.isArray(parsed) && parsed.length > 0) {
              const h1 = parsed.find(x => x.i === 1 || x.id === 1);
              const sampleT = h1 ? (h1.t || h1.terjemah || '') : '';
              if (sampleT.length < 150 || !sampleT.toLowerCase().includes('niat')) {
                console.log("[IndexedDB] Cache lama terdeteksi (snippet terpotong). Muat ulang versi mutakhir...");
                resolve(null);
                return;
              }
            }
            resolve(parsed);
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
  
  const sample = indexData[0];
  const isV185 = ('i' in sample && 's' in sample && 'a' in sample && 't' in sample && 'c' in sample);
  const isCompact = ('i' in sample && 'a' in sample && !('id' in sample) && !isV185);
  const isSlimJson = ('i' in sample && 't' in sample && 's' in sample && !('id' in sample) && !('a' in sample) && !isV185);
  
  if (isV185) {
    HADIS_DB = indexData.map(x => {
      const srcList = x.s ? [x.s] : [];
      let st = 'sahih';
      if (x.c === 'hs') st = 'hasan_sahih';
      else if (x.c === 'sh') st = 'sahih_atau_hasan';
      else if (x.c === 'h') st = 'hasan';
      else if (x.c === 'mk') st = 'munkar';
      else if (x.c === 'd') st = 'dhaif';
      else if (x.c === 'm') st = 'maudu';
      else if (x.c === 'pv') st = 'perlu_verifikasi';
      return {
        id: x.i,
        status: st,
        rawi_awal: '',
        sources: srcList,
        arabic: x.a || '',
        terjemah: x.t || '',
        _normArabic: x.a || '',
        _normTerjemah: x.t ? normalizeIndonesian(x.t) : '',
        _normRawiAwal: '',
        _normSources: srcList.map(s => normalizeIndonesian(s))
      };
    });
    console.log("processSearchIndex: format V185 terintegrasi terdeteksi, total:", HADIS_DB.length);
  } else if (isCompact) {
    HADIS_DB = indexData.map(x => {
      const stCode = Array.isArray(x.c) ? x.s : (x.c || x.s);
      const srcList = Array.isArray(x.c) ? x.c : (typeof x.s === 'string' && x.s.length > 2 ? [x.s] : []);
      let st = 'perlu_verifikasi';
      if (stCode === 's') st = 'sahih';
      else if (stCode === 'hs') st = 'hasan_sahih';
      else if (stCode === 'sh') st = 'sahih_atau_hasan';
      else if (stCode === 'h') st = 'hasan';
      else if (stCode === 'mk') st = 'munkar';
      else if (stCode === 'd') st = 'dhaif';
      else if (stCode === 'm') st = 'maudu';
      return {
        id: x.i,
        status: st,
        rawi_awal: x.r || '',
        sources: srcList,
        arabic: x.a || '',
        terjemah: x.t || '',
        _normArabic: x.a || '',
        _normTerjemah: null,
        _normRawiAwal: null,
        _normSources: srcList.length ? srcList.map(s => normalizeIndonesian(s)) : null
      };
    });
    console.log("processSearchIndex: format compact terdeteksi, total:", HADIS_DB.length);
  } else if (isSlimJson) {
    HADIS_DB = indexData.map(x => {
      const srcList = x.s ? [x.s] : [];
      return {
        id: x.i,
        status: 'sahih',
        rawi_awal: '',
        sources: srcList,
        arabic: '',
        terjemah: x.t || '',
        _normArabic: '',
        _normTerjemah: x.t ? normalizeIndonesian(x.t) : null,
        _normRawiAwal: '',
        _normSources: srcList.map(s => normalizeIndonesian(s))
      };
    });
    console.log("processSearchIndex: format slim json terdeteksi, total:", HADIS_DB.length);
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
    if (activePage === 'jelajah') {
      renderJelajah();
    }
    if (pendingSearchQuery) {
      const qToRun = pendingSearchQuery;
      pendingSearchQuery = null;
      runSearch(qToRun);
    }
    // Langsung sembunyikan overlay tanpa flashing (jangan panggil setLoadProgress)
    hideLoadingOverlay(overlay);
    return;
  }
  
  // Check if DYNAMIC_HADIS_INDEX or DYNAMIC_HADIS_DB is loaded (via deferred script tag)
  if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
    console.log("Memuat database dari DYNAMIC_HADIS_INDEX (defer script)...");
    processSearchIndex(DYNAMIC_HADIS_INDEX);
    groupHadithsByBook();
    isDatabaseLoaded = true;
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
    setLoadProgress(40, "Mengambil database hadis (versi ringan)...");
    const response = await fetch(getAppRoot() + 'hadis_search_index_slim.json?v=355');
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

  // 3. Fallback to loading hadis_search_index.js dynamically
  if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
    processSearchIndex(DYNAMIC_HADIS_INDEX);
    groupHadithsByBook();
    isDatabaseLoaded = true;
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
  
  setLoadProgress(90, "Memuat berkas cadangan lokal (versi ringan)...");
  const script = document.createElement('script');
  script.src = getAppRoot() + "hadis_search_index_slim.js?v=355";
  script.onload = () => {
    if (typeof DYNAMIC_HADIS_INDEX !== 'undefined' && Array.isArray(DYNAMIC_HADIS_INDEX) && DYNAMIC_HADIS_INDEX.length > 0) {
      processSearchIndex(DYNAMIC_HADIS_INDEX);
      groupHadithsByBook();
      isDatabaseLoaded = true;
      console.log("Database index dimuat sukses dari JS dinamis. Jumlah:", HADIS_DB.length);
      
      saveDatabaseToIndexedDB(DYNAMIC_HADIS_INDEX);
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
    setLoadProgress(0, "Gagal memuat berkas database. Periksa koneksi internet lalu muat ulang halaman.");
  };
  document.head.appendChild(script);
}

function setLoadProgress(percent, statusText) {
  // Unduhan indeks berjalan hening di background (overlay disembunyikan permanen sesuai permintaan)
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
    setTimeout(() => {
      overlay.remove();
    }, 500);
  }
}

// ==========================================================================
// INTERACTIVE MUSTHALAH SIMULATOR LOGIC
// ==========================================================================
;

// ==========================================================================
// INPUT CONTROLLERS & KEYBOARD EVENTS
// ==========================================================================
// DYNAMIC HERO GREETING (Sapaan Ramah & Santun)
// Sapaan santai, bersahabat, kontekstual waktu, berganti halus tiap 8 detik
// atau saat disentuh/klik langsung oleh pengguna.
// ==========================================================================
function initDynamicHeroTitle() {
  const el = document.getElementById('hero-dynamic-title');
  if (!el) return;

  const hour = new Date().getHours();
  let timeCategory = 'siang';
  if (hour >= 4 && hour < 11) timeCategory = 'pagi';
  else if (hour >= 11 && hour < 15) timeCategory = 'siang';
  else if (hour >= 15 && hour < 18) timeCategory = 'sore';
  else timeCategory = 'malam';

  // Kumpulan sapaan interaktif, ramah, dan terstandar turats (tanpa istilah 'tadabbur' yang khusus Al-Qur'an)
  const timeGreetings = {
    pagi: [
      'Mau menelusuri hadis apa pagi ini?',
      'Awali hari dengan mutiara sabda Nabi ﷺ apa?',
      'Ingin mengkaji hadis shahih apa hari ini?',
      'Sedang mencari rujukan hadis tentang apa?',
      'Mau menelaah riwayat hadis apa pagi ini?',
      'Apa tema sunnah yang ingin dipelajari hari ini?',
      'Ingin memeriksa derajat hadis apa pagi ini?'
    ],
    siang: [
      'Mau mencari hadis apa hari ini?',
      'Ingin menelaah riwayat hadis apa siang ini?',
      'Lagi butuh rujukan hadis shahih tentang apa?',
      'Mau mendalami faedah hadis nabawi apa?',
      'Sedang meneliti tema hadis apa hari ini?',
      'Cari derajat atau silsilah sanad hadis apa?',
      'Ingin memeriksa keshahihan riwayat apa?'
    ],
    sore: [
      'Mau menyimak hadis apa sore ini?',
      'Ingin mengkaji mutiara hadis apa sore ini?',
      'Sedang mencari takhrij riwayat apa hari ini?',
      'Mau menelusuri perawi atau sanad hadis apa?',
      'Ada topik hadis yang sedang ingin diperiksa?',
      'Lagi ingin mendalami sunnah tentang apa sore ini?',
      'Mau menelaah sabda Rasulullah ﷺ apa sore ini?'
    ],
    malam: [
      'Mau mendalami hadis apa malam ini?',
      'Ingin mengkaji riwayat nabawi apa malam ini?',
      'Malam ini ingin menelaah hadis tentang apa?',
      'Sedang mencari faedah atau syarah hadis apa?',
      'Mau meneliti derajat keshahihan hadis apa?',
      'Ada sanad riwayat yang ingin ditelusuri malam ini?',
      'Ingin membaca mutiara hadis apa malam ini?'
    ]
  };

  const pool = timeGreetings[timeCategory] || timeGreetings.siang;
  
  // Pilih satu kalimat sapaan secara otomatis saat pengguna membuka web (stabil dan tidak terus-menerus berubah)
  const currentIndex = Math.floor(Math.random() * pool.length);
  el.textContent = pool[currentIndex];
}

// ==========================================================================
function initializeApp() {
  if (typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA && !PERPUSTAKAAN_DATA) {
    PERPUSTAKAAN_DATA = window.PERPUSTAKAAN_STATIC_DATA;
  }
  initTheme();
  initDynamicHeroTitle();
  
  // Global Shortcut Command Deck (Cmd+K / Ctrl+K / Esc)
  window.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      showPage('cari');
      const input = document.getElementById('q-search') || document.getElementById('q-home');
      if (input) { input.focus(); input.select(); }
    } else if (e.key === 'Escape') {
      closeRawiModal();
      closeRawiProfile();
    }
  });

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
          // Deteksi huruf Arab: picu unduh index teks-penuh (FTS) SEGERA,
          // tanpa menunggu timer 60 detik. Index ringkas hanya menyimpan
          // ±100 karakter pertama, sehingga pencarian Arab sering meleset
          // bila FTS belum tersedia. ensureFtsIndexLoaded() idempoten
          // (aman dipanggil berulang, hanya mengunduh sekali).
          if (typeof ensureFtsIndexLoaded === 'function') {
            ensureFtsIndexLoaded();
          }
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
  
  
  // Render initial homepage components immediately with fallback data (frame 1)
  
  // Database loading is triggered on-demand by user interaction, navigation, or deep-link
  let dbLoadScheduled = false;
  const triggerDbLoad = () => {
    if (dbLoadScheduled || isDatabaseLoaded) return;
    dbLoadScheduled = true;
    loadHadisDatabase();
  };
  window.triggerDbLoad = triggerDbLoad;

  // Trigger cerdas: muat database HANYA saat pengguna benar-benar mengetik pencarian atau submit
  const homeInput = document.getElementById('q-home');
  const searchInput = document.getElementById('q-search');
  const handleSearchIntent = (e) => {
    const val = (e.target && e.target.value) ? e.target.value.trim() : '';
    if (val.length >= 2 || e.key === 'Enter') {
      triggerDbLoad();
    }
  };
  if (homeInput) {
    homeInput.addEventListener('input', handleSearchIntent, { passive: true });
    homeInput.addEventListener('keydown', handleSearchIntent, { passive: true });
  }
  if (searchInput) {
    searchInput.addEventListener('input', handleSearchIntent, { passive: true });
    searchInput.addEventListener('keydown', handleSearchIntent, { passive: true });
  }

  // Muat jika tombol cari ditekan
  document.querySelectorAll('.search-btn').forEach(btn => {
    btn.addEventListener('click', triggerDbLoad, { once: true, passive: true });
  });

  // Muat dengan santai saat browser menganggur (idle), tanpa menyandera interaksi klik
  if ('requestIdleCallback' in window) {
    requestIdleCallback(() => triggerDbLoad(), { timeout: 6000 });
  } else {
    setTimeout(triggerDbLoad, 4000);
  }

  // Deep-link: jika ada rute aktif (/hadis/..., /kitab/...), jalankan rute segera
  const hasInitialRoute = (location.pathname && location.pathname !== '/' && location.pathname !== '/index.html') 
    || (location.hash && location.hash.length > 1) 
    || (location.search && location.search.length > 1);
  if (hasInitialRoute) {
    openRoute();
  } else {
    // Background pre-warm saat browser idle (non-blocking, tidak menutup konten).
    // Beranda (9 kartu kitab) sudah tampil dari HTML statis, jadi indeks boleh
    // dimuat diam-diam setelah halaman tenang. Timeout jadi jaring pengaman.
    if ('requestIdleCallback' in window) {
      requestIdleCallback(() => triggerDbLoad(), { timeout: 15000 });
    } else {
      setTimeout(triggerDbLoad, 8000);
    }
  }

  // Muat index teks-penuh di belakang layar (pelengkap pencarian, opsional)
  scheduleFtsLoad();
  
  // Service worker registration is handled cleanly in index.html (sw.js)
}


// ==========================================================================
// PERMALINK & DEEP-LINK (/hadis/:id, /kitab/:kode, /perawi/:kunci)
// ==========================================================================
function pushRoute(path) {
  try { history.pushState({ route: path }, '', path); } catch (e) {}
}
const KITAB_DISPLAY = {
  bukhari: 'Ṣaḥīḥ al-Bukhārī', muslim: 'Ṣaḥīḥ Muslim', tirmidhi: 'Jāmi‘ at-Tirmidhī',
  abi_dawud: 'Sunan Abī Dāwud', an_nasai: 'Sunan an-Nasā’ī', ibn_majah: 'Sunan Ibn Mājah',
  darimi: 'Sunan ad-Dārimī', ahmad: 'Musnad Aḥmad', malik: 'Muwaṭṭa’ Mālik'
};
function kitabKodeDari(nama) {
  return Object.keys(KITAB_DISPLAY).find(k => KITAB_DISPLAY[k] === nama) || null;
}
function openRoute() {
  const rawPath = (location.pathname || '').replace(/\/+$/, '');
  if (rawPath === '/perpustakaan' || rawPath === '/maktabah' || (location.search && location.search.includes('tab=perpustakaan'))) {
    if (typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA && !PERPUSTAKAAN_DATA) {
      PERPUSTAKAAN_DATA = window.PERPUSTAKAAN_STATIC_DATA;
    }
    showPage('perpustakaan', true);
    return;
  }
  if (rawPath === '/jelajah') {
    showPage('jelajah', true);
    return;
  }
  if (rawPath === '/perawi') {
    showPage('perawi', true);
    return;
  }
  if (rawPath === '/kajian' || rawPath === '/favorit') {
    showPage('favorit', true);
    return;
  }
  if (rawPath === '/metodologi' || rawPath === '/tentang') {
    showPage('tentang', true);
    return;
  }
  // Sumber rute: window.__BOOT (halaman SEO), query string (?hadis=1), atau pathname (/hadis/:id)
  let boot = (typeof window !== 'undefined' && window.__BOOT) || null;
  if (!boot) {
    const p = new URLSearchParams(location.search);
    if (p.get('hadis')) boot = { view: 'hadis', id: p.get('hadis') };
    else if (p.get('kitab')) boot = { view: 'kitab', kode: p.get('kitab') };
    else if (p.get('perawi')) boot = { view: 'perawi', kunci: p.get('perawi') };
  }
  if (!boot) {
    const m = location.pathname.match(/^\/hadis\/(\d+)/);
    if (m) boot = { view: 'hadis', id: m[1] };
    const mk = location.pathname.match(/^\/kitab\/([a-z_]+)/);
    if (mk) boot = { view: 'kitab', kode: mk[1] };
    const mp = location.pathname.match(/^\/perawi\/([^/]+)/);
    if (mp) boot = { view: 'perawi', kunci: decodeURIComponent(mp[1]) };
  }
  if (!boot) {
    const qpTab = new URLSearchParams(location.search);
    const tabParam = (qpTab.get('tab') || '').toLowerCase();
    if (tabParam === 'cari' || location.pathname === '/cari') {
      const qCari = qpTab.get('q');
      const sc = document.getElementById('seo-content');
      if (sc) sc.remove();
      showPage('cari', true);
      if (qCari) {
        const qSearch = document.getElementById('q-search');
        if (qSearch) qSearch.value = qCari;
        runSearch(qCari);
      }
      return;
    }
    if (tabParam === 'jelajah' || location.pathname === '/jelajah') {
      const sc = document.getElementById('seo-content');
      if (sc) sc.remove();
      showPage('jelajah', true);
      return;
    }
    if (tabParam === 'perawi' || location.pathname === '/perawi') {
      const sc = document.getElementById('seo-content');
      if (sc) sc.remove();
      showPage('perawi', true);
      return;
    }
    if (tabParam === 'perpustakaan' || tabParam === 'maktabah' || location.pathname === '/perpustakaan' || location.pathname === '/maktabah') {
      const sc = document.getElementById('seo-content');
      if (sc) sc.remove();
      showPage('perpustakaan', true);
      return;
    }
  }
  if (!boot) return;
  try {
    if (document.body && document.body.classList.contains('seo-rendered')) {
      document.body.classList.remove('seo-rendered');
    }
    const sc = document.getElementById('seo-content');
    if (sc) sc.remove();

    if (boot.view === 'hadis') {
      openHadithFromJelajah(String(boot.id), true);
      return;
    }
    else if (boot.view === 'kitab') { showPage('jelajah'); selectBook(KITAB_DISPLAY[boot.kode] || boot.kode); }
    else if (boot.view === 'perawi') { showPage('perawi'); }
  } catch (e) { console.warn('route boot gagal:', e); }
  // Rute /cari?q=... — q-home & tautan yang dibagikan mengarah ke sini.
  // Sinkronkan input pencarian, lalu jalankan query.
  try {
    const qp = new URLSearchParams(location.search);
    const qCari = qp.get('q');
    if (qCari) {
      const qSearch = document.getElementById('q-search');
      if (qSearch) qSearch.value = qCari;
      showPage('cari', true);
      runSearch(qCari);
    } else if (location.pathname === '/cari') {
      showPage('cari', true);
    }
  } catch (e) { console.warn('route cari gagal:', e); }

  if (location.pathname === '/perpustakaan' || location.pathname === '/maktabah' || (location.search && location.search.includes('tab=perpustakaan'))) {
    showPage('perpustakaan', true);
  }

  // Konten statis SEO sudah selesai digantikan tampilan aplikasi
  const sc = document.getElementById('seo-content');
  if (sc) sc.remove();
}
window.addEventListener('popstate', () => {
  const m = location.pathname.match(/^\/hadis\/(\d+)/);
  if (m) { openHadithFromJelajah(m[1], true); return; }
  const mk = location.pathname.match(/^\/kitab\/([a-z_]+)/);
  if (mk) { showPage('jelajah'); selectBook(KITAB_DISPLAY[mk[1]] || mk[1]); return; }
  if (location.pathname === '/perpustakaan' || location.pathname === '/maktabah') {
    showPage('perpustakaan', true);
    return;
  }
  showPage(location.pathname === '/' ? 'beranda' : activePage || 'beranda', true);
});

// ==========================================================================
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
        <h3>Mulai Pencarian Hadis</h3>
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
        <h3>Saung Hadis</h3>
      <p style="margin-bottom: 2rem;">Ketik kata kunci potongan hadis dalam bahasa Arab maupun Indonesia di kolom atas.</p>
      
      <div class="history-wrap" style="max-width: 500px; margin: 0 auto; text-align: center;">
        <div style="font-size: 11px; font-weight: 700; color: var(--studio-muted); margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.08em; opacity: 0.8;">Pencarian Terkini</div>
        <div style="display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-bottom: 20px;">
          ${chipsHtml}
        </div>
        <button class="clear-history-btn" onclick="clearSearchHistory()" style="background: none; border: none; font-size: 11px; font-weight: 600; color: var(--grade-maudu-text); cursor: pointer; text-decoration: underline;">✕ Hapus Riwayat</button>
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
// GLOBAL KEYBOARD SHORTCUTS (Power-user & Accessibility QoL)
// ==========================================================================
document.addEventListener('keydown', (e) => {
  // "/" focuses the search box unless already typing in a field or a search box
  if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
    const t = e.target;
    const tag = t && t.tagName ? t.tagName : '';
    const editing = tag === 'INPUT' || tag === 'TEXTAREA' || (t && t.isContentEditable);
    const inSearch = t && /q-home|q-search/i.test(t.id || '');
    if (!editing && !inSearch) {
      const el = document.getElementById('q-home') || document.getElementById('q-search');
      if (el) {
        e.preventDefault();
        el.focus();
      }
    }
  }
});

// ==========================================================================

// Initialize Background Search Worker
try {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initSearchWorker);
  } else {
    initSearchWorker();
  }
} catch(e) {
  console.warn('initSearchWorker startup error:', e);
}

// ==========================================================================
// MICRO-INTERACTIONS (Fase 7 v117)
// Interaksi halus tambahan: 3D tilt kartu, hemat CPU (event delegation + rAF).
// Otomatis nonaktif di perangkat sentuh & saat prefers-reduced-motion.
// ==========================================================================
(function initMicroInteractions() {
  var reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var finePointer = window.matchMedia &&
    window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (reduceMotion || !finePointer) return;

  var TILT_MAX = 6; // derajat kemiringan maksimum (halus, tidak ekstrem)

  function handleMove(e) {
    var card = e.target && e.target.closest ? e.target.closest('.kutub-card') : null;
    if (!card || card._raf) return;
    var rect = card.getBoundingClientRect();
    var px = (e.clientX - rect.left) / rect.width;
    var py = (e.clientY - rect.top) / rect.height;
    card._raf = requestAnimationFrame(function() {
      card._raf = 0;
      card.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
      card.style.setProperty('--my', (py * 100).toFixed(1) + '%');
      card.style.setProperty('--ry', ((px - 0.5) * 2 * TILT_MAX).toFixed(2) + 'deg');
      card.style.setProperty('--rx', ((0.5 - py) * 2 * TILT_MAX).toFixed(2) + 'deg');
    });
  }

  function handleLeave(e) {
    var card = e.target && e.target.closest ? e.target.closest('.kutub-card') : null;
    if (!card) return;
    card.style.removeProperty('--rx');
    card.style.removeProperty('--ry');
    card.style.removeProperty('--mx');
    card.style.removeProperty('--my');
  }

  document.addEventListener('mousemove', handleMove, { passive: true });
  document.addEventListener('mouseout', handleLeave, { passive: true });

  // Header "terangkat" saat halaman di-scroll (Fase 7 v117)
  var header = document.querySelector('.header');
  if (header) {
    var ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function() {
        ticking = false;
        header.classList.toggle('is-scrolled', window.scrollY > 8);
      });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }
})();

// ==========================================================================
// REVEAL ON-SCROLL (Fase 7 v117)
// Kartu & blok konten muncul halus saat masuk viewport. Kartu hadis dibuat
// dinamis, jadi MutationObserver menandai elemen baru agar ikut diamati.
// Nonaktif saat prefers-reduced-motion (elemen langsung tampil).
// ==========================================================================
(function initScrollReveal() {
  var reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduceMotion || !('IntersectionObserver' in window)) return;

  var REVEAL_SELECTOR = '.result-card, .quick-card, .rawi-card, .book-card';
  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });

  function observe(el) {
    if (el.dataset && el.dataset.revealBound) return;
    if (el.dataset) el.dataset.revealBound = '1';
    el.classList.add('reveal-on-scroll');
    observer.observe(el);
  }

  function scan(root) {
    if (!root || !root.querySelectorAll) return;
    var nodes = root.querySelectorAll(REVEAL_SELECTOR);
    for (var i = 0; i < nodes.length; i++) observe(nodes[i]);
    if (root.matches && root.matches(REVEAL_SELECTOR)) observe(root);
  }

  function start() {
    scan(document.body);
    var mo = new MutationObserver(function(mutations) {
      for (var m = 0; m < mutations.length; m++) {
        var added = mutations[m].addedNodes;
        for (var n = 0; n < added.length; n++) {
          if (added[n].nodeType === 1) scan(added[n]);
        }
      }
    });
    mo.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();

// ==========================================================================
// BACKGROUND: DOT BERMORPH MENJADI BUKU MINI (Fase 13 v124)
// Setiap titik dot perlahan NYALA & bermorph menjadi ikon BUKU TERBUKA mini
// (dua halaman miring), dengan pola BERGELOMBANG (wave) mengikuti posisi.
// Seluruh latar bergeser SANGAT PELAN (drift) dan loop tanpa batas.
// Canvas 2D native, tanpa library. Hormati prefers-reduced-motion.
// ==========================================================================
(function initBookDotBackground() {
  var canvas = document.getElementById('bg-canvas');
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext('2d');
  if (!ctx) return;

  function readTokens() {
    var cs = getComputedStyle(document.documentElement);
    function rgb(name, fb) {
      var v = (cs.getPropertyValue(name) || '').trim();
      var m = v.match(/(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/);
      return m ? [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)] : fb;
    }
    function num(name, fb) {
      var v = parseFloat(cs.getPropertyValue(name));
      return isNaN(v) ? fb : v;
    }
    return {
      color: rgb('--book-particle-idle', [245, 158, 11]),
      opacity: num('--book-particle-opacity', 0.22),
      gap: Math.max(num('--book-gap', 32), 28),
      bookW: num('--book-mini-w', 9),
      bookH: num('--book-mini-h', 7)
    };
  }
  var T = readTokens();
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = 0, H = 0;
  var cols = 0, rows = 0, gap = 0;

  function build() {
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    gap = T.gap;
    cols = Math.ceil(W / gap) + 1;
    rows = Math.ceil(H / gap) + 1;
  }

  function drawBookMini(cx, cy, w, h, alpha, col) {
    var halfW = w / 2;
    var lift = h * 0.18;
    var rgbc = 'rgba(' + col[0] + ',' + col[1] + ',' + col[2] + ',' + alpha + ')';
    ctx.strokeStyle = rgbc;
    ctx.lineWidth = 1;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';

    ctx.beginPath();
    ctx.moveTo(cx, cy + h * 0.5 - lift);
    ctx.lineTo(cx - halfW, cy + h * 0.5);
    ctx.lineTo(cx - halfW, cy - h * 0.5 + lift);
    ctx.lineTo(cx, cy - h * 0.5);
    ctx.closePath();
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(cx, cy + h * 0.5 - lift);
    ctx.lineTo(cx + halfW, cy + h * 0.5);
    ctx.lineTo(cx + halfW, cy - h * 0.5 + lift);
    ctx.lineTo(cx, cy - h * 0.5);
    ctx.closePath();
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(cx, cy - h * 0.5);
    ctx.lineTo(cx, cy + h * 0.5 - lift);
    ctx.stroke();
  }

  // OPTIMASI PERFORMA 60FPS: Gambar satu kali secara statis (Zero CPU overhead).
  // Menghilangkan 500.000 canvas API calls per detik agar bebas reg-regan / 100% 60fps.
  function renderStaticPattern() {
    build();
    ctx.clearRect(0, 0, W, H);
    var col = T.color;
    var alpha = T.opacity;

    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var x = c * gap;
        var y = r * gap;

        // Distribusi elegan: selang-seling titik dan siluet buku terbuka yang halus
        if ((r * 3 + c * 5) % 17 === 0) {
          drawBookMini(x, y, T.bookW, T.bookH, alpha * 0.75, col);
        } else {
          ctx.beginPath();
          ctx.arc(x, y, 1.0, 0, Math.PI * 2);
          ctx.fillStyle = 'rgba(' + col[0] + ',' + col[1] + ',' + col[2] + ',' + (alpha * 0.55) + ')';
          ctx.fill();
        }
      }
    }
    canvas.classList.add('is-ready');
  }

  var resizeTimer = 0;
  window.addEventListener('resize', function () {
    if (resizeTimer) clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      T = readTokens();
      renderStaticPattern();
    }, 250);
  });

  new MutationObserver(function () {
    T = readTokens();
    renderStaticPattern();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme'] });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', renderStaticPattern);
  } else {
    renderStaticPattern();
  }
})();

// ==========================================================================
// MODE BACA (v130) — terapkan ukuran font Arab yang tersimpan + pantau
// elemen matan baru yang dirender dinamis (detail hadis, dsb).
// ==========================================================================
(function initReadingPreferences() {
  function apply() {
    try { applySavedArabFontSize(); } catch (_) {}
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', apply);
  } else {
    apply();
  }
  if ('MutationObserver' in window) {
    var pending = 0;
    new MutationObserver(function () {
      if (pending) return;
      pending = requestAnimationFrame(function () {
        pending = 0;
        apply();
      });
    }).observe(document.body, { childList: true, subtree: true });
  }
})();

// ==========================================================================
// Fase 21 (v133) — ORKESTRASI ANIMASI (anime.js, lazy-load di anim.js)
// --------------------------------------------------------------------------
// Semua panggilan dibungkus try/catch dan lewat `window.SaungAnim`.
// Kalau anim.js belum siap / offline / reduced-motion → otomatis no-op,
// sehingga konten SELALU tampil (animasi hanya pemanis, bukan syarat).
// ==========================================================================
(function initSaungAnim() {
  function anim() {
    var a = window.SaungAnim;
    return (a && a.enabled) ? a : null;
  }

  function run() {
    var a = anim();
    if (!a) return;
    // Angka kitab di beranda langsung tampil pasti tanpa berkedip count-up
    // Efek 3: rantai sanad (kalau sudah ter-render lebih dulu).
    try { a.revealOrbChain(); } catch (_) {}
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
})();

// ==========================================================================
// MAKTABAH / PERPUSTAKAAN DIGITAL KITAB TURATS (v181)
// ==========================================================================
// Variabel state perpustakaan diinisialisasi di baris 700+ untuk mencegah Temporal Dead Zone (TDZ)

async function initPerpustakaanPage() {
  if (!PERPUSTAKAAN_DATA) {
    if (typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA && Array.isArray(window.PERPUSTAKAAN_STATIC_DATA) && window.PERPUSTAKAAN_STATIC_DATA.length > 0) {
      PERPUSTAKAAN_DATA = window.PERPUSTAKAAN_STATIC_DATA;
      renderPerpustakaanGrid();
      return;
    }
    await loadPerpustakaanData();
  } else {
    renderPerpustakaanGrid();
  }
}

async function loadPerpustakaanData() {
  if (!PERPUSTAKAAN_DATA && typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA && Array.isArray(window.PERPUSTAKAAN_STATIC_DATA) && window.PERPUSTAKAAN_STATIC_DATA.length > 0) {
    PERPUSTAKAAN_DATA = window.PERPUSTAKAAN_STATIC_DATA;
    renderPerpustakaanGrid();
    return;
  }
  const countInfo = document.getElementById('perpustakaan-count-info');
  const grid = document.getElementById('perpustakaan-grid');
  if (countInfo) countInfo.textContent = 'Memuat katalog perpustakaan…';
  if (grid) {
    grid.innerHTML = `
      <div style="grid-column: 1 / -1; padding: 48px 20px; text-align: center; color: var(--studio-muted);">
        <div class="db-spinner" style="width: 32px; height: 32px; border: 3px solid var(--studio-border); border-top-color: var(--studio-accent); border-radius: 50%; margin: 0 auto 16px; animation: db-spin 0.8s linear infinite;"></div>
        <div>Menyiapkan koleksi naskah digital turats…</div>
      </div>
    `;
  }
  try {
    const res = await fetch(getAppRoot() + 'perpustakaan_db.json');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    PERPUSTAKAAN_DATA = await res.json();
    renderPerpustakaanGrid();
  } catch (err) {
    if (typeof window !== 'undefined' && window.PERPUSTAKAAN_STATIC_DATA && Array.isArray(window.PERPUSTAKAAN_STATIC_DATA) && window.PERPUSTAKAAN_STATIC_DATA.length > 0) {
      PERPUSTAKAAN_DATA = window.PERPUSTAKAAN_STATIC_DATA;
      renderPerpustakaanGrid();
      return;
    }
    console.error('Gagal memuat perpustakaan_db.json:', err);
    if (grid) {
      grid.innerHTML = `
        <div style="grid-column: 1 / -1; padding: 40px 20px; text-align: center; background: var(--studio-surface); border: 1px dashed var(--studio-border); border-radius: 12px;">
          <h3 style="color: var(--studio-primary); margin-bottom: 8px;">Gagal Memuat Katalog</h3>
          <p style="color: var(--studio-muted); font-size: 13px; margin-bottom: 16px;">Terjadi kendala saat menghubungkan ke katalog perpustakaan.</p>
          <button class="kitab-btn-baca" style="max-width: 200px; margin: 0 auto;" onclick="loadPerpustakaanData()">Coba Lagi</button>
        </div>
      `;
    }
    if (countInfo) countInfo.textContent = 'Gagal memuat katalog';
  }
}

function filterPerpustakaan(kategori, el) {
  perpustakaanFilter = kategori;
  const chips = document.querySelectorAll('.perpustakaan-chip');
  chips.forEach(c => c.classList.remove('active'));
  if (el) el.classList.add('active');
  renderPerpustakaanGrid();
}

function searchPerpustakaan(val) {
  perpustakaanSearchQuery = (val || '').toLowerCase().trim();
  const clearBtn = document.getElementById('perpustakaan-search-clear');
  if (clearBtn) {
    clearBtn.style.display = perpustakaanSearchQuery ? 'block' : 'none';
  }
  renderPerpustakaanGrid();
}

function clearSearchPerpustakaan() {
  const inp = document.getElementById('perpustakaan-search-input');
  if (inp) {
    inp.value = '';
    inp.focus();
  }
  searchPerpustakaan('');
}

function renderPerpustakaanGrid() {
  if (!PERPUSTAKAAN_DATA || !Array.isArray(PERPUSTAKAAN_DATA)) return;
  const grid = document.getElementById('perpustakaan-grid');
  const countInfo = document.getElementById('perpustakaan-count-info');
  if (!grid) return;

  const filtered = PERPUSTAKAAN_DATA.filter(item => {
    // 1. Kategori filter
    if (perpustakaanFilter !== 'all' && item.kategori !== perpustakaanFilter) {
      return false;
    }
    // 2. Query filter (diacritic-insensitive)
    if (perpustakaanSearchQuery) {
      const normP = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[‘’'`ʻʿʾ]/g, '').toLowerCase();
      const q = normP(perpustakaanSearchQuery);
      const haystack = normP([
        item.judul_ar || '',
        item.judul_id || '',
        item.muallif_ar || '',
        item.muallif_id || '',
        item.tahqiq || '',
        item.penerbit || '',
        item.deskripsi || ''
      ].join(' '));
      if (!haystack.includes(q)) return false;
    }
    return true;
  });

  if (countInfo) {
    if (perpustakaanSearchQuery) {
      countInfo.textContent = `Menampilkan ${filtered.length} dari ${PERPUSTAKAAN_DATA.length} kitab (pencarian: "${perpustakaanSearchQuery}")`;
    } else if (perpustakaanFilter !== 'all') {
      const catLabels = { matan: 'Matan Hadis', syarah: 'Syarah Hadis', musthalah: 'Musthalah Hadis', rijal: "Rijal & Jarh wa Ta'dil" };
      countInfo.textContent = `Menampilkan ${filtered.length} kitab kategori ${catLabels[perpustakaanFilter] || perpustakaanFilter}`;
    } else {
      countInfo.textContent = `Menampilkan seluruh ${filtered.length} kitab mu‘tamad`;
    }
  }

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div style="grid-column: 1 / -1; padding: 48px 20px; text-align: center; background: var(--studio-surface); border: 1px dashed var(--studio-border); border-radius: 12px;">
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" style="color: var(--studio-muted); margin-bottom: 12px;"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <h3 style="color: var(--studio-primary); margin-bottom: 6px;">Tidak Ditemukan Kitab</h3>
        <p style="color: var(--studio-muted); font-size: 13.5px; margin-bottom: 16px;">Tidak ada kitab yang sesuai dengan kata kunci "${escapeHtml(perpustakaanSearchQuery)}".</p>
        <button class="kitab-btn-baca" style="max-width: 180px; margin: 0 auto;" onclick="clearSearchPerpustakaan()">Atur Ulang Pencarian</button>
      </div>
    `;
    return;
  }

  const catClassMap = {
    matan: 'cat-matan',
    syarah: 'cat-syarah',
    musthalah: 'cat-musthalah',
    rijal: 'cat-rijal'
  };

  const cardsHtml = filtered.map(item => {
    const catClass = catClassMap[item.kategori] || 'cat-matan';
    const jilidLabel = item.jilid_total > 1 ? `${item.jilid_total} Jilid` : '1 Jilid Lengkap';
    const safeId = escapeJsString(item.id);

    const shortAr = escapeHtml((item.judul_ar || '').replace(/\s*\([^)]*\)/g, '').trim()).slice(0, 42);

    return `
      <div class="kitab-card" id="card-kitab-${safeId}">
        <div>
          <div class="kitab-card-top">
            <span class="kitab-category-badge ${catClass}">${escapeHtml(item.kategori_label || item.kategori)}</span>
            <span class="kitab-jilid-badge">${escapeHtml(jilidLabel)}</span>
          </div>

          <div class="kitab-header-cover-row">
            <div class="kitab-mini-cover ${catClass}" aria-hidden="true">
              <div class="kitab-mini-cover-frame">
                <span class="kitab-mini-cover-ar arabic" dir="rtl">${shortAr}</span>
                <span class="kitab-mini-cover-cat">${escapeHtml(({ musthalah: 'Musthalah', matan: 'Matan', syarah: 'Syarah', rijal: 'Rijāl' }[item.kategori] || item.kategori_label || item.kategori))}</span>
              </div>
            </div>
            <div class="kitab-header-titles">
              <div class="kitab-title-ar arabic"><bdi dir="rtl">${escapeHtml(item.judul_ar || '')}</bdi></div>
              <h3 class="kitab-title-id">${escapeHtml(item.judul_id || '')}</h3>
            </div>
          </div>
          
          <div class="kitab-author">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9"></path><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path></svg>
            <span>${escapeHtml(item.muallif_id || item.muallif_ar || '')}</span>
          </div>

          <p class="kitab-desc">${escapeHtml(item.deskripsi || '')}</p>
        </div>

        <div>
          <div class="kitab-card-actions">
            <button class="kitab-btn-baca" onclick="bukaReaderKitab('${safeId}', 1)">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
              <span>Lihat Kitab</span>
            </button>
            <button class="kitab-btn-unduh" onclick="bukaDownloadKitab('${safeId}')">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
              <span>Unduh PDF</span>
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  grid.innerHTML = cardsHtml;
}

// currentReaderMode dideklarasikan di awal file

function extractPdfSlug(itemOrUrl) {
  if (!itemOrUrl) return '';
  let url = '';
  if (typeof itemOrUrl === 'object' && itemOrUrl) {
    if (itemOrUrl.url_baca && itemOrUrl.url_baca.includes('/flip/')) {
      url = itemOrUrl.url_baca;
    } else if (itemOrUrl.url_download && itemOrUrl.url_download.endsWith('.pdf')) {
      url = itemOrUrl.url_download;
    } else {
      url = itemOrUrl.url_baca || itemOrUrl.url_download || '';
    }
  } else {
    url = String(itemOrUrl);
  }

  const clean = url.split('?')[0].split('#')[0];
  if (clean.includes('/flip/')) {
    const slug = clean.split('/flip/').pop() || '';
    return slug.replace(/\.pdf$/i, '').trim();
  }
  const parts = clean.split('/');
  const last = parts.pop() || '';
  return last.replace(/\.pdf$/i, '').trim();
}

function getDirectPdfUrl(itemOrUrl, customFilename = '', isView = false) {
  const slug = extractPdfSlug(itemOrUrl);
  if (!slug) {
    if (typeof itemOrUrl === 'object' && itemOrUrl) {
      return itemOrUrl.url_download || itemOrUrl.url_baca || '';
    }
    return String(itemOrUrl || '');
  }
  const cleanName = (customFilename || 'Kitab_Turats').replace(/[^\w\s\u0600-\u06FF.-]/g, '').trim().replace(/\s+/g, '_');
  const filenameParam = cleanName.endsWith('.pdf') ? cleanName : `${cleanName}.pdf`;
  const viewParam = isView ? '&view=1' : '';
  return `/api/unduh?file=${encodeURIComponent(slug)}&nama=${encodeURIComponent(filenameParam)}${viewParam}`;
}

function getOriginalExternalUrl(itemOrUrl) {
  if (!itemOrUrl) return '';
  if (typeof itemOrUrl === 'string') return itemOrUrl;
  return itemOrUrl.url_baca || itemOrUrl.url_download || '';
}

function updateReaderFrame() {
  if (!currentReaderBook) return;
  const book = currentReaderBook;
  const jilidList = book.daftar_jilid || [];
  const activeJilidObj = jilidList.find(j => j.jilid === currentReaderJilid) || jilidList[0] || {};

  const titleEl = document.getElementById('reader-title');
  const authorEl = document.getElementById('reader-author');
  const kickerEl = document.getElementById('reader-kicker');
  const jilidSelectWrap = document.getElementById('reader-jilid-select-wrap');
  const jilidSelect = document.getElementById('reader-jilid-select');
  const directDownload = document.getElementById('reader-direct-download');
  const externalLink = document.getElementById('reader-external-link');
  const fallbackTab = document.getElementById('reader-fallback-tab');
  const fallbackDl = document.getElementById('reader-fallback-dl');
  const iframe = document.getElementById('reader-iframe');
  const loading = document.getElementById('reader-loading');
  const modeLabel = document.getElementById('reader-mode-label');

  if (titleEl) {
    titleEl.innerHTML = `<span>${escapeHtml(book.judul_id || '')}</span>` +
      (book.judul_ar ? `<span class="arabic" dir="rtl" style="display:block;font-size:15px;font-weight:500;color:var(--studio-accent);margin-top:2px;line-height:1.5;">${escapeHtml(book.judul_ar)}</span>` : '');
  }
  if (authorEl) authorEl.textContent = book.muallif_id || book.muallif_ar || '';
  if (kickerEl) kickerEl.textContent = `${book.kategori_label || 'Kitab Turats'} · ${book.jilid_total} Jilid`;

  // Populate Jilid Selector (hanya gunakan strip slide agar tidak ganda dengan dropdown)
  const jilidStrip = document.getElementById('reader-jilid-strip');
  if (jilidSelectWrap) jilidSelectWrap.style.display = 'none';
  if (jilidList.length > 1) {
    if (jilidStrip) {
      jilidStrip.style.display = 'flex';
      jilidStrip.innerHTML = jilidList.map(j => {
        const jNum = Number(j.jilid);
        const isActive = jNum === currentReaderJilid;
        return `<button type="button" class="reader-jilid-pill ${isActive ? 'active' : ''}" onclick="gantiJilidReaderSelect(${jNum})">${escapeHtml(j.label || ('Jilid ' + jNum))}</button>`;
      }).join('');
    }
  } else {
    if (jilidStrip) {
      jilidStrip.style.display = 'none';
      jilidStrip.innerHTML = '';
    }
  }

  const safeTitle = (book.judul_id || 'Kitab').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '_');
  const pdfFilename = `${safeTitle}_Jilid_${currentReaderJilid}.pdf`;
  const directDlUrl = getDirectPdfUrl(activeJilidObj, pdfFilename, false);
  const directViewUrl = getDirectPdfUrl(activeJilidObj, pdfFilename, true);
  const origFlipUrl = activeJilidObj.url_baca || '';

  if (directDownload) {
    directDownload.href = directDlUrl;
    directDownload.setAttribute('download', pdfFilename);
  }
  if (externalLink) {
    externalLink.href = directViewUrl;
  }
  if (fallbackTab) {
    fallbackTab.href = directViewUrl;
  }
  if (fallbackDl) {
    fallbackDl.href = directDlUrl;
    fallbackDl.setAttribute('download', pdfFilename);
  }

  if (modeLabel) {
    modeLabel.textContent = currentReaderMode === 'pdfnative' ? 'Buka Flipbook' : 'Buka PDF Cepat';
  }

  // Pilih target embed: PDF native viewer same-origin atau flipbook asli
  const targetSrc = (currentReaderMode === 'pdfnative') ? directViewUrl : (origFlipUrl || directViewUrl);
  const backupWrap = document.getElementById('reader-backup-links');
  const backupCustom = document.getElementById('reader-backup-custom');
  const backupArchive = document.getElementById('reader-backup-archive');
  const backupShamela = document.getElementById('reader-backup-shamela');
  const searchQueryAr = (book.judul_ar || book.judul_id || '').replace(/\([^)]*\)/g, '').trim();
  if (backupWrap) backupWrap.style.display = 'none';
  if (backupCustom) {
    if (activeJilidObj.url_cadangan) {
      backupCustom.href = activeJilidObj.url_cadangan;
      backupCustom.style.display = 'inline-flex';
    } else {
      backupCustom.style.display = 'none';
    }
  }
  if (backupArchive) backupArchive.href = `https://archive.org/search?query=${encodeURIComponent(searchQueryAr)}`;
  if (backupShamela) backupShamela.href = `https://shamela.ws/search?q=${encodeURIComponent(searchQueryAr)}`;
  if (iframe) {
    if (loading) {
      loading.style.display = 'flex';
      const subEl = document.getElementById('reader-loading-sub');
      if (subEl) subEl.textContent = 'Ukuran berkas asli turats berkisar 10–30 MB.';
    }
    iframe.src = targetSrc;
    clearTimeout(window._readerFallbackTimer);
    window._readerFallbackTimer = setTimeout(() => {
      const subEl = document.getElementById('reader-loading-sub');
      if (subEl && loading && loading.style.display !== 'none') {
        subEl.innerHTML = 'Pratinjau Flipbook/PDF eksternal lambat atau dibatasi peramban. Klik <strong>Tab Baru</strong>, <strong>Unduh PDF</strong>, atau cari di sumber cadangan di bawah.';
      }
      if (backupWrap && loading && loading.style.display !== 'none') {
        backupWrap.style.display = 'flex';
      }
    }, 3500);
  }
}

function toggleReaderMode() {
  currentReaderMode = currentReaderMode === 'pdfnative' ? 'flipbook' : 'pdfnative';
  updateReaderFrame();
}

function bukaReaderKitab(bookId, jilidNomor = 1) {
  if (!PERPUSTAKAAN_DATA) return;
  const book = PERPUSTAKAAN_DATA.find(b => b.id === bookId);
  if (!book) return;

  currentReaderBook = book;
  currentReaderJilid = parseInt(jilidNomor, 10) || 1;
  currentReaderMode = 'flipbook'; // Langsung buka mode Flipbook agar tampil langsung di HP maupun desktop

  updateReaderFrame();

  const modal = document.getElementById('kitab-reader-modal');
  if (modal) {
    modal.classList.add('active');
    modal.style.setProperty('display', 'flex', 'important');
    document.body.style.overflow = 'hidden';
  }
}

function gantiJilidReaderSelect(jilidVal) {
  if (!currentReaderBook) return;
  currentReaderJilid = parseInt(jilidVal, 10) || 1;
  updateReaderFrame();
}

function tutupReaderKitab() {
  clearTimeout(window._readerFallbackTimer);
  const modal = document.getElementById('kitab-reader-modal');
  const iframe = document.getElementById('reader-iframe');
  if (modal) {
    modal.classList.remove('active');
    modal.style.setProperty('display', 'none', 'important');
  }
  if (iframe) {
    iframe.src = 'about:blank';
  }
  currentReaderBook = null;
  document.body.style.overflow = '';
}

function bukaDownloadKitab(bookId) {
  if (!PERPUSTAKAAN_DATA) return;
  const book = PERPUSTAKAAN_DATA.find(b => b.id === bookId);
  if (!book) return;

  const jilidList = book.daftar_jilid || [];
  const safeBookTitle = (book.judul_id || 'Kitab').replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '_');

  if (jilidList.length === 1 && jilidList[0]) {
    const pdfFilename = `${safeBookTitle}.pdf`;
    const directDlUrl = getDirectPdfUrl(jilidList[0], pdfFilename, false);
    
    // Unduh langsung berkas PDF melalui proxy same-origin ber-Content-Disposition attachment
    const link = document.createElement('a');
    link.href = directDlUrl;
    link.download = pdfFilename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    showToast(`Memulai pengunduhan naskah ${book.judul_id}…`);
    return;
  }

  // Buka modal unduh jika ada banyak jilid
  const modal = document.getElementById('kitab-download-modal');
  const titleEl = document.getElementById('download-modal-title');
  const listEl = document.getElementById('kitab-download-list');

  if (!modal || !listEl) return;

  if (titleEl) {
    titleEl.textContent = `${book.judul_id} (${book.jilid_total} Jilid)`;
  }

  listEl.innerHTML = jilidList.map(j => {
    const safeLabel = (j.label || ("Jilid_" + String(j.jilid || ""))).replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '_');
    const dlFilename = `${safeBookTitle}_${safeLabel}.pdf`;
    const directDlUrl = getDirectPdfUrl(j, dlFilename, false);

    return `
      <div class="download-item-row">
        <div class="download-item-info">
          <span class="download-item-label">${escapeHtml(j.label)}</span>
          <span class="download-item-size">${escapeHtml(j.size || 'Format PDF')} · Naskah Resmi Bebas Login</span>
        </div>
        <a href="${escapeHtml(directDlUrl)}" download="${escapeHtml(dlFilename)}" class="btn-download-jilid" onclick="showToast('Mengunduh ${escapeJsString(j.label)}…');">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
          <span>Unduh PDF Langsung</span>
        </a>
      </div>
    `;
  }).join('');

  modal.classList.add('active');
  modal.style.setProperty('display', 'flex', 'important');
  document.body.style.overflow = 'hidden';
}

function tutupDownloadKitab() {
  const modal = document.getElementById('kitab-download-modal');
  if (modal) {
    modal.classList.remove('active');
    modal.style.setProperty('display', 'none', 'important');
  }
  document.body.style.overflow = '';
}

// ==========================================================================
// GENERATOR KARTU KUTIPAN HADIS ESTETIK (v189)
// ==========================================================================
let currentCardHadith = null;
let currentCardRatio = '1:1';     // '1:1' atau '9:16'
let currentCardTheme = 'dark';    // 'dark' atau 'parchment'

function openHadithCardModal(hadithId, event) {
  if (event) {
    event.stopPropagation();
    event.preventDefault();
  }
  const h = findHadith(hadithId);
  if (!h) {
    showToast('Hadis tidak ditemukan.');
    return;
  }
  currentCardHadith = h;
  currentCardRatio = '1:1';
  currentCardTheme = 'dark';

  updateCardOptionsUI();
  updateCardPreviewDOM();

  const modal = document.getElementById('hadis-card-modal');
  if (modal) {
    modal.classList.add('active');
    modal.style.setProperty('display', 'flex', 'important');
    document.body.style.overflow = 'hidden';
  }
}

function closeHadithCardModal() {
  const modal = document.getElementById('hadis-card-modal');
  if (modal) {
    modal.classList.remove('active');
    modal.style.setProperty('display', 'none', 'important');
  }
  document.body.style.overflow = '';
}

function setCardRatio(ratio) {
  currentCardRatio = ratio;
  updateCardOptionsUI();
  updateCardPreviewDOM();
}

function setCardTheme(theme) {
  currentCardTheme = theme;
  updateCardOptionsUI();
  updateCardPreviewDOM();
}

function updateCardOptionsUI() {
  const btn11 = document.getElementById('btn-ratio-1-1');
  const btn916 = document.getElementById('btn-ratio-9-16');
  if (btn11) btn11.classList.toggle('active', currentCardRatio === '1:1');
  if (btn916) btn916.classList.toggle('active', currentCardRatio === '9:16');

  const btnDark = document.getElementById('btn-theme-dark');
  const btnParchment = document.getElementById('btn-theme-parchment');
  if (btnDark) btnDark.classList.toggle('active', currentCardTheme === 'dark');
  if (btnParchment) btnParchment.classList.toggle('active', currentCardTheme === 'parchment');

  const container = document.getElementById('hadis-card-preview-container');
  if (container) {
    container.className = `hadis-card-preview-container ratio-${currentCardRatio.replace(':', '-')} theme-${currentCardTheme}`;
  }
}

function updateCardPreviewDOM() {
  if (!currentCardHadith) return;
  const h = currentCardHadith;
  const titleEl = document.getElementById('hadis-card-modal-title');
  const kitabEl = document.getElementById('hcard-kitab');
  const gradeEl = document.getElementById('hcard-grade');
  const arabicEl = document.getElementById('hcard-arabic');
  const transEl = document.getElementById('hcard-trans');
  const rawiEl = document.getElementById('hcard-rawi');

  const bookName = (h.sources && h.sources[0]) || 'Kitab Hadis';
  if (titleEl) titleEl.textContent = `Kutipan ${bookName}`;
  if (kitabEl) kitabEl.textContent = bookName;
  if (gradeEl) {
    const gradeLabel = getBadgeTranslitLabel(h.status, true);
    gradeEl.textContent = gradeLabel || 'Ṣaḥīḥ';
  }

  // Teks Arab
  if (arabicEl) {
    arabicEl.textContent = (h.arabic || '').trim();
  }

  // Terjemah
  if (transEl) {
    transEl.textContent = `“${(h.terjemah || '').trim()}”`;
  }

  // Rawi
  if (rawiEl) {
    rawiEl.textContent = h.rawi_awal ? `Perawi: ${h.rawi_awal}` : 'Kutub at-Turāts';
  }
}

// Canvas High-Res Drawing Engine (1080p)
function renderHadithCardCanvas() {
  if (!currentCardHadith) return null;
  const h = currentCardHadith;
  const canvas = document.getElementById('hadis-export-canvas') || document.createElement('canvas');
  
  const isSquare = currentCardRatio === '1:1';
  const width = 1080;
  const height = isSquare ? 1080 : 1920;
  
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  const isDark = currentCardTheme === 'dark';

  // 1. Latar Belakang
  if (isDark) {
    const bgGrad = ctx.createLinearGradient(0, 0, width, height);
    bgGrad.addColorStop(0, '#0a0c0e');
    bgGrad.addColorStop(0.5, '#121519');
    bgGrad.addColorStop(1, '#080a0c');
    ctx.fillStyle = bgGrad;
  } else {
    const bgGrad = ctx.createLinearGradient(0, 0, width, height);
    bgGrad.addColorStop(0, '#fdfbf7');
    bgGrad.addColorStop(0.5, '#f7f2e7');
    bgGrad.addColorStop(1, '#eee6d3');
    ctx.fillStyle = bgGrad;
  }
  ctx.fillRect(0, 0, width, height);

  // 2. Bingkai Elegan Turats (Double Border)
  ctx.strokeStyle = isDark ? 'rgba(212, 175, 55, 0.45)' : 'rgba(168, 124, 60, 0.45)';
  ctx.lineWidth = 4;
  ctx.strokeRect(36, 36, width - 72, height - 72);

  ctx.strokeStyle = isDark ? 'rgba(212, 175, 55, 0.2)' : 'rgba(168, 124, 60, 0.2)';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(48, 48, width - 96, height - 96);

  // Ornamen Sudut
  ctx.fillStyle = isDark ? '#d4af37' : '#a87c3c';
  [[48, 48], [width - 48, 48], [48, height - 48], [width - 48, height - 48]].forEach(([cx, cy]) => {
    ctx.beginPath();
    ctx.arc(cx, cy, 4, 0, Math.PI * 2);
    ctx.fill();
  });

  // 3. Header: Nama Kitab & Badge
  const bookName = (h.sources && h.sources[0]) || 'Kitab Turats Hadis';
  ctx.textAlign = 'left';
  ctx.fillStyle = isDark ? '#d4af37' : '#8c6020';
  ctx.font = '700 28px "Plus Jakarta Sans", sans-serif';
  ctx.fillText(bookName, 80, 110);

  // Badge Derajat
  const gradeLabel = (getBadgeTranslitLabel(h.status, true) || 'Ṣaḥīḥ').toUpperCase();
  ctx.font = '700 20px "Plus Jakarta Sans", sans-serif';
  const badgeWidth = ctx.measureText(gradeLabel).width + 32;
  const badgeX = width - 80 - badgeWidth;
  const badgeY = 86;
  ctx.fillStyle = isDark ? 'rgba(212, 175, 55, 0.15)' : 'rgba(140, 96, 32, 0.12)';
  roundRect(ctx, badgeX, badgeY, badgeWidth, 34, 6);
  ctx.fill();
  ctx.strokeStyle = isDark ? '#d4af37' : '#8c6020';
  ctx.lineWidth = 1.5;
  roundRect(ctx, badgeX, badgeY, badgeWidth, 34, 6);
  ctx.stroke();

  ctx.fillStyle = isDark ? '#f5d061' : '#784e12';
  ctx.fillText(gradeLabel, badgeX + 16, badgeY + 24);

  // Garis Pemisah Atas
  ctx.strokeStyle = isDark ? 'rgba(212, 175, 55, 0.25)' : 'rgba(168, 124, 60, 0.25)';
  ctx.beginPath();
  ctx.moveTo(80, 145);
  ctx.lineTo(width - 80, 145);
  ctx.stroke();

  // 4. Hitung & pusatkan blok Matan Arab + Pemisah + Terjemahan secara dinamis
  const maxTextWidth = width - 160;
  const arText = (h.arabic || '').trim();
  const trText = `“${(h.terjemah || '').trim()}”`;

  let arFontSize = isSquare ? 36 : 42;
  ctx.font = `${arFontSize}px "Amiri", "Scheherazade New", serif`;
  let arLines = wrapTextLines(ctx, arText, maxTextWidth);
  const maxArLines = isSquare ? 6 : 10;
  if (arLines.length > maxArLines && isSquare) {
    arFontSize = 31;
    ctx.font = `${arFontSize}px "Amiri", "Scheherazade New", serif`;
    arLines = wrapTextLines(ctx, arText, maxTextWidth);
  }
  const displayedAr = arLines.slice(0, maxArLines);
  if (arLines.length > maxArLines) {
    displayedAr[displayedAr.length - 1] += ' …';
  }
  const arLineHeight = arFontSize * 1.82;

  let trFontSize = isSquare ? 23 : 27;
  ctx.font = `italic 500 ${trFontSize}px "Plus Jakarta Sans", sans-serif`;
  let trLines = wrapTextLines(ctx, trText, maxTextWidth);
  const maxTrLines = isSquare ? 5 : 8;
  if (trLines.length > maxTrLines && isSquare) {
    trFontSize = 20;
    ctx.font = `italic 500 ${trFontSize}px "Plus Jakarta Sans", sans-serif`;
    trLines = wrapTextLines(ctx, trText, maxTextWidth);
  }
  const displayedTr = trLines.slice(0, maxTrLines);
  if (trLines.length > maxTrLines) {
    displayedTr[displayedTr.length - 1] = displayedTr[displayedTr.length - 1].replace(/[.,”"]+$/, '') + '…”';
  }
  const trLineHeight = trFontSize * 1.55;

  const arBlockH = displayedAr.length * arLineHeight;
  const sepGapTop = 26;
  const sepGapBot = 46;
  const trBlockH = displayedTr.length * trLineHeight;
  const totalContentH = arBlockH + sepGapTop + sepGapBot + trBlockH;

  const topBound = 165;
  const bottomBound = height - 135;
  const availH = Math.max(200, bottomBound - topBound);
  const startY = Math.max(topBound + 34, topBound + (availH - totalContentH) / 2 + arFontSize);

  // Gambar Matan Arab (RTL eksplisit agar tanda baca & kurung tidak terbalik)
  ctx.direction = 'rtl';
  ctx.textAlign = 'center';
  ctx.fillStyle = isDark ? '#ffffff' : '#18181b';
  ctx.font = `${arFontSize}px "Amiri", "Scheherazade New", serif`;
  displayedAr.forEach((line, idx) => {
    ctx.fillText(line, width / 2, startY + (idx * arLineHeight));
  });
  ctx.direction = 'ltr';

  // Hiasan Pemisah Tengah
  const sepY = startY + arBlockH + sepGapTop - arFontSize * 0.4;
  ctx.fillStyle = isDark ? '#d4af37' : '#a87c3c';
  ctx.font = '20px serif';
  ctx.fillText('❖   ❖   ❖', width / 2, sepY);

  // 5. Terjemahan Bahasa Indonesia
  ctx.textAlign = 'center';
  ctx.fillStyle = isDark ? '#d1d5db' : '#44403c';
  ctx.font = `italic 500 ${trFontSize}px "Plus Jakarta Sans", sans-serif`;
  const trStartY = sepY + sepGapBot;
  displayedTr.forEach((line, idx) => {
    ctx.fillText(line, width / 2, trStartY + (idx * trLineHeight));
  });

  // 6. Footer: Perawi Awal & Watermark Saung Hadis
  const footerY = height - 100;
  ctx.strokeStyle = isDark ? 'rgba(212, 175, 55, 0.25)' : 'rgba(168, 124, 60, 0.25)';
  ctx.beginPath();
  ctx.moveTo(80, footerY - 25);
  ctx.lineTo(width - 80, footerY - 25);
  ctx.stroke();

  // Perawi
  ctx.textAlign = 'left';
  ctx.fillStyle = isDark ? '#9ca3af' : '#78716c';
  ctx.font = '500 20px "Plus Jakarta Sans", sans-serif';
  const rawiTxt = h.rawi_awal ? `Perawi: ${h.rawi_awal}` : 'Kutub at-Turāts';
  ctx.fillText(rawiTxt, 80, footerY + 12);

  // Branding Saung Hadis
  ctx.textAlign = 'right';
  ctx.fillStyle = isDark ? '#d4af37' : '#8c6020';
  ctx.font = '700 22px "Plus Jakarta Sans", sans-serif';
  ctx.fillText('Saung Hadis', width - 80, footerY + 2);

  ctx.fillStyle = isDark ? '#71717a' : '#a8a29e';
  ctx.font = '500 16px "Plus Jakarta Sans", sans-serif';
  ctx.fillText('www.saunghadis.com', width - 80, footerY + 24);

  return canvas;
}

function roundRect(ctx, x, y, width, height, radius) {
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
}

function wrapTextLines(ctx, text, maxWidth) {
  const words = text.split(/\s+/);
  const lines = [];
  let currentLine = '';

  for (let i = 0; i < words.length; i++) {
    const word = words[i];
    const testLine = currentLine ? `${currentLine} ${word}` : word;
    const testWidth = ctx.measureText(testLine).width;
    if (testWidth <= maxWidth) {
      currentLine = testLine;
    } else {
      if (currentLine) lines.push(currentLine);
      currentLine = word;
    }
  }
  if (currentLine) lines.push(currentLine);
  return lines;
}

// Aksi Unduh Gambar PNG
function exportHadithCardPng() {
  const canvas = renderHadithCardCanvas();
  if (!canvas) return;

  const h = currentCardHadith || {};
  const bookName = ((h.sources && h.sources[0]) || 'Hadis').replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '_');
  const filename = `SaungHadis_${bookName}_${h.id || 'kutipan'}.png`;

  canvas.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    showToast('Kartu kutipan hadis berhasil diunduh!');
  }, 'image/png');
}

// Aksi Salin Gambar ke Clipboard
async function copyHadithCardImage() {
  const canvas = renderHadithCardCanvas();
  if (!canvas) return;

  if (typeof ClipboardItem === 'undefined' || !navigator.clipboard || !navigator.clipboard.write) {
    showToast('Peramban antum belum mendukung salin gambar langsung. Silakan gunakan tombol Unduh PNG.');
    return;
  }

  canvas.toBlob(async (blob) => {
    if (!blob) return;
    try {
      await navigator.clipboard.write([
        new ClipboardItem({ 'image/png': blob })
      ]);
      showToast('Gambar kartu berhasil disalin ke clipboard!');
    } catch (err) {
      console.warn('Gagal salin gambar:', err);
      showToast('Gagal menyalin gambar langsung. Silakan gunakan tombol Unduh PNG.');
    }
  }, 'image/png');
}

// Aksi Bagikan via Web Share API
async function shareHadithCardNative() {
  const canvas = renderHadithCardCanvas();
  if (!canvas) return;

  const h = currentCardHadith || {};
  const bookName = (h.sources && h.sources[0]) || 'Hadis Nabawi';
  const title = `Kutipan ${bookName} — Saung Hadis`;

  canvas.toBlob(async (blob) => {
    if (!blob) return;
    const file = new File([blob], `SaungHadis_${h.id || 'kutipan'}.png`, { type: 'image/png' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try {
        await navigator.share({
          files: [file],
          title: title,
          text: `Kutipan ${bookName} via Saung Hadis (www.saunghadis.com)`
        });
        showToast('Berhasil membagikan kartu hadis!');
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.warn('Web Share failed:', err);
        }
      }
    } else {
      exportHadithCardPng();
    }
  }, 'image/png');
}




// Fallback contract function for carousel navigation (only if anim.js not present)
if (typeof window.advanceKutubCard !== 'function') {
  window.advanceKutubCard = function(delta, manual) {
    const vp = document.getElementById('kutub-carousel-viewport');
    if (vp) {
      const slideWidth = vp.clientWidth || 640;
      vp.scrollBy({ left: delta * slideWidth, behavior: 'smooth' });
    }
  };
}
