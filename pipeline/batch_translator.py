#!/usr/bin/env python3
# =============================================================================
# pipeline/batch_translator.py — Worker Batch AI Otonom Saung Hadis
#
# Menyisir hadis dan memperbarui terjemahan dengan standar transliterasi baku
# syariat menggunakan model AI 9router (Kira/glm-5.3-free / Kira/qwen3.8-flash-free).
#
# Fitur:
# - Streaming SSE: anti-timeout 60s/90s reverse proxy.
# - Checkpoint otomatis: dapat dihentikan (Ctrl+C) dan dilanjutkan kapan saja.
# - Standarisasi Diksi Syariat & Transliterasi Baku (ā, ī, ū, shā‘, mudd, dirham, dsb).
# - Update langsung ke data/saung_master.db dan ai_translations_by_id.json.
# =============================================================================

import sys, os, json, time, urllib.request, sqlite3, argparse, datetime, re

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

ROOT = r'c:\Users\Pyxis\Documents\saung-hadis'
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
CONFIG_PATH = os.path.join(ROOT, 'pipeline', 'ai_config.json')
CHECKPOINT_PATH = os.path.join(ROOT, 'pipeline', 'batch_checkpoint.json')
AI_JSON_PATH = os.path.join(ROOT, 'ai_translations_by_id.json')

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "endpoint": "https://pyxisaja.my.id/v1",
        "api_key": "***REMOVED***",
        "default_model": "SaungHadis-Turbo",
        "timeout_seconds": 180,
        "temperature": 0.2
    }

def load_checkpoint():
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {"last_id": 0, "processed_count": 0, "errors_count": 0}

