#!/usr/bin/env python3
# =============================================================================
# pipeline/critical_batch_auditor.py — Batch Worker Audit Kritis Saung Hadis
#
# Berjalan otonom di latar belakang untuk melakukan audit kritis komprehensif
# terhadap hadis-hadis hasil riset di saung_master.db.
# =============================================================================

import os
import sys
import json
import time
import queue
import argparse
import signal
import sqlite3
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.audit_engine import (
    audit_single_hadis, apply_remediation, get_db,
    record_audit_success, record_audit_failure
)
from pipeline.ai_studio import load_config

LOG_FILE = os.path.join(ROOT, 'pipeline', 'audit_worker.log')
CHECKPOINT_FILE = os.path.join(ROOT, 'pipeline', 'audit_checkpoint.json')

RUNNING = True
LOCK = threading.RLock()

def sig_handler(signum, frame):
    global RUNNING
    print(f"\n[SIGNAL] Menangkap sinyal {signum}, menghentikan worker batch audit secara aman...")
    RUNNING = False

signal.signal(signal.SIGINT, sig_handler)
signal.signal(signal.SIGTERM, sig_handler)

def log_msg(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}\n"
    with LOCK:
        sys.stdout.write(line)
        sys.stdout.flush()
        # Jika dijalankan interaktif di terminal, tulis juga ke log file
        if sys.stdout.isatty():
            try:
                with open(LOG_FILE, 'a', encoding='utf-8') as f:
                    f.write(line)
            except Exception:
                pass

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "status": "idle",
        "last_id": 0,
        "audited_count": 0,
        "remediated_count": 0,
        "errors_count": 0,
        "last_updated": ""
    }

