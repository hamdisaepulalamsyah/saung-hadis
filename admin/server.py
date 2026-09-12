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
import sqlite3, json, os, subprocess, sys, time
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
from pipeline.ai_studio import (
    load_config, save_config, fetch_9router_models, group_models,
    translate_and_extract_faedah, save_to_database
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
        'logs': logs,
        'recent': recent
    }

PAGE = r'''<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Saung Hadis — Admin &amp; AI Studio</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Inter:wght@400;500;600;700&family=Scheherazade+New:wght@400;700&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-subtle: #f1f5f9;
    --border: #e2e8f0;
    --border-hover: #cbd5e1;
    --ink: #0f172a;
    --ink-secondary: #475569;
    --mute: #64748b;
    --accent: #0284c7;
    --accent-light: #e0f2fe;
    --accent-dark: #0369a1;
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
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }
  
  /* Header */
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 0;
    z-index: 50;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .brand-logo {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: #0f172a;
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 17px;
    letter-spacing: -0.02em;
  }
  .brand-text h1 {
    font-size: 15px;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: -0.01em;
  }
  .brand-text p {
    font-size: 11.5px;
    color: var(--mute);
  }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .badge-status {
    font-size: 12px;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 600;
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
    font-size: 12.5px;
    color: var(--ink-secondary);
    text-decoration: none;
    padding: 5px 10px;
    border-radius: 6px;
    border: 1px solid var(--border);
    transition: all 0.15s;
  }
  .link-website:hover {
    background: var(--surface-subtle);
    color: var(--ink);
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

  /* Worker Grid */
  .workers-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 12px;
    min-width: 0;
    width: 100%;
  }
  @media(max-width: 640px) { .workers-grid { grid-template-columns: 1fr; } }
  
  .worker-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: border-color 0.15s, box-shadow 0.15s;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    box-sizing: border-box;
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
  }
  .worker-card:hover {
    border-color: var(--border-hover);
    box-shadow: 0 4px 12px rgba(0,0,0,0.03);
  }
  .worker-top {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 10px;
  }
  .worker-icon-box {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    flex-shrink: 0;
  }
  .worker-name {
    font-size: 13.5px;
    font-weight: 700;
    color: var(--ink);
    line-height: 1.25;
  }
  .worker-ar {
    font-family: 'Amiri', serif;
    font-size: 12px;
    color: var(--gold);
    direction: rtl;
  }
  .worker-desc {
    font-size: 12px;
    color: var(--ink-secondary);
    line-height: 1.45;
    margin-bottom: 14px;
    min-height: 36px;
  }
  .worker-footer {
    padding-top: 10px;
    border-top: 1px dashed var(--border);
  }
  .worker-status-badge {
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 5px;
    background: var(--surface-subtle);
    color: var(--mute);
    border: 1px solid var(--border);
    font-weight: 600;
    white-space: nowrap;
  }
  .worker-status-badge.ok { background: var(--ok-light); color: var(--ok); border-color: #bbf7d0; }
  .worker-status-badge.err { background: var(--err-light); color: var(--err); border-color: #fecaca; }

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
    font-family: 'Scheherazade New', 'Amiri', serif;
    font-size: 17px;
    line-height: 1.8;
    background: #fafaf9;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    color: #1c1917;
    width: 100%;
    min-height: 110px;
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
    <div class="brand-logo">S</div>
    <div class="brand-text">
      <h1>Saung Hadis — Panel Admin &amp; AI Studio</h1>
      <p>Database Master Lokal · 9router Multi-Agent Suite</p>
    </div>
  </div>
  <div class="header-actions">
    <span class="badge-status" id="header-conn-status">● 9router Siap</span>
    <a href="http://localhost:3000" target="_blank" class="link-website">Buka Website PWA ↗</a>
  </div>
</header>

<!-- Main Navigation (3 Clean Tabs) -->
<nav class="main-nav">
  <button class="nav-btn special-ai active" id="tabbtn-ai" onclick="pindahNav('ai')">
    🤖 AI Research Suite
  </button>
  <button class="nav-btn" id="tabbtn-batch" onclick="pindahNav('batch')">
    ⚡ Live Batch Monitor
  </button>
  <button class="nav-btn" id="tabbtn-verif" onclick="pindahNav('verif')">
    📋 Verifikasi Data
  </button>
</nav>

<main>

  <!-- ========================================================
       1. PANEL AI RESEARCH SUITE
       ======================================================== -->
  <div id="panel-ai">
    <!-- Card 1: Divisi Pekerja AI -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">✨ Divisi Karyawan AI Peneliti Saung Hadis</div>
          <div class="card-subtitle">
            Pilih model 9router untuk setiap pekerja. Bebas pilih model gratis atau premium sesuai API key Bos.
          </div>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <span id="ai-models-count-badge" class="badge-status">Memuat model...</span>
          <button class="btn btn-primary" onclick="simpanSemuaPekerja()">💾 Simpan Penugasan Tim</button>
        </div>
      </div>

      <!-- Quick Action Bar -->
      <div class="quick-bar">
        <span style="font-size:12px; font-weight:600; color:var(--ink);">⚡ Preset Model Rekomendasi Bos:</span>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm btn-gold" onclick="terapkanSatuModel('Th/deepseek-v4.1-flash:free')">🌟 Semua: Token Harbor DeepSeek v4.1 (Rekomendasi Bos · Stabil &amp; Gratis)</button>
          <button class="btn btn-sm" onclick="terapkanSatuModel('Kira/qwen3.8-flash-free')">⚡ Semua: Kira Qwen 3.8 Flash (Super Cepat &amp; Gratis)</button>
          <button class="btn btn-sm" onclick="terapkanSatuModel('Th/mimo-v2.5:free')">🚀 Semua: Token Harbor MiMo 2.5 (Gratis)</button>
          <button class="btn btn-sm" onclick="terapkanSatuModel('Bd/deepseek-ai/DeepSeek-V4.1-Flash')">🦌 Semua: BitDeer DeepSeek</button>
          <button class="btn btn-sm" onclick="terapkanModelPilihanKeSemua()">🔗 Samakan ke Model Pekerja 1</button>
        </div>
      </div>

      <!-- Workers Cards Grid -->
      <div class="workers-grid" id="workers-container">

    <div class="worker-card" id="card-worker-mutarjim">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">🌐</div>
          <div style="flex:1;">
            <div class="worker-name">Penerjemah & Transliterasi</div>
            <div class="worker-ar">المترجم</div>
          </div>
          <span id="status-worker-mutarjim" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Menerjemahkan matan hadis dengan transliterasi baku syariat, nama sahabat berdiakritik, mufrodat kunci, dan konversi takaran klasik (shā‘, mudd, dirham, dīnār).</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-mutarjim" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
<option value="Kira/qwen3.8-flash-free" >Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" selected>Kira/glm-5.3-free [GRATIS]</option>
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
          <button class="btn btn-sm" onclick="tesModelPekerja('mutarjim')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>

    <div class="worker-card" id="card-worker-mukharrij">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">📚</div>
          <div style="flex:1;">
            <div class="worker-name">Takhrij & Katalog Mukhrij</div>
            <div class="worker-ar">المخرِّج</div>
          </div>
          <span id="status-worker-mukharrij" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Menghimpun seluruh mukhrij (Bukhari, Muslim, Abu Dawud, dll.), mendeteksi jalur mutāba‘āt (penguat sejajar) dan syawāhid (makna serupa dari sahabat lain).</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-mukharrij" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
<option value="Kira/qwen3.8-flash-free" >Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" selected>Kira/glm-5.3-free [GRATIS]</option>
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
          <button class="btn btn-sm" onclick="tesModelPekerja('mukharrij')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>

    <div class="worker-card" id="card-worker-musnid">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">🧬</div>
          <div style="flex:1;">
            <div class="worker-name">Arsitek Silsilah Sanad Multijalur</div>
            <div class="worker-ar">المسْنِد</div>
          </div>
          <span id="status-worker-musnid" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Menemukan simpul titik temu perawi poros (Madār al-Ḥadīts) dan memetakan struktur graf percabangan transmisi multijalur.</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-musnid" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
<option value="Kira/qwen3.8-flash-free" >Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" selected>Kira/glm-5.3-free [GRATIS]</option>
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
          <button class="btn btn-sm" onclick="tesModelPekerja('musnid')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>

    <div class="worker-card" id="card-worker-rijal">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">⚖️</div>
          <div style="flex:1;">
            <div class="worker-name">Validator Rijalul Hadits</div>
            <div class="worker-ar">المعدِّل والجارح</div>
          </div>
          <span id="status-worker-rijal" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Memeriksa ketersambungan transmisi (ittishāl vs inqithā‘), membandingkan tahun wafat guru-murid, dan menarik kutipan penilaian ulama jarh wa ta'dil.</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-rijal" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
          <button class="btn btn-sm" onclick="tesModelPekerja('rijal')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>

    <div class="worker-card" id="card-worker-syarih">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">📖</div>
          <div style="flex:1;">
            <div class="worker-name">Pakar Syarah & Fawa'id Ilmiah</div>
            <div class="worker-ar">الشارح</div>
          </div>
          <span id="status-worker-syarih" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Mengekstrak Asbābul Wurūd, Fawa'id Fiqhiyyah (istimbath hukum), Fawa'id Tarbawiyyah/Akhlaqiyyah, dan Gharībul Hadīts bersumber dari kitab syarah induk.</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-syarih" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
<option value="Kira/qwen3.8-flash-free" >Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" selected>Kira/glm-5.3-free [GRATIS]</option>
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
          <button class="btn btn-sm" onclick="tesModelPekerja('syarih')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>

    <div class="worker-card" id="card-worker-auditor">
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">🕵️</div>
          <div style="flex:1;">
            <div class="worker-name">Chief Auditor & Anti-Halusinasi</div>
            <div class="worker-ar">المحقِّق</div>
          </div>
          <span id="status-worker-auditor" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">Menguji silang nomor hadis, nama kitab, keabsahan referensi, dan menyusun catatan kaki (footnote) akademik asli berstandar thurath.</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px; font-weight:600; color:var(--ink-secondary);">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-auditor" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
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
<option value="Kira/qwen3.8-flash-free" >Kira/qwen3.8-flash-free [GRATIS]</option>
<option value="Kira/glm-5.3-free" selected>Kira/glm-5.3-free [GRATIS]</option>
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
          <button class="btn btn-sm" onclick="tesModelPekerja('auditor')" title="Uji respon model ini">🔍 Tes</button>
        </div>
      </div>
    </div>
</div>
    </div>

    <!-- Card 2: Konsol Riset Hadis -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">🚀 Konsol Riset &amp; Investigasi Hadis</div>
          <div class="card-subtitle">Jalankan kolaborasi multi-agent untuk transliterasi syar'i, takhrij, sanad, rijal, dan syarah.</div>
        </div>
        <span id="research-progress-badge" class="tag">Siap Meneliti</span>
      </div>

      <div class="console-grid">
        <!-- Sisi Kiri: Input Hadis & Pilihan Tim -->
        <div>
          <!-- Panel Navigasi & Auto-Pilot Riset -->
          <div style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:8px; padding:12px; margin-bottom:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
              <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                <label style="margin:0; font-size:12px; font-weight:700; color:var(--ink);">NAVIGASI HADIS:</label>
                <button class="btn btn-sm" onclick="navHadis(-1)" title="Hadis Sebelumnya">◀ Prev</button>
                <input type="number" id="ai-hid" value="1" min="1" max="38932" style="width:80px; padding:4px 6px; font-size:13px; text-align:center; font-weight:600;" onchange="ambilHadis()">
                <button class="btn btn-sm" onclick="navHadis(1)" title="Hadis Berikutnya">Next ▶</button>
                <button class="btn btn-sm" onclick="ambilHadis()" title="Muat Ulang Teks">📥 Muat</button>
                <button class="btn btn-sm btn-gold" onclick="lompatKeTargetBelumLengkap()" title="Lompat ke hadis yang belum lengkap">⚡ Hadis Belum Lengkap</button>
              </div>
              <span id="hadis-status-badge" class="badge-status" style="font-size:11.5px;">Memeriksa...</span>
            </div>

            <!-- Kontrol Auto-Pilot -->
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding-top:10px; border-top:1px dashed var(--border);">
              <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
                <label class="div-label" style="font-weight:600; font-size:12px;">
                  <input type="checkbox" id="chk-auto-skip" checked> ⚡ Smart Skip (Lewati hadis yang sudah lengkap)
                </label>
                <label class="div-label" style="font-size:12px;">
                  <input type="checkbox" id="chk-auto-save" checked> 💾 Otomatis simpan riset ke DB
                </label>
              </div>
              <div>
                <button id="btn-autopilot" class="btn btn-sm btn-primary" onclick="toggleAutoPilot()" style="background:#059669; border-color:#059669;">
                  ▶ Mulai Riset Otomatis
                </button>
              </div>
            </div>
            <div id="autopilot-banner" style="font-size:11px; color:var(--mute); margin-top:8px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:4px;">
              <span id="autopilot-status-text">Siap. Klik "Mulai Riset Otomatis" untuk menjalankan seluruh tim tanpa perlu klik manual.</span>
              <span id="autopilot-counter" style="font-weight:600; color:var(--ink);"></span>
            </div>
          </div>

          <label>MATAN ARAB HADIS:</label>
          <textarea id="ai-matan" class="arabic-box" placeholder="Teks Arab hadis...">حَدَّثَنَا الْحُمَيْدِيُّ عَبْدُ اللَّهِ بْنُ الزُّبَيْرِ قَالَ حَدَّثَنَا سُفْيَانُ قَالَ حَدَّثَنَا يَحْيَى بْنُ سَعِيدٍ الْأَنْصَارِيُّ قَالَ أَخْبَرَنِي مُحَمَّدُ بْنُ إِبْرَاهِيمَ التَّيْمِيُّ أَنَّهُ سَمِعَ عَلْقَمَةَ بْنَ وَقَّاصٍ اللَّيْثِيَّ يَقُولُ سَمِعْتُ عُمَرَ بْنَ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ عَلَى الْمِنْبَرِقَالَ سَمِعْتُ رَسُولَ اللَّهِ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ يَقُولُ إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى دُنْيَا يُصِيبُهَا أَوْ إِلَى امْرَأَةٍ يَنْكِحُهَا فَهِجْرَتُهُ إِلَى مَا هَاجَرَ إِلَيْهِ</textarea>

          <label style="margin-top:14px;">PILIH DIVISI PEKERJA YANG DITUGASKAN:</label>
          <div class="div-grid">
            <label class="div-label">
              <input type="checkbox" id="chk-mutarjim" checked> 🌐 Al-Mutarjim (Terjemah)
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-mukharrij" checked> 📚 Al-Mukharrij (Takhrij)
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-musnid" checked> 🧬 Al-Musnid (Sanad)
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-rijal" checked> ⚖️ Al-Mu'addil (Rijal)
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-syarih" checked> 📖 Asy-Syarih (Syarah)
            </label>
            <label class="div-label">
              <input type="checkbox" id="chk-auditor" checked> 🕵️ Al-Muhaqqiq (Footnote)
            </label>
          </div>

          <button id="btn-proses-suite" class="btn btn-gold" onclick="jalankanRisetTim()" style="width:100%; padding:11px; font-size:13.5px;">
            🚀 Jalankan Riset Multi-Agent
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
            <button class="res-tab active" onclick="switchResultTab('all', this)">📑 Semua Laporan</button>
            <button class="res-tab" onclick="switchResultTab('mutarjim', this)">🌐 Terjemah</button>
            <button class="res-tab" onclick="switchResultTab('mukharrij', this)">📚 Takhrij</button>
            <button class="res-tab" onclick="switchResultTab('musnid', this)">🧬 Sanad</button>
            <button class="res-tab" onclick="switchResultTab('rijal', this)">⚖️ Rijal</button>
            <button class="res-tab" onclick="switchResultTab('syarih', this)">📖 Syarah</button>
            <button class="res-tab" onclick="switchResultTab('auditor', this)">🕵️ Footnote</button>
          </div>

          <!-- Result Box -->
          <div id="ai-research-result" class="report-viewer">
            <div style="color:var(--mute); text-align:center; padding:40px 10px;">
              Pilih hadis dan klik <b>"🚀 Jalankan Riset Multi-Agent"</b> untuk memulai kajian mendalam secara komprehensif.
            </div>
          </div>

          <div style="margin-top:12px; display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-primary" id="btn-simpan-suite" onclick="simpanHasilSuiteKeDB()" style="flex:1;" disabled>
              💾 Simpan Hasil ke Database (Draft Riset)
            </button>
            <button class="btn" onclick="copyHasilSuite()">📋 Salin Laporan</button>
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
        <div class="card-title" style="font-size:15px;">⚡ Kontrol Eksekusi Batch Translator</div>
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
            <option value="0">🔥 Semua Hadis (Otomatis Sampai Selesai)</option>
            <option value="5">5 Hadis (Uji Cepat)</option>
            <option value="10" selected>10 Hadis Disempurnakan</option>
            <option value="25">25 Hadis Disempurnakan</option>
            <option value="50">50 Hadis Disempurnakan</option>
            <option value="100">100 Hadis Disempurnakan</option>
            <option value="500">500 Hadis Disempurnakan</option>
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
            🔄 Refresh
          </button>
        </div>
      </div>
      <div style="margin-top:10px; padding-top:8px; border-top:1px dashed var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <label class="div-label" style="font-size:12px; font-weight:600; cursor:pointer;">
          <input type="checkbox" id="batch-smart-skip" checked> ⚡ Smart Skip: Lewati hadis yang sudah lengkap (hemat kuota &amp; waktu)
        </label>
        <span style="font-size:11px; color:var(--mute);">Posisi Checkpoint tersimpan permanen di <code>batch_checkpoint.json</code></span>
      </div>
    </div>

    <!-- 2 Kolom: Console Stream & Feed -->
    <div class="console-grid" style="grid-template-columns:1fr 1.25fr; gap:16px;">
      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <label style="margin:0;">📟 Live Log Stream Worker</label>
          <span style="font-size:11px; color:var(--mute);">Auto-refresh 2.5s</span>
        </div>
        <pre id="batch-console-log" style="background:#18181b; color:#a1a1aa; padding:12px; border-radius:8px; font-family:Consolas,monospace; font-size:12px; line-height:1.5; height:500px; overflow-y:auto; white-space:pre-wrap; border:1px solid #27272a; margin:0;">Menunggu stream log worker...</pre>
      </div>

      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <label style="margin:0;">📜 Hasil Terjemahan Masuk Terkini</label>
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
        <button class="btn" onclick="bangunEtalase()">🔨 Bangun Etalase</button>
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

<script>
function esc(s){
  if(s === null || s === undefined) return '';
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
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
function muatAIStudio(){
  fetch('/api/ai_models').then(r => r.json()).then(modelsData => {
    aiModelsList = modelsData;
    document.getElementById('ai-models-count-badge').textContent = `● 9router: ${modelsData.total} Model`;
    document.getElementById('header-conn-status').textContent = `● 9router Aktif (${modelsData.total} Model)`;

    fetch('/api/workers_config').then(r => r.json()).then(wData => {
      aiWorkersConfig = wData.workers || {};
      renderWorkersCards(aiWorkersConfig, aiModelsList);
      ambilHadis();
    });
  }).catch(e => {
    document.getElementById('ai-models-count-badge').textContent = 'Gagal terhubung ke 9router';
    document.getElementById('ai-models-count-badge').className = 'badge-status warn';
  });
}

function renderWorkersCards(workers, modelsData){
  const container = document.getElementById('workers-container');
  container.innerHTML = '';

  const groups = modelsData.groups || {};
  const provs = Object.keys(groups).sort((a,b) => {
    const la = a.toLowerCase();
    const lb = b.toLowerCase();
    if(la === 'th') return -1;
    if(lb === 'th') return 1;
    if(la === 'kira') return -1;
    if(lb === 'kira') return 1;
    if(la === 'bd') return -1;
    if(lb === 'bd') return 1;
    return la.localeCompare(lb);
  });

  for(const [wid, w] of Object.entries(workers)){
    const card = document.createElement('div');
    card.className = 'worker-card';

    let optsHtml = '';
    for(const prov of provs){
      let provLabel = `Provider: ${prov.toUpperCase()} (${groups[prov].length} model)`;
      if(prov.toLowerCase() === 'th') provLabel = `🌟 TOKEN HARBOR (Rekomendasi Bos · Stabil & Gratis)`;
      else if(prov.toLowerCase() === 'kira') provLabel = `⚡ KIRA (Free & Cepat)`;
      else if(prov.toLowerCase() === 'bd') provLabel = `🦌 BITDEER`;

      optsHtml += `<optgroup label="${provLabel}">`;
      for(const m of groups[prov]){
        let tag = '';
        if(m.id === 'Th/deepseek-v4.1-flash:free') tag = ' [STABIL REKOMENDASI BOS]';
        else if(m.id.toLowerCase().includes('free') || m.id.includes(':free')) tag = ' [GRATIS]';
        const sel = (m.id === w.model) ? 'selected' : '';
        optsHtml += `<option value="${m.id}" ${sel}>${m.id}${tag}</option>`;
      }
      optsHtml += '</optgroup>';
    }

    card.innerHTML = `
      <div>
        <div class="worker-top">
          <div class="worker-icon-box">${w.icon}</div>
          <div style="flex:1;">
            <div class="worker-name">${w.title}</div>
            <div class="worker-ar">${w.ar_title}</div>
          </div>
          <span id="status-worker-${wid}" class="worker-status-badge">Siaga</span>
        </div>
        <div class="worker-desc">${w.desc}</div>
      </div>
      <div class="worker-footer">
        <label style="font-size:11px; margin-bottom:4px;">MODEL 9ROUTER PILIHAN:</label>
        <div style="display:flex; gap:6px;">
          <select id="select-worker-${wid}" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
            ${optsHtml}
          </select>
          <button class="btn btn-sm" onclick="tesModelPekerja('${wid}')" title="Tes apakah model ini aktif">🔍 Tes</button>
        </div>
      </div>
    `;
    container.appendChild(card);
  }
}

function tesModelPekerja(wid){
  const sel = document.getElementById(`select-worker-${wid}`);
  const statusEl = document.getElementById(`status-worker-${wid}`);
  if(!sel || !statusEl) return;
  const model = sel.value;

  statusEl.textContent = '⏳ Menguji...';
  statusEl.className = 'worker-status-badge';

  fetch('/api/test_model', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      statusEl.textContent = `✅ Aktif (${d.took}s)`;
      statusEl.className = 'worker-status-badge ok';
    } else {
      statusEl.textContent = `❌ Gagal (${d.took}s)`;
      statusEl.className = 'worker-status-badge err';
      alert(`Model [${model}] gagal merespons: ${d.error}

Silakan pilih model lain.`);
    }
  }).catch(e => {
    statusEl.textContent = '❌ Error';
    statusEl.className = 'worker-status-badge err';
  });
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
  let icon = 'ℹ️';
  if(type === 'ok') icon = '✅';
  else if(type === 'err') icon = '❌';
  else if(type === 'warn') icon = '⚠️';
  t.innerHTML = `<span>${icon}</span><span style="flex:1;">${esc(msg)}</span>`;
  container.appendChild(t);
  setTimeout(() => {
    t.style.opacity = '0';
    t.style.transform = 'translateY(10px) scale(0.96)';
    setTimeout(() => t.remove(), 300);
  }, duration);
}

function terapkanSatuModel(modelName){
  document.querySelectorAll('.worker-select').forEach(sel => {
    sel.value = modelName;
  });
  showToast(`Semua pekerja disetel ke model: [${modelName}]. Klik "Simpan Penugasan Tim" untuk mematenkan.`, 'ok', 5000);
}

function terapkanModelPilihanKeSemua(){
  const firstSel = document.querySelector('.worker-select');
  if(!firstSel) return;
  terapkanSatuModel(firstSel.value);
}

function simpanSemuaPekerja(){
  const mapping = {};
  document.querySelectorAll('.worker-select').forEach(sel => {
    const wid = sel.id.replace('select-worker-', '');
    mapping[wid] = sel.value;
  });

  fetch('/api/workers_config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ workers: mapping })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      showToast('Penugasan model untuk 6 pekerja AI berhasil disimpan!', 'ok');
    } else {
      showToast('Gagal menyimpan: ' + (d.error || 'Unknown error'), 'err');
    }
  });
}

function updateHadisStatusBadge(data){
  const badge = document.getElementById('hadis-status-badge');
  if(!badge) return;
  if(data && data.is_complete){
    badge.className = 'badge-status';
    badge.textContent = '✓ Data Lengkap Sempurna';
  } else {
    badge.className = 'badge-status warn';
    badge.textContent = '⚠️ Belum Lengkap / Perlu Sempurnakan';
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
  showToast('Mencari hadis yang belum lengkap...', 'info', 2000);
  fetch('/api/hadis_next_target').then(r => r.json()).then(d => {
    if(d.ok && d.target_id){
      document.getElementById('ai-hid').value = d.target_id;
      ambilHadis();
      showToast(`Ditemukan Hadis #${d.target_id} yang belum lengkap.`, 'warn', 4000);
    } else {
      showToast('Semua hadis di database sudah lengkap sempurna! 🎉', 'ok', 5000);
    }
  });
}

function ambilHadis(onSuccess){
  const hid = document.getElementById('ai-hid').value || 1;
  fetch(`/api/hadis_matan?id=${hid}`).then(r => r.json()).then(d => {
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

let autoPilotRunning = false;
let autoPilotSkipped = 0;
let autoPilotProcessed = 0;

async function toggleAutoPilot(){
  const btn = document.getElementById('btn-autopilot');
  const banner = document.getElementById('autopilot-status-text');
  const counter = document.getElementById('autopilot-counter');

  if(autoPilotRunning){
    autoPilotRunning = false;
    btn.textContent = '▶ Mulai Riset Otomatis';
    btn.style.background = '#059669';
    btn.style.borderColor = '#059669';
    banner.textContent = '⏸ Riset otomatis dijeda oleh Bos.';
    showToast('Riset otomatis dijeda.', 'info');
    return;
  }

  autoPilotRunning = true;
  btn.textContent = '⏸ Jeda Riset Otomatis';
  btn.style.background = '#dc2626';
  btn.style.borderColor = '#dc2626';
  showToast('▶ Riset otomatis dimulai...', 'ok');

  const chkSkip = document.getElementById('chk-auto-skip');
  const chkSave = document.getElementById('chk-auto-save');

  let hid = parseInt(document.getElementById('ai-hid').value, 10) || 1;

  while(autoPilotRunning && hid <= 38932){
    document.getElementById('ai-hid').value = hid;
    banner.textContent = `⚡ Meneliti Hadis #${hid}...`;
    counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;

    let hadisData = null;
    try {
      const res = await fetch(`/api/hadis_matan?id=${hid}`);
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
      await jalankanRisetTimPromise();
      autoPilotProcessed++;
      counter.textContent = `Dilewati: ${autoPilotSkipped} | Disempurnakan: ${autoPilotProcessed}`;

      if(chkSave && chkSave.checked){
        await simpanHasilSuiteKeDBPromise();
      }
    } catch(err) {
      console.error('Error riset Hadis #' + hid, err);
    }

    hid++;
    await new Promise(r => setTimeout(r, 1200));
  }

  if(hid > 38932){
    autoPilotRunning = false;
    btn.textContent = '▶ Mulai Riset Otomatis';
    btn.style.background = '#059669';
    banner.textContent = '🎉 Seluruh 38.932 hadis telah selesai diteliti!';
    showToast('Seluruh hadis selesai diproses!', 'ok', 6000);
  }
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

    const pBadge = document.getElementById('research-progress-badge');
    pBadge.textContent = 'Riset Berlangsung...';
    pBadge.className = 'badge-status warn';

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
      if(d.ok){
        latestResearchResults = d.results || {};
        pBadge.textContent = 'Riset Selesai ✅';
        pBadge.className = 'badge-status';
        document.getElementById('btn-simpan-suite').disabled = false;
        renderResultDisplay();
      }
      resolve(d);
    }).catch(err => {
      resolve({ ok: false, error: err.message });
    });
  });
}

function simpanHasilSuiteKeDBPromise(){
  return new Promise((resolve) => {
    const hid = document.getElementById('ai-hid').value;
    const resBox = document.getElementById('ai-research-result');
    const text = resBox.innerText || resBox.textContent;
    if(!text || text.includes('Belum ada hasil')){ resolve(false); return; }

    fetch('/api/ai_save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hadis_id: hid,
        text: text,
        model: 'Multi-Agent Research Suite'
      })
    }).then(r => r.json()).then(d => {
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
  pBadge.textContent = 'Riset Berlangsung...';
  pBadge.className = 'badge-status warn';
  resBox.innerHTML = `
    <div style="padding:20px; text-align:center; color:var(--mute);">
      <div style="font-size:24px; margin-bottom:8px;">⏳</div>
      <b>Menghubungi 9router Multi-Agent Suite...</b><br>
      Sedang memproses transliterasi syar'i, takhrij, silsilah sanad, rijal, syarah, dan catatan kaki.
    </div>
  `;
  latSpan.textContent = '';
  document.getElementById('ai-suite-msg').textContent = '';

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
      resBox.innerHTML = `<div style="color:var(--err); padding:16px;"><b>Gagal menjalankan riset:</b> ${esc(d.error || 'Unknown error')}</div>`;
      pBadge.textContent = 'Gagal ❌';
      pBadge.className = 'tag';
      saveBtn.disabled = true;
    }
  }).catch(err => {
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
      model: 'Multi-Agent Research Suite'
    })
  }).then(r => r.json()).then(d => {
    if(d.ok){
      document.getElementById('ai-suite-msg').textContent = `✅ Berhasil disimpan sebagai draft riset Hadis #${hid}!`;
      setTimeout(() => { document.getElementById('ai-suite-msg').textContent = ''; }, 6000);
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
  if(!sel || sel.children.length > 0) return;
  sel.innerHTML = '';
  const defaultModel = data.default_model;
  const groups = data.groups;
  const provs = Object.keys(groups).sort((a,b) => {
    const la = a.toLowerCase();
    const lb = b.toLowerCase();
    if(la === 'th') return -1;
    if(lb === 'th') return 1;
    if(la === 'kira') return -1;
    if(lb === 'kira') return 1;
    if(la === 'bd') return -1;
    if(lb === 'bd') return 1;
    return la.localeCompare(lb);
  });

  for(const prov of provs){
    const optgroup = document.createElement('optgroup');
    let provLabel = `Provider: ${prov.toUpperCase()} (${groups[prov].length} model)`;
    if(prov.toLowerCase() === 'th') provLabel = `🌟 TOKEN HARBOR (Rekomendasi Bos · Stabil & Gratis)`;
    else if(prov.toLowerCase() === 'kira') provLabel = `⚡ KIRA (Free & Cepat)`;
    else if(prov.toLowerCase() === 'bd') provLabel = `🦌 BITDEER`;
    optgroup.label = provLabel;

    for(const m of groups[prov]){
      const opt = document.createElement('option');
      opt.value = m.id;
      let tag = '';
      if(m.id === 'Th/deepseek-v4.1-flash:free') tag = ' [STABIL REKOMENDASI BOS]';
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
    if(item.fawaid && item.fawaid.length > 0){
      const listItems = item.fawaid.slice(0, 4).map(f => `<li>${esc(f)}</li>`).join('');
      fawaidHtml = `
        <div class="fawaid-box" style="margin-top:8px;">
          <div style="font-weight:600; color:var(--gold); margin-bottom:4px; font-size:12px;">📌 Fawa'id &amp; Intisari:</div>
          <ol style="margin:0; padding-left:18px;">${listItems}</ol>
        </div>
      `;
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
  const smartSkipChk = document.getElementById('batch-smart-skip');
  const smart_skip = smartSkipChk ? smartSkipChk.checked : true;
  const btnStart = document.getElementById('btn-start-batch');
  btnStart.disabled = true;
  btnStart.textContent = '⏳ Memulai...';

  fetch('/api/batch/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, limit, smart_skip })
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

// Inisialisasi awal saat halaman dibuka
window.addEventListener('DOMContentLoaded', () => {
  pindahNav('ai');
});
</script>
</body>
</html>'''

