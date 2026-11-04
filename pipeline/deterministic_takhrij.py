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

SANAD_STOPWORDS = {
    'حدثنا', 'حدثني', 'حدثكم', 'حدثهما', 'حدثهم',
    'اخبرنا', 'اخبرني', 'اخبركم', 'انبانا', 'انباني',
    'سمعت', 'سمعنا', 'سمع', 'سماع',
    'قال', 'قالت', 'قالا', 'قالوا', 'يقول',
    'عن', 'عنه', 'عنها', 'عنهم', 'عنهما',
    'ان', 'انه', 'انها', 'انهم',
    'بن', 'ابن', 'ابي', 'ابو', 'ابا', 'بنت',
    'رضي', 'الله', 'عنه', 'عنها', 'عنهم',
    'صلى', 'عليه', 'وسلم', 'النبي', 'رسول',
    'كان', 'في', 'من', 'على', 'ما', 'لا', 'الا', 'ح'
}


def extract_pure_matan_keywords(full_ar: str) -> List[str]:
    """Mengekstrak kata kunci tematik sabda Nabi murni, mengabaikan formula sanad."""
    clean = normalize_arabic(full_ar or "")
    if not clean:
        return []

    # 1. Cari titik transisi akhir sanad (setelah sahabat/penanda sabda)
    split_patterns = [
        r'(?:عنه|عنها|عنهم|عنهما)\s*(?:قال|قالت|قالا)?\s*',
        r'(?:صلى\s*الله\s*عليه\s*وسلم)\s*(?:قال|يقول)?\s*',
        r'(?:عن\s*النبي|عن\s*رسول\s*الله)\s*(?:صلى\s*الله\s*عليه\s*وسلم)?\s*'
    ]
    matan_text = clean
    for sp in split_patterns:
        m = list(re.finditer(sp, clean))
        if m:
            last_end = m[-1].end()
            candidate = clean[last_end:].strip()
            if len(candidate) > 20:
                matan_text = candidate
                break

    # 2. Tokenisasi kata dengan panjang >= 3, buang stopwords formula sanad
    tokens = [w for w in re.findall(r'\b\w+\b', matan_text) if len(w) >= 3 and w not in SANAD_STOPWORDS]
    if len(tokens) < 3:
        # Fallback: tokenisasi dari teks utuh tanpa stopwords
        tokens = [w for w in re.findall(r'\b\w+\b', clean) if len(w) >= 3 and w not in SANAD_STOPWORDS]

    return tokens


