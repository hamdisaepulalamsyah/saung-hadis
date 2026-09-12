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
  :root { --line:#e2e0da; --ink:#1c1917; --mute:#78716c; --ok:#15803d; --hold:#a16207; --gold:#b45309; }
  * { box-sizing:border-box; }
  body { font-family:Georgia,'Times New Roman',serif; margin:0; background:#faf9f6; color:var(--ink); }
  header { border-bottom:1px solid var(--line); padding:16px 28px; display:flex; justify-content:space-between; align-items:baseline; background:#fff; }
  header h1 { font-size:19px; margin:0; font-weight:600; }
  header span { color:var(--mute); font-size:13px; }
  nav { display:flex; gap:4px; padding:10px 28px 0; border-bottom:1px solid var(--line); background:#fff; flex-wrap:wrap; }
  nav button { font:inherit; font-size:14px; padding:8px 14px; border:none; background:none; cursor:pointer; border-bottom:2px solid transparent; color:var(--mute); }
  nav button.on { color:var(--ink); border-bottom-color:var(--ink); font-weight:600; }
  nav button.tab-batch { margin-left:auto; color:#059669; font-weight:600; }
  nav button.tab-batch.on { border-bottom-color:#059669; color:#059669; }
  nav button.tab-ai { color:var(--gold); font-weight:600; }
  nav button.tab-ai.on { border-bottom-color:var(--gold); color:var(--gold); }
  main { padding:20px 28px; max-width:1150px; margin:0 auto; }
  .bar { display:flex; gap:8px; margin-bottom:14px; }
  input[type=text], select { font:inherit; padding:8px 12px; border:1px solid var(--line); border-radius:6px; background:#fff; }
  input[type=text] { flex:1; }
  .stat { color:var(--mute); font-size:13px; margin-bottom:12px; }
  table { width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); border-radius:8px; overflow:hidden; }
  th { text-align:left; font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:var(--mute); padding:8px 12px; border-bottom:1px solid var(--line); font-weight:600; background:#fcfbf9; }
  td { padding:9px 12px; border-bottom:1px solid #efede8; font-size:14px; vertical-align:top; }
  td .ar { direction:rtl; font-size:17px; }
  td .src { color:var(--mute); font-size:12px; font-style:italic; margin-top:3px; }
  button.aksi { font:inherit; font-size:12.5px; padding:6px 12px; border-radius:6px; border:1px solid var(--line); background:#fff; cursor:pointer; margin:2px 2px 0 0; }
  button.aksi.utama { background:var(--ink); color:#fff; border-color:var(--ink); }
  button.aksi.emas { background:var(--gold); color:#fff; border-color:var(--gold); font-weight:600; }
  .tag { font-size:11px; padding:2px 8px; border-radius:10px; background:#f0efe9; color:var(--mute); white-space:nowrap; }
  .pager { margin:12px 0; display:flex; gap:6px; }
  .pager button { font:inherit; padding:5px 12px; border:1px solid var(--line); background:#fff; border-radius:6px; cursor:pointer; }
  dialog { border:1px solid var(--line); border-radius:10px; padding:20px; width:min(480px, 92vw); }
  dialog::backdrop { background:rgba(0,0,0,.35); }
  textarea { width:100%; min-height:110px; font:inherit; padding:8px 10px; border:1px solid var(--line); border-radius:6px; }
  label { font-size:13px; color:var(--mute); display:block; margin:10px 0 4px; }
  .warn { color:var(--hold); font-size:12.5px; }

  /* Style AI Studio & Batch Monitor */
  .ai-card { background:#fff; border:1px solid var(--line); border-radius:8px; padding:20px; margin-bottom:16px; box-shadow:0 1px 3px rgba(0,0,0,0.02); }
  .ai-grid { display:grid; grid-template-columns: 1fr 1.2fr; gap:20px; }
  @media(max-width:850px){ .ai-grid { grid-template-columns:1fr; } }
  .ai-res-box { background:#fcfbf9; border:1px solid var(--line); border-radius:6px; padding:16px; white-space:pre-wrap; font-family:inherit; font-size:14px; line-height:1.6; max-height:550px; overflow-y:auto; }
  .badge-free { background:#dcfce7; color:#15803d; font-size:11px; font-weight:bold; padding:2px 6px; border-radius:4px; }
  .badge-active { background:#fef3c7; color:#b45309; font-size:11px; font-weight:bold; padding:2px 6px; border-radius:4px; }

  @keyframes pulse { 0%, 100% { opacity:1; transform:scale(1); } 50% { opacity:0.4; transform:scale(0.85); } }
  .pulse { animation: pulse 1.8s infinite; }
  .feed-card { background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px 16px; margin-bottom:12px; transition:box-shadow 0.2s; }
  .feed-card:hover { box-shadow:0 2px 8px rgba(0,0,0,0.06); }
  .feed-card .feed-header { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:8px; border-bottom:1px dashed #efede8; padding-bottom:6px; }
  .feed-card .ar-box { direction:rtl; font-size:16px; font-family:'Traditional Arabic','Scheherazade New',Georgia,serif; line-height:1.7; color:#1c1917; background:#fcfbf9; padding:10px 12px; border-radius:6px; margin-bottom:8px; }
  .feed-card .id-text { font-size:13.5px; line-height:1.6; color:#292524; margin-bottom:8px; }
  .feed-card .fawaid-box { background:#fbfaf7; border-left:3px solid var(--gold); padding:8px 12px; font-size:12.5px; line-height:1.5; color:#44403c; border-radius:0 6px 6px 0; }
</style></head><body>
<header>
  <h1>Tinjau Data Saung Hadis</h1>
  <span>lokal · SQLite master · 9router connected</span>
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

  <!-- PANEL AI STUDIO -->
  <div id="ai-panel" style="display:none;">
    <div class="ai-card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h2 style="margin:0; font-size:17px; font-weight:600;">✨ 9router Hadith Studio</h2>
        <span id="ai-status-badge" class="badge-active">Menghubungkan ke 9router...</span>
      </div>
      <p style="margin:0 0 14px; font-size:13.5px; color:var(--mute);">
        Terhubung langsung ke <b>https://pyxisaja.my.id/v1</b>. Anda dapat memilih salah satu dari seluruh <b>154 model</b> 9router di bawah ini untuk menerjemahkan matan &amp; menyusun poin fawa'id ilmiah.
      </p>

      <div class="ai-grid">
        <!-- Kolom Kiri: Pengaturan & Input -->
        <div>
          <label style="font-weight:600; margin-top:0;">PILIHAN MODEL 9ROUTER (Persis 9router Dashboard):</label>
          <div style="display:flex; gap:6px; margin-bottom:8px;">
            <select id="ai-model-select" style="flex:1; font-size:13.5px;">
              <option>Memuat model 9router...</option>
            </select>
            <button class="aksi" onclick="simpanDefaultModel()" title="Jadikan model default">Simpan Default</button>
          </div>
          <div style="font-size:12px; color:var(--mute); margin-bottom:14px;" id="ai-model-hint">
            Model rekomendasi gratis: <b>Kira/glm-5.3-free</b> (terbaik), <b>Kira/qwen3.8-flash-free</b> (tercepat).
          </div>

          <label style="font-weight:600;">PILIH HADIS DARI DATABASE LOKAL:</label>
          <div style="display:flex; gap:6px; margin-bottom:10px;">
            <input type="text" id="ai-hid" placeholder="No ID Hadis (misal: 1)" value="1" style="max-width:120px;">
            <button class="aksi" onclick="ambilHadis()">📥 Ambil Teks</button>
          </div>

          <label style="font-weight:600;">MATAN ARAB:</label>
          <textarea id="ai-matan" style="direction:rtl; font-size:16px; min-height:130px; font-family:serif;" placeholder="Teks Arab hadis..."></textarea>

          <div style="margin-top:14px;">
            <button class="aksi emas" id="btn-proses-ai" onclick="jalankanAI()" style="width:100%; padding:10px;">
              🚀 Proses Terjemah &amp; Fawa'id dengan AI
            </button>
          </div>
        </div>

        <!-- Kolom Kanan: Hasil & Simpan -->
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
            <label style="font-weight:600; margin:0;">HASIL GENERASI AI:</label>
            <span id="ai-latency" style="font-size:12px; color:var(--mute);"></span>
          </div>
          <div id="ai-result" class="ai-res-box">Hasil terjemahan dan fawa'id hadis akan muncul di sini setelah diproses.</div>
          
          <div style="margin-top:12px; display:flex; gap:8px;">
            <button class="aksi utama" id="btn-simpan-db" onclick="simpanKeDB()" style="flex:1; padding:9px;" disabled>
              💾 Simpan Hasil ke Database (Draft)
            </button>
            <button class="aksi" onclick="copyHasil()">Salin Teks</button>
          </div>
          <div id="ai-save-msg" style="font-size:12.5px; color:var(--ok); margin-top:6px;"></div>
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
   LOGIKA AI STUDIO (9ROUTER)
   ======================================================== */
function muatAIStudio(){
  if(aiModelsData) return;
  fetch('/api/ai_models').then(r=>r.json()).then(d=>{
    aiModelsData = d;
    renderModelSelect(d);
    ambilHadis(); // Muat hadis #1 otomatis
  }).catch(e=>{
    document.getElementById('ai-status-badge').textContent = 'Koneksi gagal: '+e.message;
    document.getElementById('ai-status-badge').className = 'tag';
  });
}

function renderModelSelect(data){
  const sel = document.getElementById('ai-model-select');
  sel.innerHTML = '';
  document.getElementById('ai-status-badge').textContent = `9router Terhubung: ${data.total} Model Tersedia`;
  document.getElementById('ai-status-badge').className = 'badge-free';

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

function simpanDefaultModel(){
  const model = document.getElementById('ai-model-select').value;
  fetch('/api/ai_set_default', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({model})
  }).then(r=>r.json()).then(d=>{
    alert('Model default 9router berhasil disimpan: ' + d.model);
  });
}

function ambilHadis(){
  const hid = document.getElementById('ai-hid').value || 1;
  fetch(`/api/hadis_matan?id=${hid}`).then(r=>r.json()).then(d=>{
    if(d.ok){
      document.getElementById('ai-matan').value = d.matan_ar;
      document.getElementById('ai-save-msg').textContent = '';
    } else {
      alert('Hadis #' + hid + ' tidak ditemukan');
    }
  });
}

function jalankanAI(){
  const text = document.getElementById('ai-matan').value.trim();
  if(!text){ alert('Teks matan Arab kosong!'); return; }
  const model = document.getElementById('ai-model-select').value;
  const hid = document.getElementById('ai-hid').value;

  const btn = document.getElementById('btn-proses-ai');
  const resBox = document.getElementById('ai-result');
  const latSpan = document.getElementById('ai-latency');
  const saveBtn = document.getElementById('btn-simpan-db');

  btn.disabled = true;
  btn.textContent = '⏳ Sedang memproses ke 9router (' + model + ')...';
  resBox.textContent = 'Menghubungi 9router API... Mohon tunggu (±15-60 detik tergantung model).';
  latSpan.textContent = '';
  document.getElementById('ai-save-msg').textContent = '';

  fetch('/api/ai_generate', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({hadis_id: hid, model: model, text: text})
  }).then(r=>r.json()).then(d=>{
    btn.disabled = false;
    btn.textContent = "🚀 Proses Terjemah & Fawa'id dengan AI";
    if(d.ok){
      resBox.textContent = d.result;
      latSpan.textContent = `Selesai dalam ${d.took}s`;
      saveBtn.disabled = false;
    } else {
      resBox.textContent = 'Gagal memproses: ' + (d.error || 'Unknown error');
      saveBtn.disabled = true;
    }
  }).catch(err=>{
    btn.disabled = false;
    btn.textContent = "🚀 Proses Terjemah & Fawa'id dengan AI";
    resBox.textContent = 'Koneksi error: ' + err.message;
    saveBtn.disabled = true;
  });
}

function simpanKeDB(){
  const hid = document.getElementById('ai-hid').value;
  const text = document.getElementById('ai-result').textContent;
  const model = document.getElementById('ai-model-select').value;
  if(!text || text.startsWith('Hasil terjemahan')){ return; }

  fetch('/api/ai_save', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({hadis_id: hid, text: text, model: model})
  }).then(r=>r.json()).then(d=>{
    if(d.ok){
      document.getElementById('ai-save-msg').textContent = '✅ Berhasil disimpan ke tabel "faidah" (status: draft)!';
      document.getElementById('btn-simpan-db').disabled = true;
    } else {
      alert('Gagal menyimpan ke database');
    }
  });
}

function copyHasil(){
  const text = document.getElementById('ai-result').textContent;
  navigator.clipboard.writeText(text).then(()=>{
    alert('Teks berhasil disalin ke clipboard!');
  });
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
