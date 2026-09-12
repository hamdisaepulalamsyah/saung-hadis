#!/usr/bin/env python3
import sys, os, sqlite3, json

sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'c:\Users\Pyxis\Documents\saung-hadis'
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

def get_batch(start_id, limit):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, matan_ar, terjemah, fawaid, data_status, sumber FROM hadis WHERE id > ? ORDER BY id ASC LIMIT ?", (start_id, limit))
    rows = [{'id': r[0], 'matan_ar': r[1], 'terjemah': r[2], 'fawaid': r[3], 'data_status': r[4], 'sumber': r[5]} for r in cur.fetchall()]
    con.close()
    print(json.dumps(rows, ensure_ascii=False))

def update_hadis(json_file):
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    model_name = data.get('model', 'Th/deepseek-v4.1-flash:free')
    sumber_tag = f"9router AI ({model_name}) - Transliterasi Baku Syariat"
    cur.execute("""
        UPDATE hadis 
        SET terjemah = ?, fawaid = COALESCE(?, fawaid), data_status = 'terjemah_ai', sumber = ?
        WHERE id = ?
    """, (data['terjemahan'], data.get('fawaid'), sumber_tag, data['id']))
    con.commit()
    con.close()
    print("OK")

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'get':
        get_batch(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == 'update':
        update_hadis(sys.argv[2])