def get_hadis_metadata(hadis_id: int, con: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
    """Mengambil metadata hadis (kitab, nomor, bab, matan_ar, terjemah, rawi_awal) dari DB."""
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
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
                    kb_text = b_row[0].decode('utf-8', errors='ignore') if isinstance(b_row[0], bytes) else str(b_row[0] or '')
                    bb_text = b_row[1].decode('utf-8', errors='ignore') if isinstance(b_row[1], bytes) else str(b_row[1] or '')
                    bab_info.append({"kitab": b_kitab, "nomor": b_no, "kitab_bab": kb_text, "bab": bb_text})
        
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
    2. Menemukan jalur paralel (syawahid & mutaba'at) menggunakan query FTS5 matan murni.
    3. Mengelompokkan mutāba'āt (sahabat sama) dan syawāhid (sahabat lain).
    4. Menyusun katalog_mukhrij lengkap Kutubut Tis'ah yang meriwayatkan hadis ini.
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
                "syawahid": field([], "db:hadis_fts:empty", "db"),
                "mutabaat": [],
                "katalog_mukhrij": []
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
        
        # Ekstrak kata kunci tematik dari matan untuk query FTS5
        words = extract_pure_matan_keywords(meta["matan_ar"] or "")
        
        parallel_matches = []
        if len(words) >= 2:
            # Cari kombinasi 2 hingga 4 kata matan paling unik
            sample_words = words[:4]
            fts_query = " AND ".join([f'"{w}"' for w in sample_words])
            
            try:
                cur.execute("""
                    SELECT f.rowid, bi.kitab, bi.nomor, h.rawi_awal, f.matan_clean
                    FROM hadis_fts f
                    JOIN hadis_book_index bi ON f.rowid = bi.hadis_id
                    JOIN hadis h ON f.rowid = h.id
                    WHERE hadis_fts MATCH ? AND f.rowid != ?
                    LIMIT 25
                """, (fts_query, hadis_id))
                
                seen_ids = set()
                for r_id, r_kitab, r_nomor, r_sahabat, r_matan in cur.fetchall():
                    if r_id in seen_ids:
                        continue
                    seen_ids.add(r_id)
                    parallel_matches.append({
                        "hadis_id": r_id,
                        "kitab": r_kitab or "unknown",
                        "kitab_nama": KITAB_CANONICAL.get(r_kitab, r_kitab or "Kitab Turats"),
                        "nomor": r_nomor or 0,
                        "rawi_awal": r_sahabat or "",
                        "cuplikan": (r_matan[:120] + '...') if r_matan else ""
                    })
            except Exception:
                pass

        # 1. Bangun katalog_mukhrij (seluruh kitab induk yang meriwayatkan)
        katalog_mukhrij = []
        seen_books = set()

        # Riwayat Primer
        for b in meta["books"]:
            kb_key = (b["kitab"], b["nomor"])
            seen_books.add(kb_key)
            bab_str = "-"
            for bi in meta["bab_info"]:
                if bi.get("kitab") == b["kitab"] and bi.get("nomor") == b["nomor"]:
                    bab_str = bi.get("bab") or bi.get("kitab_bab") or "-"
                    break
            katalog_mukhrij.append({
                "kitab": b["kitab_nama"],
                "kitab_kode": b["kitab"],
                "no": b["nomor"],
                "bab": bab_str,
                "hadis_id": hadis_id,
                "jenis": "Riwayat Primer (Induk)"
            })

        # Riwayat Paralel Lainnya
        for m in parallel_matches:
            kb_key = (m["kitab"], m["nomor"])
            if kb_key not in seen_books:
                seen_books.add(kb_key)
                # Cari bab bila ada
                cur.execute("SELECT bab, kitab_bab FROM bab WHERE kitab_kode = ? AND nomor = ?", (m["kitab"], m["nomor"]))
                b_row = cur.fetchone()
                bab_val = "-"
                if b_row:
                    bab_val = b_row[0] or b_row[1] or "-"
                katalog_mukhrij.append({
                    "kitab": m["kitab_nama"],
                    "kitab_kode": m["kitab"],
                    "no": m["nomor"],
                    "bab": bab_val,
                    "hadis_id": m["hadis_id"],
                    "jenis": "Syāhid / Mutāba'ah Paralel"
                })

        # 2. Klasifikasikan Mutāba'āt vs Syawāhid
        primary_sahabat = (meta.get("rawi_awal") or "").lower()
        mutabaat_list = []
        syawahid_list = []

        for m in parallel_matches:
            match_sahabat = (m.get("rawi_awal") or "").lower()
            # Jika sahabat sama -> Mutāba'ah
            if primary_sahabat and match_sahabat and (primary_sahabat in match_sahabat or match_sahabat in primary_sahabat):
                mutabaat_list.append({
                    "perawi_murid": f"Jalur {m['kitab_nama']}",
                    "guru_poros": meta.get("rawi_awal") or "Sahabat Utama",
                    "kitab_rujukan": f"{m['kitab_nama']} No. {m['nomor']}",
                    "kitab": m["kitab_nama"],
                    "no": m["nomor"],
                    "hadis_id": m["hadis_id"],
                    "cuplikan": m["cuplikan"],
                    "jenis": "Mutāba'ah Tāmmah / Qāṣirah"
                })
            else:
                # Sahabat berbeda -> Syāhid
                syawahid_list.append({
                    "sahabat": m.get("rawi_awal") or "Sahabat Lain",
                    "kitab_rujukan": f"{m['kitab_nama']} No. {m['nomor']}",
                    "kitab": m["kitab_nama"],
                    "no": m["nomor"],
                    "hadis_id": m["hadis_id"],
                    "cuplikan": m["cuplikan"],
                    "ringkasan_makna": m["cuplikan"],
                    "jenis": "Syāhid Semakna"
                })

        # Field wrappers untuk validator audit
        syawahid_field = field(
            syawahid_list,
            source_ref=f"db:hadis_fts:match={len(syawahid_list)}_records",
            verified_by="db"
        )
        mutabaat_field = field(
            mutabaat_list,
            source_ref=f"db:sanad:mutabaat={len(mutabaat_list)}_records",
            verified_by="db"
        )
        katalog_field = field(
            katalog_mukhrij,
            source_ref=f"db:kutub_tisah:total={len(katalog_mukhrij)}_kitab",
            verified_by="db"
        )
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
            "katalog_mukhrij": katalog_mukhrij,
            "mutabaat": mutabaat_list,
            "syawahid": syawahid_list,
            "katalog_field": katalog_field,
            "mutabaat_field": mutabaat_field,
            "syawahid_field": syawahid_field,
            "total_mukhrij": len(katalog_mukhrij),
            "total_mutabaat": len(mutabaat_list),
            "total_syawahid": len(syawahid_list),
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
    3. Menghitung frekuensi kemunculan simpul pada klaster riwayat hadis yang sama.
    4. Mengembalikan struktur graf sanad dan poros madar terverifikasi DB.
    """
    close_con = False
    if con is None:
        con = sqlite3.connect(DB_PATH)
        close_con = True
    try:
        cur = con.cursor()
        
        cur.execute("""
            SELECT s.urutan, s.rawi_id, s.peran, r.kunci, r.nama_ar, r.nama_translit, r.status_kanonik
            FROM sanad s
            LEFT JOIN rawi r ON s.rawi_id = r.id
            WHERE s.hadis_id = ?
            ORDER BY s.urutan ASC
        """, (hadis_id,))
        raw_sanad = cur.fetchall()
        
        sanad_nodes = []
        rawi_ids = []
        for row in raw_sanad:
            urutan, rawi_id, peran, kunci, nama_ar, nama_translit, status_kanonik = row
            sanad_nodes.append({
                "urutan": urutan,
                "rawi_id": rawi_id,
                "peran": peran or "Rawi",
                "kunci": kunci or "",
                "nama_ar": nama_ar or "",
                "nama_translit": nama_translit or "",
                "status_kanonik": status_kanonik or "majhul"
            })
            if rawi_id:
                rawi_ids.append(rawi_id)
        
        # 1. Dapatkan daftar hadis_id paralel lewat FTS5 matan murni
        old_tf = con.text_factory
        con.text_factory = bytes
        cur.execute("SELECT matan_ar FROM hadis WHERE id = ?", (hadis_id,))
        m_row = cur.fetchone()
        con.text_factory = old_tf
        
        raw_m = m_row[0] if m_row else b""
        matan_text = raw_m.decode('utf-8', errors='ignore') if isinstance(raw_m, bytes) else str(raw_m or '')
        words = extract_pure_matan_keywords(matan_text or "")
        
        parallel_hadis_ids = {hadis_id}
        if len(words) >= 2:
            fts_query = " AND ".join([f'"{w}"' for w in words[:4]])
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
                
                # Rasulullah ﷺ adalah muballigh / sumber wahyu hadis, bukan perawi simpul madar!
                is_prophet = (
                    node.get("urutan") == 0 
                    or (node.get("peran") or "").lower() in ("muballigh al-wahyu", "sumber wahyu", "nabi", "rasul")
                    or "muhammad" in (node.get("nama_translit") or "").lower()
                    or "رسول" in (node.get("nama_ar") or "")
                    or r_id in (1, 64)
                )
                if is_prophet:
                    continue

                if freq >= 2:
                    madar_candidates.append({
                        "rawi_id": r_id,
                        "nama_translit": node["nama_translit"],
                        "nama_ar": node["nama_ar"],
                        "peran": node["peran"],
                        "frekuensi_jalur_paralel": freq,
                        "total_jalur_paralel": len(parallel_hadis_ids)
                    })
        
        # Titik madar utama lokal (simpul perawi/Tabi'in/Atba' di mana sanad bercabang)
        poros_utama = madar_candidates[0] if madar_candidates else None
        
        # Fallback node perawi pertama (non-prophet) bila rantai tunggal
        fallback_node = None
        for n in sanad_nodes:
            is_p = (
                n.get("urutan") == 0 
                or (n.get("peran") or "").lower() in ("muballigh al-wahyu", "sumber wahyu", "nabi", "rasul")
                or "muhammad" in (n.get("nama_translit") or "").lower()
                or "رسول" in (n.get("nama_ar") or "")
                or n.get("rawi_id") in (1, 64)
            )
            if not is_p:
                fallback_node = n
                break
        
        # Format kompatibilitas UI frontend
        madar_dict = {
            "nama_madar": poros_utama["nama_translit"] if poros_utama else (fallback_node["nama_translit"] if fallback_node else "-"),
            "nama_ar": poros_utama["nama_ar"] if poros_utama else (fallback_node["nama_ar"] if fallback_node else ""),
            "thabaqah": poros_utama.get("peran", fallback_node.get("peran", "Perawi Utama") if fallback_node else "-") if poros_utama else (fallback_node.get("peran", "Perawi Utama") if fallback_node else "-"),
            "status_keaslian": "Madār Ṣaḥīḥ (Poros Sanad)" if poros_utama else "Jalur Tunggal (Fard/Gharib)",
            "alasan_ilmiah": f"Titik temu pada {poros_utama['frekuensi_jalur_paralel']} jalur sanad paralel dari {len(parallel_hadis_ids)} riwayat." if poros_utama else "Jalur transmisi muttashil tunggal."
        }
        
        rantai_jalur_utama = [{"nama": n.get("nama_translit") or n.get("nama_ar") or "-"} for n in sanad_nodes]
        jalur_singkat = " ➔ ".join([r["nama"] for r in rantai_jalur_utama if r["nama"] != "-"]) if rantai_jalur_utama else "-"
        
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
            # Aliases for frontend backward compatibility:
            "madar_sanad": madar_dict,
            "rantai_jalur_utama": rantai_jalur_utama,
            "jalur_transmisi_singkat": jalur_singkat,
            "pohon_sanad": {
                "madar": madar_dict,
                "cabang_jalur": []
            },
            "total_jalur_paralel_terevaluasi": len(parallel_hadis_ids),
            "panjang_sanad": len(sanad_nodes)
        }
    finally:
        if close_con:
            con.close()
