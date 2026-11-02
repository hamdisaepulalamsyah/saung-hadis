# -*- coding: utf-8 -*-
import sqlite3
import re

def clean_arabic(text: str) -> str:
    if not text:
        return ""
    # Hapus harakat
    t = re.sub(r'[\u0617-\u061A\u064B-\u0652]', '', text)
    # Normalisasi alif
    t = re.sub(r'[إأآٱ]', 'ا', t)
    # Normalisasi ta marbuthah
    t = re.sub(r'ة', 'ه', t)
    # Normalisasi ya maksurah
    t = re.sub(r'ى', 'ي', t)
    return t.strip()

def normalize_arabic(text: str) -> str:
    return clean_arabic(text)

if __name__ == '__main__':
    con = sqlite3.connect('data/saung_master.db')
    cur = con.cursor()
    cur.execute('DROP TABLE IF EXISTS hadis_fts')
    cur.execute('CREATE VIRTUAL TABLE hadis_fts USING fts5(hadis_id UNINDEXED, matan_clean, tokenize="unicode61")')

    rows = cur.execute('SELECT id, matan_ar FROM hadis').fetchall()
    cleaned_data = [(r[0], clean_arabic(r[1])) for r in rows]
    cur.executemany('INSERT INTO hadis_fts(hadis_id, matan_clean) VALUES (?, ?)', cleaned_data)
    con.commit()

    # Test query
    q = clean_arabic('الأعمال بالنيات')
    tokens = ' AND '.join([f'"{tok}"' for tok in q.split() if tok])
    matches = cur.execute(f'SELECT hadis_id FROM hadis_fts WHERE hadis_fts MATCH ? LIMIT 10', (tokens,)).fetchall()
    print(f"FTS5 created. Total: {len(cleaned_data)}. Matches for '{tokens}': {[m[0] for m in matches]}")
    con.close()
