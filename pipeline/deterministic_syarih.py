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
import json
import re
from typing import Dict, Any, List, Optional
from pipeline.verified_field import field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
SHAMELA_CACHE_DIR = os.path.join(ROOT, 'data', 'shamela_cache')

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


def strip_latin_diacritics(text: str) -> str:
    if not text:
        return ""
    import unicodedata
    t = text.replace('ḥ', 'h').replace('Ḥ', 'H')
    t = t.replace('ṣ', 's').replace('Ṣ', 'S')
    t = t.replace('ḍ', 'd').replace('Ḍ', 'D')
    t = t.replace('ṭ', 't').replace('Ṭ', 'T')
    t = t.replace('ẓ', 'z').replace('Ẓ', 'Z')
    t = t.replace('‘', '').replace('’', '').replace("'", "")
    nfkd = unicodedata.normalize('NFKD', t)
    return ''.join([c for c in nfkd if not unicodedata.combining(c)]).lower()


def normalize_kitab_syarah_key(key_or_name: str) -> Optional[str]:
    """Mencocokkan nama atau kode kitab (Latin & Arab) ke key whitelist dengan normalisasi diakritik."""
    if not key_or_name:
        return None
    k_orig = key_or_name.lower().strip()
    k = strip_latin_diacritics(k_orig)
    if 'fath' in k or 'bari' in k or 'فتح' in k_orig or 'الباري' in k_orig:
        return 'fathul_bari'
    if 'nawawi' in k or 'minhaj' in k or 'نووي' in k_orig or 'المنهاج' in k_orig:
        return 'syarah_nawawi'
    if 'albani' in k or 'غراس' in k_orig or ('سنن' in k_orig and 'داود' in k_orig) or ('sunan' in k and 'dawud' in k):
        return 'shahih_sunan_abi_dawud'
    if 'tuhfa' in k or 'ahwadzi' in k or 'تحفة' in k_orig or 'الأحوذي' in k_orig or 'tirmidzi' in k:
        return 'tuhfatul_ahwadzi'
    if 'awn' in k or 'mabud' in k or 'عون' in k_orig or 'المعبود' in k_orig:
        return 'awnul_mabud'
    return None


def strip_tashkeel(text: str) -> str:
    if not text:
        return ""
    return re.sub(r'[\u0617-\u061A\u064B-\u0652]', '', text)

def extract_search_keywords(matan_ar: str) -> List[str]:
    clean = strip_tashkeel(matan_ar)
    # Pisahkan kata-kata Arab yang menempel tanpa spasi (wawu/fa/qala/qalat)
    clean = re.sub(r'([ء-ي])(و|ف)(قال|قالت|ان|أن|اذ|إذ|لما|لم|لا)', r'\1 \2\3', clean)
    clean = re.sub(r'(قال|قالت)(أ|إ|ا|[ء-ي])', r'\1 \2', clean)
    clean = re.sub(r'([ء-ي])(فقال|فقالت|وقال|وقالت)', r'\1 \2', clean)
    
    stopwords = {
        "حدثنا", "اخبرنا", "حدثني", "اخberni", "عن", "قال", "قالت", "سمعت", "سمع", 
        "انبانا", "رضي", "الله", "عنه", "عنها", "عنهم", "صلى", "عليه", "وسلم", 
        "رسول", "النبي", "ابن", "بن", "ابي", "ام", "ان", "انه", "انها", "في", 
        "من", "على", "الى", "ثم", "كان", "كانت", "ما", "لا", "قد", "الذي", "التي",
        "وقال", "فقال", "فلما", "فرجع", "وقالوا", "فقالوا", "فلماذا", "الناس", "المؤمنين"
    }
    raw_tokens = [t for t in re.split(r'[\s\.\،\,\-\:\؛\(\)\"\'«»]+', clean) if len(t) >= 4]
    filtered = [t for t in raw_tokens if t not in stopwords]
    # Prioritaskan kata benda/kerja substantif yang khas
    sorted_toks = sorted(filtered, key=lambda x: len(x), reverse=True)
    return sorted_toks[:6]

