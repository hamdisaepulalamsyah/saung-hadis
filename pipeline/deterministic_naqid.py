# -*- coding: utf-8 -*-
"""
pipeline/deterministic_naqid.py
Modul deterministik NON-LLM untuk:
  3. An-Naqid (Ilmu Rijal & Jarh-Ta'dil)

Aturan Zero-Hallucination:
Lookup perawi murni dari rawi_index / tabel rawi & rawi_bios.json.
Jika tidak ditemukan di database, status WAJIB 'belum_terverifikasi'.
DILARANG KERAS menghasilkan/mengarang biografi lewat LLM.
"""

import sqlite3
import json
import os
import re
from typing import Dict, Any, List, Optional
from pipeline.verified_field import field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
RAWI_BIOS_PATH = os.path.join(ROOT, 'data', 'rawi_bios.json')

_RAWI_BIOS_CACHE = None

def load_rawi_bios() -> Dict[str, Any]:
    global _RAWI_BIOS_CACHE
    if _RAWI_BIOS_CACHE is None:
        if os.path.exists(RAWI_BIOS_PATH):
            try:
                with open(RAWI_BIOS_PATH, 'r', encoding='utf-8') as f:
                    _RAWI_BIOS_CACHE = json.load(f)
            except Exception:
                _RAWI_BIOS_CACHE = {}
        else:
            _RAWI_BIOS_CACHE = {}
    return _RAWI_BIOS_CACHE


def extract_wafat_year(text: str) -> Optional[int]:
    """Ekstraksi tahun wafat (H) dari string tarjamah/biografi secara regex."""
    if not text:
        return None
    # Pola: "wafat 101 H", "m. 101 H", "توفي سنة 101", "توفى سنة 101", "سنة 101"
    patterns = [
        r'(?:wafat|w\.|m\.)\s*(?:tahun|thn)?\s*(\d{1,4})\s*(?:H|Hijriah)?',
        r'توف[يى]\s*(?:سنة|عام)?\s*(\d{1,4})',
        r'سنة\s*(\d{1,4})\s*هـ?'
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass
    return None


def run_deterministic_naqid(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Eksekusi An-Naqid Non-LLM:
    1. Mengambil seluruh perawi dalam sanad hadis dari tabel `sanad`.
    2. Lookup detail profil dari tabel `rawi` dan `rawi_bios.json`.
    3. Jika perawi tidak ada data, diberi status 'belum_terverifikasi' (tanpa karangan).
    4. Mengembalikan verifikasi rijal terstruktur.
    """
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        bios = load_rawi_bios()
        
        cur.execute("PRAGMA table_info(rawi)")
        rawi_cols = [c[1] for c in cur.fetchall()]
        asal_col = "r.asal" if "asal" in rawi_cols else "NULL as asal"
        
        cur.execute(f"""
            SELECT s.urutan, s.rawi_id, s.peran, r.kunci, r.nama_ar, r.nama_translit,
                   r.status_kanonik, r.status_mentah, r.bio, r.bio_sumber, r.data_status, {asal_col}
            FROM sanad s
            LEFT JOIN rawi r ON s.rawi_id = r.id
            WHERE s.hadis_id = ?
            ORDER BY s.urutan ASC
        """, (hadis_id,))
        rawi_rows = cur.fetchall()
        
        perawi_verifikasi = []
        tahun_wafat_list = []
        
        for row in rawi_rows:
            urutan, rawi_id, peran, kunci, nama_ar, nama_translit, status_kanonik, status_mentah, bio, bio_sumber, data_status, asal_val = row
            
            # Cek tambahan di rawi_bios.json jika ada
            bio_extra = {}
            if kunci and kunci in bios:
                bio_extra = bios[kunci]
            elif rawi_id and str(rawi_id) in bios:
                bio_extra = bios[str(rawi_id)]
            
            wafat = bio_extra.get('wafat') or extract_wafat_year(bio or '') or extract_wafat_year(str(bio_extra))
            if wafat:
                tahun_wafat_list.append({"urutan": urutan, "nama": nama_translit or nama_ar, "wafat": wafat})
            
            # Syarat verifikasi ketat zero-hallucination:
            # Baris llm_legacy dan tidak_diketahui TIDAK BOLEH dipakai oleh modul deterministik sebagai verified_by="db"
            is_valid_provenance = (asal_val == 'sumber_asli')
            is_verified = bool(is_valid_provenance and rawi_id and (nama_ar or nama_translit) and (status_kanonik or bio))
            
            if is_verified:
                status_akhir = status_kanonik or status_mentah or "maqbul"
                biografi_teks = bio or bio_extra.get('tarjamah') or ""
                sumber_ref = f"db:rawi:id={rawi_id}:asal={asal_val}"
            else:
                status_akhir = "belum_terverifikasi"
                biografi_teks = ""
                sumber_ref = f"db:rawi:unverified_or_legacy:id={rawi_id}:asal={asal_val or 'unknown'}"
            
            perawi_verifikasi.append({
                "urutan": urutan,
                "rawi_id": rawi_id,
                "peran": peran or "rawi",
                "nama_ar": field(nama_ar or "", sumber_ref, "db"),
                "nama_translit": field(nama_translit or "", sumber_ref, "db"),
                "status_kredibilitas": field(status_akhir, sumber_ref, "db"),
                "tahun_wafat": field(wafat, sumber_ref, "db") if wafat else field(None, "db:rawi:no_wafat_record", "db"),
                "biografi_turats": field(biografi_teks, sumber_ref, "db") if biografi_teks else field(None, "db:rawi:no_bio_record", "db"),
                "terverifikasi": is_verified
            })
            
        return {
            "worker": "rijali",
            "hadis_id": hadis_id,
            "daftar_perawi": perawi_verifikasi,
            "tahun_wafat_kronologi": tahun_wafat_list,
            "semua_terverifikasi": all(p["terverifikasi"] for p in perawi_verifikasi) if perawi_verifikasi else False,
            "total_perawi": len(perawi_verifikasi)
        }
    finally:
        if close_con:
            con.close()
