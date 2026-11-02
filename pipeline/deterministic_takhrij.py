# -*- coding: utf-8 -*-
"""
pipeline/deterministic_takhrij.py
Modul deterministik NON-LLM untuk:
  1. Al-Mukharrij : Takhrij 9 kitab induk via FTS5 matan paralel + tabel hadis_book_index.
  2. Al-Musnid    : Ekstraksi pohon sanad, derajat transmisi, & deteksi simpul percabangan (Madar).

Semua data fakta dibungkus dengan verified_field: {value, source_ref, verified_by: "db"}.
Zero hallucination — tidak memanggil LLM sama sekali.
"""

import sqlite3
import re
import os
from typing import Dict, Any, List, Optional
from collections import defaultdict
from pipeline.verified_field import field
from pipeline.build_fts import normalize_arabic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

KITAB_CANONICAL = {
    'bukhari': 'Shahih Bukhari',
    'muslim': 'Shahih Muslim',
    'tirmidzi': 'Jami\' At-Tirmidzi',
    'abu_dawud': 'Sunan Abu Dawud',
    'nasai': 'Sunan An-Nasa\'i',
    'ibnu_majah': 'Sunan Ibnu Majah',
    'malik': 'Muwaththa\' Malik',
    'ahmad': 'Musnad Ahmad',
    'darimi': 'Sunan Ad-Darimi'
}