def save_checkpoint(cp):
    with LOCK:
        cp["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
                json.dump(cp, f, indent=2, ensure_ascii=False)
        except Exception as e:
            sys.stderr.write(f"Gagal menyimpan checkpoint: {e}\n")

def audit_worker_task(hid, target_model, cfg, auto_apply, min_score, cp):
    """Menjalankan audit kritis 5-pilar untuk 1 hadis secara thread-safe."""
    global RUNNING
    if not RUNNING:
        return {"ok": False, "is_quota": False}

    log_msg(f"▶ [Audit Hadis #{hid}] Menganalisis 5 pilar via {target_model}...")
    try:
        res = audit_single_hadis(hid, model=target_model, custom_cfg=cfg)
        if not res.get("ok"):
            if res.get("is_quota"):
                with LOCK:
                    cp["status"] = "quota_exhausted"
                    cp["quota_error"] = res.get("error", "Kuota token / limit API habis (HTTP 429/402)")
                    cp["failed_model"] = target_model
                    save_checkpoint(cp)
                log_msg(f"⛔ [KUOTA HABIS] Token/kuota untuk model '{target_model}' habis: {res.get('error')}")
                log_msg(f"⛔ Menghentikan seluruh proses batch audit. Silakan pilih model lain di 9Router.")
                RUNNING = False
                return {"ok": False, "is_quota": True}

            err_msg = res.get('error') or "Error tidak diketahui"
            log_msg(f"❌ [GAGAL Hadis #{hid}]: {err_msg}")
            with LOCK:
                cp["errors_count"] = cp.get("errors_count", 0) + 1
                try:
                    record_audit_failure(hid, err_msg, target_model)
                except Exception:
                    pass
            return {"ok": False, "is_quota": False}

        audit_res = res.get("audit_result", {})
        try:
            score = int(audit_res.get("audit_score", 50))
        except Exception:
            score = 50
        verdict = audit_res.get("verdict", "TIDAK_DIKETAHUI")
        pillars = audit_res.get("pillar_scores", {})
        remediation = audit_res.get("remediation", {})

        log_msg(f"✔ [Hadis #{hid}] Skor: {score}/100 ({verdict}) | {res.get('elapsed_seconds')}s | Matan={pillars.get('matan_ar',0)} Trj={pillars.get('terjemah',0)} Snd={pillars.get('sanad',0)} Drj={pillars.get('derajat',0)} Fwd={pillars.get('fawaid',0)}")

        with LOCK:
            rec_res = record_audit_success(hid, audit_res, auditor_model=target_model, auto_apply=auto_apply, min_score=min_score)
            if rec_res.get("remediated"):
                log_msg(f"   💾 [Hadis #{hid}] Remediasi disetujui & status 'verified_audit' tersimpan.")
                cp["remediated_count"] = cp.get("remediated_count", 0) + 1
            else:
                log_msg(f"   ℹ [Hadis #{hid}] Skor {score} < {min_score} atau auto-apply nonaktif; status 'audit_reviewed' tersimpan.")

            if hid > cp.get("last_id", 0):
                cp["last_id"] = hid
            cp["audited_count"] = cp.get("audited_count", 0) + 1
            save_checkpoint(cp)

        return {"ok": True, "is_quota": False}

    except Exception as e:
        log_msg(f"❌ Exception tak terduga pada hadis #{hid}: {str(e)}")
        with LOCK:
            cp["errors_count"] = cp.get("errors_count", 0) + 1
            try:
                record_audit_failure(hid, str(e), target_model)
            except Exception:
                pass
        return {"ok": False, "is_quota": False}

def run_batch_audit(limit=50, model=None, start_id=None, auto_apply=True, min_score=60, concurrency=3, retry_failed=False, resolve_reviewed=False):
    global RUNNING, LOG_FILE, CHECKPOINT_FILE
    if resolve_reviewed:
        LOG_FILE = os.path.join(ROOT, 'pipeline', 'audit_resolver.log')
        CHECKPOINT_FILE = os.path.join(ROOT, 'pipeline', 'audit_resolver_checkpoint.json')

    cfg = load_config()
    default_m = 'qd/qfmodel' if resolve_reviewed else 'ag/gemini-3.8-flash-high'
    target_model = model or cfg.get('default_model', default_m)

    cp = load_checkpoint()
    # Reset status jadi running saat batch baru dijalankan
    cp["status"] = "running"
    cp["quota_error"] = ""
    cp["failed_model"] = ""
    if resolve_reviewed:
        cp["mode"] = "resolve_reviewed"
    elif retry_failed:
        cp["mode"] = "retry_failed"
    else:
        cp["mode"] = "normal"
    save_checkpoint(cp)

    cur_id = start_id if start_id is not None else cp.get("last_id", 0)

    # Batasi concurrency aman 1 - 6 worker paralel
    max_workers = max(1, min(6, concurrency))

    limit_desc = f"{limit} hadis" if limit < 38932 else "SELURUH KORPUS (38.932 hadis)"
    log_msg(f"================================================================")
    if resolve_reviewed:
        log_msg(f"   MEMULAI TAHQIQ KHUSUS HADIS KUNING (RESOLVE AUDIT REVIEWED)  ")
    elif retry_failed:
        log_msg(f"   MEMULAI AUDIT ULANG HADIS GAGAL (RETRY FAILED AUDITS)        ")
    else:
        log_msg(f"   MEMULAI BATCH AUDIT KRITIS OTONOM (AL-MUHAQQIQ MULTI-WORKER) ")
    log_msg(f"   Target Model : {target_model}")
    log_msg(f"   Concurrency  : {max_workers} Worker Paralel (Cepat & Akurat)")
    if resolve_reviewed:
        log_msg(f"   Target Khusus: Seluruh hadis berstatus 'audit_reviewed' | Batas: {limit_desc}")
    elif retry_failed:
        log_msg(f"   Target Khusus: Seluruh hadis berstatus 'audit_failed' | Batas: {limit_desc}")
    else:
        log_msg(f"   Mulai Setelah: Hadis ID #{cur_id} | Batas: {limit_desc}")
    log_msg(f"   Auto-Apply   : {'AKTIF' if auto_apply else 'NONAKTIF'} (Min Score: {min_score})")
    log_msg(f"================================================================")

    conn = get_db()
    try:
        cur = conn.cursor()
        if resolve_reviewed:
            query = """
                SELECT id FROM hadis 
                WHERE data_status = 'audit_reviewed'
                ORDER BY id ASC 
                LIMIT ?
            """
            cur.execute(query, (limit,))
        elif retry_failed:
            query = """
                SELECT id FROM hadis 
                WHERE data_status = 'audit_failed'
                ORDER BY id ASC 
                LIMIT ?
            """
            cur.execute(query, (limit,))
        else:
            query = """
                SELECT id FROM hadis 
                WHERE id > ? 
                  AND (data_status = 'terjemah_ai' OR (data_status != 'verified_audit' AND length(terjemah) > 15))
                ORDER BY id ASC 
                LIMIT ?
            """
            cur.execute(query, (cur_id, limit))
        target_ids = [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

    if not target_ids:
        if resolve_reviewed:
            log_msg("✔ Tidak ada hadis yang berstatus 'audit_reviewed'. Semua hadis kuning telah terpecahkan!")
        elif retry_failed:
            log_msg("✔ Tidak ada hadis yang berstatus 'audit_failed'. Seluruh hadis berhasil atau belum diaudit!")
        else:
            log_msg("Semua hadis dalam antrean telah diaudit atau tidak ada hadis yang memenuhi syarat.")
        cp["status"] = "completed"
        save_checkpoint(cp)
        return

    log_msg(f"Ditemukan {len(target_ids)} hadis dalam antrean: ID #{target_ids[0]} s/d #{target_ids[-1]}")

    # Menggunakan antrean Queue agar worker langsung bekerja secara streaming tanpa blocking
    work_queue = queue.Queue()
    for hid in target_ids:
        work_queue.put(hid)

    processed_count = 0
    t0 = time.time()

    def worker_loop(wid):
        nonlocal processed_count
        while RUNNING:
            try:
                hid = work_queue.get_nowait()
            except queue.Empty:
                break

            try:
                res = audit_worker_task(hid, target_model, cfg, auto_apply, min_score, cp)
                if res.get("ok"):
                    with LOCK:
                        processed_count += 1
                elif res.get("is_quota"):
                    break
            except Exception as e:
                log_msg(f"Worker #{wid} error: {e}")
            finally:
                work_queue.task_done()

    threads = []
    for wid in range(max_workers):
        t = threading.Thread(target=worker_loop, args=(wid+1,), daemon=True)
        t.start()
        threads.append(t)

    # Monitor threads sampai selesai atau ada sinyal berhenti
    while RUNNING and any(t.is_alive() for t in threads):
        time.sleep(0.5)

    # Jika RUNNING dihentikan karena sinyal / kuota habis, tunggu worker saat ini selesai
    if not RUNNING:
        log_msg("Sinyal berhenti terdeteksi, menyelesaikan tugas yang sedang berjalan...")

    for t in threads:
        t.join(timeout=3.0)

    # Update status akhir checkpoint
    cp = load_checkpoint()
    if cp.get("status") != "quota_exhausted":
        if not RUNNING:
            cp["status"] = "stopped"
        elif work_queue.empty():
            cp["status"] = "completed"
        else:
            cp["status"] = "idle"
    save_checkpoint(cp)

    dur = round(time.time() - t0, 1)
    rate = round(processed_count / (dur / 60), 1) if dur > 0 else 0
    log_msg(f"=== BATCH AUDIT SELESAI ({processed_count} hadis diproses dalam {dur}s · {rate} hadis/menit) ===")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Saung Hadis Critical Batch Auditor")
    parser.add_argument("--limit", type=int, default=50, help="Jumlah hadis yang diaudit (0 = semua)")
    parser.add_argument("--model", type=str, default=None, help="Model AI 9Router yang digunakan")
    parser.add_argument("--start-id", type=int, default=None, help="Mulai setelah Hadis ID tertentu")
    parser.add_argument("--no-apply", action="store_true", help="Jangan otomatis terapkan perbaikan ke database")
    parser.add_argument("--min-score", type=int, default=50, help="Skor kelayakan minimum untuk auto-apply")
    parser.add_argument("--concurrency", type=int, default=3, help="Jumlah thread worker paralel (1-6)")
    parser.add_argument("--retry-failed", action="store_true", help="Audit ulang hadis-hadis yang berstatus audit_failed")
    parser.add_argument("--resolve-reviewed", action="store_true", help="Tahqiq ulang hadis-hadis yang berstatus audit_reviewed (kuning)")

    args = parser.parse_args()
    limit = 38932 if args.limit <= 0 else args.limit
    run_batch_audit(
        limit=limit,
        model=args.model,
        start_id=args.start_id,
        auto_apply=not args.no_apply,
        min_score=args.min_score,
        concurrency=args.concurrency,
        retry_failed=args.retry_failed,
        resolve_reviewed=args.resolve_reviewed
    )
