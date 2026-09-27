"""
Generator Chunks Jarh wa Ta'dil Lengkap untuk Web Saung Hadis
=============================================================
Mengekspor 7.334+ profil Jarh wa Ta'dil aktif dari data/harf_export.db
ke dalam 10 berkas chunk terkompresi di folder chunks/:
- chunks/jarh_0.json ... chunks/jarh_9.json (berdasarkan harf_id % 10)
- Setiap chunk menyimpan profil berdasarkan key 'harf_{id}' dan alias 'rawi_{id}'.
- Mendukung penelusuran instan dari Pohon Silsilah Sanad (Tasyjir) & Modal Perawi.
"""

import os
import sys
import json
import sqlite3
import re
import time

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_MASTER = os.path.join(ROOT, 'data', 'saung_master.db')
DB_HARF = os.path.join(ROOT, 'data', 'harf_export.db')
CHUNKS_DIR = os.path.join(ROOT, 'chunks')

def norm_ar(s):
    if not s: return ""
    s = re.sub(r'[\u064B-\u065F\u0670]', '', s)
    s = re.sub(r'[إأآ]', 'ا', s)
    s = re.sub(r'ى', 'ي', s)
    s = re.sub(r'ة', 'ه', s)
    return ' '.join(s.split()).strip()

def norm_tr(s):
    if not s: return ""
    s = s.lower()
    s = re.sub(r"['’ʿʾ`‘]", '', s)
    s = re.sub(r"\b(ibn|bin|binti|bnt|abu|abi|al|abd|b)\b", ' ', s)
    return re.sub(r"\s+", '', s).strip()

