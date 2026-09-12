#!/usr/bin/env python3
# =============================================================================
# pipeline/research_suite.py — Pusat Komando Tim Riset & Tahqiq Hadis AI
#
# Mengorganisir 6 Karyawan AI Khusus:
#   1. Al-Mutarjim  : Penerjemah & Transliterasi Baku Syariat (Mufrodat & Takaran)
#   2. Al-Mukharrij : Takhrij & Katalog Mukhrij (Kutubut Tis'ah, Mutaba'at, Syawahid)
#   3. Al-Musnid    : Arsitek Silsilah Sanad Multijalur (Madar al-Hadits & Graf)
#   4. Al-Mu'addil  : Validator Rijal & Jarh wa Ta'dil (Ittishal & Ulama Nuqqad)
#   5. Asy-Syarih   : Pakar Syarah & Fawa'id Ilmiah (Asbabul Wurud, Fiqih, Akhlak)
#   6. Al-Muhaqqiq  : Chief Auditor & Fact-Checker (Audit & Footnote Ilmiah Asli)
#
# Setiap pekerja menggunakan model 9router yang DIPILIH SENDIRI OLEH BOS.
# =============================================================================

import os, sys, json, time, sqlite3
from pipeline.ai_studio import load_config, save_config, call_ai, DB_PATH, ROOT

WORKER_DEFINITIONS = {
    "mutarjim": {
        "id": "mutarjim",
        "title": "Penerjemah & Transliterasi",
        "ar_title": "المترجم",
        "icon": "🌐",
        "desc": "Menerjemahkan matan hadis dengan transliterasi baku syariat, nama sahabat berdiakritik, mufrodat kunci, dan konversi takaran klasik (shā‘, mudd, dirham, dīnār).",
        "default_model": "Th/deepseek-v4.1-flash:free"
    },
    "mukharrij": {
        "id": "mukharrij",
        "title": "Takhrij & Katalog Mukhrij",
        "ar_title": "المخرِّج",
        "icon": "📚",
        "desc": "Menghimpun seluruh mukhrij (Bukhari, Muslim, Abu Dawud, dll.), mendeteksi jalur mutāba‘āt (penguat sejajar) dan syawāhid (makna serupa dari sahabat lain).",
        "default_model": "Th/deepseek-v4.1-flash:free"
    },
    "musnid": {
        "id": "musnid",
        "title": "Arsitek Silsilah Sanad Multijalur",
        "ar_title": "المسْنِد",
        "icon": "🧬",
        "desc": "Menemukan simpul titik temu perawi poros (Madār al-Ḥadīts) dan memetakan struktur graf percabangan transmisi multijalur.",
        "default_model": "Th/deepseek-v4.1-flash:free"
    },
    "rijal": {
        "id": "rijal",
        "title": "Validator Rijalul Hadits",
        "ar_title": "المعدِّل والجارح",
        "icon": "⚖️",
        "desc": "Memeriksa ketersambungan transmisi (ittishāl vs inqithā‘), membandingkan tahun wafat guru-murid, dan menarik kutipan penilaian ulama jarh wa ta'dil.",
        "default_model": "Kira/qwen3.8-flash-free"
    },
    "syarih": {
        "id": "syarih",
        "title": "Pakar Syarah & Fawa'id Ilmiah",
        "ar_title": "الشارح",
        "icon": "📖",
        "desc": "Mengekstrak Asbābul Wurūd, Fawa'id Fiqhiyyah (istimbath hukum), Fawa'id Tarbawiyyah/Akhlaqiyyah, dan Gharībul Hadīts bersumber dari kitab syarah induk.",
        "default_model": "Th/deepseek-v4.1-flash:free"
    },
    "auditor": {
        "id": "auditor",
        "title": "Chief Auditor & Anti-Halusinasi",
        "ar_title": "المحقِّق",
        "icon": "🕵️",
        "desc": "Menguji silang nomor hadis, nama kitab, keabsahan referensi, dan menyusun catatan kaki (footnote) akademik asli berstandar thurath.",
        "default_model": "Th/deepseek-v4.1-flash:free"
    }
}

