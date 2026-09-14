#!/usr/bin/env python3
# =============================================================================
# pipeline/batch_multi_worker.py — Multi-Worker Engine Paralel Saung Hadis
#
# Memproses banyak hadis secara SIMULTAN (konkuren paralel) menggunakan
# ThreadPoolExecutor dan integrasi AI Studio Multi-Agent 9router.
#
# Pemakaian:
#   python pipeline/batch_multi_worker.py --concurrency 5 --limit 50
#   python pipeline/batch_multi_worker.py --concurrency 5 --strict --limit 100
#   python pipeline/batch_multi_worker.py --concurrency 3 --workers mutarjim,syarih
# =============================================================================

import os, sys, json, time, sqlite3, threading, argparse, re
from concurrent.futures import ThreadPoolExecutor, as_completed

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.ai_studio import load_config, DB_PATH
from pipeline.research_suite import run_research_pipeline, get_workers_config

CHECKPOINT_PATH = os.path.join(ROOT, 'pipeline', 'batch_checkpoint.json')
DB_LOCK = threading.Lock()

def get_db():
    con = sqlite3.connect(DB_PATH, timeout=60.0)
    con.execute("PRAGMA journal_mode=WAL;")
    return con

def load_checkpoint():
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {"last_id": 0, "processed_count": 0, "errors_count": 0, "last_updated": ""}