def main():
    t0 = time.time()
    print("=" * 70)
    print("MEMBANGUN CHUNKS JARH WA TA'DIL KOMPREHENSIF (7.300+ PERAWI)")
    print("=" * 70)

    conn_m = sqlite3.connect(DB_MASTER)
    conn_h = sqlite3.connect(DB_HARF)

    # 1. Kumpulkan seluruh harf_id yang dipakai di silsilah chunks (7.334 perawi)
    print("[1/6] Mengumpulkan perawi aktif dari chunks/silsilah_*.json...")
    active_harf_ids = set()
    for i in range(10):
        s_file = os.path.join(CHUNKS_DIR, f'silsilah_{i}.json')
        if os.path.exists(s_file):
            with open(s_file, 'r', encoding='utf-8') as f:
                s_data = json.load(f)
                for hid, chains in s_data.items():
                    for chain in chains:
                        for node in chain:
                            active_harf_ids.add(node[0])

    print(f"      [OK] Ditemukan {len(active_harf_ids):,} perawi aktif dari silsilah sanad")

    # 2. Tambahkan juga perawi dari harf_rawi_peta (yang statusnya tunggal)
    peta_rawi_rows = conn_m.execute("SELECT rawi_id, harf_id FROM harf_rawi_peta WHERE status='tunggal'").fetchall()
    rawi_to_harf = {}
    for rid, hid in peta_rawi_rows:
        active_harf_ids.add(hid)
        rawi_to_harf[rid] = hid

    print(f"      [OK] Total perawi Harf yang akan diekspor: {len(active_harf_ids):,}")

    target_harf_ids = list(active_harf_ids)
    batch_size = 900  # SQLite limit per query

    # 3. Muat biografi dari harf_nouns
    print("[2/6] Memuat biografi perawi dari harf_nouns...")
    nouns_by_id = {}
    for i in range(0, len(target_harf_ids), batch_size):
        batch = target_harf_ids[i:i + batch_size]
        placeholders = ','.join('?' for _ in batch)
        rows = conn_h.execute(f"""
            SELECT id, nama_ar, nama_singkat, kunyah, laqab, nasab, tabaqa, wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi, hadiths_count
            FROM harf_nouns
            WHERE id IN ({placeholders})
        """, batch).fetchall()
        for r in rows:
            nouns_by_id[r[0]] = r

    print(f"      [OK] Berhasil memuat {len(nouns_by_id):,} biografi perawi")

    # 4. Muat perkataan Jarh wa Ta'dil
    print("[3/6] Memuat perkataan Jarh wa Ta'dil...")
    says_by_rawi = {}
    for i in range(0, len(target_harf_ids), batch_size):
        batch = target_harf_ids[i:i + batch_size]
        placeholders = ','.join('?' for _ in batch)
        rows = conn_h.execute(f"""
            SELECT jt.rawi_id, s.nama_ilmuwan, jt.say, jt.say_sort
            FROM harf_jarh_tadil jt
            LEFT JOIN harf_scientists s ON jt.n_scientist_id = s.id
            WHERE jt.rawi_id IN ({placeholders})
            ORDER BY jt.rawi_id, jt.say_sort
        """, batch).fetchall()
        for r in rows:
            hid, penilai, say, sort = r
            if penilai and penilai.strip() and penilai != '?':
                says_by_rawi.setdefault(hid, []).append({
                    'p': penilai.strip(),
                    's': say.strip()
                })

    print(f"      [OK] Memuat catatan Jarh wa Ta'dil untuk {len(says_by_rawi):,} perawi")

    # 5. Muat relasi guru-murid talaqqi
    print("[4/6] Memuat relasi guru talaqqi...")
    guru_by_rawi = {}
    for i in range(0, len(target_harf_ids), batch_size):
        batch = target_harf_ids[i:i + batch_size]
        placeholders = ','.join('?' for _ in batch)
        rows = conn_h.execute(f"""
            SELECT gm.rawi_id, gm.syaikh_id, n.nama_singkat, gm.jumlah_hadis
            FROM harf_guru_murid gm
            LEFT JOIN harf_nouns n ON gm.syaikh_id = n.id
            WHERE gm.rawi_id IN ({placeholders})
            ORDER BY gm.rawi_id, gm.jumlah_hadis DESC
        """, batch).fetchall()
        for r in rows:
            hid, sid, snama, cnt = r
            if len(guru_by_rawi.get(hid, [])) < 8:
                guru_by_rawi.setdefault(hid, []).append({
                    'nama': (snama or f'Rawi #{sid}').strip(),
                    'cnt': cnt
                })

    print(f"      [OK] Memuat daftar guru untuk {len(guru_by_rawi):,} perawi")

    # 6. Bagi ke 10 ember chunk (harf_id % 10)
    print("[5/6] Menyusun 10 berkas chunk jarh_0.json ... jarh_9.json...")
    buckets = {i: {} for i in range(10)}

    for hid in target_harf_ids:
        n = nouns_by_id.get(hid)
        if not n:
            continue
        bucket_idx = hid % 10
        profile = {
            'harf_id': hid,
            'nama_ar': n[1],
            'nama_singkat': n[2],
            'kunyah': n[3],
            'laqab': n[4],
            'nasab': n[5],
            'tabaqa': n[6],
            'wafat': n[7] if n[7] else None,
            'kota_wafat': n[8],
            'kota_tinggal': n[9],
            'hajar': n[10],
            'zahabi': n[11],
            'cnt_hadis': n[12],
            'jarh': says_by_rawi.get(hid, []),
            'guru': guru_by_rawi.get(hid, [])
        }
        # Simpan dengan key 'harf_{hid}' dan integer '{hid}'
        buckets[bucket_idx][str(hid)] = profile
        buckets[bucket_idx][f'harf_{hid}'] = profile

    # Tambahkan alias rawi_{id} untuk perawi Saung Hadis
    for rid, hid in rawi_to_harf.items():
        bucket_idx = hid % 10
        if str(hid) in buckets[bucket_idx]:
            buckets[bucket_idx][f'rawi_{rid}'] = buckets[bucket_idx][str(hid)]

    for i in range(10):
        chunk_file = os.path.join(CHUNKS_DIR, f'jarh_{i}.json')
        data = buckets[i]
        with open(chunk_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        sz = os.path.getsize(chunk_file)
        print(f"      -> chunks/jarh_{i}.json: {len(data):>5d} entri ({sz / 1024:.1f} KB)")

    # 7. Bangun indeks pencarian jarh_peta.json
    print("[6/6] Memperbarui peta pencarian jarh_peta.json...")
    peta_dict = {}

    # Dari perawi Harf
    for hid in target_harf_ids:
        n = nouns_by_id.get(hid)
        if not n: continue
        bucket = hid % 10
        info = [bucket, hid]
        
        ar_singkat = n[2].strip() if n[2] else ''
        ar_lengkap = n[1].strip() if n[1] else ''
        
        if ar_singkat:
            peta_dict[ar_singkat] = info
            peta_dict[norm_ar(ar_singkat)] = info
        if ar_lengkap:
            peta_dict[ar_lengkap] = info
            peta_dict[norm_ar(ar_lengkap)] = info

    # Dari perawi Saung Hadis (transliterasi latin & kunci)
    saung_rawi_rows = conn_m.execute("""
        SELECT p.harf_id, r.kunci, r.nama_translit, r.nama_ar
        FROM harf_rawi_peta p
        JOIN rawi r ON p.rawi_id = r.id
        WHERE p.status = 'tunggal'
    """).fetchall()

    for hid, kunci, nama_tr, nama_ar in saung_rawi_rows:
        bucket = hid % 10
        info = [bucket, hid]
        if kunci:
            peta_dict[kunci.lower().strip()] = info
            peta_dict[norm_tr(kunci)] = info
        if nama_tr:
            peta_dict[nama_tr.lower().strip()] = info
            peta_dict[norm_tr(nama_tr)] = info
        if nama_ar:
            peta_dict[nama_ar.strip()] = info
            peta_dict[norm_ar(nama_ar)] = info

    peta_file = os.path.join(CHUNKS_DIR, 'jarh_peta.json')
    with open(peta_file, 'w', encoding='utf-8') as f:
        json.dump(peta_dict, f, ensure_ascii=False)

    print(f"      -> chunks/jarh_peta.json: {len(peta_dict):,} varian kata kunci ({os.path.getsize(peta_file) / 1024:.1f} KB)")

    conn_m.close()
    conn_h.close()

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f"[OK] PEMBANGUNAN CHUNKS JARH WA TA'DIL SUKSES 100% DALAM {elapsed:.2f} DETIK!")
    print("=" * 70)

if __name__ == '__main__':
    main()
