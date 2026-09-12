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
from http.server import HTTPServer, BaseHTTPRequestHandler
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

PAGE = '''<!DOCTYPE html><html lang="id"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel Data, AI Studio &amp; Live Batch — Saung Hadis</title>
<style>
  :root {
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-subtle: #f1f5f9;
    --border: #e2e8f0;
    --border-hover: #cbd5e1;
    --ink: #0f172a;
    --ink-secondary: #334155;
    --mute: #64748b;
    --accent: #d97706;
    --accent-light: #fef3c7;
    --ok: #16a34a;
    --ok-light: #dcfce7;
    --err: #dc2626;
    --err-light: #fee2e2;
  }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", Helvetica, Arial, sans-serif;
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 14px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .header-brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .header-logo {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: var(--accent-light);
    color: var(--accent);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 16px;
  }
  .header-title {
    font-size: 16px;
    font-weight: 700;
    color: var(--ink);
    margin: 0;
  }
  .header-meta {
    font-size: 12px;
    color: var(--mute);
  }
  nav {
    display: flex;
    gap: 6px;
    padding: 10px 24px 0;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    overflow-x: auto;
  }
  nav button {
    font: inherit;
    font-size: 13.5px;
    padding: 9px 16px;
    border: none;
    background: none;
    cursor: pointer;
    border-bottom: 2px solid transparent;
    color: var(--mute);
    font-weight: 500;
    transition: all 0.15s ease;
    white-space: nowrap;
  }
  nav button:hover {
    color: var(--ink);
  }
  nav button.on {
    color: var(--accent);
    border-bottom-color: var(--accent);
    font-weight: 700;
  }
  nav button.tab-batch {
    color: #059669;
  }
  nav button.tab-batch.on {
    border-bottom-color: #059669;
  }
  nav button.tab-ai {
    color: var(--accent);
    font-weight: 700;
  }
  nav button.tab-ai.on {
    border-bottom-color: var(--accent);
  }
  main {
    padding: 24px;
    max-width: 1180px;
    margin: 0 auto;
  }
  .bar {
    display: flex;
    gap: 8px;
    margin-bottom: 16px;
  }
  input[type=text], select {
    font: inherit;
    padding: 9px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    color: var(--ink);
    font-size: 13.5px;
    outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  input[type=text]:focus, select:focus, textarea:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.12);
  }
  input[type=text] { flex: 1; }
  .stat { color: var(--mute); font-size: 13px; margin-bottom: 14px; }
  table {
    width: 100%;
    border-collapse: collapse;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02);
  }
  th {
    text-align: left;
    font-size: 11.5px;
    letter-spacing: .04em;
    text-transform: uppercase;
    color: var(--mute);
    padding: 10px 14px;
    border-bottom: 1px solid var(--border);
    font-weight: 700;
    background: var(--surface-subtle);
  }
  td {
    padding: 12px 14px;
    border-bottom: 1px solid #f1f5f9;
    font-size: 13.5px;
    vertical-align: top;
  }
  td .ar { direction: rtl; font-size: 18px; font-family: 'Scheherazade New', 'Amiri', serif; line-height: 1.6; }
  td .src { color: var(--mute); font-size: 12px; margin-top: 4px; }
  button.aksi {
    font: inherit;
    font-size: 12.5px;
    padding: 6px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink-secondary);
    cursor: pointer;
    font-weight: 500;
    transition: all 0.15s ease;
  }
  button.aksi:hover {
    background: var(--surface-subtle);
    border-color: var(--border-hover);
    color: var(--ink);
  }
  button.aksi.utama {
    background: var(--ink);
    color: #fff;
    border-color: var(--ink);
    font-weight: 600;
  }
  button.aksi.utama:hover {
    background: #1e293b;
  }
  button.aksi.emas {
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
    font-weight: 600;
  }
  button.aksi.emas:hover {
    background: #b45309;
  }
  .tag {
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 6px;
    background: var(--surface-subtle);
    color: var(--mute);
    white-space: nowrap;
    border: 1px solid var(--border);
  }
  .pager { margin: 16px 0; display: flex; gap: 6px; }
  .pager button {
    font: inherit;
    padding: 6px 12px;
    border: 1px solid var(--border);
    background: var(--surface);
    border-radius: 6px;
    cursor: pointer;
  }
  dialog {
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    width: min(500px, 92vw);
    box-shadow: 0 10px 30px rgba(0,0,0,0.1);
  }
  dialog::backdrop { background: rgba(15, 23, 42, 0.4); }
  textarea {
    width: 100%;
    min-height: 110px;
    font: inherit;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    color: var(--ink);
    font-size: 13.5px;
    line-height: 1.6;
    outline: none;
  }
  label {
    font-size: 12.5px;
    font-weight: 600;
    color: var(--ink-secondary);
    display: block;
    margin: 12px 0 5px;
  }
  .warn { color: #b45309; font-size: 12px; }

  /* Style AI Studio & Multi-Agent */
  .ai-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 22px;
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02);
  }
  .ai-grid {
    display: grid;
    grid-template-columns: 1fr 1.25fr;
    gap: 22px;
  }
  @media(max-width: 900px){ .ai-grid { grid-template-columns: 1fr; } }
  .ai-res-box {
    background: #fafafa;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 18px;
    white-space: pre-wrap;
    font-family: inherit;
    font-size: 13.5px;
    line-height: 1.65;
    max-height: 520px;
    overflow-y: auto;
    color: var(--ink);
  }
  .badge-free {
    background: var(--ok-light);
    color: var(--ok);
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid #bbf7d0;
  }
  .badge-active {
    background: var(--accent-light);
    color: var(--accent);
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid #fde68a;
  }

  .workers-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
  }
  @media(max-width: 990px){ .workers-grid { grid-template-columns: repeat(2, 1fr); } }
  @media(max-width: 650px){ .workers-grid { grid-template-columns: 1fr; } }
  .worker-card {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 1px 2px rgba(0,0,0,0.01);
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .worker-card:hover {
    border-color: var(--border-hover);
    box-shadow: 0 3px 10px rgba(0,0,0,0.03);
  }
  .worker-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
  }
  .worker-icon {
    width: 34px;
    height: 34px;
    border-radius: 8px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 17px;
    flex-shrink: 0;
  }
  .worker-title {
    font-size: 13.5px;
    font-weight: 700;
    color: var(--ink);
    line-height: 1.3;
  }
  .worker-artitle {
    font-family: 'Scheherazade New', 'Amiri', serif;
    font-size: 13px;
    color: var(--accent);
    direction: rtl;
  }
  .worker-desc {
    font-size: 12px;
    color: var(--mute);
    line-height: 1.5;
    margin-bottom: 14px;
    min-height: 48px;
  }
  .worker-model-box {
    margin-top: auto;
    padding-top: 10px;
    border-top: 1px dashed var(--border);
  }
  .worker-status {
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 6px;
    background: var(--surface-subtle);
    color: var(--mute);
    border: 1px solid var(--border);
    font-weight: 600;
  }
  .worker-status.ok { background: var(--ok-light); color: var(--ok); border-color: #bbf7d0; }
  .worker-status.err { background: var(--err-light); color: var(--err); border-color: #fecaca; }

  .result-tabs {
    display: flex;
    gap: 6px;
    margin-bottom: 10px;
    overflow-x: auto;
    padding-bottom: 4px;
  }
  .rtab {
    font: inherit;
    font-size: 12px;
    padding: 6px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface);
    color: var(--mute);
    cursor: pointer;
    font-weight: 600;
    white-space: nowrap;
    transition: all 0.15s ease;
  }
  .rtab:hover {
    color: var(--ink);
    background: var(--surface-subtle);
  }
  .rtab.on {
    background: var(--ink);
    color: #fff;
    border-color: var(--ink);
  }

  /* Live Batch Styles */
  @keyframes pulse { 0%, 100% { opacity:1; transform:scale(1); } 50% { opacity:0.4; transform:scale(0.85); } }
  .pulse { animation: pulse 1.8s infinite; }
  .feed-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 14px;
  }
  .feed-card .feed-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 10px;
    border-bottom: 1px solid var(--surface-subtle);
    padding-bottom: 8px;
  }
  .feed-card .ar-box {
    direction: rtl;
    font-size: 18px;
    font-family: 'Scheherazade New', 'Amiri', serif;
    line-height: 1.7;
    color: var(--ink);
    background: #fafafa;
    padding: 12px 14px;
    border-radius: 8px;
    margin-bottom: 10px;
    border: 1px solid var(--border);
  }
  .feed-card .id-text {
    font-size: 13.5px;
    line-height: 1.6;
    color: var(--ink-secondary);
    margin-bottom: 10px;
  }
  .feed-card .fawaid-box {
    background: #fffbeb;
    border-left: 3px solid var(--accent);
    padding: 10px 14px;
    font-size: 13px;
    line-height: 1.6;
    color: #78350f;
    border-radius: 0 8px 8px 0;
  }
</style></head><body>
<header>
  <div class="header-brand">
    <div class="header-logo">S</div>
    <div>
      <h1 class="header-title">Saung Hadis — Admin &amp; AI Studio</h1>
      <span class="header-meta">Database Master Lokal · 9router Connected</span>
    </div>
  </div>
  <div>
    <span class="badge-free" id="header-conn-status">● Sistem Siap</span>
  </div>
</header>
<nav>
  <button data-tab="grading" class="on">Grading</button>
  <button data-tab="syarah">Syarah</button>
  <button data-tab="takhrij">Takhrij</button>
  <button data-tab="rawi">Perawi</button>
  <button data-tab="ringkasan">Ringkasan</button>
  <button data-tab="batch" class="tab-batch">⚡ Live Batch Monitor</button>
  <button data-tab="ai" class="tab-ai">✨ AI Studio (9router)</button>
</nav>
<main>
  <div id="default-panel">
    <div class="bar">
      <input type="text" id="q" placeholder="cari... (id hadis / nama / teks)">
      <button class="aksi" onclick="muat(1)">Cari</button>
      <button class="aksi" onclick="bangunEtalase()">🔨 Bangun Etalase</button>
    </div>
    <div class="stat" id="stat"></div>
    <div id="isi"></div>
    <div class="pager" id="pager">
      <button onclick="muat(page-1)">‹ sebelumnya</button>
      <button onclick="muat(page+1)">berikutnya ›</button>
    </div>
  </div>

  <!-- PANEL LIVE BATCH MONITOR -->
  <div id="batch-panel" style="display:none;">
    <!-- Summary Cards -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:12px; margin-bottom:14px;">
      <div class="ai-card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; letter-spacing:.05em; font-weight:600;">Status Worker</div>
        <div style="font-size:17px; font-weight:700; margin-top:6px; display:flex; align-items:center; gap:8px;">
          <span id="batch-status-dot" style="display:inline-block; width:10px; height:10px; border-radius:50%; background:#9ca3af;"></span>
          <span id="batch-status-label">Memeriksa...</span>
        </div>
        <div id="batch-pid-text" style="font-size:11px; color:var(--mute); margin-top:3px;">PID: -</div>
      </div>

      <div class="ai-card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; letter-spacing:.05em; font-weight:600;">Posisi Checkpoint</div>
        <div id="batch-checkpoint-id" style="font-size:19px; font-weight:700; margin-top:6px; color:var(--gold);">Hadis #0</div>
        <div id="batch-checkpoint-time" style="font-size:11px; color:var(--mute); margin-top:3px;">Update: -</div>
      </div>

      <div class="ai-card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; letter-spacing:.05em; font-weight:600;">Total Terjemah AI</div>
        <div id="batch-total-processed" style="font-size:19px; font-weight:700; margin-top:6px; color:var(--ok);">0 / 38,932</div>
        <div id="batch-percent-text" style="font-size:11px; color:var(--mute); margin-top:3px;">0% selesai</div>
      </div>

      <div class="ai-card" style="padding:14px 16px; margin:0;">
        <div style="font-size:11.5px; color:var(--mute); text-transform:uppercase; letter-spacing:.05em; font-weight:600;">Metrik Batch</div>
        <div style="font-size:15px; font-weight:600; margin-top:6px;">
          <span style="color:var(--ok);">✓ <span id="batch-ok-count">0</span> sukses</span> · 
          <span style="color:#dc2626;">✗ <span id="batch-err-count">0</span> gagal</span>
        </div>
        <div id="batch-active-model" style="font-size:11px; color:var(--mute); margin-top:3px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">Model: -</div>
      </div>
    </div>

    <!-- Progress Bar -->
    <div style="background:#e5e7eb; border-radius:6px; height:10px; overflow:hidden; margin-bottom:16px;">
      <div id="batch-progress-bar" style="width:0%; height:100%; background:linear-gradient(90deg, #10b981, #059669); transition:width 0.4s ease;"></div>
    </div>

    <!-- Control Box -->
    <div class="ai-card" style="margin-bottom:16px; padding:16px 20px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;">
        <h3 style="margin:0; font-size:15px; font-weight:600;">⚡ Kontrol Eksekusi AI Otonom</h3>
        <span style="font-size:12px; color:var(--mute);">Standar Transliterasi Baku Syariat (ā, ī, ū, ‘ayn, ḥ) Aktif</span>
      </div>
      <div style="display:flex; gap:12px; flex-wrap:wrap; align-items:flex-end;">
        <div style="flex:2; min-width:240px;">
          <label style="margin:0 0 4px; font-size:12px; font-weight:600; color:var(--ink);">Model AI 9router:</label>
          <select id="batch-model-select" style="width:100%; font-size:13px;"></select>
        </div>
        <div style="flex:1; min-width:130px;">
          <label style="margin:0 0 4px; font-size:12px; font-weight:600; color:var(--ink);">Jumlah Hadis (Limit):</label>
          <select id="batch-limit-select" style="width:100%; font-size:13px;">
            <option value="5">5 Hadis (Uji Cepat)</option>
            <option value="10" selected>10 Hadis</option>
            <option value="25">25 Hadis</option>
            <option value="50">50 Hadis</option>
            <option value="100">100 Hadis</option>
            <option value="500">500 Hadis</option>
            <option value="1000">1000 Hadis</option>
          </select>
        </div>
        <div style="display:flex; gap:8px;">
          <button id="btn-start-batch" class="aksi utama" onclick="mulaiBatch()" style="background:#059669; border-color:#059669; font-weight:600; padding:8px 16px;">
            ▶ Mulai Batch
          </button>
          <button id="btn-stop-batch" class="aksi" onclick="hentikanBatch()" style="color:#dc2626; border-color:#fca5a5; font-weight:600; padding:8px 16px;" disabled>
            ⏹ Hentikan
          </button>
          <button class="aksi" onclick="segarkanBatch(true)" style="padding:8px 12px;" title="Segarkan status sekarang">
            🔄 Refresh
          </button>
        </div>
      </div>
    </div>

    <!-- Dua Kolom: Live Terminal & Live Feed -->
    <div class="ai-grid" style="grid-template-columns:1fr 1.25fr; gap:16px;">
      <!-- Kolom 1: Live Terminal Output -->
      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h3 style="margin:0; font-size:14px; font-weight:600;">📟 Live Log Stream Worker</h3>
          <span style="font-size:11.5px; color:var(--mute);">Auto-refresh 2.5s</span>
        </div>
        <pre id="batch-console-log" style="background:#18181b; color:#a1a1aa; padding:14px; border-radius:8px; font-family:Consolas,Monaco,monospace; font-size:12px; line-height:1.5; height:520px; overflow-y:auto; white-space:pre-wrap; border:1px solid #27272a; margin:0;">Menunggu stream log worker...</pre>
      </div>

      <!-- Kolom 2: Live Translation Feed -->
      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h3 style="margin:0; font-size:14px; font-weight:600;">📜 Hasil Terjemahan Masuk Terkini</h3>
          <span id="batch-feed-count" style="font-size:11.5px; color:var(--mute);">Terakhir diproses</span>
        </div>
        <div id="batch-translation-feed" style="height:520px; overflow-y:auto; padding-right:4px;">
          <!-- Feed cards injected via JS -->
        </div>
      </div>
    </div>
  </div>

  <!-- PANEL AI STUDIO: MULTI-AGENT RESEARCH SUITE -->
  <div id="ai-panel" style="display:none;">
    <!-- Kartu 1: Divisi Pekerja AI -->
    <div class="ai-card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:10px;">
        <div>
          <h2 style="margin:0; font-size:18px; font-weight:700;">✨ Divisi Karyawan AI Peneliti Saung Hadis</h2>
          <p style="margin:4px 0 0; font-size:13px; color:var(--mute);">
            Tiap pekerja memegang keahlian khusus. <b>Pilih sendiri model 9router</b> untuk tiap pekerja sesuai ketersediaan kuota/API key Anda.
          </p>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <span id="ai-status-badge" class="badge-active">Menghubungkan ke 9router...</span>
          <button class="aksi utama" onclick="simpanSemuaPekerja()">💾 Simpan Penugasan Tim</button>
        </div>
      </div>

      <!-- Quick Action Toolbar -->
      <div style="background:#fcfbf9; border:1px solid var(--line); border-radius:8px; padding:10px 14px; margin-bottom:16px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
        <div style="font-size:12.5px; color:var(--ink); font-weight:600;">
          ⚡ Aksi Cepat Model:
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="aksi" onclick="terapkanSatuModel('Kira/qwen3.8-flash-free')">Setel Semua: Qwen 3.8 Flash (Free ⚡ Tercepat)</button>
          <button class="aksi" onclick="terapkanSatuModel('Kira/glm-5.3-free')">Setel Semua: GLM 5.3 (Free)</button>
          <button class="aksi" onclick="terapkanModelPilihanKeSemua()">Gunakan Model Pekerja 1 untuk Semua</button>
        </div>
      </div>

      <!-- Grid 6 Pekerja AI -->
      <div class="workers-grid" id="workers-container">
        <!-- Rendered dynamically by JS -->
      </div>
    </div>

    <!-- Kartu 2: Konsol Eksekusi Riset & Tahqiq -->
    <div class="ai-card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:10px;">
        <h2 style="margin:0; font-size:17px; font-weight:700;">🚀 Konsol Eksekusi Riset Hadis</h2>
        <span id="research-progress-badge" class="tag">Siap Meneliti</span>
      </div>

      <div class="ai-grid">
        <!-- Sisi Kiri: Input & Pilihan Divisi -->
        <div>
          <label style="font-weight:600; margin-top:0;">AMBIL DARI DATABASE LOKAL (KUTUBUT TIS'AH):</label>
          <div style="display:flex; gap:6px; margin-bottom:12px;">
            <input type="text" id="ai-hid" placeholder="No ID Hadis (misal: 1)" value="1" style="max-width:140px;">
            <button class="aksi" onclick="ambilHadis()">📥 Ambil Teks</button>
          </div>

          <label style="font-weight:600;">MATAN ARAB HADIS:</label>
          <textarea id="ai-matan" style="direction:rtl; font-size:16px; min-height:120px; font-family:serif; line-height:1.6;" placeholder="Teks Arab hadis..."></textarea>

          <label style="font-weight:600; margin-top:14px;">PILIH DIVISI PEKERJA YANG DILIBATKAN:</label>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:6px; background:#fcfbf9; padding:12px; border:1px solid var(--line); border-radius:8px;">
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-mutarjim" checked> 🌐 Al-Mutarjim (Terjemah)
            </label>
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-mukharrij" checked> 📚 Al-Mukharrij (Takhrij)
            </label>
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-musnid" checked> 🧬 Al-Musnid (Sanad Multijalur)
            </label>
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-rijal" checked> ⚖️ Al-Mu'addil (Rijal)
            </label>
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-syarih" checked> 📖 Asy-Syarih (Syarah &amp; Fawa'id)
            </label>
            <label style="display:flex; align-items:center; gap:6px; font-size:13px; cursor:pointer;">
              <input type="checkbox" id="chk-auditor" checked> 🕵️ Al-Muhaqqiq (Footnote)
            </label>
          </div>

          <div style="margin-top:16px;">
            <button class="aksi emas" id="btn-proses-suite" onclick="jalankanRisetTim()" style="width:100%; padding:12px; font-size:14px;">
              🚀 Jalankan Tim Peneliti AI
            </button>
          </div>
        </div>

        <!-- Sisi Kanan: Laporan Hasil Riset & Footnotes -->
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <label style="font-weight:600; margin:0;">LAPORAN HASIL PENELITIAN:</label>
            <span id="research-latency" style="font-size:12px; color:var(--mute);"></span>
          </div>

          <!-- Tab Hasil Per Divisi -->
          <div class="result-tabs" id="result-tabs">
            <button class="rtab on" onclick="switchResultTab('all', this)">📑 Semua Laporan</button>
            <button class="rtab" onclick="switchResultTab('mutarjim', this)">🌐 Terjemah</button>
            <button class="rtab" onclick="switchResultTab('mukharrij', this)">📚 Takhrij</button>
            <button class="rtab" onclick="switchResultTab('musnid', this)">🧬 Sanad</button>
            <button class="rtab" onclick="switchResultTab('rijal', this)">⚖️ Rijal</button>
            <button class="rtab" onclick="switchResultTab('syarih', this)">📖 Syarah</button>
            <button class="rtab" onclick="switchResultTab('auditor', this)">🕵️ Footnote</button>
          </div>

          <div id="ai-research-result" class="ai-res-box" style="min-height:380px;">Hasil penelitian mendalam dari masing-masing pekerja AI akan tampil di sini secara terstruktur lengkap dengan sanad multijalur dan catatan kaki ilmiah.</div>

          <div style="margin-top:14px; display:flex; gap:8px; flex-wrap:wrap;">
            <button class="aksi utama" id="btn-simpan-suite" onclick="simpanHasilSuiteKeDB()" style="flex:1; padding:10px;" disabled>
              💾 Simpan Hasil ke Database (Draft Riset)
            </button>
            <button class="aksi" onclick="copyHasilSuite()">Salin Laporan</button>
          </div>
          <div id="ai-suite-msg" style="font-size:12.5px; color:var(--ok); margin-top:6px;"></div>
        </div>
      </div>
    </div>
  </div>
</main>

<dialog id="dlg"><h3 id="dlg-judul" style="margin:0 0 4px;font-size:16px;"></h3><p class="warn" id="dlg-catatan-wajib" hidden>Kenaikan ke TERVERIFIKASI wajib menyertakan catatan rujukan pengecekan.</p>
<label>Catatan (wajib untuk terverifikasi)</label><textarea id="dlg-catatan" placeholder="mis: dicek ke Fath al-Bari 1/23"></textarea>
<div style="margin-top:14px; text-align:right;"><button class="aksi" onclick="dlg.close()">Batal</button> <button class="aksi utama" onclick="kirim()">Simpan</button></div></dialog>

<script>
let TAB='grading', page=1, target=null;
let aiModelsData = null;
let batchPollInterval = null;

document.querySelectorAll('nav button').forEach(b=>{
  b.onclick=()=>{
    document.querySelectorAll('nav button').forEach(x=>x.classList.remove('on'));
    b.classList.add('on');
    TAB=b.dataset.tab;
    if(TAB === 'ai'){
      document.getElementById('default-panel').style.display='none';
      document.getElementById('ai-panel').style.display='block';
      document.getElementById('batch-panel').style.display='none';
      muatAIStudio();
    } else if(TAB === 'batch'){
      document.getElementById('default-panel').style.display='none';
      document.getElementById('ai-panel').style.display='none';
      document.getElementById('batch-panel').style.display='block';
      muatBatchMonitor();
    } else {
      document.getElementById('default-panel').style.display='block';
      document.getElementById('ai-panel').style.display='none';
      document.getElementById('batch-panel').style.display='none';
      muat(1);
    }
  };
});

function muat(p){
  if(p<1) p=1;
  page=p;
  const q=document.getElementById('q').value;
  fetch(`/api/${TAB}?q=${encodeURIComponent(q)}&page=${page}`).then(r=>r.json()).then(d=>{
    document.getElementById('stat').textContent = d.total+' data '+d.status+' · halaman '+page;
    document.getElementById('isi').innerHTML = d.html;
  });
}

function ubah(tabel,id,nama,status){
  target={tabel,id,status};
  document.getElementById('dlg-judul').textContent = (status==='terverifikasi'?'Terverifikasi: ':'Perlu verifikasi: ')+nama;
  document.getElementById('dlg-catatan-wajib').hidden = status!=='terverifikasi';
  document.getElementById('dlg-catatan').value='';
  document.getElementById('dlg').showModal();
}

function kirim(){
  if(!target) return;
  fetch('/api/promote',{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({...target, catatan:document.getElementById('dlg-catatan').value})
  }).then(r=>r.json()).then(d=>{
    if(d.error){alert(d.error); return;}
    dlg.close();
    muat(page);
  });
}

function simpanBio(id){
  const bio=document.getElementById('bio-'+id).value, src=document.getElementById('src-'+id).value;
  if(!src.trim()){alert('Sumber biografi wajib diisi.'); return;}
  fetch('/api/bio',{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id,bio,src})
  }).then(r=>r.json()).then(d=>{
    alert(d.ok?'Tersimpan (status: draft)':'Gagal: '+(d.error||''));
    muat(page);
  });
}

function bangunEtalase(){
  if(!confirm('Bangun ulang etalase dari database? (±1-10 menit)')) return;
  document.getElementById('stat').textContent='Membangun etalase... tunggu.';
  fetch('/api/etalase',{method:'POST'}).then(r=>r.json()).then(d=>{
    alert(d.ok?'Etalase selesai dibangun. Jangan lupa commit & push untuk menayangkan.':'Gagal');
    muat(page);
  });
}

/* ========================================================
   LOGIKA LIVE BATCH MONITOR
   ======================================================== */
function muatBatchMonitor(){
  if(!aiModelsData){
    fetch('/api/ai_models').then(r=>r.json()).then(d=>{
      aiModelsData = d;
      renderBatchModelSelect(d);
    });
  } else {
    renderBatchModelSelect(aiModelsData);
  }
  segarkanBatch(true);
  if(!batchPollInterval){
    batchPollInterval = setInterval(()=>{
      if(TAB === 'batch'){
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
  const provs = Object.keys(groups).sort((a,b)=>{
    if(a.toLowerCase()==='kira') return -1;
    if(b.toLowerCase()==='kira') return 1;
    return a.localeCompare(b);
  });

  for(const prov of provs){
    const optgroup = document.createElement('optgroup');
    optgroup.label = `Provider: ${prov.toUpperCase()} (${groups[prov].length} model)`;
    for(const m of groups[prov]){
      const opt = document.createElement('option');
      opt.value = m.id;
      const isFree = m.id.toLowerCase().includes('free') || m.id.includes(':free') ? ' [GRATIS]' : '';
      opt.textContent = `${m.id}${isFree}`;
      if(m.id === defaultModel) opt.selected = true;
      optgroup.appendChild(opt);
    }
    sel.appendChild(optgroup);
  }
}

function segarkanBatch(isManual){
  fetch('/api/batch/status').then(r=>r.json()).then(d=>{
    // Status & PID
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
      btnStart.style.opacity = '0.6';
      btnStop.disabled = false;
    } else {
      dot.style.background = '#9ca3af';
      dot.className = '';
      label.textContent = 'Siaga (Idle)';
      label.style.color = 'var(--ink)';
      pidText.textContent = 'PID: -';
      btnStart.disabled = false;
      btnStart.style.opacity = '1';
      btnStop.disabled = true;
    }

    // Checkpoint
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

    // Progress
    const total = d.total_hadis || 38932;
    const done = d.total_translated || 0;
    const pct = ((done / total) * 100).toFixed(2);
    document.getElementById('batch-total-processed').textContent = `${done.toLocaleString('id-ID')} / ${total.toLocaleString('id-ID')}`;
    document.getElementById('batch-percent-text').textContent = `${pct}% selesai`;
    document.getElementById('batch-progress-bar').style.width = `${pct}%`;

    // Metrics
    document.getElementById('batch-ok-count').textContent = cp.processed_count || 0;
    document.getElementById('batch-err-count').textContent = cp.errors_count || 0;
    const selModel = document.getElementById('batch-model-select').value;
    document.getElementById('batch-active-model').textContent = 'Model: ' + (selModel || '-');

    // Terminal Log
    const logBox = document.getElementById('batch-console-log');
    if(d.logs){
      const wasAtBottom = logBox.scrollHeight - logBox.scrollTop <= logBox.clientHeight + 40;
      logBox.textContent = d.logs;
      if(wasAtBottom || isManual){
        logBox.scrollTop = logBox.scrollHeight;
      }
    } else {
      logBox.textContent = 'Belum ada catatan log aktif.';
    }

    // Recent Feed
    renderFeed(d.recent || []);
  }).catch(e=>{
    console.error('Error fetching batch status:', e);
  });
}

function renderFeed(items){
  const feed = document.getElementById('batch-translation-feed');
  if(!items || items.length === 0){
    feed.innerHTML = '<div style="color:var(--mute); padding:20px; text-align:center; font-style:italic;">Belum ada hadis yang diterjemahkan dengan AI.</div>';
    return;
  }
  let html = '';
  for(const item of items){
    let fawaidHtml = '';
    if(item.fawaid && item.fawaid.length > 0){
      const listItems = item.fawaid.slice(0, 4).map(f => `<li>${esc(f)}</li>`).join('');
      fawaidHtml = `
        <div class="fawaid-box" style="margin-top:8px;">
          <div style="font-weight:600; color:var(--gold); margin-bottom:4px; font-size:12px;">📌 Fawa'id &amp; Intisari Ilmiah:</div>
          <ol style="margin:0; padding-left:18px;">${listItems}</ol>
        </div>
      `;
    }

    html += `
      <div class="feed-card">
        <div class="feed-header">
          <div style="font-weight:700; font-size:13.5px; color:var(--ink);">
            Hadis #${item.id} <span style="font-weight:normal; color:var(--mute); font-size:12px;">· ${esc(item.source_label)}</span>
          </div>
          <span class="tag" style="font-size:10.5px;">${esc(item.sumber || '9router AI')}</span>
        </div>
        <div class="ar-box">${esc(item.matan_ar)}</div>
        <div class="id-text"><b>Terjemahan:</b> ${esc(item.terjemah)}</div>
        ${fawaidHtml}
      </div>
    `;
  }
  feed.innerHTML = html;
}

function mulaiBatch(){
  const model = document.getElementById('batch-model-select').value;
  const limit = document.getElementById('batch-limit-select').value;
  const btnStart = document.getElementById('btn-start-batch');
  btnStart.disabled = true;
  btnStart.textContent = '⏳ Memulai...';

  fetch('/api/batch/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, limit })
  }).then(r=>r.json()).then(d=>{
    btnStart.textContent = '▶ Mulai Batch';
    if(d.ok){
      segarkanBatch(true);
    } else {
      alert('Gagal memulai worker: ' + (d.error || 'Unknown error'));
      btnStart.disabled = false;
    }
  }).catch(e=>{
    btnStart.disabled = false;
    btnStart.textContent = '▶ Mulai Batch';
    alert('Error koneksi: ' + e.message);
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
  }).then(r=>r.json()).then(d=>{
    btnStop.textContent = '⏹ Hentikan';
    segarkanBatch(true);
  }).catch(e=>{
    btnStop.disabled = false;
    btnStop.textContent = '⏹ Hentikan';
    alert('Error: ' + e.message);
  });
}

/* ========================================================
   LOGIKA AI STUDIO: MULTI-AGENT RESEARCH SUITE (9ROUTER)
   ======================================================== */
let aiModelsList = [];
let aiWorkersConfig = {};
let latestResearchResults = {};
let currentResultTab = 'all';

function muatAIStudio(){
  fetch('/api/ai_models').then(r=>r.json()).then(modelsData=>{
    aiModelsList = modelsData;
    document.getElementById('ai-status-badge').textContent = `9router: ${modelsData.total} Model Tersedia`;
    document.getElementById('ai-status-badge').className = 'badge-free';

    // Ambil konfigurasi worker
    fetch('/api/workers_config').then(r=>r.json()).then(wData=>{
      aiWorkersConfig = wData.workers || {};
      renderWorkersCards(aiWorkersConfig, aiModelsList);
      ambilHadis(); // Muat hadis #1 otomatis
    });
  }).catch(e=>{
    document.getElementById('ai-status-badge').textContent = 'Koneksi gagal: '+e.message;
    document.getElementById('ai-status-badge').className = 'tag';
  });
}

function renderWorkersCards(workers, modelsData){
  const container = document.getElementById('workers-container');
  container.innerHTML = '';

  const groups = modelsData.groups || {};
  const provs = Object.keys(groups).sort((a,b)=>{
    if(a.toLowerCase()==='kira') return -1;
    if(b.toLowerCase()==='kira') return 1;
    return a.localeCompare(b);
  });

  for(const [wid, w] of Object.entries(workers)){
    const card = document.createElement('div');
    card.className = 'worker-card';

    // Generate options HTML
    let optsHtml = '';
    for(const prov of provs){
      optsHtml += `<optgroup label="Provider: ${prov.toUpperCase()} (${groups[prov].length} model)">`;
      for(const m of groups[prov]){
        const isFree = m.id.toLowerCase().includes('free') || m.id.includes(':free') ? ' [GRATIS]' : '';
        const sel = (m.id === w.model) ? 'selected' : '';
        optsHtml += `<option value="${m.id}" ${sel}>${m.id}${isFree}</option>`;
      }
      optsHtml += '</optgroup>';
    }

    card.innerHTML = `
      <div>
        <div class="worker-header">
          <div class="worker-icon">${w.icon}</div>
          <div style="flex:1;">
            <div class="worker-title">${w.title}</div>
            <div class="worker-artitle">${w.ar_title}</div>
          </div>
          <span id="status-worker-${wid}" class="worker-status">Siap</span>
        </div>
        <div class="worker-desc">${w.desc}</div>
      </div>
      <div class="worker-model-box">
        <label style="font-size:11px; font-weight:700; color:var(--mute); text-transform:uppercase; margin-bottom:4px; display:block;">Model 9router Pilihan Bos:</label>
        <div style="display:flex; gap:4px;">
          <select id="select-worker-${wid}" class="worker-select" style="flex:1; font-size:12px; padding:6px 8px;">
            ${optsHtml}
          </select>
          <button class="aksi" onclick="tesModelPekerja('${wid}')" title="Tes apakah model ini aktif di 9router">🔍 Tes</button>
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
  statusEl.className = 'worker-status';

  fetch('/api/test_model', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({model})
  }).then(r=>r.json()).then(d=>{
    if(d.ok){
      statusEl.textContent = `✅ Aktif (${d.took}s)`;
      statusEl.className = 'worker-status ok';
    } else {
      statusEl.textContent = `❌ Gagal (${d.took}s)`;
      statusEl.className = 'worker-status err';
      alert(`Model [${model}] gagal merespons: ${d.error}\n\nSilakan pilih model lain dari dropdown.`);
    }
  }).catch(e=>{
    statusEl.textContent = '❌ Error';
    statusEl.className = 'worker-status err';
  });
}

function terapkanSatuModel(modelName){
  document.querySelectorAll('.worker-select').forEach(sel=>{
    sel.value = modelName;
  });
  alert(`Semua pekerja disetel ke model: [${modelName}]\nSilakan klik tombol "Simpan Penugasan Tim" untuk mematenkannya.`);
}

function terapkanModelPilihanKeSemua(){
  const firstSel = document.querySelector('.worker-select');
  if(!firstSel) return;
  const chosen = firstSel.value;
  terapkanSatuModel(chosen);
}

function simpanSemuaPekerja(){
  const mapping = {};
  document.querySelectorAll('.worker-select').forEach(sel=>{
    const wid = sel.id.replace('select-worker-', '');
    mapping[wid] = sel.value;
  });

  fetch('/api/workers_config', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({workers: mapping})
  }).then(r=>r.json()).then(d=>{
    if(d.ok){
      alert('✅ Penugasan model untuk seluruh karyawan AI berhasil disimpan!');
    } else {
      alert('Gagal menyimpan: ' + (d.error || 'Unknown error'));
    }
  });
}

function ambilHadis(){
  const hid = document.getElementById('ai-hid').value || 1;
  fetch(`/api/hadis_matan?id=${hid}`).then(r=>r.json()).then(d=>{
    if(d.ok){
      document.getElementById('ai-matan').value = d.matan_ar;
      document.getElementById('ai-suite-msg').textContent = '';
    } else {
      alert('Hadis #' + hid + ' tidak ditemukan');
    }
  });
}

function jalankanRisetTim(){
  const text = document.getElementById('ai-matan').value.trim();
  if(!text){ alert('Teks matan Arab hadis kosong!'); return; }
  const hid = document.getElementById('ai-hid').value;

  const activeWorkers = [];
  ['mutarjim','mukharrij','musnid','rijal','syarih','auditor'].forEach(wid=>{
    const chk = document.getElementById(`chk-${wid}`);
    if(chk && chk.checked) activeWorkers.push(wid);
  });

  if(activeWorkers.length === 0){
    alert('Pilih minimal satu divisi pekerja untuk meneliti!');
    return;
  }

  const customModels = {};
  activeWorkers.forEach(wid=>{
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
  pBadge.className = 'badge-active';
  resBox.textContent = 'Mengirim data hadis ke Tim Peneliti AI (9router)...\nMohon tunggu beberapa saat karena proses meliputi transliterasi syar\'i, takhrij, silsilah sanad, rijal, syarah, dan audit footnote.';
  latSpan.textContent = '';
  document.getElementById('ai-suite-msg').textContent = '';

  const t0 = Date.now();
  fetch('/api/run_research', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      hadis_id: hid,
      text: text,
      workers: activeWorkers,
      custom_models: customModels
    })
  }).then(r=>r.json()).then(d=>{
    btn.disabled = false;
    btn.textContent = '🚀 Jalankan Tim Peneliti AI';
    const took = ((Date.now() - t0)/1000).toFixed(2);
    latSpan.textContent = `Selesai dalam ${took}s`;

    if(d.ok){
      latestResearchResults = d.results || {};
      pBadge.textContent = 'Riset Selesai ✅';
      pBadge.className = 'badge-free';
      saveBtn.disabled = false;
      renderResultDisplay();
    } else {
      resBox.textContent = 'Gagal menjalankan riset: ' + (d.error || 'Unknown error');
      pBadge.textContent = 'Gagal ❌';
      pBadge.className = 'tag';
      saveBtn.disabled = true;
    }
  }).catch(err=>{
    btn.disabled = false;
    btn.textContent = '🚀 Jalankan Tim Peneliti AI';
    resBox.textContent = 'Koneksi error: ' + err.message;
    pBadge.textContent = 'Error Jaringan';
    saveBtn.disabled = true;
  });
}

function switchResultTab(tabName, btnEl){
  currentResultTab = tabName;
  document.querySelectorAll('.rtab').forEach(b=>b.classList.remove('on'));
  if(btnEl) btnEl.classList.add('on');
  renderResultDisplay();
}

function renderResultDisplay(){
  const resBox = document.getElementById('ai-research-result');
  const r = latestResearchResults;
  if(!r || Object.keys(r).length === 0){
    resBox.textContent = 'Belum ada hasil penelitian.';
    return;
  }

  if(currentResultTab === 'all'){
    let combined = '';
    const titles = {
      mutarjim: '🌐 1. TERJEMAHAN & TRANSLITERASI BAKU (AL-MUTARJIM)',
      mukharrij: '📚 2. TAKHRIJ & KATALOG MUKHRIJ (AL-MUKHARRIJ)',
      musnid: '🧬 3. SILSILAH SANAD MULTIJALUR & MADAR (AL-MUSNID)',
      rijal: '⚖️ 4. VALIDASI RIJAL & JARH WA TA\'DIL (AL-MU\'ADDIL)',
      syarih: '📖 5. SYARAH & FAWA\'ID ILMIAH (ASY-SYARIH)',
      auditor: '🕵️ 6. HASIL AUDIT & CATATAN KAKI ILMIAH (AL-MUHAQQIQ)'
    };
    for(const [wid, data] of Object.entries(r)){
      combined += `=======================================================
`;
      combined += `${titles[wid] || wid.toUpperCase()} [Model: ${data.model} · ${data.took}s]
`;
      combined += `=======================================================

`;
      if(data.ok){
        combined += data.output + '


';
      } else {
        combined += `[GAGAL]: ${data.error}


`;
      }
    }
    resBox.textContent = combined.trim();
  } else {
    const data = r[currentResultTab];
    if(data){
      if(data.ok){
        resBox.textContent = `[Model: ${data.model} · ${data.took}s]

` + data.output;
      } else {
        resBox.textContent = `[GAGAL]: ${data.error}`;
      }
    } else {
      resBox.textContent = `Divisi [${currentResultTab}] tidak diikutsertakan dalam riset ini.`;
    }
  }
}

function simpanHasilSuiteKeDB(){
  const hid = document.getElementById('ai-hid').value;
  const text = document.getElementById('ai-research-result').textContent;
  if(!text || text.startsWith('Belum ada hasil')){ return; }

  fetch('/api/ai_save', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      hadis_id: hid,
      text: text,
      model: 'Multi-Agent Research Suite'
    })
  }).then(r=>r.json()).then(d=>{
    if(d.ok){
      document.getElementById('ai-suite-msg').textContent = `✅ Berhasil disimpan sebagai draft penelitian untuk Hadis #${hid}!`;
      setTimeout(()=>{ document.getElementById('ai-suite-msg').textContent = ''; }, 6000);
    } else {
      alert('Gagal menyimpan ke database.');
    }
  });
}

function copyHasilSuite(){
  const text = document.getElementById('ai-research-result').textContent;
  if(!text) return;
  navigator.clipboard.writeText(text).then(()=>{
    alert('Laporan penelitian berhasil disalin ke clipboard!');
  });
}
);
}
</script></body></html>'''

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
        self.send_header('Content-Length', len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/':
            body = PAGE.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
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
            row = con.execute("SELECT id, matan_ar FROM hadis WHERE id=?", (hid,)).fetchone()
            con.close()
            if row:
                self._json({'ok': True, 'id': row[0], 'matan_ar': row[1]})
            else:
                self._json({'ok': False, 'error': 'Hadis tidak ditemukan'}, 404)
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
            total = con.execute("SELECT COUNT(*) FROM grading g WHERE g.data_status=? AND (g.nama_penilai LIKE ? OR CAST(g.hadis_id AS TEXT) LIKE ?)", (status, like, like)).fetchone()[0]
            rows = con.execute('''SELECT g.id, g.hadis_id, g.nama_penilai, g.grade_kanonik, g.kutipan, g.sumber, h.matan_ar
                FROM grading g JOIN hadis h ON h.id=g.hadis_id
                WHERE g.data_status=? AND (g.nama_penilai LIKE ? OR CAST(g.hadis_id AS TEXT) LIKE ?)
                ORDER BY g.hadis_id LIMIT 25 OFFSET ?''', (status, like, like, off)).fetchall()
            html = ''
            for idr, hid, nama, gk, kut, sumber, matan in rows:
                html += f'''<tr><td>{hid}</td><td><div class="ar">{esc(matan[:90])}…</div></td>
                <td><b>{esc(nama)}</b><div>{esc(gk)}</div>{('<div>'+esc(kut)+'</div>') if kut else ''}<div class="src">{esc(sumber)}</div></td>
                <td><button class="aksi utama" onclick="ubah('grading',{idr},'grading #{idr} — hadis {hid}','terverifikasi')">Terverifikasi</button>
                <button class="aksi" onclick="ubah('grading',{idr},'grading #{idr}','perlu_verifikasi')">Tahan</button>
                <button class="aksi" onclick="ubah('grading',{idr},'grading #{idr}','draft')">Draft</button></td></tr>'''
            self._json({'total': total, 'status': status, 'html': html}); con.close(); return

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
            self._json({'total': total, 'status': status, 'html': html}); con.close(); return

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
            self._json({'total': total, 'status': status, 'html': html}); con.close(); return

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
            cmd = ['node', os.path.join(ROOT, 'pipeline', 'batch_worker.js'), '--limit', str(limit)]
            if model:
                cmd.extend(['--model', model])
            try:
                log_fp = open(BATCH_LOG_FILE, 'a', encoding='utf-8')
                log_fp.write(f"\n--- [START BATCH WORKER at {time.strftime('%Y-%m-%d %H:%M:%S')}] limit={limit} model={model} ---\n")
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
    HTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
