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

import sys, os, json, time, urllib.request, sqlite3

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
CONFIG_PATH = os.path.join(ROOT, 'pipeline', 'ai_config.json')

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "endpoint": "https://pyxisaja.my.id/v1",
        "api_key": "***REMOVED***",
        "default_model": "Kira/glm-5.3-free",
        "timeout_seconds": 90,
        "temperature": 0.2
    }

def save_config(cfg):
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

_MODELS_CACHE = None
_MODELS_CACHE_TIME = 0

def fetch_9router_models(cfg, force_refresh=False):
    """Mengambil daftar seluruh model aktif dari 9router API dengan cache in-memory & disk."""
    global _MODELS_CACHE, _MODELS_CACHE_TIME
    now = time.time()
    disk_cache_file = os.path.join(ROOT, 'data', 'models_cache.json')

    # 1. Cek cache in-memory jika belum kadaluarsa (15 menit)
    if not force_refresh and _MODELS_CACHE and (now - _MODELS_CACHE_TIME < 900):
        return _MODELS_CACHE

    # 2. Cek disk cache jika ada
    if not force_refresh and not _MODELS_CACHE and os.path.exists(disk_cache_file):
        try:
            with open(disk_cache_file, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
                if cached_data.get('models') and (now - cached_data.get('timestamp', 0) < 3600):
                    _MODELS_CACHE = cached_data['models']
                    _MODELS_CACHE_TIME = cached_data.get('timestamp', now)
                    return _MODELS_CACHE
        except Exception:
            pass

    # 3. Ambil langsung dari 9router API
    url = f"{cfg['endpoint'].rstrip('/')}/models"
    req = urllib.request.Request(url, headers={
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'SaungHadis-Studio/1.0'
    })
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            models = data.get('data', [])
            if models:
                _MODELS_CACHE = models
                _MODELS_CACHE_TIME = now
                try:
                    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
                    with open(disk_cache_file, 'w', encoding='utf-8') as f:
                        json.dump({'timestamp': now, 'models': models}, f)
                except Exception:
                    pass
                return models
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
        return []


def group_models(models):
    """Mengelompokkan model berdasarkan penyedia / provider 9router."""
    groups = {}
    for m in models:
        mid = m.get('id', '')
        provider = m.get('owned_by') or (mid.split('/')[0] if '/' in mid else 'combo')
        if provider not in groups:
            groups[provider] = []
        groups[provider].append(m)
    return groups

def list_models_cli(cfg):
    models = fetch_9router_models(cfg)
    print(f"\n=======================================================")
    print(f"  DAFTAR MODEL 9ROUTER (Total: {len(models)} model)")
    print(f"  Endpoint: {cfg['endpoint']}")
    print(f"  Model Aktif Saat Ini: [{cfg.get('default_model')}]")
    print(f"=======================================================\n")

    groups = group_models(models)

    # Prioritaskan Kira (Free Tier)
    for prov in sorted(groups.keys()):
        items = groups[prov]
        print(f"Provider: [{prov.upper()}] ({len(items)} model)")
        for item in items:
            mid = item.get('id', '')
            is_active = " <-- AKTIF" if mid == cfg.get('default_model') else ""
            is_free = " [GRATIS]" if ("free" in mid.lower() or ":free" in mid.lower()) else ""
            print(f"  • {mid}{is_free}{is_active}")
        print()

def call_ai(cfg, model, messages, max_tokens=3000):
    """Mengirim prompt ke 9router API menggunakan streaming SSE agar koneksi tidak pernah timeout."""
    url = f"{cfg['endpoint'].rstrip('/')}/chat/completions"
    payload = json.dumps({
        "model": model or cfg.get('default_model', 'Kira/glm-5.3-free'),
        "messages": messages,
        "temperature": cfg.get('temperature', 0.2),
        "max_tokens": max_tokens,
        "stream": True
    }).encode('utf-8')

    req = urllib.request.Request(url, data=payload, headers={
        'Content-Type': 'application/json',
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'SaungHadis-Studio/1.0'
    })

    timeout = cfg.get('timeout_seconds', 300)
    full_text = []
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for line in resp:
            line_str = line.decode('utf-8').strip()
            if not line_str or line_str.startswith(':'):
                continue
            if line_str.startswith('data: '):
                data_body = line_str[6:].strip()
                if data_body == '[DONE]':
                    break
                try:
                    chunk = json.loads(data_body)
                    delta = chunk.get('choices', [{}])[0].get('delta', {}).get('content', '')
                    if delta:
                        full_text.append(delta)
                        if sys.stdout.isatty():
                            sys.stdout.write(delta)
                            sys.stdout.flush()
                except Exception:
                    pass
    result = ''.join(full_text).strip()
    if not result:
        raise RuntimeError("9router mengembalikan respons kosong atau stream terputus.")
    return result

def translate_and_extract_faedah(cfg, arabic_text, model=None):
    """Menerjemahkan matan hadis dan mengekstrak fawa'id dengan aturan paten transliterasi & diksi syariat."""
    prompt_system = """Kamu adalah pakar lughah Arab klasik dan muhaddith profesional Saung Hadis.
Tugasmu: Menerjemahkan dan mensyarah hadis nabawi dengan standar keilmuan thurath tertinggi.

ATURAN PATEN TRANSLITERASI BAKU & STANDARISASI DIKSI SYARIAT (WAJIB DIPATUHI SECARA MUTLAK):

1. STANDARISASI TRANSLITERASI NAMA PERAWI, SAHABAT, DAN TOKOH:
   - Gunakan transliterasi Arab-Latin baku berdiakritik (standar ilmiah):
     * Vokal madd (panjang): ā, ī, ū (contoh: ‘Abdullāh, Abū Bakr, ‘Umar bin al-Khaṭṭāb, ‘Ā’isyah, ‘Uthmān, ‘Alī, Jābir bin ‘Abdillāh).
     * Konsonan khusus:
       - ‘Ayn (ع) = ‘ (contoh: ‘Abdullāh, ‘Alī, Mu‘āwiyah, Sa‘īd, ‘Amr, Ibn ‘Umar)
       - Hamzah (ء / أ) di tengah/akhir = ’ (contoh: al-Barā’, Qur’ān)
       - Ha pedas (ح) = ḥ (contoh: Muḥammad, al-Ḥasan, al-Ḥusayn, Isḥāq)
       - Kha (خ) = kh (contoh: Khadījah, al-Bukhārī)
       - Dzal (ذ) = dh (contoh: Abū Dharr, Hudhayfah)
       - Syin (ش) = sh (contoh: al-Shāfi‘ī, Shu‘bah)
       - Shad (ص) = ṣ (contoh: Abū Hurayrah, Ṣaḥābah, Ṣāliḥ)
       - Dhad (ض) = ḍ (contoh: al-Ḍaḥḥāk, Ramaḍān)
       - Tha (ط) = ṭ (contoh: Ṭalḥah)
       - Zha (ظ) = ẓ (contoh: al-Ẓulm, Ẓāhir)
       - Ghain (غ) = gh (contoh: al-Ghazālī)
       - Qaf (ق) = q (contoh: al-Qāsim, al-Qurṭubī)
       - Ta marbuthah (ة) = 'ah' bila waqaf (contoh: Sunnah), atau 'at' bila idhafah (contoh: Zakāt al-Fiṭr).
   - DILARANG menggunakan ejaan serampangan tanpa diakritik untuk nama sahabat/perawi (misal: "Abdullah bin Umar" HARUS ditulis: "‘Abdullāh bin ‘Umar").

2. STANDARISASI DIKSI SYARIAT & ISTILAH UKURAN / TAKARAN KLASIK:
   - Istilah syariat wajib baku: ‘Iddah (bukan idah/iddat), Niṣāb (bukan nisab), Ghanīmah, Fai’, Zakāt al-Fiṭr, Tayammum, ‘Awrah, Muṣallā, Ghusl, Janābah, Ḥadath, Jizyah, Khafā’, Rahn, Muḍārabah, dsb.
   - Istilah ukuran & takaran klasik (kayl wa wazn) WAJIB ditulis istilah aslinya DAN diberikan penjelasan konversi modernnya secara akurat di teks atau mufrodat:
     * Shā‘ (صاع) = takaran volume 4 mudd (setara ± 2,5 – 3,0 kg beras makanan pokok / ± 2,75 liter).
     * Mudd (مد) = takaran dua telapak tangan dewasa sedang (setara ± 675 gram / ± 0,68 liter).
     * Dirham (درهم) = koin perak murni (setara ± 2,975 gram perak murni).
     * Dīnār (دينار) = koin emas murni (setara ± 4,25 gram emas 22-24 karat).
     * Wasaq (وسق) = 60 shā‘ (setara ± 150 – 180 kg).
     * Qirāṭ (قيراط), Rithl / Raṭl (رطل), Dhirā‘ (ذراع = panjang hasta/± 46–48 cm), Farsakh (فرسخ = ± 5,5 km).

3. FORMAT OUTPUT MARKDOWN:
Gunakan struktur berikut:
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, dan ilmiah dengan nama sahabat/perawi serta istilah syariat yang sudah dibakukan berdiakritik]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah/Kata Arab]** (*transliterasi baku*) : [Makna syar'i dan penjelasan konversi takaran/ukuran jika ada]

## Fawa'id & Intisari Hadis
1. **[Judul Poin Berbobot]** — [Uraian ilmiah: dalil hukum, kaidah ushul/fiqih, atau tarbiyah akidah/akhlak]
2. ...
"""
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": arabic_text}
    ]
    return call_ai(cfg, model, messages)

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
            print("Error: Harap sebutkan nama model. Contoh: --set-model Kira/glm-5.3-free")
        return

    if '--test' in args:
        model = cfg.get('default_model', 'Kira/glm-5.3-free')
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
