#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# pipeline/purify_corpus.py — Sanitasi & Pembersihan Artefak AI Saung Hadis
#
# Memeriksa dan membersihkan 38.932 hadis di saung_master.db:
# 1. Menghilangkan kata pembuka / basa-basi AI ("Berikut terjemahan...", "Saya akan...", "Tentu...", dll)
# 2. Mengembalikan teks yang terpotong / bocor scratchpad AI ("I need to", "Analyze the...", dll)
#    ke naskah terjemahan asli yang terverifikasi di raw_json.
# 3. Membersihkan simbol markdown '#' yang bocor di kolom terjemah.
# 4. Membersihkan thinking / prompt leakage dan dump Arab mentah di kolom fawaid.
# 5. Menghapus log kegagalan [GAGAL] di tabel faidah draft.
#
# Penggunaan:
#   python pipeline/purify_corpus.py --dry-run
#   python pipeline/purify_corpus.py --apply
# =============================================================================

import os
import sys
import json
import re
import sqlite3
import argparse

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

def sanitize_terjemah(hid, tr, raw_tr):
    """Membersihkan terjemahan hadis dari artefak AI, bot opener, dan kebocoran thinking."""
    if not tr:
        return (raw_tr or '').strip(), 'restored_empty'
        
    is_corrupted = False
    
    # 1. Deteksi kebocoran thinking / scratchpad AI
    thinking_patterns = [
        r'\b(?:I need to|Let me|Thinking Process|Translation draft|Draft:|Need translate|As an AI|The user wants|The user prompt|Analyze the|Step \d|Here is the translation)\b',
        r'\b(?:Need under|Need count|Need max|Let\'s count|word count|Hitung kata|Could be|Batas \d+ kata|Potential output|Let\'s draft|Need likely|Need be consistent)\b',
        r'\b(?:Teks matan hadis tersebut adalah|Teks tersebut adalah \*\*sanad|Anda meminta terjemahan)\b',
        r'\[(?:Indonesian translation|Text|Translation|Istilah Arab|full translation)\]',
        r'\[Indonesian fluent',
        r'\[Teks terjemahan',
        r'```(?:markdown|text)?',
        r'^Saya (?:akan buat terjemahan|perlu hati-hati)\b',
        r'##\s*(?:Penjelasan singkat|Matan Hadis|📜|Diksi Syariat|Mufrodat)'
    ]
    for pat in thinking_patterns:
        if re.search(pat, tr, re.IGNORECASE):
            is_corrupted = True
            break
            
    # Jika terjemahan diawali huruf Arab (matan tertimpa ke kolom terjemah)
    if re.match(r'^[\u0600-\u06FF]{3,}', tr.strip()):
        is_corrupted = True
        
    # Jika terjemahan sangat pendek (<40 karakter) dan teks asli lebih panjang
    if len(tr.strip()) < 40 and not (raw_tr and len(raw_tr.strip()) < 40):
        is_corrupted = True
        
    # Jika terjemahan menggantung / terpotong di akhir
    if tr.strip().endswith(('...', '…', ':', 'ia berkata,', 'ia berkata:', 'bahwa', 'dan', 'yang', 'atau', 'dengan', 'pada', 'Format:')):
        is_corrupted = True

    if is_corrupted:
        return (raw_tr or '').strip(), 'restored_from_raw_json'
        
    clean_tr = tr.strip()
    
    # 2. Ekstrak teks terjemahan jika dibungkus tag heading markdown ## Terjemahan
    if '## Terjemahan' in clean_tr:
        m = re.search(r'## Terjemahan\s*\n(.*?)(?=\n##|$)', clean_tr, re.DOTALL)
        if m and m.group(1).strip():
            clean_tr = m.group(1).strip()
    elif clean_tr.startswith('#'):
        clean_tr = re.sub(r'^#+\s*(?:Terjemahan)?\s*\n*', '', clean_tr).strip()
        
    # 3. Penanganan khusus pola "Berikut terjemahan matan hadis tersebut:"
    if 'Berikut terjemahan matan hadis tersebut:' in clean_tr:
        m_inner = re.search(r'(?:\*\*Terjemahan(?:\s+Matan)?\s*:?\s*\*\*|Terjemahan\s*:)\s*\n*(.*)', clean_tr, re.DOTALL | re.IGNORECASE)
        if m_inner and m_inner.group(1).strip():
            clean_tr = m_inner.group(1).strip()
        else:
            clean_tr = re.sub(r'^Berikut terjemahan[^\n]*:?\s*\n*', '', clean_tr).strip()
            
    # 4. Bersihkan seluruh variasi kalimat pembuka bot (basa-basi AI)
    bot_openers = [
        r'^\s*Berikut\s+(?:adalah\s+)?(?:terjemahan\s+)?(?:matan\s+)?(?:hadis\s+|hadits\s+)?(?:tersebut|ini)?\s*[:\-]?\s*\n*',
        r'^\s*Berikut\s+ini\s+[^\n:]+[:\-]?\s*\n*',
        r'^\s*Saya\s+(?:akan\s+)?(?:menerjemahkan|bantu)[^\n:]*[:\-]?\s*\n*',
        r'^\s*Tentu(?: saja)?,?\s*(?:berikut[^\n:]*)?[:\-]?\s*\n*',
        r'^\s*Baiklah,?\s*(?:berikut[^\n:]*)?[:\-]?\s*\n*',
        r'^\s*Baik,?\s*(?:berikut[^\n:]*)?[:\-]?\s*\n*',
        r'^\s*Terjemahan\s*[:\-]\s*',
        r'^\s*\*\*Terjemahan(?:\s+Matan)?\s*[:\-]?\s*\*\*\s*\n*',
        r'^\s*Sure,?[^\n]*\n*',
        r'^\s*Here\s+is[^\n]*\n*',
        r'^\s*\[Translation[^\]]*\]\s*',
        r'^\s*The\s+user\s+[^\n]*\n*'
    ]
    for bpat in bot_openers:
        clean_tr = re.sub(bpat, '', clean_tr, flags=re.IGNORECASE).strip()
        
    # 5. Rapikan format tebal/tanda petik pembungkus
    clean_tr = re.sub(r'^\*\*(.*?)\*\*$', r'\1', clean_tr, flags=re.DOTALL).strip()
    clean_tr = re.sub(r'^"(.*?)"$', r'\1', clean_tr, flags=re.DOTALL).strip()
    clean_tr = re.sub(r'^\*\*(Telah|Dari|Diriwayatkan|Rasulullah|Nabi|Abdullah|Abu)', r'\1', clean_tr).strip()
    
    # 6. Fallback jika setelah dibersihkan teks menjadi kosong atau masih huruf Arab
    if not clean_tr or re.match(r'^[\u0600-\u06FF]{3,}', clean_tr):
        return (raw_tr or '').strip(), 'restored_from_raw_json_fallback'
        
    # 7. Perbaiki kalimat yang terpotong di ujung jika dataset asli utuh
    if clean_tr.endswith(('...', '…', ':', 'ia berkata,', 'ia berkata:', 'bahwa', 'dan', 'yang', 'atau', 'dengan', 'pada')):
        if raw_tr and len(raw_tr.strip()) > len(clean_tr):
            return (raw_tr or '').strip(), 'restored_truncated_from_raw_json'

    # 8. Perbaiki frasa kebocoran bahasa Inggris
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
        clean_tr = re.sub(pat, rep, clean_tr, flags=re.IGNORECASE)

    if clean_tr != tr:
        return clean_tr, 'cleaned'
    return tr, 'unchanged'