def db():
    return sqlite3.connect(DB)

def esc(s):
    return str(s or '').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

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

        q = parse_qs(u.query)

        # Endpoint Live Batch Status
        if u.path == '/api/batch/status':
            self._json(get_batch_status_data())
            return

        # Endpoint Workers Config
        if u.path == '/api/workers_config':
            self._json({'ok': True, 'workers': get_workers_config()})
            return

        # Endpoint AI Models
        if u.path == '/api/ai_models':
            cfg = load_config()
            models = fetch_9router_models(cfg)
            groups = group_models(models)
            self._json({
                'ok': True,
                'total': len(models),
                'default_model': cfg.get('default_model', 'Kira/glm-5.3-free'),
                'groups': groups
            })
            return

        # Endpoint Hadis Matan
        if u.path == '/api/hadis_matan':
            hid = int((q.get('id') or ['1'])[0])
            con = db()
            row = con.execute("SELECT id, matan_ar, terjemah, fawaid, data_status, sumber FROM hadis WHERE id=?", (hid,)).fetchone()
            con.close()
            if row:
                t = (row[2] or '').strip()
                fw = (row[3] or '').strip()
                is_comp = len(t) > 30 and not t.startswith('[Translation') and not t.startswith('[full translation') and t.lower() != 'none' and len(fw) > 15
                self._json({
                    'ok': True,
                    'id': row[0],
                    'matan_ar': row[1],
                    'terjemah': row[2],
                    'fawaid': row[3],
                    'data_status': row[4],
                    'sumber': row[5],
                    'is_complete': is_comp
                })
            else:
                self._json({'ok': False, 'error': 'Hadis tidak ditemukan'}, 404)
            return

        # Endpoint Hadis Next Target (belum lengkap)
        if u.path == '/api/hadis_next_target':
            con = db()
            row = con.execute("""
                SELECT id FROM hadis 
                WHERE terjemah IS NULL 
                   OR length(trim(terjemah)) <= 30 
                   OR terjemah LIKE '[Translation%' 
                   OR terjemah LIKE '[full translation%' 
                   OR lower(trim(terjemah)) = 'none' 
                   OR fawaid IS NULL 
                   OR length(trim(fawaid)) <= 15
                ORDER BY id ASC LIMIT 1
            """).fetchone()
            con.close()
            if row:
                self._json({'ok': True, 'target_id': row[0]})
            else:
                self._json({'ok': True, 'target_id': None, 'message': 'Semua hadis sudah lengkap!'})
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

        # Endpoint Live Batch Start
        if u.path == '/api/batch/start':
            if is_batch_running():
                self._json({'ok': False, 'error': f'Worker sudah berjalan dengan PID {BATCH_PROCESS.pid}'}, 400)
                con.close()
                return
            limit = int(body.get('limit', 10))
            model = (body.get('model') or '').strip()
            smart_skip = bool(body.get('smart_skip', True))
            cmd = ['node', os.path.join(ROOT, 'pipeline', 'batch_worker.js'), '--limit', str(limit)]
            if smart_skip:
                cmd.append('--smart-skip')
            else:
                cmd.append('--no-skip')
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
                    hadis_meta = {
                        'id': row[0],
                        'kitab': sources[0] if sources else 'Kutubut Tis‘ah',
                        'rawi': rj.get('rawi_akhir') or 'Sahabat Nabi',
                        'sanad_raw': rj.get('sanad_raw') or ''
                    }

            try:
                res = run_research_pipeline(text, hadis_meta=hadis_meta, active_workers=active_workers, custom_models=custom_models)
                self._json({'ok': True, 'results': res}); con.close(); return
            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500); con.close(); return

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
            model = body.get('model', '9router')
            if not hid or not text:
                self._json({'ok': False, 'error': 'Hadis ID dan teks wajib diisi'}, 400); con.close(); return
            ok = save_to_database(hid, text, model)
            self._json({'ok': ok}); con.close(); return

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
