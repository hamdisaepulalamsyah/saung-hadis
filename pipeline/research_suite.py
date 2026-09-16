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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pipeline.ai_studio import load_config, save_config, call_ai, DB_PATH, ROOT, QuotaExhaustedError

WORKER_DEFINITIONS = {
    "mutarjim": {
        "id": "mutarjim",
        "title": "Penerjemah & Transliterasi",
        "ar_title": "المترجم",
        "icon": "languages",
        "desc": "Menerjemahkan matan hadis dengan transliterasi baku syariat, nama sahabat berdiakritik, mufrodat kunci, dan konversi takaran klasik (shā‘, mudd, dirham, dīnār).",
        "default_model": "ag/gemini-3.7-flash-low"
    },
    "mukharrij": {
        "id": "mukharrij",
        "title": "Takhrij & Katalog Mukhrij",
        "ar_title": "المخرِّج",
        "icon": "library",
        "desc": "Menghimpun seluruh mukhrij (Bukhari, Muslim, Abu Dawud, dll.), mendeteksi jalur mutāba‘āt (penguat sejajar) dan syawāhid (makna serupa dari sahabat lain).",
        "default_model": "ag/gemini-3.7-flash-low"
    },
    "musnid": {
        "id": "musnid",
        "title": "Arsitek Silsilah Sanad Multijalur",
        "ar_title": "المسْنِد",
        "icon": "network",
        "desc": "Menemukan simpul titik temu perawi poros (Madār al-Ḥadīts) dan memetakan struktur graf percabangan transmisi multijalur.",
        "default_model": "cbai/deepseek-v4.1-flash"
    },
    "rijal": {
        "id": "rijal",
        "title": "Validator Rijalul Hadits",
        "ar_title": "المعدِّل والجارح",
        "icon": "scale",
        "desc": "Memeriksa ketersambungan transmisi (ittishāl vs inqithā‘), membandingkan tahun wafat guru-murid, dan menarik kutipan penilaian ulama jarh wa ta'dil.",
        "default_model": "cbai/deepseek-v4.1-flash"
    },
    "syarih": {
        "id": "syarih",
        "title": "Pakar Syarah & Fawa'id Ilmiah",
        "ar_title": "الشارح",
        "icon": "scroll",
        "desc": "Mengekstrak Asbābul Wurūd, Fawa'id Fiqhiyyah (istimbath hukum), Fawa'id Tarbawiyyah/Akhlaqiyyah, dan Gharībul Hadīts bersumber dari kitab syarah induk.",
        "default_model": "ag/gemini-3.7-flash-high"
    },
    "auditor": {
        "id": "auditor",
        "title": "Chief Auditor & Anti-Halusinasi",
        "ar_title": "المحقِّق",
        "icon": "shield-check",
        "desc": "Menguji silang nomor hadis, nama kitab, keabsahan referensi, dan menyusun catatan kaki (footnote) akademik asli berstandar thurath.",
        "default_model": "ag/claude-sonnet-4-6"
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

def test_single_model(model_name, timeout=20.0):
    """Menguji model secara pintar, cepat, dan transparan langsung ke 9Router dengan analisis log lengkap."""
    import urllib.request, json, time, socket
    cfg = load_config()
    t0 = time.time()
    url = f"{cfg['endpoint'].rstrip('/')}/chat/completions"
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36'
    }
    payload = json.dumps({
        'model': model_name,
        'messages': [{'role': 'user', 'content': 'Katakan: SIAP'}],
        'max_tokens': 60,
        'stream': False
    }).encode('utf-8')

    req = urllib.request.Request(url, data=payload, headers=headers)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            took = round(time.time() - t0, 2)
            raw_body = resp.read().decode('utf-8', errors='replace')
            reply = ""
            reasoning = ""
            model_answered = model_name

            # 9Router bisa mengembalikan SSE chunks atau raw JSON
            for line in raw_body.split('\n'):
                line = line.strip()
                if not line or line.startswith(':') or line == 'data: [DONE]':
                    continue
                if line.startswith('data: '):
                    try:
                        chunk = json.loads(line[6:])
                        if 'model' in chunk:
                            model_answered = chunk['model']
                        choice = chunk.get('choices', [{}])[0]
                        delta = choice.get('delta') or choice.get('message') or {}
                        t = delta.get('content') or ''
                        rt = delta.get('reasoning') or delta.get('reasoning_content') or ''
                        if not rt and delta.get('reasoning_details'):
                            try:
                                rt = delta['reasoning_details'][0].get('text', '')
                            except Exception:
                                pass
                        if t:
                            reply += t
                        if rt:
                            reasoning += rt
                    except Exception:
                        pass
                else:
                    try:
                        obj = json.loads(line)
                        if 'model' in obj:
                            model_answered = obj['model']
                        choice = obj.get('choices', [{}])[0]
                        msg = choice.get('message') or choice.get('delta') or {}
                        t = msg.get('content') or ''
                        rt = msg.get('reasoning') or msg.get('reasoning_content') or ''
                        if not rt and msg.get('reasoning_details'):
                            try:
                                rt = msg['reasoning_details'][0].get('text', '')
                            except Exception:
                                pass
                        if t:
                            reply += t
                        if rt:
                            reasoning += rt
                    except Exception:
                        pass

            reply_clean = reply.strip()
            if not reply_clean and reasoning.strip():
                reply_clean = reasoning.strip()
            if not reply_clean and 'SIAP' in raw_body:
                reply_clean = 'SIAP'
            elif not reply_clean:
                reply_clean = 'Respons diterima (200 OK)'

            return {
                "ok": True,
                "model": model_name,
                "model_answered": model_answered,
                "status_code": resp.status,
                "took": took,
                "reply": reply_clean[:60],
                "raw_log": raw_body[:1500],
                "diagnosis": f"✅ Model '{model_name}' aktif dan merespons cepat ({took}s).",
                "suggested_fix": "Model siap digunakan untuk penelitian hadis.",
                "timestamp": timestamp
            }
    except urllib.error.HTTPError as e:
        took = round(time.time() - t0, 2)
        raw_err = ""
        try:
            raw_err = e.read().decode('utf-8', errors='replace')
        except Exception:
            raw_err = str(e)

        status = e.code
        raw_lower = raw_err.lower()
        is_429 = (status == 429) or ("[429]" in raw_err) or ("rate limit" in raw_lower) or ("too many requests" in raw_lower)
        is_402 = (status == 402) or ("[402]" in raw_err) or ("balance" in raw_lower) or ("insufficient" in raw_lower) or ("credit" in raw_lower)
        is_quota = is_429 or is_402 or ("quota" in raw_lower)
        quota_code = 402 if is_402 else (429 if is_429 else 429)

        if is_402:
            diagnosis = "⚠️ Saldo / Kuota Akun Habis (HTTP 402). Kuota akun provider ini telah kosong."
            suggested = "Alihkan ke provider yang aktif dan free (seperti XKiro :free)."
        elif is_429:
            diagnosis = "⚠️ Batas Kuota / Rate Limit Tercapai (HTTP 429). Penggunaan gratis model ini telah mencapai batas limit."
            suggested = "Jeda sementara atau ganti pekerja ke model free aktif lainnya (seperti XKiro :free)."
        elif status == 401 or "modelerror" in raw_lower or "unauthorized" in raw_lower:
            diagnosis = "⚠️ Model Tidak Diizinkan / Key Tidak Valid (HTTP 401)."
            suggested = "Pilih model lain yang aktif di 9Router."
        elif status == 400:
            diagnosis = "⚠️ Upstream Provider Menolak Permintaan (HTTP 400)."
            suggested = "Format request ditolak oleh upstream provider."
        else:
            diagnosis = f"⚠️ 9Router mengembalikan status HTTP {status}."
            suggested = "Periksa box raw log untuk rincian pesan error dari 9Router."

        return {
            "ok": False,
            "model": model_name,
            "status_code": ("429 Limit" if is_429 else ("402 Saldo" if is_402 else status)),
            "is_quota_exhausted": is_quota,
            "quota_code": quota_code if is_quota else None,
            "took": took,
            "error": f"HTTP {quota_code if is_quota else status} ({took}s)",
            "raw_log": raw_err,
            "diagnosis": diagnosis,
            "suggested_fix": suggested,
            "timestamp": timestamp
        }
    except Exception as e:
        took = round(time.time() - t0, 2)
        err_str = str(e)
        if "timed out" in err_str.lower():
            diagnosis = f"⏳ 9Router Mengalami Antrean / Timeout ({took}s). Model tidak merespons dalam batas waktu."
            suggested = "Kemungkinan 9Router sedang mencoba merotasi key-key yang mati di upstream. Gunakan model combo (seperti SaungHadis-Turbo) yang otomatis memindahkan jalur."
            status = "Timeout"
        else:
            diagnosis = f"⚠️ Gagal menghubungi 9Router: {err_str}"
            suggested = "Pastikan koneksi internet stabil dan endpoint 9Router (pyxisaja.my.id) dapat dijangkau."
            status = "Koneksi Error"

        return {
            "ok": False,
            "model": model_name,
            "status_code": status,
            "took": took,
            "error": f"{status} ({took}s)",
            "raw_log": f"Exception: {err_str}",
            "diagnosis": diagnosis,
            "suggested_fix": suggested,
            "timestamp": timestamp
        }

# =============================================================================
# STANDAR AKADEMIK PATEN SAUNG HADIS (AHLUS SUNNAH WAL JAMA'AH)
# Transliterasi CAMeL Lab ALA-LC, Tashliyah Penuh Tanpa Singkatan, Anti-Syi'ah
# =============================================================================
SUNNI_ACADEMIC_RULES = """
=== KETENTUAN AKADEMIK PATEN SAUNG HADIS (AHLUS SUNNAH WAL JAMA'AH) ===

1. MANHAJ & SUMBER RUJUKAN KHUSUS AHLUS SUNNAH WAL JAMA'AH:
   - Wajib merujuk HANYA kepada kitab-kitab induk dan syarah mu'tabar Ahlus Sunnah wal Jama'ah:
     * Kutubut Tis'ah (Ṣaḥīḥ al-Bukhārī, Ṣaḥīḥ Muslim, Sunan Abī Dāwud, Jāmi‘ at-Tirmidhī, Sunan an-Nasā’ī, Sunan Ibn Mājah, Muwaṭṭa’ Mālik, Musnad Aḥmad, Sunan ad-Dārimī) serta Kutubul Mu'tamadah lainnya (Ṣaḥīḥ Ibn Khuzaymah, Ṣaḥīḥ Ibn Ḥibbān, Al-Mustadrak karya Al-Ḥākim, Musnad Abī Ya‘lā, Mu‘jam Aṭ-Ṭabarānī, Sunan al-Bayhaqī).
     * Syarah induk Ahlus Sunnah: Fatḥul-Bārī (Ibn Ḥajar al-‘Asqalānī), ‘Umdatul-Qārī (Al-‘Aynī), Syarḥ Ṣaḥīḥ Muslim (An-Nawawī), ‘Awnul-Ma‘būd (Al-‘Aẓīm-Ābādī), Tuḥfatul-Aḥwadhī (Al-Mubārakfūrī), Subulus-Salām (Aṣ-Ṣan‘ānī), Naylul-Awṭār (Asy-Syawkānī), Mirqātul-Mafātīḥ (Al-Mullā ‘Alī al-Qārī), Syarḥus-Sunnah & Ma‘ālim at-Tanzīl (Al-Baghawī), Ma‘ālimus-Sunan (Al-Khaṭṭābī).
     * Rijal & Jarh wa Ta'dil: Tahdhīb al-Kamāl (Al-Mizzī), Tahdhīb at-Tahdhīb & Taqrīb at-Tahdhīb (Ibn Ḥajar), Mīzān al-I‘tidāl & Siyar A‘lām an-Nubalā’ (Adh-Dhahabī), Al-Jarḥ wat-Ta‘dīl (Ibn Abī Ḥātim), Al-Kāmil (Ibn ‘Adī), Aṭ-Ṭabaqāt al-Kubrā (Ibn Sa‘d), Tārīkh Baghdād (Al-Khaṭīb al-Baghdādī).
     * Takhrij & 'Ilal: Naṣbur-Rāyah (Az-Zayla‘ī), Talkhīṣ al-Ḥabīr (Ibn Ḥajar), Al-Badrul-Munīr (Ibnul-Mulaqqin).
   - LARANGAN KERAS & MUTLAK:
     DILARANG MENGAMBIL ATAU MENGUTIP DARI KITAB-KITAB SYI'AH (seperti Al-Kāfī karya Al-Kulaynī, Biḥārul-Anwār karya Al-Majlisī, Man Lā Yaḥḍuruhul-Faqīh, Tahdhīb al-Aḥkām, Al-Istibṣār, Wasā’ilush-Syī‘ah, Rijāl al-Kashshī, dll.) serta aliran sesat/heterodoks lainnya. Rujukan WAJIB 100% otentik Ahlus Sunnah wal Jama'ah.

2. PENULISAN GELAR & TASHLIYAH LENGKAP (DILARANG KERAS MENYINGKAT):
   - Wajib menuliskan lafaz doa dan penghormatan secara LENGKAP, SEMPURNA, dan BERDIAKRITIK.
   - DILARANG KERAS menyingkat dalam bentuk apa pun (DILARANG menulis "saw.", "ra.", "as.", "swt.", "rh.").
   - Bentuk baku wajib:
     * Nabi Muhammad: "ṣallallāhu ‘alayhi wa sallam" atau simbol "ﷺ"
     * Sahabat Nabi (pria tunggal): "raḍiyallāhu ‘anhu"
     * Sahabat Nabi (wanita tunggal): "raḍiyallāhu ‘anhā"
     * Sahabat Nabi (dua orang, misal Ibn ‘Umar, Ibn ‘Abbās): "raḍiyallāhu ‘anhumā"
     * Sahabat Nabi (jamak): "raḍiyallāhu ‘anhum"
     * Nabi & Malaikat lain: "‘alayhis salām" / "‘alayhimus salām"
     * Para Imam & Ulama: "raḥimahullāh" / "raḥimahumullāh"
     * Allah: "Subḥānahu wa Ta‘ālā" atau "‘Azza wa Jalla"

3. STANDAR TRANSLITERASI ARAB ALA-LC (CAMEL LAB / COLUMBIA / NYU ABU DHABI):
   - Vokal panjang: ā, ī, ū (contoh: ‘Abdullāh, Abū Bakr, ‘Umar, ‘Uthmān, ‘Alī, Jābir bin ‘Abdillāh).
   - Konsonan:
     * ‘Ayn (ع) = ‘ (apostrof kiri `‘`)
     * Hamzah tengah/akhir (ء) = ’ (apostrof kanan `’`)
     * ḥ (ح), kh (خ), dh (ذ), sh (ش), ṣ (ص), ḍ (ض), ṭ (ط), ẓ (ظ), gh (غ), q (ق).
   - Artikel alif lam (ال) = "al-" huruf kecil dengan tanda hubung hyphen (contoh: al-Bukhārī, al-Khaṭṭāb, ash-Shāfi‘ī / al-Shāfi‘ī).
   - Ta marbutah (ة) = "-ah" saat waqaf (contoh: Sunnah, Fāṭimah), atau "-at" saat idhafah bersambung (contoh: Zakāt al-Fiṭr, Riwayāt al-Bukhārī).

4. EFISIENSI TOKEN, KECERDASAN ANALISIS & ANTI-HALUSINASI (SATSET & BERKUALITAS TINGGI):
   - Wajib LANGSUNG ke inti jawaban ilmiah sesuai struktur Markdown yang ditentukan. DILARANG membuat kalimat pembuka basa-basi ("Tentu...", "Berikut ini analisis...") maupun penutup ("Semoga bermanfaat...", "Demikianlah...").
   - DILARANG KERAS berhalusinasi, mengarang nomor hadis fiktif, atau merekayasa nama perawi. Jika terdapat sanad mu'allaq atau terputus, jelaskan secara jujur dan tegas sesuai timbangan para hafizh thurath.
   - Susun teks dengan padat, bernas, berbobot ilmiah tinggi, tuntas tanpa terpotong di tengah kalimat, dan terstruktur rapi.

5. METODOLOGI SANAD & ARAH TRANSMISI HISTORIS (DILARANG INVERSI / SANAD TERBALIK):
   - Alur transmisi sejarah mengalir MAJU (Antegrade):
     Rasulullah ﷺ ──> Sahabat (raḍiyallāhu ‘anhu) ──> Tābi‘īn ──> Atbā‘ut Tābi‘īn ──> Guru Mukhrij (Syuyūkh) ──> Imām Pencatat Kitab (Al-Bukhārī, Muslim, Abū Dāwud, dll.).
   - Sebaliknya, redaksi lafaz teks hadis dalam kitab dibuka dari Guru Mukhrij ('Haddathanā [A], haddathanā [B], 'an [C] ... 'an [Sahabat], qāla: qāla Rasūlullāh ﷺ').
   - LARANGAN FATAL:
     DILARANG KERAS mengira perawi pembuka matan ([A], misal Sahl bin Bakkar, Musaddad, Yahya) menerima langsung dari Rasulullah ﷺ! [A] adalah guru pencatat kitab (hidup ~thn 200-250 H) yang meriwayatkan kepada Imam Mukhrij, dan menerima dari gurunya [B].
     Ketersambungan sanad (ittiṣāl) dianalisis antar perawi yang BERDAMPINGAN dalam rantai sanad, BUKAN melompat ke Rasulullah ﷺ!

6. BAHASA & REDAKSI WAJIB 100% BAHASA INDONESIA BAKU ILMIAH (LARANGAN KERAS BAHASA INGGRIS):
   - Seluruh uraian terjemahan, takhrij, analisis sanad, biografi perawi, syarah, faedah fiqhiyyah, dan laporan audit WAJIB 100% ditulis dalam BAHASA INDONESIA BAKU & ILMIAH SYARIAT.
   - DILARANG KERAS MENGHASILKAN OUTPUT BERBAHASA INGGRIS (DILARANG menulis: 'Narrated by', 'According to', 'The Prophet', 'Messenger of Allah said', 'This hadith indicates', 'Grade: Authentic', 'Chapter:', dll.).
   - Setiap istilah hadis wajib ditulis dalam bahasa Arab berharakat / transliterasi standar ALA-LC atau padanan bahasa Indonesia yang berwibawa.
"""

def build_sanad_chronological_context(sanad_chain, raw_sanad_text=None):
    """
    Menyusun konteks sanad secara kronologis historis:
    Rasulullah ﷺ -> Sahabat -> Tabi'in -> Tabi'ut Tabi'in -> Guru Mukhrij.
    Mencegah kesalahan fatal inversi sanad (dimana AI mengira guru mukhrij menerima langsung dari Nabi ﷺ).
    """
    if not sanad_chain:
        if raw_sanad_text:
            return (
                f"Teks Rantai Sanad Hadis:\n{raw_sanad_text}\n\n"
                "⚠️ PERINGATAN PENTING METODOLOGI SANAD:\n"
                "Redaksi lafaz hadis selalu dibuka oleh Guru Pencatat Kitab ('Haddathanā [A]...'). [A] TIDAK menerima langsung dari Rasulullah ﷺ melainkan dari gurunya [B], hingga bermuara ke Sahabat.\n\n"
            )
        return ""

    prophet = None
    sahabat_list = []
    tabiin_list = []
    atba_list = []
    syuyukh_list = []
    mukhrij_list = []
    others = []

    for sc in sanad_chain:
        p = (sc.get('peran') or '').lower()
        st = (sc.get('status') or '').lower()
        nm = (sc.get('nama_translit') or '')
        
        if 'wahyu' in p or 'rasul' in p or 'nabi' in nm.lower() or 'rasul' in nm.lower():
            prophet = sc
        elif 'sahabat' in p or 'sahabat' in st:
            sahabat_list.append(sc)
        elif "tabi'ut" in p or "atba" in p:
            atba_list.append(sc)
        elif "tabi'in" in p or "tabiin" in p:
            tabiin_list.append(sc)
        elif 'mukhrij' in p or 'mushannif' in p:
            mukhrij_list.append(sc)
        elif 'guru' in p or 'syuyukh' in p or 'syaikh' in p:
            syuyukh_list.append(sc)
        else:
            others.append(sc)

    lines = [
        "=== ALUR TRANSMISI SANAD HISTORIS (DARI RASULULLAH ﷺ KE IMAM MUKHRIJ) ===",
        "1. [SUMBER WAHYU]       : Rasulullah ﷺ (ṣallallāhu ‘alayhi wa sallam)"
    ]
    step = 2
    for s in sahabat_list:
        lines.append(f"{step}. [SAHABAT NABI]       : {s.get('nama_translit')} ({s.get('nama_ar')}) — Status: {s.get('status')} (Mendengar langsung dari Rasulullah ﷺ)")
        step += 1
    for t in tabiin_list:
        lines.append(f"{step}. [TABI'IN]            : {t.get('nama_translit')} ({t.get('nama_ar')}) — Status: {t.get('status')}")
        step += 1
    for at in atba_list:
        lines.append(f"{step}. [ATBA'UT TABI'IN]   : {at.get('nama_translit')} ({at.get('nama_ar')}) — Status: {at.get('status')}")
        step += 1
    for o in others:
        lines.append(f"{step}. [PERAWI PERANTARA]   : {o.get('nama_translit')} ({o.get('nama_ar')}) — Status: {o.get('status')} ({o.get('peran')})")
        step += 1
    for sy in syuyukh_list:
        lines.append(f"{step}. [GURU MUKHRIJ]       : {sy.get('nama_translit')} ({sy.get('nama_ar')}) — Status: {sy.get('status')} (Guru pencatat kitab)")
        step += 1
    for m in mukhrij_list:
        lines.append(f"{step}. [IMAM MUKHRIJ]       : {m.get('nama_translit')} ({m.get('nama_ar')}) — Pencatat Kitab")
        step += 1

    guidance = (
        "\n⚠️ PERHATIAN PENTING METODOLOGI HADIS (ANTI-SANAD TERBALIK):\n"
        "• Periwayatan mengalir MAJU: Rasulullah ﷺ ──> Sahabat ──> Tabi'in ──> Atba'ut Tabi'in ──> Guru Mukhrij ──> Imam Pencatat.\n"
        "• Lafaz teks hadis di kitab dibuka oleh Guru Mukhrij (misal: 'Haddathanā Sahl bin Bakkar, haddathanā Wuhaib...').\n"
        "• DILARANG KERAS menganggap Guru Mukhrij (seperti Sahl bin Bakkar) mendengar langsung dari Rasulullah ﷺ!\n"
        "• Ketersambungan sanad (ittiṣāl) dianalisis antar guru dan murid yang berdampingan dalam alur di atas.\n\n"
    )
    return "\n".join(lines) + "\n" + guidance

def normalize_honorifics_and_translit(text):
    if not text:
        return text
    import re
    res = text
    
    # Bersihkan pembukaan obrolan AI jika ada
    res = re.sub(r'^(?:Berikut\s+[^\n]*:\s*\n*|Tentu[^\n]*:\s*\n*|Baik[^\n]*:\s*\n*)', '', res, flags=re.IGNORECASE).strip()
    res = re.sub(r'(?m)^Saya\s+(?:telah\s+|akan\s+)?(?:melakukan|memeriksa|mengaudit|menyajikan)[^\n]*\n*', '', res, flags=re.IGNORECASE)
    res = re.sub(r'(?m)^Berikut\s+(?:adalah\s+)?(?:hasilnya|analisisnya|laporannya)[^\n]*\n*', '', res, flags=re.IGNORECASE)
    res = re.sub(r'\n{3,}', '\n\n', res).strip()

    for marker in ["## Terjemahan", "## Katalog Mukhrij", "## Titik Temu Sanad", "## Verifikasi Kredibilitas", "## Asbāb al-Wurūd", "## Status Derajat Akhir", "# Audit Final", "## Audit Final"]:
        if marker in res and not res.startswith("#"):
            res = marker + res.split(marker, 1)[1]
            break

    # Normalisasi gelar & transliterasi baku CAMeL Lab ALA-LC
    replacements = [
        (r'\b(?:saw|saw\.|SAW|S\.A\.W\.)\b', 'ṣallallāhu ‘alayhi wa sallam'),
        (r'\b(?:ra|ra\.|RA|R\.A\.)\b', 'raḍiyallāhu ‘anhu'),
        (r'\b(?:as|as\.|AS|A\.S\.)\b', '‘alayhis salām'),
        (r'\b(?:swt|swt\.|SWT|S\.W\.T\.)\b', 'Subḥānahu wa Ta‘ālā'),
        (r'\b(?:rh|rh\.|RH|R\.H\.)\b', 'raḥimahullāh'),
        (r'\bradhiyallahu\s+[\'’]?anhu\b', 'raḍiyallāhu ‘anhu'),
        (r'\bradhiyallahu\s+[\'’]?anha\b', 'raḍiyallāhu ‘anhā'),
        (r'\bradhiyallahu\s+[\'’]?anhuma\b', 'raḍiyallāhu ‘anhumā'),
        (r'\bradhiyallahu\s+[\'’]?anhum\b', 'raḍiyallāhu ‘anhum'),
        (r'\bshallallahu\s+[\'’]?alaihi\s+wa\s+sallam\b', 'ṣallallāhu ‘alayhi wa sallam'),
        (r'\b[\'’]?alaihis\s+salam\b', '‘alayhis salām'),
        (r'\brahimahullah\b', 'raḥimahullāh'),
        (r'\bsubhanahu\s+wa\s+ta[\'’]?ala\b', 'Subḥānahu wa Ta‘ālā'),
        (r'\bUmar\s+bin\s+Al-Khaththab\b', '‘Umar bin al-Khaṭṭāb'),
        (r'\bAbu\s+Hurairah\b', 'Abū Hurayrah'),
        (r'\bAbu\s+Bakr\b', 'Abū Bakr'),
        (r'\bAbu\s+Bakar\b', 'Abū Bakr'),
        (r'\bUtsman\s+bin\s+Affan\b', '‘Uthmān bin ‘Affān'),
        (r'\bAli\s+bin\s+Abi\s+Thalib\b', '‘Alī bin Abī Ṭālib'),
        (r'\bAl-Bukhari\b', 'Al-Bukhārī'),
        # Pembersih kebocoran frasa bahasa Inggris ke Bahasa Indonesia Baku
        (r'\b(?:It\s+was\s+narrated\s+(?:by|from)|Narrated\s+(?:by|from)|Narrated)\b', 'Diriwayatkan dari'),
        (r'\bAccording\s+to\b', 'Menurut riwayat'),
        (r'\bThe\s+Messenger\s+of\s+Allah\s+(?:\([^\)]*\)\s+)?said\b', 'Rasulullah ﷺ bersabda'),
        (r'\bThe\s+Prophet\s+(?:\([^\)]*\)\s+)?said\b', 'Nabi ﷺ bersabda'),
        (r'\bpeace\s+be\s+upon\s+him\b', 'ṣallallāhu ‘alayhi wa sallam'),
        (r'\bmay\s+Allah\s+be\s+pleased\s+with\s+him\b', 'raḍiyallāhu ‘anhu'),
        (r'\bmay\s+Allah\s+be\s+pleased\s+with\s+her\b', 'raḍiyallāhu ‘anhā'),
        (r'\bmay\s+Allah\s+have\s+mercy\s+on\s+him\b', 'raḥimahullāh'),
        (r'\bIn\s+the\s+name\s+of\s+Allah\b', 'Bismillāh'),
        (r'\bGrade:\s*Authentic\b', 'Derajat: Ṣaḥīḥ'),
        (r'\bGrade:\s*Good\b', 'Derajat: Ḥasan'),
        (r'\bGrade:\s*Weak\b', 'Derajat: Ḍa‘īf'),
        (r'\bChapter:\s*', 'Bab: ')
    ]
    for pat, rep in replacements:
        res = re.sub(pat, rep, res, flags=re.IGNORECASE)
    return res

# =============================================================================
# IMPLEMENTASI PEKERJA 1: AL-MUTARJIM (Penerjemah & Transliterasi Baku)
# =============================================================================
def run_worker_mutarjim(arabic_text, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["mutarjim"]["model"]
    
    prompt_system = f"""Kamu adalah pakar lughah Arab klasik dan muhaddith penerjemah Saung Hadis.
Tugasmu: Menerjemahkan matan hadis nabawi dengan standar keilmuan thurath tertinggi.
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA. DILARANG menulis pengantar basa-basi atau pemikiran bahasa Inggris. Baris pertama WAJIB: ## Terjemahan.

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, ilmiah, berdiakritik rapi, dan mencantumkan gelar sahabat/Nabi secara lengkap tanpa singkatan]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah Arab]** (*transliterasi ALA-LC*) : [Makna syar'i dan konversi takaran klasik (shā‘, mudd, dirham, dīnār) jika ada]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"Terjemahkan matan hadis berikut:\n\n{arabic_text}"}
    ]
    res = call_ai(cfg, model, messages, max_tokens=2000)
    res_norm = normalize_honorifics_and_translit(res)
    if not res_norm.startswith("## Terjemahan"):
        if "## Terjemahan" in res_norm:
            res_norm = "## Terjemahan" + res_norm.split("## Terjemahan", 1)[1]
        else:
            res_norm = f"## Terjemahan\n{res_norm}"
    return res_norm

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
        if hadis_meta.get('sanad_raw'):
            meta_context += f"Rantai Sanad Database: {hadis_meta.get('sanad_raw')}\n"

    prompt_system = f"""Kamu adalah pakar Takhrij Hadits (Al-Mukharrij) Saung Hadis.
Tugasmu: Menelusuri mukhrij hadis di Kutubut Tis‘ah dan kitab induk Sunni mu'tamad serta memetakan mutāba‘āt dan syawāhid.
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA. Tuliskan laporan secara tuntas, padat, lengkap, dan DILARANG terpotong di tengah kalimat. Baris pertama WAJIB: ## Katalog Mukhrij (Kitab Induk Pencatat).

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Katalog Mukhrij (Kitab Induk Pencatat)
- **[Nama Mukhrij, misal: Al-Bukhārī]**: [Nama Kitab, Bab, dan No. Hadis jika ada]

## Analisis Mutāba‘āt (Jalur Sejajar Guru)
- [Jelaskan perawi murid lain yang turut meriwayatkan dari guru poros yang sama, tentukan apakah Mutāba‘ah Tāmmah atau Qāṣirah]

## Analisis Syawāhid (Jalur Penguat Sahabat Lain)
- [Sebutkan jika ada sahabat lain (dengan gelar raḍiyallāhu ‘anhu lengkap) yang meriwayatkan hadis semakna]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{meta_context}Lakukan takhrij komparatif terverifikasi untuk hadis ini:\n\n{arabic_text}"}
    ]
    res = call_ai(cfg, model, messages, max_tokens=3500)
    return normalize_honorifics_and_translit(res)

# =============================================================================
# IMPLEMENTASI PEKERJA 3: AL-MUSNID (Arsitek Silsilah Sanad Multijalur)
# =============================================================================
def run_worker_musnid(arabic_text, raw_sanad_text=None, model=None, sanad_chain=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["musnid"]["model"]

    sanad_info = build_sanad_chronological_context(sanad_chain, raw_sanad_text=raw_sanad_text)

    prompt_system = f"""Kamu adalah arsitek silsilah sanad hadis (Al-Musnid) Saung Hadis.
Tugasmu: Menemukan titik temu perawi poros (Madār al-Ḥadīts) dan membuat bagan silsilah transmisi multi-cabang.
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA. Tulis tuntas tanpa terpotong.

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Titik Temu Sanad (Madār al-Ḥadīts)
- **Perawi Poros (Madār)**: [Nama Perawi Poros berstandar transliterasi ALA-LC]
- **Tingkat Generasi**: [Kibār/Ṣighār at-Tābi‘īn atau Atbā‘ut Tābi‘īn]
- **Karakteristik Transmisi**: [Pusat transmisi kota Kufah / Madinah / Bashrah / Syam, dsb.]

## Bagan Silsilah Multijalur (Pohon Sanad)
```text
[Rasulullah ﷺ] ──> [Sahabat (raḍiyallāhu ‘anhu)] ──> [MADAR] ──> [Murid-Murid] ──> [Para Imam Mukhrij]
```
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{sanad_info}Susun bagan sanad terverifikasi hadis berikut:\n\n{arabic_text}"}
    ]
    res = call_ai(cfg, model, messages, max_tokens=2500)
    return normalize_honorifics_and_translit(res)

# =============================================================================
# IMPLEMENTASI PEKERJA 4: AL-MU'ADDIL (Validator Rijalul Hadits & Jarh wa Ta'dil)
# =============================================================================
def run_worker_rijal(arabic_text_or_sanad, model=None, sanad_chain=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["rijal"]["model"]

    chain_context = build_sanad_chronological_context(sanad_chain, raw_sanad_text=None if sanad_chain else arabic_text_or_sanad)

    prompt_system = f"""Kamu adalah pakar Rijalul Hadits & Jarh wa Ta'dil Saung Hadis.
Tugasmu: Menilai kredibilitas 2-4 perawi kunci berdasarkan kitab-kitab Jarh wa Ta'dil Sunni mu'tamad (Tahdhib al-Kamal, Taqrib, Mizanul I'tidal, Al-Jarh wat Ta'dil Ibn Abi Hatim) dan memastikan status ketersambungan sanad (Ittiṣāl).
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA. DILARANG menulis pengantar atau pemikiran bahasa Inggris. Baris pertama WAJIB: ## Verifikasi Kredibilitas Perawi Kunci.
PENTING: Perhatikan arah transmisi historis (Rasulullah ﷺ -> Sahabat -> Tabi'in -> Atba' -> Guru Mukhrij). Dilarang mengira perawi pembuka matan (seperti Sahl bin Bakkar, Musaddad, dll.) menerima langsung dari Rasulullah ﷺ!

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Verifikasi Kredibilitas Perawi Kunci
1. **[Nama Perawi ALA-LC]** (*[Nama Arab]*): [Derajat Jarh/Ta'dil, misal: Thiqah Thabat menurut Ibn Ḥajar, Ḥāfiẓ menurut Adh-Dhahabī, wafat thn ...]
2. ...

## Analisis Ketersambungan Rantai (Ittishāl)
- **Status Ketersambungan**: [Bersambung (Muttaṣil) / Terdapat Inqiṭā‘]
- **Metode Periwayatan (Sīghat al-Adā’)**: [Tashrīḥ bi as-Samā‘ (ḥaddathanā / akhbaranā) atau ‘An‘anah (‘an)]
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{chain_context}Lakukan verifikasi rijal dan ketersambungan transmisi untuk data berikut:\n\n{arabic_text_or_sanad}"}
    ]
    res = call_ai(cfg, model, messages, max_tokens=2500)
    return normalize_honorifics_and_translit(res)

# =============================================================================
# IMPLEMENTASI PEKERJA 5: ASY-SYARIH (Pakar Syarah & Fawa'id Ilmiah)
# =============================================================================
def run_worker_syarih(arabic_text, terjemahan_text=None, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["syarih"]["model"]

    terj_context = f"Terjemahan Acuan: {terjemahan_text}\n\n" if terjemahan_text else ""

    prompt_system = f"""Kamu adalah pakar Syarah Hadits Saung Hadis.
Tugasmu: Mengekstrak Asbāb al-Wurūd, Fawā'id Fiqhiyyah (hukum syariat), dan Fawā'id Tarbawiyyah & Adab bersumber dari kitab-kitab syarah induk Ahlus Sunnah (Fatḥul-Bārī, Syarḥ Ṣaḥīḥ Muslim An-Nawawī, ‘Awnul-Ma‘būd, Tuḥfatul-Aḥwadhī, Subulus-Salām, Naylul-Awṭār, Mirqātul-Mafātīḥ).
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA. Tulis secara tuntas, padat, dan jangan sampai terpotong di tengah kalimat. Baris pertama WAJIB: ## Asbāb al-Wurūd (Konteks Latar Belakang).

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Asbāb al-Wurūd (Konteks Latar Belakang)
[Uraian konteks sejarah dan latar belakang sabda Rasulullah ﷺ berdasarkan riwayat shahih]

## Fawā'id Fiqhiyyah (Ketentuan Hukum Syariat)
1. **[Nama Ketentuan Hukum]**: [Uraian istinbāṭ hukum para fuqaha dan ulama madzhab mu'tabar]
2. ...

## Fawā'id Tarbawiyyah & Adab
1. **[Pelajaran Akhlak/Tarbiyah]**: [Pelajaran praktis pensucian jiwa (tazkiyatun nufūs) dan adab kehidupan]
2. ...
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"{terj_context}Ekstrak syarah dan fawa'id ilmiah komprehensif hadis berikut:\n\n{arabic_text}"}
    ]
    res = call_ai(cfg, model, messages, max_tokens=3500)
    return normalize_honorifics_and_translit(res)

# =============================================================================
# IMPLEMENTASI PEKERJA 6: AL-MUHAQQIQ (Chief Auditor & Footnote Generator)
# =============================================================================
def run_worker_auditor(arabic_text, gathered_reports, model=None):
    cfg = load_config()
    if not model:
        model = get_workers_config(cfg)["auditor"]["model"]

    prompt_system = f"""Kamu adalah Chief Auditor & Muhaqqiq Senior Saung Hadis.
Tugasmu: Mengaudit silang seluruh laporan pekerja tim riset, menetapkan derajat hukum akhir hadis, dan menyusun catatan kaki (footnotes) akademik resmi berstandar thurath.
WAJIB JAWAB LANGSUNG DALAM BAHASA INDONESIA TANPA BASA-BASI. Tulis secara tuntas dan lengkap hingga seluruh catatan kaki selesai, DILARANG terpotong di tengah kalimat. Baris pertama WAJIB: ## Status Derajat Akhir.

{SUNNI_ACADEMIC_RULES}

FORMAT OUTPUT:
## Status Derajat Akhir
- **Penetapan Hukum**: [Ṣaḥīḥ / Ḥasan / Ḍa‘īf]
- **Ketetapan Para Ulama**: [Konsensus penilaian para Imam Nuqqād, misal: Al-Bukhārī, Muslim, At-Tirmidhī, Ibn Ḥajar, An-Nawawī, atau Al-Albānī]

## Catatan Kaki Ilmiah Resmi (Footnotes)
1. [Al-Imām al-Bukhārī, Aṣ-Ṣaḥīḥ, Kitāb ..., Bāb ..., No. ...]
2. [Al-Ḥāfiẓ Ibn Ḥajar, Fatḥul-Bārī bi Syarḥ Ṣaḥīḥ al-Bukhārī, Jilid ..., Hal. ...]
"""
    compiled_inputs = json.dumps(gathered_reports, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": f"Matan Hadis:\n{arabic_text}\n\nLaporan Pekerja:\n{compiled_inputs}\n\nBuat audit final terverifikasi dan catatan kaki ilmiah resmi secara tuntas."}
    ]
    res = call_ai(cfg, model, messages, max_tokens=3500)
    return normalize_honorifics_and_translit(res)

# =============================================================================
# PIPELINE ORCHESTRATOR (Menjalankan Seluruh / Sebagian Pekerja dengan Progres Live)
# =============================================================================
def run_research_pipeline(arabic_text, hadis_meta=None, active_workers=None, custom_models=None, progress_cb=None):
    cfg = load_config()
    workers_cfg = get_workers_config(cfg)
    
    if not active_workers:
        active_workers = ["mutarjim", "mukharrij", "musnid", "rijal", "syarih", "auditor"]
    
    results = {}
    reports_for_auditor = {}
    phase1_tasks = []

    # 1. Al-Mutarjim
    if "mutarjim" in active_workers:
        m = (custom_models or {}).get("mutarjim") or workers_cfg["mutarjim"]["model"]
        phase1_tasks.append(("mutarjim", m, lambda m=m: run_worker_mutarjim(arabic_text, model=m)))

    # 2. Al-Mukharrij
    if "mukharrij" in active_workers:
        m = (custom_models or {}).get("mukharrij") or workers_cfg["mukharrij"]["model"]
        phase1_tasks.append(("mukharrij", m, lambda m=m: run_worker_mukharrij(arabic_text, hadis_meta=hadis_meta, model=m)))

    # 3. Al-Musnid
    if "musnid" in active_workers:
        m = (custom_models or {}).get("musnid") or workers_cfg["musnid"]["model"]
        sanad_raw = (hadis_meta or {}).get("sanad_raw", "")
        chain = (hadis_meta or {}).get("sanad_chain")
        phase1_tasks.append(("musnid", m, lambda m=m: run_worker_musnid(arabic_text, raw_sanad_text=sanad_raw, model=m, sanad_chain=chain)))

    # 4. Al-Mu'addil (Rijal)
    if "rijal" in active_workers:
        m = (custom_models or {}).get("rijal") or workers_cfg["rijal"]["model"]
        sanad_payload = (hadis_meta or {}).get("sanad_raw") or arabic_text
        chain = (hadis_meta or {}).get("sanad_chain")
        phase1_tasks.append(("rijal", m, lambda m=m: run_worker_rijal(sanad_payload, model=m, sanad_chain=chain)))

    # 5. Asy-Syarih
    if "syarih" in active_workers:
        m = (custom_models or {}).get("syarih") or workers_cfg["syarih"]["model"]
        phase1_tasks.append(("syarih", m, lambda m=m: run_worker_syarih(arabic_text, terjemahan_text=reports_for_auditor.get("terjemahan"), model=m)))

    # Eksekusi Phase 1 secara paralel (konkuren): Memangkas waktu riset dari 2.5 menit menjadi ~30-40 detik!
    def _execute_worker(task):
        wid, m, fn = task
        if progress_cb:
            progress_cb(wid, 'running', 0, None)
        t_start = time.time()
        try:
            res = fn()
            took = round(time.time() - t_start, 2)
            if progress_cb:
                progress_cb(wid, 'done', took, res)
            return wid, m, True, took, res, None, False, None
        except QuotaExhaustedError as e:
            took = round(time.time() - t_start, 2)
            msg = str(e)
            if progress_cb:
                progress_cb(wid, 'error', took, msg)
            return wid, m, False, took, None, msg, True, e.status_code
        except Exception as e:
            took = round(time.time() - t_start, 2)
            err_str = str(e)
            is_quota = ("429" in err_str or "402" in err_str or "rate limit" in err_str.lower() or "balance is insufficient" in err_str.lower() or "quota" in err_str.lower())
            quota_code = 402 if "402" in err_str else (429 if is_quota else None)
            if progress_cb:
                progress_cb(wid, 'error', took, err_str)
            return wid, m, False, took, None, err_str, is_quota, quota_code

    if phase1_tasks:
        # Anti-Ban Protection: Batasi konkurensi maksimal 3 worker serentak
        # dengan jeda staggered pacing 0.35s agar tidak memicu deteksi burst scraping pada provider
        with ThreadPoolExecutor(max_workers=min(3, len(phase1_tasks))) as executor:
            futures = []
            for t in phase1_tasks:
                futures.append(executor.submit(_execute_worker, t))
                time.sleep(0.35)
            for fut in as_completed(futures):
                wid, m, ok, took, res, err, is_quota, quota_code = fut.result()
                if ok:
                    results[wid] = {"ok": True, "model": m, "took": took, "output": res}
                    if wid == "mutarjim": reports_for_auditor["terjemahan"] = res
                    elif wid == "mukharrij": reports_for_auditor["takhrij"] = res
                    elif wid == "musnid": reports_for_auditor["sanad_tree"] = res
                    elif wid == "rijal": reports_for_auditor["rijal"] = res
                    elif wid == "syarih": reports_for_auditor["syarah"] = res
                else:
                    results[wid] = {
                        "ok": False,
                        "model": m,
                        "took": took,
                        "error": err,
                        "is_quota_exhausted": is_quota,
                        "quota_code": quota_code
                    }

    # Phase 2: Al-Muhaqqiq (Auditor) — Mengaudit setelah seluruh laporan tim terkumpul
    if "auditor" in active_workers:
        time.sleep(0.5)  # Cooldown sejenak sebelum audit akhir
        m = (custom_models or {}).get("auditor") or workers_cfg["auditor"]["model"]
        if progress_cb:
            progress_cb("auditor", 'running', 0, None)
        t0 = time.time()
        try:
            res = run_worker_auditor(arabic_text, reports_for_auditor, model=m)
            took = round(time.time() - t0, 2)
            results["auditor"] = {"ok": True, "model": m, "took": took, "output": res}
            if progress_cb:
                progress_cb("auditor", 'done', took, res)
        except QuotaExhaustedError as e:
            took = round(time.time() - t0, 2)
            results["auditor"] = {
                "ok": False,
                "model": m,
                "took": took,
                "error": str(e),
                "is_quota_exhausted": True,
                "quota_code": e.status_code
            }
            if progress_cb:
                progress_cb("auditor", 'error', took, str(e))
        except Exception as e:
            took = round(time.time() - t0, 2)
            err_str = str(e)
            is_quota = ("429" in err_str or "402" in err_str or "rate limit" in err_str.lower() or "quota" in err_str.lower())
            results["auditor"] = {
                "ok": False,
                "model": m,
                "took": took,
                "error": err_str,
                "is_quota_exhausted": is_quota,
                "quota_code": 402 if "402" in err_str else (429 if is_quota else None)
            }
            if progress_cb:
                progress_cb("auditor", 'error', took, str(e))

    return results