def sanitize_fawaid(hid, fw, raw_fw):
    """Membersihkan fawaid hadis dari artefak AI, thinking leakage, dan tag worker mentah."""
    if not fw:
        return (raw_fw or ''), 'unchanged'
        
    fw_str = str(fw).strip()
    
    # 1. Deteksi kebocoran thinking di fawaid
    thinking_patterns = [
        r'\b(?:We need answer|I need to|Let me|Thinking Process|As an AI|The user wants|The user prompt|Analyze the hadith)\b',
        r'\[(?:Indonesian translation|Text|Translation)\]',
        r'```(?:markdown|text)?'
    ]
    for pat in thinking_patterns:
        if re.search(pat, fw_str, re.IGNORECASE):
            raw_val = json.dumps(raw_fw, ensure_ascii=False) if isinstance(raw_fw, list) else str(raw_fw)
            return raw_val, 'restored_fawaid_thinking'
            
    # 2. Deteksi dump Arab mentah tanpa terjemahan
    if fw_str.startswith('# استخراج') or fw_str.startswith('## استخراج') or fw_str.startswith('# تخريج الحديث'):
        raw_val = json.dumps(raw_fw, ensure_ascii=False) if isinstance(raw_fw, list) else str(raw_fw)
        return raw_val, 'restored_fawaid_arabic_dump'
        
    clean_fw = fw_str
    
    # 3. Hilangkan tag pekerja mentah seperti "### SYARIH\n"
    if clean_fw.startswith('### SYARIH') or clean_fw.startswith('### Asy-Syarih') or clean_fw.startswith('### Asy-Syāriḥ'):
        clean_fw = re.sub(r'^###\s*(?:SYARIH|Asy-Syarih|Asy-Syāriḥ)[^\n]*\n*', '', clean_fw).strip()
        
    # 4. Hilangkan kata pembuka bot di fawaid
    bot_openers_fw = [
        r'^\s*Berikut\s+(?:adalah\s+)?(?:fawa[\'’]?id|faedah|intisari|pelajaran)[^\n:]*[:\-]?\s*\n*',
        r'^\s*Berikut\s+ini\s+[^\n:]+[:\-]?\s*\n*',
        r'^\s*Saya\s+(?:akan\s+)?(?:ekstrak|paparkan|uraikan)[^\n:]*[:\-]?\s*\n*',
        r'^\s*Tentu(?: saja)?,?\s*(?:berikut[^\n:]*)?[:\-]?\s*\n*',
    ]
    for bpat in bot_openers_fw:
        clean_fw = re.sub(bpat, '', clean_fw, flags=re.IGNORECASE).strip()
        
    if clean_fw != fw_str:
        return clean_fw, 'cleaned_fawaid'
        
    return fw_str, 'unchanged'


