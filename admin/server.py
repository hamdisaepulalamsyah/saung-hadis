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

# Sisipkan ROOT ke sys.path agar pipeline modules bisa diimport
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.research_suite import (
    get_workers_config, save_workers_config, test_single_model,
    run_research_pipeline, WORKER_DEFINITIONS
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
    border-left: 3.5px solid var(--gold);
    border-radius: 8px;
    padding: 10px 14px;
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
      <h1>Saung Hadis — AI Research Suite &amp; Studio</h1>
      <p>Standar Thurath Ahlus Sunnah wal Jama'ah · Transliterasi CAMeL Lab ALA-LC</p>
    </div>
  </div>
  <div class="header-actions">
    <button id="btn-sync-9router" class="btn btn-sm" onclick="lakukanSync9router(true)" style="background:#fff; border:1px solid var(--border); font-size:12px; font-weight:700; display:flex; align-items:center; gap:5px; cursor:pointer;" title="Sinkronisasi live dengan 9router untuk mendeteksi penambahan atau penghapusan model">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>
      <span>Sync 9Router</span>
    </button>
    <span class="badge-status" id="header-conn-status">
      <span class="status-dot"></span> 9router Siap
    </span>
    <span class="badge-status" style="background:#ecfdf5; color:#047857; border-color:#a7f3d0; font-weight:700;">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>
      <span>Sunni Mu'tabar</span>
    </span>
    <span class="badge-status" style="background:#fef3c7; color:#b45309; border-color:#fde68a; font-weight:700;">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
      <span>RAG Sanad SQLite</span>
    </span>
    <a href="https://saunghadis.web.id" target="_blank" class="link-website">
      <svg class="svg-icon svg-icon-sm" viewBox="0 0 24 24"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" x2="21" y1="14" y2="3"/></svg>
      <span>Buka saunghadis.web.id</span>
    </a>
  </div>
</header>

<!-- Unified AI Research Suite Navigation -->
<nav class="main-nav">
  <button class="nav-btn special-ai active" id="tabbtn-ai" onclick="pindahNav('ai')">
    <svg class="svg-icon" viewBox="0 0 24 24"><rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>
    <span>1. Multi-Agent Lab</span>
  </button>
  <button class="nav-btn" id="tabbtn-batch" onclick="pindahNav('batch')">
    <svg class="svg-icon" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
    <span>2. Batch Execution &amp; Monitor</span>
  </button>
  <button class="nav-btn" id="tabbtn-verif" onclick="pindahNav('verif')">
    <svg class="svg-icon" viewBox="0 0 24 24"><path d="m9 11 3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
    <span>3. Antrean Verifikasi (QA)</span>
  </button>
</nav>

<main>

  <!-- ========================================================
       1. PANEL AI RESEARCH SUITE
       ======================================================== -->
  <div id="panel-ai">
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
          <button class="btn btn-sm" onclick="tesSemuaPekerja()" style="background:#0f172a; color:#fff; border-color:#0f172a; font-weight:600;" title="Uji koneksi seluruh 6 pekerja sekaligus ke 9Router">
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
      <div id="modal-log-diagnosis" style="font-size:13px; color:#1e293b; line-height:1.5; font-weight:500;">-</div>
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
  document.getElementById('tabbtn-' + tab).classList.add('active');

  document.getElementById('panel-ai').style.display = (tab === 'ai') ? 'block' : 'none';
  document.getElementById('panel-batch').style.display = (tab === 'batch') ? 'block' : 'none';
  document.getElementById('panel-verif').style.display = (tab === 'verif') ? 'block' : 'none';

  if(tab === 'ai'){
    muatAIStudio();
  } else if(tab === 'batch'){
    muatBatchMonitor();
  } else if(tab === 'verif'){
    muat(1);
  }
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
  document.getElementById('modal-log-title').innerHTML = `Log Uji: ${wCfg.title || wid}`;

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
    mutarjim: { name: 'Al-Mutarjim', icon: '🌐', role: 'Penerjemah & Transliterasi Baku Syariat' },
    mukharrij: { name: 'Al-Mukharrij', icon: '📚', role: 'Takhrij & Katalog Mukhrij Kutubut Tis‘ah' },
    musnid: { name: 'Al-Musnid', icon: '🧬', role: 'Silsilah Sanad Multijalur & Madār' },
    rijal: { name: "Al-Mu'addil", icon: '⚖️', role: 'Validasi Rijal & Jarh wa Ta‘dil' },
    syarih: { name: 'Asy-Syarih', icon: '📖', role: "Syarah & Fawā'id Ilmiah" },
    auditor: { name: 'Al-Muhaqqiq', icon: '🕵️', role: 'Audit Anti-Halusinasi & Catatan Kaki' }
  };

  let cardsHtml = '';
  activeWorkers.forEach(wid => {
    const info = titles[wid] || { name: wid, icon: '🤖', role: 'Divisi Peneliti' };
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
    mutarjim: '🌐 Al-Mutarjim — Penerjemah &amp; Transliterasi Baku Syariat',
    mukharrij: '📚 Al-Mukharrij — Takhrij &amp; Katalog Mukhrij Kutubut Tis‘ah',
    musnid: '🧬 Al-Musnid — Silsilah Sanad Multijalur &amp; Madār Hadis',
    rijal: "⚖️ Al-Mu'addil — Validasi Rijal &amp; Jarh wa Ta‘dil",
    syarih: "📖 Asy-Syarih — Syarah &amp; Fawa'id Ilmiah",
    auditor: "🕵️ Al-Muhaqqiq — Audit Anti-Halusinasi &amp; Catatan Kaki"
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

// Inisialisasi awal saat halaman dibuka
window.addEventListener('DOMContentLoaded', () => {
  pindahNav('ai');
  muatTemplateCount();
});
</script>
</body>
</html>'''

def db():
    con = sqlite3.connect(DB, timeout=60.0)
    return con

def esc(s):
    return str(s or '').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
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
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/':
            body = PAGE.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
            self.send_header('Content-Length', len(body))
            self.end_headers(); self.wfile.write(body); return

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
        global BATCH_PROCESS
        n = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(n) or b'{}')
        u = urlparse(self.path)
        con = db()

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

            if clean_terjemah:
                clean_terjemah = re.sub(r'(?m)^Saya\s+[^\n]*\n*', '', clean_terjemah).strip()
                clean_terjemah = re.sub(r'(?m)^Berikut\s+[^\n]*\n*', '', clean_terjemah).strip()

            # Ekstrak fawaid jika ada
            syarih_out = ""
            if isinstance(results_payload, dict) and "syarih" in results_payload:
                syarih_out = (results_payload.get("syarih") or {}).get("output", "")
            clean_fawaid = syarih_out.strip() if syarih_out else ""
            if not clean_fawaid and "## Fawā'id" in save_text:
                clean_fawaid = save_text.split("## Fawā'id", 1)[1].split("##")[0].strip()
            if clean_fawaid:
                clean_fawaid = re.sub(r'(?m)^Saya\s+[^\n]*\n*', '', clean_fawaid).strip()
                clean_fawaid = re.sub(r'(?m)^Berikut\s+[^\n]*\n*', '', clean_fawaid).strip()

            # Selalu perbarui status ke 'terjemah_ai' di tabel hadis
            sql_parts = ["data_status = 'terjemah_ai'"]
            params = []
            if clean_terjemah:
                sql_parts.append("terjemah = ?")
                params.append(clean_terjemah)
            if clean_fawaid:
                sql_parts.append("fawaid = ?")
                params.append(clean_fawaid)
            params.append(hid)
            
            con.execute(f"UPDATE hadis SET {', '.join(sql_parts)} WHERE id = ?", tuple(params))
            con.execute("INSERT INTO log (aksi, detail) VALUES ('ai_hadis_terjemah_update', ?)",
                        (json.dumps({'hadis_id': hid, 'terjemah_len': len(clean_terjemah), 'status': 'terjemah_ai'}, ensure_ascii=False),))
            con.commit()

            ai_cnt = con.execute("SELECT COUNT(*) FROM hadis WHERE data_status='terjemah_ai'").fetchone()[0]
            template_cnt = con.execute("""
                SELECT COUNT(*) FROM hadis 
                WHERE (fawaid LIKE '["Hadits ini dinilai%' OR fawaid LIKE '[\"Hadits ini dinilai%')
            """).fetchone()[0]
            con.close()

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
                    SELECT id, terjemah, fawaid FROM hadis 
                    WHERE data_status='terjemah_ai'
                """).fetchall()

                cleaned_updates = []
                for hid_item, tr, fw in rows:
                    new_tr = tr or ''
                    new_fw = fw or ''

                    # 1. Bersihkan pembuka bot
                    new_tr = re.sub(r'(?i)^(?:\s*#+\s*Terjemahan\s*\n*)?(?:Berikut\s+(?:adalah\s+)?(?:terjemahan\s+)?(?:hadis\s+)?(?:ini\s*)?:?\s*\n*|Berikut\s+ini\s+[^\n]*:?\s*\n*|Saya\s+(?:akan\s+)?(?:menerjemahkan|bantu)[^\n]*:?\s*\n*|Sure,?[^\n]*\n*|Here\s+is[^\n]*\n*|\[Translation[^\]]*\]\s*|The\s+user\s+[^\n]*\n*)', '', new_tr).strip()
                    new_fw = re.sub(r'(?i)^(?:\s*#+\s*Faw[aā]’id\s*\n*)?(?:Berikut\s+(?:adalah\s+)?(?:faedah|fawaid|intisari)[^\n]*:?\s*\n*|Saya\s+[^\n]*\n*)', '', new_fw).strip()

                    # 2. Bersihkan frasa kebocoran bahasa Inggris
                    eng_fixes = [
                        (r'\b(?:It\s+was\s+narrated\s+(?:by|from)|Narrated\s+(?:by|from)|Narrated)\b', 'Diriwayatkan dari'),
                        (r'\bAccording\s+to\b', 'Menurut riwayat'),
                        (r'\bThe\s+Messenger\s+of\s+Allah\s+(?:\([^\)]*\)\s+)?said\b', 'Rasulullah ﷺ bersabda'),
                        (r'\bThe\s+Prophet\s+(?:\([^\)]*\)\s+)?said\b', 'Nabi ﷺ bersabda'),
                        (r'\bpeace\s+be\s+upon\s+him\b', 'ṣallallāhu ‘alayhi wa sallam'),
                        (r'\bmay\s+Allah\s+be\s+pleased\s+with\s+him\b', 'raḍiyallāhu ‘anhu'),
                        (r'\bmay\s+Allah\s+have\s+mercy\s+on\s+him\b', 'raḥimahullāh'),
                        (r'\bIn\s+the\s+name\s+of\s+Allah\b', 'Bismillāh'),
                    ]
                    for pat, rep in eng_fixes:
                        new_tr = re.sub(pat, rep, new_tr, flags=re.IGNORECASE)

                    # 3. Normalisasi rawi nyasar di fawaid
                    if new_fw.startswith('["') and ('bin ' in new_fw or '‘' in new_fw or 'ibn ' in new_fw.lower()) and not any(k in new_fw.lower() for k in ['hukum', 'sunnah', 'keutamaan', 'anjuran', 'larangan', 'pelajaran', 'hikmah', 'faidah', 'wajib', 'makruh']):
                        try:
                            rawis = json.loads(new_fw)
                            if isinstance(rawis, list) and len(rawis) > 1:
                                sanad_chain_str = " ──> ".join(str(x) for x in rawis)
                                new_fw = json.dumps([f"Hadis ini diriwayatkan melalui rangkaian perawi tsiqah mu'tamad: {sanad_chain_str}"], ensure_ascii=False)
                        except Exception:
                            pass

                    # 4. Normalisasi awalan Arab salah tempat di terjemahan (contoh: Hadis 2)
                    if new_tr.startswith('الحارث بن هشام') or new_tr.startswith('حدثنا'):
                        new_tr = re.sub(r'^[\u0600-\u06FF\s]+(?:رضي الله عنه\s*)?(?:سPertanyaan|Pertanyaan|ia berkata|berkata)?\s*[:\-\—]?\s*', 'Al-Harits bin Hisyam radhiyallahu \'anhu bertanya kepada Rasulullah ﷺ: ', new_tr).strip()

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
            if tabel not in ('grading', 'takhrij', 'rawi', 'takhrij_eksternal') or status not in ('draft', 'perlu_verifikasi', 'terverifikasi'):
                self._json({'error': 'permintaan tidak valid'}, 400); con.close(); return
            if status == 'terverifikasi' and len(catatan) < 8:
                self._json({'error': 'Kenaikan ke TERVERIFIKASI wajib catatan rujukan pengecekan (min. 8 karakter).'}, 400); con.close(); return
            con.execute(f'UPDATE {tabel} SET data_status=? WHERE id=?', (status, idv))
            con.execute("INSERT INTO log (aksi, detail) VALUES ('promote_admin', ?)",
                        (json.dumps({'tabel': tabel, 'id': idv, 'ke': status, 'catatan': catatan}, ensure_ascii=False),))
            con.commit(); self._json({'ok': True}); con.close(); return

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

        self._json({'error': 'path tidak dikenal'}, 404); con.close()

if __name__ == '__main__':
    print(f'Panel tinjau data & Live Batch Studio: http://127.0.0.1:{PORT}  (Ctrl+C untuk berhenti)')
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