def get_workers_config(cfg=None):
    if cfg is None:
        cfg = load_config()
    workers_cfg = cfg.get("workers", {})
    res = {}
    for wid, wdef in WORKER_DEFINITIONS.items():
        user_w = workers_cfg.get(wid, {})
        res[wid] = {
            "id": wid,
            "title": wdef["title"],
            "ar_title": wdef["ar_title"],
            "icon": wdef["icon"],
            "desc": wdef["desc"],
            "model": user_w.get("model") or cfg.get("default_model") or wdef["default_model"]
        }
    return res

def save_workers_config(workers_map):
    cfg = load_config()
    if "workers" not in cfg:
        cfg["workers"] = {}
    for wid, model_name in workers_map.items():
        if wid in WORKER_DEFINITIONS:
            if wid not in cfg["workers"]:
                cfg["workers"][wid] = {}
            cfg["workers"][wid]["model"] = model_name
    save_config(cfg)
    return get_workers_config(cfg)

def test_single_model(model_name):
    """Menguji apakah model yang dipilih Bos aktif dan merespons tanpa error di 9router."""
    cfg = load_config()
    t0 = time.time()
    try:
        messages = [
            {"role": "system", "content": "You are an API healthchecker. Reply with OK."},
            {"role": "user", "content": "ping"}
        ]
        res = call_ai(cfg, model_name, messages, max_tokens=10)
        took = round(time.time() - t0, 2)
        return {"ok": True, "model": model_name, "took": took, "reply": res[:30]}
    except Exception as e:
        took = round(time.time() - t0, 2)
        return {"ok": False, "model": model_name, "took": took, "error": str(e)}