def save_checkpoint(last_id, processed_count, errors_count):
    with DB_LOCK:
        try:
            data = {
                "last_id": last_id,
                "processed_count": processed_count,
                "errors_count": errors_count,
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            with open(CHECKPOINT_PATH, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Warn] Gagal simpan checkpoint: {e}", file=sys.stderr)

def fetch_target_hadiths(start_id=1, limit=50, strict=False):
    con = get_db()
    if strict:
        query = '''
            SELECT id, matan_ar, terjemah, fawaid, raw_json 
            FROM hadis 
            WHERE id >= ? AND (
                terjemah IS NULL 
                OR length(trim(terjemah)) <= 30 
                OR terjemah LIKE '[Translation%' 
                OR terjemah LIKE '[full translation%' 
                OR terjemah LIKE 'The user%'
                OR terjemah LIKE 'Let me%'
                OR terjemah LIKE 'We need%'
                OR terjemah LIKE 'Hadith:%'
                OR lower(trim(terjemah)) = 'none' 
                OR fawaid IS NULL 
                OR length(trim(fawaid)) <= 15
                OR fawaid LIKE '["Hadits ini dinilai%'
            )
            ORDER BY id ASC LIMIT ?
        '''
    else:
        query = '''
            SELECT id, matan_ar, terjemah, fawaid, raw_json 
            FROM hadis 
            WHERE id >= ? AND (
                terjemah IS NULL 
                OR length(trim(terjemah)) <= 30 
                OR terjemah LIKE '[Translation%' 
                OR terjemah LIKE '[full translation%' 
                OR terjemah LIKE 'The user%'
                OR terjemah LIKE 'Let me%'
                OR terjemah LIKE 'We need%'
                OR terjemah LIKE 'Hadith:%'
                OR lower(trim(terjemah)) = 'none' 
                OR fawaid IS NULL 
                OR length(trim(fawaid)) <= 15
            )
            ORDER BY id ASC LIMIT ?
        '''
    rows = con.execute(query, (start_id, limit)).fetchall()
    con.close()
    return rows

def save_research_result(hid, results_payload, model_name="Multi-Agent Research Suite"):
    mutarjim_out = (results_payload.get("mutarjim") or {}).get("output", "")
    syarih_out = (results_payload.get("syarih") or {}).get("output", "")
    
    save_text = "\n\n".join([
        f"### {k.upper()}\n{v.get('output','')}" 
        for k, v in results_payload.items() 
        if isinstance(v, dict) and v.get('ok')
    ])
    
    clean_terjemah = ""
    src_for_terjemah = mutarjim_out or save_text
    if src_for_terjemah:
        m_terj = re.search(r'#+\s*(?:1[\.\)]\s*)?Terjemahan.*?(?:\n|$)(.*?)(?:\n#+|$)', src_for_terjemah, re.DOTALL | re.IGNORECASE)
        if m_terj:
            clean_terjemah = m_terj.group(1).strip()
        elif "## Terjemahan" in src_for_terjemah:
            p = src_for_terjemah.split("## Terjemahan", 1)[1]
            clean_terjemah = p.split("##")[0].strip()
        elif mutarjim_out:
            clean_terjemah = mutarjim_out.strip()

    if clean_terjemah:
        clean_terjemah = re.sub(r'(?m)^Saya\s+[^\n]*\n*', '', clean_terjemah).strip()
        clean_terjemah = re.sub(r'(?m)^Berikut\s+[^\n]*\n*', '', clean_terjemah).strip()

    clean_fawaid = syarih_out.strip() if syarih_out else ""
    if not clean_fawaid and "## Fawā'id" in save_text:
        clean_fawaid = save_text.split("## Fawā'id", 1)[1].split("##")[0].strip()
    if clean_fawaid:
        clean_fawaid = re.sub(r'(?m)^Saya\s+[^\n]*\n*', '', clean_fawaid).strip()
        clean_fawaid = re.sub(r'(?m)^Berikut\s+[^\n]*\n*', '', clean_fawaid).strip()

    with DB_LOCK:
        con = get_db()
        cur = con.cursor()
        
        cur.execute(
            "INSERT INTO faidah (hadis_id, teks_faidah, sumber, data_status) VALUES (?, ?, ?, 'draft')",
            (hid, save_text, f"SaungHadis Multi-Worker ({model_name})")
        )
        
        sql_parts = []
        params = []
        if clean_terjemah:
            sql_parts.append("terjemah = ?")
            params.append(clean_terjemah)
        if clean_fawaid:
            sql_parts.append("fawaid = ?")
            params.append(clean_fawaid)
        sql_parts.append("data_status = 'terjemah_ai'")
        params.append(hid)
        
        cur.execute(f"UPDATE hadis SET {', '.join(sql_parts)} WHERE id = ?", tuple(params))
        cur.execute("INSERT INTO log (aksi, detail) VALUES ('ai_multi_worker_update', ?)",
                    (json.dumps({'hadis_id': hid, 'terjemah_len': len(clean_terjemah)}, ensure_ascii=False),))
        con.commit()
        con.close()
    return True

def process_single_hadith(row, active_workers, custom_models, worker_label):
    hid, matan_ar, old_terj, old_fw, raw_json_str = row
    hadis_meta = None
    
    # RAG Sanad Injection from SQLite
    sanad_chain = []
    sanad_summary = ""
    try:
        con_s = get_db()
        s_rows = con_s.execute("""
            SELECT s.urutan, r.nama_translit, r.nama_ar, r.status_kanonik, r.peran
            FROM sanad s
            JOIN rawi r ON s.rawi_id = r.id
            WHERE s.hadis_id = ?
            ORDER BY s.urutan ASC
        """, (hid,)).fetchall()
        con_s.close()
        for sr in s_rows:
            sanad_chain.append({
                'urutan': sr[0],
                'nama_translit': sr[1] or '',
                'nama_ar': sr[2] or '',
                'status': sr[3] or '',
                'peran': sr[4] or ''
            })
        if sanad_chain:
            sanad_summary = " ──> ".join([f"{sc['nama_translit']} ({sc['status']})" for sc in sanad_chain])
    except Exception:
        pass

    if raw_json_str:
        try:
            rj = json.loads(raw_json_str)
            hadis_meta = {
                'id': hid,
                'kitab': rj.get('kitab_id') or 'Kutubut Tis‘ah',
                'no': str(rj.get('nomor') or hid),
                'rawi': rj.get('perawi_akhir') or (sanad_chain[0]['nama_translit'] if sanad_chain else 'Sahabat Nabi'),
                'sanad_raw': sanad_summary or rj.get('sanad_raw') or '',
                'sanad_chain': sanad_chain
            }
        except Exception:
            pass
    elif sanad_chain:
        hadis_meta = {
            'id': hid,
            'kitab': 'Kutubut Tis‘ah',
            'no': str(hid),
            'rawi': sanad_chain[0]['nama_translit'] if sanad_chain else 'Sahabat Nabi',
            'sanad_raw': sanad_summary,
            'sanad_chain': sanad_chain
        }

    t0 = time.time()
    try:
        results = run_research_pipeline(
            matan_ar,
            hadis_meta=hadis_meta,
            active_workers=active_workers,
            custom_models=custom_models
        )
        took = round(time.time() - t0, 2)
        save_research_result(hid, results)
        return True, hid, took, None
    except Exception as e:
        took = round(time.time() - t0, 2)
        return False, hid, took, str(e)

def main():
    parser = argparse.ArgumentParser(description="Multi-Worker Paralel Riset Hadis AI")
    parser.add_argument("--concurrency", type=int, default=3, help="Jumlah hadis diproses serentak (default: 3)")
    parser.add_argument("--limit", type=int, default=50, help="Maksimal hadis yang diselesaikan (default: 50, 0=unlimited)")
    parser.add_argument("--start-id", type=int, default=None, help="Mulai dari Hadis ID tertentu")
    parser.add_argument("--strict", action="store_true", help="Sempurnakan hadis dengan fawaid template generic (26.997 hadis)")
    parser.add_argument("--smart-skip", action="store_true", default=True, help="Lewati hadis yang sudah lengkap")
    parser.add_argument("--no-skip", dest="smart_skip", action="store_false")
    parser.add_argument("--workers", type=str, default="mutarjim,syarih", help="Daftar divisi aktif (default: mutarjim,syarih)")
    parser.add_argument("--model", type=str, default=None, help="Override model untuk seluruh divisi")
    args = parser.parse_args()

    active_workers = [w.strip() for w in args.workers.split(",") if w.strip()]
    if not active_workers:
        active_workers = ["mutarjim", "syarih"]

    custom_models = {}
    if args.model:
        for w in active_workers:
            custom_models[w] = args.model

    cp = load_checkpoint()
    start_id = args.start_id if args.start_id is not None else max(1, cp.get("last_id", 0) + 1)
    
    print("=" * 70)
    print("🚀 SAUNG HADIS — MULTI-WORKER ENGINE AKTIF")
    print(f"👥 Pekerja Serentak (Concurrency) : {args.concurrency} Hadis Paralel")
    print(f"🎯 Target Kuota Selesai           : {args.limit if args.limit > 0 else 'Tanpa Batas'}")
    print(f"📌 Memulai dari Hadis ID          : #{start_id}")
    print(f"💎 Mode Strict (Upgrade Generic)  : {'Ya' if args.strict else 'Tidak (Hanya Cacat/Kosong)'}")
    print(f"🏛️ Divisi AI yang Ditugaskan      : {', '.join(active_workers)}")
    if args.model:
        print(f"🤖 Model AI                       : {args.model}")
    print("=" * 70)

    processed_in_session = 0
    errors_in_session = 0
    current_cursor = start_id
    total_processed_global = cp.get("processed_count", 0)

    t_session_start = time.time()

    while True:
        if args.limit > 0 and processed_in_session >= args.limit:
            print(f"\n🎉 Target kuota {args.limit} hadis tercapai! Mengakhiri sesi.")
            break

        batch_fetch_limit = min(50, (args.limit - processed_in_session) if args.limit > 0 else 50)
        target_rows = fetch_target_hadiths(start_id=current_cursor, limit=batch_fetch_limit, strict=args.strict)
        
        if not target_rows:
            print(f"\n✨ Semua hadis (mulai #{current_cursor}) telah lengkap sesuai kriteria filter.")
            break

        print(f"\n📦 Mengambil antrean {len(target_rows)} hadis (mulai #{target_rows[0][0]} s/d #{target_rows[-1][0]})...")

        with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
            future_map = {}
            for i, row in enumerate(target_rows):
                worker_label = f"Worker-{(i % args.concurrency) + 1}"
                fut = executor.submit(process_single_hadith, row, active_workers, custom_models, worker_label)
                future_map[fut] = row[0]

            for fut in as_completed(future_map):
                hid = future_map[fut]
                ok, res_hid, took, err = fut.result()
                if ok:
                    processed_in_session += 1
                    total_processed_global += 1
                    current_cursor = max(current_cursor, hid + 1)
                    print(f"  ✅ [Hadis #{hid:05d}] Selesai ({took:5.2f}s) | Total Selesai: {processed_in_session}/{args.limit if args.limit > 0 else '∞'}")
                    save_checkpoint(hid, total_processed_global, errors_in_session)
                else:
                    errors_in_session += 1
                    current_cursor = max(current_cursor, hid + 1)
                    print(f"  ❌ [Hadis #{hid:05d}] Gagal ({took:5.2f}s): {err}")
                    save_checkpoint(hid, total_processed_global, errors_in_session)

                if args.limit > 0 and processed_in_session >= args.limit:
                    break

    elapsed_all = round(time.time() - t_session_start, 2)
    avg_speed = round(elapsed_all / processed_in_session, 2) if processed_in_session > 0 else 0
    print("\n" + "=" * 70)
    print("🏁 SESI MULTI-WORKER SELESAI")
    print(f"⏱️ Total Waktu           : {elapsed_all} detik")
    print(f"✅ Berhasil Diselesaikan : {processed_in_session} hadis")
    print(f"❌ Mengalami Kegagalan   : {errors_in_session} hadis")
    if avg_speed:
        print(f"⚡ Rata-rata Kecepatan   : {avg_speed} detik per hadis ({round(60/avg_speed, 1)} hadis/menit)")
    print("=" * 70)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n⏹ Worker dihentikan oleh pengguna (Ctrl+C). Checkpoint tersimpan aman.")
