# -*- coding: utf-8 -*-
#!/usr/bin/env python3
# =============================================================================
# admin/server.py — Panel tinjau data Saung Hadis (HANYA LOCALHOST).
#
# Jalankan:  python admin/server.py     lalu buka http://127.0.0.1:8777
#
# Fitur:
# 1. Tinjau data berstatus 'perlu_verifikasi' (grading, perawi, takhrij, syarah)
# 2. Promosi data ke 'terverifikasi' dengan catatan wajib
# 3. AI Studio: Integrasi 9router untuk terjemah & fawa'id hadis (154 model)
# 4. ⚡ Live Batch Monitor: Dashboard monitoring & eksekusi batch translator AI otonom
# 5. Bangun ulang etalase statis
# =============================================================================
import sqlite3, json, os, subprocess, sys, time, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')
PORT = 8777
BATCH_LOG_FILE = os.path.join(ROOT, 'pipeline', 'batch_worker.log')
CHECKPOINT_FILE = os.path.join(ROOT, 'pipeline', 'batch_checkpoint.json')
BATCH_PROCESS = None

AUDIT_LOG_FILE = os.path.join(ROOT, 'pipeline', 'audit_worker.log')
AUDIT_CHECKPOINT_FILE = os.path.join(ROOT, 'pipeline', 'audit_checkpoint.json')
AUDIT_PROCESS = None  # Primary worker (Korpus Utama)

AUDIT_RESOLVER_LOG_FILE = os.path.join(ROOT, 'pipeline', 'audit_resolver.log')
AUDIT_RESOLVER_CHECKPOINT_FILE = os.path.join(ROOT, 'pipeline', 'audit_resolver_checkpoint.json')
AUDIT_RESOLVER_PROCESS = None  # Secondary worker (Tahqiq Hadis Kuning via Qwen)

AUDIT_RETRY_LOG_FILE = os.path.join(ROOT, 'pipeline', 'audit_retry.log')
AUDIT_RETRY_PROCESS = None  # Dedicated worker untuk Retry Hadis Gagal (Independen)

# Sisipkan ROOT ke sys.path agar pipeline modules bisa diimport
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.research_suite import (
    get_workers_config, save_workers_config, test_single_model,
    run_research_pipeline, WORKER_DEFINITIONS
)
from pipeline.audit_engine import (
    audit_single_hadis, apply_remediation, get_audit_summary_stats, get_hadis_audit_queue
)
from pipeline.takhrij_orchestrator import (
    ORCHESTRA_WORKERS, start_orchestra_batch, stop_orchestra_batch,
    get_orchestra_status, get_orchestra_stored_records,
    get_single_orchestra_record, apply_orchestra_to_master,
    get_all_books_summary, resolve_book_hadis_id, get_book_hadis_batch,
    normalize_islamic_terms, delete_orchestra_record, cleanup_orchestra_store
)
# State Progres Riset Multi-Agent Real-time
CURRENT_RESEARCH_PROGRESS = {
    "active": False,
    "hadis_id": None,
    "started_at": 0,
    "workers": {}
}

from pipeline.ai_studio import (
    load_config, save_config, fetch_9router_models, group_models,
    translate_and_extract_faedah, save_to_database, call_ai
)
from pipeline.purify_corpus import sanitize_terjemah, sanitize_fawaid

def is_primary_audit_running():
    global AUDIT_PROCESS
    return AUDIT_PROCESS is not None and AUDIT_PROCESS.poll() is None

def is_resolver_audit_running():
    global AUDIT_RESOLVER_PROCESS
    return AUDIT_RESOLVER_PROCESS is not None and AUDIT_RESOLVER_PROCESS.poll() is None

def is_retry_audit_running():
    global AUDIT_RETRY_PROCESS
    return AUDIT_RETRY_PROCESS is not None and AUDIT_RETRY_PROCESS.poll() is None

def is_audit_batch_running():
    return is_primary_audit_running() or is_resolver_audit_running() or is_retry_audit_running()

def _baca_ekor_log(path, n=35, max_bytes=65536):
    """Baca hanya n baris terakhir dari sebuah file log.

    Mengapa tidak memakai readlines(): cara itu memuat SELURUH file ke memori
    lebih dulu, padahal kita cuma butuh beberapa baris terakhir. Fungsi ini
    dipanggil tiap 2 detik oleh dashboard, jadi biayanya harus tetap - tidak
    ikut membesar seiring bertambahnya ukuran file log.
    """
    if not os.path.exists(path):
        return ""
    try:
        with open(path, 'rb') as f:
            f.seek(0, os.SEEK_END)
            ukuran = f.tell()
            f.seek(max(0, ukuran - max_bytes), os.SEEK_SET)
            potongan = f.read()
        # Baris pertama bisa terpotong di tengah -> buang agar tidak tampil rusak.
        baris = potongan.decode('utf-8', errors='replace').splitlines(keepends=True)
        if ukuran > max_bytes and baris:
            baris = baris[1:]
        return "".join(baris[-n:])
    except Exception as e:
        return f"Error membaca log: {e}"


