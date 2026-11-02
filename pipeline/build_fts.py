# -*- coding: utf-8 -*-
import sqlite3
import re
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

def clean_arabic(text: str) -> str:
    if not text:
        return ""
    # Hapus harakat & tatweel
    t = re.sub(r'[\u0617-\u061A\u064B-\u0652\u0640]', '', text)
    # Normalisasi alif (maddah, hamzah washl, hamzah qath'i -> alif standar)
    t = re.sub(r'[\u0622\u0623\u0625\u0671]', '\u0627', t)
    # Normalisasi ta marbuthah -> ha
    t = re.sub(r'\u0629', '\u0647', t)
    # Normalisasi ya maksurah (alif maqshurah) -> ya
    t = re.sub(r'\u0649', '\u064A', t)
    return t.strip()

def normalize_arabic(text: str) -> str:
    return clean_arabic(text)

if __name__ == '__main__':
    target_db = DB_PATH
    if len(sys.argv) > 1:
        target_db = sys.argv[1]

    print(f"Connecting to database: {target_db}")
    con = sqlite3.connect(target_db)
    cur = con.cursor()
    cur.execute('DROP TABLE IF EXISTS hadis_fts')
    cur.execute('CREATE VIRTUAL TABLE hadis_fts USING fts5(hadis_id UNINDEXED, matan_clean, tokenize="unicode61")')

    rows = cur.execute('SELECT id, matan_ar FROM hadis').fetchall()
    cleaned_data = [(r[0], clean_arabic(r[1])) for r in rows]
    cur.executemany('INSERT INTO hadis_fts(hadis_id, matan_clean) VALUES (?, ?)', cleaned_data)
    con.commit()

    # Test query
    sample_q = clean_arabic("إنما الأعمال بالنيات")
    tokens = ' AND '.join([f'"{tok}"' for tok in sample_q.split() if tok])
    matches = cur.execute('SELECT hadis_id FROM hadis_fts WHERE hadis_fts MATCH ? LIMIT 10', (tokens,)).fetchall()
    print(f"FTS5 created. Total: {len(cleaned_data)}. Sample matches for '{tokens}': {[m[0] for m in matches]}")
    con.close()
