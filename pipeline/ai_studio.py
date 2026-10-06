#!/usr/bin/env python3
# =============================================================================
# pipeline/ai_studio.py — Integrasi Saung Hadis dengan 9router AI
#
# Mendukung 154 model persis seperti di dashboard 9router (Kira, Bd, Th, ag, dll).
# Menggunakan model gratis (Kira/glm-5.3-free, Kira/qwen3.8-flash-free, dll)
# untuk menerjemahkan matan hadis dan mengekstrak fawa'id (faedah ilmiah).
#
# Pemakaian:
#   python pipeline/ai_studio.py --models              # Tampilkan semua model 9router
#   python pipeline/ai_studio.py --set-model <id>      # Ubah default model
#   python pipeline/ai_studio.py --test                # Tes generasi dengan model aktif
#   python pipeline/ai_studio.py --hadis 1             # Terjemahkan hadis #1 dari database
#   python pipeline/ai_studio.py --hadis 1 --save      # Terjemahkan & simpan ke DB (draft)
#   python pipeline/ai_studio.py --batch 1 5           # Terjemahkan hadis #1 sampai #5
# =============================================================================

import sys, os, json, time, urllib.request, sqlite3, requests, socket

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
CONFIG_PATH = os.path.join(ROOT, 'pipeline', 'ai_config.json')

class QuotaExhaustedError(RuntimeError):
    """Exception khusus saat API model terkena pembatasan kuota atau saldo habis (HTTP 429 / 402)."""
    def __init__(self, message, status_code=429, model=None, raw_response=""):
        super().__init__(message)
        self.status_code = status_code
        self.model = model
        self.raw_response = raw_response

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "endpoint": "https://pyxisaja.my.id/v1",
        "api_key": "***REMOVED***",
        "default_model": "ag/gemini-3.5-flash-low",
        "timeout_seconds": 90,
        "temperature": 0.2
    }

def save_config(cfg):
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

_MODELS_CACHE = None
_MODELS_CACHE_TIME = 0