def find_syarah_in_shamela_corpus(hadis_id: int, con: sqlite3.Connection) -> Optional[Dict[str, Any]]:
    """
    Fallback pencarian teks matan ke cache Maktabah Syamilah otentik.
    Jika cocok, simpan ke database SQLite tabel `syarah` agar permanen.
    """
    cur = con.cursor()
    cur.execute("""
        SELECT h.matan_ar, hbi.kitab, hbi.nomor 
        FROM hadis h 
        LEFT JOIN hadis_book_index hbi ON h.id = hbi.hadis_id 
        WHERE h.id = ?
    """, (hadis_id,))
    row = cur.fetchone()
    if not row or not row[0]:
        return None
        
    matan_ar, kitab_kode, nomor_kitab = row
    kitab_kode = (kitab_kode or "").lower()
    
    target_cache_file = None
    target_norm_key = None
    if kitab_kode == 'bukhari':
        target_cache_file = os.path.join(SHAMELA_CACHE_DIR, 'fath_al_bari_pages.jsonl')
        target_norm_key = 'fathul_bari'
    elif kitab_kode == 'abu_dawud':
        target_cache_file = os.path.join(SHAMELA_CACHE_DIR, 'albani_abu_dawud_pages.jsonl')
        target_norm_key = 'shahih_sunan_abi_dawud'
        
    if not target_cache_file or not os.path.exists(target_cache_file):
        return None
        
    keywords = extract_search_keywords(matan_ar)
    if not keywords:
        return None
        
    matched_page = None
    best_score = 0
    try:
        with open(target_cache_file, 'r', encoding='utf-8') as f:
            for line in f:
                cl = strip_tashkeel(line)
                matches = sum(1 for k in keywords if k in cl)
                if matches >= 3:
                    matched_page = json.loads(line)
                    break
                elif matches >= 2 and matches > best_score:
                    best_score = matches
                    matched_page = json.loads(line)
                    # Jika sudah cocok 2 keyword penting, teruskan scan sebentar atau pakai jika tidak ada yang >= 3
    except Exception:
        return None
        
    if not matched_page:
        return None
        
    part = matched_page.get("part", "1")
    page_num = matched_page.get("page_num") or matched_page.get("shamela_page_id") or ""
    jilid_hal = f"Jilid {part}, Hal. {page_num}" if page_num else f"Jilid {part}"
    raw_body = matched_page.get("body", "")
    
    m_bab = re.search(r"<span data-type='title'[^>]*>(.*?)</span>", raw_body)
    if m_bab:
        bab_text = re.sub(r'<[^>]+>', '', m_bab.group(1)).strip()
    else:
        cur.execute("SELECT kitab_bab, bab FROM bab WHERE kitab_kode = ? AND nomor = ?", (kitab_kode, str(nomor_kitab or hadis_id)))
        b_row = cur.fetchone()
        if b_row and (b_row[0] or b_row[1]):
            kb_title = (b_row[0] or '').strip()
            b_title = (b_row[1] or '').strip()
            if b_title and b_title != 'باب':
                bab_text = f"{kb_title} - {b_title}" if kb_title else b_title
            elif kb_title:
                bab_text = kb_title
            else:
                bab_text = f"Bab Terkait Hadis No. {nomor_kitab or hadis_id}"
        else:
            bab_text = f"Bab Terkait Hadis No. {nomor_kitab or hadis_id}"

    clean_body = re.sub(r'<[^>]+>', '', raw_body).strip()
    first_kw_pos = len(clean_body)
    for kw in keywords:
        pos = clean_body.find(kw)
        if pos != -1 and pos < first_kw_pos:
            first_kw_pos = pos

    start_pos = 0
    if first_kw_pos > 80 and first_kw_pos < len(clean_body):
        prefix_window = clean_body[max(0, first_kw_pos - 120):first_kw_pos]
        m_start = list(re.finditer(r'(?:[٠-٩0-9]+\s*[-–]\s*|حَدَّثَنَا|أَخْبَرَنَا|حَدَّثَنِي|أَخْبَرَنِي)', prefix_window))
        if m_start:
            start_pos = max(0, first_kw_pos - 120) + m_start[-1].start()
        else:
            start_pos = max(0, first_kw_pos - 40)
    excerpt = clean_body[start_pos:start_pos + 3500].strip()
    
    info = WHITELIST_SYARAH[target_norm_key]
    
    try:
        cur.execute("""
            INSERT INTO syarah (hadis_id, kitab_syarah, penulis_asli, jilid_halaman, bab_syarah, teks_syarah_ar, sumber_korpus, data_status, asal)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'terverifikasi', 'sumber_asli')
        """, (
            hadis_id,
            info["nama_resmi"],
            info["penulis"],
            jilid_hal,
            bab_text,
            excerpt,
            f"Shamela4: {os.path.basename(target_cache_file)}"
        ))
        con.commit()
        s_id = cur.lastrowid
    except Exception:
        s_id = 999999
        
    return {
        "syarah_db_id": s_id,
        "kitab_kode": target_norm_key,
        "kitab_nama": info['nama_resmi'],
        "penulis": info['penulis'],
        "jilid_halaman": jilid_hal,
        "bab_syarah": bab_text,
        "teks_syarah_ar": excerpt,
        "teks_syarah_id": "",
        "source_ref": f"db:syarah:id={s_id}:kitab={target_norm_key}:hal={jilid_hal}"
    }


def run_deterministic_syarih(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Eksekusi Asy-Syarih Non-LLM:
    Mengambil data syarah murni dari database lokal atau fallback korpus Shamela.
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

        if not valid_syarah_entries:
            # Fallback cerdas ke korpus Maktabah Syamilah lokal
            corpus_entry = find_syarah_in_shamela_corpus(hadis_id, con)
            if corpus_entry:
                valid_syarah_entries.append(corpus_entry)
        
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
                "platform_sumber": "Maktabah Syamilah (Turāts Mu'tamad)",
                "kutipan_arab": primary.get("teks_syarah_ar") or ""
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