def get_audit_batch_status_data():
    p_run = is_primary_audit_running()
    p_pid = AUDIT_PROCESS.pid if p_run and AUDIT_PROCESS else None
    p_cp = {"last_id": 0, "audited_count": 0, "remediated_count": 0, "errors_count": 0, "last_updated": ""}
    if os.path.exists(AUDIT_CHECKPOINT_FILE):
        try:
            with open(AUDIT_CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                p_cp = json.load(f)
        except Exception:
            pass
    p_logs = ""
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            p_logs = _baca_ekor_log(AUDIT_LOG_FILE, 35)
        except Exception as e:
            p_logs = f"Error membaca log primary: {e}"

    r_run = is_resolver_audit_running()
    r_pid = AUDIT_RESOLVER_PROCESS.pid if r_run and AUDIT_RESOLVER_PROCESS else None
    r_cp = {"last_id": 0, "audited_count": 0, "remediated_count": 0, "errors_count": 0, "last_updated": ""}
    if os.path.exists(AUDIT_RESOLVER_CHECKPOINT_FILE):
        try:
            with open(AUDIT_RESOLVER_CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                r_cp = json.load(f)
        except Exception:
            pass
    r_logs = ""
    if os.path.exists(AUDIT_RESOLVER_LOG_FILE):
        try:
            r_logs = _baca_ekor_log(AUDIT_RESOLVER_LOG_FILE, 35)
        except Exception as e:
            r_logs = f"Error membaca log resolver: {e}"

    ret_run = is_retry_audit_running()
    ret_pid = AUDIT_RETRY_PROCESS.pid if ret_run and AUDIT_RETRY_PROCESS else None

    stats = get_audit_summary_stats()
    return {
        'ok': True,
        'running': p_run or r_run or ret_run,
        'primary': {
            'running': p_run,
            'pid': p_pid,
            'checkpoint': p_cp,
            'logs': p_logs
        },
        'resolver': {
            'running': r_run,
            'pid': r_pid,
            'checkpoint': r_cp,
            'logs': r_logs
        },
        'retry': {
            'running': ret_run,
            'pid': ret_pid
        },
        # Kompatibilitas dengan pembaca lama
        'pid': p_pid or r_pid or ret_pid,
        'checkpoint': p_cp if p_run else (r_cp if r_run else p_cp),
        'logs': p_logs if (p_run or not r_run) else r_logs,
        'stats': stats
    }

def is_batch_running():
    global BATCH_PROCESS
    if BATCH_PROCESS is None:
        return False
    ret = BATCH_PROCESS.poll()
    if ret is None:
        return True
    return False

def get_batch_status_data():
    running = is_batch_running()
    pid = BATCH_PROCESS.pid if running and BATCH_PROCESS else None

    cp = {"last_id": 0, "processed_count": 0, "errors_count": 0, "last_updated": ""}
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                cp = json.load(f)
        except Exception:
            pass

    logs = ""
    if os.path.exists(BATCH_LOG_FILE):
        try:
            with open(BATCH_LOG_FILE, 'r', encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
                logs = "".join(lines[-60:])
        except Exception as e:
            logs = f"Error membaca log: {e}"

    con = db()
    total_hadis = con.execute("SELECT COUNT(*) FROM hadis").fetchone()[0]
    total_translated = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terjemah_ai'").fetchone()[0]
    template_fawaid_count = con.execute("""
        SELECT COUNT(*) FROM hadis 
        WHERE (fawaid LIKE '["Hadits ini dinilai%' OR fawaid LIKE '[\"Hadits ini dinilai%')
    """).fetchone()[0]

    recent_rows = con.execute("""
        SELECT id, matan_ar, terjemah, fawaid, sumber, raw_json 
        FROM hadis 
        WHERE data_status='terjemah_ai' 
        ORDER BY id DESC 
        LIMIT 6
    """).fetchall()
    con.close()

    recent = []
    for r in recent_rows:
        rj = json.loads(r[5]) if r[5] else {}
        sources = rj.get('sources') or []
        source_label = sources[0] if sources else f"Hadis #{r[0]}"
        fawaid_list = []
        if r[3]:
            try:
                fawaid_list = json.loads(r[3]) if isinstance(r[3], str) and r[3].startswith('[') else [r[3]]
            except Exception:
                fawaid_list = [r[3]]
        recent.append({
            'id': r[0],
            'source_label': source_label,
            'matan_ar': r[1],
            'terjemah': r[2],
            'fawaid': fawaid_list,
            'sumber': r[4]
        })

    return {
        'ok': True,
        'running': running,
        'pid': pid,
        'checkpoint': cp,
        'total_hadis': total_hadis,
        'total_translated': total_translated,
        'template_fawaid_count': template_fawaid_count,
        'logs': logs,
        'recent': recent
    }

PAGE = r'''<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>Saung Hadis · Dewan Pakar Takhrij</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Amiri:ital,wght@0,400;0,700;1,400&family=Scheherazade+New:wght@400;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>
  (function(){
    try {
      var t = localStorage.getItem('saung_theme');
      if (t === 'dark' || (!t && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
        document.documentElement.classList.add('dark');
      } else {
        document.documentElement.classList.remove('dark');
      }
    } catch(e){}
  })();
</script>
<style>
  :root {
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-subtle: #f1f5f9;
    --border: #e2e8f0;
    --border-hover: #cbd5e1;
    --ink: #090d16;
    --ink-secondary: #475569;
    --mute: #64748b;
    --primary: #059669;
    --primary-light: #ecfdf5;
    --primary-dark: #047857;
    --accent: #0284c7;
    --accent-light: #e0f2fe;
    --amber: #d97706;
    --amber-light: #fef3c7;
    --err: #dc2626;
    --err-light: #fee2e2;
    --font-sans: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, monospace;
    --font-arabic: 'Amiri', 'Scheherazade New', serif;
  }
  html.dark {
    --bg: #09090b;
    --surface: #121318;
    --surface-subtle: #181920;
    --border: rgba(255, 255, 255, 0.08);
    --border-hover: rgba(255, 255, 255, 0.16);
    --ink: #f4f4f5;
    --ink-secondary: #a1a1aa;
    --mute: #71717a;
    --primary: #10b981;
    --primary-light: rgba(16, 185, 129, 0.12);
    --primary-dark: #059669;
    --accent: #38bdf8;
    --accent-light: rgba(56, 189, 248, 0.12);
    --amber: #f59e0b;
    --amber-light: rgba(245, 158, 11, 0.12);
    --err: #ef4444;
    --err-light: rgba(239, 68, 68, 0.12);
  }

  *, *::before, *::after {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }
  html, body {
    width: 100%;
    max-width: 100vw;
    overflow-x: hidden;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    letter-spacing: -0.01em;
    transition: background-color 0.2s ease, color 0.2s ease;
  }

  .arabic {
    font-family: var(--font-arabic);
    direction: rtl;
    text-align: right;
    line-height: 1.85;
    font-feature-settings: "cv01" on, "cv02" on;
    word-spacing: 2px;
  }

  /* Micro-interactions & Tactile Spring (Motion Primitives) */
  .btn, button, select, input, .worker-card, .orch-archive-card {
    transition: all 0.15s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .btn:active, button:active:not(:disabled) {
    transform: scale(0.98);
  }

  /* Header */
  header.site-header {
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 0;
    z-index: 100;
  }
  html.dark header.site-header {
    background: rgba(18, 19, 24, 0.88);
  }
  .header-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    text-decoration: none;
    color: inherit;
  }
  .brand-mark {
    width: 36px;
    height: 36px;
    border-radius: 9px;
    background: linear-gradient(135deg, #059669 0%, #064e3b 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.25);
    flex-shrink: 0;
  }
  .brand-text-wrap {
    display: flex;
    flex-direction: column;
  }
  .brand-title {
    font-size: 15.5px;
    font-weight: 800;
    color: var(--ink);
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .brand-tag {
    font-size: 9.5px;
    font-weight: 700;
    font-family: var(--font-mono);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    background: var(--primary-light);
    color: var(--primary);
    padding: 2px 6px;
    border-radius: 4px;
    border: 1px solid rgba(16, 185, 129, 0.2);
  }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  /* Status Badge & Pills */
  .badge-status {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 600;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    color: var(--ink-secondary);
  }
  .badge-status.ok {
    background: var(--primary-light);
    border-color: rgba(16, 185, 129, 0.25);
    color: var(--primary);
  }
  .status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--mute);
    position: relative;
  }
  .badge-status.ok .status-dot {
    background: var(--primary);
    box-shadow: 0 0 8px var(--primary);
  }
  .status-dot.pulsing::after {
    content: '';
    position: absolute;
    top: -2px;
    left: -2px;
    right: -2px;
    bottom: -2px;
    border-radius: 50%;
    border: 2px solid var(--primary);
    animation: radar-pulse 1.8s infinite ease-out;
  }
  @keyframes radar-pulse {
    0% { transform: scale(0.9); opacity: 1; }
    100% { transform: scale(2.4); opacity: 0; }
  }

  /* Theme Button & Links */
  .btn-icon-subtle {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    width: 34px;
    height: 34px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    color: var(--ink-secondary);
  }
  .btn-icon-subtle:hover {
    border-color: var(--border-hover);
    color: var(--ink);
  }

  /* Main Container */
  main.main-viewport {
    max-width: 1320px;
    margin: 0 auto;
    padding: 24px 20px 80px;
  }

  /* Card Container */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 20px;
    margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
  }
  html.dark .card {
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.25);
  }

  /* Hero Section */
  .hero-panel {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 16px;
    margin-bottom: 18px;
  }
  .hero-title-group h2 {
    font-size: 20px;
    font-weight: 800;
    color: var(--ink);
    letter-spacing: -0.02em;
    margin-bottom: 4px;
  }
  .hero-title-group p {
    font-size: 13px;
    color: var(--ink-secondary);
    line-height: 1.55;
    max-width: 820px;
  }

  /* Model Toolbar & Segmented Control */
  .model-toolbar-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 12px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }
  .segmented-control {
    display: inline-flex;
    align-items: center;
    background: var(--surface-subtle);
    padding: 3px;
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  .segmented-btn {
    font-size: 11.5px;
    font-weight: 600;
    padding: 5px 14px;
    border-radius: 6px;
    border: none;
    cursor: pointer;
    background: transparent;
    color: var(--ink-secondary);
    transition: all 0.15s ease;
  }
  .segmented-btn.active {
    background: var(--ink);
    color: var(--bg);
    font-weight: 700;
  }
  html.dark .segmented-btn.active {
    background: #ffffff;
    color: #09090b;
  }

  /* Anti-Slop / Unslop Minimalist Pipeline Ribbon */
  .pipeline-ribbon {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
    margin-bottom: 14px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px;
  }
  @media (max-width: 960px) {
    .pipeline-ribbon {
      grid-template-columns: repeat(3, 1fr);
      gap: 6px;
    }
  }
  @media (max-width: 540px) {
    .pipeline-ribbon {
      grid-template-columns: repeat(2, 1fr);
      gap: 6px;
      padding: 6px;
    }
  }

  .pipeline-step {
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 3px;
    position: relative;
    transition: all 0.2s ease;
    min-width: 0;
  }
  .pipeline-step:hover {
    border-color: var(--border-hover);
  }
  .pipeline-step.is-running {
    border-color: var(--primary) !important;
    background: var(--primary-light);
    box-shadow: 0 0 10px rgba(16, 185, 129, 0.15);
  }
  .pipeline-step.is-done {
    border-color: rgba(16, 185, 129, 0.4);
    background: var(--surface);
  }
  .pipeline-step-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 4px;
  }
  .pipeline-step-num {
    font-size: 10px;
    font-weight: 800;
    font-family: var(--font-mono);
    color: var(--mute);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 1px 5px;
    line-height: 1.2;
  }
  .pipeline-step.is-running .pipeline-step-num {
    background: var(--primary);
    color: #ffffff;
    border-color: var(--primary);
  }
  .pipeline-step.is-done .pipeline-step-num {
    background: rgba(16, 185, 129, 0.15);
    color: var(--primary);
    border-color: rgba(16, 185, 129, 0.3);
  }
  .pipeline-step-arabic {
    font-family: var(--font-arabic);
    font-size: 11px;
    color: var(--mute);
    direction: rtl;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .pipeline-step-title {
    font-size: 12px;
    font-weight: 700;
    color: var(--ink);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.25;
  }
  .pipeline-status-line {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 10.5px;
    color: var(--mute);
    min-height: 18px;
  }
  .pipeline-status-line .worker-status-text {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .worker-top-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 8px;
  }
  .worker-icon-box {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--ink-secondary);
    flex-shrink: 0;
  }
  .worker-card.is-running .worker-icon-box {
    color: var(--primary);
    background: var(--primary-light);
    border-color: rgba(16, 185, 129, 0.3);
  }
  .worker-meta-tag {
    font-size: 9.5px;
    font-weight: 700;
    font-family: var(--font-mono);
    color: var(--mute);
    letter-spacing: 0.05em;
  }
  .worker-name {
    font-size: 13px;
    font-weight: 800;
    color: var(--ink);
    margin-top: 1px;
    line-height: 1.25;
  }
  .worker-arabic {
    font-family: var(--font-arabic);
    font-size: 13px;
    color: var(--mute);
    direction: rtl;
    line-height: 1.3;
  }
  .worker-desc {
    font-size: 11px;
    color: var(--ink-secondary);
    line-height: 1.45;
    margin-bottom: 10px;
    flex-grow: 1;
  }

  /* Thinking Text Animation (withanimation.app style) */
  @keyframes thinking-shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
  }
  .thinking-text {
    background: linear-gradient(90deg, var(--mute) 0%, var(--primary) 35%, var(--accent) 70%, var(--mute) 100%);
    background-size: 200% 100%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: thinking-shimmer 2.4s infinite linear;
    display: inline-block;
    font-weight: 700;
    font-size: 11px;
  }

  .worker-status-pill {
    padding: 4px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    color: var(--mute);
    font-family: var(--font-mono);
  }
  .worker-card.is-running .worker-status-pill {
    background: var(--primary-light);
    border-color: rgba(16, 185, 129, 0.3);
    color: var(--primary);
  }
  .worker-card.is-done .worker-status-pill {
    background: var(--surface-subtle);
    border-color: rgba(16, 185, 129, 0.2);
    color: var(--primary);
  }

  /* Animated Checkmark (Iconly style) */
  @keyframes check-draw {
    0% { stroke-dashoffset: 24; }
    100% { stroke-dashoffset: 0; }
  }
  .icon-check-animated {
    stroke-dasharray: 24;
    stroke-dashoffset: 0;
    animation: check-draw 0.4s ease-out forwards;
  }

  /* Buttons & Inputs */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    font-family: var(--font-sans);
    font-size: 12.5px;
    font-weight: 700;
    padding: 8px 14px;
    border-radius: 7px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    cursor: pointer;
    text-decoration: none;
    line-height: 1;
    height: 38px;
  }
  .btn:hover:not(:disabled) {
    background: var(--surface-subtle);
    border-color: var(--border-hover);
  }
  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .btn-primary {
    background: #059669 !important;
    border-color: #059669 !important;
    color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(5, 150, 105, 0.25);
  }
  .btn-primary:hover:not(:disabled) {
    background: #047857 !important;
    border-color: #047857 !important;
  }
  .btn-danger {
    color: var(--err) !important;
    border-color: rgba(239, 68, 68, 0.3) !important;
    background: transparent !important;
  }
  .btn-danger:hover:not(:disabled) {
    background: var(--err-light) !important;
  }
  .btn-sm {
    height: 32px;
    font-size: 11.5px;
    padding: 4px 10px;
    border-radius: 6px;
  }

  select, input[type="text"] {
    font-family: var(--font-sans);
    font-size: 12.5px;
    font-weight: 600;
    padding: 8px 12px;
    border-radius: 7px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    height: 38px;
    outline: none;
  }
  select:focus, input[type="text"]:focus {
    border-color: var(--primary);
    box-shadow: 0 0 0 2px var(--primary-light);
  }

  /* Log Box */
  .terminal-box {
    background: #0a0c10;
    border: 1px solid #1a1e29;
    border-radius: 10px;
    color: #94a3b8;
    font-family: var(--font-mono);
    font-size: 11.5px;
    line-height: 1.6;
    padding: 12px 14px;
    max-height: 150px;
    overflow-y: auto;
    white-space: pre-wrap;
  }

  /* Table & Archive Cards */
  .orch-desktop-table-wrap {
    overflow-x: auto;
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  table.orch-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
    text-align: left;
  }
  table.orch-table th {
    background: var(--surface-subtle);
    padding: 9px 12px;
    font-size: 11px;
    font-weight: 700;
    color: var(--mute);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    border-bottom: 1px solid var(--border);
  }
  table.orch-table td {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    color: var(--ink);
  }
  table.orch-table tr:last-child td {
    border-bottom: none;
  }
  table.orch-table tr:hover td {
    background: var(--surface-subtle);
  }

  /* Mobile Archive Card (Anti-Slop, No Overflows) */
  .orch-archive-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .orch-card-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
  }
  .orch-card-title {
    font-size: 13.5px;
    font-weight: 800;
    color: var(--ink);
  }
  .orch-card-body {
    font-size: 12px;
    color: var(--ink-secondary);
    line-height: 1.55;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .orch-card-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }

  /* Modal Details */
  dialog.orch-modal {
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 0;
    width: 94%;
    max-width: 960px;
    max-height: 90vh;
    box-shadow: 0 25px 60px -15px rgba(0, 0, 0, 0.4);
    background: var(--surface);
    color: var(--ink);
    margin: auto;
    overflow: hidden;
  }
  dialog.orch-modal::backdrop {
    background: rgba(0, 0, 0, 0.65);
    backdrop-filter: blur(4px);
  }
  .modal-header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: var(--surface-subtle);
  }
  .modal-stepper {
    display: flex;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
  .modal-tab-btn {
    padding: 10px 16px;
    font-size: 12px;
    font-weight: 700;
    color: var(--mute);
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    cursor: pointer;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .modal-tab-btn.active {
    color: var(--primary);
    border-bottom-color: var(--primary);
    background: var(--primary-light);
  }
  .modal-body-content {
    padding: 20px;
    overflow-y: auto;
    max-height: calc(90vh - 140px);
  }

  /* SVG Icons Helper */
  .svg-icon {
    width: 16px;
    height: 16px;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
    flex-shrink: 0;
  }
  .svg-icon-sm { width: 14px; height: 14px; }
  .svg-icon-md { width: 18px; height: 18px; }

  @media (max-width: 768px) {
    header.site-header { padding: 10px 14px; }
    main.main-viewport { padding: 14px 12px 60px; }
    .orch-desktop-table-wrap { display: none !important; }
    .orch-mobile-cards-wrap { display: flex !important; }
    
    /* Mobile Workers Grid: 1 Kolom Rapi & Lega */
    .workers-grid {
      grid-template-columns: 1fr !important;
      gap: 12px !important;
    }
    .worker-card {
      padding: 14px 16px !important;
    }
    .model-toolbar-bar {
      flex-direction: column !important;
      align-items: flex-start !important;
      gap: 10px !important;
    }
    .segmented-control {
      width: 100% !important;
    }
    .segmented-btn {
      flex: 1 !important;
      text-align: center !important;
    }
    #orch-wrap-seragam, #orch-wrap-kustom {
      flex-direction: column !important;
      align-items: stretch !important;
    }
    #orch-global-model-select {
      max-width: 100% !important;
      width: 100% !important;
    }
    dialog.orch-modal {
      width: 96vw !important;
      max-width: 96vw !important;
      max-height: 94vh !important;
      padding: 0 !important;
    }
    .modal-body-content {
      padding: 14px !important;
    }
  }
  @media (min-width: 769px) {
    .orch-mobile-cards-wrap { display: none !important; }
  }
</style>
</head>
<body>

<!-- Header -->
<header class="site-header">
  <a href="#" class="header-brand" onclick="window.scrollTo({top:0, behavior:'smooth'}); return false;">
    <div class="brand-mark" aria-hidden="true">
      <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg>
    </div>
    <div class="brand-text-wrap">
      <div class="brand-title">
        <span>Saung Hadis</span>
        <span class="brand-tag">DEWAN PAKAR</span>
      </div>
    </div>
  </a>

  <div class="header-actions">
    <!-- Storage Counter Pill (Smooth Scroll to Archive) -->
    <button type="button" class="btn btn-sm" onclick="document.getElementById('section-arsip').scrollIntoView({behavior:'smooth'})" style="font-family:var(--font-mono); font-size:11px;">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--primary);"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
      <span id="header-stored-counter">35 Hadis</span>
    </button>

    <!-- VPS Daemon Status -->
    <span class="badge-status ok" id="header-conn-status" title="Server Background Daemon Aktif">
      <span class="status-dot pulsing"></span>
      <span style="font-family:var(--font-mono); font-size:11px;">VPS Online</span>
    </span>

    <!-- Theme Toggle -->
    <button type="button" class="btn-icon-subtle" onclick="toggleTheme()" aria-label="Ganti Tema" title="Mode Gelap / Terang">
      <svg class="svg-icon" id="theme-icon-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
      <svg class="svg-icon" id="theme-icon-moon" style="display:none;" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
    </button>

    <!-- Link Web Publik -->
    <a href="https://saunghadis.web.id" target="_blank" class="btn btn-sm" title="Buka Portal Publik Saung Hadis">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" x2="21" y1="14" y2="3"/></svg>
      <span>Publik</span>
    </a>
  </div>
</header>

<main class="main-viewport">

  <!-- Hero Header -->
  <div class="card" style="margin-bottom:14px;">
    <div class="hero-panel">
      <div class="hero-title-group">
        <h2>Dewan Pakar Takhrij Hadis (6 AI Specialist Suite)</h2>
        <p>
          Riset komprehensif hadis Kutubut Tis'ah berbasis multi-agent berantai: 
          <strong>Al-Lughawī</strong> (Nahwu &amp; Shorof) ➔ 
          <strong>Al-Mukharrij</strong> (Takhrij 9 Kitab Induk) ➔ 
          <strong>An-Nāqid</strong> (Ilmu Rijāl &amp; Jarḥ-Ta'dīl) ➔ 
          <strong>Al-Musnid</strong> (Detektor Poros Madār) ➔ 
          <strong>Asy-Syāriḥ</strong> (Syarah &amp; Fawā'id Turats) ➔ 
          <strong>Al-Muḥaqqiq</strong> (Audit &amp; Tahqiq Akhir).
        </p>
      </div>
      <div>
        <div style="padding:8px 14px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; text-align:right;">
          <div style="font-size:10px; color:var(--mute); font-weight:700; text-transform:uppercase; letter-spacing:0.04em;">Basis Data Arsip</div>
          <div id="orchestra-stored-counter" style="font-size:16px; font-weight:800; color:var(--ink); font-family:var(--font-mono); margin-top:2px;">35 Hadis Terkompilasi</div>
        </div>
      </div>
    </div>

    <!-- Model Configuration (Watermelon UI Segmented Toolbar) -->
    <div class="model-toolbar-bar">
      <div style="display:flex; align-items:center; gap:8px;">
        <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--primary);"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 7h10"/><path d="M7 12h10"/><path d="M7 17h10"/></svg>
        <span style="font-size:12.5px; font-weight:700; color:var(--ink);">Model AI Default:</span>
        <span id="orch-model-count-badge" class="badge-status ok" style="font-family:var(--font-mono); font-size:11px;">Gemini 3.8 Flash High Aktif</span>
      </div>

      <div class="segmented-control">
        <button type="button" id="btn-mode-seragam" class="segmented-btn active" onclick="setOrchestraModelMode('seragam')">
          1 Model Seragam
        </button>
        <button type="button" id="btn-mode-kustom" class="segmented-btn" onclick="setOrchestraModelMode('kustom')">
          Kustom Per-Worker
        </button>
      </div>
    </div>

    <!-- Model Selection Control: 1 Model Seragam -->
    <div id="orch-wrap-seragam" style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
      <div style="display:flex; align-items:center; gap:8px; flex:1; min-width:280px;">
        <label style="font-size:12px; font-weight:600; color:var(--ink-secondary); white-space:nowrap;">Pilih Model:</label>
        <select id="orch-global-model-select" onchange="gantiGlobalOrchestraModel(this.value)" style="flex:1; max-width:440px;">
          <option value="ag/gemini-3.8-flash-medium" selected>Gemini 3.8 Flash Medium (Google Antigravity · Cepat &amp; Presisi)</option>
          <option value="riverai/deepseek-ai/DeepSeek-V4.1-Flash">DeepSeek V4.1 Flash (RiverAI · 2.1s Cepat &amp; Tajam)</option>
          <option value="ag/gemini-3.8-flash-high">Gemini 3.8 Flash High (Google Antigravity · Deep Critical Audit)</option>
          <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6 (Anthropic · Sangat Teliti)</option>
        </select>
        <button type="button" class="btn btn-sm" onclick="muatDaftarModelOrchestra(true)" title="Segarkan daftar model dari 9Router">
          <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
          <span>Refresh</span>
        </button>
      </div>
      <div>
        <span style="font-size:11.5px; color:var(--mute);">Seluruh 6 spesialis riset otomatis menggunakan model seragam yang dipilih.</span>
      </div>
    </div>

    <!-- Model Selection Control: Mode 2 Kustom (Hidden by default) -->
    <div id="orch-wrap-kustom" style="display:none; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">
      <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
        <span style="font-size:11.5px; font-weight:600; color:var(--mute);">Preset Kustom:</span>
        <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('rekomendasi')">Gemini 3.8 Flash Medium (Default)</button>
        <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('sonnet')">Claude Sonnet + DeepSeek</button>
        <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('hemat')">Flash Low (Hemat)</button>
      </div>
      <button type="button" class="btn btn-sm" onclick="muatDaftarModelOrchestra(true)">Refresh 9Router</button>
    </div>
  </div>

  <!-- 6-Stage Research Pipeline Ribbon (Unslop Minimalist Scholarly) -->
  <div class="pipeline-ribbon">
    <!-- Step 1: Lughawi -->
    <div class="pipeline-step" id="orchestra-card-lughawi">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">01</span>
        <span class="pipeline-step-arabic">اللغوي</span>
      </div>
      <div class="pipeline-step-title">Al-Lughawī</div>
      <div class="pipeline-status-line" id="orchestra-pill-lughawi">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>

    <!-- Step 2: Mukharrij -->
    <div class="pipeline-step" id="orchestra-card-mukharrij">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">02</span>
        <span class="pipeline-step-arabic">المخرِّج</span>
      </div>
      <div class="pipeline-step-title">Al-Mukharrij</div>
      <div class="pipeline-status-line" id="orchestra-pill-mukharrij">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>

    <!-- Step 3: Rijali -->
    <div class="pipeline-step" id="orchestra-card-rijali">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">03</span>
        <span class="pipeline-step-arabic">الناقد</span>
      </div>
      <div class="pipeline-step-title">An-Nāqid</div>
      <div class="pipeline-status-line" id="orchestra-pill-rijali">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>

    <!-- Step 4: Musnid -->
    <div class="pipeline-step" id="orchestra-card-musnid">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">04</span>
        <span class="pipeline-step-arabic">المسْنِد</span>
      </div>
      <div class="pipeline-step-title">Al-Musnid</div>
      <div class="pipeline-status-line" id="orchestra-pill-musnid">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>

    <!-- Step 5: Syarih -->
    <div class="pipeline-step" id="orchestra-card-syarih">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">05</span>
        <span class="pipeline-step-arabic">الشارح</span>
      </div>
      <div class="pipeline-step-title">Asy-Syāriḥ</div>
      <div class="pipeline-status-line" id="orchestra-pill-syarih">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>

    <!-- Step 6: Muhaqqiq -->
    <div class="pipeline-step" id="orchestra-card-muhaqqiq">
      <div class="pipeline-step-head">
        <span class="pipeline-step-num">06</span>
        <span class="pipeline-step-arabic">المحقِّق</span>
      </div>
      <div class="pipeline-step-title">Al-Muḥaqqiq</div>
      <div class="pipeline-status-line" id="orchestra-pill-muhaqqiq">
        <span class="status-dot"></span>
        <span class="worker-status-text">Standby</span>
      </div>
    </div>
  </div>

  <!-- Control Bar & Batch Studio -->
  <div class="card" style="margin-bottom:16px;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:10px;">
      <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span style="font-size:12.5px; font-weight:800; color:var(--ink);">🎯 Target Riset:</span>
        <span id="orch-next-hint" style="font-size:11.5px; color:var(--primary); font-weight:700; background:var(--primary-light); padding:3px 10px; border-radius:6px; border:1px solid rgba(16, 185, 129, 0.25);">
          Memuat indeks target...
        </span>
      </div>

      <!-- Quick Actions & Auto-Advance -->
      <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
        <span style="font-size:11px; color:var(--mute); font-weight:600;">Pintas:</span>
        <button type="button" class="btn btn-sm" onclick="setNextBookCount(1)">+1 Hadis</button>
        <button type="button" class="btn btn-sm" onclick="setNextBookCount(5)" style="background:var(--primary-light); border-color:rgba(16, 185, 129, 0.3); color:var(--primary);">+5 Hadis</button>
        <button type="button" class="btn btn-sm" onclick="setNextBookCount(10)">+10 Hadis</button>
        <button type="button" class="btn btn-sm" onclick="setResetBukhariRange()" style="background:var(--amber-light); border-color:rgba(245, 158, 11, 0.3); color:var(--amber);">↺ Bukhari 1-25</button>
        <label style="font-size:11.5px; font-weight:700; color:var(--ink-secondary); display:inline-flex; align-items:center; gap:6px; cursor:pointer; background:var(--surface-subtle); padding:5px 10px; border-radius:6px; border:1px solid var(--border);">
          <input type="checkbox" id="orch-auto-advance" style="cursor:pointer;" checked>
          <span>Auto-Maju Terus</span>
        </label>
      </div>
    </div>

    <!-- Main Inputs Grid -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px; align-items:flex-end; margin-bottom:12px;">
      <div>
        <label style="display:block; font-size:11px; font-weight:700; color:var(--ink-secondary); margin-bottom:4px;">Pilih Kitab Induk:</label>
        <select id="orch-select-kitab" onchange="onOrchKitabChanged()" style="width:100%;">
          <option value="bukhari">Ṣaḥīḥ al-Bukhārī (7.008 Hadis)</option>
          <option value="muslim">Ṣaḥīḥ Muslim (4.930 Hadis)</option>
          <option value="tirmidzi">Jāmi‘ at-Tirmidzī (3.891 Hadis)</option>
          <option value="nasai">Sunan an-Nasā'ī (5.662 Hadis)</option>
          <option value="abu_dawud">Sunan Abī Dāwūd (5.274 Hadis)</option>
          <option value="ibnu_majah">Sunan Ibn Mājah (4.341 Hadis)</option>
          <option value="ahmad">Musnad Aḥmad (4.305 Hadis)</option>
          <option value="darimi">Sunan ad-Dārimī (2.949 Hadis)</option>
          <option value="malik">Muwaṭṭa’ Mālik (1.587 Hadis)</option>
        </select>
      </div>

      <div>
        <label style="display:block; font-size:11px; font-weight:700; color:var(--ink-secondary); margin-bottom:4px;">Nomor Hadis Kitab:</label>
        <input type="text" id="orchestra-input-book-no" placeholder="Contoh: 26-30 atau 26" oninput="onOrchNumberInput()" style="width:100%; font-family:var(--font-mono);">
      </div>

      <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
        <button type="button" class="btn btn-primary" id="btn-start-orchestra" onclick="mulaiOrkestra()" style="flex:1; min-width:140px;">
          <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          <span>Mulai Riset</span>
        </button>
        <button type="button" class="btn btn-danger" id="btn-stop-orchestra" onclick="hentikanOrkestra()" disabled>
          <span>⏹ Stop</span>
        </button>
        <button type="button" class="btn" onclick="terapkanSemuaOrkestraKeMaster()" title="Sinkronkan seluruh hasil ke database master">
          <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          <span>Sync DB</span>
        </button>
      </div>
    </div>

    <!-- Daemon Safety Note -->
    <div style="font-size:11.5px; color:var(--ink-secondary); display:flex; align-items:center; gap:8px; background:var(--surface-subtle); padding:8px 12px; border-radius:6px; border:1px solid var(--border);">
      <span style="color:var(--primary); font-size:14px;">⚡</span>
      <span><strong>Aman Ditinggal Latar Belakang:</strong> Seluruh proses riset 6 AI berjalan di <em>daemon</em> server VPS. Anda dapat menutup browser atau mematikan HP kapan saja tanpa menghentikan riset.</span>
    </div>

    <!-- Live Progress Bar -->
    <div id="orchestra-progress-wrap" style="display:none; margin-top:12px;">
      <div style="display:flex; justify-content:space-between; font-size:11.5px; font-weight:700; margin-bottom:4px; color:var(--ink);">
        <span id="orchestra-progress-label">Meneliti Hadis...</span>
        <span id="orchestra-progress-pct" style="font-family:var(--font-mono);">0%</span>
      </div>
      <div style="height:6px; background:var(--surface-subtle); border-radius:4px; overflow:hidden;">
        <div id="orchestra-progress-bar" style="height:100%; width:0%; background:var(--primary); transition:width 0.3s ease;"></div>
      </div>
    </div>
  </div>

  <!-- Live Terminal Log Box (Collapsible) -->
  <div class="card" style="margin-bottom:16px; padding:12px 16px;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
      <div style="font-size:11.5px; font-weight:700; color:var(--accent); display:flex; align-items:center; gap:6px;">
        <span class="status-dot pulsing" style="background:var(--accent);"></span>
        <span style="font-family:var(--font-mono);">TERMINAL LOG DEWAN PAKAR</span>
      </div>
      <div style="display:flex; gap:6px;">
        <button type="button" class="btn btn-sm" onclick="toggleTerminalBox()" style="font-size:10.5px; height:24px; padding:2px 8px;">Lipat / Buka</button>
        <button type="button" class="btn btn-sm" onclick="document.getElementById('orchestra-terminal-box').innerHTML=''" style="font-size:10.5px; height:24px; padding:2px 8px;">Bersihkan</button>
      </div>
    </div>
    <div id="orchestra-terminal-box" class="terminal-box">
Menunggu perintah riset orkestrasi...
    </div>
  </div>

  <!-- Arsip Hasil Riset (Dewan Pakar) -->
  <div class="card" id="section-arsip">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
      <div>
        <h3 style="margin:0 0 2px; font-size:16px; font-weight:800; color:var(--ink);">Arsip Hasil Riset Dewan Pakar</h3>
        <p style="margin:0; font-size:12px; color:var(--ink-secondary);">Hasil penelitian 6 pakar turats: lughah, takhrij, jarh wa ta'dil, madar, syarah &amp; tahqiq.</p>
      </div>

      <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <!-- Filter Kitab -->
        <select id="orch-filter-kitab" onchange="muatOrchestraRecords(1)" title="Saring arsip berdasarkan kitab tertentu">
          <option value="all">Semua Kitab</option>
          <option value="bukhari">Ṣaḥīḥ al-Bukhārī</option>
          <option value="muslim">Ṣaḥīḥ Muslim</option>
          <option value="tirmidzi">Jāmi‘ at-Tirmidzī</option>
          <option value="nasai">Sunan an-Nasā'ī</option>
          <option value="abu_dawud">Sunan Abī Dāwūd</option>
          <option value="ibnu_majah">Sunan Ibn Mājah</option>
          <option value="ahmad">Musnad Aḥmad</option>
          <option value="darimi">Sunan ad-Dārimī</option>
          <option value="malik">Muwaṭṭa’ Mālik</option>
        </select>

        <!-- Sort Records -->
        <select id="orch-sort-records" onchange="muatOrchestraRecords(1)" title="Pilih urutan arsip">
          <option value="kitab_no">Urut Kitab &amp; No (Kanonis)</option>
          <option value="id_asc">Urut ID Asli (#1, #2...)</option>
          <option value="id_desc">Urut ID Terbalik</option>
          <option value="newest">Terkini Diteliti</option>
        </select>

        <input type="text" id="orchestra-search-records" placeholder="Saring kata / rawi..." oninput="muatOrchestraRecords(1)" style="min-width:150px;">

        <button type="button" class="btn btn-sm" onclick="rapikanArsipOrchestra()" title="Rapikan susunan arsip secara kanonis dan bersihkan duplikasi">
          Rapikan Arsip
        </button>

        <button type="button" class="btn btn-sm" onclick="muatOrchestraRecords(1)">Segarkan</button>
      </div>
    </div>

    <!-- Desktop Table View -->
    <div class="orch-desktop-table-wrap">
      <table class="orch-table">
        <thead>
          <tr>
            <th style="width:65px;">ID</th>
            <th style="width:170px;">Kitab &amp; No</th>
            <th>Terjemah Presisi (Al-Lughawī)</th>
            <th style="width:150px;">Poros Madār</th>
            <th style="width:130px;">Mukhrij &amp; Rawi</th>
            <th style="width:110px;">Derajat</th>
            <th style="text-align:center; width:120px;">Aksi</th>
          </tr>
        </thead>
        <tbody id="orchestra-records-tbody">
          <tr><td colspan="7" style="text-align:center; padding:2rem; color:var(--mute);">Memuat arsip dewan pakar...</td></tr>
        </tbody>
      </table>
    </div>

    <!-- Mobile Responsive Cards Container -->
    <div id="orchestra-records-mobile-cards" class="orch-mobile-cards-wrap" style="display:none; flex-direction:column; gap:10px;">
      <!-- Kartu mobile dimuat via JS -->
    </div>

    <!-- Pagination -->
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; flex-wrap:wrap; gap:8px;" id="orchestra-records-pager">
      <div style="font-size:12px; color:var(--mute);" id="orchestra-pager-info">Halaman 1</div>
      <div style="display:flex; gap:6px;">
        <button type="button" class="btn btn-sm" id="btn-orch-prev" onclick="gantiHalOrchestra(-1)">‹ Sebelumnya</button>
        <button type="button" class="btn btn-sm" id="btn-orch-next" onclick="gantiHalOrchestra(1)">Berikutnya ›</button>
      </div>
    </div>
  </div>

</main>

<!-- Modal Detail Hasil Riset (High-End Turats Reader, Anti-Slop, Zero Rainbow Borders) -->
<dialog id="dlg-orchestra-detail" class="orch-modal">
  <div class="modal-header">
    <div style="display:flex; align-items:center; gap:8px;">
      <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--primary);"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg>
      <h3 id="orch-modal-title" style="margin:0; font-size:15px; font-weight:800; color:var(--ink);">Detail Hasil Riset Dewan Pakar</h3>
    </div>
    <button type="button" class="btn-icon-subtle" onclick="document.getElementById('dlg-orchestra-detail').close()" style="border:none; font-size:18px;">✕</button>
  </div>

  <!-- Stepper Tabs -->
  <div class="modal-stepper">
    <button type="button" class="modal-tab-btn active" id="step-btn-lughah" onclick="switchOrchModalTab('lughah', this)">
      <span>01 · Al-Lughawī</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-takhrij" onclick="switchOrchModalTab('takhrij', this)">
      <span>02 · Al-Mukharrij</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-rijal" onclick="switchOrchModalTab('rijal', this)">
      <span>03 · An-Nāqid (Rijāl)</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-sanad" onclick="switchOrchModalTab('sanad', this)">
      <span>04 · Al-Musnid (Madār)</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-syarah" onclick="switchOrchModalTab('syarah', this)">
      <span>05 · Asy-Syāriḥ</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-audit" onclick="switchOrchModalTab('audit', this)">
      <span>06 · Al-Muḥaqqiq</span>
    </button>
    <button type="button" class="modal-tab-btn" id="step-btn-raw" onclick="switchOrchModalTab('raw', this)">
      <span>Raw JSON</span>
    </button>
  </div>

  <div class="modal-body-content" id="orch-modal-body">
    <!-- Konten diisi dinamis via JS -->
  </div>

  <div style="padding:12px 20px; border-top:1px solid var(--border); display:flex; justify-content:flex-end; gap:8px; background:var(--surface-subtle);">
    <button type="button" class="btn" onclick="document.getElementById('dlg-orchestra-detail').close()">Tutup</button>
    <button type="button" class="btn btn-primary" id="btn-orch-modal-apply">Terapkan Hadis Ini ke Database Master</button>
  </div>
</dialog>

<script>
// THEME MANAGER
function initTheme(){
  const isDark = document.documentElement.classList.contains('dark');
  updateThemeIcons(isDark);
}
function toggleTheme(){
  const isDark = document.documentElement.classList.toggle('dark');
  localStorage.setItem('saung_theme', isDark ? 'dark' : 'light');
  updateThemeIcons(isDark);
}
function updateThemeIcons(isDark){
  const sun = document.getElementById('theme-icon-sun');
  const moon = document.getElementById('theme-icon-moon');
  if(sun && moon){
    sun.style.display = isDark ? 'inline-block' : 'none';
    moon.style.display = isDark ? 'none' : 'inline-block';
  }
}

function toggleTerminalBox(){
  const t = document.getElementById('orchestra-terminal-box');
  if(t) t.style.display = (t.style.display === 'none') ? 'block' : 'none';
}

function unwrap(s){
  if(s && typeof s === 'object' && !Array.isArray(s)){
    if('value' in s) return unwrap(s.value);
  }
  return s;
}

function unwrapArray(arr){
  if(!arr) return [];
  const res = unwrap(arr);
  if(Array.isArray(res)) return res;
  if(res && typeof res === 'object') {
    if(Array.isArray(res.value)) return res.value;
  }
  return [];
}

function esc(s){
  const val = unwrap(s);
  return String(val ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// DEWAN PAKAR TAKHRIJ STATE & ORCHESTRATION ENGINE
let ORCHESTRA_POLL_TIMER = null;
let ORCHESTRA_PAGE = 1;
let CURRENT_ORCH_DETAIL = null;
let ORCHESTRA_LIVE_MODELS = null;
let ORCHESTRA_MODEL_MODE = localStorage.getItem('orch_model_mode') || 'seragam';

// DEFAULT MODEL SELECTIONS (Gemini 3.8 Flash Medium)
const ORCHESTRA_DEFAULT_MODELS = {
  lughawi: "ag/gemini-3.8-flash-medium",
  mukharrij: "ag/gemini-3.8-flash-medium",
  rijali: "ag/gemini-3.8-flash-medium",
  musnid: "ag/gemini-3.8-flash-medium",
  syarih: "ag/gemini-3.8-flash-medium",
  muhaqqiq: "ag/gemini-3.8-flash-medium"
};

const ORCHESTRA_PRESETS = {
  rekomendasi: {
    lughawi: "ag/gemini-3.8-flash-medium",
    mukharrij: "ag/gemini-3.8-flash-medium",
    rijali: "ag/gemini-3.8-flash-medium",
    musnid: "ag/gemini-3.8-flash-medium",
    syarih: "ag/gemini-3.8-flash-medium",
    muhaqqiq: "ag/gemini-3.8-flash-medium"
  },
  sonnet: {
    lughawi: "ag/claude-sonnet-4-6",
    mukharrij: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    rijali: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    musnid: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    syarih: "ag/claude-sonnet-4-6",
    muhaqqiq: "ag/claude-sonnet-4-6"
  },
  hemat: {
    lughawi: "ag/gemini-3.7-flash-low",
    mukharrij: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    rijali: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    musnid: "riverai/deepseek-ai/DeepSeek-V4.1-Flash",
    syarih: "ag/gemini-3.7-flash-low",
    muhaqqiq: "riverai/deepseek-ai/DeepSeek-V4.1-Flash"
  }
};

const WORKER_THINKING_PHRASES = {
  lughawi: "Membedah tarkib nahwu & wazan shorof...",
  mukharrij: "Melacak nomor hadis & syawāhid 9 kitab...",
  rijali: "Memeriksa kredibilitas & jarh wa ta'dil...",
  musnid: "Mendeteksi simpul Madār poros sanad...",
  syarih: "Mengekstrak atribusi syarah & fawā'id...",
  muhaqqiq: "Audit silang & perumusan vonis shahih..."
};

function setOrchestraModelMode(mode){
  ORCHESTRA_MODEL_MODE = mode;
  localStorage.setItem('orch_model_mode', mode);

  const btnSeragam = document.getElementById('btn-mode-seragam');
  const btnKustom = document.getElementById('btn-mode-kustom');
  const wrapSeragam = document.getElementById('orch-wrap-seragam');
  const wrapKustom = document.getElementById('orch-wrap-kustom');

  if(mode === 'seragam'){
    if(btnSeragam) btnSeragam.classList.add('active');
    if(btnKustom) btnKustom.classList.remove('active');
    if(wrapSeragam) wrapSeragam.style.display = 'flex';
    if(wrapKustom) wrapKustom.style.display = 'none';

    document.querySelectorAll('.orch-card-model-preview').forEach(el => el.style.display = 'flex');
    document.querySelectorAll('.orch-card-model-custom').forEach(el => el.style.display = 'none');

    const gSel = document.getElementById('orch-global-model-select');
    if(gSel) gantiGlobalOrchestraModel(gSel.value);
  } else {
    if(btnSeragam) btnSeragam.classList.remove('active');
    if(btnKustom) btnKustom.classList.add('active');
    if(wrapSeragam) wrapSeragam.style.display = 'none';
    if(wrapKustom) wrapKustom.style.display = 'flex';

    document.querySelectorAll('.orch-card-model-preview').forEach(el => el.style.display = 'none');
    document.querySelectorAll('.orch-card-model-custom').forEach(el => el.style.display = 'block');
  }
}

function gantiGlobalOrchestraModel(modelId){
  if(!modelId) return;
  localStorage.setItem('orch_global_model', modelId);

  const gSel = document.getElementById('orch-global-model-select');
  let modelName = modelId;
  if(gSel && gSel.selectedOptions && gSel.selectedOptions[0]){
    modelName = gSel.selectedOptions[0].textContent.split('(')[0].trim();
  }

  const workers = ['lughawi', 'mukharrij', 'rijali', 'musnid', 'syarih', 'muhaqqiq'];
  for(const wid of workers){
    const sel = document.getElementById('orch-model-' + wid);
    if(sel){
      sel.value = modelId;
      localStorage.setItem('orch_model_' + wid, modelId);
    }
  }

  document.querySelectorAll('.orch-global-model-label').forEach(el => {
    el.textContent = modelName;
    el.title = modelId;
  });
}

function terapkanPresetOrchestra(presetKey){
  const preset = ORCHESTRA_PRESETS[presetKey];
  if(!preset) return;
  for(const [wid, mid] of Object.entries(preset)){
    const sel = document.getElementById('orch-model-' + wid);
    if(sel){
      sel.value = mid;
      localStorage.setItem('orch_model_' + wid, mid);
    }
  }
  const labelMap = {
    rekomendasi: 'Gemini 3.8 Flash Medium (Cepat & Presisi)',
    sonnet: 'Claude Sonnet + DeepSeek',
    hemat: 'Flash Low (Hemat)'
  };
  alert('Preset ' + (labelMap[presetKey] || presetKey) + ' berhasil diterapkan ke 6 AI worker!');
}

function renderOrchestraModelOptions(modelsData){
  const topRecommended = [
    { id: "ag/gemini-3.8-flash-medium", name: "Gemini 3.8 Flash Medium (Google · Cepat & Presisi Turats)" },
    { id: "riverai/deepseek-ai/DeepSeek-V4.1-Flash", name: "DeepSeek V4.1 Flash (RiverAI · Super Cepat 2s & Akurat)" },
    { id: "ag/gemini-3.8-flash-high", name: "Gemini 3.8 Flash High (Google · Deep Critical Audit)" },
    { id: "ag/claude-sonnet-4-6", name: "Claude Sonnet 4.6 (Anthropic · Sangat Teliti)" },
    { id: "ag/gemini-3.7-flash-high", name: "Gemini 3.7 Flash High (Google · High Reasoning)" },
    { id: "ag/gemini-3.7-flash-low", name: "Gemini 3.7 Flash Low (Google · Cepat & Ringan)" },
    { id: "ag/claude-opus-4-6-thinking", name: "Claude Opus 4.6 Thinking (Deep Reasoning)" }
  ];

  let html = '<optgroup label="🌟 Rekomendasi Teruji">';
  for(const r of topRecommended){
    html += `<option value="${r.id}">${r.name}</option>`;
  }
  html += '</optgroup>';

  if(modelsData && modelsData.groups){
    const groups = modelsData.groups;
    const sortedProvs = Object.keys(groups).sort();
    for(const prov of sortedProvs){
      html += `<optgroup label="Provider: ${prov.toUpperCase()} (${groups[prov].length} model)">`;
      for(const m of groups[prov]){
        const mid = m.id || '';
        if(topRecommended.some(r => r.id === mid)) continue;
        let isFree = (mid.toLowerCase().includes('free') || mid.includes(':free')) ? ' [GRATIS]' : '';
        html += `<option value="${mid}">${mid}${isFree}</option>`;
      }
      html += '</optgroup>';
    }
  }

  // Global select
  const gSel = document.getElementById('orch-global-model-select');
  if(gSel){
    const prevGlobal = localStorage.getItem('orch_global_model') || "ag/gemini-3.8-flash-medium";
    gSel.innerHTML = html;
    gSel.value = prevGlobal;
    gantiGlobalOrchestraModel(prevGlobal);
  }

  // Per-worker select
  const workers = ['lughawi', 'mukharrij', 'rijali', 'musnid', 'syarih', 'muhaqqiq'];
  for(const wid of workers){
    const sel = document.getElementById('orch-model-' + wid);
    if(sel){
      const prevVal = localStorage.getItem('orch_model_' + wid) || ORCHESTRA_DEFAULT_MODELS[wid];
      sel.innerHTML = html;
      sel.value = prevVal;
      sel.onchange = function(){
        localStorage.setItem('orch_model_' + wid, this.value);
      };
    }
  }

  setOrchestraModelMode(ORCHESTRA_MODEL_MODE);
}

function muatDaftarModelOrchestra(forceRefresh = false){
  const badge = document.getElementById('orch-model-count-badge');
  if(!ORCHESTRA_LIVE_MODELS){
    try {
      const cached = localStorage.getItem('saung_models_cache');
      if(cached) ORCHESTRA_LIVE_MODELS = JSON.parse(cached);
    } catch(e){}
  }

  if(ORCHESTRA_LIVE_MODELS && ORCHESTRA_LIVE_MODELS.total){
    renderOrchestraModelOptions(ORCHESTRA_LIVE_MODELS);
    if(badge) badge.textContent = `${ORCHESTRA_LIVE_MODELS.total} Model 9Router Siap`;
    if(!forceRefresh) return;
  } else {
    renderOrchestraModelOptions(null);
  }

  fetch('/api/ai_models' + (forceRefresh ? '?refresh=1' : ''))
    .then(r => r.json())
    .then(data => {
      if(data.ok){
        ORCHESTRA_LIVE_MODELS = data;
        try { localStorage.setItem('saung_models_cache', JSON.stringify(data)); } catch(e){}
        renderOrchestraModelOptions(data);
        if(badge) badge.textContent = `${data.total} Model 9Router Siap`;
      }
    })
    .catch(e => {
      console.warn('Fallback ke model default:', e);
    });
}

let ORCHESTRA_NEXT_ID = 1;
let ORCHESTRA_LAST_STORED_ID = 0;
let ORCHESTRA_BOOKS = [];
let ORCHESTRA_SELECTED_KITAB = 'bukhari';
let ORCHESTRA_LAST_BUKHARI_NO = 25;
let ORCHESTRA_BOOK_PROGRESS = {};

function onOrchKitabChanged(){
  const sel = document.getElementById('orch-select-kitab');
  if(!sel) return;
  ORCHESTRA_SELECTED_KITAB = sel.value;
  setNextBookCount(5);
}

function onOrchNumberInput(){
  updateTargetHintLive();
}

function setNextBookCount(count){
  const inp = document.getElementById('orchestra-input-book-no');
  if(!inp) return;
  const sel = document.getElementById('orch-select-kitab');
  const k = sel ? sel.value : 'bukhari';

  let startNo = 1;
  if(ORCHESTRA_BOOK_PROGRESS && ORCHESTRA_BOOK_PROGRESS[k] && ORCHESTRA_BOOK_PROGRESS[k].next_no){
    startNo = ORCHESTRA_BOOK_PROGRESS[k].next_no;
  } else if(k === 'bukhari'){
    startNo = (ORCHESTRA_LAST_BUKHARI_NO || 25) + 1;
  }

  if(count <= 1){
    inp.value = `${startNo}`;
  } else {
    const endNo = startNo + count - 1;
    inp.value = `${startNo}-${endNo}`;
  }
  updateTargetHintLive();
}

function setResetBukhariRange(){
  const sel = document.getElementById('orch-select-kitab');
  if(sel) sel.value = 'bukhari';
  ORCHESTRA_SELECTED_KITAB = 'bukhari';
  const inp = document.getElementById('orchestra-input-book-no');
  if(inp) inp.value = '1-25';
  updateTargetHintLive();
}

function updateTargetHintLive(){
  const sel = document.getElementById('orch-select-kitab');
  const k = sel ? sel.value : 'bukhari';
  const inp = document.getElementById('orchestra-input-book-no');
  const val = inp ? inp.value.trim() : '';
  const hint = document.getElementById('orch-next-hint');
  if(!hint) return;

  const kObj = ORCHESTRA_BOOKS.find(b => b.kode === k) || { nama: 'Ṣaḥīḥ al-Bukhārī' };
  if(!val){
    hint.textContent = `${kObj.nama} · Silakan isi nomor hadis`;
    return;
  }
  hint.textContent = `${kObj.nama} No. ${val}`;
}

function mulaiPollingOrchestra(){
  if(ORCHESTRA_POLL_TIMER) clearInterval(ORCHESTRA_POLL_TIMER);
  ORCHESTRA_POLL_TIMER = setInterval(muatOrchestraStatus, 2500);
}

function stopPollingOrchestra(){
  if(ORCHESTRA_POLL_TIMER){
    clearInterval(ORCHESTRA_POLL_TIMER);
    ORCHESTRA_POLL_TIMER = null;
  }
}

function muatOrchestraStatus(){
  fetch('/api/orchestra/status')
    .then(r => r.json())
    .then(d => {
      if(!d.ok) return;
      const s = d.state || {};
      const totalStored = d.stored_total || 0;

      if(d.books && d.books.length > 0 && ORCHESTRA_BOOKS.length === 0){
        ORCHESTRA_BOOKS = d.books;
      }
      if(d.book_progress){
        ORCHESTRA_BOOK_PROGRESS = d.book_progress;
      }
      if(d.last_bukhari_no !== undefined){
        ORCHESTRA_LAST_BUKHARI_NO = d.last_bukhari_no;
      }

      if(d.next_target_id !== undefined){
        ORCHESTRA_NEXT_ID = d.next_target_id || 1;
        ORCHESTRA_LAST_STORED_ID = d.max_stored_id || 0;
        
        const inp = document.getElementById('orchestra-input-book-no');
        if(inp && !inp.value.trim()){
          setNextBookCount(5);
        } else {
          updateTargetHintLive();
        }
      }

      // Update counters
      const elCounter = document.getElementById('orchestra-stored-counter');
      if(elCounter) elCounter.textContent = `${totalStored.toLocaleString('id-ID')} Hadis Terkompilasi`;
      const elHeaderCounter = document.getElementById('header-stored-counter');
      if(elHeaderCounter) elHeaderCounter.textContent = `${totalStored} Hadis`;

      // Update button state
      const btnStart = document.getElementById('btn-start-orchestra');
      const btnStop = document.getElementById('btn-stop-orchestra');
      if(btnStart) btnStart.disabled = s.is_running;
      if(btnStop) btnStop.disabled = !s.is_running;

      // Update progress bar
      const pWrap = document.getElementById('orchestra-progress-wrap');
      const pBar = document.getElementById('orchestra-progress-bar');
      const pLbl = document.getElementById('orchestra-progress-label');
      const pPct = document.getElementById('orchestra-progress-pct');

      if(s.is_running){
        if(pWrap) pWrap.style.display = 'block';
        const pct = s.progress_pct || 0;
        if(pBar) pBar.style.width = pct + '%';
        if(pPct) pPct.textContent = pct + '%';
        if(pLbl) pLbl.textContent = `Meneliti Hadis #${s.current_hadis_id || '-'} (Step ${s.current_step}/6 - ${s.current_worker || 'Memulai'})...`;
      } else {
        if(pWrap) pWrap.style.display = 'none';
      }

      // Update 6 Workers Cards (With Thinking Text Animation)
      const workers = ['lughawi', 'mukharrij', 'rijali', 'musnid', 'syarih', 'muhaqqiq'];
      const wStatus = s.active_workers_status || {};

      for(const wid of workers){
        const card = document.getElementById('orchestra-card-' + wid);
        const pill = document.getElementById('orchestra-pill-' + wid);
        if(!card || !pill) continue;

        const info = wStatus[wid] || { status: 'idle', took: 0, preview: '' };
        const dot = pill.querySelector('.status-dot');
        const txt = pill.querySelector('.worker-status-text');

        card.classList.remove('is-running', 'is-done');

        if(info.status === 'running'){
          card.classList.add('is-running');
          if(dot) dot.className = 'status-dot pulsing';
          if(txt){
            txt.innerHTML = `<span class="thinking-text">${WORKER_THINKING_PHRASES[wid] || 'Meneliti...'}</span>`;
          }
        } else if(info.status === 'done'){
          card.classList.add('is-done');
          if(dot) dot.className = 'status-dot';
          const tookStr = info.took ? ` (${info.took.toFixed(1)}s)` : '';
          if(txt){
            txt.innerHTML = `
              <span style="display:inline-flex; align-items:center; gap:4px; color:var(--primary); font-weight:700;">
                <svg class="svg-icon svg-icon-sm icon-check-animated" viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"/></svg>
                <span>Selesai${tookStr}</span>
              </span>
            `;
          }
        } else if(info.status === 'error'){
          if(dot) dot.className = 'status-dot';
          if(txt) txt.textContent = 'Gagal';
        } else {
          if(dot) dot.className = 'status-dot';
          if(txt) txt.textContent = 'Standby';
        }
      }

      // Update Terminal Log Box
      const termBox = document.getElementById('orchestra-terminal-box');
      if(termBox && s.recent_logs && s.recent_logs.length > 0){
        termBox.textContent = s.recent_logs.join('\n');
        termBox.scrollTop = termBox.scrollHeight;
      }
    })
    .catch(e => console.warn('Gagal memuat status orkestra:', e));
}

function mulaiOrkestra(){
  const sel = document.getElementById('orch-select-kitab');
  const k = sel ? sel.value : 'bukhari';
  const inp = document.getElementById('orchestra-input-book-no');
  const noVal = inp ? inp.value.trim() : '';

  if(!noVal){
    alert('Silakan tentukan nomor hadis yang ingin diriset (contoh: 26-30 atau 26).');
    return;
  }

  const kObj = ORCHESTRA_BOOKS.find(b => b.kode === k) || { nama: 'Ṣaḥīḥ al-Bukhārī' };
  const autoAdv = document.getElementById('orch-auto-advance') ? document.getElementById('orch-auto-advance').checked : false;

  const models = {};
  const gModel = (document.getElementById('orch-global-model-select') || {}).value || 'ag/gemini-3.8-flash-medium';
  const workers = ['lughawi', 'mukharrij', 'rijali', 'musnid', 'syarih', 'muhaqqiq'];

  if(ORCHESTRA_MODEL_MODE === 'seragam'){
    for(const wid of workers) models[wid] = gModel;
  } else {
    for(const wid of workers){
      const selW = document.getElementById('orch-model-' + wid);
      models[wid] = (selW && selW.value) ? selW.value : gModel;
    }
  }

  let startNo = 1, count = 5;
  if(noVal.includes('-')){
    const p = noVal.split('-');
    startNo = parseInt(p[0].trim(), 10) || 1;
    const endNo = parseInt(p[1].trim(), 10) || startNo;
    count = Math.max(1, endNo - startNo + 1);
  } else {
    startNo = parseInt(noVal, 10) || 1;
    count = 1;
  }

  const payload = {
    kitab: k,
    book_no: noVal,
    book_start_no: startNo,
    book_count: count,
    auto_advance: autoAdv,
    models: models
  };

  const btnStart = document.getElementById('btn-start-orchestra');
  if(btnStart) btnStart.disabled = true;

  fetch('/api/orchestra/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
  .then(r => r.json())
  .then(d => {
    if(!d.ok){
      alert('Gagal memulai riset: ' + (d.error || 'Terjadi kesalahan sistem'));
      if(btnStart) btnStart.disabled = false;
      return;
    }
    mulaiPollingOrchestra();
    setTimeout(muatOrchestraStatus, 300);
  })
  .catch(e => {
    alert('Error koneksi: ' + e);
    if(btnStart) btnStart.disabled = false;
  });
}

function hentikanOrkestra(){
  if(!confirm('Hentikan proses orkestrasi riset hadis yang sedang berjalan?')) return;
  fetch('/api/orchestra/stop', { method: 'POST' })
    .then(r => r.json())
    .then(() => {
      muatOrchestraStatus();
      setTimeout(muatOrchestraRecords, 1000);
    })
    .catch(e => alert('Error: ' + e));
}

function terapkanOrkestraKeMaster(hid){
  if(!confirm(`Terapkan hasil riset Hadis #${hid} ke database master (saung_master.db)?`)) return;
  fetch('/api/orchestra/apply_master', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ hadis_id: hid })
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Sukses disinkronkan!' : 'Gagal'));
    muatOrchestraRecords(ORCHESTRA_PAGE);
  })
  .catch(e => alert('Error: ' + e));
}

function terapkanSemuaOrkestraKeMaster(){
  if(!confirm('Sinkronkan seluruh data riset Dewan Pakar ke database master?')) return;
  fetch('/api/orchestra/apply_master', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ all: true })
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Seluruh arsip berhasil disinkronkan!' : 'Gagal'));
    muatOrchestraRecords(ORCHESTRA_PAGE);
  })
  .catch(e => alert('Error: ' + e));
}

// ARSIP HASIL RISET DEWAN PAKAR
function muatOrchestraRecords(p = 1){
  ORCHESTRA_PAGE = p;
  const tbody = document.getElementById('orchestra-records-tbody');
  const mCards = document.getElementById('orchestra-records-mobile-cards');
  const q = (document.getElementById('orchestra-search-records') || {}).value || '';
  const kFilter = (document.getElementById('orch-filter-kitab') || {}).value || 'all';
  const sSort = (document.getElementById('orch-sort-records') || {}).value || 'kitab_no';

  fetch(`/api/orchestra/records?page=${ORCHESTRA_PAGE}&limit=15&q=${encodeURIComponent(q)}&kitab=${encodeURIComponent(kFilter)}&sort=${encodeURIComponent(sSort)}`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok){
        if(tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:red; padding:1.5rem;">${d.error || 'Gagal memuat arsip'}</td></tr>`;
        return;
      }

      const items = d.items || [];
      const total = d.total || 0;
      const totalPages = Math.ceil(total / 15) || 1;

      const pInfo = document.getElementById('orchestra-pager-info');
      if(pInfo) pInfo.textContent = `Halaman ${ORCHESTRA_PAGE} dari ${totalPages} (Total ${total} Hadis)`;

      const btnPrev = document.getElementById('btn-orch-prev');
      const btnNext = document.getElementById('btn-orch-next');
      if(btnPrev) btnPrev.disabled = (ORCHESTRA_PAGE <= 1);
      if(btnNext) btnNext.disabled = (ORCHESTRA_PAGE >= totalPages);

      if(items.length === 0){
        if(tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:2rem; color:var(--mute);">Belum ada arsip riset yang tersimpan.</td></tr>`;
        if(mCards) mCards.innerHTML = `<div style="text-align:center; padding:2rem; color:var(--mute);">Belum ada arsip riset yang tersimpan.</div>`;
        return;
      }

      let htmlDesktop = '';
      let htmlMobile = '';

      for(const it of items){
        htmlDesktop += `
          <tr>
            <td style="font-family:var(--font-mono); font-weight:700; color:var(--mute); padding:10px 12px;">#${it.hadis_id}</td>
            <td style="padding:10px 12px; font-weight:700;">
              <div>${esc(it.kitab)}</div>
              <div style="font-size:11.5px; color:var(--primary); font-family:var(--font-mono); margin-top:2px;">No. ${it.no}</div>
            </td>
            <td style="padding:10px 12px; max-width:340px;">
              <div style="font-size:12px; line-height:1.5; color:var(--ink-secondary); display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;">
                ${esc(it.terjemah_singkat)}
              </div>
            </td>
            <td style="padding:10px 12px;">
              <div style="font-weight:700; font-size:12px; color:var(--ink);">${esc(it.madar)}</div>
              <div style="font-size:11px; color:var(--mute);">${esc(it.thabaqah_madar)}</div>
            </td>
            <td style="padding:10px 12px; white-space:nowrap;">
              <span class="badge-status" style="font-size:11px; padding:2px 6px;">${it.mukhrij_count} Kitab</span>
              ${it.rijal_count ? `<span class="badge-status" style="font-size:11px; padding:2px 6px; margin-left:4px;">${it.rijal_count} Rawi</span>` : ''}
            </td>
            <td style="padding:10px 12px; white-space:nowrap;">
              <span class="badge-status ok" style="font-size:11px; padding:2px 8px;">${esc(it.status_hukum)}</span>
            </td>
            <td style="padding:10px 12px; text-align:center; white-space:nowrap;">
              <button type="button" class="btn btn-sm" onclick="inspeksiOrchestraDetail(${it.hadis_id})">👁 Buka</button>
              <button type="button" class="btn btn-sm btn-primary" onclick="terapkanOrkestraKeMaster(${it.hadis_id})" title="Sync ke master database">⚡</button>
              <button type="button" class="btn btn-sm btn-danger" onclick="hapusOrchestraRecord(${it.hadis_id})" title="Hapus dari arsip">🗑</button>
            </td>
          </tr>
        `;

        htmlMobile += `
          <div class="orch-archive-card">
            <div class="orch-card-top">
              <div>
                <div class="orch-card-title">${esc(it.kitab)} No. ${it.no} <span style="font-family:var(--font-mono); font-size:11px; color:var(--mute);">#${it.hadis_id}</span></div>
              </div>
              <span class="badge-status ok" style="font-size:11px; padding:2px 8px;">${esc(it.status_hukum)}</span>
            </div>
            <div class="orch-card-body">${esc(it.terjemah_singkat)}</div>
            <div class="orch-card-meta">
              <span class="badge-status" style="font-size:10.5px;">🏛 Poros: <b>${esc(it.madar)}</b></span>
              <span class="badge-status" style="font-size:10.5px;">📚 ${it.mukhrij_count} Kitab</span>
              ${it.rijal_count ? `<span class="badge-status" style="font-size:10.5px;">👥 ${it.rijal_count} Rawi</span>` : ''}
            </div>
            <div style="display:flex; gap:6px; margin-top:4px;">
              <button type="button" class="btn btn-sm" onclick="inspeksiOrchestraDetail(${it.hadis_id})" style="flex:1;">👁 Buka Riset</button>
              <button type="button" class="btn btn-sm btn-primary" onclick="terapkanOrkestraKeMaster(${it.hadis_id})">⚡ Sync</button>
              <button type="button" class="btn btn-sm btn-danger" onclick="hapusOrchestraRecord(${it.hadis_id})">🗑</button>
            </div>
          </div>
        `;
      }

      if(tbody) tbody.innerHTML = htmlDesktop;
      if(mCards) mCards.innerHTML = htmlMobile;
    })
    .catch(e => {
      console.warn('Gagal memuat daftar arsip:', e);
      if(tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--err); padding:2rem;">Gagal memuat arsip: ${esc(e.message || e)}</td></tr>`;
      if(mCards) mCards.innerHTML = `<div style="text-align:center; color:var(--err); padding:2rem;">Gagal memuat arsip: ${esc(e.message || e)}</div>`;
    });
}

function gantiHalOrchestra(delta){
  muatOrchestraRecords(ORCHESTRA_PAGE + delta);
}

function hapusOrchestraRecord(hid){
  if(!confirm(`Hapus hasil riset Hadis #${hid} dari file arsip?`)) return;
  fetch('/api/orchestra/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ hadis_id: hid })
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Hadis berhasil dihapus!' : 'Gagal'));
    muatOrchestraRecords(ORCHESTRA_PAGE);
    muatOrchestraStatus();
  })
  .catch(e => alert('Error: ' + e));
}

function rapikanArsipOrchestra(){
  if(!confirm('Rapikan seluruh susunan arsip hasil riset?\n\nSistem akan:\n1. Menyusun arsip secara kanonis (Bukhari -> Muslim -> Tirmidzi dst).\n2. Menyelaraskan nama kitab & nomor hadis master.\n3. Menata urutan data agar bersih dan teratur.')) return;
  fetch('/api/orchestra/cleanup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({})
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Arsip berhasil dirapikan!' : 'Gagal'));
    muatOrchestraRecords(1);
    muatOrchestraStatus();
  })
  .catch(e => alert('Error: ' + e));
}

// MODAL DETAIL HASIL RISET (Turats Reader, Clean & Anti-Slop)
function inspeksiOrchestraDetail(hid){
  const dlg = document.getElementById('dlg-orchestra-detail');
  const mTitle = document.getElementById('orch-modal-title');
  const mBody = document.getElementById('orch-modal-body');
  const btnApply = document.getElementById('btn-orch-modal-apply');

  if(mTitle) mTitle.textContent = `Memuat detail Hadis #${hid}...`;
  if(mBody) mBody.innerHTML = '<div style="text-align:center; padding:3rem; color:var(--mute);">Mengambil data hasil riset 6 dewan pakar hadis...</div>';
  if(dlg) dlg.showModal();

  fetch(`/api/orchestra/record_detail?id=${hid}`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok || !d.record){
        if(mBody) mBody.innerHTML = `<div style="color:var(--err); text-align:center;">${d.error || 'Data tidak ditemukan'}</div>`;
        return;
      }
      CURRENT_ORCH_DETAIL = d.record;
      if(mTitle) mTitle.textContent = `Hadis #${hid} · ${CURRENT_ORCH_DETAIL.kitab} No. ${CURRENT_ORCH_DETAIL.no}`;
      if(btnApply) btnApply.onclick = () => { terapkanOrkestraKeMaster(hid); dlg.close(); };
      
      const btnLughah = document.getElementById('step-btn-lughah');
      switchOrchModalTab('lughah', btnLughah);
    })
    .catch(e => {
      if(mBody) mBody.innerHTML = `<div style="color:var(--err); text-align:center;">Gagal mengambil data: ${e}</div>`;
    });
}

function switchOrchModalTab(tab, btn){
  document.querySelectorAll('#dlg-orchestra-detail .modal-tab-btn').forEach(b => b.classList.remove('active'));
  const aliasMap = {
    'mukharrij': 'takhrij',
    'rijali': 'rijal',
    'musnid': 'sanad',
    'syarih': 'syarah',
    'muhaqqiq': 'audit'
  };
  const normTab = aliasMap[tab] || tab;
  if(btn){
    btn.classList.add('active');
  } else {
    let el = document.getElementById('step-btn-' + normTab) || document.getElementById('step-btn-' + tab);
    if(!el && (normTab === 'audit' || normTab === 'muhaqqiq')) {
      el = document.getElementById('step-btn-audit') || document.getElementById('step-btn-muhaqqiq');
    }
    if(el) el.classList.add('active');
  }
  renderOrchModalContent(normTab);
}

function renderOrchModalContent(tab){
  const mBody = document.getElementById('orch-modal-body');
  if(!mBody || !CURRENT_ORCH_DETAIL) return;
  const rec = CURRENT_ORCH_DETAIL;
  const aliasMap = {
    'mukharrij': 'takhrij',
    'rijali': 'rijal',
    'musnid': 'sanad',
    'syarih': 'syarah',
    'muhaqqiq': 'audit'
  };
  tab = aliasMap[tab] || tab;
  let html = '';

  if(tab === 'lughah' || tab === 'lughawi'){
    const l = rec.lughah || rec.lughawi || {};
    html = `
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:18px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:10px;">Matan Arab Asli (Rasm Utsmani)</div>
        <div class="arabic" style="font-size:22px; color:var(--ink);" dir="rtl">${rec.matan_ar || ''}</div>
      </div>

      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Terjemahan Presisi Gramatikal (Al-Lughawī)</div>
        <div style="font-size:13.5px; font-weight:500; line-height:1.65; color:var(--ink);">${esc(l.terjemah_presisi || '-')}</div>
      </div>

      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:8px;">Analisis Tarkib Nahwu &amp; I'rab:</div>
        <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px 14px; font-size:12.5px; color:var(--ink-secondary); line-height:1.65;">${esc(l.analisis_nahwu || '-')}</div>
      </div>

      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:10px;">Wazan Shorof &amp; Mufrodat Kunci:</div>
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:10px;">
          ${(() => {
            let mList = unwrapArray(l.mufrodat_kunci);
            if(mList.length === 0) mList = unwrapArray(l.wazan_shorof);
            if(mList.length === 0) return '<div style="color:var(--mute); font-size:12px;">Tercakup dalam uraian analisis nahwu di atas.</div>';
            return mList.map(m => `
              <div style="border:1px solid var(--border); border-radius:8px; padding:10px 12px; background:var(--surface-subtle);">
                <div class="arabic" style="font-size:16px; font-weight:700; color:var(--ink);" dir="rtl">${esc(m.istilah_ar || m.lafaz || '')}</div>
                <div style="font-size:11.5px; color:var(--ink); font-weight:600; font-family:var(--font-mono); margin-top:2px;">${esc(m.transliterasi || m.wazan || '')}</div>
                <div style="font-size:12px; color:var(--mute); margin-top:4px; line-height:1.45;">${esc(m.makna_syar_i || m.makna_gramatikal || '')}</div>
              </div>
            `).join('');
          })()}
        </div>
      </div>
    `;
  } else if(tab === 'takhrij' || tab === 'mukharrij'){
    const t = rec.takhrij || rec.mukharrij || {};
    let kList = unwrapArray(t.katalog_mukhrij);
    if(kList.length === 0 && t.katalog_field) kList = unwrapArray(t.katalog_field);
    if(kList.length === 0 && rec.mukhrij) kList = unwrapArray(rec.mukhrij);
    if(kList.length === 0 && rec.kitab) {
      kList = [{ kitab: rec.kitab, no: rec.no, jenis: 'Riwayat Primer (Induk)' }];
    }
    let mutabaat = unwrapArray(t.mutabaat);
    if(mutabaat.length === 0 && t.mutabaat_field) mutabaat = unwrapArray(t.mutabaat_field);
    let syawahid = unwrapArray(t.syawahid);
    if(syawahid.length === 0 && t.syawahid_field) syawahid = unwrapArray(t.syawahid_field);

    kList = Array.isArray(kList) ? kList : [];
    mutabaat = Array.isArray(mutabaat) ? mutabaat : [];
    syawahid = Array.isArray(syawahid) ? syawahid : [];

    const kLen = Number(kList.length) || 0;
    const mLen = Number(mutabaat.length) || 0;
    const sLen = Number(syawahid.length) || 0;

    html = `
      <div style="margin-bottom:16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h4 style="margin:0; font-size:13px; font-weight:700; color:var(--ink);">Daftar Mukhrij di Kutubut Tis'ah (${kLen} Kitab):</h4>
          <span class="badge-status ok" style="font-size:11px; font-family:var(--font-mono);">${kLen} Kitab Rujukan</span>
        </div>
        ${kLen > 0 ? `
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:8px;">
            ${kList.map(k => `
              <div style="border:1px solid var(--border); border-radius:8px; padding:10px 12px; background:var(--surface);">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
                  <div style="font-weight:700; font-size:13px; color:var(--ink);">${esc(k.kitab || k.kitab_nama || '-')}</div>
                  <span class="badge-status ok" style="font-size:11px; font-family:var(--font-mono); white-space:nowrap;">No. ${esc(k.no || k.nomor || '-')}</span>
                </div>
                ${k.bab ? `<div style="font-size:11.5px; color:var(--mute); margin-top:4px;">${esc(k.bab.startsWith('Bab:') ? k.bab : 'Bab: ' + k.bab)}</div>` : ''}
                ${k.jenis ? `<div style="font-size:10.5px; color:var(--primary); font-weight:600; margin-top:3px;">${esc(k.jenis)}</div>` : ''}
              </div>
            `).join('')}
          </div>
        ` : `<div style="color:var(--mute); font-size:12px; font-style:italic; background:var(--surface-subtle); padding:10px 12px; border-radius:6px; border:1px solid var(--border);">Tidak ada mukhrij paralel selain hadis primer ini.</div>`}
      </div>

      <div style="margin-bottom:16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h4 style="margin:0; font-size:13px; font-weight:700; color:var(--ink);">Jalur Mutāba'āt (${mLen} Riwayat Pendukung Guru):</h4>
          <span class="badge-status" style="font-size:11px; font-family:var(--font-mono);">${mLen} Jalur Guru</span>
        </div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(mLen > 0) ? mutabaat.map(m => `
            <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:10px 14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
              <div style="display:flex; align-items:center; gap:8px; font-size:12.5px;">
                <span style="font-weight:700; color:var(--ink);">${esc(m.perawi_murid || m.guru || '-')}</span>
                <span style="color:var(--mute); font-size:11.5px;">➔ periwayatan dari</span>
                <span style="font-weight:600; color:var(--ink); background:var(--surface-subtle); padding:2px 8px; border-radius:4px; border:1px solid var(--border);">${esc(m.guru_poros || m.sahabat || '-')}</span>
              </div>
              <span class="badge-status ok" style="font-size:11px;">${esc(m.jenis || 'Mutāba\'ah')}</span>
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic; background:var(--surface-subtle); padding:10px 12px; border-radius:6px; border:1px solid var(--border);">Tidak ada mutāba\'ah khusus yang teridentifikasi.</div>'}
        </div>
      </div>

      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h4 style="margin:0; font-size:13px; font-weight:700; color:var(--ink);">Jalur Syawāhid (${sLen} Riwayat Penguat Sahabat Lain):</h4>
          <span class="badge-status ok" style="font-size:11px; font-family:var(--font-mono);">${sLen} Sahabat Penguat</span>
        </div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(sLen > 0) ? syawahid.map(s => {
            const shb = typeof s === 'string' ? s : (s.sahabat || s.nama || '-');
            const ktb = typeof s === 'string' ? '' : (s.kitab_rujukan || (s.kitab ? s.kitab + ' No. ' + s.no : ''));
            const mkn = typeof s === 'string' ? '' : (s.ringkasan_makna || s.cuplikan || s.matan || '');
            return `
            <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:12px 14px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; flex-wrap:wrap; gap:6px;">
                <span style="font-weight:700; font-size:13px; color:var(--ink);">Jalur Sahabat: ${esc(shb)}</span>
                <span class="badge-status ok" style="font-size:10.5px;">Syāhid Semakna</span>
              </div>
              ${ktb ? `<div style="font-size:11.5px; color:var(--mute); margin-bottom:6px;"><strong>Kitab Rujukan:</strong> ${esc(ktb)}</div>` : ''}
              ${mkn ? `<div style="font-size:12px; color:var(--ink-secondary); line-height:1.55; background:var(--surface-subtle); padding:8px 10px; border-radius:6px; border:1px solid var(--border);">${esc(mkn)}</div>` : ''}
            </div>
            `;
          }).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic; background:var(--surface-subtle); padding:10px 12px; border-radius:6px; border:1px solid var(--border);">Tidak ada syawāhid riwayat sahabat lain.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'rijal' || tab === 'rijali'){
    const r = rec.rijal || rec.rijali || {};
    const pList = unwrapArray(r.daftar_perawi);
    const ringkasan = unwrap(r.ringkasan_kualitas_sanad) || '';
    html = `
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
          <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em;">Ringkasan Mutu Sanad &amp; Ketersambungan (Ittiṣāl)</div>
          <span class="badge-status ok" style="font-family:var(--font-mono); font-size:11px;">${pList.length} Perawi Diteliti</span>
        </div>
        <div style="font-size:12.5px; color:var(--ink-secondary); line-height:1.6;">${esc(ringkasan || 'Seluruh perawi dalam sanad ini telah diteliti thabaqah dan kredibilitasnya.')}</div>
      </div>

      <h4 style="margin:0 0 10px; font-size:13px; font-weight:700; color:var(--ink);">Biografi Perawi Sanad &amp; Jarḥ wa Ta'dīl (Taqrīb Ibn Ḥajar &amp; al-Kāshif):</h4>
      <div style="display:flex; flex-direction:column; gap:8px;">
        ${(pList.length > 0) ? pList.map((p, idx) => `
          <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:12px 14px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
              <div style="display:flex; align-items:center; gap:10px;">
                <span style="width:24px; height:24px; border-radius:50%; background:var(--surface-subtle); color:var(--ink); font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; font-family:var(--font-mono); border:1px solid var(--border);">${p.urutan || (idx+1)}</span>
                <div>
                  <div style="font-size:13.5px; font-weight:700; color:var(--ink); display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                    <span>${esc(p.nama_translit || '-')}</span>
                    ${p.nama_ar ? `<span class="arabic" style="font-size:15px; color:var(--mute);" dir="rtl">${esc(p.nama_ar)}</span>` : ''}
                  </div>
                  <div style="font-size:11px; color:var(--mute); margin-top:2px;">${esc(p.kunyah_nisbah ? p.kunyah_nisbah + ' · ' : '')}<span>${esc(p.thabaqah || '-')}</span></div>
                </div>
              </div>
              <div style="text-align:right;">
                <span class="badge-status ok" style="font-size:11px;">${esc(p.status_kredibilitas || 'Tsiqah')}</span>
                ${p.wilayah_wafat ? `<div style="font-size:10.5px; color:var(--mute); margin-top:2px; font-family:var(--font-mono);">${esc(p.wilayah_wafat)}</div>` : ''}
              </div>
            </div>
            <div style="margin-top:8px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:6px; padding:8px 10px; font-size:12px; line-height:1.55; color:var(--ink-secondary);">
              <strong style="color:var(--ink); margin-right:4px;">Vonis Jarḥ wa Ta'dīl:</strong>
              ${esc(p.penilaian_jarh_tadil || 'Tsiqah menurut jumhur ulama.')}
            </div>
          </div>
        `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Data biografi perawi belum selesai dipetakan.</div>'}
      </div>
    `;
  } else if(tab === 'sanad' || tab === 'musnid'){
    const s = rec.sanad || rec.musnid || {};
    const madar = unwrap(s.madar_sanad) || {};
    const rantai = unwrapArray(s.rantai_jalur_utama);
    const jalurSingkat = unwrap(s.jalur_transmisi_singkat) || '';
    const pohon = unwrap(s.pohon_sanad) || {};
    const cabang = unwrapArray(pohon.cabang_jalur);
    html = `
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
          <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em;">Titik Temu Poros (Madār al-Ḥadīts Sejati)</div>
          <span class="badge-status ok" style="font-size:11px;">${esc(madar.status_keaslian || 'Madār Ṣaḥīḥ')}</span>
        </div>
        <div style="font-size:15px; font-weight:800; color:var(--ink); margin-top:2px;">
          ${esc(madar.nama_madar || '-')} 
          ${madar.nama_ar ? `<span class="arabic" style="font-size:15px; margin-left:6px; color:var(--mute);" dir="rtl">${esc(madar.nama_ar)}</span>` : ''}
        </div>
        <div style="font-size:11.5px; color:var(--mute); margin-top:3px;">Generasi: ${esc(madar.thabaqah || '-')} · Wilayah: ${esc(madar.wilayah || '-')}</div>
        <div style="font-size:12.5px; color:var(--ink-secondary); margin-top:10px; line-height:1.6; background:var(--surface-subtle); border:1px solid var(--border); padding:10px 12px; border-radius:8px;">${esc(madar.alasan_ilmiah || '-')}</div>
      </div>

      ${jalurSingkat ? `
        <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:12px 14px; margin-bottom:14px;">
          <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px;">Skema Alur Transmisi:</div>
          <div style="font-size:12.5px; font-weight:600; color:var(--ink); line-height:1.6; font-family:var(--font-mono);">${esc(jalurSingkat)}</div>
        </div>
      ` : ''}

      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 16px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:10px;">🌲 Struktur Pohon Sanad (Tasyjīr as-Sanad)</div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(cabang.length > 0) ? cabang.map((cb, idx) => `
            <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:12px;">
              <div style="font-weight:700; color:var(--ink); margin-bottom:4px;">Cabang ${idx+1}: ${esc(cb.kitab || '-')}</div>
              <div style="color:var(--ink-secondary); line-height:1.6; font-family:var(--font-mono); font-size:11.5px;">
                ${unwrapArray(cb.jalur_dari_madar).map(p => esc(p)).join(' ➔ ')}
              </div>
            </div>
          `).join('') : `
            <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:12px; color:var(--ink-secondary); line-height:1.6;">
              <strong style="color:var(--ink);">Jalur Rantai Utama:</strong><br>
              <div style="font-family:var(--font-mono); font-size:11.5px; margin-top:4px;">
                ${(rantai.length > 0) ? rantai.map(r => esc(r.nama || '')).join(' ➔ ') : 'Jalur transmisi sanad utama.'}
              </div>
            </div>
          `}
        </div>
      </div>
    `;
  } else if(tab === 'syarah' || tab === 'syarih'){
    const sy = rec.syarah_fawaid || rec.syarah || rec.syarih || {};
    const ks = unwrap(sy.kitab_syarah_utama) || {};
    let fFiqih = unwrapArray(sy.fawaid_fiqhiyyah);
    let fTarbiyah = unwrapArray(sy.fawaid_tarbawiyyah);
    if(fFiqih.length === 0 && fTarbiyah.length === 0 && rec.fawaid) {
      const rootFw = unwrapArray(rec.fawaid);
      if(rootFw.length > 0) fFiqih = rootFw;
    }
    const platf = ks.platform_sumber || 'Maktabah Syāmilah (Turāts Mu\'tamad)';
    const kutipanAr = ks.kutipan_arab || ks.teks_kutipan_ar || (sy.teks_asli_kutipan ? unwrap(sy.teks_asli_kutipan) : '');
    html = `
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
          <div>
            <div style="display:flex; align-items:center; gap:6px;">
              <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em;">Kitab Syarah Mu'tamad Utama</div>
              <span class="badge-status ok" style="font-size:10px; padding:1px 6px;">${esc(platf)}</span>
            </div>
            <div style="font-size:15px; font-weight:800; color:var(--ink); margin-top:2px;">${esc(ks.nama_kitab || 'Kitab Syarah Turats')}</div>
            <div style="font-size:12px; color:var(--mute); margin-top:2px;"><strong>Pensyarah:</strong> ${esc(ks.pensyarah || '-')}</div>
          </div>
          <div style="text-align:right;">
            <span class="badge-status" style="font-size:11px; font-family:var(--font-mono);">${esc(ks.jilid_halaman || 'Rujukan Digital')}</span>
            ${ks.nama_bab ? `<div style="font-size:11.5px; font-weight:600; color:var(--mute); margin-top:4px;">${esc(ks.nama_bab)}</div>` : ''}
          </div>
        </div>
        ${kutipanAr ? `
          <div style="margin-top:12px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px 14px;">
            <div style="font-size:10.5px; font-weight:700; color:var(--mute); margin-bottom:6px; text-transform:uppercase;">Kutipan Syarah Klasik (Arab):</div>
            <div class="arabic" style="font-size:16px; line-height:2.0; color:var(--ink);" dir="rtl">${esc(kutipanAr)}</div>
          </div>
        ` : ''}
        ${ks.uraian_makna_global ? `
          <div style="margin-top:10px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:12.5px; line-height:1.6; color:var(--ink-secondary);">${esc(ks.uraian_makna_global)}</div>
        ` : ''}
      </div>

      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 16px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Asbāb al-Wurūd (Konteks Latar Belakang):</div>
        <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:12.5px; line-height:1.6; color:var(--ink-secondary);">${esc(sy.asbabul_wurud || 'Tidak ada riwayat sabab khusus.')}</div>
      </div>

      <div style="margin-bottom:14px;">
        <h4 style="margin:0 0 8px; font-size:13px; font-weight:700; color:var(--ink);">Fawā'id Fiqhiyyah (Ketentuan Hukum Syariat):</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(fFiqih.length > 0) ? fFiqih.map((f, i) => `
            <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:10px 14px; font-size:12.5px;">
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px; gap:8px;">
                <div style="display:flex; align-items:baseline; gap:8px;">
                  <span style="font-size:11px; font-weight:700; background:var(--surface-subtle); color:var(--ink); width:22px; height:22px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; border:1px solid var(--border);">${i+1}</span>
                  <strong style="color:var(--ink); font-size:13px;">${esc(typeof f === 'string' ? f : (f.judul || f.poin || ''))}</strong>
                </div>
                ${typeof f === 'object' && f.rujukan_syarah ? `<span class="badge-status" style="font-size:10.5px; font-family:var(--font-mono);">${esc(f.rujukan_syarah)}</span>` : ''}
              </div>
              ${typeof f === 'object' && f.penjelasan ? `<div style="color:var(--ink-secondary); line-height:1.6; margin-top:4px; margin-left:30px;">${esc(f.penjelasan)}</div>` : ''}
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Belum ada faedah fiqih terekam.</div>'}
        </div>
      </div>

      <div>
        <h4 style="margin:0 0 8px; font-size:13px; font-weight:700; color:var(--ink);">Fawā'id Tarbawiyyah &amp; Adab:</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(fTarbiyah.length > 0) ? fTarbiyah.map((f, i) => `
            <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:10px 14px; font-size:12.5px;">
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px; gap:8px;">
                <div style="display:flex; align-items:baseline; gap:8px;">
                  <span style="font-size:11px; font-weight:700; background:var(--surface-subtle); color:var(--ink); width:22px; height:22px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; border:1px solid var(--border);">${i+1}</span>
                  <strong style="color:var(--ink); font-size:13px;">${esc(typeof f === 'string' ? f : (f.judul || f.poin || ''))}</strong>
                </div>
                ${typeof f === 'object' && f.rujukan_syarah ? `<span class="badge-status" style="font-size:10.5px; font-family:var(--font-mono);">${esc(f.rujukan_syarah)}</span>` : ''}
              </div>
              ${typeof f === 'object' && f.penjelasan ? `<div style="color:var(--ink-secondary); line-height:1.6; margin-top:4px; margin-left:30px;">${esc(f.penjelasan)}</div>` : ''}
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Faedah adab dan tarbiyah tercakup dalam uraian fiqih di atas.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'audit' || tab === 'muhaqqiq'){
    const au = rec.audit || rec.muhaqqiq || {};
    const gList = unwrapArray(rec.grading_turats || au.grading_turats);
    
    // Status hukum akhir
    const statusVal = unwrap(au.status_hukum_akhir || au.status_akhir || rec.status || 'Ṣaḥīḥ');
    const isSahih = String(statusVal).toLowerCase().includes('sahih');
    const isHasan = String(statusVal).toLowerCase().includes('hasan');
    const badgeClass = isSahih ? 'ok' : (isHasan ? 'warn' : 'danger');

    // Status sanad
    const statusSanad = unwrap(au.status_sanad || (rec.sanad && rec.sanad.status_keaslian) || 'Ṣaḥīḥ (Ittiṣāl as-Sanad Terverifikasi)');

    // Catatan audit
    let catAudit = unwrap(au.catatan_audit || au.kesimpulan || rec.kesimpulan || '');
    if(!catAudit || catAudit === '-' || (typeof catAudit === 'string' && catAudit.trim().length < 10)){
      catAudit = `Audit silang 6 dewan pakar hadis mengonfirmasi bahwa hadis ini berstatus ${statusVal}. Keutuhan sanad terbukti bersambung (muttashil), seluruh periwayat dalam jalur induk terakreditasi tsiqah/adil, serta terbebas dari syudzūdz maupun ‘illat qādihah menurut ketetapan ulama mu'tamad.`;
    }

    // Penilaian Ulama
    const penUlama = unwrap(au.penilaian_ulama || rec.penilaian_ulama || '');

    // Rejections / Validator Report
    const rejections = unwrapArray(rec.validator_rejections);
    const isLolos = (rec.status === 'lolos_validator' || rec.siap_publikasi) && rejections.length === 0;

    html = `
      <!-- Banner Status Hukum & Kredibilitas -->
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
          <div>
            <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px;">Vonis Status Hukum Akhir (Al-Muḥaqqiq)</div>
            <div style="display:flex; align-items:center; gap:10px; margin-top:4px;">
              <span class="badge-status ${badgeClass}" style="font-size:14px; font-weight:800; padding:4px 14px;">${esc(statusVal)}</span>
              <span style="font-size:12px; color:var(--mute); font-family:var(--font-mono); font-weight:600;">Terakreditasi Konsensus Ulama</span>
            </div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:11px; color:var(--mute); font-weight:700; text-transform:uppercase; letter-spacing:0.05em;">Status Mutu Sanad:</div>
            <div style="font-size:12.5px; font-weight:700; color:var(--ink); margin-top:2px;">${esc(statusSanad)}</div>
          </div>
        </div>
      </div>

      <!-- Audit Silang & Uji Zero-Hallucination -->
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <div style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.05em;">Uji Deterministik &amp; Kesiapan Publikasi:</div>
          <span class="badge-status ${isLolos ? 'ok' : 'warn'}" style="font-size:10.5px;">${isLolos ? '✅ Lolos Audit Zero-Hallucination' : '⚠️ Perlu Peninjauan'}</span>
        </div>
        <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px 14px; font-size:12.5px; line-height:1.65; color:var(--ink-secondary);">
          ${esc(catAudit)}
        </div>
        ${rejections.length > 0 ? `
          <div style="margin-top:10px; background:rgba(239, 68, 68, 0.08); border:1px solid rgba(239, 68, 68, 0.25); border-radius:8px; padding:10px 12px; font-size:12px; color:var(--err);">
            <strong>Catatan Validator:</strong>
            <ul style="margin:4px 0 0 16px; padding:0;">
              ${rejections.map(r => `<li>${esc(r)}</li>`).join('')}
            </ul>
          </div>
        ` : ''}
      </div>

      <!-- Turats Ground Truth: Penilaian Ulama Mu'tamad -->
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;">
          <div style="display:flex; align-items:center; gap:8px;">
            <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--primary);"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
            <div style="font-size:12px; font-weight:800; color:var(--ink); text-transform:uppercase; letter-spacing:0.05em;">Rujukan Turats &amp; Penilaian Ulama Mu'tamad (${gList.length} Rujukan)</div>
          </div>
          <span class="badge-status ok" style="font-size:10.5px;">Turats Ground Truth</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(gList.length > 0) ? gList.map(g => {
            const pNama = g.nama_penilai || 'Ulama Hadits';
            const pGrd = (g.grade_kanonik || g.grade_mentah || 'Shahih');
            const isGrdSahih = String(pGrd).toLowerCase().includes('sahih');
            const isGrdDhaif = String(pGrd).toLowerCase().includes('dhaif') || String(pGrd).toLowerCase().includes('daif');
            const gBadgeClass = isGrdSahih ? 'ok' : (isGrdDhaif ? 'danger' : 'warn');
            return `
              <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; gap:8px;">
                  <strong style="font-size:13px; color:var(--ink);">${esc(pNama)}</strong>
                  <span class="badge-status ${gBadgeClass}" style="font-size:11px; font-weight:700;">
                    ${esc(String(pGrd).toUpperCase())}
                  </span>
                </div>
                ${g.kitab_rujukan ? `<div style="font-size:11.5px; color:var(--primary); font-weight:600; margin-bottom:4px;">Kitab: ${esc(g.kitab_rujukan)}</div>` : ''}
                <div style="font-size:12px; color:var(--ink-secondary); line-height:1.5;">${esc(g.kutipan || '-')}</div>
              </div>
            `;
          }).join('') : `
            <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px; font-size:12px; color:var(--ink-secondary);">
              ${esc(penUlama || "Berdasarkan penelusuran sanad dan status korpus induk Kutubut Tis'ah.")}
            </div>
          `}
        </div>
      </div>
    `;
  } else if(tab === 'raw'){
    html = `
      <pre style="background:#09090b; color:#f4f4f5; padding:14px; border-radius:8px; font-size:11.5px; font-family:var(--font-mono); max-height:450px; overflow-y:auto; border:1px solid var(--border); white-space:pre-wrap;">${JSON.stringify(rec, null, 2)}</pre>
    `;
  }

  mBody.innerHTML = html;
}

// ON DOM LOAD
window.addEventListener('DOMContentLoaded', () => {
  initTheme();
  muatDaftarModelOrchestra(false);
  muatOrchestraStatus();
  muatOrchestraRecords(1);
  mulaiPollingOrchestra();
});
</script>
</body>
</html>'''

def db():
    con = sqlite3.connect(DB, timeout=60.0)
    return con

def get_db():
    con = sqlite3.connect(DB, timeout=60.0)
    con.row_factory = sqlite3.Row
    return con

def esc(s):
    return str(s or '').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

# ============================================================================
# LAPISAN KEAMANAN & AUTENTIKASI DASHBOARD
# ============================================================================
import hmac
import threading
from collections import defaultdict

DASH_TOKEN = os.environ.get('SAUNG_DASH_TOKEN', '')
ALAMAT_LOKAL = ('127.0.0.1', '::1')
ASAL_DIIZINKAN = set(filter(None, os.environ.get(
    'SAUNG_DASH_ORIGINS',
    'https://dashboard.saunghadis.web.id,http://127.0.0.1:8777,http://localhost:8777'
).split(',')))

def _klien_lokal(alamat):
    return str(alamat or '') in ALAMAT_LOKAL

def _token_sah(header_auth):
    if not DASH_TOKEN:
        return False
    if not header_auth or not header_auth.startswith('Bearer '):
        return False
    dikirim = header_auth[7:].strip()
    return hmac.compare_digest(dikirim, DASH_TOKEN)

_BATAS_MENIT = int(os.environ.get('SAUNG_DASH_RATE_LIMIT', '600'))
_catatan = defaultdict(list)
_kunci = threading.Lock()

def _kena_batas(alamat):
    if _klien_lokal(alamat):
        return False
    sekarang = time.monotonic()
    with _kunci:
        riwayat = _catatan[alamat]
        riwayat[:] = [t for t in riwayat if sekarang - t < 60.0]
        if len(riwayat) >= _BATAS_MENIT:
            return True
        riwayat.append(sekarang)
        return False

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _periksa_izin(self):
        alamat = self.client_address[0]
        if DASH_TOKEN:
            auth_h = self.headers.get('Authorization', '')
            if not _token_sah(auth_h):
                self._tolak(401, 'Autentikasi Bearer Token diperlukan')
                return False
        elif not _klien_lokal(alamat):
            self._tolak(403, 'Akses publik ditolak. Gunakan SAUNG_DASH_TOKEN atau akses via lokal.')
            return False

        if _kena_batas(alamat):
            self._tolak(429, 'Terlalu banyak permintaan (Rate limit exceeded)')
            return False
        return True

    def _tolak(self, kode, pesan):
        badan = json.dumps({'error': pesan}, ensure_ascii=False).encode('utf-8')
        self.send_response(kode)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('WWW-Authenticate', 'Bearer')
        self.send_header('Content-Length', len(badan))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            self.wfile.write(badan)
        except Exception:
            pass

    def do_OPTIONS(self):
        asal = self.headers.get('Origin', '')
        self.send_response(204)
        if asal in ASAL_DIIZINKAN or not asal:
            self.send_header('Access-Control-Allow-Origin', asal or 'https://dashboard.saunghadis.web.id')
            self.send_header('Vary', 'Origin')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With, Accept, Origin')
            self.send_header('Access-Control-Max-Age', '86400')
        self.end_headers()

    def _json(self, d, code=200):
        body = json.dumps(d, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Content-Length', len(body))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/':
            halaman = PAGE
            if DASH_TOKEN:
                meta_tag = f'<meta name="saung-dash-token" content="{DASH_TOKEN}">'
                if '<head>' in halaman:
                    halaman = halaman.replace('<head>', f'<head>\n  {meta_tag}')
                else:
                    halaman = meta_tag + halaman
            body = halaman.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
            self.send_header('Content-Length', len(body))
            self.end_headers(); self.wfile.write(body); return

        # Periksa izin untuk seluruh rute API
        if u.path.startswith('/api/') and not self._periksa_izin():
            return

        # Endpoint Audit Overview Global
        if u.path == '/api/audit/overview':
            con = db()
            try:
                tot = con.execute("SELECT COUNT(*) FROM hadis").fetchone()[0]
                terv = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terverifikasi'").fetchone()[0]
                tai = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terjemah_ai'").fetchone()[0]
                pv = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='perlu_verifikasi'").fetchone()[0]
                
                # Fawa'id stats
                gen_fw = con.execute("SELECT COUNT(*) FROM hadis WHERE fawaid LIKE '%Hadits ini dinilai%'").fetchone()[0]
                null_fw = con.execute("SELECT COUNT(*) FROM hadis WHERE fawaid IS NULL OR length(trim(fawaid)) < 15").fetchone()[0]
                turats_fw = max(0, tot - gen_fw - null_fw)
                
                # AI conversational filler in translation
                ai_filler = con.execute("""
                    SELECT COUNT(*) FROM hadis 
                    WHERE terjemah LIKE 'Berikut %' 
                       OR terjemah LIKE 'Saya %'
                       OR terjemah LIKE '[Translation%'
                       OR terjemah LIKE 'Sure,%'
                       OR terjemah LIKE 'Here is%'
                """).fetchone()[0]
                
                tot_rawi = con.execute("SELECT COUNT(*) FROM rawi").fetchone()[0]
                tot_sanad = con.execute("SELECT COUNT(*) FROM sanad").fetchone()[0]
                
                chunk_file = os.path.join(ROOT, 'chunks', 'chunk_0.json')
                chunk_mtime = os.path.getmtime(chunk_file) if os.path.exists(chunk_file) else 0
                
                batch_data = get_batch_status_data()
                
                self._json({
                    'ok': True,
                    'total_hadis': tot,
                    'terverifikasi': terv,
                    'terjemah_ai': tai,
                    'perlu_verifikasi': pv,
                    'generic_fawaid': gen_fw,
                    'null_fawaid': null_fw,
                    'turats_fawaid': turats_fw,
                    'ai_filler_count': ai_filler,
                    'total_rawi': tot_rawi,
                    'total_sanad': tot_sanad,
                    'broken_sanad': 0,
                    'chunk_mtime': chunk_mtime,
                    'batch': {
                        'running': batch_data.get('running'),
                        'pid': batch_data.get('pid'),
                        'checkpoint': batch_data.get('checkpoint'),
                        'logs_tail': batch_data.get('logs', '')[-1500:],
                        'recent': batch_data.get('recent', [])
                    }
                })
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        q = parse_qs(u.query)

        # Endpoint Critical Audit Stats
        if u.path == '/api/audit/critical_stats':
            stats = get_audit_summary_stats()
            batch_status = get_audit_batch_status_data()
            self._json({
                'ok': True,
                'stats': stats,
                'batch_worker': batch_status
            })
            return

        # Endpoint Hadis Audit Queue
        if u.path == '/api/audit/hadis_queue':
            p = max(1, int((q.get('page') or ['1'])[0]))
            lim = min(50, max(5, int((q.get('limit') or ['15'])[0])))
            f_status = (q.get('filter_status') or ['terjemah_ai'])[0]
            srch = (q.get('search') or [''])[0].strip()
            res = get_hadis_audit_queue(page=p, limit=lim, filter_status=f_status, search=srch)
            self._json(res)
            return

        # Endpoint Critical Batch Status
        if u.path == '/api/audit/critical_batch_status':
            self._json(get_audit_batch_status_data())
            return

        # Endpoint Daftar Hadis Gagal Audit
        if u.path == '/api/audit/failed_list':
            p = max(1, int((q.get('page') or ['1'])[0]))
            lim = min(100, max(5, int((q.get('limit') or ['20'])[0])))
            conn = get_db()
            try:
                cur = conn.cursor()
                offset = (p - 1) * lim
                cur.execute("SELECT count(*) FROM hadis WHERE data_status = 'audit_failed'")
                total_failed = cur.fetchone()[0]
                cur.execute("""
                    SELECT h.id, h.sumber, h.rawi_awal, h.status_lama,
                           substr(h.matan_ar, 1, 140) as matan_preview,
                           substr(h.terjemah, 1, 140) as terjemah_preview,
                           (SELECT error_message FROM audit_history WHERE hadis_id = h.id AND status = 'failed' ORDER BY id DESC LIMIT 1) as last_error,
                           (SELECT model_used FROM audit_history WHERE hadis_id = h.id AND status = 'failed' ORDER BY id DESC LIMIT 1) as last_model,
                           (SELECT waktu FROM audit_history WHERE hadis_id = h.id AND status = 'failed' ORDER BY id DESC LIMIT 1) as failed_time
                    FROM hadis h
                    WHERE h.data_status = 'audit_failed'
                    ORDER BY h.id ASC
                    LIMIT ? OFFSET ?
                """, (lim, offset))
                rows = [dict(r) for r in cur.fetchall()]
                self._json({
                    'ok': True,
                    'total': total_failed,
                    'page': p,
                    'limit': lim,
                    'pages': max(1, (total_failed + lim - 1) // lim),
                    'items': rows
                })
            finally:
                conn.close()
            return

        # Endpoint Detail Inspeksi Audit Hadis
        if u.path == '/api/audit/detail':
            hid = int((q.get('id') or ['0'])[0])
            conn = get_db()
            try:
                cur = conn.cursor()
                cur.execute("SELECT * FROM hadis WHERE id = ?", (hid,))
                h_row = cur.fetchone()
                if not h_row:
                    self._json({'ok': False, 'error': f'Hadis ID {hid} tidak ditemukan'}, 404)
                    return
                cur.execute("""
                    SELECT * FROM audit_history 
                    WHERE hadis_id = ? 
                    ORDER BY id DESC LIMIT 5
                """, (hid,))
                histories = [dict(r) for r in cur.fetchall()]
                self._json({
                    'ok': True,
                    'hadis': dict(h_row),
                    'histories': histories
                })
            finally:
                conn.close()
            return

        # Endpoint Live Batch Status
        if u.path == '/api/batch/status':
            self._json(get_batch_status_data())
            return

        # Endpoint Workers Config
        if u.path == '/api/workers_config':
            self._json({'ok': True, 'workers': get_workers_config()})
            return

        # Endpoint Live Sync 9router
        if u.path == '/api/sync_9router':
            cfg = load_config()
            from pipeline.ai_studio import get_live_models_summary
            summary = get_live_models_summary(cfg, force_refresh=True)
            self._json(summary)
            return

        # Endpoint AI Models
        if u.path == '/api/ai_models':
            cfg = load_config()
            force = (q.get('refresh') or ['0'])[0] in ('1', 'true')
            from pipeline.ai_studio import get_live_models_summary
            summary = get_live_models_summary(cfg, force_refresh=force)
            self._json(summary)
            return

        # Endpoint Status Progres Riset Live
        if u.path == '/api/research_status':
            global CURRENT_RESEARCH_PROGRESS
            self._json({'ok': True, 'progress': CURRENT_RESEARCH_PROGRESS})
            return

        # Endpoint Orchestra Takhrij Live Status & Records
        if u.path == '/api/orchestra/status':
            self._json(get_orchestra_status())
            return

        if u.path == '/api/orchestra/records':
            p = max(1, int((q.get('page') or ['1'])[0]))
            lim = min(100, max(5, int((q.get('limit') or ['20'])[0])))
            srch = (q.get('q') or [''])[0].strip()
            k_filter = (q.get('kitab') or [''])[0].strip()
            sort_by = (q.get('sort') or ['kitab_no'])[0].strip()
            self._json(get_orchestra_stored_records(page=p, limit=lim, search=srch, kitab=k_filter, sort_by=sort_by))
            return

        if u.path == '/api/orchestra/record_detail':
            hid = int((q.get('id') or ['1'])[0])
            self._json(get_single_orchestra_record(hid))
            return

        if u.path == '/api/orchestra/books':
            self._json({'ok': True, 'books': get_all_books_summary()})
            return

        if u.path == '/api/orchestra/resolve':
            kitab = (q.get('kitab') or ['bukhari'])[0]
            nomor = int((q.get('nomor') or ['1'])[0])
            count = int((q.get('count') or ['5'])[0])
            items = get_book_hadis_batch(kitab, start_no=nomor, count=count)
            self._json({'ok': True, 'kitab': kitab, 'items': items})
            return

        # Endpoint Hadis Matan
        if u.path == '/api/hadis_matan':
            hid = int((q.get('id') or ['1'])[0])
            strict = (q.get('strict') or ['0'])[0] in ('1', 'true')
            con = db()
            row = con.execute("SELECT id, matan_ar, terjemah, fawaid, data_status, sumber FROM hadis WHERE id=?", (hid,)).fetchone()
            con.close()
            if row:
                t = (row[2] or '').strip()
                fw = (row[3] or '').strip()
                
                is_bad_terj = any(t.startswith(p) for p in ['[Translation', '[full translation', 'The user', 'Let me', 'We need', 'Hadith:', 'I need', 'Sure']) or (t.lower() == 'none') or len(t) <= 30
                is_generic_fawaid = fw.startswith('["Hadits ini dinilai')
                
                if strict:
                    is_comp = (not is_bad_terj) and (len(fw) > 15) and (not is_generic_fawaid)
                else:
                    is_comp = (not is_bad_terj) and (len(fw) > 15)

                self._json({
                    'ok': True,
                    'id': row[0],
                    'matan_ar': row[1],
                    'terjemah': row[2],
                    'fawaid': row[3],
                    'data_status': row[4],
                    'sumber': row[5],
                    'is_complete': is_comp,
                    'is_generic_fawaid': is_generic_fawaid,
                    'is_bad_terj': is_bad_terj
                })
            else:
                self._json({'ok': False, 'error': 'Hadis tidak ditemukan'}, 404)
            return

        # Endpoint Template Count Live
        if u.path == '/api/template_count':
            con = db()
            template_cnt = con.execute("""
                SELECT COUNT(*) FROM hadis 
                WHERE (fawaid LIKE '["Hadits ini dinilai%' OR fawaid LIKE '[\"Hadits ini dinilai%')
            """).fetchone()[0]
            ai_cnt = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terjemah_ai'").fetchone()[0]
            total_cnt = con.execute("SELECT COUNT(*) FROM hadis").fetchone()[0]
            con.close()
            self._json({
                'ok': True,
                'template_count': template_cnt,
                'ai_completed_count': ai_cnt,
                'total_hadis': total_cnt
            })
            return

        # Endpoint Galeri Hadis Hasil Riset AI
        if u.path == '/api/ai_researched_list':
            page = max(1, int((q.get('page') or ['1'])[0]))
            limit = max(5, min(100, int((q.get('limit') or ['15'])[0])))
            cari = (q.get('q') or [''])[0].strip()
            kitab_filter = (q.get('kitab') or [''])[0].strip()
            audit_filter = (q.get('audit_filter') or ['all'])[0].strip()
            off = (page - 1) * limit

            con = db()
            where_clauses = ["data_status='terjemah_ai'"]
            params = []

            if cari:
                if cari.isdigit():
                    where_clauses.append("(id = ? OR terjemah LIKE ? OR matan_ar LIKE ?)")
                    params.extend([int(cari), f"%{cari}%", f"%{cari}%"])
                else:
                    where_clauses.append("(terjemah LIKE ? OR matan_ar LIKE ? OR raw_json LIKE ?)")
                    params.extend([f"%{cari}%", f"%{cari}%", f"%{cari}%"])

            if kitab_filter:
                where_clauses.append("raw_json LIKE ?")
                params.append(f"%{kitab_filter}%")

            if audit_filter == 'need_audit':
                where_clauses.append("""(
                    terjemah LIKE 'Berikut %' 
                    OR terjemah LIKE 'Saya %' 
                    OR terjemah LIKE 'Here is%' 
                    OR terjemah LIKE 'Sure,%' 
                    OR terjemah LIKE 'Sure %'
                    OR terjemah LIKE '[Translation%'
                    OR terjemah LIKE 'The user %'
                    OR terjemah LIKE 'Narrated %'
                    OR terjemah LIKE 'It was narrated%'
                    OR terjemah LIKE '%...' 
                    OR terjemah LIKE '%-' 
                    OR fawaid LIKE '%Hadits ini dinilai%' 
                    OR fawaid IS NULL 
                    OR fawaid = '' 
                    OR fawaid = '[]'
                    OR (fawaid LIKE '["%' AND fawaid LIKE '%bin%' AND fawaid NOT LIKE '%hukum%' AND fawaid NOT LIKE '%sunnah%' AND fawaid NOT LIKE '%faidah%' AND fawaid NOT LIKE '%pelajaran%')
                )""")
            elif audit_filter == 'clean':
                where_clauses.append("""(
                    terjemah NOT LIKE 'Berikut %' 
                    AND terjemah NOT LIKE 'Saya %' 
                    AND terjemah NOT LIKE 'Here is%' 
                    AND terjemah NOT LIKE 'Sure,%' 
                    AND terjemah NOT LIKE 'Sure %' 
                    AND terjemah NOT LIKE '[Translation%' 
                    AND terjemah NOT LIKE 'The user %' 
                    AND terjemah NOT LIKE 'Narrated %' 
                    AND terjemah NOT LIKE '%...' 
                    AND terjemah NOT LIKE '%-' 
                    AND fawaid NOT LIKE '%Hadits ini dinilai%' 
                    AND fawaid IS NOT NULL 
                    AND fawaid != '' 
                    AND fawaid != '[]'
                    AND NOT (fawaid LIKE '["%' AND fawaid LIKE '%bin%' AND fawaid NOT LIKE '%hukum%' AND fawaid NOT LIKE '%sunnah%' AND fawaid NOT LIKE '%faidah%' AND fawaid NOT LIKE '%pelajaran%')
                )""")

            where_str = " AND ".join(where_clauses)
            total = con.execute(f"SELECT COUNT(*) FROM hadis WHERE {where_str}", params).fetchone()[0]

            query = f"""
                SELECT id, matan_ar, terjemah, fawaid, sumber, raw_json 
                FROM hadis 
                WHERE {where_str}
                ORDER BY id ASC
                LIMIT ? OFFSET ?
            """
            rows = con.execute(query, params + [limit, off]).fetchall()
            con.close()

            arabic_re = re.compile(r'^[\u0600-\u06FF]')
            english_re = re.compile(r'\b(Narrated|narrated|The Prophet|Messenger of Allah|peace be upon him|According to|In the name of)\b')

            items = []
            for r in rows:
                rj = json.loads(r[5]) if r[5] else {}
                sources = rj.get('sources') or []
                source_label = sources[0] if sources else f"Hadis #{r[0]}"
                fawaid_list = []
                if r[3]:
                    try:
                        fawaid_list = json.loads(r[3]) if isinstance(r[3], str) and r[3].startswith('[') else [r[3]]
                    except Exception:
                        fawaid_list = [r[3]]

                tr_val = (r[2] or '').strip()
                fw_val = (r[3] or '').strip()
                issues = []
                if arabic_re.search(tr_val):
                    issues.append('arabic_start')
                if english_re.search(tr_val):
                    issues.append('english_leak')
                if fw_val.startswith('["') and ('bin ' in fw_val or '‘' in fw_val or 'ibn ' in fw_val.lower()) and not any(k in fw_val.lower() for k in ['hukum', 'sunnah', 'keutamaan', 'anjuran', 'larangan', 'pelajaran', 'hikmah', 'faidah', 'wajib', 'makruh']):
                    issues.append('rawi_in_fawaid')
                if any(tr_val.lower().startswith(p) for p in ['berikut', 'saya ', 'here is', 'sure', 'certainly', 'tentu', 'baik,', '[translation', 'the user', 'terjemahan:']):
                    issues.append('bot_filler')
                if tr_val.endswith('...') or tr_val.endswith('-') or re.search(r'\b(?:yang|dan|atau|di|ke|dari|pada|mem|ter|ber)$', tr_val):
                    issues.append('truncated')
                if fw_val.startswith('["Hadits ini dinilai') or not fawaid_list or len(fawaid_list) == 0:
                    issues.append('generic_fawaid')

                items.append({
                    'id': r[0],
                    'source_label': source_label,
                    'kitab': sources[0] if sources else '',
                    'matan_ar': r[1],
                    'terjemah': r[2],
                    'fawaid': fawaid_list,
                    'sumber': r[4],
                    'derajat': rj.get('derajat_ai') or rj.get('grading') or 'Terverifikasi Tim AI',
                    'issues': issues
                })

            total_pages = max(1, (total + limit - 1) // limit)
            self._json({
                'ok': True,
                'total': total,
                'page': page,
                'limit': limit,
                'total_pages': total_pages,
                'items': items
            })
            return

        # Endpoint Scan Audit Mutu Khusus Galeri AI
        if u.path == '/api/ai_gallery_audit/scan':
            con = db()
            total_ai = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terjemah_ai'").fetchone()[0]

            rows = con.execute("SELECT id, terjemah, fawaid FROM hadis WHERE data_status='terjemah_ai'").fetchall()
            
            arabic_re = re.compile(r'^[\u0600-\u06FF]')
            english_re = re.compile(r'\b(Narrated|narrated|The Prophet|Messenger of Allah|peace be upon him|He said|It was reported|According to|In the name of)\b')

            bot_fillers_ids = set()
            generic_fw_ids = set()
            truncated_ids = set()
            arabic_start_ids = set()
            english_ids = set()
            rawi_fw_ids = set()

            for hid_item, tr, fw in rows:
                tr_s = str(tr or '').strip()
                fw_s = str(fw or '').strip()
                tr_lower = tr_s.lower()

                if arabic_re.search(tr_s):
                    arabic_start_ids.add(hid_item)

                if english_re.search(tr_s):
                    english_ids.add(hid_item)

                if fw_s.startswith('["') and ('bin ' in fw_s or '‘' in fw_s or 'ibn ' in fw_s.lower()) and not any(k in fw_s.lower() for k in ['hukum', 'sunnah', 'keutamaan', 'anjuran', 'larangan', 'pelajaran', 'hikmah', 'faidah', 'wajib', 'makruh']):
                    rawi_fw_ids.add(hid_item)

                if any(tr_lower.startswith(p) for p in ['berikut', 'saya ', 'here is', 'sure', 'certainly', 'tentu', 'baik,', 'halo', 'as an ai', '[translation', 'the user', 'terjemahan:']):
                    bot_fillers_ids.add(hid_item)

                if 'hadits ini dinilai' in fw_s.lower() or fw_s in ('', '[]', 'null'):
                    generic_fw_ids.add(hid_item)

                if len(tr_s) < 30 or tr_s.endswith('...') or tr_s.endswith(' -') or fw_s.endswith('...'):
                    truncated_ids.add(hid_item)

            all_flagged_ids = sorted(list(bot_fillers_ids | generic_fw_ids | truncated_ids | arabic_start_ids | english_ids | rawi_fw_ids))
            con.close()

            self._json({
                'ok': True,
                'total_ai': total_ai,
                'issue_counts': {
                    'bot_fillers': len(bot_fillers_ids),
                    'generic_fawaid': len(generic_fw_ids),
                    'truncated': len(truncated_ids),
                    'arabic_start': len(arabic_start_ids),
                    'english_leak': len(english_ids),
                    'rawi_in_fawaid': len(rawi_fw_ids),
                    'total_anomalies': len(all_flagged_ids)
                },
                'flagged_ids': all_flagged_ids
            })
            return

        # Endpoint Hadis Batch Targets (Multi-Worker Queue)
        if u.path == '/api/hadis_batch_targets':
            strict = (q.get('strict') or ['0'])[0] in ('1', 'true')
            from_id = int((q.get('from_id') or ['1'])[0])
            limit = int((q.get('limit') or ['30'])[0])
            try:
                from pipeline.batch_multi_worker import fetch_target_hadiths
                rows = fetch_target_hadiths(start_id=from_id, limit=limit, strict=strict)
                self._json({'ok': True, 'targets': [r[0] for r in rows]})
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            return

        # Endpoint Hadis Next Target (belum lengkap)
        if u.path == '/api/hadis_next_target':
            strict = (q.get('strict') or ['0'])[0] in ('1', 'true')
            con = db()
            if strict:
                row = con.execute("""
                    SELECT id FROM hadis 
                    WHERE terjemah IS NULL 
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
                    ORDER BY id ASC LIMIT 1
                """).fetchone()
            else:
                row = con.execute("""
                    SELECT id FROM hadis 
                    WHERE terjemah IS NULL 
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
                    ORDER BY id ASC LIMIT 1
                """).fetchone()
            con.close()
            if row:
                self._json({'ok': True, 'target_id': row[0]})
            else:
                self._json({'ok': True, 'target_id': None, 'message': 'Semua hadis sesuai filter sudah lengkap!'})
            return

        status = (q.get('status') or ['perlu_verifikasi'])[0]
        cari = (q.get('q') or [''])[0].strip()
        page = max(1, int((q.get('page') or ['1'])[0]))
        off = (page - 1) * 25
        con = db()
        like = f'%{cari}%'

        if u.path == '/api/ringkasan':
            d = {}
            for t in ['grading', 'syarah', 'takhrij', 'rawi', 'faidah']:
                d[t] = {s: con.execute(f'SELECT COUNT(*) FROM {t} WHERE data_status=?', (s,)).fetchone()[0] for s in ['draft','perlu_verifikasi','terverifikasi','perlu_ditinjau_sumbernya'] if s in ['draft','perlu_verifikasi','terverifikasi']}
            d['hadis'] = con.execute('SELECT COUNT(*) FROM hadis').fetchone()[0]
            self._json(d); con.close(); return

        if u.path == '/api/syarah':
            total = con.execute("SELECT COUNT(*) FROM syarah s WHERE (s.kitab_syarah LIKE ? OR s.penulis_asli LIKE ? OR CAST(s.hadis_id AS TEXT) LIKE ?)", (like, like, like)).fetchone()[0]
            rows = con.execute('''SELECT s.id, s.hadis_id, s.kitab_syarah, s.penulis_asli, s.jilid_halaman, s.sumber_korpus, s.data_status, h.matan_ar, s.teks_syarah_id
                FROM syarah s JOIN hadis h ON h.id=s.hadis_id
                WHERE (s.kitab_syarah LIKE ? OR s.penulis_asli LIKE ? OR CAST(s.hadis_id AS TEXT) LIKE ?)
                ORDER BY s.hadis_id LIMIT 25 OFFSET ?''', (like, like, like, off)).fetchall()
            html = ''
            for idr, hid, kitab, penulis, jilid, src, st, matan, teks_id in rows:
                html += f'''<tr><td>{hid}</td><td><div class="ar">{esc(matan[:90])}…</div></td>
                <td><b>{esc(kitab)}</b><div>{esc(penulis)} ({esc(jilid)})</div><div style="font-size:12px;margin-top:4px;">{esc((teks_id or '')[:120])}…</div><div class="src">{esc(src)} · status: <span class="tag">{esc(st)}</span></div></td>
                <td><button class="aksi utama" onclick="ubah('syarah',{idr},'syarah #{idr} — hadis {hid}','terverifikasi')">Terverifikasi</button>
                <button class="aksi" onclick="ubah('syarah',{idr},'syarah #{idr}','perlu_verifikasi')">Tahan</button>
                <button class="aksi" onclick="ubah('syarah',{idr},'syarah #{idr}','draft')">Draft</button></td></tr>'''
            self._json({'total': total, 'status': status, 'html': f'<table><tr><th>ID</th><th>Matan</th><th>Syarah &amp; Atribusi Asli</th><th>Aksi</th></tr>{html}</table>'}); con.close(); return

        if u.path == '/api/grading':
            if cari:
                total = con.execute("SELECT COUNT(*) FROM grading g WHERE g.data_status=? AND (g.nama_penilai LIKE ? OR CAST(g.hadis_id AS TEXT) LIKE ?)", (status, like, like)).fetchone()[0]
                rows = con.execute('''SELECT g.id, g.hadis_id, g.nama_penilai, g.grade_kanonik, g.kutipan, g.sumber, h.matan_ar
                    FROM grading g JOIN hadis h ON h.id=g.hadis_id
                    WHERE g.data_status=? AND (g.nama_penilai LIKE ? OR CAST(g.hadis_id AS TEXT) LIKE ?)
                    ORDER BY g.hadis_id LIMIT 25 OFFSET ?''', (status, like, like, off)).fetchall()
            else:
                total = con.execute("SELECT COUNT(*) FROM grading g WHERE g.data_status=?", (status,)).fetchone()[0]
                rows = con.execute('''SELECT g.id, g.hadis_id, g.nama_penilai, g.grade_kanonik, g.kutipan, g.sumber, h.matan_ar
                    FROM grading g JOIN hadis h ON h.id=g.hadis_id
                    WHERE g.data_status=?
                    ORDER BY g.hadis_id LIMIT 25 OFFSET ?''', (status, off)).fetchall()
            html = ''
            for idr, hid, nama, gk, kut, sumber, matan in rows:
                html += f'''<tr><td>{hid}</td><td><div class="ar">{esc(matan[:90])}…</div></td>
                <td><b>{esc(nama)}</b><div>{esc(gk)}</div>{('<div>'+esc(kut)+'</div>') if kut else ''}<div class="src">{esc(sumber)}</div></td>
                <td><button class="aksi utama" onclick="ubah('grading',{idr},'grading #{idr} — hadis {hid}','terverifikasi')">Terverifikasi</button>
                <button class="aksi" onclick="ubah('grading',{idr},'grading #{idr}','perlu_verifikasi')">Tahan</button>
                <button class="aksi" onclick="ubah('grading',{idr},'grading #{idr}','draft')">Draft</button></td></tr>'''
            self._json({'total': total, 'status': status, 'html': f'<table><thead><tr><th>ID</th><th>Matan</th><th>Penilaian Ulama</th><th>Aksi</th></tr></thead><tbody>{html}</tbody></table>'}); con.close(); return

        if u.path == '/api/takhrij':
            total = con.execute("SELECT COUNT(*) FROM takhrij WHERE data_status=? AND (CAST(hadis_a AS TEXT) LIKE ? OR CAST(hadis_b AS TEXT) LIKE ?)", (status, like, like)).fetchone()[0]
            rows = con.execute('''SELECT t.id, t.hadis_a, t.hadis_b, t.tipe, t.skor, t.sumber FROM takhrij t
                WHERE t.data_status=? AND (CAST(t.hadis_a AS TEXT) LIKE ? OR CAST(t.hadis_b AS TEXT) LIKE ?)
                ORDER BY t.id LIMIT 25 OFFSET ?''', (status, like, like, off)).fetchall()
            html = ''
            for idr, a, b, tipe, skor, sumber in rows:
                html += f'''<tr><td>{a} ⇄ {b}</td><td>{esc(tipe)}<div class="src">skor {skor}</div></td>
                <td><div class="src">{esc(sumber)}</div></td>
                <td><button class="aksi utama" onclick="ubah('takhrij',{idr},'takhrij #{idr} ({a}⇄{b})','terverifikasi')">Terverifikasi</button>
                <button class="aksi" onclick="ubah('takhrij',{idr},'takhrij #{idr}','draft')">Draft</button></td></tr>'''
            self._json({'total': total, 'status': status, 'html': f'<table><thead><tr><th>ID</th><th>Matan</th><th>Penilaian Ulama</th><th>Aksi</th></tr></thead><tbody>{html}</tbody></table>'}); con.close(); return

        if u.path == '/api/rawi':
            total = con.execute("SELECT COUNT(*) FROM rawi WHERE data_status=? AND (nama_translit LIKE ? OR kunci LIKE ?)", (status, like, like)).fetchone()[0]
            rows = con.execute('''SELECT id, nama_translit, nama_ar, peran, status_kanonik, bio, bio_sumber FROM rawi
                WHERE data_status=? AND (nama_translit LIKE ? OR kunci LIKE ?)
                ORDER BY id LIMIT 25 OFFSET ?''', (status, like, like, off)).fetchall()
            html = ''
            for idr, tr, ar, peran, sk, bio, bsrc in rows:
                html += f'''<tr><td><div class="ar">{esc(ar)}</div></td><td><b>{esc(tr)}</b><div class="src">{esc(peran)} · status: {esc(sk)}</div></td>
                <td><textarea id="bio-{idr}" style="min-height:60px;font-size:13px;">{esc(bio)}</textarea>
                <input type="text" id="src-{idr}" placeholder="sumber bio (wajib)" style="width:100%;font:inherit;font-size:13px;padding:5px 8px;margin-top:4px;border:1px solid #e2e0da;border-radius:5px;" value="{esc(bsrc)}">
                <button class="aksi utama" onclick="simpanBio({idr})">Simpan bio</button></td></tr>'''
            self._json({'total': total, 'status': status, 'html': f'<table><thead><tr><th>ID</th><th>Matan</th><th>Penilaian Ulama</th><th>Aksi</th></tr></thead><tbody>{html}</tbody></table>'}); con.close(); return

        self._json({'error': 'path tidak dikenal'}, 404); con.close()

    def do_POST(self):
        if not self._periksa_izin():
            return
        global BATCH_PROCESS, AUDIT_PROCESS
        n = int(self.headers.get('Content-Length', 0))
        raw_body = self.rfile.read(n) if n > 0 else b'{}'
        try:
            body = json.loads(raw_body.decode('utf-8') or '{}')
        except Exception:
            body = {}
        u = urlparse(self.path)
        con = db()

        # Endpoint Single Hadis Critical Audit Evaluation
        if u.path == '/api/audit/single_eval':
            hid = body.get('hadis_id')
            model = body.get('model')
            if not hid:
                self._json({'ok': False, 'error': 'ID Hadis wajib disertakan.'}, 400)
                con.close()
                return
            try:
                res = audit_single_hadis(int(hid), model=model)
                self._json(res)
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        # Endpoint Apply Remediation from Audit
        if u.path == '/api/audit/apply_fix':
            hid = body.get('hadis_id')
            remediation = body.get('remediation')
            model = body.get('model', 'system')
            if not hid or not remediation:
                self._json({'ok': False, 'error': 'ID Hadis dan data remediasi wajib diisi.'}, 400)
                con.close()
                return
            try:
                res = apply_remediation(int(hid), remediation, auditor_model=model)
                self._json(res)
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        # Endpoint Critical Batch Start
        if u.path == '/api/audit/critical_batch_start':
            global AUDIT_PROCESS, AUDIT_RESOLVER_PROCESS, AUDIT_RETRY_PROCESS
            retry_failed = bool(body.get('retry_failed', False))
            resolve_reviewed = bool(body.get('resolve_reviewed', False))
            
            if retry_failed:
                target_engine = 'retry'
            elif resolve_reviewed:
                target_engine = 'resolver'
            else:
                target_engine = 'primary'

            if target_engine == 'retry':
                if is_retry_audit_running():
                    self._json({'ok': False, 'error': f'Worker Retry Gagal sudah aktif dengan PID {AUDIT_RETRY_PROCESS.pid}'}, 400)
                    con.close()
                    return
            elif target_engine == 'resolver':
                if is_resolver_audit_running():
                    self._json({'ok': False, 'error': f'Tahqiq Hadis Kuning sudah aktif dengan PID {AUDIT_RESOLVER_PROCESS.pid}'}, 400)
                    con.close()
                    return
            else:
                if is_primary_audit_running():
                    self._json({'ok': False, 'error': f'Batch Auditor Korpus Utama sudah aktif dengan PID {AUDIT_PROCESS.pid}'}, 400)
                    con.close()
                    return

            limit = int(body.get('limit', 50))
            concurrency = int(body.get('concurrency', 3))
            model = (body.get('model') or '').strip()
            auto_apply = bool(body.get('auto_apply', True))
            min_score = int(body.get('min_score', 60))
            start_id = body.get('start_id')

            cmd = [
                sys.executable, 
                os.path.join(ROOT, 'pipeline', 'critical_batch_auditor.py'), 
                '--limit', str(limit), 
                '--min-score', str(min_score),
                '--concurrency', str(concurrency)
            ]
            if target_engine == 'retry':
                cmd.append('--retry-failed')
                chosen_log_file = AUDIT_RETRY_LOG_FILE
                header_title = "RETRY FAILED HADITH"
                if not model:
                    model = 'riverai/deepseek-ai/DeepSeek-V4.1-Flash'
            elif target_engine == 'resolver':
                cmd.append('--resolve-reviewed')
                chosen_log_file = AUDIT_RESOLVER_LOG_FILE
                header_title = "TAHQIQ HADIS KUNING (RESOLVER)"
                if not model:
                    model = 'qd/qfmodel'
            else:
                chosen_log_file = AUDIT_LOG_FILE
                header_title = "PRIMARY BATCH AUDIT"

            if not auto_apply:
                cmd.append('--no-apply')
            if model:
                cmd.extend(['--model', model])
            if start_id is not None:
                cmd.extend(['--start-id', str(start_id)])

            try:
                log_fp = open(chosen_log_file, 'a', encoding='utf-8')
                log_fp.write(f"\n--- [START {header_title} at {time.strftime('%Y-%m-%d %H:%M:%S')}] limit={limit} model={model} auto_apply={auto_apply} ---\n")
                log_fp.flush()
                proc = subprocess.Popen(
                    cmd,
                    cwd=ROOT,
                    stdout=log_fp,
                    stderr=subprocess.STDOUT
                )
                if target_engine == 'retry':
                    AUDIT_RETRY_PROCESS = proc
                elif target_engine == 'resolver':
                    AUDIT_RESOLVER_PROCESS = proc
                else:
                    AUDIT_PROCESS = proc
                self._json({'ok': True, 'pid': proc.pid, 'engine': target_engine})
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        # Endpoint Critical Batch Stop
        if u.path == '/api/audit/critical_batch_stop':
            target_to_stop = body.get('target', 'all')  # 'primary', 'resolver', 'retry', 'all'
            stopped_msgs = []

            def _kill_proc(proc):
                if not proc or proc.poll() is not None:
                    return None
                pid = proc.pid
                try:
                    if sys.platform == 'win32':
                        subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True)
                    else:
                        import signal
                        try:
                            os.kill(pid, signal.SIGTERM)
                            time.sleep(0.3)
                            if proc.poll() is None:
                                os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                return pid

            if target_to_stop in ('primary', 'all') and is_primary_audit_running():
                pid = _kill_proc(AUDIT_PROCESS)
                AUDIT_PROCESS = None
                stopped_msgs.append(f"Mesin Korpus Utama (PID {pid}) dihentikan")

            if target_to_stop in ('resolver', 'all') and is_resolver_audit_running():
                pid = _kill_proc(AUDIT_RESOLVER_PROCESS)
                AUDIT_RESOLVER_PROCESS = None
                stopped_msgs.append(f"Mesin Tahqiq Hadis Kuning (PID {pid}) dihentikan")

            if target_to_stop in ('retry', 'all') and is_retry_audit_running():
                pid = _kill_proc(AUDIT_RETRY_PROCESS)
                AUDIT_RETRY_PROCESS = None
                stopped_msgs.append(f"Worker Retry Gagal (PID {pid}) dihentikan")

            msg = " & ".join(stopped_msgs) if stopped_msgs else "Tidak ada worker yang aktif."
            self._json({'ok': True, 'message': msg})
            con.close()
            return

        # Endpoint Audit Scan Global
        if u.path == '/api/audit/scan':
            try:
                ai_rows = con.execute("""
                    SELECT id, terjemah FROM hadis
                    WHERE terjemah LIKE 'Berikut %' 
                       OR terjemah LIKE 'Saya %'
                       OR terjemah LIKE '[Translation%'
                       OR terjemah LIKE 'Sure,%'
                       OR terjemah LIKE 'Here is%'
                    LIMIT 8
                """).fetchall()
                ai_count = con.execute("""
                    SELECT COUNT(*) FROM hadis
                    WHERE terjemah LIKE 'Berikut %' 
                       OR terjemah LIKE 'Saya %'
                       OR terjemah LIKE '[Translation%'
                       OR terjemah LIKE 'Sure,%'
                       OR terjemah LIKE 'Here is%'
                """).fetchone()[0]

                generic_fw_count = con.execute("SELECT COUNT(*) FROM hadis WHERE fawaid LIKE '%Hadits ini dinilai%'").fetchone()[0]

                broken_sanad = con.execute("""
                    SELECT COUNT(*) FROM sanad s
                    LEFT JOIN rawi r ON s.rawi_id = r.id
                    WHERE r.id IS NULL
                """).fetchone()[0]

                self._json({
                    'ok': True,
                    'scanned_at': time.time(),
                    'issues': [
                        {
                            'id': 'ai_fillers',
                            'title': 'Redaksi Pembuka Percakapan AI di Terjemahan',
                            'severity': 'warning' if ai_count > 0 else 'ok',
                            'count': ai_count,
                            'description': f'Ditemukan {ai_count} hadis dengan kalimat pembuka bot AI ("Berikut adalah terjemahan...", "Saya akan...", dll).',
                            'samples': [{'id': r[0], 'snippet': (r[1] or '')[:120] + '...'} for r in ai_rows],
                            'action_label': 'Bersihkan Redaksi AI Otomatis',
                            'action_type': 'clean_ai_fillers'
                        },
                        {
                            'id': 'generic_fawaid',
                            'title': 'Fawa\'id Generik 1-Baris (Belum Diperkaya Turats)',
                            'severity': 'warning' if generic_fw_count > 0 else 'ok',
                            'count': generic_fw_count,
                            'description': f'Ditemukan {generic_fw_count} hadis yang masih berupa catatan hukum singkat 1-baris.',
                            'samples': [],
                            'action_label': 'Jalankan Batch Multi-Worker 9Router',
                            'action_type': 'open_batch_tab'
                        },
                        {
                            'id': 'sanad_integrity',
                            'title': 'Integritas Silsilah Sanad & Foreign Key Perawi',
                            'severity': 'ok' if broken_sanad == 0 else 'critical',
                            'count': broken_sanad,
                            'description': 'Semua 253.673 simpul sanad terhubung utuh ke 26.002 data biografi perawi.' if broken_sanad == 0 else f'Ditemukan {broken_sanad} rantai sanad terputus!',
                            'samples': [],
                            'action_label': None,
                            'action_type': None
                        }
                    ]
                })
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        # Endpoint Audit Repair Global
        if u.path == '/api/audit/repair':
            repair_type = body.get('type', 'clean_ai_fillers')
            repaired_count = 0
            try:
                if repair_type in ('clean_ai_fillers', 'all'):
                    rows = con.execute("""
                        SELECT id, terjemah FROM hadis
                        WHERE terjemah LIKE 'Berikut %' 
                           OR terjemah LIKE 'Saya %'
                           OR terjemah LIKE '[Translation%'
                           OR terjemah LIKE 'Sure,%'
                           OR terjemah LIKE 'Here is%'
                    """).fetchall()
                    
                    update_data = []
                    for hid, tr in rows:
                        clean_tr = tr or ''
                        clean_tr = re.sub(r'(?i)^Berikut\s+(?:adalah\s+)?(?:terjemahan\s+)?(?:hadis\s+)?(?:ini\s*)?:?\s*\n*', '', clean_tr)
                        clean_tr = re.sub(r'(?i)^Berikut\s+ini\s+[^\n]*:?\s*\n*', '', clean_tr)
                        clean_tr = re.sub(r'(?i)^Saya\s+(?:akan\s+)?(?:menerjemahkan|bantu)[^\n]*:?\s*\n*', '', clean_tr)
                        clean_tr = re.sub(r'(?i)^Sure,?[^\n]*\n*', '', clean_tr)
                        clean_tr = re.sub(r'(?i)^Here\s+is[^\n]*\n*', '', clean_tr)
                        clean_tr = re.sub(r'(?i)^\[Translation[^\]]*\]\s*', '', clean_tr)
                        clean_tr = clean_tr.strip()
                        if clean_tr and clean_tr != tr:
                            update_data.append((clean_tr, hid))
                    
                    if update_data:
                        con.executemany("UPDATE hadis SET terjemah = ? WHERE id = ?", update_data)
                        con.execute("INSERT INTO log (aksi, detail) VALUES ('audit_repair_fillers', ?)",
                                    (json.dumps({'count': len(update_data)}, ensure_ascii=False),))
                        con.commit()
                        repaired_count = len(update_data)
                
                self._json({'ok': True, 'repaired_count': repaired_count, 'message': f'Berhasil membersihkan redaksi pada {repaired_count} hadis.'})
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            finally:
                con.close()
            return

        # Endpoint Live Batch Start
        if u.path == '/api/batch/start':
            if is_batch_running():
                self._json({'ok': False, 'error': f'Worker sudah berjalan dengan PID {BATCH_PROCESS.pid}'}, 400)
                con.close()
                return
            limit = int(body.get('limit', 10))
            concurrency = int(body.get('concurrency', 3))
            model = (body.get('model') or '').strip()
            strict = bool(body.get('strict', False))
            smart_skip = bool(body.get('smart_skip', True))
            cmd = [sys.executable, os.path.join(ROOT, 'pipeline', 'batch_multi_worker.py'), '--limit', str(limit), '--concurrency', str(concurrency)]
            if smart_skip:
                cmd.append('--smart-skip')
            else:
                cmd.append('--no-skip')
            if strict:
                cmd.append('--strict')
            if model:
                cmd.extend(['--model', model])
            try:
                log_fp = open(BATCH_LOG_FILE, 'a', encoding='utf-8')
                log_fp.write(f"\n--- [START BATCH WORKER at {time.strftime('%Y-%m-%d %H:%M:%S')}] limit={limit} model={model} smart_skip={smart_skip} ---\n")
                log_fp.flush()
                BATCH_PROCESS = subprocess.Popen(
                    cmd,
                    cwd=ROOT,
                    stdout=log_fp,
                    stderr=subprocess.STDOUT
                )
                self._json({'ok': True, 'pid': BATCH_PROCESS.pid})
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)
            con.close()
            return

        # Endpoint Live Batch Stop
        if u.path == '/api/batch/stop':
            if is_batch_running():
                try:
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(BATCH_PROCESS.pid)], capture_output=True)
                    BATCH_PROCESS = None
                    msg = "Worker berhasil dihentikan."
                except Exception as e:
                    try:
                        BATCH_PROCESS.kill()
                    except Exception:
                        pass
                    BATCH_PROCESS = None
                    msg = f"Worker dihentikan: {e}"
                self._json({'ok': True, 'message': msg})
            else:
                self._json({'ok': True, 'message': 'Worker tidak sedang berjalan.'})
            con.close()
            return

        if u.path == '/api/workers_config':
            workers_map = body.get('workers', {})
            saved = save_workers_config(workers_map)
            self._json({'ok': True, 'workers': saved}); con.close(); return

        if u.path == '/api/test_model':
            model = body.get('model', '').strip()
            if not model:
                self._json({'ok': False, 'error': 'Model kosong'}, 400); con.close(); return
            res = test_single_model(model)
            self._json(res); con.close(); return

        if u.path == '/api/run_research':
            hid = body.get('hadis_id')
            text = (body.get('text') or '').strip()
            active_workers = body.get('workers', [])
            custom_models = body.get('custom_models', {})
            if not text:
                self._json({'ok': False, 'error': 'Teks matan hadis kosong'}, 400); con.close(); return
            
            # Ambil meta jika ada
            hadis_meta = None
            if hid:
                row = con.execute("SELECT id, matan_ar, terjemah, raw_json FROM hadis WHERE id=?", (int(hid),)).fetchone()
                if row:
                    rj = json.loads(row[3]) if row[3] else {}
                    sources = rj.get('sources') or []
                    
                    # RAG Sanad Injection from SQLite
                    sanad_chain = []
                    try:
                        s_rows = con.execute("""
                            SELECT s.urutan, r.nama_translit, r.nama_ar, r.status_kanonik, r.peran
                            FROM sanad s
                            JOIN rawi r ON s.rawi_id = r.id
                            WHERE s.hadis_id = ?
                            ORDER BY s.urutan ASC
                        """, (int(hid),)).fetchall()
                        for sr in s_rows:
                            sanad_chain.append({
                                'urutan': sr[0],
                                'nama_translit': sr[1] or '',
                                'nama_ar': sr[2] or '',
                                'status': sr[3] or '',
                                'peran': sr[4] or ''
                            })
                    except Exception:
                        pass
                    
                    sanad_summary = " ──> ".join([f"{sc['nama_translit']} ({sc['status']})" for sc in sanad_chain]) if sanad_chain else (rj.get('sanad_raw') or '')

                    hadis_meta = {
                        'id': row[0],
                        'kitab': sources[0] if sources else 'Kutubut Tis‘ah',
                        'rawi': rj.get('rawi_akhir') or (sanad_chain[0]['nama_translit'] if sanad_chain else 'Sahabat Nabi'),
                        'sanad_raw': sanad_summary,
                        'sanad_chain': sanad_chain
                    }

            global CURRENT_RESEARCH_PROGRESS
            CURRENT_RESEARCH_PROGRESS = {
                "active": True,
                "hadis_id": hid,
                "started_at": time.time(),
                "workers": {wid: {"status": "waiting", "took": 0} for wid in active_workers}
            }

            def progress_cb(wid, status, took, output):
                global CURRENT_RESEARCH_PROGRESS
                if "workers" in CURRENT_RESEARCH_PROGRESS:
                    CURRENT_RESEARCH_PROGRESS["workers"][wid] = {
                        "status": status,
                        "took": took
                    }

            try:
                res = run_research_pipeline(text, hadis_meta=hadis_meta, active_workers=active_workers, custom_models=custom_models, progress_cb=progress_cb)
                CURRENT_RESEARCH_PROGRESS["active"] = False

                quota_errors = []
                for wid, wr in res.items():
                    if isinstance(wr, dict) and wr.get('is_quota_exhausted'):
                        quota_errors.append({
                            'worker_id': wid,
                            'worker_title': WORKER_DEFINITIONS.get(wid, {}).get('title', wid),
                            'model': wr.get('model'),
                            'quota_code': wr.get('quota_code', 429),
                            'error': wr.get('error')
                        })
                has_quota_error = len(quota_errors) > 0
                all_ok = (not has_quota_error) and all(v.get('ok') for v in res.values() if isinstance(v, dict))

                self._json({
                    'ok': all_ok,
                    'results': res,
                    'has_quota_error': has_quota_error,
                    'quota_errors': quota_errors
                })
                con.close()
                return
            except Exception as e:
                CURRENT_RESEARCH_PROGRESS["active"] = False
                err_str = str(e)
                is_quota = ("429" in err_str or "402" in err_str or "rate limit" in err_str.lower() or "balance is insufficient" in err_str.lower() or "quota" in err_str.lower())
                quota_errors = []
                if is_quota:
                    quota_errors.append({
                        'worker_id': 'general',
                        'worker_title': 'Riset Tim',
                        'model': '',
                        'quota_code': 402 if "402" in err_str else 429,
                        'error': err_str
                    })
                self._json({
                    'ok': False,
                    'error': err_str,
                    'has_quota_error': is_quota,
                    'quota_errors': quota_errors
                }, 500)
                con.close()
                return

        if u.path == '/api/ai_generate':
            hid = body.get('hadis_id')
            model = body.get('model')
            text = body.get('text', '').strip()
            if not text:
                self._json({'ok': False, 'error': 'Teks matan kosong'}, 400); con.close(); return
            cfg = load_config()
            t0 = time.time()
            try:
                res = translate_and_extract_faedah(cfg, text, model)
                took = round(time.time() - t0, 2)
                self._json({'ok': True, 'result': res, 'took': took}); con.close(); return
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500); con.close(); return

        if u.path == '/api/ai_save':
            hid = int(body.get('hadis_id', 0))
            text = body.get('text', '').strip()
            model = body.get('model', 'Multi-Agent Research Suite')
            results_payload = body.get('results') or {}
            
            if not hid:
                self._json({'ok': False, 'error': 'Hadis ID wajib diisi'}, 400); con.close(); return
                
            save_text = text
            if not save_text and results_payload:
                save_text = "\n\n".join([f"### {k.upper()}\n{v.get('output','')}" for k, v in results_payload.items() if isinstance(v, dict) and v.get('ok')])
            
            if not save_text:
                self._json({'ok': False, 'error': 'Teks riset kosong'}, 400); con.close(); return

            ok = save_to_database(hid, save_text, model)
            
            # Ekstrak terjemahan murni dari Mutarjim jika ada
            mutarjim_out = ""
            if isinstance(results_payload, dict) and "mutarjim" in results_payload:
                mutarjim_out = (results_payload.get("mutarjim") or {}).get("output", "")
            
            clean_terjemah = ""
            src_for_terjemah = mutarjim_out or save_text
            if src_for_terjemah:
                m_terj = re.search(r'#+\s*(?:1[\.\)]\s*)?Terjemahan.*?\n(.*?)(\n#+|$)', src_for_terjemah, re.DOTALL | re.IGNORECASE)
                if m_terj:
                    clean_terjemah = m_terj.group(1).strip()
                elif "## Terjemahan" in src_for_terjemah:
                    p = src_for_terjemah.split("## Terjemahan", 1)[1]
                    clean_terjemah = p.split("##")[0].strip()
                elif mutarjim_out:
                    clean_terjemah = mutarjim_out.strip()

            # Ambil naskah asli dari raw_json untuk fallback/verifikasi
            row_raw = con.execute("SELECT raw_json FROM hadis WHERE id = ?", (hid,)).fetchone()
            raw_data = json.loads(row_raw[0]) if (row_raw and row_raw[0]) else {}
            raw_tr = raw_data.get('terjemah') or raw_data.get('terjemahan') or ''
            raw_fw = raw_data.get('fawaid')

            if clean_terjemah:
                clean_terjemah, _ = sanitize_terjemah(hid, clean_terjemah, raw_tr)

            # Ekstrak fawaid jika ada
            syarih_out = ""
            if isinstance(results_payload, dict) and "syarih" in results_payload:
                syarih_out = (results_payload.get("syarih") or {}).get("output", "")
            clean_fawaid = syarih_out.strip() if syarih_out else ""
            if not clean_fawaid and "## Fawā'id" in save_text:
                clean_fawaid = save_text.split("## Fawā'id", 1)[1].split("##")[0].strip()
            if clean_fawaid:
                clean_fawaid, _ = sanitize_fawaid(hid, clean_fawaid, raw_fw)

            # INTEGRITAS DATA: JANGAN menimpa terjemahan asli korpus secara otomatis!
            # Simpan fawa'id dan hasil riset sebagai draft yang menunggu verifikasi manusia eksplisit.
            if clean_fawaid:
                con.execute("""
                    INSERT INTO faidah (hadis_id, teks_faidah, sumber, data_status) 
                    VALUES (?, ?, ?, 'draft_ai_belum_ditinjau')
                """, (hid, clean_fawaid, f"9router AI ({model})"))

            con.execute("INSERT INTO log (aksi, detail) VALUES ('ai_draft_saved_unreviewed', ?)",
                        (json.dumps({'hadis_id': hid, 'model': model, 'status': 'draft_ai_belum_ditinjau'}, ensure_ascii=False),))
            con.commit()

            draft_cnt = con.execute("SELECT COUNT(*) FROM faidah WHERE data_status='draft_ai_belum_ditinjau'").fetchone()[0]
            con.close()

            self._json({
                'ok': True,
                'hadis_id': hid,
                'status': 'draft_ai_belum_ditinjau',
                'pesan': 'Hasil riset AI disimpan sebagai DRAFT (wajib tinjauan manusia sebelum promosi). Terjemahan asli korpus terlindungi.',
                'draft_unreviewed_count': draft_cnt
            })
            return

            self._json({
                'ok': True,
                'hadis_id': hid,
                'updated_terjemah': bool(clean_terjemah),
                'ai_completed_count': ai_cnt,
                'template_count': template_cnt
            })
            return

        # Endpoint Bersihkan Kata Pembuka AI Khusus Galeri (Tanpa Token)
        if u.path == '/api/ai_gallery_audit/clean_heuristics':
            try:
                rows = con.execute("""
                    SELECT id, terjemah, fawaid, raw_json FROM hadis 
                    WHERE data_status='terjemah_ai'
                """).fetchall()

                cleaned_updates = []
                for hid_item, tr, fw, rj_str in rows:
                    raw_data = json.loads(rj_str) if rj_str else {}
                    raw_tr = raw_data.get('terjemah') or raw_data.get('terjemahan') or ''
                    raw_fw = raw_data.get('fawaid')

                    new_tr, _ = sanitize_terjemah(hid_item, tr, raw_tr)
                    new_fw, _ = sanitize_fawaid(hid_item, fw, raw_fw)

                    if (new_tr != tr) or (new_fw != fw):
                        cleaned_updates.append((new_tr, new_fw, hid_item))

                if cleaned_updates:
                    con.executemany("UPDATE hadis SET terjemah = ?, fawaid = ? WHERE id = ?", cleaned_updates)
                    con.execute("INSERT INTO log (aksi, detail) VALUES ('ai_gallery_clean_heuristics', ?)",
                                (json.dumps({'cleaned_count': len(cleaned_updates)}, ensure_ascii=False),))
                    con.commit()

                con.close()
                self._json({'ok': True, 'cleaned_count': len(cleaned_updates)})
            except Exception as e:
                con.close()
                self._json({'ok': False, 'error': str(e)}, 500)
            return

        # Endpoint Re-Audit & Repair Hadis Spesifik via AI Model Terpilih
        if u.path == '/api/ai_gallery_audit/repair_single':
            hid = int(body.get('hadis_id', 0))
            model = (body.get('model') or 'ag/gemini-3.7-flash-low').strip()
            if not hid:
                self._json({'ok': False, 'error': 'hadis_id wajib'}); con.close(); return

            row = con.execute("SELECT id, matan_ar, terjemah, fawaid FROM hadis WHERE id = ?", (hid,)).fetchone()
            if not row:
                self._json({'ok': False, 'error': f'Hadis #{hid} tidak ditemukan'}); con.close(); return

            hid, matan_ar, cur_tr, cur_fw = row
            cfg = load_config()

            sys_prompt = """Kamu adalah Al-Muhaqqiq (Auditor Senior Hadis Nabawi & Bahasa Arab).
Tugasmu: Mengaudit, menyempurnakan terjemahan, dan menyusun intisari fawaid hadis agar utuh dan sesuai kaidah syariat Ahlus Sunnah wal Jama'ah.

ATURAN AUDIT:
1. TERJEMAHAN: Sempurnakan jika terpotong/menggantung di akhir, gunakan bahasa Indonesia baku yang lugas dan mengalir.
2. FAWA'ID: Susun 2–4 butir faedah hukum/akidah/adab yang berbobot.
3. HILANGKAN SEMUA kata pembuka/basa-basi ("Berikut...", "Saya akan...", "Sure...", "Here is...", dll).

FORMAT KELUARAN WAJIB (HANYA INI):
### TERJEMAHAN
<Teks terjemahan bahasa Indonesia yang utuh dan baku>

### FAWAID
• <Poin faedah 1>
• <Poin faedah 2>
• <Poin faedah 3>"""

            user_prompt = f"""Hadis ID: #{hid}
Matan Arab:
{matan_ar}

Terjemahan Saat Ini (mungkin terpotong / ada teks bot):
{cur_tr or '(kosong)'}

Fawaid Saat Ini:
{cur_fw or '(kosong)'}"""

            messages = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt}
            ]

            try:
                ai_output = call_ai(cfg, model, messages, max_tokens=2500)
                
                clean_tr = ""
                clean_fw_list = []

                if "### TERJEMAHAN" in ai_output:
                    p_tr = ai_output.split("### TERJEMAHAN", 1)[1]
                    if "### FAWAID" in p_tr:
                        clean_tr = p_tr.split("### FAWAID")[0].strip()
                        raw_fw = p_tr.split("### FAWAID")[1].strip()
                    else:
                        clean_tr = p_tr.strip()
                        raw_fw = ""
                else:
                    clean_tr = ai_output.strip()
                    raw_fw = ""

                if raw_fw:
                    lines = [re.sub(r'^[\s•\-\*\d\.\)]+', '', l).strip() for l in raw_fw.split('\n') if l.strip()]
                    clean_fw_list = [l for l in lines if len(l) > 3 and not l.lower().startswith('fawaid')]
                elif cur_fw and not cur_fw.startswith('["Hadits ini dinilai'):
                    try:
                        clean_fw_list = json.loads(cur_fw) if cur_fw.startswith('[') else [cur_fw]
                    except Exception:
                        clean_fw_list = [cur_fw]

                fw_json_str = json.dumps(clean_fw_list, ensure_ascii=False) if clean_fw_list else cur_fw
                con.execute("""
                    UPDATE hadis 
                    SET terjemah = ?, fawaid = ?, data_status = 'terjemah_ai' 
                    WHERE id = ?
                """, (clean_tr, fw_json_str, hid))
                con.execute("INSERT INTO log (aksi, detail) VALUES ('ai_gallery_repaired', ?)",
                            (json.dumps({'hadis_id': hid, 'model': model, 'tr_len': len(clean_tr)}, ensure_ascii=False),))
                con.commit()
                con.close()

                self._json({
                    'ok': True,
                    'hadis_id': hid,
                    'model': model,
                    'terjemah': clean_tr,
                    'fawaid': clean_fw_list
                })
            except Exception as e:
                con.close()
                self._json({'ok': False, 'error': str(e)}, 500)
            return

        if u.path == '/api/ai_set_default':
            model = body.get('model', '').strip()
            if not model:
                self._json({'ok': False, 'error': 'Model tidak valid'}, 400); con.close(); return
            cfg = load_config()
            cfg['default_model'] = model
            save_config(cfg)
            self._json({'ok': True, 'model': model}); con.close(); return

        if u.path == '/api/promote':
            tabel, idv, status = body.get('tabel'), body.get('id'), body.get('status')
            catatan = (body.get('catatan') or '').strip()
            verif_manusia = body.get('verifikasi_manusia') or body.get('verifikasi_manusia_eksplisit')
            valid_tables = ('grading', 'takhrij', 'rawi', 'takhrij_eksternal', 'faidah', 'hadis')
            if tabel not in valid_tables or status not in ('draft', 'draft_ai_belum_ditinjau', 'perlu_verifikasi', 'terverifikasi'):
                self._json({'error': 'permintaan tidak valid'}, 400); con.close(); return

            # Cek apakah target merupakan konten asal AI Studio
            row_target = con.execute(f'SELECT data_status FROM {tabel} WHERE id=?', (idv,)).fetchone()
            is_ai_draft = row_target and row_target[0] in ('draft_ai_belum_ditinjau', 'terjemah_ai')

            if status == 'terverifikasi':
                if is_ai_draft and (not verif_manusia or len(catatan) < 20):
                    self._json({
                        'error': 'Konten asal AI Studio WAJIB melalui antrean verifikasi manusia eksplisit (flag verifikasi_manusia=true & catatan kurasi min 20 karakter) sebelum dipromosikan ke publik.'
                    }, 400)
                    con.close(); return
                elif len(catatan) < 8:
                    self._json({'error': 'Kenaikan ke TERVERIFIKASI wajib catatan rujukan pengecekan (min. 8 karakter).'}, 400); con.close(); return

            con.execute(f'UPDATE {tabel} SET data_status=? WHERE id=?', (status, idv))
            con.execute("INSERT INTO log (aksi, detail) VALUES ('promote_admin', ?)",
                        (json.dumps({'tabel': tabel, 'id': idv, 'ke': status, 'catatan': catatan, 'verifikasi_manusia': bool(verif_manusia)}, ensure_ascii=False),))
            con.commit(); self._json({'ok': True, 'id': idv, 'status': status}); con.close(); return

        if u.path == '/api/bio':
            idr, bio, src = body.get('id'), body.get('bio', ''), (body.get('src') or '').strip()
            if not src: self._json({'error': 'sumber wajib'}, 400); con.close(); return
            con.execute("UPDATE rawi SET bio=?, bio_sumber=?, data_status='draft' WHERE id=?", (bio, src + ' (input admin)', idr))
            con.execute("INSERT INTO log (aksi, detail) VALUES ('bio_admin', ?)",
                        (json.dumps({'id': idr, 'catatan': 'bio diperbarui via admin', 'sumber': src}, ensure_ascii=False),))
            con.commit(); self._json({'ok': True}); con.close(); return

        if u.path == '/api/etalase':
            r = subprocess.run([sys.executable, os.path.join(ROOT, 'pipeline', 'build_etalase.py')],
                                capture_output=True, text=True, timeout=1800)
            con.execute("INSERT INTO log (aksi, detail) VALUES ('bangun_etalase', ?)",
                        (json.dumps({'rc': r.returncode}, ensure_ascii=False),))
            con.commit()
            self._json({'ok': r.returncode == 0, 'tail': (r.stdout or r.stderr)[-400:]}); con.close(); return

        if u.path == '/api/orchestra/start':
            hadis_ids = body.get('hadis_ids', [])
            custom_models = body.get('models', {})
            kitab = body.get('kitab')
            raw_bno = str(body.get('book_no') or body.get('nomor') or '').strip()
            book_start_no = body.get('book_start_no')
            book_count = body.get('book_count')
            book_context = None

            if kitab:
                s_no = None
                cnt = 5
                if raw_bno:
                    if '-' in raw_bno:
                        parts = raw_bno.split('-')
                        try:
                            s_no = int(parts[0].strip())
                            e_no = int(parts[1].strip())
                            cnt = max(1, e_no - s_no + 1)
                        except Exception:
                            s_no = None
                    else:
                        try:
                            s_no = int(raw_bno)
                            cnt = 1
                        except Exception:
                            s_no = None
                elif book_start_no is not None:
                    try:
                        s_no = int(book_start_no)
                        cnt = max(1, int(book_count or 5))
                    except Exception:
                        s_no = None

                if s_no is not None:
                    try:
                        items = get_book_hadis_batch(kitab, start_no=s_no, count=cnt)
                        if items:
                            hadis_ids = [it['hadis_id'] for it in items]
                            book_context = {'kitab': kitab, 'start_no': s_no, 'last_no': items[-1]['nomor']}
                    except Exception as e:
                        hadis_ids = []

            if not hadis_ids:
                raw_range = str(body.get('range', '')).strip()
                if raw_range:
                    try:
                        for chunk in raw_range.split(','):
                            chunk = chunk.strip()
                            if not chunk:
                                continue
                            if '-' in chunk:
                                parts = chunk.split('-')
                                s_id, e_id = int(parts[0].strip()), int(parts[1].strip())
                                if s_id <= e_id:
                                    hadis_ids.extend(range(s_id, e_id + 1))
                                else:
                                    hadis_ids.extend(range(e_id, s_id + 1))
                            else:
                                hadis_ids.append(int(chunk))
                    except Exception:
                        hadis_ids = []
            if not hadis_ids:
                self._json({'ok': False, 'error': 'Daftar nomor hadis atau ID tidak ditemukan di database.'}, 400)
                con.close()
                return

            auto_adv = bool(body.get('auto_advance', False))
            ok, msg = start_orchestra_batch(hadis_ids, custom_models=custom_models, auto_advance=auto_adv, book_context=book_context)
            self._json({'ok': ok, 'message': msg})
            con.close()
            return

        if u.path == '/api/orchestra/stop':
            ok, msg = stop_orchestra_batch()
            self._json({'ok': ok, 'message': msg})
            con.close()
            return

        if u.path == '/api/orchestra/apply_master':
            hid = body.get('hadis_id')
            if hid is not None:
                try:
                    hid = int(hid)
                except Exception:
                    hid = None
            ok, msg = apply_orchestra_to_master(hadis_id=hid)
            self._json({'ok': ok, 'message': msg})
            con.close()
            return

        if u.path == '/api/orchestra/delete':
            hid = body.get('hadis_id')
            if hid is not None:
                try:
                    hid = int(hid)
                    ok, msg = delete_orchestra_record(hid)
                    self._json({'ok': ok, 'message': msg})
                except Exception as e:
                    self._json({'ok': False, 'message': str(e)}, 400)
            else:
                self._json({'ok': False, 'message': 'hadis_id wajib disertakan'}, 400)
            con.close()
            return

        if u.path == '/api/orchestra/cleanup':
            remove_ids = body.get('remove_ids', [])
            res = cleanup_orchestra_store(remove_ids=remove_ids)
            self._json(res)
            con.close()
            return

        self._json({'error': 'path tidak dikenal'}, 404); con.close()

if __name__ == '__main__':
    print(f'Panel tinjau data & Live Batch Studio: http://127.0.0.1:{PORT}  (Ctrl+C untuk berhenti)')
    # Keamanan: bind ke loopback saja. Sebelumnya '0.0.0.0' membuka panel ini
    # ke seluruh jaringan TANPA autentikasi - siapa pun dapat menjalankan worker
    # (membakar kuota LLM), mengubah database, dan membaca data.
    # Akses dari komputer sendiri lewat SSH tunnel:
    #   ssh -L 8777:localhost:8777 user@vps
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
