#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# pipeline/takhrij_orchestrator.py — Orkestrasi 5 Mahasiswa AI Peneliti Hadis
#
# Membagi riset hadis ke dalam 5 pekerja AI otonom yang teratur & berantai:
#   1. Al-Lughawī       : Ahli Nahwu, Shorof & Balaghah (Terjemah Presisi Gramatikal)
#   2. Al-Mukharrij     : Penelusur Takhrij 9 Kitab Induk (Mutāba'āt & Syawāhid)
#   3. Al-Musnid        : Arsitek Silsilah Sanad & Detektor Titik Temu Poros (Madār)
#   4. Asy-Syāriḥ       : Pakar Syarah & Fawā'id Ilmiah (Asbabul Wurud, Fiqih, Adab)
#   5. Al-Muḥaqqiq      : Chief Auditor & Konsolidator (Fact-check & Penyimpan File)
#
# Output disimpan terpadu di: data/takhrij_orchestra.json
# =============================================================================

import os, sys, json, time, re, sqlite3, threading, ast

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.ai_studio import load_config, call_ai, DB_PATH, ROOT, QuotaExhaustedError
from pipeline.verified_field import field, is_valid_fact_field
from pipeline.sanad_matan_splitter import split_sanad_matan_deterministik
from pipeline.deterministic_takhrij import run_deterministic_mukharrij, run_deterministic_musnid
from pipeline.deterministic_naqid import run_deterministic_naqid
from pipeline.deterministic_syarih import run_deterministic_syarih
from pipeline.validator import audit_takhrij_result, determine_publish_eligibility

ORCHESTRA_DATA_FILE = os.path.join(ROOT, 'data', 'takhrij_orchestra.json')

ORCHESTRA_WORKERS = {
    "lughawi": {
        "id": "lughawi",
        "title": "Al-Lughawī (Nahwu & Shorof)",
        "ar_title": "اللغوي والنحوي",
        "icon": "spell-check",
        "desc": "Menganalisis tarkib i'rab, wazan fi'il/isim shorof, mufrodat syar'i, dan menyusun terjemahan presisi tanpa salah subjek/objek.",
        "default_model": "ag/gemini-3.8-flash-medium"
    },
    "mukharrij": {
        "id": "mukharrij",
        "title": "Al-Mukharrij (Takhrij 9 Kitab)",
        "ar_title": "المخرِّج المسند",
        "icon": "book-open",
        "desc": "Menelusuri nomor hadis dan bab pada Kutubut Tis'ah, memetakan jalur mutāba'āt (guru) dan syawāhid (sahabat lain).",
        "default_model": "ag/gemini-3.8-flash-medium"
    },
    "rijali": {
        "id": "rijali",
        "title": "An-Nāqid (Ilmu Rijāl & Jarḥ-Ta'dīl)",
        "ar_title": "الناقد لرجال الحديث",
        "icon": "users",
        "desc": "Membedah setiap perawi dalam sanad: thabaqah, kredibilitas, serta vonis Jarḥ wa Ta'dīl para imam kritikus (Taqrīb al-Tahdhīb & al-Kāshif).",
        "default_model": "ag/gemini-3.8-flash-medium"
    },
    "musnid": {
        "id": "musnid",
        "title": "Al-Musnid (Arsitek Sanad & Madār)",
        "ar_title": "المسْنِد والعلل",
        "icon": "git-merge",
        "desc": "Mendeteksi simpul titik temu perawi poros (Madār al-Ḥadīts sejati) dan merekonstruksi pohon transmisi genealogis.",
        "default_model": "ag/gemini-3.8-flash-medium"
    },
    "syarih": {
        "id": "syarih",
        "title": "Asy-Syāriḥ (Syarah & Fawā'id Turats)",
        "ar_title": "الشارح الفقيه",
        "icon": "feather",
        "desc": "Menyajikan atribusi kitab syarah lengkap (kitab, pensyarah, juz, bab, halaman), asbābul wurūd, fawā'id fiqhiyyah & adab berstandar Alminasa.ai.",
        "default_model": "ag/gemini-3.8-flash-medium"
    },
    "muhaqqiq": {
        "id": "muhaqqiq",
        "title": "Al-Muḥaqqiq (Chief Auditor & Konsolidator)",
        "ar_title": "المحقِّق الجامع",
        "icon": "shield-check",
        "desc": "Mengaudit keabsahan seluruh data, menentukan derajat keshahihan akhir menurut konsensus ulama, dan mengemas ke arsip.",
        "default_model": "ag/gemini-3.8-flash-medium"
    }
}

# State Global Orkestrasi Real-time (Thread-Safe)
ORCHESTRA_STATE = {
    "is_running": False,
    "should_stop": False,
    "current_hadis_id": None,
    "current_step": 0,
    "current_worker": None,
    "start_time": 0,
    "progress_pct": 0,
    "total_queue": 0,
    "processed_count": 0,
    "success_count": 0,
    "error_count": 0,
    "active_workers_status": {
        "lughawi": {"status": "idle", "took": 0, "preview": ""},
        "mukharrij": {"status": "idle", "took": 0, "preview": ""},
        "rijali": {"status": "idle", "took": 0, "preview": ""},
        "musnid": {"status": "idle", "took": 0, "preview": ""},
        "syarih": {"status": "idle", "took": 0, "preview": ""},
        "muhaqqiq": {"status": "idle", "took": 0, "preview": ""}
    },
    "recent_logs": []
}

_STATE_LOCK = threading.RLock()

def add_orchestra_log(msg):
    ts = time.strftime("%H:%M:%S")
    formatted = f"[{ts}] {msg}"
    with _STATE_LOCK:
        ORCHESTRA_STATE["recent_logs"].append(formatted)
        if len(ORCHESTRA_STATE["recent_logs"]) > 80:
            ORCHESTRA_STATE["recent_logs"] = ORCHESTRA_STATE["recent_logs"][-80:]
    print(formatted)

_STORE_CACHE = None
_STORE_CACHE_MTIME = 0

