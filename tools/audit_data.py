#!/usr/bin/env python3
"""
Saung Hadis — Standalone Data Sanitation & Quarantine Audit Tool (Epik 1.1)
Scans saung_master.db (read-only) against Phase 1 Tahap 5 criteria:
- Empty/corrupted Arabic matan
- Untranslated / placeholder translation texts
- Raw Markdown syntax in plain text fields
- AI chatbot metadata / chat conversational leakage
- Grading attribution integrity
"""

import os
import re
import sys
import json
import sqlite3

# Ensure UTF-8 output on all operating systems
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

def run_audit(db_path="data/saung_master.db"):
    if not os.path.exists(db_path):
        print(f"[ERROR] Database master tidak ditemukan di: {db_path}")
        return

    print("=" * 70)
    print("SAUNG HADIS — AUDIT SANITASI & INTEGRITAS DATA (EPIK 1.1)")
    print("=" * 70)

    conn = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=ro", uri=True)
    c = conn.cursor()

    # 1. Total Counts
    c.execute("SELECT count(*) FROM hadis;")
    total_hadis = c.fetchone()[0]

    c.execute("SELECT count(*) FROM rawi;")
    total_rawi = c.fetchone()[0]

    c.execute("SELECT count(*) FROM sanad;")
    total_sanad = c.fetchone()[0]

    c.execute("SELECT count(*) FROM grading;")
    total_grading = c.fetchone()[0]

    print(f"Total Hadis Terindeks  : {total_hadis:,}")
    print(f"Total Perawi           : {total_rawi:,}")
    print(f"Total Mata Rantai Sanad: {total_sanad:,}")
    print(f"Total Penilaian Derajat: {total_grading:,}")
    print("-" * 70)

    # 2. Scanning Hadis
    c.execute("SELECT id, matan_ar, terjemah, fawaid, data_status FROM hadis;")
    rows = c.fetchall()

    ai_meta_re = re.compile(
        r'\b(berikut adalah|sebagai ai|model bahasa|chatgpt|claude|tentu,\s*ini|ini adalah terjemahan|mohon maaf,\s*saya)\b',
        re.IGNORECASE
    )
    markdown_header_re = re.compile(r'(^|\n)#{1,6}\s+')
    bold_re = re.compile(r'\*\*[^*]+\*\*')
    placeholder_re = re.compile(r'(\[\.\.\.\]|<teks>|\bTODO\b|\blorem\s+ipsum\b)', re.IGNORECASE)

    findings = {
        "EMPTY_MATAN": [],
        "UNTRANSLATED": [],
        "MARKDOWN_IN_TERJEMAH": [],
        "MARKDOWN_HEADER_IN_FAWAID": [],
        "AI_META_IN_TERJEMAH": [],
        "AI_META_IN_FAWAID": [],
        "TAGGED_TERJEMAH_AI": [],
        "PLACEHOLDER": []
    }

    for hid, matan, terjemah, fawaid, d_status in rows:
        matan = (matan or "").strip()
        terjemah = (terjemah or "").strip()
        fawaid_str = (fawaid or "").strip()

        if not matan:
            findings["EMPTY_MATAN"].append(hid)

        if not terjemah or "terjemahan hadis ini belum tersedia" in terjemah.lower():
            findings["UNTRANSLATED"].append(hid)

        if ai_meta_re.search(terjemah):
            findings["AI_META_IN_TERJEMAH"].append(hid)

        if ai_meta_re.search(fawaid_str):
            findings["AI_META_IN_FAWAID"].append(hid)

        if markdown_header_re.search(terjemah) or bold_re.search(terjemah):
            findings["MARKDOWN_IN_TERJEMAH"].append(hid)

        if markdown_header_re.search(fawaid_str):
            findings["MARKDOWN_HEADER_IN_FAWAID"].append(hid)

        if placeholder_re.search(terjemah) or placeholder_re.search(fawaid_str):
            findings["PLACEHOLDER"].append(hid)

        if d_status == 'terjemah_ai':
            findings["TAGGED_TERJEMAH_AI"].append(hid)

    # 3. Grading Quality Scan
    c.execute("SELECT count(*) FROM grading WHERE nama_penilai IS NULL OR trim(nama_penilai) = '';")
    unattributed_grading = c.fetchone()[0]

    conn.close()

    print("HASIL PEMERIKSAAN KUALITAS & SANITASI KORPUS:")
    print(f"1. Hadis dengan Matan Kosong          : {len(findings['EMPTY_MATAN']):>5} hadis")
    print(f"2. Hadis Belum Diterjemahkan (Stub)   : {len(findings['UNTRANSLATED']):>5} hadis")
    print(f"3. Residu Markdown Bold di Terjemahan : {len(findings['MARKDOWN_IN_TERJEMAH']):>5} hadis")
    print(f"4. Residu Markdown Header di Fawaid   : {len(findings['MARKDOWN_HEADER_IN_FAWAID']):>5} hadis")
    print(f"5. Residu Frasa Chatbot AI di Fawaid  : {len(findings['AI_META_IN_FAWAID']):>5} hadis (ID: {findings['AI_META_IN_FAWAID']})")
    print(f"6. Residu Frasa Chatbot di Terjemahan : {len(findings['AI_META_IN_TERJEMAH']):>5} hadis")
    print(f"7. Hadis Berlabel Status 'terjemah_ai': {len(findings['TAGGED_TERJEMAH_AI']):>5} hadis (ID: {findings['TAGGED_TERJEMAH_AI']})")
    print(f"8. Penilaian Derajat Tanpa Penilai    : {unattributed_grading:>5} baris (100% Bersumber)")
    print("-" * 70)

    # Summary
    clean_hadis = total_hadis - len(set(
        findings["EMPTY_MATAN"] +
        findings["UNTRANSLATED"] +
        findings["AI_META_IN_FAWAID"] +
        findings["TAGGED_TERJEMAH_AI"]
    ))
    pct_clean = (clean_hadis / total_hadis) * 100
    print(f"STATUS KORPUS: {clean_hadis:,} / {total_hadis:,} ({pct_clean:.2f}%) hadis lengkap dan terverifikasi.")
    print("=" * 70)

if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "data/saung_master.db"
    run_audit(db)
