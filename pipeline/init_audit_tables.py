import sqlite3
import re
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
LOG_PATH = os.path.join(ROOT, 'pipeline', 'audit_worker.log')

def init_audit_tables():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    cur = conn.cursor()
    
    # 1. Buat tabel audit_history
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hadis_id INTEGER NOT NULL,
            audit_score INTEGER,
            verdict TEXT,
            pillar_scores_json TEXT,
            findings_json TEXT,
            remediation_json TEXT,
            summary_tahqiq TEXT,
            model_used TEXT,
            status TEXT NOT NULL, -- 'remediated', 'reviewed', 'failed'
            error_message TEXT,
            waktu DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_audit_hist_hadis ON audit_history(hadis_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_audit_hist_status ON audit_history(status)")
    conn.commit()
    print("✔ Tabel audit_history berhasil diinisialisasi.")

    # 2. Backfill dari audit_worker.log untuk mendeteksi hadis-hadis yang pernah gagal
    if os.path.exists(LOG_PATH):
        print("Menganalisis audit_worker.log untuk mendeteksi riwayat kegagalan masa lalu...")
        failed_entries = {}
        with open(LOG_PATH, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                # Pola: ❌ [GAGAL Hadis #7479]: Model AI tidak mengembalikan format JSON yang valid.
                m = re.search(r'\[(.*?)\]\s*❌\s*\[GAGAL Hadis #(\d+)\]:\s*(.*)', line)
                if m:
                    ts, hid_str, err = m.group(1), m.group(2), m.group(3).strip()
                    hid = int(hid_str)
                    failed_entries[hid] = (ts, err)
        
        print(f"Ditemukan {len(failed_entries)} catatan hadis yang pernah gagal di log.")
        
        # Periksa status saat ini di tabel hadis: hanya tandai audit_failed jika belum verified_audit
        updated_count = 0
        for hid, (ts, err) in failed_entries.items():
            cur.execute("SELECT data_status FROM hadis WHERE id = ?", (hid,))
            row = cur.fetchone()
            if row and row[0] != 'verified_audit':
                cur.execute("UPDATE hadis SET data_status = 'audit_failed' WHERE id = ?", (hid,))
                # Masukkan ke audit_history jika belum ada
                cur.execute("SELECT id FROM audit_history WHERE hadis_id = ? AND status = 'failed'", (hid,))
                if not cur.fetchone():
                    cur.execute("""
                        INSERT INTO audit_history (hadis_id, status, error_message, waktu, model_used)
                        VALUES (?, 'failed', ?, ?, 'batch_worker_legacy')
                    """, (hid, err, ts))
                updated_count += 1

        conn.commit()
        print(f"✔ Berhasil memetakan {updated_count} hadis ke status 'audit_failed' untuk siap di-retry!")

    conn.close()

if __name__ == '__main__':
    init_audit_tables()
