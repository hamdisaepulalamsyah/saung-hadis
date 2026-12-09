#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap3_enrich_sanad_and_mukhrij.py
Tahap 3A & 3B:
1. Memulihkan ribuan sisa node `sanad[].name_ar` (yang masih berisi fonetik Latin/apostrof
   atau kosong) ke aksara Arab resmi menggunakan `chunks/jarh_*.json` (18.929 perawi,
   termasuk verifikasi prefiks/skeleton terhadap `h['arabic']`), `rawi_bios.json`,
   serta kamus fonetik dan nama perawi Kutubus Sittah.
2. Meningkatkan provenance `mukhrij[].url`:
   - Mengganti tautan generik (`dorar.net` beranda / `shamela.ws/search?q=...`) ke
     tautan langsung Sunnah.com terverifikasi (`https://sunnah.com/<slug>:<no>`)
     untuk 6 kitab yang tervalidasi pada `verification_*.js` (`sim >= 0.70` &
     berstatus HTTP 200 OK).
   - Membersihkan sisa tautan pencarian palsu `shamela.ws/search?q=...` menjadi `""`
     agar tidak tercatat sebagai tautan sumber rusak/kotak pencarian.
3. Menyinkronkan `chunks/chunk_*.json` <-> `chunks/chunk_*.js`.
"""

import glob
import json
import os
import re
import time
import unicodedata
from collections import Counter


def safe_write_text(target_path, content):
    tmp_path = target_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fw:
        fw.write(content)
    for attempt in range(5):
        try:
            os.replace(tmp_path, target_path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.1 * (attempt + 1))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, "chunks")
dec = json.JSONDecoder()

SUNNAH_SLUGS = {
    "bukhari": "bukhari",
    "muslim": "muslim",
    "an_nasai": "nasai",
    "abi_dawud": "abudawud",
    "tirmidhi": "tirmidhi",
    "ibn_majah": "ibnmajah",
}

CANON_EXTRA = {
    "abu bakar bin abu syaibah": "أبو بكر بن أبي شيبة",
    "abu bakr bin abu syaibah": "أبو بكر بن أبي شيبة",
    "umar bin al khaththab": "عمر بن الخطاب",
    "abu hurairah": "أبو هريرة",
    "al barra bin azib": "البراء بن عازب",
    "al barra": "البراء بن عازب",
    "al baro": "البراء بن عازب",
    "sufyan bin waki": "سفيان بن وكيع",
    "khalid bin abdullah": "خالد بن عبد الله",
    "ja far bin rabi ah": "جعفر بن ربيعة",
    "ubaidullah bin abdullah bin utbah bin mas ud": "عبيد الله بن عبد الله بن عتبة بن مسعود",
    "rib i bin hirasy": "ربعي بن حراش",
    "rib i": "ربعي بن حراش",
    "rabi ah bin abu abdurrahman": "ربيعة بن أبي عبد الرحمن",
    "ubaid bin isma il": "عبيد بن إسماعيل",
    "salim bin abu al ja d": "سالم بن أبي الجعد",
    "salim bin abul ja d": "سالم بن أبي الجعد",
    "isma il bin ayyasy": "إسماعيل بن عياش",
    "al ala": "العلاء",
    "alqamah bin martsad": "علقمة بن مرثد",
    "amr bin aun": "عمرو بن عون",
    "al hakam bin nafi": "الحكم بن نافع",
    "sa id bin ufair": "سعيد بن عفير",
    "hisyam bin ammar": "هشام بن عمار",
    "warqa": "ورقاء بن عمر",
    "ummu hani": "أم هانئ",
    "ubaidullah bin abdul majid": "عبيد الله بن عبد المجيد",
    "nafi bin jubair": "نافع بن جبير",
    "irak bin malik": "عراك بن مالك",
    "yusuf bin isa": "يوسف بن عيسى",
    "nashr bin ali al jahdlami": "نصر بن علي الجهضمي",
    "abu bakr bin ayyasy": "أبو بكر بن عياش",
    "abu bakar bin ayyasy": "أبو بكر بن عياش",
    "ya la bin ubaid": "يعلى بن عبيد",
    "yazid bin abu ubaid": "يزيد بن أبي عبيد",
    "ubaidullah bin abu yazid": "عبيد الله بن أبي يزيد",
    "ma an": "معن بن عيسى",
    "ummu salamah": "أم سلمة",
    "ar rabi bin sulaiman": "الربيع بن سليمان",
    "abdurrahman bin abu bakrah": "عبد الرحمن بن أبي بكرة",
    "humaid bin nafi": "حميد بن نافع",
    "abdurrahman bin samurah": "عبد الرحمن بن سمرة",
    "yunus bin ubaid": "يونس بن عبيد",
    "ubaid bin umair": "عبيد بن عمير",
    "humaid bin abdurrahman bin auf": "حميد بن عبد الرحمن بن عوف",
    "abdurrahman bin auf": "عبد الرحمن بن عوف",
    "abdurrahman bin ishaq": "عبد الرحمن بن إسحاق",
    "ibrahim bin abdullah bin hunain": "إبراهيم بن عبد الله بن حنين",
    "khubaib bin abdurrahman": "خبيب بن عبد الرحمن",
    "sa id bin abdurrahman bin abza": "سعيد بن عبد الرحمن بن أبزى",
    "abu al aliyah": "أبو العالية",
    "amru bin utsman": "عمرو بن عثمان",
    "abu rabi az zahrani": "أبو الربيع الزهراني",
    "abu bakar bin abdurrahman": "أبو بكر بن عبد الرحمن",
    "ali bin al mubarak": "علي بن المبارك",
    "alqamah bin wa il": "علقمة بن وائل",
    "mu alla bin asad": "معلى بن أسد",
    "al mu alla bin asad": "المعلى بن أسد",
    "abdullah bin wahab": "عبد الله بن وهب",
    "affan bin muslim": "عفان بن مسلم",
    "ya qub bin abdurrahman": "يعقوب بن عبد الرحمن",
    "ubaidullah bin abu rafi": "عبيد الله بن أبي رافع",
    "abu ubaid": "أبو عبيد",
    "sa id bin abdurrahman al makhzumi": "سعيد بن عبد الرحمن المخزومي",
    "umarah bin al qa qa": "عمارة بن القعقاع",
    "imran bin yazid": "عمران بن يزيد",
    "nafi bin jubair bin muth im": "نافع بن جبير بن مطعم",
    "athiyah": "عطية بن سعد",
    "abdurrahman bin ghanm": "عبد الرحمن بن غنم",
    "jubair bin muth im": "جبير بن مطعم",
    "imran bin abu anas": "عمران بن أبي أنس",
    "abu bakr bin nafi": "أبو بكر بن نافع",
    "abdullah bin raja": "عبد الله بن رجاء",
    "abu ma bad": "أبو معبد",
    "ma qil bin yasar": "معقل بن يسار",
    "ubai bin ka ab": "أبي بن كعب",
    "abu ammar": "أبو عمار",
    "wa il bin hujr": "وائل بن حجر",
    "abdullah bin isa": "عبد الله بن عيسى",
    "abu bakr bin ali": "أبو بكر بن علي",
    "abdullah bin abu mulaikah": "عبد الله بن أبي مليكة",
    "abayah bin rifa ah": "عباية بن رفاعة",
    "sa id bin ar rabi": "سعيد بن الربيع",
    "imran bin musa": "عمران بن موسى",
    "amir al ahwal": "عامر الأحوال",
    "ubaidullah bin abu ja far": "عبيد الله بن أبي جعفر",
    "abdush shamad bin abdul warits": "عبد الصمد بن عبد الوارث",
    "abdul aziz bin rufai": "عبد العزيز بن رفيع",
    "abdurrahman bin yazid bin jabir": "عبد الرحمن بن يزيد بن جابر",
    "abu tsa labah al khusyani": "أبو ثعلبة الخشني",
    "abdurrahman bin jubair": "عبد الرحمن بن جبير",
    "ali bin ayyasy": "علي بن عياش",
    "ummu darda": "أم الدرداء",
    "fadlalah bin ubaid": "فضالة بن عبيد",
    "ubaidullah bin mu adz al anbari": "عبيد الله بن معاذ العنبري",
    "al qa qa bin hakim": "القعقاع بن حكيم",
    "abdullah bin yazid al muqri": "عبد الله بن يزيد المقرئ",
    "abu ammar al husain bin huraits": "أبو عمار الحسين بن حريث",
    "yahya bin ma in": "يحيى بن معين",
    "itban bin malik": "عتبان بن مالك",
    "qais bin ubad": "قيس بن عباد",
    "hushain bin abdurrahman": "حصين بن عبد الرحمن",
    "abdullah bin munir": "عبد الله بن منير",
    "abu salamah bin abdurrahman bin auf": "أبو سلمة بن عبد الرحمن بن عوف",
    "abdullah bin khabbab": "عبد الله بن خباب",
    "abu ya fur": "أبو يعفور",
    "al hasan bin ubaidullah": "الحسن بن عبيد الله",
    "ka b bin ujrah": "كعب بن عجرة",
    "ahmad bin abdullah bin yunus": "أحمد بن عبد الله بن يونس",
    "abbas al anbari": "عباس العنبري",
    "sa id bin abdurrahman": "سعيد بن عبد الرحمن",
    "al hasan bin a yan": "الحسن بن أعين",
    "ma qil": "معقل بن يسار",
    "abu ghassan al misma i": "أبو غسان المسمعي",
    "abu ma syar": "أبو معشر",
    "abu raja": "أبو رجاء العطاردي",
    "qaza ah": "قزعة بن يحيى",
    "mahmud bin ar rabi": "محمود بن الربيع",
    "farwah bin abu al maghra": "فروة بن أبي المغراء",
    "abdurrahman bin humaid": "عبد الرحمن بن حميد",
    "amr bin ashim": "عمرو بن عاصم",
    "abu malik al asyja i": "أبو مالك الأشجعي",
}

PHONETIC_EXTRA = [
    ("'وبايدوللاه", "عبيد الله"), ("'ابدوللاه", "عبد الله"), ("ابدوللاه", "عبد الله"),
    ("'ابدورراهمان", "عبد الرحمن"), ("ابدورراهمان", "عبد الرحمن"), ("ابدور راهمان", "عبد الرحمن"),
    ("'ابدوص صاماد", "عبد الصمد"), ("'ابدول واريث", "عبد الوارث"),
    ("عبد ال ازيز", "عبد العزيز"), ("عبد ال ماجيد", "عبد المجيد"),
    ("أبو باكار", "أبو بكر"), ("أبو باكر", "أبو بكر"),
    ("أبو مو'اللا", "أبو المعلى"), ("'وممو سالاماه", "أم سلمة"), ("وممو هاني'", "أم هانئ"),
    ("وممو داردا'", "أم الدرداء"), ("'وبايد", "عبيد"), ("وبايد", "عبيد"),
    ("يسما'يل", "إسماعيل"), ("'اياش", "عياش"), ("'ازيب", "عازب"),
    ("ال باررا'", "البراء"), ("ال باررا", "البراء"), ("واكي'", "وكيع"),
    ("خاليد", "خالد"), ("جا'فار", "جعفر"), ("رابي'اه", "ربيعة"), ("ار رابي'", "الربيع"),
    ("ريب'ي", "ربعي"), ("هيراش", "حراش"), ("'القاماه", "علقمة"), ("مارثاد", "مرثد"),
    ("'امر", "عمرو"), ("'امرو", "عمرو"), ("'اون", "عون"),
    ("ال هاكام", "الحكم"), ("نافي'", "نافع"), ("سا'يد", "سعيد"), ("'وفاير", "عفير"),
    ("هيشام", "هشام"), ("'اممار", "عمار"), ("وارقا'", "ورقاء"),
    ("جوباير", "جبير"), ("'يراك", "عراك"), ("'يسا", "عيسى"), ("يوسوف", "يوسف"),
    ("ال جاهدلامي", "الجهضمي"), ("يا'لا", "يعلى"), ("يازيد", "يزيد"),
    ("ما'ان", "معن"), ("سولايمان", "سليمان"), ("باكراه", "بكرة"),
    ("هومايد", "حميد"), ("ساموراه", "سمرة"), ("يونوس", "يونس"), ("وماير", "عمير"),
    ("هوناين", "حنين"), ("خوبايب", "خبيب"), ("ابزا", "أبزى"),
    ("ال 'الياه", "العالية"), ("'وثمان", "عثمان"), ("از زاهراني", "الزهراني"),
    ("ال موباراك", "المبارك"), ("وا'يل", "وائل"), ("مو'اللا", "معلى"), ("اساد", "أسد"),
    ("واهاب", "وهب"), ("'اففان", "عفان"), ("يا'قوب", "يعقوب"), ("رافي'", "رافع"),
    ("ال ماخزومي", "المخزومي"), ("وماراه", "عمارة"), ("ال قا'قا'", "القعقاع"), ("ال قا'قا", "القعقاع"),
    ("قا'قا'", "قعقاع"), ("موط'يم", "مطعم"), ("'اطياه", "عطية"), ("غانم", "غنم"),
    ("اناس", "أنس"), ("راجا'", "رجاء"), ("ما'باد", "معبد"), ("ما'قيل", "معقل"),
    ("ياسار", "يسار"), ("وباي", "أبي"), ("كا'اب", "كعب"), ("كا'ب", "كعب"),
    ("هوجر", "حجر"), ("'الي", "علي"), ("مولايكاه", "مليكة"), ("'اباياه", "عباية"),
    ("ريفا'اه", "رفاعة"), ("'يمران", "عمران"), ("موسا", "موسى"), ("'امير", "عامر"),
    ("ال اهوال", "الأحوال"), ("روفای'", "رفيع"), ("روفاي'", "رفيع"),
    ("ثا'لاباه", "ثعلبة"), ("ال خوشاني", "الخشني"), ("فادلالاه", "فضالة"),
    ("مو'اذ", "معاذ"), ("ال 'انباري", "العنبري"), ("هاكيم", "حكيم"), ("ال موقري", "المقرئ"),
    ("هوساين", "حسين"), ("هورايث", "حريث"), ("ما'ين", "معين"), ("'يتبان", "عتبان"),
    ("قايس", "قيس"), ("'وباد", "عباد"), ("هوصاين", "حصين"), ("مونير", "منير"),
    ("خابباب", "خباب"), ("يا'فور", "يعفور"), ("'وجراه", "عجرة"), ("اهماد", "أحمد"),
    ("'ابباس", "عباس"), ("ا'يان", "أعين"), ("غاسسان", "غسان"), ("ال ميسما'ي", "المسمعي"),
    ("ما'شار", "معشر"), ("قازا'اه", "قزعة"), ("ماهمود", "محمود"), ("فارواه", "فروة"),
    ("ال ماغرا'", "المغراء"), ("'اصيم", "عاصم"), ("ال اشجا'ي", "الأشجعي"),
    ("ال جا'د", "الجعد"), ("ابول جا'د", "أبي الجعد"), ("ال 'الا", "العلاء"), ("'الا", "علاء"),
    ("سوفيان", "سفيان"), ("'وفاير", "عفير"), ("'اوف", "عوف"), ("'وتباه", "عتبة"), ("ماس'ود", "مسعود"),
    ("سالاماه", "سلمة"), ("ساليم", "سالم"), ("'الا", "علاء"), ("ناصر", "نصر"),
]

AR_CONS = {
    'ب':'b','ت':'t','ث':'s','ج':'j','ح':'h','خ':'h','د':'d','ذ':'d',
    'ر':'r','ز':'z','س':'s','ش':'s','ص':'s','ض':'d','ط':'t','ظ':'z',
    'غ':'g','ف':'f','ق':'k','ك':'k','ل':'l','م':'m','ن':'n','ه':'h'
}

SORTED_PHONETIC_EXTRA = [
    (old, new, re.compile(r"(?<![\u0600-\u06FF])" + re.escape(old) + r"(?![\u0600-\u06FF])"))
    for old, new in sorted(PHONETIC_EXTRA, key=lambda x: len(x[0]), reverse=True)
]
AR_PREFIX_STOPWORDS = {"ابو", "ابن", "ام", "عبد", "بن", "ال"}

def strip_ar(s):
    if not s: return ""
    t = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    return t.replace("أ","ا").replace("إ","ا").replace("آ","ا").replace("ى","ي").replace("ة","ه")

def norm_key(s, unify_bin=False):
    t = str(s or "").lower().strip()
    t = re.sub(r"\s*\b(?:radli|radhi|radliy|radhiy)(?:y?allahu)?\??.*$", "", t, flags=re.I)
    t = t.rstrip("?").strip()
    for ch in ["'", "’", "‘", "ʿ", "ʾ", "`", "-", ",", "."]:
        t = t.replace(ch, " ")
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    if unify_bin:
        t = re.sub(r"\b(bin|ibnu|binti|ibn)\b", "ibn", t)
    return re.sub(r"\s+", " ", t).strip()

def ar_consonant_skel(ar):
    s = strip_ar(ar)
    s = re.sub(r"\bال", "", s)
    s = re.sub(r"\bبن\b", "bn", s)
    out = [AR_CONS[ch] for ch in s if ch in AR_CONS]
    return re.sub(r"(.)\1+", r"\1", "".join(out))

def lat_consonant_skel(lat):
    s = norm_key(lat, unify_bin=True)
    s = re.sub(r"\b(al|as|ad|at|az|an|ar|asy|ath|adh)\b", " ", s)
    s = re.sub(r"\bibn\b", "bn", s)
    s = s.replace("sy","s").replace("sh","s").replace("ts","s").replace("kh","h")
    s = s.replace("dh","d").replace("dz","d").replace("th","t").replace("zh","z")
    s = s.replace("gh","g").replace("q","k").replace("c","k")
    s = re.sub(r"[^a-z]", "", s)
    s = re.sub(r"[aeiouwy]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)

def load_verif_all():
    vmap = {}
    for vf in sorted(glob.glob(os.path.join(ROOT, "verification_*.js"))):
        bk = os.path.basename(vf).replace("verification_", "").replace(".js", "")
        txt = open(vf, "r", encoding="utf-8").read()
        m = re.search(r"VERIFICATION_DATA\[[^\]]+\]\s*=\s*", txt)
        arr = dec.raw_decode(txt[m.end():].lstrip())[0]
        vmap[bk] = {str(x["no"]): x for x in arr}
    return vmap

def norm_book_for_mukhrij(m_obj):
    nt = str(m_obj.get("n_translit") or "").lower()
    na = str(m_obj.get("n_ar") or "")
    if "bukh" in nt or "بخاري" in na: return "bukhari"
    if "muslim" in nt or "مسلم" in na: return "muslim"
    if "nas" in nt or "نسائ" in na: return "an_nasai"
    if "dawud" in nt or "daud" in nt or "داود" in na: return "abi_dawud"
    if "tirmid" in nt or "ترمذ" in na: return "tirmidhi"
    if "majah" in nt or "ماجه" in na: return "ibn_majah"
    return None

def build_rawi_bios_maps():
    rb = json.load(open(os.path.join(ROOT, "rawi_bios.json"), "r", encoding="utf-8"))
    exact_map, unify_map = {}, {}
    for k, v in rb.items():
        if isinstance(v, dict) and v.get("nama_ar"):
            nar = v["nama_ar"].strip()
            if re.search(r"[\u0600-\u06FF]", nar) and not re.search(r"[A-Za-z'\-]", nar):
                for cand in (k, v.get("nama", "")):
                    if cand:
                        exact_map.setdefault(norm_key(cand, False), nar)
                        unify_map.setdefault(norm_key(cand, True), nar)
    return exact_map, unify_map

def build_jarh_short_index():
    idx = {}
    for jf in sorted(glob.glob(os.path.join(CHUNKS_DIR, "jarh_*.json"))):
        bn = os.path.basename(jf)
        if bn in ("jarh_peta.json", "jarh_index.json"):
            continue
        jd = json.load(open(jf, "r", encoding="utf-8"))
        for v in (jd.values() if isinstance(jd, dict) else jd):
            if not isinstance(v, dict): continue
            ns = (v.get("nama_singkat") or "").strip()
            if ns and re.search(r"[\u0600-\u06FF]", ns):
                words = ns.split()
                cands = {ns}
                if len(words) >= 3:
                    cands.add(" ".join(words[:3]))
                if len(words) >= 2:
                    cands.add(" ".join(words[:2]))
                for cand in cands:
                    skel = ar_consonant_skel(cand)
                    if len(skel) >= 3:
                        idx.setdefault(skel, set()).add(ns)
    return idx

def main():
    vmap = load_verif_all()
    rb_exact, rb_unify = build_rawi_bios_maps()
    jarh_idx = build_jarh_short_index()
    stats = Counter()

    chunk_files = sorted(
        glob.glob(os.path.join(CHUNKS_DIR, "chunk_*.json")),
        key=lambda x: int(os.path.basename(x).split("_")[1].split(".")[0]),
    )

    for json_path in chunk_files:
        cidx = int(os.path.basename(json_path).split("_")[1].split(".")[0])
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        arr = json.load(open(json_path, "r", encoding="utf-8"))
        changed = False

        for h in arr:
            ar_matan_norm = strip_ar(h.get("arabic") or "")

            # --- 3A. Sanad name_ar enrichment ---
            for sn in (h.get("sanad") or []):
                nar = str(sn.get("name_ar") or "").strip()
                ntr = str(sn.get("name_translit") or "").strip()
                if nar and not re.search(r"[A-Za-z'\-]", nar):
                    continue
                nk_ex = norm_key(ntr, False)
                nk_un = norm_key(ntr, True)

                cand = CANON_EXTRA.get(nk_ex) or rb_exact.get(nk_ex) or rb_unify.get(nk_un)
                if cand:
                    sn["name_ar"] = cand
                    changed = True
                    stats["sanad_canon_or_rb"] += 1
                    continue

                # Phonetic replacements (longest-first + Arabic-boundary guarded to prevent double-letter artifacts)
                if nar:
                    new_ar = nar
                    for old, new, pat in SORTED_PHONETIC_EXTRA:
                        if old in new_ar:
                            new_ar = pat.sub(new, new_ar)
                    new_ar = new_ar.replace(" bin ", " بن ")
                    new_ar = re.sub(r"\s+", " ", new_ar).strip()
                    if new_ar != nar and not re.search(r"[A-Za-z'\-]", new_ar):
                        sn["name_ar"] = new_ar
                        changed = True
                        stats["sanad_phonetic"] += 1
                        continue

                # Match consonant skeleton via jarh_0..9.json verified against matan tokens (with boundaries)
                l_skel = lat_consonant_skel(ntr)
                if l_skel and l_skel in jarh_idx:
                    cands = sorted(jarh_idx[l_skel], key=len)
                    matan_hits = []
                    if ar_matan_norm:
                        for c in cands:
                            words = [strip_ar(w) for w in c.split() if strip_ar(w)]
                            if not words:
                                continue
                            probe = " ".join(words[:2]) if (words[0] in AR_PREFIX_STOPWORDS and len(words) >= 2) else words[0]
                            if probe in AR_PREFIX_STOPWORDS or len(probe) < 3:
                                continue
                            if re.search(r"(?<![\u0600-\u06FF])" + re.escape(probe) + r"(?![\u0600-\u06FF])", ar_matan_norm):
                                matan_hits.append(c)
                    if len(matan_hits) == 1:
                        sn["name_ar"] = matan_hits[0]
                        changed = True
                        stats["sanad_jarh_matan_firstword"] += 1
                        continue
                    elif len(cands) == 1:
                        sn["name_ar"] = cands[0]
                        changed = True
                        stats["sanad_jarh_unique_skel"] += 1
                        continue

            # --- 3B. Mukhrij URL Provenance Enrichment ---
            srcs = h.get("sources") or []
            src0 = str(srcs[0]) if srcs else ""
            primary_bk = norm_book_for_mukhrij({"n_translit": src0, "n_ar": ""})
            m_src_num = re.search(r"(\d+)$", src0.strip())
            primary_no = m_src_num.group(1) if m_src_num else ""

            for mk in (h.get("mukhrij") or []):
                u = str(mk.get("url") or "").strip()
                bk = norm_book_for_mukhrij(mk)
                no = str(mk.get("no") or "").strip()
                m_num = re.search(r"(\d+)$", no)
                no_digits = m_num.group(1) if m_num else ""

                # Upgrade generic/search URLs ONLY for the primary verified source matching verification_*.js
                # and use vrec["s"] (the verified Sunnah.com URL number), NOT dbNo!
                is_direct_already = bool(re.match(r"^https?://(www\.)?(sunnah\.com/[a-z]+:\d+|dorar\.net/h/[0-9a-f]{16,})", u, re.I))
                if not is_direct_already and bk in SUNNAH_SLUGS and bk == primary_bk and no_digits and no_digits == primary_no and bk in vmap:
                    vrec = vmap[bk].get(primary_no)
                    sunnah_no = vrec.get("s") if vrec else None
                    if vrec and vrec.get("sim", 0) >= 0.70 and isinstance(sunnah_no, int) and sunnah_no > 0:
                        mk["url"] = f"https://sunnah.com/{SUNNAH_SLUGS[bk]}:{sunnah_no}"
                        changed = True
                        stats["mukhrij_upgraded_sunnah_verified"] += 1
                        continue

                # Remove misleading shamela.ws/search?q=... search-box links
                if "shamela.ws/search" in u.lower():
                    mk["url"] = ""
                    changed = True
                    stats["mukhrij_cleared_shamela_search"] += 1

        if changed:
            json_str = json.dumps(arr, ensure_ascii=False)
            safe_write_text(json_path, json_str)
            safe_write_text(
                js_path,
                f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};",
            )
            stats["chunks_updated"] += 1

    print("=== TAHAP 3A/3B SANAD & MUKHRIJ SUMMARY ===")
    for k, val in sorted(stats.items()):
        print(f"  {k}: {val}")

if __name__ == "__main__":
    main()
