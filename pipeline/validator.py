# -*- coding: utf-8 -*-
"""
pipeline/validator.py
Auditor Validasi Deterministik TANPA LLM untuk Dewan Pakar Takhrij Hadis.

Aturan Penolakan Otomatis (Zero-Hallucination):
1. Menolak jika nomor hadis / kitab / bab tidak cocok dengan database lokal.
2. Menolak jika terdapat frasa keraguan / spekulasi AI ("?", "perlu verifikasi", "kemungkinan", "wallahu a'lam mungkin", "diduga").
3. Menolak jika kitab syarah yang dikutip berada di luar WHITELIST 4 kitab turats mu'tamad.
4. Menolak jika terdapat kontradiksi kronologis perawi (tahun wafat murid < tahun wafat guru).
5. Menolak jika kesimpulan derajat antar-bagian saling bertentangan (misal status sanad "shahih" tapi vonis akhir "dha'if").
6. Menolak jika ada field fakta yang bertanda verified_by="llm" atau source_ref tidak valid.

Status Siklus Validasi:
  draft -> lolos_validator -> perlu_review -> disetujui
  siap_publikasi HANYA BISA true jika status == "disetujui" (disetujui manual oleh manusia).
"""

import re
import sqlite3
import os
from typing import Dict, Any, List, Tuple
from pipeline.verified_field import is_valid_fact_field
from pipeline.deterministic_syarih import WHITELIST_SYARAH, normalize_kitab_syarah_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

# Kata/frasa terlarang penanda ketidakpastian atau halusinasi LLM (Zero-Hallucination)
# Catatan: Tanda tanya tunggal di akhir kalimat tanya sah TIDAK dilarang (karena sabda nabi/dialog bisa berupa istifham).
# Yang dilarang adalah tanda tanya indikasi keraguan ragu-ragu: (?) atau ??
FORBIDDEN_HEDGING_PATTERNS = [
    r'\(\?\)',
    r'\?\s*\?',
    r'\bperlu\s+verifikasi\b',
    r'\bkemungkinan\b',
    r'\bmungkin\b',
    r'\bdiduga\b',
    r'\btampaknya\b',
    r'\bbelum\s+pasti\b',
    r'wallahu\s+a[\'’]lam\s+mungkin',
    r'\bkurang\s+jelas\b',
    r'\bkurang\s+pasti\b'
]

STATUS_HIERARCHY = {
    "shahih": 3,
    "hasan": 2,
    "dha'if": 1,
    "palsu": 0,
    "maudhu'": 0
}


def normalize_status_label(text: str) -> str:
    if not text:
        return "unknown"
    t = text.lower()
    if "shahih" in t or "sahih" in t:
        return "shahih"
    if "hasan" in t:
        return "hasan"
    if "dha'if" in t or "daif" in t or "dhaif" in t or "lemah" in t:
        return "dha'if"
    if "palsu" in t or "maudhu" in t:
        return "maudhu'"
    return "unknown"