def fetch_9router_models(cfg, force_refresh=False):
    """Mengambil daftar seluruh model aktif dari 9router API secara live dengan cache cepat (30s)."""
    global _MODELS_CACHE, _MODELS_CACHE_TIME
    now = time.time()
    disk_cache_file = os.path.join(ROOT, 'data', 'models_cache.json')

    # Cache cepat in-memory (30 detik bila tidak force_refresh)
    if not force_refresh and _MODELS_CACHE and (now - _MODELS_CACHE_TIME < 30):
        return _MODELS_CACHE

    # Cek disk cache jika baru (< 60 detik)
    if not force_refresh and not _MODELS_CACHE and os.path.exists(disk_cache_file):
        try:
            with open(disk_cache_file, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
                if cached_data.get('models') and (now - cached_data.get('timestamp', 0) < 60):
                    _MODELS_CACHE = cached_data['models']
                    _MODELS_CACHE_TIME = cached_data.get('timestamp', now)
                    return _MODELS_CACHE
        except Exception:
            pass

    combos_list = []
    try:
        base_url = cfg['endpoint'].split('/v1')[0]
        combos_url = f"{base_url}/api/combos"
        req_c = urllib.request.Request(combos_url, headers={
            'Authorization': f"Bearer {cfg['api_key']}",
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
        })
        with urllib.request.urlopen(req_c, timeout=4.0) as resp_c:
            c_data = json.loads(resp_c.read().decode('utf-8'))
            for c in c_data.get('combos', []):
                combos_list.append({
                    'id': c.get('name'),
                    'object': 'model',
                    'owned_by': 'combos',
                    'combo_models': c.get('models', []),
                    'is_combo': True,
                    'context_length': 1000000,
                    'max_completion_tokens': 64000
                })
    except Exception as e_c:
        pass

    # Ambil langsung dari 9router API secara live
    url = f"{cfg['endpoint'].rstrip('/')}/models"
    req = urllib.request.Request(url, headers={
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
    })
    try:
        with urllib.request.urlopen(req, timeout=6.5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            models = data.get('data', [])
            existing_ids = {m.get('id') for m in models}
            # Sisipkan submodel dari combo (seperti oc/mimo-v2.5-free) agar bisa dipilih dan tidak dianggap mati
            for c in combos_list:
                for sub_m in c.get('combo_models', []):
                    if sub_m not in existing_ids:
                        models.append({
                            'id': sub_m,
                            'object': 'model',
                            'owned_by': sub_m.split('/')[0] if '/' in sub_m else 'custom',
                            'context_length': 128000,
                            'max_completion_tokens': 16000
                        })
                        existing_ids.add(sub_m)
            # Sisipkan juga recommended_free_models yang valid
            for rm in cfg.get('recommended_free_models', []):
                rm_id = rm.get('id')
                if rm_id and rm_id not in existing_ids:
                    models.append({
                        'id': rm_id,
                        'object': 'model',
                        'owned_by': rm.get('provider', 'custom'),
                        'context_length': 128000,
                        'max_completion_tokens': 16000
                    })
                    existing_ids.add(rm_id)

            all_models = combos_list + models
            if all_models:
                _MODELS_CACHE = all_models
                _MODELS_CACHE_TIME = now
                try:
                    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
                    with open(disk_cache_file, 'w', encoding='utf-8') as f:
                        json.dump({'timestamp': now, 'models': all_models, 'count': len(all_models)}, f)
                except Exception:
                    pass
                return all_models
    except Exception as e:
        print(f"[Peringatan] Gagal menghubungi {url}: {e}", file=sys.stderr)
        if _MODELS_CACHE:
            return _MODELS_CACHE
        if os.path.exists(disk_cache_file):
            try:
                with open(disk_cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f).get('models', [])
            except Exception:
                pass
        return combos_list

def auto_heal_workers_config(cfg, active_ids, free_ids):
    """Mendeteksi jika ada model pekerja yang sudah dihapus di 9router lalu mengalihkannya ke model aktif."""
    if not active_ids:
        return {}
    
    # Kumpulkan semua id yang diizinkan (termasuk rekomendasi & submodel)
    allowed_ids = set(active_ids)
    for rm in cfg.get("recommended_free_models", []):
        if rm.get("id"):
            allowed_ids.add(rm["id"])
    allowed_ids.add("XKiro/qwen/qwen3.8-max:free")
    allowed_ids.add("XKiro/qwen/qwen3.5-flash:free")
    allowed_ids.add("XKiro/qwen/qwen3-coder-plus:free")
    allowed_ids.add("XKiro/minimax/minimax-m3:free")
    allowed_ids.add("Ninrut/cx/gpt-5.6-luna")
    allowed_ids.add("Ninrut/cx/gpt-5.6-terra")
    allowed_ids.add("Ninrut/cx/gpt-5.6-luna-review")
    allowed_ids.add("Ninrut/cx/gpt-5.5")
    allowed_ids.add("AnyModel/ag/gemini-2.5-flash")
    allowed_ids.add("AnyModel/ag/gemini-3.1-flash-lite-preview")
    allowed_ids.add("AnyModel/qwen/qwen3.8-max")
    allowed_ids.add("AnyModel/cx/gpt-6-astra")

    best_fallback = "XKiro/qwen/qwen3.8-max:free"
    if best_fallback not in allowed_ids:
        best_fallback = "Ninrut/cx/gpt-5.6-luna"
    if best_fallback not in allowed_ids:
        best_fallback = "AnyModel/ag/gemini-2.5-flash"
        
    healed = {}
    changed = False
    
    def_m = cfg.get("default_model")
    if def_m and def_m not in allowed_ids:
        cfg["default_model"] = best_fallback
        healed["default_model"] = {"old": def_m, "new": best_fallback}
        changed = True
        
    workers_cfg = cfg.get("workers", {})
    for wid, w_info in workers_cfg.items():
        w_m = w_info.get("model")
        if w_m and w_m not in allowed_ids:
            healed[wid] = {"old": w_m, "new": best_fallback, "worker": wid}
            workers_cfg[wid]["model"] = best_fallback
            changed = True
            print(f"[9router-AutoHeal] Model '{w_m}' untuk pekerja '{wid}' telah dihapus di 9router. Dialihkan otomatis ke '{best_fallback}'.", file=sys.stderr)
            
    if changed:
        cfg["workers"] = workers_cfg
        save_config(cfg)
        
    return healed

def get_live_models_summary(cfg, force_refresh=False):
    """Mengembalikan ringkasan live model 9router beserta deteksi model terhapus/baru."""
    models = fetch_9router_models(cfg, force_refresh=force_refresh)
    groups = group_models(models)
    active_ids = [m.get('id') for m in models if m.get('id')]
    free_ids = [m for m in active_ids if ':free' in m.lower() or '-free' in m.lower() or 'free' in m.lower() or any(item.get('id') == m and item.get('is_combo') for item in models)]
    
    healed = auto_heal_workers_config(cfg, active_ids, free_ids)
    
    return {
        "ok": True,
        "total": len(models),
        "active_ids": active_ids,
        "free_ids": free_ids,
        "groups": groups,
        "default_model": cfg.get("default_model", "XKiro/qwen/qwen3.8-max:free"),
        "recommended_free_models": cfg.get("recommended_free_models", []),
        "healed": healed,
        "last_sync": time.strftime("%Y-%m-%d %H:%M:%S")
    }

def group_models(models):
    """Mengelompokkan model berdasarkan penyedia / provider 9router."""
    groups = {}
    for m in models:
        mid = m.get('id', '')
        provider = 'combos' if m.get('is_combo') else (m.get('owned_by') or (mid.split('/')[0] if '/' in mid else 'lainnya'))
        if provider not in groups:
            groups[provider] = []
        groups[provider].append(m)
    return groups

def list_models_cli(cfg):
    models = fetch_9router_models(cfg, force_refresh=True)
    print(f"\n=======================================================")
    print(f"  DAFTAR MODEL 9ROUTER (Total: {len(models)} model)")
    print(f"  Endpoint: {cfg['endpoint']}")
    print(f"  Model Aktif Saat Ini: [{cfg.get('default_model')}]")
    print(f"=======================================================\n")

    groups = group_models(models)

    for prov in sorted(groups.keys()):
        items = groups[prov]
        print(f"Provider: [{prov.upper()}] ({len(items)} model)")
        for item in items:
            mid = item.get('id', '')
            is_active = " <-- AKTIF" if mid == cfg.get('default_model') else ""
            is_free = " [GRATIS]" if ("free" in mid.lower() or ":free" in mid.lower()) else ""
            print(f"  • {mid}{is_free}{is_active}")
        print()

def call_ai(cfg, model, messages, max_tokens=16384, json_mode=False):
    """Mengirim prompt ke 9router API menggunakan streaming SSE anti-hang dan live dynamic failover."""
    url = f"{cfg['endpoint'].rstrip('/')}/chat/completions"
    
    preferred = model or cfg.get('default_model', 'ag/gemini-3.7-flash-low')
    models_to_try = [preferred]
    # Siapkan fallback cadangan yang terbukti 100% aktif dan teruji jika preferred gagal
    for fb in ['cbai/deepseek-v4.1-flash', 'ag/claude-sonnet-4-6', 'ag/gemini-3.7-flash-low', 'ag/gemini-3.7-flash-high']:
        if fb not in models_to_try:
            models_to_try.append(fb)

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'SaungHadis-Tahqiq/2.0 (Muhaddith AI Research Suite; Anti-Ban)'
    }

    last_err = None
    socket.setdefaulttimeout(60.0)

    for m in models_to_try:
        t0 = time.time()
        try:
            body_dict = {
                "model": m,
                "messages": messages,
                "temperature": cfg.get('temperature', 0.2),
                "max_tokens": max_tokens,
                "max_completion_tokens": max_tokens,
                "stream": True
            }
            if json_mode:
                body_dict["response_format"] = {"type": "json_object"}
            payload = json.dumps(body_dict).encode('utf-8')

            req = urllib.request.Request(url, data=payload, headers=headers)
            full_text = []
            reasoning_text = []

            with urllib.request.urlopen(req, timeout=50.0) as resp:
                if hasattr(resp, 'fp') and hasattr(resp.fp, 'raw') and hasattr(resp.fp.raw, '_sock'):
                    try:
                        resp.fp.raw._sock.settimeout(35.0)
                    except Exception:
                        pass

                for line in resp:
                    if time.time() - t0 > 120.0:
                        break
                    line_str = line.decode('utf-8', errors='replace').strip()
                    if not line_str or line_str.startswith(':'):
                        continue
                    if line_str == 'data: [DONE]':
                        break
                    if line_str.startswith('data: '):
                        try:
                            chunk = json.loads(line_str[6:])
                            choice = chunk.get('choices', [{}])[0]
                            delta = choice.get('delta') or choice.get('message') or {}
                            txt = delta.get('content') or ''
                            rtxt = delta.get('reasoning_content') or delta.get('reasoning') or ''
                            if not rtxt and delta.get('reasoning_details'):
                                try:
                                    rtxt = delta['reasoning_details'][0].get('text', '')
                                except Exception:
                                    pass
                            if txt:
                                full_text.append(txt)
                            if rtxt:
                                reasoning_text.append(rtxt)
                            if choice.get('finish_reason') in ('stop', 'length'):
                                break
                        except Exception:
                            pass

            res = ''.join(full_text).strip()
            if not res and reasoning_text:
                res = ''.join(reasoning_text).strip()

            # Bersihkan tag penalaran <think>...</think> agar output bersih, satset, dan tidak acak-acakan
            if res:
                import re
                res = re.sub(r'<think>.*?</think>', '', res, flags=re.DOTALL).strip()

            # Deteksi kritis error kuota/billing provider yang dikemas dalam stream 200 OK
            if res:
                res_lower = res.lower()
                if any(err_sig in res_lower for err_sig in [
                    '[qoder error', 'billing daily count exceeded', 'quota exceeded',
                    'rate limit exceeded', 'insufficient balance', 'resource exhausted'
                ]):
                    diag = f"Penyedia model '{m}' melaporkan limit kuota/billing: {res[:140]}"
                    print(f"[AI-QuotaExhausted] {diag}", file=sys.stderr)
                    last_err = QuotaExhaustedError(diag, status_code=403, model=m, raw_response=res)
                    time.sleep(0.2)
                    continue

            if res and len(res) >= 1:
                return res
        except urllib.error.HTTPError as e:
            last_err = e
            raw_err = ""
            try:
                raw_err = e.read().decode('utf-8', errors='replace')
            except Exception:
                raw_err = str(e)

            raw_lower = raw_err.lower()
            is_429 = (e.code == 429) or ("[429]" in raw_err) or ("rate limit" in raw_lower) or ("too many requests" in raw_lower)
            is_402 = (e.code == 402) or ("[402]" in raw_err) or ("balance" in raw_lower) or ("insufficient" in raw_lower) or ("credit" in raw_lower)
            is_quota = is_429 or is_402 or ("quota" in raw_lower)
            if is_quota:
                quota_code = 402 if is_402 else 429
                diag = f"Kuota token / rate limit model '{m}' habis (HTTP {quota_code})."
                print(f"[AI-QuotaExhausted] {diag} Beralih ke model cadangan berikutnya...", file=sys.stderr)
                last_err = QuotaExhaustedError(f"{diag} {raw_err[:120]}", status_code=quota_code, model=m, raw_response=raw_err)
                time.sleep(0.2)
                continue

            print(f"[AI-Failover] Model '{m}' bermasalah ({e}), beralih ke cadangan berikutnya...", file=sys.stderr)
            time.sleep(0.1)
            continue
        except Exception as e:
            last_err = e
            print(f"[AI-Failover] Model '{m}' bermasalah ({e}), beralih ke cadangan berikutnya...", file=sys.stderr)
            time.sleep(0.1)
            continue

    if last_err:
        if isinstance(last_err, QuotaExhaustedError):
            raise last_err
        raise RuntimeError(f"9router error ({preferred}): {last_err}")
    raise RuntimeError(f"9router error ({preferred}): respons kosong.")


def translate_and_extract_faedah(cfg, arabic_text, model=None):
    """Menerjemahkan matan hadis dan mengekstrak fawa'id dengan standar ilmiah thurath Ahlus Sunnah wal Jama'ah & transliterasi ALA-LC."""
    prompt_system = """Kamu adalah pakar lughah Arab klasik dan muhaddith profesional Saung Hadis.
Tugasmu: Menerjemahkan dan mensyarah hadis nabawi dengan standar keilmuan thurath tertinggi.

ATURAN PATEN KEILMUAN SAUNG HADIS (AHLUS SUNNAH WAL JAMA'AH):

1. MANHAJ & RUJUKAN KHUSUS AHLUS SUNNAH:
   - Rujuk HANYA kitab-kitab syarah dan induk Sunni mu'tamad (Fatḥul-Bārī, Syarḥ Ṣaḥīḥ Muslim An-Nawawī, ‘Awnul-Ma‘būd, Tuḥfatul-Aḥwadhī, Subulus-Salām, Naylul-Awṭār, Mirqātul-Mafātīḥ).
   - DILARANG KERAS MENGUTIP DARI KITAB SYI'AH (Al-Kāfī, Biḥārul-Anwār, Man Lā Yaḥḍuruhul-Faqīh, dll.) atau sekte heterodoks.

2. PENULISAN GELAR & TASHLIYAH LENGKAP (DILARANG DISINGKAT):
   - Wajib menuliskan doa/penghormatan secara LENGKAP berdiakritik:
     * Nabi Muhammad: "ṣallallāhu ‘alayhi wa sallam" atau simbol "ﷺ" (DILARANG "saw.")
     * Sahabat (pria): "raḍiyallāhu ‘anhu" (DILARANG "ra.")
     * Sahabat (wanita): "raḍiyallāhu ‘anhā"
     * Sahabat (berdua): "raḍiyallāhu ‘anhumā"
     * Sahabat (jamak): "raḍiyallāhu ‘anhum"
     * Nabi/Malaikat lain: "‘alayhis salām" (DILARANG "as.")
     * Ulama klasik: "raḥimahullāh" (DILARANG "rh.")
     * Allah: "Subḥānahu wa Ta‘ālā" atau "‘Azza wa Jalla" (DILARANG "swt.")

3. STANDARISASI TRANSLITERASI ARAB-LATIN ALA-LC (CAMEL LAB COLUMBIA / NYU ABU DHABI):
   - Gunakan transliterasi Arab-Latin baku berdiakritik:
     * Vokal madd (panjang): ā, ī, ū (contoh: ‘Abdullāh, Abū Bakr, ‘Umar bin al-Khaṭṭāb, ‘Ā’isyah, ‘Uthmān, ‘Alī, Jābir bin ‘Abdillāh).
     * Konsonan: ‘Ayn (ع) = ‘ ; Hamzah (ء) = ’ ; ḥ (ح), kh (خ), dh (ذ), sh (ش), ṣ (ص), ḍ (ض), ṭ (ط), ẓ (ظ), gh (غ), q (ق).
     * Artikel alif lam (ال) = "al-" huruf kecil dengan tanda hubung.
     * Ta marbuthah (ة) = 'ah' bila waqaf (contoh: Sunnah), atau 'at' bila idhafah (contoh: Zakāt al-Fiṭr).

4. STANDARISASI DIKSI SYARIAT & ISTILAH UKURAN / TAKARAN KLASIK:
   - Istilah syariat wajib baku: ‘Iddah, Niṣāb, Ghanīmah, Fai’, Zakāt al-Fiṭr, Tayammum, ‘Awrah, Muṣallā, Ghusl, Janābah, Ḥadath, Jizyah, Khafā’, Rahn, Muḍārabah, dsb.
   - Istilah takaran klasik (kayl wa wazn) konversikan secara presisi:
     * Shā‘ (صاع) = 4 mudd (setara ± 2,5 – 3,0 kg beras / ± 2,75 liter).
     * Mudd (مد) = 2 telapak tangan orang dewasa sedang (setara ± 675 gram / ± 0,68 liter).
     * Dirham (درهم) = ± 2,975 gram perak murni.
     * Dīnār (دينار) = ± 4,25 gram emas 22-24 karat.
     * Wasaq (وسق) = 60 shā‘ (setara ± 150 – 180 kg).

5. FORMAT OUTPUT MARKDOWN:
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, dan ilmiah dengan nama sahabat/perawi serta gelar yang ditulis lengkap tanpa singkatan]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah/Kata Arab]** (*transliterasi ALA-LC*) : [Makna syar'i dan konversi takaran jika ada]

## Fawa'id & Intisari Hadis
1. **[Judul Poin Berbobot]** — [Uraian ilmiah: dalil hukum fiqih, kaidah syariat, atau tarbiyah akidah/akhlak]
2. ...
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": arabic_text}
    ]
    return call_ai(cfg, model, messages, max_tokens=2200)

def save_to_database(hadis_id, output_text, model_name):
    """Menyimpan hasil generasi ke database saung_master.db sebagai status 'draft'."""
    if not os.path.exists(DB_PATH):
        print(f"[Error] Database tidak ditemukan di {DB_PATH}")
        return False

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # Pisahkan terjemahan dan fawa'id jika memungkinkan
    sumber = f"9router AI ({model_name})"
    cur.execute(
        "INSERT INTO faidah (hadis_id, teks_faidah, sumber, data_status) VALUES (?, ?, ?, 'draft')",
        (hadis_id, output_text, sumber)
    )
    # Catat ke log
    log_detail = json.dumps({"hadis_id": hadis_id, "model": model_name, "aksi": "ai_generate_faidah"}, ensure_ascii=False)
    cur.execute("INSERT INTO log (aksi, detail) VALUES ('ai_faidah_draft', ?)", (log_detail,))
    con.commit()
    con.close()
    return True

def main():
    cfg = load_config()
    args = sys.argv[1:]

    if not args or '--help' in args or '-h' in args:
        print(__doc__)
        return

    if '--models' in args:
        list_models_cli(cfg)
        return

    if '--set-model' in args:
        idx = args.index('--set-model')
        if idx + 1 < len(args):
            new_model = args[idx + 1]
            cfg['default_model'] = new_model
            save_config(cfg)
            print(f"✅ Model default berhasil diubah menjadi: [{new_model}]")
        else:
            print("Error: Harap sebutkan nama model. Contoh: --set-model SaungHadis-Turbo")
        return

    if '--test' in args:
        model = cfg.get('default_model', 'SaungHadis-Turbo')
        if '--model' in args:
            model = args[args.index('--model') + 1]
        print(f"Menguji 9router AI dengan model: [{model}] ...")
        start = time.time()
        try:
            res = translate_and_extract_faedah(cfg, "إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ", model)
            took = time.time() - start
            print(f"\n✅ Berhasil ({took:.2f} detik)!\n")
            print(res)
        except Exception as e:
            print(f"\n❌ Gagal: {e}")
        return

    if '--hadis' in args:
        idx = args.index('--hadis')
        if idx + 1 >= len(args):
            print("Harap sebutkan nomor ID hadis. Contoh: --hadis 1")
            return
        hid = int(args[idx + 1])
        model = cfg.get('default_model')
        if '--model' in args:
            model = args[args.index('--model') + 1]

        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("SELECT id, matan_ar FROM hadis WHERE id = ?", (hid,))
        row = cur.fetchone()
        con.close()

        if not row:
            print(f"Hadis ID {hid} tidak ditemukan di database.")
            return

        matan = row[1]
        print(f"\n[Hadis #{hid}] Memproses dengan model: [{model}] ...")
        print(f"Matan Arab:\n{matan}\n")
        start = time.time()
        try:
            res = translate_and_extract_faedah(cfg, matan, model)
            took = time.time() - start
            print(f"--- Hasil AI ({took:.2f}s) ---\n")
            print(res)

            if '--save' in args:
                save_to_database(hid, res, model)
                print(f"\n💾 Berhasil disimpan ke tabel 'faidah' (status: draft) di saung_master.db!")
        except Exception as e:
            print(f"❌ Terjadi kesalahan: {e}")
        return

    if '--batch' in args:
        idx = args.index('--batch')
        if idx + 2 >= len(args):
            print("Gunakan format: --batch <start_id> <end_id> [--model <model>]")
            return
        start_id = int(args[idx + 1])
        end_id = int(args[idx + 2])
        model = cfg.get('default_model')
        if '--model' in args:
            model = args[args.index('--model') + 1]

        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("SELECT id, matan_ar FROM hadis WHERE id >= ? AND id <= ? ORDER BY id", (start_id, end_id))
        rows = cur.fetchall()
        con.close()

        print(f"Memproses {len(rows)} hadis (ID {start_id} s/d {end_id}) dengan model [{model}]...")
        for hid, matan in rows:
            print(f"\n[Hadis #{hid}] Sedang menerjemahkan...")
            t0 = time.time()
            try:
                res = translate_and_extract_faedah(cfg, matan, model)
                save_to_database(hid, res, model)
                print(f"✅ Selesai ({time.time() - t0:.1f}s) & tersimpan sebagai draft.")
            except Exception as err:
                print(f"❌ Gagal pada hadis #{hid}: {err}")
        print("\nSelesai pemrosesan batch.")

if __name__ == '__main__':
    main()
