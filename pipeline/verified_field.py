# -*- coding: utf-8 -*-
"""
pipeline/verified_field.py
Skema data Zero-Hallucination untuk Dewan Pakar Takhrij Saung Hadis.

Aturan Inti:
Setiap field memuat: {value, source_ref, verified_by}.
verified_by WAJIB bernilai salah satu dari:
  - "db"               : Berasal dari basis data lokal (saung_master.db, rawi_index, graf sanad)
  - "source_text"      : Kutipan langsung dari korpus teks sumber terindeks
  - "llm_explanation"  : Narasi/sintesis bahasa manusia yang disusun oleh model LLM

Field fakta (nomor hadis, nama kitab, bab, biografi perawi, tahun wafat, kutipan syarah,
halaman kitab) yang berlabel verified_by="llm" atau tidak memiliki source_ref valid
DITOLAK SECARA OTOMATIS oleh sistem.
"""

from typing import Any, Dict, List, Optional

VALID_VERIFIED_BY = {"db", "source_text", "llm_explanation"}
FACT_VERIFIERS = {"db", "source_text"}


def field(value: Any, source_ref: str, verified_by: str) -> Dict[str, Any]:
    """
    Membungkus nilai field menjadi pasangan terverifikasi {value, source_ref, verified_by}.
    """
    if verified_by not in VALID_VERIFIED_BY:
        raise ValueError(f"verified_by '{verified_by}' tidak valid! Pilihan: {VALID_VERIFIED_BY}")
    return {
        "value": value,
        "source_ref": str(source_ref),
        "verified_by": str(verified_by),
    }


def is_valid_fact_field(data: Any) -> bool:
    """
    Memeriksa apakah sebuah field data fakta mematuhi aturan zero-hallucination:
    1. Berupa dict dengan key 'value', 'source_ref', 'verified_by'.
    2. verified_by harus 'db' atau 'source_text', TIDAK BOLEH 'llm' atau 'llm_explanation'.
    3. source_ref tidak boleh kosong atau placeholder palsu.
    """
    if not isinstance(data, dict):
        return False
    if "value" not in data or "source_ref" not in data or "verified_by" not in data:
        return False
    v_by = data.get("verified_by")
    s_ref = str(data.get("source_ref", "")).strip()
    if v_by not in FACT_VERIFIERS:
        return False
    if not s_ref or s_ref.lower() in {"none", "null", "llm", "unknown", "?"}:
        return False
    return True
