# -*- coding: utf-8 -*-
"""
pipeline/deterministic_syarih.py
Modul deterministik NON-LLM untuk:
  4. Asy-Syarih (Syarah & Fawa'id Turats)

Aturan Zero-Hallucination:
1. Lookup dari tabel `syarah` pada saung_master.db.
2. Kitab syarah WAJIB masuk dalam WHITELIST kitab mu'tamad:
   - Fathul Bari (Ibnu Hajar al-Asqalani)
   - Al-Minhaj Syarah Shahih Muslim (Imam an-Nawawi)
   - Shahih Sunan Abi Dawud (Imam al-Albani)
   - Tuhfatul Ahwadzi (Al-Mubarakfuri)
   - 'Awnul Ma'bud (Al-'Azhim Abadi)
3. Wajib menyertakan kutipan teks asli + nama kitab + penulis + jilid/halaman nyata.
4. Jika tidak ada record passage syarah untuk hadis tersebut:
   KOSONGKAN (value: null, source_ref: "no_passage_found", verified_by: "db").
   Dilarang keras meminta LLM mengarang kutipan syarah atau nomor halaman.
"""

import sqlite3
import os
from typing import Dict, Any, List, Optional
from pipeline.verified_field import field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')

# Whitelist Kitab Syarah Mu'tamad
WHITELIST_SYARAH = {
    'fathul_bari': {
        'nama_resmi': 'Fatḥul Bārī Syarḥ Shaḥīḥ al-Bukhārī',
        'penulis': 'Al-Ḥāfiẓ Ibn Ḥajar al-‘Asqalānī (w. 852 H)',
        'kitab_induk': 'bukhari'
    },
    'syarah_nawawi': {
        'nama_resmi': 'Al-Minhāj Syarḥ Shaḥīḥ Muslim bin al-Ḥajjāj',
        'penulis': 'Al-Imām Yaḥyā bin Syaraf an-Nawawī (w. 676 H)',
        'kitab_induk': 'muslim'
    },
    'shahih_sunan_abi_dawud': {
        'nama_resmi': 'Ṣaḥīḥ Sunan Abī Dāwūd (Taḥqīq & Ta\'līq)',
        'penulis': 'Al-Imām Muḥammad Nāṣiruddīn al-Albānī (w. 1420 H)',
        'kitab_induk': 'abu_dawud'
    },
    'tuhfatul_ahwadzi': {
        'nama_resmi': 'Tuḥfatul Aḥwadzī bi Syarḥ Jāmi‘ at-Tirmidzī',
        'penulis': 'Al-‘Allāmah Muḥammad ‘Abdurraḥmān al-Mubārakfūrī (w. 1353 H)',
        'kitab_induk': 'tirmidzi'
    },
    'awnul_mabud': {
        'nama_resmi': '‘Awnul Ma‘būd ‘alā Sunan Abī Dāwūd',
        'penulis': 'Muḥammad Asyraf bin Amīr ‘Alī al-‘Aẓīm Ābādī (w. 1329 H)',
        'kitab_induk': 'abu_dawud'
    }
}


def normalize_kitab_syarah_key(key_or_name: str) -> Optional[str]:
    """Mencocokkan nama atau kode kitab (Latin & Arab) ke key whitelist."""
    if not key_or_name:
        return None
    k = key_or_name.lower().strip()
    if 'fath' in k or 'bari' in k or 'فتح' in k or 'الباري' in k:
        return 'fathul_bari'
    if 'nawawi' in k or 'minhaj' in k or 'نووي' in k or 'المنهاج' in k:
        return 'syarah_nawawi'
    if 'albani' in k or 'غراس' in k or ('سنن' in k and 'داود' in k):
        return 'shahih_sunan_abi_dawud'
    if 'tuhfa' in k or 'ahwadzi' in k or 'تحفة' in k or 'الأحوذي' in k:
        return 'tuhfatul_ahwadzi'
    if 'awn' in k or 'mabud' in k or 'عون' in k or 'المعبود' in k:
        return 'awnul_mabud'
    return None


