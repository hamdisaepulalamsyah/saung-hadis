#!/usr/bin/env python3
# =============================================================================
# admin/server.py — Panel tinjau data Saung Hadis (HANYA LOCALHOST).
#
# Jalankan:  python admin/server.py     lalu buka http://127.0.0.1:8777
#
# Fungsi: meninjau data berstatus 'perlu_verifikasi' (grading, perawi,
# takhrij), menaikkan/menurunkan status dengan CATATAN WAJIB untuk
# 'terverifikasi', mengedit biografi perawi, dan membangun ulang etalase.
# Semua perubahan tercatat di tabel log. Server terikat ke 127.0.0.1 —
# tidak bisa diakses dari luar komputer, dan folder admin/ tidak ikut deploy.
# =============================================================================
import sqlite3, json, os, subprocess, sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'saung_master.db')
PORT = 8777

PAGE = '''<!DOCTYPE html><html lang="id"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tinjau Data — Saung Hadis (lokal)</title>
<style>
  :root { --line:#e2e0da; --ink:#1c1917; --mute:#78716c; --ok:#15803d; --hold:#a16207; }
  * { box-sizing:border-box; }
  body { font-family:Georgia,'Times New Roman',serif; margin:0; background:#faf9f6; color:var(--ink); }
  header { border-bottom:1px solid var(--line); padding:18px 28px; display:flex; justify-content:space-between; align-items:baseline; background:#fff; }
  header h1 { font-size:19px; margin:0; font-weight:600; }
  header span { color:var(--mute); font-size:13px; }
  nav { display:flex; gap:4px; padding:10px 28px 0; border-bottom:1px solid var(--line); background:#fff; }
  nav button { font:inherit; font-size:14px; padding:8px 14px; border:none; background:none; cursor:pointer; border-bottom:2px solid transparent; color:var(--mute); }
  nav button.on { color:var(--ink); border-bottom-color:var(--ink); font-weight:600; }
  main { padding:20px 28px; max-width:1100px; }
  .bar { display:flex; gap:8px; margin-bottom:14px; }
  input[type=text] { font:inherit; flex:1; padding:8px 12px; border:1px solid var(--line); border-radius:6px; background:#fff; }
  .stat { color:var(--mute); font-size:13px; margin-bottom:12px; }
  table { width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); border-radius:8px; overflow:hidden; }
  th { text-align:left; font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:var(--mute); padding:8px 12px; border-bottom:1px solid var(--line); font-weight:600; background:#fcfbf9; }
  td { padding:9px 12px; border-bottom:1px solid #efede8; font-size:14px; vertical-align:top; }
  td .ar { direction:rtl; font-size:17px; }
  td .src { color:var(--mute); font-size:12px; font-style:italic; margin-top:3px; }
  button.aksi { font:inherit; font-size:12.5px; padding:5px 10px; border-radius:6px; border:1px solid var(--line); background:#fff; cursor:pointer; margin:2px 2px 0 0; }
  button.aksi.utama { background:var(--ink); color:#fff; border-color:var(--ink); }
  .tag { font-size:11px; padding:2px 8px; border-radius:10px; background:#f0efe9; color:var(--mute); white-space:nowrap; }
  .pager { margin:12px 0; display:flex; gap:6px; }
  .pager button { font:inherit; padding:5px 12px; border:1px solid var(--line); background:#fff; border-radius:6px; cursor:pointer; }
  dialog { border:1px solid var(--line); border-radius:10px; padding:20px; width:min(480px, 92vw); }
  dialog::backdrop { background:rgba(0,0,0,.35); }
  textarea { width:100%; min-height:110px; font:inherit; padding:8px 10px; border:1px solid var(--line); border-radius:6px; }
  label { font-size:13px; color:var(--mute); display:block; margin:10px 0 4px; }
  .warn { color:var(--hold); font-size:12.5px; }
</style></head><body>
<header><h1>Tinjau Data Saung Hadis</h1><span>lokal · semua perubahan tercatat di log</span></header>
<nav>
  <button data-tab="grading" class="on">Grading</button>
  <button data-tab="syarah">Syarah</button>
  <button data-tab="takhrij">Takhrij</button>
  <button data-tab="rawi">Perawi</button>
  <button data-tab="ringkasan">Ringkasan</button>
</nav>
<main>
  <div class="bar"><input type="text" id="q" placeholder="cari... (id hadis / nama / teks)"><button class="aksi" onclick="muat(1)">Cari</button></div>
  <div class="stat" id="stat"></div>
  <div id="isi"></div>
  <div class="pager"><button onclick="muat(page-1)">‹ sebelumnya</button><button onclick="muat(page+1)">berikutnya ›</button></div>
</main>
<dialog id="dlg"><h3 id="dlg-judul" style="margin:0 0 4px;font-size:16px;"></h3><p class="warn" id="dlg-catatan-wajib" hidden>Kenaikan ke TERVERIFIKASI wajib menyertakan catatan rujukan pengecekan.</p>
<label>Catatan (wajib untuk terverifikasi)</label><textarea id="dlg-catatan" placeholder="mis: dicek ke Fath al-Bari 1/23"></textarea>
<div style="margin-top:14px; text-align:right;"><button class="aksi" onclick="dlg.close()">Batal</button> <button class="aksi utama" onclick="kirim()">Simpan</button></div></dialog>
<script>
let TAB='grading', page=1, target=null;
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{document.querySelectorAll('nav button').forEach(x=>x.classList.remove('on'));b.classList.add('on');TAB=b.dataset.tab;muat(1);});
function muat(p){ if(p<1)p=1; page=p; const q=document.getElementById('q').value;
  fetch(`/api/${TAB}?q=${encodeURIComponent(q)}&page=${page}`).then(r=>r.json()).then(d=>{
    document.getElementById('stat').textContent = d.total+' data '+d.status+' · halaman '+page;
    document.getElementById('isi').innerHTML = d.html;
  });
}
function ubah(tabel,id,nama,status){ target={tabel,id,status};
  document.getElementById('dlg-judul').textContent = (status==='terverifikasi'?'Terverifikasi: ':'Perlu verifikasi: ')+nama;
  document.getElementById('dlg-catatan-wajib').hidden = status!=='terverifikasi';
  document.getElementById('dlg-catatan').value=''; document.getElementById('dlg').showModal();
}
function kirim(){ if(!target) return;
  fetch('/api/promote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...target,catatan:document.getElementById('dlg-catatan').value})})
  .then(r=>r.json()).then(d=>{ if(d.error){alert(d.error);return;} dlg.close(); muat(page); });
}
function simpanBio(id){ const bio=document.getElementById('bio-'+id).value, src=document.getElementById('src-'+id).value;
  if(!src.trim()){alert('Sumber biografi wajib diisi.');return;}
  fetch('/api/bio',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,bio,src})}).then(r=>r.json()).then(d=>{alert(d.ok?'Tersimpan (status: draft)':'Gagal: '+(d.error||''));muat(page);});
}
function bangunEtalase(){ if(!confirm('Bangun ulang etalase dari database? (±1-10 menit)'))return;
  document.getElementById('stat').textContent='Membangun etalase... tunggu.';
  fetch('/api/etalase',{method:'POST'}).then(r=>r.json()).then(d=>{alert(d.ok?'Etalase selesai dibangun. Jangan lupa commit & push untuk menayangkan.':'Gagal');muat(page);});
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
            w = 'g.data_status=? AND (g.nama_penilai LIKE ? OR g.sumber LIKE ? OR g.hukum_placeholder IS NULL)'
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
        n = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(n) or b'{}')
        u = urlparse(self.path)
        con = db()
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
    print(f'Panel tinjau data: http://127.0.0.1:{PORT}  (Ctrl+C untuk berhenti)')
    HTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