# =============================================================================
# IMPLEMENTASI PEKERJA 1: AL-MUTARJIM (Penerjemah & Transliterasi Baku)
# =============================================================================
def run_worker_mutarjim(arabic_text, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["mutarjim"]["model"]
    
    prompt_system = """Kamu adalah pakar lughah Arab klasik dan muhaddith penerjemah Saung Hadis.
Tugasmu: Menerjemahkan matan hadis nabawi dengan standar keilmuan thurath tertinggi.

ATURAN PATEN WAJIB:
1. STANDARISASI TRANSLITERASI NAMA PERAWI, SAHABAT, DAN TOKOH:
   - Gunakan transliterasi Arab-Latin baku berdiakritik:
     * Madd: ā, ī, ū (contoh: ‘Abdullāh, Abū Bakr, ‘Umar bin al-Khaṭṭāb, ‘Ā’isyah, ‘Alī).
     * Konsonan: ‘Ayn (ع) = ‘, Hamzah (ء/أ) = ’, Ḥa (ح) = ḥ, Kh (خ) = kh, Dzal (ذ) = dh, Syin (ش) = sh, Shad (ص) = ṣ, Dhad (ض) = ḍ, Tha (ط) = ṭ, Zha (ظ) = ẓ, Qaf (ق) = q.
   - Dilarang tanpa diakritik untuk nama sahabat/perawi (contoh: "Abdullah bin Umar" HARUS "‘Abdullāh bin ‘Umar").
2. STANDARISASI ISTILAH SYARIAT & TAKARAN KLASIK:
   - Istilah syariat wajib baku: ‘Iddah, Niṣāb, Ghanīmah, Zakāt al-Fiṭr, Tayammum, ‘Awrah, Ghusl, dsb.
   - Cantumkan konversi ukuran klasik jika ada:
     * Shā‘ (صاع) = takaran 4 mudd (± 2,5 – 3,0 kg / ± 2,75 liter).
     * Mudd (مد) = cakupan dua telapak tangan dewasa (± 675 gram / ± 0,68 liter).
     * Dirham (درهم) = perak murni (± 2,975 gram).
     * Dīnār (دينار) = emas murni (± 4,25 gram 22-24 karat).
     * Wasaq (وسق) = 60 shā‘ (± 150 – 180 kg).

FORMAT OUTPUT:
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, dan berdiakritik rapi]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah Arab]** (*transliterasi*) : [Makna syar'i & konversi jika ada]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"Terjemahkan matan hadis berikut:\n\n{arabic_text}"}
    ]
    return call_ai(cfg, model, messages, max_tokens=2500)

# =============================================================================
# IMPLEMENTASI PEKERJA 2: AL-MUKHARRIJ (Takhrij & Katalog Mukhrij)
# =============================================================================
def run_worker_mukharrij(arabic_text, hadis_meta=None, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["mukharrij"]["model"]

    meta_context = ""
    if hadis_meta:
        meta_context = f"Konteks awal hadis di database: Kitab: {hadis_meta.get('kitab')}, No: {hadis_meta.get('no')}, Perawi utama: {hadis_meta.get('rawi')}\n"

    prompt_system = """Kamu adalah pakar Takhrij Hadits (Al-Mukharrij) Saung Hadis.
Tugasmu: Menelusuri mukhrij hadis (kitab-kitab induk yang mengeluarkan hadis ini), serta memetakan mutāba‘āt dan syawāhid.

ATURAN TAKHRIJ ILMIAH:
1. Sebutkan MUKHRIJ UTAMA di Kutubut Tis‘ah (Al-Bukhārī, Muslim, Abū Dāwud, At-Tirmidhī, An-Nasā’ī, Ibn Mājah, Aḥmad, Mālik, Ad-Dārimī).
2. Sebutkan nama Kitab Bab (misal: Kitāb al-Īmān, Bāb Su'āl Jibrīl) dan perkiraan nomor riwayatnya.
3. Bedakan antara:
   - Riwayat Sejajar (Mutāba‘ah): Murid lain dari guru yang sama.
   - Riwayat Penguat Sahabat Lain (Syāhid): Sahabat lain yang meriwayatkan makna serupa.
4. JANGAN PERNAH MENGARANG nomor riwayat atau nama kitab yang fiktif. Jika tidak pasti nomor persisnya, sebutkan nama kitab induknya saja.

FORMAT OUTPUT:
## Katalog Mukhrij (Kitab Induk Pencatat)
- **[Nama Mukhrij, misal: Al-Imām al-Bukhārī]**: [Nama Kitab, Bab, dan konteks periwayatan]
- ...

## Analisis Mutāba‘āt (Jalur Sejajar Guru)
- [Jelaskan perawi murid lain yang turut meriwayatkan dari guru yang sama]

## Analisis Syawāhid (Jalur Penguat Sahabat Lain)
- [Sebutkan jika ada sahabat lain yang meriwayatkan sabda dengan substansi semakna]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{meta_context}Lakukan takhrij komparatif lengkap untuk hadis ini:\n\n{arabic_text}"}
    ]
    return call_ai(cfg, model, messages, max_tokens=2500)

# =============================================================================
# IMPLEMENTASI PEKERJA 3: AL-MUSNID (Arsitek Silsilah Sanad Multijalur)
# =============================================================================
def run_worker_musnid(arabic_text, raw_sanad_text=None, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["musnid"]["model"]

    sanad_info = f"Teks Sanad Pembuka: {raw_sanad_text}\n" if raw_sanad_text else ""

    prompt_system = """Kamu adalah arsitek silsilah sanad hadis (Al-Musnid) Saung Hadis.
Tugasmu: Membedah transmisi rantai sanad multijalur, menemukan simpul titik temu perawi poros (Madār al-Ḥadīts), dan memetakan alur guru-ke-murid.

ATURAN ILMIAH SANAD:
1. Temukan Madār al-Ḥadīts (مدار الحديث): Yaitu perawi poros di mana beberapa jalur sanad bertemu (contoh: Az-Zuhrī, Qatādah, Nāfi‘, Yahyā bin Sa‘īd al-Anṣārī).
2. Petakan jalur rantai periwayatan dari Rasulullah ﷺ -> Sahabat -> Tabi'in -> Madar -> Thuruq Mukhrijin.
3. Buat bagan teks representasi pohon sanad multijalur yang jelas.

FORMAT OUTPUT:
## Titik Temu Sanad (Madār al-Ḥadīts)
- **Perawi Poros (Madār)**: [Nama Perawi Poros]
- **Tingkat Generasi (Thabaqah)**: [Tabi'in / Tabi'ut Tabi'in]
- **Peran**: [Uraian bagaimana sanad bercabang dari simpul ini]

## Bagan Silsilah Multijalur (Pohon Sanad)
```text
[Rasulullah ﷺ]
      │
[Nama Sahabat Periwayat Utama]
      │
[Nama Tabi'in]
      │
[MADAR: Nama Perawi Poros]
 ├── Jalur A: [Guru A] ──> [Imam Bukhari]
 ├── Jalur B: [Guru B] ──> [Imam Muslim]
 └── Jalur C: [Guru C] ──> [Imam Abu Dawud / Ahmad]
```

## Karakteristik Jalur Sanad
- [Uraian kekhasan sanad: apakah sanad 'ali (tinggi/sedikit perawi) atau nazil, serta kota pusat transmisi misal Madinah/Kufah/Basrah]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{sanad_info}Susun analisis silsilah sanad multijalur untuk hadis berikut:\n\n{arabic_text}"}
    ]
    return call_ai(cfg, model, messages, max_tokens=2500)

# =============================================================================
# IMPLEMENTASI PEKERJA 4: AL-MU'ADDIL (Validator Rijalul Hadits & Jarh wa Ta'dil)
# =============================================================================
def run_worker_rijal(arabic_text_or_sanad, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["rijal"]["model"]

    prompt_system = """Kamu adalah pakar Rijalul Hadits & Jarh wa Ta'dil Saung Hadis.
Tugasmu: Menguji kredibilitas para perawi di dalam sanad berdasarkan ketetapan para imam nuqqad (Yaḥyā bin Ma‘īn, Aḥmad bin Ḥanbal, Abū Ḥātim, Adz-Dzahabī, Ibn Ḥajar).

ATURAN PENELITIAN RIJAL:
1. Ulas para perawi kunci di rantai sanad (Sahabat, Tabi'in, dan perawi pusat).
2. Tentukan status martabat perawi: Tsiqah Tsabt (ثقة ثبت), Shaduq (صدوق), Dha'if (ضعيف), Mudallis, dsb.
3. Analisis Ketersambungan Sanad (Ittishāl al-Sanad):
   - Apakah murid bertemu langsung dengan guru (Simā‘ / Liqā’)?
   - Apakah ada indikasi terputus (Inqithā‘), mursal, atau tadlis?

FORMAT OUTPUT:
## Verifikasi Kredibilitas Perawi Kunci
1. **[Nama Perawi Berdiakritik]**
   - **Gelar & Thabaqah**: [Misal: Sahabat / Kibar at-Tabi'in]
   - **Penilaian Ulama (Ta'dil/Jarh)**: [Kutipan penilaian imam, misal: 'Tsiqah Hafizh' menurut Ibn Hajar]
   - **Tahun Wafat**: [Tahun H / M jika diketahui]

## Analisis Ketersambungan Rantai (Ittishāl)
- **Status Ketersambungan**: [Bersambung (Muttashil) / Ada Syubhat Tadlis / dsb.]
- **Catatan Bukti Pertemuan**: [Penjelasan apakah periwayatan dengan shighat sima' seperti Sami'tu / Haddatsana]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"Lakukan verifikasi rijalul hadits dan ketersambungan sanad berikut:\n\n{arabic_text_or_sanad}"}
    ]
    return call_ai(cfg, model, messages, max_tokens=2500)

# =============================================================================
# IMPLEMENTASI PEKERJA 5: ASY-SYARIH (Pakar Syarah & Fawa'id Ilmiah)
# =============================================================================
def run_worker_syarih(arabic_text, terjemahan_text=None, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["syarih"]["model"]

    terj_context = f"Terjemahan Acuan: {terjemahan_text}\n" if terjemahan_text else ""

    prompt_system = """Kamu adalah pakar Syarah Hadits dan Ushul Fiqih Saung Hadis.
Tugasmu: Mengekstrak asbabul wurud dan faedah ilmiah komprehensif dari kitab-kitab syarah induk thurath (seperti Fath al-Bari Ibn Hajar, Syarh Shahih Muslim an-Nawawi, Tuhfat al-Ahwadzi, 'Awn al-Ma'bud).

POIN SYARAH YANG WAJIB DIEKSTRAK:
1. Asbāb al-Wurūd (Konteks Sebab Turunnya Hadis): Latar belakang peristiwa saat Nabi ﷺ menyabdakannya.
2. Fawā'id Fiqhiyyah (Faedah Hukum Syariat): Kesimpulan hukum (wajib, sunnah, mubah, makruh, larangan/haram) dan istinbath ulama.
3. Fawā'id Tarbawiyyah & Akhlāqiyyah: Hikmah pembinaan adab, pembersihan jiwa, dan amalan praktis.
4. Gharīb al-Ḥadīts: Ulasan makna kata Arab klasik yang bermakna mendalam.

FORMAT OUTPUT:
## Asbāb al-Wurūd (Konteks Latar Belakang)
[Uraian konteks sejarah peristiwa sabda Nabi ﷺ jika ada riwayat pendukungnya, atau konteks umum pembicaraan]

## Fawā'id Fiqhiyyah (Ketentuan Hukum Syariat)
1. **[Nama Hukum/Kaidah]**: [Uraian istinbath hukum dari teks hadis]
2. ...

## Fawā'id Tarbawiyyah & Adab
1. **[Pelajaran Akhlak/Tazkiyah]**: [Penerapan dalam kehidupan seorang muslim]
2. ...

## Gharīb al-Ḥadīts (Kamus Lafadz Klasik)
- **[Kata]**: [Makna menurut pakar bahasa Arab thurath]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{terj_context}Ekstrak syarah dan fawa'id ilmiah untuk hadis berikut:\n\n{arabic_text}"}
    ]
    return call_ai(cfg, model, messages, max_tokens=2800)

# =============================================================================
# IMPLEMENTASI PEKERJA 6: AL-MUHAQQIQ (Chief Auditor & Footnote Generator)
# =============================================================================
def run_worker_auditor(arabic_text, gathered_reports, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["auditor"]["model"]

    prompt_system = """Kamu adalah Chief Auditor & Muhaqqiq Senior Saung Hadis.
Tugasmu: Mengaudit silang seluruh laporan pekerja (terjemahan, takhrij, sanad, rijal, syarah) untuk memverifikasi keakuratan fakta, membuang informasi ngasal/halusinasi, dan menyusun Catatan Kaki (Footnote) Akademik Asli.

ATURAN AUDIT ANTI-HALUSINASI:
1. Periksa apakah derajat kesahihan didukung oleh ulama mu'tabar (Bukhari, Muslim, At-Tirmidzi, Ad-Daruquthni, Al-Albani, Syu'aib al-Arna'uth).
2. Format catatan kaki layaknya footnote tesis/disertasi universitas Islam (Kitab, Penulis, Juz, Halaman, Nomor Hadis).
3. Jika ada keraguan atau kontradiksi jalur, catat secara jujur dalam "Catatan Tahqiq".

FORMAT OUTPUT:
## Status Derajat Akhir
- **Penetapan Hukum**: [Ṣaḥīḥ / Ḥasan / Ḍa‘īf / Mawḍū‘]
- **Ketetapan Para Ulama**:
  * [Imam A]: [Penilaian beserta letak riwayat]
  * [Imam B]: [Penilaian beserta letak riwayat]

## Catatan Kaki Ilmiah Resmi (Footnotes)
1. [Al-Imām al-Bukhārī, Aṣ-Ṣaḥīḥ, Kitāb ..., Bāb ..., No. ...]
2. [Al-Imām Muslim, Aṣ-Ṣaḥīḥ, Kitāb ..., Bāb ..., Juz ..., Hal. ..., No. ...]
3. [Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī, Fatḥ al-Bārī bi Syarḥ Ṣaḥīḥ al-Bukhārī, Juz ..., Hal. ..., Dār al-Ma‘rifah, Beirut]

## Catatan Verifikasi Auditor
- [Pernyataan auditor: Verifikasi selesai, data bebas dari halusinasi fiktif dan sinkron dengan Kutubut Tis'ah]
"""
    compiled_inputs = json.dumps(gathered_reports, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"Matan Hadis:\n{arabic_text}\n\nLaporan Pekerja Terdahulu:\n{compiled_inputs}\n\nLakukan audit final dan susun footnote akademik resmi."}
    ]
    return call_ai(cfg, model, messages, max_tokens=2500)

# =============================================================================
# PIPELINE ORCHESTRATOR (Menjalankan Seluruh / Sebagian Pekerja Sesuai Pilihan)
# =============================================================================
def run_research_pipeline(arabic_text, hadis_meta=None, active_workers=None, custom_models=None):
    cfg = load_config()
    workers_cfg = get_workers_config(cfg)
    
    if not active_workers:
        active_workers = ["mutarjim", "mukharrij", "musnid", "rijal", "syarih", "auditor"]
    
    results = {}
    reports_for_auditor = {}
    
    # 1. Al-Mutarjim
    if "mutarjim" in active_workers:
        m = (custom_models or {}).get("mutarjim") or workers_cfg["mutarjim"]["model"]
        t0 = time.time()
        try:
            res = run_worker_mutarjim(arabic_text, model=m)
            results["mutarjim"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
            reports_for_auditor["terjemahan"] = res
        except Exception as e:
            results["mutarjim"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    # 2. Al-Mukharrij
    if "mukharrij" in active_workers:
        m = (custom_models or {}).get("mukharrij") or workers_cfg["mukharrij"]["model"]
        t0 = time.time()
        try:
            res = run_worker_mukharrij(arabic_text, hadis_meta=hadis_meta, model=m)
            results["mukharrij"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
            reports_for_auditor["takhrij"] = res
        except Exception as e:
            results["mukharrij"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    # 3. Al-Musnid
    if "musnid" in active_workers:
        m = (custom_models or {}).get("musnid") or workers_cfg["musnid"]["model"]
        t0 = time.time()
        sanad_raw = (hadis_meta or {}).get("sanad_raw", "")
        try:
            res = run_worker_musnid(arabic_text, raw_sanad_text=sanad_raw, model=m)
            results["musnid"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
            reports_for_auditor["sanad_tree"] = res
        except Exception as e:
            results["musnid"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    # 4. Al-Mu'addil (Rijal)
    if "rijal" in active_workers:
        m = (custom_models or {}).get("rijal") or workers_cfg["rijal"]["model"]
        t0 = time.time()
        try:
            sanad_payload = (hadis_meta or {}).get("sanad_raw") or arabic_text
            res = run_worker_rijal(sanad_payload, model=m)
            results["rijal"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
            reports_for_auditor["rijal"] = res
        except Exception as e:
            results["rijal"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    # 5. Asy-Syarih
    if "syarih" in active_workers:
        m = (custom_models or {}).get("syarih") or workers_cfg["syarih"]["model"]
        t0 = time.time()
        terj_text = reports_for_auditor.get("terjemahan", "")
        try:
            res = run_worker_syarih(arabic_text, terjemahan_text=terj_text, model=m)
            results["syarih"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
            reports_for_auditor["syarah"] = res
        except Exception as e:
            results["syarih"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    # 6. Al-Muhaqqiq (Auditor)
    if "auditor" in active_workers:
        m = (custom_models or {}).get("auditor") or workers_cfg["auditor"]["model"]
        t0 = time.time()
        try:
            res = run_worker_auditor(arabic_text, reports_for_auditor, model=m)
            results["auditor"] = {"ok": True, "model": m, "took": round(time.time() - t0, 2), "output": res}
        except Exception as e:
            results["auditor"] = {"ok": False, "model": m, "took": round(time.time() - t0, 2), "error": str(e)}

    return results