def get_hadis_metadata(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
    """Mengambil metadata hadis (kitab, nomor, bab, matan_ar, terjemah) dari DB."""
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        # Gunakan text_factory = bytes agar tidak crash pada halaman corrupt/invalid UTF-8 bytes
        old_tf = con.text_factory
        con.text_factory = bytes
        cur = con.cursor()
        
        # Cari kitab & nomor di hadis_book_index
        cur.execute("""
            SELECT kitab, nomor FROM hadis_book_index WHERE hadis_id = ?
        """, (hadis_id,))
        raw_books = cur.fetchall()
        books = [(b[0].decode('utf-8', errors='ignore') if isinstance(b[0], bytes) else b[0], b[1]) for b in raw_books]
        
        cur.execute("""
            SELECT matan_ar, terjemah, rawi_awal, status_lama FROM hadis WHERE id = ?
        """, (hadis_id,))
        h_row = cur.fetchone()
        con.text_factory = old_tf
        
        if not h_row:
            return None
        
        raw_matan, raw_terj, raw_rawal, raw_stat = h_row
        matan_ar = raw_matan.decode('utf-8', errors='ignore') if isinstance(raw_matan, bytes) else str(raw_matan or '')
        terjemah = raw_terj.decode('utf-8', errors='ignore') if isinstance(raw_terj, bytes) else str(raw_terj or '')
        rawi_awal = raw_rawal.decode('utf-8', errors='ignore') if isinstance(raw_rawal, bytes) else str(raw_rawal or '')
        status_lama = raw_stat.decode('utf-8', errors='ignore') if isinstance(raw_stat, bytes) else str(raw_stat or '')
        
        # Cari bab bila ada
        bab_info = []
        if books:
            for b_kitab, b_no in books:
                cur.execute("""
                    SELECT kitab_bab, bab FROM bab WHERE kitab_kode = ? AND nomor = ?
                """, (b_kitab, b_no))
                b_row = cur.fetchone()
                if b_row:
                    bab_info.append({"kitab": b_kitab, "nomor": b_no, "kitab_bab": b_row[0], "bab": b_row[1]})
        
        return {
            "hadis_id": hadis_id,
            "books": [{"kitab": b[0], "kitab_nama": KITAB_CANONICAL.get(b[0], b[0]), "nomor": b[1]} for b in books],
            "matan_ar": matan_ar,
            "terjemah": terjemah,
            "rawi_awal": rawi_awal,
            "status_lama": status_lama,
            "bab_info": bab_info
        }
    finally:
        if close_con:
            con.close()


def run_deterministic_mukharrij(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Eksekusi Al-Mukharrij Non-LLM:
    1. Mengidentifikasi nomor dan kitab hadis primer langsung dari hadis_book_index.
    2. Menemukan jalur paralel (syawahid & mutaba'at) menggunakan query FTS5 matan.
    3. Mengembalikan dictionary sesuai skema {value, source_ref, verified_by: "db"}.
    """
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        meta = get_hadis_metadata(hadis_id, con)
        if not meta:
            return {
                "error": f"Hadis ID {hadis_id} tidak ditemukan di database",
                "primer": field(None, "db:hadis_book_index:not_found", "db"),
                "syawahid": field([], "db:hadis_fts:empty", "db")
            }
        
        primer_list = []
        for b in meta["books"]:
            primer_list.append({
                "kitab_kode": b["kitab"],
                "kitab_nama": b["kitab_nama"],
                "nomor": b["nomor"]
            })
        
        primer_field = field(
            primer_list,
            source_ref=f"db:hadis_book_index:hadis_id={hadis_id}",
            verified_by="db"
        )
        
        # Ekstrak kata kunci dari matan untuk query FTS5
        matan_clean = normalize_arabic(meta["matan_ar"] or "")
        words = [w for w in re.findall(r'\b\w+\b', matan_clean) if len(w) >= 3]
        
        syawahid_list = []
        if len(words) >= 3:
            # Ambil sampai 5 kata signifikan untuk pencarian kemiripan
            sample_words = words[:5]
            fts_query = " AND ".join([f'"{w}"' for w in sample_words])
            
            cur.execute("""
                SELECT f.rowid, bi.kitab, bi.nomor, f.matan_clean
                FROM hadis_fts f
                JOIN hadis_book_index bi ON f.rowid = bi.hadis_id
                WHERE hadis_fts MATCH ? AND f.rowid != ?
                LIMIT 15
            """, (fts_query, hadis_id))
            
            seen_ids = set()
            for r_id, r_kitab, r_nomor, r_matan in cur.fetchall():
                if r_id in seen_ids:
                    continue
                seen_ids.add(r_id)
                syawahid_list.append({
                    "hadis_id": r_id,
                    "kitab": r_kitab or "unknown",
                    "kitab_nama": KITAB_CANONICAL.get(r_kitab, r_kitab or "Kitab Turats"),
                    "nomor": r_nomor or 0,
                    "rawi_awal": "",
                    "cuplikan": (r_matan[:80] + '...') if r_matan else ""
                })
        
        syawahid_field = field(
            syawahid_list,
            source_ref=f"db:hadis_fts:match={len(syawahid_list)}_records",
            verified_by="db"
        )
        
        # Bab terverifikasi
        bab_field = field(
            meta["bab_info"],
            source_ref=f"db:bab:hadis_id={hadis_id}",
            verified_by="db"
        )
        
        return {
            "worker": "mukharrij",
            "hadis_id": hadis_id,
            "primer": primer_field,
            "bab": bab_field,
            "syawahid": syawahid_field,
            "total_syawahid_ditemukan": len(syawahid_list)
        }
    finally:
        if close_con:
            con.close()


def run_deterministic_musnid(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Eksekusi Al-Musnid Non-LLM:
    1. Membaca rantai sanad hadis dari tabel `sanad` JOIN `rawi`.
    2. Menelusuri seluruh riwayat perawi dalam sanad untuk mendeteksi simpul percabangan (Madar).
    3. Menghitung out-degree / jalur periwayatan multi-cabang.
    4. Mengembalikan struktur graf sanad dan poros madar terverifikasi DB.
    """
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        
        # Ambil rantai sanad untuk hadis ini
        cur.execute("""
            SELECT s.urutan, s.rawi_id, s.peran, r.nama_ar, r.nama_translit, r.status_kanonik
            FROM sanad s
            LEFT JOIN rawi r ON s.rawi_id = r.id
            WHERE s.hadis_id = ?
            ORDER BY s.urutan ASC
        """, (hadis_id,))
        chain = cur.fetchall()
        
        sanad_nodes = []
        rawi_ids = []
        for urutan, rawi_id, peran, nama_ar, nama_translit, status_kanonik in chain:
            sanad_nodes.append({
                "urutan": urutan,
                "rawi_id": rawi_id,
                "peran": peran or "rawi",
                "nama_ar": nama_ar or "",
                "nama_translit": nama_translit or "",
                "status_kanonik": status_kanonik or "majhul"
            })
            if rawi_id:
                rawi_ids.append(rawi_id)
        
        # Algoritma Deteksi Poros Madar Lokal (Butir 8):
        # Hitung poros madar HANYA di dalam himpunan jalur paralel hadis yang sama
        # (hasil pencarian FTS5 matan terkait), BUKAN frekuensi korpus global.
        
        # 1. Dapatkan daftar hadis_id paralel lewat FTS5 matan
        old_tf = con.text_factory
        con.text_factory = bytes
        cur.execute("SELECT matan_ar FROM hadis WHERE id = ?", (hadis_id,))
        m_row = cur.fetchone()
        con.text_factory = old_tf
        
        raw_m = m_row[0] if m_row else b""
        matan_text = raw_m.decode('utf-8', errors='ignore') if isinstance(raw_m, bytes) else str(raw_m or '')
        matan_clean = normalize_arabic(matan_text or "")
        words = [w for w in re.findall(r'\b\w+\b', matan_clean) if len(w) >= 3]
        
        parallel_hadis_ids = {hadis_id}
        if len(words) >= 3:
            fts_query = " AND ".join([f'"{w}"' for w in words[:5]])
            try:
                cur.execute("""
                    SELECT rowid FROM hadis_fts
                    WHERE hadis_fts MATCH ?
                    LIMIT 30
                """, (fts_query,))
                for fts_r in cur.fetchall():
                    parallel_hadis_ids.add(fts_r[0])
            except Exception:
                pass
        
        madar_candidates = []
        if rawi_ids and parallel_hadis_ids:
            rawi_placeholders = ','.join('?' for _ in rawi_ids)
            hadis_placeholders = ','.join('?' for _ in parallel_hadis_ids)
            query_params = list(rawi_ids) + list(parallel_hadis_ids)
            
            cur.execute(f"""
                SELECT rawi_id, COUNT(DISTINCT hadis_id) as freq_lokal
                FROM sanad
                WHERE rawi_id IN ({rawi_placeholders})
                  AND hadis_id IN ({hadis_placeholders})
                GROUP BY rawi_id
                ORDER BY freq_lokal DESC
            """, query_params)
            freq_lokal_rows = dict(cur.fetchall())
            
            for node in sanad_nodes:
                r_id = node["rawi_id"]
                freq = freq_lokal_rows.get(r_id, 0)
                node["frekuensi_jalur_paralel"] = freq
                # Simpul poros lokal: muncul di lebih dari 1 jalur riwayat paralel
                if freq >= 2:
                    madar_candidates.append({
                        "rawi_id": r_id,
                        "nama_translit": node["nama_translit"],
                        "nama_ar": node["nama_ar"],
                        "peran": node["peran"],
                        "frekuensi_jalur_paralel": freq,
                        "total_jalur_paralel": len(parallel_hadis_ids)
                    })
        
        # Titik madar utama lokal: perawi yang paling banyak mengumpulkan jalur riwayat paralel ini
        poros_utama = madar_candidates[0] if madar_candidates else None
        
        return {
            "worker": "musnid",
            "hadis_id": hadis_id,
            "rantai_sanad": field(
                sanad_nodes,
                source_ref=f"db:sanad:hadis_id={hadis_id}",
                verified_by="db"
            ),
            "madar_poros": field(
                poros_utama,
                source_ref=f"db:sanad:parallel_cluster_calc(parallel_hadis={len(parallel_hadis_ids)},nodes={len(rawi_ids)})",
                verified_by="db"
            ),
            "kandidat_madar": field(
                madar_candidates,
                source_ref=f"db:sanad:parallel_freq>=2_in_{len(parallel_hadis_ids)}_parallel_chains",
                verified_by="db"
            ),
            "total_jalur_paralel_terevaluasi": len(parallel_hadis_ids),
            "panjang_sanad": len(sanad_nodes)
        }
    finally:
        if close_con:
            con.close()
