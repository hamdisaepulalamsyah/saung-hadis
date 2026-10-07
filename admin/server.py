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
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Saung Hadis — AI Studio &amp; Panel Riset</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Amiri:ital,wght@0,400;0,700;1,400&family=Scheherazade+New:wght@400;700&display=swap" rel="stylesheet">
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
    --ink-secondary: #334155;
    --mute: #64748b;
    --accent: #0284c7;
    --accent-light: #e0f2fe;
    --accent-dark: #0369a1;
    --emerald: #059669;
    --emerald-light: #ecfdf5;
    --gold: #d97706;
    --gold-light: #fef3c7;
    --ok: #16a34a;
    --ok-light: #dcfce7;
    --err: #dc2626;
    --err-light: #fee2e2;
  }
  html.dark {
    --bg: #090d16;
    --surface: #0f172a;
    --surface-subtle: #1e293b;
    --border: #263345;
    --border-hover: #3b4d66;
    --ink: #f8fafc;
    --ink-secondary: #cbd5e1;
    --mute: #94a3b8;
    --accent: #38bdf8;
    --accent-light: #082f49;
    --accent-dark: #0284c7;
    --emerald: #10b981;
    --emerald-light: #064e3b;
    --gold: #f59e0b;
    --gold-light: #451a03;
    --ok: #22c55e;
    --ok-light: #052e16;
    --err: #ef4444;
    --err-light: #450a0a;
  }
  html.dark body {
    background: var(--bg);
    color: var(--ink);
  }
  html.dark header {
    background: rgba(15, 23, 42, 0.94);
    border-bottom: 1px solid var(--border);
  }
  html.dark nav.main-nav {
    background: #0f172a;
    border-bottom: 1px solid var(--border);
  }
  html.dark .card {
    background: var(--surface);
    border-color: var(--border) !important;
    color: var(--ink);
    box-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.5);
  }
  html.dark select, html.dark input, html.dark textarea {
    background: #1e293b !important;
    color: #f8fafc !important;
    border-color: #334155 !important;
  }
  html.dark select:focus, html.dark input:focus {
    border-color: #38bdf8 !important;
  }
  html.dark .quick-pill {
    background: #1e293b;
    color: #cbd5e1;
    border-color: #334155;
  }
  html.dark .quick-pill:hover {
    background: #273549;
    color: #f8fafc;
    border-color: #475569;
  }
  html.dark .quick-pill.active {
    background: #38bdf8;
    color: #090d16;
    border-color: #38bdf8;
    box-shadow: 0 2px 8px rgba(56, 189, 248, 0.3);
  }
  html.dark .nav-btn.active {
    color: #38bdf8;
    border-bottom-color: #38bdf8;
  }
  html.dark .nav-btn {
    color: #94a3b8;
  }
  html.dark .audit-subnav {
    border-bottom-color: var(--border);
  }
  html.dark .audit-subnav-btn {
    color: #94a3b8;
  }
  html.dark .audit-subnav-btn.active {
    color: #38bdf8;
    border-bottom-color: #38bdf8;
  }
  html.dark .stat-box {
    background: #1e293b !important;
    border-color: #334155 !important;
    color: #f8fafc !important;
  }
  html.dark .arabic-box, html.dark .arabic {
    background: #1e293b !important;
    color: #f8fafc !important;
    border-color: #334155 !important;
  }
  .arabic {
    font-family: 'Amiri', 'Scheherazade New', 'Traditional Arabic', serif;
    direction: rtl;
    text-align: right;
    line-height: 2.1;
    font-feature-settings: "cv01" on, "cv02" on;
    word-spacing: 2px;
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
  }
  body {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    letter-spacing: -0.01em;
  }
  
  /* Header */
  header {
    background: rgba(255, 255, 255, 0.96);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 0;
    z-index: 50;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .brand-logo {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: linear-gradient(135deg, #064e3b 0%, #0f172a 100%);
    color: #34d399;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 18px;
    letter-spacing: -0.02em;
    box-shadow: 0 4px 10px rgba(6, 78, 59, 0.25);
  }
  .brand-text h1 {
    font-size: 15.5px;
    font-weight: 800;
    color: var(--ink);
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .brand-text p {
    font-size: 11.5px;
    color: var(--mute);
    font-weight: 500;
  }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .badge-status {
    font-size: 11.5px;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: var(--ok-light);
    color: var(--ok);
    border: 1px solid #bbf7d0;
  }
  .badge-status.warn {
    background: var(--gold-light);
    color: var(--gold);
    border-color: #fde68a;
  }
  .link-website {
    font-size: 12px;
    color: #ffffff;
    background: #0f172a;
    text-decoration: none;
    padding: 6px 12px;
    border-radius: 8px;
    border: 1px solid #0f172a;
    font-weight: 700;
    transition: all 0.15s;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .link-website:hover {
    background: #1e293b;
    border-color: #1e293b;
    transform: translateY(-1px);
  }

  /* Nav Tabs */
  nav.main-nav {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
    display: flex;
    gap: 4px;
    overflow-x: auto;
  }
  .nav-btn {
    font: inherit;
    font-size: 13.5px;
    font-weight: 500;
    padding: 12px 16px;
    border: none;
    background: none;
    cursor: pointer;
    color: var(--mute);
    border-bottom: 2px solid transparent;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    white-space: nowrap;
    transition: all 0.15s;
  }
  .nav-btn:hover {
    color: var(--ink);
  }
  .nav-btn.active {
    color: var(--ink);
    font-weight: 700;
    border-bottom-color: var(--ink);
  }
  .nav-btn.special-ai.active {
    color: var(--accent-dark);
    border-bottom-color: var(--accent);
  }

  /* Container */
  main {
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px 16px 48px;
    min-width: 0;
    box-sizing: border-box;
  }

  /* Cards */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 18px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    min-width: 0;
    max-width: 100%;
    box-sizing: border-box;
    overflow: hidden;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    flex-wrap: wrap;
    gap: 10px;
  }
  .card-title {
    font-size: 16px;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: -0.01em;
  }
  .card-subtitle {
    font-size: 12.5px;
    color: var(--mute);
    margin-top: 2px;
  }

  /* Buttons & Controls */
  .btn {
    font: inherit;
    font-size: 12.5px;
    font-weight: 600;
    padding: 7px 14px;
    border-radius: 7px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink-secondary);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: all 0.15s ease;
    text-decoration: none;
  }
  .btn:hover {
    background: var(--surface-subtle);
    border-color: var(--border-hover);
    color: var(--ink);
  }
  .btn:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }
  .btn-primary {
    background: #0f172a;
    color: #ffffff;
    border-color: #0f172a;
  }
  .btn-primary:hover:not(:disabled) {
    background: #1e293b;
    border-color: #1e293b;
    color: #ffffff;
  }
  .btn-accent {
    background: var(--accent);
    color: #ffffff;
    border-color: var(--accent);
  }
  .btn-accent:hover:not(:disabled) {
    background: var(--accent-dark);
    border-color: var(--accent-dark);
    color: #ffffff;
  }
  .btn-gold {
    background: var(--gold);
    color: #ffffff;
    border-color: var(--gold);
  }
  .btn-gold:hover:not(:disabled) {
    background: #b45309;
    border-color: #b45309;
    color: #ffffff;
  }
  .btn-sm {
    padding: 5px 10px;
    font-size: 11.5px;
  }

  /* Form Elements */
  input[type=text], select, textarea {
    font: inherit;
    font-size: 13px;
    padding: 8px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    color: var(--ink);
    outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  input[type=text]:focus, select:focus, textarea:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.12);
  }
  label {
    display: block;
    font-size: 12px;
    font-weight: 600;
    color: var(--ink-secondary);
    margin-bottom: 5px;
  }

  /* Sub Filter Pills (for Verification) */
  .pill-bar {
    display: flex;
    gap: 6px;
    margin-bottom: 14px;
    overflow-x: auto;
    padding-bottom: 2px;
  }
  .pill-btn {
    font: inherit;
    font-size: 12.5px;
    font-weight: 500;
    padding: 6px 14px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink-secondary);
    cursor: pointer;
    transition: all 0.15s;
  }
  .pill-btn:hover {
    background: var(--surface-subtle);
    color: var(--ink);
  }
  .pill-btn.active {
    background: var(--ink);
    color: #ffffff;
    border-color: var(--ink);
    font-weight: 600;
  }

  /* Table Style */
  table {
    width: 100%;
    border-collapse: collapse;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    font-size: 13px;
  }
  th {
    background: var(--surface-subtle);
    padding: 10px 14px;
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--mute);
    font-weight: 700;
    text-align: left;
    border-bottom: 1px solid var(--border);
  }
  td {
    padding: 12px 14px;
    border-bottom: 1px solid #f1f5f9;
    vertical-align: top;
  }
  td .ar {
    direction: rtl;
    font-family: 'Scheherazade New', 'Amiri', serif;
    font-size: 18px;
    line-height: 1.7;
    color: var(--ink);
  }
  td .src {
    font-size: 11.5px;
    color: var(--mute);
    margin-top: 4px;
  }
  .tag {
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 5px;
    background: var(--surface-subtle);
    color: var(--mute);
    border: 1px solid var(--border);
  }


  /* Clean SVG Icons & Thurath Workbench Aesthetics */
  .svg-icon {
    width: 16px;
    height: 16px;
    stroke-width: 1.8;
    stroke: currentColor;
    fill: none;
    stroke-linecap: round;
    stroke-linejoin: round;
    display: inline-block;
    vertical-align: middle;
    flex-shrink: 0;
  }
  .svg-icon-sm { width: 13.5px; height: 13.5px; stroke-width: 1.8; }
  .svg-icon-md { width: 18px; height: 18px; stroke-width: 1.8; }
  .svg-icon-lg { width: 22px; height: 22px; stroke-width: 1.8; }

  /* Worker Grid & Cards (Scholarly Workbench - Anti AI Slop) */
  .workers-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
    gap: 14px;
    min-width: 0;
    width: 100%;
  }
  @media(max-width: 640px) { .workers-grid { grid-template-columns: 1fr; } }
  
  .worker-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    box-sizing: border-box;
  }
  .worker-card:hover {
    border-color: var(--border-hover);
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
  }
  .worker-card.flash-updated {
    border-color: #059669 !important;
    box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.25) !important;
    transition: none !important;
  }
  .worker-card.quota-exhausted {
    border-color: #ef4444 !important;
    box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.3), 0 6px 20px rgba(239, 68, 68, 0.18) !important;
    animation: pulse-border 2s infinite ease-in-out;
  }
  @keyframes pulse-border {
    0%, 100% { box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.25); }
    50% { box-shadow: 0 0 0 6px rgba(239, 68, 68, 0.45); }
  }

  /* Clean, unified card top - no rainbow borders */
  .worker-card {
    border-top: 1px solid var(--border);
  }

  /* Connected Step Circles Stepper (Anti-Slop & High-Elegance Turats) */
  .orch-stepper-wrap {
    position: relative;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px 12px;
    overflow-x: auto;
  }
  .orch-stepper-track {
    position: absolute;
    top: 31px;
    left: 45px;
    right: 45px;
    height: 2px;
    background: #e2e8f0;
    z-index: 1;
  }
  .orch-step-item {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    align-items: center;
    cursor: pointer;
    background: transparent;
    border: none;
    padding: 0 4px;
    min-width: 90px;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    outline: none;
  }
  .orch-step-circle {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #ffffff;
    border: 2px solid #cbd5e1;
    color: var(--ink-secondary);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    font-weight: 800;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    transition: all 0.2s ease;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  }
  .orch-step-item:hover .orch-step-circle {
    border-color: #059669;
    color: #059669;
    transform: translateY(-2px);
  }
  .orch-step-item.active .orch-step-circle {
    background: #059669;
    border-color: #059669;
    color: #ffffff;
    box-shadow: 0 0 0 4px rgba(5, 150, 105, 0.15), 0 2px 6px rgba(5, 150, 105, 0.3);
    transform: scale(1.08);
  }
  .orch-step-label {
    margin-top: 6px;
    font-size: 11px;
    font-weight: 700;
    color: var(--mute);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    text-align: center;
    white-space: nowrap;
    transition: color 0.15s ease;
  }
  .orch-step-sublabel {
    font-size: 10px;
    color: var(--mute);
    margin-top: 1px;
    white-space: nowrap;
  }
  .orch-step-item.active .orch-step-label {
    color: var(--ink);
    font-weight: 800;
  }
  .orch-step-item.active .orch-step-sublabel {
    color: #059669;
    font-weight: 600;
  }

  /* Mobile Responsive Archive Cards (Anti-Overflow & Anti-Slop) */
  .orch-archive-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    display: flex;
    flex-direction: column;
    gap: 10px;
    transition: all 0.2s ease;
  }
  .orch-archive-card:hover {
    border-color: #cbd5e1;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.06);
  }
  .orch-card-top-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }
  .orch-card-title-group {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .orch-card-id {
    font-weight: 800;
    color: var(--ink);
    font-size: 13px;
    font-family: ui-monospace, monospace;
    background: var(--surface-subtle);
    padding: 2px 7px;
    border-radius: 4px;
    border: 1px solid var(--border);
  }
  .orch-card-book {
    font-weight: 700;
    font-size: 13.5px;
    color: var(--ink);
  }
  .orch-card-text {
    font-size: 13px;
    color: #334155;
    line-height: 1.55;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .orch-card-meta-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 11.5px;
  }
  .orch-card-badge {
    padding: 3px 8px;
    border-radius: 5px;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    white-space: nowrap;
  }
  .orch-card-actions {
    display: flex;
    gap: 8px;
    align-items: center;
    margin-top: 2px;
    padding-top: 8px;
    border-top: 1px solid #f1f5f9;
  }

  @media (max-width: 768px) {
    .orch-desktop-table-wrap {
      display: none !important;
    }
    .orch-mobile-cards-wrap {
      display: flex !important;
    }
    #dlg-orchestra-detail {
      width: 96% !important;
      max-width: 96% !important;
      max-height: 92vh !important;
      margin: auto !important;
    }
    #orch-modal-body {
      padding: 12px 14px !important;
      max-height: 65vh !important;
    }
    .orch-stepper-wrap {
      padding: 10px 12px !important;
    }
    .orch-stepper-inner {
      min-width: 600px !important;
    }
    .orch-step-circle {
      width: 28px !important;
      height: 28px !important;
      font-size: 11.5px !important;
    }
    .orch-step-label {
      font-size: 10.5px !important;
    }
    .orch-step-sublabel {
      font-size: 9.5px !important;
    }
    .orch-stepper-track {
      top: 15px !important;
    }
  }
  @media (min-width: 769px) {
    .orch-desktop-table-wrap {
      display: block !important;
    }
    .orch-mobile-cards-wrap {
      display: none !important;
    }
  }

  .worker-card > div {
    min-width: 0;
    max-width: 100%;
  }
  select, .worker-select {
    min-width: 0;
    max-width: 100%;
    width: 100%;
    text-overflow: ellipsis;
    overflow: hidden;
    white-space: nowrap;
    box-sizing: border-box;
    font-size: 12px;
    padding: 6px 8px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: #ffffff;
    color: var(--ink);
  }
  select:focus, .worker-select:focus {
    border-color: #059669;
    box-shadow: 0 0 0 2px rgba(5, 150, 105, 0.15);
    outline: none;
  }
  .worker-top {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 8px;
  }
  .worker-icon-box {
    width: 38px;
    height: 38px;
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: var(--surface-subtle);
    color: var(--ink);
    border: 1px solid var(--border);
  }

  .worker-name {
    font-size: 13.5px;
    font-weight: 700;
    color: var(--ink);
    line-height: 1.25;
  }
  .worker-ar {
    font-family: 'Amiri', serif;
    font-size: 13px;
    color: var(--gold);
    direction: rtl;
    margin-top: 1px;
  }
  .worker-desc {
    font-size: 12px;
    color: var(--ink-secondary);
    line-height: 1.45;
    margin-bottom: 12px;
    min-height: 36px;
  }
  .worker-footer {
    padding-top: 10px;
    border-top: 1px dashed var(--border);
  }
  .worker-status-badge {
    font-size: 11px;
    padding: 3px 9px;
    border-radius: 20px;
    background: var(--surface-subtle);
    color: var(--mute);
    border: 1px solid var(--border);
    font-weight: 600;
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    transition: all 0.15s ease;
  }
  .worker-status-badge .status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--mute);
    display: inline-block;
  }
  .worker-status-badge.ok {
    background: #ecfdf5;
    color: #065f46;
    border-color: #a7f3d0;
  }
  .worker-status-badge.ok .status-dot {
    background: #10b981;
    box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
  }
  .worker-status-badge.err {
    background: #fef2f2;
    color: #991b1b;
    border-color: #fecaca;
  }
  .worker-status-badge.err .status-dot {
    background: #ef4444;
    box-shadow: 0 0 0 2px rgba(239, 68, 68, 0.2);
  }
  .worker-status-badge.quota-err {
    background: #fef2f2;
    color: #b91c1c;
    border-color: #f87171;
    font-weight: 700;
  }
  .worker-status-badge.quota-err .status-dot {
    background: #dc2626;
    box-shadow: 0 0 0 2px rgba(220, 38, 38, 0.4);
    animation: blink-dot 1s infinite;
  }
  @keyframes blink-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.2; }
  }
  .worker-status-badge.testing {
    background: #fffbeb;
    color: #92400e;
    border-color: #fde68a;
  }
  .worker-status-badge.testing .status-dot {
    background: #f59e0b;
    animation: pulse 1s infinite;
  }

  /* Search Box in Worker Card */
  .worker-search-wrap {
    position: relative;
    margin-bottom: 6px;
  }
  .worker-search-wrap .search-icon {
    position: absolute;
    left: 8px;
    top: 50%;
    transform: translateY(-50%);
    color: #94a3b8;
    pointer-events: none;
    display: flex;
    align-items: center;
  }
  .worker-search-input {
    width: 100%;
    font-size: 11.5px;
    padding: 6px 8px 6px 28px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface-subtle);
    color: var(--ink);
    box-sizing: border-box;
    transition: border-color 0.15s, background 0.15s;
  }
  .worker-search-input:focus {
    outline: none;
    border-color: #059669;
    background: #ffffff;
    box-shadow: 0 0 0 2px rgba(5, 150, 105, 0.12);
  }

  /* Action Buttons in Worker Card */
  .btn-worker-test {
    font-size: 11.5px;
    padding: 5px 9px;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-weight: 600;
  }
  .btn-worker-log {
    font-size: 11px;
    padding: 5px 8px;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .btn-samakan {
    background: #ecfdf5;
    color: #065f46;
    border: 1px solid #a7f3d0;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .btn-samakan:hover {
    background: #d1fae5;
    border-color: #6ee7b7;
    color: #064e3b;
  }
  .btn-samakan-worker {
    background: #f0fdf4;
    color: #166534;
    border: 1px solid #bbf7d0;
    font-size: 11px;
    padding: 5px 8px;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    cursor: pointer;
  }
  .btn-samakan-worker:hover {
    background: #dcfce7;
    border-color: #86efac;
  }

  .status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
    display: inline-block;
  }

  /* Quick Actions Toolbar */
  .quick-bar {
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
  }

  /* Research Console Grid */
  .console-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr);
    gap: 16px;
    min-width: 0;
    width: 100%;
  }
  @media(max-width: 900px) { .console-grid { grid-template-columns: minmax(0, 1fr); } }

  pre, code, #batch-console-log {
    min-width: 0;
    max-width: 100%;
    box-sizing: border-box;
    word-break: break-word;
    overflow-wrap: break-word;
    white-space: pre-wrap;
    overflow-x: auto;
  }

  /* Toast Notification */
  #toast-container {
    position: fixed;
    bottom: 24px;
    right: 24px;
    z-index: 99999;
    display: flex;
    flex-direction: column;
    gap: 8px;
    pointer-events: none;
    max-width: 90vw;
  }
  .toast {
    pointer-events: auto;
    background: #0f172a;
    color: #ffffff;
    padding: 11px 16px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 500;
    box-shadow: 0 10px 25px rgba(0,0,0,0.18);
    display: flex;
    align-items: center;
    gap: 10px;
    max-width: 440px;
    animation: toastIn 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards;
    transition: opacity 0.25s, transform 0.25s;
  }
  .toast.toast-ok { background: #064e3b; border: 1px solid #10b981; }
  .toast.toast-err { background: #7f1d1d; border: 1px solid #ef4444; }
  .toast.toast-warn { background: #78350f; border: 1px solid #f59e0b; }
  @keyframes toastIn { from { opacity: 0; transform: translateY(10px) scale(0.97); } to { opacity: 1; transform: translateY(0) scale(1); } }

  .arabic-box {
    direction: rtl;
    font-family: 'Amiri', 'Scheherazade New', serif;
    font-size: 20px;
    line-height: 2.2;
    background: #fffdfa;
    border: 1px solid #e2d9cb;
    border-radius: 10px;
    padding: 14px 16px;
    color: #1c1917;
    width: 100%;
    min-height: 120px;
    box-shadow: inset 0 1px 3px rgba(0,0,0,0.02);
    transition: font-size 0.15s ease;
  }

  /* Divisions Checklist */
  .div-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    background: var(--surface-subtle);
    padding: 12px;
    border-radius: 8px;
    border: 1px solid var(--border);
    margin-top: 6px;
    margin-bottom: 16px;
  }
  .div-label {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12.5px;
    color: var(--ink-secondary);
    cursor: pointer;
    user-select: none;
    margin: 0;
  }
  .div-label input[type=checkbox] {
    accent-color: var(--accent);
    cursor: pointer;
  }

  /* Output Viewer */
  /* Live Research Cockpit & Cards */
  .worker-live-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
    transition: all 0.25s ease;
  }
  .worker-live-card.running {
    border-color: #3b82f6;
    background: #eff6ff;
    box-shadow: 0 0 0 1px #3b82f6;
  }
  .worker-live-card.done {
    border-color: #10b981;
    background: #ecfdf5;
  }
  .worker-live-card.error {
    border-color: #ef4444;
    background: #fef2f2;
  }
  .live-pill {
    font-size: 10.5px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 12px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    color: var(--mute);
  }
  .live-pill.running {
    background: #dbeafe;
    border-color: #93c5fd;
    color: #1d4ed8;
  }
  .live-pill.done {
    background: #d1fae5;
    border-color: #6ee7b7;
    color: #065f46;
  }
  .live-pill.error {
    background: #fee2e2;
    border-color: #fca5a5;
    color: #991b1b;
  }
  @keyframes spinSlow {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  .report-viewer {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px;
    min-height: 380px;
    max-height: 540px;
    overflow-y: auto;
    font-size: 13px;
    line-height: 1.65;
    color: var(--ink);
  }
  .report-section {
    margin-bottom: 18px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }
  .report-section:last-child {
    border-bottom: none;
    margin-bottom: 0;
    padding-bottom: 0;
  }
  .report-heading {
    font-size: 14px;
    font-weight: 700;
    color: var(--ink);
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
  }
  .report-meta {
    font-size: 11px;
    font-weight: normal;
    color: var(--mute);
    background: var(--surface-subtle);
    padding: 2px 7px;
    border-radius: 4px;
    border: 1px solid var(--border);
  }
  .report-content {
    white-space: pre-wrap;
    font-family: inherit;
  }

  /* Result Tabs */
  .res-tab-bar {
    display: flex;
    gap: 5px;
    overflow-x: auto;
    padding-bottom: 8px;
    margin-bottom: 10px;
  }
  .res-tab {
    font: inherit;
    font-size: 11.5px;
    font-weight: 600;
    padding: 5px 11px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--mute);
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.15s;
  }
  .res-tab:hover {
    background: var(--surface-subtle);
    color: var(--ink);
  }
  .res-tab.active {
    background: var(--ink);
    color: #ffffff;
    border-color: var(--ink);
  }

  /* Live Batch Styles */
  @keyframes pulse { 0%, 100% { opacity:1; transform:scale(1); } 50% { opacity:0.4; transform:scale(0.85); } }
  .pulse { animation: pulse 1.8s infinite; }
  .feed-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 14px;
    margin-bottom: 10px;
  }
  .feed-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 8px;
    border-bottom: 1px solid var(--surface-subtle);
    padding-bottom: 6px;
  }
  .feed-card .fawaid-box {
    background: #fffbeb;
    border-left: 3px solid var(--gold);
    padding: 8px 12px;
    font-size: 12.5px;
    line-height: 1.5;
    color: #78350f;
    border-radius: 0 6px 6px 0;
  }

  /* Structured Fawā'id View (Vibecoding UI Design System) */
  .fawaid-structured-wrap {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 8px;
  }
  .fawaid-card-section {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.02);
  }
  .fawaid-sec-header {
    display: flex;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 6px;
    flex-wrap: wrap;
  }
  .fawaid-sec-title {
    font-weight: 700;
    font-size: 12.5px;
    color: #92400e;
    letter-spacing: -0.01em;
  }
  .fawaid-sec-sub {
    font-weight: 500;
    font-size: 11px;
    color: var(--mute);
    background: var(--surface-subtle);
    padding: 1px 6px;
    border-radius: 4px;
    border: 1px solid var(--border);
  }
  .fawaid-points-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .fawaid-point-row {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    font-size: 12.5px;
    line-height: 1.6;
    color: var(--ink);
  }
  .fawaid-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: #fef3c7;
    color: #92400e;
    font-size: 10.5px;
    font-weight: 700;
    flex: none;
    border: 1px solid #fde68a;
    margin-top: 2px;
  }
  .fawaid-point-content {
    flex: 1;
  }
  .fawaid-bold {
    font-weight: 600;
    color: var(--ink);
  }
  .fawaid-para {
    font-size: 12.5px;
    line-height: 1.6;
    color: var(--ink);
    margin: 0 0 6px;
  }
  .fawaid-para:last-child {
    margin-bottom: 0;
  }

  /* ========================================================
     RESPONSIVE MOBILE STYLES (< 768px and < 440px)
     Optimal for smartphone checks (iPhone / Android)
     ======================================================== */
  @media (max-width: 768px) {
    header {
      padding: 10px 14px;
      flex-direction: column;
      align-items: stretch;
      gap: 10px;
    }
    .brand {
      justify-content: space-between;
      width: 100%;
    }
    .brand-logo {
      width: 32px;
      height: 32px;
      font-size: 16px;
      flex-shrink: 0;
    }
    .brand-text h1 {
      font-size: 13.5px;
      gap: 6px;
    }
    .brand-text p {
      display: none; /* Sembunyikan subtitle panjang di layar sempit */
    }
    .header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      width: 100%;
      padding-bottom: 2px;
      scrollbar-width: none;
      -webkit-overflow-scrolling: touch;
      flex-wrap: nowrap;
    }
    .header-actions::-webkit-scrollbar { display: none; }
    .header-actions .badge-status {
      font-size: 10.5px;
      padding: 3px 8px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .header-actions .btn-sm {
      padding: 5px 10px;
      font-size: 11px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .link-website {
      padding: 5px 10px;
      font-size: 11px;
      white-space: nowrap;
      flex-shrink: 0;
    }

    /* Navigation: Horizontal scrollable pills */
    nav.main-nav {
      padding: 0 10px;
      overflow-x: auto;
      scrollbar-width: none;
      -webkit-overflow-scrolling: touch;
      gap: 2px;
      background: var(--surface);
    }
    nav.main-nav::-webkit-scrollbar { display: none; }
    .nav-btn {
      padding: 11px 12px;
      font-size: 12.5px;
      gap: 5px;
      white-space: nowrap;
    }
    .nav-btn svg {
      width: 14px;
      height: 14px;
    }

    /* Container & Cards */
    main {
      padding: 12px 10px 48px;
    }
    .card {
      padding: 14px 12px;
      border-radius: 10px;
      margin-bottom: 14px;
    }
    .card-header {
      flex-direction: column;
      align-items: flex-start;
      gap: 8px;
    }
    .card-header > div:last-child {
      width: 100%;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    /* Banner */
    .card[style*="linear-gradient"] {
      padding: 14px !important;
    }
    .card[style*="linear-gradient"] h2 {
      font-size: 15px !important;
    }
    .card[style*="linear-gradient"] p {
      font-size: 11.5px !important;
      line-height: 1.5 !important;
    }

    /* Multi-Agent Workers Grid: 1 column on mobile */
    .workers-grid {
      grid-template-columns: 1fr !important;
      gap: 12px !important;
    }
    .worker-card {
      padding: 14px 12px;
    }
    .worker-card select, .worker-card .worker-select {
      font-size: 13px;
      padding: 8px 10px;
      min-height: 38px;
    }

    /* Batch Grid Stat Cards */
    #panel-batch > div:first-child {
      grid-template-columns: 1fr 1fr !important;
      gap: 8px !important;
    }

    /* Tables: horizontal smooth touch scroll */
    table {
      display: block;
      width: 100%;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      font-size: 12px;
    }
    th, td {
      padding: 8px 10px;
    }

    /* Console log: prevent mobile width blowout */
    #batch-console-log {
      max-height: 260px !important;
      font-size: 11px !important;
      padding: 10px !important;
    }

    /* Dialogs & Modals */
    dialog {
      width: 95vw !important;
      max-height: 88vh !important;
      padding: 16px !important;
    }
  }

  @media (max-width: 440px) {
    #panel-batch > div:first-child {
      grid-template-columns: 1fr !important;
    }
    .brand-text h1 {
      font-size: 12.5px;
    }
    .nav-btn {
      padding: 10px 9px;
      font-size: 11.5px;
    }
  }

  dialog:not([open]) { display: none !important; }
  dialog {
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 22px;
    width: min(480px, 92vw);
    box-shadow: 0 12px 30px rgba(0,0,0,0.12);
  }
  dialog::backdrop { background: rgba(15, 23, 42, 0.4); }
  /* ========================================================
     AUDIT KRITIS (AL-MUHAQQIQ) STYLES
     ======================================================== */
  .audit-hero {
    background: linear-gradient(135deg, #091e17 0%, #0f172a 60%, #1e1b4b 100%);
    color: #ffffff;
    border-radius: 14px;
    padding: 24px;
    margin-bottom: 20px;
    box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.1);
  }
  .audit-stat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 14px;
    margin-top: 18px;
  }
  .audit-stat-card {
    background: rgba(255, 255, 255, 0.06);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 14px 16px;
    transition: transform 0.15s ease;
  }
  .audit-stat-card:hover {
    transform: translateY(-2px);
    background: rgba(255, 255, 255, 0.09);
  }
  .audit-stat-label {
    font-size: 11.5px;
    font-weight: 600;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  .audit-stat-val {
    font-size: 24px;
    font-weight: 800;
    color: #f8fafc;
    margin-top: 4px;
    display: flex;
    align-items: baseline;
    gap: 6px;
  }
  .audit-model-bar {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 20px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
  }
  .audit-subnav {
    display: flex;
    gap: 8px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
    padding-bottom: 10px;
    overflow-x: auto;
  }
  .audit-subnav-btn {
    font: inherit;
    font-size: 13px;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink-secondary);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    transition: all 0.15s ease;
    white-space: nowrap;
  }
  .audit-subnav-btn:hover {
    background: var(--surface-subtle);
    color: var(--ink);
  }
  .audit-subnav-btn.active {
    background: #0f172a;
    color: #ffffff;
    border-color: #0f172a;
  }
  .audit-score-badge-lg {
    display: flex;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    width: 110px;
    height: 110px;
    border-radius: 50%;
    border: 4px solid;
    font-size: 32px;
    font-weight: 800;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
  }
  .score-pass {
    border-color: #10b981;
    color: #059669;
    background: #ecfdf5;
  }
  .score-warn {
    border-color: #f59e0b;
    color: #d97706;
    background: #fffbeb;
  }
  .score-fail {
    border-color: #ef4444;
    color: #dc2626;
    background: #fef2f2;
  }
  .pillar-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
    margin-top: 14px;
  }
  .pillar-card {
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 12px;
  }
  .pillar-card-title {
    font-size: 11px;
    font-weight: 700;
    color: var(--ink-secondary);
    display: flex;
    justify-content: space-between;
    margin-bottom: 6px;
  }
  .pillar-bar-bg {
    width: 100%;
    height: 6px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
  }
  .pillar-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.3s ease;
  }
  .side-by-side {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    margin-top: 16px;
  }
  @media (max-width: 860px) {
    .side-by-side {
      grid-template-columns: 1fr;
    }
  }
  .comparison-pane {
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    background: var(--surface);
  }
  .comparison-pane.proposed {
    border-color: #3b82f6;
    background: #f8fafc;
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.08);
  }
  .pane-header {
    font-size: 12px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .arabic-box {
    font-family: 'Amiri', 'Scheherazade New', serif;
    font-size: 19px;
    line-height: 1.85;
    direction: rtl;
    text-align: right;
    color: #0f172a;
    padding: 12px 14px;
    background: #ffffff;
    border-radius: 8px;
    border: 1px solid var(--border);
    margin-bottom: 12px;
  }
  .finding-item {
    padding: 10px 14px;
    border-radius: 8px;
    margin-bottom: 8px;
    border-left: 4px solid;
    font-size: 12.5px;
    line-height: 1.5;
  }
  .finding-error {
    background: #fef2f2;
    border-color: #ef4444;
    color: #991b1b;
  }
  .finding-warning {
    background: #fffbeb;
    border-color: #f59e0b;
    color: #92400e;
  }
  .finding-info {
    background: #f0f9ff;
    border-color: #0284c7;
    color: #075985;
  }
  
  /* Quick Pill Satset Presets */
  .quick-pill-group {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    align-items: center;
  }
  .quick-pill {
    padding: 8px 14px;
    min-height: 38px;
    border-radius: 8px;
    border: 1.5px solid var(--border);
    background: #ffffff;
    font-size: 12.5px;
    font-weight: 600;
    color: var(--ink-secondary);
    cursor: pointer;
    transition: all 0.15s ease;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .quick-pill:hover {
    background: var(--surface-subtle);
    border-color: #94a3b8;
    color: var(--ink);
    transform: translateY(-1px);
  }
  .quick-pill.active {
    background: #0f172a;
    color: #ffffff;
    border-color: #0f172a;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.2);
  }
  .pulse-live {
    animation: pulse-glow 2s infinite;
  }
  @keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.4); }
    50% { box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
  }
  .pulse-retry {
    animation: pulse-retry-glow 1.5s infinite;
  }
  @keyframes pulse-retry-glow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.5); }
    50% { box-shadow: 0 0 0 6px rgba(239, 68, 68, 0); }
  }
</style>
</head>
<body>

<!-- Header Sticky -->
<header>
  <div class="brand">
    <div class="brand-logo">
      <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24" style="stroke:#34d399;"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg>
    </div>
    <div class="brand-text">
      <h1>Saung Hadis Studio</h1>
      <p>Tahqiq &amp; Audit Kritis Korpus 38.932 Hadis</p>
    </div>
  </div>
  <div class="header-actions">
    <!-- Toggle Dark Mode -->
    <button id="btn-theme-toggle" class="btn btn-sm" onclick="toggleTheme()" style="background:var(--surface); border:1px solid var(--border); color:var(--ink); font-size:12px; font-weight:700; display:flex; align-items:center; gap:6px; cursor:pointer;" title="Ganti Tema Dark / Light">
      <svg id="icon-theme-sun" class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="display:none; color:#f59e0b;"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
      <svg id="icon-theme-moon" class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:#38bdf8;"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
      <span id="label-theme">Dark Mode</span>
    </button>
    <button id="btn-sync-9router" class="btn btn-sm" onclick="lakukanSync9router(true)" style="background:var(--surface); border:1px solid var(--border); color:var(--ink); font-size:12px; font-weight:700; display:flex; align-items:center; gap:5px; cursor:pointer;" title="Sinkronisasi live model 9Router">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>
      <span>Sync 9Router</span>
    </button>
    <span class="badge-status" id="header-conn-status">
      <span class="status-dot"></span> 9router Siap
    </span>
    <a href="https://saunghadis.web.id" target="_blank" class="link-website">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" x2="21" y1="14" y2="3"/></svg>
      <span>Web Publik</span>
    </a>
  </div>
</header>

<!-- Unified AI Research & Audit Navigation (Clean) -->
<nav class="main-nav">
  <button class="nav-btn special-ai active" id="tabbtn-audit" onclick="pindahNav('audit')">
    <svg class="svg-icon" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>
    <span>Pusat Audit &amp; Tahqiq</span>
  </button>
  <button class="nav-btn" id="tabbtn-ai" onclick="pindahNav('ai')">
    <svg class="svg-icon" viewBox="0 0 24 24"><rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>
    <span>Multi-Agent Lab</span>
  </button>
  <button class="nav-btn special-ai" id="tabbtn-orchestra" onclick="pindahNav('orchestra')" style="border-left: 2px solid #10b981;">
    <svg class="svg-icon" viewBox="0 0 24 24" style="color:#10b981;"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
    <span>🎓 Dewan Pakar Takhrij (6 AI Worker)</span>
  </button>
  <button class="nav-btn" id="tabbtn-verif" onclick="pindahNav('verif')">
    <svg class="svg-icon" viewBox="0 0 24 24"><path d="m9 11 3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
    <span>Antrean Verifikasi (QA)</span>
  </button>
</nav>

<main>

  <!-- ========================================================
       0. PUSAT AUDIT KRITIS HADIS (AL-MUHAQQIQ)
       ======================================================== -->
  <div id="panel-audit">

    <!-- Sub Navigation Tabs (Clean & Estetik) -->
    <div class="audit-subnav">
      <button class="audit-subnav-btn active" id="subbtn-audit-batch" onclick="pindahSubAudit('batch')">
        <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        <span>Autonomous Batch Auditor</span>
      </button>
      <button class="audit-subnav-btn" id="subbtn-audit-single" onclick="pindahSubAudit('single')">
        <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <span>Audit Satuan Interaktif</span>
      </button>
      <button class="audit-subnav-btn" id="subbtn-audit-queue" onclick="pindahSubAudit('queue')">
        <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
        <span>Antrean Korpus &amp; Penjelajah</span>
      </button>
    </div>

    <!-- SUB-TAB 1: AUTONOMOUS BATCH AUDITOR (FITUR UTAMA PALING MENCOLOK) -->
    <div id="subpanel-audit-batch" style="display:block;">
      <div class="card" style="border: 1px solid var(--border); box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.06); padding: 20px;">
        
        <!-- Header Ringkas & Live Indicator -->
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px;">
          <div style="display:flex; align-items:center; gap:10px;">
            <div style="width:36px; height:36px; border-radius:8px; background:var(--surface-subtle); border:1px solid var(--border); display:flex; align-items:center; justify-content:center; color:var(--accent);">
              <svg class="svg-icon" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
            </div>
            <div>
              <h2 style="font-size:16px; font-weight:800; color:var(--ink); margin:0;">Dual-Engine Batch Auditor</h2>
              <div style="font-size:12px; color:var(--mute); margin-top:1px;">Inspeksi 5 pilar &amp; remediasi ilmiah korpus hadis secara live</div>
            </div>
          </div>
          <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-sm" onclick="muatAuditStats()" style="font-size:11.5px; padding:5px 10px; background:var(--surface); border:1px solid var(--border); color:var(--ink);">
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21.5 2v6h-6M2.5 22v-6h6M2 11.5a10 10 0 0 1 18.8-4.3M22 12.5a10 10 0 0 1-18.8 4.2"/></svg>
              <span>Refresh</span>
            </button>
            <span id="batch-audit-badge-status" class="badge-status" style="font-size:11.5px; padding:4px 12px;">
              <span class="status-dot"></span> Memeriksa...
            </span>
          </div>
        </div>

        <!-- Realtime Korpus Progress Bar -->
        <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:10px; padding:12px 16px; margin-bottom:16px;">
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:12.5px; font-weight:700; color:var(--ink); margin-bottom:6px; flex-wrap:wrap; gap:8px;">
            <span style="display:inline-flex; align-items:center; gap:6px;">
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--emerald);"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
              <span>Progres Audit Korpus: <b id="bar-audit-text" style="color:var(--emerald);">0 / 38.932 Hadis (0%)</b></span>
            </span>
            <span id="bar-audit-speed" style="font-size:11.5px; color:var(--mute); font-weight:600;">Memuat checkpoint...</span>
          </div>
          <div style="background:var(--border); border-radius:999px; height:8px; overflow:hidden;">
            <div id="bar-audit-fill" style="width:0%; height:100%; background:linear-gradient(90deg, #10b981 0%, #059669 100%); transition:width 0.4s ease; border-radius:999px;"></div>
          </div>
        </div>

        <!-- 4 KARTU METRIK CLEAN (SVG ICONS - ZERO EMOJI) -->
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:10px; margin-bottom:16px;">
          <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <span style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.04em;">Lulus Audit</span>
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:#10b981;"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
            </div>
            <div id="stat-verified-count" style="font-size:24px; font-weight:800; color:var(--ink); line-height:1.2;">-</div>
            <div id="stat-verified-sub" style="font-size:11px; color:#10b981; margin-top:3px; font-weight:600;">verified_audit</div>
          </div>
          <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <span style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.04em;">Perlu Ditinjau</span>
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:#f59e0b;"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            </div>
            <div id="stat-reviewed-count" style="font-size:24px; font-weight:800; color:var(--ink); line-height:1.2;">-</div>
            <div id="stat-reviewed-sub" style="font-size:11px; color:#f59e0b; margin-top:3px; font-weight:600;">Skor &lt; 75 (antrean kuning)</div>
          </div>
          <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <span style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.04em;">Gagal Audit</span>
              <button class="btn btn-sm" onclick="bukaModalHadisGagal(1)" style="font-size:10px; padding:2px 6px; border:1px solid var(--border); color:var(--err); background:transparent; font-weight:700; cursor:pointer;">Detail</button>
            </div>
            <div id="stat-failed-count" style="font-size:24px; font-weight:800; color:var(--ink); line-height:1.2;">-</div>
            <div id="stat-failed-sub" style="font-size:11px; color:#ef4444; margin-top:3px; font-weight:600;">Koneksi putus / retry</div>
          </div>
          <div style="background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <span style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.04em;">Belum Diaudit</span>
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--mute);"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            </div>
            <div id="stat-pending-count" style="font-size:24px; font-weight:800; color:var(--ink); line-height:1.2;">-</div>
            <div id="stat-pending-sub" style="font-size:11px; color:var(--mute); margin-top:3px; font-weight:600;">Sisa antrean korpus</div>
          </div>
        </div>

        <!-- FAST CONFIG TOOLBAR -->
        <div style="background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 16px; margin-bottom:16px;">
          <!-- Presets Limit & Concurrency -->
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:12px;">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <span style="font-size:11.5px; font-weight:700; color:var(--mute); text-transform:uppercase;">Target:</span>
              <div class="quick-pill-group" id="pill-limit-group">
                <button type="button" class="quick-pill" onclick="pilihPresetLimit(50, this)">50</button>
                <button type="button" class="quick-pill" onclick="pilihPresetLimit(250, this)">250</button>
                <button type="button" class="quick-pill" onclick="pilihPresetLimit(500, this)">500</button>
                <button type="button" class="quick-pill active" onclick="pilihPresetLimit(1000, this)">1.000</button>
                <button type="button" class="quick-pill" onclick="pilihPresetLimit(5000, this)">5.000</button>
                <button type="button" class="quick-pill" onclick="pilihPresetLimit(38932, this)">Semua Sisa</button>
              </div>
              <select id="batch-audit-limit" style="display:none;"><option value="50">50</option><option value="250">250</option><option value="500">500</option><option value="1000" selected>1000</option><option value="5000">5000</option><option value="38932">38932</option></select>
            </div>

            <div style="display:flex; align-items:center; gap:8px;">
              <select id="batch-audit-minscore" style="font-size:12px; font-weight:700; padding:5px 8px; border-radius:6px; border:1px solid var(--border);">
                <option value="50">Min Skor ≥ 50</option>
                <option value="60">Min Skor ≥ 60</option>
                <option value="75" selected>Min Skor ≥ 75 (Ketat)</option>
              </select>
              <label style="display:flex; align-items:center; gap:5px; cursor:pointer; font-size:11.5px; font-weight:700; color:var(--ink); margin:0;">
                <input type="checkbox" id="batch-audit-autoapply" checked style="width:15px; height:15px;">
                <span>Auto-Apply</span>
              </label>
            </div>
          </div>

          <!-- DUAL-ENGINE PARALLEL CARDS (KEDUA MESIN PUNYA MODEL SELECTOR) -->
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:12px; margin-bottom:12px; padding-top:12px; border-top:1px solid var(--border);">
            
            <!-- KARTU MESIN 1: KORPUS UTAMA -->
            <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px; display:flex; flex-direction:column; justify-content:space-between;">
              <div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <div style="display:flex; align-items:center; gap:6px;">
                    <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--accent);"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                    <span style="font-size:13px; font-weight:800; color:var(--ink);">Mesin 1: Korpus Utama</span>
                  </div>
                  <span id="badge-engine-primary" class="badge-status" style="font-size:11px; padding:2px 8px;">
                    <span class="status-dot"></span> Siap
                  </span>
                </div>
                <div style="margin-bottom:8px;">
                  <label style="font-size:11px; font-weight:600; color:var(--mute); margin-bottom:3px; display:block;">Pilihan Model AI:</label>
                  <select id="audit-model-select" onchange="simpanPilihanModelAudit()" style="width:100%; font-size:12px; font-weight:600; padding:6px 8px; border-radius:6px; border:1px solid var(--border);">
                    <option value="cbai/deepseek-v4.1-flash" selected>DeepSeek V4.1 Flash (0.9s · Cepat &amp; Akurat)</option>
                    <option value="XKiro/qwen/qwen3.8-max:free">Qwen 3.8 Max (XKiro Free · High Accuracy)</option>
                    <option value="qd/qfmodel">Qwen 3.8 Flash (Qoder Free)</option>
                    <option value="Th/qwen3.8-flash:free">Qwen 3.8 Flash (Th Free)</option>
                    <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6 (Pakar Syarah Klasik)</option>
                    <option value="ag/gemini-3.8-flash-high">Gemini 3.8 Flash High (Deep Reasoning)</option>
                  </select>
                </div>
                <div style="margin-bottom:10px;">
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <label style="font-size:11px; font-weight:600; color:var(--mute); margin:0;">Worker Paralel:</label>
                    <span style="font-size:10.5px; color:var(--mute);">3 Worker (Cepat &amp; Stabil)</span>
                  </div>
                  <div class="quick-pill-group" id="pill-worker-group">
                    <button type="button" class="quick-pill" data-val="1" onclick="pilihPresetWorker(1, this)">1 Worker</button>
                    <button type="button" class="quick-pill active" data-val="3" onclick="pilihPresetWorker(3, this)">3 Worker</button>
                    <button type="button" class="quick-pill" data-val="5" onclick="pilihPresetWorker(5, this)">5 Worker</button>
                  </div>
                  <select id="batch-audit-concurrency" style="display:none;"><option value="1">1</option><option value="3" selected>3</option><option value="5">5</option></select>
                </div>
              </div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-primary" id="btn-start-primary" onclick="mulaiBatchAuditOtonom()" style="flex:1; padding:7px 10px; font-size:11.5px; font-weight:700; display:flex; align-items:center; justify-content:center; gap:5px;">
                  <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                  <span>Mulai Mesin 1</span>
                </button>
                <button class="btn" id="btn-stop-primary" onclick="hentikanMesin('primary')" style="padding:7px 10px; font-size:11.5px; font-weight:700; color:var(--err); border:1px solid var(--border); background:var(--surface); display:flex; align-items:gap; gap:4px;" disabled>
                  <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/></svg>
                  <span>Stop</span>
                </button>
              </div>
            </div>

            <!-- KARTU MESIN 2: TAHQIQ HADIS KUNING (DENGAN PEMILIHAN MODEL 9ROUTER) -->
            <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px; display:flex; flex-direction:column; justify-content:space-between;">
              <div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <div style="display:flex; align-items:center; gap:6px;">
                    <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--gold);"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
                    <span style="font-size:13px; font-weight:800; color:var(--ink);">Mesin 2: Hadis Kuning (Tahqiq)</span>
                  </div>
                  <span id="badge-engine-resolver" class="badge-status" style="font-size:11px; padding:2px 8px; background:var(--gold-light); color:var(--gold); border:1px solid #fde68a;">
                    <span class="status-dot" style="background:#eab308;"></span> Siap
                  </span>
                </div>
                <div style="margin-bottom:8px;">
                  <label style="font-size:11px; font-weight:600; color:var(--mute); margin-bottom:3px; display:block;">Pilihan Model AI:</label>
                  <select id="resolver-model-select" onchange="simpanPilihanModelResolver()" style="width:100%; font-size:12px; font-weight:600; padding:6px 8px; border-radius:6px; border:1px solid var(--border);">
                    <option value="XKiro/qwen/qwen3.8-max:free" selected>Qwen 3.8 Max (XKiro Free · Direkomendasikan)</option>
                    <option value="qd/qfmodel">Qwen 3.8 Flash (Qoder Free)</option>
                    <option value="Th/qwen3.8-flash:free">Qwen 3.8 Flash (Th Free)</option>
                    <option value="cbai/deepseek-v4.1-flash">DeepSeek V4.1 Flash (Ultra Cepat)</option>
                    <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6 (Pakar Syarah Klasik)</option>
                    <option value="ag/gemini-3.8-flash-high">Gemini 3.8 Flash High (Deep Reasoning)</option>
                  </select>
                </div>
                <div style="margin-bottom:10px;">
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <label style="font-size:11px; font-weight:600; color:var(--mute); margin:0;">Worker Paralel:</label>
                    <span style="font-size:10.5px; color:var(--mute);" id="label-worker-resolver-info">1 (Free) / 3-5 (DeepSeek)</span>
                  </div>
                  <div class="quick-pill-group" id="pill-worker-resolver-group">
                    <button type="button" class="quick-pill active" data-val="1" onclick="pilihPresetWorkerResolver(1, this)">1 Worker</button>
                    <button type="button" class="quick-pill" data-val="3" onclick="pilihPresetWorkerResolver(3, this)">3 Worker</button>
                    <button type="button" class="quick-pill" data-val="5" onclick="pilihPresetWorkerResolver(5, this)">5 Worker</button>
                  </div>
                  <select id="batch-audit-resolver-concurrency" style="display:none;"><option value="1" selected>1</option><option value="3">3</option><option value="5">5</option></select>
                </div>
                <div style="margin-bottom:10px;">
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <label style="font-size:11px; font-weight:600; color:var(--mute); margin:0;">Target Hadis Kuning:</label>
                    <span style="font-size:10.5px; color:var(--mute);" id="label-target-resolver-info">1.000 Hadis</span>
                  </div>
                  <div class="quick-pill-group" id="pill-limit-resolver-group">
                    <button type="button" class="quick-pill" data-val="50" onclick="pilihPresetLimitResolver(50, this)">50</button>
                    <button type="button" class="quick-pill" data-val="250" onclick="pilihPresetLimitResolver(250, this)">250</button>
                    <button type="button" class="quick-pill" data-val="500" onclick="pilihPresetLimitResolver(500, this)">500</button>
                    <button type="button" class="quick-pill active" data-val="1000" onclick="pilihPresetLimitResolver(1000, this)">1.000</button>
                    <button type="button" class="quick-pill" data-val="5000" onclick="pilihPresetLimitResolver(5000, this)">5.000</button>
                    <button type="button" class="quick-pill" data-val="38932" onclick="pilihPresetLimitResolver(38932, this)">Semua Sisa</button>
                  </div>
                  <select id="batch-audit-resolver-limit" style="display:none;"><option value="50">50</option><option value="250">250</option><option value="500">500</option><option value="1000" selected>1000</option><option value="5000">5000</option><option value="38932">38932</option></select>
                </div>
              </div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-primary" id="btn-start-resolver" onclick="mulaiTahqiqHadisKuning()" style="flex:1; padding:7px 10px; font-size:11.5px; font-weight:700; background:var(--gold); border-color:var(--gold); color:#fff; display:flex; align-items:center; justify-content:center; gap:5px;">
                  <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                  <span>Mulai Mesin 2</span>
                </button>
                <button class="btn" id="btn-stop-resolver" onclick="hentikanMesin('resolver')" style="padding:7px 10px; font-size:11.5px; font-weight:700; color:var(--err); border:1px solid var(--border); background:var(--surface); display:flex; align-items:center; gap:4px;" disabled>
                  <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/></svg>
                  <span>Stop</span>
                </button>
              </div>
            </div>
          </div>

          <!-- ACTION BAR MASTER: SIMULTAN & RETRY GAGAL INDEPENDEN -->
          <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:10px 14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div style="display:flex; align-items:center; gap:8px;">
              <span style="font-size:12px; font-weight:700; color:var(--ink);">Aksi Cepat:</span>
              <button class="btn" id="btn-turbo-both" onclick="jalankanKeduaMesinSimultan()" style="padding:6px 12px; font-size:11.5px; font-weight:700; background:#059669; color:#fff; border:none; border-radius:6px; display:inline-flex; align-items:center; gap:5px; cursor:pointer;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                <span>Start 2 Mesin Sekaligus</span>
              </button>
              <button class="btn" id="btn-retry-failed-audit" onclick="mulaiAuditUlangHadisGagal()" style="padding:6px 12px; font-size:11.5px; font-weight:700; background:#ef4444; color:#fff; border:none; border-radius:6px; display:inline-flex; align-items:center; gap:5px; cursor:pointer;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21.5 2v6h-6M2.5 22v-6h6M2 11.5a10 10 0 0 1 18.8-4.3M22 12.5a10 10 0 0 1-18.8 4.2"/></svg>
                <span>Retry Gagal (<span id="count-retry-badge">0</span>)</span>
              </button>
            </div>
            <div>
              <button class="btn" id="btn-stop-all" onclick="hentikanMesin('all')" style="padding:6px 12px; font-size:11.5px; font-weight:700; background:var(--surface); color:var(--mute); border:1px solid var(--border); border-radius:6px; display:inline-flex; align-items:center; gap:4px;" disabled>
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/></svg>
                <span>Stop Semua</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Header Kontrol Terminal Pintar & Toggle Collapse -->
        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; margin-bottom:6px;">
          <span style="font-size:11.5px; font-weight:700; color:var(--mute); text-transform:uppercase; letter-spacing:0.04em;">Konsol Stream Realtime</span>
          <button type="button" id="btn-toggle-consoles" class="btn btn-sm" onclick="toggleConsolesVisibility()" style="font-size:11px; padding:3px 10px; background:var(--surface); border:1px solid var(--border); color:var(--ink);">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polyline points="6 9 12 15 18 9"/></svg>
            <span id="label-toggle-consoles">Ciutkan Konsol</span>
          </button>
        </div>

        <!-- Terminal Konsol Berdampingan (Side-by-Side Dual Live Console Kompak) -->
        <div id="dual-consoles-wrapper" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(360px, 1fr)); gap:12px; transition:all 0.25s ease;">
          
          <!-- KONSOL MESIN 1 (KORPUS UTAMA) -->
          <div style="background:#090d16; border-radius:8px; padding:10px 12px; border:1px solid #1e293b; box-shadow:inset 0 2px 6px rgba(0,0,0,0.5); display:flex; flex-direction:column; overflow:hidden;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid #1e293b; flex-wrap:wrap; gap:6px;">
              <div style="display:flex; align-items:center; gap:6px;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:#38bdf8;"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
                <span style="font-size:11.5px; font-weight:800; color:#f1f5f9;">Konsol Mesin 1: Korpus</span>
                <span id="badge-stream-status-primary" style="display:inline-flex; align-items:center; gap:3px; font-size:10px; padding:1px 5px; border-radius:4px; background:#1e293b; color:#94a3b8;">
                  <span class="status-dot" style="background:#64748b; width:5px; height:5px;"></span> Siap
                </span>
              </div>
              <div style="display:flex; align-items:center; gap:5px;">
                <label style="font-size:10px; color:#94a3b8; display:inline-flex; align-items:center; gap:3px; cursor:pointer; margin:0;">
                  <input type="checkbox" id="autoscroll-log-primary" checked style="width:11px; height:11px;"> Auto-Scroll
                </label>
                <button type="button" class="btn btn-sm" onclick="salinLogMesin('primary')" title="Salin Log Mesin 1" style="background:#1e293b; color:#cbd5e1; border:1px solid #334155; font-size:10px; padding:2px 6px; border-radius:4px; cursor:pointer;">
                  Copy
                </button>
                <button type="button" class="btn btn-sm" onclick="bersihkanLogMesin('primary')" title="Bersihkan Tampilan Log" style="background:#1e293b; color:#94a3b8; border:1px solid #334155; font-size:10px; padding:2px 6px; border-radius:4px; cursor:pointer;">
                  Clear
                </button>
              </div>
            </div>
            <pre id="batch-audit-log-box-primary" style="background:transparent; color:#e2e8f0; font-family:'JetBrains Mono', Consolas, Monaco, monospace; font-size:11px; line-height:1.45; white-space:pre-wrap; word-break:break-all; height:160px; max-height:160px; min-height:160px; overflow-y:auto; margin:0; padding:0; border:none; box-sizing:border-box;">(Menunggu aktivitas Mesin 1...)</pre>
          </div>

          <!-- KONSOL MESIN 2 (HADIS KUNING - TAHQIQ) -->
          <div style="background:#090d16; border-radius:8px; padding:10px 12px; border:1px solid #1e293b; box-shadow:inset 0 2px 6px rgba(0,0,0,0.5); display:flex; flex-direction:column; overflow:hidden;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid #1e293b; flex-wrap:wrap; gap:6px;">
              <div style="display:flex; align-items:center; gap:6px;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:#fbbf24;"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
                <span style="font-size:11.5px; font-weight:800; color:#f1f5f9;">Konsol Mesin 2: Hadis Kuning</span>
                <span id="badge-stream-status-resolver" style="display:inline-flex; align-items:center; gap:3px; font-size:10px; padding:1px 5px; border-radius:4px; background:#1e293b; color:#94a3b8;">
                  <span class="status-dot" style="background:#64748b; width:5px; height:5px;"></span> Siap
                </span>
              </div>
              <div style="display:flex; align-items:center; gap:5px;">
                <label style="font-size:10px; color:#94a3b8; display:inline-flex; align-items:center; gap:3px; cursor:pointer; margin:0;">
                  <input type="checkbox" id="autoscroll-log-resolver" checked style="width:11px; height:11px;"> Auto-Scroll
                </label>
                <button type="button" class="btn btn-sm" onclick="salinLogMesin('resolver')" title="Salin Log Mesin 2" style="background:#1e293b; color:#cbd5e1; border:1px solid #334155; font-size:10px; padding:2px 6px; border-radius:4px; cursor:pointer;">
                  Copy
                </button>
                <button type="button" class="btn btn-sm" onclick="bersihkanLogMesin('resolver')" title="Bersihkan Tampilan Log" style="background:#1e293b; color:#94a3b8; border:1px solid #334155; font-size:10px; padding:2px 6px; border-radius:4px; cursor:pointer;">
                  Clear
                </button>
              </div>
            </div>
            <pre id="batch-audit-log-box-resolver" style="background:transparent; color:#e2e8f0; font-family:'JetBrains Mono', Consolas, Monaco, monospace; font-size:11px; line-height:1.45; white-space:pre-wrap; word-break:break-all; height:160px; max-height:160px; min-height:160px; overflow-y:auto; margin:0; padding:0; border:none; box-sizing:border-box;">(Menunggu aktivitas Mesin 2...)</pre>
          </div>

        </div>
      </div>
    </div>

    <!-- SUB-TAB 2: SINGLE DEEP AUDIT (OPSI SEKUNDER) -->
    <div id="subpanel-audit-single" style="display:none;">
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:16px;">
          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap; flex:1;">
            <label style="font-weight:700; font-size:13px; margin:0;">Nomor Hadis ID:</label>
            <input type="number" id="input-audit-id" value="1" min="1" max="38932" style="width:110px; font-weight:700; font-size:14px; text-align:center;">
            <button class="btn btn-primary" onclick="jalankanSingleAudit()" id="btn-run-audit">
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="m9 12 2 2 4-4"/><circle cx="12" cy="12" r="10"/></svg>
              <span>Mulai Audit Kritis 5-Pilar</span>
            </button>
            <button class="btn btn-sm" onclick="navigasiHadisAudit(-1)" title="Hadis Sebelumnya">‹ ID Sebelumnya</button>
            <button class="btn btn-sm" onclick="navigasiHadisAudit(1)" title="Hadis Berikutnya">ID Berikutnya ›</button>
            <button class="btn btn-sm" onclick="ambilHadisAcakAudit()" title="Ambil ID Acak">🎲 Acak</button>
          </div>
          <div id="audit-loading-indicator" style="display:none; align-items:center; gap:8px; font-size:12.5px; color:#0369a1; font-weight:700;">
            <div class="spinner-mini"></div>
            <span>Al-Muhaqqiq sedang menganalisis 5 pilar hadis...</span>
          </div>
        </div>

        <!-- Box Kosong Awal -->
        <div id="audit-placeholder" style="text-align:center; padding:48px 20px; background:#f8fafc; border-radius:10px; border:2px dashed #cbd5e1;">
          <div style="font-size:36px; margin-bottom:8px;">🛡️</div>
          <h3 style="font-size:16px; font-weight:700; color:var(--ink); margin-bottom:4px;">Pilih Hadis &amp; Jalankan Audit Kritis</h3>
          <p style="font-size:12.5px; color:#64748b; max-width:550px; margin:0 auto;">
            Masukkan nomor ID hadis di atas (mis. 1 sampai 38.932) lalu klik <strong>"Mulai Audit Kritis 5-Pilar"</strong>. AI 9Router akan membedah matan Arab, transliterasi, sanad, derajat hukum, dan kandungan faedah secara komprehensif.
          </p>
        </div>

        <!-- Box Hasil Audit Kritis -->
        <div id="audit-result-container" style="display:none;">
          <!-- Top Row: Skor & Verdict -->
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; background:#f8fafc; border:1px solid var(--border); border-radius:10px; padding:16px 20px; margin-bottom:18px;">
            <div style="display:flex; align-items:center; gap:16px;">
              <div id="audit-score-badge" class="audit-score-badge-lg score-pass">
                <span id="audit-score-number" style="line-height:1;">88</span>
                <span style="font-size:11px; font-weight:700; text-transform:uppercase; margin-top:2px;">/ 100</span>
              </div>
              <div>
                <div style="display:flex; align-items:center; gap:8px;">
                  <span id="audit-verdict-badge" style="font-size:12px; font-weight:800; padding:4px 10px; border-radius:6px; letter-spacing:0.04em;">LULUS_SEMPURNA</span>
                  <span id="audit-elapsed-badge" style="font-size:11.5px; color:#64748b; font-weight:600;">Waktu: 12.4s</span>
                </div>
                <h3 id="audit-hadis-title" style="font-size:16px; font-weight:800; color:var(--ink); margin:6px 0 2px 0;">Hadis #1 — Shahih Bukhari</h3>
                <p id="audit-model-used" style="font-size:11.5px; color:#0369a1; font-weight:600; margin:0;">Model: ag/gemini-3.8-flash-high</p>
              </div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn btn-primary" id="btn-apply-remediation" onclick="terapkanRemediasiAktif()" style="background:#059669; border-color:#059669; color:#fff; font-weight:700; padding:9px 16px;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>
                <span>Terapkan Perbaikan ke DB</span>
              </button>
            </div>
          </div>

          <!-- 5 Pillars Radar / Metric Grid -->
          <div style="margin-bottom:18px;">
            <div style="font-size:12px; font-weight:800; text-transform:uppercase; letter-spacing:0.04em; color:var(--ink-secondary); margin-bottom:8px;">
              Penilaian Kritis 5 Pilar Ulumul Hadits:
            </div>
            <div class="pillar-grid">
              <div class="pillar-card">
                <div class="pillar-card-title">
                  <span>1. Matan Arab</span>
                  <span id="score-pilar-matan" style="font-weight:800;">90%</span>
                </div>
                <div class="pillar-bar-bg"><div class="pillar-bar-fill" id="bar-pilar-matan" style="width:90%; background:#10b981;"></div></div>
              </div>
              <div class="pillar-card">
                <div class="pillar-card-title">
                  <span>2. Terjemahan</span>
                  <span id="score-pilar-terjemah" style="font-weight:800;">85%</span>
                </div>
                <div class="pillar-bar-bg"><div class="pillar-bar-fill" id="bar-pilar-terjemah" style="width:85%; background:#3b82f6;"></div></div>
              </div>
              <div class="pillar-card">
                <div class="pillar-card-title">
                  <span>3. Sanad &amp; Rijal</span>
                  <span id="score-pilar-sanad" style="font-weight:800;">80%</span>
                </div>
                <div class="pillar-bar-bg"><div class="pillar-bar-fill" id="bar-pilar-sanad" style="width:80%; background:#8b5cf6;"></div></div>
              </div>
              <div class="pillar-card">
                <div class="pillar-card-title">
                  <span>4. Derajat Hukum</span>
                  <span id="score-pilar-derajat" style="font-weight:800;">100%</span>
                </div>
                <div class="pillar-bar-bg"><div class="pillar-bar-fill" id="bar-pilar-derajat" style="width:100%; background:#059669;"></div></div>
              </div>
              <div class="pillar-card">
                <div class="pillar-card-title">
                  <span>5. Fawā'id Syariat</span>
                  <span id="score-pilar-fawaid" style="font-weight:800;">70%</span>
                </div>
                <div class="pillar-bar-bg"><div class="pillar-bar-fill" id="bar-pilar-fawaid" style="width:70%; background:#f59e0b;"></div></div>
              </div>
            </div>
          </div>

          <!-- Ringkasan Tahqiq -->
          <div style="background:#eff6ff; border:1px solid #bfdbfe; border-radius:8px; padding:14px 16px; margin-bottom:18px;">
            <div style="font-size:12px; font-weight:800; color:#1e40af; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:4px; display:flex; align-items:center; gap:6px;">
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
              <span>Ringkasan Tahqiq Al-Muhaqqiq:</span>
            </div>
            <p id="audit-summary-text" style="font-size:13px; color:#1e3a8a; line-height:1.6; margin:0;"></p>
          </div>

          <!-- Daftar Temuan Kritis (Findings) -->
          <div style="margin-bottom:20px;">
            <div style="font-size:12px; font-weight:800; text-transform:uppercase; letter-spacing:0.04em; color:var(--ink-secondary); margin-bottom:8px;">
              Daftar Catatan &amp; Temuan Kritis (<span id="audit-findings-count">0</span>):
            </div>
            <div id="audit-findings-list"></div>
          </div>

          <!-- Komparasi Side-by-Side: Data Lama vs Usulan Perbaikan -->
          <div style="margin-top:24px;">
            <div style="font-size:13px; font-weight:800; text-transform:uppercase; letter-spacing:0.04em; color:var(--ink); margin-bottom:6px;">
              ⚖️ Komparasi Teks Hadis (Sebelum vs Sesudah Audit)
            </div>
            <div class="side-by-side">
              <!-- Kolom Kiri: Data Saat Ini -->
              <div class="comparison-pane">
                <div class="pane-header">
                  <span style="color:#64748b;">Data Tersimpan Saat Ini (Sebelum Audit)</span>
                  <span class="badge-status" id="pane-old-status">terjemah_ai</span>
                </div>
                <div style="margin-bottom:12px;">
                  <label>Matan Arab:</label>
                  <div class="arabic-box" id="pane-old-matan"></div>
                </div>
                <div style="margin-bottom:12px;">
                  <label>Terjemahan Indonesia:</label>
                  <div style="font-size:13px; color:#334155; line-height:1.6; background:#f8fafc; padding:10px 12px; border-radius:6px; border:1px solid #e2e8f0;" id="pane-old-terjemah"></div>
                </div>
                <div>
                  <label>Fawā'id Syariat:</label>
                  <div style="font-size:12.5px; color:#475569; line-height:1.5; background:#f8fafc; padding:10px 12px; border-radius:6px; border:1px solid #e2e8f0; white-space:pre-wrap;" id="pane-old-fawaid"></div>
                </div>
              </div>

              <!-- Kolom Kanan: Usulan Perbaikan -->
              <div class="comparison-pane proposed">
                <div class="pane-header">
                  <span style="color:#0369a1;">Usulan Perbaikan Al-Muhaqqiq (Hasil Audit)</span>
                  <span class="badge-status" style="background:#dbeafe; color:#1e40af; border-color:#93c5fd;" id="pane-new-status">verified_audit</span>
                </div>
                <div style="margin-bottom:12px;">
                  <label style="color:#0369a1;">Matan Arab yang Disempurnakan:</label>
                  <div class="arabic-box" id="pane-new-matan" style="border-color:#93c5fd; background:#ffffff;"></div>
                </div>
                <div style="margin-bottom:12px;">
                  <label style="color:#0369a1;">Terjemahan Berstandar ALA-LC &amp; Bebas AI-Slop:</label>
                  <div style="font-size:13px; color:var(--ink); line-height:1.6; background:#ffffff; padding:10px 12px; border-radius:6px; border:1px solid #93c5fd;" id="pane-new-terjemah"></div>
                </div>
                <div>
                  <label style="color:#0369a1;">Fawā'id Tematik Terstruktur:</label>
                  <div style="font-size:12.5px; color:var(--ink); line-height:1.6; background:#ffffff; padding:10px 12px; border-radius:6px; border:1px solid #93c5fd; white-space:pre-wrap;" id="pane-new-fawaid"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- SUB-TAB 3: ANTREAN KORPUS & PENJELAJAH -->
    <div id="subpanel-audit-queue" style="display:none;">
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:16px;">
          <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center; flex:1;">
            <select id="queue-filter-status" onchange="muatAntreanAudit(1)" style="font-size:13px; padding:7px 10px;">
              <option value="terjemah_ai">Hasil Riset Belum Diaudit (terjemah_ai)</option>
              <option value="verified_audit">Sudah Lulus Audit (verified_audit)</option>
              <option value="all_ready">Semua Hadis Hasil Riset</option>
            </select>
            <input type="text" id="queue-search" placeholder="Cari ID, sumber, atau perawi..." style="min-width:220px;" onkeydown="if(event.key==='Enter') muatAntreanAudit(1)">
            <button class="btn btn-primary btn-sm" onclick="muatAntreanAudit(1)">Cari</button>
          </div>
          <div id="queue-page-info" style="font-size:12.5px; color:#64748b; font-weight:600;">Halaman 1</div>
        </div>

        <div id="queue-table-container">
          <div style="text-align:center; padding:30px; color:#64748b;">Memuat antrean hadis...</div>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:16px;">
          <button class="btn btn-sm" id="btn-queue-prev" onclick="gantiHalamanQueue(-1)">‹ Sebelumnya</button>
          <span id="queue-pagination-text" style="font-size:12px; color:#64748b; font-weight:600;">1 / 1</span>
          <button class="btn btn-sm" id="btn-queue-next" onclick="gantiHalamanQueue(1)">Berikutnya ›</button>
        </div>
      </div>
    </div>
  </div>

  <!-- ========================================================
       1. PANEL AI RESEARCH SUITE
       ======================================================== -->
  <div id="panel-ai" style="display:none;">
    <!-- Banner Standar Sunni Thurath & CAMeL Lab ALA-LC -->
    <div class="card" style="background: linear-gradient(135deg, #064e3b 0%, #0f172a 100%); color:#ffffff; border:none; padding:18px 22px; margin-bottom:18px; box-shadow: 0 10px 25px -5px rgba(6, 78, 59, 0.25);">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
        <div style="flex:1; min-width:280px;">
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px; flex-wrap:wrap;">
            <span style="background:#10b981; color:#064e3b; font-size:11px; font-weight:800; padding:3px 9px; border-radius:6px; letter-spacing:0.04em;">STANDAR SUNNI THURATH &amp; ALA-LC</span>
            <span style="background:rgba(255,255,255,0.14); color:#f1f5f9; font-size:11px; font-weight:600; padding:3px 9px; border-radius:6px;">CAMeL Lab Precision</span>
            <span style="background:rgba(255,255,255,0.14); color:#fef08a; font-size:11px; font-weight:600; padding:3px 9px; border-radius:6px;">RAG Sanad SQLite Live</span>
          </div>
          <h2 style="font-size:17.5px; font-weight:800; color:#ffffff; margin:0 0 6px 0; letter-spacing:-0.02em;">Mesin Riset Hadis Berbasis Rujukan Mu'tabar Ahlus Sunnah</h2>
          <p style="font-size:12.5px; color:#cbd5e1; line-height:1.6; margin:0;">
            Seluruh pekerja AI beroperasi di bawah filter akademik ketat: wajib merujuk kitab thurath Ahlus Sunnah (<em>Fatḥul-Bārī, Syarḥ Ṣaḥīḥ Muslim, ‘Awnul-Ma‘būd, Tuḥfatul-Aḥwadhī, Subulus-Salām, Naylul-Awṭār, Tahdhīb al-Kamāl, Taqrīb</em>). Dilarang keras mengutip riwayat Syi'ah &amp; aliran menyimpang. Transliterasi baku ALA-LC (CAMeL Lab) dengan penulisan gelar &amp; doa kehormatan utuh tanpa singkatan (<em>raḍiyallāhu ‘anhu</em>, <em>ṣallallāhu ‘alayhi wa sallam</em>, <em>raḥimahullāh</em>).
          </p>
        </div>
        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <div style="background:rgba(255,255,255,0.08); padding:10px 14px; border-radius:10px; border:1px solid rgba(255,255,255,0.12); font-size:12px;">
            <div style="color:#a7f3d0; font-weight:700; font-size:12px; display:flex; align-items:center; gap:5px;"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg><span>Rujukan Mu'tabar:</span></div>
            <div style="color:#e2e8f0; font-size:11px; margin-top:2px;">Kutubut Tis'ah &amp; Syarah Klasik</div>
          </div>
          <div style="background:rgba(255,255,255,0.08); padding:10px 14px; border-radius:10px; border:1px solid rgba(255,255,255,0.12); font-size:12px;">
            <div style="color:#fde68a; font-weight:700; font-size:12px; display:flex; align-items:center; gap:5px;"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg><span>Filter Sempalan:</span></div>
            <div style="color:#e2e8f0; font-size:11px; margin-top:2px;">Bebas Riwayat Syi'ah &amp; Bid'ah</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Card 1: Divisi Pekerja AI -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title" style="display:flex; align-items:center; gap:8px;">
            <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--emerald);"><rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>
            <span>Divisi Karyawan AI Peneliti Saung Hadis</span>
          </div>
          <div class="card-subtitle">
            Pilih model 9Router untuk setiap pekerja spesialis. Bebas pilih model gratis atau performa tinggi.
          </div>
        </div>
        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <span id="ai-models-count-badge" class="badge-status">
            <span class="status-dot"></span> Memuat model...
          </span>
          <button class="btn btn-sm btn-samakan" onclick="terapkanModelPilihanKeSemua()" title="Samakan model seluruh pekerja dengan Pekerja 1 (Al-Mutarjim)">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>
            <span>Samakan ke Pekerja 1</span>
          </button>
          <button class="btn btn-sm" onclick="tesSemuaPekerja()" style="background:#0f172a; color:#fff; border-color:var(--ink); font-weight:600;" title="Uji koneksi seluruh 6 pekerja sekaligus ke 9Router">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M10 2v7.31L4.69 18.5a2 2 0 0 0 1.73 3h15.16a2 2 0 0 0 1.73-3L18 9.31V2"/><line x1="8.5" x2="15.5" y1="2" y2="2"/><line x1="7" x2="17" y1="14" y2="14"/></svg>
            <span>Uji Semua Pekerja</span>
          </button>
          <button class="btn btn-sm" onclick="lakukanSync9router(true)" title="Cek perubahan model di 9Router secara live">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>
            <span>Sync 9Router</span>
          </button>
          <button class="btn btn-primary btn-sm" onclick="simpanSemuaPekerja()" title="Simpan konfigurasi penugasan model 6 pekerja">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>
            <span>Simpan Tim</span>
          </button>
        </div>
      </div>

      <div class="workers-grid" id="workers-container" style="margin-top:14px;">
        <div style="grid-column: 1/-1; text-align:center; padding:30px; color:var(--mute);">
          ⏳ Memuat daftar pekerja AI &amp; model 9router...
        </div>
      </div>
    </div>

    <!-- Card 2: Konsol Riset Hadis -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title" style="display:flex; align-items:center; gap:8px;"><svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--emerald);"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg><span>Konsol Riset &amp; Investigasi Hadis</span></div>
          <div class="card-subtitle">Jalankan kolaborasi multi-agent untuk transliterasi syar'i, takhrij, sanad, rijal, dan syarah.</div>
        </div>
        <span id="research-progress-badge" class="tag">Siap Meneliti</span>
      </div>

      <div class="console-grid">
        <!-- Sisi Kiri: Input Hadis & Pilihan Tim -->
        <div>
          <!-- Alert Banner Kuota Habis (Auto-Pause) -->
          <div id="quota-warning-banner" style="display:none; margin-bottom:14px; padding:14px 16px; border-radius:10px; background:#fef2f2; border:2px solid #ef4444; box-shadow:0 4px 14px rgba(239,68,68,0.18);">
            <div style="display:flex; align-items:flex-start; gap:12px;">
              <span style="display:flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:8px; background:#fee2e2; color:#dc2626; flex-shrink:0;">
                <svg class="svg-icon" style="width:20px; height:20px;" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
              </span>
              <div style="flex:1;">
                <div style="font-weight:700; font-size:13.5px; color:#991b1b; display:flex; justify-content:space-between; align-items:center; margin-bottom:3px;">
                  <span>⚠️ Riset Otomatis Dijeda: Kuota Token Model Habis</span>
                  <span style="font-size:11px; background:#fee2e2; padding:2px 7px; border-radius:12px; color:#b91c1c; font-weight:700;">HTTP 429 / 402</span>
                </div>
                <div id="quota-warning-desc" style="font-size:12px; color:#7f1d1d; line-height:1.5;">
                  Salah satu model pekerja terkena batas kuota/rate limit. Autopilot otomatis dijeda agar tidak membuang kuota hadis.
                </div>
                <div style="margin-top:10px; display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
                  <button type="button" onclick="lanjutkanSetelahGantiModel()" class="btn btn-sm btn-primary" style="background:#059669; border-color:#059669; font-size:12px; padding:5px 14px; font-weight:700;">
                    ▶ Lanjutkan Riset Otomatis
                  </button>
                  <button type="button" onclick="tutupQuotaWarning()" class="btn btn-sm" style="background:#ffffff; border:1px solid #fca5a5; color:#991b1b; font-size:12px; padding:5px 12px;">
                    Tutup Peringatan
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Panel Navigasi & Auto-Pilot Riset -->
          <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px; margin-bottom:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
              <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                <label style="margin:0; font-size:12px; font-weight:700; color:var(--ink);">NAVIGASI HADIS:</label>
                <button class="btn btn-sm" onclick="navHadis(-1)" title="Hadis Sebelumnya">‹ Prev</button>
                <input type="number" id="ai-hid" value="1" min="1" max="38932" style="width:80px; padding:4px 6px; font-size:13px; text-align:center; font-weight:600;" onchange="ambilHadis()">
                <button class="btn btn-sm" onclick="navHadis(1)" title="Hadis Berikutnya">Next ›</button>
                <button class="btn btn-sm" onclick="ambilHadis()" title="Muat Ulang Teks"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg> Muat</button>
                <button class="btn btn-sm btn-gold" onclick="lompatKeTargetBelumLengkap()" title="Lompat ke hadis yang belum lengkap"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg> Hadis Belum Lengkap</button>
                <button class="btn btn-sm" onclick="bukaModalGaleriAI(1)" style="border-color:var(--gold); color:var(--gold); font-weight:700; display:inline-flex; align-items:center; gap:5px;" title="Buka Galeri & Tinjauan Hasil Riset AI"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg> Galeri Riset AI (<span id="btn-count-ai-completed">0</span>)</button>
              </div>
              <span id="hadis-status-badge" class="badge-status" style="font-size:11.5px;">Memeriksa...</span>
            </div>

            <!-- Kontrol Auto-Pilot -->
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding-top:10px; border-top:1px dashed var(--border);">
              <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
                <label class="div-label" style="font-weight:600; font-size:12px;">
                  <input type="checkbox" id="chk-auto-skip" checked> Smart Skip (Lewati hadis yang sudah lengkap)
                </label>
                <label class="div-label" style="font-size:12px;">
                  <input type="checkbox" id="chk-auto-save" checked> Otomatis simpan riset ke DB
                </label>
                <label class="div-label" style="font-size:12px; color:var(--gold); font-weight:600;" title="Bila dicentang, hadis yang faedahnya masih template bawaan lama akan ikut dikaji & disempurnakan oleh Tim AI">
                  <input type="checkbox" id="chk-upgrade-generic"> Sempurnakan faedah template <span id="lbl-template-count-nav" style="font-weight:700;">(memuat...)</span>
                </label>
                <label class="div-label" style="font-size:12px; font-weight:700; color:var(--primary); display:flex; align-items:center; gap:4px;">
                  Pekerja Serentak:
                  <select id="sel-concurrency" style="padding:2px 8px; font-size:12px; border-radius:6px; border:1px solid var(--border); font-weight:700; background:var(--card-bg); color:var(--ink);">
                    <option value="1">1 Hadis (Normal)</option>
                    <option value="3" selected>3 Hadis Serentak (Cepat 3x)</option>
                    <option value="5">5 Hadis Serentak (Turbo 5x)</option>
                    <option value="8">8 Hadis Serentak (Super Turbo 8x)</option>
                  </select>
                </label>
              </div>
              <div>
                <button id="btn-autopilot" class="btn btn-sm btn-primary" onclick="toggleAutoPilot()" style="background:#059669; border-color:#059669; font-size:12.5px; padding:6px 14px;">
                  Mulai Riset Otomatis
                </button>
              </div>
            </div>
            <div id="autopilot-banner" style="font-size:11px; color:var(--mute); margin-top:8px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:4px;">
              <span id="autopilot-status-text">Siap. Klik "Mulai Riset Otomatis" untuk menjalankan seluruh tim tanpa perlu klik manual.</span>
              <span id="autopilot-counter" style="font-weight:600; color:var(--ink);"></span>
            </div>
            
            <!-- Multi-Worker Live Dashboard -->
            <div id="multi-worker-card" style="display:none; margin-top:10px; padding:12px; background:var(--card-bg, #f4f4f5); border-radius:8px; border:1px solid var(--border);">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-size:11.5px; font-weight:700; color:var(--ink);">AKTIVITAS PEKERJA PARALEL</span>
                <span id="multi-worker-rate" style="font-size:11.5px; color:var(--ok); font-weight:600;"></span>
              </div>
              <div id="multi-worker-slots" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:8px;"></div>
            </div>
          </div>

          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <label style="margin:0; font-weight:700;">MATAN ARAB HADIS (Teks Asli &amp; Harakat):</label>
            <div style="display:flex; gap:4px; align-items:center;">
              <button type="button" class="btn btn-sm" onclick="ubahFontMatan(-2)" title="Perkecil Font Arab" style="padding:2px 8px; font-weight:700;">A-</button>
              <button type="button" class="btn btn-sm" onclick="ubahFontMatan(2)" title="Perbesar Font Arab" style="padding:2px 8px; font-weight:700;">A+</button>
              <button type="button" class="btn btn-sm" onclick="salinMatanArab()" title="Salin Teks Arab" style="padding:2px 8px;">Salin Arab</button>
            </div>
          </div>
          <textarea id="ai-matan" class="arabic-box" placeholder="Teks Arab hadis...">حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ قَالَ حَدَّثَنَا سُفْيَانُ قَالَ حَدَّثَنَا يَحْيَى بْنُ سَعِيدٍ الْأَنْصَارِيُّ قَالَ أَخْبَرَنِي مُحَمَّدُ بْنُ إِبْرَاهِيمَ التَّيْمِيُّ أَنَّهُ سَمِعَ عَلْقَمَةَ بْنَ وَقَّاصٍ اللَّيْثِيَّ يَقُولُ سَمِعْتُ عُمَرَ بْنَ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ عَلَى الْمِنْبَرِقَالَ سَمِعْتُ رَسُولَ اللَّهِ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ يَقُولُ إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى دُنْيَا يُصِيبُهَا أَوْ إِلَى امْرَأَةٍ يَنْكِحُهَا فَهِجْرَتُهُ إِلَى مَا هَاجَرَ إِلَيْهِ</textarea>

          <label style="margin-top:14px;">PILIH DIVISI PEKERJA YANG DITUGASKAN:</label>
          <div class="div-grid">
            <label class="div-label">
              <input type="checkbox" id="chk-mutarjim" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#059669;" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>
              <span>Al-Mutarjim (Terjemah)</span>
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-mukharrij" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#4f46e5;" viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>
              <span>Al-Mukharrij (Takhrij)</span>
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-musnid" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#d97706;" viewBox="0 0 24 24"><line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>
              <span>Al-Musnid (Sanad)</span>
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-rijal" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#0284c7;" viewBox="0 0 24 24"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>
              <span>Al-Mu'addil (Rijal)</span>
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-syarih" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#0d9488;" viewBox="0 0 24 24"><path d="M19 17V5a2 2 0 0 0-2-2H4"/><path d="M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v2a1 1 0 0 0 1 1z"/><path d="M4 19a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4z"/></svg>
              <span>Asy-Syarih (Syarah)</span>
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-auditor" checked>
              <svg class="svg-icon svg-icon-sm" style="color:#e11d48;" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>
              <span>Al-Muhaqqiq (Footnote)</span>
            </label>
          </div>

          <button id="btn-proses-suite" class="btn btn-gold" onclick="jalankanRisetTim()" style="width:100%; padding:11px; font-size:13.5px; display:inline-flex; align-items:center; justify-content:center; gap:7px;">
            <svg class="svg-icon" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg><span>Jalankan Riset Multi-Agent</span>
          </button>
        </div>

        <!-- Sisi Kanan: Hasil Penelitian -->
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <label style="margin:0;">LAPORAN HASIL PENELITIAN:</label>
            <span id="research-latency" style="font-size:11.5px; color:var(--mute);"></span>
          </div>

          <!-- Result Tabs -->
          <div class="res-tab-bar" id="res-tab-bar">
            <button class="res-tab active" onclick="switchResultTab('all', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" x2="8" y1="13" y2="13"/><line x1="16" x2="8" y1="17" y2="17"/><polyline points="10 9 9 9 8 9"/></svg> Semua Laporan</button>
            <button class="res-tab" onclick="switchResultTab('mutarjim', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg> Terjemah</button>
            <button class="res-tab" onclick="switchResultTab('mukharrij', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg> Takhrij</button>
            <button class="res-tab" onclick="switchResultTab('musnid', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg> Sanad</button>
            <button class="res-tab" onclick="switchResultTab('rijal', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg> Rijal</button>
            <button class="res-tab" onclick="switchResultTab('syarih', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M19 17V5a2 2 0 0 0-2-2H4"/><path d="M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v2a1 1 0 0 0 1 1z"/><path d="M4 19a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4z"/></svg> Syarah</button>
            <button class="res-tab" onclick="switchResultTab('auditor', this)"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg> Footnote</button>
          </div>

          <!-- Result Box -->
          <div id="ai-research-result" class="report-viewer">
            <div style="color:var(--mute); text-align:center; padding:40px 10px;">
              Pilih hadis dan klik <b>"Jalankan Riset Multi-Agent"</b> untuk memulai kajian mendalam secara komprehensif.
            </div>
          </div>

          <div style="margin-top:12px; display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-primary" id="btn-simpan-suite" onclick="simpanHasilSuiteKeDB()" style="flex:1; display:inline-flex; align-items:center; justify-content:center; gap:6px;" disabled>
              <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg><span>Simpan Hasil ke Database (Draft Riset)</span>
            </button>
            <button class="btn" onclick="copyHasilSuite()" style="display:inline-flex; align-items:center; gap:5px;"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg> Salin Laporan</button>
          </div>
          <div id="ai-suite-msg" style="font-size:12px; color:var(--ok); margin-top:6px; font-weight:600;"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- ========================================================
       2. PANEL LIVE BATCH MONITOR
       ======================================================== -->
  <div id="panel-batch" style="display:none;">
    <!-- Metric Stat Cards -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:12px; margin-bottom:14px;">
      <div class="card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; font-weight:600;">Status Worker</div>
        <div style="font-size:16px; font-weight:700; margin-top:5px; display:flex; align-items:center; gap:8px;">
          <span id="batch-status-dot" style="display:inline-block; width:9px; height:9px; border-radius:50%; background:#9ca3af;"></span>
          <span id="batch-status-label">Memeriksa...</span>
        </div>
        <div id="batch-pid-text" style="font-size:11px; color:var(--mute); margin-top:3px;">PID: -</div>
      </div>

      <div class="card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; font-weight:600;">Posisi Checkpoint</div>
        <div id="batch-checkpoint-id" style="font-size:18px; font-weight:700; margin-top:5px; color:var(--gold);">Hadis #0</div>
        <div id="batch-checkpoint-time" style="font-size:11px; color:var(--mute); margin-top:3px;">Update: -</div>
      </div>

      <div class="card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; font-weight:600;">Total Terjemah AI</div>
        <div id="batch-total-processed" style="font-size:18px; font-weight:700; margin-top:5px; color:var(--ok);">0 / 38,932</div>
        <div id="batch-percent-text" style="font-size:11px; color:var(--mute); margin-top:3px;">0% selesai</div>
      </div>

      <div class="card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; font-weight:600;">Metrik Sukses / Gagal</div>
        <div style="font-size:15px; font-weight:600; margin-top:5px;">
          <span style="color:var(--ok);">✓ <span id="batch-ok-count">0</span></span> · 
          <span style="color:var(--err);">✗ <span id="batch-err-count">0</span></span>
        </div>
        <div id="batch-active-model" style="font-size:11px; color:var(--mute); margin-top:3px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">Model: -</div>
      </div>
    </div>

    <!-- Progress Bar -->
    <div style="background:#e2e8f0; border-radius:6px; height:8px; overflow:hidden; margin-bottom:16px;">
      <div id="batch-progress-bar" style="width:0%; height:100%; background:linear-gradient(90deg, #10b981, #059669); transition:width 0.4s ease;"></div>
    </div>

    <!-- Control Box -->
    <div class="card" style="padding:16px 20px; margin-bottom:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;">
        <div class="card-title" style="font-size:15px;">Kontrol Eksekusi Batch Translator</div>
        <span style="font-size:12px; color:var(--mute);">Transliterasi Baku Syariat (ā, ī, ū, ‘ayn, ḥ)</span>
      </div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:flex-end;">
        <div style="flex:2; min-width:240px;">
          <label>Model AI 9router:</label>
          <select id="batch-model-select" style="width:100%;">
<optgroup label="Provider: KIRA (39 model)">
<option value="Kira/kira-3.5-pro" >Kira/kira-3.5-pro</option>
<option value="Kira/kira-3.5-flash" >Kira/kira-3.5-flash</option>
<option value="Kira/kira-2.5-pro" >Kira/kira-2.5-pro</option>
<option value="Kira/kira-2.5-flash" >Kira/kira-2.5-flash</option>
<option value="Kira/kira-3.0-video" >Kira/kira-3.0-video</option>
<option value="Kira/kira-3.0-video-flash" >Kira/kira-3.0-video-flash</option>
<option value="Kira/kira-mini-1.0" >Kira/kira-mini-1.0</option>
<option value="Kira/mimo-v2.5-free" >Kira/mimo-v2.5-free [GRATIS]</option>
<option value="Kira/hy3-free" >Kira/hy3-free [GRATIS]</option>
<option value="Kira/qwen3.8-flash-free" selected>Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" >Kira/glm-5.3-free [GRATIS]</option>
<option value="Kira/glm-5.3-flash" >Kira/glm-5.3-flash</option>
<option value="Kira/mercury-2.5" >Kira/mercury-2.5</option>
<option value="Kira/mercury-2" >Kira/mercury-2</option>
<option value="Kira/deepseek-v4.1-flash" >Kira/deepseek-v4.1-flash</option>
<option value="Kira/deepseek-v4-flash" >Kira/deepseek-v4-flash</option>
<option value="Kira/deepseek-v4-pro" >Kira/deepseek-v4-pro</option>
<option value="Kira/deepseek-v4-flash-0731" >Kira/deepseek-v4-flash-0731</option>
<option value="Kira/deepseek-v4-flash-vision-exp" >Kira/deepseek-v4-flash-vision-exp</option>
<option value="Kira/kimi-k3" >Kira/kimi-k3</option>
<option value="Kira/ox-alpha" >Kira/ox-alpha</option>
<option value="Kira/glm-5.3" >Kira/glm-5.3</option>
<option value="Kira/glm-5.2" >Kira/glm-5.2</option>
<option value="Kira/minimax-m2.7" >Kira/minimax-m2.7</option>
<option value="Kira/minimax-m3" >Kira/minimax-m3</option>
<option value="Kira/grok-4.6" >Kira/grok-4.6</option>
<option value="Kira/grok-4.5" >Kira/grok-4.5</option>
<option value="Kira/dots-3-note-preview" >Kira/dots-3-note-preview</option>
<option value="Kira/qwen3.8-max" >Kira/qwen3.8-max</option>
<option value="Kira/qwen3.5-flash" >Kira/qwen3.5-flash</option>
<option value="Kira/qwen3.6-flash" >Kira/qwen3.6-flash</option>
<option value="Kira/qwen3.7-plus" >Kira/qwen3.7-plus</option>
<option value="Kira/qwen3.5-omni-plus" >Kira/qwen3.5-omni-plus</option>
<option value="Kira/qwen3.7-max" >Kira/qwen3.7-max</option>
<option value="Kira/mimo-v2.5-pro" >Kira/mimo-v2.5-pro</option>
<option value="Kira/hy4" >Kira/hy4</option>
<option value="Kira/ling-3.0-flash-sante" >Kira/ling-3.0-flash-sante</option>
<option value="Kira/glm-5.3-flash-free" >Kira/glm-5.3-flash-free [GRATIS]</option>
<option value="Kira/qwen3.8-27b-free" >Kira/qwen3.8-27b-free [GRATIS]</option>
</optgroup>
<optgroup label="Provider: BD (47 model)">
<option value="Bd/deepseek-ai/DeepSeek-V4.1-Flash" >Bd/deepseek-ai/DeepSeek-V4.1-Flash</option>
<option value="Bd/zai-org/GLM-5.3" >Bd/zai-org/GLM-5.3</option>
<option value="Bd/zai-org/GLM-5.3-Flash" >Bd/zai-org/GLM-5.3-Flash</option>
<option value="Bd/moonshotai/Kimi-K3" >Bd/moonshotai/Kimi-K3</option>
<option value="Bd/Qwen/Qwen3.8-27B" >Bd/Qwen/Qwen3.8-27B</option>
<option value="Bd/deepseek-ai/DeepSeek-V4-Flash" >Bd/deepseek-ai/DeepSeek-V4-Flash</option>
<option value="Bd/zai-org/GLM-5.2" >Bd/zai-org/GLM-5.2</option>
<option value="Bd/deepseek-ai/DeepSeek-V4-Pro" >Bd/deepseek-ai/DeepSeek-V4-Pro</option>
<option value="Bd/Qwen/Qwen3.8-2.4T-A95B" >Bd/Qwen/Qwen3.8-2.4T-A95B</option>
<option value="Bd/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16" >Bd/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16</option>
<option value="Bd/moonshotai/Kimi-K2.6" >Bd/moonshotai/Kimi-K2.6</option>
<option value="Bd/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B" >Bd/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B</option>
<option value="Bd/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B" >Bd/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B</option>
<option value="Bd/MiniMaxAI/MiniMax-M3" >Bd/MiniMaxAI/MiniMax-M3</option>
<option value="Bd/zai-org/GLM-5.1" >Bd/zai-org/GLM-5.1</option>
<option value="Bd/Qwen/Qwen3.5-397B-A17B" >Bd/Qwen/Qwen3.5-397B-A17B</option>
<option value="Bd/XiaomiMiMo/MiMo-V2.5-Pro" >Bd/XiaomiMiMo/MiMo-V2.5-Pro</option>
<option value="Bd/moonshotai/Kimi-K2.5" >Bd/moonshotai/Kimi-K2.5</option>
<option value="Bd/Qwen/Qwen3-235B-A22B" >Bd/Qwen/Qwen3-235B-A22B</option>
<option value="Bd/deepseek-ai/DeepSeek-V3.2" >Bd/deepseek-ai/DeepSeek-V3.2</option>
<option value="Bd/mistralai/Mistral-Small-4-119B-2603" >Bd/mistralai/Mistral-Small-4-119B-2603</option>
<option value="Bd/Qwen/Qwen3-VL-235B-A22B-Instruct" >Bd/Qwen/Qwen3-VL-235B-A22B-Instruct</option>
<option value="Bd/Qwen/Qwen3-VL-32B-Instruct" >Bd/Qwen/Qwen3-VL-32B-Instruct</option>
<option value="Bd/ByteDance-Seed/Seed-1.6" >Bd/ByteDance-Seed/Seed-1.6</option>
<option value="Bd/zai-org/GLM-5" >Bd/zai-org/GLM-5</option>
<option value="Bd/openai/gpt-oss-20b" >Bd/openai/gpt-oss-20b</option>
<option value="Bd/zai-org/GLM-4.7" >Bd/zai-org/GLM-4.7</option>
<option value="Bd/zai-org/GLM-4.6V" >Bd/zai-org/GLM-4.6V</option>
<option value="Bd/ByteDance-Seed/Seed-1.6-Flash" >Bd/ByteDance-Seed/Seed-1.6-Flash</option>
<option value="Bd/mistralai/Ministral-3-14B-Instruct-2512" >Bd/mistralai/Ministral-3-14B-Instruct-2512</option>
<option value="Bd/mistralai/Ministral-3-8B-Instruct-2512" >Bd/mistralai/Ministral-3-8B-Instruct-2512</option>
<option value="Bd/mistralai/Ministral-3-3B-Instruct-2512" >Bd/mistralai/Ministral-3-3B-Instruct-2512</option>
<option value="Bd/Qwen/Qwen3-Max" >Bd/Qwen/Qwen3-Max</option>
<option value="Bd/Qwen/Qwen3-Coder-Plus" >Bd/Qwen/Qwen3-Coder-Plus</option>
<option value="Bd/deepseek-ai/DeepSeek-R1-0528" >Bd/deepseek-ai/DeepSeek-R1-0528</option>
<option value="Bd/Qwen/Qwen3-Next-80B-A3B-Instruct" >Bd/Qwen/Qwen3-Next-80B-A3B-Instruct</option>
<option value="Bd/Qwen/Qwen3-30B-A3B-Instruct-2507" >Bd/Qwen/Qwen3-30B-A3B-Instruct-2507</option>
<option value="Bd/zai-org/GLM-4.5V" >Bd/zai-org/GLM-4.5V</option>
<option value="Bd/deepseek-ai/DeepSeek-V3-0324" >Bd/deepseek-ai/DeepSeek-V3-0324</option>
<option value="Bd/mistralai/Mistral-Large-3-675B-Instruct-2512" >Bd/mistralai/Mistral-Large-3-675B-Instruct-2512</option>
<option value="Bd/baidu/ERNIE-4.5-VL-424B-A47B" >Bd/baidu/ERNIE-4.5-VL-424B-A47B</option>
<option value="Bd/deepseek-ai/DeepSeek-V3.1" >Bd/deepseek-ai/DeepSeek-V3.1</option>
<option value="Bd/MiniMaxAI/MiniMax-M2.1" >Bd/MiniMaxAI/MiniMax-M2.1</option>
<option value="Bd/MiniMaxAI/MiniMax-M2" >Bd/MiniMaxAI/MiniMax-M2</option>
<option value="Bd/MiniMaxAI/MiniMax-M1" >Bd/MiniMaxAI/MiniMax-M1</option>
<option value="Bd/BAAI/bge-reranker-v2-m3" >Bd/BAAI/bge-reranker-v2-m3</option>
<option value="Bd/BAAI/bge-m3" >Bd/BAAI/bge-m3</option>
</optgroup>
<optgroup label="Provider: AG (20 model)">
<option value="ag/gemini-3.8-flash-high" >ag/gemini-3.8-flash-high</option>
<option value="ag/gemini-3.8-flash-medium" >ag/gemini-3.8-flash-medium</option>
<option value="ag/gemini-3.8-flash-low" >ag/gemini-3.8-flash-low</option>
<option value="ag/gemini-3.8-flash" >ag/gemini-3.8-flash</option>
<option value="ag/gemini-3.7-flash-high" >ag/gemini-3.7-flash-high</option>
<option value="ag/gemini-3.7-flash-medium" >ag/gemini-3.7-flash-medium</option>
<option value="ag/gemini-3.7-flash-low" >ag/gemini-3.7-flash-low</option>
<option value="ag/gemini-3.6-flash-high" >ag/gemini-3.6-flash-high</option>
<option value="ag/gemini-3.6-flash-medium" >ag/gemini-3.6-flash-medium</option>
<option value="ag/gemini-3.6-flash-low" >ag/gemini-3.6-flash-low</option>
<option value="ag/gemini-3.5-flash-high" >ag/gemini-3.5-flash-high</option>
<option value="ag/gemini-3-flash-agent" >ag/gemini-3-flash-agent</option>
<option value="ag/gemini-3.5-flash-low" >ag/gemini-3.5-flash-low</option>
<option value="ag/gemini-3.5-flash-extra-low" >ag/gemini-3.5-flash-extra-low</option>
<option value="ag/gemini-pro-agent" >ag/gemini-pro-agent</option>
<option value="ag/gemini-3.1-pro-low" >ag/gemini-3.1-pro-low</option>
<option value="ag/claude-sonnet-4-6" >ag/claude-sonnet-4-6</option>
<option value="ag/claude-opus-4-6-thinking" >ag/claude-opus-4-6-thinking</option>
<option value="ag/gpt-oss-120b-medium" >ag/gpt-oss-120b-medium</option>
<option value="ag/gemini-3-flash" >ag/gemini-3-flash</option>
</optgroup>
<optgroup label="Provider: TH (34 model)">
<option value="Th/th-orchestra" >Th/th-orchestra</option>
<option value="Th/claude-sonnet-4.6" >Th/claude-sonnet-4.6</option>
<option value="Th/claude-opus-5" >Th/claude-opus-5</option>
<option value="Th/claude-sonnet-5" >Th/claude-sonnet-5</option>
<option value="Th/grok-4.6" >Th/grok-4.6</option>
<option value="Th/kimi-k3" >Th/kimi-k3</option>
<option value="Th/glm-5.3" >Th/glm-5.3</option>
<option value="Th/kimi-k2.6" >Th/kimi-k2.6</option>
<option value="Th/mimo-v2.5-pro" >Th/mimo-v2.5-pro</option>
<option value="Th/mimo-v2.5" >Th/mimo-v2.5</option>
<option value="Th/gemini-3.8-flash" >Th/gemini-3.8-flash</option>
<option value="Th/deepseek-v4-flash" >Th/deepseek-v4-flash</option>
<option value="Th/claude-fable-5.1" >Th/claude-fable-5.1</option>
<option value="Th/qwen3.7-max" >Th/qwen3.7-max</option>
<option value="Th/deepseek-v4-pro" >Th/deepseek-v4-pro</option>
<option value="Th/claude-fable-5" >Th/claude-fable-5</option>
<option value="Th/claude-opus-4.8" >Th/claude-opus-4.8</option>
<option value="Th/gpt-5.5" >Th/gpt-5.5</option>
<option value="Th/deepseek-v4.1-flash" >Th/deepseek-v4.1-flash</option>
<option value="Th/qwen3.8-max" >Th/qwen3.8-max</option>
<option value="Th/glm-5.3-flash" >Th/glm-5.3-flash</option>
<option value="Th/gpt-6-astra" >Th/gpt-6-astra</option>
<option value="Th/gemini-3.7-flash" >Th/gemini-3.7-flash</option>
<option value="Th/grok-4.5" >Th/grok-4.5</option>
<option value="Th/glm-5.2" >Th/glm-5.2</option>
<option value="Th/gpt-5.6-luna" >Th/gpt-5.6-luna</option>
<option value="Th/gpt-5.6-sol" >Th/gpt-5.6-sol</option>
<option value="Th/gpt-5.6-terra" >Th/gpt-5.6-terra</option>
<option value="Th/deepseek-v3.2" >Th/deepseek-v3.2</option>
<option value="Th/qwen3.8-27b" >Th/qwen3.8-27b</option>
<option value="Th/qwen3.8-flash" >Th/qwen3.8-flash</option>
<option value="Th/mimo-v2.5:free" >Th/mimo-v2.5:free [GRATIS]</option>
<option value="Th/deepseek-v4-flash:free" >Th/deepseek-v4-flash:free [GRATIS]</option>
<option value="Th/deepseek-v4.1-flash:free" >Th/deepseek-v4.1-flash:free [GRATIS]</option>
</optgroup>
<optgroup label="Provider: TOKENROUTER (22 model)">
<option value="tokenrouter/anthropic/claude-haiku-4.5" >tokenrouter/anthropic/claude-haiku-4.5</option>
<option value="tokenrouter/anthropic/claude-sonnet-4.6" >tokenrouter/anthropic/claude-sonnet-4.6</option>
<option value="tokenrouter/anthropic/claude-opus-4.8" >tokenrouter/anthropic/claude-opus-4.8</option>
<option value="tokenrouter/anthropic/claude-opus-4.8-fast" >tokenrouter/anthropic/claude-opus-4.8-fast</option>
<option value="tokenrouter/openai/gpt-5.4" >tokenrouter/openai/gpt-5.4</option>
<option value="tokenrouter/openai/gpt-5.4-mini" >tokenrouter/openai/gpt-5.4-mini</option>
<option value="tokenrouter/openai/gpt-5.4-pro" >tokenrouter/openai/gpt-5.4-pro</option>
<option value="tokenrouter/openai/gpt-5.5" >tokenrouter/openai/gpt-5.5</option>
<option value="tokenrouter/openai/gpt-5.6-sol" >tokenrouter/openai/gpt-5.6-sol</option>
<option value="tokenrouter/google/gemini-3.5-flash" >tokenrouter/google/gemini-3.5-flash</option>
<option value="tokenrouter/google/gemini-3.6-flash" >tokenrouter/google/gemini-3.6-flash</option>
<option value="tokenrouter/deepseek/deepseek-v4-flash" >tokenrouter/deepseek/deepseek-v4-flash</option>
<option value="tokenrouter/deepseek/deepseek-v4-pro" >tokenrouter/deepseek/deepseek-v4-pro</option>
<option value="tokenrouter/qwen/qwen3-coder-next" >tokenrouter/qwen/qwen3-coder-next</option>
<option value="tokenrouter/qwen/qwen3.7-max" >tokenrouter/qwen/qwen3.7-max</option>
<option value="tokenrouter/qwen/qwen3.8-max" >tokenrouter/qwen/qwen3.8-max</option>
<option value="tokenrouter/moonshotai/kimi-k2.7-code" >tokenrouter/moonshotai/kimi-k2.7-code</option>
<option value="tokenrouter/moonshotai/kimi-k3-free" >tokenrouter/moonshotai/kimi-k3-free [GRATIS]</option>
<option value="tokenrouter/z-ai/glm-5.3-free" >tokenrouter/z-ai/glm-5.3-free [GRATIS]</option>
<option value="tokenrouter/z-ai/glm-5.2" >tokenrouter/z-ai/glm-5.2</option>
<option value="tokenrouter/z-ai/glm-5-turbo" >tokenrouter/z-ai/glm-5-turbo</option>
<option value="tokenrouter/x-ai/grok-4.5" >tokenrouter/x-ai/grok-4.5</option>
</optgroup>
<optgroup label="Provider: VYCE (7 model)">
<option value="Vyce/gpt-5.6-new" >Vyce/gpt-5.6-new</option>
<option value="Vyce/claude-sonnet-4-6" >Vyce/claude-sonnet-4-6</option>
<option value="Vyce/deepseek-v4-flash" >Vyce/deepseek-v4-flash</option>
<option value="Vyce/deepseek-v4-flash-lr" >Vyce/deepseek-v4-flash-lr</option>
<option value="Vyce/nemotron-ultra-550b" >Vyce/nemotron-ultra-550b</option>
<option value="Vyce/nemotron-vision" >Vyce/nemotron-vision</option>
<option value="Vyce/grok-imagine-2" >Vyce/grok-imagine-2</option>
</optgroup>
<optgroup label="Provider: COMBO (1 model)">
<option value="PyxisBot" >PyxisBot</option>
</optgroup>
</select>
        </div>
        <div style="flex:1; min-width:130px;">
          <label>Jumlah Hadis (Limit):</label>
          <select id="batch-limit-select" style="width:100%;">
            <option value="0">Semua Hadis (Otomatis Sampai Selesai)</option>
            <option value="5">5 Hadis (Uji Cepat)</option>
            <option value="10" selected>10 Hadis Disempurnakan</option>
            <option value="25">25 Hadis Disempurnakan</option>
            <option value="50">50 Hadis Disempurnakan</option>
            <option value="100">100 Hadis Disempurnakan</option>
            <option value="500">500 Hadis Disempurnakan</option>
          </select>
        </div>
        <div style="flex:1; min-width:140px;">
          <label>Pekerja Serentak:</label>
          <select id="batch-concurrency-select" style="width:100%;">
            <option value="1">1 Hadis (Normal)</option>
            <option value="3" selected>3 Hadis Serentak (Cepat 3x)</option>
            <option value="5">5 Hadis Serentak (Turbo 5x)</option>
            <option value="8">8 Hadis Serentak (Super Turbo 8x)</option>
          </select>
        </div>
        <div style="display:flex; gap:8px; align-items:flex-end;">
          <button id="btn-start-batch" class="btn btn-primary" onclick="mulaiBatch()" style="background:#059669; border-color:#059669;">
            ▶ Mulai Batch Otomatis
          </button>
          <button id="btn-stop-batch" class="btn" onclick="hentikanBatch()" style="color:#dc2626; border-color:#fca5a5;" disabled>
            ⏹ Hentikan
          </button>
          <button class="btn" onclick="segarkanBatch(true)" title="Segarkan status">
            Segarkan
          </button>
        </div>
      </div>
      <div style="margin-top:10px; padding-top:8px; border-top:1px dashed var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; gap:16px; align-items:center; flex-wrap:wrap;">
          <label class="div-label" style="font-size:12px; font-weight:600; cursor:pointer;">
            <input type="checkbox" id="batch-smart-skip" checked> Smart Skip: Lewati hadis yang sudah lengkap
          </label>
          <label class="div-label" style="font-size:12px; font-weight:600; color:var(--gold); cursor:pointer;" title="Sempurnakan hadis yang masih fawaid generic template bawaan">
            <input type="checkbox" id="batch-strict-mode"> Sempurnakan faedah template <span id="lbl-template-count-batch" style="font-weight:700;">(memuat...)</span>
          </label>
        </div>
        <span style="font-size:11px; color:var(--mute);">Posisi Checkpoint tersimpan permanen di <code>batch_checkpoint.json</code></span>
      </div>
    </div>

    <!-- 2 Kolom: Console Stream & Feed -->
    <div class="console-grid" style="grid-template-columns:1fr 1.25fr; gap:16px;">
      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <label style="margin:0;">Live Log Stream Worker</label>
          <span style="font-size:11px; color:var(--mute);">Auto-refresh 2.5s</span>
        </div>
        <pre id="batch-console-log" style="background:#18181b; color:#a1a1aa; padding:12px; border-radius:8px; font-family:Consolas,monospace; font-size:12px; line-height:1.5; height:500px; overflow-y:auto; white-space:pre-wrap; border:1px solid #27272a; margin:0;">Menunggu stream log worker...</pre>
      </div>

      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <label style="margin:0;">Hasil Terjemahan Masuk Terkini</label>
          <span id="batch-feed-count" style="font-size:11px; color:var(--mute);">Terakhir diproses</span>
        </div>
        <div id="batch-translation-feed" style="height:500px; overflow-y:auto; padding-right:4px;"></div>
      </div>
    </div>
  </div>

  <!-- ========================================================
       3. PANEL VERIFIKASI DATA (GRADING, SYARAH, DLL)
       ======================================================== -->
  <div id="panel-verif" style="display:none;">
    <div class="card">
      <!-- Sub Filters -->
      <div class="pill-bar">
        <button class="pill-btn active" data-sub="grading" onclick="gantiSubVerif('grading', this)">Grading</button>
        <button class="pill-btn" data-sub="syarah" onclick="gantiSubVerif('syarah', this)">Syarah</button>
        <button class="pill-btn" data-sub="takhrij" onclick="gantiSubVerif('takhrij', this)">Takhrij</button>
        <button class="pill-btn" data-sub="rawi" onclick="gantiSubVerif('rawi', this)">Perawi</button>
        <button class="pill-btn" data-sub="ringkasan" onclick="gantiSubVerif('ringkasan', this)">Ringkasan</button>
      </div>

      <div style="display:flex; gap:8px; margin-bottom:14px;">
        <input type="text" id="q" placeholder="Cari... (ID hadis / nama / teks)" style="flex:1;">
        <button class="btn btn-primary" onclick="muat(1)">Cari</button>
        <button class="btn" onclick="bangunEtalase()">Bangun Etalase</button>
      </div>

      <div id="stat" style="font-size:12.5px; color:var(--mute); margin-bottom:12px;"></div>
      <div id="isi"></div>

      <div style="display:flex; gap:6px; margin-top:14px;" id="pager">
        <button class="btn btn-sm" onclick="muat(page-1)">‹ Sebelumnya</button>
        <button class="btn btn-sm" onclick="muat(page+1)">Berikutnya ›</button>
      </div>
    </div>
  </div>

  <!-- ========================================================
       4. PANEL ORKESTRASI 5 MAHASISWA AI TAKHRIJ
       ======================================================== -->
  <div id="panel-orchestra" style="display:none;">
    <!-- Header Workbench (Anti-Slop: Minimalis, Berbobot Turats, & Tertata) -->
    <div class="card" style="margin-bottom:16px; background:var(--surface); border:1px solid var(--border);">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
        <div style="max-width:820px;">
          <div style="display:inline-flex; align-items:center; gap:6px; font-size:10.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:var(--mute); margin-bottom:6px; font-family:ui-monospace, monospace;">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            KUTUBUT TIS'AH · WORKBENCH TAKHRIJ OTONOM
          </div>
          <h2 style="margin:0 0 6px; font-size:18px; font-weight:800; color:var(--ink); letter-spacing:-0.01em;">Tim Mahasiswa Takhrij (6 AI Worker)</h2>
          <p style="margin:0; font-size:12.5px; color:var(--ink-secondary); line-height:1.55;">
            Pipeline otonom 6 spesialis riset hadis berantai: <strong>Al-Lughawī</strong> (Nahwu &amp; Shorof) ➔ <strong>Al-Mukharrij</strong> (Takhrij 9 Kitab Induk) ➔ <strong>An-Nāqid ar-Rijālī</strong> (Ilmu Rijāl &amp; Jarḥ-Ta'dīl) ➔ <strong>Al-Musnid</strong> (Detektor Poros Madār) ➔ <strong>Asy-Syāriḥ</strong> (Syarah &amp; Fawā'id Turats) ➔ <strong>Al-Muḥaqqiq</strong> (Audit &amp; Verifikasi Akhir). Hasil disimpan konsisten di <code style="background:var(--surface-subtle); padding:2px 6px; border-radius:4px; font-size:11px; border:1px solid var(--border); font-family:ui-monospace, monospace;">data/takhrij_orchestra.json</code>.
          </p>
        </div>
        <div>
          <div style="padding:8px 14px; background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; text-align:right;">
            <div style="font-size:10.5px; color:var(--mute); font-weight:700; text-transform:uppercase; letter-spacing:0.04em;">Basis Data Tersimpan</div>
            <div id="orchestra-stored-counter" style="font-size:16px; font-weight:800; color:var(--ink); font-family:ui-monospace, monospace; margin-top:2px;">0 Hadis Terkompilasi</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Toolbar Konfigurasi Model 9Router (Anti-Slop: Pilihan 1 Model Seragam vs Kustom) -->
    <div class="card" style="margin-bottom:14px; padding:12px 16px; background:var(--surface); border:1px solid var(--border);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:10px; padding-bottom:10px; border-bottom:1px solid var(--border);">
        <div style="display:flex; align-items:center; gap:8px;">
          <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--ink-secondary);"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 7h10"/><path d="M7 12h10"/><path d="M7 17h10"/></svg>
          <span style="font-size:13px; font-weight:700; color:var(--ink);">Konfigurasi Model AI (9Router):</span>
          <span id="orch-model-count-badge" class="badge-status" style="font-size:11px; padding:2px 8px; font-family:ui-monospace, monospace;">Memuat model...</span>
        </div>

        <!-- Mode Switcher (Segmented Control Anti-Slop) -->
        <div style="display:inline-flex; align-items:center; background:var(--surface-subtle); padding:2px; border-radius:7px; border:1px solid var(--border);">
          <button type="button" id="btn-mode-seragam" class="orch-mode-btn" onclick="setOrchestraModelMode('seragam')" style="font-size:11.5px; font-weight:700; padding:5px 14px; border-radius:5px; border:none; cursor:pointer; background:var(--ink); color:#ffffff; transition:all 0.15s ease;">
            1 Model untuk Semua Worker
          </button>
          <button type="button" id="btn-mode-kustom" class="orch-mode-btn" onclick="setOrchestraModelMode('kustom')" style="font-size:11.5px; font-weight:600; padding:5px 14px; border-radius:5px; border:none; cursor:pointer; background:transparent; color:var(--ink-secondary); transition:all 0.15s ease;">
            Kustom Per-Worker
          </button>
        </div>
      </div>

      <!-- Mode 1: 1 Model Seragam Controls (Default) -->
      <div id="orch-wrap-seragam" style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px;">
        <div style="display:flex; align-items:center; gap:10px; flex:1; min-width:280px;">
          <label style="font-size:12px; font-weight:600; color:var(--ink-secondary); margin:0; white-space:nowrap;">
            Model untuk 6 Worker:
          </label>
          <select id="orch-global-model-select" onchange="gantiGlobalOrchestraModel(this.value)" style="flex:1; max-width:440px; font-size:12px; font-weight:600; padding:6px 10px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink);">
            <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6 (Anthropic · Sangat Teliti &amp; Presisi)</option>
          </select>
          <button type="button" class="btn btn-sm" onclick="muatDaftarModelOrchestra(true)" title="Segarkan daftar live model dari 9Router" style="font-size:11.5px; padding:5px 10px;">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
            <span>Refresh</span>
          </button>
        </div>
        <div>
          <span style="font-size:11.5px; color:var(--mute);">Seluruh spesialis memakai model yang sama agar konsisten dan efisien.</span>
        </div>
      </div>

      <!-- Mode 2: Kustom Per-Worker Controls (Hidden by default) -->
      <div id="orch-wrap-kustom" style="display:none; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span style="font-size:11.5px; font-weight:600; color:var(--mute);">Template Kustom:</span>
          <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('rekomendasi')" style="font-size:11px; padding:4px 10px; font-weight:600;" title="Sonnet 4.6 + DeepSeek Flash">
            Presisi Standar
          </button>
          <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('deep')" style="font-size:11px; padding:4px 10px; font-weight:600;" title="Claude Opus + Gemini">
            Deep Reasoning Turats
          </button>
          <button type="button" class="btn btn-sm" onclick="terapkanPresetOrchestra('hemat')" style="font-size:11px; padding:4px 10px; font-weight:600;" title="Flash Low Ringan">
            Hemat &amp; Cepat
          </button>
        </div>
        <div>
          <button type="button" class="btn btn-sm" onclick="muatDaftarModelOrchestra(true)" title="Segarkan daftar live model dari 9Router" style="font-size:11.5px; padding:5px 10px;">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
            <span>Refresh</span>
          </button>
        </div>
      </div>
    </div>

    <!-- 6 Kartu Mahasiswa AI (Step by Step Pipeline - Anti-Slop: Seragam & Rapi) -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:12px; margin-bottom:16px;">
      <!-- Worker 1 -->
      <div class="worker-card" id="orchestra-card-lughawi">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">01 · LUGHAH</div>
            <div class="worker-name">Al-Lughawī</div>
            <div class="worker-ar">اللغوي والنحوي</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Membedah tarkib nahwu, wazan shorof, dan menyusun terjemahan presisi.</p>
        <div id="orchestra-pill-lughawi" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-lughawi" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">Claude Sonnet 4.6</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-lughawi" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-lughawi" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Worker 2 -->
      <div class="worker-card" id="orchestra-card-mukharrij">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">02 · TAKHRIJ</div>
            <div class="worker-name">Al-Mukharrij</div>
            <div class="worker-ar">المخرِّج المسند</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Melacak nomor hadis &amp; bab di Kutubut Tis'ah, mutāba'āt &amp; syawāhid.</p>
        <div id="orchestra-pill-mukharrij" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-mukharrij" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">DeepSeek V4.1 Flash</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-mukharrij" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-mukharrij" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="cbai/deepseek-v4.1-flash">DeepSeek V4.1 Flash</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Worker 3 (BARU: An-Nāqid ar-Rijālī) -->
      <div class="worker-card" id="orchestra-card-rijali">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">03 · RIJĀL</div>
            <div class="worker-name">An-Nāqid</div>
            <div class="worker-ar">الناقد لرجال الحديث</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Membedah thabaqah, kredibilitas &amp; Jarḥ-Ta'dīl (Taqrīb &amp; al-Kāshif).</p>
        <div id="orchestra-pill-rijali" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-rijali" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">DeepSeek V4.1 Flash</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-rijali" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-rijali" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="cbai/deepseek-v4.1-flash">DeepSeek V4.1 Flash</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Worker 4 -->
      <div class="worker-card" id="orchestra-card-musnid">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9H6"/><path d="M6 6v12"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">04 · MADAR</div>
            <div class="worker-name">Al-Musnid</div>
            <div class="worker-ar">المسْنِد والعلل</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Mendeteksi simpul Madār poros sejati (bukan sahabat) dan silsilah sanad.</p>
        <div id="orchestra-pill-musnid" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-musnid" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">DeepSeek V4.1 Flash</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-musnid" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-musnid" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="cbai/deepseek-v4.1-flash">DeepSeek V4.1 Flash</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Worker 5 -->
      <div class="worker-card" id="orchestra-card-syarih">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L5 10.5V19h8.5z"/><line x1="16" y1="8" x2="2" y2="22"/><line x1="17.5" y1="15" x2="9" y2="15"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">05 · SYARAH</div>
            <div class="worker-name">Asy-Syāriḥ</div>
            <div class="worker-ar">الشارح الفقيه</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Atribusi kitab syarah lengkap, asbābul wurūd &amp; fawā'id ber-rujukan.</p>
        <div id="orchestra-pill-syarih" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-syarih" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">Claude Sonnet 4.6</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-syarih" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-syarih" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Worker 6 -->
      <div class="worker-card" id="orchestra-card-muhaqqiq">
        <div class="worker-top">
          <div class="worker-icon-box">
            <svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-size:9.5px; font-weight:700; color:var(--mute); letter-spacing:0.06em; font-family:ui-monospace, monospace;">06 · AUDIT</div>
            <div class="worker-name">Al-Muḥaqqiq</div>
            <div class="worker-ar">المحقِّق الجامع</div>
          </div>
        </div>
        <p class="worker-desc" style="font-size:11px; margin-bottom:8px; line-height:1.45;">Audit silang, vonis derajat hukum akhir, dan kompilasi data terpadu.</p>
        <div id="orchestra-pill-muhaqqiq" class="badge-status" style="font-size:11px; justify-content:center; padding:3px; font-family:ui-monospace, monospace;">
          <span class="status-dot"></span> Standby
        </div>
        <div class="orch-worker-model-footer" style="margin-top:10px; border-top:1px dashed var(--border); padding-top:8px;">
          <div class="orch-card-model-preview" id="orch-preview-muhaqqiq" style="font-size:11px; color:var(--mute); display:flex; justify-content:space-between; align-items:center;">
            <span style="font-weight:500;">Model:</span>
            <span class="orch-global-model-label" style="font-family:ui-monospace, monospace; font-weight:600; color:var(--ink-secondary); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">Claude Sonnet 4.6</span>
          </div>
          <div class="orch-card-model-custom" id="orch-custom-muhaqqiq" style="display:none;">
            <label style="font-size:10px; font-weight:700; color:var(--ink-secondary); margin-bottom:3px;">Model 9Router:</label>
            <select id="orch-model-muhaqqiq" class="orch-model-select" style="width:100%; font-size:11px; padding:5px 6px; border-radius:6px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600;">
              <option value="ag/claude-sonnet-4-6">Claude Sonnet 4.6</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- Control Bar & Eksekusi Batch -->
    <!-- Control Bar & Eksekusi Batch Orkestrasi -->
    <div class="card" style="margin-bottom:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:10px;">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span style="font-size:12.5px; font-weight:800; color:var(--ink);">🎯 Target Riset:</span>
          <span id="orch-next-hint" style="font-size:11.5px; color:#047857; font-weight:700; background:#ecfdf5; padding:3px 10px; border-radius:6px; border:1px solid #a7f3d0;">
            Memuat indeks target...
          </span>
        </div>
        <!-- Tombol Pintas & Auto-Maju Terus -->
        <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
          <span style="font-size:11px; color:var(--mute); font-weight:600;">Pintas:</span>
          <button type="button" class="btn btn-sm" onclick="setNextBookCount(1)" style="font-size:11px; padding:4px 9px; font-weight:700; background:#f8fafc; border:1px solid var(--border);" title="Targetkan 1 hadis berikutnya">+1 Hadis</button>
          <button type="button" class="btn btn-sm" onclick="setNextBookCount(5)" style="font-size:11px; padding:4px 9px; font-weight:700; background:#f0fdf4; border:1px solid #bbf7d0; color:#047857;" title="Targetkan 5 hadis bertahap berikutnya">+5 Hadis</button>
          <button type="button" class="btn btn-sm" onclick="setNextBookCount(10)" style="font-size:11px; padding:4px 9px; font-weight:700; background:#eff6ff; border:1px solid #bfdbfe; color:#1d4ed8;" title="Targetkan 10 hadis bertahap berikutnya">+10 Hadis</button>
          <button type="button" class="btn btn-sm" onclick="setResetBukhariRange()" style="font-size:11px; padding:4px 9px; font-weight:700; background:#fffbeb; border:1px solid #fde68a; color:#b45309;" title="Riset ulang Shahih al-Bukhari No 1 s/d 25">↺ Bukhari 1-25</button>
          <label style="font-size:11px; font-weight:700; color:var(--ink-secondary); display:inline-flex; align-items:center; gap:5px; cursor:pointer; background:var(--surface-subtle); padding:4px 9px; border-radius:5px; border:1px solid var(--border);" title="Jika dicentang, background daemon di VPS otomatis melanjutkan batch berikutnya tanpa henti">
            <input type="checkbox" id="orch-auto-advance" style="cursor:pointer;" checked>
            <span>Auto-Maju Terus</span>
          </label>
        </div>
      </div>

      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px; align-items:flex-end; margin-bottom:12px;">
        <div>
          <label style="display:block; font-size:11px; font-weight:700; color:var(--ink-secondary); margin-bottom:4px;">Pilih Kitab Induk:</label>
          <select id="orch-select-kitab" onchange="onOrchKitabChanged()" style="width:100%; font-size:13px; font-weight:600; padding:8px 10px; border-radius:6px; border:1px solid var(--border); background:#ffffff; color:var(--ink); height:38px;">
            <option value="bukhari">📖 Ṣaḥīḥ al-Bukhārī (7.008 Hadis)</option>
            <option value="muslim">📖 Ṣaḥīḥ Muslim (4.930 Hadis)</option>
            <option value="tirmidzi">📖 Jāmi‘ at-Tirmidzī (3.891 Hadis)</option>
            <option value="nasai">📖 Sunan an-Nasā'ī (5.662 Hadis)</option>
            <option value="abu_dawud">📖 Sunan Abī Dāwūd (5.274 Hadis)</option>
            <option value="ibnu_majah">📖 Sunan Ibn Mājah (4.341 Hadis)</option>
            <option value="ahmad">📖 Musnad Aḥmad (4.305 Hadis)</option>
            <option value="darimi">📖 Sunan ad-Dārimī (2.949 Hadis)</option>
            <option value="malik">📖 Muwaṭṭa’ Mālik (1.587 Hadis)</option>
          </select>
        </div>

        <div>
          <label style="display:block; font-size:11px; font-weight:700; color:var(--ink-secondary); margin-bottom:4px;">Nomor Hadis Kitab:</label>
          <input type="text" id="orchestra-input-book-no" placeholder="Contoh: 26-30 atau 26" oninput="onOrchNumberInput()" style="width:100%; font-size:13px; font-weight:600; padding:8px 12px; border-radius:6px; border:1px solid var(--border); background:#ffffff; font-family:ui-monospace, monospace; height:38px; box-sizing:border-box;">
        </div>

        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <button type="button" class="btn btn-primary" id="btn-start-orchestra" onclick="mulaiOrkestra()" style="background:#059669; border-color:#059669; padding:8px 16px; font-size:13px; font-weight:700; display:inline-flex; align-items:center; gap:6px; height:38px; flex:1; min-width:160px; justify-content:center;">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg>
            <span>Mulai Riset</span>
          </button>
          <button type="button" class="btn" id="btn-stop-orchestra" onclick="hentikanOrkestra()" disabled style="padding:8px 12px; font-size:13px; font-weight:700; color:#dc2626; border-color:#fca5a5; height:38px;">
            <span>⏹ Stop</span>
          </button>
          <button type="button" class="btn" onclick="terapkanSemuaOrkestraKeMaster()" style="padding:8px 12px; font-size:13px; font-weight:700; background:#0f172a; color:#ffffff; display:inline-flex; align-items:center; gap:6px; height:38px;" title="Terapkan seluruh data ke database master">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            <span>Sync DB</span>
          </button>
        </div>
      </div>

      <div style="font-size:11.5px; color:#475569; display:flex; align-items:center; gap:8px; background:#f8fafc; padding:8px 12px; border-radius:6px; border:1px solid #e2e8f0;">
        <span style="font-size:14px; flex-shrink:0;">💡</span>
        <span><strong>Aman Ditinggal Latar Belakang:</strong> Seluruh proses riset 6 AI Pakar berjalan di <em>background daemon</em> server VPS. Anda bisa memulai dari HP/laptop, lalu menutup browser atau mematikan perangkat kapan saja tanpa menghentikan proses.</span>
      </div>

      <!-- Live Progress Bar -->
      <div id="orchestra-progress-wrap" style="display:none; margin-top:14px;">
        <div style="display:flex; justify-content:space-between; font-size:11.5px; font-weight:700; margin-bottom:4px; color:var(--ink);">
          <span id="orchestra-progress-label">Meneliti Hadis...</span>
          <span id="orchestra-progress-pct">0%</span>
        </div>
        <div style="height:7px; background:var(--surface-subtle); border-radius:4px; overflow:hidden;">
          <div id="orchestra-progress-bar" style="height:100%; width:0%; background:#10b981; transition:width 0.3s ease;"></div>
        </div>
      </div>
    </div>

    <!-- Live Terminal Log Box -->
    <div class="card" style="margin-bottom:16px; padding:12px 16px; background:#0b0f19; border:1px solid #1e293b; color:#e2e8f0; border-radius:10px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; border-bottom:1px solid #1e293b; padding-bottom:6px;">
        <div style="font-size:11.5px; font-weight:700; color:#38bdf8; display:flex; align-items:center; gap:6px;">
          <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:#10b981;"></span>
          LIVE MONITOR LOG ORKESTRASI
        </div>
        <button type="button" onclick="document.getElementById('orchestra-terminal-box').innerHTML=''" style="background:transparent; border:none; color:#94a3b8; font-size:11px; cursor:pointer;">Bersihkan</button>
      </div>
      <div id="orchestra-terminal-box" style="font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:12px; line-height:1.6; max-height:160px; overflow-y:auto; white-space:pre-wrap; color:#94a3b8;">
        Menunggu perintah orkestrasi...
      </div>
    </div>

    <!-- Tabel & Card Arsip Hasil Riset Mahasiswa AI -->
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div>
          <h3 style="margin:0 0 2px; font-size:15px; font-weight:800; color:var(--ink);">Arsip Hasil Riset Dewan Pakar (data/takhrij_orchestra.json)</h3>
          <p style="margin:0; font-size:12px; color:var(--ink-secondary);">Hasil penelitian komprehensif 6 pakar turats: lughah, takhrij, jarh wa ta'dil, madar &amp; syarah.</p>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          <!-- Filter Kitab -->
          <select id="orch-filter-kitab" onchange="muatOrchestraRecords(1)" style="font-size:12px; padding:6px 10px; border-radius:6px; border:1px solid var(--border); background:#ffffff; color:var(--ink); font-weight:600; cursor:pointer;" title="Saring arsip berdasarkan kitab tertentu">
            <option value="all">📚 Semua Kitab</option>
            <option value="bukhari">📖 Ṣaḥīḥ al-Bukhārī</option>
            <option value="muslim">📖 Ṣaḥīḥ Muslim</option>
            <option value="tirmidzi">📖 Jāmi‘ at-Tirmidzī</option>
            <option value="nasai">📖 Sunan an-Nasā'ī</option>
            <option value="abu_dawud">📖 Sunan Abī Dāwūd</option>
            <option value="ibnu_majah">📖 Sunan Ibn Mājah</option>
            <option value="ahmad">📖 Musnad Aḥmad</option>
            <option value="darimi">📖 Sunan ad-Dārimī</option>
            <option value="malik">📖 Muwaṭṭa’ Mālik</option>
          </select>

          <!-- Sort Records -->
          <select id="orch-sort-records" onchange="muatOrchestraRecords(1)" style="font-size:12px; padding:6px 10px; border-radius:6px; border:1px solid var(--border); background:#ffffff; color:var(--ink); font-weight:600; cursor:pointer;" title="Pilih urutan tampilan arsip">
            <option value="kitab_no">📚 Urut Kitab &amp; No (Rapi)</option>
            <option value="id_asc">🔢 Urut ID Asli (#1, #2...)</option>
            <option value="id_desc">🔢 Urut ID Terbalik</option>
            <option value="newest">⚡ Terkini Diteliti</option>
          </select>

          <input type="text" id="orchestra-search-records" placeholder="Saring kata / rawi..." oninput="muatOrchestraRecords(1)" style="font-size:12px; padding:6px 10px; border-radius:6px; border:1px solid var(--border); min-width:160px;">
          
          <button type="button" class="btn btn-sm" onclick="rapikanArsipOrchestra()" style="font-size:12px; padding:6px 11px; background:#f8fafc; border:1px solid var(--border); font-weight:700; color:#0f172a;" title="Rapikan susunan arsip, sinkronkan nomor hadis, dan bersihkan hadis nyasar">
            🧹 Rapikan Arsip
          </button>
          
          <button type="button" class="btn btn-sm" onclick="muatOrchestraRecords(1)" style="font-size:12px; padding:6px 12px;">Segarkan</button>
        </div>
      </div>

      <!-- Desktop Table View (Layar Lebar) -->
      <div class="orch-desktop-table-wrap" style="overflow-x:auto;">
        <table style="width:100%; border-collapse:collapse; font-size:12.5px; text-align:left;">
          <thead>
            <tr style="border-bottom:2px solid var(--border); color:var(--ink-secondary); font-size:11px; text-transform:uppercase; letter-spacing:0.5px;">
              <th style="padding:8px 10px; width:65px;">ID</th>
              <th style="padding:8px 10px; width:170px;">Kitab &amp; No</th>
              <th style="padding:8px 10px;">Terjemah Presisi (Lughah)</th>
              <th style="padding:8px 10px; width:150px;">Poros Madār</th>
              <th style="padding:8px 10px; width:130px;">Mukhrij &amp; Rawi</th>
              <th style="padding:8px 10px; width:110px;">Derajat</th>
              <th style="padding:8px 10px; text-align:center; width:110px;">Aksi</th>
            </tr>
          </thead>
          <tbody id="orchestra-records-tbody">
            <tr><td colspan="7" style="text-align:center; padding:2rem; color:var(--mute);">Memuat data arsip orkestra...</td></tr>
          </tbody>
        </table>
      </div>

      <!-- Mobile Responsive Cards Container (Layar HP <= 768px) -->
      <div id="orchestra-records-mobile-cards" class="orch-mobile-cards-wrap" style="display:none; flex-direction:column; gap:10px;">
        <!-- Diisi kartu mobile via JS -->
      </div>

      <!-- Pagination -->
      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; flex-wrap:wrap; gap:8px;" id="orchestra-records-pager">
        <span id="orchestra-pager-info" style="font-size:12px; color:var(--mute); font-weight:600;"></span>
        <div style="display:flex; gap:6px;">
          <button class="btn btn-sm" id="btn-orch-prev" onclick="gantiHalOrchestra(-1)">‹ Sebelumnya</button>
          <button class="btn btn-sm" id="btn-orch-next" onclick="gantiHalOrchestra(1)">Berikutnya ›</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Dialog Modal Inspeksi Detail Riset Hadis -->
  <dialog id="dlg-orchestra-detail" style="max-width:920px; width:95%; border-radius:14px; border:1px solid var(--border); padding:0; box-shadow:0 25px 50px -12px rgba(0,0,0,0.4); background:#ffffff; overflow:hidden;">
    <div style="display:flex; justify-content:space-between; align-items:center; padding:14px 18px; background:#f8fafc; border-bottom:1px solid var(--border);">
      <div>
        <span style="font-size:11px; font-weight:800; color:#059669; text-transform:uppercase; letter-spacing:0.5px;">Dewan Riset Terpadu 6 Pakar Hadis (Standar Turats Sunni)</span>
        <h3 id="orch-modal-title" style="margin:2px 0 0; font-size:16px; font-weight:800; color:var(--ink);">Hadis #...</h3>
      </div>
      <button type="button" onclick="document.getElementById('dlg-orchestra-detail').close()" style="background:transparent; border:none; font-size:22px; cursor:pointer; color:var(--mute); line-height:1;">&times;</button>
    </div>

    <!-- Connected Step Circles Stepper (Anti-Slop: Alur Riset 6 Pakar Hadis) -->
    <div class="orch-stepper-wrap" style="position:relative; background:var(--surface); border-bottom:1px solid var(--border); padding:14px 18px 12px; overflow-x:auto; -webkit-overflow-scrolling:touch;">
      <div class="orch-stepper-inner" style="position:relative; min-width:680px; padding:2px 0;">
        <div class="orch-stepper-track" style="position:absolute; top:17px; left:35px; right:35px; height:2px; background:#e2e8f0; z-index:1;"></div>
        <div style="display:flex; justify-content:space-between; align-items:center; position:relative; z-index:2;">
          
          <!-- Step 1: Lughawi -->
          <button type="button" class="orch-step-item active" onclick="switchOrchModalTab('lughah', this)" id="step-btn-lughah">
            <div class="orch-step-circle">1</div>
            <div class="orch-step-label">Al-Lughawī</div>
            <div class="orch-step-sublabel">Nahwu &amp; Shorof</div>
          </button>

          <!-- Step 2: Mukharrij -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('takhrij', this)" id="step-btn-takhrij">
            <div class="orch-step-circle">2</div>
            <div class="orch-step-label">Al-Mukharrij</div>
            <div class="orch-step-sublabel">9 Kitab Induk</div>
          </button>

          <!-- Step 3: Rijali -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('rijal', this)" id="step-btn-rijal">
            <div class="orch-step-circle">3</div>
            <div class="orch-step-label">An-Nāqid</div>
            <div class="orch-step-sublabel">Jarḥ wa Ta'dīl</div>
          </button>

          <!-- Step 4: Musnid -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('sanad', this)" id="step-btn-sanad">
            <div class="orch-step-circle">4</div>
            <div class="orch-step-label">Al-Musnid</div>
            <div class="orch-step-sublabel">Madār &amp; Sanad</div>
          </button>

          <!-- Step 5: Syarih -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('syarah', this)" id="step-btn-syarah">
            <div class="orch-step-circle">5</div>
            <div class="orch-step-label">Asy-Syāriḥ</div>
            <div class="orch-step-sublabel">Syarah &amp; Fawā'id</div>
          </button>

          <!-- Step 6: Muhaqqiq -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('audit', this)" id="step-btn-audit">
            <div class="orch-step-circle">6</div>
            <div class="orch-step-label">Al-Muḥaqqiq</div>
            <div class="orch-step-sublabel">Audit &amp; Vonis</div>
          </button>

          <!-- Raw JSON -->
          <button type="button" class="orch-step-item" onclick="switchOrchModalTab('raw', this)" id="step-btn-raw" style="min-width:65px;">
            <div class="orch-step-circle" style="border-style:dashed; font-size:11px; background:#f8fafc;">{ }</div>
            <div class="orch-step-label" style="font-size:10px;">Raw JSON</div>
          </button>

        </div>
      </div>
    </div>

    <!-- Modal Content Body -->
    <div id="orch-modal-body" style="padding:18px 20px; max-height:68vh; overflow-y:auto; font-size:13px; line-height:1.65;">
      <!-- Diinjeksi via JavaScript -->
    </div>

    <div style="display:flex; justify-content:flex-end; gap:8px; padding:12px 18px; background:#f8fafc; border-top:1px solid var(--border); flex-wrap:wrap;">
      <button type="button" class="btn" onclick="document.getElementById('dlg-orchestra-detail').close()">Tutup</button>
      <button type="button" class="btn btn-primary" id="btn-orch-modal-apply" style="background:#059669; border-color:#059669;">Terapkan Hadis Ini ke Database Master</button>
    </div>
  </dialog>

</main>

<dialog id="dlg">
  <h3 id="dlg-judul" style="margin:0 0 4px; font-size:15px; font-weight:700;"></h3>
  <p id="dlg-catatan-wajib" style="color:var(--gold); font-size:12px; margin-bottom:10px;" hidden>
    Kenaikan ke TERVERIFIKASI wajib menyertakan catatan rujukan pengecekan.
  </p>
  <label>Catatan Pengecekan (Wajib untuk Terverifikasi):</label>
  <textarea id="dlg-catatan" style="width:100%; min-height:90px;" placeholder="mis: dicek ke Fath al-Bari 1/23"></textarea>
  <div style="margin-top:14px; text-align:right; display:flex; justify-content:flex-end; gap:8px;">
    <button class="btn" onclick="dlg.close()">Batal</button>
    <button class="btn btn-primary" onclick="kirim()">Simpan</button>
  </div>
</dialog>

<!-- Modal Pop-up Log Hasil Uji Model 9Router -->
<dialog id="dlg_test_log" style="border:1px solid var(--border); border-radius:12px; padding:0; width:92%; max-width:680px; box-shadow:0 25px 50px -12px rgba(0,0,0,0.25); background:#fff; overflow:hidden;">
  <div style="padding:16px 20px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background:#f8fafc;">
    <div>
      <h3 id="modal-log-title" style="margin:0; font-size:16px; font-weight:700; color:var(--ink); display:flex; align-items:center; gap:8px;">
        <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--emerald);"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" x2="8" y1="13" y2="13"/><line x1="16" x2="8" y1="17" y2="17"/><polyline points="10 9 9 9 8 9"/></svg><span>Log Uji Model 9Router</span>
      </h3>
      <p id="modal-log-subtitle" style="margin:2px 0 0 0; font-size:12px; color:var(--ink-secondary);">Detail status koneksi &amp; analisis error</p>
    </div>
    <button onclick="dlg_test_log.close()" style="background:none; border:none; font-size:22px; cursor:pointer; color:#64748b; line-height:1;">✕</button>
  </div>
  
  <div style="padding:20px; overflow-y:auto; max-height:70vh; display:flex; flex-direction:column; gap:14px;">
    <!-- Grid Ringkasan -->
    <div style="display:grid; grid-template-columns: 1fr 1fr 1.5fr; gap:10px;">
      <div style="background:#f1f5f9; padding:10px 12px; border-radius:8px;">
        <div style="font-size:11px; color:#64748b; font-weight:700;">STATUS KONEKSI</div>
        <div id="modal-log-status" style="font-size:15px; font-weight:700; margin-top:3px;">-</div>
      </div>
      <div style="background:#f1f5f9; padding:10px 12px; border-radius:8px;">
        <div style="font-size:11px; color:#64748b; font-weight:700;">WAKTU RESPON</div>
        <div id="modal-log-latency" style="font-size:15px; font-weight:700; margin-top:3px;">-</div>
      </div>
      <div style="background:#f1f5f9; padding:10px 12px; border-radius:8px;">
        <div style="font-size:11px; color:#64748b; font-weight:700;">MODEL DIUJI</div>
        <div id="modal-log-model" style="font-size:12px; font-weight:700; margin-top:3px; word-break:break-all;">-</div>
      </div>
    </div>

    <!-- Diagnosis Pintar -->
    <div id="modal-log-diag-box" style="padding:12px 14px; border-radius:8px; border:1px solid #cbd5e1; background:#f8fafc;">
      <div style="font-size:12px; font-weight:700; color:#334155; margin-bottom:4px; display:flex; align-items:center; gap:6px;">
        <span style="display:flex; align-items:center; gap:5px;"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--gold);"><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/><circle cx="12" cy="12" r="5"/></svg><span>Analisis &amp; Solusi Pintar:</span></span>
      </div>
      <div id="modal-log-diagnosis" style="font-size:13px; color:var(--ink); line-height:1.5; font-weight:500;">-</div>
      <div id="modal-log-suggestion" style="font-size:12px; color:#0369a1; margin-top:6px; font-weight:600;">-</div>
    </div>

    <!-- Raw Log dari 9Router -->
    <div>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <span style="font-size:12px; font-weight:700; color:#475569;">Raw Log Response dari 9Router:</span>
        <button class="btn btn-sm" onclick="salinRawLog()" style="font-size:11px; padding:3px 8px; display:inline-flex; align-items:center; gap:4px;"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg> Salin Log</button>
      </div>
      <pre id="modal-log-raw" style="background:#0f172a; color:#f8fafc; padding:12px; border-radius:8px; font-size:11px; font-family:Consolas, Monaco, monospace; white-space:pre-wrap; word-break:break-all; max-height:220px; overflow-y:auto; margin:0; border:1px solid #334155;"></pre>
    </div>
  </div>

  <div style="padding:12px 20px; border-top:1px solid var(--border); display:flex; justify-content:flex-end; gap:8px; background:#f8fafc;">
    <button class="btn btn-sm btn-primary" onclick="dlg_test_log.close()">Tutup</button>
  </div>
</dialog>

<!-- Modal Galeri Hasil Riset AI Saung Hadis -->
<dialog id="dlg_galeri_ai" style="border:1px solid var(--border); border-radius:12px; padding:0; width:95%; max-width:1100px; box-shadow:0 25px 50px -12px rgba(0,0,0,0.35); background:var(--card-bg, #fff); overflow:hidden;">
  <div style="padding:16px 20px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background:var(--surface-subtle, #f8fafc);">
    <div style="display:flex; align-items:center; gap:10px;">
      <svg class="svg-icon" viewBox="0 0 24 24" style="color:var(--gold); width:24px; height:24px;"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10"/><path d="M6 10h10"/></svg>
      <div>
        <h3 style="margin:0; font-size:16px; font-weight:700; color:var(--ink);">Galeri Hasil Riset AI Saung Hadis</h3>
        <p style="margin:2px 0 0; font-size:12px; color:var(--ink-secondary);">Daftar seluruh hadis yang telah diteliti &amp; diverifikasi oleh 6 Pekerja Tim AI</p>
      </div>
    </div>
    <div style="display:flex; align-items:center; gap:12px;">
      <span id="galeri-total-badge" class="badge-status" style="background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; font-size:12px; padding:4px 10px;">0 Hadis Selesai</span>
      <button onclick="dlg_galeri_ai.close()" style="background:none; border:none; font-size:22px; cursor:pointer; color:var(--mute); line-height:1;">✕</button>
    </div>
  </div>

  <!-- Panel Audit Mutu & Pilihan Model AI -->
  <div style="padding:12px 20px; background:var(--surface-subtle); border-bottom:1px solid var(--border);">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
      <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span style="font-size:12.5px; font-weight:700; color:var(--ink); display:inline-flex; align-items:center; gap:5px;">
          <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--primary);"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg> Model Auditor:
        </span>
        <select id="galeri-audit-model" style="padding:4px 8px; font-size:12px; border-radius:6px; border:1px solid var(--border); font-weight:600; background:#ffffff; color:var(--ink); max-width:270px;" title="Pilih model AI yang bertugas mengaudit & menyempurnakan hadis">
          <option value="ag/gemini-3.7-flash-low" selected>⚡ Gemini 3.7 Flash Low (2.9s · Cepat &amp; Akurat)</option>
          <option value="cbai/deepseek-v4.1-flash">🧠 DeepSeek V4.1 Flash (0.9s · Ultra Cepat)</option>
          <option value="ag/claude-sonnet-4-6">🏆 Claude Sonnet 4.6 (2.8s · Chief Auditor Kelas Dunia)</option>
          <option value="ag/gemini-3.7-flash-high">🔬 Gemini 3.7 Flash High (3.5s · Penalaran Tinggi)</option>
          <option value="ag/claude-opus-4-6-thinking">🕵️ Claude Opus 4.6 Thinking (Deep Tahqiq)</option>
        </select>
        <button class="btn btn-sm btn-primary" onclick="jalankanScanAuditGaleri()" id="btn-scan-audit-galeri" title="Pindai hadis galeri untuk mendeteksi teks terpotong atau kalimat pengantar bot AI">
          🔍 Pindai Kualitas
        </button>
        <button class="btn btn-sm btn-gold" onclick="bersihkanArtefakGaleriCepat()" id="btn-clean-artefak-galeri" title="Bersihkan kata pengantar bot ('Berikut terjemahan...', 'Saya akan...', dll) langsung di database tanpa memakan token">
          ⚡ Bersihkan Kata Pembuka AI
        </button>
      </div>
      <div id="galeri-audit-status-summary" style="font-size:12px; color:var(--mute); display:flex; align-items:center; gap:6px;">
        <span>Status mutu: <b style="color:var(--ink);">Belum dipindai</b></span>
      </div>
    </div>

    <!-- Kotak Temuan & Progres Audit AI -->
    <div id="galeri-audit-results-box" style="display:none; margin-top:10px; padding:10px 14px; background:#ffffff; border:1px solid var(--border); border-radius:8px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; gap:8px; font-size:12px; flex-wrap:wrap;" id="galeri-audit-chips">
          <!-- Dipopulasikan lewat JS -->
        </div>
        <div style="display:flex; gap:6px; align-items:center;">
          <button class="btn btn-sm" id="btn-perbaiki-semua-ai" onclick="mulaiBatchAutoAuditGaleri()" style="background:#059669; color:#fff; font-weight:700;">
            🤖 Perbaiki Temuan via AI Terpilih
          </button>
          <button class="btn btn-sm" id="btn-stop-audit-ai" onclick="hentikanBatchAutoAuditGaleri()" style="display:none; background:#dc2626; color:#fff;">
            ⏹ Hentikan
          </button>
        </div>
      </div>
      <!-- Progres Re-Audit Live -->
      <div id="galeri-audit-progress-wrap" style="display:none; margin-top:8px;">
        <div style="display:flex; justify-content:space-between; font-size:11.5px; margin-bottom:3px; color:var(--ink);">
          <span id="galeri-audit-progress-text">Memperbaiki Hadis...</span>
          <span id="galeri-audit-progress-percent" style="font-weight:700;">0%</span>
        </div>
        <div style="background:#e2e8f0; border-radius:4px; height:6px; overflow:hidden;">
          <div id="galeri-audit-progress-bar" style="width:0%; height:100%; background:#059669; transition:width 0.3s;"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- Filter & Search Toolbar -->
  <div style="padding:10px 20px; background:var(--card-bg); border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
    <div style="display:flex; gap:8px; align-items:center; flex:1; max-width:640px;">
      <input type="text" id="galeri-search-inp" placeholder="Cari hadis... (No ID, kata kunci matan, terjemahan)" style="flex:1; padding:6px 12px; font-size:13px; border-radius:6px; border:1px solid var(--border); background:var(--surface-subtle); color:var(--ink);" onkeydown="if(event.key==='Enter') muatGaleriAI(1)">
      <select id="galeri-filter-status" onchange="muatGaleriAI(1)" style="padding:6px 8px; font-size:12px; border-radius:6px; border:1px solid var(--border); background:var(--surface-subtle); color:var(--ink); width:155px;">
        <option value="all">Semua Hadis AI</option>
        <option value="need_audit">⚠️ Perlu Audit / Cacat</option>
        <option value="clean">✅ Bersih &amp; Lengkap</option>
      </select>
      <button class="btn btn-sm btn-primary" onclick="muatGaleriAI(1)">Cari</button>
      <button class="btn btn-sm" onclick="resetFilterGaleri()">Reset</button>
    </div>
    <div style="display:flex; align-items:center; gap:8px;">
      <span id="galeri-page-info" style="font-size:12px; color:var(--mute);">Hal 1 dari 1</span>
      <button class="btn btn-sm" id="btn-galeri-prev" onclick="navigasiGaleri(-1)">‹ Prev</button>
      <button class="btn btn-sm" id="btn-galeri-next" onclick="navigasiGaleri(1)">Next ›</button>
    </div>
  </div>

  <!-- Container Tabel Hasil -->
  <div style="padding:16px 20px; max-height:65vh; overflow-y:auto; background:var(--bg, #fafaf9);">
    <div id="galeri-loading" style="text-align:center; padding:30px; color:var(--mute); display:none;">
      <div>Memuat daftar hasil riset AI...</div>
    </div>
    <div id="galeri-container"></div>
  </div>

  <!-- Footer Modal -->
  <div style="padding:12px 20px; border-top:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background:var(--surface-subtle, #f8fafc);">
    <span style="font-size:11.5px; color:var(--mute);">Data tersimpan aman di database lokal <code>saung_master.db</code> (status: <code>terjemah_ai</code>) sebelum dipublikasikan ke etalase statis.</span>
    <button class="btn btn-sm btn-primary" onclick="dlg_galeri_ai.close()">Tutup</button>
  </div>
</dialog>

<script>

// THEME MANAGER (DARK / LIGHT MODE)
function updateThemeUI(isDark){
  const sunIcon = document.getElementById('icon-theme-sun');
  const moonIcon = document.getElementById('icon-theme-moon');
  const label = document.getElementById('label-theme');
  if(sunIcon && moonIcon && label){
    if(isDark){
      sunIcon.style.display = 'inline-block';
      moonIcon.style.display = 'none';
      label.textContent = 'Light Mode';
    } else {
      sunIcon.style.display = 'none';
      moonIcon.style.display = 'inline-block';
      label.textContent = 'Dark Mode';
    }
  }
}

function initTheme(){
  const isDark = document.documentElement.classList.contains('dark');
  updateThemeUI(isDark);
}

function toggleTheme(){
  const isDark = document.documentElement.classList.toggle('dark');
  try {
    localStorage.setItem('saung_theme', isDark ? 'dark' : 'light');
  } catch(e){}
  updateThemeUI(isDark);
}

function esc(s){
  if(s === null || s === undefined) return '';
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function parseInlineMarkdown(s){
  if(!s) return '';
  return s
    .replace(/\*\*(.*?)\*\*/g, '<strong class="fawaid-bold">$1</strong>')
    .replace(/(?<!\*)\*(?!\*)(.*?)(?<!\*)\*/g, '<em>$1</em>');
}

function formatFawaidHTML(rawFawaid, options = {}){
  if(!rawFawaid) return '';
  let text = '';
  
  if(Array.isArray(rawFawaid)){
    if(rawFawaid.length === 1 && typeof rawFawaid[0] === 'string'){
      text = rawFawaid[0].trim();
    } else {
      const isSimplePoints = rawFawaid.every(x => typeof x === 'string' && !x.trim().startsWith('##'));
      if(isSimplePoints){
        const list = options.preview ? rawFawaid.slice(0, 3) : rawFawaid;
        const items = list.map((pt, idx) => {
          const ptClean = parseInlineMarkdown(esc(pt.trim()));
          return `<div class="fawaid-point-row"><span class="fawaid-badge">${idx + 1}</span><div class="fawaid-point-content">${ptClean}</div></div>`;
        }).join('');
        return `<div class="fawaid-structured-wrap"><div class="fawaid-card-section"><div class="fawaid-points-list">${items}</div></div></div>`;
      }
      text = rawFawaid.join('\n\n');
    }
  } else {
    text = String(rawFawaid).trim();
  }

  if(text.startsWith('[') && text.endsWith(']')){
    try {
      const parsed = JSON.parse(text);
      if(Array.isArray(parsed)) return formatFawaidHTML(parsed, options);
    } catch(e){}
  }

  const rawSections = text.split(/^##\s+/m);
  const sections = [];
  for(let raw of rawSections){
    raw = raw.trim();
    if(!raw) continue;
    sections.push(raw);
  }

  if(sections.length === 0){
    return `<div class="fawaid-structured-wrap"><div class="fawaid-card-section"><div class="fawaid-para">${parseInlineMarkdown(esc(text))}</div></div></div>`;
  }

  const targetSections = options.preview ? sections.slice(0, 3) : sections;
  let htmlParts = [];
  for(const sec of targetSections){
    const lines = sec.split('\n');
    const titleLine = lines[0].trim();
    const content = lines.slice(1).join('\n').trim();

    let headerHtml = '';
    const mTitle = titleLine.match(/^(.*?)\s*\((.*?)\)$/);
    if(mTitle){
      headerHtml = `<div class="fawaid-sec-header"><span class="fawaid-sec-title">${esc(mTitle[1].trim())}</span> <span class="fawaid-sec-sub">(${esc(mTitle[2].trim())})</span></div>`;
    } else {
      headerHtml = `<div class="fawaid-sec-header"><span class="fawaid-sec-title">${esc(titleLine)}</span></div>`;
    }

    let bodyHtml = '';
    const rawItems = content.split(/^(?:(?:\d+[\.\)]|[\*\-•])\s+)/m);
    if(rawItems.length > 1){
      let count = 0;
      let points = [];
      for(let item of rawItems){
        item = item.trim();
        if(!item) continue;
        count++;
        if(options.preview && count > 2) break;
        const itemParsed = parseInlineMarkdown(esc(item));
        points.push(`<div class="fawaid-point-row"><span class="fawaid-badge">${count}</span><div class="fawaid-point-content">${itemParsed}</div></div>`);
      }
      bodyHtml = `<div class="fawaid-points-list">${points.join('')}</div>`;
    } else if(content) {
      const paras = content.split(/\n\n+/).filter(p => p.trim());
      const parasHtml = (options.preview ? paras.slice(0, 1) : paras).map(p => `<p class="fawaid-para">${parseInlineMarkdown(esc(p.trim()))}</p>`).join('');
      bodyHtml = `<div class="fawaid-body-plain">${parasHtml}</div>`;
    }

    htmlParts.push(`<div class="fawaid-card-section">${headerHtml}${bodyHtml}</div>`);
  }

  return `<div class="fawaid-structured-wrap">${htmlParts.join('')}</div>`;
}


let MAIN_TAB = 'ai';
let SUB_VERIF = 'grading';
let page = 1;
let target = null;
let aiModelsData = null;
let batchPollInterval = null;

let aiModelsList = [];
let aiWorkersConfig = {};
let latestResearchResults = {};
let currentResultTab = 'all';

function pindahNav(tab){
  MAIN_TAB = tab;
  document.querySelectorAll('.main-nav .nav-btn').forEach(b => b.classList.remove('active'));
  const activeBtn = document.getElementById('tabbtn-' + tab);
  if(activeBtn) activeBtn.classList.add('active');

  const pAudit = document.getElementById('panel-audit');
  const pAi = document.getElementById('panel-ai');
  const pBatch = document.getElementById('panel-batch');
  const pVerif = document.getElementById('panel-verif');
  const pOrchestra = document.getElementById('panel-orchestra');

  if(pAudit) pAudit.style.display = (tab === 'audit') ? 'block' : 'none';
  if(pAi) pAi.style.display = (tab === 'ai') ? 'block' : 'none';
  if(pBatch) pBatch.style.display = (tab === 'batch') ? 'block' : 'none';
  if(pVerif) pVerif.style.display = (tab === 'verif') ? 'block' : 'none';
  if(pOrchestra) pOrchestra.style.display = (tab === 'orchestra') ? 'block' : 'none';

  if(tab === 'audit'){
    pindahSubAudit('batch');
    muatAuditStats();
    muatModelAuditList();
  } else {
    if(typeof AUDIT_BATCH_INTERVAL !== 'undefined' && AUDIT_BATCH_INTERVAL){
      clearInterval(AUDIT_BATCH_INTERVAL);
      AUDIT_BATCH_INTERVAL = null;
    }
    if(typeof batchPollInterval !== 'undefined' && batchPollInterval){
      clearInterval(batchPollInterval);
      batchPollInterval = null;
    }
    if(tab === 'orchestra'){
      muatOrchestraStatus();
      muatOrchestraRecords(1);
      muatDaftarModelOrchestra();
      mulaiPollingOrchestra();
    } else {
      stopPollingOrchestra();
      if(tab === 'ai'){
        muatAIStudio();
      } else if(tab === 'batch'){
        muatBatchMonitor();
      } else if(tab === 'verif'){
        muat(1);
      }
    }
  }
}

// =============================================================================
// JAVASCRIPT ORKESTRASI 5 MAHASISWA AI TAKHRIJ
// =============================================================================
let ORCHESTRA_POLL_TIMER = null;
let ORCHESTRA_PAGE = 1;
let CURRENT_ORCH_DETAIL = null;
let ORCHESTRA_LIVE_MODELS = null;
let ORCHESTRA_MODEL_MODE = localStorage.getItem('orch_model_mode') || 'seragam';

const ORCHESTRA_DEFAULT_MODELS = {
  lughawi: "ag/claude-sonnet-4-6",
  mukharrij: "cbai/deepseek-v4.1-flash",
  rijali: "cbai/deepseek-v4.1-flash",
  musnid: "cbai/deepseek-v4.1-flash",
  syarih: "ag/claude-sonnet-4-6",
  muhaqqiq: "ag/claude-sonnet-4-6"
};

const ORCHESTRA_PRESETS = {
  rekomendasi: {
    lughawi: "ag/claude-sonnet-4-6",
    mukharrij: "cbai/deepseek-v4.1-flash",
    rijali: "cbai/deepseek-v4.1-flash",
    musnid: "cbai/deepseek-v4.1-flash",
    syarih: "ag/claude-sonnet-4-6",
    muhaqqiq: "ag/claude-sonnet-4-6"
  },
  deep: {
    lughawi: "ag/gemini-3.7-flash-high",
    mukharrij: "ag/gemini-3.7-flash-low",
    rijali: "cbai/deepseek-v4.1-flash",
    musnid: "cbai/deepseek-v4.1-flash",
    syarih: "ag/claude-sonnet-4-6",
    muhaqqiq: "ag/claude-opus-4-6-thinking"
  },
  hemat: {
    lughawi: "ag/gemini-3.7-flash-low",
    mukharrij: "cbai/deepseek-v4.1-flash",
    rijali: "cbai/deepseek-v4.1-flash",
    musnid: "cbai/deepseek-v4.1-flash",
    syarih: "ag/gemini-3.7-flash-low",
    muhaqqiq: "ag/claude-sonnet-4-6"
  }
};

function setOrchestraModelMode(mode){
  ORCHESTRA_MODEL_MODE = mode;
  localStorage.setItem('orch_model_mode', mode);

  const btnSeragam = document.getElementById('btn-mode-seragam');
  const btnKustom = document.getElementById('btn-mode-kustom');
  const wrapSeragam = document.getElementById('orch-wrap-seragam');
  const wrapKustom = document.getElementById('orch-wrap-kustom');

  if(mode === 'seragam'){
    if(btnSeragam){
      btnSeragam.style.background = 'var(--ink)';
      btnSeragam.style.color = '#ffffff';
      btnSeragam.style.fontWeight = '700';
    }
    if(btnKustom){
      btnKustom.style.background = 'transparent';
      btnKustom.style.color = 'var(--ink-secondary)';
      btnKustom.style.fontWeight = '600';
    }
    if(wrapSeragam) wrapSeragam.style.display = 'flex';
    if(wrapKustom) wrapKustom.style.display = 'none';

    document.querySelectorAll('.orch-card-model-preview').forEach(el => el.style.display = 'flex');
    document.querySelectorAll('.orch-card-model-custom').forEach(el => el.style.display = 'none');

    const gSel = document.getElementById('orch-global-model-select');
    if(gSel) gantiGlobalOrchestraModel(gSel.value);
  } else {
    if(btnSeragam){
      btnSeragam.style.background = 'transparent';
      btnSeragam.style.color = 'var(--ink-secondary)';
      btnSeragam.style.fontWeight = '600';
    }
    if(btnKustom){
      btnKustom.style.background = 'var(--ink)';
      btnKustom.style.color = '#ffffff';
      btnKustom.style.fontWeight = '700';
    }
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
    rekomendasi: 'Presisi Standar (Sonnet + DeepSeek)',
    deep: 'Deep Reasoning Turats (Claude Opus + Gemini)',
    hemat: 'Hemat & Cepat (Flash Low)'
  };
  alert('Template ' + (labelMap[presetKey] || presetKey) + ' berhasil diterapkan ke 6 AI worker!');
}

function renderOrchestraModelOptions(modelsData){
  const topRecommended = [
    { id: "ag/claude-sonnet-4-6", name: "Claude Sonnet 4.6 (Anthropic · Sangat Teliti & Presisi)" },
    { id: "cbai/deepseek-v4.1-flash", name: "DeepSeek V4.1 Flash (CodeBuddy · Super Cepat)" },
    { id: "ag/gemini-3.7-flash-high", name: "Gemini 3.7 Flash High (Google · High Reasoning)" },
    { id: "ag/gemini-3.7-flash-low", name: "Gemini 3.7 Flash Low (Google · Cepat & Ringan)" },
    { id: "ag/claude-opus-4-6-thinking", name: "Claude Opus 4.6 Thinking (Anthropic · Deep Audit)" },
    { id: "ag/gemini-3.8-flash-high", name: "Gemini 3.8 Flash High (Google · Generasi Terbaru)" }
  ];

  let html = '<optgroup label="🌟 Rekomendasi Teruji (Fast & Accurate)">';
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

  // 1. Render dropdown model seragam (Global)
  const gSel = document.getElementById('orch-global-model-select');
  if(gSel){
    const prevGlobal = gSel.value || localStorage.getItem('orch_global_model') || "ag/claude-sonnet-4-6";
    gSel.innerHTML = html;
    gSel.value = prevGlobal;
    gantiGlobalOrchestraModel(prevGlobal);
  }

  // 2. Render dropdown per-worker (Kustom)
  const workers = ['lughawi', 'mukharrij', 'rijali', 'musnid', 'syarih', 'muhaqqiq'];
  for(const wid of workers){
    const sel = document.getElementById('orch-model-' + wid);
    if(sel){
      const prevVal = sel.value || localStorage.getItem('orch_model_' + wid) || ORCHESTRA_DEFAULT_MODELS[wid];
      sel.innerHTML = html;
      sel.value = prevVal;
      sel.onchange = function(){
        localStorage.setItem('orch_model_' + wid, this.value);
      };
    }
  }

  // 3. Sinkronisasi mode tampilan
  setOrchestraModelMode(ORCHESTRA_MODEL_MODE);
}

function muatDaftarModelOrchestra(forceRefresh = false){
  const badge = document.getElementById('orch-model-count-badge');

  if(!ORCHESTRA_LIVE_MODELS){
    try {
      const cached = localStorage.getItem('saung_models_cache');
      if(cached) {
        ORCHESTRA_LIVE_MODELS = JSON.parse(cached);
      }
    } catch(e){}
  }

  if(ORCHESTRA_LIVE_MODELS && ORCHESTRA_LIVE_MODELS.total){
    renderOrchestraModelOptions(ORCHESTRA_LIVE_MODELS);
    if(badge){
      badge.textContent = `${ORCHESTRA_LIVE_MODELS.total} Model 9Router Aktif`;
      badge.className = 'badge-status ok';
    }
    if(!forceRefresh) return;
  } else {
    if(badge) badge.textContent = 'Memuat model 9Router...';
    renderOrchestraModelOptions(null);
  }

  fetch('/api/ai_models' + (forceRefresh ? '?refresh=1' : ''))
    .then(r => r.json())
    .then(data => {
      if(data.ok){
        ORCHESTRA_LIVE_MODELS = data;
        try { localStorage.setItem('saung_models_cache', JSON.stringify(data)); } catch(e){}
        renderOrchestraModelOptions(data);
        if(badge){
          badge.textContent = `${data.total} Model 9Router Aktif`;
          badge.className = 'badge-status ok';
        }
      }
    })
    .catch(e => {
      console.error('Error fetching models for orchestra:', e);
      if(badge) badge.textContent = 'Mode Rekomendasi Siap';
    });
}

let ORCHESTRA_NEXT_ID = 1;
let ORCHESTRA_LAST_STORED_ID = 0;
let ORCHESTRA_WAS_RUNNING = false;
let AUTO_ADVANCE_TIMER = null;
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
    hint.textContent = `📖 ${kObj.nama} · Silakan isi nomor`;
    return;
  }

  hint.textContent = `📖 ${kObj.nama} No. ${val}`;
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

      // Update counter
      const elCounter = document.getElementById('orchestra-stored-counter');
      if(elCounter) elCounter.textContent = `${totalStored.toLocaleString('id-ID')} Hadis Terkompilasi`;

      // Update control buttons & progress
      const btnStart = document.getElementById('btn-start-orchestra');
      const btnStop = document.getElementById('btn-stop-orchestra');
      const pWrap = document.getElementById('orchestra-progress-wrap');
      const pBar = document.getElementById('orchestra-progress-bar');
      const pPct = document.getElementById('orchestra-progress-pct');
      const pLabel = document.getElementById('orchestra-progress-label');

      if(btnStart) btnStart.disabled = !!s.is_running;
      if(btnStop) btnStop.disabled = !s.is_running;

      if(s.is_running){
        if(pWrap) pWrap.style.display = 'block';
        if(pBar) pBar.style.width = (s.progress_pct || 0) + '%';
        if(pPct) pPct.textContent = (s.progress_pct || 0) + '%';
        if(pLabel) pLabel.textContent = `Meneliti Hadis #${s.current_hadis_id || '...'} (Step ${s.current_step || 1}/6: ${s.current_worker || '...'})`;
      } else {
        if(pWrap && s.progress_pct >= 100) {
          if(pBar) pBar.style.width = '100%';
          if(pPct) pPct.textContent = '100%';
          if(pLabel) pLabel.textContent = 'Batch selesai!';
        } else if(pWrap) {
          pWrap.style.display = 'none';
        }
      }

      // Update status 6 kartu worker
      const workers = s.active_workers_status || {};
      for(const [wid, winfo] of Object.entries(workers)){
        const pill = document.getElementById(`orchestra-pill-${wid}`);
        if(pill){
          if(winfo.status === 'running'){
            pill.style.background = 'rgba(16, 185, 129, 0.15)';
            pill.style.color = '#047857';
            pill.innerHTML = '<span class="status-dot pulse-live" style="background:#10b981;"></span> Sedang Bekerja...';
          } else if(winfo.status === 'done'){
            pill.style.background = 'rgba(59, 130, 246, 0.12)';
            pill.style.color = '#1d4ed8';
            pill.innerHTML = `<span class="status-dot" style="background:#2563eb;"></span> Selesai (${winfo.took}s)`;
          } else {
            pill.style.background = 'var(--surface-subtle)';
            pill.style.color = 'var(--mute)';
            pill.innerHTML = '<span class="status-dot"></span> Standby';
          }
        }
      }

      // Terminal logs
      const tBox = document.getElementById('orchestra-terminal-box');
      if(tBox && s.recent_logs && s.recent_logs.length > 0){
        tBox.textContent = s.recent_logs.join('\n');
        tBox.scrollTop = tBox.scrollHeight;
      }

      // Auto-refresh tabel arsip jika batch baru saja selesai
      if(ORCHESTRA_WAS_RUNNING && !s.is_running){
        muatOrchestraRecords(ORCHESTRA_PAGE);
      }

      ORCHESTRA_WAS_RUNNING = !!s.is_running;
    })
    .catch(e => console.error('Error poll orchestra status:', e));
}

function mulaiOrkestra(){
  const selKitab = (document.getElementById('orch-select-kitab') || {}).value || 'bukhari';
  let numVal = (document.getElementById('orchestra-input-book-no') || {}).value || '';
  if(!numVal.trim()){
    setNextBookCount(5);
    numVal = (document.getElementById('orchestra-input-book-no') || {}).value || '';
  }

  let startNo = 1;
  let count = 5;
  if(numVal.includes('-')){
    const parts = numVal.split('-');
    startNo = parseInt(parts[0].trim()) || 1;
    const endNo = parseInt(parts[1].trim()) || startNo;
    count = Math.max(1, endNo - startNo + 1);
  } else if(numVal.trim()){
    startNo = parseInt(numVal.trim()) || 1;
    count = 1;
  }

  let customModels = {};
  if(ORCHESTRA_MODEL_MODE === 'seragam'){
    const gModel = (document.getElementById('orch-global-model-select') || {}).value || 'ag/claude-sonnet-4-6';
    customModels = {
      lughawi: gModel,
      mukharrij: gModel,
      rijali: gModel,
      musnid: gModel,
      syarih: gModel,
      muhaqqiq: gModel
    };
  } else {
    customModels = {
      lughawi: (document.getElementById('orch-model-lughawi') || {}).value || '',
      mukharrij: (document.getElementById('orch-model-mukharrij') || {}).value || '',
      rijali: (document.getElementById('orch-model-rijali') || {}).value || '',
      musnid: (document.getElementById('orch-model-musnid') || {}).value || '',
      syarih: (document.getElementById('orch-model-syarih') || {}).value || '',
      muhaqqiq: (document.getElementById('orch-model-muhaqqiq') || {}).value || '',
    };
  }

  const cbAuto = document.getElementById('orch-auto-advance');
  const autoAdv = !!(cbAuto && cbAuto.checked);

  fetch('/api/orchestra/start', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      kitab: selKitab,
      book_start_no: startNo,
      book_count: count,
      models: customModels,
      auto_advance: autoAdv
    })
  })
  .then(r => r.json())
  .then(d => {
    if(d.ok){
      muatOrchestraStatus();
      mulaiPollingOrchestra();
    } else {
      alert('Gagal memulai orkestrasi: ' + (d.error || d.message));
    }
  })
  .catch(e => alert('Error koneksi ke server: ' + e));
}

function hentikanOrkestra(){
  if(AUTO_ADVANCE_TIMER){
    clearTimeout(AUTO_ADVANCE_TIMER);
    AUTO_ADVANCE_TIMER = null;
  }
  const cbAuto = document.getElementById('orch-auto-advance');
  if(cbAuto) cbAuto.checked = false;

  fetch('/api/orchestra/stop', { method: 'POST' })
    .then(r => r.json())
    .then(d => {
      alert(d.message || 'Sinyal berhenti terkirim.');
      muatOrchestraStatus();
    })
    .catch(e => alert('Error: ' + e));
}

function muatOrchestraRecords(p = 1){
  if(p < 1) p = 1;
  ORCHESTRA_PAGE = p;
  const q = (document.getElementById('orchestra-search-records') || {}).value || '';
  const kFilter = (document.getElementById('orch-filter-kitab') || {}).value || 'all';
  const sSort = (document.getElementById('orch-sort-records') || {}).value || 'kitab_no';
  const tbody = document.getElementById('orchestra-records-tbody');
  const mCards = document.getElementById('orchestra-records-mobile-cards');
  const pInfo = document.getElementById('orchestra-pager-info');
  const btnPrev = document.getElementById('btn-orch-prev');
  const btnNext = document.getElementById('btn-orch-next');

  if(tbody) tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:1.5rem; color:var(--mute);">Memuat arsip hasil riset...</td></tr>';
  if(mCards) mCards.innerHTML = '<div style="text-align:center; padding:1.5rem; color:var(--mute);">Memuat arsip hasil riset...</div>';

  const ctrl = new AbortController();
  const tid = setTimeout(() => ctrl.abort(), 8000);

  fetch(`/api/orchestra/records?page=${ORCHESTRA_PAGE}&limit=15&q=${encodeURIComponent(q)}&kitab=${encodeURIComponent(kFilter)}&sort=${encodeURIComponent(sSort)}`, { signal: ctrl.signal })
    .then(r => r.json())
    .then(d => {
      clearTimeout(tid);
      if(!d.ok || !d.items || d.items.length === 0){
        const emptyMsg = 'Belum ada data riset orkestra yang tersimpan sesuai filter. Pilih nomor hadis di atas dan klik Mulai Riset.';
        if(tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:2rem; color:var(--mute);">${emptyMsg}</td></tr>`;
        if(mCards) mCards.innerHTML = `<div style="text-align:center; padding:2rem; color:var(--mute); background:#ffffff; border-radius:8px; border:1px solid var(--border);">${emptyMsg}</div>`;
        if(pInfo) pInfo.textContent = '0 Hadis';
        if(btnPrev) btnPrev.disabled = true;
        if(btnNext) btnNext.disabled = true;
        return;
      }

      if(pInfo) pInfo.textContent = `Menampilkan ${d.items.length} dari ${d.total} hadis · Hal ${d.page}`;
      if(btnPrev) btnPrev.disabled = (d.page <= 1);
      if(btnNext) btnNext.disabled = (d.page * d.limit >= d.total);

      let htmlDesktop = '';
      let htmlMobile = '';
      for(const it of d.items){
        // Row Desktop Table
        htmlDesktop += `
          <tr style="border-bottom:1px solid var(--border);">
            <td style="padding:10px; font-weight:800; color:var(--ink);">#${it.hadis_id}</td>
            <td style="padding:10px; font-weight:700; color:var(--ink); white-space:nowrap;">
              ${esc(it.kitab)} No. ${it.no}
              ${it.syarah_kitab && it.syarah_kitab !== '-' ? `<div style="font-size:10.5px; color:#be185d; font-weight:600; margin-top:2px; max-width:180px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(it.syarah_kitab)}">📖 ${esc(it.syarah_kitab)}</div>` : ''}
            </td>
            <td style="padding:10px; color:var(--ink-secondary); max-width:280px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(it.terjemah_singkat)}</td>
            <td style="padding:10px; white-space:nowrap;"><span style="background:rgba(245, 158, 11, 0.15); color:#b45309; padding:2px 7px; border-radius:4px; font-weight:700; font-size:11.5px;">${esc(it.madar)}</span></td>
            <td style="padding:10px; white-space:nowrap;">
              <span style="background:rgba(124, 58, 237, 0.12); color:#6d28d9; padding:2px 7px; border-radius:4px; font-weight:700; font-size:11.5px;">${it.mukhrij_count} Kitab</span>
              ${it.rijal_count ? `<span style="background:rgba(2, 132, 199, 0.12); color:#0369a1; padding:2px 6px; border-radius:4px; font-weight:700; font-size:11px; margin-left:4px;" title="Perawi sanad terverifikasi">${it.rijal_count} Rawi</span>` : ''}
            </td>
            <td style="padding:10px; white-space:nowrap;"><span style="background:rgba(16, 185, 129, 0.15); color:#047857; padding:2px 7px; border-radius:4px; font-weight:700; font-size:11.5px;">${esc(it.status_hukum)}</span></td>
            <td style="padding:10px; text-align:center; white-space:nowrap;">
              <button type="button" class="btn btn-sm" onclick="inspeksiOrchestraDetail(${it.hadis_id})" style="font-size:11px; padding:4px 8px; margin-right:4px;">👁 Detail</button>
              <button type="button" class="btn btn-sm" onclick="terapkanOrkestraKeMaster(${it.hadis_id})" style="font-size:11px; padding:4px 8px; background:#059669; color:#fff; border-color:#059669; margin-right:4px;" title="Terapkan ke saung_master.db">⚡ Sync</button>
              <button type="button" class="btn btn-sm" onclick="hapusOrchestraRecord(${it.hadis_id})" style="font-size:11px; padding:4px 7px; color:#dc2626; border-color:#fca5a5; background:transparent;" title="Hapus hadis ini dari arsip riset">🗑</button>
            </td>
          </tr>
        `;

        // Card Responsive Mobile (Bebas teks menjulur)
        htmlMobile += `
          <div class="orch-archive-card">
            <div class="orch-card-top-row">
              <div class="orch-card-title-group">
                <span class="orch-card-id">#${it.hadis_id}</span>
                <span class="orch-card-book">${esc(it.kitab)} No. ${it.no}</span>
              </div>
              <span class="orch-card-badge" style="background:rgba(16, 185, 129, 0.15); color:#047857;">${esc(it.status_hukum)}</span>
            </div>

            <div class="orch-card-text">
              ${esc(it.terjemah_singkat)}
            </div>

            <div class="orch-card-meta-row">
              <span class="orch-card-badge" style="background:rgba(245, 158, 11, 0.12); color:#b45309;">
                🏛 Poros: <b>${esc(it.madar)}</b>
              </span>
              <span class="orch-card-badge" style="background:rgba(124, 58, 237, 0.1); color:#6d28d9;">
                📚 ${it.mukhrij_count} Kitab Induk
              </span>
              ${it.rijal_count ? `<span class="orch-card-badge" style="background:rgba(2, 132, 199, 0.1); color:#0369a1;">👥 ${it.rijal_count} Rawi</span>` : ''}
              ${it.syarah_kitab && it.syarah_kitab !== '-' ? `<span class="orch-card-badge" style="background:#fdf2f8; color:#be185d;">📖 ${esc(it.syarah_kitab)}</span>` : ''}
            </div>

            <div class="orch-card-actions">
              <button type="button" class="btn btn-sm" onclick="inspeksiOrchestraDetail(${it.hadis_id})" style="flex:1; font-size:12px; padding:8px 10px; font-weight:700; justify-content:center; display:inline-flex; align-items:center; gap:5px;">
                👁 Buka Hasil Riset
              </button>
              <button type="button" class="btn btn-sm" onclick="terapkanOrkestraKeMaster(${it.hadis_id})" style="font-size:12px; padding:8px 12px; background:#059669; color:#fff; border-color:#059669; font-weight:700;" title="Terapkan ke saung_master.db">
                ⚡ Sync
              </button>
              <button type="button" class="btn btn-sm" onclick="hapusOrchestraRecord(${it.hadis_id})" style="font-size:12px; padding:8px 10px; color:#dc2626; border-color:#fca5a5; background:transparent; font-weight:700;" title="Hapus dari arsip riset">
                🗑
              </button>
            </div>
          </div>
        `;
      }

      if(tbody) tbody.innerHTML = htmlDesktop;
      if(mCards) mCards.innerHTML = htmlMobile;
    })
    .catch(e => {
      clearTimeout(tid);
      const errMsg = `Gagal memuat arsip (${e.name === 'AbortError' ? 'Koneksi timeout' : e.message}). Silakan klik tombol Segarkan.`;
      if(tbody) tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:red; padding:1rem;">${errMsg}</td></tr>`;
      if(mCards) mCards.innerHTML = `<div style="text-align:center; color:red; padding:1rem;">${errMsg}</div>`;
    });
}

function hapusOrchestraRecord(hid){
  if(!confirm(`Hapus hasil riset Hadis #${hid} dari file arsip? Tindakan ini tidak dapat dibatalkan.`)) return;
  fetch('/api/orchestra/delete', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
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
  if(!confirm('Rapikan seluruh susunan arsip hasil riset?\n\nSistem akan:\n1. Mengurutkan arsip secara kanonis (Bukhari -> Muslim -> Tirmidzi dst).\n2. Menyelaraskan nama kitab & nomor hadis dengan database master.\n3. Menata ulang urutan data agar tidak acak-acakan.')) return;
  
  fetch('/api/orchestra/cleanup', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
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

function gantiHalOrchestra(delta){
  muatOrchestraRecords(ORCHESTRA_PAGE + delta);
}

function inspeksiOrchestraDetail(hid){
  const dlg = document.getElementById('dlg-orchestra-detail');
  const mTitle = document.getElementById('orch-modal-title');
  const mBody = document.getElementById('orch-modal-body');
  const btnApply = document.getElementById('btn-orch-modal-apply');

  if(mTitle) mTitle.textContent = `Memuat detail Hadis #${hid}...`;
  if(mBody) mBody.innerHTML = '<div style="text-align:center; padding:2rem; color:var(--mute);">Mengambil data hasil riset 6 dewan pakar hadis...</div>';
  if(dlg) dlg.showModal();

  fetch(`/api/orchestra/record_detail?id=${hid}`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok || !d.record){
        if(mBody) mBody.innerHTML = `<div style="color:red; text-align:center;">${d.error || 'Data tidak ditemukan'}</div>`;
        return;
      }
      CURRENT_ORCH_DETAIL = d.record;
      if(mTitle) mTitle.textContent = `Hadis #${hid} · ${CURRENT_ORCH_DETAIL.kitab} No. ${CURRENT_ORCH_DETAIL.no}`;
      if(btnApply) btnApply.onclick = () => { terapkanOrkestraKeMaster(hid); dlg.close(); };
      
      const btnLughah = document.getElementById('step-btn-lughah');
      switchOrchModalTab('lughah', btnLughah);
    })
    .catch(e => {
      if(mBody) mBody.innerHTML = `<div style="color:red; text-align:center;">Gagal mengambil data: ${e}</div>`;
    });
}

function switchOrchModalTab(tab, btn){
  document.querySelectorAll('#dlg-orchestra-detail .orch-step-item').forEach(b => b.classList.remove('active'));
  if(btn) {
    btn.classList.add('active');
  } else {
    const el = document.getElementById('step-btn-' + tab);
    if(el) el.classList.add('active');
  }
  renderOrchModalContent(tab);
}

function renderOrchModalContent(tab){
  const mBody = document.getElementById('orch-modal-body');
  if(!mBody || !CURRENT_ORCH_DETAIL) return;

  const rec = CURRENT_ORCH_DETAIL;
  let html = '';

  if(tab === 'lughah'){
    const l = rec.lughah || {};
    html = `
      <!-- Matan Arab Asli -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:16px; margin-bottom:12px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:8px;">Matan Arab Asli (Rasm Utsmani)</div>
        <div class="arabic" style="font-size:20px; line-height:1.9; color:#0f172a;" dir="rtl">${rec.matan_ar || ''}</div>
      </div>

      <!-- Terjemahan Presisi -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:16px; margin-bottom:12px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Terjemahan Presisi Gramatikal (Al-Lughawī)</div>
        <div style="font-size:13.5px; font-weight:500; line-height:1.65; color:#1e293b;">${esc(l.terjemah_presisi || '-')}</div>
      </div>

      <!-- Analisis Nahwu & I'rab -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:12px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Analisis Tarkib Nahwu &amp; I'rab:</div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:12px 14px; font-size:12.5px; color:#334155; line-height:1.65;">${esc(l.analisis_nahwu || '-')}</div>
      </div>

      <!-- Wazan Shorof & Mufrodat Kunci -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:10px;">Wazan Shorof &amp; Mufrodat Kunci:</div>
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:10px;">
          ${((l.mufrodat_kunci && l.mufrodat_kunci.length > 0) ? l.mufrodat_kunci : (l.wazan_shorof || [])).map(m => `
            <div style="border:1px solid var(--border); border-radius:6px; padding:10px 12px; background:#f8fafc;">
              <div class="arabic" style="font-size:15px; font-weight:700; color:#0f172a;" dir="rtl">${esc(m.istilah_ar || m.lafaz || '')}</div>
              <div style="font-size:11.5px; color:#334155; font-weight:600; font-family:ui-monospace, monospace; margin-top:2px;">${esc(m.transliterasi || m.wazan || '')}</div>
              <div style="font-size:12px; color:#64748b; margin-top:4px; line-height:1.45;">${esc(m.makna_syar_i || m.makna_gramatikal || '')}</div>
            </div>
          `).join('') || '<div style="color:var(--mute); font-size:12px;">Tercakup dalam uraian analisis nahwu di atas.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'takhrij'){
    const t = rec.takhrij || {};
    const kList = t.katalog_mukhrij || [];
    const mutabaat = t.mutabaat || [];
    const syawahid = t.syawahid || [];
    html = `
      <!-- Daftar Mukhrij (Clean Architectural Cards, No Rainbow Left Borders) -->
      <div style="margin-bottom:16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <h4 style="margin:0; font-size:13px; font-weight:700; color:var(--ink);">Daftar Mukhrij di Kutubut Tis'ah (${kList.length} Kitab):</h4>
        </div>
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:8px;">
          ${kList.map(k => `
            <div style="border:1px solid var(--border); border-radius:6px; padding:10px 12px; background:#ffffff;">
              <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
                <div style="font-weight:700; font-size:13px; color:var(--ink);">${esc(k.kitab)}</div>
                <span style="font-size:11px; font-weight:700; font-family:ui-monospace, monospace; background:#f1f5f9; color:#334155; padding:2px 7px; border-radius:4px; border:1px solid #e2e8f0; white-space:nowrap;">No. ${k.no}</span>
              </div>
              <div style="font-size:11.5px; color:#64748b; margin-top:4px; line-height:1.4;">${esc(k.bab ? 'Bab: ' + k.bab : '-')}</div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Jalur Mutaba'at -->
      <div style="margin-bottom:16px;">
        <h4 style="margin:0 0 10px; font-size:13px; font-weight:700; color:var(--ink);">Jalur Mutāba'āt (${mutabaat.length} Riwayat Pendukung Guru):</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(mutabaat.length > 0) ? mutabaat.map(m => `
            <div style="background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:10px 14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
              <div style="display:flex; align-items:center; gap:8px; font-size:12.5px;">
                <span style="font-weight:700; color:var(--ink);">${esc(m.perawi_murid || '-')}</span>
                <span style="color:#94a3b8; font-size:11.5px;">➔ periwayatan dari</span>
                <span style="font-weight:600; color:#1e293b; background:#f8fafc; padding:2px 8px; border-radius:4px; border:1px solid #e2e8f0;">${esc(m.guru_poros || '-')}</span>
              </div>
              <span style="font-size:11px; font-weight:700; padding:2px 8px; border-radius:4px; background:#f1f5f9; color:#475569; border:1px solid #cbd5e1;">
                ${esc(m.jenis || 'Mutāba\'ah')}
              </span>
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Tidak ada mutāba\'ah khusus yang teridentifikasi.</div>'}
        </div>
      </div>

      <!-- Jalur Syawahid -->
      <div>
        <h4 style="margin:0 0 10px; font-size:13px; font-weight:700; color:var(--ink);">Jalur Syawāhid (${syawahid.length} Riwayat Penguat Sahabat Lain):</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(syawahid.length > 0) ? syawahid.map(s => `
            <div style="background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:12px 14px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; flex-wrap:wrap; gap:6px;">
                <span style="font-weight:700; font-size:13px; color:var(--ink);">${esc(s.sahabat || '-')}</span>
                <span style="font-size:10.5px; font-weight:600; background:#f1f5f9; color:#475569; padding:2px 8px; border-radius:4px; border:1px solid #e2e8f0;">Syāhid Semakna</span>
              </div>
              <div style="font-size:11.5px; color:#64748b; margin-bottom:6px;">
                <strong>Kitab Rujukan:</strong> ${esc(s.kitab_rujukan || '-')}
              </div>
              <div style="font-size:12px; color:#334155; line-height:1.55; background:#f8fafc; padding:8px 10px; border-radius:4px; border:1px solid #e2e8f0;">
                ${esc(s.ringkasan_makna || '-')}
              </div>
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Tidak ada syawāhid riwayat sahabat lain.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'rijal'){
    const r = rec.rijal || {};
    const pList = r.daftar_perawi || [];
    const ringkasan = r.ringkasan_kualitas_sanad || '';
    html = `
      <!-- Ringkasan Mutu Sanad -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
          <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">Ringkasan Mutu Sanad &amp; Ketersambungan (Ittiṣāl)</div>
          <span style="font-size:11px; font-weight:700; background:#f1f5f9; color:#334155; padding:2px 8px; border-radius:4px; font-family:ui-monospace, monospace; border:1px solid #e2e8f0;">${pList.length} Perawi Teridentifikasi</span>
        </div>
        <div style="font-size:12.5px; color:#334155; line-height:1.6;">
          ${esc(ringkasan || 'Seluruh perawi dalam sanad ini telah diteliti thabaqah dan kredibilitasnya.')}
        </div>
      </div>

      <h4 style="margin:0 0 10px; font-size:13px; font-weight:700; color:var(--ink);">
        Daftar Perawi Sanad &amp; Derajat Jarḥ wa Ta'dīl (Taqrīb Ibn Ḥajar &amp; al-Kāshif al-Dhahabī):
      </h4>

      <!-- List Perawi (Clean Cards, No Artificial Side Borders) -->
      <div style="display:flex; flex-direction:column; gap:8px;">
        ${(pList.length > 0) ? pList.map((p, idx) => `
          <div style="background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:12px 14px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
              <div style="display:flex; align-items:center; gap:10px;">
                <span style="width:24px; height:24px; border-radius:50%; background:#f1f5f9; color:#475569; font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; font-family:ui-monospace, monospace; border:1px solid #e2e8f0;">${p.urutan || (idx+1)}</span>
                <div>
                  <div style="font-size:13.5px; font-weight:700; color:var(--ink); display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                    <span>${esc(p.nama_translit || '-')}</span>
                    ${p.nama_ar ? `<span class="arabic" style="font-size:14.5px; color:#475569; font-weight:600;" dir="rtl">${esc(p.nama_ar)}</span>` : ''}
                  </div>
                  <div style="font-size:11px; color:#64748b; margin-top:2px;">
                    ${esc(p.kunyah_nisbah ? p.kunyah_nisbah + ' · ' : '')}<span>${esc(p.thabaqah || '-')}</span>
                  </div>
                </div>
              </div>
              <div style="text-align:right;">
                <span style="font-size:11px; font-weight:700; padding:2px 8px; border-radius:4px; background:#f8fafc; color:#1e293b; border:1px solid #cbd5e1;">
                  ${esc(p.status_kredibilitas || 'Tsiqah')}
                </span>
                ${p.wilayah_wafat ? `<div style="font-size:10.5px; color:#94a3b8; margin-top:2px; font-family:ui-monospace, monospace;">${esc(p.wilayah_wafat)}</div>` : ''}
              </div>
            </div>

            <div style="margin-top:8px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:5px; padding:8px 10px; font-size:12px; line-height:1.55; color:#334155;">
              <strong style="color:#0f172a; margin-right:4px;">Vonis Jarḥ wa Ta'dīl:</strong>
              ${esc(p.penilaian_jarh_tadil || 'Tsiqah menurut jumhur ulama kritikus hadis.')}
            </div>
          </div>
        `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Data biografi perawi belum selesai dipetakan oleh An-Nāqid.</div>'}
      </div>
    `;
  } else if(tab === 'sanad'){
    const s = rec.sanad || {};
    const madar = s.madar_sanad || {};
    const rantai = s.rantai_jalur_utama || [];
    const jalurSingkat = s.jalur_transmisi_singkat || '';
    const pohon = s.pohon_sanad || {};
    const cabang = pohon.cabang_jalur || [];

    html = `
      <!-- Madar Poros (Clean Card, No Rainbow/Yellow Background) -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
          <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">Titik Temu Poros (Madār al-Ḥadīts Sejati)</div>
          <span style="font-size:11px; font-weight:700; background:#f1f5f9; color:#334155; padding:2px 8px; border-radius:4px; border:1px solid #e2e8f0;">${esc(madar.status_keaslian || 'Madār Ṣaḥīḥ')}</span>
        </div>
        <div style="font-size:15px; font-weight:800; color:var(--ink); margin-top:2px;">
          ${esc(madar.nama_madar || '-')} 
          ${madar.nama_ar ? `<span class="arabic" style="font-size:15px; margin-left:6px; color:#475569;" dir="rtl">${esc(madar.nama_ar)}</span>` : ''}
        </div>
        <div style="font-size:11.5px; color:#64748b; margin-top:3px;">Generasi: ${esc(madar.thabaqah || '-')} · Wilayah: ${esc(madar.wilayah || '-')}</div>
        <div style="font-size:12.5px; color:#334155; margin-top:10px; line-height:1.6; background:#f8fafc; border:1px solid #e2e8f0; padding:10px 12px; border-radius:6px;">
          ${esc(madar.alasan_ilmiah || '-')}
        </div>
      </div>

      ${jalurSingkat ? `
        <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:12px 14px; margin-bottom:14px;">
          <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px;">Skema Alur Transmisi:</div>
          <div style="font-size:12.5px; font-weight:600; color:var(--ink); line-height:1.6;">${esc(jalurSingkat)}</div>
        </div>
      ` : ''}

      <!-- Visualisasi Bahan Pohon Sanad (Tasyjir as-Sanad) -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
          <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">🌲 Bahan Struktur Pohon Sanad (Tasyjīr as-Sanad)</div>
          <span style="font-size:10.5px; font-weight:600; background:#f1f5f9; color:#475569; padding:2px 8px; border-radius:4px; border:1px solid #e2e8f0;">Siap Visualisasi Silsilah</span>
        </div>
        
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(cabang.length > 0) ? cabang.map((cb, idx) => `
            <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:10px 12px; font-size:12px;">
              <div style="font-weight:700; color:#0f172a; margin-bottom:4px;">Cabang ${idx+1}: ${esc(cb.kitab || '-')}</div>
              <div style="color:#475569; line-height:1.6; font-family:ui-monospace, monospace; font-size:11.5px;">
                ${(cb.jalur_dari_madar || []).map(p => esc(p)).join(' ➔ ')}
              </div>
            </div>
          `).join('') : `
            <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:10px 12px; font-size:12px; color:#475569; line-height:1.6;">
              <strong style="color:#0f172a;">Jalur Rantai Utama Pohon Sanad:</strong><br>
              <div style="font-family:ui-monospace, monospace; font-size:11.5px; margin-top:4px;">
                ${(rantai.length > 0) ? rantai.map(r => esc(r.nama || '')).join(' ➔ ') : 'Jalur transmisi sanad utama.'}
              </div>
            </div>
          `}
        </div>
      </div>

      <div>
        <h4 style="margin:0 0 8px; font-size:13px; font-weight:700; color:var(--ink);">Tingkatan Transmisi Perawi (${rantai.length} Level):</h4>
        <div style="display:flex; flex-direction:column; gap:6px;">
          ${(rantai.length > 0) ? rantai.map((r, i) => `
            <div style="display:flex; align-items:center; gap:10px; background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:8px 12px;">
              <span style="width:22px; height:22px; border-radius:50%; background:#f1f5f9; color:#475569; font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; border:1px solid #e2e8f0;">${i+1}</span>
              <div style="flex:1;">
                <div style="font-size:12.5px; font-weight:700; color:var(--ink);">${esc(r.nama || '')}</div>
                <div style="font-size:11px; color:#64748b;">${esc(r.thabaqah || '')}</div>
              </div>
              ${String(r.thabaqah || '').toLowerCase().includes('madar') || String(r.nama || '').includes(madar.nama_madar || '---') ? '<span style="font-size:10px; font-weight:700; background:#f1f5f9; color:#1e293b; padding:2px 7px; border-radius:4px; border:1px solid #cbd5e1;">SIMPUL MADAR</span>' : ''}
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Data rantai jalur utama belum dikonfigurasi.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'syarah'){
    const sy = rec.syarah_fawaid || {};
    const ks = sy.kitab_syarah_utama || {};
    const fFiqih = sy.fawaid_fiqhiyyah || [];
    const fTarbiyah = sy.fawaid_tarbawiyyah || [];
    const platf = ks.platform_sumber || (String(ks.jilid_halaman||'').includes('Dorar') ? 'Dorar.net' : String(ks.jilid_halaman||'').includes('Alminasa') ? 'Alminasa.ai' : String(ks.jilid_halaman||'').includes('Syāmilah') ? 'Maktabah Syāmilah' : 'Turāts Digital');
    html = `
      <!-- Kitab Syarah Mu'tamad Utama (Multi-Platform: Web Dorar.net, Alminasa.ai, Maktabah Syamilah) -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:16px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
          <div>
            <div style="display:flex; align-items:center; gap:6px;">
              <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">Kitab Syarah Mu'tamad Utama</div>
              <span style="font-size:10px; font-weight:700; background:#f1f5f9; color:#334155; padding:1px 6px; border-radius:4px; border:1px solid #e2e8f0;">${esc(platf)}</span>
            </div>
            <div style="font-size:15px; font-weight:800; color:var(--ink); margin-top:2px;">
              ${esc(ks.nama_kitab || 'Kitab Syarah Turats')}
            </div>
            <div style="font-size:12px; color:#64748b; margin-top:2px;">
              <strong>Pensyarah:</strong> ${esc(ks.pensyarah || '-')}
            </div>
          </div>
          <div style="text-align:right;">
            <span style="font-size:11px; font-weight:700; background:#f1f5f9; color:#334155; padding:3px 8px; border-radius:4px; border:1px solid #e2e8f0; font-family:ui-monospace, monospace;">
              ${esc(ks.jilid_halaman || 'Rujukan Digital')}
            </span>
            ${ks.nama_bab ? `<div style="font-size:11.5px; font-weight:600; color:#64748b; margin-top:4px;">${esc(ks.nama_bab)}</div>` : ''}
          </div>
        </div>
        ${ks.uraian_makna_global ? `
          <div style="margin-top:10px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:10px 12px; font-size:12.5px; line-height:1.6; color:#334155;">
            ${esc(ks.uraian_makna_global)}
          </div>
        ` : ''}
      </div>

      <!-- Kitab Syarah Pendukung Lainnya (Multi-Kitab Komparatif) -->
      ${((sy.kitab_syarah_pendukung && sy.kitab_syarah_pendukung.length > 0) ? `
        <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:14px;">
          <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:8px;">Kitab Syarah Mu'tamad Pendukung &amp; Komparasi (${sy.kitab_syarah_pendukung.length} Kitab):</div>
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${sy.kitab_syarah_pendukung.map(sp => `
              <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:10px 12px; font-size:12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                  <strong style="color:#0f172a; font-size:12.5px;">${esc(sp.nama_kitab || '-')}</strong>
                  <span style="color:#64748b; font-size:11px; font-weight:600;">${esc(sp.pensyarah || '-')}</span>
                </div>
                ${sp.faidah_komparatif ? `<div style="color:#475569; margin-top:4px; line-height:1.55;">${esc(sp.faidah_komparatif)}</div>` : ''}
              </div>
            `).join('')}
          </div>
        </div>
      ` : '')}

      <!-- Asbab al-Wurud (Clean Neutral Box, No Pink Background) -->
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:14px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Asbāb al-Wurūd (Konteks Latar Belakang):</div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:10px 12px; font-size:12.5px; line-height:1.6; color:#334155;">
          ${esc(sy.asbabul_wurud || 'Tidak ada riwayat sabab khusus.')}
        </div>
      </div>

      <!-- Fawa'id Fiqhiyyah (No Left Blue Borders) -->
      <div style="margin-bottom:14px;">
        <h4 style="margin:0 0 8px; font-size:13px; font-weight:700; color:var(--ink);">Fawā'id Fiqhiyyah (Ketentuan Hukum Syariat):</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(fFiqih.length > 0) ? fFiqih.map((f, i) => `
            <div style="background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:10px 14px; font-size:12.5px;">
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px; gap:8px;">
                <div style="display:flex; align-items:baseline; gap:8px;">
                  <span style="font-size:11px; font-weight:700; background:#f1f5f9; color:#475569; width:20px; height:20px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; border:1px solid #e2e8f0;">${i+1}</span>
                  <strong style="color:var(--ink); font-size:13px;">${esc(f.judul || '')}</strong>
                </div>
                ${f.rujukan_syarah ? `<span style="font-size:10.5px; font-weight:700; background:#f8fafc; color:#475569; padding:2px 7px; border-radius:4px; border:1px solid #e2e8f0; white-space:nowrap; font-family:ui-monospace, monospace;">${esc(f.rujukan_syarah)}</span>` : ''}
              </div>
              <div style="color:#475569; line-height:1.6; margin-top:4px; margin-left:28px;">${esc(f.penjelasan || '')}</div>
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Belum ada faedah fiqih terekam.</div>'}
        </div>
      </div>

      <!-- Fawa'id Tarbawiyyah (No Left Green Borders) -->
      <div>
        <h4 style="margin:0 0 8px; font-size:13px; font-weight:700; color:var(--ink);">Fawā'id Tarbawiyyah &amp; Adab (Hikmah &amp; Tazkiyatun Nufus):</h4>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${(fTarbiyah.length > 0) ? fTarbiyah.map((f, i) => `
            <div style="background:#ffffff; border:1px solid var(--border); border-radius:6px; padding:10px 14px; font-size:12.5px;">
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px; gap:8px;">
                <div style="display:flex; align-items:baseline; gap:8px;">
                  <span style="font-size:11px; font-weight:700; background:#f1f5f9; color:#475569; width:20px; height:20px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0; border:1px solid #e2e8f0;">${i+1}</span>
                  <strong style="color:var(--ink); font-size:13px;">${esc(f.judul || '')}</strong>
                </div>
                ${f.rujukan_syarah ? `<span style="font-size:10.5px; font-weight:700; background:#f8fafc; color:#475569; padding:2px 7px; border-radius:4px; border:1px solid #e2e8f0; white-space:nowrap; font-family:ui-monospace, monospace;">${esc(f.rujukan_syarah)}</span>` : ''}
              </div>
              <div style="color:#475569; line-height:1.6; margin-top:4px; margin-left:28px;">${esc(f.penjelasan || '')}</div>
            </div>
          `).join('') : '<div style="color:var(--mute); font-size:12px; font-style:italic;">Faedah adab dan tarbiyah tercakup dalam uraian fiqih di atas.</div>'}
        </div>
      </div>
    `;
  } else if(tab === 'audit'){
    const au = rec.audit || {};
    html = `
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:12px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:4px;">Vonis Status Hukum Akhir (Al-Muḥaqqiq)</div>
        <div style="font-size:16px; font-weight:800; color:var(--ink); margin-top:4px;">
          <span style="background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; padding:4px 12px; border-radius:6px; font-size:14px; font-weight:800; display:inline-block;">
            ${esc(au.status_hukum_akhir || 'Shahih')}
          </span>
        </div>
      </div>
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px; margin-bottom:12px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Penilaian &amp; Rujukan Ulama Mu'tamad:</div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:12px; font-size:12.5px; line-height:1.65; color:#334155;">
          ${esc(au.penilaian_ulama || '-')}
        </div>
      </div>
      <div style="background:#ffffff; border:1px solid var(--border); border-radius:8px; padding:14px 16px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:6px;">Catatan Audit Silang &amp; Verifikasi Metodologis:</div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:12px; font-size:12.5px; line-height:1.65; color:#334155;">
          ${esc(au.catatan_audit || '-')}
        </div>
      </div>
    `;
  } else if(tab === 'raw'){
    html = `
      <pre style="background:#0f172a; color:#f8fafc; padding:14px; border-radius:8px; font-size:11.5px; font-family:ui-monospace, Consolas, monospace; max-height:450px; overflow-y:auto; border:1px solid #334155; white-space:pre-wrap;">${JSON.stringify(rec, null, 2)}</pre>
    `;
  }

  mBody.innerHTML = html;
}

function terapkanOrkestraKeMaster(hid){
  if(!confirm(`Terapkan hasil riset Hadis #${hid} ke database master (saung_master.db)?`)) return;
  fetch('/api/orchestra/apply_master', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ hadis_id: hid })
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Sukses diterapkan!' : 'Gagal'));
    muatOrchestraRecords(ORCHESTRA_PAGE);
  })
  .catch(e => alert('Error: ' + e));
}

function terapkanSemuaOrkestraKeMaster(){
  if(!confirm('Apakah Bos yakin ingin menerapkan SELURUH data takhrij orkestra yang tersimpan ke saung_master.db?')) return;
  fetch('/api/orchestra/apply_master', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({})
  })
  .then(r => r.json())
  .then(d => {
    alert(d.message || (d.ok ? 'Sukses diterapkan!' : 'Gagal'));
    muatOrchestraRecords(ORCHESTRA_PAGE);
  })
  .catch(e => alert('Error: ' + e));
}

function gantiSubVerif(sub, btn){
  SUB_VERIF = sub;
  document.querySelectorAll('.pill-bar .pill-btn').forEach(b => b.classList.remove('active'));
  if(btn) btn.classList.add('active');
  muat(1);
}

function muat(p){
  if(p < 1) p = 1;
  page = p;
  const q = document.getElementById('q').value;
  fetch(`/api/${SUB_VERIF}?q=${encodeURIComponent(q)}&page=${page}`)
    .then(r => r.json())
    .then(d => {
      document.getElementById('stat').textContent = `${d.total} data ${d.status} · halaman ${page}`;
      document.getElementById('isi').innerHTML = d.html || '';
    }).catch(e => {
      console.error('Error muat verif:', e);
    });
}

function ubah(tabel, id, nama, status){
  target = { tabel, id, status };
  document.getElementById('dlg-judul').textContent = (status === 'terverifikasi' ? 'Terverifikasi: ' : 'Perlu verifikasi: ') + nama;
  document.getElementById('dlg-catatan-wajib').hidden = (status !== 'terverifikasi');
  document.getElementById('dlg-catatan').value = '';
  document.getElementById('dlg').showModal();
}

function kirim(){
  if(!target) return;
  fetch('/api/promote', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...target, catatan: document.getElementById('dlg-catatan').value })
  }).then(r => r.json()).then(d => {
    if(d.error){ alert(d.error); return; }
    document.getElementById('dlg').close();
    muat(page);
  });
}

function simpanBio(id){
  const bio = document.getElementById('bio-' + id).value;
  const src = document.getElementById('src-' + id).value;
  if(!src.trim()){ alert('Sumber biografi wajib diisi.'); return; }
  fetch('/api/bio', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, bio, src })
  }).then(r => r.json()).then(d => {
    alert(d.ok ? 'Tersimpan (status: draft)' : 'Gagal: ' + (d.error || ''));
    muat(page);
  });
}

function bangunEtalase(){
  if(!confirm('Bangun ulang etalase dari database? (±1-10 menit)')) return;
  document.getElementById('stat').textContent = 'Membangun etalase... mohon tunggu.';
  fetch('/api/etalase', { method: 'POST' }).then(r => r.json()).then(d => {
    alert(d.ok ? 'Etalase selesai dibangun! Jangan lupa commit & push.' : 'Gagal membangun etalase.');
    muat(page);
  });
}

/* ========================================================
   AI STUDIO & MULTI-AGENT SUITE
   ======================================================== */

const WORKER_SVGS = {
  mutarjim: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>`,
  mukharrij: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>`,
  musnid: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>`,
  rijal: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>`,
  syarih: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M19 17V5a2 2 0 0 0-2-2H4"/><path d="M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v2a1 1 0 0 0 1 1z"/><path d="M4 19a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4z"/></svg>`,
  auditor: `<svg class="svg-icon svg-icon-md" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>`
};

let lastKnownModelCount = 0;

async function lakukanSync9router(manual = false){
  const btnSync = document.getElementById('btn-sync-9router');
  const badge = document.getElementById('ai-models-count-badge');
  const connBadge = document.getElementById('header-conn-status');
  
  if(btnSync){
    btnSync.disabled = true;
    btnSync.innerHTML = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg> <span>Menyinkronkan...</span>';
  }
  if(manual){
    showToast('Menghubungi 9router API secara live...', 'info', 2000);
  }

  try {
    const res = await fetch('/api/sync_9router');
    const data = await res.json();
    
    if(btnSync){
      btnSync.disabled = false;
      btnSync.innerHTML = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg> <span>Sync 9Router</span>';
    }

    if(data.ok){
      aiModelsList = data;
      aiModelsData = data;
      const count = data.total;
      
      if(badge) {
        badge.innerHTML = `<span class="status-dot"></span> 9Router: ${count} Model (Live)`;
        badge.className = 'badge-status ok';
      }
      if(connBadge) {
        connBadge.innerHTML = `<span class="status-dot"></span> 9Router Aktif (${count} Model)`;
        connBadge.className = 'badge-status ok';
      }
      
      const wRes = await fetch('/api/workers_config');
      const wData = await wRes.json();
      aiWorkersConfig = wData.workers || {};
      
      const hasCards = document.querySelectorAll('#workers-container .worker-card').length > 0;
      // Jangan pernah re-render kartu bila kartu sudah ada kecuali user meminta sync secara manual!
      if(manual || !hasCards){
        renderWorkersCards(aiWorkersConfig, aiModelsList);
      }
      renderBatchModelSelect(aiModelsList);

      if(data.healed && Object.keys(data.healed).length > 0){
        for(const [k, v] of Object.entries(data.healed)){
          const workerName = v.worker || k;
          showToast(`Model '${v.old}' telah dihapus di 9router! Pekerja '${workerName}' dialihkan ke '${v.new}'.`, 'warn', 8000);
        }
      } else if(manual){
        showToast(`Sinkronisasi live sukses! Ditemukan ${count} model aktif di 9Router.`, 'ok', 4000);
      }
      
      lastKnownModelCount = count;
    } else {
      if(manual) showToast(`Gagal sinkronisasi 9router: ${data.error || 'Timeout'}`, 'err');
    }
  } catch(e){
    if(btnSync){
      btnSync.disabled = false;
      btnSync.innerHTML = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg> <span>Sync 9Router</span>';
    }
    console.error('Sync 9router error:', e);
    if(manual) showToast('Gagal menghubungi 9router: ' + e.message, 'err');
  }
}

function muatAIStudio(){
  lakukanSync9router(false).then(() => {
    ambilHadis();
  });
  // Auto-sync interval agresif dihapus permanen agar tidak merefresh atau mereset kartu pekerja!
}

function renderWorkersCards(workers, modelsData){
  const container = document.getElementById('workers-container');
  if(!container) return;
  
  // Simpan state aktif agar dropdown, input pencarian, dan status tes TIDAK TERTIMPA
  const activeDomSelections = {};
  const activeSearchQueries = {};
  const activeStatuses = {};

  document.querySelectorAll('.worker-select').forEach(sel => {
    const wid = sel.id.replace('select-worker-', '');
    if(sel.value) activeDomSelections[wid] = sel.value;
  });
  document.querySelectorAll('.worker-search-input').forEach(inp => {
    const wid = inp.id.replace('search-worker-', '');
    if(inp.value) activeSearchQueries[wid] = inp.value;
  });
  document.querySelectorAll('.worker-status-badge').forEach(badge => {
    const wid = badge.id.replace('status-worker-', '');
    activeStatuses[wid] = { html: badge.innerHTML, className: badge.className };
  });

  container.innerHTML = '';

  const groups = modelsData.groups || {};
  const provPriority = ['ninrut', 'anymodel', 'xkiro', 'combo', 'cavoti', 'kira', 'th'];
  const provs = Object.keys(groups).sort((a,b) => {
    const la = a.toLowerCase();
    const lb = b.toLowerCase();
    const idxA = provPriority.findIndex(p => la.includes(p));
    const idxB = provPriority.findIndex(p => lb.includes(p));
    if(idxA !== -1 && idxB !== -1) return idxA - idxB;
    if(idxA !== -1) return -1;
    if(idxB !== -1) return 1;
    return la.localeCompare(lb);
  });

  for(const [wid, w] of Object.entries(workers)){
    const card = document.createElement('div');
    card.className = 'worker-card';
    card.id = 'card-worker-' + wid;
    card.setAttribute('data-worker', wid);

    let optsHtml = '';
    for(const prov of provs){
      let provLabel = `Provider: ${prov.toUpperCase()} (${groups[prov].length} model)`;
      if(prov.toLowerCase().includes('ninrut')) provLabel = `NINRUT (Free Luna & Terra - Cerdas)`;
      else if(prov.toLowerCase().includes('anymodel')) provLabel = `ANYMODEL (Super Kencang & Free Flash)`;
      else if(prov.toLowerCase().includes('xkiro')) provLabel = `XKIRO (Free Qwen & MiniMax)`;
      else if(prov.toLowerCase().includes('combo')) provLabel = `9ROUTER COMBOS (Multi-Model Failover)`;
      else if(prov.toLowerCase().includes('cavoti')) provLabel = `CAVOTI (Saldo Kosong/Limit)`;
      else if(prov.toLowerCase().includes('kira')) provLabel = `KIRA (Timeout / Unreachable)`;
      else if(prov.toLowerCase() === 'th') provLabel = `TOKEN HARBOR`;

      optsHtml += `<optgroup label="${provLabel}">`;
      for(const m of groups[prov]){
        let tag = '';
        if(m.is_combo || prov.toLowerCase().includes('combo')){
          const countM = m.combo_models ? m.combo_models.length : 'Multi';
          tag = ` [COMBO ${countM} MODEL]`;
        } else if(m.id.toLowerCase().includes('free') || m.id.includes(':free')) tag = ' [GRATIS]';
        const targetModel = activeDomSelections[wid] || w.model;
        const sel = (m.id === targetModel) ? 'selected' : '';
        optsHtml += `<option value="${m.id}" ${sel}>${m.id}${tag}</option>`;
      }
      optsHtml += '</optgroup>';
    }

    const workerIcon = WORKER_SVGS[wid] || WORKER_SVGS['mutarjim'];
    const initialStatusHtml = activeStatuses[wid]?.html || '<span class="status-dot"></span> Siaga';
    const initialStatusClass = activeStatuses[wid]?.className || 'worker-status-badge';
    const hasLog = !!LAST_TEST_LOGS[wid];

    // Tombol salin ke semua khusus untuk Pekerja 1 (Al-Mutarjim)
    const extraMutarjimBtn = (wid === 'mutarjim') ? `
      <button class="btn btn-sm btn-samakan-worker" onclick="terapkanModelPilihanKeSemua()" title="Terapkan model terpilih ini ke Pekerja 2 s/d 6">
        <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>
        <span>Samakan ke Semua</span>
      </button>
    ` : '';

    card.innerHTML = `
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">${workerIcon}</div>
          <div style="flex:1;">
            <div class="worker-name">${w.title}</div>
            <div class="worker-ar">${w.ar_title}</div>
          </div>
          <span id="status-worker-${wid}" class="${initialStatusClass}" onclick="bukaModalLog('${wid}')" style="cursor:pointer;" title="Klik untuk lihat detail diagnosis uji model">${initialStatusHtml}</span>
        </div>
        <div class="worker-desc">${w.desc}</div>
      </div>
      <div class="worker-footer">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:5px;">
          <label style="font-size:11px; margin:0; font-weight:700; color:var(--ink); letter-spacing:0.02em;">MODEL 9ROUTER PILIHAN:</label>
          <span id="search-count-${wid}" style="font-size:10px; color:var(--mute); font-weight:600;"></span>
        </div>
        <div class="worker-search-wrap">
          <span class="search-icon">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" x2="16.65"/></svg>
          </span>
          <input type="text" id="search-worker-${wid}" class="worker-search-input" 
                 placeholder="Cari model (ketik: luna, qwen, flash...)" 
                 value="${esc(activeSearchQueries[wid] || '')}"
                 oninput="filterModelWorker('${wid}', this.value)" 
                 onkeydown="onSearchWorkerKeydown(event, '${wid}')">
        </div>
        <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
          <select id="select-worker-${wid}" class="worker-select" onchange="gantiModelWorker('${wid}', this.value)" style="flex:1; min-width:140px;">
            ${optsHtml}
          </select>
          <button class="btn btn-sm btn-worker-test" id="btn-test-${wid}" onclick="tesModelPekerja('${wid}')" title="Uji koneksi live model ini ke 9Router">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M10 2v7.31L4.69 18.5a2 2 0 0 0 1.73 3h15.16a2 2 0 0 0 1.73-3L18 9.31V2"/><line x1="8.5" x2="15.5" y1="2" y2="2"/><line x1="7" x2="17" y1="14" y2="14"/></svg>
            <span>Uji</span>
          </button>
          <button class="btn btn-sm btn-worker-log" id="btn-log-${wid}" onclick="bukaModalLog('${wid}')" style="${hasLog ? 'display:inline-flex;' : 'display:none;'}" title="Lihat detail log & diagnosis 9Router">
            <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" x2="8" y1="13" y2="13"/><line x1="16" x2="8" y1="17" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
            <span>Log</span>
          </button>
          ${extraMutarjimBtn}
        </div>
      </div>
    `;
    container.appendChild(card);

    if(activeSearchQueries[wid]){
      filterModelWorker(wid, activeSearchQueries[wid]);
    }
  }
}

function filterModelWorker(wid, q){
  const sel = document.getElementById(`select-worker-${wid}`);
  const countSpan = document.getElementById(`search-count-${wid}`);
  if(!sel) return;
  const query = (q || '').trim().toLowerCase();
  let totalMatch = 0;
  
  const groups = sel.querySelectorAll('optgroup');
  if(groups.length > 0){
    groups.forEach(grp => {
      let groupHasMatch = false;
      grp.querySelectorAll('option').forEach(opt => {
        const text = (opt.value + ' ' + opt.textContent).toLowerCase();
        const matched = !query || text.includes(query);
        opt.hidden = !matched;
        opt.style.display = matched ? '' : 'none';
        if(matched){
          groupHasMatch = true;
          totalMatch++;
        }
      });
      grp.hidden = !groupHasMatch;
      grp.style.display = groupHasMatch ? '' : 'none';
    });
  } else {
    sel.querySelectorAll('option').forEach(opt => {
      const text = (opt.value + ' ' + opt.textContent).toLowerCase();
      const matched = !query || text.includes(query);
      opt.hidden = !matched;
      opt.style.display = matched ? '' : 'none';
      if(matched) totalMatch++;
    });
  }
  
  if(countSpan){
    countSpan.textContent = query ? `${totalMatch} cocok` : '';
  }
}

function onSearchWorkerKeydown(e, wid){
  if(e.key === 'Enter'){
    e.preventDefault();
    const sel = document.getElementById(`select-worker-${wid}`);
    if(!sel) return;
    const firstOption = Array.from(sel.querySelectorAll('option')).find(o => !o.hidden && o.style.display !== 'none');
    if(firstOption){
      sel.value = firstOption.value;
      gantiModelWorker(wid, firstOption.value);
      showToast(`Model '${firstOption.value}' dipilih untuk pekerja!`, 'ok', 3000);
    }
  }
}

const LAST_TEST_LOGS = {};

async function tesModelPekerja(wid){
  const sel = document.getElementById(`select-worker-${wid}`);
  const statusEl = document.getElementById(`status-worker-${wid}`);
  const btnLog = document.getElementById(`btn-log-${wid}`);
  const btnTest = document.getElementById(`btn-test-${wid}`);
  if(!sel || !statusEl) return;
  const model = sel.value;

  let sec = 0;
  statusEl.innerHTML = '<span class="status-dot"></span> Menguji (0s)...';
  statusEl.className = 'worker-status-badge testing';
  if(btnTest) btnTest.disabled = true;

  const timer = setInterval(() => {
    sec++;
    if(sec <= 8){
      statusEl.innerHTML = `<span class="status-dot"></span> Menguji (${sec}s)...`;
    }
  }, 1000);

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 9000);

  try {
    const res = await fetch('/api/test_model', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model }),
      signal: controller.signal
    });
    const d = await res.json();
    clearInterval(timer);
    clearTimeout(timeoutId);
    if(btnTest) btnTest.disabled = false;

    LAST_TEST_LOGS[wid] = d;
    if(btnLog) btnLog.style.display = 'inline-flex';

    const card = document.getElementById(`card-worker-${wid}`);
    if(d.ok){
      statusEl.innerHTML = `<span class="status-dot"></span> Aktif (${d.took}s)`;
      statusEl.className = 'worker-status-badge ok';
      if(card) card.classList.remove('quota-exhausted');
      showToast(`Model [${d.model}] aktif & responsif (${d.took}s)`, 'ok', 3500);
    } else {
      const isQuota = d.is_quota_exhausted || d.status_code == 429 || d.status_code == 402 || (d.diagnosis && (d.diagnosis.includes('429') || d.diagnosis.includes('402') || d.diagnosis.includes('Kuota') || d.diagnosis.includes('Saldo')));
      if(isQuota){
        statusEl.innerHTML = `<span class="status-dot"></span> Kuota Habis (${d.status_code || 429})`;
        statusEl.className = 'worker-status-badge quota-err';
        if(card) card.classList.add('quota-exhausted');
        showToast(`⚠️ Kuota/Token model [${model}] habis (${d.status_code || 429})! Silakan pilih model lain.`, 'err', 7500);
      } else {
        const code = d.status_code || 'Gagal';
        statusEl.innerHTML = `<span class="status-dot"></span> ${code} (${d.took}s)`;
        statusEl.className = 'worker-status-badge err';
        if(card) card.classList.remove('quota-exhausted');
        showToast(`Model [${model}] gagal: ${d.diagnosis || d.error}`, 'err', 6500);
      }
    }
  } catch(e){
    clearInterval(timer);
    clearTimeout(timeoutId);
    if(btnTest) btnTest.disabled = false;
    const isTimeout = e.name === 'AbortError';
    const errObj = {
      ok: false,
      model: model,
      status_code: isTimeout ? 'Timeout' : 'Koneksi Error',
      took: sec,
      diagnosis: isTimeout ? '9Router antre atau timeout (>8 detik). Silakan coba lagi atau pilih model alternatif.' : `Gagal menghubungi server: ${e.message}`,
      suggested_fix: 'Pilih model alternatif dari provider Ninrut, XKiro, atau Cavoti.',
      raw_log: isTimeout ? 'Client aborted request after 9s timeout' : `Fetch Error: ${e.message}`,
      timestamp: new Date().toLocaleTimeString()
    };
    LAST_TEST_LOGS[wid] = errObj;
    if(btnLog) btnLog.style.display = 'inline-flex';

    statusEl.innerHTML = `<span class="status-dot"></span> ${isTimeout ? 'Timeout (8s)' : 'Error'}`;
    statusEl.className = 'worker-status-badge err';
    showToast(isTimeout ? `Model [${model}] timeout (>8s)` : `Error koneksi: ${e.message}`, 'err', 5000);
  }
}

function bukaModalLog(wid){
  const log = LAST_TEST_LOGS[wid];
  const dlg = document.getElementById('dlg_test_log');
  if(!dlg) return;

  const wCfg = (aiWorkersConfig && aiWorkersConfig[wid]) ? aiWorkersConfig[wid] : { title: wid };
  document.getElementById('modal-log-title').innerHTML = `Log Uji: ${esc(wCfg.title || wid)}`;

  if(!log){
    document.getElementById('modal-log-subtitle').textContent = 'Pekerja ini belum diuji sejak halaman dibuka.';
    document.getElementById('modal-log-status').textContent = 'Belum Diuji';
    document.getElementById('modal-log-status').style.color = '#64748b';
    document.getElementById('modal-log-latency').textContent = '-';
    document.getElementById('modal-log-model').textContent = document.getElementById(`select-worker-${wid}`)?.value || '-';
    document.getElementById('modal-log-diagnosis').textContent = 'Klik tombol Uji pada kartu pekerja untuk menguji koneksi model ini ke 9Router.';
    document.getElementById('modal-log-suggestion').textContent = '';
    document.getElementById('modal-log-raw').textContent = 'Belum ada data log.';
    dlg.showModal();
    return;
  }

  document.getElementById('modal-log-subtitle').textContent = `Waktu Uji: ${log.timestamp || '-'} · Pekerja: ${wCfg.title || wid}`;

  const statusEl = document.getElementById('modal-log-status');
  statusEl.textContent = log.ok ? `200 OK (Aktif)` : (log.status_code || 'Gagal');
  statusEl.style.color = log.ok ? '#16a34a' : '#dc2626';

  document.getElementById('modal-log-latency').textContent = `${log.took || 0} detik`;
  document.getElementById('modal-log-model').textContent = log.model || '-';

  const diagBox = document.getElementById('modal-log-diag-box');
  if(log.ok){
    diagBox.style.background = '#f0fdf4';
    diagBox.style.borderColor = '#bbf7d0';
  } else {
    diagBox.style.background = '#fef2f2';
    diagBox.style.borderColor = '#fecaca';
  }

  document.getElementById('modal-log-diagnosis').textContent = log.diagnosis || (log.ok ? 'Model normal dan aktif.' : log.error || 'Terjadi kesalahan');
  document.getElementById('modal-log-suggestion').textContent = log.suggested_fix ? `Solusi: ${log.suggested_fix}` : '';
  document.getElementById('modal-log-raw').textContent = log.raw_log || log.reply || 'Tidak ada raw payload.';

  dlg.showModal();
}

function salinRawLog(){
  const raw = document.getElementById('modal-log-raw').textContent;
  if(!raw) return;
  navigator.clipboard.writeText(raw).then(() => {
    showToast('Raw log berhasil disalin ke clipboard!', 'ok', 3000);
  });
}

async function tesSemuaPekerja(){
  const workerIds = Object.keys(aiWorkersConfig || {
    mutarjim:1, mukharrij:1, musnid:1, rijal:1, syarih:1, auditor:1
  });
  showToast(`Menguji seluruh ${workerIds.length} pekerja secara berurutan...`, 'info', 3000);

  for(const wid of workerIds){
    await tesModelPekerja(wid);
  }
  showToast(`Pengujian selesai! Klik tombol Log pada masing-masing pekerja untuk melihat rincian.`, 'ok', 6000);
}

function showToast(msg, type='info', duration=4000){
  let container = document.getElementById('toast-container');
  if(!container){
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  
  let iconSvg = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>';
  if(type === 'ok') {
    iconSvg = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>';
  } else if(type === 'err') {
    iconSvg = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>';
  } else if(type === 'warn') {
    iconSvg = '<svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>';
  }

  t.innerHTML = `<span style="display:inline-flex; align-items:center;">${iconSvg}</span><span style="flex:1;">${esc(msg)}</span>`;
  container.appendChild(t);
  setTimeout(() => {
    t.style.opacity = '0';
    t.style.transform = 'translateY(10px) scale(0.96)';
    setTimeout(() => t.remove(), 300);
  }, duration);
}

function gantiModelWorker(wid, modelName){
  const mapping = {};
  document.querySelectorAll('.worker-select').forEach(sel => {
    const id = sel.id.replace('select-worker-', '');
    mapping[id] = sel.value;
  });
  mapping[wid] = modelName;
  if(aiWorkersConfig && aiWorkersConfig[wid]){
    aiWorkersConfig[wid].model = modelName;
  }

  fetch('/api/workers_config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workers: mapping })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      showToast(`Model pekerja [${wid}] disimpan: ${modelName}`, 'ok', 3000);
    }
  });
}

function terapkanSatuModel(modelName){
  const mapping = {};
  document.querySelectorAll('.worker-select').forEach(sel => {
    sel.value = modelName;
    const wid = sel.id.replace('select-worker-', '');
    mapping[wid] = modelName;
    if(aiWorkersConfig && aiWorkersConfig[wid]){
      aiWorkersConfig[wid].model = modelName;
    }
    const card = sel.closest('.worker-card');
    if(card){
      card.classList.add('flash-updated');
      setTimeout(() => card.classList.remove('flash-updated'), 700);
    }
  });

  fetch('/api/workers_config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workers: mapping })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      showToast(`Seluruh pekerja disetel & disimpan ke model: [${modelName}]`, 'ok', 4000);
    }
  });
}

function samakanModelKePekerja1(){
  terapkanModelPilihanKeSemua();
}

function terapkanModelPilihanKeSemua(){
  const p1Sel = document.getElementById('select-worker-mutarjim') || document.querySelector('.worker-select');
  if(!p1Sel){
    showToast('Pekerja 1 (Al-Mutarjim) belum siap.', 'err');
    return;
  }
  const modelName = p1Sel.value;
  if(!modelName){
    showToast('Pilih model untuk Pekerja 1 terlebih dahulu.', 'warn');
    return;
  }
  terapkanSatuModel(modelName);
}

function simpanSemuaPekerja(){
  const mapping = {};
  document.querySelectorAll('.worker-select').forEach(sel => {
    const wid = sel.id.replace('select-worker-', '');
    mapping[wid] = sel.value;
    if(aiWorkersConfig && aiWorkersConfig[wid]){
      aiWorkersConfig[wid].model = sel.value;
    }
  });

  fetch('/api/workers_config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workers: mapping })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      showToast('Penugasan model seluruh tim pekerja berhasil disimpan!', 'ok');
    } else {
      showToast('Gagal menyimpan: ' + (d.error || 'Unknown error'), 'err');
    }
  });
}


function updateHadisStatusBadge(data){
  const badge = document.getElementById('hadis-status-badge');
  if(!badge) return;
  if(data && data.is_bad_terj){
    badge.className = 'badge-status err';
    badge.textContent = '❌ Terjemah Cacat / Teks Inggris';
  } else if(data && data.is_generic_fawaid){
    badge.className = 'badge-status warn';
    badge.textContent = '⚡ Faedah Template Bawaan (Bisa Di-upgrade)';
  } else if(data && data.is_complete){
    badge.className = 'badge-status';
    badge.textContent = '✓ Riset Ilmiah Lengkap Sempurna';
  } else {
    badge.className = 'badge-status warn';
    badge.textContent = '⚠️ Belum Lengkap / Perlu Riset';
  }
}

function navHadis(delta){
  const inp = document.getElementById('ai-hid');
  let v = parseInt(inp.value, 10) || 1;
  v = Math.max(1, Math.min(38932, v + delta));
  inp.value = v;
  ambilHadis();
}

function lompatKeTargetBelumLengkap(){
  const chkUpgrade = document.getElementById('chk-upgrade-generic');
  const isStrict = chkUpgrade && chkUpgrade.checked ? 1 : 0;
  showToast('Mencari hadis yang belum lengkap...', 'info', 2000);
  fetch(`/api/hadis_next_target?strict=${isStrict}`).then(r => r.json()).then(d => {
    if(d.ok && d.target_id){
      document.getElementById('ai-hid').value = d.target_id;
      ambilHadis();
      showToast(`Ditemukan Hadis #${d.target_id} yang belum lengkap.`, 'warn', 4000);
    } else {
      showToast('Semua hadis sesuai filter sudah lengkap! 🎉', 'ok', 5000);
    }
  });
}

function ubahFontMatan(delta){
  const el = document.getElementById('ai-matan');
  if(!el) return;
  const cur = parseInt(window.getComputedStyle(el).fontSize, 10) || 20;
  const next = Math.max(14, Math.min(34, cur + delta));
  el.style.fontSize = next + 'px';
}

function salinMatanArab(){
  const el = document.getElementById('ai-matan');
  if(!el || !el.value) return;
  navigator.clipboard.writeText(el.value).then(() => {
    showToast('✅ Teks Arab hadis berhasil disalin ke clipboard!', 'ok', 2000);
  }).catch(() => {
    el.select();
    document.execCommand('copy');
    showToast('✅ Teks Arab disalin!', 'ok', 2000);
  });
}

function ambilHadis(onSuccess){
  const hid = document.getElementById('ai-hid').value || 1;
  const chkUpgrade = document.getElementById('chk-upgrade-generic');
  const isStrict = chkUpgrade && chkUpgrade.checked ? 1 : 0;
  fetch(`/api/hadis_matan?id=${hid}&strict=${isStrict}`).then(r => r.json()).then(d => {
    if(d.ok){
      document.getElementById('ai-matan').value = d.matan_ar;
      document.getElementById('ai-suite-msg').textContent = '';
      updateHadisStatusBadge(d);
      if(typeof onSuccess === 'function') onSuccess(d);
    } else {
      showToast('Hadis #' + hid + ' tidak ditemukan di database.', 'err');
    }
  }).catch(e => {
    showToast('Error mengambil hadis: ' + e.message, 'err');
  });
}

function tampilkanPeringatanKuotaHabis(quotaErrors, hid){
  autoPilotRunning = false;

  const btn = document.getElementById('btn-autopilot');
  if(btn){
    btn.textContent = '▶ Lanjutkan Riset Otomatis';
    btn.style.background = '#d97706';
    btn.style.borderColor = '#d97706';
  }

  const banner = document.getElementById('autopilot-status-text');
  if(banner){
    banner.innerHTML = '<span style="color:#dc2626; font-weight:700;">⚠️ DIJEDA OTOMATIS: Kuota token model habis (HTTP 429/402).</span>';
  }

  let detailMsg = '';
  if(quotaErrors && quotaErrors.length > 0){
    const items = quotaErrors.map(qe => {
      const wid = qe.worker_id;
      const card = document.getElementById(`card-worker-${wid}`);
      if(card) card.classList.add('quota-exhausted');
      const st = document.getElementById(`status-worker-${wid}`);
      if(st){
        st.innerHTML = `<span class="status-dot"></span> Kuota Habis (${qe.quota_code || 429})`;
        st.className = 'worker-status-badge quota-err';
      }
      return `<strong>${qe.worker_title || wid}</strong> (Model: <code>${qe.model}</code> - HTTP ${qe.quota_code || 429})`;
    });
    detailMsg = `Terdeteksi pada: ${items.join(', ')} saat meneliti Hadis #${hid}.`;
  } else {
    detailMsg = `Salah satu model pekerja telah mencapai batas kuota gratis / rate limit saat meneliti Hadis #${hid}.`;
  }

  const qBox = document.getElementById('quota-warning-banner');
  const qDesc = document.getElementById('quota-warning-desc');
  if(qBox && qDesc){
    qDesc.innerHTML = `${detailMsg} Sistem otomatis menjeda autopilot agar tidak membuang kuota hadis. Silakan ganti model pada kartu pekerja yang bergaris merah di bawah (pilih model free aktif seperti <strong>Ninrut GPT-5.6 Luna</strong>, <strong>AnyModel Gemini 2.5 Flash</strong>, atau <strong>XKiro :free</strong>), lalu klik <strong>Lanjutkan Riset Otomatis</strong>.`;
    qBox.style.display = 'block';
    qBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  showToast('⚠️ Riset Otomatis Dijeda: Kuota token habis (429/402)! Ganti model lalu lanjutkan.', 'err', 10000);
}

function lanjutkanSetelahGantiModel(){
  tutupQuotaWarning();
  document.querySelectorAll('.worker-card.quota-exhausted').forEach(c => c.classList.remove('quota-exhausted'));
  toggleAutoPilot();
}

function tutupQuotaWarning(){
  const qBox = document.getElementById('quota-warning-banner');
  if(qBox) qBox.style.display = 'none';
}

let autoPilotRunning = false;
let autoPilotSkipped = 0;
let autoPilotProcessed = 0;
let autoPilotStartTime = 0;
let sharedTargetQueue = [];
let targetFetchInProgress = false;

function updateAutoPilotSpeedText(){
  if(!autoPilotStartTime || autoPilotProcessed === 0) return;
  const elapsedMin = (Date.now() - autoPilotStartTime) / 60000;
  if(elapsedMin > 0){
    const rate = Math.round(autoPilotProcessed / elapsedMin * 10) / 10;
    const rateEl = document.getElementById('multi-worker-rate');
    if(rateEl) rateEl.textContent = `⚡ Kecepatan: ~${rate} hadis/menit`;
  }
}

async function runSingleWorkerThread(workerIndex, concurrency, isStrict, chkSkip, chkSave, activeWorkers, customModels){
  const slotEl = document.getElementById(`worker-slot-${workerIndex}`);
  
  while(autoPilotRunning){
    let hid = null;
    if(sharedTargetQueue.length > 0){
      hid = sharedTargetQueue.shift();
    } else {
      if(!targetFetchInProgress){
        targetFetchInProgress = true;
        try {
          const currentHid = parseInt(document.getElementById('ai-hid').value, 10) || 1;
          const r = await fetch(`/api/hadis_batch_targets?from_id=${currentHid}&limit=30&strict=${isStrict}`);
          const d = await r.json();
          if(d.ok && d.targets && d.targets.length > 0){
            d.targets.forEach(t => { if(!sharedTargetQueue.includes(t)) sharedTargetQueue.push(t); });
            if(sharedTargetQueue.length > 0){
              hid = sharedTargetQueue.shift();
              const lastInBatch = sharedTargetQueue[sharedTargetQueue.length - 1] || hid;
              document.getElementById('ai-hid').value = lastInBatch + 1;
            }
          }
        } catch(e) {
          console.error('Batch fetch error', e);
        } finally {
          targetFetchInProgress = false;
        }
      }
    }

    if(!hid){
      if(slotEl) slotEl.innerHTML = `<div style="font-weight:700; color:var(--mute); font-size:11.5px;">Pekerja #${workerIndex}</div><div style="font-size:11px; color:var(--ok);">Menunggu antrean...</div>`;
      await new Promise(r => setTimeout(r, 600));
      if(sharedTargetQueue.length === 0 && !targetFetchInProgress){
        // Coba lagi sekali
        await new Promise(r => setTimeout(r, 1000));
        if(sharedTargetQueue.length === 0) break;
      }
      continue;
    }

    if(slotEl){
      slotEl.innerHTML = `
        <div style="font-weight:700; color:var(--primary); font-size:11.5px;">👷 Pekerja #${workerIndex}</div>
        <div style="font-size:12px; font-weight:700; margin:2px 0;">⚡ Hadis #${hid}</div>
        <div style="font-size:10.5px; color:var(--mute);">Mengkaji riset AI...</div>
      `;
    }

    // Ambil matan hadis
    let hadisData = null;
    try {
      const res = await fetch(`/api/hadis_matan?id=${hid}&strict=${isStrict}`);
      hadisData = await res.json();
    } catch(err) {
      continue;
    }

    if(!hadisData || !hadisData.ok) continue;

    if(chkSkip && chkSkip.checked && hadisData.is_complete){
      autoPilotSkipped++;
      const counter = document.getElementById('autopilot-counter');
      if(counter) counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;
      continue;
    }

    const tStart = Date.now();
    try {
      const rres = await fetch('/api/run_research', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          hadis_id: hid,
          text: hadisData.matan_ar,
          workers: activeWorkers,
          custom_models: customModels
        })
      });
      const rd = await rres.json();
      const took = Math.round((Date.now() - tStart) / 100) / 10;

      // DETEKSI KUOTA / RATE LIMIT HABIS (429 / 402) -> JEDA SEGERA
      if(rd.has_quota_error || (rd.quota_errors && rd.quota_errors.length > 0) || (rd.results && Object.values(rd.results).some(v => v && v.is_quota_exhausted))){
        if(slotEl){
          slotEl.innerHTML = `
            <div style="font-weight:700; color:var(--err); font-size:11.5px;">⚠️ Pekerja #${workerIndex}</div>
            <div style="font-size:12px; font-weight:700; margin:2px 0; color:#dc2626;">Kuota Habis (429/402)</div>
            <div style="font-size:10px; color:var(--mute);">Autopilot dijeda</div>
          `;
        }
        tampilkanPeringatanKuotaHabis(rd.quota_errors || [], hid);
        break;
      }

      if(rd.ok){
        if(chkSave && chkSave.checked){
          await fetch('/api/ai_save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              hadis_id: hid,
              results: rd.results
            })
          });
          tambahHitunganGaleriLive(1);
          muatTemplateCount();
        }

        autoPilotProcessed++;
        const counter = document.getElementById('autopilot-counter');
        if(counter) counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;
        updateAutoPilotSpeedText();

        if(slotEl){
          slotEl.innerHTML = `
            <div style="font-weight:700; color:var(--ok); font-size:11.5px;">✅ Pekerja #${workerIndex}</div>
            <div style="font-size:12px; font-weight:700; margin:2px 0;">Hadis #${hid} Selesai</div>
            <div style="font-size:10px; color:var(--ok);">${took}s • Tersimpan</div>
          `;
        }

        // Tampilkan hadis terkini di preview jika pekerja #1 atau berkala
        if(workerIndex === 1 || autoPilotProcessed % concurrency === 0){
          document.getElementById('ai-hid').value = hid;
          document.getElementById('ai-matan').value = hadisData.matan_ar;
          latestResearchResults = rd.results || {};
          renderResultDisplay();
          updateHadisStatusBadge(hadisData);
        }
      } else {
        if(slotEl){
          slotEl.innerHTML = `
            <div style="font-weight:700; color:var(--err); font-size:11.5px;">❌ Pekerja #${workerIndex}</div>
            <div style="font-size:12px; font-weight:700; margin:2px 0;">Hadis #${hid} Gagal</div>
            <div style="font-size:10px; color:var(--err);">${rd.error || 'Error'}</div>
          `;
        }
      }
    } catch(err) {
      console.error('Worker thread error', err);
    }
  }
}

async function toggleAutoPilot(){
  const btn = document.getElementById('btn-autopilot');
  const banner = document.getElementById('autopilot-status-text');
  const counter = document.getElementById('autopilot-counter');
  const multiCard = document.getElementById('multi-worker-card');
  const multiSlots = document.getElementById('multi-worker-slots');
  const selConcurrency = document.getElementById('sel-concurrency');
  const concurrency = selConcurrency ? parseInt(selConcurrency.value, 10) || 1 : 1;

  if(autoPilotRunning){
    autoPilotRunning = false;
    btn.textContent = 'Mulai Riset Otomatis';
    btn.style.background = '#059669';
    btn.style.borderColor = '#059669';
    banner.textContent = '⏸ Riset otomatis dijeda oleh Bos.';
    showToast('Riset otomatis dijeda.', 'info');
    return;
  }

  // Pre-flight check: pastikan model 9router tersinkron
  await lakukanSync9router(false);

  autoPilotRunning = true;
  autoPilotStartTime = Date.now();
  btn.textContent = 'Jeda Riset Otomatis';
  btn.style.background = '#dc2626';
  btn.style.borderColor = '#dc2626';
  showToast(`▶ Menjalankan riset dengan ${concurrency} pekerja serentak...`, 'ok');

  const chkSkip = document.getElementById('chk-auto-skip');
  const chkSave = document.getElementById('chk-auto-save');
  const chkUpgrade = document.getElementById('chk-upgrade-generic');
  const isStrict = chkUpgrade && chkUpgrade.checked ? 1 : 0;

  const activeWorkers = [];
  ['mutarjim','mukharrij','musnid','rijal','syarih','auditor'].forEach(wid => {
    const chk = document.getElementById(`chk-${wid}`);
    if(chk && chk.checked) activeWorkers.push(wid);
  });
  if(activeWorkers.length === 0) activeWorkers.push('mutarjim', 'syarih');

  const customModels = {};
  activeWorkers.forEach(wid => {
    const sel = document.getElementById(`select-worker-${wid}`);
    if(sel) customModels[wid] = sel.value;
  });

  if(concurrency > 1){
    // MODE PARALEL (MULTI-WORKER)
    if(multiCard) multiCard.style.display = 'block';
    banner.textContent = `🚀 Riset Berjalan: ${concurrency} Pekerja Serentak Aktif`;
    
    // Inisialisasi slot pekerja di UI
    if(multiSlots){
      multiSlots.innerHTML = '';
      for(let i = 1; i <= concurrency; i++){
        const div = document.createElement('div');
        div.id = `worker-slot-${i}`;
        div.style.cssText = 'background:#fff; border:1px solid var(--border); border-radius:6px; padding:8px 10px; text-align:center; box-shadow:0 1px 2px rgba(0,0,0,0.03);';
        div.innerHTML = `<div style="font-weight:700; color:var(--primary); font-size:11.5px;">👷 Pekerja #${i}</div><div style="font-size:11px; color:var(--mute);">Menyiapkan...</div>`;
        multiSlots.appendChild(div);
      }
    }

    sharedTargetQueue = [];
    const workerPromises = [];
    for(let i = 1; i <= concurrency; i++){
      workerPromises.push(runSingleWorkerThread(i, concurrency, isStrict, chkSkip, chkSave, activeWorkers, customModels));
    }

    await Promise.all(workerPromises);

    if(!autoPilotRunning){
      banner.textContent = '⏸ Riset otomatis dijeda.';
    } else {
      autoPilotRunning = false;
      btn.textContent = 'Mulai Riset Otomatis';
      btn.style.background = '#059669';
      banner.textContent = '🎉 Seluruh hadis antrean telah selesai diteliti!';
      showToast('Seluruh hadis selesai diproses!', 'ok', 6000);
    }
  } else {
    // MODE SINGLE (1 PEKERJA)
    if(multiCard) multiCard.style.display = 'none';
    let hid = parseInt(document.getElementById('ai-hid').value, 10) || 1;

    while(autoPilotRunning && hid <= 38932){
      document.getElementById('ai-hid').value = hid;
      banner.textContent = `⚡ Meneliti Hadis #${hid}...`;
      counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;

      let hadisData = null;
      try {
        const res = await fetch(`/api/hadis_matan?id=${hid}&strict=${isStrict}`);
        hadisData = await res.json();
      } catch(err) {
        banner.textContent = `❌ Koneksi error pada Hadis #${hid}`;
        await new Promise(r => setTimeout(r, 2000));
        hid++;
        continue;
      }

      if(!hadisData || !hadisData.ok){
        hid++;
        continue;
      }

      updateHadisStatusBadge(hadisData);

      if(chkSkip && chkSkip.checked && hadisData.is_complete){
        autoPilotSkipped++;
        counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;
        banner.textContent = `⏩ [LEWATI] Hadis #${hid} sudah lengkap sempurna. Melompat...`;
        hid++;
        await new Promise(r => setTimeout(r, 40));
        continue;
      }

      document.getElementById('ai-matan').value = hadisData.matan_ar;
      banner.textContent = `🤖 Mengkaji Hadis #${hid} dengan Tim AI...`;

      try {
        const researchRes = await jalankanRisetTimPromise();
        if(researchRes && (researchRes.has_quota_error || (researchRes.quota_errors && researchRes.quota_errors.length > 0) || (researchRes.results && Object.values(researchRes.results).some(v => v && v.is_quota_exhausted)))){
          tampilkanPeringatanKuotaHabis(researchRes.quota_errors || [], hid);
          break;
        }
        if(researchRes && researchRes.ok){
          autoPilotProcessed++;
          counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;
          updateAutoPilotSpeedText();

          if(chkSave && chkSave.checked){
            await simpanHasilSuiteKeDBPromise();
          }
        }
      } catch(err) {
        console.error('Error riset Hadis #' + hid, err);
      }

      hid++;
      await new Promise(r => setTimeout(r, 800));
    }

    if(hid > 38932){
      autoPilotRunning = false;
      btn.textContent = 'Mulai Riset Otomatis';
      btn.style.background = '#059669';
      banner.textContent = '🎉 Seluruh 38.932 hadis telah selesai diteliti!';
      showToast('Seluruh hadis selesai diproses!', 'ok', 6000);
    }
  }
}

let livePollInterval = null;
let liveStopwatchInterval = null;

function mulaiTampilanRisetAktif(hid, activeWorkers, customModels){
  const resBox = document.getElementById('ai-research-result');
  const pBadge = document.getElementById('research-progress-badge');
  const latSpan = document.getElementById('research-latency');
  
  if(pBadge){
    pBadge.textContent = 'Riset Sedang Berjalan...';
    pBadge.className = 'badge-status warn';
  }
  if(latSpan) latSpan.textContent = '';

  const titles = {
    mutarjim: { name: 'Al-Mutarjim', icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg>', role: 'Penerjemah & Transliterasi Baku Syariat' },
    mukharrij: { name: 'Al-Mukharrij', icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>', role: 'Takhrij & Katalog Mukhrij Kutubut Tis‘ah' },
    musnid: { name: 'Al-Musnid', icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><line x1="6" y1="3" x2="6" y2="15"></line><circle cx="18" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M18 9a9 9 0 0 1-9 9"></path></svg>', role: 'Silsilah Sanad Multijalur & Madār' },
    rijal: { name: "Al-Mu'addil", icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><path d="M12 3v18"></path><rect x="4" y="7" width="4" height="12" rx="1"></rect><rect x="16" y="7" width="4" height="12" rx="1"></rect><path d="M4 10h16"></path></svg>', role: 'Validasi Rijal & Jarh wa Ta‘dil' },
    syarih: { name: 'Asy-Syarih', icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>', role: "Syarah & Fawā'id Ilmiah" },
    auditor: { name: 'Al-Muhaqqiq', icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="display:inline-block; vertical-align:middle;"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>', role: 'Audit Anti-Halusinasi & Catatan Kaki' }
  };

  let cardsHtml = '';
  activeWorkers.forEach(wid => {
    const info = titles[wid] || { name: wid, icon: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle></svg>', role: 'Divisi Peneliti' };
    const model = customModels[wid] || 'Default 9router';
    cardsHtml += `
      <div class="worker-live-card" id="live-card-${wid}">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <span style="font-weight:700; font-size:13px; color:var(--ink);">${info.icon} ${info.name}</span>
          <span class="live-pill" id="live-pill-${wid}">Menunggu antrean...</span>
        </div>
        <div style="font-size:11.5px; color:var(--mute); margin-bottom:5px;">${info.role}</div>
        <div style="font-size:11px; font-family:monospace; color:var(--accent);">${esc(model)}</div>
      </div>
    `;
  });

  resBox.innerHTML = `
    <div style="padding:14px 10px;">
      <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px 14px; margin-bottom:14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="font-size:22px; animation:spinSlow 2s linear infinite;">⏳</div>
          <div>
            <div style="font-weight:700; font-size:13.5px; color:var(--ink);">Tim AI Sedang Mengkaji Hadis #${hid}</div>
            <div style="font-size:11.5px; color:var(--mute);">Kajian multi-divisi beroperasi via 9router API</div>
          </div>
        </div>
        <div>
          <span id="live-stopwatch" style="font-family:monospace; font-weight:700; font-size:14px; color:var(--accent); background:#ffffff; padding:4px 10px; border-radius:6px; border:1px solid var(--border); box-shadow:0 1px 2px rgba(0,0,0,0.05);">⏱ 0.0s</span>
        </div>
      </div>
      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:10px;">
        ${cardsHtml}
      </div>
    </div>
  `;

  // Stopwatch interval
  if(liveStopwatchInterval) clearInterval(liveStopwatchInterval);
  const startT = Date.now();
  liveStopwatchInterval = setInterval(() => {
    const el = document.getElementById('live-stopwatch');
    if(el){
      const sec = ((Date.now() - startT) / 1000).toFixed(1);
      el.textContent = `⏱ ${sec}s`;
    }
  }, 100);

  // Polling status interval
  if(livePollInterval) clearInterval(livePollInterval);
  livePollInterval = setInterval(() => {
    fetch('/api/research_status').then(r => r.json()).then(d => {
      if(d.ok && d.progress && d.progress.workers){
        for(const [wid, info] of Object.entries(d.progress.workers)){
          const card = document.getElementById(`live-card-${wid}`);
          const pill = document.getElementById(`live-pill-${wid}`);
          if(card && pill){
            if(info.status === 'running'){
              card.className = 'worker-live-card running';
              pill.className = 'live-pill running';
              pill.textContent = 'Sedang meneliti...';
            } else if(info.status === 'done'){
              card.className = 'worker-live-card done';
              pill.className = 'live-pill done';
              pill.textContent = `✓ Selesai (${info.took}s)`;
            } else if(info.status === 'error'){
              card.className = 'worker-live-card error';
              pill.className = 'live-pill error';
              pill.textContent = 'Gagal';
            }
          }
        }
      }
    }).catch(() => {});
  }, 700);
}

function hentikanTampilanRisetAktif(){
  if(liveStopwatchInterval) { clearInterval(liveStopwatchInterval); liveStopwatchInterval = null; }
  if(livePollInterval) { clearInterval(livePollInterval); livePollInterval = null; }
}

function jalankanRisetTimPromise(){
  return new Promise((resolve) => {
    const text = document.getElementById('ai-matan').value.trim();
    const hid = document.getElementById('ai-hid').value;

    const activeWorkers = [];
    ['mutarjim','mukharrij','musnid','rijal','syarih','auditor'].forEach(wid => {
      const chk = document.getElementById(`chk-${wid}`);
      if(chk && chk.checked) activeWorkers.push(wid);
    });
    if(activeWorkers.length === 0) activeWorkers.push('mutarjim');

    const customModels = {};
    activeWorkers.forEach(wid => {
      const sel = document.getElementById(`select-worker-${wid}`);
      if(sel) customModels[wid] = sel.value;
    });

    mulaiTampilanRisetAktif(hid, activeWorkers, customModels);

    fetch('/api/run_research', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hadis_id: hid,
        text: text,
        workers: activeWorkers,
        custom_models: customModels
      })
    }).then(r => r.json()).then(d => {
      hentikanTampilanRisetAktif();
      const pBadge = document.getElementById('research-progress-badge');
      if(d.ok){
        latestResearchResults = d.results || {};
        pBadge.textContent = 'Riset Selesai ✅';
        pBadge.className = 'badge-status';
        document.getElementById('btn-simpan-suite').disabled = false;
        renderResultDisplay();
      } else {
        if(d.has_quota_error || (d.quota_errors && d.quota_errors.length > 0)){
          pBadge.textContent = 'Kuota Habis (429) ⚠️';
          pBadge.className = 'worker-status-badge quota-err';
        } else {
          pBadge.textContent = 'Riset Gagal ❌';
          pBadge.className = 'badge-status err';
        }
      }
      resolve(d);
    }).catch(err => {
      hentikanTampilanRisetAktif();
      resolve({ ok: false, error: err.message });
    });
  });
}

function simpanHasilSuiteKeDBPromise(){
  return new Promise((resolve) => {
    const hid = document.getElementById('ai-hid').value;
    const resBox = document.getElementById('ai-research-result');
    const text = resBox.innerText || resBox.textContent;
    if(!text || text.includes('Belum ada hasil') || text.includes('Sedang Mengkaji')){ resolve(false); return; }

    fetch('/api/ai_save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hadis_id: hid,
        text: text,
        model: 'Multi-Agent Research Suite',
        results: latestResearchResults
      })
    }).then(r => r.json()).then(d => {
      if(d && d.ok){
        tambahHitunganGaleriLive(1);
        muatTemplateCount();
        updateHadisStatusBadge({ is_complete: true });
        showToast(`✅ Hadis #${hid} berhasil disempurnakan & disimpan ke database!`, 'ok', 3500);
      }
      resolve(d.ok);
    }).catch(() => resolve(false));
  });
}

function jalankanRisetTim(){
  const text = document.getElementById('ai-matan').value.trim();
  if(!text){ alert('Teks matan hadis masih kosong!'); return; }
  const hid = document.getElementById('ai-hid').value;

  const activeWorkers = [];
  ['mutarjim','mukharrij','musnid','rijal','syarih','auditor'].forEach(wid => {
    const chk = document.getElementById(`chk-${wid}`);
    if(chk && chk.checked) activeWorkers.push(wid);
  });

  if(activeWorkers.length === 0){
    alert('Pilih minimal 1 divisi pekerja!');
    return;
  }

  const customModels = {};
  activeWorkers.forEach(wid => {
    const sel = document.getElementById(`select-worker-${wid}`);
    if(sel) customModels[wid] = sel.value;
  });

  const btn = document.getElementById('btn-proses-suite');
  const resBox = document.getElementById('ai-research-result');
  const latSpan = document.getElementById('research-latency');
  const saveBtn = document.getElementById('btn-simpan-suite');
  const pBadge = document.getElementById('research-progress-badge');

  btn.disabled = true;
  btn.textContent = '⏳ Tim Peneliti AI Sedang Bekerja...';
  document.getElementById('ai-suite-msg').textContent = '';

  mulaiTampilanRisetAktif(hid, activeWorkers, customModels);

  const t0 = Date.now();
  fetch('/api/run_research', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      hadis_id: hid,
      text: text,
      workers: activeWorkers,
      custom_models: customModels
    })
  }).then(r => r.json()).then(d => {
    hentikanTampilanRisetAktif();
    btn.disabled = false;
    btn.textContent = '🚀 Jalankan Riset Multi-Agent';
    const took = ((Date.now() - t0)/1000).toFixed(2);
    latSpan.textContent = `Selesai dalam ${took}s`;

    if(d.ok){
      latestResearchResults = d.results || {};
      pBadge.textContent = 'Riset Selesai ✅';
      pBadge.className = 'badge-status';
      saveBtn.disabled = false;
      renderResultDisplay();
    } else {
      if(d.has_quota_error || (d.quota_errors && d.quota_errors.length > 0)){
        tampilkanPeringatanKuotaHabis(d.quota_errors || [], hid);
        pBadge.textContent = 'Kuota Habis (429) ⚠️';
        pBadge.className = 'worker-status-badge quota-err';
      } else {
        pBadge.textContent = 'Gagal ❌';
        pBadge.className = 'badge-status err';
      }
      resBox.innerHTML = `<div style="color:var(--err); padding:16px;"><b>Gagal menjalankan riset:</b> ${esc(d.error || 'Terjadi kesalahan')}</div>`;
      saveBtn.disabled = true;
    }
  }).catch(err => {
    hentikanTampilanRisetAktif();
    btn.disabled = false;
    btn.textContent = '🚀 Jalankan Riset Multi-Agent';
    resBox.innerHTML = `<div style="color:var(--err); padding:16px;"><b>Koneksi error:</b> ${esc(err.message)}</div>`;
    pBadge.textContent = 'Error Jaringan';
    saveBtn.disabled = true;
  });
}

function switchResultTab(tabName, btnEl){
  currentResultTab = tabName;
  document.querySelectorAll('#res-tab-bar .res-tab').forEach(b => b.classList.remove('active'));
  if(btnEl) btnEl.classList.add('active');
  renderResultDisplay();
}

function renderResultDisplay(){
  const resBox = document.getElementById('ai-research-result');
  const r = latestResearchResults;
  if(!r || Object.keys(r).length === 0){
    resBox.innerHTML = '<div style="color:var(--mute); padding:30px; text-align:center;">Belum ada hasil penelitian.</div>';
    return;
  }

  const titles = {
    mutarjim: 'Al-Mutarjim — Penerjemah &amp; Transliterasi Baku Syariat',
    mukharrij: 'Al-Mukharrij — Takhrij &amp; Katalog Mukhrij Kutubut Tis‘ah',
    musnid: 'Al-Musnid — Silsilah Sanad Multijalur &amp; Madār Hadis',
    rijal: "Al-Mu'addil — Validasi Rijal &amp; Jarh wa Ta‘dil",
    syarih: "Asy-Syarih — Syarah &amp; Fawa'id Ilmiah",
    auditor: "Al-Muhaqqiq — Audit Anti-Halusinasi &amp; Catatan Kaki"
  };

  let html = '';

  if(currentResultTab === 'all'){
    for(const [wid, data] of Object.entries(r)){
      const title = titles[wid] || wid.toUpperCase();
      const meta = `Model: ${esc(data.model)} · ${data.took}s`;
      const body = data.ok ? formatMarkdown(data.output) : `<div style="color:var(--err);">[GAGAL]: ${esc(data.error)}</div>`;

      html += `
        <div class="report-section">
          <div class="report-heading">
            <span>${title}</span>
            <span class="report-meta">${meta}</span>
          </div>
          <div class="report-content">${body}</div>
        </div>
      `;
    }
  } else {
    const data = r[currentResultTab];
    if(data){
      const title = titles[currentResultTab] || currentResultTab.toUpperCase();
      const meta = `Model: ${esc(data.model)} · ${data.took}s`;
      const body = data.ok ? formatMarkdown(data.output) : `<div style="color:var(--err);">[GAGAL]: ${esc(data.error)}</div>`;
      html = `
        <div class="report-section" style="border-bottom:none;">
          <div class="report-heading">
            <span>${title}</span>
            <span class="report-meta">${meta}</span>
          </div>
          <div class="report-content">${body}</div>
        </div>
      `;
    } else {
      html = `<div style="color:var(--mute); padding:24px; text-align:center;">Divisi [${currentResultTab}] tidak diikutsertakan dalam riset ini.</div>`;
    }
  }

  resBox.innerHTML = html;
}

function formatMarkdown(text){
  if(!text) return '';
  // Basic markdown beautifier for smooth reading
  let s = esc(text);
  // Headers
  s = s.replace(/^### (.*?)$/gm, '<h4 style="font-size:13.5px; font-weight:700; margin:10px 0 4px; color:var(--ink);">$1</h4>');
  s = s.replace(/^## (.*?)$/gm, '<h3 style="font-size:14px; font-weight:700; margin:12px 0 6px; color:var(--ink); border-bottom:1px solid var(--border); padding-bottom:3px;">$1</h3>');
  // Bold
  s = s.replace(/\*\*(.*?)\*\*/g, '<b>$1</b>');
  // Bullet lists
  s = s.replace(/^[\*\-] (.*?)$/gm, '• $1');
  return s;
}

function simpanHasilSuiteKeDB(){
  const hid = document.getElementById('ai-hid').value;
  const resBox = document.getElementById('ai-research-result');
  const text = resBox.innerText || resBox.textContent;
  if(!text || text.includes('Belum ada hasil')){ return; }

  fetch('/api/ai_save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      hadis_id: hid,
      text: text,
      model: 'Multi-Agent Research Suite',
      results: latestResearchResults
    })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      tambahHitunganGaleriLive(1);
      document.getElementById('ai-suite-msg').textContent = `✅ Berhasil disimpan sebagai draft riset Hadis #${hid}!`;
      setTimeout(() => { document.getElementById('ai-suite-msg').textContent = ''; }, 6000);
      muatTemplateCount();
    } else {
      alert('Gagal menyimpan ke database.');
    }
  });
}

function copyHasilSuite(){
  const resBox = document.getElementById('ai-research-result');
  const text = resBox.innerText || resBox.textContent;
  if(!text) return;
  navigator.clipboard.writeText(text).then(() => {
    alert('Laporan penelitian berhasil disalin ke clipboard!');
  });
}

/* ========================================================
   LIVE BATCH MONITOR LOGIC
   ======================================================== */
function muatBatchMonitor(){
  if(!aiModelsData){
    fetch('/api/ai_models').then(r => r.json()).then(d => {
      aiModelsData = d;
      renderBatchModelSelect(d);
    });
  } else {
    renderBatchModelSelect(aiModelsData);
  }
  segarkanBatch(true);
  if(!batchPollInterval){
    batchPollInterval = setInterval(() => {
      if(MAIN_TAB === 'batch'){
        segarkanBatch(false);
      }
    }, 2500);
  }
}

function renderBatchModelSelect(data){
  const sel = document.getElementById('batch-model-select');
  if(!sel || !data || !data.groups) return;
  const currentVal = sel.value;
  sel.innerHTML = '';
  const defaultModel = data.default_model;
  const groups = data.groups;
  const provs = Object.keys(groups).sort((a,b) => {
    const la = a.toLowerCase();
    const lb = b.toLowerCase();
    if(la.includes('combo')) return -1;
    if(lb.includes('combo')) return 1;
    if(la === 'th') return -1;
    if(lb === 'th') return 1;
    if(la === 'kira') return -1;
    if(lb === 'kira') return 1;
    if(la === 'oc') return -1;
    if(lb === 'oc') return 1;
    if(la === 'bd') return -1;
    if(lb === 'bd') return 1;
    return la.localeCompare(lb);
  });

  for(const prov of provs){
    const optgroup = document.createElement('optgroup');
    let provLabel = `Provider: ${prov.toUpperCase()} (${groups[prov].length} model)`;
    if(prov.toLowerCase().includes('combo')) provLabel = `🚀 9ROUTER COMBOS (Anti-Antre & Failover Otomatis)`;
    else if(prov.toLowerCase() === 'th') provLabel = `🌟 TOKEN HARBOR (Rekomendasi Bos · Stabil & Gratis)`;
    else if(prov.toLowerCase() === 'kira') provLabel = `⚡ KIRA (Free & Cepat)`;
    else if(prov.toLowerCase() === 'oc') provLabel = `💡 OPENCODE FREE`;
    else if(prov.toLowerCase() === 'bd') provLabel = `🦌 BITDEER`;
    optgroup.label = provLabel;

    for(const m of groups[prov]){
      const opt = document.createElement('option');
      opt.value = m.id;
      let tag = '';
      if(m.is_combo || prov.toLowerCase().includes('combo')){
        const countM = m.combo_models ? m.combo_models.length : 'Multi';
        tag = ` [COMBO ${countM} MODEL FAILOVER]`;
      } else if(m.id === 'Th/deepseek-v4.1-flash:free') tag = ' [STABIL REKOMENDASI BOS]';
      else if(m.id.toLowerCase().includes('free') || m.id.includes(':free')) tag = ' [GRATIS]';
      opt.textContent = `${m.id}${tag}`;
      if(m.id === (defaultModel || 'Th/deepseek-v4.1-flash:free')) opt.selected = true;
      optgroup.appendChild(opt);
    }
    sel.appendChild(optgroup);
  }
}

function segarkanBatch(isManual){
  fetch('/api/batch/status').then(r => r.json()).then(d => {
    const dot = document.getElementById('batch-status-dot');
    const label = document.getElementById('batch-status-label');
    const pidText = document.getElementById('batch-pid-text');
    const btnStart = document.getElementById('btn-start-batch');
    const btnStop = document.getElementById('btn-stop-batch');

    if(d.running){
      dot.style.background = '#10b981';
      dot.className = 'pulse';
      label.textContent = 'Aktif Berjalan';
      label.style.color = '#059669';
      pidText.textContent = 'PID: ' + d.pid;
      btnStart.disabled = true;
      btnStop.disabled = false;
    } else {
      dot.style.background = '#9ca3af';
      dot.className = '';
      label.textContent = 'Siaga (Idle)';
      label.style.color = 'var(--ink)';
      pidText.textContent = 'PID: -';
      btnStart.disabled = false;
      btnStop.disabled = true;
    }

    const cp = d.checkpoint || {};
    document.getElementById('batch-checkpoint-id').textContent = 'Hadis #' + (cp.last_id || 0);
    if(cp.last_updated){
      try {
        const dt = new Date(cp.last_updated);
        document.getElementById('batch-checkpoint-time').textContent = 'Update: ' + dt.toLocaleTimeString('id-ID');
      } catch(e){ document.getElementById('batch-checkpoint-time').textContent = 'Update: -'; }
    } else {
      document.getElementById('batch-checkpoint-time').textContent = 'Update: -';
    }

    const total = d.total_hadis || 38932;
    const done = d.total_translated || 0;
    const pct = ((done / total) * 100).toFixed(2);
    document.getElementById('batch-total-processed').textContent = `${done.toLocaleString('id-ID')} / ${total.toLocaleString('id-ID')}`;
    document.getElementById('batch-percent-text').textContent = `${pct}% selesai`;
    document.getElementById('batch-progress-bar').style.width = `${pct}%`;

    document.getElementById('batch-ok-count').textContent = cp.processed_count || 0;
    document.getElementById('batch-err-count').textContent = cp.errors_count || 0;
    const selModel = document.getElementById('batch-model-select').value;
    document.getElementById('batch-active-model').textContent = 'Model: ' + (selModel || '-');

    if(d.template_fawaid_count !== undefined){
      const cntStr = `(${d.template_fawaid_count.toLocaleString('id-ID')})`;
      const elNav = document.getElementById('lbl-template-count-nav');
      if(elNav) elNav.textContent = cntStr;
      const elBatch = document.getElementById('lbl-template-count-batch');
      if(elBatch) elBatch.textContent = cntStr;
    }
    const btnBadge = document.getElementById('btn-count-ai-completed');
    if(btnBadge) btnBadge.textContent = done.toLocaleString('id-ID');

    const logBox = document.getElementById('batch-console-log');
    if(d.logs){
      const wasAtBottom = logBox.scrollHeight - logBox.scrollTop <= logBox.clientHeight + 40;
      logBox.textContent = d.logs;
      if(wasAtBottom || isManual){
        logBox.scrollTop = logBox.scrollHeight;
      }
    } else {
      logBox.textContent = 'Belum ada log aktif.';
    }

    renderFeed(d.recent || []);
  }).catch(e => {
    console.error('Error batch status:', e);
  });
}

function renderFeed(items){
  const feed = document.getElementById('batch-translation-feed');
  if(!items || items.length === 0){
    feed.innerHTML = '<div style="color:var(--mute); padding:20px; text-align:center; font-style:italic;">Belum ada terjemahan AI.</div>';
    return;
  }
  let html = '';
  for(const item of items){
    let fawaidHtml = '';
    if(item.fawaid && (Array.isArray(item.fawaid) ? item.fawaid.length > 0 : String(item.fawaid).trim().length > 0)){
      fawaidHtml = formatFawaidHTML(item.fawaid, { preview: true });
    }

    html += `
      <div class="feed-card">
        <div class="feed-header">
          <div style="font-weight:700; font-size:13px; color:var(--ink);">
            Hadis #${item.id} <span style="font-weight:normal; color:var(--mute); font-size:11.5px;">· ${esc(item.source_label)}</span>
          </div>
          <span class="tag" style="font-size:10px;">${esc(item.sumber || '9router AI')}</span>
        </div>
        <div style="direction:rtl; font-family:'Scheherazade New', 'Amiri', serif; font-size:17px; line-height:1.7; background:#fafaf9; padding:10px 12px; border-radius:6px; margin-bottom:8px; border:1px solid var(--border);">${esc(item.matan_ar)}</div>
        <div style="font-size:13px; line-height:1.55; color:var(--ink-secondary); margin-bottom:6px;"><b>Terjemahan:</b> ${esc(item.terjemah)}</div>
        ${fawaidHtml}
      </div>
    `;
  }
  feed.innerHTML = html;
}

function mulaiBatch(){
  const model = document.getElementById('batch-model-select').value;
  const limit = document.getElementById('batch-limit-select').value;
  const concSel = document.getElementById('batch-concurrency-select');
  const concurrency = concSel ? parseInt(concSel.value, 10) || 3 : 3;
  const smartSkipChk = document.getElementById('batch-smart-skip');
  const smart_skip = smartSkipChk ? smartSkipChk.checked : true;
  const strictChk = document.getElementById('batch-strict-mode');
  const strict = strictChk ? strictChk.checked : false;
  const btnStart = document.getElementById('btn-start-batch');
  btnStart.disabled = true;
  btnStart.textContent = '⏳ Memulai...';

  fetch('/api/batch/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, limit, concurrency, strict, smart_skip })
  }).then(r => r.json()).then(d => {
    btnStart.textContent = '▶ Mulai Batch Otomatis';
    if(d.ok){
      showToast('Worker Batch AI berhasil dijalankan!', 'ok');
      segarkanBatch(true);
    } else {
      showToast('Gagal memulai: ' + (d.error || 'Unknown error'), 'err');
      btnStart.disabled = false;
    }
  }).catch(e => {
    btnStart.disabled = false;
    btnStart.textContent = '▶ Mulai Batch Otomatis';
    showToast('Error koneksi: ' + e.message, 'err');
  });
}

function hentikanBatch(){
  if(!confirm('Hentikan proses batch worker?')) return;
  const btnStop = document.getElementById('btn-stop-batch');
  btnStop.disabled = true;
  btnStop.textContent = '⏳ Menghentikan...';

  fetch('/api/batch/stop', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  }).then(r => r.json()).then(d => {
    btnStop.textContent = '⏹ Hentikan';
    segarkanBatch(true);
  }).catch(e => {
    btnStop.disabled = false;
    btnStop.textContent = '⏹ Hentikan';
    alert('Error: ' + e.message);
  });
}

/* ========================================================
   GALERI HASIL RISET AI & TEMPLATE COUNTER LOGIC
   ======================================================== */
let galeriCurPage = 1;
let galeriTotalPages = 1;
let galeriFlaggedIds = [];
let isGaleriAuditRunning = false;

function tambahHitunganGaleriLive(n = 1){
  const btnBadge = document.getElementById('btn-count-ai-completed');
  if(btnBadge){
    const cur = parseInt(btnBadge.textContent.replace(/\./g, ''), 10) || 0;
    btnBadge.textContent = (cur + n).toLocaleString('id-ID');
  }
  const totalBadge = document.getElementById('galeri-total-badge');
  if(totalBadge){
    const cur = parseInt(totalBadge.textContent.replace(/\./g, ''), 10) || 0;
    totalBadge.textContent = `${(cur + n).toLocaleString('id-ID')} Hadis Selesai`;
  }
}

function muatTemplateCount(){
  fetch('/api/template_count')
    .then(r => r.json())
    .then(d => {
      if(d.ok){
        const cntStr = `(${d.template_count.toLocaleString('id-ID')})`;
        const elNav = document.getElementById('lbl-template-count-nav');
        if(elNav) elNav.textContent = cntStr;
        const elBatch = document.getElementById('lbl-template-count-batch');
        if(elBatch) elBatch.textContent = cntStr;
        const btnBadge = document.getElementById('btn-count-ai-completed');
        if(btnBadge) btnBadge.textContent = d.ai_completed_count.toLocaleString('id-ID');
        const totalBadge = document.getElementById('galeri-total-badge');
        if(totalBadge) totalBadge.textContent = `${d.ai_completed_count.toLocaleString('id-ID')} Hadis Selesai`;
      }
    })
    .catch(e => console.error('Error template count:', e));
}

function bukaModalGaleriAI(page = 1){
  const dlg = document.getElementById('dlg_galeri_ai');
  if(dlg) {
    if(typeof dlg.showModal === 'function') dlg.showModal();
    else dlg.style.display = 'block';
    muatGaleriAI(page);
    if(galeriFlaggedIds.length === 0){
      jalankanScanAuditGaleri(true);
    }
  }
}

function resetFilterGaleri(){
  const inp = document.getElementById('galeri-search-inp');
  if(inp) inp.value = '';
  const sel = document.getElementById('galeri-filter-status');
  if(sel) sel.value = 'all';
  muatGaleriAI(1);
}

function navigasiGaleri(delta){
  const targetPage = galeriCurPage + delta;
  if(targetPage >= 1 && targetPage <= galeriTotalPages){
    muatGaleriAI(targetPage);
  }
}

function muatGaleriAI(p = 1){
  galeriCurPage = p;
  const qInp = document.getElementById('galeri-search-inp');
  const q = qInp ? qInp.value.trim() : '';
  const filterSel = document.getElementById('galeri-filter-status');
  const filterVal = filterSel ? filterSel.value : 'all';
  const loading = document.getElementById('galeri-loading');
  const container = document.getElementById('galeri-container');
  if(loading) loading.style.display = 'block';
  if(container) container.innerHTML = '';

  fetch(`/api/ai_researched_list?page=${p}&limit=12&q=${encodeURIComponent(q)}&audit_filter=${encodeURIComponent(filterVal)}`)
    .then(r => r.json())
    .then(d => {
      if(loading) loading.style.display = 'none';
      if(!d.ok){
        container.innerHTML = `<div style="color:var(--err); padding:20px; text-align:center;">Gagal memuat: ${esc(d.error)}</div>`;
        return;
      }
      galeriTotalPages = d.total_pages || 1;
      const totalBadge = document.getElementById('galeri-total-badge');
      if(totalBadge) totalBadge.textContent = `${d.total.toLocaleString('id-ID')} Hadis Selesai`;
      const pageInfo = document.getElementById('galeri-page-info');
      if(pageInfo) pageInfo.textContent = `Hal ${d.page} dari ${galeriTotalPages} (${d.total} total)`;
      
      const prevBtn = document.getElementById('btn-galeri-prev');
      if(prevBtn) prevBtn.disabled = (d.page <= 1);
      const nextBtn = document.getElementById('btn-galeri-next');
      if(nextBtn) nextBtn.disabled = (d.page >= galeriTotalPages);

      if(!d.items || d.items.length === 0){
        container.innerHTML = `
          <div style="padding:40px; text-align:center; color:var(--mute);">
            <svg class="svg-icon" viewBox="0 0 24 24" style="width:36px; height:36px; stroke-width:1.5; margin-bottom:8px; opacity:0.6;"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            <div style="font-weight:600; color:var(--ink);">Belum ada hasil riset AI yang cocok.</div>
            <div style="font-size:12px; margin-top:4px;">Gunakan tombol "Mulai Riset Otomatis" atau sesuaikan filter pencarian.</div>
          </div>
        `;
        return;
      }

      let html = '<div style="display:flex; flex-direction:column; gap:12px;">';
      for(const item of d.items){
        let fawaidHtml = '';
        if(item.fawaid && (Array.isArray(item.fawaid) ? item.fawaid.length > 0 : String(item.fawaid).trim().length > 0)){
          fawaidHtml = formatFawaidHTML(item.fawaid, { preview: true });
        }
        
        let issueBadgesHtml = '';
        if(item.issues && item.issues.length > 0){
          if(item.issues.includes('arabic_start')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#fef2f2; color:#991b1b; border:1px solid #fecaca;">🔤 Awalan Arab</span>';
          }
          if(item.issues.includes('english_leak')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#eff6ff; color:#1e40af; border:1px solid #bfdbfe;">🇬🇧 Bahasa Inggris</span>';
          }
          if(item.issues.includes('rawi_in_fawaid')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#fdf4ff; color:#86198f; border:1px solid #f5d0fe;">🧬 Rawi di Fawā’id</span>';
          }
          if(item.issues.includes('truncated')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#fee2e2; color:#991b1b; border:1px solid #fca5a5;">⚠️ Teks Terpotong</span>';
          }
          if(item.issues.includes('bot_filler')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#fef3c7; color:#92400e; border:1px solid #fde68a;">⚠️ Redaksi Bot</span>';
          }
          if(item.issues.includes('generic_fawaid')){
            issueBadgesHtml += '<span class="badge-status" style="font-size:10.5px; background:#ffedd5; color:#9a3412; border:1px solid #fed7aa;">⚠️ Faedah Template</span>';
          }
        } else {
          issueBadgesHtml = '<span class="badge-status" style="font-size:10.5px; background:#f0fdf4; color:#166534; border:1px solid #bbf7d0;">✓ Utuh &amp; Bersih</span>';
        }

        html += `
          <div style="border:1px solid var(--border); border-radius:9px; padding:14px 16px; background:var(--card-bg); transition:border-color 0.2s; box-shadow:0 1px 3px rgba(0,0,0,0.03);">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
              <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <span style="font-weight:800; font-size:14px; color:var(--ink);">Hadis #${item.id}</span>
                <span class="badge-status" style="font-size:11px; font-weight:600; background:var(--surface-subtle);">${esc(item.source_label)}</span>
                <span class="badge-status" style="font-size:11px; background:#f0fdf4; color:#166534; border:1px solid #bbf7d0;">${esc(item.derajat)}</span>
                ${issueBadgesHtml}
              </div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-sm" onclick="auditSingleHadisAI(${item.id})" style="border:1px solid var(--border); background:#ffffff; font-size:11px; padding:3px 9px; display:inline-flex; align-items:center; gap:4px;" title="Audit & perbaiki hadis ini langsung via model auditor terpilih">
                  <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24" style="color:var(--primary);"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg> Audit AI
                </button>
                <button class="btn btn-sm btn-gold" onclick="bukaHadisDiEditor(${item.id})" style="font-size:11px; padding:3px 9px;" title="Buka hadis ini di AI Studio"><svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg> Buka di Editor</button>
              </div>
            </div>
            <div style="direction:rtl; font-family:'Amiri', 'Scheherazade New', serif; font-size:18px; line-height:1.8; background:var(--surface-subtle); padding:12px 14px; border-radius:8px; margin-bottom:10px; border:1px solid var(--border); color:var(--ink);">${esc(item.matan_ar)}</div>
            <div style="font-size:13.5px; line-height:1.6; color:var(--ink); margin-bottom:8px;">
              <b>Terjemahan Baku:</b> ${esc(item.terjemah)}
            </div>
            ${fawaidHtml ? `
              <div style="margin-top:10px;">
                <div style="font-size:11.5px; font-weight:700; color:var(--gold); margin-bottom:4px; letter-spacing:0.3px; text-transform:uppercase;">📌 Intisari Fawā’id Ilmiah:</div>
                ${fawaidHtml}
              </div>
            ` : ''}
          </div>
        `;
      }
      html += '</div>';
      container.innerHTML = html;
    })
    .catch(e => {
      if(loading) loading.style.display = 'none';
      container.innerHTML = `<div style="color:var(--err); padding:20px; text-align:center;">Error koneksi: ${esc(e.message)}</div>`;
    });
}

function jalankanScanAuditGaleri(isSilent = false){
  const btn = document.getElementById('btn-scan-audit-galeri');
  const summary = document.getElementById('galeri-audit-status-summary');
  const box = document.getElementById('galeri-audit-results-box');
  const chips = document.getElementById('galeri-audit-chips');
  if(btn && !isSilent) { btn.disabled = true; btn.textContent = '⏳ Memindai...'; }
  if(summary && !isSilent) summary.innerHTML = '<span>Sedang memindai database galeri...</span>';

  fetch('/api/ai_gallery_audit/scan')
    .then(r => r.json())
    .then(d => {
      if(btn) { btn.disabled = false; btn.textContent = '🔍 Pindai Kualitas'; }
      if(!d.ok){
        if(summary) summary.innerHTML = `<span style="color:var(--err);">Gagal: ${esc(d.error)}</span>`;
        return;
      }
      galeriFlaggedIds = d.flagged_ids || [];
      const totalAnomali = d.issue_counts ? d.issue_counts.total_anomalies : 0;
      
      if(summary){
        if(totalAnomali === 0){
          summary.innerHTML = `<span style="color:var(--ok); font-weight:700;">✅ Galeri 100% Bersih &amp; Terverifikasi (${d.total_ai.toLocaleString('id-ID')} Hadis)</span>`;
        } else {
          summary.innerHTML = `<span style="color:#b45309; font-weight:700;">⚠️ Ditemukan ${totalAnomali.toLocaleString('id-ID')} Hadis Perlu Perbaikan</span>`;
        }
      }

      if(box){
        box.style.display = 'block';
        chips.innerHTML = `
          <span class="badge-status" style="background:#f1f5f9; color:#334155; font-size:11.5px;">📦 Total Riset: <b>${d.total_ai.toLocaleString('id-ID')}</b></span>
          <span class="badge-status" style="background:${(d.issue_counts.arabic_start || 0) > 0 ? '#fef2f2' : '#f0fdf4'}; color:${(d.issue_counts.arabic_start || 0) > 0 ? '#991b1b' : '#166534'}; font-size:11.5px;">
            🔤 Awalan Arab: <b>${d.issue_counts.arabic_start || 0}</b>
          </span>
          <span class="badge-status" style="background:${(d.issue_counts.english_leak || 0) > 0 ? '#eff6ff' : '#f0fdf4'}; color:${(d.issue_counts.english_leak || 0) > 0 ? '#1e40af' : '#166534'}; font-size:11.5px;">
            🇬🇧 Bahasa Inggris: <b>${d.issue_counts.english_leak || 0}</b>
          </span>
          <span class="badge-status" style="background:${(d.issue_counts.rawi_in_fawaid || 0) > 0 ? '#fdf4ff' : '#f0fdf4'}; color:${(d.issue_counts.rawi_in_fawaid || 0) > 0 ? '#86198f' : '#166534'}; font-size:11.5px;">
            🧬 Rawi di Fawā’id: <b>${d.issue_counts.rawi_in_fawaid || 0}</b>
          </span>
          <span class="badge-status" style="background:${d.issue_counts.bot_fillers > 0 ? '#fffbeb' : '#f0fdf4'}; color:${d.issue_counts.bot_fillers > 0 ? '#92400e' : '#166534'}; font-size:11.5px;">
            🤖 Kalimat Bot AI: <b>${d.issue_counts.bot_fillers}</b>
          </span>
          <span class="badge-status" style="background:${d.issue_counts.truncated > 0 ? '#fef2f2' : '#f0fdf4'}; color:${d.issue_counts.truncated > 0 ? '#991b1b' : '#166534'}; font-size:11.5px;">
            ✂️ Teks Terpotong: <b>${d.issue_counts.truncated}</b>
          </span>
          <span class="badge-status" style="background:${d.issue_counts.generic_fawaid > 0 ? '#fff7ed' : '#f0fdf4'}; color:${d.issue_counts.generic_fawaid > 0 ? '#c2410c' : '#166534'}; font-size:11.5px;">
            📝 Faedah Template: <b>${d.issue_counts.generic_fawaid}</b>
          </span>
        `;
      }
    })
    .catch(e => {
      if(btn) { btn.disabled = false; btn.textContent = '🔍 Pindai Kualitas'; }
      if(summary && !isSilent) summary.innerHTML = `<span style="color:var(--err);">Error: ${esc(e.message)}</span>`;
    });
}

function bersihkanArtefakGaleriCepat(){
  const btn = document.getElementById('btn-clean-artefak-galeri');
  if(!confirm('Bersihkan seluruh kalimat pengantar bot AI ("Berikut...", "Saya akan...", "Sure,...") dari terjemahan hadis yang sudah diriset?\n\nProses ini dilakukan langsung di SQLite tanpa memakan kuota token AI.')) return;
  if(btn) { btn.disabled = true; btn.textContent = '⏳ Membersihkan...'; }

  fetch('/api/ai_gallery_audit/clean_heuristics', { method: 'POST' })
    .then(r => r.json())
    .then(d => {
      if(btn) { btn.disabled = false; btn.textContent = '⚡ Bersihkan Kata Pembuka AI'; }
      if(d.ok){
        showToast(`✅ Berhasil membersihkan redaksi pada ${d.cleaned_count} hadis!`, 'ok', 4000);
        jalankanScanAuditGaleri();
        muatGaleriAI(galeriCurPage);
      } else {
        showToast('Gagal membersihkan: ' + (d.error || 'Unknown error'), 'err');
      }
    })
    .catch(e => {
      if(btn) { btn.disabled = false; btn.textContent = '⚡ Bersihkan Kata Pembuka AI'; }
      showToast('Error koneksi: ' + e.message, 'err');
    });
}

async function auditSingleHadisAI(hid){
  const model = document.getElementById('galeri-audit-model').value || 'ag/gemini-3.6-flash-low';
  showToast(`⏳ Al-Muhaqqiq sedang mengaudit Hadis #${hid} via [${model}]...`, 'info', 4000);
  try {
    const res = await fetch('/api/ai_gallery_audit/repair_single', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hadis_id: hid, model })
    });
    const d = await res.json();
    if(d.ok){
      showToast(`✅ Hadis #${hid} berhasil diaudit & disempurnakan!`, 'ok', 4000);
      muatGaleriAI(galeriCurPage);
      muatTemplateCount();
    } else {
      showToast(`Gagal audit Hadis #${hid}: ` + (d.error || 'Error'), 'err', 5000);
    }
  } catch(e) {
    showToast(`Error koneksi audit Hadis #${hid}: ` + e.message, 'err', 5000);
  }
}

async function mulaiBatchAutoAuditGaleri(){
  if(isGaleriAuditRunning) return;
  if(!galeriFlaggedIds || galeriFlaggedIds.length === 0){
    alert('Silakan klik "Pindai Kualitas" terlebih dahulu untuk mendeteksi hadis yang perlu perbaikan.');
    return;
  }
  const model = document.getElementById('galeri-audit-model').value || 'ag/gemini-3.6-flash-low';
  if(!confirm(`Mulai proses perbaikan otomatis untuk ${galeriFlaggedIds.length} hadis bermasalah menggunakan model [${model}]?`)) return;

  isGaleriAuditRunning = true;
  document.getElementById('btn-perbaiki-semua-ai').style.display = 'none';
  document.getElementById('btn-stop-audit-ai').style.display = 'inline-block';
  const progressWrap = document.getElementById('galeri-audit-progress-wrap');
  const progressText = document.getElementById('galeri-audit-progress-text');
  const progressPercent = document.getElementById('galeri-audit-progress-percent');
  const progressBar = document.getElementById('galeri-audit-progress-bar');
  if(progressWrap) progressWrap.style.display = 'block';

  let doneCount = 0;
  const totalAudit = galeriFlaggedIds.length;

  for(const hid of [...galeriFlaggedIds]){
    if(!isGaleriAuditRunning) break;
    if(progressText) progressText.textContent = `Memperbaiki Hadis #${hid} via [${model}] (${doneCount + 1}/${totalAudit})...`;
    try {
      const res = await fetch('/api/ai_gallery_audit/repair_single', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hadis_id: hid, model })
      });
      const d = await res.json();
      if(d.ok){
        doneCount++;
        const pct = Math.round((doneCount / totalAudit) * 100);
        if(progressPercent) progressPercent.textContent = `${pct}%`;
        if(progressBar) progressBar.style.width = `${pct}%`;
      }
    } catch(e) {
      console.error(`Audit error on #${hid}:`, e);
    }
    await new Promise(r => setTimeout(r, 600));
  }

  isGaleriAuditRunning = false;
  document.getElementById('btn-perbaiki-semua-ai').style.display = 'inline-block';
  document.getElementById('btn-stop-audit-ai').style.display = 'none';
  if(progressText) progressText.textContent = `✅ Selesai! Berhasil menyempurnakan ${doneCount} hadis.`;
  jalankanScanAuditGaleri();
  muatGaleriAI(galeriCurPage);
  muatTemplateCount();
}

function hentikanBatchAutoAuditGaleri(){
  isGaleriAuditRunning = false;
  document.getElementById('btn-perbaiki-semua-ai').style.display = 'inline-block';
  document.getElementById('btn-stop-audit-ai').style.display = 'none';
  const progressText = document.getElementById('galeri-audit-progress-text');
  if(progressText) progressText.textContent = '⏹ Proses audit dihentikan.';
}

function bukaHadisDiEditor(hadisId){
  const dlg = document.getElementById('dlg_galeri_ai');
  if(dlg) dlg.close();
  pindahNav('ai');
  document.getElementById('ai-hid').value = hadisId;
  ambilHadis();
  showToast(`Hadis #${hadisId} dimuat ke AI Studio.`, 'ok', 3000);
}

/* ========================================================
   LOGIKA JAVASCRIPT PUSAT AUDIT KRITIS (AL-MUHAQQIQ)
   ======================================================== */
let CURRENT_AUDIT_DATA = null;
let AUDIT_QUEUE_PAGE = 1;
let AUDIT_QUEUE_TOTAL_PAGES = 1;
let AUDIT_BATCH_INTERVAL = null;
let IS_AUDIT_RUNNING = false;

function pindahSubAudit(sub){
  document.querySelectorAll('.audit-subnav-btn').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById('subbtn-audit-' + sub);
  if(btn) btn.classList.add('active');

  const pSingle = document.getElementById('subpanel-audit-single');
  const pBatch = document.getElementById('subpanel-audit-batch');
  const pQueue = document.getElementById('subpanel-audit-queue');

  if(pSingle) pSingle.style.display = (sub === 'single') ? 'block' : 'none';
  if(pBatch) pBatch.style.display = (sub === 'batch') ? 'block' : 'none';
  if(pQueue) pQueue.style.display = (sub === 'queue') ? 'block' : 'none';

  if(sub === 'batch'){
    pollBatchAuditStatus();
    if(!AUDIT_BATCH_INTERVAL){
      AUDIT_BATCH_INTERVAL = setInterval(pollBatchAuditStatus, 2000);
    }
  } else {
    if(AUDIT_BATCH_INTERVAL){
      clearInterval(AUDIT_BATCH_INTERVAL);
      AUDIT_BATCH_INTERVAL = null;
    }
  }

  if(sub === 'queue'){
    muatAntreanAudit(AUDIT_QUEUE_PAGE);
  }
}

// Preset Satset Controls
function pilihPresetLimit(val, btn){
  const sel = document.getElementById('batch-audit-limit');
  if(sel) sel.value = val;
  const grp = document.getElementById('pill-limit-group');
  if(grp){
    grp.querySelectorAll('.quick-pill').forEach(b => b.classList.remove('active'));
  }
  if(btn) btn.classList.add('active');

  // Sinkronkan ke preset limit Mesin 2 agar serasi
  const selRes = document.getElementById('batch-audit-resolver-limit');
  if(selRes) selRes.value = val;
  const grpRes = document.getElementById('pill-limit-resolver-group');
  if(grpRes){
    grpRes.querySelectorAll('.quick-pill').forEach(b => {
      if(parseInt(b.getAttribute('data-val')) === val) b.classList.add('active');
      else b.classList.remove('active');
    });
  }
  const lblRes = document.getElementById('label-target-resolver-info');
  if(lblRes){
    lblRes.textContent = val >= 38932 ? 'Semua Sisa Hadis Kuning' : Number(val).toLocaleString('id-ID') + ' Hadis';
  }
}

function pilihPresetLimitResolver(val, btn){
  const sel = document.getElementById('batch-audit-resolver-limit');
  if(sel) sel.value = val;
  const grp = document.getElementById('pill-limit-resolver-group');
  if(grp){
    grp.querySelectorAll('.quick-pill').forEach(b => b.classList.remove('active'));
  }
  if(btn) btn.classList.add('active');
  const lbl = document.getElementById('label-target-resolver-info');
  if(lbl){
    lbl.textContent = val >= 38932 ? 'Semua Sisa Hadis Kuning' : Number(val).toLocaleString('id-ID') + ' Hadis';
  }
}


function pilihPresetWorkerResolver(val, btn){
  const sel = document.getElementById('batch-audit-resolver-concurrency');
  if(sel) sel.value = val;
  const grp = document.getElementById('pill-worker-resolver-group');
  if(grp){
    grp.querySelectorAll('.quick-pill').forEach(b => b.classList.remove('active'));
  }
  if(btn) btn.classList.add('active');
  try {
    localStorage.setItem('saung_resolver_concurrency', val);
  } catch(e){}
}

function initResolverWorker(){
  const saved = parseInt(localStorage.getItem('saung_resolver_concurrency')) || 1;
  const sel = document.getElementById('batch-audit-resolver-concurrency');
  if(sel) sel.value = saved;
  const grp = document.getElementById('pill-worker-resolver-group');
  if(grp){
    grp.querySelectorAll('.quick-pill').forEach(b => {
      const bVal = parseInt(b.getAttribute('data-val') || b.textContent);
      if(bVal === saved){
        b.classList.add('active');
      } else {
        b.classList.remove('active');
      }
    });
  }
}

function pilihPresetWorker(val, btn){
  const sel = document.getElementById('batch-audit-concurrency');
  if(sel) sel.value = val;
  const grp = document.getElementById('pill-worker-group');
  if(grp){
    grp.querySelectorAll('.quick-pill').forEach(b => b.classList.remove('active'));
  }
  if(btn) btn.classList.add('active');
}

function updateAuditStatCards(st, cp){
  if(!st) return;
  const elTotal = document.getElementById('stat-audit-total');
  const elReady = document.getElementById('stat-audit-ready');
  const elVerif = document.getElementById('stat-audit-verified');
  const elFixed = document.getElementById('stat-audit-fixed');

  if(elTotal) elTotal.textContent = Number(st.total_hadis || 38932).toLocaleString('id-ID');
  if(elReady) elReady.textContent = Number(st.total_with_translation || 38932).toLocaleString('id-ID');
  if(elVerif) elVerif.textContent = Number(st.total_audited || 0).toLocaleString('id-ID');
  if(elFixed) elFixed.textContent = Number(st.total_remediated_logs || 0).toLocaleString('id-ID');

  // Update 4 Kartu Analitik Transparansi
  const elVCount = document.getElementById('stat-verified-count');
  const elVSub = document.getElementById('stat-verified-sub');
  const elRCount = document.getElementById('stat-reviewed-count');
  const elFCount = document.getElementById('stat-failed-count');
  const elPCount = document.getElementById('stat-pending-count');
  const elRetryBadge = document.getElementById('count-retry-badge');
  const btnRetry = document.getElementById('btn-retry-failed-audit');

  const vCount = st.verified_count || 0;
  const rCount = st.reviewed_count || 0;
  const fCount = st.failed_count || 0;
  const pCount = st.pending_count || Math.max(0, 38932 - (vCount + rCount + fCount));
  const totalAll = st.total_hadis || 38932;
  const passPct = totalAll > 0 ? ((vCount / totalAll) * 100).toFixed(1) : '0';

  if(elVCount) elVCount.textContent = Number(vCount).toLocaleString('id-ID');
  if(elVSub) elVSub.textContent = `${passPct}% kelulusan dari total korpus`;
  if(elRCount) elRCount.textContent = Number(rCount).toLocaleString('id-ID');
  if(elFCount) elFCount.textContent = Number(fCount).toLocaleString('id-ID');
  if(elPCount) elPCount.textContent = Number(pCount).toLocaleString('id-ID');
  if(elRetryBadge) elRetryBadge.textContent = Number(fCount).toLocaleString('id-ID');

  const elReviewedBadge = document.getElementById('count-reviewed-badge');
  if(elReviewedBadge) elReviewedBadge.textContent = Number(rCount).toLocaleString('id-ID');
  const btnResolveReviewed = document.getElementById('btn-resolve-reviewed-audit');
  if(btnResolveReviewed){
    if(rCount === 0){
      btnResolveReviewed.disabled = true;
      btnResolveReviewed.style.opacity = '0.45';
      btnResolveReviewed.style.cursor = 'not-allowed';
    } else {
      btnResolveReviewed.disabled = false;
      btnResolveReviewed.style.opacity = '1';
      btnResolveReviewed.style.cursor = 'pointer';
    }
  }

  if(btnRetry){
    if(fCount === 0){
      btnRetry.disabled = true;
      btnRetry.style.opacity = '0.45';
      btnRetry.style.cursor = 'not-allowed';
      btnRetry.classList.remove('pulse-retry');
    } else {
      btnRetry.disabled = false;
      btnRetry.style.opacity = '1';
      btnRetry.style.cursor = 'pointer';
      btnRetry.classList.add('pulse-retry');
    }
  }

  // Progress Bar Korpus
  const totalDone = vCount + rCount + fCount;
  const pctDone = totalAll > 0 ? ((totalDone / totalAll) * 100).toFixed(1) : '0';
  const barText = document.getElementById('bar-audit-text');
  const barFill = document.getElementById('bar-audit-fill');
  const barSpeed = document.getElementById('bar-audit-speed');

  if(barText) barText.textContent = `${Number(totalDone).toLocaleString('id-ID')} / ${Number(totalAll).toLocaleString('id-ID')} Hadis (${pctDone}%)`;
  if(barFill) barFill.style.width = `${pctDone}%`;

  if(barSpeed && cp){
    if(cp.status === 'running' || cp.running){
      barSpeed.innerHTML = `<span style="color:#0284c7; font-weight:700;">⚡ Memproses Hadis #${cp.current_hadis_id || cp.last_id || '...'}</span> (${Number(cp.audited_count || 0).toLocaleString('id-ID')} batch tuntas)`;
    } else if(cp.status === 'completed'){
      barSpeed.innerHTML = `<span style="color:#059669; font-weight:700;">✔ Selesai Diproses (${Number(cp.audited_count || 0).toLocaleString('id-ID')} hadis)</span>`;
    } else if(cp.status === 'quota_exhausted'){
      barSpeed.innerHTML = `<span style="color:#dc2626; font-weight:700;">⚠️ Token Habis: #${cp.last_id || 0}</span>`;
    } else if(cp.last_id){
      barSpeed.textContent = `Posisi terakhir: Hadis #${cp.last_id}`;
    }
  }
}

function muatAuditStats(){
  fetch('/api/audit/critical_stats')
    .then(r => r.json())
    .then(d => {
      if(!d.ok) return;
      updateAuditStatCards(d.stats || {}, {});
    })
    .catch(e => console.error('Error muatAuditStats:', e));
}

function muatModelAuditList(){
  const savedModelPrimary = localStorage.getItem('saung_audit_model') || 'cbai/deepseek-v4.1-flash';
  const savedModelResolver = localStorage.getItem('saung_resolver_model') || 'XKiro/qwen/qwen3.8-max:free';

  fetch('/api/ai_models')
    .then(r => r.json())
    .then(d => {
      const selPrim = document.getElementById('audit-model-select');
      const selResv = document.getElementById('resolver-model-select');
      if(!selPrim && !selResv) return;

      const activeIds = d.active_ids || [];
      const groups = d.groups || {};

      function buildModelOptions(savedVal, defaultVal){
        const targetVal = savedVal || defaultVal;
        let html = '';

        // Group 1: Model Rekomendasi Pilihan
        html += '<optgroup label="Model Rekomendasi (Deep Reasoning & Free)">';
        const recs = [
          {id: 'XKiro/qwen/qwen3.8-max:free', name: 'Qwen 3.8 Max (XKiro Free · High Accuracy)'},
          {id: 'cbai/deepseek-v4.1-flash', name: 'DeepSeek V4.1 Flash (0.9s · Ultra Cepat Sanad & Rijal)'},
          {id: 'qd/qfmodel', name: 'Qwen 3.8 Flash (Qoder Free)'},
          {id: 'Th/qwen3.8-flash:free', name: 'Qwen 3.8 Flash (Th Free)'},
          {id: 'ag/gemini-3.8-flash-high', name: 'Gemini 3.8 Flash High (Antigravity · Deep Turats)'},
          {id: 'ag/claude-sonnet-4-6', name: 'Claude Sonnet 4.6 (Antigravity · Pakar Syarah)'}
        ];
        recs.forEach(r => {
          const isSel = (r.id === targetVal) ? ' selected' : '';
          html += `<option value="${r.id}"${isSel}>${r.name}</option>`;
        });
        html += '</optgroup>';

        // Label khusus dan urutan prioritas provider
        const provMeta = {
          'ag': { title: 'Provider: Antigravity (Semua 20 Model Lengkap)', order: 1 },
          'XKiro': { title: 'Provider: XKiro (Qwen 3.8 Max Free)', order: 2 },
          'qd': { title: 'Provider: Qoder (Qwen 3.8 Flash Free)', order: 3 },
          'Th': { title: 'Provider: Th Provider (Free)', order: 4 },
          'cbai': { title: 'Provider: CBAI (DeepSeek V4.1 Flash)', order: 5 },
          'Zm': { title: 'Provider: ZM (Claude, GPT, MiMo)', order: 6 },
          'combo': { title: 'Provider: Combo Routing', order: 7 }
        };

        const sortedProvs = Object.keys(groups).sort((a, b) => {
          const ordA = provMeta[a]?.order ?? 99;
          const ordB = provMeta[b]?.order ?? 99;
          return ordA - ordB;
        });

        sortedProvs.forEach(prov => {
          const items = groups[prov] || [];
          const labelTitle = provMeta[prov]?.title || `Provider: ${prov.toUpperCase()} (${items.length} Model)`;
          html += `<optgroup label="${labelTitle}">`;
          items.forEach(item => {
            const mid = item.id || '';
            const isSel = (mid === targetVal) ? ' selected' : '';
            // Tampilkan SEMUA model di grupnya masing-masing tanpa filter
            let descName = mid;
            if(mid.startsWith('ag/')){
              descName = mid + ' (Antigravity)';
            }
            html += `<option value="${mid}"${isSel}>${descName}</option>`;
          });
          html += '</optgroup>';
        });

        return html;
      }

      if(selPrim){
        selPrim.innerHTML = buildModelOptions(savedModelPrimary, 'cbai/deepseek-v4.1-flash');
        simpanPilihanModelAudit();
      }
      if(selResv){
        selResv.innerHTML = buildModelOptions(savedModelResolver, 'XKiro/qwen/qwen3.8-max:free');
        simpanPilihanModelResolver();
      }
    })
    .catch(e => console.error('Error muatModelAuditList:', e));
}

function simpanPilihanModelResolver(){
  const sel = document.getElementById('resolver-model-select');
  if(!sel) return;
  const val = sel.value;
  localStorage.setItem('saung_resolver_model', val);
}


let CONSOLES_COLLAPSED = false;
function toggleConsolesVisibility(){
  CONSOLES_COLLAPSED = !CONSOLES_COLLAPSED;
  const wrap = document.getElementById('dual-consoles-wrapper');
  const label = document.getElementById('label-toggle-consoles');
  if(wrap){
    wrap.style.display = CONSOLES_COLLAPSED ? 'none' : 'grid';
  }
  if(label){
    label.textContent = CONSOLES_COLLAPSED ? 'Tampilkan Konsol' : 'Ciutkan Konsol';
  }
}

function salinLogMesin(mesin){
  const text = (mesin === 'primary') ? (DUAL_LOGS.primary || '') : (DUAL_LOGS.resolver || '');
  if(!text || text.trim() === ''){
    showToast(`Log ${mesin === 'primary' ? 'Mesin 1' : 'Mesin 2'} masih kosong.`, 'info', 2000);
    return;
  }
  navigator.clipboard.writeText(text).then(() => {
    showToast(`Log ${mesin === 'primary' ? 'Mesin 1' : 'Mesin 2'} berhasil disalin ke clipboard!`, 'ok', 2500);
  }).catch(() => {
    showToast('Gagal menyalin log.', 'err', 2000);
  });
}

function bersihkanLogMesin(mesin){
  if(mesin === 'primary'){
    DUAL_LOGS.primary = '';
    const box = document.getElementById('batch-audit-log-box-primary');
    if(box) box.textContent = '(Log dibersihkan secara lokal)';
  } else {
    DUAL_LOGS.resolver = '';
    const box = document.getElementById('batch-audit-log-box-resolver');
    if(box) box.textContent = '(Log dibersihkan secara lokal)';
  }
}

function simpanPilihanModelAudit(){
  const sel = document.getElementById('audit-model-select');
  if(!sel) return;
  const val = sel.value;
  localStorage.setItem('saung_audit_model', val);

  const badge = document.getElementById('audit-model-badge');
  if(badge){
    if(val.includes('high') || val.includes('thinking') || val.includes('sonnet') || val.includes('opus')){
      badge.textContent = 'Mode: Deep Critical Audit (Penalaran Mendalam)';
      badge.style.background = '#e0f2fe';
      badge.style.color = '#0369a1';
    } else {
      badge.textContent = 'Mode: Standard Fast Audit';
      badge.style.background = '#f1f5f9';
      badge.style.color = '#475569';
    }
  }
}

function jalankanSingleAudit(){
  if(IS_AUDIT_RUNNING){
    showToast('Audit sedang berjalan, harap tunggu sebentar...', 'warn', 2500);
    return;
  }

  const inputEl = document.getElementById('input-audit-id');
  const hid = parseInt(inputEl.value) || 1;
  const selModel = document.getElementById('audit-model-select');
  const model = selModel ? selModel.value : 'ag/gemini-3.8-flash-high';

  IS_AUDIT_RUNNING = true;
  const btnRun = document.getElementById('btn-run-audit');
  if(btnRun) btnRun.disabled = true;

  document.getElementById('audit-placeholder').style.display = 'none';
  document.getElementById('audit-result-container').style.display = 'none';
  document.getElementById('audit-loading-indicator').style.display = 'inline-flex';

  fetch('/api/audit/single_eval', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({hadis_id: hid, model: model})
  })
    .then(r => r.json())
    .then(data => {
      IS_AUDIT_RUNNING = false;
      if(btnRun) btnRun.disabled = false;
      document.getElementById('audit-loading-indicator').style.display = 'none';

      if(!data.ok){
        showToast('Gagal menjalankan audit: ' + (data.error || 'Terjadi kesalahan.'), 'err', 5000);
        document.getElementById('audit-placeholder').style.display = 'block';
        return;
      }

      CURRENT_AUDIT_DATA = data;
      renderAuditResult(data);
      showToast(`Audit Hadis #${hid} selesai dalam ${data.elapsed_seconds}s!`, 'ok', 3000);
    })
    .catch(err => {
      IS_AUDIT_RUNNING = false;
      if(btnRun) btnRun.disabled = false;
      document.getElementById('audit-loading-indicator').style.display = 'none';
      document.getElementById('audit-placeholder').style.display = 'block';
      showToast('Koneksi terputus saat audit: ' + err.message, 'err', 5000);
    });
}

function renderAuditResult(data){
  const res = data.audit_result || {};
  const rec = data.original_record || {};
  const hid = data.hadis_id || rec.id;

  const score = parseInt(res.audit_score) || 0;
  const verdict = res.verdict || 'PERLU_REVISI';
  const pillars = res.pillar_scores || {};
  const findings = res.findings || [];
  const rem = res.remediation || {};

  // Badge Skor & Verdict
  const scoreBadge = document.getElementById('audit-score-badge');
  const scoreNum = document.getElementById('audit-score-number');
  const verdictBadge = document.getElementById('audit-verdict-badge');
  const elapsedBadge = document.getElementById('audit-elapsed-badge');
  const titleEl = document.getElementById('audit-hadis-title');
  const modelEl = document.getElementById('audit-model-used');

  if(scoreNum) scoreNum.textContent = score;
  if(scoreBadge){
    scoreBadge.className = 'audit-score-badge-lg ' + (score >= 80 ? 'score-pass' : (score >= 60 ? 'score-warn' : 'score-fail'));
  }

  if(verdictBadge){
    verdictBadge.textContent = verdict.replace('_', ' ');
    if(verdict === 'LULUS_SEMPURNA'){
      verdictBadge.style.background = '#dcfce7';
      verdictBadge.style.color = '#15803d';
    } else if(verdict === 'PERLU_REVISI'){
      verdictBadge.style.background = '#fef3c7';
      verdictBadge.style.color = '#b45309';
    } else {
      verdictBadge.style.background = '#fee2e2';
      verdictBadge.style.color = '#b91c1c';
    }
  }

  if(elapsedBadge) elapsedBadge.textContent = `Waktu: ${data.elapsed_seconds || '-'}s`;
  if(titleEl) titleEl.textContent = `Hadis #${hid} — ${rec.sumber || 'Kutubus Sittah'} (${rec.status_lama || 'Shahih'})`;
  if(modelEl) modelEl.textContent = `Auditor Model: ${data.model_used || '-'}`;

  // Meteran 5 Pilar
  const pilarMap = [
    {key: 'matan_ar', id: 'matan', defColor: '#10b981'},
    {key: 'terjemah', id: 'terjemah', defColor: '#3b82f6'},
    {key: 'sanad', id: 'sanad', defColor: '#8b5cf6'},
    {key: 'derajat', id: 'derajat', defColor: '#059669'},
    {key: 'fawaid', id: 'fawaid', defColor: '#f59e0b'}
  ];

  pilarMap.forEach(p => {
    const val = pillars[p.key] !== undefined ? parseInt(pillars[p.key]) : 70;
    const txtEl = document.getElementById(`score-pilar-${p.id}`);
    const barEl = document.getElementById(`bar-pilar-${p.id}`);
    if(txtEl) txtEl.textContent = val + '%';
    if(barEl){
      barEl.style.width = Math.max(5, Math.min(100, val)) + '%';
      barEl.style.background = val >= 80 ? '#10b981' : (val >= 60 ? '#f59e0b' : '#ef4444');
    }
  });

  // Ringkasan Tahqiq
  const summaryEl = document.getElementById('audit-summary-text');
  if(summaryEl) summaryEl.textContent = res.summary_tahqiq || 'Tidak ada ringkasan catatan dari auditor.';

  // Findings List
  const findingsCountEl = document.getElementById('audit-findings-count');
  const findingsListEl = document.getElementById('audit-findings-list');
  if(findingsCountEl) findingsCountEl.textContent = findings.length;

  if(findingsListEl){
    if(findings.length === 0){
      findingsListEl.innerHTML = '<div style="font-size:12.5px; color:#059669; padding:10px; background:#ecfdf5; border-radius:6px;">✔ Tidak ditemukan kejanggalan atau kekeliruan kritis pada hadis ini.</div>';
    } else {
      let fHtml = '';
      findings.forEach(f => {
        const lvl = (f.level || 'warning').toLowerCase();
        const fClass = lvl === 'error' ? 'finding-error' : (lvl === 'info' ? 'finding-info' : 'finding-warning');
        const badgeColor = lvl === 'error' ? '#ef4444' : (lvl === 'info' ? '#0284c7' : '#f59e0b');
        fHtml += `
          <div class="finding-item ${fClass}">
            <div style="font-weight:700; display:flex; justify-content:space-between; margin-bottom:2px;">
              <span>[${(f.pillar || 'pilar').toUpperCase()}] ${escapeHtml(f.issue || '-')}</span>
              <span style="font-size:11px; text-transform:uppercase; color:${badgeColor}; font-weight:800;">${lvl}</span>
            </div>
            <div style="color:var(--ink-secondary); font-size:12px;">Solusi: ${escapeHtml(f.recommendation || '-')}</div>
          </div>
        `;
      });
      findingsListEl.innerHTML = fHtml;
    }
  }

  // Komparasi Side-by-Side
  // Kolom Kiri (Lama)
  const pOldStatus = document.getElementById('pane-old-status');
  const pOldMatan = document.getElementById('pane-old-matan');
  const pOldTerjemah = document.getElementById('pane-old-terjemah');
  const pOldFawaid = document.getElementById('pane-old-fawaid');

  if(pOldStatus) pOldStatus.textContent = rec.data_status || 'terjemah_ai';
  if(pOldMatan) pOldMatan.textContent = rec.matan_ar || '(Kosong)';
  if(pOldTerjemah) pOldTerjemah.textContent = rec.terjemah || '(Belum ada terjemahan)';
  if(pOldFawaid) pOldFawaid.textContent = formatFawaidDisplay(rec.fawaid);

  // Kolom Kanan (Usulan Baru)
  const pNewStatus = document.getElementById('pane-new-status');
  const pNewMatan = document.getElementById('pane-new-matan');
  const pNewTerjemah = document.getElementById('pane-new-terjemah');
  const pNewFawaid = document.getElementById('pane-new-fawaid');

  if(pNewStatus) pNewStatus.textContent = rem.status_suggested || rec.status_lama || 'verified_audit';
  if(pNewMatan) pNewMatan.textContent = rem.matan_ar_clean || rec.matan_ar || '-';
  if(pNewTerjemah) pNewTerjemah.textContent = rem.terjemah_clean || rec.terjemah || '-';
  if(pNewFawaid) pNewFawaid.textContent = formatFawaidDisplay(rem.fawaid_clean || rec.fawaid);

  document.getElementById('audit-result-container').style.display = 'block';
  document.getElementById('audit-result-container').scrollIntoView({behavior: 'smooth'});
}

function formatFawaidDisplay(fw){
  if(!fw) return '(Belum ada fawa\'id)';
  if(typeof fw === 'string' && fw.startsWith('[')){
    try {
      const arr = JSON.parse(fw);
      return arr.map((item, idx) => `${idx + 1}. ${item}`).join('\n\n');
    } catch(e){
      return fw;
    }
  }
  return fw;
}

function terapkanRemediasiAktif(){
  if(!CURRENT_AUDIT_DATA || !CURRENT_AUDIT_DATA.audit_result){
    showToast('Belum ada hasil audit aktif untuk diterapkan.', 'err', 3000);
    return;
  }

  const hid = CURRENT_AUDIT_DATA.hadis_id;
  const rem = CURRENT_AUDIT_DATA.audit_result.remediation;
  const model = CURRENT_AUDIT_DATA.model_used || 'system';

  if(!rem){
    showToast('Data usulan perbaikan kosong.', 'err', 3000);
    return;
  }

  const btn = document.getElementById('btn-apply-remediation');
  if(btn) btn.disabled = true;

  fetch('/api/audit/apply_fix', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      hadis_id: hid,
      remediation: rem,
      model: model
    })
  })
    .then(r => r.json())
    .then(d => {
      if(btn) btn.disabled = false;
      if(d.ok){
        showToast(`✔ Berhasil! Hadis #${hid} telah diremediasi dan berstatus verified_audit.`, 'ok', 4000);
        const pOldStatus = document.getElementById('pane-old-status');
        if(pOldStatus){
          pOldStatus.textContent = 'verified_audit';
          pOldStatus.style.background = '#dcfce7';
          pOldStatus.style.color = '#15803d';
        }
        muatAuditStats();
      } else {
        showToast('Gagal menerapkan remediasi: ' + (d.error || 'Terjadi kesalahan.'), 'err', 4000);
      }
    })
    .catch(e => {
      if(btn) btn.disabled = false;
      showToast('Koneksi gagal: ' + e.message, 'err', 4000);
    });
}

function navigasiHadisAudit(offset){
  const inp = document.getElementById('input-audit-id');
  let val = parseInt(inp.value) || 1;
  val = Math.max(1, Math.min(38932, val + offset));
  inp.value = val;
  jalankanSingleAudit();
}

function ambilHadisAcakAudit(){
  const inp = document.getElementById('input-audit-id');
  const rnd = Math.floor(Math.random() * 38932) + 1;
  inp.value = rnd;
  jalankanSingleAudit();
}

function pilihHadisDariQueue(hadisId){
  pindahSubAudit('single');
  const inp = document.getElementById('input-audit-id');
  if(inp) inp.value = hadisId;
  jalankanSingleAudit();
}

// BATCH AUDIT CONTROLS (DUAL-ENGINE ARCHITECTURE)
let LAST_NOTIFIED_AUDIT_STATUS = null;
let CURRENT_LOG_TAB = 'primary';
let DUAL_LOGS = { primary: '', resolver: '' };

function pindahTabLog(tab){
  CURRENT_LOG_TAB = tab;
  const bP = document.getElementById('tab-log-primary');
  const bR = document.getElementById('tab-log-resolver');
  const box = document.getElementById('batch-audit-log-box');
  if(tab === 'primary'){
    if(bP){ bP.style.background = '#0284c7'; bP.style.color = '#fff'; bP.style.borderColor = '#0284c7'; }
    if(bR){ bR.style.background = '#1e293b'; bR.style.color = '#cbd5e1'; bR.style.borderColor = '#334155'; }
    if(box) box.textContent = DUAL_LOGS.primary || '(Belum ada log Mesin 1: Korpus Utama)';
  } else {
    if(bR){ bR.style.background = '#d97706'; bR.style.color = '#fff'; bR.style.borderColor = '#d97706'; }
    if(bP){ bP.style.background = '#1e293b'; bP.style.color = '#cbd5e1'; bP.style.borderColor = '#334155'; }
    if(box) box.textContent = DUAL_LOGS.resolver || '(Belum ada log Mesin 2: Hadis Kuning Qwen)';
  }
  if(box) box.scrollTop = box.scrollHeight;
}

function hentikanMesin(target){
  fetch('/api/audit/critical_batch_stop', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ target: target })
  })
    .then(r => r.json())
    .then(d => {
      showToast(d.message || 'Worker dihentikan.', 'ok', 3000);
      pollBatchAuditStatus();
      muatAuditStats();
    })
    .catch(e => showToast('Gagal menghentikan: ' + e.message, 'err', 3000));
}

function jalankanKeduaMesinSimultan(){
  if(!confirm('Jalankan Mesin 1 (Korpus Utama) DAN Mesin 2 (Hadis Kuning via Qwen Free) secara simultan bersamaan?')){
    return;
  }
  mulaiBatchAuditOtonom();
  setTimeout(() => {
    mulaiTahqiqHadisKuning(true);
  }, 1200);
}

function pollBatchAuditStatus(){
  fetch('/api/audit/critical_batch_status')
    .then(r => r.json())
    .then(d => {
      if(!d.ok) return;
      const running = d.running;
      const pid = d.pid;
      const cp = d.checkpoint || {};
      const prim = d.primary || {};
      const resv = d.resolver || {};
      const pRun = prim.running;
      const rRun = resv.running;

      DUAL_LOGS.primary = prim.logs || d.logs || '';
      DUAL_LOGS.resolver = resv.logs || '';

      // Update Live Realtime Stat Cards & Progress Bar Korpus
      if(d.stats){
        updateAuditStatCards(d.stats, cp);
        const boxR = document.getElementById('box-count-reviewed');
        if(boxR) boxR.textContent = Number(d.stats.reviewed_count || 0).toLocaleString('id-ID');
      }

      // 1. Update Mesin 1 (Primary)
      const bPrim = document.getElementById('badge-engine-primary');
      const btnStartPrim = document.getElementById('btn-start-primary');
      const btnStopPrim = document.getElementById('btn-stop-primary');
      if(bPrim){
        if(pRun){
          bPrim.style.background = '#ecfdf5';
          bPrim.style.color = '#047857';
          bPrim.style.border = '1px solid #a7f3d0';
          bPrim.innerHTML = `<span class="status-dot"></span> Aktif (PID ${prim.pid}) · ID #${prim.checkpoint?.last_id || 0}`;
        } else {
          bPrim.style.background = '#f1f5f9';
          bPrim.style.color = '#475569';
          bPrim.style.border = '1px solid #cbd5e1';
          bPrim.innerHTML = `<span class="status-dot" style="background:#94a3b8;"></span> Siap`;
        }
      }
      if(btnStartPrim) btnStartPrim.disabled = pRun;
      if(btnStopPrim) btnStopPrim.disabled = !pRun;

      // 2. Update Mesin 2 (Resolver Hadis Kuning)
      const bResv = document.getElementById('badge-engine-resolver');
      const btnStartResv = document.getElementById('btn-start-resolver');
      const btnStopResv = document.getElementById('btn-stop-resolver');
      if(bResv){
        if(rRun){
          bResv.style.background = '#fefce8';
          bResv.style.color = '#a16207';
          bResv.style.border = '1px solid #fef08a';
          bResv.innerHTML = `<span class="status-dot" style="background:#eab308;"></span> Aktif (PID ${resv.pid}) · ${resv.checkpoint?.audited_count || 0} Tuntas`;
        } else {
          bResv.style.background = '#fffbeb';
          bResv.style.color = '#78350f';
          bResv.style.border = '1px solid #fef3c7';
          bResv.innerHTML = `<span class="status-dot" style="background:#d97706;"></span> Siap`;
        }
      }
      if(btnStartResv) btnStartResv.disabled = rRun;
      if(btnStopResv) btnStopResv.disabled = !rRun;

      // 3. Update Master Turbo Controls
      const btnTurboBoth = document.getElementById('btn-turbo-both');
      const btnStopAll = document.getElementById('btn-stop-all');
      if(btnTurboBoth) btnTurboBoth.disabled = (pRun && rRun);
      if(btnStopAll) btnStopAll.disabled = (!pRun && !rRun);

      // 4. Update Header Badge Utama
      const badgeMain = document.getElementById('batch-audit-badge-status');
      if(badgeMain){
        if(pRun && rRun){
          badgeMain.style.background = 'var(--emerald-light)';
          badgeMain.style.color = 'var(--emerald)';
          badgeMain.style.border = '1px solid var(--border)';
          badgeMain.innerHTML = `<span class="status-dot"></span> Dual-Engine Aktif (Mesin 1 &amp; 2 Berjalan)`;
        } else if(pRun){
          badgeMain.style.background = 'var(--accent-light)';
          badgeMain.style.color = 'var(--accent)';
          badgeMain.style.border = '1px solid var(--border)';
          badgeMain.innerHTML = `<span class="status-dot"></span> Mesin 1 Berjalan (PID ${prim.pid})`;
        } else if(rRun){
          badgeMain.style.background = 'var(--gold-light)';
          badgeMain.style.color = 'var(--gold)';
          badgeMain.style.border = '1px solid var(--border)';
          badgeMain.innerHTML = `<span class="status-dot" style="background:var(--gold);"></span> Mesin 2 Berjalan (PID ${resv.pid})`;
        } else {
          badgeMain.style.background = 'var(--surface-subtle)';
          badgeMain.style.color = 'var(--mute)';
          badgeMain.style.border = '1px solid var(--border)';
          badgeMain.innerHTML = `<span class="status-dot" style="background:var(--mute);"></span> Mesin Siap Dijalankan`;
        }
      }

      // 5. Update Side-by-Side Dual Live Terminals
      const boxPrim = document.getElementById('batch-audit-log-box-primary');
      const boxResv = document.getElementById('batch-audit-log-box-resolver');
      const autoScrollPrim = document.getElementById('autoscroll-log-primary')?.checked ?? true;
      const autoScrollResv = document.getElementById('autoscroll-log-resolver')?.checked ?? true;

      if(boxPrim && DUAL_LOGS.primary && boxPrim.textContent !== DUAL_LOGS.primary){
        boxPrim.textContent = DUAL_LOGS.primary;
        if(autoScrollPrim){
          boxPrim.scrollTop = boxPrim.scrollHeight;
        }
      }
      if(boxResv && DUAL_LOGS.resolver && boxResv.textContent !== DUAL_LOGS.resolver){
        boxResv.textContent = DUAL_LOGS.resolver;
        if(autoScrollResv){
          boxResv.scrollTop = boxResv.scrollHeight;
        }
      }

      // Stream Status Badges
      const bStreamPrim = document.getElementById('badge-stream-status-primary');
      if(bStreamPrim){
        if(pRun){
          bStreamPrim.style.background = '#064e3b';
          bStreamPrim.style.color = '#34d399';
          bStreamPrim.innerHTML = `<span class="status-dot" style="background:#10b981;"></span> Live PID ${prim.pid}`;
        } else {
          bStreamPrim.style.background = '#1e293b';
          bStreamPrim.style.color = '#94a3b8';
          bStreamPrim.innerHTML = `<span class="status-dot" style="background:#64748b;"></span> Siap`;
        }
      }

      const bStreamResv = document.getElementById('badge-stream-status-resolver');
      if(bStreamResv){
        if(rRun){
          bStreamResv.style.background = '#78350f';
          bStreamResv.style.color = '#fde68a';
          bStreamResv.innerHTML = `<span class="status-dot" style="background:#f59e0b;"></span> Live PID ${resv.pid}`;
        } else {
          bStreamResv.style.background = '#1e293b';
          bStreamResv.style.color = '#94a3b8';
          bStreamResv.innerHTML = `<span class="status-dot" style="background:#64748b;"></span> Siap`;
        }
      }
    })
    .catch(e => console.error('Error pollBatchAuditStatus:', e));
}

function mulaiBatchAuditOtonom(){
  const limit = parseInt(document.getElementById('batch-audit-limit').value) || 50;
  const selConc = document.getElementById('batch-audit-resolver-concurrency');
  const concurrency = parseInt(selConc ? selConc.value : (document.getElementById('batch-audit-concurrency')?.value || 1)) || 1;
  const minScore = parseInt(document.getElementById('batch-audit-minscore').value) || 60;
  const autoApply = document.getElementById('batch-audit-autoapply').checked;
  const selModel = document.getElementById('audit-model-select');
  const model = selModel ? selModel.value : 'cbai/deepseek-v4.1-flash';

  fetch('/api/audit/critical_batch_start', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      limit: limit,
      concurrency: concurrency,
      min_score: minScore,
      auto_apply: autoApply,
      model: model
    })
  })
    .then(r => r.json())
    .then(d => {
      if(d.ok){
        showToast(`✔ Mesin 1: Batch Korpus Utama berhasil diluncurkan (PID ${d.pid})!`, 'ok', 3500);
        pollBatchAuditStatus();
      } else {
        showToast('Gagal memulai Mesin 1: ' + (d.error || 'Terjadi kesalahan.'), 'err', 4500);
      }
    })
    .catch(e => showToast('Koneksi gagal: ' + e.message, 'err', 4000));
}

function hentikanBatchAuditOtonom(){
  hentikanMesin('all');
}

// ANTREAN KORPUS & PENJELAJAH
function muatAntreanAudit(page){
  if(page < 1) page = 1;
  AUDIT_QUEUE_PAGE = page;

  const fStatus = document.getElementById('queue-filter-status').value;
  const search = document.getElementById('queue-search').value.trim();
  const container = document.getElementById('queue-table-container');

  if(container) container.innerHTML = '<div style="text-align:center; padding:24px; color:#64748b;">Memuat antrean hadis...</div>';

  fetch(`/api/audit/hadis_queue?page=${page}&limit=15&filter_status=${encodeURIComponent(fStatus)}&search=${encodeURIComponent(search)}`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok){
        if(container) container.innerHTML = `<div style="color:#ef4444; padding:20px;">Gagal memuat: ${esc(d.error)}</div>`;
        return;
      }

      AUDIT_QUEUE_TOTAL_PAGES = d.total_pages || 1;
      const pageInfo = document.getElementById('queue-page-info');
      const paginText = document.getElementById('queue-pagination-text');
      if(pageInfo) pageInfo.textContent = `Total: ${Number(d.total_items || 0).toLocaleString('id-ID')} hadis (Halaman ${d.page} / ${d.total_pages})`;
      if(paginText) paginText.textContent = `${d.page} / ${d.total_pages}`;

      const btnPrev = document.getElementById('btn-queue-prev');
      const btnNext = document.getElementById('btn-queue-next');
      if(btnPrev) btnPrev.disabled = (d.page <= 1);
      if(btnNext) btnNext.disabled = (d.page >= d.total_pages);

      const items = d.items || [];
      if(items.length === 0){
        if(container) container.innerHTML = '<div style="text-align:center; padding:30px; color:#64748b;">Tidak ada data hadis yang cocok dengan filter.</div>';
        return;
      }

      let tHtml = `
        <table style="width:100%; border-collapse:collapse; font-size:12.5px;">
          <thead>
            <tr style="border-bottom:2px solid var(--border); text-align:left; background:var(--surface-subtle); color:var(--ink);">
              <th style="padding:10px 12px; width:70px;">ID</th>
              <th style="padding:10px 12px; width:130px;">Sumber & Derajat</th>
              <th style="padding:10px 12px;">Preview Matan & Terjemahan</th>
              <th style="padding:10px 12px; width:110px;">Status</th>
              <th style="padding:10px 12px; width:110px; text-align:center;">Aksi</th>
            </tr>
          </thead>
          <tbody>
      `;

      items.forEach(it => {
        let statusBadge = '';
        if(it.data_status === 'verified_audit'){
          statusBadge = '<span class="badge-status" style="background:var(--emerald-light); color:var(--emerald); font-weight:700;"><span class="status-dot" style="background:#10b981;"></span> Lulus Audit</span>';
        } else if(it.data_status === 'audit_reviewed'){
          statusBadge = '<span class="badge-status" style="background:var(--gold-light); color:var(--gold); font-weight:700;"><span class="status-dot" style="background:#eab308;"></span> Perlu Ditinjau</span>';
        } else if(it.data_status === 'audit_failed'){
          statusBadge = '<span class="badge-status" style="background:var(--err-light); color:var(--err); font-weight:700;"><span class="status-dot" style="background:#ef4444;"></span> Gagal Audit</span>';
        } else {
          statusBadge = '<span class="badge-status" style="background:var(--surface-subtle); color:var(--mute); font-weight:700;"><span class="status-dot" style="background:#94a3b8;"></span> Hasil Riset</span>';
        }

        tHtml += `
          <tr style="border-bottom:1px solid var(--border); transition:background 0.15s;" onmouseover="this.style.background='#f8fafc'" onmouseout="this.style.background='transparent'">
            <td style="padding:10px 12px; font-weight:800; color:var(--ink);">#${it.id}</td>
            <td style="padding:10px 12px;">
              <div style="font-weight:700; color:var(--ink);">${escapeHtml(it.sumber || '-')}</div>
              <div style="font-size:11px; color:#64748b;">${escapeHtml(it.status_lama || 'Shahih')} · ${escapeHtml(it.rawi_awal || '-')}</div>
            </td>
            <td style="padding:10px 12px;">
              <div style="font-family:'Amiri',serif; font-size:15px; direction:rtl; text-align:right; margin-bottom:4px; color:var(--ink);">${escapeHtml(it.matan_preview || '')}...</div>
              <div style="font-size:11.5px; color:#475569; line-height:1.4;">${escapeHtml(it.terjemah_preview || '')}...</div>
            </td>
            <td style="padding:10px 12px;">${statusBadge}</td>
            <td style="padding:10px 12px; text-align:center; white-space:nowrap;">
              <button class="btn btn-sm btn-primary" onclick="pilihHadisDariQueue(${it.id})" style="font-size:11px; padding:4px 8px; display:inline-flex; align-items:center; gap:4px;">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                <span>Audit</span>
              </button>
              <button class="btn btn-sm" onclick="bukaDetailAuditHadis(${it.id})" style="font-size:11px; padding:4px 8px; margin-left:4px; display:inline-flex; align-items:center; gap:4px; background:var(--surface); border:1px solid var(--border); color:var(--ink);">
                <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
                <span>Detail</span>
              </button>
            </td>
          </tr>
        `;
      });

      tHtml += `</tbody></table>`;
      if(container) container.innerHTML = tHtml;
    })
    .catch(err => {
      if(container) container.innerHTML = `<div style="color:#ef4444; padding:20px;">Kesalahan jaringan: ${esc(err.message)}</div>`;
    });
}

function gantiHalamanQueue(delta){
  muatAntreanAudit(AUDIT_QUEUE_PAGE + delta);
}

function mulaiAuditUlangHadisGagal(){
  const selModel = document.getElementById('audit-model-select');
  const model = selModel ? selModel.value : 'cbai/deepseek-v4.1-flash';
  const selConc = document.getElementById('batch-audit-resolver-concurrency');
  const concurrency = parseInt(selConc ? selConc.value : (document.getElementById('batch-audit-concurrency')?.value || 1)) || 1;
  const minScore = parseInt(document.getElementById('batch-audit-minscore').value) || 60;
  const autoApply = document.getElementById('batch-audit-autoapply').checked;

  if(!confirm('Mulai audit ulang untuk seluruh hadis yang berstatus gagal audit (audit_failed)?')){
    return;
  }

  fetch('/api/audit/critical_batch_start', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      retry_failed: true,
      limit: 1000,
      concurrency: concurrency,
      min_score: minScore,
      auto_apply: autoApply,
      model: model
    })
  })
    .then(r => r.json())
    .then(d => {
      if(d.ok){
        showToast(`✔ Worker Audit Ulang Hadis Gagal berhasil diluncurkan dengan PID ${d.pid}!`, 'ok', 4000);
        pollBatchAuditStatus();
        muatAuditStats();
      } else {
        showToast('Gagal memulai audit ulang: ' + (d.error || 'Terjadi kesalahan.'), 'err', 4500);
      }
    })
    .catch(e => showToast('Koneksi gagal: ' + e.message, 'err', 4000));
}

function mulaiTahqiqHadisKuning(isSilent = false){
  const selConc = document.getElementById('batch-audit-resolver-concurrency');
  const concurrency = parseInt(selConc ? selConc.value : (document.getElementById('batch-audit-concurrency')?.value || 1)) || 1;
  const minScore = parseInt(document.getElementById('batch-audit-minscore').value) || 75;
  const autoApply = document.getElementById('batch-audit-autoapply').checked;
  const selModel = document.getElementById('resolver-model-select');
  const model = selModel ? selModel.value : 'XKiro/qwen/qwen3.8-max:free';

  const selLimit = document.getElementById('batch-audit-resolver-limit');
  const limit = parseInt(selLimit ? selLimit.value : (document.getElementById('batch-audit-limit')?.value || 1000)) || 1000;
  const limitText = limit >= 38932 ? 'seluruh sisa hadis kuning' : `${Number(limit).toLocaleString('id-ID')} hadis kuning`;

  if(!isSilent && !confirm(`Mulai Tahqiq Kritis untuk ${limitText} (audit_reviewed) menggunakan model ${model} dengan standar CAMeL Lab Romanization?`)){
    return;
  }

  fetch('/api/audit/critical_batch_start', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      resolve_reviewed: true,
      limit: limit,
      concurrency: concurrency,
      min_score: minScore,
      auto_apply: autoApply,
      model: model
    })
  })
    .then(r => r.json())
    .then(d => {
      if(d.ok){
        showToast(`Worker Mesin 2 via ${model} aktif (PID ${d.pid})!`, 'ok', 4000);
        pollBatchAuditStatus();
        muatAuditStats();
      } else {
        showToast('Gagal memulai Mesin 2: ' + (d.error || 'Terjadi kesalahan.'), 'err', 4500);
      }
    })
    .catch(e => showToast('Koneksi gagal: ' + e.message, 'err', 4000));
}

let CURRENT_FAILED_PAGE = 1;
function bukaModalHadisGagal(page){
  if(page < 1) page = 1;
  CURRENT_FAILED_PAGE = page;

  const overlay = document.getElementById('saung-audit-modal-overlay');
  const title = document.getElementById('saung-modal-title');
  const body = document.getElementById('saung-modal-body');
  if(!overlay || !body) return;

  overlay.style.display = 'flex';
  if(title) title.innerHTML = 'Daftar Hadis Gagal Audit (Perlu Diulang)';
  body.innerHTML = '<div style="text-align:center; padding:30px; color:#64748b;">Memuat daftar hadis gagal...</div>';

  fetch(`/api/audit/failed_list?page=${page}&limit=15`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok){
        body.innerHTML = `<div style="color:#ef4444; padding:20px;">Gagal memuat: ${esc(d.error || 'Kesalahan server')}</div>`;
        return;
      }
      const items = d.items || [];
      if(items.length === 0){
        body.innerHTML = `
          <div style="text-align:center; padding:40px 20px;">
            <div style="font-size:36px; margin-bottom:12px;">🎉</div>
            <div style="font-size:16px; font-weight:700; color:var(--ink);">Tidak Ada Hadis Gagal!</div>
            <div style="font-size:13px; color:#64748b; margin-top:4px;">Semua hadis yang telah diaudit berstatus sukses atau belum diaudit.</div>
          </div>
        `;
        return;
      }

      let h = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <div style="font-size:13px; color:#64748b;">Total: <b>${d.total} hadis</b> berstatus audit_failed.</div>
          <button class="btn btn-sm btn-primary" onclick="tutupAuditModal(); mulaiAuditUlangHadisGagal();" style="background:#ef4444; border-color:#dc2626; font-weight:700;">
            Audit Ulang Semua (${d.total})
          </button>
        </div>
        <table style="width:100%; border-collapse:collapse; font-size:12px;">
          <thead>
            <tr style="background:#f1f5f9; text-align:left; border-bottom:2px solid #cbd5e1;">
              <th style="padding:8px 10px; width:65px;">ID</th>
              <th style="padding:8px 10px; width:130px;">Sumber</th>
              <th style="padding:8px 10px;">Ringkasan Teks & Alasan Error</th>
              <th style="padding:8px 10px; width:90px; text-align:center;">Aksi</th>
            </tr>
          </thead>
          <tbody>
      `;

      items.forEach(it => {
        h += `
          <tr style="border-bottom:1px solid #e2e8f0;">
            <td style="padding:8px 10px; font-weight:800; color:var(--ink);">#${it.id}</td>
            <td style="padding:8px 10px;">
              <div style="font-weight:700; color:var(--ink);">${escapeHtml(it.sumber || '-')}</div>
              <div style="font-size:10.5px; color:#64748b;">${escapeHtml(it.status_lama || 'Shahih')}</div>
            </td>
            <td style="padding:8px 10px;">
              <div style="font-family:'Amiri',serif; font-size:13px; direction:rtl; text-align:right; margin-bottom:3px; color:#334155;">${escapeHtml(it.matan_preview || '')}...</div>
              <div style="background:#fef2f2; border:1px solid #fecaca; border-radius:6px; padding:4px 8px; color:#991b1b; font-size:11px; margin-top:4px;">
                <b>Error:</b> ${escapeHtml(it.last_error || 'Gagal format JSON / koneksi terputus')}
              </div>
            </td>
            <td style="padding:8px 10px; text-align:center;">
              <button class="btn btn-sm" onclick="tutupAuditModal(); pilihHadisDariQueue(${it.id})" style="font-size:11px; padding:4px 8px;">
                Cek
              </button>
            </td>
          </tr>
        `;
      });

      h += `</tbody></table>`;
      if(d.pages > 1){
        h += `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; padding-top:10px; border-top:1px solid #e2e8f0;">
            <button class="btn btn-sm" onclick="bukaModalHadisGagal(${page-1})" ${page <= 1 ? 'disabled' : ''}>‹ Sebelumnya</button>
            <span style="font-size:12px; color:#64748b; font-weight:600;">Halaman ${page} / ${d.pages}</span>
            <button class="btn btn-sm" onclick="bukaModalHadisGagal(${page+1})" ${page >= d.pages ? 'disabled' : ''}>Berikutnya ›</button>
          </div>
        `;
      }
      body.innerHTML = h;
    })
    .catch(err => {
      body.innerHTML = `<div style="color:#ef4444; padding:20px;">Gagal memuat: ${esc(err.message)}</div>`;
    });
}

function bukaDetailAuditHadis(hid){
  const overlay = document.getElementById('saung-audit-modal-overlay');
  const title = document.getElementById('saung-modal-title');
  const body = document.getElementById('saung-modal-body');
  if(!overlay || !body) return;

  overlay.style.display = 'flex';
  if(title) title.innerHTML = `Detail Laporan Tahqiq Hadis #${hid}`;
  body.innerHTML = '<div style="text-align:center; padding:30px; color:#64748b;">Memuat data audit hadis...</div>';

  fetch(`/api/audit/detail?id=${hid}`)
    .then(r => r.json())
    .then(d => {
      if(!d.ok){
        body.innerHTML = `<div style="color:#ef4444; padding:20px;">Gagal: ${esc(d.error || 'Data tidak ditemukan')}</div>`;
        return;
      }
      const h = d.hadis || {};
      const hist = (d.histories || [])[0] || {};
      let pillars = {};
      try { pillars = JSON.parse(hist.pillar_scores_json || '{}'); } catch(e){}

      let badgeColor = '#047857';
      let badgeBg = '#ecfdf5';
      if(hist.verdict === 'KRITIS_SALAH'){ badgeColor = '#b91c1c'; badgeBg = '#fef2f2'; }
      else if(hist.verdict === 'PERLU_REVISI'){ badgeColor = '#a16207'; badgeBg = '#fefce8'; }

      let out = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; background:#f8fafc; padding:12px; border-radius:8px; border:1px solid #e2e8f0; flex-wrap:wrap; gap:8px;">
          <div>
            <div style="font-size:16px; font-weight:800; color:var(--ink);">Hadis #${h.id} — ${escapeHtml(h.sumber || '-')}</div>
            <div style="font-size:12px; color:#64748b;">Rawi: ${escapeHtml(h.rawi_awal || '-')} · Status DB: <b>${escapeHtml(h.data_status || '-')}</b></div>
          </div>
          <div style="text-align:right;">
            <span class="badge-status" style="background:${badgeBg}; color:${badgeColor}; font-weight:800; font-size:13px;">
              Skor: ${hist.audit_score || '-'}/100 (${hist.verdict || 'TIDAK_DIKETAHUI'})
            </span>
            <div style="font-size:11px; color:#64748b; margin-top:3px;">Model: ${escapeHtml(hist.model_used || 'system')} · ${escapeHtml(hist.waktu || '')}</div>
          </div>
        </div>

        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(80px, 1fr)); gap:8px; margin-bottom:16px; text-align:center;">
          <div style="background:#f1f5f9; padding:8px; border-radius:6px;"><div style="font-size:10.5px; color:#64748b;">Matan</div><div style="font-size:16px; font-weight:800; color:var(--ink);">${pillars.matan_ar || '-'}</div></div>
          <div style="background:#f1f5f9; padding:8px; border-radius:6px;"><div style="font-size:10.5px; color:#64748b;">Terjemah</div><div style="font-size:16px; font-weight:800; color:var(--ink);">${pillars.terjemah || '-'}</div></div>
          <div style="background:#f1f5f9; padding:8px; border-radius:6px;"><div style="font-size:10.5px; color:#64748b;">Sanad</div><div style="font-size:16px; font-weight:800; color:var(--ink);">${pillars.sanad || '-'}</div></div>
          <div style="background:#f1f5f9; padding:8px; border-radius:6px;"><div style="font-size:10.5px; color:#64748b;">Derajat</div><div style="font-size:16px; font-weight:800; color:var(--ink);">${pillars.derajat || '-'}</div></div>
          <div style="background:#f1f5f9; padding:8px; border-radius:6px;"><div style="font-size:10.5px; color:#64748b;">Fawaid</div><div style="font-size:16px; font-weight:800; color:var(--ink);">${pillars.fawaid || '-'}</div></div>
        </div>

        <div style="margin-bottom:14px;">
          <label style="font-weight:700; font-size:12.5px; color:var(--ink);">Ringkasan Analisis Tahqiq:</label>
          <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 14px; font-size:12.5px; color:#334155; line-height:1.5;">
            ${escapeHtml(hist.summary_tahqiq || 'Tidak ada catatan kesimpulan.')}
          </div>
        </div>

        <div style="margin-bottom:14px;">
          <label style="font-weight:700; font-size:12.5px; color:var(--ink);">Lafaz Matan Arab:</label>
          <div style="font-family:'Amiri',serif; font-size:16px; direction:rtl; text-align:right; background:#fffbeb; border:1px solid #fef3c7; border-radius:8px; padding:12px 14px; color:var(--ink); line-height:1.8;">
            ${escapeHtml(h.matan_ar || '')}
          </div>
        </div>

        <div style="margin-bottom:14px;">
          <label style="font-weight:700; font-size:12.5px; color:var(--ink);">Terjemahan Indonesia Terkini:</label>
          <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 14px; font-size:12.5px; color:var(--ink); line-height:1.6;">
            ${escapeHtml(h.terjemah || '')}
          </div>
        </div>
      `;
      body.innerHTML = out;
    })
    .catch(err => {
      body.innerHTML = `<div style="color:#ef4444; padding:20px;">Gagal: ${esc(err.message)}</div>`;
    });
}

function tutupAuditModal(){
  const overlay = document.getElementById('saung-audit-modal-overlay');
  if(overlay) overlay.style.display = 'none';
}

function escapeHtml(str){
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// Inisialisasi awal saat halaman dibuka
window.addEventListener('DOMContentLoaded', () => {
  initTheme();
  initResolverWorker();
  pindahNav('audit');
  muatTemplateCount();
});
</script>

<!-- MODAL OVERLAY GLOBAL UNTUK AUDIT -->
<div id="saung-audit-modal-overlay" style="display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.65); z-index:9999; align-items:center; justify-content:center; backdrop-filter:blur(4px);">
  <div style="background:var(--surface); border-radius:12px; width:92%; max-width:850px; max-height:85vh; display:flex; flex-direction:column; box-shadow:0 20px 25px -5px rgba(0,0,0,0.4); border:1px solid var(--border); overflow:hidden;">
    <div style="display:flex; justify-content:space-between; align-items:center; padding:14px 20px; border-bottom:1px solid var(--border); background:var(--surface-subtle);">
      <h3 id="saung-modal-title" style="margin:0; font-size:15px; font-weight:800; color:var(--ink);">Detail Audit</h3>
      <button onclick="tutupAuditModal()" style="background:transparent; border:none; font-size:22px; cursor:pointer; color:var(--mute); line-height:1;">&times;</button>
    </div>
    <div id="saung-modal-body" style="padding:20px; overflow-y:auto; flex:1; background:var(--surface); color:var(--ink);">
      Memuat...
    </div>
  </div>
</div>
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
                    model = 'cbai/deepseek-v4.1-flash'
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
            book_start_no = body.get('book_start_no')
            book_count = body.get('book_count', 5)
            book_context = None

            if kitab and book_start_no is not None:
                try:
                    s_no = int(book_start_no)
                    cnt = max(1, int(book_count))
                    items = get_book_hadis_batch(kitab, start_no=s_no, count=cnt)
                    if items:
                        hadis_ids = [it['hadis_id'] for it in items]
                        book_context = {'kitab': kitab, 'start_no': s_no, 'last_no': items[-1]['nomor']}
                except Exception:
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
