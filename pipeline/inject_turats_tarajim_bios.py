#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/inject_turats_tarajim_bios.py
Menginjeksi Biografi & Jarh wa Ta'dil Turats Resmi (Taqrib at-Tahdhib & Al-Kasyif)
dari database kanonis Harf Rijal (30.087 rijal) ke Master DB, rawi_bios.json, dan rawi_bios.js.
Disajikan dalam bahasa Indonesia yang akurat dan mudah dipahami sesuai standar Vibecoding UI.
"""

import sqlite3
import datetime
import json
import os
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'saung_master.db')
HARF_DB_PATH = os.path.join(ROOT, 'data', 'harf_export.db')
BIOS_JSON_PATH = os.path.join(ROOT, 'rawi_bios.json')
BIOS_JS_PATH = os.path.join(ROOT, 'rawi_bios.js')

TABAQAT_MAP = {
    'صحابي': 'Shahabat Nabi ﷺ (Generasi Utama)',
    'صحابية': 'Shahabiyyah (Shahabat Wanita Nabi ﷺ)',
    'مختلف في صحبته': 'Mukhtalaf fi Shuḥbatihi (Diperselisihkan status persahabatannya)',
    'له صحبة': 'Memiliki status persahabatan dengan Nabi ﷺ',
    'الأولى': 'Thabaqat ke-1 (Para Shahabat Nabi ﷺ)',
    'الثانية': "Thabaqat ke-2 (Kibār at-Tābi'īn / Tabi'in Senior)",
    'الثالثة': "Thabaqat ke-3 (Awsāṭ at-Tābi'īn / Tabi'in Pertengahan)",
    'الرابعة': "Thabaqat ke-4 (Tabi'in yang berguru pada Shahabat Junior)",
    'الخامسة': "Thabaqat ke-5 (Ṣighār at-Tābi'īn / Tabi'in Termuda)",
    'السادسة': "Thabaqat ke-6 (Semasa dengan Tabi'in Termuda namun tidak jumpa Shahabat)",
    'السابعة': "Thabaqat ke-7 (Kibār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Senior)",
    'الثامنة': "Thabaqat ke-8 (Awsāṭ Atbā' at-Tābi'īn / Tabi'ut Tabi'in Pertengahan)",
    'التاسعة': "Thabaqat ke-9 (Ṣighār Atbā' at-Tābi'īn / Tabi'ut Tabi'in Termuda)",
    'العاشرة': "Thabaqat ke-10 (Murid Tabi'ut Tabi'in Senior)",
    'الحادية عشرة': "Thabaqat ke-11 (Murid Tabi'ut Tabi'in Pertengahan - Era Al-Bukhari & Muslim)",
    'الثانية عشرة': "Thabaqat ke-12 (Murid Tabi'ut Tabi'in Junior - Era At-Tirmidzi & An-Nasa'i)"
}

def translate_tabaqa(t_raw):
    if not t_raw:
        return ""
    clean = t_raw.replace('.', '').strip()
    for k, v in TABAQAT_MAP.items():
        if k in clean:
            return v
    return f"Thabaqat: {clean}"

JARH_GLOSSARY = {
    'ثقة': 'Tsiqah (Sangat Terpercaya & Kredibel)',
    'ثقة ثبت': 'Tsiqah Tsabat (Puncak Kredibilitas & Kokoh Hafalannya)',
    'ثقة حافظ': 'Tsiqah Hafizh (Terpercaya & Penghafal Ulung)',
    'ثقة متقن': 'Tsiqah Mutqin (Terpercaya & Sangat Presisi)',
    'ثقة فقيه': 'Tsiqah Faqih (Terpercaya & Ahli Fikih)',
    'ثقة عابد': 'Tsiqah ‘Abid (Terpercaya & Ahli Ibadah)',
    'ثقة فاضل': 'Tsiqah Fadhil (Terpercaya & Berkeutamaan Tinggi)',
    'صدوق': 'Shaduq (Jujur, Derajat Hasan)',
    'صدوق يخطئ': 'Shaduq Yukhti’ (Jujur, namun terkadang keliru hafalannya)',
    'صدوق يهم': 'Shaduq Yahim (Jujur, terkadang timbul keraguan hafalan)',
    'صدوق له أوهام': 'Shaduq Lahu Awham (Jujur, memiliki beberapa keraguan)',
    'صدوق ربما وهم': 'Shaduq Rubbama Waham (Jujur, sesekali ada keraguan)',
    'مقبول': 'Maqbul (Diterima riwayatnya bila ada riwayat penguat)',
    'لا بأس به': 'La Ba’sa Bihi (Tidak mengapa / Kategori Terpercaya)',
    'ضعيف': 'Dha‘if (Lemah hafalannya / periwayatannya)',
    'متروك': 'Matruk (Ditinggalkan riwayatnya oleh para ulama)',
    'مجهول': 'Majhul (Tidak dikenal jati dirinya)',
    'مستور': 'Mastur / Majhul al-Hal (Belum teruji kepribadiannya)',
    'صحابي': "Shahabat Nabi ﷺ (Kulluhum 'Udul / Seluruhnya Adil & Kredibel Mutlak)"
}

def translate_jarh(hajar_raw, zahabi_raw):
    res = []
    if hajar_raw:
        h_clean = hajar_raw.replace('.', '').strip()
        h_indo = None
        for k, v in JARH_GLOSSARY.items():
            if k == h_clean:
                h_indo = v
                break
        if not h_indo:
            for k, v in JARH_GLOSSARY.items():
                if k in h_clean:
                    h_indo = v
                    break
        if h_indo:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean} — {h_indo}")
        else:
            res.append(f"Ibnu Hajar (Taqrībut Tahdhīb): {h_clean}")

    if zahabi_raw:
        z_clean = zahabi_raw.replace('.', '').strip()
        res.append(f"Adz-Dzahabi (al-Kāsyif): {z_clean}")
        
    return ' | '.join(res)

def clean_ar(s):
    if not s:
        return ""
    s = re.sub(r'[\u064B-\u0652\u0653-\u065F\u0670\u0640]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def main():
    print("Menghubungkan ke database...")
    con_saung = sqlite3.connect(DB_PATH)
    cur_saung = con_saung.cursor()

    con_harf = sqlite3.connect(HARF_DB_PATH)
    cur_harf = con_harf.cursor()

    print("Membaca data kanonis Harf Rijal (30.087 entri)...")
    harf_rows = cur_harf.execute("""
        SELECT id, nama_ar, nama_singkat, kunyah, laqab, nasab, tabaqa, 
               wafat_tahun, wafat_negeri, tinggal_negeri, martaba_hajar, martaba_zahabi
        FROM harf_nouns
    """).fetchall()

    harf_exact_map = {}
    for r in harf_rows:
        for name in [r[1], r[2]]:
            c = clean_ar(name)
            if c:
                if c not in harf_exact_map:
                    harf_exact_map[c] = []
                harf_exact_map[c].append(r)

    print("Membaca perawi Saung Hadis...")
    saung_rawis = cur_saung.execute("""
        SELECT r.id, r.kunci, r.nama_translit, r.nama_ar, count(s.hadis_id) as freq
        FROM rawi r
        JOIN sanad s ON r.id = s.rawi_id
        WHERE r.nama_ar IS NOT NULL AND trim(r.nama_ar) != ''
        GROUP BY r.id
        ORDER BY freq DESC
    """).fetchall()

    # Load existing bios jika ada
    existing_bios = {}
    if os.path.exists(BIOS_JSON_PATH):
        try:
            with open(BIOS_JSON_PATH, 'r', encoding='utf-8') as f:
                existing_bios = json.load(f)
        except Exception:
            pass

    print(f"Memproses pencocokan 1-to-1 untuk {len(saung_rawis)} perawi aktif...")
    updated_in_db = 0
    all_bios = dict(existing_bios)

    for r in saung_rawis:
        c_ar = clean_ar(r[3])
        candidates = harf_exact_map.get(c_ar)
        if candidates and len(candidates) == 1:
            h = candidates[0]
            
            sebutan = f"{h[1]}"
            if h[3]:
                sebutan += f" (Kunyah: {h[3]})"
            if h[5] and h[5] != h[1]:
                sebutan += f" — Nasab: {h[5]}"
                
            generasi = translate_tabaqa(h[6])
            wafat = f"{h[7]} H" if h[7] else "Tidak diketahui pasti"
            negeri = h[8] or h[9]
            if negeri:
                wafat += f" ({negeri})"
                
            penilaian = translate_jarh(h[10], h[11])
            
            bio_dict = {
                "nama": r[2] or h[2] or h[1],
                "nama_ar": r[3] or h[1],
                "sebutan": sebutan,
                "generasi": generasi,
                "wafat": wafat,
                "penilaian": penilaian,
                "peran": "Perawi Hadis",
                "harf_id": h[0]
            }
            
            # Simpan ke tabel rawi di saung_master.db
            cur_saung.execute("""
                UPDATE rawi
                SET bio = ?, bio_sumber = 'Taqrībut Tahdhīb & al-Kāsyif (Harf Database)', data_status = 'terverifikasi'
                WHERE id = ?
            """, (json.dumps(bio_dict, ensure_ascii=False), r[0]))
            updated_in_db += 1
            
            # Daftarkan ke all_bios dengan beragam kunci pencarian agar instan ditemukan findBio()
            keys_to_register = [r[2], r[1], r[3], h[1], h[2]]
            for k in keys_to_register:
                if k and k.strip():
                    all_bios[k.strip()] = bio_dict

    # Catat log
    waktu_skrg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur_saung.execute("""
        INSERT INTO log (waktu, aksi, detail)
        VALUES (?, ?, ?)
    """, (waktu_skrg, 'inject_turats_tarajim_bios', f'Injeksi biografi dan jarh wa tadil kanonis untuk {updated_in_db} perawi dari Harf Rijal'))

    con_saung.commit()
    con_saung.close()
    con_harf.close()

    print(f"✅ Berhasil menginjeksi biografi untuk {updated_in_db} perawi ke master database!")

    # Tulis rawi_bios.json
    print(f"Menulis {BIOS_JSON_PATH} ({len(all_bios)} entri terdaftar)...")
    with open(BIOS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_bios, f, ensure_ascii=False, indent=2)

    # Tulis rawi_bios.js
    print(f"Menulis {BIOS_JS_PATH}...")
    with open(BIOS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("if (typeof window !== 'undefined') window.RAWI_BIOS = ")
        json.dump(all_bios, f, ensure_ascii=False)
        f.write(";\n")
        f.write("if (typeof module !== 'undefined' && module.exports) module.exports = window.RAWI_BIOS;\n")

    print(f"🎉 Sukses! rawi_bios.json & rawi_bios.js telah diperbarui secara menyeluruh.")

if __name__ == '__main__':
    main()