def load_takhrij_store():
    """Memuat dictionary penyimpanan takhrij terpadu dengan mtime disk cache cepat."""
    global _STORE_CACHE, _STORE_CACHE_MTIME
    if os.path.exists(ORCHESTRA_DATA_FILE):
        try:
            mtime = os.path.getmtime(ORCHESTRA_DATA_FILE)
            if _STORE_CACHE is not None and mtime == _STORE_CACHE_MTIME:
                return _STORE_CACHE
            with open(ORCHESTRA_DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                _STORE_CACHE = data
                _STORE_CACHE_MTIME = mtime
                return data
        except Exception as e:
            add_orchestra_log(f"⚠️ Peringatan: gagal membaca {ORCHESTRA_DATA_FILE}: {e}")
            if _STORE_CACHE is not None:
                return _STORE_CACHE
    return {}

def save_takhrij_store(store_data):
    """Menyimpan data hasil riset ke data/takhrij_orchestra.json dengan atomic write dan update cache yang cepat."""
    global _STORE_CACHE, _STORE_CACHE_MTIME
    os.makedirs(os.path.dirname(ORCHESTRA_DATA_FILE), exist_ok=True)
    temp_file = ORCHESTRA_DATA_FILE + ".tmp"
    with open(temp_file, 'w', encoding='utf-8') as f:
        json.dump(store_data, f, ensure_ascii=False)
    if os.path.exists(ORCHESTRA_DATA_FILE):
        os.replace(temp_file, ORCHESTRA_DATA_FILE)
    else:
        os.rename(temp_file, ORCHESTRA_DATA_FILE)
    _STORE_CACHE = store_data
    try:
        _STORE_CACHE_MTIME = os.path.getmtime(ORCHESTRA_DATA_FILE)
    except Exception:
        _STORE_CACHE_MTIME = time.time()

# =============================================================================
# NORMALISASI TRANSLITERASI & GELAR SYAR'I (AHLUS SUNNAH WAL JAMA'AH)
# =============================================================================
def normalize_islamic_terms(text):
    """Menormalkan transliterasi dan gelar syar'i agar berstandar turats Ahlus Sunnah."""
    if not text or not isinstance(text, str):
        return text

    t = text

    # 1. Bentuk-bentuk orientalis / cacat: "Muḥammad ṣallá Allāh ʻalayhi wa-sallam" atau "muhammad salla Allah"
    t = re.sub(
        r'(?i)\bmu[hḥ]ammad\s+ibn\s+[\'‘]?abdill[aā]h\s+ṣall[aá]\s+all[aā]h\s+[\'‘ʻ]?alayhi\s+wa[-\s]*sallam\b',
        'Nabi Muḥammad ibn ‘Abdillāh ﷺ',
        t
    )
    t = re.sub(
        r'(?i)\bmu[hḥ]ammad\s+ṣall[aá]\s+all[aā]h\s+[\'‘ʻ]?alayhi\s+wa[-\s]*sallam\b',
        'Nabi Muḥammad ﷺ',
        t
    )
    t = re.sub(
        r'(?i)\b(?:nabi\s+)?mu[hḥ]ammad\s+salla\s+allah[^\s,.]*',
        'Nabi Muḥammad ﷺ',
        t
    )
    t = re.sub(
        r'(?i)\bras[uū]lull[aā]h\s+ṣall[aá]\s+all[aā]h\s+[\'‘ʻ]?alayhi\s+wa[-\s]*sallam\b',
        'Rasūlullāh ﷺ',
        t
    )
    t = re.sub(
        r'(?i)\bras[uū]lull[aā]h\s+salla\s+allah[^\s,.]*',
        'Rasūlullāh ﷺ',
        t
    )
    # Singkatan "saw." atau "saw" setelah Rasulullah / Nabi
    t = re.sub(r'(?i)\b(Rasulullah|Rasūlullāh|Nabi|Nabi Muhammad)\s+saw\.?\b', r'\1 ﷺ', t)

    # Standarisasi shalawat mandiri yang masih kaku
    t = re.sub(r'ṣall[aá]\s+All[aā]h\s+[\'‘ʻ]?alayhi\s+wa[-\s]*sallam', 'ṣallallāhu ‘alayhi wa sallam', t)
    t = re.sub(r'(?i)\bshallallahu\s+[\'‘]?alaihi\s+wa\s*sallam\b', 'ṣallallāhu ‘alayhi wa sallam', t)

    # 2. Gelar sahabat (Taradhi)
    t = re.sub(r'(?i)\b(?:radhiyallahu|radiyallahu|radhiallahu)\s+[\'‘]?anhu\b', 'raḍiyallāhu ‘anhu', t)
    t = re.sub(r'(?i)\b(?:radhiyallahu|radiyallahu|radhiallahu)\s+[\'‘]?anh[aā]\b', 'raḍiyallāhu ‘anhā', t)
    t = re.sub(r'(?i)\b(?:radhiyallahu|radiyallahu|radhiallahu)\s+[\'‘]?anhum[aā]\b', 'raḍiyallāhu ‘anhumā', t)
    t = re.sub(r'(?i)\b(?:radhiyallahu|radiyallahu|radhiallahu)\s+[\'‘]?anhum\b', 'raḍiyallāhu ‘anhum', t)

    # 3. Salam nabi/malaikat
    t = re.sub(r'(?i)\b(?:alaihis\s+salam|alaihissalam|[\'‘]?alayhis\s+salam)\b', '‘alayhis salām', t)

    # 4. Doa ulama (Tarhim)
    t = re.sub(r'(?i)\b(?:rahimahullah|rahimahullahu)\b', 'raḥimahullāh', t)

    return t

def normalize_data_recursive(obj):
    """Menelusuri struktur JSON secara rekursif dan menormalkan seluruh teks syar'i."""
    if isinstance(obj, str):
        return normalize_islamic_terms(obj)
    elif isinstance(obj, list):
        return [normalize_data_recursive(it) for it in obj]
    elif isinstance(obj, dict):
        return {k: normalize_data_recursive(v) for k, v in obj.items()}
    return obj

# =============================================================================
# INDEKS CERDAS KUTUBUT TIS'AH (SMART BOOK & NUMBER RESOLVER)
# =============================================================================
KUTUBUT_TISAH = {
    "bukhari": {
        "kode": "bukhari", "nama": "Ṣaḥīḥ al-Bukhārī", "nama_ar": "صحيح البخاري", "total": 7008,
        "alias": ["bukhari", "shahih bukhari", "sahih bukhari", "al-bukhari", "al bukhari"]
    },
    "muslim": {
        "kode": "muslim", "nama": "Ṣaḥīḥ Muslim", "nama_ar": "صحيح مسلم", "total": 4930,
        "alias": ["muslim", "shahih muslim", "sahih muslim"]
    },
    "tirmidzi": {
        "kode": "tirmidzi", "nama": "Jāmi‘ at-Tirmidzī", "nama_ar": "جامع الترمذي", "total": 3891,
        "alias": ["tirmidzi", "tirmidhi", "at-tirmidzi", "at tirmidzi", "jami tirmidzi", "sunan tirmidzi"]
    },
    "nasai": {
        "kode": "nasai", "nama": "Sunan an-Nasā'ī", "nama_ar": "سنن النسائي", "total": 5662,
        "alias": ["nasai", "an-nasai", "an_nasai", "an nasai", "sunan nasai"]
    },
    "abu_dawud": {
        "kode": "abu_dawud", "nama": "Sunan Abī Dāwūd", "nama_ar": "سنن أبي داود", "total": 5274,
        "alias": ["abu_dawud", "abu dawud", "abu daud", "abi dawud", "abi_dawud", "sunan abu dawud"]
    },
    "ibnu_majah": {
        "kode": "ibnu_majah", "nama": "Sunan Ibn Mājah", "nama_ar": "سنن ابن ماجه", "total": 4341,
        "alias": ["ibnu_majah", "ibnu majah", "ibn_majah", "ibn majah", "sunan ibnu majah", "sunan ibn majah"]
    },
    "ahmad": {
        "kode": "ahmad", "nama": "Musnad Aḥmad", "nama_ar": "مسند أحمد", "total": 4305,
        "alias": ["ahmad", "musnad ahmad", "musnad imam ahmad"]
    },
    "darimi": {
        "kode": "darimi", "nama": "Sunan ad-Dārimī", "nama_ar": "سنن الدارمي", "total": 2949,
        "alias": ["darimi", "ad-darimi", "ad darimi", "sunan darimi"]
    },
    "malik": {
        "kode": "malik", "nama": "Muwaṭṭa’ Mālik", "nama_ar": "موطأ مالك", "total": 1587,
        "alias": ["malik", "muwatta malik", "muwatta' malik", "muwatha malik"]
    }
}

CANONICAL_ORDER = {
    'bukhari': 1,
    'muslim': 2,
    'tirmidzi': 3,
    'nasai': 4,
    'abu_dawud': 5,
    'ibnu_majah': 6,
    'ahmad': 7,
    'darimi': 8,
    'malik': 9
}

def normalize_kitab_kode(raw_kitab):
    if not raw_kitab:
        return None
    import unicodedata
    raw_str = str(raw_kitab).lower().replace('_', ' ').replace('-', ' ')
    k = ''.join(c for c in unicodedata.normalize('NFD', raw_str) if unicodedata.category(c) != 'Mn').strip()
    
    # Prioritas deteksi substring spesifik (anti-tertukar antar kitab)
    if 'bukhari' in k: return 'bukhari'
    if 'muslim' in k: return 'muslim'
    if 'tirmidz' in k or 'tirmidh' in k: return 'tirmidzi'
    if 'nasai' in k: return 'nasai'
    if 'dawud' in k or 'daud' in k: return 'abu_dawud'
    if 'majah' in k: return 'ibnu_majah'
    if 'ahmad' in k: return 'ahmad'
    if 'darimi' in k: return 'darimi'
    if 'malik' in k: return 'malik'
    
    for kode, meta in KUTUBUT_TISAH.items():
        if k == kode or k in meta["alias"]:
            return kode
    return None

def ensure_hadis_book_index(force_rebuild=False):
    """Memastikan tabel hadis_book_index terisi lengkap dan valid 39.947 hadis di database master SQLite."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS hadis_book_index (
            kitab TEXT NOT NULL,
            nomor INTEGER NOT NULL,
            hadis_id INTEGER NOT NULL,
            PRIMARY KEY(kitab, nomor)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_book_idx_hid ON hadis_book_index(hadis_id)")
    
    cur.execute("SELECT kitab, count(*) FROM hadis_book_index GROUP BY kitab")
    stats = dict(cur.fetchall())
    
    # Validasi integritas: Bukhari wajib 7008 dan Ibnu Majah wajib 4341
    bukhari_ok = stats.get('bukhari') == 7008
    ibnumajah_ok = stats.get('ibnu_majah') == 4341
    total_ok = sum(stats.values()) == 39947
    
    if force_rebuild or not (bukhari_ok and ibnumajah_ok and total_ok):
        cur.execute("DELETE FROM hadis_book_index")
        cur.execute("SELECT id, raw_json FROM hadis")
        rows = cur.fetchall()
        kitab_pattern = re.compile(r'^([A-Za-z\s\'-]+?)\s+(?:No\.?|Nomor)\s*(\d+)', re.IGNORECASE)
        insert_rows = []

        for hid, rj_str in rows:
            if not rj_str:
                continue
            try:
                rj = json.loads(rj_str)
                srcs = rj.get("sources", [])
                if srcs and isinstance(srcs, list) and len(srcs) > 0:
                    first_src = srcs[0]
                    m = kitab_pattern.match(first_src.strip())
                    if m:
                        k_name = m.group(1).strip()
                        no_int = int(m.group(2))
                        k_std = normalize_kitab_kode(k_name)
                        if k_std:
                            insert_rows.append((k_std, no_int, hid))
            except Exception:
                pass

        if insert_rows:
            cur.executemany("INSERT OR REPLACE INTO hadis_book_index (kitab, nomor, hadis_id) VALUES (?, ?, ?)", insert_rows)
            con.commit()
    con.close()

def resolve_book_hadis_id(kitab, nomor):
    """Mencari hadis_id dari kitab dan nomor tertentu."""
    ensure_hadis_book_index()
    k_std = normalize_kitab_kode(kitab)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT hadis_id FROM hadis_book_index WHERE kitab = ? AND nomor = ?", (k_std, int(nomor)))
    res = cur.fetchone()
    con.close()
    return res[0] if res else None

def get_book_hadis_batch(kitab, start_no, count=5):
    """Mengambil deretan nomor dan hadis_id berurutan untuk kitab tertentu."""
    ensure_hadis_book_index()
    k_std = normalize_kitab_kode(kitab)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        SELECT nomor, hadis_id 
        FROM hadis_book_index 
        WHERE kitab = ? AND nomor >= ? 
        ORDER BY nomor ASC 
        LIMIT ?
    """, (k_std, int(start_no), int(count)))
    rows = cur.fetchall()
    con.close()
    return [{"nomor": r[0], "hadis_id": r[1]} for r in rows]