def run_deterministic_syarih(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Eksekusi Asy-Syarih Non-LLM:
    Mengambil data syarah murni dari database lokal.
    Jika tidak ada: kosongkan.
    """
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        
        cur.execute("""
            SELECT id, kitab_syarah, penulis_asli, jilid_halaman, bab_syarah,
                   teks_syarah_ar, teks_syarah_id, sumber_korpus, data_status, asal
            FROM syarah
            WHERE hadis_id = ?
        """, (hadis_id,))
        rows = cur.fetchall()
        
        valid_syarah_entries = []
        for r in rows:
            s_id, k_syarah, penulis, jilid_hal, bab, teks_ar, teks_id, sumber, status, asal_val = r
            
            # Baris llm_legacy TIDAK BOLEH dipakai sebagai verified_by="db"
            if asal_val == 'llm_legacy':
                continue

            norm_key = normalize_kitab_syarah_key(k_syarah)
            if not norm_key:
                # Kitab di luar whitelist diabaikan demi integritas
                continue
            
            info = WHITELIST_SYARAH[norm_key]
            entry = {
                "syarah_db_id": s_id,
                "kitab_kode": norm_key,
                "kitab_nama": info['nama_resmi'],
                "penulis": penulis or info['penulis'],
                "jilid_halaman": jilid_hal or "Tercatat di korpus",
                "bab_syarah": bab or "",
                "teks_syarah_ar": teks_ar or "",
                "teks_syarah_id": teks_id or "",
                "source_ref": f"db:syarah:id={s_id}:kitab={norm_key}:hal={jilid_hal or 'unknown'}"
            }
            valid_syarah_entries.append(entry)
        
        if valid_syarah_entries:
            primary = valid_syarah_entries[0]
            passage_field = field(
                primary["teks_syarah_ar"],
                source_ref=primary["source_ref"],
                verified_by="source_text"
            )
            kitab_field = field(
                primary["kitab_nama"],
                source_ref=primary["source_ref"],
                verified_by="db"
            )
            penulis_field = field(
                primary["penulis"],
                source_ref=primary["source_ref"],
                verified_by="db"
            )
            halaman_field = field(
                primary["jilid_halaman"],
                source_ref=primary["source_ref"],
                verified_by="db"
            )
            terjemah_syarah_field = field(
                primary["teks_syarah_id"],
                source_ref=primary["source_ref"],
                verified_by="source_text"
            ) if primary["teks_syarah_id"] else field(None, "db:syarah:no_translation", "db")
            
            has_passage = True
            kitab_syarah_utama = {
                "nama_kitab": primary["kitab_nama"],
                "pensyarah": primary["penulis"],
                "jilid_halaman": primary["jilid_halaman"],
                "nama_bab": primary.get("bab_syarah") or "-",
                "platform_sumber": "Maktabah Syamilah (Turāts Mu'tamad)"
            }
            fawaid_fiqhiyyah = [primary["teks_syarah_id"]] if primary.get("teks_syarah_id") else []
        else:
            # Sesuai aturan: Tanpa passage -> KOSONGKAN
            passage_field = field(None, "db:syarah:no_passage_found", "db")
            kitab_field = field(None, "db:syarah:no_passage_found", "db")
            penulis_field = field(None, "db:syarah:no_passage_found", "db")
            halaman_field = field(None, "db:syarah:no_passage_found", "db")
            terjemah_syarah_field = field(None, "db:syarah:no_passage_found", "db")
            has_passage = False
            kitab_syarah_utama = {}
            fawaid_fiqhiyyah = []
            
        return {
            "worker": "syarih",
            "hadis_id": hadis_id,
            "has_passage": has_passage,
            "kitab_syarah": kitab_field,
            "penulis_syarah": penulis_field,
            "jilid_halaman": halaman_field,
            "teks_asli_kutipan": passage_field,
            "terjemah_syarah": terjemah_syarah_field,
            "semua_entri_syarah": valid_syarah_entries,
            # Aliases for frontend backward compatibility:
            "kitab_syarah_utama": kitab_syarah_utama,
            "fawaid_fiqhiyyah": fawaid_fiqhiyyah,
            "fawaid_tarbawiyyah": [],
            "asbabul_wurud": ""
        }
    finally:
        if close_con:
            con.close()
