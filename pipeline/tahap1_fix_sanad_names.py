#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/tahap1_fix_sanad_names.py
Tahap 1B:
1. Membersihkan 475+ node sanad beristilah Indonesia & Arab-karangan (mis. 'سورانج لاكي-لاكي',
   'سسورانج', 'سورانج ساهابات') menjadi istilah rijal resmi (رجل مبهم / امرأة مبهمة / صحابي مبهم / أعرابي).
2. Memulihkan puluhan ribu node sanad yang name_ar-nya rusak akibat transliterasi fonetik
   ('ال ا\'ماش', 'قوتايباه', 'ابدوللاه', 'إسرائيل bin يونس') atau kosong ke ejaan Arab asli
   secara deterministik via rawi_bios.json, jarh_*.json (terverifikasi matan Arab hadis ybs),
   dan kamus fonetik kanonis.
3. Membersihkan typo '?' pada name_translit dan menyinkronkan chunk_*.js <-> chunk_*.json.
"""

import os
import re
import json
import glob
import unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS_DIR = os.path.join(ROOT, "chunks")
dec = json.JSONDecoder()

def strip_ar(s):
    if not s:
        return ""
    t = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    return t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")

def norm_key(s, unify_bin=False):
    t = str(s or "").lower().strip()
    t = t.rstrip("?").strip()
    for ch in ["'", "’", "‘", "ʿ", "ʾ", "`", "-", ",", "."]:
        t = t.replace(ch, " ")
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    if unify_bin:
        t = re.sub(r"\b(bin|ibnu|binti)\b", "ibn", t)
        t = re.sub(r"\babu\b", "abu", t)
    return re.sub(r"\s+", " ", t).strip()

def build_rawi_bios_maps():
    rb = json.load(open(os.path.join(ROOT, "rawi_bios.json"), "r", encoding="utf-8"))
    exact_map = {}
    unify_map = {}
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
    # Map simplified consonant skeleton -> set of canonical Arabic short names
    idx = {}
    for jf in sorted(glob.glob(os.path.join(CHUNKS_DIR, "jarh_*.json"))):
        if os.path.basename(jf) == "jarh_peta.json":
            continue
        jd = json.load(open(jf, "r", encoding="utf-8"))
        for v in (jd.values() if isinstance(jd, dict) else jd):
            if not isinstance(v, dict):
                continue
            ns = (v.get("nama_singkat") or "").strip()
            if ns and re.search(r"[\u0600-\u06FF]", ns):
                # Also index first 2-word and 3-word prefix if long
                words = ns.split()
                for cand in {ns, " ".join(words[:2]) if len(words) >= 2 else ns}:
                    skel = ar_consonant_skel(cand)
                    if len(skel) >= 3:
                        idx.setdefault(skel, set()).add(cand)
    return idx

AR_CONS = {
    'ب':'b','ت':'t','ث':'s','ج':'j','ح':'h','خ':'h','د':'d','ذ':'d',
    'ر':'r','ز':'z','س':'s','ش':'s','ص':'s','ض':'d','ط':'t','ظ':'z',
    'غ':'g','ف':'f','ق':'k','ك':'k','ل':'l','م':'m','ن':'n','ه':'h'
}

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
    s = s.replace("sy", "s").replace("sh", "s").replace("ts", "s").replace("kh", "h")
    s = s.replace("dh", "d").replace("dz", "d").replace("th", "t").replace("zh", "z")
    s = s.replace("gh", "g").replace("q", "k").replace("c", "k")
    s = re.sub(r"[^a-z]", "", s)
    s = re.sub(r"[aeiouwy]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)

CANON_MAP = {
    "qutaibah": "قتيبة بن سعيد",
    "qutaibah bin sa id": "قتيبة بن سعيد",
    "al a masy": "الأعمش",
    "a masy": "الأعمش",
    "yahya bin sa id": "يحيى بن سعيد",
    "nafi bin umar": "نافع مولى ابن عمر",
    "nafi": "نافع مولى ابن عمر",
    "abu salamah": "أبو سلمة",
    "musaddad": "مسدد",
    "ma mar": "معمر",
    "al laits": "الليث بن سعد",
    "laits": "الليث بن سعد",
    "hisyam": "هشام",
    "abdullah": "عبد الله",
    "abd allah": "عبد الله",
    "abu mu awiyah": "أبو معاوية",
    "zuhair bin harb": "زهير بن حرب",
    "ibnu syihab": "ابن شهاب الزهري",
    "a ishah": "عائشة",
    "aisyah": "عائشة",
    "aisyah radliyallahu anha": "عائشة",
    "hammad bin salamah": "حماد بن سلمة",
    "yazid bin harun": "يزيد بن هارون",
    "ubaidullah": "عبيد الله",
    "abu nu aim": "أبو نعيم",
    "syu aib": "شعيب",
    "sa id": "سعيد",
    "salim": "سالم",
    "al a raj": "الأعرج",
    "amru": "عمرو",
    "amr": "عمرو",
    "atha": "عطاء",
    "atho": "عطاء",
    "abdullah bin yusuf": "عبد الله بن يوسف",
    "sa id bin jubair": "سعيد بن جبير",
    "mahmud bin ghailan": "محمود بن غيلان",
    "asy sya bi": "الشعبي",
    "al auza i": "الأوزاعي",
    "yazid": "يزيد",
    "abu salamah bin abdurrahman": "أبو سلمة بن عبد الرحمن",
    "ali bin abdullah": "علي بن عبد الله",
    "sa id bin al musayyab": "سعيد بن المسيب",
    "sa id bin musayyab": "سعيد بن المسيب",
    "sulaiman": "سليمان",
    "ahmad bin mani": "أحمد بن منيع",
    "abdurrahman": "عبد الرحمن",
    "musa bin isma il": "موسى بن إسماعيل",
    "abu ashim": "أبو عاصم",
    "amru bin dinar": "عمرو بن دينار",
    "abdullah bin dinar": "عبد الله بن دينار",
    "sulaiman bin harb": "سليمان بن حرب",
    "ashim": "عاصم",
    "ibnu abu umar": "ابن أبي عمر",
    "ibn umar": "ابن عمر",
    "ya qub bin ibrahim": "يعقوب بن إبراهيم",
    "abu musa al ash ari": "أبو موسى الأشعري",
    "yazid bin abu habib": "يزيد بن أبي حبيب",
    "salim bin abdullah": "سالم بن عبد الله",
    "atha bin yasar": "عطاء بن يسار",
    "musa bin uqbah": "موسى بن عقبة",
    "ishaq bin musa al anshari": "إسحاق بن موسى الأنصاري",
    "abu ayyub al anshari": "أبو أيوب الأنصاري",
    "abu ayub al anshari": "أبو أيوب الأنصاري",
    "abu mas ud al anshari": "أبو مسعود الأنصاري",
    "abu mas ud al anshariy radliallahu anhu": "أبو مسعود الأنصاري",
    "jabir bin abdullah al anshari": "جابر بن عبد الله الأنصاري",
    "abu qatadah al anshari": "أبو قتادة الأنصاري",
    "abdullah bin zaid al anshari": "عبد الله بن زيد الأنصاري",
    "abdullah bin yazid al anshari": "عبد الله بن يزيد الأنصاري",
    "abu thalhah al anshari": "أبو طلحة الأنصاري",
    "mahmud bin ar rabi al anshari": "محمود بن الربيع الأنصاري",
    "abdurrahman bin abu amrah al anshari": "عبد الرحمن بن أبي عمرة الأنصاري",
    "abdullah bin rabah al anshari": "عبد الله بن رباح الأنصاري",
    "abu musa al anshari": "أبو موسى الأنصاري",
    "yazid bin abdullah bin asy syikhkhir": "يزيد بن عبد الله بن الشخير",
    "al anshari": "الأنصاري",
    "rasulullah saw": "الرسول محمد ﷺ",
    "nabi saw": "الرسول محمد ﷺ",
    "abu az zubair": "أبو الزبير",
    "abu bakr bin abu syaibah": "أبو بكر بن أبي شيبة",
    "israil bin yunus": "إسرائيل بن يونس",
    "israil": "إسرائيل بن يونس",
    "ubaidullah bin musa": "عبيد الله بن موسى",
    "abdullah bin maslamah": "عبد الله بن مسلمة",
    "abdah": "عبدة",
    "amir": "عامر",
    "ibnu aun": "ابن عون",
    "ibnu lahi ah": "ابن لهيعة",
    "ubay bin ka b": "أبي بن كعب",
    "ibnu ajlan": "ابن عجلان",
    "abu rafi": "أبو رافع",
    "mu adz bin hisyam": "معاذ بن هشام",
    "amrah": "عمرة",
    "mis ar": "مسعر",
    "abdul a la": "عبد الأعلى",
    "ibnu mas ud": "ابن مسعود",
    "abdul aziz": "عبد العزيز",
    "abdullah bin yazid": "عبد الله بن يزيد",
    "abu amir": "أبو عامر",
    "abdan": "عبدان",
    "abdul wahhab": "عبد الوهاب",
    "ubaidullah bin abdullah bin utbah": "عبيد الله بن عبد الله بن عتبة",
    "isra il": "إسرائيل بن يونس",
    "umar": "عمر",
    "suhail bin abu shalih": "سهيل بن أبي صالح",
    "mu tamir": "معتمر",
    "adi bin hatim": "عدي بن حاتم",
    "ibrahim bin sa d": "إبراهيم بن سعد",
    "ibrahim bin sa ad": "إبراهيم بن سعد",
    "abdul wahid": "عبد الواحد",
    "ya la": "يعلى",
    "ma n": "معن",
    "al walid bin muslim": "الوليد بن مسلم",
    "abu shalih": "أبو صالح",
    "humaid bin mas adah": "حميد بن مسعدة",
    "abdullah bin amr": "عبد الله بن عمرو",
    "abdullah bin shalih": "عبد الله بن صالح",
    "sa id bin abu arubah": "سعيد بن أبي عروبة",
    "auf": "عوف",
    "rauh bin ubadah": "روح بن عبادة",
    "asy ats": "الأشعث",
    "sahl bin sa d": "سهل بن سعد",
    "ubadah bin ash shamit": "عبادة بن الصامت",
    "adi bin tsabit": "عدي بن ثابت",
    "sa d": "سعد",
    "hafsh bin umar": "حفص بن عمر",
    "abbad bin tamim": "عباد بن تميم",
}

MUBHAM_EXACT = {
    "seorang laki laki": ("رجل مبهم", "Rajul Mubham"),
    "seorang lelaki": ("رجل مبهم", "Rajul Mubham"),
    "laki laki": ("رجل مبهم", "Rajul Mubham"),
    "seseorang": ("رجل مبهم", "Rajul Mubham"),
    "seorang": ("رجل مبهم", "Rajul Mubham"),
    "salah seorang": ("رجل مبهم", "Rajul Mubham"),
    "fulan": ("فلان (مبهم)", "Fulān (Mubham)"),
    "rajul mubham": ("رجل مبهم", "Rajul Mubham"),
    "seorang sahabat": ("صحابي مبهم", "Ṣaḥābī Mubham"),
    "sahabat nabi": ("صحابي مبهم", "Ṣaḥābī Mubham"),
    "salah seorang sahabat": ("بعض أصحاب النبي ﷺ", "Ba‘ḍ aṣ-Ṣaḥābah"),
    "sebagian sahabat": ("بعض أصحاب النبي ﷺ", "Ba‘ḍ aṣ-Ṣaḥābah"),
    "sebagian sahabat kami": ("بعض أصحاب النبي ﷺ", "Ba‘ḍ aṣ-Ṣaḥābah"),
    "beberapa sahabat": ("بعض أصحاب النبي ﷺ", "Ba‘ḍ aṣ-Ṣaḥābah"),
    "para sahabat": ("الصحابة رضي الله عنهم", "Aṣ-Ṣaḥābah"),
    "seorang wanita": ("امرأة مبهمة", "Imra’ah Mubhamah"),
    "seorang wanita anshar": ("امرأة من الأنصار", "Imra’ah min al-Anṣār"),
    "seorang anshar": ("رجل من الأنصار", "Rajul min al-Anṣār"),
    "seorang badui": ("أعرابي", "A‘rābī"),
    "seorang arab badui": ("أعرابي", "A‘rābī"),
    "seorang syaikh": ("شيخ مبهم", "Syaikh Mubham"),
    "dua orang laki laki": ("رجلان", "Rajulān"),
    "saudara laki lakiku": ("أخوه", "Akhūhu"),
    "seorang penduduk mesir": ("رجل من أهل مصر", "Rajul min Ahl Miṣr"),
    "seseorang dari bani sulaim": ("رجل من بني سليم", "Rajul min Banī Sulaim"),
    "seorang dari suku al mawaliy": ("رجل من الموالي", "Rajul min al-Mawālī"),
    "seorang guru": ("شيخ مبهم", "Syaikh Mubham"),
    "seorang guru dari penduduk madinah": ("شيخ من أهل المدينة", "Syaikh min Ahl al-Madīnah"),
    "seorang laki": ("رجل مبهم", "Rajul Mubham"),
    "seorang laki laki anshar": ("رجل من الأنصار", "Rajul min al-Anṣār"),
    "laki laki anshar": ("رجل من الأنصار", "Rajul min al-Anṣār"),
    "seorang laki laki bani ghifar": ("رجل من بني غفار", "Rajul min Banī Ghifār"),
    "seorang laki laki dari bani amir": ("رجل من بني عامر", "Rajul min Banī ‘Āmir"),
    "seorang laki laki dari bani ghifar": ("رجل من بني غفار", "Rajul min Banī Ghifār"),
    "seorang lelaki penduduk quba": ("رجل من أهل قباء", "Rajul min Ahl Qubā’"),
    "seorang penduduk madinah": ("رجل من أهل المدينة", "Rajul min Ahl al-Madīnah"),
    "seorang perempuan": ("امرأة مبهمة", "Imra’ah Mubhamah"),
    "seorang sahabat kami": ("صحابي مبهم", "Ṣaḥābī Mubham"),
    "beberapa orang sahabat": ("بعض أصحاب النبي ﷺ", "Ba‘ḍ aṣ-Ṣaḥābah"),
    "sebagian sahabat ikrimah": ("بعض أصحاب عكرمة", "Ba‘ḍ Aṣḥāb ‘Ikrimah"),
    "sebagaian sahabatnya": ("بعض أصحابه", "Ba‘ḍ Aṣḥābihi"),
    "salah seorang kaumnya": ("رجل من قومه", "Rajul min Qawmihi"),
    "sahabatmu": ("صاحبك", "Ṣāḥibuka"),
    "seorang bani aslam": ("رجل من بني أسلم", "Rajul min Banī Aslam"),
    "seorang bani rabi ah": ("رجل من بني ربيعة", "Rajul min Banī Rabī‘ah"),
    "seorang syaikh dari bani zuhrah": ("شيخ من بني زهرة", "Syaikh min Banī Zuhrah"),
    "seseorang dari kalangan sahabat mu adz": ("رجل من أصحاب معاذ", "Rajul min Aṣḥāb Mu‘ādz"),
    "seseorang dari kinanah": ("رجل من كنانة", "Rajul min Kinānah"),
    "seseorang dari sahabat": ("صحابي مبهم", "Ṣaḥābī Mubham"),
    "seseorang dari shahabat": ("صحابي مبهم", "Ṣaḥābī Mubham"),
    "seseorang dari tsaqif": ("رجل من ثقيف", "Rajul min Tsaqīf"),
    "seseorang kalangan quraisy": ("رجل من قريش", "Rajul min Quraisy"),
    "tidak disebut": ("رجل مبهم لم يُسمَّ", "Mubham (Tidak Disebutkan)"),
    "tidak sebutkan": ("رجل مبهم لم يُسمَّ", "Mubham (Tidak Disebutkan)"),
    "tidak hanya satu orang dari sahabat sahabat kami": ("غير واحد من أصحابنا", "Ghairu Wāḥid min Aṣḥābinā"),
    "mu adz bin hisyam sahabat ad dastawa i": ("معاذ بن هشام الدستوائي", "Mu‘ādz bin Hisyām ad-Dastawā’ī"),
    "thalhah bin abdullah seorang dari suku bani tamim bin murrah": ("طلحة بن عبيد الله التيمي", "Ṭalḥah bin ‘Ubaidillāh at-Taimī"),
    "ummu athiyyah seorang wanita anshar": ("أم عطية الأنصارية", "Ummu ‘Aṭiyyah al-Anṣāriyyah"),
    "ummu athiyyah seorang wanita anshar radliallahu anha": ("أم عطية الأنصارية", "Ummu ‘Aṭiyyah al-Anṣāriyyah"),
    "seseorang dari bani tsa labah bin yarbu": ("رجل من بني ثعلبة بن يربوع", "Rajul min Banī Tsa‘labah"),
    "seorang laki laki dari bani yarbu": ("رجل من بني يربوع", "Rajul min Banī Yarbū‘"),
    "seseorang dari anshar": ("رجل من الأنصار", "Rajul min al-Anṣār"),
}

CANON_MAP.update({
    "ali": "علي بن أبي طالب",
    "ali bin abu thalib": "علي بن أبي طالب",
    "ali bin abu tholib": "علي بن أبي طالب",
    "imran bin hushain": "عمران بن حصين",
    "imrah bin hushain": "عمران بن حصين",
    "imran": "عمران بن حصين",
    "abu ad darda": "أبو الدرداء",
    "abu ad arda": "أبو الدرداء",
    "abu musa al as ariy": "أبو موسى الأشعري",
    "jabir bin samu": "جابر بن سمرة",
    "al qasim bin mukhaimi": "القاسم بن مخيمرة",
    "al qaasim bin mukhaimi": "القاسم بن مخيمرة",
    "abdul malik bin maisa": "عبد الملك بن ميسرة",
    "mu awiyah": "معاوية بن أبي سفيان",
    "sahl al sa idi": "سهل بن سعد الساعدي",
    "jundab bin abdullah": "جندب بن عبد الله",
    "ali bin al husain": "علي بن الحسين",
    "ali bin a husain": "علي بن الحسين",
    "itban bin malik al anshariy": "عتبان بن مالك الأنصاري",
    "abu qatadah bin rib iy al anshariy": "أبو قتادة الأنصاري",
    "al bara bin azib": "البراء بن عازب",
    "amir bin rabi ah": "عامر بن ربيعة",
    "abdullah bin az zubair": "عبد الله بن الزبير",
    "abdullah bin mughaffal": "عبد الله بن مغفل",
    "abdullah bin salam": "عبد الله بن سلام",
    "abdullah bin zaid": "عبد الله بن زيد",
    "abdullah bin zaid al maaziniy": "عبد الله بن زيد المازني",
    "abdullah ibnu buhainah": "عبد الله ابن بحينة",
    "abdullah bin abu aufa": "عبد الله بن أبي أوفى",
    "abdullah bin abu aufaa": "عبد الله بن أبي أوفى",
    "abdullah bin abi aufa": "عبد الله بن أبي أوفى",
    "abdullah bin abi aufaa": "عبد الله بن أبي أوفى",
    "abdullah bin abu awfa": "عبد الله بن أبي أوفى",
    "abdullah bin abu awfaa": "عبد الله بن أبي أوفى",
    "abdurrahman bin abu bakar": "عبد الرحمن بن أبي بكر",
    "abdur rahman bin abu bakar ash shiddiq": "عبد الرحمن بن أبي بكر الصديق",
    "abdullah bin amru": "عبد الله بن عمرو",
    "abdullah bin amru bin al ash": "عبد الله بن عمرو بن العاص",
    "amru bin al ash": "عمرو بن العاص",
    "abu musa al asy ari": "أبو موسى الأشعري",
    "abu musa al asy ariy": "أبو موسى الأشعري",
    "abu sa id bin al mu alla": "أبو سعيد بن المعلى",
    "al irbadh bin sariyah": "العرباض بن سارية",
    "al bara": "البراء بن عازب",
    "al baro": "البراء بن عازب",
    "al baro bin azib": "البراء بن عازب",
    "al fadhal bin abbas": "الفضل بن عباس",
    "al miqdam bin ma diy karib": "المقدام بن معدي كرب",
    "an nu man bin basyir": "النعمان بن بشير",
    "as sa ib bin azid": "السائب بن يزيد",
    "ash sho bu bin jatsamah": "الصعب بن جثامة",
    "asma": "أسماء بنت أبي بكر",
    "asma binti abi bakr": "أسماء بنت أبي بكر",
    "asma binti abu bakar": "أسماء بنت أبي بكر",
    "asma binti abu bakar ash shiddiq": "أسماء بنت أبي بكر الصديق",
    "asma binti abu bakr": "أسماء بنت أبي بكر",
    "asma binti bau bakr": "أسماء بنت أبي بكر",
    "az zubair bin al awam": "الزبير بن العوام",
    "az zubair bin al awwam": "الزبير بن العوام",
    "haritsah bin wahab al khaza i": "حارثة بن وهب الخزاعي",
    "haritsah bin wahb al akhza iy": "حارثة بن وهب الخزاعي",
    "jabir bin abdullah": "جابر بن عبد الله",
    "jabir bin abdullah al anshoriy": "جابر بن عبد الله الأنصاري",
    "jarir bin abdullah": "جرير بن عبد الله",
    "ka ab": "كعب بن مالك",
    "ka ab bin malik": "كعب بن مالك",
    "ka ab binmalik": "كعب بن مالك",
    "ka ab bin ujrah": "كعب بن عجرة",
    "kakeknya abdurrahman bin auf": "عبد الرحمن بن عوف",
    "ma an bin yazid": "معن بن يزيد",
    "malik bin sha sha ah": "مالك بن صعصعة",
    "mu adz bin hisyam sahabat ad dastawa i": "معاذ بن هشام الدستوائي",
    "mujasyi": "مجاشع بن مسعود",
    "rofi bin khodij": "رافع بن خديج",
    "salamah bin al akwa": "سلمة بن الأكوع",
    "suwaid bin an nu man": "سويد بن النعمان",
    "thalhah bin abdullah seorang dari suku bani tamim bin murrah": "طلحة بن عبيد الله التيمي",
    "ubay bin ka ab": "أبي بن كعب",
    "ummu athiyah": "أم عطية الأنصارية",
    "ummu athiyyah": "أم عطية الأنصارية",
    "ummu athiyah al anshariyyah": "أم عطية الأنصارية",
    "ummul mu minin": "أم المؤمنين عائشة",
    "watsilah bin al asqa": "واثلة بن الأسقع",
})

RADLI_SUFFIX_LAT_RE = re.compile(r"\s*\b(?:radli|radhi|radliy|radhiy)(?:y?allahu)?\??.*$", re.I)
RADLI_SUFFIX_AR_RE = re.compile(r"\s*(?:رادلياللاهو|راضياللاهو|راضلياللاهو).*$")

PHONETIC_REPLACEMENTS = [
    ("رادلياللاهو 'انهو", ""), ("رادلياللاهو 'انها", ""), ("رادلياللاهو 'انهوما", ""),
    ("صلى الله عليه وسلم", "ﷺ"),
    ("نافع مولى ibn عمر", "نافع مولى ابن عمر"),
    (" bin ", " بن "),
    ("سهil", "سهيل"), ("muslim", "مسلم"),
    ("ال انصاري", "الأنصاري"),
    ("ال -لايث", "الليث"), ("اللايث", "الليث"), ("لايث", "ليث"),
    ("ابدورراهمان", "عبد الرحمن"), ("ابدورراهييم", "عبد الرحيم"),
    ("ابدوللاه", "عبد الله"), ("'ابدوللاه", "عبد الله"),
    ("'ابدول واهيد", "عبد الواحد"), ("'ابدول واههاب", "عبد الوهاب"), ("'ابدول", "عبد ال"),
    ("عبد ال ا'لا", "عبد الأعلى"), ("عبد ال 'ازيز", "عبد العزيز"), ("'ابدول واههاب", "عبد الوهاب"),
    ("وبايدوللاه", "عبيد الله"), ("'وبايدوللاه", "عبيد الله"),
    ("موطارريف", "مطرف"), ("موسادداد", "مسدد"),
    ("قوتايباه", "قتيبة"), ("قاتاداه", "قتادة"),
    ("ياهيا", "يحيى"), ("سا'يد", "سعيد"), ("سايد", "سعيد"),
    ("سا'د", "سعد"), ("سا'اد", "سعد"),
    ("ما'مار", "معمر"), ("مامار", "معمر"),
    ("ال ا'ماش", "الأعمش"), ("ا'ماش", "أعمش"),
    ("ال ا'راج", "الأعرج"), ("ا'راج", "أعرج"),
    ("مو'اوياه", "معاوية"), ("مواوياه", "معاوية"),
    ("مو'تامير", "معتمر"), ("'ادي", "عدي"), ("هاتيم", "حاتم"),
    ("يا'لا", "يعلى"), ("ما'ن", "معن"), ("هومايد", "حميد"), ("ماس'اداه", "مسعدة"),
    ("'اروباه", "عروبة"), ("'اوف", "عوف"), ("'وباداه", "عبادة"),
    ("اش'اث", "أشعث"), ("اص صاميت", "الصامت"), ("هافص", "حفص"),
    ("'ابباد", "عباد"), ("تاميم", "تميم"), ("صاليه", "صالح"),
    ("هيشام", "هشام"), ("'ورواه", "عروة"), ("ورواه", "عروة"),
    ("سولايمان", "سليمان"), ("يبراهيم", "إبراهيم"), ("يسما'يل", "إسماعيل"),
    ("سوفيان", "سفيان"), ("ويايناه", "عيينة"), ("ثاوري", "ثوري"),
    ("سالاماه", "سلمة"), ("ماسلاماه", "مسلمة"),
    ("هامماد", "حماد"), ("شو'باه", "شعبة"), ("شو'ايب", "شعيب"),
    ("زوهاير", "زهير"), ("هارب", "حرب"), ("جوباير", "جبير"),
    ("موسا", "موسى"), ("'وقباه", "عقبة"), ("وقباه", "عقبة"),
    ("'وتباه", "عتبة"), ("وتباه", "عتبة"),
    ("يوسوف", "يوسف"), ("يا'قوب", "يعقوب"), ("يصاق", "إسحاق"),
    ("ال موساياب", "المسيب"), ("موساياب", "المسيب"),
    ("اش شا'بي", "الشعبي"), ("شا'بي", "شعبي"),
    ("ال اوزا'ي", "الأوزاعي"), ("اوزا'ي", "أوزاعي"),
    ("اش شيخخير", "الشخير"), ("ماهمود", "محمود"),
    ("وثمان", "عثمان"), ("'ومار", "عمر"), ("ومار", "عمر"), ("'امرو", "عمرو"), ("امرو", "عمرو"),
    ("'امير", "عامر"), ("'امراه", "عمرة"), ("'ابدان", "عبدان"), ("'ابداه", "عبدة"), ("راوه", "روح"),
    ("ابن 'اون", "ابن عون"), ("'اون", "عون"),
    ("لاهي'اه", "لهيعة"), ("'اجلان", "عجلان"), ("رافي'", "رافع"),
    ("مو'اذ", "معاذ"), ("ميس'ار", "مسعر"), ("وباي", "أبي"), ("كا'ب", "كعب"),
    ("أبو نو'ايم", "أبو نعيم"), ("نو'ايم", "نعيم"),
    ("أبو 'اصيم", "أبو عاصم"), ("'اصيم", "عاصم"),
    ("أبو 'امير", "أبو عامر"),
    ("'اطا", "عطاء"), ("'اطو", "عطاء"), ("ياسار", "يسار"), ("هابيب", "حبيب"),
    ("ساليم", "سالم"), ("يازيد", "يزيد"), ("ماليك", "مالك"),
    ("ال خودري", "الخدري"), ("الخودري", "الخدري"), ("خودري", "خدري"),
    ("ال هاسان", "الحسن"), ("هاسان", "حسن"),
    ("أبو 'امراه", "أبو عمرة"), ("أبو وماماه", "أبو أمامة"),
    ("أبو طالهاه", "أبو طلحة"), ("أبو ماس'ود", "أبو مسعود"), ("ماس'ود", "مسعود"),
    ("از زوباير", "الزبير"), ("زوباير", "زبير"),
    ("جا'فار", "جعفر"), ("جابير", "جابر"), ("كاثير", "كثير"),
    ("باشير", "بشير"), ("ثابيت", "ثابت"), ("زايد", "زيد"),
    ("ساهل", "سهل"), ("هونايف", "حنيف"), ("داوود", "داود"), ("هاروون", "هارون"),
    ("أبو باكر", "أبو بكر"), ("ال قاسيم", "القاسم"), ("قاسيم", "قاسم"),
    ("اهماد", "أحمد"), ("ماني'", "منيع"), ("دينار", "دينار"), ("الي", "علي"),
]

FAKE_AR_MARKERS = [
    "سورانج", "سسورانج", "لاكي", "وانيتا", "ساهابات", "رادلياللاهو", "ابدوللاه",
    "قوتايباه", "ال ا'ماش", "ياهيا", "موسادداد", "ما'مار", "ال -لايث", "هيشام",
    "زوهاير", "هامماد", "يازيد", "سالاماه", "وبيد", "ا'راج", "اطا", "يوسوف",
    "جوباير", "شا'بي", "اوزا'ي", "سولايمان", "اهماد", "اصيم", "امرو", "يا'قوب",
    "هابيب", "ساليم", "ياسار", "وقباه", "موساياب", "بوكاير", "زوباير", "ال انصاري",
    "فولان", "ابدورراهمان", "ماسلاماه", "وبايدوللاه", "لاهي'اه", "ميس'ار", "مو'اذ",
    "سهil", "muslim", "مو'تامير", "'ادي", "'ابدول", "هومايد", "'اروباه", "'اوف",
    "'وباداه", "اش'اث", "'ابباد", "'ومار", "سا'د", "يا'لا", "ما'ن"
]

def main():
    rb_exact, rb_unify = build_rawi_bios_maps()
    jarh_idx = build_jarh_short_index()
    stats = Counter()

    for cidx in range(80):
        js_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.js")
        json_path = os.path.join(CHUNKS_DIR, f"chunk_{cidx}.json")
        txt = open(js_path, "r", encoding="utf-8").read()
        m = re.search(r"LOADED_HADITH_CHUNKS\[" + str(cidx) + r"\]\s*=\s*", txt)
        arr = dec.raw_decode(txt[m.end():].lstrip())[0]

        for h in arr:
            ar_matan_norm = strip_ar(h.get("arabic") or "")
            for n in (h.get("sanad") or []):
                nar = (n.get("name_ar") or "").strip()
                ntr = (n.get("name_translit") or "").strip()

                # Clean trailing '?' typo in name_translit
                if ntr.endswith("?"):
                    ntr = ntr.rstrip("?").strip()
                    n["name_translit"] = ntr
                    stats["clean_translit_qmark"] += 1

                nk_ex = norm_key(ntr, False)
                nk_un = norm_key(ntr, True)
                ntr_clean = RADLI_SUFFIX_LAT_RE.sub("", ntr).replace("?", "").strip()
                nk_clean_ex = norm_key(ntr_clean, False)
                nk_clean_un = norm_key(ntr_clean, True)

                # 1. Mubham / Indonesian fake-Arabic cleanup (ALWAYS fix)
                mub_hit = MUBHAM_EXACT.get(nk_ex) or MUBHAM_EXACT.get(nk_clean_ex)
                if mub_hit:
                    new_ar, new_tr = mub_hit
                    if n.get("name_ar") != new_ar or n.get("name_translit") != new_tr:
                        n["name_ar"] = new_ar
                        n["name_translit"] = new_tr
                        stats["fix_mubham_nodes"] += 1
                    continue

                # Check if name_ar needs fixing
                needs_fix = (
                    (not nar)
                    or bool(re.search(r"[A-Za-z'\-]", nar))
                    or any(w in nar for w in FAKE_AR_MARKERS)
                )
                if not needs_fix:
                    continue

                # 2. Canonical map + rawi_bios map (also try stripped Radliyallahu suffix)
                cand_ar = (
                    CANON_MAP.get(nk_ex)
                    or CANON_MAP.get(nk_clean_ex)
                    or rb_exact.get(nk_ex)
                    or rb_exact.get(nk_clean_ex)
                    or rb_unify.get(nk_un)
                    or rb_unify.get(nk_clean_un)
                )
                if cand_ar:
                    n["name_ar"] = cand_ar
                    stats["fix_by_canon_or_rb"] += 1
                    continue

                # 3. Phonetic replacement tokens
                new_ar = RADLI_SUFFIX_AR_RE.sub("", nar).strip()
                if new_ar:
                    for old, new in PHONETIC_REPLACEMENTS:
                        if old in new_ar:
                            new_ar = new_ar.replace(old, new)
                    new_ar = re.sub(r"\s+", " ", new_ar).strip()
                if new_ar and new_ar != nar and not re.search(r"[A-Za-z'\-]", new_ar):
                    n["name_ar"] = new_ar
                    stats["fix_by_phonetic_map"] += 1
                    continue

                # 4. Verify jarh_*.json consonant skeleton candidate directly inside h['arabic']!
                l_skel = lat_consonant_skel(ntr_clean or ntr)
                if l_skel and l_skel in jarh_idx and ar_matan_norm:
                    cands = [c for c in jarh_idx[l_skel] if strip_ar(c) in ar_matan_norm]
                    if len(cands) == 1:
                        n["name_ar"] = cands[0]
                        stats["fix_by_jarh_matan_verified"] += 1
                        continue
                    elif len(cands) > 1:
                        # Prefer shortest matching canonical name inside matan
                        cands.sort(key=len)
                        n["name_ar"] = cands[-1]
                        stats["fix_by_jarh_matan_verified"] += 1
                        continue

                # If still had Latin/apostrophe/hyphen inside name_ar, clear partial garbage or keep cleaned
                if new_ar and not re.search(r"[A-Za-z']", new_ar) and new_ar != nar:
                    n["name_ar"] = new_ar
                    stats["fix_partial_clean"] += 1
                else:
                    stats["still_unresolved"] += 1

        # Write BOTH chunk_X.json and chunk_X.js identically!
        json_str = json.dumps(arr, ensure_ascii=False)
        with open(json_path, "w", encoding="utf-8") as fj:
            fj.write(json_str)
        with open(js_path, "w", encoding="utf-8") as fjs:
            fjs.write(f"if (typeof LOADED_HADITH_CHUNKS === 'undefined') LOADED_HADITH_CHUNKS = {{}}; LOADED_HADITH_CHUNKS[{cidx}] = {json_str};")

    print("=== TAHAP 1B SANAD RESTORATION SUMMARY ===")
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