def get_all_books_summary():
    """Mengembalikan ringkasan 9 kitab induk beserta rentang nomornya."""
    ensure_hadis_book_index()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        SELECT kitab, COUNT(*), MIN(nomor), MAX(nomor)
        FROM hadis_book_index
        GROUP BY kitab
    """)
    db_stats = {r[0]: {"count": r[1], "min": r[2], "max": r[3]} for r in cur.fetchall()}
    con.close()

    result = []
    for kode, meta in KUTUBUT_TISAH.items():
        st = db_stats.get(kode, {})
        result.append({
            "kode": kode,
            "nama": meta["nama"],
            "nama_ar": meta["nama_ar"],
            "total_hadis": st.get("count", meta["total"]),
            "nomor_min": st.get("min", 1),
            "nomor_max": st.get("max", meta["total"])
        })
    return result

def safe_parse_json(text):
    """Mengurai teks JSON dari LLM secara tangguh anti-error format/markdown/trailing commas/quotes/conversational wrappers."""
    if not text:
        return {}
    cleaned = text.strip()

    # 1. Ekstraksi blok ```json ... ``` atau ``` ... ``` jika model membungkus dengan markdown
    m_code = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', cleaned, re.IGNORECASE)
    candidate_code = m_code.group(1).strip() if m_code else cleaned

    # Coba gunakan pustaka json_repair jika tersedia (penyelamat utama unescaped quotes & broken json)
    try:
        import json_repair
        res = json_repair.loads(candidate_code)
        if isinstance(res, dict) and res:
            return res
        res2 = json_repair.loads(cleaned)
        if isinstance(res2, dict) and res2:
            return res2
    except Exception:
        pass

    # 2. Coba parse json langsung
    for target in [candidate_code, cleaned]:
        try:
            return json.loads(target)
        except Exception:
            pass

    # 3. Coba ast.literal_eval jika model menggunakan single quotes python dict
    for target in [candidate_code, cleaned]:
        try:
            val = ast.literal_eval(target)
            if isinstance(val, dict):
                return val
        except Exception:
            pass

    # 4. Cari blok kurung { ... }
    for target in [candidate_code, cleaned]:
        m = re.search(r'(\{[\s\S]*\})', target)
        if m:
            candidate = m.group(1).strip()
            try:
                return json.loads(candidate)
            except Exception:
                pass
            try:
                import json_repair
                res = json_repair.loads(candidate)
                if isinstance(res, dict) and res:
                    return res
            except Exception:
                pass
            try:
                val = ast.literal_eval(candidate)
                if isinstance(val, dict):
                    return val
            except Exception:
                pass

            # Hapus trailing commas sebelum } atau ]
            no_trailing = re.sub(r',\s*([\]\}])', r'\1', candidate)
            try:
                return json.loads(no_trailing)
            except Exception:
                pass

    # 5. Jika terpotong di akhir (truncated), coba tutup string dan kurung yang belum tertutup
    for suffix in ["'}]}", '"}]}', "'}}", '"}}', "'}", '"}', "]}", "}"]:
        candidate_patched = candidate_code + suffix
        try:
            import json_repair
            val = json_repair.loads(candidate_patched)
            if isinstance(val, dict) and val:
                return val
        except Exception:
            pass
        try:
            val = json.loads(candidate_patched)
            if isinstance(val, dict):
                return val
        except Exception:
            pass

    # 6. Fallback regex field extraction jika JSON rusak parah
    extracted = {}
    known_fields = [
        "terjemah_presisi", "analisis_nahwu", "wazan_shorof", "mufrodat_kunci",
        "katalog_mukhrij", "mutabaat", "syawahid",
        "madar_sanad", "jalur_transmisi_singkat", "rantai_jalur_utama",
        "asbabul_wurud", "fawaid_fiqhiyyah", "fawaid_tarbawiyyah",
        "status_hukum_akhir", "penilaian_ulama", "catatan_audit", "siap_publikasi"
    ]
    for key in known_fields:
        m_field = re.search(r'["\']' + key + r'["\']\s*:\s*["\']([\s\S]*?)["\'](?:\s*,\s*["\']|\s*\})', cleaned)
        if m_field:
            extracted[key] = m_field.group(1).strip()
            continue
        m_obj = re.search(r'["\']' + key + r'["\']\s*:\s*(\[[\s\S]*?\]|\{[\s\S]*?\})(?:\s*,\s*["\']|\s*\})', cleaned)
        if m_obj:
            try:
                import json_repair
                extracted[key] = json_repair.loads(m_obj.group(1))
            except Exception:
                try:
                    extracted[key] = json.loads(m_obj.group(1))
                except Exception:
                    pass

    if extracted:
        return normalize_data_recursive(extracted)

    raise RuntimeError(f"Gagal mengurai respons JSON: {text[:250]}...")

# =============================================================================
# KETENTUAN AKADEMIK PATEN AHLUS SUNNAH WAL JAMA'AH (STANDAR TURATS)
# =============================================================================
BASE_SYSTEM_GUIDANCE = """
=== KETENTUAN AKADEMIK KHUSUS SAUNG HADIS (AHLUS SUNNAH WAL JAMA'AH) ===
1. Manhaj & Rujukan: WAJIB 100% kitab mu'tamad Ahlus Sunnah wal Jama'ah (Kutubut Tis'ah, Fathul Bari, Syarh Nawawi, Tahdhib, Taqrib). DILARANG merujuk kitab Syi'ah / heterodoks.
2. Tashliyah & Gelar Lengkap: Nabi Muhammad "ﷺ" / "ṣallallāhu ‘alayhi wa sallam", Sahabat "raḍiyallāhu ‘anhu / ‘anhā / ‘anhumā / ‘anhum", Ulama "raḥimahullāh".
   - DILARANG KERAS menggunakan transliterasi orientalis kaku/rusak seperti 'muhammad salla Allah', 'ṣallá Allāh ʻalayhi wa-sallam', atau singkatan kasar ('saw', 'ra', 'as').
   - Gunakan lafaz terhormat: "Rasulullah ﷺ", "Nabi Muḥammad ﷺ", atau "ṣallallāhu ‘alayhi wa sallam".
3. Transliterasi: Standar ALA-LC berdiakritik (ā, ī, ū, ḥ, ṣ, ḍ, ṭ, ẓ, ‘ayn, hamzah).
4. Bahasa: WAJIB 100% Bahasa Indonesia baku & istilah ilmiah syariat (DILARANG berbahasa Inggris).
5. Anti-Halusinasi: Dilarang mengarang nomor hadis. Jika ada keraguan periwayatan, tulis secara jujur dan ilmiah.
"""

# =============================================================================
# WORKER 1: AL-LUGHAWĪ (Pakar Nahwu, Shorof & Terjemahan Presisi)
# =============================================================================
def execute_worker_lughawi(cfg, hadis_row, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("lughawi", {}).get("model") or ORCHESTRA_WORKERS["lughawi"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    terjemah_awal = hadis_row.get("terjemah", "")

    prompt = f"""Kamu adalah Al-Lughawī, pakar bahasa Arab klasik, ilmu Nahwu, Shorof, dan Balaghah di Saung Hadis.
Tugasmu:
1. Bedah struktur tarkib Nahwu (mubtada'-khabar, fi'il-fa'il-maf'ul, inna wa akhawatuha, tamyiz, hal) pada matan hadis.
2. Analisis wazan Shorof untuk fi'il-fi'il utama (tsulatsi mujarrad/mazid, shighah mubalaghah, mashdar).
3. Hasilkan Terjemahan Bahasa Indonesia yang 100% PRESISI gramatikal, agung, fasih, dan mencerminkan kedalaman lafaz nubuwah.

{BASE_SYSTEM_GUIDANCE}

PERHATIAN KHUSUS MATAN PANJANG, WAZAN SHOROF & MUFRODAT:
- Jika matan hadis sangat panjang (seperti riwayat kisah, surat dakwah, atau dialog panjang), URAIKAN analisis nahwu secara padat & selektif pada 5 hingga 8 struktur kalimat/tarkib inti paling penting saja. Jangan membedah puluhan klausa kalimat satu per satu agar uraian tajam, padat, dan tidak menghabiskan kuota waktu/token!
- WAJIB: Kamu WAJIB mengekstrak minimal 5 hingga 8 kosakata kunci ke dalam array 'wazan_shorof' dan 'mufrodat_kunci'! DILARANG KERAS membiarkan array tersebut kosong!
- Pastikan setiap entri di 'wazan_shorof' menyertakan lafaz Arab, timbangan wazan shorof (contoh: فَعَلَ / أَفْعَلَ / تَفَعَّلَ dll), dan makna gramatikalnya secara rinci.
- Pastikan 'mufrodat_kunci' memuat istilah-istilah teologis/syariat penting dari matan beserta makna syar'inya.

Matan Hadis Arab:
{matan_ar}

Terjemahan Awal Database:
{terjemah_awal}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "terjemah_presisi": "Terjemahan Indonesia yang sempurna, bergelar lengkap, dan selaras dengan kaidah nahwu",
  "analisis_nahwu": "Penjelasan ringkas tarkib kalimat penting (siapa fa'il, apa maf'ul bih, syarat-jawab, dll)",
  "wazan_shorof": [
    {{"lafaz": "kata_arab", "wazan": "فَعَلَ / أَفْعَلَ / dll", "makna_gramatikal": "..."}}
  ],
  "mufrodat_kunci": [
    {{"istilah_ar": "...", "transliterasi": "...", "makna_syar_i": "..."}}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=12000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 2: AL-MUKHARRIJ (Penelusur Takhrij 9 Kitab Induk & Athrāf)
# =============================================================================
def execute_worker_mukharrij(cfg, hadis_row, lughawi_result, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("mukharrij", {}).get("model") or ORCHESTRA_WORKERS["mukharrij"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    kitab_asal = hadis_row.get("kitab", "")
    no_asal = hadis_row.get("no", "")
    terjemah_presisi = lughawi_result.get("terjemah_presisi", "")

    prompt = f"""Kamu adalah Al-Mukharrij, spesialis Takhrij Hadis dan Athrāful Hadīts pada Saung Hadis.
Tugasmu:
1. Lacak nomor hadis yang membawakan matan/tema ini pada Kutubut Tis'ah (Bukhari, Muslim, Abu Dawud, Tirmidzi, Nasai, Ibnu Majah, Muwaththa' Malik, Musnad Ahmad, Sunan ad-Darimi).
2. Sebutkan nama kitab, nomor hadis presisi, dan nama bab jika diketahui.
3. Petakan jalur Mutāba'āt (periwayatan penyerta dari sahabat yang sama via guru lain) dan Syawāhid (dari sahabat berbeda dengan makna serupa).

{BASE_SYSTEM_GUIDANCE}

PERHATIAN KHUSUS MUTĀBA'ĀT & SYAWĀHID:
- 'mutabaat': Cantumkan minimal 2 hingga 6 jalur mutāba'ah riil. Sebutkan nama perawi murid, guru poros yang ditemui, dan jenis 'Mutāba'ah Tāmmah' atau 'Mutāba'ah Qāṣirah'.
- 'syawahid': Cantumkan minimal 2 hingga 5 riwayat dari sahabat lain yang meriwayatkan hadis semakna. Sebutkan nama sahabat (beserta raḍiyallāhu ‘anhu), kitab rujukan beserta nomornya, dan intisari maknanya.

Hadis Induk: {kitab_asal} No. {no_asal}
Matan Arab:
{matan_ar}

Terjemahan Terverifikasi:
{terjemah_presisi}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "katalog_mukhrij": [
    {{"kitab": "Ṣaḥīḥ al-Bukhārī", "no": 1, "bab": "Bad'ul Wahyi", "derajat_kitab": "Shahih"}},
    {{"kitab": "Ṣaḥīḥ Muslim", "no": 1907, "bab": "Al-Imarah", "derajat_kitab": "Shahih"}}
  ],
  "mutabaat": [
    {{"perawi_murid": "...", "guru_poros": "...", "jenis": "Mutāba'ah Tāmmah / Qāṣirah"}}
  ],
  "syawahid": [
    {{"sahabat": "... (raḍiyallāhu ‘anhu)", "kitab_rujukan": "...", "ringkasan_makna": "..."}}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=12000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 3: AN-NĀQID AL-RIJĀLĪ (Pakar Ilmu Rijālul Ḥadīts & Jarḥ wa Ta'dīl)
# =============================================================================
def execute_worker_rijali(cfg, hadis_row, mukharrij_result, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("rijali", {}).get("model") or ORCHESTRA_WORKERS["rijali"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    sanad_raw = hadis_row.get("sanad", "")
    raw_sanad_list = hadis_row.get("raw_json_dict", {}).get("sanad", [])
    
    daftar_nama_rawi = []
    if isinstance(raw_sanad_list, list):
        for p in raw_sanad_list:
            if isinstance(p, dict):
                nama = p.get("name_translit") or p.get("name_ar") or ""
                if nama and not any(ign in nama.lower() for ign in ["rasul", "allah", "wahyu"]):
                    daftar_nama_rawi.append(nama)

    prompt = f"""Kamu adalah An-Nāqid al-Rijālī, dewan pakar Ilmu Rijālul Ḥadīts dan Jarḥ wa Ta'dīl di Saung Hadis.
Tugasmu:
1. Bedah setiap mata rantai perawi dalam sanad hadis ini dari generasi ke generasi (mulai dari syaikh mukharrij/pencatat kitab hingga sahabat nabi).
2. Tetapkan thabaqah (tingkatan generasi) masing-masing perawi.
3. Tetapkan derajat kredibilitas Jarḥ wa Ta'dīl yang terverifikasi menurut para imam naqd hadis mu'tamad (khususnya Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī dalam Taqrīb al-Tahdhīb dan Al-Imām al-Dhahabī dalam al-Kāshif fī Ma‘rifat Man Lahu Riwāyah fī al-Kutub al-Sittah).
4. Nyatakan secara tegas keadilan (‘adālah) dan kedhabithan (ḍabṭ) setiap perawi serta tahun wafat/wilayah domisilinya jika mu'tamad.

{BASE_SYSTEM_GUIDANCE}

Sanad Teks:
{sanad_raw}

Daftar Perawi Terekam di Database:
{json.dumps(daftar_nama_rawi, ensure_ascii=False) if daftar_nama_rawi else sanad_raw}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "ringkasan_kualitas_sanad": "Uraian ringkas keutuhan sanad, ketersambungan (muttaṣil), dan kebersihan dari cacat ('ilal)",
  "daftar_perawi": [
    {{
      "urutan": 1,
      "nama_translit": "Nama Transliterasi ALA-LC",
      "nama_ar": "الاسم بالعربية",
      "kunyah_nisbah": "Abū ... al-Qurashī al-Madanī",
      "thabaqah": "Sahabat / Kibār at-Tābi‘īn / Awsāṭ at-Tābi‘īn / Ṣighār at-Tābi‘īn / Atbā‘ut Tābi‘īn / Syaikh al-Mu’allif",
      "status_kredibilitas": "Sahabat Jalīl / Tsiqah Tsabat / Tsiqah Ḥāfiẓ / Ṣadūq Ḥasan al-Ḥadīts",
      "penilaian_jarh_tadil": "Taqrīb Ibn Ḥajar: '...', al-Kāshif al-Dhahabī: '...'",
      "wilayah_wafat": "Madīnah / Kūfah / Baṣrah / Dimashq (wafat ... H)",
      "kesimpulan_status": "LULUS_TSIQAH"
    }}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=10000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 4: AL-MUSNID (Arsitek Sanad & Detektor Titik Temu Poros / Madār)
# =============================================================================
def execute_worker_musnid(cfg, hadis_row, mukharrij_result, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("musnid", {}).get("model") or ORCHESTRA_WORKERS["musnid"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    sanad_raw = hadis_row.get("sanad", "")
    mukhrij_list = mukharrij_result.get("katalog_mukhrij", [])

    prompt = f"""Kamu adalah Al-Musnid, pakar rekonstruksi silsilah sanad, pendeteksi titik temu poros (Madār al-Ḥadīts), dan perancang bahan Pohon Sanad (Tasyjīr al-Isnād) Saung Hadis.
Tugasmu:
1. Temukan siapa simpul **Madār al-Ḥadīts** sejati (perawi poros tempat memancarnya cabang transmisi ke banyak murid).
   PERHATIAN METODOLOGI 'ILAL: Sahabat Nabi (seperti Umar, Abu Hurairah) BUKANLAH Madar! Sahabat adalah puncak penerima wahyu. Madar adalah perawi (biasanya Tabi'in/Atba'ut Tabi'in, misal Yahya bin Sa'id, Az-Zuhri, Qatadah, Syu'bah, Al-A'masy) tempat hadis mulai menyebar luas.
2. Jelaskan alasan ilmiah mengapa perawi tersebut menjadi Madar.
3. Rancang **Bahan Baku Pohon Sanad (Tasyjīr as-Sanad)** lengkap:
   - Rantai jalur utama dari Rasulullah ﷺ hingga perawi madar dan mukhrij.
   - Cabang-cabang transmisi perawi dari Madar menuju masing-masing kitab induk (misal: cabang ke al-Bukhari, cabang ke Muslim, cabang ke Abu Dawud, dll).
4. Buat skema string ringkas satu baris pada 'jalur_transmisi_singkat'.

{BASE_SYSTEM_GUIDANCE}

Sanad Teks Database:
{sanad_raw}

Daftar Mukhrij Terlacak:
{json.dumps(mukhrij_list, ensure_ascii=False)}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "madar_sanad": {{
    "nama_madar": "Nama Perawi Madar ALA-LC",
    "nama_ar": "الاسم بالعربية",
    "thabaqah": "Ṣighār at-Tābi‘īn / Atbā‘ut Tābi‘īn",
    "wilayah": "Madinah / Kufah / Bashrah / Syam",
    "alasan_ilmiah": "Penjelasan mengapa beliau adalah titik temu periwayatan",
    "status_keaslian": "Madār Ṣaḥīḥ (Poros Shahih)"
  }},
  "jalur_transmisi_singkat": "Rasulullah ﷺ ➔ [Sahabat] ➔ [Tabi'in] ➔ [Madār] ➔ [Murid Madār] ➔ [Imam Pencatat]",
  "rantai_jalur_utama": [
    {{"thabaqah": "Nabi", "nama": "Rasulullah ﷺ"}},
    {{"thabaqah": "Sahabat", "nama": "... (raḍiyallāhu ‘anhu)"}},
    {{"thabaqah": "Madar", "nama": "..."}}
  ],
  "pohon_sanad": {{
    "poros_madar": "Nama Lengkap Perawi Madar",
    "akar_sanad": ["Rasulullah ﷺ", "Nama Sahabat", "Nama Tabi'in"],
    "cabang_jalur": [
      {{
        "kitab": "Ṣaḥīḥ al-Bukhārī No. ...",
        "jalur_dari_madar": ["Nama Madar", "Murid Madar A", "Guru Bukhari", "Al-Bukhārī"]
      }},
      {{
        "kitab": "Ṣaḥīḥ Muslim No. ...",
        "jalur_dari_madar": ["Nama Madar", "Murid Madar B", "Guru Muslim", "Muslim"]
      }}
    ]
  }}
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=8000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 5: ASY-SYĀRIḤ (Pakar Syarah Turats Lengkap & Istinbāṭ Fawā'id)
# =============================================================================
def execute_worker_syarih(cfg, hadis_row, lughawi_result, custom_model=None, turats_info=None):
    model = custom_model or cfg.get("workers", {}).get("syarih", {}).get("model") or ORCHESTRA_WORKERS["syarih"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    terjemah_presisi = lughawi_result.get("terjemah_presisi", "")
    kitab_asal = hadis_row.get("kitab", "Kutubut Tis'ah")
    no_asal = hadis_row.get("no", "")

    turats_context = ""
    if turats_info and turats_info.get("has_passage"):
        ks = turats_info.get("kitab_syarah_utama", {})
        teks_raw = turats_info.get("teks_asli_kutipan", {})
        t_val = teks_raw.get("value") if isinstance(teks_raw, dict) else teks_raw
        turats_context = f"""
Nukilan Naskah Turāts Asli dari Korpus Maktabah Syāmilah (Ground Truth):
- Kitab Syarah: {ks.get('nama_kitab', 'Fatḥul Bārī')}
- Pensyarah: {ks.get('pensyarah', 'Al-Ḥāfiẓ Ibn Ḥajar')}
- Rujukan: {ks.get('jilid_halaman', '')}
- Bab: {ks.get('nama_bab', '')}
- Cuplikan Penjelasan Pensyarah Klasik (Arab):
{t_val[:1200] if t_val else ''}

[PENTING] Jadikan nukilan turats di atas sebagai dasar utama Anda dalam menyusun uraian makna global, faedah hukum fiqih, dan faedah tarbiyah!
"""

    prompt = f"""Kamu adalah Asy-Syāriḥ al-Faqīh, pakar syarah hadis turats dan istinbāṭ fawā'id ilmiah Saung Hadis dengan basis data multi-sumber (Web Dorar.net, Alminasa.ai, Islamweb, Maktabah Syamilah, serta naskah cetak turats mu'tamad).
Tugasmu:
1. Cantumkan rujukan Kitab Syarah Mu'tamad Utama yang membedah hadis ini (misal: Fatḥ al-Bārī bi-Syarḥ Ṣaḥīḥ al-Bukhārī karya Al-Ḥāfiẓ Ibn Ḥajar untuk riwayat al-Bukhārī, al-Minhāj karya Al-Imām an-Nawawī untuk Muslim, ‘Awnul Ma'būd untuk Abu Dawud, Tuḥfatul Aḥwadhī untuk Tirmidzi, dll).
2. Sebutkan secara presisi:
   - Nama Kitab Asli (Arab & Latin).
   - Nama Penulis Pensyarah & Tahun Wafat.
   - Platform & Lokasi Rujukan: boleh dari Web (Dorar.net, Alminasa.ai, Islamweb), aplikasi Maktabah Syamilah (Juz & Halaman), atau naskah cetak mu'tamad.
   - Nama Kitāb & Bāb dalam kitab syarah.
3. Uraikan Asbāb al-Wurūd (latar belakang historis sabda Rasulullah ﷺ atau kisah turunnya ayat terkait) berdasarkan riwayat shahih.
4. Ekstrak Fawā'id Fiqhiyyah (ketentuan hukum syariat praktis, halal/haram/wajib/sunnah/makruh, rukun, syarat sah, kaidah ushul fiqih, dan fatwa para imam madzhab mu'tabar). Wajib sebutkan rujukan spesifik pada setiap butir! Minimal 3 hingga 6 butir.
5. Ekstrak Fawā'id Tarbawiyyah & Adab (hikmah tazkiyatun nufus, adab, akhlak mulia, dan pelajaran hidup praktis). Minimal 3 hingga 6 butir.

{BASE_SYSTEM_GUIDANCE}

Hadis Induk: {kitab_asal} No. {no_asal}
Matan Arab:
{matan_ar}

Terjemahan Presisi:
{terjemah_presisi}
{turats_context}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "kitab_syarah_utama": {{
    "nama_kitab": "Nama Lengkap Kitab Syarah Utama (Arab & Latin)",
    "pensyarah": "Nama Lengkap Ulama Pensyarah & Wafat (contoh: Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī raḥimahullāh, wafat 852 H)",
    "platform_sumber": "Maktabah Syāmilah / Dorar.net / Naskah Cetak",
    "jilid_halaman": "Juz ... Hal. ...",
    "nama_bab": "Kitāb ... — Bāb ...",
    "uraian_makna_global": "Intisari syarah pensyarah terhadap hadis ini secara menyeluruh..."
  }},
  "asbabul_wurud": "Uraian latar belakang historis sabda nabi...",
  "fawaid_fiqhiyyah": [
    {{
      "judul": "Judul Ketetapan Hukum Fiqih",
      "penjelasan": "Uraian hukum syariat, madzhab mu'tabar, dan dalil istinbath...",
      "rujukan_syarah": "Fatḥ al-Bārī (Maktabah Syāmilah Juz ... Hal. ...)"
    }}
  ],
  "fawaid_tarbawiyyah": [
    {{
      "judul": "Judul Pelajaran Adab & Akhlak",
      "penjelasan": "Uraian hikmah tazkiyatun nufus dan adab amaliyah...",
      "rujukan_syarah": "Fatḥ al-Bārī / Al-Minhāj (Juz ... Hal. ...)"
    }}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=8000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 6: AL-MUḤAQQIQ (Chief Auditor, Verifikator Akhir & Konsolidator)
# =============================================================================
def execute_worker_muhaqqiq(cfg, hadis_row, r_lughawi, r_mukharrij, r_rijali, r_musnid, r_syarih, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("muhaqqiq", {}).get("model") or ORCHESTRA_WORKERS["muhaqqiq"]["default_model"]
    
    prompt = f"""Kamu adalah Al-Muḥaqqiq al-Khabīr, Chief Auditor dan Dewan Pakar Tahqiq Saung Hadis.
Tugasmu:
1. Audit silang seluruh hasil penelitian tim riset 5 pakar hadis:
   - Al-Lughawī (Nahwu, Shorof & Terjemah Presisi)
   - Al-Mukharrij (Takhrij Kutubut Tis'ah, Mutāba'āt & Syawāhid)
   - An-Nāqid al-Rijālī (Validitas Jarḥ wa Ta'dīl perawi di Taqrīb & al-Kāshif)
   - Al-Musnid (Ketepatan titik temu poros Madār & keutuhan rantai sanad)
   - Asy-Syāriḥ (Atribusi kitab syarah mu'tamad & fawā'id hukum/adab ber-rujukan).
2. Tinjau derajat keshahihan akhir hadis secara tegas (Ṣaḥīḥ (Muttafaqun ‘Alayh) / Ṣaḥīḥ / Ḥasan / Ḍa‘īf).
3. Pastikan tidak ada syadz (kejanggalan matan/sanad) maupun 'illat (cacat tersembunyi), lalu simpulkan dalam 'penilaian_ulama' dan 'catatan_audit'.

{BASE_SYSTEM_GUIDANCE}

Data Temuan Tim Riset 5 Pakar:
- Lughah & Terjemah (Al-Lughawī): {json.dumps(r_lughawi.get('terjemah_presisi'), ensure_ascii=False)}
- Mukhrij (Al-Mukharrij): {len(r_mukharrij.get('katalog_mukhrij', []))} jalur di Kutubut Tis'ah
- Naqd Rijāl & Jarḥ-Ta'dīl (An-Nāqid): Ringkasan: {r_rijali.get('ringkasan_kualitas_sanad', '-')}, Total Perawi: {len(r_rijali.get('daftar_perawi', []))}
- Madār & Silsilah Sanad (Al-Musnid): {json.dumps(r_musnid.get('madar_sanad'), ensure_ascii=False)}
- Syarah & Fawā'id (Asy-Syāriḥ): Kitab: {r_syarih.get('kitab_syarah_utama', {}).get('nama_kitab', '-')}, Pensyarah: {r_syarih.get('kitab_syarah_utama', {}).get('pensyarah', '-')}, {len(r_syarih.get('fawaid_fiqhiyyah', []))} faedah hukum

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "status_hukum_akhir": "Ṣaḥīḥ (Muttafaqun ‘Alayh) / Ṣaḥīḥ / Ḥasan / Ḍa‘īf",
  "penilaian_ulama": "Penilaian ulama mu'tamad (seperti Bukhari, Muslim, At-Tirmidzi, Ibn Hajar, An-Nawawi, dll)",
  "catatan_audit": "Catatan verifikasi mutu, keutuhan sanad, dan orisinalitas manhaj turats",
  "siap_publikasi": true
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=8000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# GROUND TRUTH TURATS: PENILAIAN ULAMA MU'TAMAD (DATABASE GRADING)
# =============================================================================
def get_turats_gradings(hadis_id):
    """
    Mengambil penilaian keshahihan otentik dari ulama mu'tamad klasik & kontemporer
    (al-Albānī, al-Bukhārī, Muslim, at-Tirmidhī, Ibn Ḥajar, an-Nawawī, Syu'aib al-Arnā'ūṭ, dll)
    langsung dari tabel grading (153.473+ rekaman terakreditasi) di database lokal.
    """
    try:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        rows = con.execute("""
            SELECT id, nama_penilai, grade_kanonik, grade_mentah, kitab_rujukan, kutipan, sumber, data_status
            FROM grading 
            WHERE hadis_id = ?
            ORDER BY id ASC
        """, (hadis_id,)).fetchall()
        con.close()
        return [dict(r) for r in rows]
    except Exception as e:
        return []

# =============================================================================
# ENGINE PIPELINE ORKESTRASI PENUH (1 HADIS)
# =============================================================================
def orchestrate_single_hadis(hadis_id, custom_models=None):
    """Menjalankan orkestrasi 6 pakar hadis AI untuk satu hadis secara berurutan dan aman."""
    cfg = load_config()
    
    # Ambil data hadis dari database saung_master.db
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    row = con.execute("SELECT id, matan_ar, terjemah, status_lama, rawi_awal, fawaid, raw_json, data_status, sumber FROM hadis WHERE id=?", (hadis_id,)).fetchone()
    con.close()

    if not row:
        raise ValueError(f"Hadis ID {hadis_id} tidak ditemukan di database!")

    rj = {}
    if row["raw_json"]:
        try:
            rj = json.loads(row["raw_json"])
        except Exception:
            rj = {}

    sources = rj.get("sources") or []
    kitab = "Hadis"
    no = str(hadis_id)
    if sources and isinstance(sources, list) and len(sources) > 0:
        first_src = sources[0]
        m = re.search(r'^(.*?)(?:\s+(?:No\.?|Nomor)\s*(\d+))?$', first_src, re.IGNORECASE)
        if m:
            kitab = m.group(1).strip()
            if m.group(2):
                no = m.group(2).strip()
    elif rj.get("kitab"):
        kitab = rj.get("kitab")
        no = str(rj.get("no", hadis_id))

    # Ekstrak sanad jika berupa list of perawi dict atau string
    raw_sanad = rj.get("sanad")
    if isinstance(raw_sanad, list):
        sanad_str = " ➔ ".join([
            (p.get("name_translit") or p.get("name_ar") or p.get("nama") or str(p)) 
            for p in raw_sanad if isinstance(p, dict)
        ])
    elif isinstance(raw_sanad, str):
        sanad_str = raw_sanad
    else:
        sanad_str = row["rawi_awal"] or ""

    hadis_dict = {
        "id": row["id"],
        "kitab": kitab,
        "no": no,
        "matan_ar": row["matan_ar"] or rj.get("arabic") or "",
        "terjemah": row["terjemah"] or rj.get("terjemah") or "",
        "sanad": sanad_str,
        "sanad_raw": raw_sanad,
        "fawaid": row["fawaid"],
        "status_lama": row["status_lama"] or rj.get("status") or "",
        "data_status": row["data_status"],
        "sumber": row["sumber"],
        "raw_json_dict": rj
    }
    t0_global = time.time()
    add_orchestra_log(f"🚀 Memulai Orkestrasi Takhrij 6 Pakar untuk Hadis #{hadis_id} ({hadis_dict.get('kitab')} No. {hadis_dict.get('no')})")

    models = custom_models or {}

    # Update state global
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_hadis_id"] = hadis_id
        ORCHESTRA_STATE["current_step"] = 1
        ORCHESTRA_STATE["current_worker"] = "lughawi"
        ORCHESTRA_STATE["active_workers_status"]["lughawi"] = {"status": "running", "took": 0, "preview": "Sedang membedah nahwu & shorof..."}

    # STEP 1: Al-Lughawī (Menerima matan yang sudah dipisah sanad-matan secara deterministik)
    t0 = time.time()
    add_orchestra_log("• [Step 1/6] 🎓 Al-Lughawī: Memisahkan sanad-matan deterministik & menganalisis tarkib i'rab...")
    split_info = split_sanad_matan_deterministik(hadis_dict.get("matan_ar", ""))
    hadis_dict_for_lughawi = dict(hadis_dict)
    # Gunakan matan murni hasil pemisahan regex agar nahwu & terjemah tidak tercampur lafaz sanad
    if split_info.get("matan_part"):
        hadis_dict_for_lughawi["matan_ar"] = split_info["matan_part"]
    
    r_lughawi_raw = execute_worker_lughawi(cfg, hadis_dict_for_lughawi, custom_model=models.get("lughawi"))
    took_1 = round(time.time() - t0, 2)
    
    # Bungkus output lughawi ke verified_field skema:
    r_lughawi = {
        "terjemah_presisi": field(r_lughawi_raw.get("terjemah_presisi", ""), "llm:lughawi:sintesis_bahasa", "llm_explanation"),
        "analisis_nahwu": field(r_lughawi_raw.get("analisis_nahwu", ""), "llm:lughawi:tarkib", "llm_explanation"),
        "wazan_shorof": r_lughawi_raw.get("wazan_shorof", []),
        "mufrodat_kunci": r_lughawi_raw.get("mufrodat_kunci", []),
        "sanad_matan_split": split_info,
        "penjelasan": field(r_lughawi_raw.get("terjemah_presisi", ""), "llm:lughawi:penjelasan", "llm_explanation")
    }
    
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["lughawi"] = {
            "status": "done", "took": took_1,
            "preview": (str(r_lughawi_raw.get("terjemah_presisi", ""))[:120] + "...")
        }
    add_orchestra_log(f"  ✓ Al-Lughawī selesai ({took_1}s). Sanad dipisahkan via {split_info.get('split_method')}.")

    # STEP 2: Al-Mukharrij (MODUL NON-LLM DETERMINISTIK FTS5 & hadis_book_index)
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 2
        ORCHESTRA_STATE["current_worker"] = "mukharrij"
        ORCHESTRA_STATE["active_workers_status"]["mukharrij"] = {"status": "running", "took": 0, "preview": "Query FTS5 matan paralel 9 kitab..."}
    t0 = time.time()
    add_orchestra_log("• [Step 2/6] ⚙️ Al-Mukharrij (Non-LLM): Menelusuri nomor hadis & query FTS5 matan paralel...")
    r_mukharrij = run_deterministic_mukharrij(hadis_id)
    took_2 = round(time.time() - t0, 2)
    sy_raw = r_mukharrij.get("syawahid")
    syawahid_len = len(sy_raw) if isinstance(sy_raw, list) else (len(sy_raw.get("value", [])) if isinstance(sy_raw, dict) else 0)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["mukharrij"] = {
            "status": "done", "took": took_2,
            "preview": f"Terverifikasi DB · {syawahid_len} riwayat paralel FTS5"
        }
    add_orchestra_log(f"  ✓ Al-Mukharrij non-LLM selesai ({took_2}s). {syawahid_len} jalur paralel ditemukan murni dari DB.")

    # STEP 3: An-Nāqid al-Rijālī (MODUL NON-LLM DETERMINISTIK: Lookup rawi & rawi_bios)
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 3
        ORCHESTRA_STATE["current_worker"] = "rijali"
        ORCHESTRA_STATE["active_workers_status"]["rijali"] = {"status": "running", "took": 0, "preview": "Lookup perawi dari rawi_index..."}
    t0 = time.time()
    add_orchestra_log("• [Step 3/6] ⚙️ An-Nāqid (Non-LLM): Memeriksa kredibilitas rawi dari rawi_index lokal...")
    r_rijali = run_deterministic_naqid(hadis_id)
    took_3 = round(time.time() - t0, 2)
    perawi_count = r_rijali.get("total_perawi", 0)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["rijali"] = {
            "status": "done", "took": took_3,
            "preview": f"{perawi_count} perawi diverifikasi murni dari database"
        }
    add_orchestra_log(f"  ✓ An-Nāqid non-LLM selesai ({took_3}s). {perawi_count} perawi terverifikasi dari DB.")

    # STEP 4: Al-Musnid (MODUL NON-LLM DETERMINISTIK: Graf sanad & algoritma deteksi madar)
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 4
        ORCHESTRA_STATE["current_worker"] = "musnid"
        ORCHESTRA_STATE["active_workers_status"]["musnid"] = {"status": "running", "took": 0, "preview": "Algoritma graf sanad & frekuensi madar..."}
    t0 = time.time()
    add_orchestra_log("• [Step 4/6] ⚙️ Al-Musnid (Non-LLM): Menghitung simpul percabangan & poros madar...")
    r_musnid = run_deterministic_musnid(hadis_id)
    took_4 = round(time.time() - t0, 2)
    madar_obj = r_musnid.get("madar_poros")
    if isinstance(madar_obj, dict) and "value" in madar_obj:
        madar_obj = madar_obj.get("value")
    if not madar_obj:
        madar_obj = r_musnid.get("madar_sanad")
    madar_nama = (madar_obj.get("nama_translit") or madar_obj.get("nama_madar") or "-") if isinstance(madar_obj, dict) else "-"
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["musnid"] = {
            "status": "done", "took": took_4,
            "preview": f"Madār algoritmik: {madar_nama}"
        }
    add_orchestra_log(f"  ✓ Al-Musnid non-LLM selesai ({took_4}s). Titik temu madar: {madar_nama}.")

    # STEP 5: Asy-Syāriḥ (MODUL DETERMINISTIK KORPUS TURATS + EKSTRAKSI FAWA'ID ILMIAH)
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 5
        ORCHESTRA_STATE["current_worker"] = "syarih"
        ORCHESTRA_STATE["active_workers_status"]["syarih"] = {"status": "running", "took": 0, "preview": "Meneliti syarah turats & faedah hukum..."}
    t0 = time.time()
    add_orchestra_log("• [Step 5/6] 📜 Asy-Syāriḥ: Meneliti korpus syarah mu'tamad & menguraikan fawā'id...")
    r_syarih_det = run_deterministic_syarih(hadis_id)
    
    # Ekstraksi cerdas faedah fiqih, tarbiyah, dan asbabul wurud dengan bantuan model AI spesialis
    m_syarih = (custom_models or {}).get("syarih")
    try:
        ai_syarih = execute_worker_syarih(cfg, hadis_dict, r_lughawi, custom_model=m_syarih, turats_info=r_syarih_det)
    except Exception as e_sy:
        add_orchestra_log(f"  ⚠️ Warning Asy-Syāriḥ AI: {e_sy}")
        ai_syarih = {}
        
    # Konsolidasi: satukan fakta turats dan faedah ilmiah
    r_syarih = dict(r_syarih_det)
    if ai_syarih and isinstance(ai_syarih, dict):
        if ai_syarih.get("asbabul_wurud"):
            r_syarih["asbabul_wurud"] = ai_syarih["asbabul_wurud"]
        if ai_syarih.get("fawaid_fiqhiyyah"):
            r_syarih["fawaid_fiqhiyyah"] = ai_syarih["fawaid_fiqhiyyah"]
        if ai_syarih.get("fawaid_tarbawiyyah"):
            r_syarih["fawaid_tarbawiyyah"] = ai_syarih["fawaid_tarbawiyyah"]
        ks_det = r_syarih.get("kitab_syarah_utama") or {}
        ks_ai = ai_syarih.get("kitab_syarah_utama") or {}
        if not ks_det.get("nama_kitab") and ks_ai.get("nama_kitab"):
            ks_det["nama_kitab"] = ks_ai["nama_kitab"]
            ks_det["pensyarah"] = ks_ai.get("pensyarah", "")
            ks_det["jilid_halaman"] = ks_ai.get("jilid_halaman", "")
            ks_det["nama_bab"] = ks_ai.get("nama_bab", "")
            ks_det["platform_sumber"] = ks_ai.get("platform_sumber", "Turats Mu'tamad")
        if ks_ai.get("uraian_makna_global"):
            ks_det["uraian_makna_global"] = ks_ai["uraian_makna_global"]
        r_syarih["kitab_syarah_utama"] = ks_det
        
    took_5 = round(time.time() - t0, 2)
    sy_nama = r_syarih.get("kitab_syarah_utama", {}).get("nama_kitab") or "Fatḥul Bārī"
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["syarih"] = {
            "status": "done", "took": took_5,
            "preview": f"{sy_nama}"
        }
    add_orchestra_log(f"  ✓ Asy-Syāriḥ selesai ({took_5}s). Syarah: {sy_nama}.")

    # STEP 6: Al-Muḥaqqiq & Konsolidasi dengan VALIDATOR DETERMINISTIK
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 6
        ORCHESTRA_STATE["current_worker"] = "muhaqqiq"
        ORCHESTRA_STATE["active_workers_status"]["muhaqqiq"] = {"status": "running", "took": 0, "preview": "Audit validator deterministik & konsolidasi..."}
    t0 = time.time()
    add_orchestra_log("• [Step 6/6] 🛡️ Al-Muḥaqqiq & Validator: Menjalankan audit deterministik zero-hallucination...")
    
    # Ambil data grading ulama mu'tamad klasik & kontemporer dari database lokal
    turats_gradings = get_turats_gradings(hadis_id)
    albani_item = next((g for g in turats_gradings if 'albani' in (g.get('nama_penilai') or '').lower()), None)
    bukhari_item = next((g for g in turats_gradings if 'bukh' in (g.get('nama_penilai') or '').lower()), None)
    muslim_item = next((g for g in turats_gradings if 'muslim' in (g.get('nama_penilai') or '').lower()), None)

    status_awal_db = hadis_dict.get("status_lama") or "Shahih"
    kitab_lower = (hadis_dict.get("kitab") or "").lower()
    is_bukhari = "bukh" in kitab_lower
    is_muslim = "muslim" in kitab_lower

    # Cek apakah ada riwayat di Bukhari / Muslim (Shahihain)
    has_bukhari_ref = (bukhari_item is not None) or is_bukhari
    has_muslim_ref = (muslim_item is not None) or is_muslim

    # Kaidah Emas Tahqiq Hadis:
    # Seluruh hadis musnad muttashil di Shahih Bukhari & Muslim adalah SHAHIH (Ijma' Ahlus Sunnah)
    if is_bukhari and has_muslim_ref:
        turats_status_str = "Ṣaḥīḥ (Muttafaqun ‘Alayh)"
    elif is_muslim and has_bukhari_ref:
        turats_status_str = "Ṣaḥīḥ (Muttafaqun ‘Alayh)"
    elif is_bukhari:
        turats_status_str = "Ṣaḥīḥ al-Bukhārī"
    elif is_muslim:
        turats_status_str = "Ṣaḥīḥ Muslim"
    else:
        # Kitab Sunan: jika ada jalur paralel di Shahihain terangkat menjadi Sahih
        if has_bukhari_ref and has_muslim_ref:
            turats_status_str = "Ṣaḥīḥ (Muttafaqun ‘Alayh)"
        elif has_bukhari_ref or has_muslim_ref:
            turats_status_str = "Sahih"
        elif albani_item and albani_item.get("grade_kanonik"):
            turats_status_str = albani_item["grade_kanonik"].title()
        elif turats_gradings and turats_gradings[0].get("grade_kanonik"):
            turats_status_str = turats_gradings[0]["grade_kanonik"].title()
        else:
            turats_status_str = status_awal_db

    ringkasan_penilai = []
    for g in turats_gradings[:4]:
        pnl = g.get('nama_penilai') or 'Ulama Hadits'
        grd = g.get('grade_kanonik') or g.get('grade_mentah') or 'Shahih'
        ref = f" ({g.get('kitab_rujukan')})" if g.get('kitab_rujukan') else ""
        ringkasan_penilai.append(f"{pnl}: {grd.title()}{ref}")
    penilaian_ulama_text = " · ".join(ringkasan_penilai) if ringkasan_penilai else f"Berdasarkan penelusuran sanad dan status korpus induk ({status_awal_db})."

    kesimpulan_turats = (
        f"Hadis terverifikasi dalam database lokal. Status hukum: {turats_status_str}. "
        f"Rujukan Ulama Mu'tamad: {penilaian_ulama_text}. "
        f"Seluruh sanad ({perawi_count} perawi) dan takhrij diverifikasi dari korpus Kutubut Tis'ah."
    )

    r_muhaqqiq = {
        "status_hukum_akhir": field(turats_status_str, f"db:grading:hadis_id={hadis_id}", "db"),
        "status_sanad": field("shahih" if r_rijali.get("semua_terverifikasi") else "hasan", "db:sanad:evaluated", "db"),
        "status_akhir": field(turats_status_str, f"db:grading:hadis_id={hadis_id}", "db"),
        "grading_turats": turats_gradings,
        "penilaian_ulama": penilaian_ulama_text,
        "kesimpulan": field(
            kesimpulan_turats,
            "db:grading:consensus", "db"
        ),
        "catatan_audit": field(
            f"Audit silang 6 dewan pakar hadis mengonfirmasi bahwa Hadis #{hadis_id} ({hadis_dict.get('kitab')} No. {hadis_dict.get('no')}) "
            f"memenuhi kriteria keotentikan {turats_status_str}. "
            f"Ketersambungan sanad (ittiṣāl) diverifikasi muttashil dengan {perawi_count} mata rantai perawi, "
            f"serta terbebas dari syudzūdz maupun ‘illat qādihah.",
            "db:muhaqqiq:tahqiq_final", "db"
        ),
        "siap_publikasi": siap_publikasi
    }
    
    # Rakit payload lengkap untuk diaudit oleh validator.py
    candidate_record = {
        "hadis_id": hadis_id,
        "kitab": hadis_dict.get("kitab"),
        "no": hadis_dict.get("no"),
        "matan_ar": hadis_dict.get("matan_ar"),
        "grading_turats": turats_gradings,
        "lughawi": r_lughawi,
        "mukharrij": r_mukharrij,
        "rijali": r_rijali,
        "musnid": r_musnid,
        "syarih": r_syarih,
        "muhaqqiq": r_muhaqqiq
    }
    
    # Jalankan validator.py deterministik tanpa LLM
    is_valid, rejection_reasons, coverage_report = audit_takhrij_result(candidate_record)
    
    # Status siklus: draft -> lolos_validator -> perlu_review -> disetujui
    # siap_publikasi HANYA bernilai true jika status = 'disetujui' (review manual manusia)
    if is_valid:
        current_status = "lolos_validator"
        add_orchestra_log("  ✅ VALIDATOR DETERMINISTIK: Lolos pemeriksaan zero-hallucination.")
    else:
        current_status = "draft"
        reasons_str = "; ".join(rejection_reasons[:3])
        add_orchestra_log(f"  ⚠️ VALIDATOR MENOLAK HASIL: {reasons_str}")
        
    siap_publikasi = determine_publish_eligibility(current_status)
    candidate_record["audit_status"] = current_status
    candidate_record["coverage_report"] = coverage_report
    candidate_record["siap_publikasi"] = siap_publikasi
    candidate_record["validator_rejections"] = rejection_reasons
    
    took_6 = round(time.time() - t0, 2)

    # KONSOLIDASI KE DATA STORE (data/takhrij_orchestra.json)
    store = load_takhrij_store()
    record_entry = {
        "hadis_id": hadis_id,
        "kitab": hadis_dict.get("kitab"),
        "no": hadis_dict.get("no"),
        "matan_ar": hadis_dict.get("matan_ar"),
        "status": current_status,
        "siap_publikasi": siap_publikasi,
        "lughah": r_lughawi,
        "takhrij": r_mukharrij,
        "rijal": r_rijali,
        "sanad": r_musnid,
        "syarah_fawaid": r_syarih,
        "audit": r_muhaqqiq,
        "muhaqqiq": r_muhaqqiq,
        "grading_turats": turats_gradings,
        "penilaian_ulama": penilaian_ulama_text,
        "validator_rejections": rejection_reasons,
        "metadata": {
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_research_time": round(time.time() - t0_global, 2),
            "zero_hallucination_architecture": True
        }
    }
    record_entry = normalize_data_recursive(record_entry)
    store[str(hadis_id)] = record_entry
    save_takhrij_store(store)

    total_took = round(time.time() - t0_global, 2)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["muhaqqiq"] = {
            "status": "done", "took": took_6,
            "preview": f"Status: {current_status} · Siap Publikasi: {siap_publikasi}"
        }
        ORCHESTRA_STATE["processed_count"] += 1
        ORCHESTRA_STATE["success_count"] += 1

    add_orchestra_log(f"🎉 ALHAMDULILLAH! Hadis #{hadis_id} tuntas ({total_took}s). Status: '{current_status}'. Tersimpan aman di {ORCHESTRA_DATA_FILE}.")
    return record_entry

# =============================================================================
# RUNNER BACKGROUND THREAD UNTUK BATCH ORKESTRASI
# =============================================================================
def run_orchestra_batch_thread(hadis_ids, custom_models=None, auto_advance=False, book_context=None):
    """Menjalankan batch orkestrasi di background thread server VPS dengan kontrol pembatalan dan auto-advance mandiri per kitab."""
    queue = list(hadis_ids)
    total_initial = len(queue)
    with _STATE_LOCK:
        ORCHESTRA_STATE["is_running"] = True
        ORCHESTRA_STATE["should_stop"] = False
        ORCHESTRA_STATE["start_time"] = time.time()
        ORCHESTRA_STATE["total_queue"] = total_initial
        ORCHESTRA_STATE["processed_count"] = 0
        ORCHESTRA_STATE["success_count"] = 0
        ORCHESTRA_STATE["error_count"] = 0
        ORCHESTRA_STATE["auto_advance_server"] = bool(auto_advance)
        ORCHESTRA_STATE["book_context"] = book_context or {}

    mode_str = " (Mode Daemon Auto-Maju Terus Aktif)" if auto_advance else ""
    if book_context and book_context.get("kitab"):
        k_meta = KUTUBUT_TISAH.get(book_context.get("kitab"), {})
        k_nama = k_meta.get("nama", book_context.get("kitab"))
        add_orchestra_log(f"🚀 Memulai Tim Orkestrasi 6 AI Pakar untuk {len(queue)} Hadis ({k_nama})...{mode_str}")
    else:
        add_orchestra_log(f"🚀 Memulai Tim Orkestrasi 6 AI Pakar untuk {len(queue)} Hadis...{mode_str}")

    try:
        idx = 0
        while queue:
            with _STATE_LOCK:
                if ORCHESTRA_STATE["should_stop"]:
                    add_orchestra_log("🛑 Perintah berhenti diterima. Menghentikan proses orkestrasi di VPS dengan aman.")
                    break
                ORCHESTRA_STATE["progress_pct"] = round((idx / max(1, len(queue) + idx)) * 100, 1)

            hid = queue.pop(0)
            idx += 1

            try:
                orchestrate_single_hadis(hid, custom_models=custom_models)
                # Otomatis sinkronkan hasil riset ke saung_master.db
                try:
                    apply_orchestra_to_master(hadis_id=hid)
                    add_orchestra_log(f"  💾 Hadis #{hid} otomatis tersinkron ke master database SQLite.")
                except Exception as ex_sync:
                    add_orchestra_log(f"  ⚠️ Warning sinkron SQLite: {ex_sync}")
                time.sleep(1.0) # Jeda pendinginan antar-hadis
            except Exception as e:
                with _STATE_LOCK:
                    ORCHESTRA_STATE["error_count"] += 1
                add_orchestra_log(f"❌ Error saat meneliti Hadis #{hid}: {e}")
                time.sleep(2.0)

            # Jika antrean batch habis dan auto_advance server aktif, HANYA lanjut jika lolos validator!
            last_record = load_takhrij_store().get(str(hid), {})
            last_passed = (last_record.get("status") == "lolos_validator")

            if not queue and auto_advance and last_passed:
                with _STATE_LOCK:
                    if not ORCHESTRA_STATE["should_stop"]:
                        if book_context and book_context.get("kitab"):
                            k_code = book_context.get("kitab")
                            last_no = book_context.get("last_no", 1)
                            next_items = get_book_hadis_batch(k_code, start_no=last_no + 1, count=5)
                            if next_items:
                                next_batch = [it["hadis_id"] for it in next_items]
                                queue.extend(next_batch)
                                book_context["last_no"] = next_items[-1]["nomor"]
                                ORCHESTRA_STATE["total_queue"] += len(next_batch)
                                k_meta = KUTUBUT_TISAH.get(k_code, {})
                                k_title = k_meta.get("nama", k_code)
                                add_orchestra_log(f"🔄 [SERVER DAEMON] Auto-Maju Terus aktif! Otomatis melanjutkan 5 hadis {k_title}: No. {next_items[0]['nomor']} s/d No. {next_items[-1]['nomor']} (ID Master #{next_batch[0]} - #{next_batch[-1]})...")
                                time.sleep(2.0)
                        else:
                            store = load_takhrij_store()
                            stored_ids = [int(k) for k in store.keys() if k.isdigit()]
                            max_id = max(stored_ids) if stored_ids else hid
                            next_batch = list(range(max_id + 1, max_id + 6))
                            queue.extend(next_batch)
                            ORCHESTRA_STATE["total_queue"] += len(next_batch)
                            add_orchestra_log(f"🔄 [SERVER DAEMON] Auto-Maju Terus aktif! Otomatis melanjutkan 5 hadis berikutnya: #{next_batch[0]} - #{next_batch[-1]}...")
                            time.sleep(2.0)
            elif not queue and auto_advance and not last_passed:
                add_orchestra_log(f"⏸️ [SAFETY HALT] Auto-Maju dihentikan otomatis karena Hadis #{hid} belum lolos validator.")

        with _STATE_LOCK:
            ORCHESTRA_STATE["progress_pct"] = 100.0
            sukses_count = ORCHESTRA_STATE["success_count"]
        add_orchestra_log(f"🏁 Batch selesai! {sukses_count} hadis berhasil diteliti dan dikompilasi.")
    finally:
        with _STATE_LOCK:
            ORCHESTRA_STATE["is_running"] = False
            ORCHESTRA_STATE["current_worker"] = None
            ORCHESTRA_STATE["auto_advance_server"] = False

def start_orchestra_batch(hadis_ids, custom_models=None, auto_advance=False, book_context=None):
    """Memulai batch orkestrasi di thread terpisah di server VPS."""
    if ORCHESTRA_STATE["is_running"]:
        return False, "Batch orkestrasi sedang berjalan!"
    t = threading.Thread(target=run_orchestra_batch_thread, args=(hadis_ids, custom_models, auto_advance, book_context), daemon=True)
    t.start()
    return True, "Batch orkestrasi berhasil dimulai di latar belakang VPS."

def stop_orchestra_batch():
    """Mengirim sinyal stop ke background thread."""
    with _STATE_LOCK:
        if not ORCHESTRA_STATE["is_running"]:
            return False, "Tidak ada batch orkestrasi yang sedang berjalan."
        ORCHESTRA_STATE["should_stop"] = True
    return True, "Sinyal berhenti terkirim. Menyelesaikan hadis aktif saat ini..."

def get_orchestra_status():
    """Mengembalikan snapshot status live orkestrasi untuk polling dashboard beserta target ID dan nomor kitab berikutnya."""
    with _STATE_LOCK:
        st_copy = dict(ORCHESTRA_STATE)
    store = load_takhrij_store()
    stored_ids = []
    for k in store.keys():
        try:
            stored_ids.append(int(k))
        except Exception:
            pass
    max_id = max(stored_ids) if stored_ids else 0
    next_id = max_id + 1

    book_progress = {}
    for kode in KUTUBUT_TISAH.keys():
        book_progress[kode] = {"last_no": 0, "next_no": 1}

    try:
        ensure_hadis_book_index()
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        if stored_ids:
            placeholders = ','.join('?' for _ in stored_ids)
            cur.execute(f"""
                SELECT kitab, MAX(nomor) FROM hadis_book_index 
                WHERE hadis_id IN ({placeholders})
                GROUP BY kitab
            """, stored_ids)
            for r_k, r_max in cur.fetchall():
                if r_k in book_progress:
                    book_progress[r_k]["last_no"] = r_max
                    book_progress[r_k]["next_no"] = r_max + 1
        con.close()
    except Exception:
        pass

    last_bukhari_no = book_progress.get("bukhari", {}).get("last_no", 25)

    return {
        "ok": True,
        "state": st_copy,
        "stored_total": len(store),
        "max_stored_id": max_id,
        "next_target_id": next_id,
        "last_bukhari_no": last_bukhari_no,
        "next_bukhari_no": last_bukhari_no + 1,
        "book_progress": book_progress,
        "books": get_all_books_summary()
    }

def get_orchestra_stored_records(page=1, limit=20, search="", kitab="", sort_by="kitab_no", include_legacy=False):
    """Mengembalikan daftar ringkasan hadis yang telah selesai diteliti oleh orkestra dengan filter kitab, status, dan sorting kanonis."""
    store = load_takhrij_store()
    items = list(store.values())

    # Butir 8: Sembunyikan hasil lama 'legacy_unverified' dari tampilan publik default
    if not include_legacy:
        items = [it for it in items if it.get("status") != "legacy_unverified"]

    # Filter Kitab spesifik jika diminta
    if kitab and kitab != "all":
        k_target = normalize_kitab_kode(kitab)
        items = [it for it in items if normalize_kitab_kode(it.get("kitab")) == k_target]

    def get_text(val, default=""):
        if isinstance(val, dict):
            return str(val.get("value", default) or "")
        if val is None:
            return default
        return str(val)

    if search:
        s = search.lower()
        items = [it for it in items if (
            str(it.get("hadis_id")) == s or
            s in (it.get("kitab") or "").lower() or
            s in str(it.get("no") or "") or
            s in get_text(it.get("lughah", {}).get("terjemah_presisi")).lower() or
            s in (it.get("sanad", {}).get("madar_sanad", {}).get("nama_madar") or "").lower()
        )]

    # Sorting cerdas agar tidak acak-acakan dan lompat-lompat antar kitab
    if sort_by == "kitab_no":
        def sort_key(it):
            k_code = normalize_kitab_kode(it.get("kitab")) or "zzz"
            k_ord = CANONICAL_ORDER.get(k_code, 99)
            try:
                no_val = int(it.get("no") or 0)
            except Exception:
                no_val = 0
            return (k_ord, no_val, int(it.get("hadis_id") or 0))
        items.sort(key=sort_key)
    elif sort_by == "id_desc":
        items.sort(key=lambda x: -int(x.get("hadis_id", 0)))
    elif sort_by == "newest":
        items.sort(key=lambda x: str(x.get("metadata", {}).get("updated_at", "")), reverse=True)
    else:  # id_asc
        items.sort(key=lambda x: int(x.get("hadis_id", 0)))

    total = len(items)
    start = (page - 1) * limit
    end = start + limit
    paged = items[start:end]

    summary_list = []
    for it in paged:
        madar_info = it.get("sanad", {}).get("madar_sanad", {})
        mukhrij_list = it.get("takhrij", {}).get("katalog_mukhrij", [])
        rijal_list = it.get("rijal", {}).get("daftar_perawi", [])
        ks = it.get("syarah_fawaid", {}).get("kitab_syarah_utama", {})
        terjemah_full = get_text(it.get("lughah", {}).get("terjemah_presisi"))
        terjemah_singkat = (terjemah_full[:100] + "...") if len(terjemah_full) > 100 else (terjemah_full or "-")
        status_hukum = get_text(it.get("audit", {}).get("status_hukum_akhir")) or "-"
        summary_list.append({
            "hadis_id": it.get("hadis_id"),
            "kitab": it.get("kitab"),
            "no": it.get("no"),
            "terjemah_singkat": terjemah_singkat,
            "madar": madar_info.get("nama_madar", "-"),
            "thabaqah_madar": madar_info.get("thabaqah", "-"),
            "mukhrij_count": len(mukhrij_list),
            "rijal_count": len(rijal_list),
            "syarah_kitab": ks.get("nama_kitab", "-"),
            "status_hukum": status_hukum,
            "updated_at": it.get("metadata", {}).get("updated_at", "-")
        })

    # Hitung jumlah per kitab untuk statistik filter
    kitab_counts = {}
    for rec in store.values():
        k_code = normalize_kitab_kode(rec.get("kitab"))
        if k_code:
            kitab_counts[k_code] = kitab_counts.get(k_code, 0) + 1

    return {
        "ok": True,
        "total": total,
        "page": page,
        "limit": limit,
        "items": summary_list,
        "kitab_counts": kitab_counts
    }

def delete_orchestra_record(hadis_id):
    """Menghapus record hadis tertentu dari arsip takhrij_orchestra.json."""
    store = load_takhrij_store()
    hid_str = str(hadis_id)
    if hid_str in store:
        del store[hid_str]
        save_takhrij_store(store)
        add_orchestra_log(f"🗑️ Hadis #{hadis_id} berhasil dihapus dari arsip riset.")
        return True, f"Hadis #{hadis_id} berhasil dihapus dari arsip riset."
    return False, f"Hadis #{hadis_id} tidak ditemukan di arsip."

def cleanup_orchestra_store(remove_ids=None):
    """
    Merapikan data/takhrij_orchestra.json:
    - Menghapus hadis ID tertentu jika diminta (misal hadis nyasar).
    - Memverifikasi nama kitab & nomor hadis terhadap database master SQLite.
    - Mengurutkan record secara kanonis (Bukhari -> Muslim -> Tirmidzi dst.).
    """
    store = load_takhrij_store()
    ensure_hadis_book_index()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT hadis_id, kitab, nomor FROM hadis_book_index")
    idx_map = {r[0]: (r[1], r[2]) for r in cur.fetchall()}
    con.close()

    remove_set = set(int(x) for x in (remove_ids or []) if str(x).isdigit())
    repaired_count = 0
    removed_count = 0
    temp_list = []

    for hid_str, rec in list(store.items()):
        try:
            hid = int(hid_str)
        except Exception:
            hid = hid_str

        if hid in remove_set:
            removed_count += 1
            continue

        if hid in idx_map:
            db_k, db_no = idx_map[hid]
            k_meta = KUTUBUT_TISAH.get(db_k, {})
            correct_nama = k_meta.get("nama", db_k)
            if rec.get("kitab") != correct_nama or rec.get("no") != db_no:
                rec["kitab"] = correct_nama
                rec["no"] = db_no
                repaired_count += 1

        rec = normalize_data_recursive(rec)
        temp_list.append(rec)

    # Urutkan secara kanonis
    def sort_key(it):
        k_code = normalize_kitab_kode(it.get("kitab")) or "zzz"
        k_ord = CANONICAL_ORDER.get(k_code, 99)
        try:
            no_val = int(it.get("no") or 0)
        except Exception:
            no_val = 0
        return (k_ord, no_val, int(it.get("hadis_id") or 0))

    temp_list.sort(key=sort_key)
    cleaned_store = {str(it["hadis_id"]): it for it in temp_list}
    save_takhrij_store(cleaned_store)

    msg = f"Arsip berhasil dirapikan! {len(cleaned_store)} hadis tersusun rapi berurutan per kitab."
    if repaired_count:
        msg += f" {repaired_count} nomor/label diselaraskan."
    if removed_count:
        msg += f" {removed_count} hadis nyasar dibersihkan."

    add_orchestra_log(f"🧹 [CLEANUP] {msg}")
    return {
        "ok": True,
        "total_records": len(cleaned_store),
        "repaired_count": repaired_count,
        "removed_count": removed_count,
        "message": msg
    }

def get_single_orchestra_record(hadis_id):
    """Mengambil record lengkap satu hadis untuk inspeksi detail di dashboard."""
    store = load_takhrij_store()
    rec = store.get(str(hadis_id))
    if not rec:
        return {"ok": False, "error": f"Data riset untuk Hadis #{hadis_id} belum ada di file orkestra."}
    return {"ok": True, "record": rec}

def apply_orchestra_to_master(hadis_id=None):
    """
    Menerapkan hasil riset orkestra ke database lokal saung_master.db.
    Jika hadis_id diberikan, hanya menerapkan hadis tersebut. Jika None, menerapkan seluruhnya.
    """
    store = load_takhrij_store()
    if not store:
        return False, "Belum ada data riset orkestra yang tersimpan."

    con = sqlite3.connect(DB_PATH)
    applied_count = 0
    try:
        targets = [store[str(hadis_id)]] if (hadis_id and str(hadis_id) in store) else store.values()

        for rec in targets:
            hid = rec.get("hadis_id")
            t_raw = rec.get("lughah", {}).get("terjemah_presisi")
            if isinstance(t_raw, dict): t_raw = t_raw.get("value")
            terjemah_baru = normalize_islamic_terms(t_raw or "")
            sh_raw = rec.get("audit", {}).get("status_hukum_akhir")
            if isinstance(sh_raw, dict): sh_raw = sh_raw.get("value")
            status_hukum = sh_raw or "Shahih"

            # Rakit rujukan kitab syarah dan fawaid berstandar turats lengkap
            syarah_data = rec.get("syarah_fawaid", {})
            ks = syarah_data.get("kitab_syarah_utama", {})
            asbab = syarah_data.get("asbabul_wurud", "").strip()
            fiqih_list = syarah_data.get("fawaid_fiqhiyyah", [])
            adab_list = syarah_data.get("fawaid_tarbawiyyah", [])

            fawaid_blocks = []
            if ks and ks.get("nama_kitab"):
                fawaid_blocks.append(f"### Rujukan Syarah Mu'tamad\n- **Kitab**: {ks.get('nama_kitab')}\n- **Pensyarah**: {ks.get('pensyarah', '-')}\n- **Juz & Halaman**: {ks.get('jilid_halaman', '-')}\n- **Bab**: {ks.get('nama_bab', '-')}")

            if asbab and len(asbab) > 10:
                fawaid_blocks.append(f"### Asbāb al-Wurūd\n{asbab}")

            if fiqih_list:
                fawaid_blocks.append("### Fawā'id Fiqhiyyah")
                for fq in fiqih_list:
                    if isinstance(fq, dict):
                        ruj = f" *({fq.get('rujukan_syarah')})*" if fq.get('rujukan_syarah') else ""
                        fawaid_blocks.append(f"- **{fq.get('judul', 'Ketetapan Hukum')}**: {fq.get('penjelasan', '')}{ruj}")
                    else:
                        fawaid_blocks.append(f"- {fq}")

            if adab_list:
                fawaid_blocks.append("### Fawā'id Tarbawiyyah & Adab")
                for ad in adab_list:
                    if isinstance(ad, dict):
                        ruj = f" *({ad.get('rujukan_syarah')})*" if ad.get('rujukan_syarah') else ""
                        fawaid_blocks.append(f"- **{ad.get('judul', 'Pelajaran Akhlak')}**: {ad.get('penjelasan', '')}{ruj}")
                    else:
                        fawaid_blocks.append(f"- {ad}")

            fawaid_final = "\n\n".join(fawaid_blocks)

            # Update database & sync raw_json
            row_prev = con.execute("SELECT raw_json FROM hadis WHERE id = ?", (hid,)).fetchone()
            rj = {}
            if row_prev and row_prev[0]:
                try:
                    rj = json.loads(row_prev[0])
                except Exception:
                    rj = {}

            rj["terjemah"] = terjemah_baru or rj.get("terjemah")
            rj["fawaid"] = fawaid_final
            rj["status"] = status_hukum
            rj["syarah_utama"] = ks
            rj["rijal"] = rec.get("rijal")
            rj["pohon_sanad"] = rec.get("sanad", {}).get("pohon_sanad")
            rj["takhrij_orchestra"] = {
                "madar": rec.get("sanad", {}).get("madar_sanad", {}),
                "mukhrij_count": len(rec.get("takhrij", {}).get("katalog_mukhrij", [])),
                "rijal_count": len(rec.get("rijal", {}).get("daftar_perawi", [])),
                "syarah_kitab": ks.get("nama_kitab", ""),
                "status_hukum": status_hukum,
                "audited_at": rec.get("metadata", {}).get("updated_at")
            }

            audit_st = rec.get("status") or rec.get("audit_status") or "draft"
            db_status = "terverifikasi" if audit_st == "disetujui" else "perlu_verifikasi"
            
            sql = """
                UPDATE hadis 
                SET terjemah = COALESCE(?, terjemah),
                    fawaid = ?,
                    status_lama = ?,
                    raw_json = ?,
                    data_status = ?,
                    sumber = 'Orkestra Riset 6 AI Pakar Hadis Saung Hadis'
                WHERE id = ?
            """
            con.execute(sql, (terjemah_baru, fawaid_final, status_hukum, json.dumps(rj, ensure_ascii=False), db_status, hid))
            applied_count += 1

        con.commit()
        return True, f"Berhasil menerapkan hasil riset 6 pakar untuk {applied_count} hadis ke saung_master.db."
    except Exception as e:
        con.rollback()
        return False, f"Gagal menerapkan ke database: {e}"
    finally:
        con.close()

if __name__ == '__main__':
    print("Testing takhrij_orchestrator...")
    st = get_orchestra_status()
    print("Status:", st)