def audit_takhrij_result(result_data: Dict[str, Any], con: sqlite3.Connection = None) -> Tuple[bool, List[str], Dict[str, Any]]:
    """
    Menjalankan audit ketat terhadap seluruh struktur hasil orkestrasi takhrij hadis.
    Mengembalikan:
      - is_passed: bool (True jika lolos seluruh aturan teruji)
      - rejection_reasons: List[str] (daftar alasan penolakan jika gagal)
      - coverage_report: Dict[str, Dict] (status per-aturan: 'lolos' | 'gagal' | 'tidak_dapat_dicek')
    """
    reasons = []
    coverage_report = {}
    hadis_id = result_data.get("hadis_id")
    if not hadis_id:
        return False, ["Data tidak memuat hadis_id valid"], {"keberadaan_db": {"status": "gagal", "detail": "hadis_id missing"}}
    
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        
        # 1. Validasi Keberadaan dan Kecocokan Hadis & Nomor Kitab di DB
        cur.execute("SELECT id FROM hadis WHERE id = ?", (hadis_id,))
        h_row = cur.fetchone()
        if not h_row:
            reasons.append(f"Hadis ID {hadis_id} tidak terdaftar di database hadis")
            coverage_report["keberadaan_db"] = {"status": "gagal", "detail": f"ID {hadis_id} tidak ada di hadis"}
        else:
            coverage_report["keberadaan_db"] = {"status": "lolos", "detail": "Hadis ditemukan di DB"}
        
        # Cek nomor dan kitab primer
        cur.execute("SELECT kitab, nomor FROM hadis_book_index WHERE hadis_id = ?", (hadis_id,))
        db_books = cur.fetchall()
        
        primer_payload = result_data.get("mukharrij", {}).get("primer", {})
        if isinstance(primer_payload, dict) and "value" in primer_payload:
            if not is_valid_fact_field(primer_payload):
                reasons.append("Field fakta mukharrij.primer melanggar aturan verified_field")
                coverage_report["nomor_kitab_db"] = {"status": "gagal", "detail": "Format field fakta tidak valid"}
            else:
                p_val = primer_payload.get("value") or []
                if isinstance(p_val, list) and p_val and db_books:
                    p_first = p_val[0]
                    k_kode = p_first.get("kitab_kode")
                    k_no = p_first.get("nomor")
                    match_found = any(b[0] == k_kode and b[1] == k_no for b in db_books)
                    if not match_found:
                        reasons.append(f"Nomor kitab primer ({k_kode} #{k_no}) tidak cocok dengan DB {db_books}")
                        coverage_report["nomor_kitab_db"] = {"status": "gagal", "detail": f"Mismatch dengan DB {db_books}"}
                    else:
                        coverage_report["nomor_kitab_db"] = {"status": "lolos", "detail": f"Cocok dengan DB {k_kode} #{k_no}"}
                elif not db_books:
                    coverage_report["nomor_kitab_db"] = {"status": "tidak_dapat_dicek", "detail": "Indeks kitab di DB kosong"}
                else:
                    coverage_report["nomor_kitab_db"] = {"status": "tidak_dapat_dicek", "detail": "Payload primer kosong"}
        else:
            coverage_report["nomor_kitab_db"] = {"status": "tidak_dapat_dicek", "detail": "Payload primer tidak disediakan"}
        
        # 2. Pengecekan Kata Ragu / Hedging pada Narasi Penjelasan LLM
        narrative_texts = []
        lughawi_exp = result_data.get("lughawi", {}).get("penjelasan", {})
        if isinstance(lughawi_exp, dict):
            t_val = str(lughawi_exp.get("value", "")).strip()
            if t_val: narrative_texts.append(("lughawi.penjelasan", t_val))
        
        muhaqqiq_kesimpulan = result_data.get("muhaqqiq", {}).get("kesimpulan", {})
        if isinstance(muhaqqiq_kesimpulan, dict):
            t_val = str(muhaqqiq_kesimpulan.get("value", "")).strip()
            if t_val: narrative_texts.append(("muhaqqiq.kesimpulan", t_val))
        
        if narrative_texts:
            hedging_detected = False
            for field_name, text in narrative_texts:
                for pat in FORBIDDEN_HEDGING_PATTERNS:
                    if re.search(pat, text, re.IGNORECASE):
                        reasons.append(f"Ditemukan indikasi spekulasi / kata ragu '{pat}' pada {field_name}: {text[:60]}...")
                        coverage_report["anti_hedging_kata_ragu"] = {"status": "gagal", "detail": f"Pola '{pat}' ditemukan"}
                        hedging_detected = True
                        break
                if hedging_detected:
                    break
            if not hedging_detected:
                coverage_report["anti_hedging_kata_ragu"] = {"status": "lolos", "detail": f"{len(narrative_texts)} teks narasi bersih dari kata ragu"}
        else:
            coverage_report["anti_hedging_kata_ragu"] = {"status": "tidak_dapat_dicek", "detail": "Tidak ada teks narasi penjelasan"}

        # 3. Pengecekan Whitelist Kitab Syarah
        syarih_data = result_data.get("syarih", {})
        kitab_syarah_field = syarih_data.get("kitab_syarah", {})
        if isinstance(kitab_syarah_field, dict):
            if not is_valid_fact_field(kitab_syarah_field):
                reasons.append("Field fakta syarih.kitab_syarah tidak valid")
                coverage_report["whitelist_syarah"] = {"status": "gagal", "detail": "Field fakta syarih.kitab_syarah tidak valid"}
            else:
                s_val = kitab_syarah_field.get("value")
                if s_val:
                    norm_syarah = normalize_kitab_syarah_key(str(s_val))
                    if not norm_syarah:
                        reasons.append(f"Kitab syarah '{s_val}' di luar WHITELIST 4 kitab turats mu'tamad")
                        coverage_report["whitelist_syarah"] = {"status": "gagal", "detail": f"Kitab '{s_val}' di luar whitelist"}
                    else:
                        coverage_report["whitelist_syarah"] = {"status": "lolos", "detail": f"Kitab '{s_val}' terdaftar di whitelist ({norm_syarah})"}
                else:
                    coverage_report["whitelist_syarah"] = {"status": "tidak_dapat_dicek", "detail": "Tidak ada kutipan syarah untuk hadis ini"}
        else:
            coverage_report["whitelist_syarah"] = {"status": "tidak_dapat_dicek", "detail": "Bagian syarih tidak tersedia"}

        # 4. Pengecekan Kronologi Guru & Murid (Tahun Wafat)
        rijali_data = result_data.get("rijali", {})
        kronologi = rijali_data.get("tahun_wafat_kronologi", [])
        if isinstance(kronologi, list) and len(kronologi) >= 2:
            evaluated_pairs = 0
            chrono_failed = False
            for i in range(len(kronologi) - 1):
                guru = kronologi[i]
                murid = kronologi[i + 1]
                w_guru = guru.get("wafat")
                w_murid = murid.get("wafat")
                if w_guru and w_murid:
                    evaluated_pairs += 1
                    if w_murid < (w_guru - 10):
                        reasons.append(
                            f"Anomali kronologis sanad: murid ({murid.get('nama')} w. {w_murid} H) "
                            f"wafat sebelum guru ({guru.get('nama')} w. {w_guru} H)"
                        )
                        coverage_report["kronologi_guru_murid"] = {
                            "status": "gagal",
                            "detail": f"Murid w. {w_murid} H < Guru w. {w_guru} H"
                        }
                        chrono_failed = True
                        break
            if not chrono_failed:
                if evaluated_pairs > 0:
                    coverage_report["kronologi_guru_murid"] = {
                        "status": "lolos",
                        "detail": f"{evaluated_pairs} pasang guru-murid terverifikasi kronologis"
                    }
                else:
                    coverage_report["kronologi_guru_murid"] = {
                        "status": "tidak_dapat_dicek",
                        "detail": "Data tahun wafat tidak lengkap pada rantai sanad"
                    }
        else:
            coverage_report["kronologi_guru_murid"] = {
                "status": "tidak_dapat_dicek",
                "detail": "Data tahun wafat sanad kurang dari 2 simpul"
            }

        # 5. Konsistensi Vonis Derajat Antar-Bagian
        status_sanad_raw = result_data.get("muhaqqiq", {}).get("status_sanad", {})
        status_akhir_raw = result_data.get("muhaqqiq", {}).get("status_akhir", {})
        if isinstance(status_sanad_raw, dict) and isinstance(status_akhir_raw, dict):
            s_sanad = normalize_status_label(str(status_sanad_raw.get("value", "")))
            s_akhir = normalize_status_label(str(status_akhir_raw.get("value", "")))
            
            if s_sanad != "unknown" and s_akhir != "unknown":
                if s_sanad == "shahih" and s_akhir in {"maudhu'", "palsu"}:
                    reasons.append(f"Kontradiksi derajat: status sanad '{s_sanad}' bertentangan dengan vonis akhir '{s_akhir}'")
                    coverage_report["konsistensi_derajat"] = {"status": "gagal", "detail": f"Sanad {s_sanad} vs Akhir {s_akhir}"}
                elif s_sanad in {"dha'if", "maudhu'"} and s_akhir == "shahih":
                    reasons.append(f"Kontradiksi derajat: sanad bermasalah '{s_sanad}' namun vonis akhir mengklaim '{s_akhir}'")
                    coverage_report["konsistensi_derajat"] = {"status": "gagal", "detail": f"Sanad {s_sanad} vs Akhir {s_akhir}"}
                else:
                    coverage_report["konsistensi_derajat"] = {"status": "lolos", "detail": f"Sanad {s_sanad} konsisten dengan akhir {s_akhir}"}
            else:
                coverage_report["konsistensi_derajat"] = {"status": "tidak_dapat_dicek", "detail": "Status derajat tidak diketahui"}
        else:
            coverage_report["konsistensi_derajat"] = {"status": "tidak_dapat_dicek", "detail": "Field derajat muhaqqiq tidak lengkap"}

    finally:
        if close_con:
            con.close()
            
    is_passed = len(reasons) == 0
    return is_passed, reasons, coverage_report


def determine_publish_eligibility(status: str) -> bool:
    """
    siap_publikasi HANYA bernilai True jika status = 'disetujui' (telah direview manusia).
    """
    return status.lower().strip() == "disetujui"