def run_purifier(apply=False):
    if not os.path.exists(DB_PATH):
        print(f"[Error] Database tidak ditemukan di {DB_PATH}")
        return

    print("=" * 65)
    print(f"🛡️  SAUNG HADIS — CORPUS PURIFIER & QUALITY ASSURANCE SUITE")
    print(f"   Database: {DB_PATH}")
    print(f"   Mode    : {'APPLY (Simpan ke DB)' if apply else 'DRY-RUN (Simulasi saja)'}")
    print("=" * 65)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    cur.execute("SELECT id, terjemah, fawaid, raw_json FROM hadis ORDER BY id ASC;")
    rows = cur.fetchall()

    tr_stats = {'unchanged': 0, 'cleaned': 0, 'restored_from_raw_json': 0, 'restored_truncated_from_raw_json': 0, 'restored_from_raw_json_fallback': 0}
    fw_stats = {'unchanged': 0, 'cleaned_fawaid': 0, 'restored_fawaid_thinking': 0, 'restored_fawaid_arabic_dump': 0}

    updates_hadis = []

    for hid, tr, fw, rj_str in rows:
        # Helper on-demand json parse
        _parsed_rj = None
        def get_raw():
            nonlocal _parsed_rj
            if _parsed_rj is None:
                try:
                    _parsed_rj = json.loads(rj_str) if rj_str else {}
                except Exception:
                    _parsed_rj = {}
            return _parsed_rj

        # Cek cepat apakah tr butuh raw_json
        raw_tr = None
        needs_raw_tr = (not tr or len(tr.strip()) < 40 or re.match(r'^[\u0600-\u06FF]{3,}', tr.strip()) or
                        any(k in tr for k in ['I need to', 'Let me', 'Thinking Process', 'Translation draft', 'Need translate', '[Indonesian', '[Text]', '```', 'Berikut terjemahan']) or
                        tr.strip().endswith(('...', '…', ':', 'ia berkata,', 'ia berkata:', 'bahwa', 'dan', 'yang', 'atau', 'dengan', 'pada')))
        if needs_raw_tr:
            raw_tr = get_raw().get('terjemah') or get_raw().get('terjemahan') or ''

        new_tr, st_tr = sanitize_terjemah(hid, tr, raw_tr)
        if st_tr.startswith('restored') and not new_tr:
            new_tr = (get_raw().get('terjemah') or get_raw().get('terjemahan') or '').strip()

        # Cek cepat apakah fw butuh raw_json
        raw_fw = None
        if fw and (any(k in fw for k in ['We need answer', 'I need to', 'Thinking Process', '# استخراج', '## استخراج', '# تخريج'])):
            raw_fw = get_raw().get('fawaid')

        new_fw, st_fw = sanitize_fawaid(hid, fw, raw_fw)

        tr_stats[st_tr] = tr_stats.get(st_tr, 0) + 1
        fw_stats[st_fw] = fw_stats.get(st_fw, 0) + 1

        if (new_tr != tr) or (new_fw != fw):
            updates_hadis.append((new_tr, new_fw, hid))

    print(f"\n📊 HASIL AUDIT & PEMERIKSAAN KUALITAS ({len(rows)} Hadis):")
    print("1. Terjemahan:")
    print(f"   - Tidak berubah (sudah bersih)     : {tr_stats['unchanged']} hadis")
    print(f"   - Basa-basi AI & Markdown '#' bersih : {tr_stats['cleaned']} hadis")
    print(f"   - Pulih dari kebocoran thinking    : {tr_stats['restored_from_raw_json']} hadis")
    print(f"   - Pulih dari kalimat terpotong     : {tr_stats['restored_truncated_from_raw_json']} hadis")

    print("\n2. Fawā'id:")
    print(f"   - Tidak berubah / valid            : {fw_stats['unchanged']} hadis")
    print(f"   - Basa-basi / Tag worker bersih    : {fw_stats.get('cleaned_fawaid', 0)} hadis")
    print(f"   - Pulih dari kebocoran thinking    : {fw_stats['restored_fawaid_thinking']} hadis")
    print(f"   - Pulih dari dump Arab mentah      : {fw_stats['restored_fawaid_arabic_dump']} hadis")

    # Audit tabel faidah (draft)
    cur.execute("SELECT count(*) FROM faidah WHERE teks_faidah LIKE '%[GAGAL]%' OR teks_faidah LIKE '%9router mengembalikan respons kosong%' OR teks_faidah LIKE '%We need answer%';")
    failed_faidah_count = cur.fetchone()[0]
    print(f"\n3. Tabel Faidah Draft:")
    print(f"   - Baris draft gagal/error yang ditemukan: {failed_faidah_count} baris")

    if apply:
        print(f"\n💾 MENGEKSEKUSI PERUBAHAN KE DATABASE MASTER...")
        if updates_hadis:
            cur.executemany("UPDATE hadis SET terjemah = ?, fawaid = ? WHERE id = ?", updates_hadis)
            print(f"   ✅ Berhasil memperbarui {len(updates_hadis)} baris pada tabel hadis.")

        if failed_faidah_count > 0:
            cur.execute("DELETE FROM faidah WHERE teks_faidah LIKE '%[GAGAL]%' OR teks_faidah LIKE '%9router mengembalikan respons kosong%' OR teks_faidah LIKE '%We need answer%';")
            print(f"   ✅ Berhasil membersihkan {failed_faidah_count} baris rusak pada tabel faidah.")

        # Catat log
        log_detail = json.dumps({
            'hadis_updated': len(updates_hadis),
            'tr_stats': tr_stats,
            'fw_stats': fw_stats,
            'failed_faidah_deleted': failed_faidah_count
        }, ensure_ascii=False)
        cur.execute("INSERT INTO log (aksi, detail) VALUES ('corpus_purify_ai_artifacts', ?)", (log_detail,))
        con.commit()
        print("   🎉 SELURUH DATA BERHASIL DISANITASI & TERSIMPAN AMAN!")
    else:
        print("\nℹ️  Mode DRY-RUN selesai tanpa mengubah database.")
        print("    Jalankan dengan flag '--apply' untuk menerapkan perubahan secara permanen.")

    con.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Sanitasi & Pembersihan Artefak AI Saung Hadis')
    parser.add_argument('--apply', action='store_true', help='Terapkan perubahan ke database')
    args = parser.parse_args()
    run_purifier(apply=args.apply)
