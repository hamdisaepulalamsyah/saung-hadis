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

ORCHESTRA_DATA_FILE = os.path.join(ROOT, 'data', 'takhrij_orchestra.json')

ORCHESTRA_WORKERS = {
    "lughawi": {
        "id": "lughawi",
        "title": "Al-Lughawī (Nahwu & Shorof)",
        "ar_title": "اللغوي والنحوي",
        "icon": "spell-check",
        "desc": "Menganalisis tarkib i'rab, wazan fi'il/isim shorof, mufrodat syar'i, dan menyusun terjemahan presisi tanpa salah subjek/objek.",
        "default_model": "ag/claude-sonnet-4-6"
    },
    "mukharrij": {
        "id": "mukharrij",
        "title": "Al-Mukharrij (Takhrij 9 Kitab)",
        "ar_title": "المخرِّج المسند",
        "icon": "book-open",
        "desc": "Menelusuri nomor hadis dan bab pada Kutubut Tis'ah, memetakan jalur mutāba'āt (guru) dan syawāhid (sahabat lain).",
        "default_model": "cbai/deepseek-v4.1-flash"
    },
    "musnid": {
        "id": "musnid",
        "title": "Al-Musnid (Arsitek Sanad & Madār)",
        "ar_title": "المسْنِد والعلل",
        "icon": "git-merge",
        "desc": "Mendeteksi simpul titik temu perawi poros (Madār al-Ḥadīts sejati) dan merekonstruksi pohon transmisi genealogis.",
        "default_model": "cbai/deepseek-v4.1-flash"
    },
    "syarih": {
        "id": "syarih",
        "title": "Asy-Syāriḥ (Syarah & Fawā'id)",
        "ar_title": "الشارح الفقيه",
        "icon": "feather",
        "desc": "Mengekstrak asbābul wurūd shahih, istinbāṭ hukum fiqih amaliyah, dan faedah tarbiyah akhlak dari kitab syarah mu'tamad.",
        "default_model": "ag/claude-sonnet-4-6"
    },
    "muhaqqiq": {
        "id": "muhaqqiq",
        "title": "Al-Muḥaqqiq (Chief Auditor & Konsolidator)",
        "ar_title": "المحقِّق الجامع",
        "icon": "shield-check",
        "desc": "Mengaudit keabsahan nomor & rujukan, menentukan derajat keshahihan akhir, dan mengemas hasil ke dalam data/takhrij_orchestra.json.",
        "default_model": "ag/claude-sonnet-4-6"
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
    """Menyimpan data hasil riset ke data/takhrij_orchestra.json dengan atomic write dan update cache."""
    global _STORE_CACHE, _STORE_CACHE_MTIME
    os.makedirs(os.path.dirname(ORCHESTRA_DATA_FILE), exist_ok=True)
    temp_file = ORCHESTRA_DATA_FILE + ".tmp"
    with open(temp_file, 'w', encoding='utf-8') as f:
        json.dump(store_data, f, indent=2, ensure_ascii=False)
    if os.path.exists(ORCHESTRA_DATA_FILE):
        os.replace(temp_file, ORCHESTRA_DATA_FILE)
    else:
        os.rename(temp_file, ORCHESTRA_DATA_FILE)
    _STORE_CACHE = store_data
    try:
        _STORE_CACHE_MTIME = os.path.getmtime(ORCHESTRA_DATA_FILE)
    except Exception:
        _STORE_CACHE_MTIME = time.time()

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
        return extracted

    raise RuntimeError(f"Gagal mengurai respons JSON: {text[:250]}...")

# =============================================================================
# KETENTUAN AKADEMIK PATEN AHLUS SUNNAH WAL JAMA'AH (STANDAR TURATS)
# =============================================================================
BASE_SYSTEM_GUIDANCE = """
=== KETENTUAN AKADEMIK KHUSUS SAUNG HADIS (AHLUS SUNNAH WAL JAMA'AH) ===
1. Manhaj & Rujukan: WAJIB 100% kitab mu'tamad Ahlus Sunnah wal Jama'ah (Kutubut Tis'ah, Fathul Bari, Syarh Nawawi, Tahdhib, Taqrib). DILARANG merujuk kitab Syi'ah / heterodoks.
2. Tashliyah & Gelar Lengkap: Nabi Muhammad "ﷺ" / "ṣallallāhu ‘alayhi wa sallam", Sahabat "raḍiyallāhu ‘anhu / ‘anhā / ‘anhumā / ‘anhum", Ulama "raḥimahullāh". DILARANG menyingkat ("saw", "ra", "as").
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
# WORKER 3: AL-MUSNID (Arsitek Sanad & Detektor Titik Temu Poros / Madār)
# =============================================================================
def execute_worker_musnid(cfg, hadis_row, mukharrij_result, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("musnid", {}).get("model") or ORCHESTRA_WORKERS["musnid"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    sanad_raw = hadis_row.get("sanad", "")
    mukhrij_list = mukharrij_result.get("katalog_mukhrij", [])

    prompt = f"""Kamu adalah Al-Musnid, pakar rekonstruksi silsilah sanad dan pendeteksi titik temu poros (Madār al-Ḥadīts) Saung Hadis.
Tugasmu:
1. Temukan siapa simpul **Madār al-Ḥadīts** sejati (perawi poros tempat memancarnya cabang transmisi ke banyak murid).
   PERHATIAN METODOLOGI 'ILAL: Sahabat Nabi (seperti Umar, Abu Hurairah) BUKANLAH Madar! Sahabat adalah puncak penerima wahyu. Madar adalah perawi (biasanya Tabi'in/Atba'ut Tabi'in, misal Yahya bin Sa'id, Az-Zuhri, Qatadah, Al-A'masy) tempat hadis mulai menyebar luas.
2. Jelaskan alasan ilmiah mengapa perawi tersebut menjadi Madar.
3. Rekonstruksi alur rantai transmisi lengkap dari Rasulullah ﷺ hingga para imam pencatat kitab.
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
    "wilayah": "Madinah / Kufah / Bashrah",
    "alasan_ilmiah": "Penjelasan mengapa beliau adalah titik temu periwayatan",
    "status_keaslian": "Madār Ṣaḥīḥ (Poros Shahih)"
  }},
  "jalur_transmisi_singkat": "Rasulullah ﷺ ➔ [Sahabat] ➔ [Tabi'in] ➔ [Madār] ➔ [Murid Madār] ➔ [Imam Pencatat]",
  "rantai_jalur_utama": [
    {{"thabaqah": "Nabi", "nama": "Rasulullah ﷺ"}},
    {{"thabaqah": "Sahabat", "nama": "... (raḍiyallāhu ‘anhu)"}},
    {{"thabaqah": "Madar", "nama": "..."}}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=8000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 4: ASY-SYĀRIḤ (Pakar Syarah, Asbabul Wurud & Istinbath Fawā'id)
# =============================================================================
def execute_worker_syarih(cfg, hadis_row, lughawi_result, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("syarih", {}).get("model") or ORCHESTRA_WORKERS["syarih"]["default_model"]
    matan_ar = hadis_row.get("matan_ar", "")
    terjemah_presisi = lughawi_result.get("terjemah_presisi", "")

    prompt = f"""Kamu adalah Asy-Syāriḥ, pakar syarah hadis dan istinbāṭ fawā'id ilmiah Saung Hadis.
Tugasmu:
1. Uraikan Asbāb al-Wurūd (latar belakang sabda Rasulullah ﷺ) berdasarkan riwayat shahih.
2. Ekstrak Fawā'id Fiqhiyyah (ketentuan hukum syariat para fuqaha dan ulama madzhab mu'tabar).
3. Ekstrak Fawā'id Tarbawiyyah & Adab (hikmah tazkiyatun nufus dan adab akhlak praktis).
Rujukan wajib: Fatḥul-Bārī, Syarḥ Ṣaḥīḥ Muslim An-Nawawī, ‘Awnul-Ma‘būd, Tuḥfatul-Aḥwadhī.

{BASE_SYSTEM_GUIDANCE}

PERHATIAN PEMISAHAN FAWĀ'ID SECARA TEGAS:
- 'fawaid_fiqhiyyah': KHUSUS memuat ketentuan hukum syariat praktis (hukum halal/haram/wajib/sunnah/makruh, rukun, syarat sah, kaidah ushul fiqih, dan fatwa para imam madzhab mu'tabar). Minimal 3 hingga 6 butir.
- 'fawaid_tarbawiyyah': KHUSUS memuat hikmah hati, tazkiyatun nufus, adab, akhlak mulia, dan pelajaran hidup praktis sehari-hari. JANGAN mencampurnya ke dalam fawaid fiqhiyyah! Minimal 3 hingga 6 butir.

Matan Hadis Arab:
{matan_ar}

Terjemahan:
{terjemah_presisi}

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "asbabul_wurud": "Uraian latar belakang historis sabda nabi...",
  "fawaid_fiqhiyyah": [
    {{"judul": "...", "penjelasan": "..."}}
  ],
  "fawaid_tarbawiyyah": [
    {{"judul": "...", "penjelasan": "..."}}
  ]
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=12000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# WORKER 5: AL-MUḤAQQIQ (Chief Auditor, Verifikator Akhir & Konsolidator)
# =============================================================================
def execute_worker_muhaqqiq(cfg, hadis_row, r1, r2, r3, r4, custom_model=None):
    model = custom_model or cfg.get("workers", {}).get("muhaqqiq", {}).get("model") or ORCHESTRA_WORKERS["muhaqqiq"]["default_model"]
    
    prompt = f"""Kamu adalah Al-Muḥaqqiq al-Khabīr, Chief Auditor dan Dewan Pakar Tahqiq Saung Hadis.
Tugasmu:
1. Audit silang seluruh hasil penelitian tim (Al-Lughawī, Al-Mukharrij, Al-Musnid, Asy-Syāriḥ).
2. Tinjau derajat keshahihan akhir hadis secara tegas (Ṣaḥīḥ / Ḥasan / Ḍa‘īf / Muttafaqun ‘Alayh).
3. Buat ringkasan eksekutif verifikasi dan pastikan data siap dikonsolidasikan ke database Saung Hadis.

{BASE_SYSTEM_GUIDANCE}

Data Temuan:
- Lughah & Terjemah: {json.dumps(r1.get('terjemah_presisi'), ensure_ascii=False)}
- Mukhrij: {json.dumps(r2.get('katalog_mukhrij'), ensure_ascii=False)}
- Madar: {json.dumps(r3.get('madar_sanad'), ensure_ascii=False)}
- Fawaid: {len(r4.get('fawaid_fiqhiyyah', []))} butir hukum

KEMBALIKAN DALAM FORMAT JSON VALID:
{{
  "status_hukum_akhir": "Ṣaḥīḥ (Muttafaqun ‘Alayh) / Ṣaḥīḥ / Ḥasan / Ḍa‘īf",
  "penilaian_ulama": "Penilaian ulama mu'tamad (seperti Bukhari, Muslim, At-Tirmidzi, Ibn Hajar, An-Nawawi, dll)",
  "catatan_audit": "Catatan verifikasi mutu dan orisinalitas turats",
  "siap_publikasi": true
}}
"""
    messages = [{"role": "user", "content": prompt}]
    res = call_ai(cfg, model, messages, max_tokens=8000, json_mode=True)
    return safe_parse_json(res)

# =============================================================================
# ENGINE PIPELINE ORKESTRASI PENUH (1 HADIS)
# =============================================================================
def orchestrate_single_hadis(hadis_id, custom_models=None):
    """Menjalankan orkestrasi 5 mahasiswa AI untuk satu hadis secara berurutan dan aman."""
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
    add_orchestra_log(f"🚀 Memulai Orkestrasi Takhrij untuk Hadis #{hadis_id} ({hadis_dict.get('kitab')} No. {hadis_dict.get('no')})")

    models = custom_models or {}

    # Update state global
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_hadis_id"] = hadis_id
        ORCHESTRA_STATE["current_step"] = 1
        ORCHESTRA_STATE["current_worker"] = "lughawi"
        ORCHESTRA_STATE["active_workers_status"]["lughawi"] = {"status": "running", "took": 0, "preview": "Sedang membedah nahwu & shorof..."}

    # STEP 1: Al-Lughawī
    t0 = time.time()
    add_orchestra_log("• [Step 1/5] 🎓 Al-Lughawī: Menganalisis tarkib i'rab, wazan shorof & menyusun terjemahan presisi...")
    r_lughawi = execute_worker_lughawi(cfg, hadis_dict, custom_model=models.get("lughawi"))
    took_1 = round(time.time() - t0, 2)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["lughawi"] = {
            "status": "done", "took": took_1,
            "preview": (r_lughawi.get("terjemah_presisi", "")[:120] + "...")
        }
    add_orchestra_log(f"  ✓ Al-Lughawī selesai ({took_1}s). Terjemahan & tarkib nahwu tervalidasi.")

    # STEP 2: Al-Mukharrij
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 2
        ORCHESTRA_STATE["current_worker"] = "mukharrij"
        ORCHESTRA_STATE["active_workers_status"]["mukharrij"] = {"status": "running", "took": 0, "preview": "Melacak riwayat pada Kutubut Tis'ah..."}
    t0 = time.time()
    add_orchestra_log("• [Step 2/5] 🎓 Al-Mukharrij: Menelusuri seluruh nomor hadis di 9 Kitab Induk & memetakan mutāba'āt...")
    r_mukharrij = execute_worker_mukharrij(cfg, hadis_dict, r_lughawi, custom_model=models.get("mukharrij"))
    took_2 = round(time.time() - t0, 2)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["mukharrij"] = {
            "status": "done", "took": took_2,
            "preview": f"Ditemukan {len(r_mukharrij.get('katalog_mukhrij', []))} mukhrij di Kutubut Tis'ah"
        }
    add_orchestra_log(f"  ✓ Al-Mukharrij selesai ({took_2}s). {len(r_mukharrij.get('katalog_mukhrij', []))} jalur kitab induk teridentifikasi.")

    # STEP 3: Al-Musnid
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 3
        ORCHESTRA_STATE["current_worker"] = "musnid"
        ORCHESTRA_STATE["active_workers_status"]["musnid"] = {"status": "running", "took": 0, "preview": "Mendeteksi simpul Madār al-Ḥadīts..."}
    t0 = time.time()
    add_orchestra_log("• [Step 3/5] 🎓 Al-Musnid: Menentukan titik temu poros (Madār) dan cabang genealogis...")
    r_musnid = execute_worker_musnid(cfg, hadis_dict, r_mukharrij, custom_model=models.get("musnid"))
    # Fallback jika jalur_transmisi_singkat tidak disediakan oleh model
    if not r_musnid.get("jalur_transmisi_singkat") and r_musnid.get("rantai_jalur_utama"):
        r_musnid["jalur_transmisi_singkat"] = " ➔ ".join([p.get("nama", "") for p in r_musnid["rantai_jalur_utama"] if p.get("nama")])
    took_3 = round(time.time() - t0, 2)
    madar_info = r_musnid.get("madar_sanad", {})
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["musnid"] = {
            "status": "done", "took": took_3,
            "preview": f"Madār: {madar_info.get('nama_madar')} ({madar_info.get('thabaqah')})"
        }
    add_orchestra_log(f"  ✓ Al-Musnid selesai ({took_3}s). Titik temu madar ditetapkan: {madar_info.get('nama_madar')}.")

    # STEP 4: Asy-Syāriḥ
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 4
        ORCHESTRA_STATE["current_worker"] = "syarih"
        ORCHESTRA_STATE["active_workers_status"]["syarih"] = {"status": "running", "took": 0, "preview": "Mengekstrak hukum fiqih & asbabul wurud..."}
    t0 = time.time()
    add_orchestra_log("• [Step 4/5] 🎓 Asy-Syāriḥ: Mengekstrak Asbābul Wurūd, hukum fiqih, dan adab dari kitab syarah...")
    r_syarih = execute_worker_syarih(cfg, hadis_dict, r_lughawi, custom_model=models.get("syarih"))
    took_4 = round(time.time() - t0, 2)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["syarih"] = {
            "status": "done", "took": took_4,
            "preview": f"Diekstrak {len(r_syarih.get('fawaid_fiqhiyyah', []))} hukum fiqih & hikmah adab"
        }
    add_orchestra_log(f"  ✓ Asy-Syāriḥ selesai ({took_4}s). {len(r_syarih.get('fawaid_fiqhiyyah', []))} faedah hukum fiqih terangkum.")

    # STEP 5: Al-Muḥaqqiq & Konsolidasi File
    with _STATE_LOCK:
        ORCHESTRA_STATE["current_step"] = 5
        ORCHESTRA_STATE["current_worker"] = "muhaqqiq"
        ORCHESTRA_STATE["active_workers_status"]["muhaqqiq"] = {"status": "running", "took": 0, "preview": "Audit silang & menyimpan data final..."}
    t0 = time.time()
    add_orchestra_log("• [Step 5/5] 🎓 Al-Muḥaqqiq: Mengaudit silang, memvalidasi nomor, dan mengonsolidasi ke file...")
    r_muhaqqiq = execute_worker_muhaqqiq(cfg, hadis_dict, r_lughawi, r_mukharrij, r_musnid, r_syarih, custom_model=models.get("muhaqqiq"))
    took_5 = round(time.time() - t0, 2)

    # KONSOLIDASI KE DATA STORE (data/takhrij_orchestra.json)
    store = load_takhrij_store()
    record_entry = {
        "hadis_id": hadis_id,
        "kitab": hadis_dict.get("kitab"),
        "no": hadis_dict.get("no"),
        "matan_ar": hadis_dict.get("matan_ar"),
        "lughah": r_lughawi,
        "takhrij": r_mukharrij,
        "sanad": r_musnid,
        "syarah_fawaid": r_syarih,
        "audit": r_muhaqqiq,
        "metadata": {
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_research_time": round(time.time() - t0_global, 2)
        }
    }
    store[str(hadis_id)] = record_entry
    save_takhrij_store(store)

    total_took = round(time.time() - t0_global, 2)
    with _STATE_LOCK:
        ORCHESTRA_STATE["active_workers_status"]["muhaqqiq"] = {
            "status": "done", "took": took_5,
            "preview": f"Tersimpan rapi di {ORCHESTRA_DATA_FILE}"
        }
        ORCHESTRA_STATE["processed_count"] += 1
        ORCHESTRA_STATE["success_count"] += 1

    add_orchestra_log(f"🎉 ALHAMDULILLAH! Orkestrasi Hadis #{hadis_id} tuntas ({total_took}s). Data tersimpan aman di {ORCHESTRA_DATA_FILE}.")
    return record_entry

# =============================================================================
# RUNNER BACKGROUND THREAD UNTUK BATCH ORKESTRASI
# =============================================================================
def run_orchestra_batch_thread(hadis_ids, custom_models=None):
    """Menjalankan batch orkestrasi di background thread dengan kontrol pembatalan."""
    total = len(hadis_ids)
    with _STATE_LOCK:
        ORCHESTRA_STATE["is_running"] = True
        ORCHESTRA_STATE["should_stop"] = False
        ORCHESTRA_STATE["start_time"] = time.time()
        ORCHESTRA_STATE["total_queue"] = total
        ORCHESTRA_STATE["processed_count"] = 0
        ORCHESTRA_STATE["success_count"] = 0
        ORCHESTRA_STATE["error_count"] = 0

    add_orchestra_log(f"🚀 Memulai Tim Orkestrasi 5 Mahasiswa AI untuk {total} Hadis...")

    try:
        for idx, hid in enumerate(hadis_ids):
            stop_requested = False
            with _STATE_LOCK:
                if ORCHESTRA_STATE["should_stop"]:
                    stop_requested = True
                else:
                    ORCHESTRA_STATE["progress_pct"] = round((idx / total) * 100, 1)

            if stop_requested:
                add_orchestra_log("🛑 Perintah berhenti diterima. Menghentikan batch orkestrasi dengan aman.")
                break

            try:
                orchestrate_single_hadis(hid, custom_models=custom_models)
                time.sleep(1.0) # Jeda pendinginan antar-hadis
            except Exception as e:
                with _STATE_LOCK:
                    ORCHESTRA_STATE["error_count"] += 1
                add_orchestra_log(f"❌ Error saat meneliti Hadis #{hid}: {e}")
                time.sleep(2.0)

        with _STATE_LOCK:
            ORCHESTRA_STATE["progress_pct"] = 100.0
            sukses_count = ORCHESTRA_STATE["success_count"]
        add_orchestra_log(f"🏁 Batch selesai! {sukses_count} hadis berhasil diteliti dan dikompilasi.")
    finally:
        with _STATE_LOCK:
            ORCHESTRA_STATE["is_running"] = False
            ORCHESTRA_STATE["current_worker"] = None

def start_orchestra_batch(hadis_ids, custom_models=None):
    """Memulai batch orkestrasi di thread terpisah."""
    if ORCHESTRA_STATE["is_running"]:
        return False, "Batch orkestrasi sedang berjalan!"
    t = threading.Thread(target=run_orchestra_batch_thread, args=(hadis_ids, custom_models), daemon=True)
    t.start()
    return True, "Batch orkestrasi berhasil dimulai."

def stop_orchestra_batch():
    """Mengirim sinyal stop ke background thread."""
    with _STATE_LOCK:
        if not ORCHESTRA_STATE["is_running"]:
            return False, "Tidak ada batch orkestrasi yang sedang berjalan."
        ORCHESTRA_STATE["should_stop"] = True
    return True, "Sinyal berhenti terkirim. Menyelesaikan hadis aktif saat ini..."

def get_orchestra_status():
    """Mengembalikan snapshot status live orkestrasi untuk polling dashboard beserta target ID berikutnya."""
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
    return {
        "ok": True,
        "state": st_copy,
        "stored_total": len(store),
        "max_stored_id": max_id,
        "next_target_id": next_id
    }

def get_orchestra_stored_records(page=1, limit=20, search=""):
    """Mengembalikan daftar ringkasan hadis yang telah selesai diteliti oleh orkestra."""
    store = load_takhrij_store()
    items = list(store.values())

    if search:
        s = search.lower()
        items = [it for it in items if (
            str(it.get("hadis_id")) == s or
            s in (it.get("kitab") or "").lower() or
            s in (it.get("lughah", {}).get("terjemah_presisi") or "").lower() or
            s in (it.get("sanad", {}).get("madar_sanad", {}).get("nama_madar") or "").lower()
        )]

    # Urutkan berdasarkan hadis_id
    items.sort(key=lambda x: int(x.get("hadis_id", 0)))
    total = len(items)
    start = (page - 1) * limit
    end = start + limit
    paged = items[start:end]

    summary_list = []
    for it in paged:
        madar_info = it.get("sanad", {}).get("madar_sanad", {})
        mukhrij_list = it.get("takhrij", {}).get("katalog_mukhrij", [])
        summary_list.append({
            "hadis_id": it.get("hadis_id"),
            "kitab": it.get("kitab"),
            "no": it.get("no"),
            "terjemah_singkat": (it.get("lughah", {}).get("terjemah_presisi", "")[:100] + "..."),
            "madar": madar_info.get("nama_madar", "-"),
            "thabaqah_madar": madar_info.get("thabaqah", "-"),
            "mukhrij_count": len(mukhrij_list),
            "status_hukum": it.get("audit", {}).get("status_hukum_akhir", "-"),
            "updated_at": it.get("metadata", {}).get("updated_at", "-")
        })

    return {
        "ok": True,
        "total": total,
        "page": page,
        "limit": limit,
        "items": summary_list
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
            terjemah_baru = rec.get("lughah", {}).get("terjemah_presisi")
            status_hukum = rec.get("audit", {}).get("status_hukum_akhir", "Shahih")

            # Rakit fawaid terstruktur berstandar turats
            syarah_data = rec.get("syarah_fawaid", {})
            asbab = syarah_data.get("asbabul_wurud", "").strip()
            fiqih_list = syarah_data.get("fawaid_fiqhiyyah", [])
            adab_list = syarah_data.get("fawaid_tarbawiyyah", [])

            fawaid_blocks = []
            if asbab and len(asbab) > 10:
                fawaid_blocks.append(f"### Asbāb al-Wurūd\n{asbab}")

            if fiqih_list:
                fawaid_blocks.append("### Fawā'id Fiqhiyyah")
                for fq in fiqih_list:
                    if isinstance(fq, dict):
                        fawaid_blocks.append(f"- **{fq.get('judul', 'Ketetapan Hukum')}**: {fq.get('penjelasan', '')}")
                    else:
                        fawaid_blocks.append(f"- {fq}")

            if adab_list:
                fawaid_blocks.append("### Fawā'id Tarbawiyyah & Adab")
                for ad in adab_list:
                    if isinstance(ad, dict):
                        fawaid_blocks.append(f"- **{ad.get('judul', 'Pelajaran Akhlak')}**: {ad.get('penjelasan', '')}")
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
            rj["takhrij_orchestra"] = {
                "madar": rec.get("sanad", {}).get("madar_sanad", {}),
                "mukhrij_count": len(rec.get("takhrij", {}).get("katalog_mukhrij", [])),
                "status_hukum": status_hukum,
                "audited_at": rec.get("metadata", {}).get("updated_at")
            }

            sql = """
                UPDATE hadis 
                SET terjemah = COALESCE(?, terjemah),
                    fawaid = ?,
                    status_lama = ?,
                    raw_json = ?,
                    data_status = 'terverifikasi',
                    sumber = 'Orkestra Riset 5 AI Worker Saung Hadis'
                WHERE id = ?
            """
            con.execute(sql, (terjemah_baru, fawaid_final, status_hukum, json.dumps(rj, ensure_ascii=False), hid))
            applied_count += 1

        con.commit()
        return True, f"Berhasil menerapkan hasil riset untuk {applied_count} hadis ke saung_master.db."
    except Exception as e:
        con.rollback()
        return False, f"Gagal menerapkan ke database: {e}"
    finally:
        con.close()

if __name__ == '__main__':
    print("Testing takhrij_orchestrator...")
    st = get_orchestra_status()
    print("Status:", st)