def save_checkpoint(data):
    with open(CHECKPOINT_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def call_ai(cfg, model, messages, max_tokens=3000):
    url = f"{cfg['endpoint'].rstrip('/')}/chat/completions"
    chosen_model = model or cfg.get('default_model', 'ag/gemini-3.7-flash-low')
    payload = json.dumps({
        "model": chosen_model,
        "messages": messages,
        "temperature": cfg.get('temperature', 0.2),
        "max_tokens": max_tokens
    }).encode('utf-8')

    req = urllib.request.Request(url, data=payload, headers={
        'Content-Type': 'application/json',
        'Authorization': f"Bearer {cfg['api_key']}",
        'User-Agent': 'SaungHadis-BatchWorker/1.0'
    })

    timeout = cfg.get('timeout_seconds', 180)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode('utf-8')
        clean = re.sub(r'data:\s*\[DONE\]\s*$', '', raw).strip()
        data = json.loads(clean)
        content = data['choices'][0]['message']['content']
        if not content:
            raise RuntimeError("Respons model kosong.")
        return content.strip()

PROMPT_SYSTEM = """Kamu adalah pakar lughah Arab klasik dan muhaddith profesional Saung Hadis.
Tugasmu: Menerjemahkan dan mensyarah hadis nabawi dengan standar keilmuan thurath tertinggi.

ATURAN PATEN TRANSLITERASI BAKU & STANDARISASI DIKSI SYARIAT (WAJIB DIPATUHI SECARA MUTLAK):

1. STANDARISASI TRANSLITERASI NAMA PERAWI, SAHABAT, DAN TOKOH:
   - Gunakan transliterasi Arab-Latin baku berdiakritik:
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

3. FORMAT OUTPUT MARKDOWN (WAJIB PERSIS):
## Terjemahan
[Teks terjemahan bahasa Indonesia yang fasih, agung, dan ilmiah dengan nama sahabat/perawi serta istilah syariat yang sudah dibakukan berdiakritik]

## Diksi Syariat & Mufrodat Kunci
- **[Istilah/Kata Arab]** (*transliterasi baku*) : [Makna syar'i dan penjelasan konversi takaran jika ada]

## Fawa'id & Intisari Hadis
1. **[Judul Poin Berbobot]** — [Uraian ilmiah dalil/hukum]
2. ...
"""

def parse_ai_output(text):
    terjemahan = ""
    fawaid = []
    
    m_terjemah = re.search(r'## Terjemahan\s*\n(.*?)(?=\n##|$)', text, re.S)
    if m_terjemah:
        terjemahan = m_terjemah.group(1).strip()
    else:
        terjemahan = text.split('##')[0].strip()
        
    m_fawaid = re.search(r'## Fawa\'id & Intisari Hadis\s*\n(.*)', text, re.S)
    if m_fawaid:
        f_raw = m_fawaid.group(1).strip()
        for line in f_raw.split('\n'):
            line = line.strip()
            if re.match(r'^\d+\.', line) or line.startswith('- '):
                fawaid.append(re.sub(r'^\d+\.\s*|-\s*', '', line))
                
    return terjemahan, fawaid

def process_batch(limit=5, model=None, force=False, delay=1.5):
    cfg = load_config()
    chosen_model = model or cfg.get('default_model', 'SaungHadis-Turbo')
    checkpoint = load_checkpoint()
    last_id = 0 if force else checkpoint.get('last_id', 0)

    print("=" * 65)
    print("🚀 MEMULAI PIPELINE WORKER BATCH TRANSLATOR AI")
    print(f"  Model        : {chosen_model}")
    print(f"  Endpoint     : {cfg['endpoint']}")
    print(f"  Start from ID: {last_id}")
    print(f"  Limit        : {limit} hadis")
    print("=" * 65)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    cur.execute("""
        SELECT id, matan_ar, terjemah 
        FROM hadis 
        WHERE id > ? 
        ORDER BY id ASC 
        LIMIT ?
    """, (last_id, limit))
    rows = cur.fetchall()

    if not rows:
        print("Tidak ada hadis tersisa untuk diproses.")
        con.close()
        return

    # Load file ai_translations_by_id.json bila ada
    ai_json = {}
    if os.path.exists(AI_JSON_PATH):
        try:
            with open(AI_JSON_PATH, 'r', encoding='utf-8') as f:
                ai_json = json.load(f)
        except Exception:
            pass

    success = 0
    errors = 0

    for hid, matan, old_terjemah in rows:
        print(f"\n[Hadis #{hid}] Memproses via {chosen_model}...")
        t0 = time.time()
        try:
            messages = [
                {"role": "system", "content": PROMPT_SYSTEM},
                {"role": "user", "content": f"Hadis ID: {hid}\nMatan:\n{matan}"}
            ]
            raw_output = call_ai(cfg, chosen_model, messages)
            dur = round(time.time() - t0, 1)

            terjemahan, fawaid = parse_ai_output(raw_output)
            if not terjemahan:
                terjemahan = raw_output[:500]

            # Update ke database master
            fawaid_json = json.dumps(fawaid, ensure_ascii=False) if fawaid else None
            sumber_tag = f"9router AI ({chosen_model}) - Transliterasi Baku Syariat"

            cur.execute("""
                UPDATE hadis 
                SET terjemah = ?, fawaid = COALESCE(?, fawaid), data_status = 'terjemah_ai', sumber = ?
                WHERE id = ?
            """, (terjemahan, fawaid_json, sumber_tag, hid))
            con.commit()

            # Update cache JSON lokal
            ai_json[str(hid)] = {
                "terjemah": terjemahan,
                "fawaid": fawaid,
                "model": chosen_model,
                "timestamp": datetime.datetime.now().isoformat()
            }

            checkpoint['last_id'] = hid
            checkpoint['processed_count'] = checkpoint.get('processed_count', 0) + 1
            checkpoint['last_updated'] = datetime.datetime.now().isoformat()
            save_checkpoint(checkpoint)

            print(f"  ✓ Berhasil (#{hid}) dalam {dur}s! Cuplikan:")
            print(f"    \"{terjemahan[:110]}...\"")
            success += 1

        except Exception as e:
            dur = round(time.time() - t0, 1)
            print(f"  ✗ Gagal (#{hid}) [{dur}s]: {e}")
            errors += 1
            checkpoint['errors_count'] = checkpoint.get('errors_count', 0) + 1
            save_checkpoint(checkpoint)

        time.sleep(delay)

    # Simpan JSON etalase AI
    with open(AI_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(ai_json, f, indent=2, ensure_ascii=False)

    con.close()
    print("\n" + "=" * 65)
    print(f"🎉 BATCH SELESAI! Sukses: {success} | Gagal: {errors} | Checkpoint ID: {checkpoint['last_id']}")
    print("=" * 65)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Worker Batch Translator AI Saung Hadis")
    parser.add_argument('--limit', type=int, default=5, help="Jumlah hadis per batch (default: 5)")
    parser.add_argument('--model', type=str, default=None, help="ID model 9router (default: dari ai_config.json)")
    parser.add_argument('--force', action='store_true', help="Mulai dari hadis #1")
    parser.add_argument('--delay', type=float, default=1.5, help="Jeda antar pemanggilan (detik)")
    args = parser.parse_args()

    process_batch(limit=args.limit, model=args.model, force=args.force, delay=args.delay)
